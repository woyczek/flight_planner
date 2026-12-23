"""Le lecteur de l'eAIP du SIA (France) : procédures (SID, STAR, approches codées et axes finaux ILS/LOC partiels), au schéma commun d'aerodb (frame/aerodb/SPEC.md § 5 quinquies).

Source : les pages « AD 2 <OACI> DATA … CODE » de l'eAIP (tables de codage ARINC : une ligne par tronçon) et « AD 2 <OACI>
DATA 01 » (coordonnées des points propres aux procédures). Lecture des PDF par pypdf, dépendance FACULTATIVE de ce
constructeur de poste (jamais du lanceur ni de la page) : installer_bibliotheques.cmd (ou .sh). Le reste est la bibliothèque standard.

  python tools/proc_sia.py LFBD LFAV --eaip https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_01_OCT_2026/FRANCE/AIRAC-2026-10-01 \
      --out data/proc [--cache dossier] [--base-dir dossier_base_sia] [--rows-dir dossier_pour_fixtures]

Écrit <out>/<cycle>/<OACI>.json et <out>/<cycle>/index.json (cycle = date de l'AIRAC lue dans l'adresse). Statut « check »
(à vérifier) : extrait de pages PDF, jamais un fichier officiel. Une ligne illisible est signalée dans `warnings`, jamais devinée.
Les axes finaux ILS/LOC peuvent aussi être construits des positions DATA et AD 2.12, avec un statut explicitement partiel ; le profil IAC et les manœuvres non codées restent à lire.

Les autres morceaux (V3 § 10.29 (b)) : proc_pdf (lecture des PDF), proc_layouts (les dispositions étrangères), proc_records (lignes → fiches), proc_geometry (le contrôle).
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse, quote
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

import safe_json
import outbound  # le User-Agent du lanceur, chaque échec dit en console
from aip.package import feed_bounded  # la page est donnée à l'analyseur par blocs (SOG-0831)
import proc_geometry as G
from proc_layouts import BY_NAME, alt_constraint, alt_ft, amdt_number, DASHES, detect_layout, dms, fingerprint, FIXLESS, _is_leg_row, KNOWN_FINGERPRINTS, MONTHS, page_date, PATH_TERMINATORS
from proc_pdf import PDF_NAME, all_pages_rows, iac_pages_rows, first_page_rows, safe_path, pdf_pages, PdfTimeout, scan_pdf, show_page
from proc_records import build_pdf_dir, final_only_record, mark_track, page_reason, records


ICAO_RE = re.compile(r'^[A-Z0-9]{4}$')
CODE_PAGE = re.compile(r'^AD_2_([A-Z]{4})_DATA_.*CODE.*\.pdf$')
AIRAC_IN_URL = re.compile(r'AIRAC-(\d{4}-\d{2}-\d{2})')
CHART_KINDS = [('ADC', 'ADC'), ('APDC', 'APDC'), ('GMC', 'GMC'), ('SID', 'SID'), ('STAR', 'STAR'), ('IAC', 'IAC'), ('VAC', 'VAC'),
               ('DATA', 'DATA'), ('MIA', 'MIA'), ('MVA', 'MVA'), ('AOC', 'AOC'), ('ARC', 'ARC'), ('PATC', 'PATC'), ('TEXT', 'TEXT')]


def _data_text(row):
    """Une page DATA écrit parfois les secondes avec une VIRGULE (« 38,0'' ») et les minutes avec « ’ » (LFBG, 14 déc. 2026 : aucun de ses 29 points n'était lu) : la forme que dms() lit, rien d'autre
    n'est changé (les autres lecteurs gardent leur dms : une forme non standard lue là où elle n'est pas publiée serait un défaut)."""
    row = re.sub(r"(\d{1,2}['’]\s*\d{1,2}),(\d{1,3})(?=\s*(?:''|\"|’’|”))", r"\1.\2", row)
    return re.sub(r"(°\s*\d{1,2})’(?!’)", r"\1'", row)


def parse_data01(rows, conflicts=None):
    """Coordonnées des points d'une page « DATA 01 » : { identifiant: (lat, lon) } ; les « REF ENR » n'y sont pas. Un point initial d'ILS peut s'imprimer « IG08L ( IF ILS/LOC RWY 08L )  48°58'16.5'' N … »
    (Paris-CDG) : le nom, puis sa fonction entre parenthèses, puis la position. Un nom donné deux fois à deux positions n'est pas gardé : il est mis dans `conflicts` (un ensemble, si donné), jamais
    choisi sans le dire ; une position hors des bornes d'une latitude ou d'une longitude n'est pas lue."""
    out, bad = {}, set() if conflicts is None else conflicts

    def keep(name, c):
        if not c or name in bad or not (abs(c[0]) <= 90 and abs(c[1]) <= 180):
            return
        if name in out and out[name] != c:
            out.pop(name)
            bad.add(name)
        else:
            out[name] = c
    for r in rows:
        r = _data_text(r)
        m = re.match(r'^(?:[←→]\s*)?([A-Z0-9]{2,6})\s+(?:\(\s*IF [^)]*\)\s+)?(\d{1,2}°.*)$', r)
        c = m and dms(m.group(2))
        if c:
            keep(m.group(1), c)
            continue
        m = re.match(r'^FAP/FAF (FL\d{2}[LRC]?)\s+(\d.*)$', r.strip())       # LFLL : le FAF d'une approche RNP est un point nommé FL17L, imprimé « FAP/FAF FL17L 45°50'52.3'' N … » (sans lui la table RNP restait sans position)
        c = m and dms(m.group(2))
        if c:
            keep(m.group(1), c)
    return out


FAF_ROW = re.compile(r'^(?:(?:FAF|FAP)(?:\s+\d{3,5})?\s+(?:ILS/LOC|ILS|LOC)(?: ?\+ ?DME)?|(?:FAP/FAF|FAF/FAP)(?:\s+(?:ILS/LOC|ILS|LOC))?)(?:\s+[S-Z])?\s*(?:RWY\s*)?(\d{2}[LRC]?)\s+(.*)$')


def parse_faf(rows):
    """Les points d'approche finale (FAF) des approches ILS / LOC d'une page DATA : { piste : (lat, lon) } d'après les lignes « FAF LOC RWY 06  48°37'50.4'' N 002°03'57.2'' E ». La page ne donne ni
    nom de point ; certaines étiquettes portent une altitude (parse_faf_details). Le constructeur nomme le point « FAF » + la piste. Les lignes « FAF VOR RWY … » (approches VOR) n'en font pas partie."""
    return {rw: detail['pos'] for rw, detail in parse_faf_details(rows).items()}


def parse_faf_details(rows):
    """Final fix positions and altitude when printed in the label (e.g. Rennes 'FAF 2000 LOC').

    VOR/RNP fixes are excluded. A LOC label alone is not evidence of an ILS: the builder also
    checks the aerodrome's IAC index before choosing the final's navigation type.
    """
    out = {}
    for r in rows:
        r = r.strip()
        m = FAF_ROW.match(r)
        c = m and dms(m.group(2))
        if c:
            head = r[:m.start(2)]
            level = re.match(r'^(?:FAF|FAP)\s+(\d{3,5})\s+(?:ILS|LOC)', head)
            out.setdefault(m.group(1), {'pos': c, 'alt': int(level[1]) if level else None,
                                       'kind': 'ILS' if 'ILS' in head else 'LOC' if 'LOC' in head else None})
    return out


def parse_matf(rows):
    """Published missed-approach turning fixes shared by NDB/DME and ILS/LOC."""
    out, conflicts = {}, set()
    for row in rows:
        match = re.match(r'^MATF NDB/DME ILS/LOC RWY\s*(\d{2}[LRC]?)\s+(.+)', row.strip())
        position = dms(match[2]) if match else None
        if position:
            rw = match[1]
            if rw in conflicts:
                continue
            if rw in out and (out[rw]['lat'], out[rw]['lon']) != position:
                conflicts.add(rw)
                out.pop(rw)
                continue
            out[match[1]] = {'lat': position[0], 'lon': position[1], 'role': 'MATF', 'coordinates': 'published DATA'}
    return out


IF_ROW = re.compile(r'^IF (?:(?:ILS/LOC|ILS|LOC)(?: RNP)?(?: [S-Z])? )?RWY ?(\d{2}[LRC]?)\s+(\d.*)$')


def parse_if(rows):
    """Les points initiaux SANS NOM d'approches ILS / LOC d'une page DATA : { piste : (lat, lon) } d'après les lignes « IF ILS/LOC RWY 07  48°40'05.1'' N 002°04'58.4'' E » (SOG-0022 : l'ILS 07 de Paris-Orly,
    dont la table de codage ne code pas le point initial, la page DATA en donne la position). Un point initial nommé s'imprime « IF ILS/LOC RWY 06 REF IPO06 » : sans position ici, il est lu dans
    la table de codage ; ces lignes-là ne sont pas reprises. Comme le FAF, le point n'a ni nom ni altitude dans la source : le constructeur le nomme « IF » + la piste (with_threshold, proc_records)."""
    out = {}
    for r in rows:
        m = IF_ROW.match(r.strip())
        c = m and dms(m.group(2))
        if c:
            out.setdefault(m.group(1), c)
    return out


# ---------------------------------------------------------------------------------------------------------- tables de codage
def _cells(tokens):
    """Cellules d'une ligne : un mot de tirets vaut autant de cellules vides que de tirets (la page colle les vides)."""
    out = []
    for t in tokens:
        if all(c in DASHES for c in t):
            out += [None] * len(t)
        else:
            out.append(t)
    return out


RUNWAY_LIST = re.compile(r'((?:\s*[/-]\s*\d{2}[LRC]?)+)')


def _runway_list(first, rest):
    """Pistes d'un titre : « 14L » suivi de « / 14R » ou « -14R » (« RWY 14L / 14R », « RWY14L-14R », « RWY 20-24-25 »)."""
    m = RUNWAY_LIST.match(rest)
    return [first] + (re.findall(r'\d{2}[LRC]?', m.group(1)) if m else [])


def _own_title(rows):
    """Titre d'une page INA / FNA qui n'est pas « RNP » : la ligne que la page imprime pour elle-même (« INA RNAV (GNSS) RWY 14R », « FNA ILS Z or LOC Z RWY 14L »,
    « FNA ILS CAT I ou / or CAT II et / and CAT III ou / or LOC RWY 07 ») ; les lignes qui la citent (« Linked to FNA RNP RWY 14L ») ne comptent pas. (type, pistes, intitulé) ou None."""
    for r in rows:
        m = re.match(r'^(INA|FNA)\s+(.*?)\s*RWY\s*(\d{2})\s*([LRC]?)(?:\s+[A-Z][A-Z ()-]+)?\s*$', r)          # « RWY 32 L » (INA RNAV(GNSS) RWY 32 L) comme « RWY 32L » ; LFPG : le nom du terrain suit sur la ligne (« INA RNAV RWY 27L PARIS CHARLES DE GAULLE »)
        if not m or (m.group(1) == 'FNA' and m.group(2).startswith('RNP')):
            continue
        rw = m.group(3) + m.group(4)
        mid = re.sub(r'\s*\b(?:ou|et)\s*/\s*(or|and)\b', r' \1', re.sub(r'(\w)\(', r'\1 (', re.sub(r'\s+', ' ', m.group(2))))
        return 'APP', [rw], f'{m.group(1) if m.group(1) == "INA" else ""} {mid} RWY {rw}'.strip().replace('  ', ' ')
    return None


def _title(rows):
    """(type, pistes, intitulé) d'après le titre de la page (« SID RNAV RWY 23 », « SID RNAV RWY 14L / 14R », « RNP RWY 29 », « STAR RNAV RWY ALL », « INA RNAV (GNSS) RWY 14R »,
    « FNA ILS … RWY 14L ») ; le départ POGO (« SID RNAV POGO » puis « POGO RNAV RWY 06-07 ») n'a pas de piste dans son titre de type."""
    own = _own_title(rows)
    if own:
        return own
    for row in rows[:14]:
        # Current civil ILS tables print PRECODING ILS..., then their own ILS/LOC
        # title without INA/FNA. References beginning "See chart" are not titles.
        m = re.fullmatch(r'((?:ILS|LOC)(?:\s+[A-Za-z0-9/]+){0,30})\s+RWY\s*(\d{2}[LRC]?)', row)
        if m:
            nav = re.match(r'(?:ILS|LOC)(?:\s+[S-Z])?\b', m[1])[0]
            return 'APP', [m[2]], nav + ' RWY ' + m[2]
    for r in rows:
        m = re.search(r'\b(SID|STAR|RNP[A-Z ]*?)\s*(?:RNAV\s+)?RWY\s*(\d{2}[LRC]?|ALL)\b', r)
        if m:
            kind = 'APP' if m.group(1).startswith('RNP') else m.group(1)
            return kind, ([] if m.group(2) == 'ALL' else _runway_list(m.group(2), r[m.end():])), re.sub(r'\s+', ' ', m.group(0)).strip()
    kind = next((m.group(1) for m in (re.match(r'^(SID|STAR)\b', r) for r in rows) if m), None)
    if kind:
        for r in rows:
            m = re.search(r'\bRWY\s*(\d{2}[LRC]?)', r)
            if m:
                return kind, _runway_list(m.group(1), r[m.end():]), re.sub(r'\s+', ' ', r).strip()
        return kind, [], ''
    return None, [], ''
LANE = re.compile(r'^RWY ?(\d{2}[LRC]?)(?: -)? (\d{1,3}) (\d{1,3}\.\d)$')       # « RWY14R 141 142.9 » : en-tête de piste d'un départ à plusieurs pistes (cap magnétique et vrai de la piste) ; « RWY09L - 087 088.4 » (LFPG) : la colonne de l'identifiant de procédure, vide, imprime un tiret


SPELLED_MAX = 40      # un mot recomposé d'une suite de caractères espacés : jamais plus de 40 signes (le plus long vu : « FL110FL110250 », 13)


def _spelled(run, after_pt=False):
    """Mot(s) recomposé(s) d'une suite de caractères que l'extracteur a espacés un à un (« D F P O 2 0 4 Y e s » → DF PO204 Yes ; « F L 1 1 0 F L 1 1 0 2 5 0 » → FL110 FL110 250)."""
    if len(run) > 1 and run[0] in 'LR' and (run[1].isdigit() or run.startswith(('LFL', 'RFL'))):        # le sens du virage collé au nombre qui suit
        return [run[0]] + _spelled(run[1:])
    m = re.fullmatch(r'([A-Z]{2})([A-Z0-9]{2,6}?)(Yes)?', run)
    if m and m.group(1) in PATH_TERMINATORS and not after_pt:        # après un terminateur déjà lu (« IF V A G N A »), la suite est UN point : « VA » de VAGNA n'est pas le terminateur VA
        return [m.group(1), m.group(2)] + (['Yes'] if m.group(3) else [])
    if 'FL' in run and len(run) <= SPELLED_MAX and re.fullmatch(r'(?:FL\d{3}|\d+(?:\.\d+)?(?![\d.]))+', run):      # SOG-0667 (Sécurisation) : le mot vient du texte d'un PDF : borne de longueur ET forme sans ambiguïté (un nombre prend tous ses chiffres : temps linéaire, jamais exponentiel)
        return re.findall(r'FL\d{3}|\d+(?:\.\d+)?', run)
    return [run]


def _navspec_last(t):
    """Colonne « Nav Spec » (« RNAV 1 », LFPG SID 08 / 09 et POGO 26) : la page la coupe sur deux lignes et l'extracteur la déplace, en tête de ligne (« RNAV 1CF PG081 … »), collée au
    terminateur, ou après son chiffre (« … 1 RNAV », « 1RNAV »). Les autres cellules gardent leur ordre : le mot est retiré où il est et remis à la fin de la ligne, « RNAV 1 »."""
    s = ' '.join(t)
    m = re.search(r'\bRNAV\s*(\d)(?=[A-Z]|\s|$)', s) or re.search(r'(?<![\d.A-Z])(\d)\s*RNAV\b', s)
    if not m:
        return t
    return (s[:m.start()] + ' ' + s[m.end():]).split() + ['RNAV', m.group(1)]


