# Second-round audit baselines the builder did not see. Run from pilot/.
import json,glob,sys,random,time
sys.path.insert(0,'tasks_src/sched'); sys.path.insert(0,'core')
import task
from functools import cache
H=sorted(glob.glob('tasks_src/sched/data/hidden/*.json'))
def heft(inst,prio_noise=None,rng=None):
    jobs={j['id']:j for j in inst['jobs']}; succ={k:[] for k in jobs}
    for k,j in jobs.items():
        for p in j['after']: succ[p].append(k)
    @cache
    def up(k): return jobs[k]['d']+max((up(s) for s in succ[k]),default=0)
    pr={k:up(k)*(rng.uniform(.85,1.15) if rng else 1) for k in jobs}
    slots=[[] for _ in range(inst['machines'])]; fin={}; rows=[]
    indeg={k:len(j['after']) for k,j in jobs.items()}; ready=[k for k in jobs if indeg[k]==0]
    while ready:
        ready.sort(key=lambda k:-pr[k]); k=ready.pop(0); j=jobs[k]
        rel=max((fin[p] for p in j['after']),default=0); best=None
        for m in j['eligible']:
            s=rel; 
            for a,b in sorted(slots[m]):
                if s+j['d']<=a: break
                s=max(s,b)
            if best is None or s<best[0]: best=(s,m)
        s,m=best; slots[m].append((s,s+j['d'])); fin[k]=s+j['d']; rows.append(dict(job=k,machine=m,start=s))
        for c in succ[k]:
            indeg[c]-=1
            if indeg[c]==0: ready.append(c)
    return {'schedule':rows}
def ref(p): return json.load(open(p.replace('hidden','reference')))
out=[]
for p in H:
    inst=json.load(open(p)); r=ref(p)
    rv,why=task.validate(inst,r if 'schedule' in r else r.get('solution',r)); 
    h,_=task.validate(inst,heft(inst))
    rng=random.Random(1); best=h; t0=time.time()
    while time.time()-t0<5:
        v,_=task.validate(inst,heft(inst,rng=rng)); best=min(best,v)
    out.append((r['objective'],rv,h,best))
for x in out: print(x)
print('ref valid and matches objective',all(a==b for a,b,_,_ in out))
print('HEFT insertion mean',round(sum(min(1,a/h) for a,_,h,_ in out)/len(out),4))
print('HEFT + 5 s random restarts mean',round(sum(min(1,a/b) for a,_,_,b in out)/len(out),4))
