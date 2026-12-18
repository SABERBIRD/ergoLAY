"""Compare ANSI layouts on one UTF-8 text using the ergoLAY scoring model."""
import argparse
import csv
import json
from pathlib import Path
import string
import sys
import unicodedata

import optimize as o
from compare17 import english_layouts
from model17 import evaluate
from punctuation import Sample, positions

BUILTINS = english_layouts()
# US ANSI physical positions, independent of the characters printed on the key.
ROWS = [(0, 13), (15, 12), (29, 11), (42, 10)]
VALID = {start+i for start, width in ROWS for i in range(width)}


def expand(data):
    if 'keys' in data:
        return data
    keys = {}
    for field in o.LAYERS:
        if field not in data:
            continue
        rows = data[field]
        if not isinstance(rows, list) or len(rows) != len(ROWS):
            raise ValueError(f'{field} needs four ANSI rows')
        for row, (start, width) in zip(rows, ROWS):
            if not isinstance(row, str) or len(row) > width:
                raise ValueError(f'Bad {field} row (maximum {width} characters)')
            for i, c in enumerate(row, start):
                if c != ' ':
                    keys.setdefault(i, {'id': i, 'primary': -1})[field] = ord(c)
    return dict(data, keys=list(keys.values()))


def load(source, alphabet, required):
    if source in BUILTINS:
        data = dict(BUILTINS[source])
    else:
        path = Path(source)
        if source == 'ytsuken':
            path = o.ROOT/'layouts/ytsuken/ytsuken.uk.ansi.txt'
        elif source.isalnum() and not path.is_file():
            path = o.ROOT/'layouts'/source/f'ergoLAY{source}.uk.ansi.txt'
        data = expand(json.loads(path.read_text(encoding='utf-8-sig')))
    data['alphabet'] = alphabet
    seen = set()
    letters = set()
    for key in data['keys']:
        i = key['id']
        if i in seen:
            raise ValueError(f'{source}: duplicate key ID {i}')
        seen.add(i)
        for field in ('primary', 'altGr'):
            code = key.get(field, -1)
            if code <= 0 or chr(code) not in alphabet:
                continue
            if field == 'altGr' and code == key.get('primary'):
                continue
            if i not in VALID or chr(code) in letters:
                raise ValueError(f'{source}: invalid position or duplicate letter {chr(code)}')
            letters.add(chr(code))
    missing = set(alphabet) - letters
    if missing:
        raise ValueError(f'{source}: missing letters {"".join(sorted(missing))}')
    marks = positions(data)
    for c in required:
        if c not in marks or marks[c][0] not in VALID:
            raise ValueError(f'{source}: missing ANSI position for {c!r}')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('text', type=Path, help='plain UTF-8 text')
    parser.add_argument('layouts', nargs='+', help='version, JSON file or QWERTY, Dvorak, Colemak')
    language = parser.add_mutually_exclusive_group()
    language.add_argument('--lang', choices=['uk', 'en'], default='uk')
    language.add_argument('--alphabet', help='unique lowercase letters')
    parser.add_argument('--csv', action='store_true', help='write the full metrics to stdout')
    args = parser.parse_args()
    alphabet = args.alphabet if args.alphabet is not None else (
        o.UA if args.lang == 'uk' else string.ascii_lowercase)
    alphabet = unicodedata.normalize('NFC', alphabet)
    if (not alphabet.isalpha() or alphabet.lower() != alphabet or
            len(set(alphabet)) != len(alphabet) or
            any(len(c.upper()) != 1 or c.upper().lower() != c for c in alphabet)):
        parser.error('Use distinct lowercase letters with single-character case mappings')
    try:
        text = unicodedata.normalize('NFC', args.text.read_text(encoding='utf-8-sig'))
        words = Sample(text, alphabet)
        if not words:
            parser.error('No letters from the chosen alphabet')
        required = set(words.marks[0]) - {' '}
        layouts = [load(src, alphabet, required) for src in args.layouts]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    if not args.csv:
        print('Layout\tScore\tGain %\tHome %\tSame finger %\tAltGr starts\tRolls 3\tRolls 4')
    for i, (src, data) in enumerate(zip(args.layouts, layouts)):
        row = evaluate(src, data, words)
        if i == 0:
            base = row['score']
        row['gain_pct'] = 100*(1-row['score']/base) if base else None
        if args.csv:
            if i == 0:
                writer = csv.DictWriter(sys.stdout, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
        else:
            print(*(round(row[k], 4) if isinstance(row[k], float) else row[k]
                    for k in ('name','score','gain_pct','home','sf','starts','p3','p4')), sep='\t')


if __name__ == '__main__':
    main()
