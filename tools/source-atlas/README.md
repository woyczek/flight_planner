# Source and chart atlas

Open the workstation URL printed by `source_atlas.py`. The page provides one
retained reference per State (ENR 3.2 when available), a searchable inventory,
and the original chart/page beside the linked numeric JSON. Country cards also
open the documents that have data, independently of the national reference.
Language selection covers French, English, German and Spanish. No remote asset,
publisher request or source installation occurs. The selected PDF page is
rendered as an image through the existing isolated `pdf_guard` child (30 seconds,
memory bound, 32 MiB input, one page, at most 1200 by 1700 pixels and 2 MiB PNG).
The original PDF remains directly available. Page controls work independently of
the browser's PDF plug-in. The existing optional PDF libraries/installer are used;
no PDF library is imported in the server process.

The original/data relationship is not universal in existing output. SIA procedure
JSON already uses `charts.base` and `charts.items[{path, kind}]`. Review documents
also retain a source file, SHA256 and sometimes a publisher URL. Several local
UK and ENR candidates carry a source name/hash without a directly usable chart
URL. The atlas reconciles that existing provenance; it does not invent a URL or
an association merely because two documents belong to the same country.

## Use and replay

Create a private configuration under local data:

```json
{"roots": {"corpus": "SOURCE_CORPUS_FOLDER"}}
```

Run with the workstation's Python:

```text
python tools/source_atlas.py --config PRIVATE_CONFIG.json --out data/local/source-atlas --port 8779 --export-json
```

Only directories explicitly declared in `roots` are scanned. The tool writes
its catalogue, server address and optional enriched JSON copies under the
private output directory. Original files and installed data are never changed.
`linked-json/<opaque-id>.json` contains the enriched copy; the page's JSON link
serves the same enrichment. These remain private and are never committed.
Restart the tool to regenerate an inventory after a new acquisition or reader
run. Keep it running while using its links.

## JSON relationship

An enriched response preserves the original fields and numeric facts and adds:

```json
{
  "chartLinks": {
    "schema": 1,
    "dataUrl": "http://127.0.0.1:8779/data/OPAQUE_ID",
    "items": [{
      "id": "OPAQUE_ID", "name": "MODEL_ENR_3_2.pdf",
      "url": "http://127.0.0.1:8779/original/OPAQUE_ID",
      "sha256": "ORIGINAL_HASH", "section": "ENR 3.2",
      "publisherUrl": null
    }],
    "matchMethods": ["pdfSha256"]
  }
}
```

Procedure `source.chartUrl` is added only when its source file resolves
unambiguously. For a GeoJSON tied to exactly one original, an airway's printed
`properties.page` yields `properties.chartUrl` ending in `#page=N`. A collection
of originals gets collection links; no per-feature PDF is guessed. Existing
`charts.base/items` are retained. The enriched copies are an inspection artifact,
not an amendment to the installed AeroDB schema. Propagating this provenance
through the common importer/build/publication belongs to its owners.

Stored-only sources remain explicit. An empty result, unknown layout, filename
or stored PDF does not prove complete interpretation. The page lists reported
read-page evidence where available, and provides all linked results without
silently choosing between reader versions or editions. Source paths and reader
inputs can refer to several cycles; their edition freshness is not certified.

## Bounds and checks

The scanner does not follow links, reads bounded JSON through `safe_json`, caps
source objects at 32 MiB and the number of scanned entries, and never opens a PDF
with a parsing library in the parent process. The fixed `pdf_preview_child.py`
is called through `pdf_guard`; no child path comes from a data file. Preview
envelopes and PNG dimensions are checked before display, and images are cached
locally. Source/data HTTP routes use a closed opaque-ID registry
and recheck confinement. Known hashes are checked before serving originals.
Ambiguous names are left unresolved; identical copies require content proof.
An eight-character suffix used by the existing corpus copier must match the
original hash. A filename alone never establishes that hash.

