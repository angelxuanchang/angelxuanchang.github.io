#!/usr/bin/env python3
"""Gate 5: visual diff of two sites.

usage: screenshots.py BASE NEW [OUT_DIR]     (BASE/NEW: directory or URL)

Takes full-page screenshots of each page at desktop and phone widths on
both sites, with the footer hidden (its timestamp always differs, §5.3),
and animated GIFs hidden, and compares them pixel by pixel. Saves base/new/diff images to OUT_DIR
(default _verify/out/) for anything that differs.
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

from serve import serve

PAGES = ["index.html", "pubsall.html", "group.html", "teaching.html", "news.html", "contact.html",
         "hobbies/art/reflections.html", "hobbies/dance/dance.html", "cmpt839-sp2025/index.html"]
WIDTHS = [1280, 375]
# Footer timestamp always differs (§5.3). Animated GIFs are captured on random
# frames, so they're hidden too; their bytes are checked by compare_inventory.py.
HIDE = "footer, img[src$='.gif'] { visibility: hidden !important; }"


def shoot(page, url, path):
    page.goto(url, wait_until="networkidle")
    page.add_style_tag(content=HIDE)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    page.screenshot(path=str(path), full_page=True)


def main():
    base, new = serve(sys.argv[1]), serve(sys.argv[2])
    out = Path(sys.argv[3] if len(sys.argv) > 3 else Path(__file__).parent / "out")
    out.mkdir(parents=True, exist_ok=True)
    ok = True
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for w in WIDTHS:
            ctx = browser.new_context(viewport={"width": w, "height": 900})
            # The cmpt839 page redirects away; block the redirect target so both sides render the same thing.
            ctx.route("**/cmpt839/**", lambda r: r.abort())
            page = ctx.new_page()
            for p in PAGES:
                stem = p.replace("/", "_").removesuffix(".html") + f"_{w}"
                bpath, npath = out / f"{stem}.base.png", out / f"{stem}.new.png"
                shoot(page, f"{base}/{p}", bpath)
                shoot(page, f"{new}/{p}", npath)
                bi, ni = Image.open(bpath).convert("RGB"), Image.open(npath).convert("RGB")
                if bi.size != ni.size:
                    ok = False
                    print(f"[FAIL] {p} @{w}px  size base={bi.size} new={ni.size}")
                    continue
                diff = ImageChops.difference(bi, ni)
                box = diff.getbbox()
                if box is None:
                    print(f"[OK  ] {p} @{w}px  pixel-identical {bi.size}")
                    bpath.unlink()
                    npath.unlink()
                else:
                    ok = False
                    n = sum(1 for px in diff.getdata() if px != (0, 0, 0))
                    diff.point(lambda v: 255 if v else 0).save(out / f"{stem}.diff.png")
                    print(f"[FAIL] {p} @{w}px  {n} pixels differ in box {box}; see {out}/{stem}.*.png")
            ctx.close()
        browser.close()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
