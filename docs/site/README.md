# Presentation site of Pilote (publisher: ASR — Aeronautics Software Resources; motto « Aviate, Source, Release »)

The public pages that present the suite to a new user. French only for now (debt register).

| File | Role |
| --- | --- |
| `index.<lang>.html` | The home page (the leaflet), one per written language: self-contained, no font or style sheet read elsewhere, one script (it remembers that the visitor opened the application) |
| `plaquette.<lang>.md` | The text of the leaflet in Markdown: a sentence changed here is changed in `index.<lang>.html` too |
| `img/asr-*.webp` | The logo of ASR (given by the author of the suite, 23 Dec): horizontal and stacked, each for a light and for a dark background. Used in the footer of the leaflet only, never in the application |
| `build.py` | Builds the site and checks it (standard library, no network) |

The tutorials are not copied here: `build.py` rebuilds them from `docs/tutorial/*.md` with the template of
`docs/tutorial/build_html.py`, and takes only the images these pages name.

```sh
python docs/site/build.py _site/site      # build, then check
python docs/site/build.py --check         # build in a temporary folder, check, keep nothing
python docs/site/build.py _site/site --root _site   # also write the root page of the published site
```

Published under `/site/` of the GitHub Pages site of the suite by `.github/workflows/pages.yml` (one step of the single
deployment: a repository has one Pages site and each deployment replaces it whole, so no other workflow may deploy).
`.github/workflows/site.yml` checks the site on every push that touches its sources, on any branch
(`build.py --check --pointers`): it deploys nothing and pulls no Git LFS object, a pointer in place of an image being
accepted there only; the build that publishes refuses one.

Root of the published site (`--root`): a first visit shows the leaflet in the language of the browser; once the application
is set up on the device (a trigram or a home airfield: the frame then keeps the mark `sogFrame:configured` in `localStorage`,
`frame/lib/first_start.js`), the root goes straight to the application; this site writes no mark, it only reads that one, and
« Tout réinitialiser » gives the leaflet back; an address with an anchor or a query always goes to the
application; `?presentation`, or the address `/site/`, shows the leaflet again (the way back from the suite).

In the repository, `index.<lang>.html` links to `../tutorial/` and `../../frame/` so that it opens as is from the launcher
(`/docs/site/index.fr.html`); in the published site these become `tutorial/` and `../v3/frame/`.
