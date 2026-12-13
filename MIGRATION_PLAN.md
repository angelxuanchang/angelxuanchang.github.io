# Docpad → GitHub Pages (Jekyll) migration plan

## Status (2026-12-13)

| Phase | State |
|---|---|
| 0 Baseline | Done. Tags `docpad-final-src` and `docpad-final-build` pushed. Live site == `master`, byte for byte, on all 6 pages. |
| 1–4 Scaffold, assets, data, templates | Done on branch `jekyll`. Gates 1–4 pass. |
| 5 Behavior/visual/links | Done. `_verify/run_all.sh local` passes: 281 static files byte-identical; 6/6 pages structurally identical (after §5); 16/16 publication filter states identical; 18/18 screenshots pixel-identical; no new broken links. |
| 6 Cutover | Done 2026-12-13: `source` pushed, Pages switched to `source` / root. |
| 7 Live verification | Done 2026-12-13. `_verify/run_all.sh live` passes: 292/292 files live and byte-identical, 11/11 hotlinks and project sites return 200, 6/6 pages structurally identical, 16/16 filter states, 18/18 screenshots pixel-identical. |
| 8 Stabilize | Pending: first real content update through the new flow; optionally move the source onto `master`. Rollback until then: Pages branch → `master`. |

Found while implementing (now handled in the code):
- GitHub Pages applies the `jekyll-theme-primer` theme by default, which adds `/assets/css/style.css`. Fixed with `theme: null` in `_config.yml`.
- `empty` is a reserved word in Liquid, so `assign empty = ...` silently does nothing. The empty list is called `no_people`.
- §5.1 affects 2 papers. In BIOSCAN-1M the stray ", " shares a text node with the venue text, and the checker handles both shapes. A build with the old separator logic is pixel-identical to the baseline, so the author fix is the only rendering change. `screenshots.py` compares against `baseline_fixed/` (the baseline with §5.1 applied) and hides animated GIFs, which are otherwise captured on random frames.
- Problems already on the live site, carried over unchanged: `pubsall.html` links to `files/fpic2014.pdf` and `files/fpic2014.bib`, which don't exist; two tableau.com images on pubsall fail to load.

Goal: replace the Docpad build (`source` branch → `docpad deploy-ghpages` → `master`) with a site that
GitHub Pages builds with Jekyll on every push. **No URL, file, data entry, or behavior on the live site
should change** except the short list of differences in §5, each one approved before it ships.

---

## 1. What exists today (inventory, as of `d0a2867`)

| Area | Docpad source | Output on `master` | Notes |
|---|---|---|---|
| Pages | `src/documents/{index,pubsall,group,teaching,news,contact}.html.eco` | `/index.html`, `/pubsall.html`, … | Eco templates, CoffeeScript logic |
| Layout | `src/layouts/default.html.eco` | wraps every page | Title is `"{page.title} \| Angel Xuan Chang"`, footer "Last updated at {ISO time}" |
| Partials | `src/partials/{navbar,intro,pubs,pubsByYear,people,alumni}.html.eco` | — | Main logic lives here |
| Data | `src/data/{pubs,people,news,topics,service,teaching}.json` | not served as files | loaded in `docpad.coffee` |
| Helpers | `docpad.coffee`: `groupBy`, `hasField`, `hasAllFields`, `hasSet` (supports `!tag` negation) | — | used to filter papers by topic |
| CSS | `styles/style.css.styl` (Stylus + nib), `twitter-bootstrap.css.less` (Bootstrap 3.3.7 LESS, downloaded at build time) | `/styles/style.css`, `/styles/twitter-bootstrap.css` | compiled and minified |
| JS | `scripts/script.js.coffee` (pub filtering: `util.showPubs`, `showPubsInTopic`, `showAllPubs`) | `/scripts/script.js`, plus Bootstrap's `bootstrap(.min).js`, `npm.js` | jQuery 1.10.2 + Modernizr from CDN |
| Fonts | copied from downloaded Bootstrap | `/fonts/glyphicons-*` (5 files) | |
| Static | `src/files/**` (files/, hobbies/, pubs/, posts/, cmpt839-sp2025/) | served verbatim | 260+ files: images, legacy hobby HTML, a PDF, a redirect page |
| Deploy-only leftovers | **no source** | `/{news,people,pubs,service,topics}.json`, `/files/real3dqa.mp4`, `/files/*.png.tmp` (5) | Left over from old builds in a local `out/`. Root JSONs are stale (116 vs 118 pubs) |

