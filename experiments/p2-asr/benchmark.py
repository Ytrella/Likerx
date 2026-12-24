"""Small offline speech evaluation; no playback, account, model download or network here."""
from pathlib import Path
import argparse,hashlib,importlib.metadata as md,json,os,re,resource,subprocess,sys,time,unicodedata,wave
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
import numpy as np
MODEL={'whisper':'ggml-tiny-q5_1.bin','ru':'vosk-model-small-ru-0.22','en':'vosk-model-small-en-us-0.15'}
def norm(s):
    s=unicodedata.normalize('NFKC',s).casefold().replace('ё','е')
    return re.findall(r"[^\W_]+(?:['’][^\W_]+)*",s,flags=re.UNICODE)
def edits(a,b):
    # Levenshtein word edit distance, D+S+I; insertion may make WER > 1.
    d=list(range(len(b)+1))
    for i,w in enumerate(a,1):
        t=[i]
        for j,v in enumerate(b,1): t.append(min(t[-1]+1,d[j]+1,d[j-1]+int(w!=v)))
        d=t
    return d[-1]
def read_pcm(p):
    with wave.open(str(p),'rb') as w:
        assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(16000,1,2)
        return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('f4')/32768
def mix(target,intruder):
    # Overlap two licensed speech recordings; scale interferer to target +5 dB SIR.
    x=intruder[:len(target)]; n=len(x); y=target.copy()
    scale=np.sqrt(np.mean(target[:n]**2)/max(1e-12,np.mean(x**2))) / (10**(5/20))
    y[:n]+=x*scale; return y/max(1,np.max(np.abs(y))/.98)
def size(p):return p.stat().st_size if p.is_file() else sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
def work(engine,lang,assets):
    sample=assets/'samples'; models=assets/'models';clips=json.loads((sample/'manifest.json').read_text())['clips']
    selected=[(c,read_pcm(sample/c['file'])) for c in clips if c['lang']==lang]
    other=next(c for c in clips if c['lang']!=lang); oth=read_pcm(sample/other['file'])
    started=time.perf_counter()
    if engine=='whisper':
        from pywhispercpp.model import Model
        modelpath=models/MODEL['whisper']
        model=Model(str(modelpath),redirect_whispercpp_logs_to=None,n_threads=1,no_context=True,translate=False,
                    print_progress=False,print_realtime=False,print_timestamps=False,
                    context_params={'use_gpu':False},temperature=0.0,temperature_inc=0.0)
        def decode(x,language):
            segs=model.transcribe(x,language=language)
            return ' '.join(s.text for s in segs)
    elif engine=='sherpa':
        import sherpa_onnx
        modelpath=models/'gigaam'
        model=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=str(modelpath/'model.int8.onnx'),tokens=str(modelpath/'tokens.txt'),num_threads=1,sample_rate=16000,feature_dim=64,provider='cpu')
        def decode(x,language):
            stream=model.create_stream();stream.accept_waveform(16000,x);model.decode_stream(stream);return stream.result.text
    else:
        import vosk
        vosk.SetLogLevel(-1);modelpath=models/MODEL[lang]; model=vosk.Model(str(modelpath))
        def decode(x,language):
            rec=vosk.KaldiRecognizer(model,16000); parts=[]
            raw=np.round(np.clip(x*32768,-32768,32767)).astype('<i2').tobytes()
            for offset in range(0,len(raw),8000):
                if rec.AcceptWaveform(raw[offset:offset+8000]):parts.append(json.loads(rec.Result())['text'])
            parts.append(json.loads(rec.FinalResult())['text']);return ' '.join(parts)
    load=time.perf_counter()-started;rows=[]
    def test(name,reference,pcm,setting,idx):
        t=time.perf_counter(); hyp=norm(decode(pcm,setting));dt=time.perf_counter()-t
        ref=norm(reference); n=len(ref); err=edits(ref,hyp)
        rows.append(dict(condition=name,index=idx,reference_words=n,prediction_words=len(hyp),edits=err,
                         wer=err/n if n else None,duration_s=len(pcm)/16000,decode_s=dt))
    for i,(c,x) in enumerate(selected):test('read_clean',c['reference'],x,lang,i)
    for i,(c,x) in enumerate(selected):test('overlap_target_plus5dB',c['reference'],mix(x,selected[(i+1)%len(selected)][1]),lang,i)
    c,x=selected[0]
    test('sequential_language_switch',c['reference']+' '+other['reference'],np.concatenate([x,oth]),'auto' if engine=='whisper' else lang,0)
    test('digital_silence','',np.zeros(16000*3,dtype='f4'),lang,0)
    metrics={}
    for k in sorted({r['condition'] for r in rows}):
        rr=[r for r in rows if r['condition']==k];n=sum(r['reference_words'] for r in rr);e=sum(r['edits'] for r in rr)
        duration=sum(r['duration_s'] for r in rr);infer=sum(r['decode_s'] for r in rr);rtf=infer/duration
        metrics[k]=dict(records=len(rr),ref_words=n,edits=e,pooled_wer=e/n if n else None,decode_s=infer,
                        audio_s=duration,pooled_rtf=rtf,est_hours_23k_at_30s=rtf*23000*30/3600 if k=='read_clean' else None,
                        est_hours_100k_at_30s=rtf*100000*30/3600 if k=='read_clean' else None)
    return dict(engine=engine,lang=lang,model_bytes=size(modelpath),load_with_backend_s=load,
                peak_process_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,conditions=metrics,rows=rows)
def main():
    a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--out',type=Path);a.add_argument('--worker',nargs=2);a.add_argument('--engines',nargs='+',choices=['vosk','whisper','sherpa'],default=['vosk','whisper']);args=a.parse_args()
    cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpus[0]})
    if args.worker:print(json.dumps(work(*args.worker,args.assets)));return
    rows=[]
    for e in args.engines:
        for l in ('ru','en'):
            p=subprocess.run([sys.executable,'-B',__file__,'--assets',str(args.assets),'--worker',e,l],capture_output=True,text=True,check=False)
            if p.returncode:raise RuntimeError(p.stderr[-3500:])
            rows.append(json.loads(p.stdout.strip().splitlines()[-1]))
    m=json.loads((args.assets/'samples/manifest.json').read_text())
    res={'dataset':'Google FLEURS test, CC BY 4.0','dataset_revision':m['revision'],'clips':[{k:v for k,v in c.items() if k!='reference'} for c in m['clips']],
         'versions':{n:md.version(n) for n in (['numpy']+(['vosk'] if 'vosk' in args.engines else [])+(['pywhispercpp'] if 'whisper' in args.engines else [])+(['sherpa-onnx'] if 'sherpa' in args.engines else []))},'pinned_cpu':cpus[0], 'cpu': next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),
         'runs':rows}
    args.out.write_text(json.dumps(res,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':main()
