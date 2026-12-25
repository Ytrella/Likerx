package app.likerx.local;

import android.app.AlertDialog;
import android.content.*;
import android.net.Uri;
import android.provider.DocumentsContract;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceResponse;
import java.io.*;
import java.security.SecureRandom;
import java.util.Collections;

// The system holds the read grant. The private URI is sealed with a
// non-exportable AndroidKeyStore key. Never expose it to JS, logs or backups.
final class DocumentSource {
  static final int PICK=3;
  private static final int READ=Intent.FLAG_GRANT_READ_URI_PERMISSION;
  private static final String SLOT="document";
  private final LibraryActivity host;
  private final GrantStore store;
  private volatile Uri current;
  private volatile long generation;
  private boolean selecting;
  private final Inbox inbox=new Inbox();
  @JavascriptInterface public boolean folder(){
    Uri tree=current;
    return tree!=null&&DocumentsContract.isTreeUri(tree);
  }

  DocumentSource(LibraryActivity host){
    this.host=host;
    store=new GrantStore(host);
    try {
      String decoded=store.read(SLOT);
      if(decoded==null)return;
      int split=decoded.indexOf('\n');
      Uri uri=Uri.parse(decoded.substring(split+1));
      long epoch=Long.parseLong(decoded.substring(0,split));
      if(epoch<=0||!valid(uri)||!granted(uri))throw new SecurityException();
      current=uri;
      generation=epoch;
    }catch(Exception e){store.forget(SLOT);}
  }
  private static boolean valid(Uri uri){
    return uri!=null&&"content".equals(uri.getScheme())&&uri.getAuthority()!=null&&uri.toString().length()<=4096;
  }
  private boolean granted(Uri uri){
    for(UriPermission p:host.getContentResolver().getPersistedUriPermissions())
      if(p.isReadPermission()&&uri.equals(p.getUri()))return true;
    return false;
  }
  private void release(Uri uri){
    if(uri==null)return;
    try{
      // The same persisted tree permission may also back offline videos.
      if(DocumentsContract.isTreeUri(uri)&&store.has("tree_"+Inbox.fingerprint(uri.toString())))return;
      host.getContentResolver().releasePersistableUriPermission(uri,READ);
    }catch(Exception ignored){}
  }
  private synchronized void clear(){
    pause();
    Uri old=current;
    generation=0;
    current=null;
    store.forget(SLOT);
    release(old);
  }
  private final android.os.Handler main=new android.os.Handler(android.os.Looper.getMainLooper());
  private void notifyFolder(){if(folder())host.connectEvent("folderChanged");}
  private final Runnable changed=this::notifyFolder;
  private final android.database.ContentObserver observer=new android.database.ContentObserver(main){
    @Override public void onChange(boolean self){
      main.removeCallbacks(changed);
      main.postDelayed(changed,1500);
    }
  };
  private boolean watching;
  void pause(){
    main.removeCallbacks(changed);
    if(watching){
      try{host.getContentResolver().unregisterContentObserver(observer);}catch(RuntimeException ignored){}
      watching=false;
    }
  }
  private void observe(){
    pause();
    if(!folder())return;
    try{
      Uri children=DocumentsContract.buildChildDocumentsUriUsingTree(current,DocumentsContract.getTreeDocumentId(current));
      host.getContentResolver().registerContentObserver(children,false,observer);
      watching=true;
    }catch(RuntimeException ignored){} // Foreground polling remains available.
  }
  void check(){
    observe();
    try{
      if(current!=null&&!granted(current)){clear();host.connectEvent("drop");}
    }catch(RuntimeException ignored){clear();host.connectEvent("drop");}
  }
  @JavascriptInterface public long grant(){return generation;}
  @JavascriptInterface public void manage(String summary){
    host.runOnUiThread(()->{
      if(host.isFinishing()||host.isDestroyed()||selecting)return;
      boolean active=current!=null;
      AlertDialog.Builder menu=new AlertDialog.Builder(host).setTitle("Likerx Connect")
        .setMessage((active?summary.substring(0,Math.min(240,summary.length()))+"\n\n":"")
          +"Выбери один файл или отдельную папку Likerx только для своих выгрузок. В папке автоматически читаются TikTok*.zip и TikTok*.json до 32 МБ при открытии и каждые 15 минут на экране. Входа в аккаунт нет.")
        .setPositiveButton(active?"Сменить":"Источник",(d,w)->choose());
      if(active){
        menu.setNeutralButton("Проверить",(d,w)->host.connectEvent("check"));
        menu.setNegativeButton("Отключить",(d,w)->{clear();host.connectEvent("drop");});
      }else menu.setNegativeButton("Отмена",null);
      menu.show();
    });
  }
  private void choose(){
    new AlertDialog.Builder(host).setTitle("Источник выгрузок")
      .setItems(new String[]{"Один файл","Папка Likerx"},(d,i)->pick(i==1)).show();
  }
  private void pick(boolean tree){
    Intent intent=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
      .setType("*/*").putExtra(Intent.EXTRA_LOCAL_ONLY,true)
      .putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"application/json","application/zip","application/x-zip-compressed","application/octet-stream","text/plain"})
      .addFlags(READ|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
    if(tree)intent=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
      .putExtra(Intent.EXTRA_LOCAL_ONLY,true).addFlags(READ|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
    try{selecting=true;host.startActivityForResult(intent,PICK);}
    catch(ActivityNotFoundException e){selecting=false;host.toast("Нет приложения для выбора файла");}
  }
  synchronized void selected(Uri uri){
    selecting=false;
    if(!valid(uri))return;
    if(DocumentsContract.isTreeUri(uri)&&!Inbox.allowed(uri)){
      host.toast("Выбери отдельную папку Likerx во внутренней памяти");return;
    }
    try{
      host.getContentResolver().takePersistableUriPermission(uri,READ);
      if(!granted(uri))throw new SecurityException();
      long epoch=(new SecureRandom().nextLong()>>>12)+1;
      store.write(SLOT,epoch+"\n"+uri);
      Uri old=current;
      current=uri;generation=epoch;
      if(!uri.equals(old))release(old);
      observe();
      host.connectEvent("picked");
    }catch(Exception e){
      if(!uri.equals(current))release(uri);
      host.toast("Доступ не сохранён. Выбери локальный файл или используй обычный импорт");
    }
  }
  WebResourceResponse document(String path){
    final Uri uri=current;
    int code=403;
    InputStream body=null;
    if(uri!=null)try{
      if(!granted(uri))throw new SecurityException();
      Uri target=uri;
      if(DocumentsContract.isTreeUri(uri)){
        if("/connect/inbox".equals(path))return inbox.scan(host.getContentResolver(),uri);
        target=inbox.resolve(uri,path.substring(path.lastIndexOf('/')+1));
        if(target==null)throw new IOException();
      }else if(!"/connect/document".equals(path))throw new IOException();
      InputStream in=host.getContentResolver().openInputStream(target);
      if(in==null)throw new IOException();
      body=new FilterInputStream(in){
        private int remaining=32000000;
        private int count(int n)throws IOException{
          if(n>0&&(remaining-=n)<0)throw new IOException("Size limit");
          return n;
        }
        @Override public int read()throws IOException{
          int b=super.read();if(b>=0)count(1);return b;
        }
        @Override public int read(byte[] b,int off,int len)throws IOException{
          return count(super.read(b,off,Math.min(len,remaining+1)));
        }
      };
      code=200;
    }catch(SecurityException e){
      host.runOnUiThread(()->{if(uri.equals(current)){clear();host.connectEvent("drop");}});
    }catch(IllegalArgumentException e){code=413;}catch(Exception e){code=503;}
    if(body==null)body=new ByteArrayInputStream(new byte[0]);
    return new WebResourceResponse("application/octet-stream",null,code,code==200?"OK":"Unavailable",
      Collections.singletonMap("Cache-Control","no-store"),body);
  }
}
