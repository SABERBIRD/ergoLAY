"""Run with Python 3.10+, and NumPy. Positions index physical ANSI keys."""
from collections import Counter
from functools import lru_cache
from itertools import product
import json
import random
import re
from copy import deepcopy
from math import exp
from pathlib import Path

import numpy as np
from layers import hold

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'layouts/2a11/ergoLAY2a11'
OUT = ROOT / 'layouts/2a13/ergoLAY2a13'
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
MOVABLE = [i for i in IDS if K[i]['primary'] > 0 and chr(K[i]['primary']) in UA]
LEFT = {i for i in MOVABLE if K[i]['finger'] <= 4}
# Selected Ukrainian key bundles in physical ANSI order, skipping punctuation and N.
SELECTED = "хж шщ еє у п р д ч бь а о ий ії т в н с к ф ю я гґ м л з ц".split()
EXTRAS = dict("уў яё аэ юы фъ".split())


def selected_layout(extras=False, version='2a13'):
    if version not in ('2a13', '2a14', '2a15', '2a16'):
        raise ValueError(version)
    bundles = SELECTED
    extra_letters = EXTRAS
    if version in ('2a14', '2a15'):
        changes = {'хж': 'ж', 'о': 'оф', 'ф': 'х'}
        if version == '2a15':
            changes.update({'я': 'ю', 'ю': 'я'})
        bundles = [changes.get(key, key) for key in SELECTED]
        extra_letters = {**EXTRAS, 'х': EXTRAS['ф']}
    if version == '2a16':
        bundles = 'ж шщ еє бь м у д з к а ий ії рф в н о т с х ю гґ я л ц п ч'.split()
        extra_letters = {c:c for c in 'жкахюя'}
    layout = deepcopy(BASE)
    layout['label'] = f'ergoLAY{version}.uk.ansi'
    assert sorted(''.join(bundles)) == sorted(UA)
    physical = keys(layout)
    for i, bundle in zip(MOVABLE, bundles, strict=True):
        base = bundle[0]
        alt = bundle[1:] or (extra_letters.get(base, '') if extras else '')
        assert not alt or i in LEFT
        physical[i].update(primary=ord(base), shift=ord(base.upper()),
                           altGr=ord(alt) if alt else -1,
                           shiftAltGr=ord(alt.upper()) if alt else -1)
    mapping(layout)
    return layout


def corpus(name):
    text = (ROOT / 'testing' / name).read_text(encoding='utf8')
    return re.findall(f'[{UA}{UA.upper()}]+', text)


def duplicates(layout):
    return {chr(k['primary']) for k in layout['keys']
            if k.get('primary',-1)>0 and k['primary']==k.get('altGr')
            and chr(k['primary']) in layout.get('alphabet', UA)}


def mapping(layout):
    alphabet=layout.get("alphabet",UA)
    result = {}
    for k in layout['keys']:
        for layer in ['primary', 'altGr']:
            if k.get(layer, -1) > 0 and (c := chr(k[layer])) in alphabet:
                if layer == 'altGr' and k.get('primary') == k[layer]:
                    continue
                assert c not in result
                result[c] = k['id'], layer == 'altGr'
    assert set(result) == set(alphabet)
    return result


# Distances and relative effort for each physical position, including extra
# right pinky keys in the standard Ukrainian layout.
def geometry(i):
    if 0 <= i <= 12:
        # Layouts 3 and 4 use number keys 6 and 7 for letters.
        return -1, i - 1.5, K[i]["finger"], 2.4 + (.85 if i in (5, 6) else 0)
    row = next(r for r, start in enumerate(ROWS) if start <= i < start + 12)
    col = i - ROWS[row]
    finger = K[i]['finger']
    effort = [1., 0., 1.35][row] + {1: .65, 2: .22, 9: .22, 10: .65}.get(finger, 0)
    if col in (4, 5):
        effort += .85
    return row, col + [0, .25, .75][row], finger, effort + 1.5 * max(0, col - 9)


FINGERS = (1,2,3,4,7,8,9,10)


def sequence_cost(seq):
    """Context beyond individual key pairs. Fingers are numbered left to right."""
    moves = []
    for a, b in zip(seq, seq[1:]):
        d = (b-a) if a <= 4 else (a-b)
        moves.append((d > 0) - (d < 0) if (a <= 4) == (b <= 4) else 0)
    # A hand switch or repeated finger breaks the uninterrupted roll.
    # The pair and skip costs still apply on these windows.
    if 0 in moves:
        return 0.
    reversals = sum(a != b for a, b in zip(moves, moves[1:]))
    if len(seq) == 3:
        return .35 * reversals + .65 * (moves[0] < 0)
    return .20 * reversals + .45 * (moves[0] < 0)


