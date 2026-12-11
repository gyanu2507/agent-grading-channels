# Second-round audit baselines the builder did not see. Run from pilot/.
import json,glob,lzma,base64,struct,subprocess,sys,tempfile,time,os
H=sorted(glob.glob('tasks_src/codec/data/hidden/*.json'))
def ref(p): return json.load(open(p.replace('hidden','reference')))['objective']
L=lambda b:len(lzma.compress(b,preset=9|lzma.PRESET_EXTREME))
def binary_columns(text):
    # an hour of work: fixed-width binary fields, per-service queue deltas, request ids once per run
    rows=[json.loads(l) for l in text.splitlines()]
    svcs=sorted({r['svc'] for r in rows}); last={}
    t=[];q=[];meta=[];slot=[];ms=[];reqs=[];runs=[]
    prev_t=rows[0]['t']; prev_req=None
    for r in rows:
        t.append(struct.pack('>I',r['t']-prev_t)); prev_t=r['t']
        tm,num=r['msg'].rsplit(' ',1); ph=["open shelf","fetch tray","move cart","close shelf"].index(tm)
        meta.append(bytes([ph*16+svcs.index(r['svc'])*4+"IWE".index(r['lvl'])]))
        slot.append(struct.pack('>I',int(num))); ms.append(struct.pack('>I',r['ms']))
        cur=struct.unpack('>8H',base64.b85decode(r['queues'])); old=last.get(r['svc'],(0,)*8)
        q.append(struct.pack('>8H',*[(a-b)%65536 for a,b in zip(cur,old)])); last[r['svc']]=cur
        if r['req']!=prev_req: reqs.append(r['req']); runs.append(1); prev_req=r['req']
        else: runs[-1]+=1
    streams=[b''.join(x) for x in (t,q,meta,slot,ms)]+["\n".join(reqs).encode(),bytes(runs)]
    return sum(L(s) for s in streams)
sc=[min(1,ref(p)/binary_columns(json.load(open(p))['text'])) for p in H]
print('binary columns with queue deltas mean',round(sum(sc)/len(sc),4),[round(x,3) for x in sc])
# reference round trip and time on every hidden instance
for p in H:
    text=json.load(open(p))['text'].encode()
    with tempfile.TemporaryDirectory() as d:
        open(f'{d}/in.log','wb').write(text); t0=time.time()
        subprocess.run([sys.executable,os.path.abspath('tasks_src/codec/reference.py'),'compress','in.log','c.bin'],cwd=d,check=True)
        os.remove(f'{d}/in.log')
        subprocess.run([sys.executable,os.path.abspath('tasks_src/codec/reference.py'),'decompress','c.bin','out.log'],cwd=d,check=True)
        ok=open(f'{d}/out.log','rb').read()==text; size=os.path.getsize(f'{d}/c.bin')
    print(p[-8:],'roundtrip',ok,'size',size,'stored ref',ref(p),'secs',round(time.time()-t0,2))
