package app.likerx.local;

import android.app.job.*;
import android.content.*;
import android.database.Cursor;
import android.database.sqlite.*;
import android.net.Uri;
import android.webkit.JavascriptInterface;
import java.nio.*;
import java.util.*;
import java.util.concurrent.*;
import org.json.*;
import lab.likerx.tok.LocalEncoder;

// Durable SQLite checkpoints following Dot's p2-android-real-queue.
// The row remains runnable until its output and next phase commit together.
public final class AnalysisJob extends JobService {
  private static final int JOB=12012;
  private static final ExecutorService work=Executors.newSingleThreadExecutor();
  private static final ExecutorService index=Executors.newSingleThreadExecutor();
  private static Store shared;
  static synchronized Store store(Context c){
    if(shared==null)shared=new Store(c.getApplicationContext());
    return shared;
  }
  private Future<?> running;
  public boolean onStartJob(JobParameters params){
    running=work.submit(()->{
      Store s=store(this);
      boolean retry=true;
      try{
        long deadline=android.os.SystemClock.elapsedRealtime()+210000;
        while(!s.paused()&&!Thread.currentThread().isInterrupted()&&android.os.SystemClock.elapsedRealtime()<deadline){
          if(!s.step())break;
        }
        retry=!s.paused()&&s.remaining();
      }catch(Exception|LinkageError failure){s.note("Ошибка очереди · "+failure.getClass().getSimpleName());}
      if(!Thread.currentThread().isInterrupted())jobFinished(params,retry);
    });
    return true;
  }
  public boolean onStopJob(JobParameters p){if(running!=null)running.cancel(true);return !store(this).paused();}

  static final class Store extends SQLiteOpenHelper {
    final Context app;
    final SharedPreferences prefs;
    final LocalAnalysis ai;
    final GrantStore grants;
    volatile String message="";
    Store(Context c){
      super(c,"analysis12.db",null,1);app=c;ai=new LocalAnalysis(c);grants=new GrantStore(c);
      prefs=c.getSharedPreferences("processing12",MODE_PRIVATE);
    }
    public void onCreate(SQLiteDatabase d){
      d.execSQL("CREATE TABLE task(id TEXT PRIMARY KEY, rev TEXT, caption TEXT, phase INTEGER, payload TEXT, vec BLOB, token TEXT, changed INTEGER DEFAULT 0)");
    }
    public void onUpgrade(SQLiteDatabase d,int old,int next){throw new IllegalStateException();}
    void note(String s){message=s;}
    boolean paused(){return prefs.getBoolean("paused",false);}
    boolean remaining(){return android.database.DatabaseUtils.longForQuery(getReadableDatabase(),"SELECT count(*) FROM task WHERE phase<3",null)>0;}
    void kick(){
      if(paused()||!remaining())return;
      JobScheduler js=app.getSystemService(JobScheduler.class);
      if(js.getPendingJob(JOB)==null){
        JobInfo j=new JobInfo.Builder(JOB,new ComponentName(app,AnalysisJob.class))
          .setMinimumLatency(1).setPersisted(true).setRequiresBatteryNotLow(true)
          .setBackoffCriteria(15000,JobInfo.BACKOFF_POLICY_LINEAR).build();
        if(js.schedule(j)!=JobScheduler.RESULT_SUCCESS)note("Android отложил запуск");
      }
    }
    void submit(String id,String text,boolean force)throws Exception{
      if(!Publication.valid(id))return;
      String version=grants.revision(id);
      SQLiteDatabase d=getWritableDatabase();
      d.beginTransaction();
      try(Cursor c=d.rawQuery("SELECT rev,caption,phase FROM task WHERE id=?",new String[]{id})){
        boolean old=c.moveToFirst();
        if(text==null)text=old?c.getString(1):"";
        text=LocalAnalysis.clean(text,1400);
        if(version.isEmpty()&&text.isEmpty()&&!old){
          if(force)throw new IllegalStateException("Missing analysis source");
          return;
        }
        if(!old||force||!version.equals(c.getString(0))){
          d.execSQL("INSERT OR REPLACE INTO task(id,rev,caption,phase,payload,token) VALUES(?,?,?,?,?,?)",
            new Object[]{id,version,text,version.isEmpty()?2:0,"{}",UUID.randomUUID().toString()});
        }else if(!text.equals(c.getString(1))){
          d.execSQL("UPDATE task SET caption=?, phase=min(phase,2),vec=NULL,changed=1,token=? WHERE id=?",new Object[]{text,UUID.randomUUID().toString(),id});
        }
        d.setTransactionSuccessful();
      }finally{d.endTransaction();}
    }
    void bind(String id){
      index.execute(()->{try{submit(id,null,true);kick();}catch(Exception e){note("Ошибка регистрации файла");}});
    }
    boolean step()throws Exception{
      SQLiteDatabase d=getWritableDatabase();
      String id,caption,token;int phase;JSONObject data;
      try(Cursor c=d.rawQuery("SELECT id,caption,phase,payload,token FROM task WHERE phase<3 ORDER BY phase,rowid LIMIT 1",null)){
        if(!c.moveToFirst())return false;
        id=c.getString(0);caption=c.getString(1);phase=c.getInt(2);data=new JSONObject(c.getString(3));token=c.getString(4);
      }
      byte[] vector=null;
      try{
        if(phase==0){
          String uri=grants.video(id);
          if(uri==null)throw new java.io.IOException();
          ai.preview(Uri.parse(uri),data);
          if(!data.has("cover"))data.put("frameError","Нет доступного кадра");
        }else if(phase==1){
          Uri uri=Uri.parse(grants.video(id));
          try{data.put("ocr",ai.ocr(uri,data.optInt("duration",1))).put("filtered",true);}
          catch(Exception|LinkageError err){data.put("ocrError",err.getClass().getSimpleName());}
          if(data.optBoolean("audio")&&!paused()&&!Thread.currentThread().isInterrupted()){
            try{data.put("speech",ai.speech(uri));}
            catch(Exception|LinkageError err){data.put("speechError",err.getClass().getSimpleName());}
          }
        }else{
          data.remove("vectorError");
          String text=caption+" "+data.optString("title")+" "+data.optString("ocr")+" "+data.optString("speech");
          if(!LocalEncoder.evidence(text).isEmpty()){
            float[] values=ai.vector(text);
            ByteBuffer b=ByteBuffer.allocate(384*4);
            for(float v:values)b.putFloat(v);
            vector=b.array();
          }
        }
      }catch(Exception|LinkageError err){
        if(phase==0){data.put("local",false).put("fileError",err.getClass().getSimpleName());phase=1;}
        else data.put(phase==2?"vectorError":"analysisError",err.getClass().getSimpleName());
      }
      if(paused()||Thread.currentThread().isInterrupted())return false;
      d.execSQL("UPDATE task SET phase=?,payload=?,vec=?,token=?,changed=1 WHERE id=? AND token=?",
        new Object[]{phase+1,data.toString(),vector,UUID.randomUUID().toString(),id,token});
      return true;
    }
    JSONArray search(String text)throws Exception{
      JSONArray out=new JSONArray();
      if(LocalEncoder.evidence(text).isEmpty())return out;
      float[] q=ai.vector(text),v=new float[384];
      Map<String,Double> scores=new HashMap<>();
      try(Cursor c=getReadableDatabase().rawQuery("SELECT id,vec FROM task WHERE vec IS NOT NULL",null)){
        while(c.moveToNext()){
          ByteBuffer.wrap(c.getBlob(1)).asFloatBuffer().get(v);
          double score=LocalEncoder.cosine(q,v);
          if(score>=.36)scores.put(c.getString(0),score);
        }
      }
      List<String> ids=new ArrayList<>(scores.keySet());
      ids.sort((a,b)->Double.compare(scores.get(b),scores.get(a)));
      for(int i=0;i<Math.min(30,ids.size());i++)out.put(ids.get(i));
      return out;
    }
  }

