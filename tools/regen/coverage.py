"""Le jeu « base/coverage » du lanceur : le tableau de couverture des données aéronautiques par pays (SOG-0174, « des données aéro pour TOUS les pays ») — chargé par regen_jobs.load_verbs().

`base/coverage` {} (lecture seule, rien n'est écrit) : pour chaque zone publiée de data/sia/base/, ce que sa base PORTE aujourd'hui, lu dans ses fichiers, jamais deviné :
  { ok, current, zones: { <zone>: { cycle, parserVersion, counts: { aerodromes, navaids, points, airways, airspaces, fir, vrp }, procedures, ground, sources: { declared: [ids], present: [ids] }, has: { points, airways, airspaces, fir, procedures, ground } } } }
  · `counts` : le nombre d'enregistrements de chaque sorte du dernier cycle publié de la zone (`fir` : les espaces de type FIR ou UIR) ;
  · `procedures` : le nombre de terrains de la zone dont le dossier détient des procédures (data/proc/manual/<OACI>.json et les index proc/<cycle>/index.json), d'après les préfixes OACI de la zone ;
  · `procReader` (SOG-0615, valeurs fermées) : POURQUOI un pays n'a pas de procédures, ou qu'il en a — `readable` (il en détient : un lecteur les a lues), `none` (AUCUN lecteur de procédures pour cet État : PROC_NO_READER, la liste de ce que la suite ne sait pas lire, tirée du registre des lecteurs tools/proc_readers.py), `unchecked` (rien détenu et aucun lecteur connu pour lui : la lecture n'a jamais été vérifiée) ; en lecture seule, jamais une valeur devinée d'un autre champ ;
  · `procSources` : d'où viennent ces procédures (SOG-0264) : les sortes de source (`eaip` : l'eAIP du SIA, `cifp` : la FAA, `ead-basic` : l'EAD d'EUROCONTROL) des enregistrements d'un à trois terrains détenus de la zone ; [] sans procédure (les fiches de Little Navmap, gardées en mémoire de la page, n'y sont pas) ;
  · `ground` : le nombre de terrains de la zone dont la couche sol (data/proc/ground/<OACI>.json) est détenue ;
  · `sources.declared` : les sources que la suite déclare pour la zone (base_sources.sources_of) ; `present` : celles dont un fichier est dans data/sia/ (file_source) ;
  · `scope` (SOG-0754) : par zone, `{ layers: { spaces, airways, procedures, ground_vfr, other : { state, sources, reader, cycle, read, known, gesture } } }` : cinq COUCHES, cinq ÉTATS (current : à jour ; redo : à reprendre ; not-done : pas faites ; fallback : repli ; none : inexistantes), le geste attendu de l'utilisateur dans une liste close (none, read-procedures, deposit-file, rebuild, tick-personal) ; et `scope` global { layers, states, gestures } (le vocabulaire) ; absents si le calcul échoue ; dérivé par tools/scope_rows.py (une seule logique, avec tools/scope_table.py) ;
  · `has` : oui / non par colonne du tableau (au moins un enregistrement : points, navaids, airways, airspaces, fir, procedures, ground) — la page y ajoute la source et la licence de son catalogue (frame/aerodb/catalogue.js) ; la licence n'est pas ici.
Une zone sans fichier lisible est rendue avec des comptes à 0 : rien n'est inventé. Bibliothèque standard seulement.
"""
import json
import os
import re
import sys
import types

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import proc_readers  # noqa: E402
import regen_jobs  # noqa: E402

KINDS = ('aerodromes', 'navaids', 'points', 'airways', 'airspaces', 'vrp')
CYCLE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
ICAO = re.compile(r'^[A-Z0-9]{4}$')
MAX_BYTES = 80 * 1024 * 1024        # un fichier de zone plus gros n'est pas lu (le plus gros : ~10 Mo)
# les États dont la suite n'a AUCUN lecteur de procédures (SOG-0615) : le Danemark, les Féroé et le Groenland (fichiers Naviair déposés à la main, jamais lus ; base_cycle.NO_READER_ZONES), le Canada (AIP de NAV
# CANADA, idem) et la Suède (l'ENR du LFV est lu, les procédures non) ; l'écran le dit (« La suite n'a pas de lecteur de procédures pour cet État »), il ne laisse pas croire qu'un dépôt sert
PROC_NO_READER = proc_readers.no_reader_zones()      # tirée du REGISTRE des lecteurs (tools/proc_readers.py : une seule vérité, la liste n'est plus écrite à la main ici ni dans base_cycle.NO_READER_ZONES)


