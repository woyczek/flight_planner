"""SOG-0749 (lot 2) : la LIMITE D'UN DIRECT dans un espace COMPOSÉ de la RAD (Annex 3B FRA LIM) : « LFFFACC except (LFFRAC, LFFRASW) », « LFRRACC EXC LFFRANW », ou simplement « LFBBACC » : la FIR de Paris SANS les cellules de route libre, au-dessus de FL65 : 0 NM (aucun direct).

`space_dct` ne lit que la limite de Londres (EGTTNFRA, dont les contours sont écrits dans le code). Ici : tout espace que la base NOMME. Le RAD désigne ses espaces par un indicatif (LFFFACC = la FIR LFFF, LFFRASW = une cellule de route libre) et le SIA donne cet indicatif (`code`, SOG-0749 lot 1) : l'espace X de la ligne est la FIR de code `XXXX` (ou l'espace de ce code) et chaque Y de l'exception un espace de ce code. Une ligne dont X ne se lie à aucun espace de la base n'est pas lue (la base n'a pas cette FIR : rien à dire) ; une ligne dont X se lie mais dont un Y ne se lie pas n'est pas DÉCIDÉE (on ne sait pas retirer l'exception) : dit, une seule fois.

Le test (lecture « une ligne par direct », à revoir au lot 3) : le direct est ÉCHANTILLONNÉ sur toute sa longueur (un point tous les ~2 NM, 120 au plus, sur le grand cercle), le niveau de chaque point est interpolé entre ceux des deux bouts ; la longueur DANS l'espace est la part des points dans X et hors des Y, dont le niveau est dans la tranche de la ligne, fois la longueur du direct. Un direct n'est dit trop long que si plus de INSIDE_NM (5 NM, en absolu) sont dans l'espace ET qu'il dépasse la limite : les contours des FIR sont simplifiés et les arcs des cellules ne sont pas développés, un direct qui ne fait que frôler un bord n'est pas jugé (le seuil baissera quand les contours seront exacts). Une seule ligne par direct (la règle la plus sévère). Niveau REVUE, jamais ERREUR : le calcul des routes ne s'en sert pas.
Les directs examinés : via DCT, ni procédure ni raccord, tronçons de route libre COMPRIS (hors de ses cellules, la route libre n'exempte pas), jamais un tronçon qui touche le départ ou l'arrivée (le raccord a sa propre limite, ROUTE134 / ROUTE135).
"""
import math
import re

from . import space_dct as D
from . import spaces as S

MAX_ROWS = 2000
MAX_LEGS = 400
MAX_SAMPLES = 120
STEP_NM = 2.0
INSIDE_NM = 5.0
WORK = 3000000      # sommets testés au plus pour toute la route (des contours lourds ne font pas tomber le calcul : le reste est dit « non décidé »)
MAX_EXCEPT = 6
TYPES = ('FIR', 'UIR', 'FRA')
PREFERRED = ('FIR', 'FRA', 'UIR')      # un même indicatif peut porter une FIR et une UIR (mêmes limites latérales) : la FIR d'abord
CODE = r'[A-Z0-9]{3,12}'
AREA = re.compile(rf'^\s*({CODE})\s*(?:(?:EXC|EXCEPT)\s*(?:\(\s*({CODE}(?:\s*[,/]\s*{CODE}){{0,{MAX_EXCEPT - 1}}})\s*\)|({CODE})))?\s*$', re.I)
LEVELS = re.compile(r'^\s*(?:(?:above|abv)\s+FL\s*(\d{2,3})|(?:below|blw)\s+FL\s*(\d{2,3})|(?:between|btn)\s+(?:FL\s*(\d{2,3})|SFC)\s*(?:\.\.|-)\s*FL\s*(\d{2,3}))\s*$', re.I)


def band(text):
    """(du pied, au pied) de « above / abv FL245 », « below / blw FL105 », « Between FL105..FL245 », « BTN FL195-FL305 », « Between SFC..FL065 » ; None sinon (aucune tranche : tous les niveaux, non lu ici)."""
    t = str(text)[:80]
    m = LEVELS.match(t)
    if not m:
        return None
    above, below, lo, hi = m.groups()
    if above:
        return int(above) * 100, D.TOP_FT
    if below:
        return 0, int(below) * 100
    lo_ft = int(lo) * 100 if lo else 0
    return (lo_ft, int(hi) * 100) if lo_ft < int(hi) * 100 else None


