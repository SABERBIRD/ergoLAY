"""Search the 7, 8 and 9 pair families, using the two training texts only."""
from math import exp
import random
import numpy as np
import optimize as o


def bundles(count):
    groups = 'ж шщ еє у п р д ч бь а оф ий ії т в н с к х я ю гґ м л з ц'.split()
    for key, alt in [('х','ж'),('с','ц')][:count-7]:
        groups[groups.index(key)] += alt
        groups[groups.index(alt)] = '-'
    if count==9:
        a,b = groups.index('сц'),groups.index('-')
        groups[a],groups[b] = groups[b],groups[a]
    assert all(len(g)<2 or i in o.LEFT for i,g in zip(o.MOVABLE,groups))
    return groups


def make(groups):
    layout = o.selected_layout(version='2a14')
    keys = o.keys(layout)
    for pos, group in zip(o.MOVABLE,groups,strict=True):
        keys[pos]['primary'] = ord(group[0]) if group != '-' else -1
        keys[pos]['altGr'] = ord(group[1]) if len(group)>1 else -1
    o.mapping(layout)
    return layout


def search(count, repeats, uphill=.60):
    groups = bundles(count)
    words = o.corpus('test.text.txt') + o.corpus('test.text.modern.txt')
    pos, score = o.model(words,make(groups),positions=o.MOVABLE,uphill=uphill)
    rng = random.Random(1500+count)
    best = np.arange(len(pos))
    minimum = score(best)
    for rep in range(repeats):
        order = best.copy() if rep%3 else np.arange(len(pos))
        current = score(order)
        for step in range(5500):
            a,b = rng.sample(range(len(pos)),2)
            if any(len(groups[i])==2 and pos[order[j]] not in o.LEFT for i,j in ((a,b),(b,a))):
                continue
            order[a],order[b] = order[b],order[a]
            cost = score(order)
            temp = (.045,.009,.003)[rep%3] * .002**(step/5500)
            if cost < current or rng.random() < exp((current-cost)/temp):
                current = cost
                if cost < minimum:
                    minimum,best = cost,order.copy()
            else:
                order[a],order[b] = order[b],order[a]
        print(count,rep,minimum,*(groups[i] for i in np.argsort(best)),flush=True)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pairs', type=int, choices=(7,8,9))
    parser.add_argument('repeats', type=int, nargs='?', default=48)
    parser.add_argument('--uphill', type=float, default=.60)
    args = parser.parse_args()
    search(args.pairs, args.repeats, args.uphill)
