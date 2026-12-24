package lab.likerx.ai;
public final class MathTest{
 public static void main(String[] args){
  float[][] x=new float[3][384];x[0][0]=1;x[1][1]=1;x[2][2]=100;
  float[] v=Maths.pool(x,new long[]{1,1,0});if(Math.abs(v[0]-0.7071068)>1e-5||v[0]!=v[1]||v[2]!=0)throw new AssertionError("mask/normalization");
  if(Math.abs(Maths.cosine(v,v)-1)>1e-5)throw new AssertionError("cosine");
  try{Maths.pool(x,new long[]{0,0,0});throw new AssertionError("empty");}catch(IllegalArgumentException ok){}
  try{Maths.pool(x,new long[]{1});throw new AssertionError("shape");}catch(IllegalArgumentException ok){}
  if(Maths.quantile(new double[]{30,10,20},.5)!=20)throw new AssertionError("p50");
  System.out.println("PASS 5/5 pool and timing assertions");}
}
