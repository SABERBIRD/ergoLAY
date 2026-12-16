"""Run with Python 3.10+, and NumPy. Positions index physical ANSI keys."""
import json
import random
import re
from copy import deepcopy
from math import exp
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'layouts/no-ai/1g4/ergoLAY1g4'
OUT = ROOT / 'layouts/ai/2a8/ergoLAY2a8'
ROWS = [15, 29, 42]
IDS = [start + col for start in ROWS for col in range(10)]
LAYERS = ['primary', 'shift', 'altGr', 'shiftAltGr']
UA = 'абвгґдеєжзиіїйклмнопрстуфхцчшщьюя'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def keys(layout):
    return {k['id']: k for k in layout['keys']}


BASE = read(SRC.with_suffix('.uk.ansi.txt'))
K = keys(BASE)
MOVABLE = [i for i in IDS if chr(K[i]['primary']) in UA]
LEFT = {i for i in MOVABLE if K[i]['finger'] <= 4}
PAIRED = {i for i in MOVABLE if K[i]['altGr'] > 0}


def corpus(name):
    text = (ROOT / 'testing' / name).read_text(encoding='utf8').lower()
    return re.findall(f'[{UA}]+', text)


def mapping(layout):
    result = {}
    for k in layout['keys']:
        for layer in ['primary', 'altGr']:
            if k.get(layer, -1) > 0 and (c := chr(k[layer])) in UA:
                assert c not in result
                result[c] = k['id'], layer == 'altGr'
    assert set(result) == set(UA)
    return result


# Distances and relative effort for each physical position, including extra
# right pinky keys in the standard Ukrainian layout.
def geometry(i):
    if 1 <= i <= 10:
        # Layouts 3 and 4 use number keys 6 and 7 for letters.
        return -1, i - 1.5, K[i]["finger"], 2.4 + (.85 if i in (5, 6) else 0)
    row = next(r for r, start in enumerate(ROWS) if start <= i < start + 12)
    col = i - ROWS[row]
    finger = K[i]['finger']
    effort = [1., 0., 1.35][row] + {1: .65, 2: .22, 9: .22, 10: .65}.get(finger, 0)
    if col in (4, 5):
        effort += .85
    return row, col + [0, .25, .75][row], finger, effort + 1.5 * max(0, col - 9)


def model(words, layout):
    m = mapping(layout)
    positions = sorted({p for p, alt in m.values()})
    index = {c: positions.index(p) for c, (p, alt) in m.items()}
    n = len(positions)
    freq = np.zeros(n)
    pairs = np.zeros((n, n))
    skip = np.zeros_like(pairs)
    alt = 0
    for word in words:
        seq = [index[c] for c in word]
        for c, i in zip(word, seq):
            freq[i] += 1
            alt += m[c][1]
        for a, b in zip(seq, seq[1:]):
            pairs[a, b] += 1
        for a, b in zip(seq, seq[2:]):
            skip[a, b] += 1
    total = freq.sum()
    freq /= total
    row, x, finger, effort = np.array([geometry(i) for i in positions]).T
    left = finger <= 4
    same_hand = left[:, None] == left
    same = (finger[:, None] == finger) & ~np.eye(n, dtype=bool)
    dy = abs(row[:, None] - row)
    distance = np.hypot(x[:, None] - x, dy)
    jump = same_hand & (dy >= 2)
    transition = same * (5 + 2 * distance) + .45 * same_hand + 2 * jump
    loads = (finger == np.array([1,2,3,4,7,8,9,10])[:, None]).astype(float)
    limits = np.array([.10,.14,.18,.22,.22,.18,.14,.10])

    def score(order, report=False):
        # order maps original letter bundles to destination positions.
        mass = np.empty(n)
        mass[order] = freq
        ix = order[:, None], order
        balance = mass @ left
        penalty = 20 * (balance - .5)**2 + 35 * np.sum(np.maximum(loads @ mass - limits, 0)**2)
        value = mass @ effort + penalty + 2 * alt / total
        value += ((pairs * transition[ix]).sum() + 1.5 * (skip * same[ix]).sum()) / total
        if report:
            return (int(total), value, 100 * mass @ (row == 1), 100 * balance,
                    100 * (pairs * same[ix]).sum() / pairs.sum(),
                    100 * (pairs * jump[ix]).sum() / pairs.sum(), 100 * alt / total)
        return value

    return positions, score


