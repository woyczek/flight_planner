"""Télécharger et purger les sources brutes d'une zone, SANS FENÊTRE (jeu « base » du lanceur ; DECISIONS de frame/aerodb du 30 octobre 2026 ;
frame/aerodb/INTEGRATION.md « Fetching and purging the sources on the workstation ») — chargé par regen_jobs.load_verbs(). Bibliothèque standard seulement.

Deux verbes, qui complètent `base/build` (tools/regen/base.py) : les sources brutes n'ont plus leur place dans le dépôt des données (elles se retélécharge
et se reconstruisent), le module Données les télécharge et les purge par zone.

`base/fetch`, arguments `{ zones: [identifiants], personal?: [sources] }` (rien d'autre : 400). Pour chaque zone, les sources de kind « download » du catalogue
(shared/aero_zones.js, reflété ici par SOURCES / sources_of) sont téléchargées par tools/aero_fetch.py (aucun téléchargement n'est recopié) à l'endroit où il écrit
aujourd'hui, data/sia/… : openaip (le pays de la zone, couche par couche), faa et faaclass (us), enaire (es, SEULEMENT si « enaire » est dans `personal`, sinon
state 'skipped', error 'personal'), ukmil (gb), navcan (ca), nat (nat). Les sources manual / pdf (sia, nats, dircam) ne sont jamais téléchargées : state 'manual'
(error 'manual'), avec leur adresse https dans le résultat. Les sources local (xplane) et computed (mora) ne sont pas de ce travail : elles n'apparaissent ni dans la
vue ni dans le résultat. AUCUN commit (décision du 30 octobre) : les sources brutes sont ignorées par git (tools/data_template/.gitignore). Annulation entre deux fichiers
(openaip : entre deux couches ; faa : entre deux couches) ; une source en échec n'arrête pas les autres.
  Vue (GET regen/job?id=) : `zones: { <zone>: { state ('waiting' | 'fetching' | 'done' | 'failed' | 'cancelled'), done, total, error?, sources: { <source>: { state
  ('downloaded' | 'unchanged' | 'failed' | 'skipped' | 'manual'), files?, bytes?, error?, status?, message? (la phrase de l'échec, adresse essayée comprise, 240 signes au plus : SOG-0368), pages? { read, of, missing? } et stopped? (le refus de l'hôte : une prise par pages), edition?, from?, datedBy?, deposited? } } } }` ; step « N zones sur M », done / total en zones (unit 'zones').
  Par zone, done / total = sources téléchargeables essayées n / m (une source 'skipped' n'est pas comptée) ; `sources` porte aussi, dès le départ, les sources 'manual'
  et 'skipped'. 'downloaded' : au moins un fichier écrit ; 'unchanged' : rien n'a changé (304, ou contenu identique) ; 'failed' : une erreur (les fichiers obtenus quand même
  sont comptés). Une zone est 'failed' si une de ses sources a échoué (`error` = le code de la première), sinon 'done'. Codes d'une source : 'network', 'http' (+ status),
  'parse', 'personal', 'manual', 'absent'. Une couche qu'openAIP n'a pas pour un pays (403 / 404) est absente, jamais un échec : demandée sans ligne dans la console du
  lanceur, dite en UNE ligne du journal pour tout le passage, mémorisée pour le cycle AIRAC hors de data/ (tools/.openaip_absent.json) et pas redemandée avant le cycle
  suivant ; un pays sans aucun export (ou une zone sans code de deux lettres : cyn, kas, sol) : la source 'skipped', 'absent', la zone 'done'. Un 5xx, un délai ou une
  réponse illisible restent des échecs, dits par fichier.
  Résultat : `{ ok, fetched: [zones où quelque chose a changé], unchanged: [zones sans échec où rien n'a changé], failed: [{ zone, source, error, status? }], manual: [{ zone,
  source, url?, name: [fr, en, de, es] }], outside_sync: n, absent: ['kh_asp', …], sources: { sia | nats | enaire: { cycle | null, current, stale } } (aussi dans la vue
  dès le départ : le cycle que le poste détient par source datée, tools/aero_cycles.py), warnings: [{ code: 'outside-sync', count: n }], reason? }` ; `outside_sync` = les fichiers SUIVIS par git dans data/ que
  ce travail a modifiés (git ls-files : suivi = présent dans l'index) ; 0 : pas d'avertissement ; reason : 'partial', 'failed', 'cancelled', 'nothing-to-fetch' (aucune source à essayer :
  ok est alors faux).

`base/purge`, arguments `{ zones: [identifiants], what?: ['sources', 'caches'] (les deux par défaut), dry?: vrai }` (rien d'autre : 400). Retire les fichiers sources de la zone sous
data/sia/ (ceux que file_source lui attribue : openaip/<cc>_*, aixm5/LE_* pour es, geojson/faa_* pour us, zones/<zone>/*, et pour fr les fichiers AIXM / XML_SIA / sia-airspaces /
miam-*.xml de la racine) et ses caches sous data/local/ (fr : local/eaip/). JAMAIS sia/base/ ni proc/ (on ne les parcourt pas), JAMAIS un fichier SUIVI par git (il quitterait le dépôt pour
tous les postes : gardé et compté, warning 'kept-tracked' avec `count`), jamais un lien ni un chemin qui sort de data/sia ou data/local. Purger fr ajoute le warning 'shared-fr' (les contours des FIR
de France, lus dans XML_SIA, servent la construction de toutes les zones). `dry` : même vue, même résultat, rien n'est retiré.
  Vue : `zones: { <zone>: { state ('waiting' | 'purging' | 'done' | 'failed'), files, bytes, error? } }`, step « N zones sur M » ; une annulation laisse les zones pas atteintes 'waiting'.
  Résultat : `{ ok, removed: { <zone>: { files, bytes } }, warnings: [{ code, count? }], reason? }` ; reason : 'partial', 'failed', 'cancelled' ; codes d'avertissement : 'kept-tracked',
  'shared-fr', 'unsafe-path' (un chemin refusé par le contrôle de confinement, jamais retiré).
Crochets des essais (ctx, jamais posés par le lanceur) : data, git_cmd, git_env comme partout ; le réseau d'essai passe par aero_fetch.get / aero_fetch.<fournisseur> remplacés.
"""
import datetime
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import types
import unicodedata
import zipfile
import zip_guard

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import aero_cycles  # noqa: E402  (le cycle AIRAC que le poste détient pour chaque source datée)
import aero_fetch  # noqa: E402  (le téléchargement lui-même : jamais recopié ici)
import edition_gate  # noqa: E402  (le portillon d'édition : un jeu de l'édition en vigueur tenu et vérifié ne demande rien au réseau)
import data_sync  # noqa: E402  (data_path : la règle des chemins de data/, pour base/pickup)
import regen_jobs  # noqa: E402  (le socle : inside, la règle commune des purges)
from regen import slices as SL  # noqa: E402  (les tranches de prise : l'argument fermé `slices`, jamais une tranche venue d'une page)

ZONES_GEO = 'shared/carto/aero_zones_geo.js'
ZONE_ID = re.compile(r'^[a-z0-9_-]{2,12}$')
MAX_ZONES = 60                  # comme base/build
UNAVAILABLE = {'ukmil': '2025-11'}      # SOG-0273 : les sources que l'éditeur ne publie plus (base_cycle.UNAVAILABLE et le catalogue disent la même chose, K185) : leur échec n'en est pas un
MIN_GAP = {('base', 'fetch'): 30}  # openAIP, la FAA, ENAIRE… : pas deux départs coup sur coup (30 s)


# ----------------------------------------------------------------------------------------------------------------------- le miroir de shared/aero_zones.js
# Le catalogue des sources et la règle « fichier → zone, source » vivent dans la page (shared/aero_zones.js). Le lanceur n'a pas de navigateur ici : il en tient ce miroir, que le banc K52
# compare au fichier (identifiants, kind, personal, adresses, noms ×4, sources de chaque zone, file_source sur des chemins d'essai). Modifier l'un SANS l'autre fait échouer K52.
def _src(kind, label, link='', personal='', provider='', args=()):
    """Une source : kind (download | manual | pdf | local | computed), label [fr, en, de, es], link (adresse, ou ''), personal ('' | 'licence' | 'xplane'), provider et args (aero_fetch, 'download' seulement)."""
    return {'kind': kind, 'label': tuple(label), 'link': link, 'personal': personal, 'provider': provider, 'args': tuple(args)}


SOURCES = {
    'sia': _src('manual', (
            'SIA France — AIXM 4.5 et XML_SIA (cycle AIRAC)',
            'SIA France — AIXM 4.5 and XML_SIA (AIRAC cycle)',
            'SIA Frankreich — AIXM 4.5 und XML_SIA (AIRAC-Zyklus)',
            'SIA Francia — AIXM 4.5 y XML_SIA (ciclo AIRAC)')),
    'dircam': _src('pdf', (
            'DIRCAM — MILAIP ENR 5.7 (axes de ravitaillement en vol)',
            'DIRCAM — MILAIP ENR 5.7 (air refuelling tracks)',
            'DIRCAM — MILAIP ENR 5.7 (Luftbetankungsstrecken)',
            'DIRCAM — MILAIP ENR 5.7 (ejes de reabastecimiento en vuelo)'), link='https://www.dircam.dsae.defense.gouv.fr/fr/milaip'),
    'openaip': _src('download', (
            'openAIP — export du pays',
            'openAIP — country export',
            'openAIP — Länderexport',
            'openAIP — exportación del país'), provider='openaip'),
    'enaire': _src('download', (
            'ENAIRE — AIP Espagne (AIXM 5.1)',
            'ENAIRE — Spain AIP (AIXM 5.1)',
            'ENAIRE — AIP Spanien (AIXM 5.1)',
            'ENAIRE — AIP España (AIXM 5.1)'), personal='licence', provider='enaire'),
    'airnav': _src('download', (
            'AirNav Ireland — eAIP Irlande (points et routes RNAV)',
            'AirNav Ireland — Irish eAIP (points and RNAV routes)',
            'AirNav Ireland — eAIP Irland (Punkte und RNAV-Strecken)',
            'AirNav Ireland — eAIP Irlanda (puntos y rutas RNAV)'), personal='licence', provider='airnav'),
    'lgs': _src('download', (
            'Latvijas Gaisa Satiksme — eAIP Lettonie (points et routes RNAV)',
            'Latvijas Gaisa Satiksme — Latvian eAIP (points and RNAV routes)',
            'Latvijas Gaisa Satiksme — eAIP Lettland (Punkte und RNAV-Strecken)',
            'Latvijas Gaisa Satiksme — eAIP Letonia (puntos y rutas RNAV)'), personal='licence', provider='lgs'),
    'avinor': _src('download', (
            'Avinor — eAIP Norvège (points et routes RNAV)',
            'Avinor — Norwegian eAIP (points and RNAV routes)',
            'Avinor — eAIP Norwegen (Punkte und RNAV-Strecken)',
            'Avinor — eAIP Noruega (puntos y rutas RNAV)'), personal='licence', provider='avinor'),
    'faa': _src('download', (
            'FAA — zones à usage spécial, routes militaires, points et voies (NASR)',
            'FAA — special use airspace, military routes, fixes and airways (NASR)',
            'FAA — Sonderlufträume, Militärrouten, Punkte und Luftstraßen (NASR)',
            'FAA — espacios de uso especial, rutas militares, puntos y aerovías (NASR)'), provider='faa', args=('sua', 'mtr', 'nasr')),
    'faaclass': _src('download', (
            'FAA — classes d’espace (B, C, D, E)',
            'FAA — airspace classes (B, C, D, E)',
            'FAA — Luftraumklassen (B, C, D, E)',
            'FAA — clases de espacio (B, C, D, E)'), provider='faa', args=('class',)),
    'nats': _src('manual', (
            'NATS — AIP Royaume-Uni (AIXM 5.1)',
            'NATS — UK AIP (AIXM 5.1)',
            'NATS — AIP Vereinigtes Königreich (AIXM 5.1)',
            'NATS — AIP Reino Unido (AIXM 5.1)'), link='https://nats-uk.ead-it.com/cms-nats/opencms/en/Publications/digital-datasets/', personal='licence'),
    'navpt': _src('download', (
            'NAV Portugal — eAIP Portugal (points et routes)',
            'NAV Portugal — Portuguese eAIP (points and routes)',
            'NAV Portugal — eAIP Portugal (Punkte und Strecken)',
            'NAV Portugal — eAIP Portugal (puntos y rutas)'), personal='licence', provider='navpt'),
    'avians': _src('download', (
            'Avians — eAIP Islande (points et routes)',
            'Avians — Icelandic eAIP (points and routes)',
            'Avians — eAIP Island (Punkte und Strecken)',
            'Avians — eAIP Islandia (puntos y rutas)'), personal='licence', provider='avians'),
    'aimbe': _src('manual', (      # SOG-0541 : l'ENR 3.2 de l'AIP de Belgique et du Luxembourg, un PDF déposé à la main (tools/aim_be_enr.py)
            'AIM Belgique — AIP Belgique et Luxembourg (ENR 3.2, routes RNAV)',
            'AIM Belgium — AIP Belgium and Luxembourg (ENR 3.2, RNAV routes)',
            'AIM Belgien — AIP Belgien und Luxemburg (ENR 3.2, RNAV-Strecken)',
            'AIM Bélgica — AIP Bélgica y Luxemburgo (ENR 3.2, rutas RNAV)'), personal='licence'),
    'austrocontrol': _src('manual', (      # SOG-0743 : un État qui n'est qu'un profil (frame/aerodb/sources/austrocontrol.json) ; les mots de shared/aero_zones.js (K52)
            'Austro Control GmbH - AIP AUSTRIA',
            'Austro Control GmbH - AIP AUSTRIA',
            'Austro Control GmbH - AIP AUSTRIA',
            'Austro Control GmbH - AIP AUSTRIA'), personal='licence'),
    'eans': _src('download', ('EANS - AIP Estonia', 'EANS - AIP Estonia', 'EANS - AIP Estland', 'EANS - AIP Estonia'), personal='licence', provider='eans'),
    'fintraffic': _src('download', (      # SOG-0743 : un État qui n'est qu'un profil (frame/aerodb/sources/fintraffic.json) ; les mots de shared/aero_zones.js (K52)
            'FINTRAFFIC ANS - AIP FINLAND',
            'FINTRAFFIC ANS - AIP FINLAND',
            'FINTRAFFIC ANS - AIP FINLAND',
            'FINTRAFFIC ANS - AIP FINLAND'), personal='licence', provider='fintraffic'),
    'skyguide': _src('manual', (
            'Skyguide - AIP Suisse (ENR 3.2, routes RNAV)',
            'Skyguide - Switzerland AIP (ENR 3.2, RNAV routes)',
            'Skyguide - AIP Schweiz (ENR 3.2, RNAV-Strecken)',
            'Skyguide - AIP Suiza (ENR 3.2, rutas RNAV)'), personal='licence'),
    'enav': _src('manual', (
            'ENAV - AIP Italie (ENR 3.2, routes RNAV)',
            'ENAV - Italy AIP (ENR 3.2, RNAV routes)',
            'ENAV - AIP Italien (ENR 3.2, RNAV-Strecken)',
            'ENAV - AIP Italia (ENR 3.2, rutas RNAV)'), personal='licence'),
    'naviair': _src('manual', (
            'Naviair - AIP Danemark (ENR 3.2, routes RNAV)',
            'Naviair - Denmark AIP (ENR 3.2, RNAV routes)',
            'Naviair - AIP Dänemark (ENR 3.2, RNAV-Strecken)',
            'Naviair - AIP Dinamarca (ENR 3.2, rutas RNAV)'), personal='licence'),
    'lfv': _src('manual', (
            'LFV — AIP Suède (eAIP hors ligne : points ENR 4.4, routes RNAV ENR 3.2)',
            'LFV — Sweden AIP (offline eAIP: ENR 4.4 points, ENR 3.2 RNAV routes)',
            'LFV — AIP Schweden (Offline-eAIP: ENR-4.4-Punkte, ENR-3.2-RNAV-Strecken)',
            'LFV — AIP Suecia (eAIP sin conexión: puntos ENR 4.4, rutas RNAV ENR 3.2)'), link='https://aro.lfv.se/Editorial/View/IAIP?folderId=4', personal='licence'),
    'ukmil': _src('download', (
            'UK Mil AIP — ENR 5.2 : basse altitude, VATA, ravitaillement (AARA)',
            'UK Mil AIP — ENR 5.2: low flying, VATA, air-to-air refuelling (AARA)',
            'UK Mil AIP — ENR 5.2: Tiefflug, VATA, Luftbetankung (AARA)',
            'UK Mil AIP — ENR 5.2: baja altura, VATA, reabastecimiento (AARA)'), link='https://www.aidu.mod.uk/aip/aipVolumes.html', provider='ukmil'),
    'enr51': _src('download', (
            'ENR 5.1 et 1.7, les cinq pages des routes de l’eAIP de France et la liste des codes des hélistations (SIA) : nature du danger, organisme et conditions des zones P, R, D, tableau des niveaux, routes, codes',
            'ENR 5.1 and 1.7, the five route pages of the French eAIP and the list of the heliport codes (SIA): nature of the danger, authority and conditions of the P, R, D areas, table of levels, routes, codes',
            'ENR 5.1 und 1.7, die fünf Streckenseiten des französischen eAIP und die Liste der Hubschrauberlandeplatz-Codes (SIA): Art der Gefahr, Stelle und Bedingungen der P-, R-, D-Gebiete, Tabelle der Flugflächen, Strecken, Codes',
            'ENR 5.1 y 1.7, las cinco páginas de rutas del eAIP de Francia y la lista de códigos de helipuertos (SIA): naturaleza del peligro, organismo y condiciones de las zonas P, R, D, tabla de niveles, rutas, códigos'), link='https://www.sia.aviation-civile.gouv.fr/', provider='enr51'),
    'dfs': _src('download', (
            'DFS — routes ATS, points, balises, espaces, terrains et pistes de l’Allemagne (AIXM 5.1, jeux « ED Routes », « ED Waypoints », « ED Navaids », « ED Airspace », « ED AirportHeliport », « ED Runway »)',
            'DFS — Germany ATS routes, points, navaids, airspaces, aerodromes and runways (AIXM 5.1, datasets “ED Routes”, “ED Waypoints”, “ED Navaids”, “ED Airspace”, “ED AirportHeliport”, “ED Runway”)',
            'DFS — ATS-Strecken, Punkte, Funkfeuer, Lufträume, Flugplätze und Pisten Deutschlands (AIXM 5.1, Datensätze „ED Routes“, „ED Waypoints“, „ED Navaids“, „ED Airspace“, „ED AirportHeliport“, „ED Runway“)',
            'DFS — rutas ATS, puntos, ayudas, espacios, aeródromos y pistas de Alemania (AIXM 5.1, conjuntos «ED Routes», «ED Waypoints», «ED Navaids», «ED Airspace», «ED AirportHeliport», «ED Runway»)'), link='https://aip.dfs.de/datasets/', provider='dfs'),
    'navcan': _src('download', (
            'NAV CANADA — manuel des espaces aériens désignés (DAH)',
            'NAV CANADA — Designated Airspace Handbook (DAH)',
            'NAV CANADA — Designated Airspace Handbook (DAH)',
            'NAV CANADA — Designated Airspace Handbook (DAH)'), link='https://www.navcanada.ca/en/aeronautical-information/operational-guides.aspx', provider='navcan'),
    'nat': _src('download', (
            'Tracks NAT du jour (Shanwick, Gander)',
            'Today’s NAT tracks (Shanwick, Gander)',
            'NAT-Tracks des Tages (Shanwick, Gander)',
            'Tracks NAT del día (Shanwick, Gander)'), link='https://nms.aim.faa.gov/nat', provider='nat'),
    'xplane': _src('local', (
            'X-Plane — données de navigation du simulateur',
            'X-Plane — simulator navigation data',
            'X-Plane — Navigationsdaten des Simulators',
            'X-Plane — datos de navegación del simulador'), personal='xplane'),
    'mora': _src('computed', (
            'MORA calculée (relief, sommets OpenStreetMap, obstacles)',
            'Computed MORA (terrain, OpenStreetMap peaks, obstacles)',
            'Berechnete MORA (Relief, OSM-Gipfel, Hindernisse)',
            'MORA calculada (relieve, cumbres OSM, obstáculos)')),
}

