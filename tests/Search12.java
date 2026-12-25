import lab.likerx.tok.*;
import java.io.*;
public class Search12 {
 public static void main(String[] args)throws Exception{
  System.load(new File("libtokenizers.so").getAbsolutePath());
  try(InputStream in=new FileInputStream("tokenizer.json");LocalTokenizer t=new LocalTokenizer(in);
      LocalEncoder e=new LocalEncoder(t,"model_qint8_arm64.onnx")){
    BufferedReader input=new BufferedReader(new InputStreamReader(System.in));
    int n=0;String s;
    while((s=input.readLine())!=null){
      float[][] v=e.encode(new String[]{s,s});
      if(LocalEncoder.cosine(v[0],v[1])<.999)throw new AssertionError();
      n++;
    }
    if(n==0)throw new AssertionError();
    System.out.println("Real caption vectors checked: "+n);
  }
 }
}
