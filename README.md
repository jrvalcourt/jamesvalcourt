# jamesvalcourt.com

Source for https://jamesvalcourt.com/. Static HTML assembled from `src/` by
`scripts/build.py` (Python standard library only, no JS framework), served by
GitHub Pages from the `gh-pages` branch of `jrvalcourt/jamesvalcourt`.

## Layout

- `src/partials/` -- shared `<head>`, header/nav, and footer, injected into every page.
- `src/pages/` -- one file per page; the path maps to the URL (`src/pages/fun/money.html` -> `/fun/money/`, `src/pages/index.html` -> `/`).
- `src/blog/posts/` -- one file per post, named `YYYY-MM-DD-slug.html`.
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

- **Edit a page:** edit its file in `src/pages/` (e.g. `src/pages/cv.html` for `/cv/`).
- **Add a page:** create `src/pages/your-page.html` with front matter. To put it in the header nav, add it to `NAV_ITEMS` in `scripts/build.py`.
- **Add a post:** create `src/blog/posts/YYYY-MM-DD-your-slug.html`. The `/blog/` index updates automatically.
- **CV PDF:** the CV is HTML; "Download as PDF" calls `window.print()`, styled by the `@media print` block at the end of `style.css`. Keep that block last so it overrides the dark-mode styles.

## Build, preview, deploy

1. `python scripts/build.py` -- builds `src/` into `dist/`. No git or network side effects.
2. Preview with the `valcourt-site` launch config (or `cd dist && python3 -m http.server 8420`).
3. `python scripts/deploy.py` -- rebuilds and publishes `dist/` to `gh-pages`, then waits for GitHub Pages to report the build live (needs the `gh` CLI for that check).

Committing to `main` doesn't deploy; only `deploy.py` does. Each deploy is a
full snapshot of `dist/`, so it safely resets the `.deploy/` worktree to
`origin/gh-pages` first.

If the live site looks stale, check
`gh api repos/jrvalcourt/jamesvalcourt/pages/builds/latest`, or force a
rebuild with `gh api -X POST repos/jrvalcourt/jamesvalcourt/pages/builds`.

## Hosting

GitHub Pages serves the `gh-pages` branch root with custom domain
`jamesvalcourt.com`; `src/static/CNAME` must stay in place so each deploy
keeps the domain. DNS is at Namecheap: four apex `A` records to GitHub Pages
(185.199.108-111.153) and `www` as a `CNAME` to `jrvalcourt.github.io.`.
