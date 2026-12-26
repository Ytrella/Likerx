package app.likerx.local;

import android.app.ActivityManager;
import android.app.ApplicationExitInfo;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.SystemClock;
import android.webkit.JavascriptInterface;

// Keep only stages, OS reason codes and stack locations. No messages, file names,
// URI, thread names, user text, publication IDs, raw tombstones or ANR traces.
public final class PlaybackTrace {
  private static SharedPreferences prefs;
  private static volatile boolean active;
  private static long start;
  private static String version="?";
  PlaybackTrace(Context c){
    synchronized(PlaybackTrace.class){
      if(prefs!=null)return;
      prefs=c.getSharedPreferences("playbackDiagnostic",Context.MODE_PRIVATE);
      try{version=c.getPackageManager().getPackageInfo(c.getPackageName(),0).versionName;}
      catch(Exception ignored){}
      // A native fault or OS kill may never reach the Java handler.
      if(prefs.getBoolean("unfinished",false)){
        String prior=prefs.getString("current","");
        long since=prefs.getLong("started",0);
        int pid=prefs.getInt("pid",0);
        String code="Завершение не записано. Причина неизвестна.";
        if(Build.VERSION.SDK_INT>=30&&pid>0&&since>0){
          try{
            ActivityManager am=c.getSystemService(ActivityManager.class);
            for(ApplicationExitInfo info:am.getHistoricalProcessExitReasons(c.getPackageName(),pid,4)){
              if(info.getTimestamp()<since||!c.getPackageName().equals(info.getProcessName()))continue;
              code="Android exit reason="+info.getReason()+" status="+info.getStatus();
              break;
            }
          }catch(RuntimeException ignored){}
        }
        prefs.edit().putString("interrupted",prior+"\n"+code).putBoolean("unfinished",false).commit();
      }
      Thread.UncaughtExceptionHandler previous=Thread.getDefaultUncaughtExceptionHandler();
      if(previous!=null)Thread.setDefaultUncaughtExceptionHandler((thread,error)->{
        try{if(active)failure(error);}finally{previous.uncaughtException(thread,error);}
      });
    }
  }
  static synchronized void begin(){
    start=SystemClock.elapsedRealtime();
    long attempt=prefs.getLong("attempt",0)+1;
    active=true;
    prefs.edit().putLong("attempt",attempt).putBoolean("unfinished",true)
      .putLong("started",System.currentTimeMillis()).putInt("pid",android.os.Process.myPid())
      .putString("current","№"+attempt+" / "+version+" / API "+Build.VERSION.SDK_INT+" / "+Build.SUPPORTED_ABIS[0]).commit();
  }
  static synchronized void stage(String stage){
    if(!active)return;
    String current=prefs.getString("current","");
    if(current.length()<2048)prefs.edit().putString("current",current+"\n+"+(SystemClock.elapsedRealtime()-start)+" ms "+stage).commit();
  }
  static synchronized void failure(Throwable t){
    StringBuilder s=new StringBuilder();
    for(int i=0;t!=null&&i<8;i++,t=t.getCause()){
      s.append(i==0?"\n":"\nCaused by ").append(t.getClass().getName());
      int count=0;
      for(StackTraceElement f:t.getStackTrace()){
        if(++count>24)break;
        s.append('\n').append(f.getClassName()).append('.').append(f.getMethodName()).append('#').append(f.getLineNumber());
      }
    }
    prefs.edit().putString("failure",prefs.getString("current","")+s).commit();
  }
  static synchronized void finish(){
    active=false;
    prefs.edit().putBoolean("unfinished",false).commit();
  }
  @JavascriptInterface public String report(){
    String last=prefs.getString("failure","");
    String crash=prefs.getString("interrupted","");
    return prefs.getString("current","Запусков пока нет")+
      (crash.isEmpty()?"":"\nПоследний прерванный просмотр\n"+crash)+
      (last.isEmpty()?"\nОшибок Java не записано":"\nПоследняя ошибка Java\n"+last);
  }
}
