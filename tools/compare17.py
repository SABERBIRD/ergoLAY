"""Run python tools/compare17.py /path/to/en_ewt-ud-train.conllu > results.csv"""
import csv, sys, string
from pathlib import Path
import optimize as o
from model17 import evaluate, sample
from punctuation import Sample

def english(rows, punctuation):
    keys=[dict(id=start+j,primary=ord(c)) for start,row in zip(o.ROWS,rows)
          for j,c in enumerate(row) if c!='-']
    assert len(keys)==26
    for key, primary, shifted in punctuation:
        keys.append(dict(id=key, primary=ord(primary), shift=ord(shifted)))
    return dict(alphabet=string.ascii_lowercase,keys=keys)

def compare(layouts,words):
    for i,(name,l) in enumerate(layouts.items()):
        row=evaluate(name,l,words)
        if not i:base=row['score']
        row['gain_pct']=100*(1-row['score']/base)
        yield row

def english_layouts():
    standard = [(1,'1','!'),(39,"'",'"'),(49,',','<'),(50,'.','>'),(51,'/','?')]
    dvorak = [(1,'1','!'),(15,"'",'"'),(16,',','<'),(17,'.','>'),(25,'/','?')]
    return {
        'QWERTY':english(['qwertyuiop','asdfghjkl','zxcvbnm'],standard),
        'Dvorak':english(['---pyfgcrl','aoeuidhtns','-qjkxbmwvz'],dvorak),
        'Colemak':english(['qwfpgjluy-','arstdhneio','zxcvbkm'],standard),
    }

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text(encoding='utf8')
    sentences=dict.fromkeys(line[9:].strip() for line in text.splitlines() if line.startswith('# text = '))
    en=Sample('\n'.join(sentences),string.ascii_lowercase)
    layouts=english_layouts()
    uk={name:o.read(o.ROOT/path) for name,path in [
        ('ЙЦУКЕН','layouts/ytsuken/ytsuken.uk.ansi.txt'),
        ('1ґ4','layouts/1g4/ergoLAY1g4.uk.ansi.txt'),
        ('2а17','layouts/2a17/ergoLAY2a17.uk.ansi.txt'),
        ('2а18','layouts/2a18/ergoLAY2a18.uk.ansi.txt')]}
    for row in [*compare(layouts,en),*compare(uk,sample('ud-ukrainian-iu/corpus.txt'))]:
        if row['name']=='QWERTY':
            writer=csv.DictWriter(sys.stdout,fieldnames=list(row))
            writer.writeheader()
        writer.writerow(row)
