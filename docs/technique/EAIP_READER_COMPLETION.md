# Pure readers of procedure and VFR documents

## Scope and ownership

Four pure readers read what a procedure or VFR document PRINTS and nothing else:
serial coding tables, the native character columns of such a table, explicit
coordinate tables, and the visible reporting-point labels of a VFR chart.
Profiles, acquisition and intake integration, publication and the route engine
belong to their owners. **The serial coding table, its native columns and the
coordinate tables are wired** (see below: the inline coding tables of an
aerodrome read through EAD Basic); **the visible VFR labels are not yet wired**.
A reader available here is not an installed source and not a claim that every
document of a State is now read.

All four share the same rules. Their input is bounded (rows, characters, pages).
No State, filename, path or URL chooses the algorithm. A doubtful row refuses its
whole table or procedure; an unread cell stays unread; no position, level,
course or identifier is supplied from another row. A caller must keep the
warnings and must not present a refused block as a complete procedure.

## Serial inline coding tables

`tools/proc_inline_tab.py`: `detect(rows)` and `parse(rows, kind_hint=None)` accept
coordinate-ordered text rows of the layout whose first IF row also carries the
procedure designator. A magnetic/true course pair can span two lines. All
accepted serial rows are retained; a missing, duplicate, unknown or ambiguous
coding row rejects its whole procedure. Empty cells moved by the glyph order stay
empty.

The result uses the coding-table shape (`kind`, `tables`, `warnings`), with each
table's name, kind, runways, legs and printed navigation specifications. Each leg
keeps the path terminator, identifier, serial number, magnetic and true courses,
magnetic variation, distance, turn, altitude constraint, signed speed constraint,
flyover marker, remarks and the normalized source row. Latitude and longitude
remain absent until an independently printed waypoint list resolves them. The
procedure kind comes from the heading or from the caller's hint; a hint that
contradicts the heading gives nothing.

## Native cell variant

`tools/proc_serial_positions.cells(payload)` accepts one schema-1 page of native
character boxes. It measures the thirteen columns from their exact English
headings, rejects missing or ambiguous headings, unsupported spacing and
malformed positions, and returns every raw cell. No absolute page position chooses
a column: the result does not change when the whole page is moved.
`proc_inline_tab.parse_cells(rows, kind, runways)` reads those physical cells.
Whitespace is compacted only within typed cells; remarks and raw cells survive.
Unknown glyphs reject the whole affected procedure. The caller supplies the kind
and the runways from the identity of the document, not from a guessed country.

`tools/pdf_charboxes_child.py` is the fixed bounded acquisition helper for that reader, a child process of `pdf_guard` (`read_text(..., child=...)`: the same arguments as the text child). It refuses a PDFium version outside the bounds of `tools/requirements-optional.txt`, reads ONE page per call and at most 50,000 characters of it, and writes the boxes of the characters in one or several JSON bodies, each within the bound of the guard (a dense page is split, never cut); where the library does not offer the hyphen or the generated flag (a value of -1) the character is left as it is. It does not interpret the page, does not touch the network and installs nothing.

## The inline coding tables, branched (`tools/proc_serial_read.py`)

The layout `serial-inline` of `tools/proc_layouts.py` is registered for Croatia
(`tools/proc_readers.py`, entry `ead-hr`, STAR). It is read when the procedures
of an aerodrome are fetched through EAD Basic:

- the readers' progress calls the State up to date only for the pair: the coding
  table AND the coordinate annex (`positions: annex`, the annex reader named by
  the entry). Without a registered annex the kind stays unread. The catalogue of
  EAD States (`frame/aerodb/catalogue.js`) names the same layout;
- the table is read from the physical cells of the page only. The text rows say
  the kind (SID or STAR, never both) and the runways. A page whose cells cannot be
  read is reported unread, with a fixed sentence: there is no second reading from
  the text rows;
