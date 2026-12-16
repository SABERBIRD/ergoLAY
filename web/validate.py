from pathlib import Path
import sys,runpy,json
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import optimize as o
scores=json.loads(Path('/tmp/ergoscores.json').read_text())
sources=runpy.run_path(str(root/'tools/generate-preview.py'))['sources']
for key,file in [('base','test.text.txt'),('modern','test.text.modern.txt'),('ud','ud-ukrainian-iu/corpus.txt')]:
    words=o.corpus(file)
    for name,path in sources():
        pos,score=o.model(words,o.read(path))
        np.testing.assert_allclose(scores[key][name],score(np.arange(len(pos)),True),atol=1e-8)
    print(key,len(scores[key]),'layouts OK')
