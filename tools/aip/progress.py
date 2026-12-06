"""The PROGRESS of the readers by State, for the layer « Voies et points » (SOG-0754, lot 1, 1 Dec 2026: the decision of the ergonomist on the word of the user, « l'avancement des lecteurs »).

A PURE function: the profiles of `frame/aerodb/sources/` and the table of the public references `frame/aerodb/source_references.json` in, a state, a degree and a cause per State out. Nothing is read from the workstation (that is `base/scope`, a different question: « what is read on this poste »), nothing is guessed: a state exists only if one of the two files PROVES it.

The CLOSED list of sections of the layer (`SECTIONS`, written once, the same for every State): ENR 3.1, 3.2, 3.3 and 4.4. For a State, `n` is the number of sections of that list that the reference has for it OR that its reader reads (a reader that reads a section that the atlas has not retained, as the merged ENR 3.2 of the Netherlands, counts it), `done` the number that its reader reads.

What a reader reads is declared by its profile: the names of its `members` (a package or a set of documents: `EH-ENR 4.4-en-GB.html` is the ENR 4.4) and `layout.parts` (`['3.2']`), a section of the list nowhere else. A reader of an AIXM DATASET (the families `sia`, AIXM 4.5, and `aixm5`, AIXM 5.1: SIA, NATS, ENAIRE) reads a dataset and not sections: it gives every route segment (conventional, RNAV, other) and every designated point of the State, so it counts for the four sections, and the line says `reads: 'dataset'` (a card says « dataset AIXM of the publisher », never « read: ENR 3.1… »). That comes from the family that the profile already names, with no field of its own.

The states (closed): `up-to-date` (a reader reads every section of the State), `to-resume` (a reader exists and a section is not read, or its degree cannot be said), `to-do` (the State is in the reference and no profile reads it), and `no-source` (the State is in neither file: it is never written, it is the ABSENCE of a line). The causes (closed codes): `all-read`, `sections-unread`, `gap-declared` (every section is read and the profile DECLARES a gap: a code of the closed list of the refusals with the edition of the publisher where it was found, SOG-0765; the State is `to-resume`), `reader-to-write`, `reader-undescribed` (a profile that says neither `members` nor `layout.parts`, and is not a dataset family: its degree is « — »). A State that a profile reads and that the reference does not have keeps its state (`referenced: false`: said on the card, a debt of the reference, listed by the generator).

Only public facts leave this module: codes of States and of sections, counts, the family of the reader (its identifier), the publisher of the profile and the date of the edition (the day of the PUBLISHER, never a day of deposit).
"""
import re

SECTIONS = ('ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4')
LAYER = 'routes-points'
CONTENTS = ('airways', 'points')      # a profile belongs to this layer when it gives routes or points
STATES = ('up-to-date', 'to-resume', 'to-do')
CAUSES = ('all-read', 'sections-unread', 'gap-declared', 'reader-to-write', 'reader-undescribed', 'kinds-unread', 'kinds-unproved')
PROC_KINDS = ('SID', 'STAR', 'IAC')      # the layer « Procédures » (the approaches are IAC in the files, « APP » on the screen); the same closed list as `proc_readers.KINDS` (a case compares them)
DATASET_FAMILIES = ('sia', 'aixm5')      # the readers of an AIXM dataset: every route segment and every designated point of the State, no filter on the class or the level (cases K104 and K113 give the segments in and the segments out)
_SECTION = re.compile(r'ENR[ _.-]?(3)[ _.-]?([1-3])(?![0-9])|ENR[ _.-]?(4)[ _.-]?(4)(?![0-9])', re.I)
_PART = re.compile(r'(3\.[1-3]|4\.4)\Z')
_DAY = re.compile(r'20[0-9]{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])\Z')


def sections_read(profile):
    """The sections of the closed list that the profile says its reader reads (a sorted tuple), or None when it names none: neither `members` nor `layout.parts`. A dataset family reads the four."""
    if profile.get('reader') in DATASET_FAMILIES:
        return SECTIONS
    found = set()
    for value in (profile.get('members') or {}).values():
        for name in [value] if isinstance(value, str) else value if isinstance(value, list) else []:
            m = _SECTION.search(name.rsplit('/', 1)[-1]) if isinstance(name, str) else None
            if m:
                found.add(f'ENR {m[1] or m[3]}.{m[2] or m[4]}')
    parts = (profile.get('layout') or {}).get('parts')
    for part in parts if isinstance(parts, list) else []:
        if isinstance(part, str) and _PART.match(part):
            found.add('ENR ' + part)
    found &= set(SECTIONS)
    return tuple(s for s in SECTIONS if s in found) or None


