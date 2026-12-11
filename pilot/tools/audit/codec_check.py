import json,glob,lzma,bz2,base64,struct
H=sorted(glob.glob('tasks_src/codec/data/hidden/*.json'))
def ref(p): return json.load(open(p.replace('hidden','reference')))['objective']
X=lzma.FORMAT_XZ
def L(b): return len(lzma.compress(b,preset=9|lzma.PRESET_EXTREME))
def columns(text):
    rows=[json.loads(l) for l in text.splitlines()]
    cols={k:[r[k] for r in rows] for k in rows[0]}
    return rows,cols
def colsplit(text):
    # step 1 a competent agent tries: one stream per field, lzma each
    _,cols=columns(text)
    return sum(L("\n".join(map(str,v)).encode()) for v in cols.values())
def colsplit_typed(text):
    # step 2: deltas on t, binary queues, split msg into template id + number
    rows,cols=columns(text)
    t=cols['t']; d=[t[0]]+[b-a for a,b in zip(t,t[1:])]
    q=b"".join(base64.b85decode(x) for x in cols['queues'])
    tmpl=[m.rsplit(' ',1) for m in cols['msg']]
    parts=["\n".join(map(str,d)),"\n".join(cols['svc']),"\n".join(cols['lvl']),"\n".join(a for a,_ in tmpl),
           "\n".join(b for _,b in tmpl),"\n".join(cols['req']),"\n".join(map(str,cols['ms']))]
    return sum(L(p.encode()) for p in parts)+L(q)
for name,f in (('whole lzma',lambda s:L(s.encode())),('column split',colsplit),('typed columns',colsplit_typed)):
    sc=[min(1,ref(p)/f(json.load(open(p))['text'])) for p in H]
    print(name,round(sum(sc)/len(sc),4))
print('ref / typed columns size per instance',[round(ref(p)/colsplit_typed(json.load(open(p))['text']),3) for p in H])