def proc_reader(zone, held):
    """`readable` si la zone détient des procédures, `none` si la suite n'a aucun lecteur pour cet État, sinon `unchecked` (jamais vérifié)."""
    return proc_readers.status(zone, held)


def _ns(verb):
    entry = regen_jobs.REGISTRY.get(verb)
    return types.SimpleNamespace(**entry[0].__globals__) if entry else None


def _read(path):
    """Le tableau `data` d'un fichier de zone, [] s'il manque, est illisible ou trop gros."""
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return []
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        v = d.get('data') if isinstance(d, dict) else None
        return v if isinstance(v, list) else []
    except (OSError, ValueError):
        return []


def _icaos(folder):
    """Les codes OACI des fichiers <OACI>.json d'un dossier."""
    try:
        return {n[:-5] for n in os.listdir(folder) if n.endswith('.json') and ICAO.match(n[:-5])}
    except OSError:
        return set()


def _kinds(data, icaos):
    """Les sortes de source (`source.kind` : eaip, cifp, ead-basic…) des procédures de ces terrains, lues dans UN à trois de leurs fichiers (data/proc/manual/<OACI>.json, puis le dernier cycle proc/<cycle>/<OACI>.json) : jamais tous (SOG-0264)."""
    out = set()
    try:
        cycles = sorted((c for c in os.listdir(os.path.join(data, 'proc')) if CYCLE.match(c)), reverse=True)
    except OSError:
        cycles = []
    for icao in sorted(icaos)[:3]:
        for folder in [os.path.join(data, 'proc', 'manual')] + [os.path.join(data, 'proc', c) for c in cycles[:1]]:
            for r in (_read_records(os.path.join(folder, icao + '.json')))[:2]:
                k = (r.get('source') or {}).get('kind') if isinstance(r, dict) and isinstance(r.get('source'), dict) else None
                if isinstance(k, str) and re.fullmatch(r'[a-z0-9-]{2,20}', k):
                    out.add(k)
            if out:
                break
    return sorted(out)


def _read_records(path):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return []
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        r = d.get('procedures') if isinstance(d, dict) else None
        return r if isinstance(r, list) else []
    except (OSError, ValueError):
        return []