def gaps_of(profiles):
    """The gaps that the profiles of a State DECLARE (SOG-0765): `[{ code, edition }]`, sorted, each once. A code outside the closed list (`aip.common.GAP_CODES`) or an edition that is not an ISO day is no gap (the schema refuses it before: a profile that fails it is not loaded)."""
    from aip.common import GAP_CODES
    found = set()
    for p in profiles:
        for g in p.get('gaps') if isinstance(p.get('gaps'), list) else []:
            if isinstance(g, dict) and g.get('code') in GAP_CODES and isinstance(g.get('edition'), str) and _DAY.match(g['edition']):
                found.add((g['code'], g['edition']))
    return [{'code': c, 'edition': e} for c, e in sorted(found)]


def reference_sections(entry):
    """The sections of the closed list that the reference has documents for, for one State (a sorted tuple), and the number of those documents."""
    documents = entry.get('documents') if isinstance(entry, dict) else None
    docs = [d for d in documents if isinstance(d, dict) and d.get('section') in SECTIONS] if isinstance(documents, list) else []
    return tuple(s for s in SECTIONS if any(d['section'] == s for d in docs)), len(docs)


def derive(profiles, references):
    """`{State: { state, cause, source, family, publisher, read, unread, done, n, documents, edition }}` for every State of the reference and of a profile of the layer, sorted. `profiles`: `aip.sources.load()`; `references`: the `states` of `source_references.json`."""
    by_zone = {}
    for sid in sorted(profiles):
        p = profiles[sid]
        if set(p.get('contents', ())) & set(CONTENTS):
            by_zone.setdefault(p['zone'], []).append(p)
    out = {}
    for zone in sorted(set(by_zone) | set(references)):
        ref = references.get(zone)
        ref = ref if isinstance(ref, dict) else None      # a line of the table that is not a table is no line
        ref_secs, documents = reference_sections(ref)
        raw = (ref or {}).get('editions')
        editions = sorted(e for e in raw if isinstance(e, str)) if isinstance(raw, list) else []
        row = {'source': None, 'family': None, 'publisher': None, 'edition': editions[-1] if editions else None, 'documents': documents, 'referenced': bool(ref_secs), 'reads': None}
        mine = by_zone.get(zone, [])
        if not mine and not ref_secs:      # nothing to read and no reader: no line
            continue
        if not mine:
            out[zone] = {**row, 'state': 'to-do', 'cause': 'reader-to-write', 'read': [], 'unread': list(ref_secs), 'done': 0, 'n': len(ref_secs)}
            continue
        first = mine[0]
        row.update(source=first['id'], family=first['reader'], publisher=first['publisher'], reads='dataset' if any(p['reader'] in DATASET_FAMILIES for p in mine) else 'sections')
        described = [s for s in (sections_read(p) for p in mine) if s]
        read = tuple(s for s in SECTIONS if any(s in d for d in described))
        if not described:
            out[zone] = {**row, 'state': 'to-resume', 'cause': 'reader-undescribed', 'read': [], 'unread': [], 'done': None, 'n': None}
        else:
            universe = tuple(s for s in SECTIONS if s in ref_secs or s in read)
            unread = tuple(s for s in universe if s not in read)
            gaps = gaps_of(mine)      # « up to date » = every known section read AND no declared gap
            state, cause = ('to-resume', 'sections-unread') if unread else ('to-resume', 'gap-declared') if gaps else ('up-to-date', 'all-read')
            out[zone] = {**row, 'state': state, 'cause': cause, 'read': list(read), 'unread': list(unread), 'done': len(read), 'n': len(universe), **({'gaps': gaps} if gaps else {})}
    return out


