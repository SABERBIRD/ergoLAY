"""Check local documentation links, layout metadata, rendered previews."""
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]
license_text = (root / 'LICENSE').read_bytes()
for doc in root.rglob('*.md'):
    if doc.name == 'UPSTREAM.md' or '.git' in doc.parts:
        continue
    for href in re.findall(r'\]\(([^)]+)\)', doc.read_text(encoding='utf8')):
        url = urlsplit(href)
        if url.netloc == 'saberbird.github.io' and url.path.startswith('/ergoLAY/'):
            page = url.path.removeprefix('/ergoLAY/') or 'index.html'
            assert (root / page).is_file(), (doc, href)
            if url.fragment:
                assert f"'#{url.fragment}'" in (root / 'web/app.js').read_text(encoding='utf8'), (doc, href)
        if url.scheme or url.netloc:
            continue
        target = doc.parent / unquote(url.path) if url.path else doc
        assert target.exists(), (doc, href)
        if url.fragment and target.suffix == '.md':
            md = target.read_text(encoding='utf8')
            headings = re.findall(r'^#+ (.*)$', md, re.M)
            anchors = {re.sub(r'[^\w -]', '', h.lower()).replace(' ', '-') for h in headings}
            assert unquote(url.fragment) in anchors or f'id="{url.fragment}"' in md, (doc, href)
with (root / 'source-manifest.csv').open(encoding='utf8') as manifest:
    for row in csv.DictReader(manifest):
        assert (root / row['repository_path']).is_file(), row

gallery = (root / 'versions.md').read_text(encoding='utf8')
for folder in (root / 'layouts').iterdir():
    if not folder.is_dir():
        continue
    v = folder.name
    svg = folder / ('ytsuken.svg' if v == 'ytsuken' else f'ergoLAY{v}.svg')
    assert gallery.count(f']({svg.relative_to(root).as_posix()})') == 1, svg
    if v == 'ytsuken':
        reference = json.loads((folder / 'ytsuken.uk.ansi.txt').read_text(encoding='utf8'))
        assert reference['keys'] and 'йцукен' in reference['label'].lower()
        continue
    path = folder / f'ergoLAY{v}.uk.ansi.txt'
    data = json.loads(path.read_text(encoding='utf8'))
    assert data['label'] == path.stem and data['license'] == 'MIT', path
    assert data['licenseText'] == license_text.decode().strip(), path
    for klc in folder.glob('*.klc'):
        source = klc.read_bytes().decode('utf-16')
        assert f'KBD\tergo{v}\t"ergoLAY {v}"\r\n' in source, klc
        assert 'MIT License' in source and source.count(f'(ergoLAY {v})') == 2, klc

subprocess.run([sys.executable, root / 'tools/generate-preview.py', '--check'], check=True)
print('Links, metadata, previews OK')