Things outside this repo that depend on it:
- `3dlg-hcvc.github.io`, `ML-SFU` and `aicrv.github.io` hotlink `https://angelxuanchang.github.io/files/*.png` and `files/angel.jpg`. **All `/files/...` paths must keep working.**
- `teaching.json` links to other repos' project sites (`/nlp-class/`, `/cmpt839/...`). These are separate repos and are not affected, as long as this repo never creates a folder with the same name.

Template quirks found that the port has to reproduce, or that need a decision:
1. **Paper `id`s.** `pubsall` sets `pub.id = "pub_" + globalIndex` on the shared data. That change leaks into `index.html`, so the ids there are also global indices, and repeat when a paper appears under several topics. The port must give each paper the id of its position in `pubs.json` on every page.
2. **`data-tags` / `data-maintags`.** JS arrays print as comma-joined strings (`"3d,articulations,latest"`). Liquid joins arrays with no separator, so `| join: ","` is required or the filters break silently. Papers without tags (9 of them) print `data-tags=""`.
3. **Topic links on pubsall** print tagsets as `['vl,3d']`. The client JS splits on `,`, so the exact string format matters.
4. **Author marks.** A trailing `*` or `†` is split off before the name lookup. The "last author → `<br>` instead of `, `" test compares the *stripped* name with the *raw* last entry, so it fails for 2 papers (BIOSCAN-5M and "A Step Towards Worldwide Biodiversity…") whose last author carries a mark. In those two, the line ends with ", " and has no `<br>`. See §5.
5. **Escaping.** `<%= %>` escapes HTML and `<%- %>` does not. `{{ }}` in Liquid does not escape, so every `<%=` becomes `{{ x | escape }}` and every `<%-` becomes a plain `{{ x }}`.
6. **Year grouping** uses `p.year` if present (5 papers), otherwise `p.date[0:4]`. Years sort in descending order.
7. **`hasSet` with no tags.** A paper without `tags` is never in a topic, even when a tagset has only negations. Guard this with `{% if p.tags %}`.
8. **Duplicated title.** The home page `<title>` is "Angel Xuan Chang | Angel Xuan Chang". Keep it unless you decide otherwise.

---

## 2. Decisions (recommendations in bold)

| Decision | Options | Recommendation |
|---|---|---|
| Build mode | (a) classic "Deploy from branch" with the `github-pages` gem (Jekyll 3.10, whitelisted plugins only) · (b) GitHub Actions with any Jekyll version and custom plugins | **(a)**. Nothing here needs a custom plugin, and (a) has no workflow file to maintain. Switch to (b) only if the Liquid in §4.4 gets unmanageable. A 15-line `_plugins/filters.rb` would then replace it. |
| Which branch Pages serves | (a) point Pages at `source` · (b) overwrite `master` with the Jekyll source | **(a) during cutover.** Rollback is then one click in Settings (back to `master`, which stays untouched). You can merge into `master` later (Phase 8). |
| Compiled CSS/JS | (a) rewrite Stylus as SCSS and CoffeeScript as JS · (b) **commit the exact compiled files from `master`** | **(b)** for the migration, so the output is byte-identical. Converting `style.css` to readable SCSS can be a separate step afterwards. |
| Data location | `src/data/*.json` → `_data/*.json` | Move with `git mv`, unchanged byte for byte. Jekyll reads JSON in `_data` natively. |
| Leftover deploy-only files | keep or drop | **Keep `files/real3dqa.mp4`** (it has no other copy, so copy it out of `master`). **Drop the `*.png.tmp` files.** For the root JSONs: **publish *current* data at the same URLs** (four `*.json` pages using `jsonify`). The old ones may be fetched by something. Dropping them is also fine if you know nothing reads them. |
| Docpad files | keep or delete | Delete them in the cutover commit. Git history and the `docpad-final` tag keep them. |

