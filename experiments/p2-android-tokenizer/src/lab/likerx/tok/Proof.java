package lab.likerx.tok;
import java.io.*;import java.nio.charset.StandardCharsets;import java.util.*;
public final class Proof{
 private final String[] text;private final int[][] gold;
 public Proof(InputStream in)throws IOException{DataInputStream d=new DataInputStream(in);int n=d.readInt();if(n!=256)throw new IOException("fixture count");text=new String[n];gold=new int[n][];
  for(int i=0;i<n;i++){int len=d.readInt();if(len<0||len>32000)throw new IOException("text size");byte[] b=new byte[len];d.readFully(b);text[i]=new String(b,StandardCharsets.UTF_8);int l=d.readInt();if(l<2||l>128)throw new IOException("shape");gold[i]=new int[l];for(int j=0;j<l;j++)gold[i][j]=d.readInt();}if(d.read()!=-1)throw new IOException("trailing bytes");}
 public String checkTokens(LocalTokenizer tok){int bad=0;long elements=0,t=System.nanoTime();for(int batch:new int[]{1,8}){
  for(int i=0;i<text.length;i+=batch){String[] chunk=Arrays.copyOfRange(text,i,i+batch);LocalTokenizer.Batch b=tok.encode(chunk);int l=0;for(int j=0;j<batch;j++)l=Math.max(l,gold[i+j].length);
   for(int j=0;j<batch;j++){if(b.ids[j].length!=l||b.mask[j].length!=l||b.types[j].length!=l)throw new AssertionError("dimensions");
    for(int k=0;k<l;k++){int[] want=gold[i+j];elements++;if(b.ids[j][k]!=(k<want.length?want[k]:1)||b.mask[j][k]!=(k<want.length?1:0)||b.types[j][k]!=0)bad++;}
   }}}
  if(bad!=0)throw new IllegalStateException("token ID/mask/type mismatches: "+bad);return "256/256 single + 256/256 padded batch; "+elements+" positions; total "+(System.nanoTime()-t)/1000000+" ms";}
 public String checkVectors(LocalTokenizer tok,LocalEncoder enc,InputStream in)throws Exception{DataInputStream d=new DataInputStream(in);int n=d.readInt();double min=1,maxDiff=0;int count=0;
  for(int q=0;q<n;q++){int from=d.readInt(),to=d.readInt();float[][] v=enc.encodeTokens(tok.encode(Arrays.copyOfRange(text,from,to)));
   for(float[] row:v){float[] g=new float[384];for(int i=0;i<384;i++){g[i]=d.readFloat();maxDiff=Math.max(maxDiff,Math.abs(row[i]-g[i]));}min=Math.min(min,LocalEncoder.cosine(row,g));count++;}}
  if(count!=40||!(min>=0.99)||d.read()!=-1)throw new IllegalStateException("embedding parity");return String.format(Locale.ROOT,"%d/40 vectors min cos %.7f; max |delta| %.7g",count,min,maxDiff);}
}
