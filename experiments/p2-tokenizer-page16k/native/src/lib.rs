// Isolated JNI ABI (opaque monotonically generated handles, not exposed pointers).
use jni::{objects::{JByteArray,JClass,JString}, sys::{jlong,jlongArray}, JNIEnv};
use std::{collections::HashMap, panic::{catch_unwind,AssertUnwindSafe},sync::{Mutex,OnceLock}};
use tokenizers::{Tokenizer,TruncationParams};
type Error=&'static str;
struct State{next:i64, dict:HashMap<i64,Tokenizer>}
fn registry()->&'static Mutex<State>{static R:OnceLock<Mutex<State>>=OnceLock::new();R.get_or_init(||Mutex::new(State{next:0,dict:HashMap::new()}))}
fn guarded<'a,T:Copy>(env:&mut JNIEnv<'a>,fallback:T,f:impl FnOnce(&mut JNIEnv<'a>)->Result<T,Error>)->T{
 match catch_unwind(AssertUnwindSafe(||f(env))){
  Ok(Ok(v))=>v,other=>{let e=match other{Ok(Err(s))=>s,_=>"TOKENIZER_INTERNAL"};let _=env.throw_new("java/lang/IllegalStateException",e);fallback}
 }
}
#[no_mangle]
pub extern "system" fn Java_lab_likerx_tok_Native16_open(mut env:JNIEnv,_:JClass,json:JByteArray)->jlong{
 guarded(&mut env,0,|env|{let n=env.get_array_length(&json).map_err(|_|"BAD_ARRAY")?;if n!=9_081_518{return Err("BAD_LENGTH")}
 let bytes=env.convert_byte_array(json).map_err(|_|"BAD_ARRAY")?;
 let mut tk=Tokenizer::from_bytes(bytes).map_err(|_|"BAD_PIPELINE")?;
 tk.with_padding(None);tk.with_truncation(Some(TruncationParams{max_length:128,..Default::default()})).map_err(|_|"BAD_TRUNCATION")?;
 let mut st=registry().lock().map_err(|_|"LOCK")?;if st.dict.len()>=2{return Err("BUSY")};let id=st.next.checked_add(1).ok_or("HANDLE")?;st.next=id;st.dict.insert(id,tk);Ok(id)})
}
#[no_mangle]
pub extern "system" fn Java_lab_likerx_tok_Native16_ids(mut env:JNIEnv,_:JClass,id:jlong,text:JString)->jlongArray{
 guarded(&mut env,std::ptr::null_mut(),|env|{let s:String=env.get_string(&text).map_err(|_|"BAD_TEXT")?.into();if s.encode_utf16().take(8193).count()>8192{return Err("TOO_LONG")};
 let encoded={let st=registry().lock().map_err(|_|"LOCK")?;st.dict.get(&id).ok_or("CLOSED")?.encode(s,true).map_err(|_|"ENCODE")?};let v=encoded.get_ids();
 if v.len()>128||v.len()<2{return Err("BAD_RESULT")};let a=env.new_long_array(v.len() as i32).map_err(|_|"ALLOC")?;let out:Vec<i64>=v.iter().map(|n|*n as i64).collect();
 env.set_long_array_region(&a,0,&out).map_err(|_|"ARRAY")?;Ok(a.into_raw())})
}
#[no_mangle]
pub extern "system" fn Java_lab_likerx_tok_Native16_close(mut env:JNIEnv,_:JClass,id:jlong){guarded(&mut env,(),|_|{registry().lock().map_err(|_|"LOCK")?.dict.remove(&id);Ok(())});}
