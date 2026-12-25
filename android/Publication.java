package app.likerx.local;
import android.app.*;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.common.MediaItem;
import androidx.media3.common.Player;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.VideoSize;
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
        if(raw==null){
          String hash=grants.read("auto_"+id);
          if(hash!=null)raw=grants.read("mp4_"+hash);
        }
        if(raw!=null){show(id,Uri.parse(raw));return;}
      }catch(Exception e){host.toast("Привязка файла недоступна. Выбери видео заново");return;}
      if(!online){
        new AlertDialog.Builder(host).setTitle("Видео не привязано")
          .setMessage("В библиотеке есть ссылка, но нет файла. Выбери видео на телефоне или открой оригинал.")
          .setPositiveButton("В TikTok",(d,w)->external(link(id)))
          .setNeutralButton("Мой файл",(d,w)->choose(id))
          .setNegativeButton("Плеер TikTok",(d,w)->show(id,null)).show();
        return;
      }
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
      FrameLayout frame=new FrameLayout(host);
      SurfaceView surface=new SurfaceView(host);
      frame.addView(surface,new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER));
      TextView feedback=new TextView(host);feedback.setText("Открываю локальное видео…");
      frame.addView(feedback);
      dialog=builder.setView(frame).create();
      dialog.show();dialog.getWindow().setLayout(-1,-1);
      try{
        ExoPlayer exo=new ExoPlayer.Builder(host).build();
        dialog.setOnDismissListener(d->exo.release());
        exo.addListener(new Player.Listener(){
          public void onRenderedFirstFrame(){feedback.setText("");}
          public void onVideoSizeChanged(VideoSize size){
            frame.post(()->{
              if(size.height<=0||size.width<=0)return;
              float scale=Math.min((float)frame.getWidth()/size.width,(float)frame.getHeight()/size.height);
              if(scale>0)surface.setLayoutParams(new FrameLayout.LayoutParams((int)(scale*size.width),(int)(scale*size.height),Gravity.CENTER));
            });
          }
          public void onPlayerError(PlaybackException e){feedback.setText("Media3 · "+e.getErrorCodeName()+" · Выбери файл заново");}
        });
        frame.setOnClickListener(v->{
          if(exo.getPlaybackState()==Player.STATE_ENDED)exo.seekTo(0);
          if(exo.isPlaying())exo.pause();else exo.play();
        });
        exo.setVideoSurfaceView(surface);
        exo.setMediaItem(MediaItem.fromUri(file));
        exo.prepare();exo.play();
      }catch(RuntimeException|LinkageError error){
        dialog.dismiss();
        VideoView fallback=new VideoView(host);
        dialog=builder.setView(fallback).create();
        dialog.setOnDismissListener(d->fallback.stopPlayback());
        dialog.show();dialog.getWindow().setLayout(-1,-1);
        fallback.setVideoURI(file);fallback.start();
        host.toast("Media3 не запустился. Системный плеер");
      }
      return;
    }
    // Separate remote player. No app bridge, local resources or authentication.
    WebView player=new WebView(host);player.setBackgroundColor(Color.BLACK);
    WebSettings s=player.getSettings();s.setAllowFileAccess(false);s.setAllowContentAccess(false);
    s.setJavaScriptEnabled(true);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
    final String url="https://www.tiktok.com/player/v1/"+id+"?description=1&controls=1";
    TextView message=new TextView(host);message.setText("Загружаю плеер TikTok…");
    LinearLayout group=new LinearLayout(host);group.setOrientation(LinearLayout.VERTICAL);
    group.addView(message);group.addView(player,new LinearLayout.LayoutParams(-1,(int)(host.getResources().getDisplayMetrics().heightPixels*0.65f)));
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
  private final java.util.concurrent.ExecutorService worker=java.util.concurrent.Executors.newSingleThreadExecutor();
  void shutdown(){worker.shutdownNow();close();}
  @JavascriptInterface public void inspect(String id,int ticket){
    if(valid(id)&&!worker.isShutdown())worker.execute(()->host.deliver(ticket,lookup(id)));
  }
  // Resolve only explicit TikTok redirects. Never load the target page or forward tracking data.
  @JavascriptInterface public void resolveShare(String url){
    LinkKey start=LinkKey.parse(url);
    if(start==null||start.postId!=null||!url.equals(start.url)||worker.isShutdown())return;
    worker.execute(()->{
      long now=System.currentTimeMillis(),next=limits.getLong("next",0);
      if(now<next){host.resolved(start.key,"",next);return;}
      limits.edit().putLong("next",now+15000).apply();
      LinkKey item=start;
      try{
        for(int hop=0;hop<3;hop++){
          URI base=URI.create(item.url);
          HttpURLConnection c=(HttpURLConnection)base.toURL().openConnection();
          try{
            c.setInstanceFollowRedirects(false);c.setConnectTimeout(4000);c.setReadTimeout(5000);
            int code=c.getResponseCode();
            if(code==403||code==429||code==401){
              limits.edit().putLong("next",System.currentTimeMillis()+900000).apply();break;
            }
            if(code!=301&&code!=302&&code!=303&&code!=307&&code!=308)break;
            URI target=base.resolve(c.getHeaderField("Location"));
            if(!"https".equalsIgnoreCase(target.getScheme()))break;
            LinkKey dest=LinkKey.parse(target.toString());
            if(dest==null||dest.key.equals(item.key))break;
            if(dest.postId!=null){host.resolved(start.key,dest.url,0);return;}
            item=dest;
          }finally{c.disconnect();}
        }
      }catch(Exception ignored){/* Keep the short link for a later retry. */}
      host.resolved(start.key,"",System.currentTimeMillis()+3600000);
    });
  }
  private String lookup(String id){
    JSONObject answer=new JSONObject();
    String stage="page";
    try{
      long now=System.currentTimeMillis();
      if(now<limits.getLong("next",0))return answer.put("id",id).put("error","pause").put("until",limits.getLong("next",0)).toString();
      limits.edit().putLong("next",now+12000).apply();
      String raw=new String(read("https://www.tiktok.com/@/video/"+id+"/",2500000),StandardCharsets.UTF_8);
      stage="parse";
      JSONObject detail=PublicData.parse(raw,id);
      if(detail==null)return answer.put("id",id).put("state","temporary").put("error","no_public_data").toString();
      answer=detail;
      String image=answer.optString("thumbnail_url");
      answer.remove("thumbnail_url");
      stage="cover";
      if(!image.isEmpty())answer.put("cover",cover(image));
    }catch(Exception e){
      String msg=String.valueOf(e.getMessage());
      long until=0;
      if(msg.equals("HTTP 429")||msg.equals("HTTP 403")||msg.equals("HTTP 401")){
        until=System.currentTimeMillis()+900000;
        limits.edit().putLong("next",until).apply();
      }
      try{
        if(!answer.has("state"))answer.put("state",e instanceof IOException&&!msg.startsWith("HTTP")&&!stage.equals("parse")?"network":"temporary");
        answer.put("id",id).put("error",stage+" · "+(msg.matches("HTTP [0-9]{3}|id")?msg:e.getClass().getSimpleName())).put("until",until);
      }catch(Exception ignored){}
    }
    return answer.toString();
  }
}
