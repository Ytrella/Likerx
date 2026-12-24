package lab.likerx.tok;
import android.app.Activity;import android.os.*;import android.content.Intent;import android.net.Uri;import android.widget.*;import android.view.*;import android.view.inputmethod.EditorInfo;import android.text.InputFilter;import android.text.InputType;import android.system.Os;import android.system.OsConstants;
import java.io.*;import java.util.*;import java.security.MessageDigest;
public final class TextLab extends Activity {
 TextView status;EditText input;File model;volatile boolean busy,cancel;LocalTokenizer tok;LocalEncoder enc;Proof proof; boolean tokOK,vecOK; final Object lock=new Object();
 interface Job{void run()throws Exception;}
 @Override public void onCreate(Bundle state){super.onCreate(state);model=new File(getNoBackupFilesDir(),"mini.onnx");getWindow().setFlags(WindowManager.LayoutParams.FLAG_SECURE,WindowManager.LayoutParams.FLAG_SECURE);
 ScrollView scroll=new ScrollView(this);LinearLayout box=new LinearLayout(this);box.setOrientation(1);box.setPadding(24,16,24,16);scroll.addView(box);setContentView(scroll);
 TextView h=new TextView(this);h.setText("Text Lab 0.3 · локально RU/EN. Токенизатор встроен. Можно проверить его без модели. Для вектора выбери уже скачанный официальный model_qint8_arm64.onnx. Это исследовательский стенд, тема не назначается.");box.addView(h);
 add(box,"1. Проверить токенизатор",()->job(()->{ensureTok();say("Токенизатор: OK. "+proof.checkTokens(tok));}));
 add(box,"2. Выбрать файл модели",()->{if(busy)return;try{Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");startActivityForResult(i,9);}catch(Exception e){say("Выбор файла недоступен");}});
 input=new EditText(this);input.setSaveEnabled(false);input.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS|InputType.TYPE_TEXT_FLAG_MULTI_LINE);input.setImeOptions(EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);input.setImportantForAutofill(android.view.View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);input.setFilters(new InputFilter[]{new InputFilter.LengthFilter(LocalTokenizer.MAX_UNITS)});input.setText("Недорогие ноутбуки для gaming 🎮 #гаджеты");box.addView(input);
 add(box,"3. Текст → вектор",()->{final String s=input.getText().toString();job(()->runText(s));});
 add(box,"Удалить модель",()->job(()->{if(enc!=null){enc.close();enc=null;}vecOK=false; if(model.isFile()&&!model.delete())throw new IOException();say("Локальная копия модели удалена. Введённый текст и вектор на диск не записывались.");}));
 status=new TextView(this);status.setTextIsSelectable(true);box.addView(status);say("Готово к испытанию. ABI "+Build.SUPPORTED_ABIS[0]+", page "+Os.sysconf(OsConstants._SC_PAGESIZE)+" Б; модель: "+(model.isFile()?"есть":"нет"));}
 void add(LinearLayout b,String s,Runnable f){Button x=new Button(this);x.setText(s);x.setOnClickListener(v->f.run());b.addView(x);}
 void say(String s){runOnUiThread(()->{if(!isDestroyed()&&!isFinishing())status.setText(s);});}
 void check()throws InterruptedIOException{if(cancel||isDestroyed()||isFinishing())throw new InterruptedIOException();}
 void job(Job j){if(busy)return;busy=true;cancel=false;new Thread(()->{synchronized(lock){try{j.run();}catch(InterruptedIOException e){say("Операция остановлена.");}catch(UnsupportedOperationException e){say("Нативный токенизатор этого R&D-пакета рассчитан на 4 KiB pages, для этого устройства нужен другой билд.");}catch(Exception|LinkageError|OutOfMemoryError e){say("Не завершено: "+e.getClass().getSimpleName()+". Нижележащие тексты/URI не записаны.");}finally{busy=false;}}},"TextLab").start();}
 @Override public void onStop(){cancel=true;super.onStop();}
 @Override public void onDestroy(){cancel=true;new Thread(()->{synchronized(lock){try{if(enc!=null)enc.close();}catch(Exception ignored){}if(tok!=null)tok.close();enc=null;tok=null;}}).start();super.onDestroy();}
 @Override public void onActivityResult(int q,int r,Intent i){super.onActivityResult(q,r,i);if(q==9&&r==RESULT_OK&&i!=null&&i.getData()!=null&&"content".equals(i.getData().getScheme())){Uri u=i.getData();job(()->install(u));}}
 void install(Uri u)throws Exception{File tmp=new File(getNoBackupFilesDir(),"checked.tmp");say("Сверка размера и SHA-256…");try{MessageDigest hash=MessageDigest.getInstance("SHA-256");long count=0;try(InputStream in=getContentResolver().openInputStream(u);FileOutputStream out=new FileOutputStream(tmp)){if(in==null)throw new IOException();byte[] buf=new byte[65536];int n;while((n=in.read(buf))!=-1){check();count+=n;if(count>LocalEncoder.GRAPH_BYTES)throw new IOException();hash.update(buf,0,n);out.write(buf,0,n);}out.getFD().sync();}
 if(count!=LocalEncoder.GRAPH_BYTES||!LocalEncoder.GRAPH_HASH.equals(LocalTokenizer.hex(hash.digest())))throw new IOException();if(enc!=null){enc.close();enc=null;}vecOK=false;if(!tmp.renameTo(model))throw new IOException();say("Модель принята. Теперь «3. Текст → вектор».");}finally{if(tmp.isFile())tmp.delete();}}
 void ensureTok()throws Exception{if(tokOK)return;check();
 if(Os.sysconf(OsConstants._SC_PAGESIZE)>4096)throw new UnsupportedOperationException("16 KiB not validated");
 say("Загружаю локальный токенизатор…");System.loadLibrary("c++_shared");System.loadLibrary("djl_tokenizer");
 try(InputStream a=getAssets().open("tokenizer.json");InputStream p=getAssets().open("tokens.bin")){if(tok!=null)tok.close();tok=new LocalTokenizer(a);proof=new Proof(p);}proof.checkTokens(tok);tokOK=true;}
 void runText(String input)throws Exception{String s=LocalEncoder.evidence(input);if(s.isEmpty()){say("NEEDS_EVIDENCE: по одной ссылке или пустой записи вектор темы не создаётся.");return;}
 if(!model.isFile()||model.length()!=LocalEncoder.GRAPH_BYTES){say("Нужна проверенная локальная модель, шаг 2.");return;}ensureTok();check();
 if(enc==null){say("Создаю сессию…");enc=new LocalEncoder(tok,model.getAbsolutePath());}
 String gate="Ранее проверено в этом процессе"; if(!vecOK){say("Сверяю контрольные векторы…");try(InputStream v=getAssets().open("vectors.bin")){gate=proof.checkVectors(tok,enc,v);}vecOK=true;}
 check();long t=SystemClock.elapsedRealtimeNanos();LocalTokenizer.Batch b=tok.encode(new String[]{s});long t2=SystemClock.elapsedRealtimeNanos();float[] vec=enc.encodeTokens(b)[0];long end=SystemClock.elapsedRealtimeNanos();check();double norm=0;for(float x:vec)norm+=x*x;
 Debug.MemoryInfo m=new Debug.MemoryInfo();Debug.getMemoryInfo(m);say(String.format(Locale.ROOT,"PASS · текст → %d токенов → %dD, норма %.6f\n%s\nТокенизация %.2f мс; инференс + pooling %.2f мс; PSS после %.1f MiB. Один пример, не устойчивый throughput. Без сохранения текста/вектора.",b.ids[0].length,vec.length,Math.sqrt(norm),gate,(t2-t)/1e6,(end-t2)/1e6,m.getTotalPss()/1024.));}
}