# SOG-0369 (16 nov. 2026, décision de l'ergonome) : trois faits par source, lus par la liste du cycle (base_cycle) et miroir de shared/aero_zones.js (K52) :
# rank « primary » (l'éditeur officiel) | « secondary » (communautaire ou dérivé : ne dit jamais « à jour » à sa place) ; rhythm « airac » (un fichier par cycle de 28 jours) | « editions » (publié par éditions : jamais en retard du seul fait du cycle) |
# « daily » (rendu chaque jour : routes NAT) | « none » (aucun rythme connu : jamais « périmé », il dit son âge) ; content : ce que la source donne (vocabulaire CONTENTS).
CONTENTS = ('airspace', 'aerodromes', 'navaids', 'points', 'vfr_points', 'airways', 'obstacles', 'aar_tracks', 'mil_routes', 'nat_tracks', 'mora')
RANKS = ('primary', 'secondary')
RHYTHMS = ('airac', 'editions', 'daily', 'none')
HANDS = {'dircam': 'only', 'ukmil': 'fallback', 'openaip': 'fallback', 'faa': 'fallback', 'faaclass': 'none', 'dfs': 'none', 'enr51': 'none', 'navcan': 'none', 'nat': 'none', 'xplane': 'none', 'mora': 'none'}      # SOG-0368 : « only » (le lanceur n'essaie rien : le fichier se prend à la main ; NAV Portugal aussi, SOG-0318), « fallback » (prise seule, le dépôt à la main n'est qu'un repli après un échec), « none » ; miroir de `hand` de shared/aero_zones.js (K52)
SOURCE_FACTS = {
    'dircam': ('primary', 'none', ('aar_tracks',)),
    'openaip': ('secondary', 'none', ('airspace', 'aerodromes', 'navaids', 'vfr_points')),
    'faa': ('primary', 'airac', ('airspace', 'mil_routes', 'points', 'navaids', 'airways')),
    'faaclass': ('primary', 'airac', ('airspace',)),
    'ukmil': ('primary', 'editions', ('airspace', 'aar_tracks')),
    'dfs': ('primary', 'airac', ('airspace', 'aerodromes', 'points', 'navaids', 'airways')),
    'enr51': ('primary', 'airac', ('airspace',)),
    'navcan': ('primary', 'editions', ()),
    'nat': ('primary', 'daily', ('nat_tracks',)),
    'xplane': ('secondary', 'none', ('airspace', 'navaids', 'points', 'airways', 'mora')),
    'mora': ('secondary', 'none', ('mora',)),
}
hand_of = aero_cycles._profiles.hand_of      # SOG-0741: the hand from the ordered list of the ways in (aip/sources.py: one function, said once, read by the tables here and by the index of the screen)


for _sid, _p in aero_cycles.PROFILES.items():      # SOG-0741 (0b): what a PROFILE says (frame/aerodb/sources/<id>.json) is DERIVED, never written here: the three facts, the hand (a deposit is « only », a fetch « fallback »), and a source with no entry below gets a plain one (its label is the publisher and the State as the profile gives them: the four languages come with the index of the screen)
    SOURCE_FACTS[_sid] = (_p['rank'], _p['cadence'], tuple(_p['contents']))
    HANDS[_sid] = hand_of(_p['intake'])
    if _sid not in SOURCES:
        SOURCES[_sid] = _src('manual', (f"{_p['publisher']} - AIP {_p['country']}",) * 4, personal='licence' if _p['licence'] == 'personal' else '')
for _sid, (_rank, _rhythm, _content) in SOURCE_FACTS.items():
    SOURCES[_sid].update(rank=_rank, rhythm=_rhythm, content=_content, hand=HANDS[_sid])
assert set(HANDS) == set(SOURCES) and set(HANDS.values()) <= {'only', 'fallback', 'none'} and set(SOURCE_FACTS) == set(SOURCES) and all(r in RANKS and h in RHYTHMS and set(c) <= set(CONTENTS) for r, h, c in SOURCE_FACTS.values())

COMMON = ('openaip', 'mora', 'xplane')
OWN = {'nat': ('nat', 'xplane')}  # zones hors pays : leurs seules sources
EXTRA = {'fr': ('dircam', 'enr51'), 'de': ('dfs',), 'gb': ('ukmil',), 'us': ('faa', 'faaclass'), 'ca': ('navcan',)}
for _sid, _p in aero_cycles.PROFILES.items():
    _here = EXTRA.get(_p['zone'], ())      # SOG-0741: the sources of a zone that profiles declare come FIRST (the order of NATS before UK Mil is the one it had), then the ones that are written
    EXTRA[_p['zone']] = (*[x for x in _here if x in aero_cycles.PROFILES], _sid, *[x for x in _here if x not in aero_cycles.PROFILES])
SIA_ROOT = re.compile(r'^(AIXM4\.5_all_FR_OM_|XML_SIA_|sia-airspaces-)\d{4}-\d{2}-\d{2}\.xml\Z', re.I | re.A)


def sources_of(zone):
    """Sources d'une zone : les siennes (zone océanique), sinon celles du pays puis les communes (AeroZones.sourcesOf)."""
    return OWN.get(zone) or (*EXTRA.get(zone, ()), *COMMON)


def file_source(rel):
    """Zone et source d'un fichier du dossier SIA (chemin relatif : « openaip/gb_asp.geojson ») : { zone, source } ; zone '*' pour mora.csv ; None si inconnu
    (AeroZones.fileSource, règle pour règle)."""
    p = str(rel).replace('\\', '/')
    name = p.split('/')[-1]
    if '/' not in p:
        if SIA_ROOT.search(name):
            return {'zone': 'fr', 'source': 'sia'}
        if re.search(r'^miam-enr-5-7-tracks\.xml\Z', name, re.I | re.A):
            return {'zone': 'fr', 'source': 'dircam'}
        if re.search(r'^mora\.csv\Z', name, re.I | re.A):
            return {'zone': '*', 'source': 'mora'}
        return None
    parts = p.split('/')
    d, sub = parts[0], (parts[1] if len(parts) > 1 else '')
    if d == 'openaip':
        m = re.search(r'^([a-z]{2})_', name, re.I | re.A)
        return {'zone': m.group(1).lower(), 'source': 'openaip'} if m else None
    if d == 'aixm5' and re.search(r'^LE_', name, re.I | re.A):
        return {'zone': 'es', 'source': 'enaire'}
    if d == 'geojson' and re.search(r'^faa_class', name, re.I | re.A):
        return {'zone': 'us', 'source': 'faaclass'}
    if d == 'geojson' and re.search(r'^faa_', name, re.I | re.A):
        return {'zone': 'us', 'source': 'faa'}
    # zones/<zone>/<source>_… : fichier d'une source nommée (ukmil_…) ; sinon la source déposée à la main de la zone
    m = re.search(r'^([a-z][a-z0-9]*)[_-]', name, re.I | re.A)      # SOG-0462 : un chiffre peut suivre (« enr51_fr_… »)
    pre = m.group(1).lower() if m else ''
    if d == 'zones' and sub and pre and pre in sources_of(sub):
        return {'zone': sub, 'source': pre}
    if d == 'zones' and sub:
        return {'zone': sub, 'source': next((s for s in sources_of(sub) if SOURCES[s]['kind'] == 'manual' and s != 'sia'), 'manual')}
    return None


def zone_ids(root=None):
    """Identifiants des zones (clés de window.AERO_ZONES_GEO, shared/carto/aero_zones_geo.js) ; vide si le fichier ne se lit pas."""
    try:
        with open(os.path.join(root or ROOT, *ZONES_GEO.split('/')), encoding='utf-8') as f:
            text = f.read()
        obj = json.loads(text[text.index('{', text.index('AERO_ZONES_GEO')):text.rindex('}') + 1])
        return [k for k in obj if ZONE_ID.match(k)]
    except (OSError, ValueError):
        return []


_IDS = []


def _zones_arg(a):
    """Les zones d'un argument : liste de 1 à MAX_ZONES identifiants de la liste des zones, sans doublon, en minuscules ; None si refusée."""
    if not isinstance(a.get('zones'), list):
        return None
    zones = [z.strip().lower() if isinstance(z, str) else z for z in a['zones']]
    if not _IDS:
        _IDS.extend(zone_ids())
    if not 1 <= len(zones) <= MAX_ZONES or any(not isinstance(z, str) or z not in _IDS for z in zones) or len(set(zones)) != len(zones):
        return None
    return zones


def check_fetch(a):
    """Contrôle des arguments de base/fetch (→ 400 si None) : { zones: [identifiants], personal?: [identifiants de sources du catalogue], slices?: [tranches de la liste fermée, regen/slices.py TAKEN] } et rien d'autre.
    Aucun chemin, aucune adresse, aucune commande ne vient de la page. `slices` borne la prise aux couches et aux sources qui donnent ces tranches ; absent, tout ce que le pays télécharge est pris, comme avant."""
    if not isinstance(a, dict) or not set(a) <= {'zones', 'personal', 'slices', 'gesture'} or not isinstance(a.get('gesture', True), bool):
        return None
    slc = SL.normalize(a['slices']) if 'slices' in a else None
    if 'slices' in a and slc is None:
        return None
    zones = _zones_arg(a)
    personal = a.get('personal', [])
    if zones is None or not isinstance(personal, list) or len(personal) > aero_cycles.MAX_PERSONAL:
        return None
    personal = [p.strip().lower() if isinstance(p, str) else p for p in personal]
    if any(not isinstance(p, str) or p not in SOURCES for p in personal):
        return None
    return {'zones': zones, 'personal': sorted(set(personal)), **({'slices': slc} if slc else {}), **({'gesture': True} if a.get('gesture') is True else {})}      # `gesture` : un booléen FERMÉ, gardé seulement s'il est vrai (le geste « Mettre à jour » du pilote : seul lui prend la liste des hélistations, jamais une prise d'office)


WHAT = ('sources', 'caches')