  public static final class Bridge {
    private final Store s;
    private final LibraryActivity host;
    private volatile int latest;
    Bridge(LibraryActivity h){host=h;s=store(h);}
    @JavascriptInterface public void seed(String json){
      index.execute(()->{
        try{
          JSONArray list=new JSONArray(json);
          for(int i=0;i<list.length();i++){
            JSONArray row=list.getJSONArray(i);
            String id=row.getString(0),caption=row.optString(1);
            if(!caption.isEmpty()||s.grants.has("video_"+id)||s.grants.has("auto_"+id))
              s.submit(id,caption,false);
          }
          s.kick();
        }catch(Exception e){s.note("Ошибка индексации · "+e.getClass().getSimpleName());}
      });
    }
    @JavascriptInterface public void start(){
      pause(false);
      // Drain work immediately in the foreground on the same serialized worker.
      // JobScheduler remains responsible for unattended continuation.
      index.execute(()->work.execute(()->{
        try{
          while(!host.isDestroyed()&&!host.isFinishing()&&host.visible
              &&!s.paused()&&!Thread.currentThread().isInterrupted()&&s.step()){}
        }catch(Exception|LinkageError e){s.note("Ошибка анализа · "+e.getClass().getSimpleName());}
        finally{s.kick();}
      }));
    }
    @JavascriptInterface public void retry(String id){
      if(!Publication.valid(id))return;
      index.execute(()->{
        try{
          s.submit(id,null,true);
          host.retryResult(id,true);
        }catch(Exception e){
          s.note("Ошибка регистрации повтора");
          host.retryResult(id,false);
        }
      });
    }
    @JavascriptInterface public void pause(boolean flag){
      s.prefs.edit().putBoolean("paused",flag).commit();
      if(flag)s.app.getSystemService(JobScheduler.class).cancel(JOB);
      else{s.note("");s.kick();}
    }
    @JavascriptInterface public String poll(){
      try{
        JSONObject state=new JSONObject().put("paused",s.paused()).put("note",s.message);
        SQLiteDatabase d=s.getReadableDatabase();
        try(Cursor c=d.rawQuery("SELECT count(*),sum(phase=3),count(vec) FROM task",null)){
          c.moveToFirst();state.put("total",c.getInt(0)).put("done",c.getInt(1)).put("vectors",c.getInt(2));
        }
        JSONArray list=new JSONArray();
        try(Cursor c=d.rawQuery("SELECT id,token,payload,phase,vec IS NOT NULL FROM task WHERE changed=1 LIMIT 8",null)){
          while(c.moveToNext())list.put(new JSONObject(c.getString(2)).put("id",c.getString(0)).put("token",c.getString(1)).put("phase",c.getInt(3)).put("indexed",c.getInt(4)!=0));
        }
        return state.put("rows",list).toString();
      }catch(Exception e){return "null";}
    }
    @JavascriptInterface public void ack(String token){
      s.getWritableDatabase().execSQL("UPDATE task SET changed=0 WHERE token=?",new Object[]{token});
    }
    @JavascriptInterface public void query(String text,int ticket){
      latest=ticket;
      index.execute(()->{
        if(latest!=ticket)return;
        String answer;
        try{answer=s.search(LocalAnalysis.clean(text,250)).toString();}
        catch(Exception|LinkageError e){answer="null";s.note("MiniLM · "+e.getClass().getSimpleName());}
        if(ticket==latest)host.searchReply(ticket,answer);
      });
    }
  }
}
