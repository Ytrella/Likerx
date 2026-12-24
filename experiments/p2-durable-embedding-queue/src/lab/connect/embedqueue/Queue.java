package lab.connect.embedqueue;
import android.app.job.*;import android.content.*;import android.database.Cursor;import android.database.sqlite.*;import android.os.*;import java.io.*;import java.util.*;import java.util.concurrent.*;import java.util.concurrent.atomic.*;import org.json.JSONObject;

/** Fixture-only dispatch/guard. All input text is generated from a synthetic slot and revision. */
final class Queue {
 static final int JOB=8274,BATCH=4,MAX_RECORDS=16;static final long BUDGET=15000L;static final Object LOCK=new Object();static final ExecutorService SERIAL=Executors.newSingleThreadExecutor();static DB dbh;
 static final class DB extends SQLiteOpenHelper{
  final Properties sql=new Properties();DB(Context c){super(c,"queue-lab",null,1);try(InputStream f=c.getAssets().open("queue.properties")){sql.load(f);}catch(IOException e){throw new IllegalStateException("missing schema");}setWriteAheadLoggingEnabled(true);}
  String q(String k){String s=sql.getProperty(k);if(s==null)throw new IllegalStateException("missing statement");return s;}
  public void onCreate(SQLiteDatabase d){for(String k:new String[]{"create_cfg","seed_cfg","create_items","create_vec","create_dirty_ix","on_rev","on_engine"})d.execSQL(q(k));}
  public void onUpgrade(SQLiteDatabase d,int old,int next){throw new IllegalStateException("unknown version");}
 }
 static DB handle(Context c){synchronized(LOCK){if(dbh==null)dbh=new DB(c.getApplicationContext());return dbh;}}
 static long num(SQLiteDatabase d,String sql){try(Cursor q=d.rawQuery(sql,null)){q.moveToFirst();return q.getLong(0);}}
 static JobScheduler js(Context c){return c.getSystemService(JobScheduler.class);}
 static String seed(Context c){synchronized(LOCK){SQLiteDatabase d=handle(c).getWritableDatabase();if(num(d,"SELECT consent FROM cfg")!=0)return "Набор уже создан. Данные сохранены.";d.beginTransaction();try{d.execSQL("UPDATE cfg SET consent=1,paused=0,bg=0,epoch=epoch+1");for(int i=0;i<96;i++)d.execSQL("INSERT OR IGNORE INTO item(slot,rev) VALUES(?,1)",new Object[]{i});d.setTransactionSuccessful();}finally{d.endTransaction();}return "96 числовых фикстур, вычисления ещё не запущены";}}
 static String pause(Context c,boolean on){synchronized(LOCK){SQLiteDatabase d=handle(c).getWritableDatabase();if(num(d,"SELECT consent FROM cfg")==0)return "Сначала включи тест";d.execSQL(on?"UPDATE cfg SET paused=1,bg=0,epoch=epoch+1":"UPDATE cfg SET paused=0,epoch=epoch+1");if(on)js(c).cancel(JOB);return on?"Пауза, фон отменён. Checkpoint сохранён.":"Можно обработать следующий фрагмент. Фон не включался.";}}
 static String background(Context c,boolean active){synchronized(LOCK){SQLiteDatabase d=handle(c).getWritableDatabase();if(!active){d.execSQL("UPDATE cfg SET bg=0,epoch=epoch+1");js(c).cancel(JOB);return "Фон выключен";}if(num(d,"SELECT consent*(1-paused) FROM cfg")!=1)return "Нужен включённый тест без паузы";if(num(d,handle(c).q("fresh"))==num(d,"SELECT COUNT(*) FROM item"))return "Очередь уже обработана";if(num(d,"SELECT bg FROM cfg")==1&&js(c).getPendingJob(JOB)!=null)return "Это задание уже запланировано";JobInfo j=new JobInfo.Builder(JOB,new ComponentName(c,QueueJob.class)).setRequiresBatteryNotLow(true).setRequiresCharging(true).setPeriodic(15*60*1000L).setPersisted(true).build();
  try{if(js(c).schedule(j)!=JobScheduler.RESULT_SUCCESS)return "ОС не приняла job";d.execSQL("UPDATE cfg SET bg=1");return "Планировщик принял job; фактический запуск ещё не доказан.";}catch(RuntimeException x){return "Планировщик недоступен";}}}
 static void clear(Context c){synchronized(LOCK){js(c).cancel(JOB);DB h=handle(c);SQLiteDatabase d=h.getWritableDatabase();long e=num(d,"SELECT epoch FROM cfg");d.beginTransaction();try{d.execSQL("DELETE FROM vec");d.execSQL("DELETE FROM item");d.execSQL("DELETE FROM cfg");d.execSQL(h.q("seed_cfg"));d.execSQL("UPDATE cfg SET epoch=?",new Object[]{e+1});d.setTransactionSuccessful();}finally{d.endTransaction();}}}
 static final class Env{int t=-1,pct=-1,temp=-10000;boolean low=true,saver=true,charging,plug=true;long energy=-1,charge=-1;
  Env(Context c){try{PowerManager pm=c.getSystemService(PowerManager.class);BatteryManager bm=c.getSystemService(BatteryManager.class);t=pm.getCurrentThermalStatus();saver=pm.isPowerSaveMode();charging=bm.isCharging();energy=bm.getLongProperty(BatteryManager.BATTERY_PROPERTY_ENERGY_COUNTER);int uc=bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER);if(uc>0)charge=uc;Intent b=c.registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));if(b!=null){temp=b.getIntExtra(BatteryManager.EXTRA_TEMPERATURE,-10000);int level=b.getIntExtra(BatteryManager.EXTRA_LEVEL,-1),scale=b.getIntExtra(BatteryManager.EXTRA_SCALE,-1);if(level>=0&&scale>0&&level<=scale)pct=(int)((long)level*100/scale);low=b.getBooleanExtra(BatteryManager.EXTRA_BATTERY_LOW,false);plug=b.getIntExtra(BatteryManager.EXTRA_PLUGGED,-1)!=0;}}catch(RuntimeException invalid){pct=-1;}}
 }
 static final class Row{final int slot,rev;final long epoch;final String engine;Row(Cursor c){slot=c.getInt(0);rev=c.getInt(1);engine=c.getString(2);epoch=c.getLong(3);}String[] args(){return new String[]{Integer.toString(slot),Integer.toString(rev),engine,Long.toString(epoch)};}}
 static ArrayList<Row> next(DB h,SQLiteDatabase d){ArrayList<Row> rows=new ArrayList<>();try(Cursor q=d.rawQuery(h.q("next"),new String[]{Integer.toString(BATCH)})){while(q.moveToNext())rows.add(new Row(q));}return rows;}
 static int run(Context c,boolean job,AtomicBoolean cancel,Encoder encoder){
  final DB h=handle(c);final SQLiteDatabase d=h.getWritableDatabase();final long generation;
  synchronized(LOCK){if(num(d,"SELECT consent FROM cfg")==0)return 1;if(num(d,"SELECT paused FROM cfg")!=0||job&&num(d,"SELECT bg FROM cfg")==0)return 2;generation=num(d,"SELECT epoch FROM cfg");}
  final PowerManager pm=c.getSystemService(PowerManager.class);AtomicInteger thermal=new AtomicInteger(-1);
  PowerManager.OnThermalStatusChangedListener listener=status->thermal.accumulateAndGet(status,Math::max);boolean registered=false;
  final long begin=SystemClock.elapsedRealtime(),cpu=SystemClock.currentThreadTimeMillis();Env first=new Env(c);boolean anyPlug=first.plug;int maxTemp=first.temp,code=6,processed=0;
  try{pm.addThermalStatusListener(listener);registered=true;
   while(processed<MAX_RECORDS){if(cancel.get()){code=8;break;}if(SystemClock.elapsedRealtime()-begin>=BUDGET){code=13;break;}
    Env e=new Env(c);anyPlug|=e.plug;maxTemp=Math.max(maxTemp,e.temp);thermal.accumulateAndGet(e.t,Math::max);code=gate(e,thermal.get(),job);if(code!=0)break;
    ArrayList<Row> rows;synchronized(LOCK){if(num(d,"SELECT epoch FROM cfg")!=generation){code=9;break;}rows=next(h,d);}if(rows.isEmpty()){code=11;break;}
    if(!encoder.fingerprint().equals(rows.get(0).engine)){code=10;break;}
    String[] inputs=new String[rows.size()];for(int i=0;i<inputs.length;i++)inputs[i]="local-fixture-"+rows.get(i).slot+"-r"+rows.get(i).rev;
    float[][] out=encoder.encode(inputs);if(out==null||out.length!=rows.size()){code=10;break;}byte[][] packed=new byte[rows.size()][];
    boolean good=true;for(int i=0;i<out.length;i++){packed[i]=Rules.pack(out[i]);if(packed[i]==null)good=false;}if(!good){code=10;break;}
    if(cancel.get()){code=8;break;}Env after=new Env(c);anyPlug|=after.plug;maxTemp=Math.max(maxTemp,after.temp);thermal.accumulateAndGet(after.t,Math::max);code=gate(after,thermal.get(),job);if(code!=0)break;
    // Do not starve slow encoders: a complete safe batch may commit past the soft budget.
    synchronized(LOCK){if(cancel.get()){code=8;break;}d.beginTransaction();try{
     boolean stale=false;for(Row row:rows)try(Cursor valid=d.rawQuery(h.q("valid"),row.args())){if(!valid.moveToFirst())stale=true;}
     if(stale){code=9;break;}int added=0;
     for(int i=0;i<rows.size();i++){Row r=rows.get(i);d.execSQL(h.q("put"),new Object[]{packed[i],r.slot,r.rev,r.engine,r.epoch});if(num(d,"SELECT changes()")!=0){added++;d.execSQL(h.q("prune"),new Object[]{r.slot,r.rev,r.engine});}d.execSQL(h.q("ack"),r.args());}
     if(added>0)d.execSQL(h.q("checkpoint"),new Object[]{added});if(cancel.get()){code=8;break;}if(thermal.get()>=2){code=5;break;}d.setTransactionSuccessful();processed+=rows.size();
    }finally{d.endTransaction();}}code=12;
   }
  }catch(Exception failure){code=14;}
  finally{if(registered)try{pm.removeThermalStatusListener(listener);}catch(RuntimeException ignored){}}
  Env last=new Env(c);thermal.accumulateAndGet(last.t,Math::max);long elapsed=SystemClock.elapsedRealtime()-begin, currentCpu=SystemClock.currentThreadTimeMillis()-cpu;
  long energy=Rules.energy(first.energy,last.energy,anyPlug,last.plug);long chargeDelta=Rules.energy(first.charge,last.charge,anyPlug,last.plug);maxTemp=Math.max(maxTemp,last.temp);
  synchronized(LOCK){if(num(d,"SELECT epoch FROM cfg")==generation){
   d.execSQL(job?"UPDATE cfg SET jobs=jobs+1,lastcode=?,lastms=?,lastcpu=?,peakthermal=?,batt0=?,batt1=?,energy=?,charge0=?,charge1=?,chargeDelta=?,temp0=?,temp1=?,maxbtemp=?,plugseen=?":"UPDATE cfg SET manual=manual+1,lastcode=?,lastms=?,lastcpu=?,peakthermal=?,batt0=?,batt1=?,energy=?,charge0=?,charge1=?,chargeDelta=?,temp0=?,temp1=?,maxbtemp=?,plugseen=?",new Object[]{code,elapsed,currentCpu,thermal.get(),first.pct,last.pct,energy,first.charge,last.charge,chargeDelta,first.temp,last.temp,maxTemp,anyPlug||last.plug?1:0});
   if(code==10||code==14){d.execSQL("UPDATE cfg SET paused=1,bg=0,epoch=epoch+1");js(c).cancel(JOB);}
   else if(num(d,"SELECT bg FROM cfg")==1&&num(d,h.q("fresh"))==num(d,"SELECT COUNT(*) FROM item")){d.execSQL("UPDATE cfg SET bg=0");js(c).cancel(JOB);}
  }}return code;
 }
 static int gate(Env e,int peak,boolean job){return Rules.gate(e.t<0?-1:Math.max(e.t,peak),e.pct,e.low,e.saver,e.charging,job);}
 static TreeMap<String,Long> report(Context c){synchronized(LOCK){DB h=handle(c);SQLiteDatabase d=h.getReadableDatabase();TreeMap<String,Long> a=new TreeMap<>();a.put("schema",1L);a.put("fixture_only",1L);
  a.put("records",num(d,"SELECT COUNT(*) FROM item"));a.put("done",num(d,h.q("fresh")));a.put("pending_job",js(c).getPendingJob(JOB)==null?0L:1L);
  String[] keys={"consent","paused","bg","checkpoints","effects","manual","jobs","lastcode","lastms","lastcpu","peakthermal","batt0","batt1","energy","charge0","charge1","chargeDelta","temp0","temp1","maxbtemp","plugseen"};try(Cursor row=d.query("cfg",keys,null,null,null,null,null)){row.moveToFirst();for(int i=0;i<keys.length;i++)a.put(keys[i],row.getLong(i));}return a;}}
 static String json(Context c){return new JSONObject(report(c)).toString();}
}
