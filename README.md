# angelxuanchang.github.io

Source for https://angelxuanchang.github.io. GitHub Pages builds it with
Jekyll on every push. (The site moved off Docpad in December 2026; the old
setup is kept at the `docpad-final-src` and `docpad-final-build` tags.)

## Updating content

Most changes are data edits. The pages read everything from `_data/`:

| To change | Edit |
|---|---|
| Publications | `_data/pubs.json` (newest first). Authors are keys of `_data/people.json` or plain names; append `*` or `†` for equal contribution. Tag `latest` to list it under "Recent Papers" on the home page. `venue` gives the filter badges on the publications page. |
| People, students, alumni | `_data/people.json` (`tags`: `student`+`PhD`/`Master`/`Undergrad`, `visitor`, `alumni`; `alumni_group` for the alumni section) |
| News | `_data/news.json` (newest first; the home page shows the first 6) |
| Research themes | `_data/topics.json`. A paper is in a theme if it has every tag of any one of its `tagsets`; `"!tag"` excludes papers with that tag. |
| Classes, workshops | `_data/teaching.json`, `_data/service.json` |
| Bio, sidebar | `_includes/intro.html` |
| Other service text, contact | `teaching.html`, `contact.html` |

Images and other files go in `files/` and are served at `/files/...`. Other
sites embed some of these images, so don't rename or remove existing files.

## Local preview

```sh
bundle install
bundle exec jekyll serve      # http://localhost:4000
```

`styles/`, `scripts/` and `fonts/` hold the compiled CSS and JS from the old
Docpad build (Bootstrap 3.3.7). `styles/style.css` is minified; edit it
directly.

## Checks

`_verify/run_all.sh local` builds the site and compares it with the last
Docpad build: files, page structure, the publication filters, screenshots
and links. Setup and details are in `MIGRATION_PLAN.md` §6.