The server binds to loopback, refuses foreign Host/Origin and serves no arbitrary
path. Original HTML is isolated with CSP sandbox/default-none; scripts and
publisher subrequests are not run. Publisher links are explicit public HTTPS
references, without credentials or session queries. Text from the catalogue is
inserted into the interface as text, never executable markup.

```text
python tests/v3/run.py --tag source-atlas --jobs 4
```

K880-K888 use invented bytes and JSON only: exact hash/page links and unchanged
numbers, persistent enriched copies, ambiguous editions, changed originals,
escaped paths, opaque public URLs, session URL refusal, sandbox/foreign origins,
collection ambiguity, existing procedure chart contracts, malformed counts,
bounded raster envelopes and preview-page refusals.


## Published chart links

The inventory also lists publisher PDF links found in retained AD chart indexes.
Search an ICAO or title and filter SID, STAR, IAC, VAC/VACH, aerodrome (ADC),
parking (APDC) or ground movement (GMC). Unknown published titles stay OTHER.
The PDF button opens the publisher URL; the source-page button opens the page
that printed it. Selecting a link alone does not download or preview a PDF.
Published links and retained originals have separate counts. Directory presence
inside an archive does not prove a PDF was read, and an index does not prove the
current edition or complete national chart coverage.

To inventory an already retained national eAIP ZIP, without downloading charts:

```text
python tools/chart_link_catalogue.py RETAINED_PACKAGE.zip --base https://publisher.invalid/ISSUE/ --country zz --cycle 2026-01-22 --out data/local/chart-index-manifest.json
```

Use the verified edition base, actual country and date. Place the report under
an explicitly configured local root, then restart the atlas. The wrapper reads
English AD 2/4 HTML and tests PDF directory membership only. Explicit chart
sections exclude unrelated forms. Split title/PDF rows keep their published
rowspan context. Script callbacks, cross-publisher links and unreadable pages
remain rejected rather than being fetched or guessed. The same pure parser
can inventory retained HTML for any country with this layout; other layouts
remain explicit debt. There is no national PDF crawl or new numeric reader.

The pure schema and all bounds are documented in frame/aerodb/SPEC.md under
Publisher chart links. Lightweight checks: test_aip_chart_index.py,
test_atlas_chart_links.py and test_atlas_chart_links.mjs. They use invented
pages, including the actual limit cases, and require no browser or noreg.

## Document identity and direct navigation

Every public document id is SHA256 of its actual bytes, including archive members.
Copies merge their locations; changed editions remain distinct, and future editions
do not supersede today's document. Private hash memoization speeds subsequent builds.
Unknown hashes show document unknown. Use `?document=SHA256&page=3` for physical
PDF page 3 (range 1-2000). HTML/XML have no page; neither filenames nor URLs are ids.

Filter country, chart kind and AIP section separately, enter an AD and combine
words in the text search. Select the resulting single chart, then use its direct
local download or publisher link. Publisher pages open outside frames; no remote
fetch occurs on selection. A link-only entry is not a retained document.
Malformed manifests and unsupported/bounded-out pages remain inventory debt.
Output normally stays under data/local; private standalone output is described below. A complete national ZIP
is read locally without downloading each chart. Large originals stream directly;
the separate guarded PDF preview remains limited to 32 MiB.

## Standalone output and source counts

The source inventory excludes generated reader JSON; that JSON keeps its own
byte identity in linked data. An explicitly retained publisher JSON can be a
source original when its original-byte provenance matches. This distinction
prevents a numeric result from inflating original or country counts.

An explicit private --out outside repositories is supported for standalone use.
The --out folder is private: catalogue.json exposes original names and location references (including archive-member paths), and hash-cache.json stores local file paths, so a synchronized/shared output folder also shares this inventory.
Inside a repository, output stays under data/local. Linked ancestors and owned
output files refuse before directory creation. Expected files are catalogue.json,
server.json and the private hash-cache.json; --export-json additionally produces
linked-json. Chart-link-catalogue output retains its stricter data/local rule.
