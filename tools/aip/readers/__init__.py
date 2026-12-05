"""The CLOSED table of the ENR readers, « identifier → module » (SOG-0741, 0b): the only table common to all the sources, loaded on demand.

A profile (`frame/aerodb/sources/<id>.json`) names its reader by an identifier (`reader`); the identifier must be a key of TABLE, and nothing else of a profile ever decides which code runs: never a path of a module, never the name of a function, never a pattern. To add a family of layout: ONE module in this folder, ONE line here, its cases; a State whose layout is already a family adds only its profile.

The value of an entry is `(module, contract)`: `contract` is `v1` for a reader of PAGES written to the contract of frame/aerodb/SPEC.md (§ 5 octies: `identify(texts, profile)` and `read(texts, profile)`, the dates, the name, the bounds, the GeoJSON and the refusals being common: `aip.common.convert`), `v1-package` for a reader of a PACKAGE (the same two functions on `members`, the texts of the members by role: `aip.common.convert_package`, the archive read by `aip.package`), or `legacy` for a reader written before it (the Belgian one: `identify` and `convert` of its own, kept as it is until its turn).
"""
import importlib

TABLE = {
    'detached_package': ('aip.readers.detached_package', 'v1-package'),
    'marked_rnav': ('aip.readers.marked_rnav', 'v1'),
    'split_rnav': ('aip.readers.split_rnav', 'v1'),
    'compact_rnav': ('aip.readers.compact_rnav', 'v1'),
    'symbol_rnav': ('aip.readers.symbol_rnav', 'v1'),
    'spaced_rnav': ('aip.readers.spaced_rnav', 'v1'),
    'aim_be_enr': ('aim_be_enr', 'legacy'),      # AIM Belgium, ENR 3.2 (SOG-0541): the first reader, kept as it is
    'naviair_enr': ('naviair_enr', 'legacy'),      # Naviair, Denmark, ENR 3.2 (SOG-0742 lot A)
    'enav_enr': ('enav_enr', 'legacy'),      # ENAV, Italy, ENR 3.2 (SOG-0742 lot A)
    'skyguide_enr': ('skyguide_enr', 'legacy'),      # Skyguide, Switzerland, ENR 3.2 (SOG-0742 lot A)
    'airnav_eaip': ('airnav_eaip', 'legacy'),      # AirNav Ireland, eAIP pages (SOG-0741 lot sources: the reader written before the contract, kept as it is)
    'avians_eaip': ('avians_eaip', 'legacy'),      # Avians, Iceland, eAIP pages
    'eaip_annexe15': ('eaip_annexe15', 'legacy'),      # the eAIP in the layout of the annex 15 (NAV Portugal)
    'lfv_eaip': ('lfv_eaip', 'legacy'),      # LFV, Sweden, the offline eAIP
    'model': ('aip.readers.model', 'v1'),
    'indsub_package': ('aip.readers.indsub_package', 'v1-package'),      # the eAIP packages with one table per route (the Netherlands, SOG-0743 lot B)
    'annex_package': ('aip.readers.annex_package', 'v1-package'),      # the eAIP packages in the layout « Table-row-type » (Estonia, SOG-0743 lot B)
    'rowtype_package': ('aip.readers.rowtype_package', 'v1-package'),      # the eAIP pages whose rows say their type in an attribute (Norway, SOG-0744 lot C)
    'fra_points': ('aip.readers.fra_points', 'v1-package'),      # a State whose route sections are published NIL and whose ENR 4.4 gives designated points (Lithuania, SOG-0745 lot D)
    'interleaved_rnav': ('aip.readers.interleaved_rnav', 'v1'),      # Czech and Slovak ENR 3.2: interleaved RNAV endpoints and own leg rows, published series columns (SOG-0745 / the user's branch v3-central-enr, K860-K879)
    'marked_sections': ('aip.readers.marked_sections', 'v1'),      # the marked RNAV pages with explicit NIL supplements (a delivery of the user): no profile names it; its wiring waits for the capture of several documents
    'table_sections': ('aip.readers.table_sections', 'v1'),      # the compact, symbol and spaced tables with explicit NIL supplements (a delivery of the user): no profile names it; its wiring waits for the capture of several documents
    'compact_point_notes': ('aip.readers.compact_point_notes', 'v1'),      # compact ENR 4.4 rows with wrapped notes (a delivery of the user): no profile names it
    'spaced_designators': ('aip.readers.spaced_designators', 'v1'),      # spaced designated-point tables (a delivery of the user): no profile names it
    'rnav_point_sections': ('aip.readers.rnav_point_sections', 'v1'),      # RNAV routes, NIL sections and designated points read together (a delivery of the user): no profile names it
    'restricted_grid': ('aip.readers.restricted_grid', 'v1'),      # indexed restricted-route grids (a delivery of the user): no profile names it; a published usage is never a route permission
    'guarded_rnav_sections': ('aip.readers.guarded_rnav_sections', 'v1'),      # ordinary and restricted routes collated (a delivery of the user): no profile names it
    'compact_designators': ('aip.readers.compact_designators', 'v1'),      # compact ENR 4.4 points under an explicit datum (a delivery of the user): no profile names it
    'indexed_point_sections': ('aip.readers.indexed_point_sections', 'v1'),      # indexed RNAV routes and compact points read together (a delivery of the user): no profile names it
    'model_package': ('aip.readers.model_package', 'v1-package'),      # the MODEL reader of the family PACKAGE (an eAIP package of an invented layout)      # the MODEL reader of the contract (invented layout; the cases of the contract run on it): no real profile names it
}

PAGE_READERS = ('sia', 'dircam', 'aixm5', 'geojson', 'openaip', 'xplane')      # the SECOND closed table (SOG-0741, 0c): the readers of the PAGE, the ids of `SOURCES` of shared/aero_sources.js (the formats that the page reads: AIXM 4.5 of the SIA, AIXM 5.1 of NATS, ENAIRE, DFS and the FAA, GeoJSON, openAIP, X-Plane…); a profile names one when the page, not a module of the launcher, reads the source. Nothing here is a path, a function name or a pattern; a case compares the list with the file of the page, both ways.

DATERS = ('aixm51_validity',)      # the CLOSED table of the daters (SOG-0741, 0c): the way to read the date of a file from its CONTENT when its name has none; named by the FORMAT (AIXM 5.1: the start of validity), never by the publisher. The function is in aero_cycles (`enaire_cycle`): bounded bytes, never executed.


def known(identifier):
    return isinstance(identifier, str) and (identifier in TABLE or identifier in PAGE_READERS)


def contract_of(identifier):
    """`v1`, `v1-package` or `legacy` (the modules of the launcher), `page` (a reader of the page)."""
    return 'page' if identifier in PAGE_READERS else TABLE[identifier][1]


def load(identifier):
    """The module of a reader of the table; ValueError for an identifier that is not a key (never an import of a name that comes from a file)."""
    if not known(identifier) or identifier in PAGE_READERS:      # a reader of the page is read by the page: there is no module of the launcher to load
        raise ValueError('reader outside the closed table, or read by the page')
    return importlib.import_module(TABLE[identifier][0])
