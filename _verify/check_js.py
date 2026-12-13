#!/usr/bin/env python3
"""Gate 5: behavior parity between two sites, in headless Chromium.

usage: check_js.py BASE NEW      (each a directory or URL)

  pubsall.html  click "all", each main-tag badge and each topic link, and
                record the visible paper ids, visible year headings and
                active badges; every state must match the baseline.
  index.html    every Research Themes link #X has a matching <a name=X>.
  navbar        at 375px the toggle opens the menu (Bootstrap JS works).
  console       no JS errors or failed requests on the new site that the
                baseline doesn't also have.
"""
import sys

from playwright.sync_api import sync_playwright

from serve import serve

PAGES = ["index.html", "pubsall.html", "group.html", "teaching.html", "news.html", "contact.html"]

STATE_JS = """() => ({
  papers: [...document.querySelectorAll('.paper')].filter(e => e.offsetParent !== null).map(e => e.id),
  years:  [...document.querySelectorAll('.year')].filter(e => e.offsetParent !== null).map(e => e.querySelector('h3').textContent.trim()),
  active: [...document.querySelectorAll('.pub_badge.active')].map(e => e.id),
})"""


def pubsall_states(page, url):
    page.goto(url + "/pubsall.html", wait_until="networkidle")
    states = {"(initial)": page.evaluate(STATE_JS)}
    for b in page.query_selector_all(".pub_badge"):
        label = "badge:" + b.inner_text().strip()
        b.click()
        states[label] = page.evaluate(STATE_JS)
    for a in page.query_selector_all("li.oneline-li a[onclick]"):
        label = "topic:" + a.inner_text().strip()
        a.click()
        states[label] = page.evaluate(STATE_JS)
    return states


def index_anchors(page, url):
    page.goto(url + "/index.html", wait_until="networkidle")
    return page.evaluate("""() => [...document.querySelectorAll('a[href^="#"]')]
        .map(a => decodeURIComponent(a.getAttribute('href').slice(1))).filter(Boolean)
        .map(n => [n, document.getElementsByName(n).length > 0])""")


def navbar_toggles(browser, url):
    ctx = browser.new_context(viewport={"width": 375, "height": 800})
    page = ctx.new_page()
    page.goto(url + "/index.html", wait_until="networkidle")
    menu = page.locator("#bs-example-navbar-collapse-1")
    before = menu.is_visible()
    page.click(".navbar-toggle")
    page.wait_for_timeout(600)
    after = menu.is_visible()
    links = page.eval_on_selector_all("#bs-example-navbar-collapse-1 a", "els => els.map(e => e.getAttribute('href'))")
    ctx.close()
    return {"hidden_before": not before, "shown_after": after, "links": links}


def console_problems(browser, url):
    problems = []
    ctx = browser.new_context()
    page = ctx.new_page()
    page.on("console", lambda m: m.type == "error" and problems.append(f"{page.url.split('/')[-1]}: console: {m.text}"))
    page.on("pageerror", lambda e: problems.append(f"{page.url.split('/')[-1]}: pageerror: {e}"))
    page.on("requestfailed", lambda r: problems.append(f"{page.url.split('/')[-1]}: requestfailed: {r.url}"))
    for p in PAGES:
        page.goto(url + "/" + p, wait_until="networkidle")
    ctx.close()
    return set(problems)


def main():
    base, new = serve(sys.argv[1]), serve(sys.argv[2])
    ok = True
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})

        bs, ns = pubsall_states(page, base), pubsall_states(page, new)
        print(f"pubsall: {len(bs)} filter states in baseline, {len(ns)} in new")
        for label in bs.keys() | ns.keys():
            b, n = bs.get(label), ns.get(label)
            mark = "OK  " if b == n else "FAIL"
            ok &= b == n
            nb = len(b["papers"]) if b else "-"
            print(f"  [{mark}] {label:45s} visible papers base={nb} new={len(n['papers']) if n else '-'}"
                  f"  years={len(n['years']) if n else '-'}  active={n['active'] if n else '-'}")

        ba, na = index_anchors(page, base), index_anchors(page, new)
        broken = [n for n, found in na if not found]
        good = ba == na and not broken
        ok &= good
        print(f"index anchors: [{'OK  ' if good else 'FAIL'}] {len(na)} links, broken={broken}")

        bn, nn = navbar_toggles(browser, base), navbar_toggles(browser, new)
        good = nn == bn and nn["hidden_before"] and nn["shown_after"]
        ok &= good
        print(f"navbar (375px): [{'OK  ' if good else 'FAIL'}] new={nn}")

        bp, np_ = console_problems(browser, base), console_problems(browser, new)
        newp = sorted(np_ - bp)
        ok &= not newp
        print(f"console/network: [{'OK  ' if not newp else 'FAIL'}] baseline has {len(bp)} problems, new-only: {newp}")
        for p in sorted(bp):
            print(f"    (also in baseline) {p}")
        browser.close()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
