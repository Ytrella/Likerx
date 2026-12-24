package lab.likerx.source;
/** Pure byte window with the actual Media3 DataSource.open contract, independent of networking. */
final class Window {
 final long reported; long pos,remaining;
 Window(long size,long offset,long length){
  if(size<0||offset<0||length< -1)throw new IllegalArgumentException();
  if(offset>size)throw new IndexOutOfBoundsException();
  pos=offset;remaining=length<0?size-offset:Math.min(length,size-offset);reported=length<0?remaining:length;
 }
 int available(int wanted){if(wanted<0)throw new IllegalArgumentException();return (int)Math.min(Math.min(65536L,remaining),wanted);}
 void used(int n){if(n<=0||n>remaining||n>65536)throw new IndexOutOfBoundsException();pos+=n;remaining-=n;}
}
