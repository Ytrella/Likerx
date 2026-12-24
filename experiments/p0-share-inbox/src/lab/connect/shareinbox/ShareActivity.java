package lab.connect.shareinbox;

import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.sqlite.SQLiteDatabase;
import android.graphics.Bitmap;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.os.Bundle;
import android.os.Process;
import android.widget.TextView;
import android.widget.Toast;
import java.io.*;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Temporary receipt activity; does not launch the main UI. */
public final class ShareActivity extends Activity {
    private static final int MAX_ITEMS=32, MAX_VIDEO=8;
    private static final long FILE_LIMIT=64L*1024*1024, TOTAL_LIMIT=256L*1024*1024;
    private static final ExecutorService WORK=Executors.newSingleThreadExecutor();
    static final class Summary {String action,mime;int texts,uris,links,media,dups,rejected;}
    static final class Payload{final LinkedHashSet<String> texts=new LinkedHashSet<>();final LinkedHashSet<Uri> uris=new LinkedHashSet<>();int rejected;}
    @Override public void onCreate(Bundle b){super.onCreate(b);TextView t=new TextView(this);t.setPadding(25,25,25,25);t.setText("Likerx: сохраняю локально…");setContentView(t);
        final Intent in=getIntent();if(in==null||!(Intent.ACTION_SEND.equals(in.getAction())||Intent.ACTION_SEND_MULTIPLE.equals(in.getAction()))){finish();return;}
        final Summary s=new Summary();s.action=Intent.ACTION_SEND_MULTIPLE.equals(in.getAction())?"SEND_MULTIPLE":"SEND";String type=in.getType();s.mime=type==null?"none":type.startsWith("text/")?"text":type.startsWith("video/")?"video":type.equals("application/octet-stream")?"binary":"other";
        final Payload p=collect(in);s.texts=p.texts.size();s.uris=p.uris.size();s.rejected=p.rejected;setIntent(new Intent(this,ShareActivity.class));
        WORK.execute(()->{try(Inbox box=new Inbox(this)){SQLiteDatabase d=box.getWritableDatabase();long now=System.currentTimeMillis();LinkedHashMap<String,LinkKey> links=new LinkedHashMap<>();int within=0;
            for(String raw:p.texts){List<LinkKey> found=LinkKey.scan(raw);if(found.isEmpty())s.rejected++;for(LinkKey lk:found){if(links.containsKey(lk.key))within++;else if(links.size()<50)links.put(lk.key,lk);else s.rejected++;}}
            int added=0,dups=within;d.beginTransaction();try{for(LinkKey lk:links.values()){if(Inbox.insertLink(d,lk,now))added++;else dups++;}d.setTransactionSuccessful();}finally{d.endTransaction();}s.links=added;s.dups=dups;
            int n=0;for(Uri u:p.uris){if(++n>MAX_VIDEO){s.rejected++;continue;}try{int outcome=storeMedia(d,u,now,s.mime);if(outcome==1)s.media++;else if(outcome==0)s.dups++;else s.rejected++;}catch(Exception e){s.rejected++;}}
            Inbox.receipt(d,s);
        }catch(Exception e){s.rejected++;}
        String result="Сохранено: "+s.links+" ссылок, "+s.media+" файлов. Дубли: "+s.dups+", пропущено: "+s.rejected;
        runOnUiThread(()->{if(!isFinishing()&&!isDestroyed()){t.setText(result);Toast.makeText(getApplicationContext(),result,Toast.LENGTH_LONG).show();finish();}});});
    }
    @SuppressWarnings("deprecation") private static Payload collect(Intent i){Payload p=new Payload();try{Bundle b=i.getExtras();if(b!=null){add(p,b.get(Intent.EXTRA_TEXT));add(p,b.get(Intent.EXTRA_STREAM));}}catch(Exception e){p.rejected++;}
        try{ClipData cd=i.getClipData();if(cd!=null){int size=cd.getItemCount();if(size>MAX_ITEMS)p.rejected+=size-MAX_ITEMS;for(int idx=0;idx<Math.min(size,MAX_ITEMS);idx++){ClipData.Item it=cd.getItemAt(idx);add(p,it.getText());add(p,it.getUri());}}}catch(Exception e){p.rejected++;}return p;}
    private static void add(Payload p,Object o){if(o instanceof List){List<?> list=(List<?>)o;if(list.size()>MAX_ITEMS)p.rejected+=list.size()-MAX_ITEMS;for(int i=0;i<Math.min(list.size(),MAX_ITEMS);i++)addOne(p,list.get(i));}else addOne(p,o);}
    private static void addOne(Payload p,Object o){if(o instanceof CharSequence){CharSequence c=(CharSequence)o;if(c.length()>8192||p.texts.size()>=MAX_ITEMS){p.rejected++;return;}p.texts.add(c.toString());}else if(o instanceof Uri){Uri u=(Uri)o;if(p.uris.size()>=MAX_ITEMS||u.toString().length()>4096){p.rejected++;return;}p.uris.add(u);}}
    private int storeMedia(SQLiteDatabase d,Uri u,long now,String declared)throws Exception{
        if(!"content".equalsIgnoreCase(u.getScheme())||checkUriPermission(u,Process.myPid(),Process.myUid(),Intent.FLAG_GRANT_READ_URI_PERMISSION)!=PackageManager.PERMISSION_GRANTED)return -1;
        String mime=getContentResolver().getType(u);if(mime!=null&&!mime.startsWith("video/"))return -1;if(mime==null&&!"video".equals(declared))return -1;
        File dir=new File(getFilesDir(),"share-media");if(!dir.exists()&&!dir.mkdirs())return -1;long existing=0;File[] files=dir.listFiles();if(files==null)return -1;for(File f:files)if(f.isFile())existing+=f.length();long allowance=Math.min(FILE_LIMIT,TOTAL_LIMIT-existing);if(allowance<=0)return -1;
        File tmp=File.createTempFile("incoming-",".part",dir);try{
            long count=0;MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[32768];
            try(InputStream in=getContentResolver().openInputStream(u);FileOutputStream out=new FileOutputStream(tmp)){if(in==null)return -1;while(true){int n=in.read(buf,0,(int)Math.min(buf.length,allowance-count+1));if(n<0)break;if(n<=0)return -1;count+=n;if(count>allowance)return -1;md.update(buf,0,n);out.write(buf,0,n);}out.getFD().sync();}if(count<=0)return -1;
            boolean valid=false,frame=false;MediaMetadataRetriever mr=new MediaMetadataRetriever();try{mr.setDataSource(tmp.getAbsolutePath());valid="yes".equals(mr.extractMetadata(MediaMetadataRetriever.METADATA_KEY_HAS_VIDEO));if(valid){Bitmap bmp=mr.getScaledFrameAtTime(0,MediaMetadataRetriever.OPTION_CLOSEST_SYNC,160,160);if(bmp!=null){frame=true;bmp.recycle();}}}catch(Exception ignored){}finally{try{mr.release();}catch(Exception ignored){}}if(!valid)return -1;
            StringBuilder id=new StringBuilder();for(byte x:md.digest())id.append(String.format(Locale.ROOT,"%02x",x&255));String hash=id.toString();String name=hash+".media";File finalFile=new File(dir,name);
            if(!finalFile.exists())Files.move(tmp.toPath(),finalFile.toPath(),StandardCopyOption.ATOMIC_MOVE);else if(finalFile.length()!=count)return -1;
            boolean inserted=Inbox.insertMedia(d,hash,count,name,frame?1:0,now);return inserted?1:0;
        }finally{if(tmp.exists())tmp.delete();}
    }
}