def check_purge(a):
    """Contrôle des arguments de base/purge (→ 400 si None) : { zones, what?: ['sources', 'caches'] (1 ou 2, sans doublon), dry?: vrai / faux } et rien d'autre."""
    if not isinstance(a, dict) or not set(a) <= {'zones', 'what', 'dry'}:
        return None
    zones = _zones_arg(a)
    what = a.get('what', list(WHAT))
    if zones is None or not isinstance(what, list) or not 1 <= len(what) <= 2 or any(w not in WHAT for w in what) or len(set(what)) != len(what):
        return None
    if not isinstance(a.get('dry', False), bool):
        return None
    return {'zones': zones, 'what': [w for w in WHAT if w in what], 'dry': a.get('dry', False)}


# ----------------------------------------------------------------------------------------------------------------------- aides communes : la vue, git
class _View:
    """Les zones de la vue du travail (job.data['zones']) : chaque mise à jour REMPLACE l'entrée de la zone et le dict d'ensemble par une copie, jamais un dict que la route
    de lecture du lanceur est en train de sérialiser (une écriture en place lèverait « dictionary changed size during iteration » dans son fil)."""

    def __init__(self, job, zones):
        self.job, self.z = job, dict(zones)
        job.data['zones'] = dict(self.z)

    def set(self, zone, **fields):
        self.z[zone] = {**self.z[zone], **fields}
        self.job.data['zones'] = dict(self.z)

    def source(self, zone, source, entry):
        self.set(zone, sources={**self.z[zone]['sources'], source: entry})


def _git(ctx, *args):
    """git -C data … avec les crochets du lanceur (git_cmd, git_env : data_sync) ; des chemins littéraux (GIT_LITERAL_PATHSPECS), jamais des motifs."""
    data, git_cmd, git_env = ctx['data'], ctx.get('git_cmd'), ctx.get('git_env')
    cmd = list(git_cmd('-C', data, *args)) if git_cmd else ['git', '-C', data, *args]
    # environnement réduit (regen_jobs.git_child_env : sans question, chemins littéraux) ; jamais tout celui du lanceur
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, env=regen_jobs.git_child_env())


def tracked_among(ctx, rels):
    """Parmi ces chemins (relatifs à data/, avec « / »), ceux que git SUIT dans data/ (présents dans l'index : `git ls-files`, le même verdict que `--error-unmatch` fichier par fichier,
    en un appel par centaine), en minuscules (la casse d'un index de Windows ne fait pas foi). Pas de dépôt (data/.git absent) : aucun. Lève RuntimeError si git échoue : on ne
    devine pas ce qui est suivi."""
    rels = sorted(set(rels))
    if not rels or not os.path.exists(os.path.join(ctx['data'], '.git')):
        return set()
    out = set()
    for i in range(0, len(rels), 100):
        try:
            p = _git(ctx, 'ls-files', '-z', '--', *rels[i:i + 100])
        except (OSError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(f'git: {str(e)[:150]}') from e
        if p.returncode != 0:
            raise RuntimeError('git ls-files: ' + (p.stderr or p.stdout).strip()[:150])
        out |= {x.replace('\\', '/').lower() for x in p.stdout.split('\0') if x}
    return out


def _is_tracked(rel, tracked):
    return rel.replace('\\', '/').lower() in tracked


def _step(job, done, total):
    job.step(f'{done} zones sur {total}', done, total, 'zones')


# ----------------------------------------------------------------------------------------------------------------------- base/fetch
# où aero_fetch écrit, par fournisseur (data/sia/…) : la même arborescence que file_source lit (le banc K52 le vérifie)
FOLDERS = {'openaip': 'sia/openaip', 'faa': 'sia/geojson', 'enaire': 'sia/aixm5', 'ukmil': 'sia/zones/gb', 'dfs': 'sia/zones/de', 'enr51': 'sia/zones/fr', 'airnav': 'sia/zones/ie', 'navpt': 'sia/zones/pt', 'avians': 'sia/zones/is', 'lgs': 'sia/zones/lv', 'avinor': 'sia/zones/no', 'fintraffic': 'sia/zones/fi', 'eans': 'sia/zones/ee', 'navcan': 'sia/zones/ca', 'nat': 'sia/zones/nat'}
# les messages de tools/aero_fetch.py (des textes, pas des codes) rangés en codes ; HTTP d'abord, puis ce qui est une forme de réponse inattendue
HTTP_RE = re.compile(r'\bHTTP(?: Error)? (\d{3})\b')
PARSE_RE = re.compile(r'illisible|aucun|introuvable|chang[ée]|invalide|inconnu|service FAA|Expecting|JSON|decod|Extra data|Unterminated', re.I)


def said(text, ctx=None, n=240):
    """Une phrase d'échec rendue à l'écran (SOG-0368, `message` et `stopped` d'une source) : clean_error (secrets, jetons, adresses de courriel), PUIS les caractères de contrôle (Cc : une tabulation ou un saut de ligne devient une espace) et les marques de format (Cf : U+202E et les autres
    marques bidirectionnelles, U+200B…) sont retirés — un hôte tiers ne fait ni inverser ni masquer un bout de la phrase —, PUIS `n` signes au plus."""
    out = regen_jobs.clean_error(str(text), ctx)
    out = ''.join(' ' if c in '\t\n\r\x0b\x0c' else c for c in out)
    return ''.join(c for c in out if unicodedata.category(c) not in ('Cc', 'Cf'))[:n]


NO_ROUTE_RE = re.compile(r'getaddrinfo|Name or service not known|Temporary failure in name resolution|No address associated|Network is unreachable|No route to host|\[Errno (?:-2|-3|-5|101|113)\]|WinError (?:11001|11002|11003|11004|10050|10051|10065)\b', re.I)      # pas de réseau du tout : le nom ne se résout pas, aucune route (≠ un site qui refuse ou ne répond pas)


def host_of(source):
    """Le site (hôte) d'une source de la base, tiré de la table des hôtes (net_hosts.BASE_SOURCES), jamais d'un texte d'exception ; '' s'il n'y en a pas."""
    import net_hosts
    hosts = net_hosts.BASE_SOURCES.get(source) or ()
    return hosts[0] if hosts else ''


def classify(item, own=False):
    """Un échec d'aero_fetch (le texte de ses `errors`, ou l'exception qui s'est échappée d'une de ses fonctions) → { error: 'network' | 'http' | 'parse', status?, text }.
    HTTP n (404, 502…) → 'http' + status ; une forme inattendue (PDF illisible, page changée, JSON refusé, exception qui n'est pas du réseau) → 'parse' ; le reste → 'network'."""
    text = str(item)
    own = own or isinstance(item, aero_fetch.Failure)      # une phrase écrite par la suite (aero_fetch.failure) : la seule dont le texte peut atteindre l'écran ; le texte d'une exception ne sort JAMAIS (Journal seulement, ALPHA 7)
    extra = {'own': True} if own else {}
    extra.update({k: getattr(item, k) for k in ('pages', 'stopped') if getattr(item, k, None)})      # SOG-0368 : ce qu'un échec dit de ses pages et du refus de l'hôte (aero_fetch.Failure)
    if isinstance(item, aero_fetch.Coded):      # 29 déc. 2026 : le code fermé de la cause (aero_fetch.FAILURE_CODES), posé à la source ; l'écran le dit dans la langue du pilote, jamais la phrase
        extra['code'] = item.code
    m = HTTP_RE.search(text)
    if m:
        return {'error': 'http', 'status': int(m.group(1)), 'text': text, **extra}
    if (isinstance(item, BaseException) and not isinstance(item, OSError)) or PARSE_RE.search(text):
        return {'error': 'parse', 'text': text, **extra}
    return {'error': 'network', 'text': text, **({'offline': True} if NO_ROUTE_RE.search(text) else {}), **extra}


def _names(folder):
    try:
        return set(os.listdir(folder))
    except OSError:
        return set()


# exports d'openAIP absents (couche qu'openAIP n'a pas pour un pays) : mémorisés par cycle AIRAC hors de data/ (fichier du poste,
# jamais versionné) et pas redemandés au passage suivant du même cycle ; ctx['cache'] (dossier) pour un autre emplacement (essais)
ABSENT_FILE = '.openaip_absent.json'


def airac_start(today=None):
    """Début (AAAA-MM-JJ) du cycle AIRAC en vigueur : aero_cycles.airac_start, la seule fonction du cycle (SOG-0863, D13)."""
    return aero_cycles.airac_start(today)


def _absent_path(ctx):
    return os.path.join(ctx.get('cache') or os.path.join(ROOT, 'tools'), ABSENT_FILE)


def absent_load(ctx, cycle):
    """Les couches absentes déjà vues pendant ce cycle (« kh_rpp ») ; vide pour un autre cycle ou un fichier illisible."""
    try:
        with open(_absent_path(ctx), encoding='utf-8') as f:
            doc = json.load(f)
        return {x for x in doc.get('absent', []) if isinstance(x, str) and re.fullmatch(r'[a-z]{2,3}_[a-z]{3}', x)} if doc.get('cycle') == cycle else set()
    except (OSError, ValueError, AttributeError):
        return set()


def absent_save(ctx, cycle, names):
    """Écrit les couches absentes du cycle (remplace celles d'un autre cycle) ; une écriture impossible n'arrête rien."""
    path = _absent_path(ctx)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + '.tmp', 'w', encoding='utf-8') as f:
            json.dump({'cycle': cycle, 'absent': sorted(names)}, f)
        os.replace(path + '.tmp', path)
    except OSError:
        pass


def absent_line(names):
    """« openAIP : pas d'export pour iq (apt, asp, nav, rpp), kh (asp, nav, rpp) » : une ligne pour tout le passage."""
    by = {}
    for n in sorted(names):
        cc, layer = n.split('_', 1)
        by.setdefault(cc, []).append(layer)
    return "openAIP : pas d'export pour " + ', '.join(f"{cc} ({', '.join(ls)})" for cc, ls in by.items())


def sia_rels(data):
    """Les fichiers présents où une source datée se trouve (chemins relatifs avec « / ») : la racine de data/sia/, aixm5/ et zones/<zone>/ (ni lien, ni sous-dossier plus profond), et les XML
    du SIA du nouvel emplacement data/local/sources/sia/<cycle>/ (leur nom seul : le nom de la racine d'avant le déplacement)."""
    root, out = os.path.join(data, 'sia'), []
    try:
        out += sorted(aero_cycles.moved_sources(data))
    except OSError:
        pass
    for sub in ('', 'aixm5') + tuple(f'zones/{z}' for z in sorted(_names(os.path.join(root, 'zones')))):
        d = os.path.join(root, *sub.split('/')) if sub else root
        for n in sorted(_names(d)):
            p = os.path.join(d, n)
            if os.path.isfile(p) and not os.path.islink(p):
                out.append(f'{sub}/{n}' if sub else n)
    return out


def _fetch_source(job, data, zone, source, absent=None, known=frozenset(), downloads=None, layers=None, ctx=None, gesture=False):
    """Télécharge UNE source d'UNE zone par les fonctions d'aero_fetch (couche par couche pour openaip et faa : l'annulation passe entre deux couches). Rend (entrée de la vue |
    None si annulé avant le moindre résultat, fichiers rendus par aero_fetch, échecs [classify], chemins modifiés relatifs à data/, annulé). `layers` : les couches à prendre (regen/slices.py), toutes si None."""
    s = SOURCES[source]
    p = s['provider']
    held = None if gesture else edition_gate.held(data, source)      # 29 déc. 2026 (calendrier d'abord, BUGS accord écrit) : le jeu de l'édition en vigueur est là et vérifié → AUCUNE requête, jamais sur un geste du pilote ; rien n'est écrit ; la forme est celle du chemin `unchanged` réel
    memory = os.path.dirname(_absent_path(ctx or {}))      # la mémoire du poste des questions posées (openAIP : par couche ; une source par ÉDITIONS : sa page des éditions), `.openaip_asked.json`
    if held is None and not gesture and edition_gate.editions_covered(source):
        held = edition_gate.editions_held(data, edition_gate.asked_load(memory), source)      # 29 déc. 2026 (l'ergonome) : la page des éditions n'est pas relue avant 24 h hors geste ; un jeu vérifié est là et la dernière prise s'est finie sans erreur

    if held:
        job.log(f"{zone}: {source} édition en vigueur tenue ({held['edition']}) : aucune requête")
        kept = [{'name': f['name'], 'bytes': f['bytes'], 'unchanged': True, **({'edition': f['edition']} if f['edition'] else {})} for f in held['files']]
        return {'state': 'unchanged', 'files': len(kept), 'bytes': held['bytes'], **next(({'edition': f['edition']} for f in kept if f.get('edition')), {})}, kept, [], [], False
    files, errors, removed, cancelled = [], [], [], False
    listed_only = False

    stopped = []      # SOG-0841 (lot 2) : un travail cédé à un geste pendant la lecture du fournisseur : rien n'a été écrit, ce n'est pas un échec

    def call(fn, *a, **k):
        try:
            with aero_fetch.cancelling(getattr(job, 'cancelled', None)):      # la cession est demandée entre deux blocs de 64 Ko du téléchargement (aero_fetch._body), pas entre deux sources seulement
                out, errs = fn(*a, **k)
        except (regen_jobs.Cancelled, aero_fetch.Cancelled):
            out, errs = [], []
            stopped.append(1)
        except Exception as e:  # un fournisseur qui lève (réseau, forme inattendue) ne fait pas tomber le travail
            out, errs = [], [e]
        files.extend(out)
        errors.extend(classify(x) for x in errs)

    if p == 'openaip':
        # une couche qu'openAIP n'a pas pour ce pays est absente, jamais un échec (dite une fois pour tout le passage) ; un pays sans
        # aucun export, ou une zone sans code de pays (cyn, kas, sol…), donne la source « skipped », error 'absent'
        gone = []
        if re.fullmatch(r'[a-z]{2}', zone):
            # 29 déc. 2026 (l'ergonome, BUGS accord écrit) : la MÊME couche du MÊME pays n'est pas redemandée avant 24 h hors geste du pilote (le plus gros poste de requêtes)
            asked = edition_gate.asked_load(memory)
            for layer in (l for l in aero_fetch.OPENAIP_LAYERS if layers is None or l in layers):
                if job.cancelled():
                    cancelled = True
                    break
                kept = None if gesture else edition_gate.layer_held(data, asked, zone, layer)      # un geste garde le GET conditionnel, sans lire la mémoire
                if kept:
                    files.append(kept)
                    continue
                before = (len(files), len(errors))
                call(aero_fetch.openaip, data, [zone], layers=(layer,), absent=gone, known=known)
                if len(errors) == before[1] and not stopped and any(f.get('name') == f'{zone}_{layer}.geojson' for f in files[before[0]:]):      # une réponse sans erreur (200 ou 304) : mémorisée, aussi après un geste ; jamais après une erreur
                    asked[f'{zone}_{layer}'] = time.time()
                    edition_gate.asked_save(memory, asked)
        if absent is not None:
            absent.extend(gone)
        if not files and not errors and not cancelled:
            return {'state': 'skipped', 'error': 'absent'}, files, errors, [], False
    elif p == 'faa':
        for layer in (l for l in s['args'] if layers is None or l in layers):
            if job.cancelled():
                cancelled = True
                break
            call(aero_fetch.faa, data, (layer,))
    elif p == 'enaire':
        folder = os.path.join(data, *FOLDERS['enaire'].split('/'))
        before = _names(folder)
        call(aero_fetch.enaire, data)
        removed = [f"{FOLDERS['enaire']}/{n}" for n in sorted(before - _names(folder))]  # les amendements précédents que enaire() retire
    elif p == 'enr51' and layers:      # la tranche `heliports` SEULE (le besoin d'un vol en hélicoptère) : la liste du SIA, une requête, jamais les pages de l'eAIP
        listed_only = True
        call(aero_fetch.helistations_list, data)
    else:
        call(aero_fetch.enr51_pages if p == 'enr51' else getattr(aero_fetch, p), data, **({'downloads': downloads} if p == 'navpt' else {'job': job} if p == 'nat' and getattr(job, 'resumable', False) else {'kinds': layers} if p == 'dfs' and layers is not None else {'listed': gesture} if p == 'enr51' else {}))      # nat repris seul : sa lecture réseau en fil d'aide, ses écritures sous bouclier (SOG-0841) ; navpt : prend aussi le fichier pris à la main dans les dossiers du lanceur (SOG-0244)
    cancelled = cancelled or bool(stopped)
    if edition_gate.editions_covered(source) and not cancelled and not errors and files:      # la page des éditions vient d'être lue sans erreur (un geste aussi) : mémorisée pour 24 h
        asked_now = edition_gate.asked_load(memory)
        asked_now['src_' + source] = time.time()
        edition_gate.asked_save(memory, asked_now)
    chain = _helistations_chain(job, data, ctx, files) if p == 'enr51' and (gesture or listed_only) and ctx is not None and not cancelled else None      # P4 (B) : le document pris est lu dans la foulée, par le lanceur
    if not files and not errors:
        if cancelled:
            return None, files, errors, [], True
        errors.append(classify('aucun fichier rendu (format changé ?)', own=True))
    if errors:
        e = errors[0]
        entry = {'state': 'failed', 'error': e['error'], **({'status': e['status']} if 'status' in e else {}), **{k: e[k] for k in ('pages', 'stopped') if k in e}}
        coded = next((x['code'] for x in errors if x.get('code')), None) if source == 'enr51' else None      # la cause fermée de l'échec des cinq pages du SIA (la prise ou la lecture), pour la phrase de la France
        if coded:
            entry['routesFailed'] = coded
        if files:
            entry.update(files=len(files), bytes=sum(f.get('bytes', 0) for f in files))
    else:
        entry = {'state': 'downloaded' if any(not f.get('unchanged') for f in files) else 'unchanged', 'files': len(files),
                 'bytes': sum(f.get('bytes', 0) for f in files)}
    for k in ('edition', 'from', 'datedBy', 'future', 'older_than_cycle', 'skipped', 'refused', 'pages', 'stopped', 'cache'):      # SOG-0244 : ce que l'écran dit d'un eAIP pris à la main (l'édition lue, le nom du fichier, à venir, plus ancienne que le cycle, routes sans nom, fichiers non pris)
        v = next((f[k] for f in files if f.get(k) not in (None, False, [], {})), None)
        if v is not None:
            entry[k] = v
    counts = next(({k: f[k] for k in ('read', 'unjoined')} for f in files if all(type(f.get(k)) is int and 0 <= f[k] <= 1_000_000 for k in ('read', 'unjoined'))), None)      # les voies lues dans les cinq pages du SIA : deux ENTIERS, jamais un texte (l'écran compose sa phrase)
    if counts and not errors:
        entry.update(counts)
    if chain:
        entry['helistations'] = chain      # ce que l'écran dit des codes des hélistations (accepted | unchanged | refused | failed, la raison) ; les nombres, le nom du fichier et son empreinte vont au Journal seulement
    dep = max((f['deposited'] for f in files if f.get('deposited')), default=None)
    if dep:
        entry['deposited'] = dep      # lu dans un fichier choisi à la main faute de réseau, DATÉ : « déposé le … » (jamais pris pour une lecture du jour)
    if isinstance(entry.get('stopped'), str):      # le refus de l'hôte est une phrase d'un tiers : nettoyée comme `message`
        entry['stopped'] = said(entry['stopped'])
    mods = [f"{f.get('folder') or FOLDERS[p]}/{f['name']}" for f in files if not f.get('unchanged')] + removed      # SOG-0530 : `folder` quand le fichier n'est pas dans le dossier de la source (route/levels_fr.json, lu par le moteur de route)
    return entry, files, errors, mods, cancelled


