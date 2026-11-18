"""Fetch item pictures from the Serebii.net Item Dex (owner 2026-11-17: use it for the items that no other reusable source covers; credit Serebii.net).
For each item name: slug = lower-case letters and digits only; try the largest picture first: /itemdex/sprites/sv/<slug>.png, then /itemdex/sprites/pgl/<slug>.png, then /itemdex/sprites/<slug>.png.
One request per second, one picture per item, a manifest of what came from where. Pictures go to the (git-ignored) output folder.
Usage: serebii_fetch.py <targets.json: {"id": "Item Name", ...}> <out dir>"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = 'https://www.serebii.net/itemdex/sprites/'
KINDS = ('sv/', 'pgl/', '')


def slug(name):
    return re.sub(r'[^a-z0-9]', '', name.lower())


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Psyduck Yellow icon import; one request per second)'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        return data if data[:4] == b'\x89PNG' else None
    except urllib.error.HTTPError:
        return None


def main(targets, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for item, name in targets.items():
        s = slug(name)
        got = None
        for kind in KINDS:
            url = '%s%s%s.png' % (BASE, kind, s)
            time.sleep(1)
            data = get(url)
            if data:
                (out / ('%s_%s.png' % (item, s))).write_bytes(data)
                got = dict(url=url, bytes=len(data))
                break
        manifest[item] = dict(name=name, **(got or dict(url=None)))
        print(item, name, got['url'] if got else 'NOT FOUND', flush=True)
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=1))


if __name__ == '__main__':
    main(json.load(open(sys.argv[1])), sys.argv[2])