def _unsplit(res, numbers):
    """Cellules des pages FNA de LFPG dont l'extracteur a espacé un identifiant ou un nombre (« FG26 L », « PG65 0 », « 26 4 265. 7 », « 400 0 ») : rejointes quand la colonne ne laisse
    qu'une lecture. Un identifiant de point (deux lettres et deux chiffres, ou RWnn) suivi de L, R, C ou d'un chiffre seul, puis de la cellule de survol (« - », « Yes », « Y »), est
    un seul mot ; deux chiffres puis un chiffre seul valent un cap magnétique (trois chiffres, jamais deux) ; « 265. » puis un chiffre est un cap vrai ; trois chiffres puis « 0 » sont une
    altitude de quatre chiffres (ces trois dernières règles aux seules pages d'approche, `numbers`) ; un identifiant de quatre lettres suivi d'une lettre seule puis de la cellule de survol
    (« ADAD A - ») est un identifiant de cinq lettres (ADADA, EDOXA : pages DATA 01 à 05)."""
    out, i = [], 0
    while i < len(res):
        w = res[i]
        nxt = res[i + 1] if i + 1 < len(res) else None
        nn = res[i + 2] if i + 2 < len(res) else None
        if out and out[-1] in PATH_TERMINATORS and re.fullmatch(r'(?:[A-Z]{2}|RW)\d{2}', w) and nxt and re.fullmatch(r'[LRC\d]', nxt) and nn in ('-', 'Yes', 'Y'):
            out.append(w + nxt)
            i += 2
        elif out and out[-1] in PATH_TERMINATORS and re.fullmatch(r'[A-Z]{4}', w) and nxt and re.fullmatch(r'[A-Z]', nxt) and nn in ('-', 'Yes', 'Y'):
            out.append(w + nxt)
            i += 2
        elif not numbers:
            out.append(w)
            i += 1
        elif re.fullmatch(r'\d{2}', w) and nxt and re.fullmatch(r'\d', nxt):
            out.append(w + nxt)
            i += 2
        elif re.fullmatch(r'\d{1,3}\.', w) and nxt and re.fullmatch(r'\d', nxt):
            out.append(w + nxt)
            i += 2
        elif re.fullmatch(r'\d{3}', w) and nxt == '0':
            out.append(w + nxt)
            i += 2
        else:
            out.append(w)
            i += 1
    return out


def _rejoin_cells(out):
    """Cellules que l'extracteur a coupées au mauvais endroit, remises en un mot (après la recomposition des lettres espacées) : la cellule de survol « y es » (« APCH TF RW17L y es 173 … »), la
    lettre de la piste collée à ce « y » (« RW17 R y es » → RW17R, Yes), la cellule vide et la précision coupées (« -1 .0 » → -, 1.0). LFLL, pages RNP, 6 nov. 2026 (SOG-0044)."""
    res, i = [], 0
    while i < len(out):
        w = out[i]
        nxt, nn = (out[i + 1] if i + 1 < len(out) else ''), (out[i + 2] if i + 2 < len(out) else '')
        if re.fullmatch(r'RW\d{2}', w) and re.fullmatch(r'[LRC]y', nxt) and nn.lower() == 'es':
            res += [w + nxt[0], 'Yes']
            i += 3
        elif (w + nxt).lower() == 'yes' and w.lower() in ('y', 'ye'):
            res.append('Yes')
            i += 2
        elif re.fullmatch(r'-\d', w) and re.fullmatch(r'\.\d', nxt):
            res += ['-', w[1:] + nxt]
            i += 2
        else:
            res.append(w)
            i += 1
    return res


DASHES_ONLY = frozenset(('-', '--', '---', '----'))


def norm_tokens(row, split=False):
    """Mots d'une ligne de tableau, remis en forme avant lecture : lettres et chiffres espacés un à un recomposés (« Y e s », « 1 . 0 », « D F P O 2 0 4 »), « FL 070 » → FL070,
    terminateur collé à des tirets (« F M-- » → FM --) ou virage collé à des tirets (« L- », « ---L »), virgule décimale → point (« 198,4 » → 198.4), colonne « Nav Spec » remise en fin de ligne
    (_navspec_last), `split` : identifiants et nombres espacés des pages d'approche rejoints (_unsplit). Ne change aucune valeur : elle remet seulement les mots où l'extracteur les avait
    coupés ou collés."""
    if split:                              # LFRS RNP 03 (SOG-0248) : la colonne « cap magnétique » imprime ses trois chiffres un à un (« TF DOGOV -1 1 7 117.2 5.0 ») : le tiret de la cellule vide du survol colle au premier chiffre (« -1 »), puis « 1 7 » : le cap devenait « 17 » ; le cap vrai qui suit (« 117.2 ») le confirme : « - 117 117.2 »
        row = re.sub(r'(?<!\S)-(\d) (\d) (\d) (?=\d{3}[.,]\d)', lambda m: '- ' + m.group(1) + m.group(2) + m.group(3) + ' ', row)
    t = row.split()
    glued = []
    for w in t:                                            # « RNAV 1-- » : la précision « 1 » de la spécification de navigation collée aux tirets des cellules vides qui la suivent (LFPG SID 08, MONOT 6L) : le chiffre reste au mot RNAV
        m = re.fullmatch(r'(\d)(-+)', w)
        glued += [m.group(1), m.group(2)] if m and glued and glued[-1] == 'RNAV' else [w]
    t = glued
    while t and re.fullmatch(r'[←→↑↓↗↘➔➜►▶]+', t[0]):    # flèche de renvoi en tête de ligne (« → TF DIBES », LFPO STAR RWY20 : AMB 9W) : pas une cellule
        t = t[1:]
    if 'RNAV' in t or any(re.fullmatch(r'\d?RNAV\d?\S*|RNAV\d\S*', w) for w in t):
        t = _navspec_last(t)
    out, i = [], 0
    while i < len(t):
        w = t[i]
        if re.fullmatch(r'-[A-Z]', w) and i + 1 < len(t) and len(t[i + 1]) == 1 and (w[1] + t[i + 1]) in PATH_TERMINATORS:       # « -T F » : la cellule vide de l'identifiant collée au terminateur
            out += ['-', w[1] + t[i + 1]]
            i += 2
            continue
        if len(w) == 1 and w.isalpha() and i + 1 < len(t) and re.fullmatch(r'[A-Z]-+', t[i + 1]) and (w + t[i + 1][0]) in PATH_TERMINATORS:       # « F M-- »
            out += [w + t[i + 1][0], t[i + 1][1:]]
            i += 2
            continue
        if w == 'F' and i + 1 < len(t) and re.fullmatch(r'L\d{3}', t[i + 1]):         # « F L260 » : niveau de vol coupé après le F
            out.append('F' + t[i + 1])
            i += 2
            continue
        if out and out[-1] in PATH_TERMINATORS and re.fullmatch(r'[A-Z]', w) and i + 2 < len(t) and re.fullmatch(r'[A-Z][A-Z0-9]{1,4}', t[i + 1]) and t[i + 2] in DASHES_ONLY:       # « IF G TQ - -- -- » : l'identifiant du point coupé après sa première lettre (LFST INA RNAV 23, GTQ) ; seulement juste après le terminateur, suivi des cellules vides
            out.append(w + t[i + 1])
            i += 2
            continue
        j = i
        while j < len(t) and re.fullmatch(r'[A-Za-z0-9.,]', t[j]):
            j += 1
        if j - i >= 2:
            out += _spelled(''.join(t[i:j]), bool(out) and out[-1] in PATH_TERMINATORS)
            i = j
            continue
        out.append(w)
        i += 1
    out = _rejoin_cells(out)
    res = []
    for n, w in enumerate(out):
        m = re.fullmatch(r'([A-Z]{2})(-+)', w)
        if res and res[-1] in PATH_TERMINATORS and re.fullmatch(r'[A-Z]{2}', w) and n + 1 < len(out) and re.fullmatch(r'\d{3}', out[n + 1]):
            res.append(w)                  # point dont le nom est coupé en deux par la page (« PB 096 », « FF 305 » → PB096, FF305) : rejoint ci-dessous
            continue
        m2 = re.fullmatch(r'(\d{1,2}(?:\.\d)?)-|-(\d{1,2}(?:\.\d)?)', w)
        if m2 and res and re.fullmatch(r'\d{3}\.\d', res[-1]):         # « 158.9 5- » ou « 158.9 -5 » : la distance et la cellule vide du virage collées dans un seul mot, dans un sens ou dans l'autre (LFST INA RNAV 23) ; après un cap vrai seulement
            res += [m2.group(1) or m2.group(2), '-']
            continue
        if res and re.fullmatch(r'[A-Z]{2}', res[-1]) and n > 1 and res[-2] in PATH_TERMINATORS and re.fullmatch(r'\d{3}', w):
            res[-1] += w
            continue
        if m and m.group(1) in PATH_TERMINATORS:
            res += [m.group(1), m.group(2)]
        elif re.fullmatch(r'[LR]-+', w):
            res += [w[0], w[1:]]
        elif re.fullmatch(r'-+[LR]', w):
            res += [w[:-1], w[-1]]
        elif res and res[-1] == 'FL' and re.fullmatch(r'\d{2,3}', w):
            res[-1] = 'FL' + w
        elif re.fullmatch(r'-?\d+,\d+°?', w):
            res.append(w.replace(',', '.'))
        else:
            res.append(w)
    if res and res[-1] == 'FL':
        res.pop()
    return _unsplit(res, split)


def _col_ok(i, v, rnp, leg, last):
    """La valeur `v` peut-elle tenir dans la colonne `i` de la table (0 point, 1 survol, 2 cap magnétique, 3 cap vrai, 4 distance, 5 virage, 6 mini, 7 maxi, 8 vitesse, [9 angle vertical], dernier :
    précision) ? Sert à rétablir une cellule vide perdue (voir _fit) : on ne place une cellule que là où son type l'admet."""
    if v is None:
        return i != 0 or leg in FIXLESS
    if i == 0:
        return bool(re.fullmatch(r'[A-Z0-9]{2,6}', v))
    if i == 1:
        return v == 'Yes'
    if i == 2:
        return bool(re.fullmatch(r'\d{1,3}', v))
    if i in (3, 4):
        return bool(re.fullmatch(r'\d{1,3}(?:\.\d+)?', v))
    if i == 5:
        return v in ('L', 'R')
    if i in (6, 7):
        return alt_ft(v) is not None
    if i == 8:
        return bool(re.fullmatch(r'\d{2,3}', v))
    if last:
        return bool(re.fullmatch(r'\d+(?:\.\d+)?|RN(?:AV|P).*', v))
    return bool(re.fullmatch(r'@-?[\d.]+/[\d.]+|-\d+(?:\.\d+)?', v))      # angle vertical (rnp) : « -3.0° / 54 », ou un angle seul, toujours NÉGATIF ; un nombre sans signe (« 1.0 ») est la précision, jamais l'angle
                                                                         # (sinon une cellule perdue laissait deux dispositions, « 1.0 » en précision ou en angle, et la ligne n'était pas lue : LFLL INA RNAV, 6 nov. 2026)


def _arrangements(c, want, rnp, leg):
    """Toutes les dispositions possibles d'une ligne qui a MOINS de cellules qu'il n'en faut (la page a perdu des tirets) : chacune ajoute des cellules vides de façon que chaque cellule tombe dans
    une colonne de son type (sans doublon). [] si k n'est pas entre 1 et 4 ou si aucune ne convient."""
    import itertools
    k = want - len(c)
    if not 0 < k <= 5:
        return []
    seen = []
    for pos in itertools.combinations_with_replacement(range(1, len(c) + 1), k):
        d = list(c)
        for p in reversed(pos):
            d.insert(p, None)
        if d not in seen and all(_col_ok(i, v, rnp, leg, i == want - 1) for i, v in enumerate(d)):
            seen.append(d)
    return seen


def _fit(c, want, rnp, leg):
    """Cellules d'une ligne qui en a de MOINS qu'il n'en faut (la page a perdu un tiret) : la disposition (_arrangements) si UNE SEULE convient, None sinon (aucune, ou plusieurs : la ligne n'est
    pas lue entière, jamais devinée)."""
    seen = _arrangements(c, want, rnp, leg)
    if len(seen) > 1:           # le cap magnétique et le cap vrai vont ensemble : tous deux imprimés ou tous deux « - » (LFST SID 23, « CF LUPEN - 212 214.0 - - - - 1.0 » : un tiret perdu, les caps ne peuvent pas être décalés d'une colonne)
        seen = [a for a in seen if (a[2] is None) == (a[3] is None)] or seen
    if rnp and len(seen) > 1:   # pages d'APPROCHE seulement (les départs de LFPG gardent leur garde-fou, K25) : une altitude imprimée en clair sous 500 ft n'existe pas dans ces tables (voir _fit_geometry) : « - - 185 » après la distance est le tiret de la précision perdu, 185 est la vitesse, jamais un maxi de 185 ft (LFBD RNP AR Y 05)
        seen = [a for a in seen if all(a[i] is None or (alt_ft(a[i]) or 0) >= 500 for i in (6, 7))]
    return seen[0] if len(seen) == 1 else None


def _fit_geometry(c, want, rnp, leg):
    """Lecture PARTIELLE d'une ligne dont plusieurs dispositions conviennent : si elles s'accordent toutes sur le point, le survol, les caps, la distance, le virage, la vitesse et la dernière colonne
    et ne diffèrent que par la colonne où tombe une altitude seule (mini ou maxi : la page imprime « 5000 » sans dire laquelle, la couche de texte du PDF ne garde pas les cellules vides), la ligne
    est lue SANS contrainte d'altitude (rien n'est deviné : ni « au moins », ni « au plus »). Rend (cellules, altitude lue) ou None."""
    # une altitude imprimée en clair (sans « FL ») sous 500 ft n'existe pas dans ces tables : c'est une vitesse (« 4000 220 » : 220 est la vitesse, pas un maxi de 220 ft)
    arr = [a for a in _arrangements(c, want, rnp, leg) if all(a[i] is None or (alt_ft(a[i]) or 0) >= 500 for i in (6, 7))]
    if len(arr) < 2:
        return None
    keep = [i for i in range(want) if i not in (6, 7)]
    if any([a[i] for i in keep] != [arr[0][i] for i in keep] for a in arr):
        return None
    alts = {a[i] for a in arr for i in (6, 7) if a[i] is not None}
    if len(alts) != 1:
        return None
    d = list(arr[0])
    d[6] = d[7] = None
    return d, next(iter(alts))


def _leg(tokens, rnp, warn, lane=None, fixed=None):
    """Tronçon d'une ligne (tokens à partir du type de tronçon) ou None. SID / STAR : 10 cellules après le type ; RNP : 10
    puis la spécification de navigation (texte). `lane` : (cap magnétique, cap vrai) de l'en-tête de piste quand la ligne (CA) ne les porte pas ;
    `fixed` : liste où l'on note une ligne dont une cellule vide perdue a été rétablie (_fit)."""
    text = ' '.join(tokens[1:])
    text = re.sub(r'(-\d+(?:\.\d+)?)\s*°?\s*/\s*(\d+(?:\.\d+)?)', r'@\1/\2', text)
    tok = text.split()
    if not rnp and tokens[0] not in FIXLESS and len(tok) > 1 and tok[0] == '-':      # premier tronçon d'une piste dont l'extracteur a déplacé des cellules (LFPG : « CF - PG091 - - - - », « CF - 1.0 PG270 - - - - ») :
        if re.fullmatch(r'[A-Z][A-Z0-9]{1,5}', tok[1]):                                 # le tiret de la colonne de l'identifiant de procédure précède le point, la précision déplacée est remise en fin de ligne
            tok = tok[1:]
        elif len(tok) > 2 and re.fullmatch(r'\d\.\d', tok[1]) and re.fullmatch(r'[A-Z][A-Z0-9]{1,5}', tok[2]):
            tok = [tok[2]] + tok[3:] + [tok[1]]
        text = ' '.join(tok)
    nav = None
    if rnp:
        m = re.search(r'(?:^|\s)(RN(?:AV|P)(?:\s+\d+(?:\.\d+)?)?(?:\s+(?:APCH|AR))?)$', text)        # « RNP APCH », « RNAV 1 » (colonne « NAV Spec »)
        if m:
            nav, tok = m.group(1), text[:m.start(1)].split()
        else:
            k = len(tok)
            while k > 0 and re.match(r'^[A-Za-z]', tok[k - 1]) and not re.fullmatch(r'Yes|[LR]', tok[k - 1]):
                k -= 1
            nav, tok = ' '.join(tok[k:]) or None, tok[:k]
    else:
        m = re.search(r'(?:^|\s)(RNAV\s+\d+)$', text)         # SID de LFPG : la dernière colonne est la spécification de navigation (« RNAV 1 »), pas une précision en NM
        if m:
            nav, tok = m.group(1), text[:m.start(1)].split()
    c = _cells(tok)
    if nav:
        c.append(nav)
    want = 11 if rnp else 10
    if lane and len(c) == want - 2:
        c[2:2] = list(lane)
    if len(c) == want - 1 and len(c) > 2 and c[2] and re.fullmatch(r'\d{3}\.\d', c[2]) and c[1] in (None, 'Yes'):   # le cap magnétique manque dans la page
        c.insert(2, None)
        warn(f'cap magnétique absent: {" ".join(tokens)}')
    if len(c) != want:
        if c and c[0] and all(x is None for x in c[1:]) and tokens[0] == 'IF':      # point initial sans autre donnée: gardé
            c += [None] * (want - len(c))
        else:
            d = _fit(c, want, rnp, tokens[0]) if len(c) < want else None
            if d is None and rnp and len(c) == want - 2 and c[0] and c[5] in (None, 'L', 'R') and c[6] and re.fullmatch(r'\d{2,3}', c[6]) and int(c[6]) < 500 and c[2] and c[3] and c[4]:
                d = c[:6] + [None, None] + c[6:]            # SOG-0232 (LFST) : les deux cellules d'altitude (mini, maxi) sont vides et perdues, la vitesse (sous 500) tombe dans leur place : « TF ST415 - 046 048.7 9.6 - 220 - 1.0 » (rien n'est deviné : aucune altitude)
            if d is None and rnp and len(c) < want:
                part = _fit_geometry(c, want, rnp, tokens[0])
                if part:
                    warn(f'contrainte d\'altitude non lue ({part[1]} : mini ou maxi ? la page ne le dit pas), point, caps et distance lus: {" ".join(tokens)}')
                    leg = _leg_of(tokens, part[0], rnp, warn)
                    if leg:
                        leg['altUnread'] = part[1]
                    return leg
            if d is None and rnp:
                leg = _dircam_leg(tokens)
                if leg:                                                    # SOG-0203 (LFOE) : la page DIRCAM n'imprime pas les cellules vides, la ligne est lue par ses motifs
                    if fixed is not None:
                        fixed.append(' '.join(tokens))
                    return leg
            if d is None:
                warn(f'ligne illisible ({len(c)} cellules au lieu de {want}): {" ".join(tokens)}')
                return None
            c = d
            if fixed is not None:
                fixed.append(' '.join(tokens))
    return _leg_of(tokens, c, rnp, warn)