def coverage(job, args, ctx):
    data = ctx['data']
    base = os.path.join(data, 'sia', 'base')
    S = _ns(('base', 'fetch'))
    try:
        with open(os.path.join(base, 'index.json'), encoding='utf-8') as f:
            index = (json.load(f) or {}).get('zones') or {}
    except (OSError, ValueError):
        index = {}
    held_proc = _icaos(os.path.join(data, 'proc', 'manual'))
    empty_proc = set()
    for icao in sorted(held_proc):      # un enregistrement SANS procédure (EBBE : l'EAD a rendu des cartes, aucune procédure lue) n'est pas « des procédures détenues » : dit à part (`procEmpty`), à réparer
        recs = _read_records(os.path.join(data, 'proc', 'manual', icao + '.json'))
        if recs == [] or all(not (isinstance(r, dict) and r) for r in recs):
            empty_proc.add(icao)
    held_proc -= empty_proc
    try:
        for c in os.listdir(os.path.join(data, 'proc')):
            if CYCLE.match(c):
                try:
                    with open(os.path.join(data, 'proc', c, 'index.json'), encoding='utf-8') as f:
                        held_proc |= {k for k in ((json.load(f) or {}).get('aerodromes') or {}) if ICAO.match(str(k))}
                except (OSError, ValueError, AttributeError):
                    pass
    except OSError:
        pass
    held_ground = _icaos(os.path.join(data, 'proc', 'ground'))
    present = {}
    try:
        for rel in _ns(('base', 'build')).list_inputs(data):
            hit = S.file_source(rel)
            if hit and hit.get('zone') not in (None, '*'):
                present.setdefault(hit['zone'], set()).add(hit['source'])
    except (OSError, AttributeError, TypeError):
        pass
    zones = {}
    pre = {}
    try:
        import scope_table
        summarize = scope_table.summarize
    except Exception:  # noqa: BLE001  (le périmètre est une extension : sans lui le verbe rend ce qu'il rendait)
        summarize = None
    for zone in sorted(index):
        e = index[zone] if isinstance(index[zone], dict) else {}
        cycle = str(e.get('cycle') or '')
        folder = os.path.join(base, zone, cycle) if CYCLE.match(cycle) else ''
        lists = {k: _read(os.path.join(folder, k + '.json')) if folder else [] for k in KINDS}      # SOG-0754 : chaque fichier de la zone est lu UNE fois (les espaces l'étaient deux) et sa liste est gardée pour le périmètre
        counts = {k: len(v) for k, v in lists.items()}
        spaces = lists['airspaces']
        if summarize:      # un RÉSUMÉ de quelques nombres, jamais les listes : le pic de mémoire du lanceur ne monte pas (mesuré : les listes de 84 zones gardées le portaient de 165 à 383 Mo)
            try:
                pre[zone] = summarize(lists, cycle if folder else None, counts)
            except Exception:  # noqa: BLE001
                summarize = None
        counts['fir'] = sum(1 for a in spaces if isinstance(a, dict) and str(a.get('type')) in ('FIR', 'UIR'))
        prefixes = tuple(p for p in (e.get('prefixes') or []) if isinstance(p, str) and 1 <= len(p) <= 4)
        mine = lambda held: sum(1 for k in held if k.startswith(prefixes)) if prefixes else 0
        meta = {}
        if folder:
            try:
                with open(os.path.join(folder, 'meta.json'), encoding='utf-8') as f:
                    meta = json.load(f) or {}
            except (OSError, ValueError):
                meta = {}
        zones[zone] = {'cycle': cycle or None, 'parserVersion': meta.get('parserVersion') if isinstance(meta, dict) else None, 'counts': counts, 'procedures': mine(held_proc), 'ground': mine(held_ground),
                       'procEmpty': sorted(k for k in empty_proc if prefixes and k.startswith(prefixes)),
                       'procReader': proc_reader(zone, mine(held_proc)),
                       'procSources': _kinds(data, [k for k in held_proc if prefixes and k.startswith(prefixes)]),
                       'sources': {'declared': list(S.sources_of(zone)) if S else [], 'present': sorted(present.get(zone, ()))},
                       'has': {'points': counts['points'] > 0, 'navaids': counts['navaids'] > 0, 'airways': counts['airways'] > 0, 'airspaces': counts['airspaces'] > 0, 'fir': counts['fir'] > 0,
                               'procedures': mine(held_proc) > 0, 'ground': mine(held_ground) > 0}}
    out = {'ok': True, 'zones': zones}
    try:      # SOG-0754 : le périmètre des cartes par zone et par couche (tools/scope_table.py, dérivation pure tools/scope_rows.py), à la demande ; jamais une panne en chaîne : sans lui, ni `scope` de zone ni `scope` global, le reste est inchangé
        import scope_table
        table = scope_table.build(data, readers=proc_readers.READERS, preread=pre)
        for st in table['states']:
            if st['zone'] in zones:
                zones[st['zone']]['scope'] = {'layers': st['layers']}
        out['scope'] = {'layers': table['definitions']['layers'], 'states': table['definitions']['layerStates'], 'gestures': table['definitions']['gestures']}
    except Exception:  # noqa: BLE001  (un fichier illisible, une zone inconnue, une erreur du module : le verbe rend ce qu'il rendait)
        for z in zones.values():
            z.pop('scope', None)
        out.pop('scope', None)
    return out


def check(a):
    """Contrôle d'arguments (→ 400 si None) : aucun."""
    return {} if a == {} or a is None else None


VERBS = {('base', 'coverage'): (coverage, check)}
