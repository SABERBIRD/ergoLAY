"""Run python tools/compare17.py /path/to/en_ewt-ud-train.conllu > results.csv"""
import csv, re, sys, string
from pathlib import Path
import optimize as o
from model17 import evaluate

def english(rows):
    keys=[dict(id=start+j,primary=ord(c)) for start,row in zip(o.ROWS,rows)
          for j,c in enumerate(row) if c!='-']
    assert len(keys)==26
    return dict(alphabet=string.ascii_lowercase,keys=keys)

def compare(layouts,words):
    for i,(name,l) in enumerate(layouts.items()):
        row=evaluate(name,l,words)
        if not i:base=row['score']
        row['gain_pct']=100*(1-row['score']/base)
        yield row

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text(encoding='utf8')
    sentences=dict.fromkeys(line[9:].strip() for line in text.splitlines() if line.startswith('# text = '))
    en=re.findall('[a-zA-Z]+','\n'.join(sentences))
    layouts={
        'QWERTY':english(['qwertyuiop','asdfghjkl','zxcvbnm']),
        'Dvorak':english(['---pyfgcrl','aoeuidhtns','-qjkxbmwvz']),
        'Colemak':english(['qwfpgjluy-','arstdhneio','zxcvbkm']),
    }
    uk={name:o.read(o.ROOT/path) for name,path in [
        ('ЙЦУКЕН','testing/ytsuken.uk.ansi.txt'),
        ('1ґ4','layouts/no-ai/1g4/ergoLAY1g4.uk.ansi.txt'),
        ('2а17','layouts/ai/2a17/ergoLAY2a17.uk.ansi.txt')]}
    for row in [*compare(layouts,en),*compare(uk,o.corpus('ud-ukrainian-iu/corpus.txt'))]:
        if row['name']=='QWERTY':
            writer=csv.DictWriter(sys.stdout,fieldnames=list(row))
            writer.writeheader()
        writer.writerow(row)
