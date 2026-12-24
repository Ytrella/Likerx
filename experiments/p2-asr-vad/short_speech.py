"""Post-hoc held-out *challenge* (not calibration): very short real utterances, CC BY-SA 4.0."""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,os,urllib.request as u
from benchmark import SR,read,signals,intervals,silero_init,build_asr
from prepare import convert
DIGITS="zero one two three four five six seven eight nine".split()
def main(root,revision,out,fetch):
    src=root/'digits';src.mkdir(exist_ok=True)
    names=[f'{d}_{s}_0.wav' for d in range(10) for s in ('jackson','nicolas')]
    if fetch:
        def get(n):
            raw=u.urlopen('https://raw.githubusercontent.com/Jakobovski/free-spoken-digit-dataset/'+revision+'/recordings/'+n,timeout=45).read()
            convert(raw,src/n);return n,hashlib.sha256(raw).hexdigest()
        with concurrent.futures.ThreadPoolExecutor(5) as pool:hashes=dict(pool.map(get,names))
        (src/'manifest.json').write_text(json.dumps(hashes))
    cpu=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu[0]});v=silero_init(root/'models/vad.onnx');asr=build_asr('gigaam',root)
    rr=[]
    for n in names:
        d=int(n[0]);x=read(src/n);p,_=signals(v,x);passed=bool(intervals([z>=.5 for z in p],len(x)))
        words=asr(x,'en');exact=(words==[DIGITS[d]] or words==[str(d)])
        rr.append(dict(source=n,duration_s=len(x)/SR,true_speech=True,gate=passed,
                       raw_exact_digit=exact,raw_words=len(words),would_publish=bool(passed and len(words)>=2)))
    out.write_text(json.dumps(dict(revision=revision,license='CC BY-SA 4.0; FSDD, Zohar Jackson / contributors, source filenames identify public corpus speakers',source_hashes=json.loads((src/'manifest.json').read_text()),rows=rr),indent=1)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--assets',type=Path,required=True);a.add_argument('--revision',required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--fetch',action='store_true');n=a.parse_args();main(n.assets,n.revision,n.out,n.fetch)
