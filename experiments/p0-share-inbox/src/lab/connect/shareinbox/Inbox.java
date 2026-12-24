package lab.connect.shareinbox;

import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteOpenHelper;
import java.util.ArrayList;
import java.util.List;

final class Inbox extends SQLiteOpenHelper {
    Inbox(Context c){super(c,"share-inbox.db",null,1);}
    @Override public void onCreate(SQLiteDatabase d){
        d.execSQL("CREATE TABLE entries (k TEXT PRIMARY KEY NOT NULL, kind TEXT NOT NULL, url TEXT, post_id TEXT, state TEXT NOT NULL, received_ms INTEGER NOT NULL, bytes INTEGER, file_name TEXT, decoded_frame INTEGER)");
        d.execSQL("CREATE TABLE receipt (id INTEGER PRIMARY KEY CHECK(id=1), action TEXT NOT NULL, mime TEXT NOT NULL, text_count INTEGER, uri_count INTEGER, new_links INTEGER, new_media INTEGER, duplicates INTEGER, rejected INTEGER, stamp INTEGER)");
    }
    @Override public void onUpgrade(SQLiteDatabase d,int oldVersion,int newVersion){throw new IllegalStateException("No destructive migration");}
    static boolean insertLink(SQLiteDatabase d,LinkKey item,long now){ContentValues v=new ContentValues();v.put("k",item.key);v.put("kind","SHARE_LINK");v.put("url",item.url);v.put("post_id",item.postId);v.put("state",item.state);v.put("received_ms",now);return d.insertWithOnConflict("entries",null,v,SQLiteDatabase.CONFLICT_IGNORE)!=-1;}
    static boolean insertMedia(SQLiteDatabase d,String hash,long size,String file,int frame,long now){ContentValues v=new ContentValues();v.put("k","media:"+hash);v.put("kind","SHARE_MEDIA");v.put("state","MEDIA_UNBOUND");v.put("received_ms",now);v.put("bytes",size);v.put("file_name",file);v.put("decoded_frame",frame);return d.insertWithOnConflict("entries",null,v,SQLiteDatabase.CONFLICT_IGNORE)!=-1;}
    static int count(SQLiteDatabase d,String condition){try(Cursor c=d.rawQuery("SELECT count(*) FROM entries"+condition,null)){return c.moveToFirst()?c.getInt(0):0;}}
    static void receipt(SQLiteDatabase d,ShareActivity.Summary s){ContentValues v=new ContentValues();v.put("id",1);v.put("action",s.action);v.put("mime",s.mime);v.put("text_count",s.texts);v.put("uri_count",s.uris);v.put("new_links",s.links);v.put("new_media",s.media);v.put("duplicates",s.dups);v.put("rejected",s.rejected);v.put("stamp",System.currentTimeMillis());d.insertWithOnConflict("receipt",null,v,SQLiteDatabase.CONFLICT_REPLACE);}
    String summary(){SQLiteDatabase d=getReadableDatabase();String out="Библиотека пробника: "+count(d,"")+"\nСсылки: "+count(d," WHERE kind='SHARE_LINK'")+" (короткие ожидают разрешения: "+count(d," WHERE state='PENDING_SHORT_RESOLUTION'")+")\nЛокальные медиа без привязки: "+count(d," WHERE kind='SHARE_MEDIA'");
        try(Cursor c=d.rawQuery("SELECT action,mime,text_count,uri_count,new_links,new_media,duplicates,rejected,stamp FROM receipt WHERE id=1",null)){if(c.moveToFirst())out+="\n\nПоследний вход: "+c.getString(0)+" / "+c.getString(1)+"\nТекстов: "+c.getInt(2)+", URI: "+c.getInt(3)+"\nНовых ссылок: "+c.getInt(4)+", файлов: "+c.getInt(5)+"\nДубли: "+c.getInt(6)+", пропущено: "+c.getInt(7)+"\nВремя: "+new java.text.SimpleDateFormat("HH:mm:ss",java.util.Locale.ROOT).format(new java.util.Date(c.getLong(8)));else out+="\n\nВходящих системных Share Intent ещё нет.";}
        return out;
    }
    // Minimal private queue access for a later explicit authorized resolver; no network here.
    List<String> pendingLinks(){List<String> out=new ArrayList<>();try(Cursor c=getReadableDatabase().rawQuery("SELECT url FROM entries WHERE kind='SHARE_LINK' ORDER BY received_ms DESC LIMIT 100",null)){while(c.moveToNext())out.add(c.getString(0));}return out;}
}
