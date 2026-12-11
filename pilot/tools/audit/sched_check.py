import json,glob,math,sys
sys.path.insert(0,'tools')
from lower_bounds import lower_bound
H=sorted(glob.glob('tasks_src/sched/data/hidden/*.json'))
def ref(p):
    r=json.load(open(p.replace('hidden','reference'))); return r['objective']
def stages(inst):
    st={}
    for j in inst['jobs']: st.setdefault(tuple(j['after']),[]).append(j)
    return list(st.values())
def stage_bound(inst):
    m=inst['machines']; tot=0
    for s in stages(inst):
        work=sum(j['d'] for j in s)
        solo=[0]*m
        for j in s:
            if len(j['eligible'])==1: solo[j['eligible'][0]]+=j['d']
        # pairs of specialist machines: jobs restricted to a subset S need |S| machines worth
        sets={}
        for j in s:
            if len(j['eligible'])<m: sets.setdefault(frozenset(j['eligible']),0)
        sub=0
        specs=set(x for j in s if len(j['eligible'])<=2 for x in j['eligible'])
        if specs:
            sub=math.ceil(sum(j['d'] for j in s if set(j['eligible'])<=specs)/len(specs))
        tot+=max(math.ceil(work/m),max(solo),max(j['d'] for j in s),sub)
    return tot
def lpt(inst,key):
    total=0
    for s in stages(inst):
        free=[0]*inst['machines']
        for j in sorted(s,key=key):
            mm=min(j['eligible'],key=lambda x:free[x]+0); free[mm]+=j['d']
        total+=max(free)
    return total
rows=[]
for p in H:
    inst=json.load(open(p)); r=ref(p)
    rows.append((r,lower_bound('sched',inst),stage_bound(inst),lpt(inst,lambda j:(len(j['eligible']),-j['d'])),lpt(inst,lambda j:-j['d'])))
for x in rows: print(x)
print('ref==stage bound',sum(r==s for r,_,s,_,_ in rows))
for k,n in ((3,'restricted-first LPT'),(4,'plain LPT')):
    print(n,round(sum(min(1,x[0]/x[k]) for x in rows)/len(rows),4))
