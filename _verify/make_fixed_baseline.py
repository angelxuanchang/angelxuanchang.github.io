#!/usr/bin/env python3
"""Copy the baseline build and apply the approved §5.1 change (author line of
papers whose last author has a */† mark ends with <br>), so screenshots.py can
compare pixel-for-pixel with no exceptions.

usage: make_fixed_baseline.py BASELINE_DIR OUT_DIR
"""
import shutil
import sys
from pathlib import Path

from bs4 import BeautifulSoup

from compare_html import fix_baseline_marked_author

src, out = Path(sys.argv[1]), Path(sys.argv[2])
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(src, out)
for page in ("index.html", "pubsall.html"):
    soup = BeautifulSoup((out / page).read_text(encoding="utf-8"), "html5lib")
    fixed = fix_baseline_marked_author(soup)
    (out / page).write_text(str(soup), encoding="utf-8")
    print(f"{page}: applied §5.1 to {len(fixed)} papers")
