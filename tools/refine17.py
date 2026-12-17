"""Run a training-only search around the 2a17 starting point."""
import argparse
import json
from pathlib import Path
from itertools import combinations
import numpy as np
import model17 as m
import optimize as o

# Best starting point carried over from the broader search with a fixed home row.
START = 'бь к у ю м п д з еє н оф ий ії в р а т с х шщ ц гґ л я ч ж'.split()
HOME = {i for i, key in enumerate(o.MOVABLE) if o.geometry(key)[0] == 1}
OUTER = sorted(set(range(26)) - HOME)


def transitions(words):
    ids = {c: i for i, group in enumerate(START) for c in group}
    pairs = np.zeros((26, 26))
    for word in words:
        seq = [ids[c] for c in word.lower()]
        for a, b in zip(seq, seq[1:]):
            if a != b:
                pairs[a, b] += 1
    return pairs / sum(len(w) - 1 for w in words)


def finalists():
    words = m.train()
    training = transitions(words)
    fingers = np.array([o.geometry(i)[2] for i in o.MOVABLE])
    moves = [(0, 0), *combinations(OUTER, 2)]
    seen = set()
    for a, b in moves:
        for c, d in moves:
            q = np.arange(26)
            q[a], q[b] = q[b], q[a]
            q[c], q[d] = q[d], q[c]
            g = tuple(START[i] for i in q)
            if g in seen or any(len(s) > 1 and p not in o.LEFT for s, p in zip(g, o.MOVABLE)):
                continue
            seen.add(g)
            f = fingers[np.argsort(q)]
            same = f[:, None] == f
            if (training * same).sum() > .025:
                continue
            stats = m.evaluate('2a17', m.layout(g), words)
            if stats['p3'] >= 780 and stats['h3'] >= 275 and stats['p4'] >= 50:
                yield stats['score'], g


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Optional export prefix, e.g. /tmp/2a17/ergoLAY2a17')
    output = parser.parse_args().output
    score, groups = min(finalists())
    print(score, *groups)
    if output is None:
        raise SystemExit(0)
    output.parent.mkdir(parents=True, exist_ok=True)
    layout = m.layout(groups)
    output.with_suffix('.uk.ansi.txt').write_text(json.dumps(layout, indent=4) + '\n')
    o.export_klc(layout, output)