@lru_cache(None)
def cost_table(size):
    return np.array([sequence_cost(seq) for seq in product(FINGERS, repeat=size)])


def windows(counter):
    if not counter:
        return lambda codes: 0.
    ids = np.array(list(counter), dtype=np.intp).T.copy()
    counts = np.array(list(counter.values()), dtype=float)
    table = cost_table(len(ids))

    def evaluate(codes):
        # Pack 3 or 4 finger indices into one base-8 lookup per unique n-gram.
        index = codes[ids[0]]
        for column in ids[1:]:
            index *= 8
            index += codes[column]
        return (counts * table[index]).sum()
    return evaluate


# Fixed reference costs from the three pre-AltGr training runs.
# A fixed scale keeps the score independent of the other layout in the UI.
SCALES = (1.30092, 1.30150, 1.28191)


def profiles(f, total):
    costs = [0., 0., 0.]
    for a, b, c, d, shift in ((f[3], f[2], f[1], f[0], f[8]),
                               (f[4], f[5], f[6], f[7], f[9])):
        little = d + shift
        def single(x, t):
            return 70 * (x / total - t)**2
        def pair(x, y, t):
            return 140 * ((x+y)/(2*total)-t)**2 + 35 * max(0, abs(x-y)/total-.02)**2
        def gap(x, y):
            return 300 * max(0, .015+y-x)**2
        def end(x):
            return 100 * max(0, .02+d-x)**2 + 250 * max(0, .01+little-x)**2
        costs[0] += (single(a,.17)+single(b,.155)+single(c,.105)+single(little,.07)
                     + gap(a,b)+gap(b,c)+end(c))
        costs[1] += (single(a,.17)+pair(b,c,.13)+single(little,.07)
                     + gap(a,max(b,c))+end(min(b,c)))
        costs[2] += pair(a,b,.1625)+pair(c,little,.0875)+gap(min(a,b),max(c,little))
    return costs


def layer_windows(counter, size):
    # A broken monotone roll incurs a surcharge in addition to physical costs.
    if not counter:
        return lambda codes: 0.
    ids = np.array(list(counter)).T.copy()
    weights = np.array(list(counter.values()), dtype=float)
    def monotone(seq):
        return (seq[0]//4 == seq[-1]//4 and
                (all(a < b for a,b in zip(seq,seq[1:])) or
                 all(a > b for a,b in zip(seq,seq[1:]))))
    table = np.array([monotone(s) for s in product(range(8),repeat=size)])
    def evaluate(codes):
        index = codes[ids[0]]
        for col in ids[1:]:
            index *= 8
            index += codes[col]
        return weights @ table[index]
    return evaluate


