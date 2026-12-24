package lab.connect.shareprobe;

import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.os.Bundle;
import android.os.Process;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.InputStream;
import java.security.MessageDigest;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Pattern;

public final class MainActivity extends Activity {
    private static final String POST = "https://www.tiktok.com/@realdonaldtrump/video/7558116309083475230";
    private static final long LIMIT = 64L * 1024 * 1024;
    private static final Pattern TIKTOK = Pattern.compile("(?i)https://(?:www\\.|m\\.|vm\\.|vt\\.)?tiktok\\.com/[^\\s]+", Pattern.CASE_INSENSITIVE);
    private TextView report;
    private Button inspect;
    private Uri pending;
    private int generation = 0;
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        ScrollView scroll = new ScrollView(this); scroll.setFillViewport(true);
        LinearLayout layout = new LinearLayout(this); layout.setOrientation(LinearLayout.VERTICAL); int pad=(int)(16*getResources().getDisplayMetrics().density); layout.setPadding(pad,pad,pad,pad);
        // system bar insets for target 36 edge-to-edge
        layout.setOnApplyWindowInsetsListener((v,i)->{ android.graphics.Insets in=i.getInsets(android.view.WindowInsets.Type.systemBars()); v.setPadding(pad+in.left,pad+in.top,pad+in.right,pad+in.bottom); return i; });
        TextView title = new TextView(this); title.setTextSize(20); title.setText("Likerx Share Probe 0.1\nПроверка передачи ссылки или реального файла"); layout.addView(title);
        TextView hint = new TextView(this); hint.setText("Без сети, WebView и доступа к аккаунту. Открой контрольную публикацию в обычном браузере. В меню «Поделиться» попробуй выбрать Likerx Share Probe. Если штатно доступно «Сохранить видео», можно отдельно поделиться сохранённым файлом. Используй только контрольный ролик или собственное видео с разрешением."); layout.addView(hint);
        Button open = new Button(this); open.setText("1. Открыть контрольный TikTok"); open.setOnClickListener(v -> { try { Intent i=new Intent(Intent.ACTION_VIEW,Uri.parse(POST)); i.addCategory(Intent.CATEGORY_BROWSABLE); startActivity(Intent.createChooser(i,"Обычный браузер или TikTok")); } catch (Exception e) { report.setText("Не найдено приложение для открытия."); }}); layout.addView(open);
        inspect = new Button(this); inspect.setText("2. Проверить полученный видеофайл"); inspect.setEnabled(false); inspect.setOnClickListener(v->inspect()); layout.addView(inspect);
        report = new TextView(this); report.setTextSize(17); report.setTextIsSelectable(true); report.setText("Ожидается явная передача через меню «Поделиться»."); layout.addView(report); scroll.addView(layout); setContentView(scroll);
        receive(getIntent());
    }
    @Override protected void onNewIntent(Intent intent) { super.onNewIntent(intent); setIntent(intent); receive(intent); }
    @SuppressWarnings("deprecation") private void receive(Intent i) {
        generation++; pending=null; inspect.setEnabled(false);
        if(i==null||!Intent.ACTION_SEND.equals(i.getAction())) return;
        CharSequence raw=i.getCharSequenceExtra(Intent.EXTRA_TEXT); boolean link=raw!=null&&TIKTOK.matcher(raw.length()>8192?raw.subSequence(0,8192):raw).find();
        String kind=i.getType(); boolean declared=kind!=null&&kind.startsWith("video/");
        Uri u=null;
        try { Object extra=i.getParcelableExtra(Intent.EXTRA_STREAM); if(extra instanceof Uri)u=(Uri)extra; } catch(Exception ignored){}
        if(u==null){ ClipData clip=i.getClipData(); if(clip!=null&&clip.getItemCount()==1)u=clip.getItemAt(0).getUri(); }
        boolean local=u!=null&&"content".equalsIgnoreCase(u.getScheme());
        boolean grant=local&&checkUriPermission(u,Process.myPid(),Process.myUid(),Intent.FLAG_GRANT_READ_URI_PERMISSION)==PackageManager.PERMISSION_GRANTED;
        // Clear original share Intent so its content and extras do not become app state.
        setIntent(new Intent(this,MainActivity.class));
        if(declared&&grant){ pending=u; inspect.setEnabled(true); report.setText("Вход: VIDEO_STREAM\nTikTok-ссылка в передаче: "+(link?"да":"нет")+"\nURI-доступ: да\nНажми «Проверить полученный видеофайл» для чтения только этого файла."); }
        else if(link){ report.setText("Вход: LINK_ONLY\nTikTok-ссылка: да\nВидео с выданным разрешением: нет\nПрямой файл НЕ получен. Не вводи пароль и не копируй cookies."); }
        else{ report.setText("Вход: OTHER_OR_DENIED\nВидео MIME: "+(declared?"да":"нет")+"\ncontent URI: "+(local?"да":"нет")+"\nRead grant: "+(grant?"да":"нет")+"\nНичего не открыто."); }
    }
    private void inspect(){
        final Uri u=pending; if(u==null)return; pending=null; inspect.setEnabled(false); final int run=generation; report.setText("Проверка только предоставленного файла…");
        worker.execute(()->{String result; try{
            if(checkUriPermission(u,Process.myPid(),Process.myUid(),Intent.FLAG_GRANT_READ_URI_PERMISSION)!=PackageManager.PERMISSION_GRANTED)throw new SecurityException();
            String mime=getContentResolver().getType(u); if(mime!=null&&!mime.startsWith("video/"))throw new SecurityException();
            // Single bounded read; no local copy or persistent URI permission.
            MessageDigest hash=MessageDigest.getInstance("SHA-256"); long count=0; byte[] b=new byte[32768];
            try(InputStream in=getContentResolver().openInputStream(u)){if(in==null)throw new IllegalStateException(); while(true){int n=in.read(b,0,(int)Math.min(b.length,LIMIT-count+1)); if(n<0)break;if(n==0)throw new IllegalStateException(); count+=n;if(count>LIMIT)throw new IllegalStateException();hash.update(b,0,n);}}
            if(count==0)throw new IllegalStateException();
            String duration="неизвестно",width="?",height="?"; boolean valid=false,frame=false;
            MediaMetadataRetriever mmr=new MediaMetadataRetriever();
            try{ mmr.setDataSource(this,u); duration=safeNumeric(mmr.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION));width=safeNumeric(mmr.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH));height=safeNumeric(mmr.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT));valid="yes".equals(mmr.extractMetadata(MediaMetadataRetriever.METADATA_KEY_HAS_VIDEO)); if(valid){Bitmap bmp=mmr.getScaledFrameAtTime(0,MediaMetadataRetriever.OPTION_CLOSEST_SYNC,160,160); if(bmp!=null){frame=true;bmp.recycle();}} }catch(Exception ignored){}finally{try{mmr.release();}catch(Exception ignored){}}
            StringBuilder id=new StringBuilder();for(byte x:hash.digest())id.append(String.format(java.util.Locale.ROOT,"%02x",x&255));
            result="Вход: VIDEO_STREAM\nФайловых байт: "+count+"\nSHA-256: "+id+"\nКонтейнер содержит видео: "+(valid?"да":"не подтверждено")+"\nДлительность, мс: "+duration+"\nРазмер: "+width+"×"+height+"\nКадр декодирован: "+(frame?"да":"нет")+"\nФайл не сохранён. Источник и режим передачи подтверждаешь ты; это не автоматическое разрешение обычного URL.";
        }catch(Exception e){result="Вход: VIDEO_STREAM\nНе удалось подтвердить читаемый видеофайл (доступ/формат/лимит 64 МБ).\nСекреты и файлы не сохранялись.";}
        final String text=result; runOnUiThread(()->{if(run==generation&&!isFinishing()&&!isDestroyed())report.setText(text);});});
    }
    private static String safeNumeric(String x){return x!=null&&x.matches("[0-9]{1,12}")?x:"?";}
    @Override protected void onDestroy(){generation++; pending=null; worker.shutdownNow();super.onDestroy();}
}
