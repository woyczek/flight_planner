# Presentation site of Pilote (publisher: ASR — « Aviate, Source, Release »)

The public pages that present the suite to a new user. French only for now (debt register).

| File | Role |
| --- | --- |
| `index.fr.html` | The home page (the leaflet): self-contained, no script, no font or style sheet read elsewhere |
| `plaquette.fr.md` | The text of the leaflet in Markdown: a sentence changed here is changed in `index.fr.html` too |
| `build.py` | Builds the site and checks it (standard library, no network) |

The tutorials are not copied here: `build.py` rebuilds them from `docs/tutorial/*.md` with the template of
`docs/tutorial/build_html.py`, and takes only the images these pages name.

```sh
python docs/site/build.py _site/site      # build, then check
python docs/site/build.py --check         # build in a temporary folder, check, keep nothing
```

Published under `/site/` of the GitHub Pages site of the suite by `.github/workflows/pages.yml` (one step of the single
deployment: a repository has one Pages site and each deployment replaces it whole, so no other workflow may deploy).
`.github/workflows/site.yml` builds and checks the site on every push that touches its sources, on any branch, and
uploads it as the artifact `site-presentation`; it deploys nothing.

In the repository, `index.fr.html` links to `../tutorial/` and `../../frame/` so that it opens as is from the launcher
(`/docs/site/index.fr.html`); in the published site these become `tutorial/` and `../v3/frame/`.
