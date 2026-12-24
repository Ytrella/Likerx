package lab.likerx.research;

import java.util.EnumMap;

/** Pure reference reducer: no network, UI scraping, credentials, dynamic code or storage.
 * Caller controls trusted event origins, per-attempt/request binding, scope rotation,
 * local-use grants, observation clock, expiry and retention. Never a tombstone or grant.
 */
public final class Availability {
    private Availability() {}
    public enum Lane { LAUNCH, ORIGINAL, METADATA, EMBED, LOCAL_MEDIA, COVER, PUBLIC_VISIBILITY, REFERENCE, FORMAT }
    public enum Source {
        ANDROID_INTENT(Lane.LAUNCH), TIKTOK_UI(Lane.ORIGINAL), OEMBED(Lane.METADATA),
        DISPLAY_API(Lane.METADATA), ANDROID_LOOKUP(Lane.METADATA), FORMAT_OBSERVER(Lane.FORMAT), EMBED_PLAYER(Lane.EMBED), LOCAL_PLAYER(Lane.LOCAL_MEDIA),
        COVER_ASSET(Lane.COVER), OWN_PUBLISH_WEBHOOK(Lane.PUBLIC_VISIBILITY), ARCHIVE(Lane.REFERENCE);
        public final Lane lane; Source(Lane l){lane=l;}
    }
    public enum Post {UNKNOWN,ACCESSIBLE,REMOVED,PRIVATE,REGION_RESTRICTED,TEMPORARILY_UNAVAILABLE}
    public enum State {UNKNOWN,CONFLICT,HANDED_OFF,ORIGINAL_VISIBLE,REMOVED_NOTICE,PRIVATE_NOTICE,REGION_NOTICE,
        TEMPORARY_NOTICE,UNSPECIFIED_NOTICE,FIELDS_AVAILABLE,NO_METADATA,PLAYED,READY_ONLY,RATE_LIMITED,
        TEMPORARY_FAILURE,PLAYBACK_FAILED,AUTOPLAY_DENIED,INVALID_OR_NOT_FOUND,FAILED_UNSPECIFIED,
        ACCESS_DENIED,REDIRECT_ONLY,UNVERIFIED_RESPONSE,REFERENCE_EXPIRED,LOCAL_ACCESS_LOST,
        PUBLIC_REPORTED,NOT_PUBLIC_UNSPECIFIED,REFERENCE_ONLY,EXTERNAL_OPENED,PHOTO_OR_ALBUM,VIDEO,IMAGE_SHOWN,SOURCE_PAUSED,ID_NOT_VERIFIED}
    /** Every code has an explicit allow-list for sources; exact=true needs an independently
     * bound observed item (NOT copying the requested ID into the response field). **/
    public enum Code {
        LAUNCHED(State.HANDED_OFF,false,Source.ANDROID_INTENT),
        EXTERNAL_OPENED(State.EXTERNAL_OPENED,false,Source.ANDROID_INTENT),
        RESULT_FAILED(State.FAILED_UNSPECIFIED,false,Source.ANDROID_LOOKUP),
        SOURCE_GATE_PAUSED(State.SOURCE_PAUSED,false,Source.ANDROID_LOOKUP),
        BINDING_FAILED(State.ID_NOT_VERIFIED,false,Source.ANDROID_LOOKUP),
        BOUND_NO_FIELDS(State.NO_METADATA,true,Source.ANDROID_LOOKUP),
        IS_PHOTO_OR_ALBUM(State.PHOTO_OR_ALBUM,true,Source.FORMAT_OBSERVER),
        IS_VIDEO(State.VIDEO,true,Source.FORMAT_OBSERVER),
        IMAGE_SHOWN(State.IMAGE_SHOWN,true,Source.EMBED_PLAYER),
        RENDERED(State.ORIGINAL_VISIBLE,true,Source.TIKTOK_UI),
        REMOVED_NOTICE(State.REMOVED_NOTICE,true,Source.TIKTOK_UI),
        PRIVATE_NOTICE(State.PRIVATE_NOTICE,true,Source.TIKTOK_UI),
        REGION_NOTICE(State.REGION_NOTICE,true,Source.TIKTOK_UI),
        TEMPORARY_NOTICE(State.TEMPORARY_NOTICE,true,Source.TIKTOK_UI),
        GENERIC_NOTICE(State.UNSPECIFIED_NOTICE,true,Source.TIKTOK_UI),
        FIELDS_RETURNED(State.FIELDS_AVAILABLE,true,Source.OEMBED,Source.DISPLAY_API,Source.ANDROID_LOOKUP),
        NO_FIELDS(State.NO_METADATA,false,Source.OEMBED,Source.DISPLAY_API),
        PLAYED(State.PLAYED,true,Source.EMBED_PLAYER,Source.LOCAL_PLAYER),
        READY(State.READY_ONLY,false,Source.EMBED_PLAYER),
        PLAYER_INVALID(State.INVALID_OR_NOT_FOUND,false,Source.EMBED_PLAYER),
        PLAYER_SERVER(State.TEMPORARY_FAILURE,false,Source.EMBED_PLAYER),
        PLAYER_FAILURE(State.PLAYBACK_FAILED,false,Source.EMBED_PLAYER),
        PLAYER_AUTOPLAY(State.AUTOPLAY_DENIED,false,Source.EMBED_PLAYER),
        PLAYER_RATE_LIMIT(State.RATE_LIMITED,false,Source.EMBED_PLAYER),
        PLAYER_UNKNOWN(State.FAILED_UNSPECIFIED,false,Source.EMBED_PLAYER),
        KNOWN_URL_EXPIRED(State.REFERENCE_EXPIRED,false,Source.COVER_ASSET),
        LOCAL_ACCESS_LOST(State.LOCAL_ACCESS_LOST,true,Source.LOCAL_PLAYER),
        OWN_BECAME_PUBLIC(State.PUBLIC_REPORTED,true,Source.OWN_PUBLISH_WEBHOOK),
        OWN_NO_LONGER_PUBLIC(State.NOT_PUBLIC_UNSPECIFIED,true,Source.OWN_PUBLISH_WEBHOOK),
        REFERENCE(State.REFERENCE_ONLY,true,Source.ARCHIVE),
        HTTP_DENIED(State.ACCESS_DENIED,false,Source.OEMBED,Source.DISPLAY_API,Source.COVER_ASSET,Source.ANDROID_LOOKUP),
        HTTP_GENERIC_4XX(State.FAILED_UNSPECIFIED,false,Source.OEMBED,Source.DISPLAY_API,Source.COVER_ASSET,Source.ANDROID_LOOKUP),
        HTTP_THROTTLE(State.RATE_LIMITED,false,Source.OEMBED,Source.DISPLAY_API,Source.COVER_ASSET,Source.ANDROID_LOOKUP),
        NETWORK_OR_SERVER(State.TEMPORARY_FAILURE,false,Source.OEMBED,Source.DISPLAY_API,Source.COVER_ASSET,Source.ANDROID_LOOKUP),
        HTTP_REDIRECT(State.REDIRECT_ONLY,false,Source.OEMBED,Source.DISPLAY_API,Source.COVER_ASSET,Source.ANDROID_LOOKUP),
        HTTP_NO_SCHEMA(State.UNVERIFIED_RESPONSE,false,Source.OEMBED,Source.DISPLAY_API,Source.COVER_ASSET,Source.ANDROID_LOOKUP);
        private final State state; private final boolean exact; private final Source[] allowed;
        Code(State s,boolean x,Source... a){state=s;exact=x;allowed=a;}
        boolean accepts(Source s){for(Source i:allowed) if(i==s)return true;return false;}
    }
    private static void id(String s){if(s==null||!s.matches("[0-9]{1,32}"))throw new IllegalArgumentException("exact decimal string required");}
    private static void ctx(String s){if(s==null||!s.matches("[A-Za-z0-9_-]{1,64}"))throw new IllegalArgumentException("scope generation required");}
    private static void clock(long t){if(t<=0||t>4102444800L)throw new IllegalArgumentException("Unix seconds required");}
    public static final class Event {
        public final String requested,observed,scope;
        public final Source source; public final Code code; public final long at;
        public Event(String requested,String observed,String scope,Source source,Code code,long at){
            id(requested);if(observed!=null)id(observed);ctx(scope);clock(at);
            if(code==null||!code.accepts(source))throw new IllegalArgumentException("source cannot assert code");
            this.requested=requested;this.observed=observed;this.scope=scope;this.source=source;this.code=code;this.at=at;
        }
    }
    /** Source adapter uses verified, single-post official iframe bound to this attempt.
     * This method consumes only numeric code and a normalized name, never free-form logs. */
    public static Event embedError(String requested,String scope,long at,int n,String type){
        Code c;
        if(n==1001)c=Code.PLAYER_INVALID;else if(n==2001)c=Code.PLAYER_SERVER;
        else if(n==3001)c=Code.PLAYER_FAILURE;else if(n==3002)c=Code.PLAYER_AUTOPLAY;
        else if(n==2005&&"TOO_MANY_REQUESTS".equals(type))c=Code.PLAYER_RATE_LIMIT;
        else c=Code.PLAYER_UNKNOWN;
        return new Event(requested,null,scope,Source.EMBED_PLAYER,c,at);
    }
    /** HTTP response on the attempted endpoint, never the state of the post. */
    public static Event http(Source s,String requested,String scope,long at,int n){
        if(n<100||n>599)throw new IllegalArgumentException("HTTP status");
        Code c=n==429?Code.HTTP_THROTTLE:n==401||n==403?Code.HTTP_DENIED:
               n==408||n>=500?Code.NETWORK_OR_SERVER:n>=400?Code.HTTP_GENERIC_4XX:
               n==301||n==302||n==303||n==307||n==308?Code.HTTP_REDIRECT:Code.HTTP_NO_SCHEMA;
        return new Event(requested,null,scope,s,c,at);
    }
    public static final class Finding {
        public final Source source; public final State state; public final long at,expiresAt; public final boolean expired;
        Finding(Source s,State v,long at,long until,boolean expired){source=s;state=v;this.at=at;expiresAt=until;this.expired=expired;}
    }
    private static final Finding EMPTY=new Finding(null,State.UNKNOWN,0,0,false);
    /** Research freshness ceilings, not TikTok contractual windows, recheck schedules or permissions. */
    private static long ttl(Source s){switch(s){
        case OEMBED:case DISPLAY_API:case ANDROID_LOOKUP:case COVER_ASSET:case EMBED_PLAYER:case ANDROID_INTENT:return 900;
        default:return 86400;
    }}
    public static final class Snapshot {
        private final EnumMap<Source,Finding> findings;
        public final int unbound;
        Snapshot(EnumMap<Source,Finding> f,int n){findings=f;unbound=n;}
        public Finding get(Source s){Finding x=findings.get(s);return x==null?EMPTY:x;}
        /** Active independently returned fields win over a miss from another metadata provider.
         * The aggregate describes the existence of at least one source of fields, not which fields.
         * Per-source detailed findings, including pauses, must also be read. */
        public Finding get(Lane l){
            Finding best=EMPTY; int rank=-1;
            for(Source s:Source.values()){
                if(s.lane!=l)continue;
                Finding f=get(s);int r=f.at==0?0:f.expired?1:f.state==State.FIELDS_AVAILABLE?3:2;
                if(r>rank||r==rank&&f.at>best.at){best=f;rank=r;}
            }return best;
        }
        /** Meaning: last explicit indication seen by THIS viewer in the official original UI.
         * Never an account/global status, never used to delete data. */
        public Post post(){switch(get(Source.TIKTOK_UI).state){
            case ORIGINAL_VISIBLE:return Post.ACCESSIBLE;
            case REMOVED_NOTICE:return Post.REMOVED;
            case PRIVATE_NOTICE:return Post.PRIVATE;
            case REGION_NOTICE:return Post.REGION_RESTRICTED;
            case TEMPORARY_NOTICE:return Post.TEMPORARILY_UNAVAILABLE;
            default:return Post.UNKNOWN;
        }}
    }
    public static Snapshot classify(String requested,String scope,long now,Iterable<Event> events){
        id(requested);ctx(scope);clock(now); if(events==null)throw new IllegalArgumentException("events");
        EnumMap<Source,Finding> out=new EnumMap<>(Source.class);int unbound=0;
        for(Event e:events){
            if(e==null)throw new IllegalArgumentException("event");
            if(!e.requested.equals(requested)||!e.scope.equals(scope)||e.at>now)continue;
            if(e.observed!=null&&!e.observed.equals(requested)||e.code.exact&&e.observed==null){unbound++;continue;}
            Finding prev=out.get(e.source);
            if(prev!=null&&prev.at>e.at)continue;
            State s=e.code.state;
            if(prev!=null&&prev.at==e.at&&prev.state!=s)s=State.CONFLICT;
            out.put(e.source,new Finding(e.source,s,e.at,e.at+ttl(e.source),false));
        }
        // Only latest per source may expire. Never resurrect superseded observations.
        for(Source s:Source.values()){Finding f=out.get(s);
            if(f!=null&&now>=f.expiresAt)out.put(s,new Finding(s,State.UNKNOWN,f.at,f.expiresAt,true));
        }
        return new Snapshot(out,unbound);
    }
}
