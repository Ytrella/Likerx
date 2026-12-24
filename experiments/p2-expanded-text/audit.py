"""Verify every stored prediction/metric and chosen operating point without rerunning inference."""
import csv,json,math
from collections import Counter
from pathlib import Path
from benchmark import HERE,LABELS,stats
import numpy as np
def main():
 r=json.loads((HERE/'results.json').read_text()); mf=json.loads((HERE/'manifest.json').read_text())
 m={x['id']:x for x in mf}; assert len(m)==len(mf)==439
 pub=[x for x in mf if x['origin']=='MASSIVE'];assert len({x['id'].split(':')[-1] for x in pub})==len(pub)==356
 hh={x['id'] for x in mf if x['split']=='heldout'};assert len(hh)==316
 sweep=list(csv.DictReader((HERE/'calibration_sweep.csv').open()));assert len(sweep)==3*707
 for method,v in r['models'].items():
  z=v['predictions'];assert {x['id'] for x in z}==hh and len(z)==len(hh)
  assert all(m[x['id']]['labels']==x['gold'] and len(x['assigned'])<=2 for x in z)
  assert all(x['assigned']==[] for x in z if m[x['id']]['kind']=='url')
  yy=np.array([[g in x['gold'] for g in LABELS] for x in z])
  pp=np.array([[g in x['assigned'] for g in LABELS] for x in z])
  assert stats(yy,pp)==v['heldout']['all']
  a=max((u for u in sweep if u['model']==method),key=lambda s:(float(s['micro_f1']),float(s['micro_precision']),float(s['t']),-float(s['g'])))
  assert (float(a['t']),float(a['g']))==(v['threshold'],v['gap'])
 for v in [x['retrieval'] for x in r['models'].values()]+[r['hybrid']]:
  q=v['per_query'];assert len(q)==18
  for k in ('ndcg5','mrr10','recall5'): assert math.isclose(sum(x[k] for x in q)/len(q),v['all'][k])
 print('Verified: 439 unique items, 356 independent MASSIVE IDs, 316 heldout, 3 x 707 calibration points, all predicted sets and search aggregates.')
if __name__=='__main__':main()
