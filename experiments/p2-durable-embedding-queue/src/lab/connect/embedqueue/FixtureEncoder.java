package lab.connect.embedqueue;
/** Deterministic numeric fixture, not semantic embeddings or an ORT performance substitute. */
final class FixtureEncoder implements Encoder{
 public String fingerprint(){return "fixture-v1-l2-384";}
 public float[][] encode(String[] input){if(input.length<1||input.length>8)throw new IllegalArgumentException("batch");float[][] out=new float[input.length][384];for(int j=0;j<input.length;j++){java.util.Random r=new java.util.Random(37017L+input[j].hashCode());double sum=0;for(int i=0;i<384;i++){float v=r.nextFloat()-0.5f;out[j][i]=v;sum+=(double)v*v;}double norm=Math.sqrt(sum);for(int i=0;i<384;i++)out[j][i]=(float)(out[j][i]/norm);}return out;}
}
