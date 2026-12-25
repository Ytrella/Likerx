package app.likerx.local;

import android.content.Context;
import android.graphics.*;
import android.media.*;
import android.net.Uri;
import android.util.Base64;
import com.googlecode.tesseract.android.TessBaseAPI;
import java.io.*;
import java.nio.*;
import java.util.*;
import org.json.JSONObject;
import org.vosk.Model;
import org.vosk.Recognizer;
import lab.likerx.tok.*;

// All inputs are local. Native sessions are shared and serialized across jobs.
final class LocalAnalysis {
  private final Context app;
  private final File root;
  private LocalEncoder encoder;
  private LocalTokenizer tokenizer;
  LocalAnalysis(Context c){app=c.getApplicationContext();root=new File(app.getNoBackupFilesDir(),"ai12");}
  private synchronized File asset(String path)throws Exception{
    File out=new File(root,path);
    if(out.isFile())return out;
    String[] children=app.getAssets().list("ai/"+path);
    if(children!=null&&children.length>0){
      for(String child:children)asset(path+"/"+child);
      return out;
    }
    out.getParentFile().mkdirs();
    File tmp=new File(out+".part");
    try(InputStream in=app.getAssets().open("ai/"+path);OutputStream dst=new FileOutputStream(tmp)){
      byte[] b=new byte[131072];int n;
      while((n=in.read(b))!=-1)dst.write(b,0,n);
    }
    if(!tmp.renameTo(out))throw new IOException();
    return out;
  }
  synchronized float[] vector(String text)throws Exception{
    if(encoder==null){
      System.loadLibrary("c++_shared");System.loadLibrary("djl_tokenizer");
      File graph=asset("model_qint8_arm64.onnx");
      try(InputStream in=new FileInputStream(graph)){
        if(!LocalEncoder.GRAPH_HASH.equals(Mp4Batch.hash(in,LocalEncoder.GRAPH_BYTES)))throw new IOException();
      }
      try(InputStream in=app.getAssets().open("ai/tokenizer.json")){
        tokenizer=new LocalTokenizer(in);
      }
      encoder=new LocalEncoder(tokenizer,graph.getPath());
    }
    return encoder.encode(new String[]{text})[0];
  }
  static String clean(String s,int max){
    if(s==null)return "";
    s=s.replaceAll("[\\p{Cntrl}\\s]+"," ").trim();
    if(s.length()<=max)return s;
    return s.substring(0,Character.isHighSurrogate(s.charAt(max-1))?max-1:max);
  }
  private static String tag(MediaMetadataRetriever m,int k){return clean(m.extractMetadata(k),200);}
  private static Bitmap frame(MediaMetadataRetriever m,long us,int edge){
    Bitmap b=m.getScaledFrameAtTime(us,MediaMetadataRetriever.OPTION_CLOSEST_SYNC,edge,edge);
    if(b==null)return null;
    if(b.getConfig()==Bitmap.Config.ARGB_8888)return b;
    Bitmap copy=b.copy(Bitmap.Config.ARGB_8888,false);b.recycle();return copy;
  }
  void preview(Uri uri,JSONObject data)throws Exception{
    MediaMetadataRetriever m=new MediaMetadataRetriever();
    try{
      m.setDataSource(app,uri);
      long ms=Long.parseLong(tag(m,MediaMetadataRetriever.METADATA_KEY_DURATION));
      data.put("duration",Math.max(1,Math.round(ms/1000.0)))
        .put("title",tag(m,MediaMetadataRetriever.METADATA_KEY_TITLE))
        .put("author",tag(m,MediaMetadataRetriever.METADATA_KEY_ARTIST))
        .put("width",tag(m,MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH))
        .put("height",tag(m,MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT))
        .put("audio","yes".equals(tag(m,MediaMetadataRetriever.METADATA_KEY_HAS_AUDIO)))
        .put("local",true);
      Bitmap b=frame(m,Math.min(ms*250,3000000L),320);
      if(b==null)b=frame(m,-1,320);
      if(b!=null){
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        b.compress(Bitmap.CompressFormat.JPEG,76,bytes);b.recycle();
        if(bytes.size()<74000)data.put("cover","data:image/jpeg;base64,"+Base64.encodeToString(bytes.toByteArray(),Base64.NO_WRAP));
      }
    }finally{m.release();}
  }
  String ocr(Uri uri,int seconds)throws Exception{
    asset("tessdata/rus.traineddata");asset("tessdata/eng.traineddata");
    TessBaseAPI api=new TessBaseAPI();
    MediaMetadataRetriever m=new MediaMetadataRetriever();
    try{
      if(!api.init(root.getAbsolutePath()+"/","rus+eng"))throw new IOException();
      api.setPageSegMode(11);
      m.setDataSource(app,uri);
      Set<String> lines=new LinkedHashSet<>();
      for(double ratio:new double[]{.15,.5,.85}){
        if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
        Bitmap b=frame(m,(long)(seconds*ratio*1000000),960);
        if(b==null)continue;
        try{
          api.setImage(b);
          String line=clean(OcrFilter.accept(api.getUTF8Text(),api.meanConfidence(),api.wordConfidences()),350);
          if(!line.isEmpty())lines.add(line);
        }finally{api.clear();b.recycle();}
      }
      return String.join(" ",lines);
    }finally{m.release();api.end();}
  }
  // Decode the first 30 s of audio. No microphone or intermediate WAV.
  String speech(Uri uri)throws Exception{
    MediaExtractor ex=new MediaExtractor();
    MediaCodec codec=null;
    try{
      ex.setDataSource(app,uri,null);
      String mime=null;MediaFormat fmt=null;
      for(int i=0;i<ex.getTrackCount();i++){
        MediaFormat f=ex.getTrackFormat(i);
        String type=f.getString(MediaFormat.KEY_MIME);
        if(type!=null&&type.startsWith("audio/")){ex.selectTrack(i);fmt=f;mime=type;break;}
      }
      if(fmt==null)return "";
      codec=MediaCodec.createDecoderByType(mime);
      codec.configure(fmt,null,null,0);codec.start();
      try(Model model=new Model(asset("ru").getPath());Recognizer rec=new Recognizer(model,16000f)){
        StringBuilder text=new StringBuilder();
        MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
        int channels=fmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT),rate=fmt.getInteger(MediaFormat.KEY_SAMPLE_RATE);
        int phase=0,samples=0,stalls=0;
        boolean end=false;
        while(samples<480000){
          if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
          if(!end){
            int slot=codec.dequeueInputBuffer(10000);
            if(slot>=0){
              long time=ex.getSampleTime();
              int size=time<0||time>=30000000?-1:ex.readSampleData(codec.getInputBuffer(slot),0);
              end=size<0;
              codec.queueInputBuffer(slot,0,Math.max(0,size),Math.max(0,time),end?MediaCodec.BUFFER_FLAG_END_OF_STREAM:0);
              if(!end)ex.advance();
            }
          }
          int slot=codec.dequeueOutputBuffer(info,10000);
          if(slot==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED){
            MediaFormat f=codec.getOutputFormat();
            channels=f.getInteger(MediaFormat.KEY_CHANNEL_COUNT);rate=f.getInteger(MediaFormat.KEY_SAMPLE_RATE);
            if(f.containsKey(MediaFormat.KEY_PCM_ENCODING)&&f.getInteger(MediaFormat.KEY_PCM_ENCODING)!=AudioFormat.ENCODING_PCM_16BIT)throw new IOException();
          }
          if(slot<0){if(++stalls>400)throw new IOException();continue;}
          stalls=0;
          try{
            if(channels<1||channels>16||rate<8000||rate>384000)throw new IOException();
            if(info.size>0){
              ByteBuffer b=codec.getOutputBuffer(slot).order(ByteOrder.LITTLE_ENDIAN);
              b.position(info.offset);b.limit(info.offset+info.size);
              short[] mono=new short[info.size/channels+2];int count=0;
              while(b.remaining()>=2*channels){
                int total=0;for(int ch=0;ch<channels;ch++)total+=b.getShort();
                phase+=16000;
                while(phase>=rate){phase-=rate;mono[count++]=(short)(total/channels);}
              }
              samples+=count;
              if(count>0&&rec.acceptWaveForm(mono,count))text.append(new JSONObject(rec.getResult()).optString("text")).append(' ');
            }
          }finally{codec.releaseOutputBuffer(slot,false);}
          if((info.flags&MediaCodec.BUFFER_FLAG_END_OF_STREAM)!=0)break;
        }
        return clean(text.append(new JSONObject(rec.getFinalResult()).optString("text")).toString(),1400);
      }
    }finally{if(codec!=null)codec.release();ex.release();}
  }
}
