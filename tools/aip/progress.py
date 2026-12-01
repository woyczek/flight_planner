"""The PROGRESS of the readers by State, for the layer « Voies et points » (SOG-0754, lot 1, 1 Dec 2026: the decision of the ergonomist on the word of the user, « l'avancement des lecteurs »).

A PURE function: the profiles of `frame/aerodb/sources/` and the table of the public references `frame/aerodb/source_references.json` in, a state, a degree and a cause per State out. Nothing is read from the workstation (that is `base/scope`, a different question: « what is read on this poste »), nothing is guessed: a state exists only if one of the two files PROVES it.

The CLOSED list of sections of the layer (`SECTIONS`, written once, the same for every State): ENR 3.1, 3.2, 3.3 and 4.4. For a State, `n` is the number of sections of that list that the reference has for it OR that its reader reads (a reader that reads a section that the atlas has not retained, as the merged ENR 3.2 of the Netherlands, counts it), `done` the number that its reader reads.

What a reader reads is declared by its profile: the names of its `members` (a package or a set of documents: `EH-ENR 4.4-en-GB.html` is the ENR 4.4) and `layout.parts` (`['3.2']`), a section of the list nowhere else. A reader of an AIXM DATASET (the families `sia`, AIXM 4.5, and `aixm5`, AIXM 5.1: SIA, NATS, ENAIRE) reads a dataset and not sections: it gives every route segment (conventional, RNAV, other) and every designated point of the State, so it counts for the four sections, and the line says `reads: 'dataset'` (a card says « dataset AIXM of the publisher », never « read: ENR 3.1… »). That comes from the family that the profile already names, with no field of its own.

The states (closed): `up-to-date` (a reader reads every section of the State), `to-resume` (a reader exists and a section is not read, or its degree cannot be said), `to-do` (the State is in the reference and no profile reads it), and `no-source` (the State is in neither file: it is never written, it is the ABSENCE of a line). The causes (closed codes): `all-read`, `sections-unread`, `reader-to-write`, `reader-undescribed` (a profile that says neither `members` nor `layout.parts`, and is not a dataset family: its degree is « — »). A State that a profile reads and that the reference does not have keeps its state (`referenced: false`: said on the card, a debt of the reference, listed by the generator).

Only public facts leave this module: codes of States and of sections, counts, the family of the reader (its identifier), the publisher of the profile and the date of the edition (the day of the PUBLISHER, never a day of deposit).
"""
import re

SECTIONS = ('ENR 3.1', 'ENR 3.2', 'ENR 3.3', 'ENR 4.4')
LAYER = 'routes-points'
CONTENTS = ('airways', 'points')      # a profile belongs to this layer when it gives routes or points
STATES = ('up-to-date', 'to-resume', 'to-do')
CAUSES = ('all-read', 'sections-unread', 'reader-to-write', 'reader-undescribed')
DATASET_FAMILIES = ('sia', 'aixm5')      # the readers of an AIXM dataset: every route segment and every designated point of the State, no filter on the class or the level (cases K104 and K113 give the segments in and the segments out)
_SECTION = re.compile(r'ENR[ _.-]?(3)[ _.-]?([1-3])(?![0-9])|ENR[ _.-]?(4)[ _.-]?(4)(?![0-9])', re.I)
_PART = re.compile(r'(3\.[1-3]|4\.4)\Z')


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
        row = {'source': None, 'family': None, 'publisher': None, 'edition': editions[-1] if editions else None, 'documents': documents, 'referenced': ref is not None, 'reads': None}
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
            out[zone] = {**row, 'state': 'to-resume' if unread else 'up-to-date', 'cause': 'sections-unread' if unread else 'all-read', 'read': list(read), 'unread': list(unread), 'done': len(read), 'n': len(universe)}
    return out
