#!/usr/bin/env python3
"""Gate 4: structural comparison of generated pages.

usage: compare_html.py BASE NEW [page.html ...]

BASE and NEW are each a directory or an http(s) URL prefix. Both versions
of each page are parsed with html5lib (so entity spelling and whitespace
don't matter), and these are compared:
  head   - <title>, stylesheet/script/meta tags in order
  elems  - every <body> element in document order: tag + all attributes
  text   - visible text, one line per text node, whitespace collapsed
  papers - one record per .paper (id, data-*, title, text, links)
Differences approved in MIGRATION_PLAN.md §5 are normalized away first:
  1. last author with a */† mark now ends with <br> (baseline: ", ")
  2. DocPad generator meta tag dropped
  3. footer timestamp
Exits non-zero if anything else differs.
"""
import difflib
import json
import re
import sys
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Comment

PAGES = ["index.html", "pubsall.html", "group.html", "teaching.html", "news.html", "contact.html"]
ROOT = Path(__file__).resolve().parent.parent
PUBS = json.loads((ROOT / "_data" / "pubs.json").read_text())
# §5 item 1: papers whose last author carries a * or † mark
MARKED_LAST = {p["title"]: p for p in PUBS if p["authors"][-1][-1] in "*†"}


def load(src, page):
    if src.startswith("http"):
        with urllib.request.urlopen(src.rstrip("/") + "/" + page) as r:
            return r.read().decode("utf-8")
    return (Path(src) / page).read_text(encoding="utf-8")


def ws(s):
    return " ".join(s.split())


def fix_baseline_marked_author(soup):
    """Apply the approved §5.1 fix to the baseline DOM: drop the ', ' after a
    marked last author and insert the <br> the new template emits."""
    fixed = []
    for paper in soup.select(".paper"):
        title = ws(paper.select_one("h4").get_text())
        if title not in MARKED_LAST:
            continue
        ptext = ws(BeautifulSoup(MARKED_LAST[title]["text"], "html5lib").get_text())[:15]
        strings = [s for s in paper.select_one(".col-sm-9").descendants
                   if isinstance(s, NavigableString) and not isinstance(s, Comment)]
        stop = next(i for i, s in enumerate(strings) if ptext in ws(s))
        if strings[stop].strip().startswith(","):
            # ", " shares a text node with the venue text: "</a>, \n NeurIPS ..."
            target = strings[stop]
            node = NavigableString(target.replace(",", "", 1))
            target.replace_with(node)
            node.insert_before(soup.new_tag("br"))
        else:
            # ", " ends an earlier text node, e.g. inside <b>Angel X. Chang†, </b>
            target = next(s for s in reversed(strings[:stop]) if s.strip().endswith(","))
            node = NavigableString(target.rstrip()[:-1])
            target.replace_with(node)
            node.insert_after(soup.new_tag("br"))
        fixed.append(title)
    return fixed


def extract(html, is_base):
    soup = BeautifulSoup(html, "html5lib")
    notes = []
    if is_base:
        notes = fix_baseline_marked_author(soup)
    for c in soup.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()

    head = [ws(soup.title.get_text()) if soup.title else ""]
    for el in soup.head.find_all(["link", "script", "meta"]):
        if el.name == "meta" and el.get("name") == "generator":  # §5.2
            continue
        head.append(f"{el.name} {sorted((k, str(v)) for k, v in el.attrs.items())}")

    elems = []
    for el in soup.body.find_all(True):
        attrs = {k: (" ".join(v) if isinstance(v, list) else v) for k, v in el.attrs.items()}
        elems.append(f"{el.name} {json.dumps(attrs, sort_keys=True, ensure_ascii=False)}")

    text = [ws(s) for s in soup.body.stripped_strings]
    text = [re.sub(r"^Last updated at .*$", "Last updated at <TS>", t) for t in text]  # §5.3

    papers = []
    for p in soup.select(".paper"):
        papers.append(json.dumps({
            "id": p.get("id"), "maintags": p.get("data-maintags"), "tags": p.get("data-tags"),
            "title": ws(p.select_one("h4").get_text()),
            "text": ws(p.get_text(" ")),
            "bold": [ws(b.get_text()) for b in p.find_all("b")],
            "links": [(ws(a.get_text()), a.get("href")) for a in p.find_all("a")],
            "imgs": [(i.get("src"), i.get("alt")) for i in p.find_all("img")],
        }, ensure_ascii=False))

    counts = {
        "papers": len(papers), "years": len(soup.select(".year")),
        "news_li": len(soup.select("section#content li")) - len(soup.select("nav li")),
        "alumni_div": len(soup.select(".panel-body > div:not(.photos)")),
        "photo_div": len(soup.select(".photo")),
        "h2/h3/h4": [len(soup.find_all(h)) for h in ("h2", "h3", "h4")],
    }
    return {"head": head, "elems": elems, "text": text, "papers": papers}, counts, notes


def main():
    base, new = sys.argv[1], sys.argv[2]
    pages = sys.argv[3:] or PAGES
    failed = False
    for page in pages:
        b, bc, notes = extract(load(base, page), True)
        n, nc, _ = extract(load(new, page), False)
        bad = []
        for section in ("head", "elems", "text", "papers"):
            if b[section] != n[section]:
                bad.append(section)
                diff = list(difflib.unified_diff(b[section], n[section], f"base/{page}:{section}",
                                                 f"new/{page}:{section}", lineterm="", n=2))
                print("\n".join(diff[:80]))
                if len(diff) > 80:
                    print(f"... {len(diff) - 80} more diff lines")
        status = "FAIL " + ",".join(bad) if bad else "OK"
        print(f"[{status}] {page}  counts base={bc}  new={nc}"
              + (f"\n        approved §5.1 fixes applied to baseline: {notes}" if notes else ""))
        if bc != nc:
            print("        COUNTS DIFFER")
            bad.append("counts")
        failed |= bool(bad)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
