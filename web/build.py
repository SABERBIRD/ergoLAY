"""Build a self-contained GitHub Pages app using only Python's standard library."""
from pathlib import Path
from collections import Counter
import json,re,runpy

web=Path(__file__).resolve().parent
root=web.parent
sources=runpy.run_path(str(root/'tools/generate-preview.py'))['sources']
abc='абвгґдеєжзиіїйклмнопрстуфхцчшщьюя'
layouts={}
for name,p in sources():
    keys=json.loads(p.read_text(encoding='utf-8-sig'))['keys']
    def symbol(k,layer):
        n=k.get(layer,-1)
        return chr(n) if n>=32 and (chr(n).isalpha() or chr(n) in '.,?') else ''
    layout={k['id']:[symbol(k,x) for x in ('primary','altGr','shift')] for k in keys}
    assert sorted(c for v in layout.values() for c in v[:2] if c in abc and c)==sorted(abc)
    layouts[name]={i:v for i,v in layout.items() if any(v)}
corpora={}
for name,path in [('ud','ud-ukrainian-iu/corpus.txt'),('modern','test.text.modern.txt'),('base','test.text.txt')]:
    text=(root/'testing'/path).read_text(encoding='utf8')
    words=re.findall(f'[{abc}]+',text.lower())
    corpora[name]=[Counter(''.join(words))]+[Counter(a+b for w in words for a,b in zip(w,w[d:])) for d in (1,2)]+[Counter(c.lower() for c in text if c in abc.upper())]
    for size in (3,4):
        corpora[name].append(Counter(w[i:i+size] for w in words for i in range(len(w)-size+1)))
    # Store aggregate counts only, not the source words.
    summaries={}
    counts=Counter(words)
    for version,layout in layouts.items():
        alt=frozenset(k[1] for k in layout.values() if k[1] in abc and k[1])
        if alt not in summaries:
            used=multiple=0
            for word,times in counts.items():
                if alt.isdisjoint(word):
                    continue
                used+=times
                if sum(c in alt and (not i or word[i-1] not in alt) for i,c in enumerate(word))>1:
                    multiple+=times
            summaries[alt]=(used,multiple)
        if len(corpora[name])==6:
            corpora[name].append({})
        corpora[name][6][version]=summaries[alt]
data=json.dumps([abc,layouts,corpora],ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
html=(web/'template.html').read_text().replace('/*STYLE*/',(web/'style.css').read_text()).replace('/*DATA*/',data).replace('/*APP*/',(web/'app.js').read_text())
(root/'index.html').write_text(html,encoding='utf8')
