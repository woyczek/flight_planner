"""SOG-0738 : UNE SEULE définition du « réseau officiel » d'une zone, prise par le moteur (le repli X-Plane, `Nav._xplane_overlay`) ET par le verbe `xplane/build` (`tools/regen/xplane.py`).

Une zone a un réseau officiel si l'une de ses sources DÉCLARÉES, de rang PRIMAIRE, annonce des voies (les tables de `tools/regen/base_sources.py` et les profils : `SOURCE_FACTS`, `sources_of`, aucune liste de zones écrite ici) ET si sa base par genres, au dernier cycle, en a au moins MIN_OFFICIAL, soit UN (30 déc. 2026, l'ergonome : « sans réseau officiel » est un FAIT d'état, jamais un compte de tronçons : un petit État qui publie douze voies a un réseau officiel de douze voies ; X-Plane n'est qu'en secours, pour une zone dont l'AIP n'a rien donné au dernier cycle) (`fresh` : les tronçons lus dans le dossier du dernier cycle de la zone, jamais ceux d'un ancien jeu entier de repli, que le moteur lit encore faute de mieux : le JEU FIGÉ).

Ordre par zone : le réseau officiel ; sinon le repli X-Plane du poste (`data/local/xplane/net_<cycle>.json`) ; sinon le jeu figé. Le repli REMPLACE le jeu figé d'une zone (`freeze`) mais celui-ci n'est jamais purgé : il reste gardé dans `nav.frozen[zone]`, marqué « périmé » (`frozen: True` sur sa ligne de couverture), et resert (`restore`) quand le repli est vide ou illisible. Sans repli construit, rien ne change : aucune arête n'est retirée.
"""
import os

MIN_OFFICIAL = 1      # un tronçon lu au dernier cycle suffit : le réseau officiel est un fait d'état (`network_state`), plus un compte (avant le 30 déc. 2026 : 20)
FACTS = None      # (SOURCE_FACTS, sources_of) : par défaut ceux de tools/regen/base_sources.py, lus à la demande ; les cas posent des tables inventées


def _facts():
    if FACTS is not None:
        return FACTS
    from regen import base_sources as BS      # ici et non en tête : le moteur ne charge pas le socle du lanceur à l'import
    return BS.SOURCE_FACTS, BS.sources_of


def declared(zone):
    """Les sources de la zone, de rang primaire, qui annoncent des voies (liste vide : aucune source officielle de voies n'est déclarée)."""
    table, sources_of = _facts()
    return [s for s in sources_of(zone) if table.get(s, ('', '', ()))[0] == 'primary' and 'airways' in table[s][2]]


NIL_PARTS = ('3.1', '3.2', '3.3')
MAX_SET = 32 * 1024 * 1024


def _nil_sets(data):
    """[(profil, chemin du jeu le plus récent)] des profils primaires qui ne donnent pas de voies et dont la zone a un jeu : les seuls fichiers dont la preuve du NIL dépend."""
    if not data:
        return []
    try:
        from aip import sets, sources
        profiles = sources.load().values()
    except (ImportError, OSError, ValueError):
        return []
    out = []
    for p in profiles:
        try:      # un profil ou un dossier que l'on ne peut pas lire ne prouve rien
            if p.get('rank') != 'primary' or 'airways' in (p.get('contents') or ()):
                continue
            folder = os.path.join(str(data), 'sia', 'zones', p['zone'])
            rule = sets.Rule(p)
            names = [n for n in os.listdir(folder) if rule.dates_of(n) is not None]
            if names:
                out.append((p, os.path.join(folder, max(names, key=lambda n: (rule.dates_of(n)[rule.start].isoformat(), n)))))
        except Exception:
            continue
    return out


def nil_files(data):
    """L'empreinte des jeux dont dépend la preuve du NIL (chemin, date, taille) : le moteur la met dans celle de son contexte, qui est refait quand un jeu change."""
    out = []
    for _, path in _nil_sets(data):
        try:
            st = os.stat(path)
            out.append((path, st.st_mtime_ns, st.st_size))
        except OSError:
            continue
    return out