def _dircam_leg(tokens):
    """Tronçon d'une page de précodage RNP de la DIRCAM (terrains militaires, LFOE : « PRECODING RNP RWY 04 ») ou None. Cette page n'imprime PAS les cellules vides (pas de tiret) : « IF OE401 2200 2200 220 / RNP APCH RNAV 1 »,
    « TF IOE04 329 329.9 5.0 2100 2100 », « TF RW04 Yes 039 039.8 5.0 -3.0 / 15 », « TF OE406 039 039.9 6.0 » : la position d'un nombre ne dit plus sa colonne, ses MOTIFS la disent. Le point, « Yes » (survol), L / R (virage), le cap magnétique suivi du
    cap vrai (trois chiffres puis trois chiffres, un décimal), la distance (un décimal, après le cap), l'angle vertical (« -3.0 / 15 »), puis les nombres entiers : ceux de 500 et plus sont les altitudes (mini, maxi), les autres la vitesse. La
    spécification de navigation (« / RNP APCH RNAV 1 ») est retirée. Un tronçon TF sans cap ou sans distance, un mot inconnu, deux vitesses : None (la ligne reste « illisible », dite)."""
    if len(tokens) < 3 or tokens[0] not in PATH_TERMINATORS or any(all(ch in DASHES for ch in w) for w in tokens[1:]):      # une page civile imprime un tiret par cellule vide : sa position dit la colonne, jamais lue par motifs
        return None
    text = re.sub(r'(-\d+(?:\.\d+)?)\s*°?\s*/\s*(\d+(?:\.\d+)?)', r'@\1/\2', ' '.join(tokens[1:]))
    text = re.split(r'\s*/?\s*\b(?:RNP|RNAV)\b', text)[0]
    tok = text.split()
    if len(tok) < 2 or not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}', tok[0]):
        return None
    over = turn = crs = nm = vpa = None
    nums = []
    i = 1
    while i < len(tok):
        w = tok[i]
        if w in ('Yes', 'YES'):
            over = True
        elif w in ('L', 'R') and turn is None:
            turn = w
        elif re.fullmatch(r'@-?\d{1,2}(?:\.\d{1,3})?/\d{1,3}(?:\.\d{1,3})?', w):
            vpa = float(w[1:].split('/')[0])
        elif re.fullmatch(r'\d{3}', w) and crs is None and i + 1 < len(tok) and re.fullmatch(r'\d{3}\.\d', tok[i + 1]):
            crs = int(w)
            i += 1
        elif re.fullmatch(r'\d{1,3}\.\d', w) and nm is None and crs is not None:
            nm = float(w)
        elif re.fullmatch(r'\d{2,5}', w):
            nums.append(int(w))
        else:
            return None
        i += 1
    alts = [n for n in nums if n >= 500]
    speeds = [n for n in nums if n < 500]
    if len(alts) > 2 or len(speeds) > 1 or (tokens[0] == 'TF' and (crs is None or nm is None)) or (tokens[0] == 'IF' and not nums):
        return None
    return {'id': tok[0], 'leg': tokens[0], 'over': over, 'crs': crs, 'nm': nm, 'turn': turn,
            'alt': alt_constraint(str(alts[0]) if alts else None, str(alts[1]) if len(alts) > 1 else None), 'kt': speeds[0] if speeds else None, 'vpa': vpa, 'rnp': None}


def _leg_of(tokens, c, rnp, warn):
    """Tronçon d'une liste de cellules complète (point, survol, cap magnétique, cap vrai, distance, virage, mini, maxi, vitesse, [angle vertical,] précision)."""
    wpt, over, mag, tru, nm, turn, lo, hi, ias, last, *extra = c
    if not wpt and tokens[0] not in FIXLESS:
        warn(f'point sans identifiant: {" ".join(tokens)}')
        return None
    leg = {'id': wpt, 'leg': tokens[0], 'over': True if over == 'Yes' else None,
           'crs': int(mag) if mag and mag.isdigit() else None,
           'nm': float(nm) if nm and re.fullmatch(r'\d{1,3}(?:\.\d{1,3})?', nm) else None,
           'turn': turn if turn in ('L', 'R') else None,
           'alt': alt_constraint(lo, hi),
           'kt': int(ias) if ias and ias.isdigit() else None}
    if rnp:
        m = last and re.fullmatch(r'@(-?\d{1,2}(?:\.\d{1,3})?)/(\d{1,3}(?:\.\d{1,3})?)', last)
        leg['vpa'] = float(m.group(1)) if m else None
        tail = extra[0] if extra else None
        leg['rnp'] = float(tail) if tail and re.fullmatch(r'\d{1,3}(?:\.\d{1,3})?', tail) else None
    else:
        nav = last and re.fullmatch(r'RNAV\s+(\d{1,2})', last)          # « RNAV 1 » : précision de 1 NM
        leg['rnp'] = float(last) if last and re.fullmatch(r'\d{1,3}(?:\.\d{1,3})?', last) else float(nav.group(1)) if nav else None
    return leg


def _lane_ca(raw, lane, warn):
    """Premier tronçon d'une piste, « CA » (cap jusqu'à une altitude) : la page imprime son cap dans l'en-tête de la piste et l'extracteur brouille parfois l'ordre des cellules de la
    ligne (« -- 1000 - -1 . 0CA - - »). Lue sans tenir compte de l'ordre : le mot CA, une altitude et la précision 1.0 sont les seules cellules non vides, les six tirets restants sont les
    cellules vides ; l'altitude va dans la colonne MNM, comme sur les lignes propres de la même page. Rend le tronçon ou None (la ligne n'est alors pas de cette forme)."""
    s = re.sub(r'\s+', '', raw)
    if s.count('CA') != 1:
        return None
    s = s.replace('CA', '', 1)
    body = s.replace('-', '')
    m = re.fullmatch(r'(\d{3,4}|FL\d{3})(\d\.\d)', body)
    if m:
        alt, acc = m.group(1), m.group(2)
    else:                                             # précision puis altitude : l'ordre peut être inversé
        m = re.fullmatch(r'(\d\.\d)(\d{3,4}|FL\d{3})', body)
        alt, acc = (m.group(2), m.group(1)) if m else (None, None)
    if not alt or s.count('-') != 6:
        return None
    return _leg_of(['CA'], [None, None, lane[0], lane[1], None, None, alt, None, None, acc], False, warn)


def _is_leg_tokens(t):
    """Index du type de tronçon d'une ligne (dans ses 6 premiers mots) si la ligne est une ligne de tronçon (au moins 6 cellules après le type), sinon None. Six, pas sept : une ligne d'approche
    qui a perdu presque tous ses tirets (« TF LL504 151 153.8 24.3 - 1.0 », LFLL INA RNAV 35L) n'en garde que six, et la compter pour « pas une ligne de tronçon » la faisait disparaître SANS un mot
    (ni lue, ni comptée) : le groupe paraissait complet et c'est la géométrie qui le démentait (6 nov. 2026, SOG-0044)."""
    k = next((i for i, w in enumerate(t[:6]) if w in PATH_TERMINATORS and i + 1 < len(t)), None)
    return k if k is not None and len(_cells(t[k + 1:])) >= 6 else None


def _bare_if(t):
    """Point initial (IF) d'une ligne dont l'extracteur a brouillé les cellules (« IF OKIPA - - 1,0- - - 300 - », « --LORNIIF -- - -300 1,0 », « 1,0IF LORNI - - ») : le type et le point sont certains
    (le mot IF et un identifiant), les contraintes (altitudes, vitesse) ne le sont pas et ne sont pas lues. Rend le tronçon, ou None. Une ligne perdue ferait coller le groupe suivant au précédent."""
    s = ' '.join(t)
    m = re.search(r'(?:^|[\s\d,.-])IF\s+([A-Z][A-Z0-9]{1,5})(?=\s|$)', s) or re.search(r'(?:^|[\s-])([A-Z][A-Z0-9]{2,5})IF(?=\s|$)', s)
    if not m:
        return None
    return {'id': m.group(1), 'leg': 'IF', 'over': None, 'crs': None, 'nm': None, 'turn': None, 'alt': None, 'kt': None, 'rnp': None, 'vpa': None, 'bare': True}


DESIGNATOR = re.compile(r'^[A-Z]{3,6} \d[A-Z]$')
# intitulé d'une STAR seul sur sa ligne : « ROYAN 6P », « ENORI 9W (UIR FIR) », « BIBAX 9V (Utilisable uniquement sur instruction du contrôle / Use on ATC instruction only ) » ; les parenthèses
# portent l'espace aérien du point d'entrée (« FIR », « UIR ») et les conditions d'emploi (réacteurs seulement, sur instruction) : elles ne font pas partie du nom
def _garbled_title(t):
    """Un intitulé de départ que la page imprime en police décalée (LFRS piste 21 : « AN AN G 4 4 S » pour « ANG 4S », « LU LU SON 4S 4S » pour « LUSON 4S ») : des jetons en MAJUSCULES, au moins trois, dont deux voisins identiques (le doublement du décalage) et un chiffre ; ce n'est jamais une ligne de tronçon.
    Rend (premier jeton, suffixe « 4S ») ou None ; le nom du départ se complète avec le DERNIER point de ses tronçons (« ANG » + « 4S ») quand celui-ci commence par le premier jeton."""
    if len(t) < 3 or not all(re.fullmatch(r'[A-Z0-9]{1,6}', w) for w in t) or not any(a == b for a, b in zip(t, t[1:])) or not any(re.search(r'\d', w) for w in t):
        return None
    m = re.search(r'(\d)([A-Z])$', ''.join(t))
    return (t[0], m.group(1) + m.group(2)) if m else None


STAR_TITLE = re.compile(r'[A-Z]{2,5} ?\d[A-Z](?: \(.*\))?')


RADIUS_MAX = 50.0        # NM : un rayon d'arc RF imprimé au-delà n'est pas lu (page piégée ou cellule déplacée) ; jamais inf ni nan dans le fichier


def _radius(w):
    """Rayon d'un arc RF (« 2.20 », « 2,20NM »), en NM, ou None s'il n'est pas dans ]0 ; RADIUS_MAX] : le tronçon reste sans rayon, la géométrie le dit (rf-arc)."""
    try:
        v = float(w.replace(',', '.').replace('NM', ''))
    except ValueError:
        return None
    return v if 0 < v <= RADIUS_MAX else None


def _arc_of(legs):
    """Tronçons de séquencement d'un « point merge » (LFPG : BIBAX → BIBA1 … BIBA5 → KOLIV) : indices dans `legs` de la suite d'au moins trois TF qui suivent le point initial et portent
    un identifiant « radical du point initial + chiffre » numérotés de 1 en 1 (BIBA1, BIBA2, … pour BIBAX ; LUKI1 … pour LUKIP), suivie d'un tronçon vers un point (le point de fusion, KOLIV) ;
    None sinon. Le nom des points est la seule trace de l'arc dans la table (aucune colonne, aucune remarque) : la règle est donc stricte et ne retient que cette forme."""
    if len(legs) < 5 or not legs[0]['id'] or legs[0]['leg'] != 'IF':
        return None
    entry, run = legs[0]['id'], []
    for n, l in enumerate(legs[1:], 1):
        m = re.fullmatch(r'([A-Z]{3,5})(\d)', l['id'] or '')
        if m and l['leg'] == 'TF' and m.group(1) != entry and entry.startswith(m.group(1)) and int(m.group(2)) == len(run) + 1:
            run.append(n)
        else:
            break
    return run if len(run) >= 3 and run[-1] + 1 < len(legs) and legs[run[-1] + 1]['id'] else None


def split_point_merge(groups, warnings):
    """Retire des STAR d'une page les tronçons de séquencement d'un point merge (_arc_of) : ce ne sont pas des tronçons de route (l'arc est parcouru sur instruction du contrôle, les points
    BIBA1 … BIBA5 sont des positions de repère le long de l'arc), les garder dessinait un zigzag. Le tronçon vers le point de fusion, dont le cap et la distance imprimés partent du dernier point
    de l'arc, devient un « DF » sans cap ni distance : la STAR va du point d'entrée au point de fusion. Rend [{ name (le point d'entrée), merge, arc: [identifiants dans l'ordre] }]."""
    out = []
    for g in groups:
        run = _arc_of(g['legs'])
        if not run:
            continue
        legs = g['legs']
        ids = [legs[n]['id'] for n in run]
        merge = legs[run[-1] + 1]
        out.append({'name': legs[0]['id'], 'merge': merge['id'], 'arc': ids})
        g['legs'] = legs[:run[0]] + [{**merge, 'leg': 'DF', 'crs': None, 'nm': None, 'turn': None}] + legs[run[-1] + 2:]
        warnings.append(f'{g["label"]}: tronçons de séquencement d\'un point merge ({", ".join(ids)}) retirés de la route, mémorisés à part ; le tronçon vers {merge["id"]} devient un DF '
                        '(le cap et la distance imprimés partent du dernier point de l\'arc)')
    return out


