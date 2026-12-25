import lab.likerx.tok.*;
import java.io.*;
public class Search12 {
 // Offline probe with real captions on stdin. No library content is logged.
 public static void main(String[] args)throws Exception{
  System.load(new File("libtokenizers.so").getAbsolutePath());
  try(InputStream in=new FileInputStream("tokenizer.json");LocalTokenizer t=new LocalTokenizer(in);
      LocalEncoder e=new LocalEncoder(t,"model_qint8_arm64.onnx")){
    BufferedReader input=new BufferedReader(new InputStreamReader(System.in));
    float[] q=e.encode(new String[]{"Что почитать"})[0];
    int n=0,above=0;String s;double top=-2;boolean book=false;
    while((s=input.readLine())!=null){
      if(LocalEncoder.evidence(s).isEmpty())continue;
      float[] v=e.encode(new String[]{s})[0];
      double score=LocalEncoder.cosine(q,v);
      if(!Double.isFinite(score))throw new AssertionError();
      if(score>=.36)above++;
      if(score>top){top=score;book=s.toLowerCase(java.util.Locale.ROOT).contains("книг");}
      n++;
    }
    if(n==0)throw new AssertionError();
    System.out.println("Encoded "+n+" hits "+above+" top "+top+" top mentions books "+book);
  }
 }
}
