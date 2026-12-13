#!/usr/bin/env python3
"""Phase 7: check the live site against a built tree.

usage: compare_live.py SITE_DIR [URL]    (URL default https://angelxuanchang.github.io)

Fetches every file in SITE_DIR from the live site: each must return 200,
and every file except the generated pages/JSON must be byte-identical.
Then checks every URL in hotlinks.txt returns 200.
"""
import hashlib
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compare_inventory import TEMPLATE_PAGES, REGENERATED

site = Path(sys.argv[1])
url = (sys.argv[2] if len(sys.argv) > 2 else "https://angelxuanchang.github.io").rstrip("/")
here = Path(__file__).parent


def fetch(u):
    req = urllib.request.Request(u, headers={"User-Agent": "site-migration-check", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:
        return str(e), b""


def check(rel):
    status, body = fetch(f"{url}/{urllib.request.quote(rel)}")
    if status != 200:
        return rel, f"HTTP {status}"
    if rel in TEMPLATE_PAGES | REGENERATED:
        return rel, None
    if hashlib.sha256(body).digest() != hashlib.sha256((site / rel).read_bytes()).digest():
        return rel, "content differs"
    return rel, None


files = sorted(str(p.relative_to(site)) for p in site.rglob("*") if p.is_file() and p.name != ".DS_Store")
with ThreadPoolExecutor(8) as ex:
    results = list(ex.map(check, files))
bad = [(r, e) for r, e in results if e]
print(f"live files checked: {len(files)}   problems: {len(bad)}")
for r, e in bad:
    print(f"  [FAIL] {r}: {e}")

hot = [l.strip() for l in (here / "hotlinks.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
hot_bad = 0
for u in hot:
    status, _ = fetch(u)
    hot_bad += status != 200
    print(f"  [{'OK  ' if status == 200 else 'FAIL'}] {status} {u}")
sys.exit(1 if bad or hot_bad else 0)
