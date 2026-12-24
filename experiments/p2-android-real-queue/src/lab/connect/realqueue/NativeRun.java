package lab.connect.realqueue;
import android.content.*;import android.net.Uri;import android.os.*;import android.system.*;import java.io.*;import java.util.Arrays;import lab.likerx.tok.*;
final class NativeRun implements AutoCloseable {
 LocalTokenizer tok;LocalEncoder enc;
 static File model(Context c){return new File(c.getNoBackupFilesDir(),"pinned.onnx");}
 static boolean pageOK(){return Core.supported(Os.sysconf(OsConstants._SC_PAGESIZE),Build.SUPPORTED_64_BIT_ABIS!=null&&Arrays.asList(Build.SUPPORTED_64_BIT_ABIS).contains("arm64-v8a")&&Process64());}
 static boolean Process64(){return android.os.Process.is64Bit();}
 static void install(Context c,Uri uri,Core.Stop stop)throws Exception{
  if(!"content".equals(uri.getScheme())||c.getNoBackupFilesDir().getUsableSpace()<LocalEncoder.GRAPH_BYTES+64*1024*1024L)throw new IOException();
  File dest=model(c),tmp=new File(c.getNoBackupFilesDir(),"model.part");try{try(InputStream in=c.getContentResolver().openInputStream(uri);FileOutputStream f=new FileOutputStream(tmp)){Core.verified(in,f,LocalEncoder.GRAPH_BYTES,LocalEncoder.GRAPH_HASH,stop);f.getFD().sync();}if(stop.stopped())throw new InterruptedIOException();Os.rename(tmp.getAbsolutePath(),dest.getAbsolutePath());}finally{if(tmp.exists())tmp.delete();}
 }
 static NativeRun open(Context c,Core.Stop stop)throws Exception{
  if(!pageOK())throw new UnsupportedOperationException();File f=model(c);try(InputStream g=new FileInputStream(f)){Core.verified(g,null,LocalEncoder.GRAPH_BYTES,LocalEncoder.GRAPH_HASH,stop);}
  if(stop.stopped())throw new InterruptedIOException();NativeRun n=new NativeRun();try{System.loadLibrary("c++_shared");System.loadLibrary("djl_tokenizer");
   try(InputStream j=c.getAssets().open("tokenizer.json")){n.tok=new LocalTokenizer(j);}if(stop.stopped())throw new InterruptedIOException();
   n.enc=new LocalEncoder(n.tok,f.getAbsolutePath());return n;
  }catch(Exception|LinkageError|OutOfMemoryError e){n.close();throw e;}
 }
 public void close(){try{if(enc!=null)enc.close();}catch(Exception ignored){}finally{if(tok!=null)tok.close();enc=null;tok=null;}}
}
