from pathlib import Path
import sys,runpy,json
from collections import Counter
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import optimize as o
import rolls, model17
scores=json.loads(Path('/tmp/ergoscores.json').read_text())
sources=runpy.run_path(str(root/'tools/generate-preview.py'))['sources']
for key,file in [('base','test.text.txt'),('modern','test.text.modern.txt'),('ud','ud-ukrainian-iu/corpus.txt')]:
    words=model17.sample(file)
    counts=Counter(w.lower() for w in words)
    for name,path in sources():
        layout=o.read(path)
        pos,score=o.model(words,layout)
        free=o.duplicates(layout)
        mapping=o.mapping(o.read(path))
        meta={c:(o.geometry(i)[2],alt) for c,(i,alt) in mapping.items()}
        required={c for c,(_,alt) in mapping.items() if alt}
        starts=used=multiple=full=broken=middle=0
        for word,times in counts.items():
            held=o.hold(word,required,free)
            seq=[(meta[c][0],on) for c,on in zip(word,held)]
            presses=sum(layer and (not i or not seq[i-1][1]) for i,(_,layer) in enumerate(seq))
            starts+=presses*times
            used+=(presses>0)*times
            multiple+=(presses>1)*times
            for (a,x),(b,y),(c,z) in zip(seq,seq[1:],seq[2:]):
                if a<b<c<=4 or a>b>c>=7:
                    if x==y==z:
                        full+=times
                    else:
                        broken+=times
                        middle+=(x!=y!=z)*times
        directions=np.zeros((2,3),dtype=int)
        for word,times in counts.items():
            held=o.hold(word,required,free)
            for idx,(a,b) in enumerate(zip(word,word[1:])):
                (i,x),(j,y)=meta[a],meta[b]
                if held[idx]==held[idx+1] and i!=j and (i<=4)==(j<=4):
                    delta=o.geometry(mapping[b][0])[0]-o.geometry(mapping[a][0])[0]
                    directions[int((i>j)==(i<=4)),1+int(np.sign(delta))]+=times
        expected=[*score(np.arange(len(pos)),True),starts,used,multiple,full,broken,middle,*directions.flat]
        expected.extend(rolls.score(words,layout,expected[1]))
        add,stats=model17.extra(layout,words)
        expected[-7]+=add(np.arange(len(pos)))
        physical = (expected[0] + sum(c.isupper() for w in words for c in w)
                    + stats['spaces'] + stats['punctuation'] + stats['symbolShift'] + starts + stats['symbolAlt'])
        expected[-7] += physical / expected[0]
        expected.append(physical)
        np.testing.assert_allclose(scores[key][name],expected,atol=1e-8,err_msg=key+' '+name)
    print(key,len(scores[key]),'layouts OK')