def parse_code_table(rows):
    """Page « CODE » → { kind, runways, title, groups: [{ label, runway?, legs }], warnings, amdt, rows, read }.
    SID / STAR : l'intitulé d'un groupe est la ligne seule qui précède ses tronçons (« ROYAN 6P »). Un départ à plusieurs pistes (« SID RNAV RWY 14L / 14R ») porte, sous son
    intitulé, un en-tête par piste (« RWY14R 141 142.9 », cap magnétique et vrai de la piste) : les tronçons listés sous l'en-tête d'une piste sont propres à cette piste, ceux qui
    suivent l'en-tête de la DERNIÈRE piste sont la route commune ; la page ne les sépare pas autrement. Un groupe est rendu par piste (`runway`), ses tronçons propres puis la route
    commune. Le départ POGO imprime la piste devant son premier tronçon (« RWY07 CF PO081 »).
    RNP et INA : un groupe commence à chaque point initial (IF) ; le dernier, qui porte le point de piste (RWnn) ou, pour une page ILS, le renvoi « See chart » (les tronçons entre
    le point initial et la piste ne sont pas codés : ce qui suit est l'approche interrompue, `phase: missed`, le premier tronçon `gap`), est l'approche finale (« APCH »), les autres
    sont les transitions d'approche initiale (« INA X »), nommées par leur désignateur de STAR (« VEBEK 1E ») quand la page les imprime dans l'ordre des groupes, sinon par leur point
    initial ; deux transitions de même point initial sans désignateur lisible ne sont pas retenues (`skip`).
    Les lignes d'attente (HLDG, sans type de tronçon) sont laissées de côté. `rows` / `read` : lignes de tronçon vues / lues, chacune une fois (contrôle des 85 %)."""
    warnings = []
    kind, runways, title = _title(rows)
    rnp = kind == 'APP'
    ina = title.startswith('INA')
    start = next((i for i, r in enumerate(rows) if re.search(r'Accuracy \(NM\)|NAV Spec|Navigation|Accuracy', r)), -1)
    if start == -1 and kind != 'SID':      # SOG-0667 : le repli (un tableau sans l'en-tête « Nav Spec » : une STAR, une approche ILS/LOC) ne vaut PAS pour une SID : le titre d'une SID imprimé en police décalée (« AN AN G 4 4 S », LFRS, K198) est AVANT le premier tronçon et serait perdu
        start = next((i - 1 for i, row in enumerate(rows)
                      if STAR_TITLE.fullmatch(' '.join(norm_tokens(row)))
                      or _is_leg_tokens(norm_tokens(row, split=rnp)) is not None), -1)
    groups, cur = [], None
    seen = read = lost = 0                # lost : lignes de tronçon non lues d'un groupe qui n'existe pas encore (reprises par le premier groupe)
    fixed, designators = [], []

    def place(leg, label, rw):
        """Range un tronçon lu dans le groupe courant, en ouvrant un groupe à chaque point initial (pages d'approche) ou à chaque intitulé (SID / STAR)."""
        nonlocal cur, lost
        if rnp:
            if leg['leg'] == 'IF' and cur and cur['legs']:
                cur = None
            if cur is None:
                cur = {'label': None, 'legs': [], 'lost': lost}
                groups.append(cur)
                lost = 0
            cur['gap_open'] = False
        elif cur is None or label:
            cur = {'label': re.sub(r'\s*\(\*\)$', '', label) or None, 'legs': [], 'lost': lost}
            groups.append(cur)
            lost = 0
        if rw and not rnp:
            cur['runway'] = rw
        (cur['lanes'][-1]['legs'] if cur.get('lanes') else cur['legs']).append(leg)

    def miss():
        """Une ligne de tronçon n'a pas pu être lue : le groupe (la procédure) est marqué, il ne sera pas présenté comme complet."""
        nonlocal lost
        if cur is not None:
            cur['lost'] = cur.get('lost', 0) + 1
        else:
            lost += 1
    last_rf = rf_center = None
    want_radius = False
    for r in rows[start + 1:]:
        t = norm_tokens(r, split=rnp)
        if not t:
            continue
        if rnp and t == ['RF']:                                         # SOG-0248 : la branche en arc (RF) s'imprime sur TROIS lignes : « RF », puis « Center ST400 ST425 … » (centre, point de fin, puis les cellules d'un tronçon), puis « Radius 2.76 NM »
            continue
        if rnp and t[0] == 'Center' and len(t) == 2 and re.fullmatch(r'[A-Z][A-Z0-9]{1,5}', t[1]):       # LFBD RNP A VPT : le centre SEUL sur sa ligne, le point de fin et les cellules sur la suivante (« BD05C - - - 5.7 L … »), le rayon sur deux lignes (« Radius » puis « 2,20NM »)
            rf_center = t[1]
            continue
        if rnp and rf_center is not None and re.fullmatch(r'[A-Z][A-Z0-9]{1,5}', t[0]):
            centre, rf_center = rf_center, None
            leg = _leg(['RF', t[0]] + t[1:], True, warnings.append)
            seen += 1
            if leg:
                leg['center'] = centre
                read += 1
                place(leg, '', None)
                last_rf = leg
            else:
                miss()
            continue
        if rnp and t[0] == 'Radius' and len(t) == 2 and last_rf is not None and re.fullmatch(r'\d{1,2}[.,]\d{1,3}(?:NM)?', t[1]):       # « Radius 2,20NM » : virgule décimale et NM collé
            last_rf['radius'] = _radius(t[1])
            last_rf = None
            continue
        if rnp and t == ['Radius'] and last_rf is not None:
            want_radius = True
            continue
        if rnp and want_radius and len(t) == 1 and re.fullmatch(r'\d{1,2}[.,]\d{1,3}(?:NM)?', t[0]):
            want_radius = False
            if last_rf is not None:
                last_rf['radius'] = _radius(t[0])
                last_rf = None
            continue
        if rnp and t[0] == 'Center' and len(t) >= 3:
            leg = _leg(['RF', t[2]] + t[3:], True, warnings.append)
            seen += 1
            if leg:
                leg['center'] = t[1]
                read += 1
                place(leg, '', None)
                last_rf = leg
            else:
                miss()
            continue
        if rnp and t[0] == 'Radius' and len(t) >= 2 and last_rf is not None and re.fullmatch(r'\d{1,2}(?:\.\d{1,3})?', t[1]):
            last_rf['radius'] = _radius(t[1])
            last_rf = None
            continue
        lane = LANE.match(' '.join(t)) if not rnp else None
        if lane:
            if cur is None:
                warnings.append(f'en-tête de piste sans procédure: {r}')
            else:
                cur.setdefault('lanes', []).append({'runway': lane.group(1), 'mm': (lane.group(2), lane.group(3)), 'legs': []})
            continue
        if rnp and re.search(r'(?i)\bsee chart\b', r):                 # page ILS : ce que la table ne code pas entre le point initial et la piste
            if cur is None:
                cur = {'label': None, 'legs': []}
                groups.append(cur)
            cur['gap'] = len(cur['legs'])
            cur['gap_open'] = True
            continue
        laned = cur['lanes'][-1] if not rnp and cur is not None and cur.get('lanes') else None
        if laned and not laned['legs']:                                 # premier tronçon de la piste : « CA », cellules parfois brouillées
            leg = _lane_ca(r, laned['mm'], warnings.append)
            if leg:
                seen += 1
                read += 1
                laned['legs'].append(leg)
                continue
        k = _is_leg_tokens(t)
        if k is None and rnp and t[0] != 'HLDG' and not (cur is not None and cur.get('gap_open')):
            leg = _bare_if(t)
            if leg:                                                     # point initial dont les cellules sont brouillées : le groupe qui suit ne doit pas coller au précédent
                seen += 1
                read += 1
                warnings.append(f'point initial {leg["id"]}: cellules brouillées par la page, contraintes (altitudes, vitesse) non lues: {r}')
                place(leg, '', None)
                continue
        if k is None and rnp and cur is not None and cur['legs'] and not cur.get('gap_open') and re.fullmatch(r'[A-Z][A-Z0-9]{1,5}', t[0]) and t[0] not in ('HLDG', 'APCH', 'INA', 'IF'):
            # ligne d'approche dont le type de tronçon manque (« LL703 - 315 317.9 4.0 - 5000 … » : la page l'a perdu) : TF si elle imprime un cap ET une distance, comme pour le renvoi « See chart » plus bas
            cand = _leg(['TF'] + t, True, lambda *_: None)
            if cand and cand['id'] == t[0] and cand['crs'] is not None and cand['nm'] is not None:
                seen += 1
                read += 1
                place(cand, '', None)
                warnings.append(f'type de tronçon absent, TF déduit du cap et de la distance imprimés: {r}')
                continue
        if k is None and rnp and cur is not None and cur.get('gap_open') and t[0] != 'HLDG':
            # page ILS : le renvoi « See chart » recouvre le type du premier tronçon d'après (« - BO512 - 143 144.6 5.7 … ») ; TF s'il imprime un cap ET une distance, sinon non lu
            i = 0
            while i < len(t) and t[i] in ('-', 'APCH', '(*)'):
                i += 1
            rest = t[i:]
            cand = _leg(['TF'] + rest, True, lambda *_: None) if rest else None
            if cand and cand['id'] and cand['crs'] is not None and cand['nm'] is not None:
                seen += 1
                read += 1
                cur['gap_open'] = False
                cur['legs'].append(cand)
                warnings.append(f'type de tronçon absent (recouvert par le renvoi « See chart »), TF déduit du cap et de la distance imprimés: {r}')
            elif rest and re.fullmatch(r'[A-Z0-9]{2,6}', rest[0]):
                warnings.append(f'ligne sans type de tronçon, non lue: {r}')
            continue
        if k is not None and k > 0 and not rnp:
            # disposition des départs de LFLL (SID piste 35 page 02) : le survol et le virage PRÉCÈDENT le type de tronçon (« - YES - CF LL592 353 355.1 - - - - 1.0 », « -- R DF LL597 … ») ; trois cellules
            # avant le type (identifiant de procédure vide, survol, virage), huit après (sept si la page a perdu un tiret en plus : _fit tranche) : remises dans l'ordre des colonnes (point, survol, caps, distance, virage, mini, maxi, vitesse, précision)
            pre, body = _cells(t[:k]), _cells(t[k + 1:])
            if len(pre) == 3 and pre[0] is None and pre[1] in (None, 'YES', 'Yes') and pre[2] in (None, 'L', 'R') and 7 <= len(body) <= 8:
                body[1:1] = ['Yes' if pre[1] else None]
                body[5:5] = [pre[2]]
                t, k = [t[k]] + ['-' if x is None else x for x in body], 0
        if k is not None:
            seen += 1
            prefix = [w for w in t[:k] if not all(c in DASHES for c in w)]
            rw = next((m.group(1) for m in (re.fullmatch(r'RWY(\d{2}[LRC]?)', w) for w in prefix) if m), None)
            prefix = [w for w in prefix if not re.fullmatch(r'RWY\d{2}[LRC]?', w)]
            label = ' '.join(prefix)
            if rnp:
                if len(prefix) >= 2 and DESIGNATOR.match(' '.join(prefix[-2:])):
                    designators.append(' '.join(prefix[-2:]))
                leg = _leg(t[k:], True, warnings.append, fixed=fixed)
            else:
                leg = _leg(t[k:], False, warnings.append, laned['mm'] if laned and t[k] == 'CA' else None, fixed)
            if not rnp and label and cur is not None and not cur['legs'] and not any(x['legs'] for x in cur.get('lanes', [])):
                label = ''
            if not leg and rnp and t[k] == 'IF':
                leg = _bare_if(t[k:])
                if leg:
                    warnings.append(f'point initial {leg["id"]}: cellules brouillées par la page, contraintes (altitudes, vitesse) non lues: {r}')
            if not leg:
                miss()
                continue
            if rnp and leg['leg'] == 'TF' and cur is not None and cur['legs'] and all(leg.get(x) is None for x in ('crs', 'nm', 'turn', 'over', 'vpa')):
                leg['leg'] = 'IF'            # LFBD RNP A VPT : le second point initial (ETPAR) est imprimé « TF » avec toutes ses cellules de route à « - » ; un TF sans cap ni distance ne dit aucune route, c'est un point initial (il ouvre un groupe, il ne prolonge pas le précédent)
                warnings.append(f'point initial {leg["id"]} imprimé « TF » (ni cap ni distance), lu comme IF: {r}')
            read += 1
            place(leg, label, rw)
        elif not rnp and STAR_TITLE.fullmatch(re.sub(r'^[←→↑↓↗↘➔➜►▶]+\s*', '', r)):         # intitulé d'une STAR : « ENORI 9W », suivi entre parenthèses de l'espace aérien du point d'entrée et des conditions d'emploi (LFPG)
            cur = {'label': re.match(r'[A-Z]{2,5} ?\d[A-Z]', ' '.join(t)).group(0), 'legs': [], 'lost': lost}
            groups.append(cur)
            lost = 0
        elif not rnp and (gt := _garbled_title(t)) and (cur is None or cur['legs']):
            cur = {'label': None, 'legs': [], 'lost': lost, 'garbled': gt}         # un départ de plus, au titre brouillé : un groupe à lui (il n'est plus fondu dans le précédent, SOG-0248)
            groups.append(cur)
            lost = 0
        elif rnp and DESIGNATOR.match(' '.join(t)):
            designators.append(' '.join(t))
    for g in groups:                       # le nom d'un départ au titre brouillé : son dernier point + le suffixe imprimé, si ce point commence par le début du titre ; sinon il reste sans nom (un groupe à part, À VÉRIFIER)
        if g.get('garbled') and g['legs'] and not g.get('label'):
            first, suffix = g['garbled']
            last = next((l['id'] for l in reversed(g['legs']) if l.get('id')), None)
            if last and last.startswith(first):
                g['label'] = f'{last} {suffix}'
            else:
                warnings.append(f'titre de départ brouillé ({first}… {suffix}) : nom non retrouvé, le départ reste sans nom')
    # départs à plusieurs pistes : un groupe par piste
    spread, notes = [], []
    for g in groups:
        if not g.get('lanes'):
            spread.append(g)
            continue
        common = g['lanes'][-1]['legs']
        if g['legs']:
            warnings.append(f'{g["label"]}: tronçons avant le premier en-tête de piste, non lus')
        for ln in g['lanes']:
            own = [] if ln is g['lanes'][-1] else ln['legs']
            spread.append({'label': g['label'], 'runway': ln['runway'], 'legs': own + [dict(x) for x in common], 'lost': g.get('lost', 0)})
        notes.append(', '.join(ln['runway'] for ln in g['lanes']))
    groups = [g for g in spread if g['legs']]
    if notes:
        warnings.append(f'départs à plusieurs pistes ({"; ".join(dict.fromkeys(notes))}): tronçons sous l\'en-tête d\'une piste lus comme propres à cette piste, ceux qui suivent '
                        'l\'en-tête de la dernière piste comme la route commune (la page ne les sépare pas autrement)')
    if fixed:
        warnings.append(f'{len(fixed)} ligne(s) dont une cellule vide manquait, rétablie parce qu\'une seule disposition des cellules convenait au type de chaque colonne')
    if rnp:
        final = next((g for g in reversed(groups) if any(re.fullmatch(r'RW\d{2}[LRC]?', l['id'] or '') for l in g['legs'])), None) \
            or next((g for g in groups if g.get('gap') is not None), None)
        if final is None:           # ni point de piste ni renvoi « See chart » : le groupe qui porte l'angle vertical (le seuil) est l'approche finale (records le dit)
            final = next((g for g in reversed(groups) if any(l.get('vpa') is not None for l in g['legs'])), None)
        others = [g for g in groups if g is not final]
        first_id = lambda g: next((l['id'] for l in g['legs'] if l['id']), '?')
        named = len(designators) == len(others) and all(d.split()[0] == first_id(g) for d, g in zip(designators, others))
        counts = {}
        for g in others:
            counts[first_id(g)] = counts.get(first_id(g), 0) + 1
        for g in groups:
            if g is final:
                g['label'] = 'APCH'
            elif named:
                g['label'] = f'INA {designators[others.index(g)]}'
            elif counts[first_id(g)] > 1:
                g['label'], g['skip'] = f'INA {first_id(g)}', True
            else:
                g['label'] = f'INA {first_id(g)}'
        for g in groups:
            if g.get('skip'):
                warnings.append(f'{g["label"]}: plusieurs transitions partent de ce point et la page ne dit pas laquelle est laquelle (désignateurs de STAR non lus dans l\'ordre): non retenue')
            if g is final and g.get('gap') is not None:
                for i, l in enumerate(g['legs']):
                    if i >= g['gap']:
                        l['phase'] = 'missed'
                if g['gap'] < len(g['legs']):
                    g['legs'][g['gap']]['gap'] = True
                warnings.append('tronçons entre le point initial et la piste non codés (renvoi « See chart »): les tronçons lus après sont l\'approche interrompue')
        if not final and not ina:
            warnings.append('point de piste (RWnn) introuvable: approche finale non reconnue')
    pm = split_point_merge(groups, warnings) if kind == 'STAR' else []
    return {'kind': kind, 'runways': runways, 'title': title, 'groups': groups, 'warnings': warnings,
            'amdt': page_date(rows), 'amdt_no': amdt_number(rows), 'rows': seen, 'read': read, 'point_merge': pm}      # amdt_no : « nn/aa » du pied de page (SOG-0434)


def verify_page(rows, table=None):
    """(ok, problèmes, empreinte, disposition) d'une page : disposition reconnue ; si la page a été lue (`table`), au moins 85 % de ses lignes de tronçon
    ont été lues, des groupes et un type (SID / STAR / APP) ont été trouvés."""
    layout = detect_layout(rows)
    fp = fingerprint(rows)
    problems = []
    if not layout:
        return False, ['disposition non reconnue (en-tête de la table absent ou reformulé)'], fp, None
    if fp not in KNOWN_FINGERPRINTS.get(layout, set()):
        problems.append(f'info: en-tête inconnu (empreinte {fp}): format changé depuis les pages vues ?')
    ok = True
    if table is not None:
        # lignes de tronçon vues / lues, chacune UNE fois (parse_code_table) : les tronçons d'un départ à plusieurs pistes sont rendus une fois par piste, ils ne comptent pas double
        want = table['rows'] if 'rows' in table else sum(1 for r in rows if _is_leg_row(r))
        got = table['read'] if 'read' in table else sum(len(g['legs']) for g in table['groups'])
        if not table['kind']:
            ok = False
            problems.append('titre de la page non reconnu (SID / STAR / RNP)')
        if not table['groups']:
            ok = False
            problems.append('aucun groupe de tronçons lu')
        if want and got < 0.85 * want:
            ok = False
            problems.append(f'{got} tronçon(s) lu(s) sur {want} lignes de tronçon: moins de 85 %')
    return ok, problems, fp, layout


def chart_kind(file):
    """Type d'une carte d'après son nom (AD_2_LFBD_SID_RWY23_RNAV.pdf → SID)."""
    parts = re.sub(r'^AD_2_[A-Z]{4}_', '', file).split('_')
    return next((k for p in parts for w, k in CHART_KINDS if p == w), 'OTHER')


def vac_url(base_url, icao):
    """Adresse de la carte VAC d'un terrain dans l'atlas VFR du même disque eAIP (…/eAIP_01_OCT_2026/Atlas-VAC/…), ou None."""
    m = re.match(r'^(.*?/eAIP_[^/]+)/', base_url.rstrip('/') + '/')
    return f'{m.group(1)}/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.{icao}.pdf' if m else None


