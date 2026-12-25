package lab.likerx.tok;
import ai.djl.huggingface.tokenizers.jni.TokenizersLibrary;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
/** One pinned tokenizer pipeline. Rust HF via official DJL JNI, no remote/model-name API. */
public final class LocalTokenizer implements AutoCloseable {
 public static final String HASH="2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8";
 public static final int LIMIT=128, MAX_UNITS=8192, MAX_BATCH=8;
 public static final int JSON_BYTES=9081518;
 private long ptr;
 public static final class Batch{
  public final long[][] ids,mask,types;
  private Batch(int b,int l){ids=new long[b][l];mask=new long[b][l];types=new long[b][l];}
 }
 static String hex(byte[] h){StringBuilder b=new StringBuilder();for(byte x:h)b.append(String.format(Locale.ROOT,"%02x",x&255));return b.toString();}
 /** Caller loads pinned local JNI once, closes stream separately. Does NOT call fromPretrained(). */
 public LocalTokenizer(InputStream src)throws Exception{
  byte[] data=new byte[JSON_BYTES];int n=0;while(n<data.length){int k=src.read(data,n,data.length-n);if(k<0)throw new IOException("bad tokenizer size");if(k==0)continue;n+=k;}
  if(src.read()!=-1||!HASH.equals(hex(MessageDigest.getInstance("SHA-256").digest(data))))throw new IOException("tokenizer hash mismatch");
  TokenizersLibrary lib=TokenizersLibrary.LIB;ptr=lib.createTokenizerFromString(new String(data,StandardCharsets.UTF_8));
  if(ptr==0)throw new IOException("tokenizer init");
  try{lib.disablePadding(ptr);lib.setTruncation(ptr,LIMIT,"LONGEST_FIRST",0);}catch(RuntimeException|Error ex){close();throw ex;}
 }
 static void valid(String s){
  if(s==null||s.length()>MAX_UNITS)throw new IllegalArgumentException("input size");
  for(int i=0;i<s.length();i++){char c=s.charAt(i);if(Character.isHighSurrogate(c)){if(i+1>=s.length()||!Character.isLowSurrogate(s.charAt(++i)))throw new IllegalArgumentException("invalid UTF-16");}
   else if(Character.isLowSurrogate(c))throw new IllegalArgumentException("invalid UTF-16");}
 }
 public synchronized Batch encode(String[] texts){
  if(ptr==0)throw new IllegalStateException("closed");if(texts==null||texts.length<1||texts.length>MAX_BATCH)throw new IllegalArgumentException("batch");
  long[][] rows=new long[texts.length][]; int len=0;TokenizersLibrary lib=TokenizersLibrary.LIB;
  for(int i=0;i<texts.length;i++){valid(texts[i]);long e=lib.encode(ptr,texts[i],true);if(e==0)throw new IllegalStateException("encoding");
   try{rows[i]=lib.getTokenIds(e);}finally{lib.deleteEncoding(e);}
   if(rows[i].length<2||rows[i].length>LIMIT||rows[i][0]!=0||rows[i][rows[i].length-1]!=2)throw new IllegalStateException("invalid token layout");len=Math.max(len,rows[i].length);}
  Batch b=new Batch(texts.length,len);for(int i=0;i<texts.length;i++){Arrays.fill(b.ids[i],1L);System.arraycopy(rows[i],0,b.ids[i],0,rows[i].length);Arrays.fill(b.mask[i],0,rows[i].length,1L);}
  return b;
 }
 @Override public synchronized void close(){if(ptr!=0){TokenizersLibrary.LIB.deleteTokenizer(ptr);ptr=0;}}
}
