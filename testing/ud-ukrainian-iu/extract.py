"""Run with python extract.py DIR where DIR contains the three original CoNLL-U files."""
from pathlib import Path
from hashlib import sha256
import re
import sys

out = Path(__file__).resolve().parent
def words(s):
    return re.findall('[абвгґдеєжзиіїйклмнопрстуфхцчшщьюя]+', s.lower())

def fragments(s):
    seq = words(s)
    return {tuple(seq[i:i+8]) for i in range(len(seq)-7)}

old = set()
for path in out.parent.glob('test.text*.txt'):
    old.update(fragments(path.read_text(encoding='utf8')))
seen = set()
sentences = []
sources = []
hashes = []
for split in ('train','dev','test'):
    path = Path(sys.argv[1]) / f'uk_iu-ud-{split}.conllu'
    hashes.append(sha256(path.read_bytes()).hexdigest()+'  '+path.name)
    sources.append('## '+split)
    for line in path.read_text(encoding='utf8').splitlines():
        if line.startswith(('# author = ', '# source = ', '# doc_title = ', '# newdoc id = ')):
            sources.append(line)
        if not line.startswith('# text = '):
            continue
        text = line[9:].strip()
        if not words(text) or text in seen or fragments(text) & old:
            continue
        seen.add(text)
        sentences.append(text)
    print(split,len(sentences))
for file,lines in [('corpus.txt',sentences),('sources.txt',sources),('inputs.sha256',hashes)]:
    (out/file).write_text('\n'.join(lines)+'\n',encoding='utf8')
print(len(words(' '.join(sentences))),sum(map(len,words(' '.join(sentences)))))
