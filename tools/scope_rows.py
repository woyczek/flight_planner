"""La DÉRIVATION des lignes du périmètre des cartes (SOG-0754) : les FAITS d'une zone → l'état, le nombre, la source et le geste de chacune de ses sortes. Fonctions PURES, sans entrée-sortie, bibliothèque standard seulement.

UNE seule logique : tools/scope_table.py (la table, en ligne de commande) l'appelle aujourd'hui, et `base/coverage` (tools/regen/coverage.py, pour l'écran de Données) l'appellera : jamais deux calculs du même état. Ce module ne lit rien : l'appelant lit les fichiers du poste, le registre des lecteurs
et les sources déclarées, et lui donne des FAITS (les formes sont dites à `zone_rows`).

Quatre états d'une sorte : `read` (lue sur ce poste), `partial` (lue en partie), `reader-idle` (un lecteur existe, rien n'est lu sur ce poste), `none` (aucun lecteur). Le geste attendu de l'utilisateur est pris dans une liste close : `none`, `read-procedures`, `deposit-file`, `rebuild`, `tick-personal` — et seulement quand le LANCEUR sait le faire : une entrée du registre qui ne nomme AUCUNE zone est un outil du poste (« lu sur le poste, non câblé au lanceur ») : pour le pilote, c'est « aucun lecteur », sans geste.
"""

MIN_OFFICIAL = 20       # le seuil du moteur (engine.XPLANE_MIN_OFFICIAL, regen/xplane.MIN_OFFICIAL) : un État dont la base a moins de tronçons de voie n'a pas de réseau officiel
SORTS = ('airways', 'sid', 'star', 'approach', 'vfr', 'ground')
STATES = ('read', 'partial', 'reader-idle', 'none')
GESTURES = ('none', 'read-procedures', 'deposit-file', 'rebuild', 'tick-personal', 'give-xplane-folder')      # SOG-0738 : `give-xplane-folder` : donner le dossier d'X-Plane (Données › X-Plane), seulement pour une zone de la RÉGION du repli dont les voies sont le jeu figé
PROCEDURE_KINDS = (('sid', 'SID'), ('star', 'STAR'), ('approach', 'APP'))


def wired_readers(zone, entries):
    """(les entrées du registre qui ont un lecteur câblé pour cette zone, vrai si le registre dit qu'il n'y en a AUCUN) : une entrée compte quand elle NOMME la zone ; une entrée sans zone est un outil du poste, jamais un lecteur du lanceur."""
    mine = [e for e in entries if zone in (e.get('zones') or ())]
    return [e for e in mine if e.get('reader')], any(not e.get('reader') for e in mine)


def airways_row(f):
    """La sorte « voies ». `f` : { held (tronçons DISTINCTS), sense (dont le sens est lu), cycle (celui du dernier fichier non vide), current (le cycle en vigueur de la zone), sources ([{ id, personal, hand }] : les sources PRIMAIRES déclarées qui donnent des voies), fallback (vrai si le poste détient le repli X-Plane de la zone) }."""
    held, sources = f['held'], f.get('sources') or []
    state = 'read' if held >= MIN_OFFICIAL else 'partial' if held else 'reader-idle' if sources else 'none'
    cycle, current = f.get('cycle'), f.get('current')
    if state == 'read' and cycle and current and cycle < current:
        gesture = 'rebuild'
    elif state in ('reader-idle', 'partial') and sources:
        gesture = 'tick-personal' if any(s['personal'] for s in sources) else 'deposit-file' if any(s['hand'] in ('only', 'fallback') for s in sources) else 'rebuild'
    else:
        gesture = 'none'
    return {'state': state, 'held': held, 'sense': f.get('sense', 0), 'cycle': cycle, 'sources': [s['id'] for s in sources], 'fallback': 'xplane' if f.get('fallback') else '', 'gesture': gesture}


def procedure_row(kind, f):
    """Une sorte de procédures (`kind` : SID, STAR ou APP). `f` : { airports ({ OACI : { SID, STAR, APP, flags } } : les terrains de l'État dont le poste détient des procédures), readers (les entrées câblées du registre), record_sources (les sortes de source que portent les enregistrements lus : cifp, eaip, ead-basic…) }."""
    have = {a: v for a, v in f['airports'].items() if v[kind]}
    flagged = sorted(a for a, v in have.items() if v['flags'])
    readers = f['readers']
    state = ('partial' if flagged else 'read') if have else 'reader-idle' if readers else 'none'
    registered = sorted({e['source'].get('id') or e['source'].get('name') for e in readers if isinstance(e.get('source'), dict)})
    return {'state': state, 'held': len(have), 'items': sum(v[kind] for v in have.values()), 'flagged': len(flagged), 'known': len(f['airports']),
            'sources': sorted(f.get('record_sources') or []) if have else registered, 'gesture': 'read-procedures' if state in ('partial', 'reader-idle') and readers else 'none'}