def rows(rad):
    """Les lignes COMPOSÉES (ou d'un espace autre que Londres) de l'annexe 3B FRA LIM en vigueur : [{ id, area, x, ys, lo_ft, hi_ft, nm }] ; H24, une limite en NM, une tranche lue ; au plus MAX_ROWS lignes lues."""
    book = getattr(rad, 'book', None)
    out = []
    sheet = (book.get('sheets') or {}).get(D.SHEET) if isinstance(book, dict) and isinstance(book.get('sheets'), dict) else None
    for r in (sheet if isinstance(sheet, list) else [])[:MAX_ROWS]:
        try:
            v = r.get('v') if isinstance(r, dict) else None
            if not isinstance(v, (list, tuple)) or len(v) < 8 or v[0] == 'DEL' or not rad.active(r):
                continue
            area, tranche, clock, limit = str(v[4])[:120].strip(), band(v[5]), str(v[6])[:40].strip(), D.LIMIT.match(str(v[7])[:40])
            m = AREA.match(area)
            if not (m and tranche and limit and clock == 'H24') or m.group(1).upper() in D.KNOWN:
                continue
            ys = [y.upper() for y in re.split(r'[,/]', m.group(2) or m.group(3) or '') if y.strip()]
            out.append(dict(id=str(v[3])[:40].strip(), area=area.replace('\n', ' ')[:80], x=m.group(1).upper(), ys=[y.strip() for y in ys], lo_ft=tranche[0], hi_ft=tranche[1], nm=int(limit.group(1))))
        except (TypeError, ValueError, AttributeError, KeyError, IndexError):
            continue
    return out


def codes_of(nav, wanted):
    """{ indicatif : [espaces] } des FIR, UIR et zones FRA de la base dont l'indicatif est dans `wanted` : les zones lues sont celles dont l'État principal (`nav.zone_prefix`) est celui de l'indicatif ; gardé sur le Nav (par ensemble d'États)."""
    prefixes = frozenset(w[:2] for w in wanted)
    cache = getattr(nav, '_compose_spaces', None)
    if cache is None:
        cache = nav._compose_spaces = {}
    if prefixes not in cache:
        found = {}
        zones = [z for z, p in (getattr(nav, 'zone_prefix', None) or {}).items() if p in prefixes]
        for zone in sorted(zones):
            cycle = (getattr(nav, 'cycles', None) or {}).get(zone)
            folder = f"{nav.data_dir}/sia/base/{zone}/{cycle}" if cycle else ''
            for sp in (S.read(folder, TYPES) if folder else []):
                if sp.get('code'):
                    found.setdefault(sp['code'], []).append(sp)
        cache[prefixes] = found
    return cache[prefixes]


def link(code, found):
    """Les espaces de l'indicatif du RAD : XXXXACC → les espaces de code XXXX (la FIR d'abord) ; sinon l'indicatif lui-même ; [] si la base n'en a pas."""
    for c in ([code[:-3]] if code.endswith('ACC') and len(code) > 3 else []) + [code]:
        spaces = found.get(c)
        if spaces:
            for kind in PREFERRED:
                same = [s for s in spaces if s['type'] == kind]
                if same:
                    return same
    return []


def sample(a, b, n):
    """n points (lat, lon) au milieu de n parts égales du grand cercle de a à b (degrés)."""
    la1, lo1, la2, lo2 = (math.radians(x) for x in (a[0], a[1], b[0], b[1]))
    d = 2 * math.asin(min(1.0, math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)))
    out = []
    for i in range(n):
        f = (i + 0.5) / n
        if d < 1e-9:
            out.append((a[0], a[1]))
            continue
        k1, k2 = math.sin((1 - f) * d) / math.sin(d), math.sin(f * d) / math.sin(d)
        x = k1 * math.cos(la1) * math.cos(lo1) + k2 * math.cos(la2) * math.cos(lo2)
        y = k1 * math.cos(la1) * math.sin(lo1) + k2 * math.cos(la2) * math.sin(lo2)
        z = k1 * math.sin(la1) + k2 * math.sin(la2)
        out.append((math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))))
    return out


def directs(legs, ends):
    """Les directs examinés : [{ a, b, pa, pb, nm, f0, f1 }] (f0, f1 : les niveaux des deux bouts, en pieds)."""
    out = []
    for leg in legs or []:
        if len(out) >= MAX_LEGS:
            break
        if not isinstance(leg, dict) or leg.get('via') != 'DCT' or leg.get('connector') or leg.get('kind') in ('SID', 'STAR', 'APPROACH_LINK', 'FRA_GATE') or leg.get('no_network'):
            continue
        a, b = leg.get('start') or {}, leg.get('end') or {}
        if str(a.get('id', '')).upper() in ends or str(b.get('id', '')).upper() in ends:
            continue
        if not isinstance(leg.get('nm'), (int, float)) or leg['nm'] <= 0 or not all(isinstance(x.get(k), (int, float)) and not isinstance(x.get(k), bool) for x in (a, b) for k in ('lat', 'lon')):
            continue
        f0 = next((leg.get(k) for k in ('altitude_start_ft', 'natural_start_ft') if isinstance(leg.get(k), (int, float))), None)
        f1 = next((leg.get(k) for k in ('altitude_end_ft', 'natural_end_ft') if isinstance(leg.get(k), (int, float))), None)
        if f0 is None and f1 is None:
            continue
        out.append(dict(a=str(a.get('id', '')), b=str(b.get('id', '')), pa=(a['lat'], a['lon']), pb=(b['lat'], b['lon']), nm=float(leg['nm']), f0=f0 if f0 is not None else f1, f1=f1 if f1 is not None else f0))
    return out