---

## 3. Target layout (on the `source` branch)

```
_config.yml           # title, author, email, description, maintags, exclude list
Gemfile               # gem "github-pages", group: :jekyll_plugins ; gem "webrick"
_data/                # pubs.json people.json news.json topics.json service.json teaching.json (moved verbatim)
_layouts/default.html
_includes/navbar.html intro.html pubs.html pub.html people.html alumni.html
index.html pubsall.html group.html teaching.html news.html contact.html   # front matter + Liquid
styles/style.css styles/twitter-bootstrap.css                              # verbatim from master
scripts/script.js scripts/bootstrap.js scripts/bootstrap.min.js scripts/npm.js
fonts/glyphicons-halflings-regular.{eot,svg,ttf,woff,woff2}
files/ hobbies/ pubs/ posts/ cmpt839-sp2025/                               # git mv from src/files/*
news.json people.json pubs.json topics.json service.json                   # (if kept) `{{ site.data.X | jsonify }}`
_verify/              # verification scripts; Jekyll ignores folders starting with "_"
```

`_config.yml` essentials:
```yaml
title: "Angel Xuan Chang"
author: "Angel Xuan Chang"
email: "angelx@cs.stanford.edu"
description: "Angel Xuan Chang's Homepage"
maintags: [nlp, vision, graphics, hci, robotics]
exclude: [README.md, MIGRATION_PLAN.md, Gemfile, Gemfile.lock, vendor, _verify, "**/.DS_Store"]
```
GitHub Pages turns on `jekyll-optional-front-matter`, `jekyll-readme-index` and `jekyll-relative-links`
by default. Excluding the `.md` files stops them from turning README/plan files into pages. Static `.html`
files without front matter (the hobby pages and the cmpt839 redirect) are copied as-is, with no Liquid
processing and no layout.

---

## 4. Phases, steps and check gates

Each phase ends with a **gate**. Don't start the next phase until the gate passes.

### Phase 0: Freeze the baseline (nothing changes on the live site)
1. `git fetch origin` and confirm that `origin/master` is the build of `source` HEAD (both are `d0a2867` today).
2. Tag both branches: `git tag docpad-final-src source` and `git tag docpad-final-build origin/master`, then push the tags.
3. Extract the baseline: `git archive docpad-final-build | tar -x -C _verify/baseline/` (add it to `.gitignore`).
4. Save the live site too: `wget --mirror --no-parent https://angelxuanchang.github.io/ -P _verify/live/`. This catches anything that differs between `master` and what is actually served.
5. Write down the GitHub Settings → Pages config (source branch, custom domain if any, HTTPS).

**Gate 0:** the baseline tree has 298 files. `_verify/baseline` and `_verify/live` match on every page that both have.
Docpad never has to run again: the baseline is the committed build output.

### Phase 1: Scaffold Jekyll on a working branch
1. `git switch -c jekyll source`
2. Add `Gemfile` (the `github-pages` gem, plus `webrick`; on Ruby 3.4 also add `csv`, `base64`, `bigdecimal` and `logger`, as `3dlg-hcvc.github.io` does) and `_config.yml`. Run `bundle install`.
3. Add a placeholder `index.html` and run `bundle exec jekyll build`.

**Gate 1:** the build succeeds with the `github-pages` gem, the same engine GitHub uses, and `_site/index.html` exists.