def listed_row(airports, reader, gesture_if_idle, sources):
    """Une sorte portée par un fichier par terrain (cartes à vue, sol) : `airports` = ceux de l'État qui en ont ; `reader` : vrai si le lanceur a un lecteur pour cet État (sinon l'outil du poste, ou rien)."""
    state = 'read' if airports else 'reader-idle' if reader else 'none'
    return {'state': state, 'held': len(airports), 'sources': list(sources) if state != 'none' else [], 'gesture': gesture_if_idle if state == 'reader-idle' else 'none'}


def zone_rows(f):
    """Les six sortes d'une zone. `f` : { airways: { … voir airways_row }, airports, readers, record_sources (voir procedure_row), vfr: { airports, reader }, ground: { airports } }."""
    rows = {'airways': airways_row(f['airways'])}
    for key, kind in PROCEDURE_KINDS:
        rows[key] = procedure_row(kind, f)
    rows['vfr'] = listed_row(f['vfr']['airports'], f['vfr']['reader'], 'rebuild', f['vfr'].get('sources') or [])
    rows['ground'] = listed_row(f['ground']['airports'], False, 'none', f['ground'].get('sources') or [])      # la couche sol est lue par un outil du poste (proc_readers « aip-ground », sans zone) : jamais un geste du lanceur
    return rows


# ---- les QUATRE COUCHES et les CINQ ÉTATS de l'écran (SOG-0754, contrat de l'ergonome du 30 nov. 2026) : une correspondance des six sortes ci-dessus, par zone ; « parseur autonome ou repli » n'est pas une couche : c'est l'état `fallback` de chaque couche ;
# « Autres » (obstacles, MORA, villes) n'est pas une couche : un objet à part, présent ou absent, sans état
LAYERS = ('spaces', 'airways', 'procedures', 'ground_vfr')
LAYER_STATES = ('current', 'redo', 'not-done', 'fallback', 'none')      # à jour, à reprendre, pas faites, repli, inexistantes
# une CAUSE par état (liste close) : redo : old-cycle (lue d'un cycle plus ancien que celui en vigueur), old-reader (construite par un lecteur plus ancien que celui du moment), partial (lue en partie) ; not-done : never-read ; none : no-reader ;
# fallback : l'identifiant de la source de repli (openaip, xplane, legacy…) ; current : aucune
CAUSES = ('old-cycle', 'old-reader', 'partial', 'never-read', 'no-reader')
SOURCE_STATE = {'read': 'current', 'partial': 'redo', 'reader-idle': 'not-done', 'none': 'none'}
ORDER = {'current': 0, 'redo': 1, 'fallback': 2, 'not-done': 3, 'none': 4}      # du plus favorable au plus défavorable : quand plusieurs sources se mêlent, le plus défavorable l'emporte


def _gesture(state, cause, sources):
    """Le geste d'une couche, SEULEMENT pour ce qui dépend de l'utilisateur : une lecture en partie n'a AUCUN geste ; un cycle ancien ou une pas faite d'une source sous licence personnelle demande la case, d'une source déposée à la main le dépôt, sinon reconstruire ; un lecteur plus ancien : reconstruire."""
    if state not in ('redo', 'not-done') or cause == 'partial':
        return 'none'
    if cause in ('old-cycle', 'old-reader'):
        return 'rebuild'
    return 'tick-personal' if any(s['personal'] for s in sources) else 'deposit-file' if any(s['hand'] in ('only', 'fallback') for s in sources) else 'rebuild'


def _worst(rows, keys):
    """Le plus défavorable des sortes `keys` d'une couche, en ignorant celles qui n'ont ni lecteur ni lecture quand une autre en a (le Canada lit des STAR, sans SID : la couche n'est pas « inexistante ») ; `none` seulement si toutes le sont."""
    states = [SOURCE_STATE[rows[k]['state']] for k in keys]
    live = [x for x in states if x != 'none']
    return max(live, key=ORDER.get) if live else 'none'


def _cause(state, redo=None, fallback=None):
    return {'redo': redo, 'not-done': 'never-read', 'none': 'no-reader', 'fallback': fallback}.get(state)


