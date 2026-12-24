package app.likerx.local;
import android.app.*;
import android.content.*;
import android.net.Uri;
import android.webkit.*;
import android.widget.*;
import android.view.*;
import android.graphics.*;
import android.util.Base64;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import org.json.JSONObject;

public final class Publication {
  static final int VIDEO=5;
  private final LibraryActivity host;
  private final GrantStore grants;
  private final SharedPreferences limits;
  private String picking;
  private Dialog dialog;
  Publication(LibraryActivity h){
    host=h;grants=new GrantStore(h);
    limits=h.getSharedPreferences("limits",0);
  }
  static boolean valid(String id){return id!=null&&id.matches("[0-9]{5,24}");}
  static String link(String id){return "https://www.tiktok.com/share/video/"+id+"/";}
  void close(){if(dialog!=null)dialog.dismiss();}
  @JavascriptInterface public void external(String url){
    if(url==null||!url.matches("https://(www[.]|m[.]|vm[.]|vt[.])?tiktok[.]com/[^?#\\\\\\s]+"))return;
    host.runOnUiThread(()->{
      for(String pkg:new String[]{"com.zhiliaoapp.musically","com.ss.android.ugc.trill",null}){
        try{host.startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)).setPackage(pkg));return;}
        catch(ActivityNotFoundException|SecurityException ignored){}
      }
      host.toast("Для открытия ссылки установи TikTok или браузер");
    });
  }
  @JavascriptInterface public void choose(String id){
    if(!valid(id))return;
    host.runOnUiThread(()->{
      picking=id;
      try{host.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("video/*")
        .addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_LOCAL_ONLY,true)
        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION),VIDEO);}
      catch(ActivityNotFoundException e){host.toast("Не найден системный проводник");}
    });
  }
  void selected(Uri uri){
    String id=picking;picking=null;
    if(uri==null||!valid(id))return;
    try{
      String mime=host.getContentResolver().getType(uri);
      if(mime==null||!mime.startsWith("video/")){host.toast("Выбери видеофайл");return;}
      host.getContentResolver().takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION);
      grants.write("video_"+id,uri.toString());
    }catch(Exception e){host.toast("Постоянный доступ не выдан. Файл откроется один раз");}
    show(id,uri);
  }
  @JavascriptInterface public void play(String id,boolean online){
    if(!valid(id))return;
    host.runOnUiThread(()->{
      if(!online)try{
        String raw=grants.read("video_"+id);
        if(raw!=null){show(id,Uri.parse(raw));return;}
      }catch(Exception e){host.toast("Привязка файла недоступна. Выбери видео заново");return;}
      show(id,null);
    });
  }
  private void show(String id,Uri file){
    close();
    AlertDialog.Builder builder=new AlertDialog.Builder(host)
      .setPositiveButton("В TikTok",(d,w)->external(link(id)))
      .setNegativeButton("Закрыть",null)
      .setNeutralButton("Мой файл",(d,w)->choose(id));
    if(file!=null){
      VideoView v=new VideoView(host);
      FrameLayout frame=new FrameLayout(host);
      frame.addView(v,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));
      MediaController control=new MediaController(host);v.setMediaController(control);
      dialog=builder.setView(frame).create();
      dialog.setOnDismissListener(d->v.stopPlayback());
      dialog.show();dialog.getWindow().setLayout(-1,-1);
      v.setOnErrorListener((p,a,b)->{host.toast("Файл недоступен или формат не поддерживается. Выбери другой файл");return true;});
      try{v.setVideoURI(file);v.start();}catch(RuntimeException e){host.toast("Нет доступа к видео. Выбери файл заново");}
      return;
    }
    // Separate remote player. No app bridge, local resources or authentication.
    WebView player=new WebView(host);player.setBackgroundColor(Color.BLACK);
    WebSettings s=player.getSettings();s.setAllowFileAccess(false);s.setAllowContentAccess(false);
    s.setJavaScriptEnabled(true);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
    final String url="https://www.tiktok.com/player/v1/"+id+"?description=1&controls=1";
    TextView message=new TextView(host);message.setText("Загружаю плеер TikTok…");
    LinearLayout group=new LinearLayout(host);group.setOrientation(LinearLayout.VERTICAL);
    group.addView(message);group.addView(player,new LinearLayout.LayoutParams(-1,0,1));
    AlertDialog box=builder.setView(group).create();dialog=box;
    box.setOnDismissListener(d->{group.removeView(player);player.destroy();});
    player.setWebViewClient(new WebViewClient(){
      @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return true;}
      @Override public void onPageFinished(WebView w,String u){
        if(message.getText().toString().startsWith("Загружаю"))message.setText("Если TikTok ограничил просмотр, открой оригинал или выбери файл");
      }
      @Override public void onReceivedError(WebView w,WebResourceRequest r,WebResourceError e){
        if(r.isForMainFrame())message.setText("Ошибка загрузки TikTok · "+e.getDescription());
      }
      @Override public void onReceivedHttpError(WebView w,WebResourceRequest r,WebResourceResponse e){
        if(r.isForMainFrame())message.setText("TikTok вернул HTTP "+e.getStatusCode());
      }
      @Override public boolean onRenderProcessGone(WebView w,RenderProcessGoneDetail e){
        box.dismiss();host.toast("Сбой плеера Android WebView. Открой оригинал");return true;
      }
    });
    box.show();box.getWindow().setLayout(-1,-1);
    player.loadUrl(url);
  }
  private static byte[] read(String url,int max)throws Exception{
    HttpURLConnection c=(HttpURLConnection)new URI(url).toURL().openConnection();
    try{
      c.setInstanceFollowRedirects(false);c.setConnectTimeout(6000);c.setReadTimeout(8000);
      int status=c.getResponseCode();
      if(status!=200)throw new IOException("HTTP "+status);
      try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){
        byte[] buf=new byte[8192];int count;
        while((count=in.read(buf))!=-1){
          if(out.size()+count>max)throw new IOException();
          out.write(buf,0,count);
        }
        return out.toByteArray();
      }
    }finally{c.disconnect();}
  }
  private static String cover(String url)throws Exception{
    if(!url.matches("https://[a-zA-Z0-9.-]+[.]tiktokcdn(-eu|-us)?[.]com/.*"))return "";
    byte[] data=read(url,1500000);
    BitmapFactory.Options opts=new BitmapFactory.Options();opts.inJustDecodeBounds=true;
    BitmapFactory.decodeByteArray(data,0,data.length,opts);
    if(opts.outWidth<=0||opts.outHeight<=0||Math.max(opts.outWidth,opts.outHeight)>8192)return "";
    opts.inJustDecodeBounds=false;opts.inSampleSize=1;
    while(Math.max(opts.outWidth,opts.outHeight)/opts.inSampleSize>360)opts.inSampleSize*=2;
    Bitmap img=BitmapFactory.decodeByteArray(data,0,data.length,opts);
    if(img==null)return "";
    ByteArrayOutputStream out=new ByteArrayOutputStream();img.compress(Bitmap.CompressFormat.JPEG,76,out);img.recycle();
    return out.size()>74000?"":"data:image/jpeg;base64,"+Base64.encodeToString(out.toByteArray(),Base64.NO_WRAP);
  }
  synchronized WebResourceResponse lookup(String id){
    JSONObject answer=new JSONObject();
    try{
      long now=System.currentTimeMillis();
      if(!valid(id)||now<limits.getLong("next",0))throw new IOException("pause");
      limits.edit().putLong("next",now+2000).apply();
      JSONObject detail=null;
      try{
        String raw=new String(read("https://www.tiktok.com/@/video/"+id+"/",2500000),StandardCharsets.UTF_8);
        detail=PublicData.parse(raw,id);
      }catch(IOException e){throw e;}catch(Exception ignored){}
      if(detail==null){
      JSONObject x=new JSONObject(new String(read("https://www.tiktok.com/oembed?url="+URLEncoder.encode(link(id),"UTF-8"),180000),StandardCharsets.UTF_8));
      if(!id.equals(x.optString("embed_product_id"))&&!x.optString("html").contains("data-video-id=\""+id+"\""))throw new IOException("id");
      answer.put("id",id);answer.put("caption",x.optString("title",""));
      String author=Uri.parse(x.optString("author_url")).getLastPathSegment();
      answer.put("author",author!=null&&author.startsWith("@")?author.substring(1):x.optString("author_name",""));
        answer.put("thumbnail_url",x.optString("thumbnail_url"));
      }else answer=detail;
      String image=answer.optString("thumbnail_url");
      answer.remove("thumbnail_url");
      try{answer.put("cover",cover(image));}catch(Exception e){
        if("HTTP 429".equals(e.getMessage())||"HTTP 403".equals(e.getMessage()))limits.edit().putLong("next",System.currentTimeMillis()+900000).apply();
      }
    }catch(Exception e){
      String msg=String.valueOf(e.getMessage());
      if(msg.equals("HTTP 429")||msg.equals("HTTP 403"))limits.edit().putLong("next",System.currentTimeMillis()+900000).apply();
      try{answer.put("error",msg.matches("HTTP [0-9]{3}|pause|id")?msg:"network");}catch(Exception ignored){}
    }
    return new WebResourceResponse("application/json","UTF-8",200,"OK",Collections.singletonMap("Cache-Control","no-store"),
      new ByteArrayInputStream(answer.toString().getBytes(StandardCharsets.UTF_8)));
  }
}
