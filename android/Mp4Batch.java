package app.likerx.local;

import java.io.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.regex.*;

// No Android dependencies. Only exact decimal tokens already in the local library.
final class Mp4Batch {
  private static final Pattern ID=Pattern.compile("[0-9]+");
  static String match(String name,Set<String> ids){
    if(name==null||!name.toLowerCase(Locale.ROOT).endsWith(".mp4"))return null;
    Matcher tokens=ID.matcher(name);
    String match=null;
    while(tokens.find()){
      String token=tokens.group();
      if(!ids.contains(token))continue;
      if(match!=null&&!match.equals(token))return "";
      match=token;
    }
    return match;
  }
  // Dot p0-share-inbox: SHA-256 over bytes, without staging a second copy.
  static String hash(InputStream in,long expected)throws Exception{
    MessageDigest md=MessageDigest.getInstance("SHA-256");
    byte[] buf=new byte[131072];
    long total=0;
    for(int n;(n=in.read(buf))!=-1;){
      if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
      total+=n;md.update(buf,0,n);
    }
    if(total==0||(expected>0&&expected!=total))throw new IOException();
    StringBuilder digest=new StringBuilder();
    for(byte b:md.digest())digest.append(Integer.toHexString((b&255)+256).substring(1));
    return digest.toString();
  }
  final Map<String,String> links=new LinkedHashMap<>();
  final Map<String,String> files=new HashMap<>();
  final Set<String> conflicts=new HashSet<>();
  int duplicates;
  void add(String id,String hash,String uri){
    if(conflicts.contains(id))return;
    String prior=links.get(id);
    if(prior!=null&&!prior.equals(hash)){
      links.remove(id);conflicts.add(id);return;
    }
    links.put(id,hash);
    if(files.putIfAbsent(hash,uri)!=null)duplicates++;
  }
}
