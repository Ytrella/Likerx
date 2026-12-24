package app.likerx.local;
import org.json.JSONObject;
final class PublicData {
  static JSONObject parse(String page,String id)throws Exception{
    int tag=page.indexOf("id=\"__UNIVERSAL_DATA_FOR_REHYDRATION__\"");
    if(tag<0)return null;
    int start=page.indexOf('>',tag)+1,end=page.indexOf("</script>",start);
    if(start==0||end<=start)return null;
    JSONObject detail=new JSONObject(page.substring(start,end)).getJSONObject("__DEFAULT_SCOPE__").getJSONObject("webapp.video-detail");
    int code=detail.optInt("statusCode",-1);
    if(code!=0){
      String reason=detail.optString("statusMsg","").trim().toLowerCase(java.util.Locale.ROOT);
      String state="temporary";
      if(code==10204&&reason.equals("status_self_see"))state="private";
      else if(code==10204&&reason.equals("item doesn't exist"))state="missing";
      else if(reason.equals("video is private")||reason.equals("private video"))state="private";
      else if(reason.equals("video has been deleted")||reason.equals("item deleted"))state="deleted";
      else if(reason.equals("video unavailable in your region")||reason.equals("not available in your country"))state="region";
      return new JSONObject().put("id",id).put("state",state).put("code",code);
    }
    JSONObject item=detail.getJSONObject("itemInfo").getJSONObject("itemStruct");
    if(!id.equals(item.optString("id")))throw new java.io.IOException("id");
    JSONObject out=new JSONObject().put("id",id).put("state","available");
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
