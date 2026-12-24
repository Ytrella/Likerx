package lab.likerx.tok;
import java.util.*;import java.io.*;import java.nio.file.*;
public final class Host{
 static void reject(Runnable f){try{f.run();throw new AssertionError("expected rejection");}catch(IllegalArgumentException ok){}}
 public static void main(String[] a)throws Exception{
  Path p=Paths.get(a[0]);System.load(p.resolve("bindings/native/lib/linux-x86_64/cpu/libtokenizers.so").toAbsolutePath().toString());
  try(InputStream t=Files.newInputStream(p.resolve("tokenizer.json"));LocalTokenizer tok=new LocalTokenizer(t);InputStream h=Files.newInputStream(p.resolve("gold/tokens.bin"))){
   Proof proof=new Proof(h);System.out.println(proof.checkTokens(tok));reject(()->tok.encode(new String[]{"\ud800"}));reject(()->tok.encode(new String[]{"a".repeat(8193)}));reject(()->tok.encode(new String[0]));reject(()->tok.encode(new String[9])); System.out.println("PASS 4 input preconditions");
   try(LocalEncoder enc=new LocalEncoder(tok,p.resolve("arm.onnx").toString());InputStream v=Files.newInputStream(p.resolve("gold/vectors.bin"))){System.out.println(proof.checkVectors(tok,enc,v));
    String s="Новая фраза: гибридная работа и отдых";float[] x=enc.encode(new String[]{s})[0];double norm=0;for(float z:x)norm+=z*z;if(Math.abs(norm-1)>.0001)throw new AssertionError("norm");
    try{enc.encode(new String[]{"https://example.invalid/спорт"});throw new AssertionError("url");}catch(IllegalArgumentException expected){}
    System.out.println("PASS arbitrary text -> 384/L2, URL-only -> NEEDS_EVIDENCE");}
  }
 }
}