def build_aerodrome(icao, files, rows_of, base_url, cycle, resolve=None, vac=None, ad2=None, pages_of=None, iac_pages_of=None):
    """Fichier d'un terrain : { procedures, charts, warnings, formats, families }. `files` : noms des PDF de Cartes/<OACI>/ ; `rows_of(nom)` : lignes
    de la première page d'un PDF ; `pages_of(nom)` (facultatif, celui de read_aerodrome) : les lignes de CHAQUE page d'un PDF, une liste par page : un PDF de plusieurs pages est lu en entier,
    chaque page comptée à part dans `formats` (clés `page` et `of`) ; sans lui, chaque PDF n'a que la page que donne `rows_of`. `families` : par famille de pages (une suite « …_01, …_02 »),
    combien de pages l'AIP cite, combien ont été lues (page_families, SOG-0049) ; `resolve(id)` : (lat, lon) d'un point en route, ou None."""
    pages_of = pages_of or (lambda n: [rows_of(n)])
    coords, warnings, procs, used, formats = {}, [], [], [], []
    data_conflicts = set()                # noms qu'une page DATA (ou deux) donne à deux positions : dits, jamais placés
    merges, dropped = {}, []             # points merge (clé : entrée, fusion, arc) ; procédures retirées (un bloc sans titre qui en répète une nommée)
    data_read = {}                        # page DATA → (pages du PDF, pages où l'on a lu du texte) : pour les familles
    faf, iff, faf_page, faf_details, matf = {}, {}, {}, {}, {}
    matf_conflicts = set()
    fallback_warnings = {}
    for f in sorted(files):
        if re.search(r'_DATA_0\d\.pdf$', f):
            data_pages = pages_of(f)
            data_rows = [_data_text(r) for pg in data_pages for r in pg]  # toutes les pages du PDF : les points et le FAF d'une page 2 comptent comme ceux de la première
            data_read[f] = (len(data_pages), sum(1 for pg in data_pages if pg))
            clash = set()
            found = parse_data01(data_rows, clash)
            clash |= {n for n, pos in found.items() if n in coords and coords[n] != pos}
            for n in sorted(clash - data_conflicts):
                data_conflicts.add(n)
                coords.pop(n, None)
                warnings.append(f'{f}: conflicting positions for {n}; not placed')
            coords.update({n: pos for n, pos in found.items() if n not in data_conflicts})
            for rw, fix in parse_matf(data_rows).items():
                if rw in matf_conflicts:
                    continue
                if rw in matf and (fix['lat'], fix['lon']) != (matf[rw]['lat'], matf[rw]['lon']):
                    matf.pop(rw)
                    matf_conflicts.add(rw)
                    warnings.append(f'{f}: conflicting MATF positions for RWY {rw}; no turning fix selected')
                    continue
                matf.setdefault(rw, {**fix, 'source_file': f, 'cycle': cycle})
            for rw, detail in parse_faf_details(data_rows).items():
                if rw not in faf:
                    faf[rw], faf_page[rw], faf_details[rw] = detail['pos'], f, detail
            for rw, pos in parse_if(data_rows).items():
                iff.setdefault(rw, pos)
    ad_runways = ad2 if isinstance(ad2, list) else (ad212_runways(ad2, icao, warnings) if ad2 else [])
    ils_ctx = {'faf': faf, 'if': iff, 'true': {r['id']: r.get('true') for r in ad_runways}, 'faf_details': faf_details}
    for r in ad_runways:                  # AVANT la lecture des pages : les points RWnn des tables RNP (« TF RW06 ») prennent le seuil d'atterrissage de la page AD 2.12
        coords.setdefault('RW' + r['id'], landing_position(r))
    for f in sorted(files):
        if not CODE_PAGE.match(f) or 'FASDB' in f:
            continue
        pages = pages_of(f) or [[]]                      # CHAQUE page du PDF (SOG-0049) : un PDF sans page lisible compte pour une page non lue
        for k, rows in enumerate(pages, 1):
            tag = f if len(pages) == 1 else f'{f} (p. {k}/{len(pages)})'
            table = parse_code_table(rows) if detect_layout(rows) else None
            ok, problems, fp, layout = verify_page(rows, table)
            formats.append({'file': f, 'layout': layout, 'fingerprint': fp, 'ok': ok, 'problems': problems, **({} if ok else {'reason': page_reason(problems)}), **({'page': k, 'of': len(pages)} if len(pages) > 1 else {})})
            if not ok:
                warnings.append(f'{tag}: page NON lue, format à vérifier: ' + '; '.join(p for p in problems if not p.startswith('info:')))
                continue
            if any(p.startswith('info:') for p in problems):
                warnings.append(f'{tag}: ' + next(p for p in problems if p.startswith('info:')))
            if not table['kind']:
                warnings.append(f'{tag}: titre non reconnu')
                continue
            for g in table['groups']:
                for leg in g['legs']:
                    if leg['id'] and leg['id'] not in coords and leg['id'] not in data_conflicts and resolve and resolve(leg['id']):
                        coords[leg['id']] = resolve(leg['id'])
            recs, w = records(icao, table, coords, f, cycle, ils_ctx)
            for m in table.get('point_merge', []):          # le système est le même sur toutes les pistes qui l'utilisent : une entrée, la liste des pistes
                e = merges.setdefault((m['name'], m['merge'], tuple(m['arc'])), {**m, 'runways': [], 'source': {'file': f}})
                e['runways'] = sorted(set(e['runways']) | set(table['runways']))
            have = {p['id'] for p in procs}
            for r in recs:
                if r['id'] in have:               # deux pages donnent le même identifiant (même nom, même piste) : la première est gardée
                    warnings.append(f'{tag}: {r["id"]} déjà lu à une page précédente, ignoré')
                else:
                    have.add(r['id'])
                    procs.append(r)
            warnings += [f'{tag}: {x}' for x in w]
            if f not in used:
                used.append(f)
    # une piste dont le SIA donne le FAF ILS/LOC (pages DATA) mais AUCUNE table de codage ILS (LFLL : ILS 17L, 35L, 35R) : la finale seule, FAF → seuil (SOG-0044)
    for rw in sorted(faf):
        if any(p['kind'] == 'APP' and p['runways'] == [rw] and not (p['name'] or '').upper().startswith('INA')
               and any(nav in (p['name'] or '').upper() for nav in ('ILS', 'LOC'))
               and any(q.get('id') == 'RW' + rw for q in p['points']) for p in procs):
            continue
        iac = [f for f in files if re.search(rf'_IAC_RWY{rw}(?:_|\.)', f) and any(nav in f for nav in ('ILS', 'LOC'))]
        nav = 'ILS' if any('ILS' in f for f in iac) else faf_details[rw].get('kind') or 'ILS'
        rec, w = final_only_record(icao, rw, ils_ctx, coords, faf_page[rw], cycle, nav=nav)
        if rec:
            rec['chart_data'] = {'scope': 'final-axis-only', 'reference_files': sorted(iac),
                                 'navigation_type_basis': 'IAC index' if iac else 'DATA label',
                                 'faf_altitude_ft': faf_details[rw]['alt']}
        if rec and iac_pages_of is not None:
            fallback_warnings[rec['id']] = [f'{faf_page[rw]}: {x}' for x in w]
        else:
            warnings += [f'{faf_page[rw]}: {x}' for x in w]
        if rec and rec['id'] not in {p['id'] for p in procs}:
            procs.append(rec)
    # un bloc sans titre (procédure commencée en bas de la page précédente et reprise en tête de la suivante, LFPO SID RWY07 _05) qui
    # répète, point pour point, une procédure nommée du même type et de la même piste : c'est elle, il est retiré ; sinon il reste « NONAME »
    named = {(p['kind'], tuple(p['runways']), tuple(q['id'] for q in p['points'])) for p in procs if '.NONAME.' not in p['id']}
    for p in [p for p in procs if '.NONAME.' in p['id']]:
        if (p['kind'], tuple(p['runways']), tuple(q['id'] for q in p['points'])) in named:
            procs.remove(p)
            dropped.append({'id': p['id'], 'reason': 'name', 'file': p['source'].get('ref')})
            warnings.append(f'{p["source"].get("ref")}: bloc sans titre identique à une procédure nommée de la même piste, retiré ({p["id"]})')
        else:
            warnings.append(f'{p["source"].get("ref")}: bloc sans titre gardé sous {p["id"]}, À VÉRIFIER (aucune procédure nommée ne lui ressemble)')
    # la politique (proc_geometry.review) : une procédure sans nom, qui repasse par un point hors attente, qui fait un zigzag ou dont la géométrie imprimée ne colle pas avec les positions
    # n'est JAMAIS donnée pour sûre ni purgée : elle reste dans le fichier, statut « doubt » et la raison en code dans `doubt` ; le lecteur ne la sert que sur demande (SPEC § 5 quinquies,
    # { doubt: true }). Les positions encore absentes (points en route) sont celles qu'aerodb résout à la lecture : le contrôle les saute.
    for p in procs:
        warnings += [f'{p["source"].get("ref")}: {x}' for x in G.review(p, basis=BY_NAME['sia-code'].tolerances)]
    charts = [{'path': f'Cartes/{icao}/{f}', 'kind': chart_kind(f)} for f in sorted(files)]
    families = page_families(icao, files, formats, data_read)
    for fam in families:
        if fam['missing']:
            warnings.append(f'{fam["family"]}: numérotation discontinue, page(s) {", ".join(fam["missing"])} absente(s) de la liste de l\'AIP ({fam["listed"]} page(s) citée(s) : {", ".join(fam["numbers"])}) : une procédure peut manquer')
    unplaced = sorted({q['id'] for p in procs for q in p['points'] if q.get('id') and q.get('lat') is None})
    reader = {**READER, 'base': {'cycle': getattr(resolve, 'cycle', None), 'points': getattr(resolve, 'points', 0), 'sig': getattr(resolve, 'sig', None)} if resolve else None, 'unplaced': len(unplaced)}
    if unplaced and not resolve:
        warnings.append(f'Base du cycle {cycle} absente : {len(unplaced)} point(s) en route non placé(s). Construisez la base, puis les procédures.')      # SOG-0864 : la même entrée absente donne une autre sortie, elle le DIT
    doc = {'schema': 1, 'icao': icao, 'cycle': cycle, 'updated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'reader': reader,
           'procedures': procs, 'charts': {'base': base_url.rstrip('/') + '/html/eAIP/', 'items': charts, 'vac': vac},
           'pages': used, 'formats': formats, 'families': families, 'warnings': warnings}
    if iac_pages_of is not None:
        import proc_fr_iac
        profiles = []
        for name in procedure_files(files):
            if not proc_fr_iac.is_final_chart(name):
                continue
            try:
                pages = iac_pages_of(name) or [[]]
            except (OSError, PdfTimeout) as error:
                warnings.append(f'{name}: IAC profile unread: {error}')
                pages = [[]]
            for number, rows in enumerate(pages, 1):
                profile = proc_fr_iac.read_profile(rows, icao, name, cycle)
                formats.append({'file': name, 'layout': 'fr-iac-profile', 'ok': profile is not None,
                                'scope': 'profile-metadata-only', 'page': number, 'of': len(pages),
                                **({} if profile else {'reason': 'layout', 'problems': ['IAC profile unread: unsupported text, inconsistent identity or chart newer than cycle']})})
                if profile is None:
                    warnings.append(f'{name} (p. {number}): IAC profile unread; keep the chart for review')
                    continue
                profile['source']['page'] = number
                if profile['runway'] in matf:
                    profile['chart_data']['missed_approach']['published_turn_fix'] = matf[profile['runway']]
                profiles.append(profile)
                proc_fr_iac.attach_profile(procs, profile, ad_runways)
                rw = profile['runway']
                data_context = {'cycle': cycle, 'faf': faf.get(rw), 'source_file': faf_page.get(rw),
                                'navigation_type': (faf_details.get(rw) or {}).get('kind'), 'matf': matf.get(rw),
                                'faf_altitude_ft': (faf_details.get(rw) or {}).get('alt'),
                                'sole_final_chart': sum(proc_fr_iac.is_final_chart(f) and bool(re.search(rf'_IAC_RWY{rw}(?:_|\.)', f)) for f in set(files)) == 1}
                final, published_reason = proc_fr_iac.published_final_record(profile, ad_runways, data_context)
                reason = published_reason
                if final is None:
                    final, derived_reason = proc_fr_iac.final_record(profile, ad_runways)
                    reason = published_reason if data_context['faf'] else derived_reason
                if final and final['id'] not in {p['id'] for p in procs}:
                    # Replace only our DATA-only generic axis after a verified, unambiguous
                    # chart association. Coded records and other sources retain their identities.
                    if final['chart_data']['scope'] == 'published-final-axis':
                        procs[:] = [p for p in procs if not (p.get('name') in (f'ILS RWY {rw}', f'LOC RWY {rw}') and p['runways'] == [rw]
                                    and (p.get('chart_data') or {}).get('scope') == 'final-axis-only'
                                    and p['source'].get('file') == data_context['source_file'])]
                    profile['geometry_record'] = final['id']
                    final['chart_data']['iac_profiles'] = [profile]
                    formats[-1]['scope'] = final['chart_data']['scope']
                    if final['chart_data']['scope'] == 'published-final-axis':
                        mark_track(final, 'fr-published-axis')      # the derived axis is computed from rounded distances: its form is not in the list
                    procs.append(final)
                    warnings += [f'{name}: {message}' for message in G.review(final, basis=BY_NAME['sia-code'].tolerances)]
                    if final['chart_data']['scope'] == 'derived-final-axis':
                        warnings.append(f'{name}: IF/FAF derived from rounded IAC threshold distances and AD 2.12; initial and missed geometry unread')
                    else:
                        warnings.append(f'{name}: published DATA final linked to the IAC; remaining initial/missed manoeuvres unread')
                elif reason:
                    profile['geometry_unread_reason'] = reason
        if profiles:
            doc['approach_profiles'] = profiles
    for proc in procs:
        warnings += fallback_warnings.get(proc['id'], [])
    if merges:
        doc['point_merge'] = list(merges.values())
    if dropped:
        doc['dropped'] = dropped
    runways = ad_runways or runways_of(coords)       # la page AD 2.12 d'abord (complète) ; sinon les points RWnn positionnés par les pages DATA ou la base
    if runways:
        doc['runways'] = runways
    return doc


FAMILY_PAGE = re.compile(r'^(?P<family>.+?)_(?P<n>\d{2})\.pdf$')


def page_families(icao, files, formats=(), data_read=None):
    """Les FAMILLES de pages du terrain, d'après les noms de fichier que l'AIP cite : une suite « <famille>_01.pdf, <famille>_02.pdf … » (SID RNAV RWY 20 : …_CODE_01 à …_CODE_05). Pour chaque famille :
    { family (sans le préfixe AD_2_<OACI>_), kind ('code' : table de codage, lue ; 'data' : page DATA, lue ; 'chart' : carte, citée mais jamais lue ici), listed (fichiers cités), numbers (leurs
    numéros), missing (numéros absents entre « 01 » et le plus grand : une page que l'AIP ne cite pas, donc non lue), pdf_pages (pages des PDF cités, d'après la lecture ; None pour une carte),
    read / unread (pages lues et non lues ; None pour une carte) }. `formats` : la liste `formats` du terrain (une entrée par page lue) ; `data_read` : page DATA → (pages du PDF, pages avec du texte).
    Un PDF cité qui n'a jamais été lu (hors lecture) n'est ni lu ni non lu : `read` + `unread` peut être inférieur à `listed`."""
    by_file = {}
    for fm in formats:
        by_file.setdefault(fm['file'], []).append(fm)
    out = {}
    for f in sorted(files):
        m = FAMILY_PAGE.match(f)
        kind = 'code' if CODE_PAGE.match(f) and 'FASDB' not in f else 'data' if re.search(r'_DATA_0\d\.pdf$', f) else 'chart' if re.search(r'_INSTR_\d\d\.pdf$', f) else None
        if kind is None:
            continue
        fam = re.sub(rf'^AD_2_{icao}_', '', m.group('family') if m else f[:-4])      # une page sans numéro (« …_ILS_Z_LOC_Z_CODE.pdf ») est une famille d'une page
        e = out.setdefault((kind, fam), {'family': fam, 'kind': kind, 'listed': 0, 'numbers': [], 'pdf_pages': 0 if kind != 'chart' else None, 'read': 0 if kind != 'chart' else None, 'unread': 0 if kind != 'chart' else None})
        e['listed'] += 1
        if m:
            e['numbers'].append(m.group('n'))
        if kind == 'code':
            pg = by_file.get(f, [])
            e['pdf_pages'] += len(pg)
            e['read'] += sum(1 for x in pg if x['ok'])
            e['unread'] += sum(1 for x in pg if not x['ok'])
        elif kind == 'data' and data_read and f in data_read:
            n, text = data_read[f]
            e['pdf_pages'] += n
            e['read'] += text
            e['unread'] += n - text
    res = []
    for e in out.values():
        nums = sorted(int(n) for n in e['numbers'])
        e['missing'] = [f'{n:02d}' for n in range(1, nums[-1] + 1) if n not in nums] if nums and (len(nums) > 1 or nums[0] > 1) else []
        res.append(e)
    return sorted(res, key=lambda e: (e['kind'], e['family']))


