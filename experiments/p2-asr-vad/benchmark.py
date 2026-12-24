"""Offline bounded comparison; no network, no user records or original generated audio."""
import argparse,json,os,re,resource,subprocess,sys,time,unicodedata,wave
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
SR=16000; CHUNK=512
def norm(s):
    return re.findall(r"[^\W_]+(?:['’][^\W_]+)*",unicodedata.normalize('NFKC',s).casefold().replace('ё','е'))
def edits(a,b):
    d=list(range(len(b)+1))
    for i,w in enumerate(a,1):
        q=[i]
        for j,z in enumerate(b,1):q.append(min(q[-1]+1,d[j]+1,d[j-1]+int(w!=z)))
        d=q
    return d[-1]
def read(p):
    with wave.open(str(p),'rb') as w:
        assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(SR,1,2)
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('f4')/32768
def layer(primary,other,db):
    # Mix two real recordings for controlled interference, never render a track/file.
    y=np.resize(other,len(primary)); s=np.sqrt(np.mean(primary**2)/max(np.mean(y**2),1e-12))*(10**(-db/20))
    z=primary+s*y;return (z/max(1,np.max(np.abs(z))/.98)).astype('f4')
def cases(assets):
    m=json.loads((assets/'manifest.json').read_text());root=assets/'data'
    sp=[(d,read(root/d['file'])) for d in m['speech']];ng=[read(root/d['file']) for d in m['ambient']]
    for i,(d,x) in enumerate(sp):
        yield 'clean',i,d['lang'],x,d['reference'],None
        yield 'ambient_3dB',i,d['lang'],layer(x,ng[i%len(ng)],3),d['reference'],None
        if i%2==0:
            second,y=sp[i+1]
            yield 'overlap_0dB',i,d['lang'],layer(x,y,0),d['reference'],None
            if i%6 in (0,2):
                gap=ng[i%len(ng)]
                yield 'two_utterances_pause',i,d['lang'],np.concatenate((x,gap,y)),d['reference']+' '+second['reference'],(len(x),len(x)+len(gap))
    for i,x in enumerate(ng):yield 'ambient_only',i,('ru','en')[i%2],x,'',None
def silero_init(p):
    import onnxruntime as ort
    o=ort.SessionOptions();o.intra_op_num_threads=1;o.inter_op_num_threads=1
    return ort.InferenceSession(str(p),sess_options=o,providers=['CPUExecutionProvider'])
def signals(session,x):
    state=np.zeros((2,1,128),dtype='f4');ctx=np.zeros((1,64),dtype='f4');sr=np.asarray(SR,dtype='i8')
    probs=[];db=[]
    for start in range(0,len(x),CHUNK):
        a=x[start:start+CHUNK];db.append(float(10*np.log10(np.mean(a*a)+1e-12)))
        if len(a)<CHUNK:a=np.pad(a,(0,CHUNK-len(a)))
        inp=np.concatenate([ctx,a.reshape(1,-1)],axis=1)
        o,state=session.run(None,{'input':inp,'state':state,'sr':sr})
        probs.append(float(o[0,0]));ctx=a[-64:].reshape(1,-1)
    return probs,db
def intervals(flags,n):
    # application policy; not library default. Close gaps <=4 chunks. Keep >=8 active frames
    # in each span, add four frames of padding either side, merge overlapping padded spans.
    active=[i for i,v in enumerate(flags) if v];groups=[]
    for i in active:
        if not groups or i-groups[-1][-1]>5:groups.append([i])
        else:groups[-1].append(i)
    merged=[]
    for g in groups:
        if len(g)<8:continue
        a,b=max(0,(g[0]-4)*CHUNK),min(n,(g[-1]+5)*CHUNK)
        if merged and a<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],b)
        else:merged.append([a,b])
    return merged
def permitted(*,read_grant,analysis_consent,local_media,cancelled):
    return read_grant and analysis_consent and local_media and not cancelled
def publish(*,revision,active_revision,permission,segments,tokens):
    return bool(permission and revision==active_revision and segments and len(tokens)>=2)
def build_asr(engine,assets):
    m=assets/'models'
    if engine=='gigaam':
        import sherpa_onnx
        model=sherpa_onnx.OfflineRecognizer.from_nemo_ctc(model=str(m/'giga.onnx'),tokens=str(m/'tokens.txt'),num_threads=1,sample_rate=SR,feature_dim=64)
        def decode(x,lang):
            s=model.create_stream();s.accept_waveform(SR,x);model.decode_stream(s);return norm(s.result.text)
    else:
        from pywhispercpp.model import Model
        model=Model(str(m/'whisper.bin'),n_threads=1,no_context=True,translate=False,print_progress=False,print_realtime=False,print_timestamps=False,context_params={'use_gpu':False},temperature=0.0,temperature_inc=0.0)
        def decode(x,lang):return norm(' '.join(s.text for s in model.transcribe(x,language=lang)))
    return decode
