package app.likerx.local;

import android.content.*;
import android.database.Cursor;
import android.database.sqlite.*;
import android.webkit.JavascriptInterface;
import java.util.Collection;
import org.json.*;

// Dot Share Inbox, reduced to a persistent queue. Only the local shell can acknowledge.
final class ShareQueue extends SQLiteOpenHelper {
    ShareQueue(Context context){super(context.getApplicationContext(),"share-inbox.db",null,1);}
    public void onCreate(SQLiteDatabase d){
        d.execSQL("CREATE TABLE entries (seq INTEGER PRIMARY KEY AUTOINCREMENT, k TEXT UNIQUE NOT NULL, url TEXT NOT NULL, received_ms INTEGER NOT NULL)");
    }
    public void onUpgrade(SQLiteDatabase d,int old,int next){throw new IllegalStateException();}
    int enqueue(Collection<LinkKey> links){
        int added=0;
        SQLiteDatabase d=getWritableDatabase();
        d.beginTransaction();
        try{
            for(LinkKey item:links){
                ContentValues v=new ContentValues();
                v.put("k",item.key);v.put("url",item.url);v.put("received_ms",System.currentTimeMillis());
                if(d.insertWithOnConflict("entries",null,v,SQLiteDatabase.CONFLICT_IGNORE)!=-1)added++;
            }
            d.setTransactionSuccessful();
        }finally{d.endTransaction();}
        return added;
    }
    @JavascriptInterface public String peek(){
        try(Cursor c=getReadableDatabase().rawQuery("SELECT seq,url,received_ms FROM entries ORDER BY seq LIMIT 50",null)){
            JSONArray rows=new JSONArray();
            while(c.moveToNext())rows.put(new JSONArray().put(c.getString(0)).put(c.getString(1)).put(c.getLong(2)));
            return rows.toString();
        }catch(Exception e){return "null";}
    }
    // Never delete by URL or a high-water mark. A replay may race a new share.
    @JavascriptInterface public boolean ack(String raw){
        try{
            JSONArray ids=new JSONArray(raw);
            if(ids.length()>50)return false;
            SQLiteDatabase d=getWritableDatabase();
            d.beginTransaction();
            try{
                for(int i=0;i<ids.length();i++)d.delete("entries","seq=?",new String[]{ids.getString(i)});
                d.setTransactionSuccessful();
            }finally{d.endTransaction();}
            return true;
        }catch(Exception e){return false;}
    }
}
