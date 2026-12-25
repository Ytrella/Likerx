package app.likerx.local;

import android.app.AlertDialog;
import android.content.*;
import android.database.Cursor;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.provider.DocumentsContract;
import android.provider.DocumentsContract.Document;
import android.webkit.JavascriptInterface;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;

// SAF tree grant only. Paths never leave Android. Independent of archive Inbox.
public final class VideoFolder {
  static final int PICK=6;
  private static final int READ=Intent.FLAG_GRANT_READ_URI_PERMISSION;
  private final LibraryActivity host;
  private final ContentResolver resolver;
  private final GrantStore grants;
  private final ExecutorService worker=Executors.newSingleThreadExecutor();
  private Set<String> pending;
  private boolean scanning;
  VideoFolder(LibraryActivity host){
    this.host=host;resolver=host.getContentResolver();grants=new GrantStore(host);
  }
  @JavascriptInterface public void choose(String lines){
    if(lines==null||lines.length()>4000000)return;
    Set<String> ids=new HashSet<>();
    for(String id:lines.split("\n"))if(Publication.valid(id))ids.add(id);
    host.runOnUiThread(()->{
      if(scanning||pending!=null){host.toast("Папка уже обрабатывается");return;}
      if(ids.isEmpty()){host.toast("Сначала импортируй публикации с ID");return;}
      pending=ids;
      try{
        host.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
          .putExtra(Intent.EXTRA_LOCAL_ONLY,true)
          .addFlags(READ|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION|Intent.FLAG_GRANT_PREFIX_URI_PERMISSION),PICK);
      }catch(ActivityNotFoundException e){pending=null;host.toast("Не найден системный проводник");}
    });
  }
  @JavascriptInterface public void inventory(String lines){
    if(lines==null||lines.length()>4000000||worker.isShutdown())return;
    worker.execute(()->{
      org.json.JSONObject states=new org.json.JSONObject();
      Map<String,Boolean> checked=new HashMap<>();
      for(String id:lines.split("\n")){
        if(Thread.currentThread().isInterrupted())return;
        if(!Publication.valid(id)||(!grants.has("video_"+id)&&!grants.has("auto_"+id)))continue;
        try{
          String raw=grants.video(id);
          boolean ok=checked.computeIfAbsent(raw,this::readable);
          states.put(id,ok?"ready":"lost");
        }catch(Exception e){try{states.put(id,"lost");}catch(Exception ignored){}}
      }
      host.libraryEvent(states.toString());
    });
  }
  void selected(Uri tree){
    Set<String> ids=pending;pending=null;
    if(tree==null)return;
    if(ids==null){host.toast("Выбери папку MP4 повторно");return;}
    if(!DocumentsContract.isTreeUri(tree)){host.toast("Нужна папка");return;}
    scanning=true;
    host.toast("Проверяю MP4 в выбранной папке");
    worker.execute(()->{
      String result;
      try{result=scan(tree,ids);}
      catch(SecurityException e){result="Нет постоянного доступа. Выбери папку на устройстве.";}
      catch(Exception e){result="Проверка прервана. Проверь доступ и повтори импорт.";}
      final String message=result;
      host.runOnUiThread(()->{
        scanning=false;host.libraryEvent("null");
        if(!host.isDestroyed()&&!host.isFinishing())new AlertDialog.Builder(host)
          .setTitle("Локальные MP4").setMessage(message).setPositiveButton("Закрыть",null).show();
      });
    });
  }
  private boolean granted(Uri tree){
    for(UriPermission p:resolver.getPersistedUriPermissions())
      if(p.isReadPermission()&&tree.equals(p.getUri()))return true;
    return false;
  }
  private String scan(Uri tree,Set<String> ids)throws Exception{
    boolean prior=granted(tree),keep=false;
    try{
      resolver.takePersistableUriPermission(tree,READ);
      if(!granted(tree))throw new SecurityException();
      String root=DocumentsContract.getTreeDocumentId(tree);
      Uri children=DocumentsContract.buildChildDocumentsUriUsingTree(tree,root);
      String[] cols={Document.COLUMN_DOCUMENT_ID,Document.COLUMN_DISPLAY_NAME,Document.COLUMN_SIZE,Document.COLUMN_MIME_TYPE};
      Mp4Batch batch=new Mp4Batch();
      int unmatched=0,bad=0,ambiguous=0,manual=0;
      try(Cursor c=resolver.query(children,cols,null,null,null)){
        if(c==null)throw new IOException();
        while(c.moveToNext()){
          if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
          String name=c.getString(1);
          if(name==null||!name.toLowerCase(Locale.ROOT).endsWith(".mp4")||Document.MIME_TYPE_DIR.equals(c.getString(3)))continue;
          String id=Mp4Batch.match(name,ids);
          if(id==null){unmatched++;continue;}
          if(id.isEmpty()){ambiguous++;continue;}
          if(grants.has("video_"+id)&&readable(grants.read("video_"+id))){manual++;continue;}
          try{
            Uri file=DocumentsContract.buildDocumentUriUsingTree(tree,c.getString(0));
            if(!hasVideo(file)){bad++;continue;}
            try(InputStream in=resolver.openInputStream(file)){
              batch.add(id,Mp4Batch.hash(in,c.getLong(2)),file.toString());
            }
          }catch(InterruptedIOException e){throw e;}
          catch(Exception e){bad++;}
        }
      }
      if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
      int linked=0,restored=0;
      boolean needsTree=false;
      Map<String,String> changes=new LinkedHashMap<>();
      Set<String> reviewed=new HashSet<>();
      for(Map.Entry<String,String> pair:batch.links.entrySet()){
        String id=pair.getKey(),hash=pair.getValue();
        String previous=grants.read("auto_"+id);
        if(previous!=null&&!previous.equals(hash)&&readable(grants.read("mp4_"+previous))){
          ambiguous++;continue;
        }
        if(reviewed.add(hash)){
          String existing=grants.read("mp4_"+hash);
          if(existing==null||!readable(existing)){
            needsTree=true;
            changes.put("mp4_"+hash,batch.files.get(hash));
            if(existing!=null)restored++;
          }
        }
        if(hash.equals(previous))batch.duplicates++;
        else{changes.put("auto_"+id,hash);linked++;}
      }
      if(!changes.isEmpty()){
        if(needsTree){
          changes.put("tree_"+Inbox.fingerprint(tree.toString()),"1");
        }
        grants.writeBatch(changes);
        keep=needsTree;
      }
      AnalysisJob.Store queue=AnalysisJob.store(host);
      for(String id:batch.links.keySet()){
        String hash=batch.links.get(id);
        if(changes.containsKey("auto_"+id)||changes.containsKey("mp4_"+hash))queue.submit(id,null,true);
        else queue.submit(id,null,false);
      }
      queue.kick();
      return "Новых привязок · "+linked+"\nВосстановлен доступ · "+restored+"\nПовторы · "+batch.duplicates+
        "\nБез совпадения · "+unmatched+"\nКонфликты · "+(ambiguous+batch.conflicts.size())+
        "\nСохранены ручные привязки · "+manual+"\nОшибки чтения или формата · "+bad;
    }finally{
      if(!prior&&!keep)try{resolver.releasePersistableUriPermission(tree,READ);}catch(RuntimeException ignored){}
    }
  }
  private boolean readable(String raw){
    if(raw==null)return false;
    try(android.os.ParcelFileDescriptor fd=resolver.openFileDescriptor(Uri.parse(raw),"r")){
      return fd!=null;
    }catch(Exception e){return false;}
  }
  @SuppressWarnings("resource") // release() is available on API 28, close() only from 29.
  private boolean hasVideo(Uri uri)throws Exception{
    MediaMetadataRetriever mr=new MediaMetadataRetriever();
    try{
      mr.setDataSource(host,uri);
      return "yes".equals(mr.extractMetadata(MediaMetadataRetriever.METADATA_KEY_HAS_VIDEO))
        &&"video/mp4".equalsIgnoreCase(mr.extractMetadata(MediaMetadataRetriever.METADATA_KEY_MIMETYPE));
    }finally{mr.release();}
  }
  void close(){worker.shutdownNow();}
}