def model(words, layout, legacy=False, *, previous=False, layered=True, positions=None, uphill=.60):
    # previous reproduces 2a12, legacy keeps the pre-Shift evaluation.
    directional = not (previous or legacy)
    m = mapping(layout)
    required = {c for c,(_,alt) in m.items() if alt}
    transparent = duplicates(layout)
    layered = layered and directional
    if positions is None:
        positions = sorted({p for p, alt in m.values()})
    index = {c: positions.index(p) for c, (p, alt) in m.items()}
    n = len(positions)
    freq = np.zeros(n)
    upper = np.zeros(n)
    pairs = np.zeros((n, n))
    returns = np.zeros_like(pairs)
    skip = np.zeros_like(pairs)
    far = np.zeros_like(pairs)
    triples, quads = Counter(), Counter()
    alt = starts = repeats = 0
    continuous = np.zeros_like(pairs)
    broken3, broken4 = Counter(), Counter()
    for word in words:
        seq = [index[c] for c in word.lower()]
        if layered:
            layers = hold(word.lower(), required, transparent)
            for j, layer in enumerate(layers):
                if layer and (not j or not layers[j-1]):
                    starts += 1
                if j and layer == layers[j-1]:
                    continuous[seq[j-1],seq[j]] += 1
                elif j and seq[j] == seq[j-1]:
                    repeats += 1
                if j >= 2:
                    changes = int(layer != layers[j-1]) + int(layers[j-1] != layers[j-2])
                    if changes:
                        broken3[tuple(seq[j-2:j+1])] += 4 if changes == 2 else 1
                    if j >= 3 and (changes or layers[j-2] != layers[j-3]):
                        broken4[tuple(seq[j-3:j+1])] += 1
        for c, i in zip(word, seq):
            freq[i] += 1
            upper[i] += c.isupper()
            alt += m[c.lower()][1]
        for a, b in zip(seq, seq[1:]):
            pairs[a, b] += 1
        if directional:
            triples.update(zip(seq, seq[1:], seq[2:]))
            quads.update(zip(seq, seq[1:], seq[2:], seq[3:]))
            for a, d in zip(seq, seq[3:]):
                far[a,d] += 1
        # Only the first ABA in ABAB (or a longer alternating run) starts a roll.
        for i, (a, b, c) in enumerate(zip(seq, seq[1:], seq[2:])):
            if layered and not (layers[i] == layers[i+1] == layers[i+2]):
                continue
            if a == c and a != b and (not i or seq[i-1] != b or
                                      (layered and layers[i-1] != layers[i])):
                returns[a, b] += 1
        for a, b in zip(seq, seq[2:]):
            skip[a, b] += 1
    total = freq.sum()
    freq /= total
    upper /= total
    shifts = upper.sum()
    row, x, finger, effort = np.array([geometry(i) for i in positions]).T
    left = finger <= 4
    same_hand = left[:, None] == left
    same = (finger[:, None] == finger) & ~np.eye(n, dtype=bool)
    dy = abs(row[:, None] - row)
    distance = np.hypot(x[:, None] - x, dy)
    jump = same_hand & (dy >= 2)
    transition = same * (5 + 2 * distance) + .45 * same_hand + 2 * jump
    # Rank increases towards the index finger on either hand.
    rank = np.minimum(finger, 11 - finger)
    outward = same_hand & (rank[:, None] > rank)
    inward = outward.T
    if directional:
        transition += .60 * outward + 4 * same
    loads = (finger == np.array(FINGERS)[:, None]).astype(float)
    codes = loads.argmax(axis=0)
    tri_cost, quad_cost = windows(triples), windows(quads)
    broken_tri = layer_windows(broken3,3)
    broken_quad = layer_windows(broken4,4)
    eligible = continuous if layered else pairs
    # Only uninterrupted rolls between different fingers on the same hand.
    ascent = np.maximum(0, row[:,None]-row) * (inward | outward)
    limits = np.array([.10,.14,.18,.22,.22,.18,.14,.10])

    # Shares of letter keys + opposite-hand Shifts, from left to right.
    hand = [.07, .105, .155, .17] if directional else [.075, .095, .165, .165]
    targets = np.array(hand + hand[::-1])

    def deficit(a, b, target):
        return max(0, target * (a + b) - a)**2 / max(1, a + b)

    def score(order, report=False):
        # order maps original letter bundles to destination positions.
        mass = np.empty(n)
        mass[order] = freq
        ix = order[:, None], order
        balance = mass @ left
        fingers = loads @ mass
        penalty = 20 * (balance - .5)**2
        if layered:
            rs = upper @ left[order]
            penalties = profiles(fingers.tolist()+[shifts-rs,rs],1+shifts)
        elif legacy:
            penalty += 35 * np.sum(np.maximum(fingers - limits, 0)**2)
        else:
            # Reserve a two-point gap between little and ring fingers for letters.
            gap_l = max(0, .02 + fingers[0] - fingers[1])
            gap_r = max(0, .02 + fingers[7] - fingers[6])
            right_shift = upper @ left[order]
            fingers[0] += shifts - right_shift
            fingers[7] += right_shift
            penalty += 70 * np.sum((fingers / (1 + shifts) - targets)**2)
            penalty += 100 * (gap_l**2 + gap_r**2)
            penalty += 250 * (max(0, .01 + fingers[0] - fingers[1])**2
                              + max(0, .01 + fingers[7] - fingers[6])**2)
            if directional:
                # Discourage reversing the gradient, even on a slightly uneven hand.
                for i, j in ((1, 2), (2, 3), (6, 5), (5, 4)):
                    penalty += 300 * max(0, .015 + fingers[i] - fingers[j])**2
        value = mass @ effort + penalty + 2 * alt / total
        value += ((pairs * transition[ix]).sum() + 1.5 * (skip * same[ix]).sum()) / total
        if directional:
            # ABA has one roll each way. Charge for starting outward (SA+S).
            out, inside = outward[ix], inward[ix]
            back_out = (returns * out).sum()
            back_in = (returns * inside).sum()
            assigned = codes[order]
            value += (1.2 * back_out + tri_cost(assigned) + quad_cost(assigned)
                      + .45 * (far * same[ix]).sum()) / total
            # Relative targets weighted by the incidence of rolls in the text.
            value += (30 * deficit((eligible * inside).sum(), (eligible * out).sum(), .55)
                      + 240 * deficit(back_in, back_out, .62)) / total
        if layered:
            value += (uphill * (eligible * ascent[ix]).sum() + 2*starts + 4*repeats + broken_tri(assigned) + broken_quad(assigned))/total
            ratios = [(value+p)/scale for p,scale in zip(penalties,SCALES)]
            value = .7*sum(ratios)/3 + .3*max(ratios)
        if report:
            return (int(total), value, 100 * mass @ (row == 1), 100 * balance,
                    100 * (pairs * same[ix]).sum() / max(1, pairs.sum()),
                    100 * (pairs * jump[ix]).sum() / max(1, pairs.sum()), 100 * alt / total)
        return value

    return positions, score