def layer_spaces(f):
    """Couche « Espaces ». `f` : { held (espaces de la base), cycle, current, old_reader (la zone a été construite par un lecteur plus ancien), sources ([{ id, personal, hand, rank }] : les sources déclarées qui donnent des espaces) }."""
    sources, held = f.get('sources') or [], f.get('held', 0)
    primary = [s for s in sources if s['rank'] == 'primary']
    older = bool(f.get('cycle') and f.get('current') and f['cycle'] < f['current'])
    if held:
        state = ('redo' if older or f.get('old_reader') else 'current') if primary else 'fallback'
    else:
        state = 'not-done' if sources else 'none'
    cause = _cause(state, 'old-cycle' if older else 'old-reader', (sources[0]['id'] if sources else None))
    return {'state': state, 'cause': cause, 'sources': [s['id'] for s in sources], 'reader': [s['id'] for s in primary], 'cycle': f.get('cycle'), 'read': held, 'known': None, 'gesture': _gesture(state, cause, primary or sources)}


def layer_airways(f, row):
    """Couche « Voies et points » : les voies (la ligne `airways`), puis les points ; sans lecteur officiel, le repli (X-Plane du poste, ou un jeu entier ancien que le moteur lit encore) est l'état `fallback`. `f` : les faits des voies + { points, legacy: { held, cycle }, old_reader }."""
    older = row['state'] == 'read' and row['gesture'] == 'rebuild'
    state = 'redo' if older or (row['state'] == 'read' and f.get('old_reader')) else SOURCE_STATE[row['state']]
    sources = list(row['sources'])
    fallback = None
    if state == 'none' and (row['fallback'] or f.get('legacy', {}).get('held')):
        state = 'fallback'
        sources = (['xplane'] if row['fallback'] else []) + (['xplane-frozen'] if f.get('legacy', {}).get('held') else [])      # SOG-0738 : l'ancien jeu entier des zones SANS source officielle des voies est le jeu X-Plane du 29/10, FIGÉ (sa cause)
        fallback = sources[0]
    cause = 'partial' if row['state'] == 'partial' else _cause(state, 'old-cycle' if older else 'old-reader', fallback)
    return {'state': state, 'cause': cause, 'sources': sources, 'reader': list(row['sources']), 'cycle': row['cycle'] or f.get('legacy', {}).get('cycle'), 'read': row['held'] or f.get('legacy', {}).get('held', 0),
            'known': None, 'sense': row['sense'], 'points': f.get('points', 0), 'gesture': 'give-xplane-folder' if cause == 'xplane-frozen' and f.get('region') else _gesture(state, cause, f.get('declared') or [])}


def layer_procedures(rows, f):
    """Couche « Procédures » : les départs, les arrivées et les approches (trois nombres gardés), le plus défavorable des trois ; une lecture en partie (pages non lues, doute) n'a aucun geste ; rien lu avec un lecteur câblé : « Lire les procédures »."""
    keys = ('sid', 'star', 'approach')
    state = _worst(rows, keys)
    cause = _cause(state, 'partial')
    return {'state': state, 'cause': cause, 'sources': sorted({x for k in keys for x in rows[k]['sources']}), 'reader': sorted(e['id'] for e in f['readers']), 'cycle': None,
            'read': {k: rows[k]['held'] for k in keys}, 'known': None, 'gesture': 'read-procedures' if state == 'not-done' and any(rows[k]['gesture'] == 'read-procedures' for k in keys) else 'none'}


def layer_ground_vfr(rows):
    """Couche « Sol et VFR » : les cartes à vue et la couche sol."""
    keys = ('vfr', 'ground')
    state = _worst(rows, keys)
    return {'state': state, 'cause': _cause(state, 'partial'), 'sources': sorted({x for k in keys for x in rows[k]['sources']}), 'reader': [], 'cycle': None, 'read': {k: rows[k]['held'] for k in keys}, 'known': None,
            'gesture': 'rebuild' if state == 'not-done' and rows['vfr']['gesture'] == 'rebuild' else 'none'}


def other_of(f):
    """« Autres » : un objet à part, SANS état : { obstacles, mora, cities } présents ou absents dans la base de la zone (`f` = { obstacles, mora, cities } en vrai ou faux)."""
    return {k: bool(f.get(k)) for k in ('obstacles', 'mora', 'cities')}


def layers(f, rows):
    """Les quatre couches d'une zone. `f` : les faits de zone_rows + { spaces, points, legacy, declared, old_reader } ; `rows` : zone_rows(f). Chaque couche : { state, cause, sources, reader, cycle, read, known, gesture } (listes closes : LAYER_STATES, CAUSES, GESTURES)."""
    return {'spaces': layer_spaces({**(f.get('spaces') or {}), 'old_reader': f.get('old_reader')}),
            'airways': layer_airways({**f['airways'], 'points': f.get('points', 0), 'legacy': f.get('legacy') or {}, 'old_reader': f.get('old_reader'), 'declared': f['airways'].get('sources') or [], 'region': f.get('region', False)}, rows['airways']),
            'procedures': layer_procedures(rows, f), 'ground_vfr': layer_ground_vfr(rows)}