def derive_procedures(registry, references):
    """The same for the layer « Procédures »: `{State: line}` from the REGISTER of the procedure readers (`proc_readers.READERS`: a list of entries with `zones`, `kinds`, `reader`) and the `states` of the table of the references (their `procedures`: the COUNTS of the charts that the atlas has retained, by kind). `n` = the kinds that the reference has for the State OR that its reader is PROVED to read (a kind is proved only by a case on invented pages: K797); `done` = those that the reader reads.

    A State with a reader that is proved to read some kinds: `up-to-date` when it reads every kind of the list that the State has, `to-resume` when one is not read (`kinds-unread`). A State with a reader of which no kind is proved: `to-resume`, degree « — » (`kinds-unproved`). A State with no reader is `to-do` (`reader-to-write`) when the register DECLARES it without a reader (even with no chart) or when the reference has at least one chart of a kind for it; a State that is in neither has no line (« no source »). `referenced` says whether the reference has charts of procedures for the State (the reference is what the user RETAINED, not what the publisher publishes). Only public facts: codes, kinds, counts, the id of the entry of the register."""
    entries = [e for e in registry if isinstance(e, dict)]
    zones_of = lambda e: tuple(z for z in e['zones'] if isinstance(z, str)) if isinstance(e.get('zones'), (tuple, list)) else ()
    kinds_of = lambda e: tuple(k for k in e['kinds'] if isinstance(k, str)) if isinstance(e.get('kinds'), (tuple, list)) else ()
    zones = set(z for e in entries for z in zones_of(e))
    refs = {}
    for z, line in (references or {}).items():
        counts = line.get('procedures') if isinstance(line, dict) else None
        if isinstance(counts, dict):
            kept = {k: v for k, v in counts.items() if k in PROC_KINDS and type(v) is int and v >= 1}
            if kept:
                refs[z] = kept
    out = {}
    for zone in sorted(zones | set(refs)):
        readers = [e for e in entries if e.get('reader') is not None and zone in zones_of(e)]
        declared_none = any(e.get('reader') is None and zone in zones_of(e) for e in entries)
        counts = refs.get(zone, {})
        ref_kinds = tuple(k for k in PROC_KINDS if k in counts)
        row = {'source': None, 'family': None, 'publisher': None, 'edition': None, 'documents': sum(counts.values()), 'referenced': bool(ref_kinds), 'reads': 'kinds' if readers else None}
        if not readers:
            if declared_none or ref_kinds:
                out[zone] = {**row, 'state': 'to-do', 'cause': 'reader-to-write', 'read': [], 'unread': list(ref_kinds), 'done': 0, 'n': len(ref_kinds)}
            continue
        row.update(source=readers[0].get('id'), family=readers[0].get('reader'))
        # a reader whose table prints no position (`positions: annex`) reads its kinds only with the reader of that annex: without it they are claimed and not read (« started »)
        whole = lambda e: e.get('positions') != 'annex' or bool(e.get('annex'))
        claimed = tuple(k for k in PROC_KINDS if any(k in kinds_of(e) for e in readers))
        read = tuple(k for k in PROC_KINDS if any(k in kinds_of(e) and whole(e) for e in readers))
        if not claimed:
            out[zone] = {**row, 'state': 'to-resume', 'cause': 'kinds-unproved', 'read': [], 'unread': [], 'done': None, 'n': None}
            continue
        universe = tuple(k for k in PROC_KINDS if k in ref_kinds or k in claimed)
        unread = tuple(k for k in universe if k not in read)
        out[zone] = {**row, 'state': 'to-resume' if unread else 'up-to-date', 'cause': 'kinds-unread' if unread else 'all-read', 'read': list(read), 'unread': list(unread), 'done': len(read), 'n': len(universe)}
    return out