def nil_zones(data):
    """SOG-0745 : les zones dont la source PRIMAIRE PROUVE que ses sections de routes sont publiées NIL — le jeu le plus récent d'un profil primaire qui ne donne pas de voies (`contents` sans `airways`) dit, dans `routeSections`, lues sur les pages mêmes, que les trois sections 3.1, 3.2 et 3.3 sont `published-NIL`. Leur réseau officiel est VIDE et le repli se tait : ni X-Plane ni un jeu figé. Un jeu qui ne prouve pas les trois (sections non lues) : la zone n'y est pas, le repli joue comme avant. Ensemble vide sans `data` ou sans jeu lisible (fichier borné, jamais un lien)."""
    out = set()
    try:
        import safe_json
    except ImportError:
        return out
    for p, path in _nil_sets(data):
        try:      # le jeu est écrit sous data/ (non fiable) : une preuve que l'on ne peut pas lire ne prouve rien, et ne fait échouer ni le moteur ni le repli des autres zones
            if os.path.islink(path):
                continue
            g, why = safe_json.read(path, MAX_SET)
            sections = g.get('routeSections') if isinstance(g, dict) and not why else None
            parts = [x['part'] for x in sections if isinstance(x, dict) and isinstance(x.get('part'), str) and x.get('state') == 'published-NIL' and x.get('publishedNil') is True] if isinstance(sections, list) else []
            if sorted(parts) == list(NIL_PARTS):
                out.add(p['zone'])
        except Exception:
            continue
    return out


def route_sections(data, rel):
    """SOG-0764 : ce que le jeu `rel` (chemin relatif à data/sia/, tel que `Rule.sets_of` le donne) dit de ses sections de routes, pour la fiche : `{ nil: [parties prouvées NIL], unread: [parties de 3.1, 3.2, 3.3 non prouvées] }` (listes triées, une partie ne vient que de ses pages lues : `routeSections`, `published-NIL`, `publishedNil` vrai), ou None quand rien ne se prouve (pas de `data`, un chemin hors de data/sia, un lien, un fichier illisible ou borné, pas de liste `routeSections`). Même lecture que `nil_zones` (le fichier est écrit sous data/, non fiable) ; ne lève jamais."""
    try:
        import safe_json
        root = os.path.realpath(os.path.join(str(data), 'sia'))
        path = os.path.join(root, str(rel).replace(chr(92), '/'))
        if not data or not isinstance(rel, str) or os.path.islink(path) or os.path.commonpath([root, os.path.realpath(path)]) != root:
            return None
        g, why = safe_json.read(path, MAX_SET)
        sections = g.get('routeSections') if isinstance(g, dict) and not why else None
        if not isinstance(sections, list):
            return None
        nil = sorted({x['part'] for x in sections if isinstance(x, dict) and x.get('part') in NIL_PARTS and x.get('state') == 'published-NIL' and x.get('publishedNil') is True})
        return {'nil': nil, 'unread': [p for p in NIL_PARTS if p not in nil]}
    except Exception:
        return None


def network_state(zone, fresh, data=None):
    """Le FAIT d'état du réseau officiel d'une zone, `(état, cause)` : ('official', 'read') une source primaire déclarée annonce des voies ET `fresh` (les tronçons de sa base par genres au dernier cycle) en compte au moins MIN_OFFICIAL ; ('nil', 'proven') (avec `data`) sa source primaire PROUVE ses sections de routes NIL ; ('absent', 'nothing-read') une source est déclarée mais rien n'est lu au dernier cycle (prise ou lecture en échec, compte exigé, rien publié encore) ; ('absent', 'undeclared') aucune source primaire déclarée ne donne de voies. Une lecture PARTIELLE qui laisse des tronçons du dernier cycle est « officielle » : X-Plane ne les complète pas. Pure : le moteur (`Nav._xplane_overlay`) et le verbe `xplane/build` lisent LE MÊME fait."""
    if isinstance(fresh, int) and not isinstance(fresh, bool) and fresh >= MIN_OFFICIAL and declared(zone):
        return 'official', 'read'
    if data is not None and zone in nil_zones(data):
        return 'nil', 'proven'
    return 'absent', ('nothing-read' if declared(zone) else 'undeclared')