- the child opens a temporary copy of the document under `data/local/upload/`,
  removed after the page; at most 40 pages per aerodrome, and the first page
  abandoned on time stops the aerodrome;
- a page of more than 200 numbered rows is refused;
- the table prints no position. They are joined by the printed identifier from
  the coordinate tables of the documents of the same aerodrome, from a table that
  prints WGS-84. An identifier printed at two positions is not retained. No other
  list of coordinates is used for this layout;
- a procedure whose every point is resolved is kept `check`; one point missing
  leaves it `doubt`, `unresolved`: listed as to be verified, never presented as
  complete. A junction with the ENR 4.4 points of the State is not possible for
  Croatia: the suite has no reader of its airways and points.

Limit to be seen on real documents: the reader of the cells attaches every
character under the last numbered row to that row, so text printed under the
table on the same page (a footer, a coordinate list) refuses the last
procedure of the page.

Native glyphs. A character that the font does not map to a code point is kept as
it is, with one exception: `native_character(value, hyphen, unicode_value,
generated)` decodes the replacement character U+FFFE as `-` only when the native
library reports all three of: a hyphen flag of 1, a code point of 2 and a
non-generated character (flag 0). Any other combination, a missing flag or a
value of another type leaves the character unread, and an unread character in a
typed cell refuses its block. No level is inferred from a column or from the
neighbouring levels. The definition of these calls is in the
[official PDFium header](https://pdfium.googlesource.com/pdfium/+/refs/heads/main/public/fpdf_text.h).

## Explicit coordinate tables

`tools/proc_point_table.read(rows)` reads the complete rows beneath a
`Fix/Point Coordinates`, `Waypoint coordinates` or reporting-point heading. It
accepts compact and symbol-separated degrees, minutes and seconds, digits split
by a space, decimal points or commas and every hemisphere. It retains the full
label, the printed precision, the source row, the remarks, the type of the point
and its coordinates. A reporting point is recognized only by its heading. The
datum stays unknown unless the table prints WGS-84. `complete` means that the
rows were consumed, not that a source or a geometric accuracy was certified.

A beacon referred to inside the description of a fix is not the identifier of
the fix. A point described by a bearing and a distance, or the end of a runway,
keeps its description and its coordinates with `id: null`: no identifier is made
up. An unread row rejects its whole table; contradictory printed coordinates keep
both rows with an explicit warning.

## Visible VFR reporting-point labels

`tools/vfr_report_labels.read(pages)` reads the shape of a standalone `VRP` line
followed by a short uppercase name on one or several lines. Every standalone
marker becomes a label or an explicit count of unread markers; an oversized name
is refused, not truncated. Accented uppercase names are kept. A change note or a
sentence that mentions a VRP never becomes a point. The page and the source rows
are kept.

It is deliberately a partial chart reader: `position` is null, `routes` is empty,
`complete` is false, and the positions, the drawn traces, the direction and the
altitudes are reported as unread. No line is drawn between labels. Those graphic
facts need a chart geometry reader.

## Validation

Thirty-two cases on invented rows and boxes, K1079-K1110
(`tests/v3/cases/proc_pure_readers.py`): the coding tables (K1079-K1086), the
native cells and the measure of the columns (K1087-K1093), the coordinate tables
(K1094-K1102) and the labels (K1103-K1110). Original AIP text, names and
coordinates are never fixtures.

## Drawn VFR circuits and holding patterns

Two more pure readers take what a bounded PDF child gives (the vector paths of a
page, or the outlines of its embedded glyphs with their native boxes) and return
SOURCE geometry in PDF points. Neither infers a geographic position, a direction
of flight, a runway assignment, an altitude or a flown centerline; both say that
the result is not complete and list what stays unread. Neither is called by
anything yet.

`tools/vfr_circuit_vectors.read(native)` reads the family of the recommended-turn
circuit diagram. The heading, the paint, the physical line width and the curved
outline select it: no State, filename or object number does. It keeps the cubic
curves, the separate moves, the open ends and the object identities of the source
commands, and returns an adaptive polyline whose control-hull error is bounded at
0.25 PDF point (a statement about the source page, not about geography). A closure
exists only when the source closes the path; crossings or equal endpoints never
merge two objects. A road, a frame, a dashed line or another paint is not
relabelled as a trace, and a trace that leaves the page is refused (clipping is
not guessed). The order of painting is not a direction of flight; the runways of
the heading are chart metadata and are assigned to no trace.

`tools/vfr_glyph_holds.read(native)` reads the separate family in which holding
patterns are embedded glyphs. The printed legend supplies the ring and the arrow
templates; no font name, character value, country or glyph index selects the
reader. Each outline is placed by its native matrix and origin (the measured
unit-font layout; another convention is refused) and must agree with the
independent native character box within 0.15 PDF point. The ring is a footprint
with its hole (two contours of opposite winding). An equilateral arrow has no
inherent apex, so the reader requires one vertex aligned with the tangent of the
nearby ring, for the legend's arrows too; missing or ambiguous arrows leave the
sense `unknown`, and a mirrored page changes the sense it reads. The map frame of
the source viewport is used only as a physical envelope that separates the legend
from the map: no latitude/longitude transform is applied and no datum is
substituted. Named-point association, flight centerline, operational altitudes and
clipping stay unread.

Twenty-two cases on invented paths, rings and arrows, K1112-K1133 (`tests/v3/cases/vfr_drawn_readers.py`): the circuit traces (K1112-K1122) and the holding glyphs (K1123-K1133). Original chart text, names and coordinates are never fixtures.

## Bounded PDF children of the two drawn-geometry readers

`tools/pdf_vfr_vectors_child.py` and `tools/pdf_vfr_glyphs_child.py` are the fixed
acquisition helpers of the two readers above: children of `pdf_guard`
(`read_text(..., child=...)`, the same arguments as the text child, one JSON
payload per page). Each checks the declared version of the optional PDFium library
before use and stops with a fixed message when it is not there; each opens the
document with PDFium and with `pypdf` (for the viewport metadata of the page); none
touches the network, installs anything or interprets the chart.

The vectors child returns the path objects of a page whose paint is one of the
families of the circuit diagram, with their commands (moves, lines and cubic
curves), their matrices applied (a non-uniform transform is refused), dash
patterns, stroke widths and the text labels of the page. Bounds: 50,000 characters
and 5,000 labels (500 characters each) per page, 100,000 objects at a depth of 16,
250,000 path points, 32 dash values, and the size of the JSON body of a page.

The glyphs child measures the legend first and loads only the outlines of its font
cohort. Bounds: 50,000 characters per page, 1,000 fonts, 500 glyphs, 2,000 segments
per outline, 50,000 commands, and the size of the body. Each character costs about
ten native calls (code point, box, font, paint, matrix, origin, flags). A page over
a bound is refused, never cut. The page count is bounded by the caller, not in the
child. Only the vectors child is replayed by a case (K1122); the glyphs child has
no replay of its own.

## Irish ENR cruising directions

The AirNav ENR 3.3 reader (`tools/airnav_eaip.py`) now reads the direction that
the table publishes, through `tools/aip_html_series.py` (the nested HTML layout of
the cruising-series columns). The parent heading « Direction of cruising levels »
and its two arrow sub-headings say which column belongs to which direction: down
is the printed order of the points (F), up the reverse order (B). Odd and Even are
kept per direction as `levelDirections`, even forward series included; the MAG
track is never a permission. The facts are attached while the existing reader builds
the leg of the physical row, by the exact table and row identity; the visible end
points of the row must be those of the leg that the reader builds, and a hidden,
deleted or duplicated row, or several rows for one leg, give nothing.

A missing or ambiguous heading, an unsupported span, a blank cell, a cell of an
unsupported text or an oversized cell leaves the leg with `directionUnread` and
no `dir`; a blank cell never inherits a permission from another row or table. The
GeoJSON writer (the shared one) keeps the evidence, writes `directionRequired` and
the direction-only audit of the file. The section counts of the progress table do
not prove the completeness of a direction field and are not redefined by this.
No source profile changes (the profile of the source has no `directionMode`: it
belongs to the readers of PDF layouts) and the reader of the base is unchanged:
the direction travels in the GeoJSON file that the download writes.

This reader is on the PATH of the real download (`aero_fetch.airnav` →
`airnav_eaip.convert`), unlike the pure readers above. **A file of the edition in
force that the workstation already holds is not read again** (the download says
« already there »), so the direction reaches a workstation with the next edition,
or with a decision about the refresh of the file (a lot of its own, asked for by the
ergonomist).

Fourteen cases on the invented route Z999 of the suite cover the published order,
the arrows, both directions, blank cells, unknown texts, the heading, hidden and
duplicate rows, spans, the export and its audit, the saturated cell, the end
points, the rows of one leg and the bounds.

## Annotated route-point identities

The ENR 3.3 of AirNav Ireland prints some route designators with an asterisk and
some with a literal `(FIR BDRY)` suffix. The reader used to keep those annotations
in the identifier, which disconnected the identity of the point from its ENR 4.4
record. `airnav_eaip.point_label` now separates the measured suffix forms from the
identifier and keeps the normalized printed label in `remarks`. An asterisk is not
given any operational meaning. A suffix of another kind stays in the label, and a
short word in brackets is read as a beacon code only when an explicit
VOR/DME/NDB/TACAN/VORTAC type is printed in the label (before this change the
bracketed code was taken for any label).

The writer of the GeoJSON keeps these route annotations on the own-source
designated point only where the coordinates are exactly equal; a conflicting
position refuses the conversion with a value error instead of joining by name. The
existing ENR 4.4 remarks (the FRA roles, the published levels) survive and a
repeated label is not written twice; the input points and legs are not modified.
The check of the end points of the direction reader still compares the identity
and the coordinates only: the provenance remarks do not take part in it. No
profile, base pipeline or route engine changes.

Seven cases on invented labels and the fictional route of the suite (K1151-K1157)
cover the measured suffixes, the unsupported notes, the beacon names, the direction
qualification, the roles kept, the repeated annotation, the conflicts of position
and the bound of a label.

## OCR narrative STAR and prefix-DMS appendix

`tools/proc_narrative_star.read(pages)` reads, from the positioned words of at most
four pages of one chart, the family that has a STAR NAME / PROCEDURE pair of
columns, a From / To narrative with minimum altitudes and a speed cap at the
destination, and a WP ID / Latitude / Longitude appendix with hemisphere-prefix
DMS coordinates. The columns are measured from their headings, never from an
absolute position (a translation or a scale of the page changes nothing). The
chart identity (aerodrome, runways, printed date) must agree on every page; the
datum (WGS-84) and the altitude unit (feet) are known only when printed on a page
of the same chart, otherwise they stay unknown and are said unread. The speed cap
is attached to the destination point. The transition altitude and the RNAV / GNSS
statement are read only beneath their own explicit headings; a nearby label
cannot give them.

Every word has a confidence and, from the bounded child, a second, independent
reading of its box. The reader keeps both readings and requires ONE typed
interpretation: two competing numbers or coordinates refuse the affected
procedure or table, a low confidence is unread, and a letter O is never read as a
zero. Extra or unknown prose is never discarded: it refuses the procedure. The
result always carries `status: ocr-unverified`, `verificationRequired: true` and
`complete: false`; the geometry of the drawn route, the path terminators, the
verification of the OCR and the notes of the chart stay listed as unread. This
family adds no installed or operationally validated procedure, and it is not
called by anything yet.

Eighteen cases on invented words (K1161-K1178, `tests/v3/cases/proc_narrative_star.py`)
cover the fields, the units and the datum, mixed pages, conflicting readings, the
refusals, the bounds, the invariance of the placement, the hemispheres and the
explicit contexts. Original chart text and coordinates are never fixtures.

## Bounded OCR child of the narrative reader

`tools/pdf_ocr_words_child.py` is the fixed acquisition helper of the reader
above: a child of `pdf_guard` (`read_text(..., child=...)`, the same arguments as the
text child, one JSON payload per page). It checks the declared versions of the three
optional libraries that it uses (PDFium, RapidOCR, Pillow) and stops with a fixed
message when one is missing or out of bounds; it opens the document with PDFium,
renders each page, recognises the words, and then recognises the padded box of every
detected word a SECOND time, independently; both readings are returned, with the
box, the confidence, the resolution and the status `ocr-unverified`. No network is
used and nothing is installed.

Bounds: at most four pages per call; a page of 20 to 4,000 points on each side; a
render of at most twelve million pixels (the scale falls to fit), at most 20 million
pixels of word crops, 5,000 words per page, 400 characters per reading, finite
coordinates and confidences in [0, 1], and the size of the body of a page; a page
over a bound raises and nothing is cut. The page count is bounded by the caller,
the time (120 s) and the memory (2 GiB of the process tree) by `pdf_guard`.

The second reading calls `engine.text_recognizer(crops)` of RapidOCR, an attribute
of the engine that is not part of its documented interface: a change of the library
can break it, and the child then refuses (the counts of the two readings must
agree), it never guesses. Two cases (K1179, K1180) run the real child on an invented
PDF and refuse an oversized page; they are skipped when the optional OCR libraries
are absent. Nothing calls the child yet.

## Irish ENR 3.3: the highest usable levels and the explicit MEA

The reader of the nested ENR 3.3 table (`tools/aip_html_series.py`) now also reads,
for each leg whose direction it reads, the two vertical statements that the table
prints.

`tools/aip_html_limits.py` reads the explicit notes « Highest usable level FLnnn »:
the footer definitions of a table and the inline references of a cell (a visible
reference and its title) stay in their own table and cell. A note in the remarks cell
applies to the published directions of the leg; a note in a cruising-series cell
applies to the direction of that column only. A footer note that nothing references
never restricts a route, a title and a definition that both exist must agree, and
no compass word is interpreted. Only an unconditional, fully parsed statement is
read; its maximum is INCLUSIVE and goes to `directionBands` while the published
upper and lower columns are left as printed. A condition, another form of level, an
unresolved or ambiguous reference, an unsupported column, conflicting values, an
oversized text, a deleted note or a cap outside the published vertical band leaves
the direction unknown (`directionUnread`): a truncated text is never accepted as a
limit.

`tools/aip_html_mea.py` reads an explicit minimum en-route altitude in the vertical-cell
variant that prints one. The heading of the column, the native roles of the upper,
lower and MEA values and the whole visible text of the cell must agree; the MEA is
in feet and is kept apart from the published lower limit: `directionFloors` carries
it for each direction that the source publishes, and `lower` keeps the column value.
Deleted data, a missing or duplicate role, a unit other than feet, a condition, extra
text, another column, a value above the column's upper limit or above the cap, and a
cell whose bounds do not match the constructed leg leave the direction unknown.

What the engine does with them (`route_engine/airway_permissions.orient`): the upper
bound of a direction is the SMALLEST of the leg's upper limit and the cap, the lower
bound the LARGEST of the leg's lower limit, the floor and the band. A ceiling therefore
closes the levels above it on that direction; an MEA can only raise the floor, never
lower it, so an MEA under the published lower limit changes nothing. Both facts are
exported in the GeoJSON with their evidence and are checked by the direction audit
(a failed note or MEA keeps the audit incomplete).

Twenty-nine cases on the invented route Z999 (K1181-K1209, `tests/v3/cases/airnav_directions.py`)
cover the references, the scopes, the conditions, the units, the deletions, the
bounds and the export, and two cases (K1210, K1211) show the verdict of the engine.