### Phase 2: Static assets, moved verbatim
1. `git mv src/files/* .` (files/, hobbies/, pubs/, posts/, cmpt839-sp2025/). Remove the `.DS_Store` files.
2. From the baseline, copy `styles/*.css`, `scripts/*.js`, `fonts/*` and `files/real3dqa.mp4`.
3. Build.

**Gate 2 (inventory + checksum):** `_verify/compare_inventory.py` lists every non-HTML-template path in
the baseline and checks it with sha256 against `_site/`. The result must be **0 missing, 0 changed**. The
only allowed extras are files you added on purpose. The 5 `.tmp` files are the only allowed missing ones.
The 8 legacy hobby HTML files and `cmpt839-sp2025/index.html` must be byte-identical too, which proves
Jekyll left them alone.

### Phase 3: Data
1. `git mv src/data/*.json _data/`
2. Optional: add `pubs.json` etc. at the root (front matter `layout: null`, body `{{ site.data.pubs | jsonify }}`).

**Gate 3:** for each file, `python3 -c 'json.load'` succeeds and the file is byte-identical to `docpad-final-src:src/data/*.json` (`git diff docpad-final-src --stat -M` shows renames only, 100% similarity). If the root JSON endpoints are kept, `_site/pubs.json` parses and has the same records as `_data/pubs.json`.

### Phase 4: Templates (one page at a time, simplest first)
Port in this order, and run the page check (§6.2) after each one:

| # | Page | Includes needed | Specific checks |
|---|---|---|---|
| 4.1 | layout + `contact.html` | `default`, `navbar`, `intro` | head: same CSS/JS URLs in the same order; title; nav links |
| 4.2 | `news.html` | — | 111 `<li>` news items in the same order, HTML descriptions not escaped |
| 4.3 | `teaching.html` | — | class count and order from `teaching.json`; workshops with and without `url`; hard-coded service text identical |
| 4.4 | `index.html` | `pubs`, `pub` | 6 news items + "More…"; "Recent Papers" = papers tagged `latest`; 9 topic sections; **91 `.paper` blocks**, with ids, tags and order matching the baseline |
| 4.5 | `pubsall.html` | `pubs` grouped by year | 5 main-tag badges; 9 topic links with identical `onclick` strings; **118 papers**, year headings in descending order |
| 4.6 | `group.html` | `people`, `alumni` | each section lists the same people in the same order; 27 alumni `<div>`s; thesis links; MSc and undergrad `tag` filtering of alumni entries |

Liquid patterns for the tricky parts:

```liquid
{%- comment -%} pub.html: one paper. Caller passes pub and idx (its position in site.data.pubs). {%- endcomment -%}
<div class="row paper vertical-center" id="pub_{{ include.idx }}"
     data-maintags="{{ include.pub.venue | join: ',' }}" data-tags="{{ include.pub.tags | join: ',' }}">
...
{%- for aname in p.authors -%}
  {%- assign last = aname | slice: -1 -%}
  {%- if last == "*" or last == "†" -%}{%- assign n = aname.size | minus: 1 -%}{%- assign a = aname | slice: 0, n -%}{%- assign m = last -%}
  {%- else -%}{%- assign a = aname -%}{%- assign m = "" -%}{%- endif -%}
  {%- assign person = site.data.people[a] -%}
  ... {% if forloop.last %}<br>{% else %}, {% endif %}   {%- comment -%} see §5 item 1 {%- endcomment -%}
{%- endfor -%}
```
Notes: `github-pages` uses Liquid 4.0.x, which has no `remove_last` (that arrived in Liquid 5), so use `slice` with `size | minus: 1` as above. `slice` counts characters, so the multibyte `†` should be handled, but check it on the two affected papers.

