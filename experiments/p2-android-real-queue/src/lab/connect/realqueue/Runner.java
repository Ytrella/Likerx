package lab.connect.realqueue;
import android.content.*;import android.os.*;import java.io.*;import java.util.*;import java.util.concurrent.atomic.*;
final class Runner {
 static final AtomicBoolean BUSY=new AtomicBoolean();
 static final class Env {
  int t=-1,p=-1,temp=-10000;boolean saver=true,low=true,charging,plug=true;long charge=-1,energy=-1;
  Env(Context c){try{PowerManager pm=c.getSystemService(PowerManager.class);BatteryManager bm=c.getSystemService(BatteryManager.class);t=pm.getCurrentThermalStatus();saver=pm.isPowerSaveMode();charging=bm.isCharging();long q=bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER);charge=q>0?q:-1;q=bm.getLongProperty(BatteryManager.BATTERY_PROPERTY_ENERGY_COUNTER);energy=q>0?q:-1;Intent b=c.registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));if(b!=null){int level=b.getIntExtra(BatteryManager.EXTRA_LEVEL,-1),scale=b.getIntExtra(BatteryManager.EXTRA_SCALE,-1);p=level>=0&&scale>0&&level<=scale?(int)((long)level*100/scale):-1;low=b.getBooleanExtra(BatteryManager.EXTRA_BATTERY_LOW,p<25);plug=b.getIntExtra(BatteryManager.EXTRA_PLUGGED,-1)!=0;temp=b.getIntExtra(BatteryManager.EXTRA_TEMPERATURE,-10000);}}catch(RuntimeException e){p=-1;}}
  int gate(int peak,int mode){return Core.gate(t<0?-1:Math.max(peak,t),p,low,saver,charging,plug,mode);}
 }
 final Context c;final Store s;final int mode;final AtomicBoolean cancel;final AtomicInteger peak=new AtomicInteger(-1);final PowerManager.OnThermalStatusChangedListener listener=value->peak.accumulateAndGet(value,Math::max);
 Env first,last;boolean anyPlug;int maxTemp=-10000;long epoch,id,setupStart,started,setupMs,encodeNanos;
 Runner(Context c,int mode,AtomicBoolean t){this.c=c.getApplicationContext();this.s=Store.get(c);this.mode=mode;cancel=t;}
 Env read(){Env e=new Env(c);peak.accumulateAndGet(e.t,Math::max);return e;}
 int stop(Env e){if(cancel.get())return 8;if(s.cfg("epoch")!=epoch)return 9;return e.gate(peak.get(),mode);}
 void observe(Env e){last=e;anyPlug|=e.plug;maxTemp=Math.max(maxTemp,e.temp);}
 void write(int code){ContentValues cv=new ContentValues();cv.put("code",code);cv.put("setup_ms",started==0?SystemClock.elapsedRealtime()-setupStart:setupMs);cv.put("wall_ms",started==0?0:SystemClock.elapsedRealtime()-started);cv.put("encode_ms",encodeNanos/1000000L);cv.put("peak_thermal",peak.get());if(first!=null){cv.put("batt0",first.p);cv.put("batt1",last.p);cv.put("temp0",first.temp);cv.put("temp1",last.temp);cv.put("peak_battery_temp",maxTemp);cv.put("plug_seen",anyPlug?1:0);cv.put("charge0",first.charge);cv.put("charge1",last.charge);cv.put("charge_delta_uah",Core.delta(first.charge,last.charge,anyPlug));cv.put("energy_delta_nwh",Core.delta(first.energy,last.energy,anyPlug));}s.metrics(id,cv);}
 int execute(){if(cancel.get())return 8;if(s.cfg("consent")!=1||mode==Core.JOB&&s.cfg("bg")!=1)return 2;epoch=s.cfg("epoch");id=s.newRun(mode);setupStart=SystemClock.elapsedRealtime();PowerManager pm=c.getSystemService(PowerManager.class);boolean registered=false;int code=14;
  try{pm.addThermalStatusListener(listener);registered=true;code=work();}
  catch(InterruptedIOException ex){code=stop(read());if(code==0)code=8;}
  catch(FileNotFoundException ex){code=16;}catch(IOException ex){code=16;}
  catch(UnsupportedOperationException ex){code=15;}catch(Exception|LinkageError|OutOfMemoryError ex){code=14;}
  finally{if(registered)try{pm.removeThermalStatusListener(listener);}catch(RuntimeException ignored){}if(first!=null)observe(read());write(code);
   if((code==10||code==14||code==15||code==16||code==17||code==11)&&s.cfg("bg")==1)s.bg(false);}
  return code;
 }
 int work()throws Exception{
  if(!NativeRun.pageOK())return 15;int reason=stop(read());if(reason!=0)return reason;if(c.getFilesDir().getUsableSpace()<80L*1024*1024)return 17;
  // Idle/work share identical session initialization and model hash verification outside their timed window.
  final long[] nextCheck={0};final boolean[] interrupted={false};Core.Stop setupStop=()->{if(interrupted[0]||cancel.get()||peak.get()>=2)return true;long now=SystemClock.elapsedRealtime();if(now>=nextCheck[0]){nextCheck[0]=now+400;interrupted[0]=stop(read())!=0;}return interrupted[0];};
  try(NativeRun n=NativeRun.open(c,setupStop)){first=read();observe(first);reason=stop(first);if(reason!=0)return reason;started=SystemClock.elapsedRealtime();setupMs=started-setupStart;write(0);long nextStats=started+5000,deadline=started+(mode==Core.JOB?Core.JOB_MS:mode==Core.SMOKE?30000L:Core.TRIAL_MS);int batches=0;
   for(;;){Env before=read();observe(before);reason=stop(before);if(reason!=0)return reason;
    long now=SystemClock.elapsedRealtime();if(now>=deadline)return 13;if(now>=nextStats){write(0);nextStats=now+5000;if(c.getFilesDir().getUsableSpace()<80L*1024*1024)return 17;}
    if(mode==Core.IDLE){Thread.sleep(Math.min(1000L,Math.max(1,deadline-now)));continue;}
    ArrayList<Store.Row> rows=s.next(epoch);if(rows.isEmpty())return 11;String[] input=new String[rows.size()];for(int i=0;i<input.length;i++)input[i]=Core.text(rows.get(i).slot,rows.get(i).rev);
    for(String value:input)if(!Core.admit(value))return 10;long t=SystemClock.elapsedRealtimeNanos();float[][] v=n.enc.encode(input);encodeNanos+=SystemClock.elapsedRealtimeNanos()-t;
    if(v.length!=rows.size())return 10;byte[][] packed=new byte[v.length][];for(int i=0;i<v.length;i++){packed[i]=Core.pack(v[i]);if(packed[i]==null)return 10;}
    Env after=read();observe(after);reason=stop(after);if(reason!=0)return reason;if(!s.commit(rows,packed,id,()->cancel.get()||peak.get()>=2))return cancel.get()?8:peak.get()>=2?5:9;
    if(++batches>=1&&mode==Core.SMOKE)return 12;
   }
  }
 }
}