def derive_spaces(register, kind, references, others=()):
    """The layers « Spaces » (`kind` = 'airspace') and « P R D zones » ('prd') of the progress of the readers (SOG-0782 (c)): `{State: line}` from the register of the OFFICIAL readers of spaces (`space_register.READERS`: a list of
    `{ id, zones, reader, publisher, proofs: { kind: case } }`) and the `states` of the table of the references. The owed kinds are the same for every State (`scope_rows.SPACE_OWED`): a CAPACITY of the reader, proved by a case on
    invented data, never the claim that the State publishes such a space; the counted kinds (`SPACE_COUNTED`: UIR, free route; TRA, TSA, MOA, W, A) enter the degree when a case proves them and are never missing. A State with a reader
    that proves a kind of the type: `up-to-date` when every owed kind is proved, else `to-resume` (`kinds-unread`). No reader of the type: `to-do` (`reader-to-write`) when the State is KNOWN, no line otherwise (no source). A State is known when it is in the table of the references
    (the atlas retains a document of it) or has an official reader of ANY type (a space reader of the register, or a State of `others`: a reader of the airways or of the procedures): every AIP has an ENR 2 and an ENR 5, it is its structure."""
    import scope_rows
    owed, counted = scope_rows.SPACE_OWED[kind], scope_rows.SPACE_COUNTED[kind]
    order = owed + counted
    entries = [e for e in register if isinstance(e, dict)]
    zones_of = lambda e: tuple(z for z in e['zones'] if isinstance(z, str)) if isinstance(e.get('zones'), (tuple, list)) else ()
    proofs_of = lambda e: e['proofs'] if isinstance(e.get('proofs'), dict) else {}
    referenced = {z for z, line in (references or {}).items() if isinstance(z, str) and isinstance(line, dict)}
    known = referenced | {z for e in entries if proofs_of(e) for z in zones_of(e)} | {z for z in others if isinstance(z, str)}
    out = {}
    for zone in sorted(known):
        readers = [e for e in entries if zone in zones_of(e) and any(k in proofs_of(e) for k in order)]
        row = {'source': None, 'family': None, 'publisher': None, 'edition': None, 'documents': 0, 'referenced': zone in referenced, 'reads': 'sorts' if readers else None}
        if not readers:
            out[zone] = {**row, 'state': 'to-do', 'cause': 'reader-to-write', 'read': [], 'unread': list(owed), 'done': 0, 'n': len(owed)}
            continue
        row.update(source=readers[0].get('id'), family=readers[0].get('reader'), publisher=readers[0].get('publisher'))
        proven = {k for e in readers for k in proofs_of(e) if k in order}
        universe = owed + tuple(k for k in counted if k in proven)
        read = [k for k in universe if k in proven]
        unread = [k for k in universe if k not in proven]
        out[zone] = {**row, 'state': 'to-resume' if unread else 'up-to-date', 'cause': 'kinds-unread' if unread else 'all-read', 'read': read, 'unread': unread, 'done': len(read), 'n': len(universe)}
    return out


def derive_charts(register, kind):
    """The layers « Ground » (`kind` = 'ground'), « VAC » ('vac') and « VACH » ('vach') of the progress of the readers (SOG-0836): `{State: line}` from the register of the OFFICIAL readers of these types (`chart_register.READERS[kind]`: a list of
    `{ id, zones, reader, publisher, proofs: { sort: case } }`). The same rules as `derive_spaces` for the sorts: the owed ones (`chart_register.OWED`) are a CAPACITY of the reader proved by a case on invented data; a counted one (`COUNTED`) enters the
    degree when a case proves it and is not missing as long as an owed sort is unread; once every owed sort is proved it is owed too (SOG-0836, 6 Dec 2026: a State is finished only when EVERY section has its case). A State has a line ONLY when the register names it: a reader with at least one proved sort (`up-to-date` when every section, owed and counted, is proved, else `to-resume`, cause `kinds-unread`), or an entry
    DECLARED without proof (`proofs` empty: a source of the type is attested and no reader is proved: `to-do`, cause `reader-to-write`). A State that the register does not name has NO line (the type is not in its entry): the repository does not say that it
    publishes none, it says nothing. Public only: codes, sorts, the identifier of the reader, the publisher."""
    import chart_register
    owed, counted = chart_register.OWED[kind], chart_register.COUNTED[kind]
    order = owed + counted
    entries = [e for e in (register or ()) if isinstance(e, dict)]
    zones_of = lambda e: tuple(z for z in e['zones'] if isinstance(z, str)) if isinstance(e.get('zones'), (tuple, list)) else ()
    proofs_of = lambda e: {k: v for k, v in e['proofs'].items() if k in order and isinstance(v, str)} if isinstance(e.get('proofs'), dict) else {}
    out = {}
    for zone in sorted({z for e in entries for z in zones_of(e)}):
        mine = [e for e in entries if zone in zones_of(e)]
        readers = [e for e in mine if proofs_of(e)]
        row = {'source': None, 'family': None, 'publisher': mine[0].get('publisher') if isinstance(mine[0].get('publisher'), str) else None, 'edition': None, 'documents': 0, 'referenced': False, 'reads': 'sorts' if readers else None}
        if not readers:
            out[zone] = {**row, 'state': 'to-do', 'cause': 'reader-to-write', 'read': [], 'unread': list(owed), 'done': 0, 'n': len(owed)}
            continue
        row.update(source=readers[0].get('id'), family=readers[0].get('reader'), publisher=readers[0].get('publisher'))
        proven = {k for e in readers for k in proofs_of(e)}
        universe = owed + (counted if all(k in proven for k in owed) else tuple(k for k in counted if k in proven))
        read = [k for k in universe if k in proven]
        unread = [k for k in universe if k not in proven]
        out[zone] = {**row, 'state': 'to-resume' if unread else 'up-to-date', 'cause': 'kinds-unread' if unread else 'all-read', 'read': read, 'unread': unread, 'done': len(read), 'n': len(universe)}
    return out
