"""Actual selective local inference, recheck consent/revision before exposing local evidence."""
import argparse,json,os,resource,time
from pathlib import Path
from benchmark import SR,cases,signals,intervals,norm,edits,silero_init,build_asr,permitted,publish
def infer(get_state,expected_rev,gate,asr,media,*,needed=True):
    def valid():
        rev,grant,consent,local,cancel=get_state()
        return bool(rev==expected_rev and permitted(read_grant=grant,analysis_consent=consent,local_media=local,cancelled=cancel))
    if not needed:return 'not_needed',[],False
    if not valid():return 'blocked',[],False
    x=media()
    if not valid():return 'stale',[],False
    segments=gate(x)
    if not segments:return 'no_speech',[],False
    if not valid():return 'stale',[],False
    words=asr(x)
    if not valid():return 'stale',[],True
    if not publish(revision=expected_rev,active_revision=get_state()[0],permission=valid(),segments=segments,tokens=words):return 'low_signal',[],True
    return 'candidate_unverified',words,True
def main(assets,out):
    cpus=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpus[len(cpus)//2]});t=time.perf_counter()
    vad=silero_init(assets/'models/vad.onnx');asr=build_asr('gigaam',assets);init=time.perf_counter()-t
    permission=lambda:(1,True,True,True,False);rows=[]
    for condition,i,lang,x,truth,_ in cases(assets):
        t=time.perf_counter()
        status,words,called=infer(permission,1,lambda x:intervals([v>=.5 for v in signals(vad,x)[0]],len(x)),lambda x:asr(x,lang),lambda:x)
        dt=time.perf_counter()-t;ref=norm(truth)
        rows.append(dict(condition=condition,index=i,status=status,asr_called=called,seconds=dt,ref_words=len(ref),
                         words=len(words),edits=edits(ref,words),audio_s=len(x)/SR))
    r={'engine':'gigaam','model_load_gigaam_and_vad_s':init,'rows':rows,'peak_process_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    pos=[x for x in rows if x['ref_words']];neg=[x for x in rows if not x['ref_words']]
    r.update(wall_inference_s=sum(x['seconds'] for x in rows),audio_s=sum(x['audio_s'] for x in rows),calls=sum(x['asr_called'] for x in rows),
             pooled_wer=sum(x['edits'] for x in pos)/sum(x['ref_words'] for x in pos),false_words=sum(x['words'] for x in neg))
    out.write_text(json.dumps(r,indent=1)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--out',type=Path,required=True);ns=a.parse_args();main(ns.assets,ns.out)
