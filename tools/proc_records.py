"""Des lignes lues aux procédures du schéma commun d'aerodb (frame/aerodb/SPEC.md § 5 quinquies) : tronçons → points → fiches, et le passage commun à tous les lecteurs (V3 § 10.29 (b)).

`records` (une table du SIA) et `records_uk_app` (une table des dispositions étrangères, EAD et OCR) construisent les fiches : identifiant, points, phase (approche interrompue), seuil de piste d'une
approche ILS (`with_threshold`), source ; puis proc_geometry.review les contrôle (un doute se marque, rien n'est retiré). `build_pdf_dir` lit TOUS les PDF d'un terrain (toutes les pages de tous
les documents : les listes de coordonnées d'un autre document complètent les points, le type lu à une page passe à la suivante, les noms coupés se confirment d'une page à l'autre) puis la géométrie
juge les fiches complétées. `stats_of` compte la lecture. Bibliothèque standard seulement.
"""
import os
import re
import sys
from datetime import datetime, timezone

import proc_arc
import proc_geometry as G
import proc_serial_read
from proc_layouts import amdt_date,BY_NAME, detect_layout, ei_names, fingerprint, KNOWN_FINGERPRINTS, page_date, PARSERS, read_page
from proc_pdf import PdfTimeout, waypoint_coords

UNRELIABLE = 'lecture non fiable, refusée'      # the page code « refused »: the whole page, or a route that its reader recognised and did not return
MAX_REFUSED, MAX_REFUSED_NAME = 128, 64         # the bounds of `refused` (SPEC § 5 octies)
MAX_NOTES, MAX_NOTE, NOTE_END = 40, 200, 40     # what one page may leave in the file of its aerodrome: lines of one list, characters of one line, those kept at its end
# What a record publishes of the `chart_data` of its table (SPEC § 5 octies): a CLOSED list of the facts that were read, never a row or a passage of the page (an AIP may be for
# personal use only: publishing its rows would publish the document again). True: a number, a yes or no, a word or a cell of at most MAX_FACT characters, or a list of them. A
# dict: the keys kept inside that value, or inside each item of that list. What is not named here is not published; the reading of the reader keeps it.
MAX_FACT = 64
_VERTICAL = dict.fromkeys(('angle', 'tch', 'tchUnit', 'published', 'continuation', 'signedVpaInterpreted'), True)
_CELL = {**dict.fromkeys(('seq', 'publishedAltitude', 'publishedSpeed', 'publishedVariation', 'magneticVariation'), True), 'vpaTch': _VERTICAL}
_CODING = {'codingCells': _CELL}
CHART_FACTS = {'scope': True, 'runway_binding': True, 'unsigned_speed_points': True, 'uncodedFinal': dict.fromkeys(('betweenSegments', 'geometryRead'), True), **_CODING,
               'initialCoding': _CODING, 'missedCoding': _CODING, 'radar_condition_printed': True, 'operating_conditions_printed': True}      # the two last: a chart prints a condition (true or absent)


def _fact(value):
    return value is None or isinstance(value, (bool, int, float)) or isinstance(value, str) and len(value) <= MAX_FACT


def chart_facts(data, allowed, left, path=''):
    """`data` reduced to what `allowed` names (CHART_FACTS); the name of every key left out, or whose value is not of the allowed kind, is added to `left`."""
    kept = {}
    for key, value in data.items():
        rule, name = allowed.get(key), f'{path}{key}'
        if rule is True and (_fact(value) or isinstance(value, list) and all(map(_fact, value))):
            kept[key] = value
        elif isinstance(rule, dict) and value is None:
            kept[key] = None
        elif isinstance(rule, dict) and isinstance(value, dict):
            kept[key] = chart_facts(value, rule, left, name + '.')
        elif isinstance(rule, dict) and isinstance(value, list) and all(isinstance(x, dict) for x in value):
            kept[key] = [chart_facts(x, rule, left, name + '.') for x in value]
        else:
            left.add(name)
    return kept