def search(words):
    pos, score = model(words, BASE)
    assert pos == MOVABLE
    rng = random.Random(184)
    best = np.arange(len(pos))
    minimum = score(best)
    for restart in range(10):
        order = np.arange(len(pos))
        current = score(order)
        for step in range(12000):
            a, b = rng.sample(range(len(pos)), 2)
            if ((pos[a] in PAIRED and pos[order[b]] not in LEFT) or
                    (pos[b] in PAIRED and pos[order[a]] not in LEFT)):
                continue
            order[a], order[b] = order[b], order[a]
            cost = score(order)
            temperature = .075 * .002 ** (step / 12000)
            if cost < current or rng.random() < exp((current - cost) / temperature):
                current = cost
                if cost < minimum:
                    minimum, best = cost, order.copy()
            else:
                order[a], order[b] = order[b], order[a]
    return {pos[j]: i for i, j in zip(pos, best)}


def generate(dest):
    assert set(dest) == set(dest.values()) == set(MOVABLE)
    assert all(d in LEFT for d, s in dest.items() if s in PAIRED)
    layout = deepcopy(BASE)
    layout['label'] = 'ergoLAY2a8.uk.ansi'
    for d, k in keys(layout).items():
        if d in dest:
            k.update({layer: K[dest[d]][layer] for layer in LAYERS})
    mapping(layout)
    OUT.with_suffix('.uk.ansi.txt').write_text(json.dumps(layout, indent=4)+'\n', encoding='utf8')
    return layout


def export_klc(dest, layout):
    # Keep physical scan codes and virtual keys (including Ctrl shortcuts).
    scans = {start + j: f'{scan+j:02x}' for start, scan in
             zip(ROWS, (0x10, 0x1e, 0x2c)) for j in range(10)}
    source = SRC.with_suffix('.klc').read_text(encoding='utf-16')
    source = source.replace('ergoLAY1G4 - refined using bigram and trigram analysis in Gephi and klanext.keyboard-design.com',
                            'ergoLAY 2a8').replace('KBD\tergoLAY\t', 'KBD\tergo2a8\t')
    source = source.replace('(ergoLAY)', '(ergoLAY 2a8)').replace('VERSION\t1.4', 'VERSION\t2.8')
    # Use one regular space to match KLANext.
    source = re.sub(r'^39\tSPACE\t.*$', '39\tSPACE\t\t0\t0020\t0020\t-1\t-1\t-1', source, flags=re.M)
    source = re.sub(r'\nLIGATURE\n.*?\nKEYNAME\n', '\nKEYNAME\n', source, flags=re.S)
    header, body = source.split('\nLAYOUT', 1)
    body, footer = body.split('\nKEYNAME\n', 1)
    lines = body.splitlines(keepends=True)
    offsets = {line.split('\t')[0]: i for i, line in enumerate(lines)}
    for d, s in dest.items():
        idx = offsets[scans[d]]
        prefix = lines[idx].split('\t', 2)[:2]
        old = body.splitlines(keepends=True)[offsets[scans[s]]]
        lines[idx] = '\t'.join(prefix + [old.split('\t', 2)[2]])
    for i in IDS:
        fields = lines[offsets[scans[i]]].split()
        assert [int(fields[j], 16) for j in (3,4,6,7)] == [keys(layout)[i][l] for l in LAYERS]
    output = header + '\nLAYOUT' + ''.join(lines) + '\nKEYNAME\n' + footer
    OUT.with_suffix('.klc').write_bytes(b'\xff\xfe' + output.replace('\n','\r\n').encode('utf-16le'))


if __name__ == '__main__':
    train = corpus('test.text.txt')
    dest = search(train)
    result = generate(dest)
    export_klc(dest, result)
    import subprocess
    import sys
    subprocess.run([sys.executable, ROOT/'tools/generate-preview.py', '2a8'], check=True)
    print(''.join(chr(keys(result)[i]['primary']) for i in IDS))
    for words in [train, corpus('test.text.modern.txt')]:
        for path in [ROOT/'testing/ytsuken.uk.ansi.txt', SRC.with_suffix('.uk.ansi.txt'),
                     ROOT/'layouts/ai/2a7/ergoLAY2a7.uk.ansi.txt', OUT.with_suffix('.uk.ansi.txt')]:
            pos, score = model(words, read(path))
            print(path.name, '%d %.4f %.2f %.2f %.2f %.2f %.2f' % score(np.arange(len(pos)), True))