HELISTATIONS_NAME = 'helistations-sia.pdf'      # le nom du document, sous data/local/upload/ : celui que le verbe helistations/import lit (aero_fetch.HELISTATIONS_REL)


def _helistations_chain(job, data, ctx, files):
    """P4 (B, décisions de l'ergonome et de Sécurisation, 22–23 déc. 2026) : la liste des codes des hélistations que `aero_fetch.helistations_list` vient de poser est LUE dans la foulée, par le lanceur, EN INTERNE : `take_auto` du verbe
    `helistations/import` (le plan et la prise en un appel ; nom, taille et sha256 viennent du plan calculé dans ce processus, jamais d'un argument ; la garde de l'ergonome : première liste sans garde, moins de la moitié des codes en place ou édition plus ancienne :
    refus, même édition : rien) puis UN commit du geste pour data/helistations/fr.json (take_auto n'en fait aucun). Rien ne se lit quand le document n'est pas nouveau et que le jeu est là (une requête conditionnelle a dit 304). JAMAIS une exception, jamais un échec
    de la source ; pas de reprise. Rend { state, reason? (+ kept, edition) } pour l'écran, ou None quand il n'y a rien à dire (pas de document, ou rien de changé)."""
    held = next((f for f in files if f.get('name') == HELISTATIONS_NAME and f.get('folder') == 'local/upload'), None)
    if held is None or (held.get('unchanged') and os.path.isfile(os.path.join(data, 'helistations', 'fr.json'))):
        return None
    entry = regen_jobs.REGISTRY.get(('helistations', 'import'))
    take = entry[0].__globals__.get('take_auto') if entry else None
    if take is None:
        return None
    try:
        r = take(data, ctx, os.path.join(data, 'local', 'upload', HELISTATIONS_NAME), name=aero_fetch.HELISTATIONS_URL.rsplit('/', 1)[-1])
        state, reason = r['state'], r.get('reason')
        file = r.get('file') or {}
        old = r.get('old') or {}
        job.log(f"hélistations du SIA : {state}{f' ({reason})' if reason else ''} ; {r.get('kept', 0)} code(s), édition {r.get('edition') or 'non lue'} ; en place : {old.get('kept', 0)} code(s), édition {old.get('edition') or 'aucune'} ; "
                f"fichier {file.get('name', '')}, {file.get('size', 0)} octet(s), sha256 {file.get('sha256', '')}")
        if state == 'accepted' and r.get('files'):
            done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), list(r['files']), f":hospital: Hélistations de la liste du SIA lues ({r.get('kept', 0)}, dont {r.get('hospital', 0)} d'hôpital)")
            if done.get('warning'):
                job.log('git: ' + done['warning'])
        if state == 'unchanged':
            return None      # même édition : rien n'est remplacé, rien n'est dit
        return {'state': state, **({'reason': reason} if reason else {}), 'kept': r.get('kept', 0), **({'edition': r['edition']} if r.get('edition') else {})}
    except Exception as e:      # noqa: BLE001 — la lecture d'une liste ne fait jamais échouer le téléchargement de la France
        job.log(f'hélistations du SIA : non lues ({e.__class__.__name__})')
        return {'state': 'failed', 'reason': 'error'}


def _dfs_procedures(job, ctx):
    """Le travail `dfsproc/build` (tools/regen/dfsproc.py) lancé par base/fetch pour la zone de, APRÈS le téléchargement de ses sources : { ok, aerodromes, procedures, kept, effective, counts } ou { ok: False, reason } ; JAMAIS une exception ni un arrêt du fetch (la zone se met à jour sans les procédures)."""
    entry = regen_jobs.REGISTRY.get(('dfsproc', 'build'))
    if not entry:
        return {'ok': False, 'reason': 'absent'}
    quiet = type('Quiet', (), {'step': staticmethod(lambda *a, **k: None)})      # la progression du travail est celle du fetch, pas celle du verbe
    try:
        r = entry[0](quiet, {}, ctx)
    except Exception as e:      # noqa: BLE001 — un travail de procédures ne doit jamais faire échouer le téléchargement d'une zone
        job.log(f'procédures de l’Allemagne : {e.__class__.__name__}')
        return {'ok': False, 'reason': 'error'}
    out = {k: r[k] for k in ('ok', 'reason', 'aerodromes', 'procedures', 'kept', 'effective', 'counts') if k in r}
    job.log('procédures de l’Allemagne : ' + (f"{r.get('procedures', 0)} fiche(s), {r.get('aerodromes', 0)} terrain(s)" if r.get('ok') else f"non écrites ({r.get('reason')})"))
    return out


def _pieces_only(data, zone, personal, ctx):
    """SOG-0568 : les sources à rappeler pour un pays À JOUR dont il ne manque qu'une pièce jamais lue (France : la table des niveaux de l'ENR 1.7, source `enr51`) — ensemble de sources ; None sinon (le
    pays n'est pas à jour, ou rien ne manque : tout ce que le pays télécharge est rappelé, comme avant). Le geste ne lit QUE ce qui manque : une lecture par cycle et par page. Jamais d'exception."""
    try:
        entry = regen_jobs.REGISTRY.get(('base', 'status'))
        st = types.SimpleNamespace(**entry[0].__globals__).zone_states(data, [zone], sorted(personal), ctx)[zone] if entry else None
        miss = [g for g in (st or {}).get('gains', {}).get('update', []) if g.get('source')]
        return {g['source'] for g in miss} if st and st['state'] == 'up-to-date' and miss else None
    except Exception:      # noqa: BLE001 — l'état d'un pays qui ne se lit pas ne fait pas échouer le téléchargement : tout est rappelé comme avant
        return None


def fetch(job, args, ctx):
    """Verbe base/fetch (voir l'en-tête du module pour la vue et le résultat)."""
    data = ctx['data']
    zones, personal = args['zones'], set(args['personal'])
    slc = args.get('slices')      # les tranches demandées (regen/slices.py) : la prise ne couvre que les sources et les couches qui les donnent
    plans, init, layers_of = {}, {}, {}
    cycle = airac_start()
    known, absent = absent_load(ctx, cycle), []
    for z in zones:
        dl, skipped, manual = [], [], []
        for s in sources_of(z):
            k = SOURCES[s]['kind']
            if k == 'download':
                (dl if not SOURCES[s]['personal'] or s in personal else skipped).append(s)
            elif k in ('manual', 'pdf'):
                manual.append(s)  # local (xplane) et computed (mora) : pas de ce travail
        only = _pieces_only(data, z, personal, ctx)
        if only is not None:      # un pays à jour, il manque une pièce : seule sa source part (pas de relecture de ce qui est là)
            dl = [s for s in dl if s in only]
            manual = []
        if slc:
            pl = SL.plan(sources_of(z), SOURCES, slc)
            dl = [s for s in dl if s in pl]
            layers_of.update({(z, s): pl[s] for s in dl})
        plans[z] = (dl, skipped, manual)
        pre = {s: {'state': 'skipped', 'error': 'personal'} for s in skipped}
        pre.update({s: {'state': 'manual', 'error': 'manual'} for s in manual})
        init[z] = {'state': 'waiting', 'done': 0, 'total': len(dl), 'sources': pre}
    view = _View(job, init)
    # le plan : le cycle que le poste détient pour chaque source datée (SIA, NATS, ENAIRE), avant de télécharger quoi que ce soit
    job.data['sources'] = aero_cycles.report(sia_rels(data), root=os.path.join(data, 'sia'))
    _step(job, 0, len(zones))
    fetched, unchanged, failed, modified = [], [], [], []
    routes = {}      # par zone : les deux entiers des voies lues dans les pages (`read`, `unjoined`), pour la phrase de l'écran
    unavailable = []
    attempted = good = 0
    cancelled = False
    for n, z in enumerate(zones):
        if job.cancelled():
            cancelled = True
        if cancelled:
            view.set(z, state='cancelled')
            continue
        dl, skipped, manual = plans[z]
        for s in skipped:
            job.log(f'{z}: {s} non téléchargée (licence personnelle non déclarée)')
        for s in manual:
            job.log(f'{z}: {s} à déposer à la main')
        view.set(z, state='fetching')
        changed = bad = False
        first_error, tried = None, 0
        for s in dl:
            if job.cancelled():
                cancelled = True
                break
            entry, files, errors, mods, c = _fetch_source(job, data, z, s, absent=absent, known=known, downloads=ctx.get('downloads'), layers=layers_of.get((z, s)), ctx=ctx, gesture=args.get('gesture') is True)
            cancelled = cancelled or c
            if entry is None:
                break
            tried += 1
            attempted += 1
            view.source(z, s, entry)
            view.set(z, done=tried)
            modified.extend(mods)
            changed = changed or bool(mods)
            if entry['state'] == 'failed' and s in UNAVAILABLE:       # SOG-0273 : l'éditeur ne publie plus (UK Mil, SSLEOF, 403…) : ce n'est PAS un échec de l'opération ; dit à part, la zone reste faite
                entry['state'] = 'unavailable'
                view.source(z, s, entry)
                unavailable.append({'zone': z, 'source': s, 'error': entry['error'], 'since': UNAVAILABLE[s], **({'status': entry['status']} if 'status' in entry else {})})
                good += 1
                job.log(f"{z}: {s} indisponible chez l'éditeur depuis {UNAVAILABLE[s]} ({entry['error']}) : ni échec ni à faire")
            elif entry['state'] == 'failed':
                bad = True
                first_error = first_error or entry['error']
                if entry.get('routesFailed'):
                    routes.setdefault(z, {'failed': entry['routesFailed']})      # la cause fermée (host | absent | network | size | read | disk) : l'écran compose sa phrase, jamais un texte du lanceur
                if errors[0].get('own'):
                    entry['message'] = said(errors[0]['text'], ctx)      # SOG-0368 : la phrase de l'échec, SEULEMENT quand la suite l'a écrite elle-même (aero_fetch.failure) ; le texte d'une exception n'atteint jamais l'écran : il va au Journal (ALPHA 7)
                if entry['error'] == 'network':      # ALPHA 7 : pas d'exception à l'écran, un code et le site : « pas de réseau » ou « {site} ne répond pas » (le site vient de la table des hôtes, jamais du texte)
                    if errors[0].get('offline'):
                        entry['offline'] = True
                    elif host_of(s):
                        entry['host'] = host_of(s)
                view.source(z, s, entry)
                failed.append({'zone': z, 'source': s, 'error': entry['error'], **({'status': entry['status']} if 'status' in entry else {}), **{k: entry[k] for k in ('message', 'pages', 'stopped', 'offline', 'host') if k in entry}})
                job.log(f"{z}: {s} échec ({entry['error']}{' ' + str(entry['status']) if 'status' in entry else ''})" + (' : hors réseau' if entry.get('offline') else f" : {entry['host']}" if entry.get('host') else '') + (f" : {entry['message']}" if entry.get('message') else ''))      # le code et le site, comme l'écran (ALPHA 7) ; le texte de l'exception, à la console seulement
                job.detail(f"{z}: {s} : {errors[0]['text']}")
            elif entry['state'] == 'skipped':
                good += 1  # rien à télécharger (export absent) : dit une fois à la fin, la zone reste faite
            else:
                good += 1
                if 'read' in entry:
                    routes.setdefault(z, {'read': entry['read'], 'unjoined': entry['unjoined']})
                    job.log(f"{z}: voies lues dans les pages du SIA : {entry['read']} tronçon(s), {entry['unjoined']} non joint(s)")
                job.log(f"{z}: {s} " + (f"{len(mods)} fichier(s) écrit(s) sur {entry['files']}, {entry['bytes'] // 1024} Ko" if entry['state'] == 'downloaded'
                                         else f"inchangée ({entry['files']} fichier(s))") + (f" — fichier déposé à la main le {entry['deposited']} (le réseau n’a pas répondu)" if entry.get('deposited') else ''))
            if cancelled:
                break
        if cancelled:
            view.set(z, state='cancelled')
        elif bad:
            view.set(z, state='failed', error=first_error)
        else:
            view.set(z, state='done')
        if changed:
            fetched.append(z)
        elif tried and not bad and not cancelled:
            unchanged.append(z)
        _step(job, n + 1, len(zones))
    if absent:
        absent_save(ctx, cycle, known | set(absent))
        job.log(absent_line(set(absent)))
    # fichiers SUIVIS par git dans data/ que ce travail a modifiés : ils sortent de la synchronisation (aucun commit ici)
    outside = 0
    try:
        outside = len(tracked_among(ctx, modified))
    except RuntimeError as e:
        job.log(f'git: suivi des fichiers modifiés non vérifié ({e})')
    # pickup : le lanceur sait prendre son fichier dans Téléchargements (base/pickup, motif expected)
    manual_list = [{'zone': z, 'source': s, **({'url': SOURCES[s]['link']} if SOURCES[s]['link'].startswith('https://') else {}), 'name': list(SOURCES[s]['label']),
                    **({'pickup': True, 'expected': PICKUP[s]['zip']} if s in PICKUP else {})} for z in zones for s in plans[z][2]]
    procedures = {}
    if 'de' in zones and not cancelled and not slc:      # DFS lot 3 (jamais sous `slices` : ses pages sont un autre site, une autre prise que les tranches) : les procédures officielles de l'Allemagne suivent le fetch de la zone de, dans la même chaîne que la page appelle (« Mettre à jour » : base/fetch puis base/build) ; un échec n'arrête rien
        procedures['de'] = _dfs_procedures(job, ctx)
    reason = ('cancelled' if cancelled else 'nothing-to-fetch' if not attempted else 'failed' if failed and not good else 'partial' if failed else None)
    res = {'ok': reason is None, 'fetched': fetched, 'unchanged': unchanged, 'failed': failed, **({'unavailable': unavailable} if unavailable else {}), 'manual': manual_list, 'outside_sync': outside,
           'absent': sorted(set(absent)), 'sources': aero_cycles.report(sia_rels(data), root=os.path.join(data, 'sia')),
           'warnings': [{'code': 'outside-sync', 'count': outside}] if outside else []}
    if routes:
        res['routes'] = routes
    if procedures:
        res['procedures'] = procedures      # lu dans base/last (le journal du dernier travail) : { de: { ok, aerodromes, procedures, kept, effective, counts } | { ok: false, reason } }
    if reason:
        res['reason'] = reason
    return res