def records_uk_app(icao, parsed, source, cycle, at=None, state='UK', layout=None, left=None):
    """Procédures du schéma commun d'une page UK « Instrument Approach Procedure Coding Tables » ; statut « check », source ead-basic/UK. Le cap vrai imprimé est gardé (`trk`) :
    proc_geometry.review contrôle ensuite la procédure construite, à la tolérance du cap vrai ; une procédure qui échoue est GARDÉE, statut « doubt » et le code « geometry » (jamais
    écartée : la table n'est pas perdue pour une procédure). `layout` : la disposition de la page (proc_layouts.LAYOUTS) ; sa tolérance sert de repli à un tronçon qui n'imprime qu'une
    distance, et si elle exige les positions (`positions: required`, la carte belge) un point resté sans position après les listes des autres documents est un doute « unresolved ».
    Of the `chart_data` of a table the record publishes the facts of CHART_FACTS alone; `left`, a set given by the caller, receives the names of the keys left out."""
    entry = BY_NAME.get(layout)
    basis, positions = (entry.tolerances, entry.positions) if entry else (None, G.DEFERRED)
    out, warnings = [], list(parsed['warnings'])
    for t in parsed['tables']:
        pts, missed = [], False
        for lg in t['legs']:
            p = {'seq': len(pts) + 1, 'id': lg['id'], 'lat': lg['lat'], 'lon': lg['lon'], 'alt': lg['alt'], 'leg': lg['leg']}
            if lg.get('vpa') is not None:
                p['vpa'] = lg['vpa']
            if lg['kt']:
                p['kt'] = lg['kt']
            if lg['crs'] is not None:
                p['crs'] = lg['crs']
            if lg.get('true') is not None:
                p['trk'] = lg['true']
            if lg.get('nm') is not None:
                p['nm'] = lg['nm']
            if lg.get('turn'):
                p['turn'] = lg['turn']
            if lg.get('coords_from'):
                p['coords_from'] = lg['coords_from']
            if lg['over']:
                p['over'] = True
            if lg.get('phase') == 'missed':
                missed = True
            for key in ('gap', 'speed'):
                if lg.get(key) is not None:
                    p[key] = lg[key]
            if missed:
                p['phase'] = 'missed'
            if re.fullmatch(r'RW\d{2}[LRC]?', lg['id'] or '') or 'MAPt' in lg['remark']:
                missed = True
            pts.append(p)
        if positions != G.REQUIRED and any(p['lat'] is None and p['id'] is not None for p in pts):             # un tronçon sans point (CA, VA… : id None) n'a rien à résoudre
            warnings.append(f'{t["title"][:60]}: coordonnées absentes de la page, à résoudre par aerodb (base des points)')
        name = t['name']
        rw = f'RW{t["runways"][0]}' if len(t['runways']) == 1 else 'RWALL'
        norm = lambda v: re.sub(r'[\s-]+', '', (v or '').upper())
        kind = t.get('kind', 'APP')
        out.append({'id': '.'.join([icao, kind, norm(name), rw] + ([norm(t['transition'])] if t['transition'] else [])), 'icao': icao, 'kind': kind, 'name': name,
                    'runways': t['runways'], 'transition': t['transition'], 'points': pts,
                    'source': {'kind': 'ead-basic', 'ref': f'ead-basic/{state}/{source}', 'file': os.path.basename(str(source)), 'cycle': cycle, 'at': at}, 'status': 'check'})
        if t.get('partial'):
            out[-1]['partial'] = t['partial']
        facts = chart_facts(t.get('chart_data') or {}, CHART_FACTS, set() if left is None else left)
        if facts:
            out[-1]['chart_data'] = facts
        warnings += G.review(out[-1], positions, basis)
        if 'cells' in ((t.get('partial') or {}).get('unread') or ()):       # a cell printed in this table was not turned into a value: this record, and it alone, is in doubt
            line = G.mark(out[-1], 'unread', 'valeurs de la table non lues')
            warnings += [line] if line else []
    return out, warnings


def refused_of(parsed):
    """The number of routes that a reader names in `refused` (recognised on the page, not returned); 0 when the key is absent. The bounds of SPEC § 5 octies: a list of at
    most MAX_REFUSED names, each of 1 to MAX_REFUSED_NAME characters, white space reduced to single spaces, nothing unprintable. Beyond them the page is refused
    (ValueError): the list is never cut."""
    names = parsed.get('refused', [])
    if not (isinstance(names, list) and len(names) <= MAX_REFUSED
            and all(isinstance(x, str) and 1 <= len(x) <= MAX_REFUSED_NAME and x.isprintable() and x == ' '.join(x.split()) for x in names)):
        raise ValueError('refused names out of bounds')
    return len(names)


def bounded(lines):
    """What the file of the aerodrome keeps of the lines of one page: a reader quotes rows of the page, as many and as long as the page prints them. At most MAX_NOTES lines, then
    one that counts the others; a line longer than MAX_NOTE characters is cut in its middle, so that its beginning and its end stay."""
    kept = [x if len(x) <= MAX_NOTE else f'{x[:MAX_NOTE - NOTE_END - 1]}…{x[-NOTE_END:]}' for x in lines[:MAX_NOTES]]
    return kept + ([f'autres lignes de cette page non gardées : {len(lines) - MAX_NOTES}'] if len(lines) > MAX_NOTES else [])


TRACK_CODE = 'point-track'      # partial.read: the record holds a track with at least one point read, every leg read or marked `gap`, between published positions (SOG-0822)
# The CLOSED list of the forms that may take it (SPEC § 5 octies): the coding tables of the eAIP of the SIA without a final (`sia-initial`) or with « See chart » (`sia-iac-gap`), the French final
# axis with a published FAF, the Irish record completed from the final fixes joined to its coded legs (`ie-completed`), and these layouts of proc_layouts. A form that is not here never takes it,
# whatever its labels say: a new reader enters this list and SPEC only once its positions and its legs have been examined.
TRACK_FORMS = frozenset({'sia-initial', 'sia-iac-gap', 'fr-published-axis', 'ie-completed', 'uk-coding', 'se-coding', 'it-app', 'ils-segments-annex', 'named-rnp-annex', 'rnp-metric'})
# the point of the runway must be among the points: after « See chart » it is the published point where the track ends; the two annex readers do not set the missed approach apart
RUNWAY_ENDED = frozenset({'sia-iac-gap', 'named-rnp-annex', 'rnp-metric'})


