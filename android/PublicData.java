package app.likerx.local;
import org.json.JSONObject;
final class PublicData {
  static JSONObject parse(String page,String id)throws Exception{
    int tag=page.indexOf("id=\"__UNIVERSAL_DATA_FOR_REHYDRATION__\"");
    if(tag<0)return null;
    int start=page.indexOf('>',tag)+1,end=page.indexOf("</script>",start);
    if(start==0||end<=start)return null;
    JSONObject detail=new JSONObject(page.substring(start,end)).getJSONObject("__DEFAULT_SCOPE__").getJSONObject("webapp.video-detail");
    if(detail.optInt("statusCode",-1)!=0)return null;
    JSONObject item=detail.getJSONObject("itemInfo").getJSONObject("itemStruct");
    if(!id.equals(item.optString("id")))throw new java.io.IOException("id");
    JSONObject out=new JSONObject().put("id",id);
    if(item.opt("desc") instanceof String)out.put("caption",item.getString("desc"));
    JSONObject author=item.optJSONObject("author"),video=item.optJSONObject("video");
    if(author!=null)out.put("author",author.optString("uniqueId",""));
    if(video!=null){
      out.put("duration",video.optInt("duration"));
      out.put("thumbnail_url",video.optString("cover",""));
    }
    if(out.optString("thumbnail_url").isEmpty()&&item.has("imagePost"))
      out.put("thumbnail_url",item.getJSONObject("imagePost").getJSONArray("images").getJSONObject(0).getJSONObject("imageURL").getJSONArray("urlList").getString(0));
    return out;
  }
}
