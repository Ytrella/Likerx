package lab.likerx.tok;
/** Small local-only JNI ABI. Called only after Java checks model configuration and size. */
final class Native16{static native long open(byte[] verifiedTokenizer);static native long[] ids(long handle,String text);static native void close(long handle);private Native16(){}}
