package lab.likerx.ai;
import android.app.Activity;import android.os.*;import android.content.Intent;import android.net.Uri;
import android.widget.*;import android.view.WindowManager;
import java.io.*;import java.util.*;import java.security.MessageDigest;import org.json.*;
import ai.onnxruntime.*;

public final class LabActivity extends Activity {
 static final int PICK=31;static final long SIZE=118412398;static final String SHA="783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672";
 final Object guard=new Object();volatile boolean cancel;volatile boolean running;boolean foreground;
 TextView status;File model;long[][] ids;float[][] g1,g8;
 @Override public void onCreate(Bundle b){super.onCreate(b);model=new File(getNoBackupFilesDir(),"minilm-arm64.onnx");
  ScrollView sc=new ScrollView(this);LinearLayout box=new LinearLayout(this);box.setOrientation(1);box.setPadding(24,16,24,16);sc.addView(box);setContentView(sc);
  TextView info=new TextView(this);info.setText("Likerx AI Lab 0.1 · без сети\nARM64 MiniLM INT8, 8 фиксированных коротких RU/EN фраз. Проверяется инференс; токенизатор для произвольного текста не входит. Выбери только официальный ONNX-файл (118 412 398 байт); после проверки копия останется в приложении до удаления.");box.addView(info);
  add(box,"1. Выбрать модель",()->pick());add(box,"2. Короткий тест",()->start(false));add(box,"3. Непрерывный тест 120 с",()->start(true));add(box,"Стоп",()->cancel=true);add(box,"Удалить копию модели",()->{if(!running)show(!model.exists()||model.delete()?"Копия удалена":"Не удалось удалить копию");});
  status=new TextView(this);status.setTextIsSelectable(true);box.addView(status);show("ABI: "+Build.SUPPORTED_ABIS[0]+"; Android "+Build.VERSION.RELEASE+"; модель: "+(model.isFile()?"есть":"нет"));
 }
 void add(LinearLayout b,String s,Runnable r){Button x=new Button(this);x.setText(s);x.setOnClickListener(v->r.run());b.addView(x);}
 void show(String s){runOnUiThread(()->{if(!isFinishing()&&!isDestroyed())status.setText(s);});}
 void pick(){if(running)return;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType("*/*");i.addCategory(Intent.CATEGORY_OPENABLE);try{startActivityForResult(i,PICK);}catch(RuntimeException e){show("Выбор документа недоступен");}}
 void work(Runnable r){synchronized(guard){if(running)return;running=true;cancel=false;}getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);new Thread(()->{
  try{r.run();}catch(LinkageError|OutOfMemoryError e){show("Остановка: "+e.getClass().getSimpleName()+". Совместимость/PSS не подтверждены.");}finally{running=false;runOnUiThread(()->{if(!isDestroyed())getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);});}
 },"likerx-bench").start();}
 @Override public void onActivityResult(int req,int res,Intent i){super.onActivityResult(req,res,i);if(req!=PICK||res!=RESULT_OK||i==null||i.getData()==null)return;Uri u=i.getData();
  if(!"content".equals(u.getScheme())){show("Нужен локальный документ");return;}work(()->copyModel(u));}
 void copyModel(Uri u){File tmp=new File(getNoBackupFilesDir(),"staged.tmp");try{show("Проверяю размер и SHA-256…");MessageDigest m=MessageDigest.getInstance("SHA-256");long n=0;
  try(InputStream in=getContentResolver().openInputStream(u);FileOutputStream out=new FileOutputStream(tmp)){if(in==null)throw new IOException();byte[] buf=new byte[65536];int k;while((k=in.read(buf))!=-1){if(cancel)throw new InterruptedIOException();if(k==0)continue;n+=k;if(n>SIZE)throw new IOException();m.update(buf,0,k);out.write(buf,0,k);}out.getFD().sync();}
  StringBuilder h=new StringBuilder();for(byte v:m.digest())h.append(String.format(Locale.ROOT,"%02x",v&255));if(n!=SIZE||!SHA.equals(h.toString()))throw new IOException();
  if(!tmp.renameTo(model))throw new IOException();show("Модель проверена и сохранена. Запусти короткий тест.");
 }catch(Exception e){show("Модель не принята: неверный файл, отмена, нехватка места или потеря доступа.");}finally{if(tmp.exists())tmp.delete();}}
 @Override public void onStart(){super.onStart();foreground=true;}@Override public void onStop(){foreground=false;cancel=true;super.onStop();}
 void check()throws InterruptedIOException{if(cancel||isFinishing()||isDestroyed())throw new InterruptedIOException();}
 static double ms(long ns){return ns/1000000.0;}static long now(){return SystemClock.elapsedRealtimeNanos();}
 static int pss(){Debug.MemoryInfo m=new Debug.MemoryInfo();Debug.getMemoryInfo(m);return m.getTotalPss();}
 static String f(double n){return String.format(Locale.ROOT,"%.2f",n);}
 void fixtures()throws Exception{if(ids!=null)return;StringBuilder s=new StringBuilder();try(BufferedReader r=new BufferedReader(new InputStreamReader(getAssets().open("fixtures.json"),"UTF-8"))){String line;while((line=r.readLine())!=null)s.append(line);}
  JSONObject j=new JSONObject(s.toString());JSONArray a=j.getJSONArray("ids");long[][] v=new long[8][];for(int i=0;i<8;i++){JSONArray l=a.getJSONArray(i);v[i]=new long[l.length()];for(int k=0;k<l.length();k++)v[i][k]=l.getLong(k);}g1=readGold(j.getJSONArray("gold1"));g8=readGold(j.getJSONArray("gold8"));ids=v;}
 float[][] readGold(JSONArray a)throws Exception{float[][] f=new float[8][384];for(int i=0;i<8;i++){JSONArray b=a.getJSONArray(i);if(b.length()!=384)throw new IOException();for(int k=0;k<384;k++)f[i][k]=(float)b.getDouble(k);}return f;}
 float[][] infer(OrtEnvironment env,OrtSession session,int b,int start)throws Exception{int len=0;for(int i=0;i<b;i++)len=Math.max(len,ids[(i+start)%8].length);
  long[][] x=new long[b][len],mask=new long[b][len],seg=new long[b][len];for(int i=0;i<b;i++){long[] r=ids[(i+start)%8];Arrays.fill(x[i],1);System.arraycopy(r,0,x[i],0,r.length);Arrays.fill(mask[i],0,r.length,1);}
  try(OnnxTensor t=OnnxTensor.createTensor(env,x);OnnxTensor m=OnnxTensor.createTensor(env,mask);OnnxTensor z=OnnxTensor.createTensor(env,seg)){
   HashMap<String,OnnxTensor> input=new HashMap<>();input.put("input_ids",t);input.put("attention_mask",m);input.put("token_type_ids",z);
   try(OrtSession.Result result=session.run(input)){float[][][] raw=(float[][][])result.get(0).getValue();if(raw.length!=b)throw new IOException();float[][] v=new float[b][];for(int i=0;i<b;i++)v[i]=Maths.pool(raw[i],mask[i]);return v;}}}
 void start(boolean sustained){if(!model.isFile()||model.length()!=SIZE){show("Сначала выбери точный ARM64 ONNX файл");return;}work(()->{try{bench(sustained);}catch(InterruptedIOException e){show("Тест остановлен. Неполные показатели не используются.");}catch(Exception e){show("Тест не пройден: "+e.getClass().getSimpleName()+". Не считать проверкой совместимости.");}});}
 void bench(boolean sustained)throws Exception{fixtures();check();int pre=pss(),peak=pre;long t=now();OrtEnvironment env=OrtEnvironment.getEnvironment();double envMs=ms(now()-t);
  try(OrtSession.SessionOptions options=new OrtSession.SessionOptions()){options.setInterOpNumThreads(1);options.setIntraOpNumThreads(2);t=now();
   try(OrtSession sess=env.createSession(model.getAbsolutePath(),options)){double load=ms(now()-t);peak=Math.max(peak,pss());
   StringBuilder out=new StringBuilder("Android "+Build.VERSION.RELEASE+", ABI "+Build.SUPPORTED_ABIS[0]+", ORT 1.23.2 CPU/2 threads\nORT init "+f(envMs)+" ms; session load "+f(load)+" ms\n");double parity=1;
   for(int i=0;i<8;i++){check();parity=Math.min(parity,Maths.cosine(infer(env,sess,1,i)[0],g1[i]));}check();float[][] batch=infer(env,sess,8,0);for(int i=0;i<8;i++)parity=Math.min(parity,Maths.cosine(batch[i],g8[i]));
   out.append("Контроль 8×1 и 1×8: min cosine="+String.format(Locale.ROOT,"%.6f",parity)+"\n");
   if(!(parity>=0.99)){show(out+"Остановка: эталон не пройден, оценок скорости нет.");return;}
   for(int b:new int[]{1,8}){double[] ts=new double[16];for(int k=-3;k<16;k++){check();t=now();infer(env,sess,b,b==1?(k+8)%8:0);double dt=ms(now()-t);if(k>=0)ts[k]=dt;if(k%4==0)peak=Math.max(peak,pss());}
    double sum=0;for(double v:ts)sum+=v;out.append("batch"+b+" p50/p95 "+f(Maths.quantile(ts,.5))+"/"+f(Maths.quantile(ts,.95))+" ms, "+f(1000*b*ts.length/sum)+" текст/с\n");}
   if(sustained){long begin=now(),last=begin;int rows=0;while(ms(now()-begin)<120000){check();infer(env,sess,8,0);rows+=8;if(now()-last>2000000000L){last=now();peak=Math.max(peak,pss());show(out+"Непрерывный прогон "+(int)(ms(now()-begin)/1000)+"/120 с");}}
    double rate=rows/(ms(now()-begin)/1000);out.append("120с foreground: "+rows+" записей, "+f(rate)+" текст/с. Расчёт только инференса 23k/100k: "+f(23000/rate/60)+"/"+f(100000/rate/60)+" мин. Не обработка видео и не тест WorkManager.\n");}
   peak=Math.max(peak,pss());out.append("PSS до/макс. наблюдаемый: "+f(pre/1024.)+"/"+f(peak/1024.)+" MiB. Не истинный непрерывный пик.\nТолько короткие фиксированные токены, без токенизации и I/O в скорости.");show(out.toString());
 }}}
}
