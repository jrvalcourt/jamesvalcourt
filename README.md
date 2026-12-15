# jamesvalcourt.com

Source for https://jamesvalcourt.com/. Static HTML assembled from `src/` by
`scripts/build.py` (Python 3.11+ standard library only, no JS framework; the CV PDF
also needs [Tectonic](https://tectonic-typesetting.github.io/), `brew install tectonic`), served by
GitHub Pages from the `gh-pages` branch of `jrvalcourt/jamesvalcourt`.

## Layout

- `src/partials/` -- shared `<head>`, header/nav, and footer, injected into every page.
- `src/pages/` -- one file per page; the path maps to the URL (`src/pages/fun/money.html` -> `/fun/money/`, `src/pages/index.html` -> `/`).
- `src/blog/posts/` -- one file per post, named `YYYY-MM-DD-slug.html`.
- `src/cv/` -- the CV: `cv.toml` (content) and `cv.tex` (PDF layout). Not copied to the output.
- `src/static/` -- copied as-is into the output (CSS, images, PDFs, `CNAME`).
- `dist/` -- generated output. Gitignored; never hand-edit.

Every page and post starts with front matter:

```
---
title: Page Title
description: Meta description text
nav: fun
main_class: generic-page page-whatever
---
<div class="container">
  ...page content...
</div>
```

`nav` sets the active header link (`home`, `cv`, `blog`, `fun`, `contact`, or
blank). Posts need only `title:`. Optional post fields: `excerpt:` overrides
the auto-generated summary on `/blog/`, and `order: N` breaks ties between
posts on the same date (lower first).

## Making changes

- **Edit a page:** edit its file in `src/pages/` (e.g. `src/pages/fun.html` for `/fun/`).
- **Add a page:** create `src/pages/your-page.html` with front matter. To put it in the header nav, add it to `NAV_ITEMS` in `scripts/build.py`.
- **Add a post:** create `src/blog/posts/YYYY-MM-DD-your-slug.html`. The `/blog/` index updates automatically.
- **Edit the CV:** edit `src/cv/cv.toml`, the one source for both outputs. `scripts/cv.py` renders it into the `[[CV]]` slot of `src/pages/cv.html` and into `src/cv/cv.tex`, which Tectonic compiles to `/cv/James_Valcourt_CV.pdf` (the page's "Download PDF" button). Text fields take `*italic*`, `**my name**` (bold) and `[label](url)`. Change PDF styling in `cv.tex`; `python scripts/cv.py` prints the generated LaTeX for debugging.
- **Print styles:** the `@media print` block at the end of `style.css` formats pages printed from the browser. Keep it last so it overrides the dark-mode styles.

## Build, preview, deploy

1. `python scripts/build.py` -- builds `src/` into `dist/`. No git side effects. The CV PDF is cached in `.cache/cv/` by a hash of its LaTeX, so it only recompiles when the CV changes; without Tectonic the build warns and skips the PDF (Tectonic may download LaTeX packages on its first run).
2. Preview with the `valcourt-site` launch config (or `cd dist && python3 -m http.server 8420`).
3. `python scripts/deploy.py` -- rebuilds (failing if the CV PDF can't be built) and publishes `dist/` to `gh-pages`, then waits for GitHub Pages to report the build live (needs the `gh` CLI for that check).

Committing to `main` doesn't deploy; only `deploy.py` does. Each deploy is a
full snapshot of `dist/`, so it safely resets the `.deploy/` worktree to
`origin/gh-pages` first.

The repo lives in Dropbox. The scripts mark `dist/`, `.cache/` and `.deploy/`
as not synced (`scripts/cloudsync.py`), since Dropbox syncing them mid-build
leaves "conflicted copy" files behind; `deploy.py` also refuses to publish if
any turn up in `dist/`. Those folders exist only on the machine that built them.

If the live site looks stale, check
`gh api repos/jrvalcourt/jamesvalcourt/pages/builds/latest`, or force a
rebuild with `gh api -X POST repos/jrvalcourt/jamesvalcourt/pages/builds`.

## Hosting

GitHub Pages serves the `gh-pages` branch root with custom domain
`jamesvalcourt.com`; `src/static/CNAME` must stay in place so each deploy
keeps the domain. DNS is at Namecheap: four apex `A` records to GitHub Pages
(185.199.108-111.153) and `www` as a `CNAME` to `jrvalcourt.github.io.`.