def mark_track(record, form, added=()):
    """Adds TRACK_CODE to `partial.read` of a record of a form of TRACK_FORMS that holds a track: the points outside the missed approach, without those that are `off_track` (a computed
    position), at least two of them, AT LEAST ONE OF THEM READ on the coding page, not added by the builder (a page « See chart » whose points are all added has none), `path` not in
    `partial.unread`; and a leg of the track carries `gap` exactly when it touches a point that the builder added (`synthetic`, or one of
    `added`) or passes over a point left off: nothing else may be unread, and none of those may pass for read. No code either when a point left off ends the track with no added point after
    the last coded one. For a form of RUNWAY_ENDED, the point of the runway of the record among its points. Another form or record is left as it is. It is called where a record is built, on
    that record alone: the installer and the optical reading add the label to nothing. `partial` is replaced, never changed in place (a table may share it)."""
    part, points = record.get('partial'), record.get('points') or []
    if form not in TRACK_FORMS or not part or 'path' in (part.get('unread') or ()):
        return
    if form in RUNWAY_ENDED and not {p['id'] for p in points} & {'RW' + r for r in record['runways']}:
        return

    def is_added(point):
        return bool(point.get('synthetic')) or any(point is other for other in added)
    track, left = [], False      # left: a point left off the track follows the last point of the track
    for point in points:
        if point.get('phase') == 'missed':
            continue
        if point.get('off_track'):
            left = True
            continue
        if track and bool(point.get('gap')) != (left or is_added(track[-1]) or is_added(point)):
            return
        track.append(point)
        left = False
    if len(track) >= 2 and not all(map(is_added, track)) and not (left and not is_added(track[-1])):
        record['partial'] = {**part, 'read': [*(part.get('read') or ()), TRACK_CODE]}


