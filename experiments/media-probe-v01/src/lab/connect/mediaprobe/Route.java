package lab.connect.mediaprobe;
final class Route {
 static String decide(String a,String m,boolean grant,String scheme,boolean authority,int count){
  if(!"android.intent.action.SEND".equals(a)&&!"android.intent.action.SEND_MULTIPLE".equals(a))return "UNSUPPORTED";
  if("text/plain".equalsIgnoreCase(m))return count==0?"TEXT":"TEXT_WITH_ATTACHMENT";
  if(m==null||!m.regionMatches(true,0,"video/",0,6))return "UNSUPPORTED";
  if(count>1)return "MULTIPLE"; if(count<1)return "NO_FILE";
  if(!"content".equals(scheme)||!authority)return "UNSAFE_URI";
  if(!grant)return "NO_GRANT";return "VIDEO";
 }
}
