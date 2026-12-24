import java.util.*;
public class ShareLinkSelfTest {
 static final String S="android.intent.action.SEND", M="text/plain", ROOT="https://video.example.invalid", SHORT="https://go.example.invalid", P="/@fixture/video/731",L=ROOT+P;
 static int n; static final Map<String,Integer> outcomes=new TreeMap<String,Integer>();
 static void expect(String name,String a,String m,String x,boolean binary,String out,String id,String link){
  ShareLinkPolicy.R r=ShareLinkPolicy.inspect(a,m,x,binary,"video.example.invalid","go.example.invalid");
  if(!r.status.equals(out)||!Objects.equals(r.id,id)||!Objects.equals(r.link,link))throw new AssertionError(name+" expected="+out+" actual="+r.status);
  n++;outcomes.put(out,outcomes.getOrDefault(out,0)+1);
 }
 static void ok(String name,String x){expect(name,S,M,x,false,"POST_REF","731",L);}
 static void reject(String name,String x,String why){expect(name,S,M,x,false,why,null,null);}
 static String repeat(String s,int n){StringBuilder b=new StringBuilder();for(int i=0;i<n;i++)b.append(s);return b.toString();}
 public static void main(String[] args){
  ok("bare",L);ok("title and tracking","Учебная строка\n"+L+"?tracking=private-test#fixture");ok("host/scheme case","HTTPS://VIDEO.EXAMPLE.INVALID"+P);ok("trailing slash",L+"/");ok("caption after",L+"\nУчебное описание");
  expect("preserve literal id",S,M,ROOT+"/@fake.user_2/video/9007199254740993",false,"POST_REF","9007199254740993",ROOT+"/@fake.user_2/video/9007199254740993");
  expect("opaque no query remains unidentified",S,M,SHORT+"/Fixture2/",false,"OPAQUE_REF",null,SHORT+"/Fixture2/");
  expect("opaque /t/ link",S,M,ROOT+"/t/Fixture2/",false,"OPAQUE_REF",null,ROOT+"/t/Fixture2/");
  reject("opaque query not silently dropped",SHORT+"/Fixture2/?token=fixture","OPAQUE_REVIEW");
  reject("profile isn't video",ROOT+"/@fixture","UNSUPPORTED_PATH");reject("photo deliberately unsupported",ROOT+"/@fixture/photo/731","UNSUPPORTED_PATH");
  reject("nonnumeric id",ROOT+"/@fixture/video/NaN","UNSUPPORTED_PATH");reject("oversize id",ROOT+"/@fixture/video/"+repeat("9",21),"UNSUPPORTED_PATH");reject("leading zero is not normalised",ROOT+"/@fixture/video/0731","UNSUPPORTED_PATH");
  reject("query cannot manufacture id",ROOT+"/?id=731","UNSUPPORTED_PATH");reject("percent encoded path",ROOT+"/%40fixture/video/731","UNSUPPORTED_PATH");reject("escaped separator",ROOT+"/@fixture%2fvideo%2f731","UNSUPPORTED_PATH");
  reject("extra suffix",ROOT+P+"/extra","UNSUPPORTED_PATH");reject("multiple web references",L+" "+L,"AMBIGUOUS");reject("nested scheme",ROOT+"/?next="+L,"AMBIGUOUS");reject("foreign host", "https://other.example.invalid"+P,"UNTRUSTED");
  reject("suffix bait","https://video.example.invalid.other.invalid"+P,"UNTRUSTED");reject("userinfo","https://user@video.example.invalid"+P,"UNTRUSTED");reject("alternate port","https://video.example.invalid:443"+P,"UNTRUSTED");
  reject("http","http://video.example.invalid"+P,"UNTRUSTED");reject("file","file:///test","UNTRUSTED");reject("content URI","content://fixture/slug","UNTRUSTED");reject("app scheme","intent://fixture/slug","UNTRUSTED");
  reject("format/bidi marker","abc\u202e "+L,"BAD_TEXT");reject("invisible separator",L+"\u200b","BAD_TEXT");reject("raw control",L+"\u0000","BAD_TEXT");reject("URL in punctuation","("+L+")","BAD_BOUNDARY");
  reject("two separated schemes",L+"\tcontent://fixture/part","AMBIGUOUS");reject("missing",null,"NO_TEXT");reject("empty","","NO_TEXT");reject("caption only","Нет ссылки","NO_URL");reject("too much text",repeat("a",4097),"TOO_LONG");reject("long URL",L+"?"+repeat("a",2100),"LONG_URL");
  expect("text with binary",S,M,L,true,"ATTACHMENT",null,null);expect("different action","android.intent.action.VIEW",M,L,false,"NOT_TEXT_SHARE",null,null);expect("multiple action","android.intent.action.SEND_MULTIPLE",M,L,false,"NOT_TEXT_SHARE",null,null);expect("nontext MIME",S,"video/mp4",L,false,"NOT_TEXT_SHARE",null,null);expect("no MIME",S,null,L,false,"NOT_TEXT_SHARE",null,null);
  System.out.println("PASS "+n+"/"+n+" fixed fixtures; outcomes="+outcomes);
 }
}
