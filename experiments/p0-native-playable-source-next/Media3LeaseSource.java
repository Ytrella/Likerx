package lab.likerx.source;
import android.net.Uri;
import androidx.media3.common.C;
import androidx.media3.common.MediaItem;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.util.UnstableApi;
import androidx.media3.datasource.BaseDataSource;
import androidx.media3.datasource.DataSource;
import androidx.media3.datasource.DataSourceException;
import androidx.media3.datasource.DataSpec;
import androidx.media3.exoplayer.source.MediaSource;
import androidx.media3.exoplayer.source.ProgressiveMediaSource;
import androidx.media3.exoplayer.upstream.DefaultLoadErrorHandlingPolicy;
import androidx.media3.exoplayer.upstream.LoadErrorHandlingPolicy;
import androidx.media3.extractor.mp4.Mp4Extractor;
import java.io.IOException;
/** Compiled contract, not an HTTP/TikTok client. One factory = one separately verified grant+generation.
 * No network fallback, playlist/redirect resolver, DRM, or cookies anywhere in this adapter. */
@UnstableApi public final class Media3LeaseSource extends BaseDataSource {
 // Opaque, internal; never build URI/mediaId from an untrusted link, username or file path.
 private static final Uri SENTINEL=Uri.parse("likerx-source://granted/item");
 public interface Lease extends AutoCloseable{
  long size(); void check() throws IOException;
  // Must fill EXACTLY n bytes for this grant/version or throw, incl. fresh rights/representation validation.
  void readExact(long at,byte[] out,int n)throws IOException;
  @Override void close()throws IOException;
 }
 public interface Registry{Lease acquireSameGrantAndVersion()throws IOException;}
 private final Registry registry;private Lease lease;private boolean opened;private Window window;private byte[] scratch;
 public Media3LeaseSource(Registry registry,boolean isNetwork){super(isNetwork);this.registry=registry;}
 public static MediaSource media(Registry registry,boolean isNetwork){
  DataSource.Factory factory=new DataSource.Factory(){@Override public DataSource createDataSource(){return new Media3LeaseSource(registry,isNetwork);}};
  // Only non-fragmented progressive MP4 in this spike. No generic URI-routing DataSource or DRM config.
  return new ProgressiveMediaSource.Factory(factory,Mp4Extractor.FACTORY)
   .setLoadErrorHandlingPolicy(new DefaultLoadErrorHandlingPolicy(){
    @Override public long getRetryDelayMsFor(LoadErrorHandlingPolicy.LoadErrorInfo e){return C.TIME_UNSET;}
    @Override public LoadErrorHandlingPolicy.FallbackSelection getFallbackSelectionFor(LoadErrorHandlingPolicy.FallbackOptions o,LoadErrorHandlingPolicy.LoadErrorInfo e){return null;}
   }).createMediaSource(new MediaItem.Builder().setUri(SENTINEL).setMimeType("video/mp4").build());
 }
 @Override public long open(DataSpec s)throws IOException{
  if(lease!=null||opened||!SENTINEL.equals(s.uri)||s.httpMethod!=DataSpec.HTTP_METHOD_GET||s.httpBody!=null||!s.httpRequestHeaders.isEmpty()||s.uriPositionOffset!=0)throw new IOException("unsupported source request");
  transferInitializing(s);Lease candidate=registry.acquireSameGrantAndVersion();
  if(candidate==null)throw new IOException("no granted source");
  try{candidate.check();Window w;
   try{w=new Window(candidate.size(),s.position,s.length);}catch(IndexOutOfBoundsException e){throw new DataSourceException(PlaybackException.ERROR_CODE_IO_READ_POSITION_OUT_OF_RANGE);}catch(IllegalArgumentException e){throw new IOException("invalid bounds");}
   scratch=new byte[65536];window=w;lease=candidate;opened=true;transferStarted(s);return w.reported;
  }catch(IOException|RuntimeException ex){if(lease==null)candidate.close();throw ex;}
 }
 @Override public int read(byte[] dst,int offset,int len)throws IOException{
  if(!opened||lease==null)throw new IOException("closed");
  if(offset<0||len<0||offset>dst.length-len)throw new IOException("bad destination");
  if(len==0)return 0;lease.check();int n=window.available(len);if(n==0)return C.RESULT_END_OF_INPUT;
  lease.readExact(window.pos,scratch,n);lease.check();System.arraycopy(scratch,0,dst,offset,n);window.used(n);bytesTransferred(n);return n;
 }
 @Override public Uri getUri(){return opened?SENTINEL:null;}
 @Override public void close()throws IOException{
  Lease old=lease;lease=null;window=null;if(scratch!=null)java.util.Arrays.fill(scratch,(byte)0);scratch=null;
  try{if(old!=null)old.close();}finally{if(opened){opened=false;transferEnded();}}
 }
}
