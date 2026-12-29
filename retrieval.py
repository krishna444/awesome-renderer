import os, hashlib, sqlite3, json, time, re, math, collections, unicodedata

import numpy as np
from tokenizers import Tokenizer
import onnxruntime as ort

MODEL='intfloat/multilingual-e5-small'
signature=hashlib.sha256()
for path in ('model.onnx','tok'):
    with open(path,'rb') as f:
        signature.update(hashlib.file_digest(f,'sha256').digest())
signature.update(b'mean-l2-512-v1')
tokenizer=Tokenizer.from_file('tok')
tokenizer.enable_padding(pad_id=1,pad_token='<pad>')
tokenizer.enable_truncation(max_length=512)
opt=ort.SessionOptions()
opt.intra_op_num_threads=int(os.getenv('THREADS','2'))
session=ort.InferenceSession('model.onnx',opt,providers=['CPUExecutionProvider'])
db=sqlite3.connect(os.getenv('CACHE','cache.db'),check_same_thread=False)
db.execute('CREATE TABLE IF NOT EXISTS vectors(k TEXT PRIMARY KEY,v BLOB,t INTEGER)')

def encode(texts):
    keys=[]
    for text in texts:
        h=signature.copy()
        h.update(text.encode())
        keys.append(h.hexdigest())
    vectors={}
    now=time.time_ns()
    with db:
        for k in set(keys):
            row=db.execute('SELECT v FROM vectors WHERE k=?',(k,)).fetchone()
            if row:
                vectors[k]=np.frombuffer(row[0],np.float32)
                db.execute('UPDATE vectors SET t=? WHERE k=?',(now,k))
        missing=sorted({k:t for k,t in zip(keys,texts) if k not in vectors}.items(),key=lambda x:len(x[1]))
        for i in range(0,len(missing),8):
            batch=missing[i:i+8]
            enc=tokenizer.encode_batch([x[1] for x in batch])
            feed={name:np.asarray([getattr(e,attr) for e in enc],dtype=np.int64)
                  for name,attr in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
            mask=feed['attention_mask'][:,:,None].astype('float32')
            pooled=(session.run(None,feed)[0]*mask).sum(axis=1)/mask.sum(axis=1)
            pooled/=np.linalg.norm(pooled,axis=1,keepdims=True)
            if not np.isfinite(pooled).all(): raise ValueError('invalid embedding')
            for (k,_),v in zip(batch,pooled):
                vectors[k]=v
                db.execute('INSERT INTO vectors VALUES(?,?,?)',(k,v.tobytes(),now))
        db.execute('DELETE FROM vectors WHERE k IN (SELECT k FROM vectors ORDER BY t DESC LIMIT -1 OFFSET 4096)')
    return np.stack([vectors[k] for k in keys]),len(missing)

stop=set('a an is the you of to for at and or are have with on in our as your from experience skills knowledge und oder mit du der die das im für zu von ein eine einer einen einem an am als bei wir den des auf aus ist auch unsere kannst über hast gute erfahrungen kenntnisse sowie'.split())
def tokens(text):
    return re.findall(r'\.?[^\W_]+(?:\.[^\W_]+)*(?:\+\+|#)?',unicodedata.normalize('NFKC',text).casefold())

def rank(data):
    start=time.monotonic()
    docs=data['docs']
    queries=data['queries']
    if not docs or len(docs)>2000 or len(queries)>200: raise ValueError()
    texts=['passage: '+d['text'] for d in docs]+['query: '+q['quote'] for q in queries]
    matrix,misses=encode(texts)
    index=[tokens(d['text']) for d in docs]
    freq=collections.Counter(w for row in index for w in set(row))
    def weight(w): return math.log1p(len(docs)/(1+freq[w]))
    results=[]
    for q,vector in zip(queries,matrix[len(docs):]):
        sims=matrix[:len(docs)]@vector
        center=float(np.median(sims))
        scale=max(0.012,float(np.std(sims)))
        words=tokens(q['quote'])
        literal=set(words)-stop
        hints={tuple(tokens(t)) for t in q['searchTerms'] if tokens(t)}
        hits=[]
        for d,row,sim in zip(docs,index,sims):
            exact=literal.intersection(row)
            for p in hints:
                if len(p)>1 and ' '.join(p) in q['quote'].casefold() and not all(w in row for w in p):
                    exact.difference_update(w for w in p if words.count(w)==1)
            # Credit a translated hint only when the entire phrase occurs.
            phrases=sorted(p for p in hints if ' '+' '.join(p)+' ' in ' '+' '.join(row)+' ')
            extra={w for p in phrases for w in p}-stop-exact
            lex=sum(map(weight,sorted(exact)))+0.65*sum(map(weight,sorted(extra)))
            dispersed=sorted(p for p in hints if len(p)>1 and p not in phrases and set(p)<=set(row))
            lex+=sum(0.30*sum(weight(w) for w in p if w not in stop|exact|extra) for p in dispersed)
            lex+=sum(1 for p in phrases if len(p)>1)
            z=(float(sim)-center)/scale
            if not lex and z<1.6: continue
            if z<0 and lex<2: continue
            kind=tuple(tokens(d.get('kind','')))
            category=bool(kind and (kind in hints or (len(kind)==1 and any(kind[0] in p for p in hints))) and lex>0)
            score=0.6*max(0,min(1,(z+0.5)/4))+0.4*(1-math.exp(-lex/5))
            score=min(1.,score+(0.16 if category else 0))
            hits.append(dict(categoryHint=category,recordId=d['id'],score=round(score,5),cosine=round(float(sim),5),
                             unorderedHints=[' '.join(p) for p in dispersed],lexical=round(lex,4),overlap=sorted(exact|extra),phrases=[' '.join(p) for p in phrases]))
        hits.sort(key=lambda h:(-h['score'],h['recordId']))
        results.append(dict(requirementId=q['id'],candidates=hits[:5]))
    return dict(results=results,metrics=dict(model=MODEL,dimension=384,documents=len(docs),queries=len(queries),
                encoded=misses,reused=len(texts)-misses,ms=round(1000*(time.monotonic()-start))))

