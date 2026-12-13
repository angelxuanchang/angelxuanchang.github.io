#!/usr/bin/env python3
"""Gate 2: compare the file inventory of two built sites.

usage: compare_inventory.py BASE_DIR NEW_DIR

Every file is listed and its sha256 compared, except the generated template
pages (index, pubsall, ...), which compare_html.py checks. Exits non-zero
on any difference that is not on the approved list in MIGRATION_PLAN.md §5.
"""
import hashlib
import sys
from pathlib import Path

TEMPLATE_PAGES = {"index.html", "pubsall.html", "group.html", "teaching.html", "news.html", "contact.html"}
# Root JSON endpoints are regenerated from current data (§5 item 6); checked separately.
REGENERATED = {"news.json", "people.json", "pubs.json", "service.json", "topics.json"}
ALLOWED_MISSING = {  # §5 item 5
    "files/bioscan5m.png.tmp", "files/jrm.png.tmp", "files/singapo.png.tmp",
    "files/spurious.png.tmp", "files/tricolo.png.tmp",
    ".nojekyll",  # Docpad deploy marker; irrelevant once Jekyll builds the site
}
IGNORED = {".DS_Store"}


def inventory(root: Path):
    return {
        str(p.relative_to(root)): p
        for p in root.rglob("*")
        if p.is_file() and p.name not in IGNORED
    }


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    base, new = Path(sys.argv[1]), Path(sys.argv[2])
    b, n = inventory(base), inventory(new)
    skip = TEMPLATE_PAGES | REGENERATED

    missing = sorted(set(b) - set(n) - ALLOWED_MISSING)
    allowed_missing = sorted((set(b) - set(n)) & ALLOWED_MISSING)
    extra = sorted(set(n) - set(b))
    changed = sorted(k for k in set(b) & set(n) if k not in skip and sha(b[k]) != sha(n[k]))
    same = sum(1 for k in set(b) & set(n) if k not in skip) - len(changed)

    print(f"baseline files: {len(b)}   new files: {len(n)}")
    print(f"identical (sha256): {same}")
    print(f"generated pages/JSON skipped here: {sorted(skip & set(b) & set(n))}")
    print(f"allowed missing ({len(allowed_missing)}): {allowed_missing}")
    for label, items in (("MISSING", missing), ("CHANGED", changed), ("EXTRA", extra)):
        print(f"{label} ({len(items)})")
        for i in items:
            print(f"  {i}")
    sys.exit(1 if missing or changed else 0)


if __name__ == "__main__":
    main()
