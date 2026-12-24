import static lab.likerx.research.Availability.*;
import lab.likerx.research.Availability;
import lab.likerx.research.Lookup05;
import java.util.*;

public class AvailabilityTest {
    static String id = "9007199254740993", other = "9007199254740992", ctx = "scope_a";
    static long T = 200000;
    static int pass;
    static void ok(boolean p) { if(!p) throw new AssertionError(); }
    static void eq(Object a,Object b){ if(!Objects.equals(a,b)) throw new AssertionError(a+" != "+b); }
    static void test(String s,Runnable r){r.run(); pass++; System.out.println("PASS "+s);}
    static Event e(Source s, Code c, String matched, long at){return new Event(id,matched,ctx,s,c,at);}
    static Snapshot eval(long t,Event... e){return classify(id,ctx,t,Arrays.asList(e));}
    static void denies(Runnable r){try{r.run();}catch(IllegalArgumentException ex){return;}throw new AssertionError("accepted");}
    public static void main(String[] args) {
        test("launch + metadata failure + embed failure: no post verdict",()->{
            Snapshot v=eval(T,e(Source.ANDROID_INTENT,Code.LAUNCHED,null,T),
              e(Source.OEMBED,Code.HTTP_GENERIC_4XX,null,T),e(Source.EMBED_PLAYER,Code.PLAYER_FAILURE,null,T));
            eq(v.post(),Post.UNKNOWN);eq(v.get(Lane.LAUNCH).state,State.HANDED_OFF);
            eq(v.get(Lane.METADATA).state,State.FAILED_UNSPECIFIED);eq(v.get(Lane.EMBED).state,State.PLAYBACK_FAILED);
        });
        test("same symptoms plus exact original visually seen",()->{
            Snapshot v=eval(T,e(Source.TIKTOK_UI,Code.RENDERED,id,T),e(Source.OEMBED,Code.NO_FIELDS,null,T),
              e(Source.EMBED_PLAYER,Code.PLAYER_RATE_LIMIT,null,T));
            eq(v.post(),Post.ACCESSIBLE);eq(v.get(Lane.ORIGINAL).source,Source.TIKTOK_UI);
            eq(v.get(Lane.EMBED).state,State.RATE_LIMITED);eq(v.get(Lane.METADATA).state,State.NO_METADATA);
        });
        test("explicit TikTok UI labels apply only to this viewer context",()->{
            Code[] c={Code.REMOVED_NOTICE,Code.PRIVATE_NOTICE,Code.REGION_NOTICE,Code.TEMPORARY_NOTICE,Code.GENERIC_NOTICE};
            Post[] p={Post.REMOVED,Post.PRIVATE,Post.REGION_RESTRICTED,Post.TEMPORARILY_UNAVAILABLE,Post.UNKNOWN};
            for(int i=0;i<c.length;i++){Event x=e(Source.TIKTOK_UI,c[i],id,T);eq(eval(T,x).post(),p[i]);eq(classify(id,"scope_b",T,Arrays.asList(x)).post(),Post.UNKNOWN);}
        });
        test("invalid content ID cannot be asserted from requested ID",()->{
            for(String actual:new String[]{other,null,"09007199254740993"}) {
                Snapshot v=eval(T,e(Source.TIKTOK_UI,Code.PRIVATE_NOTICE,actual,T));eq(v.post(),Post.UNKNOWN);
                eq(v.unbound,1);
            }
        });
        test("wrong target/returned IDs and leading zeros are separate",()->{
            Event x=new Event(other,id,ctx,Source.TIKTOK_UI,Code.RENDERED,T);
            eq(eval(T,x).post(),Post.UNKNOWN);
            String z="00022";eq(classify(z,ctx,T,Arrays.asList(new Event(z,z,ctx,Source.TIKTOK_UI,Code.RENDERED,T))).post(),Post.ACCESSIBLE);
            eq(classify("22",ctx,T,Arrays.asList(new Event(z,z,ctx,Source.TIKTOK_UI,Code.RENDERED,T))).post(),Post.UNKNOWN);
        });
        test("reject undocumented source or scope misuse",()->{
            denies(()->e(Source.ARCHIVE,Code.REMOVED_NOTICE,id,T));
            denies(()->e(Source.OEMBED,Code.PRIVATE_NOTICE,id,T));
            denies(()->e(Source.ANDROID_INTENT,Code.RENDERED,id,T));
            denies(()->new Event("１２",null,ctx,Source.ANDROID_INTENT,Code.LAUNCHED,T));
            denies(()->new Event(id,id,"https://private",Source.TIKTOK_UI,Code.RENDERED,T));
        });
        test("generic HTTP failures never classify the post itself",()->{
            int[] codes={401,403,404,410,451,429,500,503,302,200,418};
            for(int h:codes){Event x=http(Source.OEMBED,id,ctx,T,h);Snapshot v=eval(T,x);eq(v.post(),Post.UNKNOWN);}
            eq(eval(T,http(Source.OEMBED,id,ctx,T,429)).get(Lane.METADATA).state,State.RATE_LIMITED);
            eq(eval(T,http(Source.OEMBED,id,ctx,T,503)).get(Lane.METADATA).state,State.TEMPORARY_FAILURE);
            eq(eval(T,http(Source.OEMBED,id,ctx,T,401)).get(Lane.METADATA).state,State.ACCESS_DENIED);
            eq(eval(T,http(Source.OEMBED,id,ctx,T,200)).get(Lane.METADATA).state,State.UNVERIFIED_RESPONSE);
            denies(()->http(Source.TIKTOK_UI,id,ctx,T,404));
        });
        test("embed errors classify only their surface; code 2005 alone not stable",()->{
            int[] n={1001,2001,3001,3002,2005,2005};String[] hint={"","","","","","TOO_MANY_REQUESTS"};
            State[] want={State.INVALID_OR_NOT_FOUND,State.TEMPORARY_FAILURE,State.PLAYBACK_FAILED,State.AUTOPLAY_DENIED,State.FAILED_UNSPECIFIED,State.RATE_LIMITED};
            for(int i=0;i<n.length;i++){
                Event x=embedError(id,ctx,T,n[i],hint[i]);Snapshot v=eval(T,x);
                eq(v.post(),Post.UNKNOWN);eq(v.get(Lane.EMBED).state,want[i]);
            }
        });
        test("exact public metadata is not playback; no fields is not deletion",()->{
            Snapshot v=eval(T,e(Source.DISPLAY_API,Code.FIELDS_RETURNED,id,T));
            eq(v.post(),Post.UNKNOWN);eq(v.get(Lane.METADATA).state,State.FIELDS_AVAILABLE);
            eq(eval(T,e(Source.DISPLAY_API,Code.NO_FIELDS,null,T)).post(),Post.UNKNOWN);
            eq(eval(T,e(Source.OEMBED,Code.FIELDS_RETURNED,other,T)).unbound,1);
        });
        test("external citation or historical archive says nothing about present public visibility",()->{
            Snapshot v=eval(T,e(Source.ARCHIVE,Code.REFERENCE,id,T));eq(v.post(),Post.UNKNOWN);
            eq(v.get(Lane.REFERENCE).state,State.REFERENCE_ONLY);
        });
        test("own post no longer public has no categorical reason",()->{
            for(Code c:new Code[]{Code.OWN_BECAME_PUBLIC,Code.OWN_NO_LONGER_PUBLIC}){
                Snapshot v=eval(T,e(Source.OWN_PUBLISH_WEBHOOK,c,id,T));eq(v.post(),Post.UNKNOWN);
                eq(v.get(Lane.PUBLIC_VISIBILITY).state,c==Code.OWN_BECAME_PUBLIC?State.PUBLIC_REPORTED:State.NOT_PUBLIC_UNSPECIFIED);
            }
            eq(eval(T,e(Source.OWN_PUBLISH_WEBHOOK,Code.OWN_NO_LONGER_PUBLIC,null,T)).unbound,1);
        });
        test("expiry of asset separates cover/read grant, never delete original",()->{
            Snapshot v=eval(T,e(Source.COVER_ASSET,Code.KNOWN_URL_EXPIRED,null,T),e(Source.LOCAL_PLAYER,Code.PLAYED,id,T));
            eq(v.post(),Post.UNKNOWN);eq(v.get(Lane.COVER).state,State.REFERENCE_EXPIRED);
            eq(v.get(Lane.LOCAL_MEDIA).state,State.PLAYED);
            eq(eval(T,http(Source.COVER_ASSET,id,ctx,T,403)).get(Lane.COVER).state,State.ACCESS_DENIED);
        });
        test("later permission loss invalidates playable, even after it gets stale",()->{
            Event a=e(Source.LOCAL_PLAYER,Code.PLAYED,id,T),b=e(Source.LOCAL_PLAYER,Code.LOCAL_ACCESS_LOST,id,T+1);
            eq(eval(T+2,a,b).get(Lane.LOCAL_MEDIA).state,State.LOCAL_ACCESS_LOST);
            eq(eval(T+90000,b,a).get(Lane.LOCAL_MEDIA).state,State.UNKNOWN);
        });
        test("embed ready/rendered/playing are different",()->{
            eq(eval(T,e(Source.EMBED_PLAYER,Code.READY,null,T)).get(Lane.EMBED).state,State.READY_ONLY);
            Snapshot v=eval(T,e(Source.EMBED_PLAYER,Code.PLAYED,id,T));eq(v.post(),Post.UNKNOWN);eq(v.get(Lane.EMBED).state,State.PLAYED);
            eq(eval(T,e(Source.EMBED_PLAYER,Code.PLAYED,other,T)).get(Lane.EMBED).state,State.UNKNOWN);
        });
        test("new contradictory notice replaces earlier one; tie conflicts",()->{
            Event a=e(Source.TIKTOK_UI,Code.RENDERED,id,T),b=e(Source.TIKTOK_UI,Code.REMOVED_NOTICE,id,T),
                 c=e(Source.TIKTOK_UI,Code.PRIVATE_NOTICE,id,T+5);
            for(List<Event> l:Arrays.asList(Arrays.asList(a,b,a),Arrays.asList(b,a))) {
                Snapshot v=classify(id,ctx,T,l);eq(v.post(),Post.UNKNOWN);eq(v.get(Lane.ORIGINAL).state,State.CONFLICT);
            }
            eq(eval(T+5,c,b,a).post(),Post.PRIVATE);eq(eval(T,b,b).post(),Post.REMOVED);
        });
        test("different metadata sources: actual fields survive an independent miss",()->{
            Event a=e(Source.DISPLAY_API,Code.FIELDS_RETURNED,id,T),b=e(Source.OEMBED,Code.NO_FIELDS,null,T);
            for(List<Event> l:Arrays.asList(Arrays.asList(a,b,a),Arrays.asList(b,a,a))) { Snapshot v=classify(id,ctx,T,l); eq(v.get(Lane.METADATA).state,State.FIELDS_AVAILABLE);eq(v.get(Source.OEMBED).state,State.NO_METADATA); }
        });
        test("timestamps required: future ignored, TTL boundary closed, no resurrections",()->{
            Event a=e(Source.TIKTOK_UI,Code.RENDERED,id,T);
            eq(eval(T-1,a).post(),Post.UNKNOWN);
            Snapshot v=eval(T+86400,a);eq(v.post(),Post.UNKNOWN);eq(v.get(Lane.ORIGINAL).at,T);
            ok(v.get(Lane.ORIGINAL).expired);
            Event b=e(Source.TIKTOK_UI,Code.GENERIC_NOTICE,id,T+100);eq(eval(T+101,b,a).post(),Post.UNKNOWN);
        });
        test("region/epoch change never inherits a published or private judgment",()->{
            Event a=e(Source.TIKTOK_UI,Code.REGION_NOTICE,id,T);
            Snapshot v=classify(id,"epoch_b",T,Arrays.asList(a));eq(v.post(),Post.UNKNOWN);eq(v.get(Lane.ORIGINAL).at,0L);
        });
        test("0.5 exact ID not available: routed original != observed readable post; unknown lookup/embedded error",()->{
            Snapshot v=eval(T,e(Source.ANDROID_INTENT,Code.EXTERNAL_OPENED,null,T),
              e(Source.ANDROID_LOOKUP,Code.RESULT_FAILED,null,T),e(Source.EMBED_PLAYER,Code.PLAYER_UNKNOWN,null,T));
            eq(v.get(Lane.LAUNCH).state,State.EXTERNAL_OPENED);eq(v.post(),Post.UNKNOWN);
            eq(v.get(Lane.METADATA).state,State.FAILED_UNSPECIFIED);
            eq(v.get(Lane.EMBED).state,State.FAILED_UNSPECIFIED);eq(v.get(Lane.LOCAL_MEDIA).state,State.UNKNOWN);
        });
        test("photo visible is not video playback; album kind is orthogonal to availability",()->{
            Event p=e(Source.FORMAT_OBSERVER,Code.IS_PHOTO_OR_ALBUM,id,T),q=e(Source.EMBED_PLAYER,Code.IMAGE_SHOWN,id,T);
            Snapshot v=eval(T,p,q);eq(v.get(Lane.FORMAT).state,State.PHOTO_OR_ALBUM);eq(v.post(),Post.UNKNOWN);
            eq(v.get(Lane.EMBED).state,State.IMAGE_SHOWN);eq(eval(T,q).get(Lane.FORMAT).state,State.UNKNOWN);
            eq(eval(T,e(Source.FORMAT_OBSERVER,Code.IS_VIDEO,other,T)).get(Lane.FORMAT).state,State.UNKNOWN);
            eq(eval(T,p,e(Source.FORMAT_OBSERVER,Code.IS_VIDEO,id,T)).get(Lane.FORMAT).state,State.CONFLICT);
        });
        test("positive HTTP envelope is not a successful inner lookup",()->{
            Snapshot v=eval(T,e(Source.ANDROID_LOOKUP,Code.RESULT_FAILED,null,T),http(Source.OEMBED,id,ctx,T,200));
            eq(v.get(Source.OEMBED).state,State.UNVERIFIED_RESPONSE);
            eq(v.get(Source.ANDROID_LOOKUP).state,State.FAILED_UNSPECIFIED);eq(v.post(),Post.UNKNOWN);
        });
        test("0.5 inner exact fields/pause/typed error override outer 200",()->{
            Map<String,Object> m=new HashMap<>(); m.put("id",id);m.put("caption","test");m.put("author","");
            Event fields=Lookup05.fromNative(id,id,ctx,T,200,m);
            eq(eval(T,fields).get(Source.ANDROID_LOOKUP).state,State.FIELDS_AVAILABLE);
            String[] errors={"pause","id","network","HTTP 403","HTTP 404","HTTP 429","HTTP 503","surprise","HTTP 200"};
            State[] states={State.SOURCE_PAUSED,State.ID_NOT_VERIFIED,State.FAILED_UNSPECIFIED,State.ACCESS_DENIED,
                State.FAILED_UNSPECIFIED,State.RATE_LIMITED,State.TEMPORARY_FAILURE,State.FAILED_UNSPECIFIED,State.FAILED_UNSPECIFIED};
            for(int i=0;i<errors.length;i++){m.put("error",errors[i]);Event x=Lookup05.fromNative(id,id,ctx,T+1,200,m);
               Snapshot v=eval(T+1,fields,x);eq(v.get(Source.ANDROID_LOOKUP).state,states[i]);eq(v.post(),Post.UNKNOWN);}
        });
        test("0.5 distinguishes exact but uninformative payload from unmatched id or bad envelope",()->{
            Map<String,Object> m=new HashMap<>();m.put("id",id);m.put("caption"," \t");m.put("duration",0);m.put("author","");
            m.put("cover","opaque-ignored");
            eq(eval(T,Lookup05.fromNative(id,id,ctx,T,200,m)).get(Source.ANDROID_LOOKUP).state,State.NO_METADATA);
            m.put("duration",12);eq(eval(T,Lookup05.fromNative(id,id,ctx,T,200,m)).get(Lane.METADATA).state,State.FIELDS_AVAILABLE);
            m.put("id",other);eq(eval(T,Lookup05.fromNative(id,id,ctx,T,200,m)).get(Lane.METADATA).state,State.ID_NOT_VERIFIED);
            m.put("id",Long.valueOf(id));eq(eval(T,Lookup05.fromNative(id,id,ctx,T,200,m)).get(Lane.METADATA).state,State.ID_NOT_VERIFIED);
            m.remove("id");eq(eval(T,Lookup05.fromNative(id,id,ctx,T,200,m)).get(Lane.METADATA).state,State.ID_NOT_VERIFIED);
            m.put("id",id);eq(eval(T,Lookup05.fromNative(id,id,ctx,T,429,m)).get(Lane.METADATA).state,State.FAILED_UNSPECIFIED);
            m.put("error",null);eq(eval(T,Lookup05.fromNative(id,id,ctx,T,200,m)).get(Lane.METADATA).state,State.FAILED_UNSPECIFIED);
        });
        test("0.5 stale positive never resurrects and fresh independent fields survive native source pause",()->{
            Map<String,Object> m=new HashMap<>();m.put("id",id);m.put("caption","synthetic");
            Event f=Lookup05.fromNative(id,id,ctx,T,200,m);m.put("error","pause");Event p=Lookup05.fromNative(id,id,ctx,T+1,200,m);
            Event ext=e(Source.DISPLAY_API,Code.FIELDS_RETURNED,id,T+2);
            Snapshot v=eval(T+2,f,p,ext);eq(v.get(Lane.METADATA).state,State.FIELDS_AVAILABLE);eq(v.get(Source.ANDROID_LOOKUP).state,State.SOURCE_PAUSED);
            eq(eval(T+901,p,f).get(Source.ANDROID_LOOKUP).state,State.UNKNOWN);
        });
        test("echoed native id does not self-certify a successful current exact-item lookup",()->{
            Map<String,Object> m=new HashMap<>(); m.put("id",id);m.put("caption","synthetic");
            for(String proof:new String[]{null,other}) {
               eq(eval(T,Lookup05.fromNative(id,proof,ctx,T,200,m)).get(Lane.METADATA).state,State.ID_NOT_VERIFIED);
            }
            m.put("error","pause");
            eq(eval(T,Lookup05.fromNative(id,null,ctx,T,200,m)).get(Lane.METADATA).state,State.SOURCE_PAUSED);
        });
        System.out.println("pass="+pass+"; fixture=synthetic; networkCalls=0");
    }
}