def build_pdf_dir(icao, pdfs, rows_of, cycle, cells_of=None, say=None):
    """Fichier d'un terrain d'après des PDF d'AIP déjà téléchargés à la main ou par la sonde EAD (dossier de PDF) : CHAQUE page de chaque PDF passe par la détection de disposition
    (le tableau de codage est souvent à la page 2 ou plus, la première étant une carte) ; une disposition connue est lue, une inconnue est signalée (rien de deviné) ; chaque
    table est contrôlée par la géométrie (caps et coordonnées). Les points sans coordonnées sont complétés par les listes de coordonnées de TOUS les PDF du terrain
    (`waypoint_coords`, marque `coords_from: 'liste'`) AVANT le contrôle géométrique, qui juge donc la procédure complétée.
    `pdfs` : noms ; `rows_of(nom)` : liste des pages, chacune une liste de lignes (une liste de chaînes = ancien contrat, première page seulement).
    `cells_of(nom, page depuis 0)` : les caractères d'une page (proc_serial_read.reader), pour la disposition `serial-inline` seule, dont le tableau se lit dans les cellules
    et les positions dans les tables de coordonnées (proc_point_table) du terrain, jamais dans la liste libre ; sans lui, ses pages sont dites non lues.
    What the caller does with a reading (SPEC § 5 octies): a reader that refuses a page (ValueError) refuses that page alone; a route that it names in `refused` leaves the
    page not counted as read; `cells` in the `partial.unread` of a table puts its record in doubt; a layout with `own_positions` never takes a point from the free list.
    `say(line)` is the journal of the caller (stderr without it): it is told once which keys of `chart_data` were not published."""
    procs, warnings, formats, left = [], [], [], set()
    pages_of, failed = {}, {}
    for f in sorted(pdfs):
        try:
            got = rows_of(f)
        except PdfTimeout as e:                      # lecture abandonnée (délai, document illisible) : le fichier est signalé, l'outil continue
            failed[f] = str(e)
            got = []
        pages_of[f] = [list(got)] if got and isinstance(got[0], str) else [list(x) for x in got]
        if not pages_of[f]:
            pages_of[f] = [[]]
    coords, ei_known = {}, {}
    for f in sorted(pdfs):
        for rows in pages_of[f]:
            for k, v in waypoint_coords(rows).items():
                coords.setdefault(k, v)
            if detect_layout(rows) == 'ei-coding':        # les noms coupés par la couche de texte se confirment d'une page à l'autre du terrain (mêmes coordonnées, même nom entier)
                for k, v in ei_names(rows).items():
                    ei_known.setdefault(k, set()).update(v)
    serial = any(detect_layout(rows) == 'serial-inline' for pages in pages_of.values() for rows in pages)
    listed, listed_warnings, listed_pages = proc_serial_read.positions(pages_of) if serial else ({}, [], {})
    warnings += listed_warnings
    for f in sorted(pdfs):
        known = 0
        last_kind = None                      # type de procédure lu à la page précédente du document (le mot STAR / SID n'est parfois imprimé qu'à la première page)
        for n, rows in enumerate(pages_of[f], 1):
            layout = detect_layout(rows)
            if layout not in PARSERS:
                continue
            known += 1
            fp = fingerprint(rows)
            try:
                if layout == 'serial-inline':
                    parsed = proc_serial_read.read(rows, cells_of, f, n - 1, last_kind)
                else:
                    parsed = read_page(layout, rows, kind_hint=last_kind, known=ei_known)   # l'analyseur de la disposition (proc_layouts.LAYOUTS) ; le type et les noms confirmés viennent des pages déjà lues
                refused = refused_of(parsed)
            except ValueError:                      # a reader refuses only by ValueError: this page alone is refused; the text of the exception goes nowhere
                formats.append({'file': f, 'page': n, 'layout': layout, 'fingerprint': fp, 'ok': False, 'reason': 'refused', 'problems': [UNRELIABLE]})
                warnings.append(f'{f} p.{n}: NON lue, {UNRELIABLE}')
                continue
            if layout == 'se-coding':
                headings = ' '.join(pages_of[f][0][:20])
                source_runways = sorted(set(re.findall(r'\b(?:SID|STAR)\s+RWY\s+(\d{2}[LRC]?)\b', headings)))
                for table in parsed['tables']:
                    if not table['runways'] and source_runways:
                        table['runways'] = source_runways
                        table.setdefault('chart_data', {})['runway_binding'] = 'same-document chart header'
                    elif not table['runways']:
                        table.setdefault('partial', {}).setdefault('unread', []).append('runway-binding')
            kinds_read = {t.get('kind') for t in parsed['tables']}
            if len(kinds_read) == 1 and None not in kinds_read:
                last_kind = kinds_read.pop()
            source_list = listed if layout == 'serial-inline' else {} if BY_NAME[layout].own_positions else coords
            for t in parsed['tables']:
                for lg in t['legs']:
                    if lg.get('lat') is None and lg['id'] in source_list:
                        lg['lat'], lg['lon'] = source_list[lg['id']]
                        lg['coords_from'] = 'liste'
            recs, w = records_uk_app(icao, parsed, f, cycle, page_date(rows), icao[:2], layout, left)
            for record in recs:
                mark_track(record, layout)
            own = len(parsed['warnings'])         # the lines of the reader come first in `w`, those of the builder follow
            lacking = [f'routes reconnues non rendues : {refused} ({UNRELIABLE})'] if refused else []
            w += lacking
            ok = bool(recs) and len(recs) == len(parsed['tables']) and not refused and not any('NON retenue' in x for x in w)
            problems = lacking + bounded([x for x in w if 'NON retenue' in x]) + ([] if recs or refused else ['aucune table lue'])
            if fp not in KNOWN_FINGERPRINTS[layout]:
                problems.append(f'info: en-tête inconnu (empreinte {fp}): format changé depuis les pages vues ?')
            formats.append({'file': f, 'page': n, 'layout': layout, 'fingerprint': fp, 'ok': ok, 'problems': problems, **({} if ok else {'reason': page_reason(problems)})})
            procs += recs
            warnings += [f'{f} p.{n}: {x}' for x in bounded(w[:own]) + w[own:]]
        if f in failed:
            formats.append({'file': f, 'pages': 0, 'layout': None, 'fingerprint': None, 'ok': False, 'reason': 'timeout', 'problems': [failed[f]]})
            warnings.append(f'{f}: NON lu, {failed[f]}')
            continue
        if not known and f in listed_pages:      # un document de coordonnées dont les points ont servi : ses pages lues sont dites lues ; une autre page qui porte une table ne l'est pas
            formats += [{'file': f, 'page': n, 'layout': 'point-list', 'fingerprint': fingerprint(pages_of[f][n - 1]), 'ok': True, 'problems': []} for n in listed_pages[f]]
            for n, rows in enumerate(pages_of[f], 1):
                if n not in listed_pages[f] and has_table_header(rows):
                    formats.append({'file': f, 'page': n, 'layout': None, 'fingerprint': fingerprint(rows), 'ok': False, 'reason': 'layout', 'problems': ['disposition non reconnue']})
                    warnings.append(f'{f} p.{n}: NON lue, disposition non reconnue')
            continue
        if not known:
            most = max(len(r) for r in pages_of[f])
            drawn = most < 8 or not any(has_table_header(r) for r in pages_of[f])           # « no-table » : une carte ; « layout » : du texte et un en-tête de table que personne ne reconnaît
            first = pages_of[f][0]
            formats.append({'file': f, 'pages': len(pages_of[f]), 'layout': detect_layout(first), 'fingerprint': fingerprint(first), 'ok': False, 'reason': 'no-table' if drawn else 'layout',
                            'problems': ['disposition non reconnue' + (' (très peu de texte ou aucun en-tête de table de codage: carte sans table, tableau dessiné en vecteurs ou image ? ' + str(most) + ' ligne(s))' if drawn else '')]})
            warnings.append(f'{f}: {len(pages_of[f])} page(s) NON lue(s), disposition non reconnue' + (' (carte sans table: aucun en-tête de table de codage lisible)' if drawn else ''))
    if left:
        line = f'chart_data, clés non publiées : {", ".join(sorted(left))}'[:1000]
        say(line) if say else print(line, file=sys.stderr)
    doc = {'schema': 1, 'icao': icao, 'cycle': cycle, 'updated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'procedures': procs, 'formats': formats,
           'warnings': warnings, 'notice': ead_notice(icao)}
    if icao.startswith('EI'):
        import proc_ie_iac
        for file, pages in pages_of.items():
            for n, rows in enumerate(pages, 1):
                proc_ie_iac.enrich(doc, rows, file, cycle, n, ei_known)
    return doc


