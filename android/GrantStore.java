package app.likerx.local;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

// Native adapter boundary. Never register this object with WebView.
// Each slot is a non-secret, app-defined source/profile key. Only the native
// provider handles its authorization reference and expiry.
final class GrantStore {
  private static final String ALIAS="likerx.sources.v1";
  private final SharedPreferences prefs;
  private final Context app;
  GrantStore(Context context){app=context.getApplicationContext();prefs=context.getSharedPreferences("connect",Context.MODE_PRIVATE);}
  private static byte[] identity(String slot){
    if(!slot.matches("[a-z][a-z0-9_-]{0,47}|(?:mp4|tree)_[0-9a-f]{64}"))throw new IllegalArgumentException();
    return (ALIAS+"/"+slot).getBytes(StandardCharsets.UTF_8);
  }
  private static synchronized SecretKey key(boolean create)throws Exception{
    KeyStore store=KeyStore.getInstance("AndroidKeyStore");
    store.load(null);
    if(store.containsAlias(ALIAS))return (SecretKey)store.getKey(ALIAS,null);
    if(!create)throw new SecurityException();
    KeyGenerator generator=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
    generator.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
      .setKeySize(256).setBlockModes(KeyProperties.BLOCK_MODE_GCM)
      .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
    return generator.generateKey();
  }
  String read(String slot)throws Exception{
    byte[] auth=identity(slot);
    String box=prefs.getString(slot,null);
    if(box==null)return null;
    byte[] raw=Base64.decode(box,Base64.NO_WRAP);
    if(raw.length<28||raw.length>16412)throw new SecurityException();
    Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
    cipher.init(Cipher.DECRYPT_MODE,key(false),new GCMParameterSpec(128,raw,0,12));
    cipher.updateAAD(auth);
    return new String(cipher.doFinal(raw,12,raw.length-12),StandardCharsets.UTF_8);
  }
  String revision(String id)throws Exception{
    if(has("video_"+id))return Inbox.fingerprint(prefs.getString("video_"+id,""));
    if(has("auto_"+id))return Inbox.fingerprint(prefs.getString("auto_"+id,""));
    return "";
  }
  String video(String id)throws Exception{
    String file=read("video_"+id);
    if(file!=null){
      if(!has("auto_"+id))return file;
      try(android.os.ParcelFileDescriptor fd=app.getContentResolver().openFileDescriptor(android.net.Uri.parse(file),"r")){
        if(fd!=null)return file;
      }catch(Exception denied){/* Try the folder attachment. */}
    }
    String hash=read("auto_"+id);
    return hash==null?null:read("mp4_"+hash);
  }
  boolean has(String slot){return prefs.contains(slot);}
  void write(String slot,String value)throws Exception{
    writeBatch(java.util.Collections.singletonMap(slot,value));
  }
  void writeBatch(java.util.Map<String,String> values)throws Exception{
    SharedPreferences.Editor edit=prefs.edit();
    SecretKey secret=key(true);
    for(java.util.Map.Entry<String,String> entry:values.entrySet())
      edit.putString(entry.getKey(),seal(entry.getKey(),entry.getValue(),secret));
    if(!edit.commit())throw new IOException();
  }
  private String seal(String slot,String value,SecretKey secret)throws Exception{
    byte[] auth=identity(slot),bytes=value.getBytes(StandardCharsets.UTF_8);
    if(bytes.length>16384)throw new IOException();
    Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
    cipher.init(Cipher.ENCRYPT_MODE,secret);
    cipher.updateAAD(auth);
    byte[] iv=cipher.getIV();
    if(iv.length!=12)throw new SecurityException();
    ByteArrayOutputStream out=new ByteArrayOutputStream();
    out.write(iv);out.write(cipher.doFinal(bytes));
    String box=Base64.encodeToString(out.toByteArray(),Base64.NO_WRAP);
    return box;
  }
  void forget(String slot){identity(slot);prefs.edit().remove(slot).commit();}
}
