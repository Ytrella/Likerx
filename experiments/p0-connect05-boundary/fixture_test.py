"""Offline characterization of the actual 0.5 PublicData parser. No calls to TikTok.
Run: python3 fixture_test.py /path/to/clean/dev/local-merge /path/to/org.json-20240303.jar
The production Java source is loaded from the checked-out commit and compiled temporarily with Java source launcher.
"""
import hashlib,pathlib,subprocess,tempfile,sys,json
D=pathlib.Path(sys.argv[1]);JAR=pathlib.Path(sys.argv[2]);
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert subprocess.check_output(['git','-C',str(D),'rev-parse','HEAD'],text=True).strip()=='e5bcbedd980ba5e5ccb202c066ed5150d1661e18'
assert sha(JAR)=='3cf6cd6892e32e2b4c1c39e0f52f5248a2f5b37646fdfbb79a66b46b618414ed'
src=(D/'android/PublicData.java').read_text(); source,body=src.split('final class PublicData',1)
# Use a fictitious ID and fixtures. Codes other than 0 are synthetic; no inference about their TikTok meaning.
fixtures='''class Fixture {
 static final String ID="9999999999999999999";
 static int passed=0;
 static void ok(boolean b,String label){if(!b)throw new AssertionError(label);passed++;System.out.println("PASS "+label);}
 static String wrap(JSONObject detail,String quote){return "<html><script id="+quote+"__UNIVERSAL_DATA_FOR_REHYDRATION__"+quote+" type=\\"application/json\\">"+new JSONObject().put("__DEFAULT_SCOPE__",new JSONObject().put("webapp.video-detail",detail)).toString()+"</script></html>";}
 static JSONObject item(String id){return new JSONObject().put("id",id);}
 static JSONObject detail(JSONObject item){return new JSONObject().put("statusCode",0).put("itemInfo",new JSONObject().put("itemStruct",item));}
 public static void main(String[] args)throws Exception{
  JSONObject full=item(ID).put("desc","fictional caption").put("author",new JSONObject().put("uniqueId","synthetic_author")).put("video",new JSONObject().put("duration",12).put("cover","https://example.invalid/image.jpg"));
  JSONObject out=PublicData.parse(wrap(detail(full),"\\\""),ID);ok(out.getString("id").equals(ID)&&out.getString("caption").equals("fictional caption")&&out.getInt("duration")==12,"exact ID with all fixture fields");
  out=PublicData.parse(wrap(detail(item(ID)),"\\\""),ID);ok(out.length()==1&&out.getString("id").equals(ID),"ID-only result not proof metadata coverage");
  out=PublicData.parse(wrap(detail(item(ID).put("desc","")),"\\\""),ID);ok(out.optString("caption").isEmpty(),"explicit empty caption can be returned separately");
  out=PublicData.parse(wrap(detail(item(ID).put("video",new JSONObject())),"\\\""),ID);ok(out.optInt("duration")==0&&out.optString("thumbnail_url").isEmpty(),"missing duration and cover default to empty or zero");
  boolean all=true;for(int n:new int[]{1,17,404,429})all&=PublicData.parse(wrap(new JSONObject().put("statusCode",n),"\\\""),ID)==null;ok(all,"distinct synthetic nonzero statuses collapse to null");
  ok(PublicData.parse("<html>no structured data</html>",ID)==null,"HTML shell has no metadata");
  ok(PublicData.parse(wrap(detail(full),"'"),ID)==null,"single-quoted equivalent script markup not recognized");
  try{PublicData.parse(wrap(detail(item("9999999999999999998")),"\\\""),ID);throw new AssertionError("wrong id accepted");}catch(java.io.IOException expected){ok(true,"wrong ID rejected");}
  try{PublicData.parse(wrap(detail(item(ID).put("imagePost",new JSONObject().put("images",new org.json.JSONArray()))),"\\\""),ID);throw new AssertionError("empty array treated as success");}catch(org.json.JSONException expected){ok(true,"incomplete carousel throws, not absence proof");}
  System.out.println("passed="+passed);
 }
}
'''
with tempfile.TemporaryDirectory() as td:
 p=pathlib.Path(td)/'Fixture.java';p.write_text(source+fixtures+'\nfinal class PublicData'+body)
 result=subprocess.run(['java','--class-path',str(JAR),str(p)],text=True,capture_output=True,check=True)
 print('source_sha256='+sha(D/'android/PublicData.java'));print('fixture_models=synthetic, org.json JVM not Android');print(result.stdout,end='')