# ----------------------------------------------------------------------------------------------------------------------- base/purge
CACHES = {'fr': ('local/eaip', 'local/sources/sia')}  # caches par zone sous data/ (lecture de l'eAIP du SIA : data/local/eaip/<cycle>/) ; les autres zones n'en ont pas aujourd'hui
SOURCE_DIRS = ('openaip', 'aixm5', 'geojson')  # sous-dossiers à plat de data/sia/ (zones/<zone>/ en plus) ; sia/base et proc/ ne sont JAMAIS parcourus
MIAM = re.compile(r'^miam-.*\.xml\Z', re.I | re.A)  # axes de ravitaillement de France à la racine de sia/ (file_source ne connaît que miam-enr-5-7-tracks.xml)


def attributed_zone(rel):
    """Zone à laquelle un fichier de data/sia/ (chemin relatif) est attribué : file_source, et les miam-*.xml de la racine à fr ; None sinon ('*' : mora.csv, à aucune zone)."""
    fs = file_source(rel)
    if fs:
        return fs['zone']
    return 'fr' if '/' not in rel and MIAM.search(rel) else None


_inside = regen_jobs.inside  # une seule règle pour toutes les purges (regen_jobs.inside)


def _walk(top, prefix, base):
    """(fichiers [(chemin relatif avec prefix, chemin réel)], dossiers, chemins refusés) sous `top`, sans suivre de lien : ni un lien, ni un dossier qui se résout hors de `base`
    (une jonction de Windows n'est pas un lien pour os.walk) n'est descendu ; un fichier qui est un lien ou se résout hors de `base` n'est pas listé mais compté parmi les refusés."""
    files, dirs, bad = [], [], []
    for d, subs, names in os.walk(top):
        dirs.append(d)
        rel = os.path.relpath(d, top).replace(os.sep, '/')
        at = (prefix + '/' if rel == '.' else f'{prefix}/{rel}/')
        bad += [at + x for x in subs if not _inside(os.path.join(d, x), base)]  # un lien ou une jonction vers un dossier : refusé, pas descendu
        subs[:] = [x for x in subs if _inside(os.path.join(d, x), base)]
        for n in names:
            full = os.path.join(d, n)
            name = at + n
            if _inside(full, base):
                files.append((name, full))
            else:
                bad.append(name)
    return files, dirs, bad


def candidates(data, zone, what):
    """Ce que base/purge retirerait pour une zone : ([(chemin relatif à data/, chemin réel, dossier de confinement)], [dossiers à retirer s'ils se vident], nombre de chemins refusés).
    Les sources : ce que attributed_zone attribue à la zone, dans la racine de data/sia/, openaip/, aixm5/, geojson/ et zones/<zone>/ ; les caches : CACHES[zone]."""
    out, prune, unsafe = [], [], 0
    if 'sources' in what:
        sia = os.path.join(data, 'sia')
        base = os.path.realpath(sia)
        if os.path.islink(sia):
            return out, prune, 1
        if os.path.isdir(sia):
            try:
                for n in sorted(os.listdir(sia)):  # la racine : à plat (sia/base/ et les autres dossiers ne sont pas parcourus)
                    full = os.path.join(sia, n)
                    if os.path.isfile(full) and not os.path.islink(full) and attributed_zone(n) == zone:
                        out.append((f'sia/{n}', full, base))
            except OSError:
                pass
            for sub in (*SOURCE_DIRS, f'zones/{zone}'):
                top = os.path.join(sia, *sub.split('/'))
                if not os.path.isdir(top):
                    continue
                if not _inside(top, base):
                    unsafe += 1
                    continue
                files, dirs, bad = _walk(top, sub, base)
                unsafe += sum(1 for rel in bad if attributed_zone(rel) == zone)
                out += [(f'sia/{rel}', full, base) for rel, full in files if attributed_zone(rel) == zone]
                if sub.startswith('zones/'):
                    prune += dirs
    if 'caches' in what:
        local = os.path.join(data, 'local')
        base = os.path.realpath(local)
        for sub in CACHES.get(zone, ()):
            top = os.path.join(data, *sub.split('/'))
            if not os.path.isdir(top):
                continue
            if os.path.islink(local) or not _inside(top, base):
                unsafe += 1
                continue
            files, dirs, bad = _walk(top, sub, base)
            unsafe += len(bad)
            out += [(rel, full, base) for rel, full in files]
            prune += dirs
    return out, prune, unsafe


def purge(job, args, ctx):
    """Verbe base/purge (voir l'en-tête du module pour la vue et le résultat)."""
    data = ctx['data']
    zones, what, dry = args['zones'], args['what'], args['dry']
    view = _View(job, {z: {'state': 'waiting', 'files': 0, 'bytes': 0} for z in zones})
    _step(job, 0, len(zones))
    removed, kept, unsafe_n, failed_zones = {}, 0, 0, 0
    import chart_keep      # the one answer to « may this PDF be removed? »
    spared, judged, cancelled = chart_keep.judged(data), 0, False
    for n, z in enumerate(zones):
        if job.cancelled():
            cancelled = True
            break
        view.set(z, state='purging')
        cands, prune, unsafe = candidates(data, z, what)
        unsafe_n += unsafe
        files = size = zone_kept = 0
        error = None
        try:
            tracked = tracked_among(ctx, [rel for rel, _, _ in cands])
        except RuntimeError as e:  # on ne devine pas ce qui est suivi : rien n'est retiré pour cette zone
            job.log(f'{z}: {e}')
            cands, error = [], 'git'
            tracked = set()
        for rel, full, base in cands:
            if job.cancelled():
                cancelled = True
                break
            if _is_tracked(rel, tracked):  # un fichier suivi quitterait le dépôt pour tous les postes : gardé
                kept += 1
                zone_kept += 1
                continue
            if not _inside(full, base):
                unsafe_n += 1
                continue
            if rel.lower().endswith('.pdf') and chart_keep.protected(full, spared):
                judged += 1
                continue
            try:
                nbytes = os.lstat(full).st_size
                if not dry:
                    os.remove(full)
            except OSError as e:
                error = error or 'remove-failed'
                job.log(f'{z}: {rel} non retiré ({e.__class__.__name__})')
                continue
            files += 1
            size += nbytes
            if files % 200 == 0:
                view.set(z, files=files, bytes=size)
        if not dry and not cancelled:
            for d in sorted(set(prune), key=len, reverse=True):  # les dossiers vidés (zones/<zone>/, local/eaip/…), du plus profond au plus haut ; un dossier non vide reste
                try:
                    os.rmdir(d)
                except OSError:
                    pass
        removed[z] = {'files': files, 'bytes': size}
        if cancelled:  # la zone interrompue garde ce qui était déjà retiré
            error = 'cancelled'
        view.set(z, state='failed' if error else 'done', files=files, bytes=size, **({'error': error} if error else {}))
        failed_zones += 1 if error and not cancelled else 0
        job.log(f"{z}: {'à retirer' if dry else 'retiré'} {files} fichier(s), {size // 1024} Ko" + (f", {zone_kept} suivi(s) par git gardé(s)" if zone_kept else ''))
        if cancelled:
            break
        _step(job, n + 1, len(zones))
    warnings = []
    if kept:
        warnings.append({'code': 'kept-tracked', 'count': kept})
    if unsafe_n:
        warnings.append({'code': 'unsafe-path', 'count': unsafe_n})
    warnings += [{'code': code, 'count': n} for code, n in (('kept-judged' if spared is not None else 'kept-unread', judged),) if n]
    if 'sources' in what and 'fr' in zones:
        warnings.append({'code': 'shared-fr'})  # les contours des FIR de France (XML_SIA) servent la construction de toutes les zones
    reason = 'cancelled' if cancelled else 'failed' if failed_zones and failed_zones == len(zones) else 'partial' if failed_zones else None
    res = {'ok': reason is None, 'removed': removed, 'warnings': warnings}
    if reason:
        res['reason'] = reason
    return res


# ----------------------------------------------------------------------------------------------------------------------- base/pickup
# Le fichier d'une source à déposer à la main (SIA, NATS), pris dans les Téléchargements du poste (inventaire D8 de Réglages,
# 30 oct. 2026 : la page V2 le faisait, rien en V3). Le motif du nom vient d'ici, jamais de la page ; le plus récent qui le suit
# est contrôlé avant toute lecture (taille, regen_jobs.zip_check) ; seuls les noms de ses entrées utiles sont pris (jamais un
# chemin du zip), copiés en .tmp puis remplacés là où la construction les lit (base.list_inputs) : la racine de data/sia/ pour
# le SIA, data/sia/zones/gb/ pour NATS. Sources brutes du poste, jamais commitées (comme celles de base/fetch). Le passage à
# blanc (dry, par défaut) rend le plan.
PICKUP = {
    # le SIA : sous data/local/sources/sia/<cycle>/ (DATA_MAP § 4, lot C2 ; le cycle est celui de la date du fichier), plus la racine de data/sia/
    'sia': {'zip': 'export_xml_bd_SIA_*.zip', 'to': 'local/sources/sia', 'sub': lambda n: (aero_cycles.cycled(n) or ('', ''))[1], 'keep': lambda n: bool(SIA_ROOT.match(n))},
    # NATS : les fichiers EG… seulement (jamais ukmil_aara-tracks.xml ni un autre fichier d'aero_fetch du même dossier)
    # un zip PAR JEU (AIP, OBS, UAS : trois envois de NATS, arrivés à des moments différents ; SOG-0126 : en prendre un seul laissait l'AIP du 29 oct. dans Téléchargements et gb au cycle du 1er)
    'nats': {'zip': 'EG_*_DS_*_XML.zip', 'sets': {'AIP': 'EG_AIP_DS_*_XML.zip', 'OBS': 'EG_OBS_DS_*_XML.zip', 'UAS': 'EG_UAS_*_XML.zip'}, 'to': 'sia/zones/gb',
             'keep': lambda n: bool(re.match(r'EG[_-]', n)) and n.lower().endswith('.xml') and not re.search(r'DIFF|DELTA|export-filter|METADATA', n, re.I)},
    # LFV (Suède) : l'eAIP hors ligne (AIP_OFFLINE.zip, ~1 Go dont presque tout en cartes PDF) n'est JAMAIS déployé : tools/lfv_eaip.py en lit la page de couverture, l'ENR 4.4 et les pages ENR 3.2 et la prise écrit seulement
    # zones/se/lfv_se_enr_AAAAMMJJ.geojson (160 Ko) ; 'max' : la taille du zip qu'on accepte d'OUVRIR (son annuaire seul est lu)
    'lfv': {'zip': 'AIP_OFFLINE*.zip', 'to': 'sia/zones/se', 'max': 2 * 1024 * 1024 * 1024, 'convert': True, 'keep': lambda n: bool(re.fullmatch(r'lfv_se_enr_\d{8}\.geojson', n))},
}
PICKUP_MAX = 500 * 1024 * 1024  # un zip déposé plus gros : refusé avant d'être ouvert
# Les exports d'openAIP (https://www.openaip.net/data/exports), téléchargés par l'utilisateur dans Téléchargements : un fichier par pays et par couche,
# « <pays>_<asp|apt|nav|rpp>.<format> ». GeoJSON (celui que lit la suite) : posé tel quel dans data/sia/openaip/ ; JSON (le tableau d'objets d'openAIP, sa
# géométrie dans chaque objet) : converti en GeoJSON, mêmes propriétés ; XML (openAIP 1.1, un autre format) : pas lu, dit. La couche « hot » (points chauds)
# n'est pas utilisée par la suite. Le fichier est un fichier de l'utilisateur, donc non fiable : taille et nombre d'objets bornés, JSON contrôlé, pays du
# nom et pays des objets d'accord, jamais un chemin pris du fichier (le nom final est construit ici).
OPENAIP_FILE = re.compile(r'^(?P<cc>[a-z]{2})_(?P<layer>asp|apt|nav|rpp|hot)(?: \(\d+\))?\.(?P<ext>geojson|json|xml)\Z', re.A | re.I)
OPENAIP_MAX_FEATURES = 400_000
PICKUP_NAME = re.compile(r'^[\w .()+-]{1,150}\Z', re.A)  # un nom d'entrée pris (le SAFE_NAME de base.py) : ni séparateur, ni « : »
# Les sources dont l'envoi est un PAQUET d'eAIP (un zip) ou un PDF, RECONNU PAR SON CONTENU (tools/base_upload.recognise : le même juge que « Choisir le fichier… »), pas par son nom (28 déc. 2026, lot « les quatre voies d'une
# source », demande de l'ergonome) : le paquet d'un éditeur n'a pas de nom que le lanceur connaisse. La liste est FERMÉE ; la forme dit ce que le fichier est (« zip » : le plus récent des zips de Téléchargements que le profil
# de la source reconnaît ; « pdf » : le nom du document vient du profil, ses `members`).
DEPOSIT_PICKUP = {'eans': 'zip', 'lvnl': 'zip', 'sloveniacontrol': 'zip', 'albcontrol': 'zip', 'kazaeronavigatsia': 'zip', 'sia_eaip_html': 'zip', 'aimbe': 'pdf'}
DEPOSIT_SCAN = 12      # les zips de Téléchargements que la prise examine au plus (les plus récents) : un dossier plein de zips n'est pas lu en entier
DEPOSIT_PDF_MAX = 64 * 1024 * 1024      # un PDF du document d'une source (l'ENR 3.2 fait quelques Mo) : au-delà, pas pris


