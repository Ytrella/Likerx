package app.likerx.local;
import java.io.*;
import java.util.*;

// Run offline with two decimal tokens from a private export and two existing MP4s.
public final class Mp4BatchCheck {
  static void check(boolean ok){if(!ok)throw new AssertionError();}
  static String hash(File f)throws Exception{
    try(InputStream in=new FileInputStream(f)){return Mp4Batch.hash(in,f.length());}
  }
  public static void main(String[] args)throws Exception{
    BufferedReader input=new BufferedReader(new InputStreamReader(System.in));
    String a=input.readLine(),b=input.readLine();
    Set<String> ids=new HashSet<>(Arrays.asList(a,b));
    check(a.equals(Mp4Batch.match("автор_"+a+" (1).MP4",ids)));
    check(a.equals(Mp4Batch.match(a+".mp4",ids)));
    check(Mp4Batch.match("1"+a+".mp4",ids)==null);
    check(Mp4Batch.match(a+".mp4.txt",ids)==null);
    check(Mp4Batch.match(a+"_"+b+".mp4",ids).isEmpty());
    String h=hash(new File(args[0])),other=hash(new File(args[1]));
    check(h.equals(args[2])&&!h.equals(other));
    Mp4Batch batch=new Mp4Batch();
    batch.add(a,h,"original");
    batch.add(a,h,"copy");
    batch.add(b,h,"another");
    check(batch.links.size()==2&&batch.files.size()==1&&batch.duplicates==2);
    batch.add(a,other,"conflict");
    batch.add(a,h,"replay");
    check(!batch.links.containsKey(a)&&batch.links.containsKey(b)&&batch.conflicts.contains(a));
    System.out.println("PASS exact match, boundaries, SHA-256, duplicates and ambiguous files");
  }
}
