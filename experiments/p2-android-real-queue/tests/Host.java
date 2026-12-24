package lab.connect.realqueue;
import java.util.*;import java.io.*;import java.nio.file.*;import lab.likerx.tok.*;
public final class Host {
 public static void main(String[] av)throws Exception{
  Path d=Paths.get(av[0]);
  if(Core.supported(16384,true)||Core.supported(0,true)||Core.supported(4096,false)||!Core.supported(4096,true))throw new AssertionError("page");
  if(Core.gate(0,80,false,false,false,false,Core.WORK)!=0||Core.gate(2,80,false,false,false,false,Core.WORK)!=5||Core.gate(0,24,false,false,false,false,Core.WORK)!=4||Core.gate(0,80,true,false,false,false,Core.WORK)!=4||Core.gate(0,80,false,true,false,false,Core.WORK)!=3||Core.gate(-1,80,false,false,false,false,Core.WORK)!=6||Core.gate(0,80,false,false,true,true,Core.WORK)!=7||Core.gate(0,80,false,false,false,false,Core.JOB)!=7||Core.gate(0,80,false,false,true,true,Core.JOB)!=0)throw new AssertionError("power");
  byte[] ok="abc".getBytes("UTF-8");String sha="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
  Core.verified(new ByteArrayInputStream(ok),null,3,sha,()->false);for(int i=0;i<4;i++){try{Core.verified(new ByteArrayInputStream(ok),null,i==0?4:i==1?2:3,i==2?"bad":sha,i==3?()->true:()->false);throw new AssertionError("pin");}catch(IOException expected){}}
  if(!Core.admit("a".repeat(4096))||Core.admit("a".repeat(4097))||Core.admit("я".repeat(2049))||Core.admit("\ud800")||Core.admit(""))throw new AssertionError("invalid input admission");HashSet<String> unique=new HashSet<>();for(int i=0;i<Core.COUNT;i++){String s=Core.text(i,1);if(!Core.admit(s)||s.length()>3600||s.trim().isEmpty()||!unique.add(s)||!s.equals(Core.text(i,1))||s.equals(Core.text(i,2)))throw new AssertionError("corpus");}
  if(Core.delta(100,80,false)!=20||Core.delta(100,80,true)!=-1||Core.delta(80,100,false)!=-1||Core.delta(-1,-1,false)!=-1)throw new AssertionError("gauge");
  int slot=Integer.parseInt(av[1]);try(InputStream g=Files.newInputStream(d.resolve("arm.onnx"))){Core.verified(g,null,LocalEncoder.GRAPH_BYTES,LocalEncoder.GRAPH_HASH,()->false);}
  System.load(d.resolve("bindings/native/lib/linux-x86_64/cpu/libtokenizers.so").toString());
  try(InputStream t=Files.newInputStream(d.resolve("tokenizer.json"));LocalTokenizer tok=new LocalTokenizer(t);LocalEncoder enc=new LocalEncoder(tok,d.resolve("arm.onnx").toString());OutputStream out=new FileOutputStream(av[2])){
   String[] batch=new String[4];for(int i=0;i<4;i++)batch[i]=Core.text(slot+i,1);
   float[][] v=enc.encode(batch);for(int i=0;i<4;i++){byte[] blob=Core.pack(v[i]);if(blob==null||blob.length!=1536)throw new AssertionError("vec");out.write(blob);}
   if(Arrays.equals(v[0],v[1])||Arrays.equals(v[1],v[2]))throw new AssertionError("constant encoder");
  }
  System.out.println("PASS page/power/pin/gauge gates; unique deterministic corpus "+Core.COUNT+"; 4 live host JNI+ORT 384D outputs.");
 }
}