def is_official(zone, fresh, minimum=None, data=None):
    """La zone a un réseau officiel (`network_state` n'est pas « absent » ; `minimum` pose un autre plancher que MIN_OFFICIAL, pour les cas) : une source primaire déclarée annonce des voies ET `fresh` (les tronçons de sa base par genres au dernier cycle) en compte au moins MIN_OFFICIAL ; ou (SOG-0745, avec `data`) sa source primaire PROUVE ses sections de routes NIL : un réseau officiel VIDE."""
    return (isinstance(fresh, int) and not isinstance(fresh, bool) and fresh >= (MIN_OFFICIAL if minimum is None else minimum) and bool(declared(zone))) or (data is not None and zone in nil_zones(data))


def zones(coverage, minimum=None, data=None):
    """L'ensemble des zones officielles d'une couverture (`Nav.coverage`) ; `minimum` : le plancher (MIN_OFFICIAL, un tronçon, par défaut) ; avec `data`, les zones à réseau officiel VIDE prouvé NIL en plus (SOG-0745), même sans entrée dans la couverture."""
    return {c['zone'] for c in coverage if is_official(c['zone'], c.get('fresh'), minimum)} | (nil_zones(data) if data else set())


def fresh_of(count, cycle, latest, sources):
    """Le nombre de tronçons que le dernier cycle de la zone porte par genres : `count` si le jeu lu est celui du dernier cycle `latest` et vient de ses fichiers par genres (<zone>/<cycle>/airways.json), 0 si c'est un ancien cycle ou un fichier entier de repli."""
    return count if cycle and cycle == latest and sources and all(os.path.basename(os.path.dirname(str(s))) == cycle for s in sources) else 0


def freeze(nav, zone):
    """Sort du graphe les arêtes du jeu FIGÉ d'une zone (aucun tronçon du dernier cycle par genres) pour que le repli les remplace ; elles sont gardées dans `nav.frozen[zone]`, jamais perdues. [] si la zone a des tronçons du dernier cycle (ils restent : le repli s'ajoute, comme avant)."""
    if any((c.get('fresh') or 0) > 0 for c in nav.coverage if c['zone'] == zone):
        return []
    gone = [e for e in nav.edges if e.get('zone') == zone and e.get('src') != 'xplane']
    if gone:
        nav.edges = [e for e in nav.edges if not (e.get('zone') == zone and e.get('src') != 'xplane')]
        nav.__dict__.setdefault('frozen', {})[zone] = gone
        for c in nav.coverage:
            if c['zone'] == zone:
                c['frozen'] = True
    return gone


def restore(nav, zone, gone):
    """Remet le jeu figé quand le repli n'a rien donné (vide, ou aucune arête valide)."""
    nav.edges.extend(gone)
    nav.__dict__.get('frozen', {}).pop(zone, None)
    for c in nav.coverage:
        if c['zone'] == zone:
            c.pop('frozen', None)


def rollback(nav, frozen):
    """Une erreur a interrompu le repli : le jeu figé de CHAQUE zone retirée est remis et les arêtes du repli déjà posées pour elle sont ôtées (jamais un graphe sans ces zones)."""
    for zone, gone in frozen.items():
        if gone and zone in nav.__dict__.get('frozen', {}):      # a zone that is no more in nav.frozen was already put back by the loop: never twice
            nav.edges = [e for e in nav.edges if not (e.get('zone') == zone and e.get('src') == 'xplane')]
            restore(nav, zone, gone)
