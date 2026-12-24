package lab.connect.embedqueue;
import java.nio.*;
final class Rules{
 // Numeric reasons: 0 safe, 3 power-save, 4 battery low, 5 thermal, 6 unknown, 7 needs charging.
 static int gate(int t,int b,boolean low,boolean saver,boolean charging,boolean bg){if(t<0||t>6||b<0||b>100)return 6;if(t>=2)return 5;if(saver)return 3;if(low||b<25)return 4;if(bg&&!charging)return 7;return 0;}
 static byte[] pack(float[] v){if(v==null||v.length!=384)return null;double ss=0;ByteBuffer b=ByteBuffer.allocate(1536).order(ByteOrder.LITTLE_ENDIAN);for(float f:v){if(Float.isNaN(f)||Float.isInfinite(f))return null;ss+=(double)f*f;b.putFloat(f);}return Math.abs(ss-1.0)<=0.02?b.array():null;}
 static long energy(long start,long end,boolean externallyPoweredStart,boolean externallyPoweredEnd){return start>0&&end>0&&start>=end&&!externallyPoweredStart&&!externallyPoweredEnd?start-end:-1;}
}