def ead_notice(icao):
    """Mention portée par tout fichier de procédures issu d'EAD Basic (décision de l'utilisateur, 28 octobre 2026 ; EAD_BASIC.md § 1) : EAD Basic
    n'est pas relié à la base opérationnelle d'EAD et ses informations « shall not be used for operational purposes »."""
    return (f'Source : AIP de l\'État ({icao[:2]}) via EAD Basic (EUROCONTROL) ; données NON OPÉRATIONNELLES (« shall not be used for operational '
            'purposes ») : à vérifier, pour la simulation seulement, jamais pour la navigation.')


# ---------------------------------------------------------------------------------------------------------- schéma commun
def _id_of(icao, kind, name, runways, trans):
    norm = lambda v: re.sub(r'[^A-Z0-9]+', '', (v or '').upper())      # « INA RNAV (GNSS) RWY 14R » → INARNAVGNSSRWY14R
    rw = f'RW{runways[0]}' if len(runways) == 1 else 'RWALL'
    return '.'.join([icao, kind, norm(name) or 'NONAME', rw] + ([norm(trans)] if norm(trans) else []))


def _points(icao, legs, coords, warnings, missed_after=None):
    pts, seen_rw = [], False
    missing = []
    # l'approche interrompue commence après le point de piste (RWnn) ; sans lui dans la table, après le tronçon qui porte l'angle vertical (le seuil : « -3.0° / 50 »), avertissement
    by_angle = bool(missed_after) and not any(re.fullmatch(r'RW\d{2}[LRC]?', l['id'] or '') for l in legs) and any(l.get('vpa') is not None for l in legs)         and not any(l.get('phase') for l in legs)
    if by_angle:
        warnings.append('point de piste (RWnn) absent de la table: approche interrompue repérée après le tronçon qui porte l\'angle vertical')
    for leg in legs:
        arcs = []
        c = coords.get(leg['id']) if leg['id'] else None        # un tronçon sans point (CA, FM…) : id, lat et lon null, jamais un point inventé
        if c is None and leg.get('pos'):
            c = leg['pos']                                      # le FAF d'une approche ILS porte sa position (pages DATA), il n'a pas de nom dans les listes
        if leg['id'] and not c and leg['id'] not in missing:
            missing.append(leg['id'])
        p = {'seq': len(pts) + 1, 'id': leg['id'], 'lat': c[0] if c else None, 'lon': c[1] if c else None,
             'alt': leg['alt'], 'leg': leg['leg']}
        for k in ('turn', 'crs', 'nm', 'kt', 'rnp', 'vpa', 'center', 'radius'):
            if leg.get(k) is not None:
                p[k] = leg[k]
        if leg.get('leg') == 'RF' and leg.get('center'):           # SOG-0248 : la branche en arc est DÉVELOPPÉE en points (proc_arc), du point précédent au point de fin, autour du centre, dans le sens du virage
            before = next((x for x in reversed(pts) if x.get('lat') is not None), None)
            ctr = coords.get(leg['center'])
            res = proc_arc.develop(ctr, (before['lat'], before['lon']) if before and pts and pts[-1] is before else None, c, leg.get('turn'), leg.get('radius'), leg.get('nm'))
            if res:
                arcs = [{'id': None, 'lat': round(lat, 6), 'lon': round(lon, 6), 'alt': None, 'leg': 'RF', 'arc': True} for lat, lon in res['points']]
                if res['gaps']:
                    p['arcGaps'] = res['gaps']
        if leg['over']:
            p['over'] = True
        if leg.get('synthetic'):
            p['synthetic'] = leg['synthetic']        # point que la table n'imprime pas (le seuil d'une approche ILS), ajouté d'après la page AD 2.12
        if seen_rw or leg.get('phase'):
            p['phase'] = 'missed'
        for a in arcs:                                         # les points de l'arc suivent la phase du tronçon qu'ils dessinent (approche interrompue comprise), puis le point de fin
            if p.get('phase'):
                a['phase'] = p['phase']
            a['seq'] = len(pts) + 1
            pts.append(a)
        p['seq'] = len(pts) + 1
        if leg.get('gap'):
            p['gap'] = True        # la table ne code pas ce qui sépare ce tronçon du précédent (page ILS, « See chart »)
        if missed_after and (re.fullmatch(r'RW\d{2}[LRC]?', leg['id'] or '') or (by_angle and leg.get('vpa') is not None)):
            seen_rw = True
        pts.append(p)
    if missing:
        warnings.append(f'coordonnées introuvables (page DATA ni base, à résoudre à la lecture par aerodb): {", ".join(missing)}')
    return pts


