"""La DÉRIVATION des lignes du périmètre des cartes (SOG-0754) : les FAITS d'une zone → l'état, le nombre, la source et le geste de chacune de ses sortes. Fonctions PURES, sans entrée-sortie, bibliothèque standard seulement.

UNE seule logique : tools/scope_table.py (la table, en ligne de commande) l'appelle aujourd'hui, et `base/coverage` (tools/regen/coverage.py, pour l'écran de Données) l'appellera : jamais deux calculs du même état. Ce module ne lit rien : l'appelant lit les fichiers du poste, le registre des lecteurs
et les sources déclarées, et lui donne des FAITS (les formes sont dites à `zone_rows`).

Quatre états d'une sorte : `read` (lue sur ce poste), `partial` (lue en partie), `reader-idle` (un lecteur existe, rien n'est lu sur ce poste), `none` (aucun lecteur). Le geste attendu de l'utilisateur est pris dans une liste close : `none`, `read-procedures`, `deposit-file`, `rebuild`, `tick-personal` — et seulement quand le LANCEUR sait le faire : une entrée du registre qui ne nomme AUCUNE zone est un outil du poste (« lu sur le poste, non câblé au lanceur ») : pour le pilote, c'est « aucun lecteur », sans geste.
"""

MIN_OFFICIAL = 20       # le seuil du moteur (engine.XPLANE_MIN_OFFICIAL, regen/xplane.MIN_OFFICIAL) : un État dont la base a moins de tronçons de voie n'a pas de réseau officiel
SORTS = ('airways', 'sid', 'star', 'approach', 'vfr', 'ground')
STATES = ('read', 'partial', 'reader-idle', 'none')
GESTURES = ('none', 'read-procedures', 'deposit-file', 'rebuild', 'tick-personal')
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
