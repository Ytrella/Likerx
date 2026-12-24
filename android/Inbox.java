package app.likerx.local;

import android.content.ContentResolver;
import android.database.Cursor;
import android.net.Uri;
import android.provider.DocumentsContract;
import android.provider.DocumentsContract.Document;
import android.webkit.WebResourceResponse;
import java.io.*;
import java.util.*;
import java.security.MessageDigest;
import java.nio.charset.StandardCharsets;

// Only a user-selected, dedicated subdirectory on local storage.
// No recursive traversal or access by caller-provided document ID.
final class Inbox {
  private final Map<String,Uri> documents=new HashMap<>();
  private Uri parent;
  static boolean allowed(Uri tree){
    if(!DocumentsContract.isTreeUri(tree)||!"com.android.externalstorage.documents".equals(tree.getAuthority()))return false;
    String id=DocumentsContract.getTreeDocumentId(tree);
    return id.matches("(?i)[^/:]+:(?:[^/]+/)*likerx");
  }
  static String fingerprint(String value)throws Exception{
    byte[] bytes=MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8));
    StringBuilder s=new StringBuilder();
    for(byte b:bytes)s.append(Integer.toHexString((b&255)+256).substring(1));
    return s.toString();
  }
  synchronized Uri resolve(Uri tree,String key){
    return tree.equals(parent)?documents.get(key):null;
  }
  synchronized WebResourceResponse scan(ContentResolver resolver,Uri tree)throws Exception{
    documents.clear();
    parent=tree;
    if(!allowed(tree))throw new SecurityException();
    String root=DocumentsContract.getTreeDocumentId(tree);
    Uri children=DocumentsContract.buildChildDocumentsUriUsingTree(tree,root);
    String[] cols={Document.COLUMN_DOCUMENT_ID,Document.COLUMN_DISPLAY_NAME,Document.COLUMN_SIZE,Document.COLUMN_LAST_MODIFIED,Document.COLUMN_MIME_TYPE};
    ArrayList<String> keys=new ArrayList<>();
    try(Cursor c=resolver.query(children,cols,null,null,null)){
      if(c==null)throw new IOException();
      while(c.moveToNext()){
        String id=c.getString(0),name=c.getString(1);
        long size=c.getLong(2),stamp=c.getLong(3);
        if(name==null||id==null||!id.equals(root+"/"+name)||name.contains("/")||
          !name.matches("(?i)(tiktok[_ -]?data|user[_ -]?data[_ -]?tiktok|tiktok)[^/]*[.](zip|json)")||
          Document.MIME_TYPE_DIR.equals(c.getString(4))||size<=0||size>32000000)continue;
        if(keys.size()>=64)throw new IllegalArgumentException();
        String key=fingerprint(id+"\n"+size+"\n"+stamp);
        documents.put(key,DocumentsContract.buildDocumentUriUsingTree(tree,id));
        keys.add("\""+key+"\"");
      }
    }
    String json="["+String.join(",",keys)+"]";
    return new WebResourceResponse("application/json","UTF-8",200,"OK",Collections.singletonMap("Cache-Control","no-store"),
      new ByteArrayInputStream(json.getBytes(StandardCharsets.UTF_8)));
  }
}
