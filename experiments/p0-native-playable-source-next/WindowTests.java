package lab.likerx.source;
public final class WindowTests {
 static void expect(long got,long want){if(got!=want)throw new AssertionError(got+" != "+want);}
 public static void main(String[] args){
  Window w=new Window(8,2,-1);expect(w.reported,6);expect(w.available(99),6);w.used(5);expect(w.pos,7);expect(w.available(99),1);w.used(1);expect(w.available(9),0);
  Window beyond=new Window(8,7,12);expect(beyond.reported,12);expect(beyond.available(12),1);
  Window eq=new Window(8,8,3);expect(eq.reported,3);expect(eq.available(1),0);
  Window big=new Window(Long.MAX_VALUE,1,Long.MAX_VALUE);expect(big.available(Integer.MAX_VALUE),65536);
  try{new Window(8,9,1);throw new AssertionError();}catch(IndexOutOfBoundsException ok){}
  try{new Window(8,0,-2);throw new AssertionError();}catch(IllegalArgumentException ok){}
  try{new Window(8,0,-1).used(9);throw new AssertionError();}catch(IndexOutOfBoundsException ok){}
  System.out.println("Window: 13 host checks passed incl. beyond EOF, bounded declared length, overflow and 64 KiB reads");
 }
}
