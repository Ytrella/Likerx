package lab.likerx.tok;
import ai.onnxruntime.*;import java.util.*;import java.io.*;
/** App/host share this CPU code. Host and Android binaries are different; tokens are NOT prefilled. */
public final class LocalEncoder implements AutoCloseable{
 public static final String GRAPH_HASH="783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672";
 public static final long GRAPH_BYTES=118412398;
 public static final String FINGERPRINT="minilm/e8f8c21:"+GRAPH_HASH+";tk:"+LocalTokenizer.HASH+";djl-0.33.0;ort-1.23.2;max128;mask-mean-l2-v1";
 private final LocalTokenizer tok;private final OrtEnvironment env;private final OrtSession session;
 public LocalEncoder(LocalTokenizer tok,String verifiedModelPath)throws Exception{this.tok=tok;env=OrtEnvironment.getEnvironment();
  try(OrtSession.SessionOptions op=new OrtSession.SessionOptions()){op.setIntraOpNumThreads(2);op.setInterOpNumThreads(1);session=env.createSession(verifiedModelPath,op);}}
 static final java.util.regex.Pattern URL=java.util.regex.Pattern.compile("(?:https?://|www\\.)\\S+",java.util.regex.Pattern.CASE_INSENSITIVE);
 public static String evidence(String s){LocalTokenizer.valid(s);String v=URL.matcher(s).replaceAll(" ").trim();return v.codePoints().anyMatch(Character::isLetter)?v:"";}
 public synchronized float[][] encode(String[] texts)throws Exception{if(texts==null||texts.length<1||texts.length>8)throw new IllegalArgumentException("batch");String[] cleaned=texts.clone();for(int i=0;i<cleaned.length;i++){cleaned[i]=evidence(cleaned[i]);if(cleaned[i].isEmpty())throw new IllegalArgumentException("NEEDS_EVIDENCE");}return encodeTokens(tok.encode(cleaned));}
 synchronized float[][] encodeTokens(LocalTokenizer.Batch b)throws Exception{
  try(OnnxTensor x=OnnxTensor.createTensor(env,b.ids);OnnxTensor m=OnnxTensor.createTensor(env,b.mask);OnnxTensor z=OnnxTensor.createTensor(env,b.types)){
   Map<String,OnnxTensor> inputs=new HashMap<>();inputs.put("input_ids",x);inputs.put("attention_mask",m);inputs.put("token_type_ids",z);
   try(OrtSession.Result out=session.run(inputs)){float[][][] hidden=(float[][][])out.get(0).getValue();if(hidden.length!=b.ids.length)throw new IOException("batch shape");
    float[][] vec=new float[hidden.length][384];for(int i=0;i<hidden.length;i++){if(hidden[i].length!=b.mask[i].length)throw new IOException("seq shape");double[] acc=new double[384];int used=0;
     for(int j=0;j<hidden[i].length;j++){if(hidden[i][j].length!=384)throw new IOException("dim");if(b.mask[i][j]==0)continue;used++;for(int k=0;k<384;k++)acc[k]+=hidden[i][j][k];}
     if(used==0)throw new IOException("empty");double norm=0;for(int k=0;k<384;k++){acc[k]/=used;norm+=acc[k]*acc[k];}if(!(norm>0)||!Double.isFinite(norm))throw new IOException("nonfinite");norm=Math.sqrt(norm);for(int k=0;k<384;k++)vec[i][k]=(float)(acc[k]/norm);}
    return vec;}}}
 @Override public synchronized void close() throws OrtException {session.close();}
 public static double cosine(float[] a,float[] b){double ab=0,aa=0,bb=0;for(int i=0;i<384;i++){ab+=(double)a[i]*b[i];aa+=(double)a[i]*a[i];bb+=(double)b[i]*b[i];}return ab/Math.sqrt(aa*bb);}
}