def _units(source):
    """Les envois d'une source à déposer à la main : [(clé, jeu, motif du zip)] ; une source à jeux (NATS) en a un par jeu (clé « nats:AIP »), les autres un seul (clé = la source, jeu '')."""
    p = PICKUP[source]
    return [(f'{source}:{k}', k, pat) for k, pat in p['sets'].items()] if p.get('sets') else [(source, '', p['zip'])]


def _dest(data, p, leaf):
    """Le chemin où un fichier d'une source prise est posé (par la règle des chemins de data/) : <to>/<sous-dossier de cycle, si la source en a un>/<nom> ; '' si refusé."""
    sub = p['sub'](leaf) if p.get('sub') else ''
    if p.get('sub') and not sub:
        return ''  # un fichier daté dont la date ne se lit pas n'a pas de cycle : pas posé
    return data_sync.data_path(data, f'{p["to"]}/{sub}/{leaf}' if sub else f'{p["to"]}/{leaf}')


def check_pickup(a):
    """Contrôle des arguments de base/pickup (→ 400 si None) : { zones, dry?: vrai (par défaut) / faux, zips?: { <source>:
    { name, size } } } et rien d'autre. zips : le fichier que le plan a montré, par source ; la prise refuse celle dont le zip
    le plus récent n'est plus celui-là (un autre arrivé pendant la question : audit, ligne 95)."""
    if not isinstance(a, dict) or not set(a) <= {'zones', 'dry', 'zips', 'personal', 'build'} or not isinstance(a.get('build', False), bool):
        return None
    zones = _zones_arg(a)
    dry = a.get('dry', True)
    zips = a.get('zips', {})
    personal = a.get('personal')
    if personal is not None and (not isinstance(personal, list) or len(personal) > aero_cycles.MAX_PERSONAL or any(not isinstance(p, str) or not re.fullmatch(aero_cycles.SOURCE_ID, p) for p in personal)):
        return None
    if zones is None or not isinstance(dry, bool) or not isinstance(zips, dict) or len(zips) > len(PICKUP) + len(DEPOSIT_PICKUP) + 1:
        return None
    shown = {}
    for s, z in zips.items():
        if (s not in PICKUP and s not in DEPOSIT_PICKUP and s != 'openaip') or not isinstance(z, dict) or set(z) != {'name', 'size'} or not isinstance(z['name'], str) or not PICKUP_NAME.match(z['name']) \
                or not isinstance(z['size'], int) or isinstance(z['size'], bool) or z['size'] < 0:
            return None
        shown[s] = {'name': z['name'], 'size': z['size']}
    return {'zones': zones, 'dry': dry, **({'build': True} if a.get('build') else {}), **({'zips': shown} if 'zips' in a else {}), **({'personal': sorted(set(personal))} if personal is not None else {})}  # zips: {} dit « rien de montré » ; personal : les sources à usage personnel que la case déclare (SOG-0150)


def _name_cycle(path):
    """Le cycle AIRAC (« AAAA-MM-JJ ») de la date de huit chiffres d'un nom de fichier, ou ''."""
    m = re.findall(r'\d{8}', os.path.basename(path))
    try:
        return aero_cycles.airac_start(datetime.date(int(m[-1][:4]), int(m[-1][4:6]), int(m[-1][6:]))) if m else ''
    except ValueError:
        return ''


def _latest(dirs, pattern, dated=False, until=None):
    """Le plus récent des fichiers de ces dossiers qui suivent le motif (sans chemin ; ni lien ni dossier), ou ''. dated : d'abord la date de huit chiffres du nom (un envoi ancien téléchargé de nouveau ne passe pas devant le plus récent), puis la date du fichier ;
    until : le cycle en vigueur : un envoi d'un cycle À VENIR (publié d'avance) ne passe pas devant celui du cycle en vigueur, il n'est pris que s'il n'y en a pas d'autre."""
    found = []
    for d in dirs:
        try:
            with os.scandir(d) as it:
                found += [e.path for e in it if fnmatch.fnmatch(e.name, pattern) and not e.is_symlink() and e.is_file(follow_symlinks=False)]
        except OSError:
            continue
    if dated:
        key = lambda f: ((re.findall(r'\d{8}', os.path.basename(f)) or [''])[-1], os.path.getmtime(f))
        now = [f for f in found if not until or not _name_cycle(f) or _name_cycle(f) <= until]
        return max(now or found, key=key) if found else ''
    return max(found, key=os.path.getmtime) if found else ''


def _in_place(data, p, set_):
    """Le cycle du fichier le plus récent d'un jeu déjà posé là où la construction le lit (None : aucun, ou un jeu qui ne date pas le cycle)."""
    folder = os.path.join(data, *p['to'].split('/'))
    best = None
    try:
        names = os.listdir(folder)
    except OSError:
        return None
    rel = p['to'].split('/', 1)[1]
    for n in names:
        if re.match(rf'EG[_-]{set_}_', n) and (c := aero_cycles.cycled(f'{rel}/{n}')):
            best = max(best or '', c[1])
    return best


def _openaip_scan(dirs, zones):
    """Les exports d'openAIP de ces zones dans ces dossiers : { (pays, couche): { format: chemin du plus récent } } ; ni lien ni dossier ; seuls les pays des zones
    demandées (un code de deux lettres)."""
    want = {z for z in zones if re.fullmatch(r'[a-z]{2}', z)}
    found = {}
    for d in dirs:
        try:
            with os.scandir(d) as it:
                for e in it:
                    m = OPENAIP_FILE.match(e.name)
                    if not m or m.group('cc').lower() not in want or e.is_symlink() or not e.is_file(follow_symlinks=False):
                        continue
                    slot = found.setdefault((m.group('cc').lower(), m.group('layer').lower()), {})
                    k = m.group('ext').lower()
                    if k not in slot or os.path.getmtime(e.path) > os.path.getmtime(slot[k]):
                        slot[k] = e.path
        except OSError:
            continue
    return found


