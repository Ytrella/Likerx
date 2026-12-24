package lab.likerx.research;
import java.util.Map;
import static lab.likerx.research.Availability.*;

/** Adapter for the already-local, authorized bridge response from Connect 0.5 Publication.lookup.
 * Do not invoke on arbitrary network/web messages, or on a persisted stale operation generation.
 * Pass original JSON types; independentlyBoundId must come from a verified provider result bound
 * to this request, not from its caller/request ID or an echoed field. Pass null when unknown.
 * No network, data collection, log, regex over page HTML, thumbnail decode or raw-body retention.
 */
public final class Lookup05 {
    private Lookup05(){}
    private static Event simple(String id,String scope,long at,Code c){
        return new Event(id,null,scope,Source.ANDROID_LOOKUP,c,at);
    }
    private static boolean text(Object x){
        if(!(x instanceof String))return false;
        String s=(String)x; int limit=Math.min(s.length(),16384);
        for(int i=0;i<limit;){
            int cp=s.codePointAt(i);i+=Character.charCount(cp);
            if(!Character.isISOControl(cp)&&!Character.isWhitespace(cp)&&!Character.isSpaceChar(cp)
               &&Character.getType(cp)!=Character.FORMAT)return true;
        }return false;
    }
    public static Event fromNative(String id,String independentlyBoundId,String scope,long at,int wrapperHttp,Map<String,?> inner){
        if(wrapperHttp!=200||inner==null)return simple(id,scope,at,Code.RESULT_FAILED);
        if(inner.containsKey("error")){
            Object v=inner.get("error");
            if("pause".equals(v))return simple(id,scope,at,Code.SOURCE_GATE_PAUSED);
            if("id".equals(v))return simple(id,scope,at,Code.BINDING_FAILED);
            if(v instanceof String&&((String)v).matches("HTTP [345][0-9]{2}"))
                return http(Source.ANDROID_LOOKUP,id,scope,at,Integer.parseInt(((String)v).substring(5)));
            return simple(id,scope,at,Code.RESULT_FAILED); // includes ambiguous "network" in build 0.5
        }
        Object bound=inner.get("id");
        if(!(bound instanceof String)||!id.equals(bound)||!id.equals(independentlyBoundId))return simple(id,scope,at,Code.BINDING_FAILED);
        Object d=inner.get("duration");
        boolean seconds=(d instanceof Integer||d instanceof Long||d instanceof Short)&&((Number)d).longValue()>0;
        // 0.5 defaults absent duration to 0. "cover" is not evidence of text or playback.
        boolean usable=text(inner.get("caption"))||text(inner.get("author"))||seconds;
        return new Event(id,(String)bound,scope,Source.ANDROID_LOOKUP,
            usable?Code.FIELDS_RETURNED:Code.BOUND_NO_FIELDS,at);
    }
}
