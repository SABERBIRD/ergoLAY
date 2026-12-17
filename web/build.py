"""Build a self-contained GitHub Pages app using only Python's standard library."""
from pathlib import Path
from collections import Counter
import json,re,runpy,sys

web=Path(__file__).resolve().parent
root=web.parent
sys.path.insert(0,str(root/"tools"))
from layers import hold
import punctuation
sources=runpy.run_path(str(root/'tools/generate-preview.py'))['sources']
abc='абвгґдеєжзиіїйклмнопрстуфхцчшщьюя'
layouts={}
symbols={}
for name,p in sources():
    keys=json.loads(p.read_text(encoding='utf-8-sig'))['keys']
    symbols[name]=punctuation.positions({'keys':keys})
    def symbol(k,layer):
        n=k.get(layer,-1)
        return chr(n) if n>=32 and (chr(n).isalpha() or punctuation.ALIASES.get(chr(n),chr(n)) in punctuation.MARKS) else ''
    layout={k['id']:[symbol(k,x) for x in ('primary','altGr','shift')] for k in keys}
    assert sorted(c for v in layout.values() for c in set(v[:2]) if c in abc and c)==sorted(abc)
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
    counts=Counter(re.findall(f'[{abc}{abc.upper()}]+',text))
    details={}
    corpora[name].append(details)
    for version,layout in layouts.items():
        alt=frozenset(k[1] for k in layout.values() if k[1] and k[1] in abc and k[1]!=k[0])
        free=frozenset(k[0] for k in layout.values() if k[0] and k[0] in abc and k[0]==k[1])
        if (alt,free) not in summaries:
            used=multiple=0
            # Uppercase in these histograms denotes a held duplicate only.
            # Actual capitals are already counted in a separate Shift histogram.
            extra=[Counter() for _ in range(4)] if free else []
            caps=Counter()
            for original,times in counts.items():
                word=original.lower()
                if not alt.isdisjoint(word):
                    used+=times
                    held=hold(word,alt,free)
                    multiple+=times*(sum(v and (not i or not held[i-1]) for i,v in enumerate(held))>1)
                    if free:
                        for c,on in zip(original,held):
                            if on and c.isupper() and c.lower() in free:
                                caps[c.lower()]+=times
                        word=''.join(c.upper() if on and c in free else c for c,on in zip(word,held))
                for k,group in enumerate(extra,1):
                    for i in range(len(word)-k+1):
                        group[word[i:i+k]]+=times
            summaries[alt,free]=[used,multiple,*extra,caps]
        details[version]=summaries[alt,free]
    corpora[name].extend([None,punctuation.counts(text,abc)])
data=json.dumps([abc,layouts,corpora,symbols,punctuation.MARKS,punctuation.ALIASES],ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
html=(web/'template.html').read_text().replace('/*STYLE*/',(web/'style.css').read_text()).replace('/*DATA*/',data).replace('/*APP*/',(web/'app.js').read_text())
(root/'index.html').write_text(html,encoding='utf8')