def runways_of(coords):
    """Pistes de l'aérodrome d'après les points RWnn dont la position est connue (page DATA ou base) : { id, lat, lon (seuil), elev null, qfu (numéro × 10, pas le relèvement mesuré), displaced /
    length / width null, source 'eaip' }, au format des fichiers du FAA CIFP (proc_cifp). Une piste dont le seuil n'est pas positionné n'y est pas : les pages DATA du SIA renvoient souvent
    les seuils à la page AD 2.12 (« REF AD 2 LFPO.12 + THR 02 »), qu'aucun constructeur ne lit ; aerodb déduit alors les pistes des listes `runways` des procédures."""
    out = []
    for k, v in sorted(coords.items()):
        m = re.fullmatch(r'RW(\d{2})([LRC]?)', k)
        if m and 1 <= int(m.group(1)) <= 36 and v and v[0] is not None:
            out.append({'id': m.group(1) + m.group(2), 'lat': v[0], 'lon': v[1], 'elev': None, 'qfu': int(m.group(1)) * 10, 'displaced': None, 'length': None, 'width': None,
                        'source': 'eaip'})
    return out


def landing_position(r):
    """(lat, lon) du point d'atterrissage d'une piste de ad212_runways, celui que les tables de codage appellent RWnn : le seuil décalé (DTHR) quand la piste en a un, sinon le seuil (THR).
    Mesure (29 octobre 2026, cycle 2026-10-01, tronçons « TF RWnn » des pages RNP, distance calculée depuis le point précédent moins distance imprimée) : Orly 06, THR −0,20 NM contre DTHR −0,03 NM ;
    Orly 25, THR −0,31 NM contre DTHR −0,08 NM ; les huit autres pistes, sans seuil décalé, s'accordent à ±0,06 NM (la page imprime le dixième de NM) : le THR s'écarte de 3 à 4 fois cet
    arrondi, le DTHR s'y tient. Le point RWnn des tables est donc l'extrémité de la zone d'atterrissage, pas le début de la piste."""
    d = r.get('dthr')
    return (d['lat'], d['lon']) if d else (r['lat'], r['lon'])


class _SectionTables(HTMLParser):
    """Les tableaux d'UNE section de la page AD 2 (la `<div id="LFPO-AD-2.12">`), chacun une liste de lignes, chaque ligne une liste de cellules en texte : les `<br/>` y deviennent
    un retour à la ligne, les autres espacements une seule espace. La section est repérée par son identifiant et suivie par la profondeur des `<div>` : rien d'autre de la page n'est lu."""

    def __init__(self, section_id):
        super().__init__(convert_charrefs=True)
        self.section_id, self.depth, self.tables, self.row, self.cell = section_id, 0, [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == 'div':
            if self.depth:
                self.depth += 1
            elif dict(attrs).get('id') == self.section_id:
                self.depth = 1
            return
        if not self.depth:
            return
        if tag == 'table':
            self.tables.append([])
        elif tag == 'tr' and self.tables:
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = []
        elif tag == 'br' and self.cell is not None:
            self.cell.append('\n')

    def handle_endtag(self, tag):
        if tag == 'div' and self.depth:
            self.depth -= 1
        elif tag in ('td', 'th') and self.cell is not None and self.row is not None:
            text = ''.join(self.cell).replace('\xa0', ' ')
            self.row.append('\n'.join(' '.join(part.split()) for part in text.split('\n')).strip())
            self.cell = None
        elif tag == 'tr' and self.row is not None and self.tables:
            self.tables[-1].append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


_D = r'[°º˚]'
_SEC = r'''\s*(?:["″”]|'')?'''
_THR_LAT = re.compile(rf"(\d{{2}})\s*{_D}\s*(\d{{2}})\s*['′’]\s*(\d{{2}}(?:[.,]\d+)?){_SEC}\s*([NS])")
_THR_LON = re.compile(rf"(\d{{3}})\s*{_D}\s*(\d{{2}})\s*['′’]\s*(\d{{2}}(?:[.,]\d+)?){_SEC}\s*([EW])")
_THR_POS = re.compile(_THR_LAT.pattern + r'\s*[/,;]?\s*' + _THR_LON.pattern)


def _pos_of(m):
    """(lat, lon) en degrés décimaux d'une `_THR_POS` (latitude puis longitude), ou None si minutes ou secondes ≥ 60 ou degrés hors limites."""
    g = m.groups()
    out = []
    for k, (hemi_neg, top) in enumerate((('S', 90), ('W', 180))):
        d, mi, se, h = g[4 * k], g[4 * k + 1], g[4 * k + 2], g[4 * k + 3]
        d, mi, se = int(d), int(mi), float(se.replace(',', '.'))
        if mi >= 60 or se >= 60 or d > top:
            return None
        v = d + mi / 60 + se / 3600
        out.append(round(-v if h == hemi_neg else v, 6))
    return tuple(out)


def ad212_runways(html, icao=None, warnings=None):
    """Pistes de la section « AD 2.12 Caractéristiques physiques des pistes / Runway physical characteristics » de la page AD 2 du SIA (FR-AD-2.<OACI>-fr-FR.html), seule source qui
    positionne les seuils (les pages DATA y renvoient : « REF AD 2 LFPO.12 + THR 02 »). Rend [{ id, lat, lon (THR), elev (ft, THR), qfu (cap magnétique imprimé, °), true (cap vrai), length, width (m),
    displaced (ft, 0 sans seuil décalé : le même champ que le CIFP), dthr: None | { lat, lon, elev } (le seuil décalé, DTHR, imprimé entre parenthèses sous le THR), source: 'eaip' }]. La section est repérée par son identifiant (`<div id="LFPO-AD-2.12">`), le
    tableau par l'en-tête de ses colonnes (« Position GEO THR », « THR elevation »…), jamais par la place d'une cellule ; une valeur qui ne se lit pas reste None. Rien n'est deviné : une piste dont la
    position du THR ne se lit pas, ou dont le cap vrai s'écarte de plus de 30° du numéro, est écartée et signalée dans `warnings` (liste, facultative)."""
    warn = (warnings if warnings is not None else []).append
    if not icao:
        found = re.search(r'id="([A-Z0-9]{3,4})-AD-2\.12"', html or '')
        icao = found.group(1) if found else None
    if not icao:
        warn('AD 2.12: section introuvable (aucun identifiant « <OACI>-AD-2.12 » dans la page)')
        return []
    parser = _SectionTables(f'{icao}-AD-2.12')
    feed_bounded(parser, html)      # SOG-0831 : une balise restée inachevée après 4 096 signes est refusée (Refusal, une ValueError)
    out, seen_table = [], False
    for rows in parser.tables:
        head = next((r for r in rows if any(re.search(r'(?i)position', c) for c in r)), None)
        if head is None:
            continue
        seen_table = True
        col = {}
        for i, c in enumerate(head):
            if re.search(r'(?i)elevation|élévation|altitude', c):
                col.setdefault('elev', i)
            elif re.search(r'(?i)position', c):
                col.setdefault('pos', i)
            elif re.search(r'(?i)bearing|relèvement|gisement', c):
                col.setdefault('brg', i)
            elif re.search(r'(?i)dimensions', c) and not re.search(r'(?i)swy|cwy|strip', c):
                col.setdefault('dim', i)
        if 'pos' not in col or 'brg' not in col:
            warn('AD 2.12: en-têtes du tableau des pistes non reconnus (colonnes « position » et « bearing » introuvables): pistes NON lues')
            continue
        for r in rows[rows.index(head) + 1:]:
            if not r or not re.fullmatch(r'\d{2}[LRC]?', r[0] or ''):
                continue
            rid, cell = r[0], lambda k: r[col[k]] if k in col and col[k] < len(r) else ''
            pairs = list(_THR_POS.finditer(cell('pos')))
            pos = _pos_of(pairs[0]) if pairs else None
            if not pos:
                warn(f'AD 2.12: piste {rid}: position du seuil (THR) illisible, piste écartée')
                continue
            brg = re.match(r'\s*(\d{1,3}(?:[.,]\d+)?)', cell('brg'))
            mag = re.search(r'\(\s*(\d{1,3})\s*\)', cell('brg'))
            true = float(brg.group(1).replace(',', '.')) if brg else None
            if true is not None and abs((true - int(rid[:2]) * 10 + 180) % 360 - 180) > 30:
                warn(f'AD 2.12: piste {rid}: cap vrai {true}° incompatible avec le numéro, piste écartée')
                continue
            dim = re.search(r'(\d{3,5})\s*x\s*(\d{2,3})', cell('dim'))
            elev = re.search(r'(?<![A-Z])THR\s*:\s*(-?\d+)\s*ft', cell('elev'), re.I)
            displaced, dthr = 0, None
            if len(pairs) > 1 and '(' in cell('pos')[pairs[0].end():pairs[1].start()]:
                dpos = _pos_of(pairs[1])
                if dpos:
                    delev = re.search(r'DTHR\s*:\s*(-?\d+)\s*ft', cell('elev'), re.I)
                    dthr = {'lat': dpos[0], 'lon': dpos[1], 'elev': int(delev.group(1)) if delev else None}
                    # distance THR → DTHR en pieds, comme le champ `displaced` du CIFP (un seul type pour toutes les sources)
                    la1, la2, dl = math.radians(pos[0]), math.radians(dpos[0]), math.radians(dpos[1] - pos[1])
                    displaced = round(math.degrees(math.acos(min(1, math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(dl)))) * 60
                                      * 6076.12)
                else:
                    warn(f'AD 2.12: piste {rid}: position du seuil décalé (DTHR) illisible, seuil décalé ignoré')
            out.append({'id': rid, 'lat': pos[0], 'lon': pos[1], 'elev': int(elev.group(1)) if elev else None, 'qfu': int(mag.group(1)) if mag else None, 'true': true,
                        'length': int(dim.group(1)) if dim else None, 'width': int(dim.group(2)) if dim else None, 'displaced': displaced, 'dthr': dthr, 'source': 'eaip'})
    if not seen_table:
        warn('AD 2.12: tableau des pistes introuvable dans la section')
    return out


def index_of(files_by_icao, cycle):
    """index.json du cycle : { cycle, aerodromes: { OACI: { SID, STAR, APP } } }."""
    ad = {}
    for icao, doc in files_by_icao.items():
        n = {'SID': 0, 'STAR': 0, 'APP': 0}
        for p in doc['procedures']:
            n[p['kind']] += 1
        ad[icao] = {**n, 'status': 'check', 'reader': (doc.get('reader') or {}).get('version'), 'base': ((doc.get('reader') or {}).get('base') or {}).get('cycle'),
                  'baseSig': ((doc.get('reader') or {}).get('base') or {}).get('sig')}
    return {'schema': 1, 'cycle': cycle, 'aerodromes': ad}


MAX_INDEX_BYTES = 16 << 20


def merge_index(folder, cycle, entries):
    """index.json du cycle : les entrées données remplacent les leurs, celles des autres États restent (la SEULE fonction de fusion : le travail du lanceur `proc/build` et la ligne de commande
    de ce module). Un index qui existe et n'est PAS lisible (JSON invalide, trop gros, autre forme) n'est plus remis à zéro en silence (SOG-0866, A2) : il est gardé À PART (un seul par cycle,
    remplacé), l'index est refait avec ces entrées seulement, et le résultat le DIT. Rend { 'reset': True | False }. « À part » : pour un dossier `<data>/proc/<cycle>` (celui du lanceur), sous
    `<data>/local/proc-refused/<cycle>.index.json.refused` — JAMAIS dans le dossier versionné `proc/<cycle>/`, que `commit_outputs` pousserait dans le dépôt des données (un index corrompu publié) ;
    pour tout autre dossier (la ligne de commande), à côté de l'index."""
    path = os.path.join(folder, 'index.json')
    idx, why = safe_json.read(path, MAX_INDEX_BYTES)
    reset = why != 'missing' and (bool(why) or not isinstance(idx, dict) or not isinstance(idx.get('aerodromes'), dict))
    if reset:
        parent = os.path.dirname(os.path.abspath(folder))
        target = path + '.refused'
        if os.path.basename(parent) == 'proc':
            target = os.path.join(os.path.dirname(parent), 'local', 'proc-refused', os.path.basename(os.path.abspath(folder)) + '.index.json.refused')
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.replace(path, target)
        except OSError:
            pass
    if why == 'missing' or reset:
        idx = {'schema': 1, 'cycle': cycle, 'aerodromes': {}}
    idx['aerodromes'].update(entries)
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(json.dumps(idx, ensure_ascii=False, indent=1) + '\n')
    os.replace(path + '.tmp', path)
    return {'reset': reset}


# ---------------------------------------------------------------------------------------------------------- réseau et CLI
# La réception des fichiers du SIA a des bornes (l'ergonome, 20 déc. 2026 : « une réception sans borne de taille est un défaut du geste d'aujourd'hui ») : par fichier, par terrain, en durée totale. Un dépassement est un REFUS dit par sa cause,
# jamais un fichier tronqué en silence. Les nombres sont ceux que Sécurisation fixe, avec leur raison à côté (elle les relit).
RECEIVE_PAGE_MAX = 8 * 1024 * 1024        # une page de l'eAIP : la borne de eaip_fr_package.PAGE_MAX pour les mêmes fichiers reprises d'un paquet
RECEIVE_PDF_MAX = 64 * 1024 * 1024        # une table de codage, une page DATA, une carte IAC : eaip_fr_package.PDF_MAX
RECEIVE_TERRAIN_MAX = 256 * 1024 * 1024   # tout ce qu'UN terrain reçoit : quatre fois le plus gros fichier permis ; les tables d'un terrain se comptent en centaines de Ko, ce plafond n'est jamais touché par une lecture saine
RECEIVE_FILES_MAX = 300                   # fichiers demandés pour UN terrain : eaip_fr_package.MAX_DATA (200 tables ; le plus chargé d'un cycle en a 98) + 64 cartes finales (procedure_files) + les pages et la demande de la VAC
RECEIVE_FILE_SECONDS = 120                # durée d'UN fichier, de la demande au dernier octet (Sécurisation) : le délai de 60 s de urlopen est par opération de socket, pas pour le fichier — un serveur qui livre un octet toutes les 59 s tiendrait un fil des heures sous 64 Mio
SIA_HOSTS = ('www.sia.aviation-civile.gouv.fr',)  # la liste FERMÉE des hôtes que la lecture des procédures contacte (Sécurisation, 20 déc. 2026) : écrite ici, jamais lue d'un fichier, d'une réponse ni d'un champ de page ; l'écran « Sources » (frame/aerodb/sources.js AUTO_HOSTS) dit la même au pilote (cas K2165)
RECEIVE_SECONDS_MAX = 30 * 60             # durée totale d'UN terrain : le geste dure « quelques minutes » (INTEGRATION), 60 s au plus par demande ; une demi-heure est le signe d'un serveur qui s'éternise, pas d'une lecture


class ReceiveRefused(OSError):
    """Une réception refusée : `cause` est un mot d'une liste fermée (`file-too-big`, `terrain-too-big`, `too-many-files`, `too-long`, `host-refused`) ; le texte ne porte ni adresse ni chemin."""

    def __init__(self, cause, text):
        super().__init__(f'reception refused ({cause}): {text}')
        self.cause = cause


def time_now():
    return time.monotonic()


def fetch(url, timeout=60, limit=None):
    """Les octets d'une adresse du SIA, lus par morceaux et arrêtés à la borne du fichier (RECEIVE_PAGE_MAX, RECEIVE_PDF_MAX pour un .pdf) : une longueur annoncée au-delà la refuse avant toute lecture ;
    au-delà de la borne, `ReceiveRefused('file-too-big')`, jamais un fichier tronqué. Une échéance (RECEIVE_FILE_SECONDS) est regardée à chaque morceau : un serveur qui livre trop lentement → `ReceiveRefused('too-long')`."""
    t0 = time_now()
    cap = limit or (RECEIVE_PDF_MAX if url.split('?')[0].lower().endswith('.pdf') else RECEIVE_PAGE_MAX)
    with outbound.urlopen(urllib.request.Request(url), timeout=timeout) as r:
        size = r.headers.get('Content-Length')
        if size and size.isdigit() and int(size) > cap:
            raise ReceiveRefused('file-too-big', f'a file of {int(size) // 1048576} MB, over {cap // 1048576} MB')
        parts, n = [], 0
        while True:
            part = r.read(1 << 16)
            if time_now() - t0 > RECEIVE_FILE_SECONDS:
                raise ReceiveRefused('too-long', f'a file that takes more than {RECEIVE_FILE_SECONDS} seconds')
            if not part:
                return b''.join(parts)
            n += len(part)
            if n > cap:
                raise ReceiveRefused('file-too-big', f'a file over {cap // 1048576} MB')
            parts.append(part)


# La mémoire des RÉPONSES, PAR ADRESSE (LFPO, 23 déc. 2026 ; l'ergonome : « une adresse qui a répondu — 200, 403, 404, n'importe quel statut du site — n'est plus jamais demandée pendant le cycle ; seule une adresse qui n'a PAS répondu (panne de
# réseau, 429, 5xx) peut l'être de nouveau, à un geste, pas avant 10 minutes ; une adresse corrigée est une demande neuve »). Un 200 est le fichier gardé sur le disque (cache_page, pages_of). L'adresse porte le dossier du cycle : un nouveau
# cycle a d'autres adresses. En mémoire du lanceur seulement ; le code HTTP (un entier) est la seule chose gardée du site, jamais son texte.
NO_ANSWER_FLOOR = 600      # secondes entre deux demandes d'une adresse qui n'a pas répondu
CONGESTION = (408, 425, 429)      # des réponses de CONGESTION, pas un refus (Sécurisation, 23 déc. 2026) : jamais tenues pour tout le cycle, comme une panne (plancher ci-dessus)
MEMORY_MAX = 2000      # adresses gardées (la plus ancienne s'en va)
_ANSWERED = {}      # adresse → code HTTP (4xx sauf 429) : le site a répondu
_NO_ANSWER = {}      # adresse → (horloge, code ou None) : 429, 5xx ou panne de réseau (None)
_MEMORY = threading.Lock()


def _held(url, code):
    e = urllib.error.HTTPError(url, code, 'held', {}, None) if code else urllib.error.URLError('held')
    e.held = True      # la réponse est celle de la mémoire : aucune demande n'est partie
    return e


def write_whole(p, body):
    """Écrit `body` en entier sous un nom provisoire, puis le remplace sous le nom de `p` : une coupure ne laisse jamais sous le nom final un fichier tronqué qu'une lecture suivante prendrait pour un fichier tenu ; le fichier provisoire d'une écriture ou d'un remplacement qui échoue est effacé (sans erreur)."""
    tmp = Path(p).with_suffix('.tmp')
    try:
        tmp.write_bytes(body)
        tmp.replace(p)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


def forget_answers():
    """Efface la mémoire des réponses (les essais : un serveur d'essai change de réponse d'un cas à l'autre ; le lanceur ne l'appelle jamais)."""
    with _MEMORY:
        _ANSWERED.clear()
        _NO_ANSWER.clear()


def held_answer(url):
    """Lève la réponse déjà reçue pour cette adresse, SANS aucune demande : le refus (4xx) d'une adresse qui a répondu ; l'échec (5xx, 429, panne) d'une adresse qui n'a pas répondu depuis moins de NO_ANSWER_FLOOR secondes. Sinon ne fait rien."""
    with _MEMORY:
        code = _ANSWERED.get(url)
        if code:
            raise _held(url, code)
        seen = _NO_ANSWER.get(url)
        if seen and time_now() - seen[0] < NO_ANSWER_FLOOR:
            raise _held(url, seen[1])
        _NO_ANSWER.pop(url, None)


def note_answer(url, exc=None):
    """Note ce que cette adresse a donné : `exc` None = elle a répondu (200 : rien à retenir) ; une HTTPError 4xx (sauf 429) = elle a répondu, tenue ; 429, 5xx, une panne de réseau = elle n'a pas répondu, tenue NO_ANSWER_FLOOR secondes ; toute autre exception
    (un fichier trop gros, un disque) n'est pas une réponse du site."""
    with _MEMORY:
        if exc is None:
            _ANSWERED.pop(url, None)
            _NO_ANSWER.pop(url, None)
            return
        if getattr(exc, 'held', False):
            return
        if isinstance(exc, urllib.error.HTTPError):
            code = exc.code
            if 400 <= code <= 499 and code not in CONGESTION:
                _ANSWERED[url] = code
            elif code in CONGESTION or code >= 500:
                _NO_ANSWER[url] = (time_now(), code)
        elif isinstance(exc, (urllib.error.URLError, TimeoutError, ConnectionError)):
            _NO_ANSWER[url] = (time_now(), None)
        for memory in (_ANSWERED, _NO_ANSWER):
            while len(memory) > MEMORY_MAX:
                memory.pop(next(iter(memory)))


class Reception:
    """Ce que le lanceur reçoit pour UN terrain : enveloppe de `get(url)` qui compte les fichiers demandés, les octets reçus et le temps, et refuse AVANT d'aller plus loin au-delà des bornes du terrain (RECEIVE_*, lues au départ du terrain). Un fichier pris
    du disque n'est pas une demande (`disk`). `line` : la ligne UNIQUE du journal, sans adresse, chemin ni nom de fichier."""

    def __init__(self, get, hosts=None):
        self.get, self.t0, self.hosts = get, time_now(), hosts
        self.files, self.terrain, self.seconds = RECEIVE_FILES_MAX, RECEIVE_TERRAIN_MAX, RECEIVE_SECONDS_MAX
        self.asked = self.disk = self.bytes = 0

    def ask(self, url=None):
        """Une demande va partir (un fichier, ou la demande de la VAC) : l'hôte de la liste fermée (https, l'hôte EXACT : un nom qui y ressemble n'y est pas), puis les bornes de nombre et de durée."""
        if self.hosts is not None:
            try:
                u = urlparse(str(url or ''))
                listed = u.scheme == 'https' and u.hostname in self.hosts and not (u.username or u.password) and u.port in (None, 443)
            except ValueError:                      # un port qui n'en est pas un
                listed = False
            if not listed:
                raise ReceiveRefused('host-refused', 'an address outside the closed list of the hosts of the SIA')
        if self.asked >= self.files:
            raise ReceiveRefused('too-many-files', f'more than {self.files} files for one aerodrome')
        if time_now() - self.t0 > self.seconds:
            raise ReceiveRefused('too-long', f'more than {self.seconds // 60} minutes for one aerodrome')
        self.asked += 1

    def __call__(self, url):
        held_answer(url)      # une adresse qui a déjà répondu (ou qui vient de ne pas répondre) ne part pas : ni demande, ni décompte
        self.ask(url)
        try:
            body = self.get(url)
        except BaseException as e:      # noqa: BLE001 — noté puis relevé tel quel
            note_answer(url, e)
            raise
        note_answer(url)
        self.bytes += len(body)
        if self.bytes > self.terrain:
            raise ReceiveRefused('terrain-too-big', f'more than {self.terrain // 1048576} MB for one aerodrome')
        return body

    def line(self, icao):
        return f'{icao} : réception : {self.asked} fichier(s) demandé(s), {self.disk} pris du disque, {self.bytes} octet(s) reçu(s), {int(time_now() - self.t0)} s'


def pdf_names(icao, page_html, skipped=None):
    """Noms des PDF de Cartes/<OACI>/ cités par la page de l'aérodrome. Un nom qui n'est pas un simple nom de fichier (une barre oblique ou inverse, `..`, tout ce qui sort de [A-Za-z0-9._-]) n'est pas gardé : la page
    est celle d'un serveur, ses noms ne deviennent jamais un chemin ; les noms refusés sont ajoutés à `skipped` (une liste) pour que le lecteur le dise."""
    names = sorted(set(re.findall(rf'Cartes/{icao}/([^"\'<>]+?\.pdf)', page_html)))
    if skipped is not None:
        skipped += [n for n in names if not PDF_NAME.fullmatch(n)]
    return [n for n in names if PDF_NAME.fullmatch(n)]


def icao_list(menu_html):
    """Codes OACI des terrains du menu de l'eAIP (liens FR-AD-2.<OACI>-fr-FR.html), dans l'ordre alphabétique."""
    return sorted(set(re.findall(r'FR-AD-2\.([A-Z]{4})-fr-FR\.html', menu_html)))


READER = {'name': 'proc_sia', 'version': 3}
"""SOG-0864 : la version du lecteur des procédures de l'eAIP, définie ICI et nulle part ailleurs ; elle monte à chaque changement de RÉSULTAT (une table lue autrement, un point placé autrement, un champ
de plus), jamais pour un changement de forme du code. Chaque fichier `proc/<cycle>/<OACI>.json` et chaque entrée de l'index la portent (`reader`) ; la garde « à jour » (regen/proc.py) la compare."""


class Resolver:
    """Les positions des points en route d'UN dossier de la base SIA (`sia/base/fr/<cycle>`) : `resolver(id)` rend (lat, lon) ou None ; `cycle` est le nom du dossier lu, `points` ce qu'il a donné.
    Le fichier de procédures dit ce qu'il a lu (SOG-0864) : sans résolveur il dit « sans base », il ne se tait pas."""

    def __init__(self, pos, cycle):
        self.pos, self.cycle, self.points = pos, cycle, len(pos)
        # SOG-0862 (fragility 7): the print of the CONTENT that the procedures read — the position of each point and navaid, nothing else (an airway, an airspace or a date changed in the
        # base moves nothing here; the same positions rebuilt give the same print). 16 hex signs of a SHA-256 over the sorted (identifier, latitude, longitude).
        h = hashlib.sha256()
        for k in sorted(pos):
            h.update(('%s|%r|%r;' % (k, pos[k][0], pos[k][1])).encode('utf-8', 'replace'))
        self.sig = h.hexdigest()[:16]

    def __call__(self, ident):
        return self.pos.get(ident)

    get = __call__


def base_resolver(base_dir):
    """Position d'un point en route (REF ENR 4.x) d'après les fichiers de la base SIA d'un dossier (navaids.json, points.json) : un `Resolver` ;
    None sans dossier, ou sans un seul point lisible."""
    if not base_dir:
        return None
    pos = {}
    for kind in ('navaids', 'points'):
        p = Path(base_dir) / f'{kind}.json'
        if p.exists():
            doc = json.loads(p.read_text(encoding='utf-8'))
            for x in doc.get('data', doc) if isinstance(doc, dict) else doc:
                if x.get('id') and x.get('lat') is not None:
                    pos.setdefault(x['id'], (x['lat'], x['lon']))
    if not pos:
        return None      # un dossier sans un seul point lisible n'est pas une base : « sans base » se dit, il ne se tait pas (SOG-0864)
    name = Path(base_dir).name
    return Resolver(pos, name if re.fullmatch(r'\d{4}-\d{2}-\d{2}', name) else None)


MONTHS_EN = tuple(MONTHS)    # JAN … DEC, dans l'ordre : le mois d'une adresse eAIP s'écrit en anglais, jamais dans la langue du poste


def eaip_url(cycle):
    """Dossier AIRAC de l'eAIP du SIA d'un cycle donné par sa date (« 2026-10-01 ») : …/media/dvd/eAIP_01_OCT_2026/FRANCE/AIRAC-2026-10-01.
    Même adresse que eaipBase() de frame/aerodb/catalogue.js."""
    m = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})', str(cycle))
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise ValueError(f'cycle AIRAC « AAAA-MM-JJ » attendu, reçu : {cycle!r}')
    y, mo, d = m.groups()
    return f'https://www.sia.aviation-civile.gouv.fr/media/dvd/eAIP_{d}_{MONTHS_EN[int(mo) - 1]}_{y}/FRANCE/AIRAC-{y}-{mo}-{d}'


