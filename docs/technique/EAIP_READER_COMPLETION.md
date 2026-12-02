# Pure readers of procedure and VFR documents

## Scope and ownership

Four pure readers read what a procedure or VFR document PRINTS and nothing else:
serial coding tables, the native character columns of such a table, explicit
coordinate tables, and the visible reporting-point labels of a VFR chart.
Profiles, acquisition and intake integration, publication and the route engine
belong to their owners. **These readers are not called by the launcher, by a
page or by any importer yet**: they are dead code until a coordinator, with its
profiles, calls them (a lot of its own, asked for by the user or the
ergonomist). A reader available here is not an installed source and not a claim
that every document of a State is now read.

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

`tools/pdf_charboxes_child.py` is the fixed bounded acquisition helper for that reader, a child process of `pdf_guard` (`read_text(..., child=...)`: the same arguments as the text child, one JSON payload per page). It opens the document with the optional PDFium library, under the guard's timeout, memory and output bounds, reads at most 50,000 characters per page (a page over it is refused) and returns the box of each character; where the library does not offer the hyphen or the generated flag (a value of -1) the character is left as it is. It does not interpret the page, does not touch the network and installs nothing. It is not called by anything yet.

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
