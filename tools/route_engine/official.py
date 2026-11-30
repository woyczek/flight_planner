"""SOG-0738 : UNE SEULE définition du « réseau officiel » d'une zone, prise par le moteur (le repli X-Plane, `Nav._xplane_overlay`) ET par le verbe `xplane/build` (`tools/regen/xplane.py`).

Une zone a un réseau officiel si l'une de ses sources DÉCLARÉES, de rang PRIMAIRE, annonce des voies (les tables de `tools/regen/base_sources.py` et les profils : `SOURCE_FACTS`, `sources_of`, aucune liste de zones écrite ici) ET si sa base par genres, au dernier cycle, en a au moins MIN_OFFICIAL (`fresh` : les tronçons lus dans le dossier du dernier cycle de la zone, jamais ceux d'un ancien jeu entier de repli, que le moteur lit encore faute de mieux : le JEU FIGÉ).

Ordre par zone : le réseau officiel ; sinon le repli X-Plane du poste (`data/local/xplane/net_<cycle>.json`) ; sinon le jeu figé. Le repli REMPLACE le jeu figé d'une zone (`freeze`) mais celui-ci n'est jamais purgé : il reste gardé dans `nav.frozen[zone]`, marqué « périmé » (`frozen: True` sur sa ligne de couverture), et resert (`restore`) quand le repli est vide ou illisible. Sans repli construit, rien ne change : aucune arête n'est retirée.
"""
import os

MIN_OFFICIAL = 20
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


def is_official(zone, fresh, minimum=None):
    """La zone a un réseau officiel : une source primaire déclarée annonce des voies ET `fresh` (les tronçons de sa base par genres au dernier cycle) en compte au moins MIN_OFFICIAL."""
    return isinstance(fresh, int) and not isinstance(fresh, bool) and fresh >= (MIN_OFFICIAL if minimum is None else minimum) and bool(declared(zone))


def zones(coverage, minimum=None):
    """L'ensemble des zones officielles d'une couverture (`Nav.coverage`) ; `minimum` : le seuil (20 par défaut ; les cas d'une base inventée le baissent)."""
    return {c['zone'] for c in coverage if is_official(c['zone'], c.get('fresh'), minimum)}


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
