package lab.connect.archiveinbox;
import android.app.job.*;import android.os.*;
public final class LabJob extends JobService{
 CancellationSignal active; final Handler ui=new Handler(Looper.getMainLooper());
 @Override public boolean onStartJob(JobParameters p){if(active!=null)active.cancel();final CancellationSignal token=new CancellationSignal();active=token;Inbox.SERIAL.execute(()->{try{Inbox.scan(getApplicationContext(),true,token);}finally{ui.post(()->{if(active==token&&!token.isCanceled()){active=null;jobFinished(p,false);}});}});return true;}
 @Override public boolean onStopJob(JobParameters p){if(active!=null){active.cancel();active=null;}return false;}
 @Override public void onDestroy(){if(active!=null){active.cancel();active=null;}super.onDestroy();}
}
