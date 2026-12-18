"""Build the ergoLAY ANSI + ortholinear split diagrams from KLANext JSON."""
from pathlib import Path
import argparse
import json
from html import escape
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
WHITE, MINT, DIM = '#f4f7fc', '#67e3d1', '#97a9c1'
ANSI = [
    [*range(13), (None, 2)],
    [(None, 1.5), *range(15, 27), (27, 1.5)],
    [(None, 1.75), *range(29, 40), (None, 2.25)],
    [(41, 2.25), *range(42, 52), (52, 2.75)],
    [(i, 6.25 if i == 56 else 1.25) for i in range(53, 61)],
]


LABELS = {41: 'Shift', 52: 'Shift', 56: 'Space', 57: 'AltGr'}
PUNCT = ".,?!'’ʼ‘«»“”„\""


def marks(key):
    def char(layer):
        value = key.get(layer, -1)
        return chr(value) if value >= 32 else ''
    base, alt, shift = map(char, ('primary', 'altGr', 'shift'))
    return (base if base.isalpha() or base in PUNCT else '',
            alt if alt.isalpha() else '', shift if shift in PUNCT else '')


def diagram(path, name):
    keys = {k['id']: marks(k) for k in json.loads(path.read_text(encoding='utf-8-sig'))['keys']}
    symbols = {i: v for i, v in keys.items() if any(v)}
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1560" height="1280" viewBox="0 0 1560 1280">',
           f'<title>{"" if name=="ЙЦУКЕН" else "ergoLAY "}{escape(name)} — ANSI та Ortho Split</title>',
           '<rect width="1560" height="1280" rx="26" fill="#111d2e"/>']

    if name != 'ЙЦУКЕН':
        license_text = (ROOT / 'LICENSE').read_text(encoding='utf8').strip()
        out.insert(2, f'<metadata>{escape(license_text)}</metadata>')

    def text(x, y, t, size, color, weight='normal', anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" '
                   f'font-size="{size}" fill="{color}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{escape(t)}</text>')

    if name == 'ЙЦУКЕН':
        text(40, 65, name, 35, WHITE, 'bold')
    else:
        text(40, 65, 'ergoLAY', 35, WHITE, 'bold')
        text(227, 65, '/', 32, '#61748d')
        text(264, 65, name, 34, MINT)
    legend = [(1190, 'Основний', WHITE), (1410, 'AltGr', MINT)]
    if any(sh for _, _, sh in symbols.values()):
        legend.insert(0, (1050, 'Shift', DIM))
    for x, label, color in legend:
        out.append(f'<circle cx="{x}" cy="54" r="6" fill="{color}"/>')
        text(x+19, 62, label, 23, color)
    for title, y, start in [('ANSI', 122, 116), ('ORTHO SPLIT', 691, 211)]:
        text(36, y, title, 20, DIM, 'bold')
        out.append(f'<path d="M{start} {y-7} H1525" stroke="#304156" stroke-width="2"/>')

    drawn = Counter()

    def keycap(i, x, y, width=90):
        base, alt, shift = keys.get(i, ('', '', ''))
        if i in symbols:
            drawn[i] += 1
        bg = '#214451' if alt and alt != base else '#2c405a' if base.isalpha() else '#1c2c41'
        out.append(f'<rect x="{x}" y="{y}" width="{width}" height="90" rx="13" fill="{bg}"/>')
        if i in LABELS:
            color = MINT if i == 57 else '#c1cfdf'
            text(x+width/2, y+54, LABELS[i], 22 if width==90 else 24, color, anchor='middle')
        if base.isalpha():
            text(x+15, y+63, base, 44, WHITE)
        elif base:
            text(x+width/2-(16 if shift else 0), y+60, base, 39 if base=='?' else 48,
                 '#c1cfdf', anchor='middle')
        if alt:
            text(x+width-12, y+33, alt, 29, MINT, anchor='end')
        if shift:
            text(x+width-12, y+32, shift, 30, DIM, anchor='end')
        if i in (32, 35):
            out.append(f'<rect x="{x+29}" y="{y+82}" width="32" height="4" rx="2" fill="#a6bbd1"/>')

    out.append('<g id="ansi">')
    for r, row in enumerate(ANSI):
        x = 35
        for item in row:
            i, units = item if isinstance(item, tuple) else (item, 1)
            keycap(i, x, 145+r*100, units*100-10)
            x += units*100
    assert drawn == Counter(symbols.keys()), (path, drawn)
    drawn.clear()
    out.append('</g>')

    # Extra outer columns keep the right bracket key in early layouts.
    wide = 26 in symbols or 12 in symbols
    rows = [list(range(12)), [None, *range(15, 26)],
            [None, *range(29, 40)], [41, *range(42, 52), 52]]
    out.append('<g id="split">')
    for r, row in enumerate(rows):
        if wide:
            row = [None, *row, [12, 26, None, None][r]]
        for col, i in enumerate(row):
            right = col >= len(row)//2
            x = (35 if wide else 125) + 100*col + (100 if wide else 120)*right
            keycap(i, x, 715+r*100)
    # Three outer keys aligned to the grid. Move each thumb group 0.5U inward.
    left, right = (435, 835) if wide else (425, 845)
    for x in (left-300, left-200, left-100, right+300, right+400, right+500):
        keycap(None, x, 1115)
    for j in range(3):
        keycap(56 if j==2 else None, left+50+100*j, 1115)
        keycap(57 if j==0 else None, right-50+100*j, 1115)
    assert drawn == Counter(symbols.keys()), (path, drawn)
    out.extend(['</g>', '</svg>'])
    return '\n'.join(out)+'\n'


def sources():
    paths = (ROOT/'layouts').glob('*/*.uk.ansi.txt')
    layouts = {p.parent.name: p for p in paths}
    def order(name):
        if name == "ytsuken":
            return "y", 0
        prefix = name[:2] if not name.isdecimal() else ''
        return prefix, int(name[len(prefix):])
    for name in sorted(layouts, key=order):
        yield name, layouts[name]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version', nargs='?', choices=['all', *dict(sources())], default='all')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for version, src in sources():
        if args.version not in ('all', version):
            continue
        svg = diagram(src, 'ЙЦУКЕН' if version=='ytsuken' else version)
        target = src.with_name(src.name.removesuffix('.uk.ansi.txt')+'.svg')
        if args.check:
            if not target.exists() or target.read_text(encoding='utf-8') != svg:
                raise SystemExit(f'Out of date: {target}')
        else:
            target.write_text(svg, encoding='utf-8')
        print(target.relative_to(ROOT))