Topic membership (the port of `hasSet`, with `!` negation):
```liquid
{%- assign in_topic = false -%}
{%- if p.tags -%}{%- for set in topic.tagsets -%}
  {%- assign ok = true -%}
  {%- for t in set -%}
    {%- assign first = t | slice: 0 -%}
    {%- if first == "!" -%}{%- assign neg = t | remove_first: "!" -%}{%- if p.tags contains neg -%}{%- assign ok = false -%}{%- endif -%}
    {%- else -%}{%- unless p.tags contains t -%}{%- assign ok = false -%}{%- endunless -%}{%- endif -%}
  {%- endfor -%}
  {%- if ok -%}{%- assign in_topic = true -%}{%- endif -%}
{%- endfor -%}{%- endif -%}
```
To get global ids without an O(n²) lookup, have `pubs.html` loop over **all** of `site.data.pubs`
(`forloop.index0` is the id) and apply the page's filter inline (`mode: latest | topic | year`). This keeps the order and ids identical to the baseline.

Year grouping: build the list of distinct years (`p.year | default: p.date | slice: 0, 4`), then `uniq | sort | reverse`. For each year, loop over all pubs again and keep the matching ones.

**Gate 4:** every page passes the structural diff (§6.2) with **zero unexplained differences**.

### Phase 5: Behavior and visual checks (local, `jekyll serve`)
1. **JS filter parity** (`_verify/check_js.py`, Playwright). Serve the baseline on `:8001` and `_site` on `:8002`. On `pubsall.html`, click "all", each of the 5 badges and each of the 9 topic links. For each click, record (a) the list of visible `.paper` ids, (b) the visible `.year` headings, and (c) which badge has `.active`. All 15 states must match between the two sites.
2. **Anchors:** on `index.html`, each "Research Themes" link `#<topic>` scrolls to an element that exists.
3. **Navbar:** at 375 px width the hamburger toggles the menu (Bootstrap JS loaded). All 6 nav links resolve.
4. **Visual diff** (`_verify/screenshots.py`): full-page screenshots of all 6 pages, plus 2 hobby pages, at 1280 px and 375 px, on both sites. Compare with Pillow `ImageChops.difference`. The expected result is pixel-identical except the footer timestamp, which you can mask, or blank with a CSS injection before taking the screenshot.
5. **Link check:** `htmlproofer _site --disable-external --allow-hash-href` to check every internal link, image and script. Run with external links enabled once and compare the failure list with the same run on the baseline. Only *new* failures count.
6. **Console:** no new JS errors in the browser console on any page.

**Gate 5:** all of the above pass, or every difference is on the approved list in §5.

### Phase 6: Cutover
1. Delete `docpad.coffee`, `package.json`, `src/`, and the Docpad-specific `.gitignore` entries. Rewrite `README.md` (how to run it locally and how to add a paper). Rebuild and rerun Gates 2–5. The cleanup must not change `_site`.
2. Merge `jekyll` into `source` and push. **The live site does not change yet**, because Pages still serves `master`.
3. GitHub → Settings → Pages → Build and deployment → "Deploy from a branch" → **`source` / root** → Save.
4. Watch the build under the Actions tab (`pages-build-deployment`). It should take about 1 minute.

### Phase 7: Live verification (right after cutover)
1. Rerun the inventory and structural checks against the live URL (`_verify/compare_live.py` fetches each baseline path from `https://angelxuanchang.github.io/` and compares). Expect 0 × 404 apart from the `.tmp` files.
2. `curl -sI` every hotlinked URL used by the sibling sites (the list is in `_verify/hotlinks.txt`, taken from grepping `../3dlg-hcvc.github.io`, `../ML-SFU` and `../aicrv.github.io`). All should return 200 with the right content type.
3. Rerun `check_js.py` and `screenshots.py` against the live site.
4. Spot-check by hand in a real browser, on desktop and phone, with the cache bypassed.
5. Check that the project sites still resolve: `/nlp-class/`, `/cmpt839/sp2025`, `/cmpt839/sp2026`.

**Rollback (any time):** Settings → Pages → branch `master`. `master` is unchanged, so the old site is back after one rebuild.

