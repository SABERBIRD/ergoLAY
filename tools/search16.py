"""Anneal letter permutations for the fixed left/right assignments of 2a16."""
import argparse
from collections import Counter
from math import exp
import random

import numpy as np
from optimize import LEFT, MOVABLE, ROOT, corpus, geometry, hold, keys, mapping, model
from compare15 import make


def tables():
    out={}
    for size in (2,3,4):
        ids=np.indices((26,)*size,dtype='int16').reshape(size,-1)
        r,f=np.array([(geometry(i)[0],geometry(i)[2]) for i in MOVABLE]).T
        ranks=np.minimum(f,11-f)
        steps=np.diff(r[ids],axis=0)
        dr=np.diff(ranks[ids],axis=0)
        samehand=((f[ids]<=4)==(f[ids[0]]<=4)).all(axis=0)
        dist=abs(steps).sum(axis=0)
        up=np.maximum(-steps,0).sum(axis=0)
        zig=(steps.max(axis=0)>0)&(steps.min(axis=0)<0)
        leaps=(abs(steps)==2).sum(axis=0)
        roll=samehand&(dr>0).all(axis=0)
        outwards=samehand&(dr<0).all(axis=0)
        smooth=(.80**dist)*(.76**up)*(.60**zig)*(.40**leaps)
        repeats=((dr==0)&(np.diff(ids,axis=0)!=0)).sum(axis=0)
        # The original model already charges each repeated finger and upward step.
        extra=samehand*(.18*zig+.35*leaps+1.5*np.maximum(0,repeats-1)**2+.2*outwards*dist)
        good=roll*smooth
        factor={2:.35,3:12.,4:18.}[size]
        out[size]=(extra,good*factor,roll.astype(float), (roll&(dist==0)).astype(float))
    return out
T=tables()
def engine(g,words):
    l=make(g)
    m=mapping(l)
    required={c for c,(_,a) in m.items() if a}
    free={c for c,i in zip(g,MOVABLE) if len(c)==1 and i in LEFT}
    physical=keys(l)
    for c in free:
        physical[m[c][0]]['altGr']=ord(c)
    pos,s=model(words,l)
    assert pos==MOVABLE
    lookup={c:pos.index(i) for c,(i,_) in m.items()}
    grams={k:Counter() for k in T}
    for w,mult in Counter(w.lower() for w in words).items():
        a=hold(w,required,free);seq=[lookup[c] for c in w]
        for i in range(len(w)-1):
            for k in range(2,min(4,len(w)-i)+1):
                if (seq[i+k-1] in L)!=(seq[i] in L):break
                grams[k][tuple(seq[i:i+k]),len(set(a[i:i+k]))==1]+=mult
    groups=[]
    for k,counts in grams.items():
        ids,ok=zip(*counts)
        num=np.array(list(counts.values()),float)
        groups.append((np.array(ids).T.copy(),num,num*np.array(ok),T[k]))
    n=sum(map(len,words));same=sum(grams[2].values())
    def evaluate(q):
        raw=s(q);penalty=reward=0; details=[]
        for ids,v,w,(ex,good,roll,flat) in groups:
            idx=q[ids[0]]
            for col in ids[1:]:
                idx*=26;idx+=q[col]
            penalty+=v@ex[idx];reward+=w@good[idx]
            details.extend([w@roll[idx],w@flat[idx]])
        return (raw,(penalty-.30*same)/n,reward/n,*details)
    return evaluate
L={i for i,p in enumerate(MOVABLE) if p in LEFT}
moves=[(i,j) for i in range(26) for j in range(i) if (i in L)==(j in L)]


def search(i,g,steps,train):
    score=engine(g,train);rng=random.Random(21600+i)
    def obj(q):
        raw,delta,bonus,p2,h2,p3,h3,p4,h4=score(q)
        return raw+delta-weight*bonus+4*max(0,raw-1.36)**2+max(0,p3-855)*.00027
    best=np.arange(26)
    for num,(weight,temp) in enumerate([(.85,.026),(1.1,.007),(.65,.004),(1.35,.014)]*(1 if steps<2000 else 2)):
        q=best.copy();minimum=current=obj(q)
        for t in range(steps):
            x,y=rng.choice(moves);q[x],q[y]=q[y],q[x]
            cost=obj(q)
            if cost<current or rng.random()<exp((current-cost)/(temp*.001**(t/steps))):
                current=cost
                if cost<minimum:minimum,best=cost,q.copy()
            else:q[x],q[y]=q[y],q[x]
        print(i,weight,*score(best),*(g[x] for x in np.argsort(best)),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('seed', type=int, nargs='*', help='0-based rows of seeds16.txt (default: 21)')
    args=parser.parse_args()
    choices=[line.split() for line in (ROOT/'tools/seeds16.txt').read_text().splitlines()]
    train=corpus('test.text.txt')+corpus('test.text.modern.txt')
    for i in args.seed or [21]:
        search(i,choices[i],1250 if i<26 else 720,train)
