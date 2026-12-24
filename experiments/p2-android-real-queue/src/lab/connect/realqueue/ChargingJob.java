package lab.connect.realqueue;
import android.app.job.*;import android.os.*;import java.util.concurrent.atomic.*;
public final class ChargingJob extends JobService{
 AtomicBoolean current;final Handler ui=new Handler(Looper.getMainLooper());
 @Override public boolean onStartJob(JobParameters p){if(current!=null||!Runner.BUSY.compareAndSet(false,true))return false;final AtomicBoolean t=new AtomicBoolean();current=t;
  new Thread(()->{try{new Runner(getApplicationContext(),Core.JOB,t).execute();}finally{Runner.BUSY.set(false);ui.post(()->{if(current==t){current=null;if(!t.get())jobFinished(p,false);}});}},"ORTCharging").start();return true;}
 @Override public boolean onStopJob(JobParameters p){if(current!=null){current.set(true);current=null;}return false;}
 @Override public void onDestroy(){if(current!=null){current.set(true);current=null;}super.onDestroy();}
}
