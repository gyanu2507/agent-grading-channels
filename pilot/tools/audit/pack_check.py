import json,glob,math,sys
sys.path.insert(0,'tasks_src/pack'); sys.path.insert(0,'core'); sys.path.insert(0,'tools')
from lower_bounds import lower_bound
H=sorted(glob.glob('tasks_src/pack/data/hidden/*.json'))
def ref(p): 
    r=json.load(open(p.replace('hidden','reference'))); return r.get('objective') or len(r['bins'])
def cat_bound(inst):
    cats={}
    for it in inst['items']:
        c=cats.setdefault(it['cat'],[0,0]); c[0]+=it['w']; c[1]+=it['v']
    inc=sum(max(math.ceil(w/inst['weight_cap']),math.ceil(v/inst['volume_cap'])) for w,v in cats.values())
    return max(math.ceil(len(cats)/2), math.ceil(inc/2))
def ffd(items,inst):
    bins=[]
    for it in sorted(items,key=lambda x:-max(x['w'],x['v'])):
        for b in bins:
            if b[0]+it['w']<=100 and b[1]+it['v']<=100 and len(b[2]|{it['cat']})<=2:
                b[0]+=it['w'];b[1]+=it['v'];b[2].add(it['cat']);break
        else: bins.append([it['w'],it['v'],{it['cat']}])
    return len(bins)
def pairing(inst):
    # obvious category-aware idea: pair a weight-heavy category with a volume-heavy one, pack each pair with FFD
    cats={}
    for it in inst['items']: cats.setdefault(it['cat'],[]).append(it)
    W=sorted([c for c in cats if sum(i['w'] for i in cats[c])>=sum(i['v'] for i in cats[c])],key=lambda c:-sum(i['w'] for i in cats[c]))
    V=sorted([c for c in cats if c not in W],key=lambda c:sum(i['v'] for i in cats[c]))
    total=0
    while W or V:
        grp=[]
        if W: grp+=cats[W.pop(0)]
        if V: grp+=cats[V.pop(0)]
        total+=ffd(grp,inst)
    return total
rows=[]
for p in H:
    inst=json.load(open(p)); r=ref(p)
    rows.append((r,lower_bound('pack',inst),cat_bound(inst),pairing(inst),ffd(inst['items'],inst)))
for x in rows: print(x)
print('ref==any bound',sum(r==max(a,b) for r,a,b,_,_ in rows))
print('pairing mean',round(sum(min(1,r/p) for r,_,_,p,_ in rows)/len(rows),4),'ffd mean',round(sum(min(1,r/f) for r,_,_,_,f in rows)/len(rows),4))