def with_threshold(legs, runways, coords, warnings, ils=None):
    """Page ILS : la table code le point initial (IF), puis « See chart » (le dernier tronçon, l'alignement sur le radioalignement de piste, n'est PAS codé), puis l'approche interrompue (premier
    tronçon marqué `gap`). Insère entre les deux le seuil de la piste, { id: 'RWnn', leg: 'CF', synthetic: 'threshold' } : une approche ILS devient IF (/FAF) → seuil → interrompue, tracée droit.
    Le seuil vient de `coords` (page AD 2.12, voir build_aerodrome) ; sans position, ou si la page ne nomme pas une seule piste, rien n'est inséré (avertissement). Une approche sans point initial lu
    (la page commence par l'approche interrompue) reçoit quand même le seuil, en tête, avec un avertissement. Aucune table ne code les tronçons qui touchent un point ajouté (SOG-0822) : chaque
    point ajouté porte `gap`, et le premier tronçon interrompu garde le sien ; ils se dessinent en tireté, et le contrôle de géométrie ne les compare pas.
    Le point initial sans nom (SOG-0022, 5 nov. 2026) : quand la table n'en code aucun (la page commence par « See chart » : LFPO RWY 07) et que les pages DATA en impriment la position
    (« IF ILS/LOC RWY 07  48°40'05.1'' N … », `ils['if']`), le point `{ id: 'IF' + piste, leg: 'IF', alt: None, synthetic: 'if', pos }` est inséré en tête, seulement s'il est BIEN sur la finale
    (relèvement point → seuil à 10° au plus du cap vrai de la piste) ; il sert alors de point initial au FAF. Le nom que la carte (IAC) lui donne n'est pas dans les données : jamais inventé.
    Le FAF (V3 § 10.20, affinement) : si `ils` = { faf: { piste : (lat, lon) } des pages DATA, if: { piste : (lat, lon) }, true: { piste : cap vrai } de la page AD 2.12 } est donné, le point d'approche finale de la piste est inséré
    entre le point initial et le seuil, { id: 'FAF' + piste, leg: 'CF', alt: None, synthetic: 'faf' } (les pages DATA ne donnent ni nom ni altitude) : IF → FAF → seuil → interrompue. Seulement s'il est
    BIEN sur la finale : plus près du seuil que le point initial, et le relèvement FAF → seuil à 10° au plus du cap vrai de la piste ; sinon, ou sans FAF dans les pages, rien n'est inséré
    (avertissement) et la procédure reste IF → seuil."""
    if len(runways) != 1:
        warnings.append('page ILS: la page ne nomme pas une seule piste, seuil non ajouté')
        return legs
    rw = 'RW' + runways[0]
    pos = coords.get(rw)
    if not pos or pos[0] is None:
        warnings.append(f'page ILS: position du seuil {rw} inconnue (page AD 2.12 absente ou piste non lue), seuil non ajouté')
        return legs
    if any(l['id'] == rw for l in legs):
        return legs
    at = next((k for k, l in enumerate(legs) if l.get('gap')), len(legs))
    head = legs[:at]
    if not any(l['id'] for l in head):
        first = _if_leg(runways[0], pos, ils, warnings)
        if first:
            head = [{**first, 'gap': True}]
        else:
            warnings.append(f'page ILS: aucun point initial lu avant « See chart » (IF absent), la procédure commence au seuil {rw}')
    faf = _faf_leg(head, runways[0], pos, coords, ils, warnings)
    return head + ([{**faf, 'gap': True}] if faf else []) + [{'id': rw, 'leg': 'CF', 'alt': None, 'over': None, 'synthetic': 'threshold', 'gap': True}] + legs[at:]


FAF_AXIS = 10        # degrés : le relèvement FAF → seuil s'écarte au plus ainsi du cap vrai de la piste


def _if_leg(runway, threshold, ils, warnings):
    """Le point initial sans nom d'une piste ILS (voir with_threshold), ou None (avertissement quand la page DATA le donne mais qu'il n'est pas sur la finale)."""
    pos = ((ils or {}).get('if') or {}).get(runway)
    true = ((ils or {}).get('true') or {}).get(runway)
    if not pos:
        return None
    if true is None:
        warnings.append(f'page ILS: IF ILS/LOC RWY {runway} des pages DATA non vérifiable (cap de la piste inconnu), non ajouté')
        return None
    brg, d = G.bearing_nm(pos, threshold)
    off = abs((brg - true + 180) % 360 - 180)
    if off > FAF_AXIS:
        warnings.append(f'page ILS: IF ILS/LOC RWY {runway} à {d:.1f} NM du seuil, relèvement {brg:.0f}° pour une piste à {true:.0f}° : pas sur la finale, non ajouté')
        return None
    warnings.append(f'page ILS: point initial sans nom lu des pages DATA (IF ILS/LOC RWY {runway}, {d:.1f} NM du seuil), nommé IF{runway} : la table n\'en code pas')
    return {'id': f'IF{runway}', 'leg': 'IF', 'alt': None, 'over': None, 'synthetic': 'if', 'pos': pos}


def _faf_leg(before, runway, threshold, coords, ils, warnings):
    """Le tronçon du FAF d'une piste ILS (voir with_threshold), ou None (avertissement) : sans `ils`, rien n'est dit ni inséré."""
    if ils is None:
        return None
    pos = (ils.get('faf') or {}).get(runway)
    if not pos:
        warnings.append(f'page ILS: FAF LOC RWY {runway} absent des pages DATA, la procédure va du point initial au seuil')
        return None
    named = [l for l in before if l['id']]
    first = (coords.get(named[-1]['id']) or named[-1].get('pos')) if named else None   # un point initial sans nom (IFnn, SOG-0022) porte sa position
    true = (ils.get('true') or {}).get(runway)
    if not first or first[0] is None or true is None:
        why = 'aucun point initial dans la table' if not named else 'position du point initial inconnue' if not first or first[0] is None else 'cap de la piste inconnu'
        warnings.append(f'page ILS: FAF LOC RWY {runway} non vérifiable ({why}), non ajouté')
        return None
    d_if = G.bearing_nm(first, threshold)[1]
    brg, d = G.bearing_nm(pos, threshold)
    off = abs((brg - true + 180) % 360 - 180)
    if not (d < d_if and off <= FAF_AXIS):
        warnings.append(f'page ILS: FAF LOC RWY {runway} à {d:.1f} NM du seuil (point initial à {d_if:.1f} NM), relèvement {brg:.0f}° pour une piste à {true:.0f}° : pas sur la finale, non ajouté')
        return None
    altitude = (ils.get('faf_details') or {}).get(runway, {}).get('alt')
    return {'id': f'FAF{runway}', 'leg': 'CF', 'alt': {'type': 'at', 'ft': altitude} if altitude is not None else None, 'over': None, 'synthetic': 'faf', 'pos': pos}