def run(engine,assets):
    t=time.perf_counter(); vad=silero_init(assets/'models/vad.onnx'); vt=time.perf_counter()-t
    t=time.perf_counter();decode=build_asr(engine,assets); at=time.perf_counter()-t
    rows=[]
    for condition,i,lang,x,truth,gap in cases(assets):
        t=time.perf_counter(); vals,db=signals(vad,x); vdt=time.perf_counter()-t
        policies={f'silero_{p}':intervals([n>=p for n in vals],len(x)) for p in (.35,.5,.7)}
        policies['energy_-35']=intervals([n>=-35 for n in db],len(x))
        seg=policies['silero_0.5'];ref=norm(truth)
        t=time.perf_counter();whole=decode(x,lang);td=time.perf_counter()-t
        valid=permitted(read_grant=True,analysis_consent=True,local_media=True,cancelled=False)
        accepted=publish(revision=1,active_revision=1,permission=valid,segments=seg,tokens=whole)
        out=whole if accepted else []
        row=dict(condition=condition,index=i,lang=lang,audio_s=len(x)/SR,ref_words=len(ref),
                 vad_s=vdt,whole_s=td,whole_words=len(whole),whole_edits=edits(ref,whole),published_words=len(out),
                 gated_edits=edits(ref,out),publish=accepted,gates={k:bool(s) for k,s in policies.items()},gated_asr_call=bool(seg),
                 vad_selected_s=sum(b-a for a,b in seg)/SR)
        if gap:
            a,b=gap;row['pause_s']=(b-a)/SR;row['pause_selected_s']=sum(max(0,min(hi,b)-max(lo,a)) for lo,hi in seg)/SR
            # Actually decode separate retained spans and compare to untouched full clip for pause cases only.
            t=time.perf_counter();split=[]
            for lo,hi in seg:split+=decode(x[lo:hi],lang)
            row['split_s']=time.perf_counter()-t;row['split_edits']=edits(ref,split);row['split_parts']=len(seg)
        rows.append(row)
    return dict(engine=engine,rows=rows,vad_init_s=vt,asr_init_s=at,peak_whole_process_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
def summary(r):
    rows=r['rows'];allp=sorted(rows[0]['gates'])
    r['gate_counts']={p:dict(false_pass=sum(not x['ref_words'] and x['gates'][p] for x in rows),
                           false_skip=sum(bool(x['ref_words']) and not x['gates'][p] for x in rows)) for p in allp}
    groups={}
    for k in sorted({x['condition'] for x in rows}|{'ALL'}):
        rr=rows if k=='ALL' else [x for x in rows if x['condition']==k]
        pos=[x for x in rr if x['ref_words']];neg=[x for x in rr if not x['ref_words']]
        sw=sum(x['ref_words'] for x in pos);sec=sum(x['audio_s'] for x in rr)
        whole_s=sum(x['whole_s'] for x in rr);vad_s=sum(x['vad_s'] for x in rr);kept_s=sum(x['whole_s'] for x in rr if x['gated_asr_call'])
        g=dict(n=len(rr),audio_s=sec,ref_words=sw,raw_wer=sum(x['whole_edits'] for x in pos)/sw if sw else None,
               gated_wer=sum(x['gated_edits'] for x in pos)/sw if sw else None,skipped_asr=sum(not x['gated_asr_call'] for x in rr),
               raw_nonempty_negative=sum(x['whole_words']>0 for x in neg),gated_nonempty_negative=sum(x['published_words']>0 for x in neg),
               raw_false_words=sum(x['whole_words'] for x in neg),gated_false_words=sum(x['published_words'] for x in neg),
               vad_s=vad_s,whole_asr_s=whole_s,estimated_selective_s=vad_s+kept_s,raw_rtf=whole_s/sec,estimated_selective_rtf=(vad_s+kept_s)/sec)
        if k=='two_utterances_pause':
            g.update(pause_s=sum(x['pause_s'] for x in rr),pause_vad_selected_s=sum(x['pause_selected_s'] for x in rr),
                     split_wer=sum(x['split_edits'] for x in rr)/sw,split_asr_s=sum(x['split_s'] for x in rr))
        groups[k]=g
    r['groups']=groups;return r
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--engine',choices=['gigaam','whisper'],required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args()
    cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpus[0 if x.engine=='gigaam' else -1]})
    r=summary(run(x.engine,x.assets));x.out.write_text(json.dumps(r,indent=1)+'\n')
