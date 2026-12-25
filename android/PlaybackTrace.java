package app.likerx.local;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.webkit.JavascriptInterface;

// Keep only playback stages, exception types and code locations. Never log messages,
// document names, content URIs, publication identifiers, user text or account data.
public final class PlaybackTrace {
  private static SharedPreferences prefs;
  private static volatile boolean active;
  PlaybackTrace(Context c){
    synchronized(PlaybackTrace.class){
      if(prefs!=null)return;
      prefs=c.getSharedPreferences("playbackDiagnostic",Context.MODE_PRIVATE);
      Thread.UncaughtExceptionHandler previous=Thread.getDefaultUncaughtExceptionHandler();
      if(previous!=null)Thread.setDefaultUncaughtExceptionHandler((thread,error)->{
        try{if(active)failure(error);}finally{previous.uncaughtException(thread,error);}
      });
    }
  }
  static synchronized void begin(){
    active=true;
    prefs.edit().putString("current","0.12.1 / API "+Build.VERSION.SDK_INT+" / "+Build.SUPPORTED_ABIS[0]).commit();
  }
  static synchronized void stage(String stage){
    if(!active)return;
    prefs.edit().putString("current",prefs.getString("current","")+"\n"+stage).commit();
  }
  static synchronized void failure(Throwable t){
    StringBuilder s=new StringBuilder();
    for(int i=0;t!=null&&i<4;i++,t=t.getCause()){
      s.append('\n').append(t.getClass().getName());
      int count=0;
      for(StackTraceElement f:t.getStackTrace()){
        if(++count>6)break;
        s.append('\n').append(f.getClassName()).append('.').append(f.getMethodName()).append('#').append(f.getLineNumber());
      }
    }
    prefs.edit().putString("failure",prefs.getString("current","")+s).commit();
  }
  static void finish(){active=false;}
  @JavascriptInterface public String report(){
    String last=prefs.getString("failure","");
    return prefs.getString("current","Запусков пока нет")+(last.isEmpty()?"":"\nПоследняя ошибка\n"+last);
  }
}
