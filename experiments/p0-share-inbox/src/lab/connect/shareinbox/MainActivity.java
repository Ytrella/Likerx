package lab.connect.shareinbox;

import android.app.Activity;
import android.content.Intent;
import android.content.ClipData;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.util.ArrayList;
import java.util.List;

public final class MainActivity extends Activity {
    private TextView report,launch;
    private Inbox db;
    @Override public void onCreate(Bundle b){super.onCreate(b);db=new Inbox(this);ScrollView scroll=new ScrollView(this);LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);int p=(int)(16*getResources().getDisplayMetrics().density);l.setPadding(p,p,p,p);l.setOnApplyWindowInsetsListener((v,i)->{android.graphics.Insets in=i.getInsets(android.view.WindowInsets.Type.systemBars());v.setPadding(p+in.left,p+in.top,p+in.right,p+in.bottom);return i;});
        TextView title=new TextView(this);title.setTextSize(20);title.setText("Likerx Share Inbox 0.2\nБез сети. Отдельная локальная библиотека.");l.addView(title);
        launch=new TextView(this);launch.setText("Открой контроль в установленном TikTok. В его меню «Поделиться» найди «Другие» / системное меню, затем Likerx Share Inbox. Если системное меню не появляется, проверь кнопкой ниже.");l.addView(launch);
        button(l,"1. Открыть прямо в TikTok",()->openTikTok());
        button(l,"2. Системное меню: 1 ссылка",()->share(false));
        button(l,"3. Системное меню: 2 варианта той же ссылки",()->share(true));
        button(l,"4. Обновить отчёт",()->refresh());
        report=new TextView(this);report.setTextSize(16);report.setTextIsSelectable(true);l.addView(report);
        TextView h=new TextView(this);h.setText("Файлы: в галерее/файловом менеджере выбери одно или два разрешённых видео и «Поделиться» → Likerx Share Inbox. Новый файл сохраняется отдельно, без автоматической привязки к TikTok ID.");l.addView(h);scroll.addView(l);setContentView(scroll);
    }
    private void button(LinearLayout l,String text,Runnable run){Button b=new Button(this);b.setText(text);b.setOnClickListener(v->run.run());l.addView(b);}
    @Override protected void onResume(){super.onResume();refresh();}
    @Override protected void onDestroy(){if(db!=null)db.close();super.onDestroy();}
    private void refresh(){if(report==null)return;try{report.setText("Регистрация системы (SEND/ MULTIPLE):\nТекст: "+yes(matches(Intent.ACTION_SEND,"text/plain"))+" / "+yes(matches(Intent.ACTION_SEND_MULTIPLE,"text/plain"))+"\nВидео: "+yes(matches(Intent.ACTION_SEND,"video/mp4"))+" / "+yes(matches(Intent.ACTION_SEND_MULTIPLE,"video/mp4"))+"\n\n"+db.summary());}catch(Exception e){report.setText("Не удалось прочитать локальный отчёт");}}
    private boolean matches(String action,String mime){Intent in=new Intent(action).setType(mime).setPackage(getPackageName());List<ResolveInfo> list=getPackageManager().queryIntentActivities(in,PackageManager.MATCH_DEFAULT_ONLY);for(ResolveInfo r:list)if(ShareActivity.class.getName().equals(r.activityInfo.name))return true;return false;}
    private static String yes(boolean v){return v?"да":"нет";}
    private void openTikTok(){for(String pkg:new String[]{"com.zhiliaoapp.musically","com.ss.android.ugc.trill"}){Intent i=new Intent(Intent.ACTION_VIEW,Uri.parse(LinkKey.CONTROL)).addCategory(Intent.CATEGORY_BROWSABLE).setPackage(pkg);if(i.resolveActivity(getPackageManager())!=null){try{startActivity(i);launch.setText("Открытие передано установленному TikTok. Совпадение публикации проверь визуально.");return;}catch(Exception ignored){}}}launch.setText("Установленный TikTok не найден или не принимает этот URL. Браузер не открывался.");}
    private void share(boolean multi){Intent i=new Intent(multi?Intent.ACTION_SEND_MULTIPLE:Intent.ACTION_SEND).setType("text/plain");if(multi){ArrayList<CharSequence> a=new ArrayList<>();a.add(LinkKey.CONTROL);a.add("https://www.tiktok.com/share/video/7558116309083475230/");i.putCharSequenceArrayListExtra(Intent.EXTRA_TEXT,a);ClipData clips=ClipData.newPlainText("Контроль",a.get(0));clips.addItem(new ClipData.Item(a.get(1)));i.setClipData(clips);}else{i.putExtra(Intent.EXTRA_TEXT,LinkKey.CONTROL);}try{startActivity(Intent.createChooser(i,"Проверка системного ShareSheet"));}catch(Exception e){Toast.makeText(this,"Системное меню не открылось",Toast.LENGTH_SHORT).show();}}
}
