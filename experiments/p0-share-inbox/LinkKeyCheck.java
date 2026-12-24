package lab.connect.shareinbox;
public final class LinkKeyCheck {
 public static void main(String[] args){
  LinkKey a=LinkKey.parse(LinkKey.CONTROL),b=LinkKey.parse("https://www.tiktok.com/share/video/7558116309083475230/?utm_source=share");
  if(a==null||b==null||!a.key.equals(b.key)||!"7558116309083475230".equals(a.postId))throw new AssertionError("exact ID dedup");
  if(LinkKey.scan("Смотри "+LinkKey.CONTROL+"! "+b.url).size()!=2)throw new AssertionError("ordinary shared text");
  if(LinkKey.parse("https://www.tiktok.com.evil.example/video/7558116309083475230")!=null)throw new AssertionError("unsafe host");
  if(LinkKey.parse("https://www.tiktokv.com/share/video/7558116309083475230/")==null)throw new AssertionError("existing archive alias");
  System.out.println("LinkKey: exact public control ID/alias, ordinary shared text, host gate checked. No network.");
 }
}