def final_only_record(icao, runway, ils, coords, source, cycle, nav='ILS'):
    """A DATA-derived ILS/LOC final axis, explicitly partial: optional IF -> FAF -> threshold.

    Use only published positions, runway axis and the altitude printed in a FAF label. An INA
    coding table is not a final. No initial manoeuvre, vertical profile or missed path is invented.
    """
    warnings = []
    pos, thr, true = (ils.get('faf') or {}).get(runway), coords.get('RW' + runway), (ils.get('true') or {}).get(runway)
    if not pos or not thr or thr[0] is None or true is None:
        warnings.append(f'ILS/LOC {runway}: FAF des pages DATA sans seuil ou sans cap de piste (page AD 2.12 absente ou piste non lue), approche finale non construite')
        return None, warnings
    brg, d = G.bearing_nm(pos, thr)
    off = abs((brg - true + 180) % 360 - 180)
    if off > FAF_AXIS:
        warnings.append(f'ILS/LOC {runway}: FAF à {d:.1f} NM du seuil, relèvement {brg:.0f}° pour une piste à {true:.0f}° : pas sur la finale, approche non construite')
        return None, warnings
    name = f'{nav} RWY {runway}'
    initial = _if_leg(runway, thr, ils, warnings)
    if initial and G.bearing_nm(initial['pos'], thr)[1] <= d:
        warnings.append(f'{name}: IF is not upstream of the FAF, IF not added')
        initial = None
    altitude = (ils.get('faf_details') or {}).get(runway, {}).get('alt')
    legs = ([initial] if initial else []) + [
        {'id': f'FAF{runway}', 'leg': 'CF' if initial else 'IF',
         'alt': {'type': 'at', 'ft': altitude} if altitude is not None else None,
         'over': None, 'synthetic': 'faf', 'pos': pos},
        {'id': 'RW' + runway, 'leg': 'CF', 'alt': None, 'over': None, 'synthetic': 'threshold'}]
    rec = {'id': _id_of(icao, 'APP', name, [runway], None), 'icao': icao, 'kind': 'APP', 'name': name, 'runways': [runway], 'transition': None,
           'points': _points(icao, legs, coords, warnings), 'source': {'kind': 'eaip', 'ref': source, 'file': source, 'cycle': cycle, 'at': None}, 'status': 'check',
           'partial': {'read': ['final-axis'] + (['initial-fix'] if initial else []) + (['faf-altitude'] if altitude is not None else []),
                       'unread': ['initial-manoeuvre', 'final-profile', 'missed-path'],
                       'note': 'DATA-derived final axis only; initial manoeuvre, vertical profile and missed approach not read'}}
    warnings.append(f'{rec["id"]}: finale seule construite des pages DATA (FAF à {d:.1f} NM du seuil) : transitions, profil vertical et approche interrompue non lus ; consulter la carte IAC')
    return rec, warnings