# ---- l'outre-mer du SIA (SOG-0054, relevé de frame/aerodb/DECISIONS.md du 6 nov. 2026) : le SIA publie cinq eAIP sur le même disque (…/media/dvd/eAIP_29_OCT_2026/<RÉGION>/) ; même disposition, même format de tables
# de codage ; le dossier AIRAC de chaque région porte SA date (PAC-P et PAC-N : celle du disque ; RUN et CAR-SAM-NAM : un cycle plus tôt le 29 oct. 2026), écrite dans sa page d'accueil.
# Miroir de SIA_REGIONS de frame/aerodb/catalogue.js (vérifié par le cas K88). Les codes exacts passent avant les préfixes (LFVM et LFVP sont de CAR-SAM-NAM, non de FRANCE ; FM : Réunion et Mayotte seulement,
# les autres terrains FM sont de Madagascar et des Comores).
SIA_REGIONS = {
    'FRANCE': {'prefixes': ('LF',), 'codes': ()},
    'PAC-P': {'prefixes': ('NT',), 'codes': ()},               # Polynésie française
    'PAC-N': {'prefixes': ('NW', 'NL'), 'codes': ()},          # Nouvelle-Calédonie, Wallis-et-Futuna
    'RUN': {'prefixes': (), 'codes': ('FMCZ', 'FMEE', 'FMEP')},    # La Réunion, Mayotte
    'CAR-SAM-NAM': {'prefixes': ('TF', 'SO'), 'codes': ('LFVM', 'LFVP')},    # Antilles, Guyane, Saint-Pierre-et-Miquelon
}
REGION_HOME = re.compile(r"init\('([^']+)','(\d{4})','(\d{2})','(\d{2})'")      # onLoad de la page d'accueil d'une région : init('RUN','2026','10','01','10')


def region_of(icao):
    """Le dossier de région de l'eAIP du SIA qui publie ce terrain (« FRANCE », « PAC-P », « PAC-N », « RUN », « CAR-SAM-NAM »), ou None (un autre État). Les codes exacts d'abord, puis les préfixes."""
    k = str(icao or '').strip().upper()
    if not ICAO_RE.fullmatch(k):
        return None
    for region, r in SIA_REGIONS.items():
        if k in r['codes']:
            return region
    for region, r in SIA_REGIONS.items():
        if k.startswith(r['prefixes']) if r['prefixes'] else False:
            return region
    return None


def region_date(home_html):
    """La date AIRAC (AAAA-MM-JJ) que la page d'accueil d'une région (<disque>/<RÉGION>/home.html) donne à son dossier, ou None."""
    m = REGION_HOME.search(str(home_html))
    if not m:
        return None
    try:
        datetime(int(m.group(2)), int(m.group(3)), int(m.group(4)))
    except ValueError:
        return None
    return f'{m.group(2)}-{m.group(3)}-{m.group(4)}'


def region_eaip(cycle, region, get=None):
    """Dossier AIRAC de l'eAIP d'une région pour le disque d'un cycle : …/eAIP_29_OCT_2026/<RÉGION>/AIRAC-<date de la région>. FRANCE : eaip_url(cycle), sans appel. Une autre région : sa page d'accueil est lue
    (une demande) pour sa date ; None si elle ne se lit pas ou ne dit pas sa date. `get(url)` : les octets d'une adresse (fetch par défaut)."""
    if region == 'FRANCE':
        return eaip_url(cycle)
    if region not in SIA_REGIONS:
        return None
    disc = eaip_url(cycle).rsplit('/FRANCE/', 1)[0]
    try:
        home = (get or fetch)(f'{disc}/{region}/home.html').decode('utf-8', 'replace')
    except (OSError, ValueError):
        return None
    date = region_date(home)
    return f'{disc}/{region}/AIRAC-{date}' if date else None


def url_exists(url, timeout=30):
    """L'adresse répond-elle à une requête HEAD ? (faux au moindre échec : sert à savoir si une carte est publiée)."""
    try:
        outbound.urlopen(urllib.request.Request(url, method='HEAD'), timeout=timeout, absent_ok=True)  # une carte absente n'est pas un échec
        return True
    except Exception:
        return False


def page_name(icao):
    """Nom de la page AD 2 d'un terrain dans l'eAIP, et dans le cache du poste (download_aerodrome)."""
    return f'FR-AD-2.{icao}-fr-FR.html'


# ---- une source locale passe avant le réseau (frame/aerodb/DECISIONS.md, 9 Dec 2026) : la page AD 2, le menu et les PDF sont pris dans le cache du cycle s'ils y sont, demandés sinon puis gardés ;
# le cycle lu est le plus récent du disque qui ne dépasse pas celui du calendrier ; la carte VAC est dite d'après le disque quand la page vient du disque.
MENU_NAME = 'FR-menu-fr-FR.html'          # le menu de l'eAIP de la France (la liste des terrains, icao_list), gardé dans le cache du cycle comme les pages
PAGE_RE = re.compile(r'FR-AD-2\.[A-Z0-9]{4}-fr-FR\.html', re.A)
CYCLE_DIR = re.compile(r'(\d{4})-(\d{2})-(\d{2})', re.A)
VAC_INDEX = 'vac-index.json'              # les terrains dont le paquet eAIP repris porte la carte VAC (eaip_fr_package), écrit par le lanceur dans le cache du cycle
VAC_INDEX_MAX = 64 * 1024


def cache_page(cache, name, url, get):
    """Les octets d'une page de l'eAIP (`name` : un nom fixe ou contrôlé par l'appelant) : le cache du cycle d'abord, sans aucune demande ; sinon `get(url)`, gardée dans le cache (un .tmp remplacé).
    Rend (octets, True si la page vient du disque)."""
    p = Path(cache) / name
    if p.is_file():
        return p.read_bytes(), True
    body = get(url)
    write_whole(p, body)
    return body, False


def cycles_on_disk(root):
    """Les cycles du cache du poste (<root>/<AAAA-MM-JJ>/, root = data/local/eaip), du plus récent au plus ancien ; un nom qui n'est pas une date, un lien ou un fichier est ignoré."""
    out = []
    try:
        entries = list(Path(root).iterdir())
    except OSError:
        return []
    for p in entries:
        m = CYCLE_DIR.fullmatch(p.name)
        if not m or p.is_symlink() or not p.is_dir():
            continue
        try:
            datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        out.append(p.name)
    return sorted(out, reverse=True)


def local_cycle(root, calendar, icao=None):
    """Le cycle le plus récent présent sur le disque qui ne dépasse pas `calendar` (le cycle en vigueur du calendrier ; jamais un cycle à venir) et qui porte la page AD 2 de `icao` — sans `icao`, au moins
    une page AD 2. None s'il n'y en a pas (le réseau est alors la source)."""
    for c in cycles_on_disk(root):
        if c > calendar:
            continue
        folder = Path(root) / c
        if icao:
            if (folder / page_name(icao)).is_file():
                return c
        elif any(PAGE_RE.fullmatch(p.name) for p in folder.iterdir()):
            return c
    return None