def words(rule):
    """La règle, dite : « LFFFACC hors LFFRAC, LFFRASW »."""
    return rule['x'] + (' hors ' + ', '.join(rule['ys']) if rule['ys'] else '')


def check(rad, legs, nav, dep=None, arr=None, coded=False):
    """[(niveau, texte[, { code, values }])] : les directs trop longs pour un espace composé (REVUE) et ce qui n'est pas décidé (REVUE) ; [] quand la base n'a aucun indicatif (une base d'avant le lot 1) ou qu'aucun direct n'est dans une tranche."""
    rules = rows(rad)
    ends = tuple(str(x).upper() for x in (dep, arr) if x)
    cand = directs(legs, ends) if rules else []
    if not cand:
        return []
    wanted = {c for r in rules for c in [r['x'], *r['ys']]}
    found = codes_of(nav, wanted)
    if not found:
        return []
    best = {}
    undecided = []
    work = WORK
    for r in rules:
        xs = link(r['x'], found)
        if not xs:
            continue      # la base n'a pas cet espace : rien à dire
        ys = [link(y, found) for y in r['ys']]
        if not all(ys):
            hit = [c for c in cand if min(c['f0'], c['f1']) < r['hi_ft'] - .5 and max(c['f0'], c['f1']) > r['lo_ft'] + .5]
            if hit:
                undecided.append((r, [y for y, s in zip(r['ys'], ys) if not s]))
            continue
        ys = [s for group in ys for s in group]
        weight = sum(len(ring) for s in [*xs, *ys] for ring in s['rings'])
        for n, c in enumerate(cand):
            if min(c['f0'], c['f1']) >= r['hi_ft'] - .5 or max(c['f0'], c['f1']) <= r['lo_ft'] + .5 or c['nm'] <= r['nm'] + .5:
                continue
            lat0, lat1, lon0, lon1 = min(c['pa'][0], c['pb'][0]), max(c['pa'][0], c['pb'][0]), min(c['pa'][1], c['pb'][1]), max(c['pa'][1], c['pb'][1])
            if not any(s['box'][0] <= lat1 and s['box'][1] >= lat0 and s['box'][2] <= lon1 and s['box'][3] >= lon0 for s in xs):
                continue
            pts = sample(c['pa'], c['pb'], max(2, min(MAX_SAMPLES, int(math.ceil(c['nm'] / STEP_NM)))))
            if work < weight * len(pts):
                undecided.append((r, None))
                continue
            work -= weight * len(pts)
            hit = 0
            for i, (la, lo) in enumerate(pts):
                lvl = c['f0'] + (c['f1'] - c['f0']) * (i + .5) / len(pts)
                if r['lo_ft'] + .5 < lvl < r['hi_ft'] - .5 and any(S.inside(s, la, lo) for s in xs) and not any(S.inside(s, la, lo) for s in ys):
                    hit += 1
            inside = c['nm'] * hit / len(pts)
            if inside > INSIDE_NM:
                key = (c['a'], c['b'], n)
                if key not in best or r['nm'] < best[key][1]['nm'] or (r['nm'] == best[key][1]['nm'] and inside > best[key][2]):
                    best[key] = (c, r, inside)
    issues = []
    for (a, b, _n), (c, r, inside) in sorted(best.items(), key=lambda kv: kv[0][2]):
        text = f"ROUTE165 (RAD {r['id']}, annexe 3B FRA LIM) : le direct {a}..{b} ({c['nm']:.0f} NM, dont {inside:.0f} NM dans l'espace) est trop long pour {words(r)} {D.words(dict(lo_ft=r['lo_ft'], hi_ft=r['hi_ft']))} : la limite est de {r['nm']} NM (à examiner : contours simplifiés)."
        meta = [{'code': 'space_dct_limit', 'values': {'from_point': a[:40], 'to_point': b[:40], 'nm': round(c['nm']), 'limit_nm': r['nm'], 'space': r['x'][:40], 'except': [y[:40] for y in r['ys']], 'rule': r['id'][:40], 'inside_nm': round(inside)}}] if coded else []
        issues.append(('REVUE', text, *meta))
    if undecided:
        rules_txt = ', '.join(sorted({f"{words(r)} (RAD {r['id']})" for r, _ in undecided})[:4])
        unlinked = sorted({y for _r, ys in undecided for y in (ys or [])})[:4]
        issues.append(('REVUE', f"Limite des directs d'un espace composé non décidée : {rules_txt} ; " + (f"la base n'a pas l'indicatif de {', '.join(unlinked)} (l'exception ne peut pas être retirée)" if unlinked else "contours trop lourds pour tous les examiner")))
    return issues
