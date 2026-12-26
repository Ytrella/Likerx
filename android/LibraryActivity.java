package app.likerx.local;

import android.app.Activity;
import android.content.*;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.webkit.*;
import android.widget.Toast;
import android.util.Base64;
import java.util.*;
import java.io.*;
import java.nio.charset.StandardCharsets;

// Local shell blocks network loads. Remote media never receives its JavaScript interfaces.
public final class LibraryActivity extends Activity {
  private static final String HOME="https://appassets.androidplatform.net";
  private static final int OPEN=1,SAVE=2;
  volatile boolean visible;
  private WebView web;
  private DocumentSource source;
  private Publication media;
  private VideoFolder videos;
  private ShareQueue shares;
  private ValueCallback<Uri[]> chooser;
  private final BackupWriter writer=new BackupWriter();
  private boolean choosing;
  @Override public void onCreate(Bundle b){
    super.onCreate(b);
    source=new DocumentSource(this);
    media=new Publication(this);
    videos=new VideoFolder(this);
    web=new WebView(this);
    web.setBackgroundColor(0xff090a0d);
    setContentView(web);
    if(Build.VERSION.SDK_INT>=35)web.setOnApplyWindowInsetsListener((view,insets)->{
      android.graphics.Insets a=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
      view.setPadding(a.left,a.top,a.right,a.bottom);return insets;
    });
    WebSettings s=web.getSettings();
    s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);
    s.setAllowFileAccess(false);s.setBlockNetworkLoads(true);
    s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
    CookieManager.getInstance().setAcceptCookie(false);
    shares=new ShareQueue(this);
    web.addJavascriptInterface(new PlaybackTrace(this),"PlaybackLog");
    web.addJavascriptInterface(shares,"LocalShares");
    web.addJavascriptInterface(writer,"LocalWriter");
    web.addJavascriptInterface(source,"LocalSource");
    web.addJavascriptInterface(new AnalysisJob.Bridge(this),"LocalJobs");
    web.addJavascriptInterface(videos,"LocalVideos");
    web.addJavascriptInterface(media,"Publication");
    web.setWebChromeClient(new WebChromeClient(){
      @Override public boolean onShowFileChooser(WebView w,ValueCallback<Uri[]> callback,FileChooserParams params){
        if(chooser!=null)chooser.onReceiveValue(null);
        chooser=callback;
        Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);
        pick.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"application/json","text/plain","application/zip","application/x-zip-compressed","application/octet-stream"});
        try{startActivityForResult(pick,OPEN);}
        catch(ActivityNotFoundException e){callback.onReceiveValue(null);chooser=null;toast("Нет приложения для выбора файла");}
        return true;
      }
    });
    web.setWebViewClient(new WebViewClient(){
      @Override public WebResourceResponse shouldInterceptRequest(WebView w,WebResourceRequest req){
        if(!req.isForMainFrame()&&"GET".equals(req.getMethod())&&req.getUrl().toString().startsWith(HOME+"/connect/")&&
            req.getUrl().getPath().matches("/connect/(document|inbox(/[0-9a-f]{64})?)"))
          return source.document(req.getUrl().getPath());
        return serve(req.getUrl());
      }
      @Override public boolean onRenderProcessGone(WebView w,RenderProcessGoneDetail detail){
        if(web==w){
          chooser=null;choosing=false;web=null;
          writer.finish();
          if(w.getParent() instanceof ViewGroup)((ViewGroup)w.getParent()).removeView(w);
          w.destroy();
          if(!isFinishing()&&!isDestroyed())new android.app.AlertDialog.Builder(LibraryActivity.this)
            .setTitle("Окно библиотеки закрылось")
            .setMessage("Android WebView прервал работу. Если сохранение файла прервалось, создай копию заново.")
            .setPositiveButton("Открыть снова",(d,x)->recreate())
            .setNegativeButton("Закрыть",(d,x)->finish()).setOnCancelListener(d->finish()).show();
        }
        return true;
      }
      @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest req){
        if(req.isForMainFrame())media.external(req.getUrl().toString());
        return true;
      }
    });
    web.loadUrl(HOME+"/");
  }
  void deliver(int ticket,String json){
    runOnUiThread(()->{
      if(web!=null&&!isDestroyed())web.evaluateJavascript("window.lxAnswer&&window.lxAnswer("+ticket+","+org.json.JSONObject.quote(json)+")",null);
    });
  }
  void resolved(String shortId,String dest,long retry){
    runOnUiThread(()->{
      if(web!=null&&!isDestroyed())web.evaluateJavascript("window.lxResolved&&window.lxResolved("+
        org.json.JSONObject.quote(shortId)+","+org.json.JSONObject.quote(dest)+","+retry+")",null);
    });
  }
  void searchReply(int ticket,String answer){
    runOnUiThread(()->{
      if(web!=null&&!isDestroyed())web.evaluateJavascript("window.lxSearchReply&&window.lxSearchReply("+ticket+","+answer+")",null);
    });
  }
  void retryResult(String id,boolean ok){
    runOnUiThread(()->{
      if(web!=null&&!isDestroyed())web.evaluateJavascript(
        "window.lxRetried&&window.lxRetried("+org.json.JSONObject.quote(id)+","+ok+")",null);
    });
  }
  void libraryEvent(String payload){
    runOnUiThread(()->{
      if(web!=null&&!isDestroyed())web.evaluateJavascript("window.lxInventory&&window.lxInventory("+payload+")",null);
    });
  }
  void toast(String msg){Toast.makeText(this,msg,Toast.LENGTH_SHORT).show();}
  void connectEvent(String command){
    if(web!=null)web.evaluateJavascript("window.connectPulse && window.connectPulse("+org.json.JSONObject.quote(command)+")",null);
  }
  private void signal(boolean ok){
    if(web!=null)web.evaluateJavascript("window.backupTarget("+ok+")",null);
  }
  @Override protected void onActivityResult(int request,int result,Intent data){
    super.onActivityResult(request,result,data);
    Uri uri=result==RESULT_OK&&data!=null?data.getData():null;
    if(uri!=null&&!"content".equals(uri.getScheme()))uri=null;
    if(request==VideoFolder.PICK){videos.selected(uri);return;}
    if(request==Publication.VIDEO){media.selected(uri);return;}
    if(request==DocumentSource.PICK){
      source.selected(uri);
    }else if(request==OPEN&&chooser!=null){
      chooser.onReceiveValue(uri==null?null:new Uri[]{uri});chooser=null;
    }else if(request==SAVE&&choosing){
      choosing=false;
      writer.target=uri;
      signal(uri!=null);
    }
  }
  // The caller can only stream to a URI just picked with ACTION_CREATE_DOCUMENT.
  // Never pass paths or URI strings to JavaScript.
  private final class BackupWriter {
    private volatile Uri target;
    private OutputStream out;
    private int remaining;
    @JavascriptInterface public void choose(String name){
      runOnUiThread(()->{
        if(web==null||choosing||!name.matches("Likerx-[0-9-]+[.]json"))return;
        choosing=true;
        Intent pick=new Intent(Intent.ACTION_CREATE_DOCUMENT).setType("application/json").addCategory(Intent.CATEGORY_OPENABLE);
        pick.putExtra(Intent.EXTRA_TITLE,name);
        try{startActivityForResult(pick,SAVE);}catch(ActivityNotFoundException e){choosing=false;signal(false);}
      });
    }
    @JavascriptInterface public synchronized boolean start(int size){
      Uri uri=target;target=null;
      if(uri==null||size<=0||size>80000000||out!=null)return false;
      try{
        out=getContentResolver().openOutputStream(uri,"wt");remaining=size;
        return out!=null;
      }catch(Exception e){return false;}
    }
    @JavascriptInterface public synchronized boolean append(String data){
      if(out==null||data.length()>360000)return false;
      try{
        byte[] chunk=Base64.decode(data,Base64.NO_WRAP);
        if(chunk.length>remaining)return false;
        out.write(chunk);remaining-=chunk.length;return true;
      }catch(Exception e){return false;}
    }
    @JavascriptInterface public synchronized boolean finish(){
      target=null;
      if(out==null)return false;
      try{out.close();return remaining==0;}
      catch(Exception e){return false;}
      finally{out=null;}
    }
  }
  private WebResourceResponse serve(Uri u){
    int code=200;
    String mime="application/octet-stream";
    InputStream body;
    try{
      if(!"https".equals(u.getScheme())||!"appassets.androidplatform.net".equals(u.getAuthority()))throw new IOException();
      String path=u.getPath();
      if("/auth/status".equals(path)){
        mime="application/json";
        body=new ByteArrayInputStream("{\"account\":null,\"ready\":false}".getBytes(StandardCharsets.UTF_8));
      }else{
        if("/".equals(path))path="/index.html";
        if(path==null||!path.matches("/[A-Za-z0-9_-]+[.](html|js|css|ttf|webp|png|mp4|webmanifest)"))throw new IOException();
        mime=path.endsWith(".js")?"application/javascript":path.endsWith(".css")?"text/css":path.endsWith(".html")?"text/html":
          path.endsWith(".webp")?"image/webp":path.endsWith(".png")?"image/png":path.endsWith(".ttf")?"font/ttf":
          path.endsWith(".mp4")?"video/mp4":path.endsWith(".webmanifest")?"application/manifest+json":mime;
        body=getAssets().open(path.substring(1));
      }
    }catch(Exception e){code=404;body=new ByteArrayInputStream(new byte[0]);}
    Map<String,String> headers=new HashMap<>();
    headers.put("Cache-Control","no-store");
    headers.put("X-Content-Type-Options","nosniff");
    headers.put("Content-Security-Policy","default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; connect-src 'self'; media-src 'self'; frame-src 'none'; base-uri 'none'; form-action 'none'");
    return new WebResourceResponse(mime,"UTF-8",code,code==200?"OK":"Unavailable",headers,body);
  }
  @Override public void onBackPressed(){
    if(web==null){finish();return;}
    web.evaluateJavascript("window.localBack && localBack()",v->{if(!"true".equals(v))moveTaskToBack(true);});
  }
  @Override protected void onStop(){media.close();super.onStop();}
  @Override protected void onPause(){visible=false;source.pause();if(web!=null)web.onPause();super.onPause();}
  @Override protected void onResume(){super.onResume();visible=true;source.check();if(web!=null){
      web.onResume();
      web.evaluateJavascript("window.lxShares&&window.lxShares()",null);
    }}
  @Override protected void onDestroy(){
    videos.close();
    media.shutdown();
    if(chooser!=null)chooser.onReceiveValue(null);
    writer.finish();
    if(web!=null){
      web.removeJavascriptInterface("LocalWriter");web.removeJavascriptInterface("LocalSource");
      web.removeJavascriptInterface("LocalShares");
      web.removeJavascriptInterface("LocalJobs");
      web.removeJavascriptInterface("LocalVideos");
      web.destroy();web=null;
    }
    shares.close();
    super.onDestroy();
  }
}