def _openaip_read(path, ext, cc):
    """(octets GeoJSON ou None si le fichier est déjà du GeoJSON, nombre d'objets) d'un export d'openAIP ; lève ValueError (le code) si le fichier n'est pas ce qu'il dit.
    ext 'json' : le tableau d'objets d'openAIP, converti (la géométrie de chaque objet devient celle de sa Feature, le reste ses propriétés)."""
    if os.path.getsize(path) > aero_fetch.MAX_BYTES:
        raise ValueError('too-large')
    with open(path, 'rb') as f:
        try:
            obj = json.loads(f.read().decode('utf-8-sig'))
        except (ValueError, UnicodeDecodeError):
            raise ValueError('unreadable') from None
    if ext == 'geojson':
        if not (isinstance(obj, dict) and obj.get('type') == 'FeatureCollection' and isinstance(obj.get('features'), list)):
            raise ValueError('not-geojson')
        feats, raw = obj['features'], None
    else:
        if not isinstance(obj, list):
            raise ValueError('not-openaip-json')
        feats = [{'type': 'Feature', 'geometry': e['geometry'], 'properties': {k: v for k, v in e.items() if k != 'geometry'}}
                 for e in obj if isinstance(e, dict) and isinstance(e.get('geometry'), dict)]
        if obj and not feats:
            raise ValueError('no-geometry')
        raw = json.dumps({'type': 'FeatureCollection', 'features': feats}, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    if len(feats) > OPENAIP_MAX_FEATURES:
        raise ValueError('too-many-features')
    countries = [str((f.get('properties') or {}).get('country')).lower() for f in feats if isinstance(f, dict) and isinstance((f.get('properties') or {}).get('country'), str)]
    if countries and sum(1 for x in countries if x == cc) * 2 < len(countries):
        raise ValueError('wrong-country')  # le nom dit un pays, les objets en disent un autre
    return raw, len(feats)


def _deposit_zips(dirs, limit):
    """Les zips (sans lien ni dossier, taille bornée) de ces dossiers, les plus récents d'abord, `limit` au plus : leurs chemins."""
    import base_upload
    found = []
    for d in dirs:
        try:
            with os.scandir(d) as it:
                for e in it:
                    if not e.name.lower().endswith('.zip') or e.is_symlink() or not e.is_file(follow_symlinks=False):
                        continue
                    try:
                        st = e.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    if 0 < st.st_size <= base_upload.MAX_BYTES:
                        found.append((st.st_mtime, e.path))      # whatever its name: a package that the profile owns under a name the page cannot give back is said (`rename-file`), never ignored without a word
        except OSError:
            continue
    found.sort(key=lambda x: (-x[0], x[1]))
    return [p for _, p in found[:limit]]


def _deposit_pdf_name(source):
    """Le motif du nom du PDF d'une source (le document que son profil nomme dans `members`), ou None."""
    from aip import sources as aip_sources
    members = (aip_sources.load().get(source) or {}).get('members') or {}
    names = [v for v in members.values() if isinstance(v, str) and v.lower().endswith('.pdf')]
    return re.compile(re.escape(names[0][:-4]) + r'(?: \(\d+\))?\.pdf\Z', re.I | re.A) if len(names) == 1 else None


def _deposit_pickup(job, zones, dry, args, ctx, taken, missing, failed):
    """Les sources de DEPOSIT_PICKUP de ces zones, prises dans Téléchargements : le fichier est RECONNU PAR SON CONTENU (base_upload.recognise, le juge de « Choisir le fichier… »), puis posé par le MÊME chemin que lui
    (base_upload.receive : copie bornée sous data/local/upload/, reconnue une seconde fois, écrite par le profil) ; un zip qui n'est celui d'aucune de ces sources (le SIA, NATS, un autre) n'est pas touché ici.
    Un paquet : les DEPOSIT_SCAN zips les plus récents sont examinés (l'annuaire seul est lu), le plus récent que le profil de la source reconnaît est pris. Un PDF (aimbe) : le plus récent dont le nom est celui du profil ;
    le plan (à blanc) ne le lit pas (le lecteur de PDF ne lit que sous data/local/upload/ : la copie n'a lieu qu'à la prise), la prise le fait reconnaître par le contenu.
    taken : { zone, source, zip: nom, size, files: [nom posé], bytes, cycle, recognised: vrai (paquet) | faux (PDF, au plan) } ; missing : { zone, source, expected, form } ; failed : { zone, source, error: le code du refus, zip }.
    Avec zips (la prise après le plan) : la source que le plan n'a pas montrée n'est pas prise (`not-shown`), un autre fichier que le montré non plus (`changed`)."""
    wanted = [(z, s) for z in zones for s in sources_of(z) if s in DEPOSIT_PICKUP]
    if not wanted:
        return
    import base_upload
    data = ctx['data']
    dirs = list((ctx.get('downloads') or (lambda: []))())
    today = ctx.get('today')
    packages = {s for _, s in wanted if DEPOSIT_PICKUP[s] == 'zip'}
    found, refused = {}, {}
    if packages:
        for path in _deposit_zips(dirs, DEPOSIT_SCAN):
            if job.cancelled() or not packages - set(found):
                break
            name = os.path.basename(path)
            try:
                info = base_upload.recognise(path, base_upload.clean_hint(name), today=today, data=data)
            except base_upload.Refused as r:
                if r.source in packages and r.source not in found and r.source not in refused:
                    refused[r.source] = (name if PICKUP_NAME.match(name) else '', r.code or r.reason)      # the name goes to the page only when it is one the page can give back      # le profil de la source a reconnu ce paquet et son lecteur le refuse : dit, jamais pris
                continue
            except (OSError, ValueError, zipfile.BadZipFile, ImportError):
                continue
            if info.get('source') in packages and info['source'] not in found:
                found[info['source']] = (path, info)
    for z, s in wanted:
        if job.cancelled():
            return
        form = DEPOSIT_PICKUP[s]
        path, info = found.get(s, (None, None)) if form == 'zip' else (None, None)
        if form == 'pdf':
            pat = _deposit_pdf_name(s)
            cands = []
            for d in dirs:
                try:
                    with os.scandir(d) as it:
                        cands += [e.path for e in it if pat and pat.match(e.name) and e.is_file(follow_symlinks=False) and not e.is_symlink() and 0 < e.stat(follow_symlinks=False).st_size <= DEPOSIT_PDF_MAX]
                except OSError:
                    continue
            path = max(cands, key=os.path.getmtime) if cands else None
        if form == 'zip' and info is not None and info.get('zone') != z:
            path = None      # le paquet est d'une autre zone que celle-ci
        if not path:
            if s in refused:
                failed.append({'zone': z, 'source': s, 'error': refused[s][1], **({'zip': refused[s][0]} if refused[s][0] else {})})
            else:
                missing.append({'zone': z, 'source': s, 'expected': '*.zip' if form == 'zip' else (pat.pattern if form == 'pdf' and pat else ''), 'form': 'package' if form == 'zip' else 'pdf'})
            continue
        name, size = os.path.basename(path), os.path.getsize(path)
        if not PICKUP_NAME.match(name):      # the page gives the name back at the take (check_pickup: PICKUP_NAME, ASCII): a name it would refuse is said with a closed code, the pilot renames the file
            failed.append({'zone': z, 'source': s, 'error': 'rename-file'})
            continue
        if 'zips' in args and not dry:
            want = args['zips'].get(s)
            if not want:
                failed.append({'zone': z, 'source': s, 'error': 'not-shown'})
                continue
            if (want['name'], want['size']) != (name, size):
                failed.append({'zone': z, 'source': s, 'error': 'changed', 'zip': name, 'size': size})
                continue
        row = {'zone': z, 'source': s, 'zip': name, 'size': size, 'files': [info['name']] if info else [], 'bytes': size, 'cycle': info.get('cycle') if info else None, 'recognised': info is not None}
        if not dry:
            try:
                with open(path, 'rb') as f:
                    status, body = base_upload.receive(f, size, name, data, merge_pending=lambda: regen_jobs.merge_pending(ctx), expect_source=s)
            except OSError as e:
                failed.append({'zone': z, 'source': s, 'error': type(e).__name__, 'zip': name})
                continue
            if status != 200 or not body.get('ok'):
                failed.append({'zone': z, 'source': s, 'error': body.get('code') or body.get('reason') or 'failed', 'zip': name})
                continue
            row.update(files=[body.get('name') or name], cycle=body.get('cycle') or row['cycle'], recognised=True)
        taken.append(row)
        job.log(f'{z}: {s} ← {name}' + (' (à blanc)' if dry else ''))


def _openaip_pickup(job, zones, dry, args, ctx, taken, failed, skipped):
    # rend { 'openaip': { name, size } } (le total des fichiers que cette passe prendrait : le plan le rend en `shown`, la prise le rend dans zips pour dire « ce sont ceux-là »), ou {}
    """Les exports d'openAIP de Téléchargements pour les zones à code de pays : écrits sous data/sia/openaip/<pays>_<couche>.geojson (au même endroit que ceux d'aero_fetch),
    jamais commités ; rien n'est dit « manquant » quand il n'y en a pas (openAIP n'est qu'un repli). taken : { zone, source: 'openaip', zip: None, from: [fichiers pris],
    files: [fichiers écrits], converted: [fichiers convertis du JSON], unchanged: [fichiers déjà là], size (le total des fichiers pris), bytes } ; skipped : { zone, source,
    name, why: 'format' (XML openAIP 1.1, non lu) | 'layer' (couche non utilisée) }. Avec zips, le total des fichiers que le plan a montré (zips.openaip.size) doit être celui d'aujourd'hui."""
    data = ctx['data']
    dirs = list((ctx.get('downloads') or (lambda: []))())
    found = _openaip_scan(dirs, zones)
    if not found:
        return {}
    plan = {}
    for (cc, layer), slot in sorted(found.items()):
        if 'xml' in slot:
            skipped.append({'zone': cc, 'source': 'openaip', 'name': os.path.basename(slot['xml']), 'why': 'layer' if layer == 'hot' else 'format'})
        if layer == 'hot':
            for ext in ('geojson', 'json'):
                if ext in slot:
                    skipped.append({'zone': cc, 'source': 'openaip', 'name': os.path.basename(slot[ext]), 'why': 'layer'})
            continue
        ext = 'geojson' if 'geojson' in slot else 'json' if 'json' in slot else None
        if ext:
            plan[(cc, layer)] = (slot[ext], ext)
    if not plan:
        return {}
    total = sum(os.path.getsize(p) for p, _ in plan.values())
    shown = {'openaip': {'name': 'openaip', 'size': total}}
    if 'zips' in args:
        want = args['zips'].get('openaip')
        if not want:
            failed.append({'zone': '*', 'source': 'openaip', 'error': 'not-shown'})
            return shown
        if (want['name'], want['size']) != ('openaip', total):
            failed.append({'zone': '*', 'source': 'openaip', 'error': 'changed', 'size': total})
            return shown
    by_zone = {}
    for (cc, layer), (path, ext) in plan.items():
        by_zone.setdefault(cc, []).append((layer, path, ext))
    for cc, items in sorted(by_zone.items()):
        if job.cancelled():
            return shown
        t = {'zone': cc, 'source': 'openaip', 'zip': None, 'from': [], 'files': [], 'converted': [], 'unchanged': [], 'size': 0, 'bytes': 0}
        for layer, path, ext in sorted(items):
            name = f'{cc}_{layer}.geojson'
            try:
                raw, n = _openaip_read(path, ext, cc)
                dest = data_sync.data_path(data, f'sia/openaip/{name}')
                if not dest:
                    raise ValueError('unsafe-path')
                if raw is None:
                    with open(path, 'rb') as f:
                        raw = f.read()
                t['from'].append(os.path.basename(path))
                t['size'] += os.path.getsize(path)
                if ext == 'json':
                    t['converted'].append(os.path.basename(path))
                if dry:
                    t['files'].append(name)
                    t['bytes'] += len(raw)
                    continue
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                if not regen_jobs.inside(os.path.dirname(dest), os.path.realpath(data)):
                    raise ValueError('unsafe-path')
                if aero_fetch.write(dest, raw):
                    t['files'].append(name)
                    t['bytes'] += len(raw)
                else:
                    t['unchanged'].append(name)
            except (ValueError, OSError) as e:
                failed.append({'zone': cc, 'source': 'openaip', 'error': str(e)[:60] if isinstance(e, ValueError) else type(e).__name__, 'name': os.path.basename(path)})
        if t['from']:
            taken.append(t)
            job.log(f"{cc}: openaip ← {len(t['from'])} fichier(s)" + (f", {len(t['converted'])} converti(s) du JSON" if t['converted'] else '') + (' (à blanc)' if dry else ''))
    return shown


class _Quiet:
    """Un travail muet : le plan que le contrôle de la prise recalcule n'écrit rien dans le journal du vrai travail."""
    def log(self, *a, **k):
        pass

    def step(self, *a, **k):
        pass

    def cancelled(self):
        return False


def _eaip_pickup(job, data, dirs, dry, taken, missing, failed):
    """Le « Prendre le fichier téléchargé » du Portugal : les eAIP de Téléchargements lus par leur CONTENU (aero_fetch.eaip_manual), l'édition en vigueur prise (à blanc : montrée) et le GeoJSON écrit comme le fait base/fetch ; un fichier qui ressemble à un eAIP et ne se lit
    pas est un échec DIT avec sa raison (`failed`, error `unrecognised`, `message`), rien trouvé est `missing`."""
    import eaip_annexe15 as core
    prof = core.PROFILES['pt']
    found, refused = aero_fetch.eaip_manual(prof, lambda: dirs)
    for r in refused:
        name, _, why = r.partition(' : ')
        failed.append({'zone': 'pt', 'source': 'navpt', 'error': 'unrecognised', 'zip': name, 'message': why[:200]})
    if not found:
        if not refused:
            missing.append({'zone': 'pt', 'source': 'navpt', 'expected': 'zip + ISO, ISO ou dossier eAIP'})
        return
    pick = aero_fetch.eaip_pick(found)
    row = {'zone': 'pt', 'source': 'navpt', 'zip': pick[2], 'size': os.path.getsize(pick[4]) if os.path.isfile(pick[4]) else 0, 'edition': pick[0], 'files': [core.out_name(prof['name'], pick[0])], 'bytes': 0}
    if not dry:
        files, errors = aero_fetch.navpt(data, downloads=lambda: dirs)
        if errors or not files:
            failed.append({'zone': 'pt', 'source': 'navpt', 'error': 'failed', 'zip': pick[2], 'message': str((errors or ['rien écrit'])[0])[:200]})
            return
        f = files[0]
        row.update({'bytes': f.get('bytes', 0), 'files': [f['name']], **{k: f[k] for k in ('future', 'older_than_cycle', 'skipped') if f.get(k)}})
    job.log(f'pt: navpt ← {pick[2]} : édition du {pick[0]}' + (' (à blanc)' if dry else ''))
    taken.append(row)


def pickup(job, args, ctx):
    """Verbe base/pickup : pour chaque zone, ses sources à déposer à la main que le lanceur sait prendre (PICKUP), puis les exports d'openAIP de Téléchargements. Rend
    { ok, dry, taken: [{ zone, source, zip, files: [noms], bytes }], missing: [{ zone, source, expected }], failed:
    [{ zone, source, error }], skipped: [{ zone, source: 'openaip', name, why }], shown?: { openaip: { name, size } } (à rendre dans zips à la prise), reason? } ; error 'changed' (un autre zip que celui montré), 'not-shown' (avec zips, une
    source que le plan n'a pas montrée) ; missing : aucun fichier au nom attendu dans Téléchargements (le motif dit lequel) ; openAIP : voir _openaip_pickup."""
    data, dry = ctx['data'], args['dry']
    dirs = list((ctx.get('downloads') or (lambda: []))())
    base = os.path.realpath(data)
    taken, missing, failed, sets, parts = [], [], [], [], []
    today = aero_cycles.airac_start(ctx.get('today'))  # le cycle en vigueur (ctx['today'] : les bancs d'essai le fixent)
    held = set()  # (zone, source) à jeux dont le plan montré n'est plus celui d'aujourd'hui (ou qu'il n'a pas montré) : rien n'en est pris
    if 'zips' in args and not dry and not args.get('_sets_only'):
        # le contrôle « le fichier montré est le fichier pris » d'une source à jeux : le plan d'aujourd'hui (à blanc), comparé à celui que la page a montré (le nom des zips à prendre mis bout à bout, la somme de leurs tailles)
        now = {(t['zone'], t['source']): (t['zip'], t['size']) for t in pickup(_Quiet(), {'zones': args['zones'], 'dry': True, '_sets_only': True}, ctx)['taken']}
        for (z, s), (name, size) in now.items():
            want = args['zips'].get(s)
            if not want:
                failed.append({'zone': z, 'source': s, 'error': 'not-shown'})
                held.add((z, s))
            elif (name, size) != (want['name'], want['size']):
                failed.append({'zone': z, 'source': s, 'error': 'changed', 'zip': name, 'size': size})
                held.add((z, s))
    would = {}  # zone → les fichiers que la prise pose (ou poserait, à blanc) : le cycle qui en résulte
    if not args.get('_sets_only') and 'pt' in args['zones'] and 'navpt' in sources_of('pt') and not job.cancelled():
        _eaip_pickup(job, data, dirs, dry, taken, missing, failed)       # NAV Portugal (SOG-0244) : un zip qui porte une ISO, une ISO ou un dossier extrait, reconnu par son contenu
    todo = [(z, s, key, set_, pat) for z in args['zones'] for s in sources_of(z) if s in PICKUP for key, set_, pat in _units(s)]
    before = {z: _in_place(data, PICKUP['nats'], 'AIP') for z in args['zones'] if 'nats' in sources_of(z)}
    for n, (z, s, key, set_, pat) in enumerate(todo):
        if job.cancelled():
            break
        p = PICKUP[s]
        tag = {'set': set_} if set_ else {}
        _step(job, n, len(todo))
        if (z, s) in held:
            continue
        if not set_ and 'zips' in args and s not in args['zips']:
            # avec zips, seules les sources que le plan a montrées sont prises : une source « manquante » au plan dont le zip
            # est arrivé pendant la question n'est pas prise sans contrôle (relecture Sécurisation, ligne 109)
            failed.append({'zone': z, 'source': s, **tag, 'error': 'not-shown'})
            continue
        zp = _latest(dirs, pat, dated=bool(set_), until=today)
        top = _latest(dirs, pat, dated=True) if set_ and zp else ''
        later = _name_cycle(top) if top and top != zp else None  # un envoi d'un cycle à venir laissé dans Téléchargements : dit, pas pris
        if not zp:
            have = _in_place(data, p, set_) if set_ else None
            missing.append({'zone': z, 'source': s, **tag, 'expected': pat, **({'have': have} if set_ else {})})
            if set_:
                sets.append({'zone': z, 'source': s, 'set': set_, 'state': 'missing', 'have': have})
            continue
        want = args.get('zips', {}).get(s) if not set_ else None
        if want and (os.path.basename(zp), os.path.getsize(zp)) != (want['name'], want['size']):
            # le fichier n'est plus celui que le plan a montré : rien de pris pour cette source, le plan est à refaire
            failed.append({'zone': z, 'source': s, **tag, 'error': 'changed', 'zip': os.path.basename(zp), 'size': os.path.getsize(zp)})
            continue
        try:
            if p.get('convert'):
                # une source CONVERTIE (LFV) : l'archive n'est pas déployée, on en lit les pages utiles et on écrit le GeoJSON (sia/zones/se/lfv_se_enr_AAAAMMJJ.geojson), jamais l'archive
                if os.path.getsize(zp) > p.get('max', PICKUP_MAX):
                    raise regen_jobs.TooLarge(f'zip over {p.get("max", PICKUP_MAX) // 1048576} MB')
                import lfv_eaip
                g, issue, n_pts, n_seg, n_routes = lfv_eaip.convert(zp)
                leaf = lfv_eaip.out_name(issue)
                dest = _dest(data, p, leaf)
                if not dest or not PICKUP_NAME.match(leaf) or not p['keep'](leaf):
                    raise ValueError('unsafe-path')
                payload = json.dumps(g, ensure_ascii=False).encode('utf-8')
                if not dry:
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    if not regen_jobs.inside(os.path.dirname(dest), base):
                        raise ValueError('unsafe-path')
                    with open(dest + '.tmp', 'wb') as dst:
                        dst.write(payload)
                    os.replace(dest + '.tmp', dest)
                taken.append({'zone': z, 'source': s, 'zip': os.path.basename(zp), 'size': os.path.getsize(zp), 'files': [leaf], 'bytes': len(payload), 'cycle': aero_cycles.airac_start(datetime.date.fromisoformat(issue)),
                              'points': n_pts, 'segments': n_seg, 'routes': n_routes})
                job.log(f'{z}: {s} ← {os.path.basename(zp)} : {n_pts} points, {n_seg} tronçons' + (' (à blanc)' if dry else ''))
                continue
            if os.path.getsize(zp) > PICKUP_MAX:
                raise regen_jobs.TooLarge(f'zip over {PICKUP_MAX // 1048576} MB')
            with zip_guard.open_zip(zp) as zf:
                infos = regen_jobs.zip_check(zf)  # taille décompressée plafonnée avant toute lecture
                pick = {}
                for i in infos:
                    leaf = i.filename.replace('\\', '/').rsplit('/', 1)[-1]
                    # le nom final passe par la règle des chemins de data/ (noms réservés de Windows, point ou espace finale)
                    if not i.is_dir() and PICKUP_NAME.match(leaf) and p['keep'](leaf) and _dest(data, p, leaf):
                        pick.setdefault(leaf, i)  # un nom une fois : la première entrée qui le porte
                if not pick:
                    failed.append({'zone': z, 'source': s, **tag, 'error': 'nothing-to-take', 'zip': os.path.basename(zp)})
                    continue
                have = _in_place(data, p, set_) if set_ else None
                cyc = next((c[1] for leaf in sorted(pick) if (c := aero_cycles.cycled(f'{p["to"].split("/", 1)[1]}/{leaf}'))), None) if set_ else None
                if set_ and all(os.path.isfile(_dest(data, p, leaf)) and os.path.getsize(_dest(data, p, leaf)) == i.file_size for leaf, i in pick.items()):
                    # le jeu est déjà posé tel quel : rien à prendre, dit (un deuxième passage n'écrit rien)
                    sets.append({'zone': z, 'source': s, 'set': set_, 'state': 'in-place', 'zip': os.path.basename(zp), 'size': os.path.getsize(zp), 'have': have, 'cycle': cyc, **({'later': later} if later else {})})
                    would.setdefault(z, set()).update(pick)
                    continue
                out = os.path.join(data, *p['to'].split('/'))
                if not dry:
                    os.makedirs(out, exist_ok=True)
                    if not regen_jobs.inside(out, base):
                        raise ValueError('unsafe-path')
                    for leaf, i in pick.items():
                        dest = _dest(data, p, leaf)
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        if not regen_jobs.inside(os.path.dirname(dest), base):
                            raise ValueError('unsafe-path')
                        with zf.open(i) as src, open(dest + '.tmp', 'wb') as dst:
                            shutil.copyfileobj(src, dst)
                        os.replace(dest + '.tmp', dest)
                row = {'zone': z, 'source': s, 'zip': os.path.basename(zp), 'size': os.path.getsize(zp), 'files': sorted(pick), 'bytes': sum(i.file_size for i in pick.values())}
                if not set_:
                    taken.append(row)
                else:
                    parts.append({**row, 'set': set_, 'cycle': cyc})
                    sets.append({'zone': z, 'source': s, 'set': set_, 'state': 'waiting' if dry else 'taken', 'zip': os.path.basename(zp), 'size': os.path.getsize(zp), 'have': have, 'cycle': cyc, **({'later': later} if later else {})})
                    would.setdefault(z, set()).update(pick)
                job.log(f'{z}: {s} ← {os.path.basename(zp)} : {len(pick)} fichier(s)' + (' (à blanc)' if dry else ''))
        except (zipfile.BadZipFile, OSError, ValueError, regen_jobs.TooLarge) as e:
            failed.append({'zone': z, 'source': s, **tag, 'error': str(e)[:120] if isinstance(e, (ValueError, regen_jobs.TooLarge)) else type(e).__name__})
    for z, s in dict.fromkeys((x['zone'], x['source']) for x in parts):  # une source à jeux : UNE entrée (comme les autres sources, la page la montre et la rend telle quelle), le détail par jeu dedans
        mine = [x for x in parts if (x['zone'], x['source']) == (z, s)]
        taken.append({'zone': z, 'source': s, 'zip': '+'.join(x['zip'] for x in mine), 'size': sum(x['size'] for x in mine), 'files': sorted(f for x in mine for f in x['files']), 'bytes': sum(x['bytes'] for x in mine),
                      'cycle': next((x['cycle'] for x in mine if x['cycle']), None), 'sets': [{k: x[k] for k in ('set', 'zip', 'size', 'cycle')} for x in mine]})
    zones = {}  # par zone à jeux : le cycle en place avant, celui qui en résulte (l'AIP date la zone), l'état de chaque jeu
    for z in before:
        names = {f'{n}' for n in (os.listdir(os.path.join(data, 'sia', 'zones', z)) if os.path.isdir(os.path.join(data, 'sia', 'zones', z)) else [])} | would.get(z, set())
        after = max([c[1] for n in names if (c := aero_cycles.cycled(f'zones/{z}/{n}'))] or [None], key=lambda x: x or '')
        zones[z] = {'before': before[z], 'cycle': after, 'sets': sorted((x for x in sets if x['zone'] == z), key=lambda x: x['set'])}
    skipped = []
    if args.get('_sets_only'):
        return {'taken': taken, 'zones': zones}
    # SOG-0150 : ce qui est DÉJÀ là n'est pas « rien à prendre » : les jeux déjà posés sont dits (inPlace), et, quand la page dit la case « personnel » (personal), ceux d'une source à usage personnel qu'elle ne déclare pas :
    # présents, jamais lus (la construction les ignore)
    in_place = [{'zone': z, 'source': 'nats', 'sets': [x['set'] for x in v['sets'] if x['state'] == 'in-place']} for z, v in zones.items() if any(x['state'] == 'in-place' for x in v['sets'])]
    personal = args.get('personal')
    unread = [{'zone': z, 'source': 'nats', 'why': 'personal', 'cycle': v['cycle'], 'sets': sorted(x['set'] for x in v['sets'] if x['state'] in ('in-place', 'taken', 'waiting'))} for z, v in zones.items()
              if personal is not None and 'nats' not in personal and 'nats' in aero_cycles.PERSONAL_CYCLED and any(x['state'] in ('in-place', 'taken', 'waiting') for x in v['sets'])]
    if not job.cancelled():
        _deposit_pickup(job, args['zones'], dry, args, ctx, taken, missing, failed)
    shown = _openaip_pickup(job, args['zones'], dry, args, ctx, taken, failed, skipped)
    reason = 'cancelled' if job.cancelled() else 'failed' if failed and not taken else 'partial' if failed else None
    res = {'ok': reason is None, 'dry': dry, 'taken': taken, 'missing': missing, 'failed': failed, 'skipped': skipped, **({'inPlace': in_place} if in_place else {}), **({'unread': unread} if unread else {}), **({'zones': zones} if zones else {}), **({'shown': shown} if shown else {})}
    if reason:
        res['reason'] = reason
    if args.get('build') and not dry and not args.get('_sets_only') and not job.cancelled():
        # SOG-0180 : « Prendre le fichier » enchaîne la construction des zones dont un fichier vient d'être pris (un seul geste) : base/update sans téléchargement, sur ces zones seulement, avec la même case « personnel » ; son résultat est rendu sous `update`
        zones_taken = sorted({t['zone'] for t in taken if t.get('source') != 'openaip' or t.get('zone')})
        if zones_taken:
            upd, check_upd = regen_jobs.REGISTRY[('base', 'update')]
            a = check_upd({'zones': zones_taken, 'personal': list(args.get('personal') or []), 'fetch': False})
            if a is not None:
                try:
                    u = upd(job, a, ctx)
                except Exception as e:      # jamais un échec muet : la prise a eu lieu, la construction dit pourquoi elle n'a pas pu
                    u = {'ok': False, 'reason': 'failed', 'message': regen_jobs.clean_error(f'{type(e).__name__}: {e}', ctx)[:300]}
                res['update'] = {k: u[k] for k in ('ok', 'reason', 'message', 'built', 'failed', 'excluded', 'after', 'nothing', 'notBuildable', 'waiting') if k in u}
                if not u.get('ok') and not res.get('reason'):
                    res['reason'] = 'build-failed'
                    res['ok'] = False
    return res


# ----------------------------------------------------------------------------------------------------------------------- base/move-sources
# Le déplacement des XML bruts du SIA de la racine de data/sia/ vers data/local/sources/sia/<cycle>/ (DATA_MAP § 4 et § 6.2, lot C2, 5 nov. 2026) : le mélange « sources du cycle d'avant, base du cycle en cours »
# de ce dossier est ce que l'utilisateur voyait comme « toujours périmé ». Chaque fichier est COPIÉ, vérifié (taille et SHA-256), puis l'ancien retiré ; l'ancien d'un fichier suivi par git est gardé (le retirer
# serait une suppression pour tous les postes). Un manifeste ancien → nouveau (data/local/sources/sia/_manifest.json) permet de défaire (`undo`) : jamais sur un fichier déjà revenu à l'ancien chemin. Rien n'est
# purgé : ni un cycle ancien, ni un doublon différent (conflit, dit). La construction lit l'emplacement nouveau puis, à défaut, l'ancien (base.list_inputs) : le déplacement n'est pas un préalable.
MANIFEST_SIA = 'local/sources/sia/_manifest.json'
MOVE_MAX = 500 * 1024 * 1024  # un XML du SIA fait quelques dizaines de Mo : au-delà, pas déplacé


def check_move(a):
    """Contrôle des arguments de base/move-sources (→ 400 si None) : { dry?: vrai par défaut, undo?: faux par défaut } et rien d'autre."""
    if not isinstance(a, dict) or not set(a) <= {'dry', 'undo'}:
        return None
    dry, undo = a.get('dry', True), a.get('undo', False)
    return {'dry': dry, 'undo': undo} if isinstance(dry, bool) and isinstance(undo, bool) else None


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _manifest(data):
    try:
        with open(data_sync.data_path(data, MANIFEST_SIA) or '', encoding='utf-8') as f:
            doc = json.load(f)
        return [m for m in doc.get('moves', []) if isinstance(m, dict) and all(isinstance(m.get(k), str) for k in ('from', 'to', 'sha256'))]
    except (OSError, ValueError, AttributeError):
        return []


def _write_manifest(data, moves):
    path = data_sync.data_path(data, MANIFEST_SIA)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump({'schema': 1, 'moves': moves}, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


def _copy_checked(src, dest, sha):
    """Copie src en dest (.tmp puis remplacement) et vérifie le SHA-256 du résultat ; lève ValueError sinon (le .tmp est retiré)."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + '.tmp'
    try:
        shutil.copyfile(src, tmp)
        if _sha(tmp) != sha:
            raise ValueError('sha-mismatch')
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def move_sources(job, args, ctx):
    """Verbe base/move-sources, refusé sous la synchronisation de data/ (SOG-0030) : un déplacement RÉEL (ni le plan à blanc, ni rien d'autre) prend le verrou de synchronisation du lanceur (ctx['sync_lock'], SYNC_LOCK de
    tools/launch.py) sans l'attendre et le garde pendant toute l'opération ; une synchronisation en cours le tient : le verbe répond { ok: False, reason: 'syncing' } et ne touche à rien ; une synchronisation qui voudrait partir
    pendant le déplacement attend la fin. Le reste du contrat est celui de _move_sources."""
    lock = ctx.get('sync_lock')
    if args['dry'] or lock is None:
        return _move_sources(job, args, ctx)
    if not lock.acquire(blocking=False):
        return {'ok': False, 'dry': False, 'undo': args['undo'], 'reason': 'syncing', 'moved': [], 'already': [], 'kept': [], 'conflicts': [], 'failed': [],
                'message': 'data/ is being synchronised: nothing moved; try again when the synchronisation is over'}
    try:
        return _move_sources(job, args, ctx)
    finally:
        lock.release()


def _move_sources(job, args, ctx):
    """Verbe base/move-sources. Rend { ok, dry, undo, moved: [{ name, cycle, from, to, bytes }], already: [noms] (déjà au nouvel emplacement, identiques : l'ancien retiré), kept: [{ name, why }] (ancien gardé :
    'tracked' suivi par git), conflicts: [{ name, why }] ('different' : un autre fichier de même nom à l'autre endroit ; 'present' : le chemin de retour est pris), failed: [{ name, error }], manifest, reason? }.
    À blanc (dry) par défaut : le plan. undo : le manifeste lu à l'envers."""
    data, dry, undo = ctx['data'], args['dry'], args['undo']
    base = os.path.realpath(data)
    moved, already, kept, conflicts, failed = [], [], [], [], []
    manifest = _manifest(data)
    if undo:
        keep = []
        for m in reversed(manifest):
            name = os.path.basename(m['to'])
            old, new = data_sync.data_path(data, m['from']), data_sync.data_path(data, m['to'])
            if job.cancelled():
                keep.append(m)
                continue
            if not old or not new or not SIA_ROOT.match(name):
                failed.append({'name': name, 'error': 'unsafe-path'})
                continue
            if not os.path.isfile(new):
                keep.append(m)  # déjà retourné ou retiré à la main : l'entrée reste dite, rien n'est inventé
                conflicts.append({'name': name, 'why': 'missing'})
                continue
            if os.path.exists(old):
                keep.append(m)
                conflicts.append({'name': name, 'why': 'present'})  # le chemin de retour est pris : jamais écrasé
                continue
            try:
                if _sha(new) != m['sha256']:
                    keep.append(m)
                    conflicts.append({'name': name, 'why': 'different'})
                    continue
                if not dry:
                    if not regen_jobs.inside(os.path.dirname(old), base):
                        raise ValueError('unsafe-path')
                    _copy_checked(new, old, m['sha256'])
                    os.remove(new)
                moved.append({'name': name, 'cycle': os.path.basename(os.path.dirname(m['to'])), 'from': m['to'], 'to': m['from'], 'bytes': os.path.getsize(old if not dry else new)})
            except (OSError, ValueError) as e:
                keep.append(m)
                failed.append({'name': name, 'error': str(e)[:60] if isinstance(e, ValueError) else type(e).__name__})
        if not dry:
            try:
                _write_manifest(data, list(reversed(keep)))
            except OSError:
                failed.append({'name': '_manifest.json', 'error': 'write-failed'})
    else:
        root = os.path.join(data, 'sia')
        try:
            names = sorted(e.name for e in os.scandir(root) if SIA_ROOT.match(e.name) and e.is_file(follow_symlinks=False) and not e.is_symlink())
        except OSError:
            names = []
        try:
            tracked = tracked_among(ctx, [f'sia/{n}' for n in names])
        except RuntimeError as e:
            job.log(f'git: suivi des fichiers non vérifié ({e}) : les anciens sont gardés')
            tracked = {f'sia/{n}'.lower() for n in names}
        new_moves = []
        for i, name in enumerate(names):
            if job.cancelled():
                break
            _step(job, i, len(names))
            cycle = (aero_cycles.cycled(name) or ('', ''))[1]
            old = os.path.join(root, name)
            rel_old, rel_new = f'sia/{name}', f'local/sources/sia/{cycle}/{name}'
            new = data_sync.data_path(data, rel_new) if cycle else ''
            if not new or not data_sync.data_path(data, rel_old):
                failed.append({'name': name, 'error': 'unsafe-path'})
                continue
            try:
                size = os.path.getsize(old)
                if size > MOVE_MAX:
                    raise ValueError('too-large')
                sha = _sha(old)
                if os.path.isfile(new):
                    if _sha(new) != sha:
                        conflicts.append({'name': name, 'why': 'different'})  # un autre fichier de même nom au nouvel endroit : ni l'un ni l'autre n'est touché
                        continue
                    already.append(name)
                else:
                    if not dry:
                        os.makedirs(os.path.dirname(new), exist_ok=True)
                        if not regen_jobs.inside(os.path.dirname(new), base):
                            raise ValueError('unsafe-path')
                        _copy_checked(old, new, sha)
                    moved.append({'name': name, 'cycle': cycle, 'from': rel_old, 'to': rel_new, 'bytes': size})
                    new_moves.append({'from': rel_old, 'to': rel_new, 'size': size, 'sha256': sha, 'at': time.strftime('%Y-%m-%dT%H:%M:%S')})
                if not dry:
                    if _is_tracked(f'sia/{name}', tracked):
                        kept.append({'name': name, 'why': 'tracked'})  # suivi par git : le retirer serait une suppression pour tous les postes
                    else:
                        os.remove(old)
            except (OSError, ValueError) as e:
                failed.append({'name': name, 'error': str(e)[:60] if isinstance(e, ValueError) else type(e).__name__})
        if not dry and new_moves:
            try:
                _write_manifest(data, manifest + new_moves)
            except OSError:
                failed.append({'name': '_manifest.json', 'error': 'write-failed'})
    for m in moved:
        job.log(f"{'retour de' if undo else 'déplacé :'} {m['name']} → {m['to']}" + (' (à blanc)' if dry else ''))
    reason = 'cancelled' if job.cancelled() else 'failed' if failed and not moved and not already else 'partial' if failed or conflicts else None
    res = {'ok': reason is None, 'dry': dry, 'undo': undo, 'moved': moved, 'already': already, 'kept': kept, 'conflicts': conflicts, 'failed': failed, 'manifest': MANIFEST_SIA}
    if reason:
        res['reason'] = reason
    return res

VERBS = {
    ('base', 'fetch'): (fetch, check_fetch),
    ('base', 'purge'): (purge, check_purge),
    ('base', 'pickup'): (pickup, check_pickup),
    ('base', 'move-sources'): (move_sources, check_move),
}
