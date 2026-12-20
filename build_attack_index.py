"""Builds attack_index.json from a checkout of github.com/tcgdex/cards-database.

Maps every attack and ability name (all languages) to the TCGdex card ids that carry it.
The card files are only read as text; no code from the checkout is executed.

Usage: python3 build_attack_index.py <cards-database checkout> <output.json>
Exits non-zero (and writes nothing) if the result fails the sanity checks.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import unicodedata

MIN_CARDS = 30000          # absolute floor
MIN_SHARE_OF_PREVIOUS = 0.95  # must not shrink by more than 5 %
MAX_BYTES = 10 * 1024 * 1024
ID_RE = re.compile(r'^[A-Za-z0-9._-]+-[A-Za-z0-9._-]+$')
CANARIES = {'leafslice': 'np-29'}  # known attack -> card that must be in the index


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def block(text, key):
    """Content of `key: [ ... ]` with balanced brackets, or ''."""
    m = re.search(r'\b' + key + r'\s*:\s*\[', text)
    if not m:
        return ''
    i, depth = m.end(), 1
    while i < len(text) and depth:
        depth += {'[': 1, ']': -1}.get(text[i], 0)
        i += 1
    return text[m.end():i - 1]


def names(text):
    for m in re.finditer(r'\bname\s*:\s*\{([^}]*)\}', text):
        for lm in re.finditer(r'([\w-]+)\s*:\s*["\']((?:[^"\'\\]|\\.)*)["\']', m.group(1)):
            yield lm.group(2)


def norm(s):
    s = unicodedata.normalize('NFKC', s).lower()
    return re.sub(r'[^\w]', '', s)


def main(root, out):
    root = os.path.realpath(root)
    set_ids = {}
    for base in ('data', 'data-asia'):
        for dirpath, dirnames, files in os.walk(os.path.join(root, base)):
            dirnames[:] = [d for d in dirnames if not os.path.islink(os.path.join(dirpath, d))]
            for f in files:
                p = os.path.join(dirpath, f)
                if not f.endswith('.ts') or os.path.islink(p) or not os.path.isdir(p[:-3]):
                    continue
                m = re.search(r'\bid\s*:\s*["\']([^"\']+)["\']', read(p))
                if m:
                    set_ids[p[:-3]] = m.group(1)

    cards, index = [], {}
    for set_dir, set_id in sorted(set_ids.items()):
        for f in sorted(os.listdir(set_dir)):
            p = os.path.join(set_dir, f)
            if not f.endswith('.ts') or os.path.islink(p) or not os.path.isfile(p):
                continue
            card_id = f'{set_id}-{f[:-3]}'
            if not ID_RE.match(card_id):
                continue  # e.g. Unown "!" / "?" cards; dropped instead of failing the build
            text = read(p)
            keys = {norm(v) for key in ('attacks', 'abilities') for v in names(block(text, key))}
            keys = {k for k in keys if len(k) >= 3}
            if not keys:
                continue
            idx = len(cards)
            cards.append(card_id)
            for k in sorted(keys):
                index.setdefault(k, []).append(idx)

    # Sanity checks before anything is written.
    errors = []
    if len(cards) < MIN_CARDS:
        errors.append(f'only {len(cards)} cards (< {MIN_CARDS})')
    if os.path.exists(out):
        try:
            prev = len(json.loads(read(out))['cards'])
            if len(cards) < prev * MIN_SHARE_OF_PREVIOUS:
                errors.append(f'{len(cards)} cards, previous index had {prev}')
        except (ValueError, KeyError, TypeError):
            pass  # unreadable previous file: absolute floor still applies
    for key, card in CANARIES.items():
        if card not in [cards[i] for i in index.get(key, [])]:
            errors.append(f'canary {key} -> {card} missing')

    try:
        commit = subprocess.run(['git', '-C', root, 'rev-parse', 'HEAD'], capture_output=True,
                                text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = None
    data = json.dumps({
        'version': 1,
        'generated': datetime.date.today().isoformat(),
        'source': 'https://github.com/tcgdex/cards-database',
        'source_commit': commit,
        'cards': cards,
        'attacks': index,
    }, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    if len(data.encode()) > MAX_BYTES:
        errors.append(f'{len(data.encode())} bytes (> {MAX_BYTES})')
    if errors:
        sys.exit('Index NOT written: ' + '; '.join(errors))

    tmp = out + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(data)
    os.replace(tmp, out)
    print(f'{len(cards)} cards, {len(index)} names, {len(data.encode()) // 1024} KB')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
