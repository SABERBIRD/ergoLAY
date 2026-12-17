"""Sufficient statistics for non-letter presses without storing the original text."""
import re
from collections import Counter

MARKS = ".,?!'\""
ALIASES = {**dict.fromkeys("’ʼ‘", "'"), **dict.fromkeys('«»“”„', '"'),
           **dict.fromkeys('\u00a0\u202f', ' ')}


def counts(text, alphabet):
    text = text.lower().translate(str.maketrans(ALIASES))
    hits = Counter(c for c in text if c in MARKS or c == ' ')
    edges = Counter()
    for i, c in enumerate(text):
        if c not in MARKS:
            continue
        if i and text[i-1] in alphabet + MARKS:
            edges[text[i-1]+c] += 1
        if i+1 < len(text) and text[i+1] in alphabet:
            edges[c+text[i+1]] += 1
    return hits, edges


def positions(layout):
    # Prefer a plain key, then Shift, then AltGr. Prefer letter rows to digits.
    choices = {}
    for key in layout['keys']:
        for layer, field in enumerate(('primary', 'shift', 'altGr', 'shiftAltGr')):
            code = key.get(field, -1)
            if code < 0:
                continue
            c = ALIASES.get(chr(code), chr(code))
            if c in MARKS:
                i = key['id']
                choices.setdefault(c, []).append((layer, i < 15, i))
    return {c: (i, layer & 1, layer >> 1)
            for c, options in choices.items() for layer, _, i in [min(options)]}


class Sample(list):
    def __init__(self, text, alphabet):
        super().__init__(re.findall(f'[{alphabet}{alphabet.upper()}]+', text))
        self.marks = counts(text, alphabet)