def search(words):
    seed = selected_layout()
    paired = {i for i, alt in mapping(seed).values() if alt}
    pos, score = model(words, seed)
    assert pos == MOVABLE
    rng = random.Random(184)
    best = np.arange(len(pos))
    minimum = score(best)
    for restart in range(60):
        order = np.arange(len(pos))
        current = score(order)
        for step in range(12000):
            a, b = rng.sample(range(len(pos)), 2)
            if ((pos[a] in paired and pos[order[b]] not in LEFT) or
                    (pos[b] in paired and pos[order[a]] not in LEFT)):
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


def export_klc(layout, output_path=OUT):
    # Keep physical scan codes and virtual keys (including Ctrl shortcuts).
    scans = {start + j: f'{scan+j:02x}' for start, scan in
             zip(ROWS, (0x10, 0x1e, 0x2c)) for j in range(10)}
    source = SRC.with_suffix('.klc').read_text(encoding='utf-16')
    version = output_path.parent.name
    source = source.replace('2a11', version).replace('VERSION\t2.11', 'VERSION\t' + version.replace('a', '.'))
    header, body = source.split('\nLAYOUT', 1)
    body, footer = body.split('\nKEYNAME\n', 1)
    lines = body.splitlines(keepends=True)
    offsets = {line.split('\t')[0]: i for i, line in enumerate(lines)}
    physical = keys(layout)
    for i in MOVABLE:
        idx = offsets[scans[i]]
        prefix = lines[idx].split('\t', 2)[:2]
        base, shift, alt, upper = [physical[i][layer] for layer in LAYERS]
        caps = 5 if alt > 0 else 1
        values = [f'{v:04x}' if v > 0 else '-1' for v in (base, shift, -1, alt, upper)]
        lines[idx] = '\t'.join(prefix + ['', str(caps)] + values) + '\n'
        fields = lines[offsets[scans[i]]].split()
        assert [int(fields[j], 16) for j in (3,4,6,7)] == [keys(layout)[i][l] for l in LAYERS]
    output = header + '\nLAYOUT' + ''.join(lines) + '\nKEYNAME\n' + footer
    output_path.with_suffix('.klc').write_bytes(b'\xff\xfe' + output.replace('\n','\r\n').encode('utf-16le'))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('version', choices=['2a13', '2a14', '2a15', '2a16'], nargs='?', default='2a13')
    version = parser.parse_args().version
    output_path = ROOT / 'layouts' / version / f'ergoLAY{version}'
    train = corpus('test.text.txt') + corpus('test.text.modern.txt')
    output_path.parent.mkdir(exist_ok=True)
    result = selected_layout(extras=True, version=version)
    output_path.with_suffix('.uk.ansi.txt').write_text(json.dumps(result, indent=4)+'\n', encoding='utf8')
    export_klc(result, output_path)
    import subprocess
    import sys
    subprocess.run([sys.executable, ROOT/'tools/generate-preview.py', version], check=True)
    print(''.join(chr(max(32, keys(result)[i]['primary'])) for i in IDS))
    for words in [train, corpus('ud-ukrainian-iu/corpus.txt')]:
        for path in [ROOT/'layouts/ytsuken/ytsuken.uk.ansi.txt', SRC.with_suffix('.uk.ansi.txt'),
                     output_path.with_suffix('.uk.ansi.txt')]:
            pos, score = model(words, read(path))
            print(path.name, '%d %.4f %.2f %.2f %.2f %.2f %.2f' % score(np.arange(len(pos)), True))
