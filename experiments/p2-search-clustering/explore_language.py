"""Post-hoc diagnostic: do stable but semantically wrong groups track the input language?"""
import sys,json,argparse
from pathlib import Path
from bench import data, Enc,L,P,agg,ari,KMeans,np
def main():
 p=argparse.ArgumentParser();p.add_argument('--assets',type=Path,required=True);p.add_argument('--corpus',type=Path,required=True);p.add_argument('--previous-manifest',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 import os
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 rows,h=data(a.corpus,json.loads(a.previous_manifest.read_text()));test=rows['test']; eligible=[i for i,r in enumerate(test) if r['kind']!='url'];ix={j:i for i,j in enumerate(eligible)}
 res={}
 for name in ['e5','minilm']:
  e=Enc(name,a.assets);v=e.enc([test[i]['text'] for i in eligible]);res[name]={}
  for par in sorted(set(P)):
   sub=[i for i,r in enumerate(test) if r['kind']=='known' and r['oracle'].split('_')[0]==par];z=v[[ix[i] for i in sub]];raw=[];lang=[test[i]['lang'] for i in sub];ref=[test[i]['oracle'] for i in sub]
   for seed in range(621,631):
    rng=np.random.default_rng(seed);sel=rng.choice(len(z),int(.8*len(z)),replace=False);c=KMeans(n_clusters=2,n_init=10,random_state=seed).fit(z[sel]).predict(z);raw.append([ari(lang,c),ari(ref,c)])
   res[name][par]=dict(n=len(z),lang_reference_ari=agg([x[0] for x in raw]),intent_reference_ari=agg([x[1] for x in raw]))
  del e
 a.out.write_text(json.dumps({'selection_digest':h,'posthoc':True,'models':res},indent=1)+'\n')
if __name__=='__main__': main()