### Phase 8: Stabilize (about 2 weeks later)
1. Make one real content update through the new flow, for example adding a paper to `_data/pubs.json`, and confirm it appears on both index (if tagged `latest`) and pubsall.
2. Optional consolidation: make `source` the default branch, or move the Jekyll source onto `master` and point Pages back to it. Keep the `docpad-final-*` tags permanently.
3. Optional follow-ups, each as its own change with its own visual diff: Stylus → SCSS, CoffeeScript → plain JS, remove the IE shims, upgrade jQuery and Bootstrap.

---

## 5. Expected and approved differences (whitelist for the diff tools)

| # | Difference | Default |
|---|---|---|
| 1 | Last author with a `*`/`†` mark: baseline prints a trailing ", " and no `<br>` (2 papers). | **Fix it** with `forloop.last`. Whitelist exactly those 2 papers. |
| 2 | `<meta name="generator" content="DocPad v6.79.4">` | Drop it (or replace it with the Jekyll generator). |
| 3 | Footer timestamp: `2026-10-17T15:21:10.400Z` becomes `site.time | date_to_xmlschema` (`…+00:00` form). | Accept. |
| 4 | Entity spelling (`&#39;` vs `'`, `&amp;` placement), whitespace and blank lines | Ignored, because the comparison runs on the parsed DOM, not the text. |
| 5 | `/files/*.png.tmp` (5 files) gone | Accept. |
| 6 | Root `*.json` now hold current data instead of stale data (if kept) | Accept. |

Anything not in this table that shows up in a diff is a **bug in the port**, not a reason to add a row.

---

## 6. Verification tooling (`_verify/`, never deployed)

Needs: `pip install beautifulsoup4 html5lib playwright pillow && playwright install chromium` and `gem install html-proofer`.

### 6.1 `compare_inventory.py BASE NEW`
Walk both trees and print missing, extra and changed (sha256) files. Ignore the generated HTML pages, which §6.2 covers.

### 6.2 `compare_html.py BASE NEW [page...]`
For each page, parse both versions with html5lib and compare:
- `<title>`; the list of `<link rel=stylesheet>` hrefs and `<script>` srcs, in order;
- all `href`/`src`/`onclick`/`id`/`data-*` attributes, in document order;
- for each `.paper`: `(id, data-maintags, data-tags, title text, normalized author text, [(link text, href)])`;
- section headings (`h2`/`h3`/`h4`), in order;
- the full visible text with whitespace collapsed (`" ".join(text.split())`).

It prints a readable diff per section and exits non-zero on any difference that isn't whitelisted. It also prints counts, such as papers per page, news items and alumni entries, so you can check them at a glance against the numbers in §4.

### 6.3 `check_js.py`, `screenshots.py`, `compare_live.py`, `hotlinks.txt`
As described in Phases 5 and 7.

Run all of it with one command (`_verify/run_all.sh local|live`). That makes it cheap to rerun after every template change, which is what keeps the migration step by step.

---

## 7. Risk register

| Risk | Mitigation |
|---|---|
| Liquid outputs arrays with no separator, so the JS filters break silently | Gate 4 compares `data-tags`; Gate 5 compares filter results |
| GitHub Pages' default plugins render README and the plan as pages | `exclude` in `_config.yml`; the inventory diff lists extras |
| Jekyll skips files whose names start with `_` or `.` | None today (checked). The inventory diff would catch future ones |
| Local Jekyll differs from GitHub's | Build locally with the `github-pages` gem; Phase 7 re-verifies live |
| Hotlinks from other lab sites break | `/files/` copied verbatim and checked with sha256; Phase 7 step 2 |
| `real3dqa.mp4` lost (it exists only on `master`) | Phase 2 step 2 copies it; Gate 2 checks it |
| Need to go back | `master` untouched plus `docpad-final-*` tags; rollback is one Settings change |
