"""Additional 2a16 path costs. Run from tools or use score() for any version."""
from collections import Counter
from optimize import mapping, duplicates, geometry, hold


def path(steps, continuous):
    # Each step stores the row and the physical finger, plus the key ID.
    n=len(steps)
    if any((a[1]<=4)!=(steps[0][1]<=4) for a in steps):
        return 0.,0.,False,False
    delta=[b[0]-a[0] for a,b in zip(steps,steps[1:])]
    ranks=[min(f,11-f) for _,f,_ in steps]
    moves=[b-a for a,b in zip(ranks,ranks[1:])]
    dist=sum(map(abs,delta))
    up=sum(-d for d in delta if d<0)
    zig=min(delta)<0<max(delta)
    leaps=sum(abs(d)==2 for d in delta)
    repeats=sum(a[1]==b[1] and a[2]!=b[2] for a,b in zip(steps,steps[1:]))
    inward=continuous and min(moves)>0
    penalty=.18*zig+.35*leaps+1.5*max(0,repeats-1)**2+.2*(max(moves)<0)*dist
    bonus={2:.35,3:12.,4:18.}[n]*.80**dist*.76**up*.60**zig*.40**leaps if inward else 0.
    return penalty,bonus,inward,inward and not dist


def score(words,layout,old):
    m=mapping(layout)
    meta={c:(geometry(i)[0],geometry(i)[2],i) for c,(i,_) in m.items()}
    alt={c for c,(_,a) in m.items() if a}
    free=duplicates(layout)
    counts=Counter()
    for word,times in Counter(w.lower() for w in words).items():
        layers=hold(word,alt,free)
        for i in range(len(word)-1):
            for n in range(2,min(4,len(word)-i)+1):
                if (meta[word[i]][1]<=4)!=(meta[word[i+n-1]][1]<=4):
                    break
                counts[word[i:i+n],len(set(layers[i:i+n]))==1]+=times
    rolls=Counter()
    adjustment=0.
    for (gram,continuous),num in counts.items():
        n=len(gram)
        penalty,bonus,inside,flat=path([meta[c] for c in gram],continuous)
        adjustment+=num*(penalty-bonus-(.30 if n==2 else 0))
        rolls[n]+=num*inside
        rolls[n,'flat']+=num*flat
    return (old+adjustment/sum(map(len,words)),*[v for n in (2,3,4) for v in (rolls[n],rolls[n,'flat'])])
