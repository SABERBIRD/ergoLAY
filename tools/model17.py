import sys, random, math
from pathlib import Path
from collections import Counter
import numpy as np
import punctuation as punct
import optimize as o, search16 as prev, rolls

def layout(g):
    l=o.selected_layout(version='2a16',extras=True)
    l['label']='ergoLAY2a17.uk.ansi'
    keys=o.keys(l)
    for i,s in zip(o.MOVABLE,g):
        a=s[1:] or (s[0] if i in o.LEFT else '')
        keys[i].update(primary=ord(s[0]),shift=ord(s[0].upper()),altGr=ord(a) if a else -1,shiftAltGr=ord(a.upper()) if a else -1)
    assert len(o.mapping(l))==33 and len(o.duplicates(l))==6
    return l

def sample(*files):
    return punct.Sample('\n'.join((o.ROOT/'testing'/f).read_text(encoding='utf8')
                                  for f in files), o.UA)


def symbol_cost(layout, words, ids, lookup, stats):
    hits, edges = getattr(words, 'marks', ({}, {}))
    positions = punct.positions(layout)
    stats['spaces'] = hits.get(' ', 0)
    fixed = .25 * stats['spaces']
    matrix = np.zeros((len(ids), len(ids)))
    for c, count in hits.items():
        if c == ' ':
            continue
        key, shift, alt = positions[c]
        stats['punctuation'] += count
        stats['symbolShift'] += shift * count
        stats['symbolAlt'] += alt * count
        fixed += count * (1 + o.geometry(key)[3] + shift + 4*alt)

    def transition(i, j):
        r, x, f, _ = o.geometry(i)
        s, y, g, _ = o.geometry(j)
        if (f <= 4) != (g <= 4):
            return 0.
        cost = .45 + 2*(abs(r-s) >= 2)
        if f == g:
            return cost + (9 + 2*math.hypot(x-y, r-s) if i != j else 0)
        return cost + .60 * (min(f, 11-f) > min(g, 11-g))

    for (a,b), count in edges.items():
        if a in lookup:
            matrix[lookup[a]] += count*np.array([transition(i, positions[b][0]) for i in ids])
        elif b in lookup:
            matrix[lookup[b]] += count*np.array([transition(positions[a][0], i) for i in ids])
        else:
            fixed += count*transition(positions[a][0], positions[b][0])
    stats['symbolCost'] = fixed + matrix.trace()
    return fixed, matrix


def extra(l,words):
    m=o.mapping(l)
    ids=sorted(set(i for i,a in m.values()))
    if set(ids)==set(o.MOVABLE):ids=o.MOVABLE
    lookup={c:ids.index(i) for c,(i,a) in m.items()}
    r,c,f=np.array([(o.geometry(i)[0],i-o.ROWS[o.geometry(i)[0]] if i>=15 else i-1,o.geometry(i)[2]) for i in ids]).T
    n=len(ids)
    i,j=np.indices((n,n))
    same=(f[i]<5)==(f[j]<5)
    diff=same&(f[i]!=f[j])
    sf=(f[i]==f[j])&(i!=j)
    ls=diff&np.isin(c[i],[4,5])&np.isin(c[j],[2,7])
    ls=ls|ls.T
    sc=diff&np.isin(np.where(r[i]>r[j],f[i],f[j]),[2,3,8,9])
    hs=sc&(abs(r[i]-r[j])==1)
    fs=sc&(abs(r[i]-r[j])==2)
    reach=diff&(abs(c[i]-c[j])>=3)&(abs(r[i]-r[j])>=1)
    hard=sf|ls|hs|fs
    i,j,k=np.indices((n,n,n))
    distinct=(f[i]!=f[j])&(f[j]!=f[k])&(f[i]!=f[k])
    mixed=distinct&~same[i,k]
    turn=distinct&same[i,j]&same[j,k]&((f[i]-f[j])*(f[j]-f[k])<0)
    outer=~np.isin(f,[4,7])
    weak=turn&outer[i]&outer[j]&outer[k]
    twice=hard[i,j]&hard[j,k]
    b=1.5*ls+.9*hs+1.2*fs+.45*reach
    t=1.3*weak+.2*turn+1.5*twice-.30*mixed
    pairs=Counter();triples=Counter();stats=Counter()
    req={c for c,(_,a) in m.items() if a}
    free=o.duplicates(l)
    for w,v in Counter(words).items():
        x=w.lower()
        a=o.hold(x,req,free)
        seq=[lookup[ch] for ch in x]
        stats['held']+=sum(a)*v
        stats['upper']+=sum(on and ch.isupper() for on,ch in zip(a,w))*v
        stats['starts']+=sum(on and (not h or not a[h-1]) for h,on in enumerate(a))*v
        stats['untouched']+=v*(not any(a))
        for p in zip(seq,seq[1:]):pairs[p]+=v
        for p in zip(seq,seq[1:],seq[2:]):triples[p]+=v
        stats['hardwords']+=v*any(hard[u,z] for u,z in zip(seq,seq[1:]))
    total=sum(map(len,words))
    a1,a2=np.array(list(pairs), dtype=int).reshape(-1,2).T.copy()
    a3,a4,a5=np.array(list(triples), dtype=int).reshape(-1,3).T.copy()
    v=np.array(list(pairs.values()),float);u=np.array(list(triples.values()),float)
    for name,mask in dict(ls=ls,hs=hs,fs=fs,sf=sf,reach=reach).items():stats[name]=100*(v@mask[a1,a2])/max(1,v.sum())
    for name,mask in dict(weak=weak,mixed=mixed,twice=twice,turn=turn).items():stats[name]=100*(u@mask[a3,a4,a5])/max(1,u.sum())
    thumb=.25*stats['held']+1.5*stats['upper']
    fixed, matrix = symbol_cost(l, words, ids, lookup, stats)
    rows = np.arange(n)
    def calc(q):
        return (fixed+matrix[rows,q].sum()+thumb+v@b[q[a1],q[a2]]+u@t[q[a3],q[a4],q[a5]])/total
    return calc,stats

