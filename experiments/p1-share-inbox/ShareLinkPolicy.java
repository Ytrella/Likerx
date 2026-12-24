import java.net.URI;
import java.net.URISyntaxException;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Isolated pure function: no Android context, IO, persistence, outbound intents, or network. */
final class ShareLinkPolicy {
 static final class R { final String status,id,link; R(String s,String i,String u){status=s;id=i;link=u;} }
 private static R no(String status){return new R(status,null,null);}
 // Lab contract, not a complete catalogue of platform link shapes or username/ID limits.
 private static final Pattern POST=Pattern.compile("/(@[a-zA-Z0-9._]{1,64})/video/([1-9][0-9]{0,19})/?");
 private static final Pattern SHORT=Pattern.compile("/[a-zA-Z0-9_-]{1,96}/?");
 private static final Pattern T=Pattern.compile("/t/[a-zA-Z0-9_-]{1,96}/?");
 static R inspect(String action,String mime,String text,boolean hasAttachment,String postHost,String opaqueHost){
  if(!"android.intent.action.SEND".equals(action)||!"text/plain".equalsIgnoreCase(mime))return no("NOT_TEXT_SHARE");
  if(hasAttachment)return no("ATTACHMENT");
  if(text==null||text.isEmpty())return no("NO_TEXT");
  if(text.length()>4096)return no("TOO_LONG");
  for(int k=0;k<text.length();){int c=text.codePointAt(k); if((Character.isISOControl(c)&&c!='\n'&&c!='\r'&&c!='\t')||Character.getType(c)==Character.FORMAT)return no("BAD_TEXT");k+=Character.charCount(c);}
  int sep=text.indexOf("://"); if(sep<0)return no("NO_URL"); if(text.indexOf("://",sep+3)>=0)return no("AMBIGUOUS");
  int start=sep,end=sep+3;while(start>0&&isSchemeChar(text.charAt(start-1)))start--;
  if(start==sep||(start>0&&!Character.isWhitespace(text.charAt(start-1))))return no("BAD_BOUNDARY");
  while(end<text.length()&&!Character.isWhitespace(text.charAt(end)))end++;
  if(end-start>2048)return no("LONG_URL");
  try{
   URI u=new URI(text.substring(start,end));String host=u.getHost();
   if(!"https".equalsIgnoreCase(u.getScheme())||u.isOpaque()||host==null||u.getRawUserInfo()!=null||u.getPort()!=-1||!host.equalsIgnoreCase(u.getRawAuthority()))return no("UNTRUSTED");
   host=host.toLowerCase(Locale.ROOT);boolean post=host.equals(postHost), shorter=host.equals(opaqueHost);if(!post&&!shorter)return no("UNTRUSTED");
   String path=u.getRawPath();if(path==null)return no("UNSUPPORTED_PATH");Matcher p=POST.matcher(path);
   if(post&&p.matches())return new R("POST_REF",p.group(2),"https://"+host+"/"+p.group(1)+"/video/"+p.group(2));
   if((shorter&&SHORT.matcher(path).matches())||(post&&T.matcher(path).matches())){
    if(u.getRawQuery()!=null||u.getRawFragment()!=null)return no("OPAQUE_REVIEW");
    return new R("OPAQUE_REF",null,"https://"+host+path);
   }
   return no("UNSUPPORTED_PATH");
  }catch(URISyntaxException invalid){return no("UNTRUSTED");}
 }
 private static boolean isSchemeChar(char c){return c>='a'&&c<='z'||c>='A'&&c<='Z'||c>='0'&&c<='9'||c=='+'||c=='-'||c=='.';}
}
