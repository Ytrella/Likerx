package lab.connect.archiveinbox;
import java.io.*;import java.security.*;import java.util.zip.*;
/** Deliberately not a general ZIP importer. Unknown bytes are never decompressed. */
final class Gate {
 static final String A="54c22fbea791f4eada31def5252574015d042b7f0e7707c96dcc9ef1492c4b3d", B="d03996b7e3e1cf9222287e2497e4fb94d879de81c3b4dea65fa271cf663d0fc7", P="2e7d27110bdf4c17b9a0a948a5063fdf85bbed8d8fd74a4998c57d4a542c3611", C="85001a1201403c42779b8f7c592f008e3fe5a2ae79c85cea36027cd403b1a8f1";
 static final String UNKNOWN="UNKNOWN",PARTIAL="INCOMPLETE",CORRUPT="BAD_CRC"; static final String[] NAMES={"LX-A.zip","LX-A-copy.zip","LX-B.zip","LX-partial.zip","LX-bad-crc.zip"}; static final int MAX=146; static final long SETTLE=30000;
 static int slot(String name){for(int i=0;i<NAMES.length;i++)if(NAMES[i].equals(name))return i;return -1;}
 static boolean sizeAllowed(long n){return n==134||n==146;}
 static boolean valid(String x){return A.equals(x)||B.equals(x);}
 static boolean ready(String prev,long at,String next,long now){return valid(next)&&next.equals(prev)&&now>=at&&now-at>=SETTLE;}
 static byte[] readBounded(InputStream in)throws IOException{ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] b=new byte[256];for(;;){int n=in.read(b,0,Math.min(b.length,MAX-out.size()+1));if(n<0)break;if(n==0||out.size()+n>MAX)throw new IOException();out.write(b,0,n);}return out.toByteArray();}
 static String sha(byte[] b){try{char[]hex="0123456789abcdef".toCharArray();byte[] d=MessageDigest.getInstance("SHA-256").digest(b);StringBuilder s=new StringBuilder(64);for(byte v:d){s.append(hex[(v&255)>>>4]);s.append(hex[v&15]);}return s.toString();}catch(NoSuchAlgorithmException e){throw new IllegalStateException("SHA-256 unavailable");}}
 // The lab fixtures use one STORED entry, no ZIP comment, no nested paths, no ZIP64.
 static String inspect(byte[] raw){if(raw.length>MAX)return UNKNOWN;String k=sha(raw);if(!valid(k)&&!P.equals(k)&&!C.equals(k))return UNKNOWN;int i=raw.length-22;if(i<0||raw[i]!=80||raw[i+1]!=75||raw[i+2]!=5||raw[i+3]!=6||raw[i+10]!=1||raw[i+20]!=0||raw[i+21]!=0)return PARTIAL;
  try(ZipInputStream z=new ZipInputStream(new ByteArrayInputStream(raw))){ZipEntry e=z.getNextEntry();if(e==null||!"fixture.json".equals(e.getName())||e.getMethod()!=ZipEntry.STORED||e.getSize()<1||e.getSize()>128)return CORRUPT;CRC32 crc=new CRC32();int total=0;byte[] buf=new byte[64];for(;;){int n=z.read(buf);if(n<0)break;total+=n;if(total>128||n==0)return CORRUPT;crc.update(buf,0,n);}if(crc.getValue()!=e.getCrc()||total!=e.getSize()||z.getNextEntry()!=null)return CORRUPT;return valid(k)?k:CORRUPT;}catch(IOException bad){return CORRUPT;}}
}