def physical_presses(words, n, stats):
    return (n + sum(c.isupper() for word in words for c in word)
            + stats['spaces'] + stats['punctuation'] + stats['symbolShift']
            + stats['starts'] + stats['symbolAlt'])


def train():
    return sample('test.text.txt','test.text.modern.txt')

def search(seed,g,words):
    score=prev.engine(g,words)
    add,stats=extra(layout(g),words)
    # Moves preserve the hand and layer of each group, so this term is constant.
    n = sum(map(len, words))
    press_cost = physical_presses(words, n, stats) / n
    home = np.array([o.geometry(i)[0] == 1 for i in o.MOVABLE])
    counts = Counter(c for w in words for c in w.lower())
    mass = np.array([sum(counts[c] for c in group) for group in g]) / n
    rng=random.Random(17000+seed)
    best=np.arange(26)
    for temp,steps in [(.014,1250),(.005,800)]:
        def cost(q):
            raw,d,reward,_,_,p3,*_=score(q)
            return raw+d-reward+add(q)+press_cost+.7*max(0, .59-mass@home[q])
        q=best.copy();minimum=current=cost(q)
        for h in range(steps):
            x,y=rng.choice(prev.moves);q[x],q[y]=q[y],q[x]
            val=cost(q)
            if val<current or rng.random()<math.exp((current-val)/(temp*.001**(h/steps))):
                current=val
                if val<minimum:minimum,best=val,q.copy()
            else:q[x],q[y]=q[y],q[x]
    print(minimum,seed,*score(best),add(best),*(g[z] for z in np.argsort(best)),flush=True)



def evaluate(name,l,w):
    pos,s=o.model(w,l)
    n,raw,home,left,sf,jump,alt=s(np.arange(len(pos)),True)
    old,p2,h2,p3,h3,p4,h4=rolls.score(w,l,raw)
    add,stats=extra(l,w)
    presses = physical_presses(w, n, stats)
    stats['presses'] = presses
    new = old + add(np.arange(len(pos))) + presses / n
    return dict(name=name,letters=n,words=len(w),score=new,old=old,raw=raw,home=home,left=left,alt=alt,p2=p2,h2=h2,p3=p3,h3=h3,p4=p4,h4=h4,**stats)

if __name__=='__main__':
    words=train()
    for row in Path(__file__).with_name('seeds17.txt').read_text().splitlines()[int(sys.argv[1])::2]:
        s,*g=row.split()
        search(int(s),g,words)
