"""Metadata-only sparse frontier microprobe, not end-to-end/application throughput."""
import statistics,time,sys,platform
from queue_test import db,init,Q
def run(n):
 d=db(':memory:');init(d,0);d.execute('BEGIN');d.executemany('INSERT INTO item(slot,rev,dirty) VALUES(?,1,0)',((i,) for i in range(n)));d.executemany('UPDATE item SET dirty=1 WHERE slot=?',((n-i,) for i in range(1,5)));d.commit()
 plan=[r[3] for r in d.execute('EXPLAIN QUERY PLAN '+Q['next'],(4,))]
 assert any('ix_dirty_slot' in s and 'SEARCH' in s for s in plan) and not any('TEMP B-TREE' in s for s in plan)
 times=[]
 for i in range(201):
  t=time.perf_counter_ns();res=d.execute(Q['next'],(4,)).fetchall();dt=(time.perf_counter_ns()-t)/1000
  assert [r[0] for r in res]==list(range(n-4,n))
  if i:times.append(dt)
 ts=sorted(times);print(f'N={n} dirty=4 selected=4 warm=200 p50_us={statistics.median(ts):.2f} p95_us={ts[189]:.2f} plan={plan}');d.close()
if __name__=='__main__':run(25000);run(100000)