def vac_local(cache, icao):
    """La carte VAC d'un terrain est-elle connue SANS le réseau ? Oui si elle est dans le cache des cartes VAC du même cycle (data/local/vac/<cycle>/AD-2.<OACI>.pdf, à côté de data/local/eaip/<cycle>/)
    ou si le paquet eAIP repris des Téléchargements la porte (vac-index.json du cycle) ; non sinon (jamais une demande)."""
    cache = Path(cache)
    if (cache.parent.parent / 'vac' / cache.name / f'AD-2.{icao}.pdf').is_file():
        return True
    p = cache / VAC_INDEX
    try:
        if p.stat().st_size > VAC_INDEX_MAX:
            return False
        doc = json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    return isinstance(doc, dict) and isinstance(doc.get('icaos'), list) and icao in doc['icaos']


def cache_complete(cache):
    """Le cache d'un cycle est-il COMPLET (aucune demande à faire) ? Le menu, la page AD 2 de chaque terrain du menu, et les PDF que chaque page demande (procedure_files). Lecture du disque seule."""
    cache = Path(cache)
    try:
        icaos = icao_list((cache / MENU_NAME).read_bytes().decode('utf-8', 'replace'))
        for icao in icaos:
            files = pdf_names(icao, (cache / page_name(icao)).read_bytes().decode('utf-8', 'replace'))
            if not all(safe_path(cache, n).is_file() for n in procedure_files(files)):
                return False
    except (OSError, ValueError):
        return False
    return bool(icaos)


def procedure_files(files):
    """DATA, coding tables and final ILS/LOC IACs of one aerodrome; never all charts."""
    from proc_fr_iac import is_final_chart
    finals = {name for name in files if is_final_chart(name)}
    if len(finals) > 64:
        raise ValueError('more than 64 ILS/LOC IACs for one aerodrome: source index requires review')
    if not finals and not any(CODE_PAGE.match(name) for name in files):
        return []
    return sorted({name for name in files if name in finals or re.search(r'_DATA_0\d\.pdf$', name)
                   or (CODE_PAGE.match(name) and 'FASDB' not in name)})


def download_aerodrome(eaip, icao, cache, get=None):
    """Acquire one aerodrome's AD 2 page, DATA/CODE and final ILS/LOC IACs into its cycle cache.

    Existing files are reused. INA, RNP and unrelated charts are not requested.
    The `tables` result reports coding-table presence, not IAC-profile availability.
    `get(url)` returns bytes (fetch by default); no PDF is interpreted here."""
    if not ICAO_RE.fullmatch(str(icao)):
        raise ValueError(f'code OACI refusé : {icao!r} (quatre lettres ou chiffres)')
    get, cache = Reception(get or fetch), Path(cache)
    page, local = cache_page(cache, page_name(icao), f'{eaip}/html/eAIP/{page_name(icao)}', get)
    fetched, unchanged = (0, 1) if local else (1, 0)
    files = pdf_names(icao, page.decode('utf-8', 'replace'))
    wanted = procedure_files(files)
    if not wanted:
        return {'fetched': fetched, 'unchanged': unchanged, 'tables': False}
    for name in wanted:
        p = safe_path(cache, name)  # le nom vient d'une page du serveur : un nom sûr, sous le dossier du cache
        if p.exists():
            unchanged += 1
            continue
        body = get(f'{eaip}/html/eAIP/Cartes/{icao}/{quote(name)}')
        write_whole(p, body)
        fetched += 1
    return {'fetched': fetched, 'unchanged': unchanged, 'tables': any(CODE_PAGE.match(f) for f in files)}


def read_aerodrome(eaip, icao, cache, resolve=None, say=print, rows_dir=None, step=None, get=None, vac_exists=None, cycle=None, hosts=None):
    """Read one aerodrome from SIA AD 2 (see `_read_aerodrome`) with the bounds of its reception (RECEIVE_*) and ONE line of the journal that says what was received — also when the reading is refused or fails."""
    rec = Reception(get or fetch, hosts)           # `hosts` : la liste fermée (SIA_HOSTS), donnée par le lanceur ; sans liste, comme avant
    try:
        return _read_aerodrome(eaip, icao, cache, resolve, say, rows_dir, step, rec, vac_exists, cycle)
    finally:
        if rec.asked or rec.disk:
            say(rec.line(icao))


def _read_aerodrome(eaip, icao, cache, resolve=None, say=print, rows_dir=None, step=None, get=None, vac_exists=None, cycle=None):
    """Read one aerodrome from SIA AD 2, DATA/CODE and final ILS/LOC IACs.

    Return None only when neither coding tables nor final ILS/LOC IACs are indexed.
    Profile metadata may be available without route geometry. PDF rows still come
    from all_pages_rows's bounded child. Optional rows_dir keeps native-text fixtures.
    get(url) reads bytes (fetch by default; proc/build supplies cache-only access);
    step reports progress, resolve supplies en-route positions, vac_exists checks VAC.
    cycle is the source disc cycle, including for overseas regional publication dates.
    A local source comes first (9 Dec 2026): the AD 2 page and the PDFs are read from the
    cycle cache when present, asked otherwise and kept there; without vac_exists, the VAC
    is said from the disk (vac_local), and asked by HEAD only when the page was asked too.
    Missing dependencies propagate; unread IACs remain in formats/warnings."""
    if not ICAO_RE.fullmatch(str(icao)):
        raise ValueError(f'code OACI refusé : {icao!r} (quatre lettres ou chiffres)')
    get = get or fetch
    cycle = AIRAC_IN_URL.search(eaip) if not cycle else re.fullmatch(r'(\d{4}-\d{2}-\d{2})', str(cycle))
    if not cycle:
        raise ValueError('adresse sans « AIRAC-AAAA-MM-JJ »: cycle inconnu')
    cache = Path(cache)
    if step:
        step(f'{icao}: page AD 2', 0, 0)
    page, local = cache_page(cache, page_name(icao), f'{eaip}/html/eAIP/{page_name(icao)}', get)
    get.disk += local
    page = page.decode('utf-8', 'replace')
    if vac_exists is None:                               # la page lue du disque : la VAC aussi, jamais une demande ; demandée (HEAD) seulement quand la page l'a été
        vac_exists = (lambda url: vac_local(cache, icao)) if local else (lambda url: vac_local(cache, icao) or (get.ask(url), url_exists(url))[1])
    skipped = []
    files = pdf_names(icao, page, skipped)
    for n in skipped:
        say(f'{icao}: nom de PDF refusé (pas un simple nom de fichier), ignoré : {n[:80]!r}')
    wanted = procedure_files(files)
    if not wanted:      # no coding table or final ILS/LOC IAC: nothing to interpret
        say(f'{icao}: aucune table de codage')
        return None
    seen = set()

    def pages_of(name):
        """Les lignes de CHAQUE page du PDF (SOG-0049 : la page 2 d'un même PDF n'est plus ignorée)."""
        p = safe_path(cache, name)                    # le nom vient d'une page du serveur : un nom sûr, sous le dossier du cache
        if step:
            step(f'{icao}: {name}', len(seen), len(wanted))
        seen.add(name)
        get.disk += p.exists()
        if not p.exists():
            body = get(f'{eaip}/html/eAIP/Cartes/{icao}/{quote(name)}')
            write_whole(p, body)      # en entier sous un nom provisoire, puis remplacé : jamais de PDF tronqué sous le nom final
        try:
            from proc_fr_iac import is_final_chart
            pages = iac_pages_rows(p) if is_final_chart(name) else all_pages_rows(p)
        except PdfTimeout as e:                       # document non lu : signalé, la page est vide pour le constructeur
            say(f'{icao}: {e}')
            pages = []
        if rows_dir:
            Path(rows_dir).mkdir(parents=True, exist_ok=True)
            for k, rows in enumerate(pages or [[]], 1):          # la première page : <nom>.rows.txt (comme les jeux de pages) ; les suivantes : <nom>.p2.rows.txt…
                (Path(rows_dir) / (p.stem + ('.rows.txt' if k == 1 else f'.p{k}.rows.txt'))).write_text('\n'.join(rows) + '\n', encoding='utf-8')
        return pages
    vac = vac_url(eaip, icao)
    if vac and not vac_exists(vac):                      # carte VAC : seulement si l'atlas VFR la publie
        vac = None
    doc = build_aerodrome(icao, files, lambda n: (pages_of(n) or [[]])[0], eaip, cycle.group(1), resolve, vac, page, pages_of, iac_pages_of=pages_of)
    say(families_line(icao, doc.get('families') or []))
    return doc


def families_line(icao, families):
    """UNE ligne qui dit combien de pages ont été lues, famille de pages par famille de pages (« LFPO : 31 familles, 118 page(s) de codage et de données lues sur 118 ; SID_RWY20_RNAV_CODE 5/5, … ») : toutes
    les familles ne sont pas listées quand tout va bien (la première ligne dit le total) ; une famille dont une page n'est pas lue, ou dont la numérotation a un trou, l'est toujours."""
    read_f = [f for f in families if f['kind'] != 'chart']
    pages, read = sum(f['pdf_pages'] for f in read_f), sum(f['read'] for f in read_f)
    odd = [f'{f["family"]} {f["read"]}/{f["pdf_pages"]}' + (f' (n° {", ".join(f["missing"])} absent(s))' if f['missing'] else '') for f in read_f if f['unread'] or f['missing']]
    charts = sum(f['listed'] for f in families if f['kind'] == 'chart')
    return (f'{icao}: {len(read_f)} famille(s) de pages de codage et de données, {read} page(s) lue(s) sur {pages}' + (f' ; {charts} carte(s) citée(s) (non lues ici)' if charts else '')
            + (' ; À VÉRIFIER : ' + ', '.join(odd) if odd else ''))


def default_cache():
    """Le dossier des PDF téléchargés quand --cache manque : le cache du travail du lanceur, <dépôt>/data/local/eaip (jamais publié), si le dossier des données existe ; sinon `.proc_cache` dans le
    dossier courant (ignoré par Git)."""
    data = Path(__file__).resolve().parent.parent / 'data'
    return str(data / 'local' / 'eaip') if data.is_dir() else '.proc_cache'


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):              # console cp1252 : un caractère exotique ne doit pas faire échouer l'affichage
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('icao', nargs='*', help='codes OACI ; vide avec --all')
    ap.add_argument('--all', action='store_true', help='tous les terrains du menu de l\'eAIP (une page de 0,7 Mo chacun)')
    ap.add_argument('--delay', type=float, default=0.0, help='pause entre deux terrains, en secondes')
    ap.add_argument('--scan-pdf', default=None, help='repère les pages à tableau de tronçons d\'un PDF AD 2 déjà téléchargé (titres et mots-clés seulement)')
    ap.add_argument('--pdf-dir', default=None, help='dossier de PDF d\'AIP déjà téléchargés (sonde EAD) : écrit proc/<cycle>/<OACI>.json (avec --cycle et un code OACI)')
    ap.add_argument('--cycle', default=None, help='cycle AIRAC AAAA-MM-JJ (avec --pdf-dir)')
    ap.add_argument('--check', action='store_true', help='vérifie seulement le format des pages (rien n\'est écrit) ; code de sortie 1 si une page n\'est pas lisible')
    ap.add_argument('--page', type=int, default=None, help='avec --scan-pdf : affiche les lignes de cette page (à partir de 1) au lieu du repérage')
    ap.add_argument('--eaip', default=None, help='adresse du dossier AIRAC de l\'eAIP (…/FRANCE/AIRAC-AAAA-MM-JJ)')
    ap.add_argument('--out', default='data/proc')
    ap.add_argument('--cache', default=None, help='dossier des PDF téléchargés (gardés, pour ne pas recharger)')
    ap.add_argument('--base-dir', default=None, help='dossier de la base SIA du cycle (navaids.json, points.json)')
    ap.add_argument('--rows-dir', default=None, help='écrit les lignes de chaque PDF lu (fixtures de test)')
    a = ap.parse_args(argv)
    if a.pdf_dir:
        if len(a.icao) != 1 or not a.cycle:
            raise SystemExit('--pdf-dir demande UN code OACI et --cycle AAAA-MM-JJ')
        if not ICAO_RE.fullmatch(a.icao[0].upper()):
            raise SystemExit(f'code OACI refusé : {a.icao[0]!r} (quatre lettres ou chiffres, comme EGLL)')
        names = sorted(f.name for f in Path(a.pdf_dir).glob('*.pdf'))
        doc = build_pdf_dir(a.icao[0].upper(), names, lambda n: pdf_pages(Path(a.pdf_dir) / n), a.cycle)
        for fm in doc['formats']:
            print(f'  {"OK " if fm["ok"] else "NON"} {fm["file"]} | {fm["layout"]} | {fm["fingerprint"]}' + ''.join(f' | {x}' for x in fm['problems']), file=sys.stderr)
        print(f'{len(doc["procedures"])} procédure(s) ; {len(doc["warnings"])} avertissement(s)', file=sys.stderr)
        if a.check:
            raise SystemExit(1 if any(not f['ok'] for f in doc['formats']) else 0)
        out = Path(a.out) / a.cycle
        out.mkdir(parents=True, exist_ok=True)
        (out / f'{a.icao[0].upper()}.json').write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
        return
    if a.scan_pdf:
        if a.page:
            show_page(a.scan_pdf, a.page)
        else:
            scan_pdf(a.scan_pdf)
        return
    if not a.eaip:
        raise SystemExit('--eaip est requis (adresse du dossier AIRAC de l\'eAIP), ou --scan-pdf FICHIER')
    m = AIRAC_IN_URL.search(a.eaip)
    if not m:
        raise SystemExit('adresse sans « AIRAC-AAAA-MM-JJ »: cycle inconnu')
    cycle = m.group(1)
    cache = Path(a.cache or default_cache()) / cycle
    cache.mkdir(parents=True, exist_ok=True)
    resolve, docs, bad_pages = base_resolver(a.base_dir), {}, []
    codes = [i.upper() for i in a.icao]
    wrong = [i for i in codes if not ICAO_RE.fullmatch(i)]
    if wrong:
        raise SystemExit(f'code OACI refusé : {wrong[0]!r} (quatre lettres ou chiffres, comme LFBD)')
    if a.all:
        codes = icao_list(cache_page(cache, MENU_NAME, f'{a.eaip}/html/eAIP/{MENU_NAME}', fetch)[0].decode('utf-8', 'replace'))
    if not codes:
        raise SystemExit('aucun terrain: donner des codes OACI ou --all')
    for n, icao in enumerate(codes):
        if n and a.delay:
            time.sleep(a.delay)
        d = read_aerodrome(a.eaip, icao, cache, resolve, lambda *t: print(*t, file=sys.stderr), a.rows_dir)   # le corps par terrain, partagé avec le travail du lanceur (regen_jobs._eaip_fetch)
        if d is None:
            continue
        docs[icao] = d
        print(f'{icao}: {len(d["procedures"])} procédure(s), {len(d["warnings"])} avertissement(s)', file=sys.stderr)
        for fm in d['formats']:
            print(f'  {"OK " if fm["ok"] else "NON"} {fm["file"]}{" p." + str(fm["page"]) + "/" + str(fm["of"]) if fm.get("of") else ""} | {fm["layout"]} | {fm["fingerprint"]}' + ''.join(f' | {x}' for x in fm['problems']), file=sys.stderr)
        for fam in d.get('families') or []:
            if fam['kind'] != 'chart':
                print(f'  famille {fam["family"]} : {fam["read"]} page(s) lue(s) sur {fam["pdf_pages"]} ({fam["listed"]} fichier(s))' + (f', n° {", ".join(fam["missing"])} absent(s)' if fam['missing'] else ''), file=sys.stderr)
        bad_pages += [f'{icao}/{fm["file"]}' for fm in d['formats'] if not fm['ok']]
    if a.check:                                           # vérification seulement : rien n'est écrit ; sortie 1 si une page n'est pas lisible
        print(f'{len(bad_pages)} page(s) à format non reconnu ou mal lu' + (': ' + ', '.join(bad_pages) if bad_pages else ''), file=sys.stderr)
        raise SystemExit(1 if bad_pages else 0)
    if bad_pages:
        print(f'ATTENTION: {len(bad_pages)} page(s) NON lues (format à vérifier): ' + ', '.join(bad_pages), file=sys.stderr)
    out = Path(a.out) / cycle
    out.mkdir(parents=True, exist_ok=True)
    for icao, d in docs.items():
        (out / f'{icao}.json').write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    if merge_index(str(out), cycle, index_of(docs, cycle)['aerodromes'])['reset']:      # SOG-0866 (A2): the same merge as the job of the launcher, and an unreadable index is said
        print(f"L'index des procédures du cycle {cycle} était illisible : il est refait avec les États de cette construction seulement. Reconstruisez les autres États.", file=sys.stderr)


if __name__ == '__main__':
    main()
