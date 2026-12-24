package lab.connect.realqueue;
import java.io.*;import java.nio.*;import java.security.*;import java.util.*;
final class Core {
 static final int SMOKE=1,IDLE=2,WORK=3,JOB=4,B=4,COUNT=25000;
 static final long TRIAL_MS=16*60*1000L,JOB_MS=45000L;
 static final String SUFFIX=";clean=remove-web-urls-require-letter-v1;corpus=lab-r1;codec=f32le";
 interface Stop{boolean stopped();}
 static boolean supported(long page,boolean arm64){return page==4096&&arm64;}
 static int gate(int thermal,int pct,boolean low,boolean saver,boolean charging,boolean plugged,int mode){if(thermal<0||thermal>6||pct<0||pct>100)return 6;if(thermal>=2)return 5;if(saver)return 3;if(low||pct<25)return 4;if(mode==JOB&&!charging||(mode==IDLE||mode==WORK)&&plugged)return 7;return 0;}
 static long delta(long a,long b,boolean powered){return !powered&&a>0&&b>0&&a>=b?a-b:-1;}
 static String hex(byte[] b){StringBuilder x=new StringBuilder();for(byte y:b)x.append(String.format(Locale.ROOT,"%02x",y&255));return x.toString();}
 static void verified(InputStream in,OutputStream copy,long expected,String sha,Stop stop)throws Exception{if(in==null)throw new IOException();MessageDigest h=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[65536];long total=0;for(;;){if(stop.stopped())throw new InterruptedIOException();int n=in.read(buf);if(n<0)break;if(n==0||n>expected-total)throw new IOException();total+=n;h.update(buf,0,n);if(copy!=null)copy.write(buf,0,n);}if(total!=expected||!sha.equals(hex(h.digest())))throw new IOException();}
 static boolean admit(String s){if(s==null||s.isEmpty()||s.length()>4096)return false;int n=0;for(int i=0;i<s.length();i++){char c=s.charAt(i);if(Character.isHighSurrogate(c)){if(i+1>=s.length()||!Character.isLowSurrogate(s.charAt(++i)))return false;n+=4;}else if(Character.isLowSurrogate(c))return false;else n+=c<128?1:c<2048?2:3;if(n>4096)return false;}return true;}
 static byte[] pack(float[] v){if(v==null||v.length!=384)return null;double ss=0;ByteBuffer b=ByteBuffer.allocate(1536).order(ByteOrder.LITTLE_ENDIAN);for(float x:v){if(!Float.isFinite(x))return null;ss+=(double)x*x;b.putFloat(x);}return Math.abs(ss-1)<=0.002?b.array():null;}
 static final String[] A={"В мастерской проверяют исправность велосипедного насоса.","A librarian sorts novels by subject before opening the reading room.","Для салата нарезают огурцы и зелень, затем смешивают заправку.","An observer notes the shape of clouds and records wind direction.","В теплице выращивают рассаду и регулируют влажность.","Compare two headphones by fit rather than packaging.","Пешеход сравнивает маршруты по карте района.","To keep a telescope steady, adjust the tripod before focusing.","Читатель ищет статью о строении листа.","The swimmer plans an easy practice with rest between lengths.","Для занятий рисованием нужны бумага и мягкий карандаш.","A small library labels book shelves before taking inventory."};
 static String text(int slot,int revision){if(slot<0||slot>=COUNT||revision<1)throw new IllegalArgumentException();StringBuilder s=new StringBuilder("Учебный пример ").append(slot).append(" revision ").append(revision).append(". ");int n=2+(slot*37%11);for(int j=0;j<n;j++)s.append(A[(slot*7+j*(1+slot%5))%A.length]).append(' ');return s.toString();}
}
