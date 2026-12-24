package lab.likerx.ai;
import java.util.Arrays;
final class Maths{
 static float[] pool(float[][] tokens,long[] mask){
  if(tokens.length!=mask.length||tokens.length==0)throw new IllegalArgumentException("shape");
  int kept=0;double[] a=new double[384];
  for(int j=0;j<tokens.length;j++){if(tokens[j].length!=384)throw new IllegalArgumentException("dimension");if(mask[j]==0)continue;if(mask[j]!=1)throw new IllegalArgumentException("mask");kept++;
   for(int k=0;k<384;k++)a[k]+=tokens[j][k];}
  if(kept==0)throw new IllegalArgumentException("empty");double norm=0;
  for(int k=0;k<384;k++){a[k]/=kept;norm+=a[k]*a[k];}
  if(!(norm>0)||!Double.isFinite(norm))throw new IllegalArgumentException("norm");norm=Math.sqrt(norm);
  float[] out=new float[384];for(int k=0;k<384;k++)out[k]=(float)(a[k]/norm);return out;
 }
 static double cosine(float[] a,float[] b){if(a.length!=b.length||a.length!=384)throw new IllegalArgumentException("dim");
  double dot=0,aa=0,bb=0;for(int i=0;i<a.length;i++){dot+=(double)a[i]*b[i];aa+=(double)a[i]*a[i];bb+=(double)b[i]*b[i];}return dot/Math.sqrt(aa*bb);}
 static double quantile(double[] a,double q){double[] c=a.clone();Arrays.sort(c);return c[Math.max(0,(int)Math.ceil(q*c.length)-1)];}
}
