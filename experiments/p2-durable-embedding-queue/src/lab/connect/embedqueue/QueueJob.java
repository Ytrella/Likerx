package lab.connect.embedqueue;import android.app.job.*;import android.os.*;import java.util.concurrent.atomic.AtomicBoolean;
public final class QueueJob extends JobService{
 AtomicBoolean active;final Handler ui=new Handler(Looper.getMainLooper());
 @Override public boolean onStartJob(JobParameters p){if(active!=null)active.set(true);final AtomicBoolean tok=new AtomicBoolean(false);active=tok;Queue.SERIAL.execute(()->{try{Queue.run(getApplicationContext(),true,tok,new FixtureEncoder());}finally{ui.post(()->{if(active==tok&&!tok.get()){active=null;jobFinished(p,false);}});}});return true;}
 @Override public boolean onStopJob(JobParameters p){if(active!=null){active.set(true);active=null;}return false;}
 @Override public void onDestroy(){if(active!=null){active.set(true);active=null;}super.onDestroy();}
}
