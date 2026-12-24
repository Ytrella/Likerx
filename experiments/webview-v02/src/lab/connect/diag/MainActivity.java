package lab.connect.diag;

import android.app.*;
import android.content.pm.PackageInfo;
import android.graphics.Bitmap;
import android.net.Uri;
import android.net.http.SslError;
import android.os.*;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.util.*;
import java.io.*;

/** No API client, automatic social actions, remote code injection, content logging or telemetry. */
public final class MainActivity extends Activity {
 static final String HOME="https://www.tiktok.com/", LOCAL="https://connect-probe.invalid/";
 static final String[] GROUP={"осн.", "рес."};
 final TreeMap<String,Integer> localCounts=new TreeMap<>(), remoteCounts=new TreeMap<>();
 LinearLayout root; FrameLayout body; TextView status; Button open;
 ProbeView web; boolean localMode=true, halted=false; int resumes,pauses,stops;
 String control="не было", last="ожидание", why="нет", version="?", localViewport="—", remoteViewport="—";
 static boolean allowed(Uri u){
  if(u==null||!"https".equalsIgnoreCase(u.getScheme())||u.getHost()==null||u.getUserInfo()!=null||(u.getPort()!=-1&&u.getPort()!=443))return false;
  String h=u.getHost().toLowerCase(Locale.ROOT);
  return h.equals("tiktok.com")||h.endsWith(".tiktok.com");
 }
 static String net(int n){switch(n){
 case WebViewClient.ERROR_HOST_LOOKUP:return "DNS";case WebViewClient.ERROR_CONNECT:return "соединение";case WebViewClient.ERROR_TIMEOUT:return "таймаут";
 case WebViewClient.ERROR_IO:return "ввод-вывод";case WebViewClient.ERROR_FAILED_SSL_HANDSHAKE:return "TLS";case WebViewClient.ERROR_REDIRECT_LOOP:return "перенаправления";case WebViewClient.ERROR_UNSUPPORTED_SCHEME:return "схема";case WebViewClient.ERROR_UNSAFE_RESOURCE:return "SafeBrowsing";
 default:return "код "+n;}}
 static String http(int c){return c==401||c==403||c==404||c==408||c==429||c==451?Integer.toString(c):c>=500&&c<600?"5xx":c>=400&&c<500?"прочие 4xx":"прочие";}
 void bump(boolean local,String k){TreeMap<String,Integer> m=local?localCounts:remoteCounts;Integer n=m.get(k);m.put(k,(n==null?1:Math.min(9999,n+1)));}
 void show(String s){last=s;status.setText(s);}
 final class ProbeView extends WebView{
  final boolean local;
  ProbeView(boolean l){super(MainActivity.this);local=l;}
  @Override public boolean dispatchTouchEvent(MotionEvent e){
   int a=e.getActionMasked();if(a==MotionEvent.ACTION_DOWN)bump(local,"касания DOWN");if(a==MotionEvent.ACTION_UP)bump(local,"касания UP");if(a==MotionEvent.ACTION_CANCEL)bump(local,"касания CANCEL");
   return super.dispatchTouchEvent(e);
  }
 }
 Button button(LinearLayout row,String name,View.OnClickListener click){Button b=new Button(this);b.setAllCaps(false);b.setTextSize(13);b.setText(name);b.setOnClickListener(click);row.addView(b,new LinearLayout.LayoutParams(0,-2,1));return b;}
 @Override public void onCreate(Bundle b){
  super.onCreate(b);
  if(b!=null && b.getBoolean("stop")){halted=true;why="ограничение в предыдущей попытке";}
  WebView.setWebContentsDebuggingEnabled(false);PackageInfo pkg=WebView.getCurrentWebViewPackage();if(pkg!=null)version=pkg.versionName;
  root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);status=new TextView(this);status.setPadding(16,6,16,6);status.setTextSize(14);root.addView(status);
  LinearLayout row=new LinearLayout(this);root.addView(row);button(row,"1. Самотест",v->start(true));open=button(row,"2. TikTok",v->confirmRemote());button(row,"3. Отчёт",v->report());open.setEnabled(!halted);
  body=new FrameLayout(this);root.addView(body,new LinearLayout.LayoutParams(-1,0,1));
  if(Build.VERSION.SDK_INT>=30)root.setOnApplyWindowInsetsListener((v,i)->{android.graphics.Insets a=i.getInsets(WindowInsets.Type.systemBars());v.setPadding(a.left,a.top,a.right,a.bottom);return i;});
  setContentView(root);help("Нажми «1. Самотест», затем синюю кнопку в самой странице. Далее нажми «2. TikTok» и один раз значок профиля. Входить, вводить пароль и проигрывать видео не нужно. Отправлять можно только экран «3. Отчёт», без страницы TikTok.");
 }
 void help(String message){TextView t=new TextView(this);t.setPadding(18,18,18,18);t.setTextSize(17);t.setText(message);body.removeAllViews();body.addView(t);show("Connect · Android "+Build.VERSION.RELEASE+" · WebView "+version);}
 void confirmRemote(){if(halted)return;if(web!=null&&!localMode){show("Страница уже открыта. Повторный запрос не нужен.");return;}new AlertDialog.Builder(this).setTitle("Одна проверка TikTok").setMessage("Откроется обычная страница TikTok. Не вводи данные и не включай видео. При CAPTCHA, ограничении или отказе прекрати проверку. Счётчики остаются только в памяти.").setNegativeButton("Отмена",null).setPositiveButton("Открыть",(d,w)->start(false)).show();}
 String readSelfTest(){try(InputStream s=getAssets().open("selftest.html");ByteArrayOutputStream o=new ByteArrayOutputStream()){byte[] b=new byte[2048];int n;while((n=s.read(b))!=-1)o.write(b,0,n);return o.toString("UTF-8");}catch(IOException e){return "<h2>Ошибка встроенного ресурса</h2>";}}
 void snapshot(ProbeView w){if(w==null)return;String s=w.getWidth()+"×"+w.getHeight()+"; HW="+(w.isHardwareAccelerated()?"да":"нет")+"; видим="+(w.isShown()?"да":"нет")+"; фокус="+(w.hasFocus()?"да":"нет");if(w.local)localViewport=s;else remoteViewport=s;}
 void dispose(){ProbeView old=web;web=null;if(old==null)return;snapshot(old);if(old.getParent() instanceof ViewGroup)((ViewGroup)old.getParent()).removeView(old);old.stopLoading();old.onPause();old.destroy();}
 void limit(ProbeView w,String reason){
  if(web!=w||halted)return;halted=true;why=reason;open.setEnabled(false);
  w.stopLoading();w.post(()->{if(web==w){dispose();help("Проверка остановлена: "+why+". Не повторяй запрос и не меняй регион или движок для обхода. Открой отчёт.");}});
 }
 void start(final boolean local){
  if(!local&&halted)return;dispose();body.removeAllViews();localMode=local;
  if(local){localCounts.clear();control="JS не подтверждён";}else remoteCounts.clear();
  final ProbeView w=new ProbeView(local);web=w;
  w.setFocusableInTouchMode(true);
  final WebSettings s=w.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setBlockNetworkLoads(local);
  s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);
  s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);s.setSafeBrowsingEnabled(true);s.setMediaPlaybackRequiresUserGesture(true);
  s.setJavaScriptCanOpenWindowsAutomatically(false);s.setSupportMultipleWindows(false);
  CookieManager cm=CookieManager.getInstance();cm.setAcceptCookie(true);cm.setAcceptThirdPartyCookies(w,false);
  w.setDownloadListener((u,a,c,m,l)->{if(web==w){bump(local,"скачивание заблокировано");show("Скачивание отключено.");}});
  w.setWebChromeClient(new WebChromeClient(){
   @Override public void onPermissionRequest(PermissionRequest r){r.deny();}
   @Override public boolean onConsoleMessage(ConsoleMessage c){if(web==w){if(c.messageLevel()==ConsoleMessage.MessageLevel.ERROR)bump(local,"Console ERROR");else if(c.messageLevel()==ConsoleMessage.MessageLevel.WARNING)bump(local,"Console WARNING");}return true;}
   @Override public void onReceivedTitle(WebView v,String title){if(!local||web!=w)return;
    if("LXR2-0-0".equals(title)||"LXR2-0-1".equals(title)||"LXR2-1-0".equals(title)||"LXR2-1-1".equals(title)){
     control="JS: да · Storage: "+(title.charAt(5)=='1'?"да":"нет")+" · DOM-клик: "+(title.charAt(7)=='1'?"да":"нет");
    }}
  });
  w.setWebViewClient(new WebViewClient(){
   @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){if(local){return true;}if(!r.isForMainFrame())return false;
    if(!allowed(r.getUrl())){if(web==w){bump(false,"переход вне TikTok закрыт");show("Внешний переход закрыт политикой пробника.");}return true;}return false;}
   @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){if(!local&&r.isForMainFrame()&&!allowed(r.getUrl())){
     w.post(()->{if(web==w){bump(false,"осн. запрос закрыт политикой");show("Основной запрос закрыт политикой пробника.");}});
     return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));}return null;}
   @Override public void onPageStarted(WebView v,String ignored,Bitmap icon){if(web==w){bump(local,"переход начат");show(local?"Самотест: нажми кнопку в странице.":"Открывается TikTok. Не вводи данные.");}}
   @Override public void onPageCommitVisible(WebView v,String ignored){if(web!=w)return;bump(local,"commitVisible");w.postVisualStateCallback(1,new WebView.VisualStateCallback(){@Override public void onComplete(long id){if(web==w)bump(local,"состояние готово к рисованию");}});}
   @Override public void onPageFinished(WebView v,String ignored){if(web!=w||(!local&&halted))return;bump(local,"pageFinished");show(local?"Самотест: кнопка должна стать зелёной.":"Документ завершён; это не подтверждает работу сайта.");}
   @Override public void onReceivedError(WebView v,WebResourceRequest r,WebResourceError e){if(web!=w)return;String g=GROUP[r.isForMainFrame()?0:1], n=net(e.getErrorCode());bump(local,g+" сеть: "+n);if(r.isForMainFrame())show("Сеть: "+n+" (основная страница)");}
   @Override public void onReceivedHttpError(WebView v,WebResourceRequest r,WebResourceResponse res){if(web!=w)return;int n=res.getStatusCode();String g=GROUP[r.isForMainFrame()?0:1];bump(local,g+" HTTP "+http(n));if(!local&&(n==403||n==429||n==451))limit(w,"HTTP "+n+" ("+g+")");}
   @Override public void onReceivedSslError(WebView v,SslErrorHandler h,SslError e){h.cancel();if(web!=w)return;bump(local,"TLS отказ");if(!local)limit(w,"ошибка TLS");}
   @Override public boolean onRenderProcessGone(WebView v,RenderProcessGoneDetail d){if(web==w){
    bump(local,d.didCrash()?"renderer: crash":"renderer: ОС завершила");snapshot(w);web=null;body.removeView(w);w.destroy();
    if(!local){halted=true;why="процесс отображения завершён";open.setEnabled(false);}help("Процесс WebView завершён. Открой отчёт.");}return true;}
  });
  body.addView(w,new FrameLayout.LayoutParams(-1,-1));w.requestFocus();w.onResume();
  if(local)w.loadDataWithBaseURL(LOCAL,readSelfTest(),"text/html","UTF-8",null);else w.loadUrl(HOME);
 }
 String items(Map<String,Integer> m){StringBuilder b=new StringBuilder();for(Map.Entry<String,Integer> e:m.entrySet())b.append("\n  ").append(e.getKey()).append(": ").append(e.getValue());return b.length()==0?" (нет событий)":b.toString();}
 void report(){snapshot(web);String s="Диагностика v0.2 · Android "+Build.VERSION.RELEASE+" · WebView "+version+
  "\nСамотест: "+control+"\nЛокально: "+localViewport+items(localCounts)+
  "\n\nTikTok: "+remoteViewport+items(remoteCounts)+
  "\n\nОстановка: "+why+"\nActivity resume/pause/stop: "+resumes+"/"+pauses+"/"+stops+
  "\nJS/DOM Storage включены; смешанный контент и сторонние cookies запрещены. Неуказанный счётчик = 0. Отчёт не содержит содержимое страниц, адреса, данные ввода и координаты.";
  TextView t=new TextView(this);t.setPadding(24,16,24,16);t.setTextSize(14);t.setText(s);ScrollView sc=new ScrollView(this);sc.addView(t);
  AlertDialog dlg=new AlertDialog.Builder(this).setTitle("Локальный отчёт").setView(sc).setPositiveButton("Закрыть",null).create();dlg.show();
  Window window=dlg.getWindow();if(window!=null){window.setBackgroundDrawable(new android.graphics.drawable.ColorDrawable(android.graphics.Color.WHITE));window.setLayout(-1,-1);}
 }
 @Override protected void onResume(){super.onResume();resumes++;if(web!=null)web.onResume();}
 @Override protected void onPause(){pauses++;if(web!=null)web.onPause();super.onPause();}
 @Override protected void onStop(){stops++;if(web!=null&&!localMode)CookieManager.getInstance().flush();super.onStop();}
 @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putBoolean("stop",halted);}
 @Override protected void onDestroy(){dispose();super.onDestroy();}
}
