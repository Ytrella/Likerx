package lab.connect.shareinbox;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Port of public/import.js canonical() from Likerx dev/local-merge 5730c8f; no URL fetch. */
public final class LinkKey {
    public static final String CONTROL="https://www.tiktok.com/@realdonaldtrump/video/7558116309083475230";
    private static final Pattern RAW=Pattern.compile("^(?:https?://)?([^/?#]+)(/[^?#]*)",Pattern.CASE_INSENSITIVE);
    private static final Pattern HOST=Pattern.compile("^(?:(?:www|m|vm|vt)\\.)?tiktok\\.com$",Pattern.CASE_INSENSITIVE);
    private static final Pattern LEGACY=Pattern.compile("^(?:www\\.)?tiktokv\\.com$",Pattern.CASE_INSENSITIVE);
    private static final Pattern PATH=Pattern.compile("^/(?:@[\\p{L}\\p{N}_.-]{1,100}/(?:video|photo)|share/(?:video|photo)|video|v)/(\\d{5,24})(?:\\.html)?/?$");
    private static final Pattern SHORT=Pattern.compile("^/([A-Za-z0-9_-]{3,100})/?$");
    private static final Pattern T=Pattern.compile("^/t/([A-Za-z0-9_-]{3,100})/?$");
    private static final Pattern SCAN=Pattern.compile("(?:^|[\\s(<\"'«“，,;])((?:https?://|(?:[\\w]+\\.)?tiktokv?\\.com/)[^\\s<>\"'«»“”]+)",Pattern.CASE_INSENSITIVE);
    public final String key, url, postId, state;
    private LinkKey(String key,String url,String postId,String state){this.key=key;this.url=url;this.postId=postId;this.state=state;}
    public static LinkKey parse(String in){
        if(in==null||in.length()>4096)return null;
        String s=in.trim(); if(s.matches("(?s).*[\\s\\\\].*"))return null;
        Matcher raw=RAW.matcher(s);if(!raw.find())return null;
        String host=raw.group(1).toLowerCase(Locale.ROOT),path=raw.group(2);
        boolean legacy=LEGACY.matcher(host).matches()&&path.matches("^/share/video/\\d{5,24}/?$");
        if(!legacy&&!HOST.matcher(host).matches())return null;
        boolean shortHost=host.startsWith("vm.")||host.startsWith("vt.");
        Matcher code=(shortHost?SHORT:T).matcher(path);
        if(code.matches()){
            String url="https://"+(shortHost?host+"/":"www.tiktok.com/t/")+code.group(1)+"/";
            return new LinkKey("short:"+url,url,null,"PENDING_SHORT_RESOLUTION");
        }
        if(shortHost)return null;
        Matcher m=PATH.matcher(path);if(!m.matches())return null;
        return new LinkKey("post:"+m.group(1),"https://www.tiktok.com"+path,m.group(1),"PENDING_METADATA");
    }
    public static List<LinkKey> scan(CharSequence text){
        List<LinkKey> out=new ArrayList<>();if(text==null)return out;
        Matcher m=SCAN.matcher(text.subSequence(0,Math.min(text.length(),8192)));
        while(m.find()&&out.size()<50){String raw=m.group(1).replaceFirst("[.,;!?\\)\\]\\}]+$","");LinkKey item=parse(raw);if(item!=null)out.add(item);}
        return out;
    }
}