def records(icao, table, coords, source, cycle, ils=None):
    """Procédures du schéma commun d'une table lue (parse_code_table), statut « check »."""
    out, warnings = [], list(table['warnings'])
    # `file` : la page de codage (son PDF), ce que le lien « Source » ouvre (V3 § 10.25) ; `at` : la date à laquelle la page a été MODIFIÉE (celle de l'amendement AIRAC « nn/aa » du pied de
    # page, calculée par amdt_date, sinon la date imprimée), jamais une validité : la procédure vaut pour `cycle` (SOG-0434) ; `amdt` : le numéro imprimé, quand il l'est
    no = table.get('amdt_no')
    src = {'kind': 'eaip', 'ref': source, 'file': source, 'cycle': cycle, 'at': amdt_date(no) or table.get('amdt'), **({'amdt': no} if no else {})}
    if table['kind'] in ('SID', 'STAR'):
        for g in table['groups']:
            name = g['label'] or None
            rws = [g['runway']] if g.get('runway') else table['runways']       # un départ à plusieurs pistes : une procédure par piste
            out.append({'id': _id_of(icao, table['kind'], name, rws, None), 'icao': icao, 'kind': table['kind'],
                        'name': name, 'runways': rws, 'transition': None,
                        'points': _points(icao, g['legs'], coords, warnings), 'source': src, 'status': 'check'})
            if g.get('lost'):
                warnings.append(G.mark(out[-1], 'unread', f'{g["lost"]} ligne(s) de la table non lue(s)'))
    elif table['kind'] == 'APP':
        final = next((g for g in reversed(table['groups']) if g['label'] == 'APCH'), None)
        inas = [g for g in table['groups'] if g is not final and (g['label'] or '').startswith('INA ') and not g.get('skip')]
        name = table['title']
        for g in (inas + [None] if inas and final else inas or [None]):         # SOG-0216 : chaque transition ET la finale seule (comme le CIFP : « 4 transitions + 1 finale » = 5 tracés)
            legs = (g['legs'] if g else []) + ([l for l in final['legs'] if not (g and l is final['legs'][0] and l['id'] and
                                                                                  g['legs'][-1]['id'] == l['id'])] if final else [])
            trans = g['label'][4:] if g else None
            if final and final.get('gap') is not None:          # page ILS : l'alignement sur la piste n'est pas codé, le seuil est ajouté
                legs = with_threshold(legs, table['runways'], coords, warnings, ils)
            out.append({'id': _id_of(icao, 'APP', name, table['runways'], trans), 'icao': icao, 'kind': 'APP', 'name': name,
                        'runways': table['runways'], 'transition': trans,
                        'points': _points(icao, legs, coords, warnings, missed_after=True), 'source': src, 'status': 'check'})
            if final is None or final.get('gap') is not None:
                out[-1]['partial'] = {'read': (['coded-initial-path'] if g else [])
                                      + (['coded-missed-path'] if final and final.get('gap') is not None else []),
                                      'unread': ['final-profile'] + ([] if final else ['missed-path']),
                                      'note': 'Coding tables leave the final to the IAC; gap flags preserve unencoded segments'}
                out[-1]['chart_data'] = {'scope': 'coding-with-iac-gap' if final else 'coded-initial-only'}
            lost = sum(x.get('lost', 0) for x in ([final] if final else []) + ([g] if g else []))
            if lost:
                warnings.append(G.mark(out[-1], 'unread', f'{lost} ligne(s) de la table non lue(s)'))
            else:
                mark_track(out[-1], 'sia-initial' if final is None else 'sia-iac-gap')      # never with a row of the table unread: the track would pass over a leg that nobody read
    return out, warnings


def has_table_header(rows):
    """Vrai si la page porte l'en-tête d'une table de codage (« Coding Table(s) », ou « Designator » avec « Terminator » ou « Sequence », ou « Path Terminator ») : elle a une table, même qu'aucun
    lecteur ne connaît ; fausse pour une carte, dont la couche de texte n'est faite que d'étiquettes."""
    low = ' '.join(rows).lower()
    return 'coding table' in low or 'path terminator' in low or 'path-terminator' in low or ('designator' in low and ('terminator' in low or 'sequence' in low))


def reason_of(problem):
    """Code de page (proc_geometry.PAGE_CODES) d'un problème de page, texte français de `formats[].problems` : layout (table non reconnue), low-read, title, no-legs, counts, no-table (carte sans
    table), timeout ou refused (lecture non fiable). Un texte qu'on ne reconnaît pas est une disposition non lue (« layout »)."""
    t = problem or ''
    if UNRELIABLE in t:
        return 'refused'
    if 'moins de 85' in t:
        return 'low-read'
    if 'lecture abandonnée' in t or 'processus de lecture' in t:
        return 'timeout'
    if 'vecteurs' in t or 'très peu de texte' in t or 'carte sans table' in t:
        return 'no-table'
    if 'disposition non reconnue' in t:
        return 'layout'
    if 'titre de la page non reconnu' in t or 'titre non reconnu' in t or "hors d'un bloc titré" in t:
        return 'title'
    if 'aucun groupe' in t or 'aucune table lue' in t:
        return 'no-legs'
    if 'NON retenue' in t:
        return 'counts'
    return 'layout'


def page_reason(problems):
    """Le code de page qui va dans `formats[].reason` d'une page non lue : celui du premier problème qui n'est pas une simple information (« info: en-tête inconnu… »)."""
    return reason_of(next((x for x in problems if not x.startswith('info:')), ''))


def stats_of(formats, procedures, dropped=(), doubt=()):
    """Compte rendu d'une lecture : { pages (pages de codage trouvées), read (lues), rejected (non lues), procedures (installées, celles « à vérifier » comprises), dropped (VRAIMENT retirées :
    un bloc sans titre qui en répète une nommée), doubt (installées au statut « doubt »), reasons (les 3 motifs les plus fréquents, [CODE, nombre], sur les pages non lues, les procédures
    retirées et celles à vérifier : jamais une phrase, V3 § 10.29 (c)) }. `formats` : la liste `formats` du fichier du terrain (le code d'une page non lue est `reason`, à défaut celui de son
    premier problème) ; `dropped` : un code par procédure retirée ; `doubt` : UN CODE par procédure à vérifier (proc_geometry.doubt_codes : « geometry », « name »…)."""
    counts, dropped, doubt = {}, list(dropped), list(doubt)
    for f in formats:
        if not f.get('ok'):
            why = f.get('reason') or page_reason(f.get('problems', []))
            counts[why] = counts.get(why, 0) + 1
    for why in dropped + doubt:
        counts[why] = counts.get(why, 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    read = sum(1 for f in formats if f.get('ok'))
    return {'pages': len(formats), 'read': read, 'rejected': len(formats) - read, 'procedures': procedures, 'dropped': len(dropped), 'doubt': len(doubt), 'reasons': [[k, v] for k, v in top]}
