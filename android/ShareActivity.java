package app.likerx.local;

import android.app.Activity;
import android.content.*;
import android.net.Uri;
import android.os.Bundle;
import android.widget.Toast;
import java.util.*;
import java.util.concurrent.Executors;

// Adapted from Dot's p0-share-inbox. Text links only, no file permissions.
public final class ShareActivity extends Activity {
    private static final java.util.concurrent.ExecutorService WORK=Executors.newSingleThreadExecutor();
    private static final int MAX_ITEMS=50;
    static final class Payload{final LinkedHashSet<String> texts=new LinkedHashSet<>();int rejected;}

    @Override protected void onCreate(Bundle state){
        super.onCreate(state);
        Intent in=getIntent();
        if(in==null||!(Intent.ACTION_SEND.equals(in.getAction())||Intent.ACTION_SEND_MULTIPLE.equals(in.getAction()))){finish();return;}
        Payload p=collect(in);
        WORK.execute(()->{
            String result;
            try(ShareQueue box=new ShareQueue(this)){
                Map<String,LinkKey> links=new LinkedHashMap<>();
                for(String raw:p.texts)for(LinkKey lk:LinkKey.scan(raw)){
                    if(links.size()<MAX_ITEMS)links.put(lk.key,lk);
                    else p.rejected++;
                }
                int n=box.enqueue(links.values());
                result=links.isEmpty()?"Ссылка TikTok не найдена":n==0?"Уже во входящих Likerx":"Сохранено во входящих Likerx · "+n;
                if(p.rejected>0)result+=" · часть данных пропущена";
            }catch(Exception e){result="Не удалось записать ссылку в Likerx";}
            final String message=result;
            runOnUiThread(()->{
                Toast.makeText(getApplicationContext(),message,Toast.LENGTH_SHORT).show();
                finish();
            });
        });
    }
    @SuppressWarnings("deprecation") // API 28 and senders using either a string or a list.
    private static Payload collect(Intent i){
        Payload p=new Payload();
        try{
            Bundle b=i.getExtras();
            if(b!=null)add(p,b.get(Intent.EXTRA_TEXT));
        }catch(Exception e){p.rejected++;}
        try{
            ClipData cd=i.getClipData();
            if(cd!=null){
                int size=cd.getItemCount();
                if(size>MAX_ITEMS)p.rejected+=size-MAX_ITEMS;
                for(int idx=0;idx<Math.min(size,MAX_ITEMS);idx++){
                    ClipData.Item it=cd.getItemAt(idx);
                    addOne(p,it.getText());
                    addOne(p,it.getUri());
                }
            }
        }catch(Exception e){p.rejected++;}
        return p;
    }
    private static void add(Payload p,Object o){
        if(o instanceof List<?>){
            List<?> list=(List<?>)o;
            if(list.size()>MAX_ITEMS)p.rejected+=list.size()-MAX_ITEMS;
            for(int i=0;i<Math.min(list.size(),MAX_ITEMS);i++)addOne(p,list.get(i));
        }else addOne(p,o);
    }
    private static void addOne(Payload p,Object o){
        if(!(o instanceof CharSequence||o instanceof Uri))return;
        String s=o.toString();
        if(s.length()>8192||p.texts.size()>=MAX_ITEMS){p.rejected++;return;}
        p.texts.add(s);
    }
}
