package lab.connect.probe;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.net.Uri;
import android.os.Bundle;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebStorage;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.MediaController;
import android.widget.TextView;
import android.widget.VideoView;
import java.io.ByteArrayInputStream;
import java.util.Locale;

// Standalone research probe. No TikTok automation, DOM injection, JavaScript bridge,
// cookie reading, telemetry, custom download handler, or network API client.
public final class MainActivity extends Activity {
    private static final int PICK_VIDEO=50;
    private static final String HOME="https://www.tiktok.com/";
    private WebView web;
    private FrameLayout body;
    private TextView status;
    private VideoView video;
    private final Handler timer=new Handler(Looper.getMainLooper());
    private Runnable playbackTick;
    private boolean mainFailed=false;
    private static boolean allowed(Uri uri) {
        if(uri==null||!"https".equalsIgnoreCase(uri.getScheme())||uri.getHost()==null||uri.getUserInfo()!=null||(uri.getPort()!=-1&&uri.getPort()!=443))return false;
        String host=uri.getHost().toLowerCase(Locale.ROOT);
        return host.equals("tiktok.com")||host.endsWith(".tiktok.com");
    }
    private void label(String s){status.setText(s);}
    private Button btn(String label, View.OnClickListener click){Button b=new Button(this);b.setText(label);b.setOnClickListener(click);return b;}
    @Override public void onCreate(Bundle state){super.onCreate(state);
        LinearLayout root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);
        PackageInfo pkg=WebView.getCurrentWebViewPackage();
        status=new TextView(this);status.setPadding(16,12,16,12);
        label("ANDROID "+Build.VERSION.RELEASE+" · WebView "+(pkg==null?"unknown":pkg.versionName)+"\nРежим наблюдения: используй только отдельный тестовый TikTok-аккаунт.");
        root.addView(status);
        LinearLayout line=new LinearLayout(this);line.addView(btn("Открыть TikTok",v->openBrowser()),new LinearLayout.LayoutParams(0,-2,1));
        line.addView(btn("Локальное видео",v->pickVideo()),new LinearLayout.LayoutParams(0,-2,1));root.addView(line);
        LinearLayout line2=new LinearLayout(this);line2.addView(btn("Назад",v->{if(web!=null&&web.canGoBack())web.goBack();}),new LinearLayout.LayoutParams(0,-2,1));
        line2.addView(btn("Сброс пробника",v->confirmReset()),new LinearLayout.LayoutParams(0,-2,1));root.addView(line2);
        body=new FrameLayout(this);root.addView(body,new LinearLayout.LayoutParams(-1,0,1));
        TextView instructions=new TextView(this);instructions.setPadding(24,18,24,18);instructions.setText("Это отдельный тест WebView, не Likerx.\n\n1. Открой TikTok и при желании войди сам в тестовый аккаунт на странице TikTok.\n2. Вручную открой свою вкладку лайков. Не запускай автоматический сбор.\n3. Закрой приложение и снова открой. Нажми «Открыть TikTok». Проверь, остался ли вход.\n\nПриложение не читает cookies, не отправляет историю и не извлекает ролики.\n\nДля видео выбери уже имеющийся на устройстве файл, который тебе разрешено воспроизводить. Файл не копируется и не передаётся по сети.");body.addView(instructions);
        if(Build.VERSION.SDK_INT>=30)root.setOnApplyWindowInsetsListener((v,insets)->{android.graphics.Insets bars=insets.getInsets(android.view.WindowInsets.Type.systemBars());v.setPadding(bars.left,bars.top,bars.right,bars.bottom);return insets;});
        setContentView(root);
    }
    private void stopVideo(){if(playbackTick!=null){timer.removeCallbacks(playbackTick);playbackTick=null;}if(video!=null){video.stopPlayback();video=null;}}
    private void openBrowser(){stopVideo();body.removeAllViews();
        if(web==null){web=new WebView(this);WebView.setWebContentsDebuggingEnabled(false);
            WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);s.setMediaPlaybackRequiresUserGesture(true);s.setJavaScriptCanOpenWindowsAutomatically(false);s.setSupportMultipleWindows(false);s.setSafeBrowsingEnabled(true);
            CookieManager.getInstance().setAcceptCookie(true);CookieManager.getInstance().setAcceptThirdPartyCookies(web,false);
            web.setWebChromeClient(new WebChromeClient(){@Override public void onPermissionRequest(android.webkit.PermissionRequest r){r.deny();}});
            web.setDownloadListener((u,a,c,m,l)->label("Загрузка из браузера отключена в исследовательском пробнике."));
            web.setWebViewClient(new WebViewClient(){
                @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){if(!r.isForMainFrame())return false;if(!allowed(r.getUrl())){mainFailed=true;label("Переход за пределы TikTok заблокирован. Не обходить.");return true;}return false;}
                @Override public WebResourceResponse shouldInterceptRequest(WebView w,WebResourceRequest r){if(r.isForMainFrame()&&!allowed(r.getUrl()))return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));return null;}
                @Override public void onPageFinished(WebView w,String url){if(!mainFailed)label("Страница загрузилась. Сеанс, профиль и число лайков проверяет пользователь вручную.");}
                @Override public void onReceivedError(WebView w,WebResourceRequest r,android.webkit.WebResourceError e){if(r.isForMainFrame()){mainFailed=true;label("Ошибка загрузки WebView: "+e.getErrorCode()+". Не обходить.");}}
                @Override public void onReceivedHttpError(WebView w,WebResourceRequest r,WebResourceResponse e){if(r.isForMainFrame()){mainFailed=true;label("HTTP "+e.getStatusCode()+". При 403/429 остановись.");}}
                @Override public void onReceivedSslError(WebView w,android.webkit.SslErrorHandler h,android.net.http.SslError e){mainFailed=true;h.cancel();label("Ошибка TLS. Соединение остановлено.");}
            });
        }
        if(web.getParent() instanceof android.view.ViewGroup)((android.view.ViewGroup)web.getParent()).removeView(web);
        body.addView(web,new FrameLayout.LayoutParams(-1,-1));mainFailed=false;label("Видимый браузер. Ничего не импортируется автоматически.");web.loadUrl(HOME);
    }
    private void pickVideo(){Intent intent=new Intent(Intent.ACTION_OPEN_DOCUMENT);intent.setType("video/*");intent.addCategory(Intent.CATEGORY_OPENABLE);intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);try{startActivityForResult(intent,PICK_VIDEO);}catch(Exception e){label("Нет системного выбора файла");}}
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request!=PICK_VIDEO||result!=RESULT_OK||data==null||data.getData()==null)return;Uri uri=data.getData();if(!"content".equals(uri.getScheme())){label("Допустим только локально выбранный content URI");return;}
        stopVideo();body.removeAllViews();video=new VideoView(this);body.addView(video,new FrameLayout.LayoutParams(-1,-1));MediaController controls=new MediaController(this);controls.setAnchorView(video);video.setMediaController(controls);
        video.setOnErrorListener((mp,what,extra)->{label("Нативный плеер: не удалось открыть файл (коды "+what+", "+extra+")");return true;});
        video.setOnPreparedListener(mp->{label("Открыт пользовательский файл. Нажми Play и проверь изменение времени.");playbackTick=new Runnable(){public void run(){if(video==null)return;label("Android VideoView: "+video.getCurrentPosition()+" / "+video.getDuration()+" мс"+(video.isPlaying()?" · играет":" · пауза"));timer.postDelayed(this,500);}};timer.post(playbackTick);});video.setVideoURI(uri);
    }
    private void confirmReset(){new AlertDialog.Builder(this).setTitle("Очистить только лабораторный профиль?").setMessage("Сеанс TikTok в этом пробнике исчезнет. Основное приложение TikTok и Likerx не затрагиваются.").setNegativeButton("Отмена",null).setPositiveButton("Очистить",(d,w)->{stopVideo();body.removeAllViews();if(web!=null){web.stopLoading();web.destroy();web=null;}CookieManager.getInstance().removeAllCookies(removed->{CookieManager.getInstance().flush();label("Локальные cookies пробника очищены");});WebStorage.getInstance().deleteAllData();}).show();}
    @Override protected void onStop(){super.onStop();if(web!=null)CookieManager.getInstance().flush();if(video!=null)video.pause();}
    @Override protected void onDestroy(){stopVideo();if(web!=null){web.destroy();web=null;}super.onDestroy();}
}
