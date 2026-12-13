"""eAIP d'Irlande (AirNav Ireland) : points (ENR 4.4) et routes RNAV (ENR 3.3) en GeoJSON pour la zone « ie » (V3, 5 nov. 2026, lot C2).

La zone ie n'avait que l'export openAIP : aucun point, aucune voie. L'eAIP d'AirNav Ireland (https://www.airnav.ie, section « Aeronautical Information Management ») publie les
tables ENR 4.4 (points désignés : nom, coordonnées en DMS) et ENR 3.3 (routes RNAV : points, coordonnées, cap, distance, limites) en HTML ; il ne donne ni jeu AIXM / ARINC 424 ni table
de codage des procédures (SID, STAR et approches sont des cartes PDF). Ce module lit les deux tables et écrit un GeoJSON que le lecteur de la suite (shared/aero_sources.js, geojson)
sait lire : des « Feature » `sog: 'point'` (un point désigné) et `sog: 'airway'` (un tronçon de route, de deux positions).

La page « Currently Effective Issue » de la page AIM donne l'adresse de l'édition en vigueur (…/AIRAC/AAAA-MM-JJ-AIRAC/html/index.html, les dossiers des éditions passées ne suivent pas tous
le même modèle : l'adresse est LUE sur la page, jamais construite) et la date d'entrée en vigueur (« 29 OCT 2026 ») ; l'adresse lue est contrôlée (https, www.airnav.ie, chemin sûr)
avant toute requête, comme tout ce qu'un serveur écrit dans une page. Le fichier écrit porte la date de l'édition dans son nom (airnav_ie_enr_AAAAMMJJ.geojson) : c'est son cycle AIRAC
(tools/aero_cycles.py).

Licence : aucune mention de réutilisation sur les pages lues (l'AIP est publié par AirNav Ireland pour le compte de la CAA irlandaise ; l'avis du site ne parle que de l'exactitude). La source
est donc traitée comme une licence d'usage personnel (publiée seulement si le propriétaire du dépôt de données le déclare) et les données compilées restent dans le dépôt privé des données.
Bibliothèque standard seulement. Appelé par tools/aero_fetch.py (fournisseur « airnav »). Essai : python tools/airnav_eaip.py [dossier de sortie].
"""

DECLARATION = {'contract': 'legacy', 'note': 'AirNav Ireland, eAIP pages (SOG-0741 lot sources: the reader written before the contract, kept as it is)'}
import datetime
import html as htmllib
import json
import math
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eaip_annexe15 as core  # noqa: E402  (le noyau commun : dms, level_ft, GeoJSON, nom de fichier)

HOST = 'https://www.airnav.ie'
AIM = HOST + '/air-traffic-management/aeronautical-information-management'
ISSUE_PATH = re.compile(r'^/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+/html/index\.html$')      # /AIRAC/2026-10-29-AIRAC/html/index.html, /AIRAC_MAY_2026/2026-05-14-AIRAC/html/index.html
PAGES = ('EI-ENR-4.4-en-IE.html', 'EI-ENR-3.3-en-IE.html', 'EI-ENR-4.1-en-IE.html')
MAX_ENR44_CHARS = 4000000
MAX_ENR44_ROW_CHARS = 64000
_ENR44_ROW_START = re.compile(r'<tr id="SP-([A-Z0-9]{2,8})"')
DEV_CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'local', 'airnav-eaip')
MONTHS = core.MONTHS
NAME = 'airnav_ie_enr'
OUT_RE = re.compile(r'^airnav_ie_enr_(\d{8})\.geojson\Z')
MAX_FEATURES = 20000                                    # l'Irlande : quelques centaines de points, dix routes ; au-delà, la page n'est pas celle qu'on croit


def current_issue(page):
    """(adresse de l'édition en vigueur, sa date AAAA-MM-JJ) lus sur la page AIM sous « Currently Effective Issue », ou None. L'adresse doit être https://www.airnav.ie/<dossiers>/html/index.html
    (un autre hôte, http, un chemin hors du modèle, un « .. » : refusés)."""
    i = page.find('Currently Effective Issue')
    if i < 0:
        return None
    m = re.search(r'<a [^>]*href="([^"]+)"[^>]*>([^<]*)</a>', page[i:i + 3000])
    if not m:
        return None
    url, label = htmllib.unescape(m.group(1)).strip(), htmllib.unescape(m.group(2))
    u = urllib.parse.urlsplit(url)
    if u.scheme != 'https' or u.netloc != 'www.airnav.ie' or u.query or u.fragment or '..' in u.path or not ISSUE_PATH.match(u.path):
        return None
    d = re.search(r'(\d{1,2})\s+([A-Z]{3})\s+(\d{4})', label.upper())
    if not d or d.group(2) not in MONTHS:
        return None
    try:
        date = datetime.date(int(d.group(3)), MONTHS[d.group(2)], int(d.group(1)))
    except ValueError:
        return None
    return url, date.isoformat()


def page_url(issue_url, name):
    """L'adresse d'une page de section de l'édition : …/html/eAIP/<nom>."""
    if name not in PAGES:
        raise ValueError(f'page refusée : {name!r}')
    return issue_url.rsplit('/', 1)[0] + '/eAIP/' + name


dms = core.dms          # « 523012N » → degrés décimaux (tools/eaip_annexe15.py)


def parse_enr44(page):
    """Les points désignés de l'ENR 4.4 : [{ id, lat, lon, remarks }] dans l'ordre de la page. Une ligne est `<tr id="SP-ID">` avec `SP-ID-LAT` et `SP-ID-LONG`."""
    out = []
    if not isinstance(page,str) or len(page)>MAX_ENR44_CHARS:raise ValueError('ENR 4.4 page bound or type')
    for m in _ENR44_ROW_START.finditer(page):
        opening=page.find('>',m.end(),m.end()+2049)
        if opening<0 or '<' in page[m.end():opening]:raise ValueError('ENR 4.4 row opening bound')
        start=opening+1;end=page.find('</tr>',start,start+MAX_ENR44_ROW_CHARS+5)
        if end<0:raise ValueError('unfinished or oversized ENR 4.4 row')
        pid,row=m.group(1),page[start:end]
        if re.search(r'<tr\b',row):raise ValueError('unfinished ENR 4.4 row')
        lat = re.search(r'id="SP-%s-LAT">([^<]{0,64})<' % pid, row)
        lon = re.search(r'id="SP-%s-LONG">([^<]{0,64})<' % pid, row)
        la, lo = dms(lat.group(1)) if lat else None, dms(lon.group(1)) if lon else None
        if la is None or lo is None:
            continue
        remark = ''
        for marker in re.finditer(r'class="Designated-point"', row):
            rem = re.match(r'[^<>]{0,256}>([^<]{0,400})<', row[marker.end():marker.end()+659])
            if rem is None:raise ValueError('ENR 4.4 remark bound or markup')
            if not remark:remark = re.sub(r'\s+', ' ', htmllib.unescape(rem.group(1))).strip()
        out.append({'id': pid, 'lat': la, 'lon': lo, 'remarks': remark})
    return out


# un événement de l'ENR 3.3 : début d'une table de route, un point (nom et position), les champs du tronçon qui suit
_TOK = re.compile(
    r'<table[^>]*\bid="(?P<route>[A-Z]{1,2}\d{1,4}[A-Z]?)"[^>]*class="ENR-table'
    r'|class="Significant-point-description">(?P<name>[^<]{0,400})</span></td><td colspan="3">(?:\s*(?P<lat>\d+(?:\.\d+)?[NS])\s*(?P<lon>\d+(?:\.\d+)?[EW]))?'
    r'|class="Route-segment-length">(?P<nm>[\d.]+)\s*NM\s*<'
    r'|class="Route-segment-upper">(?P<up>[^<]*)<'
    r'|class="Route-segment-lower">(?P<lo>[^<]*)<'
    r'|class="Route-segment-mag-track">(?P<trk>\d*)<'
    r'|(?P<segment><tr\b[^<>]{0,2048}>)')      # une balise de ligne, bornée et SANS « < » ni « > » dedans (Sécurisation : l'ancienne alternative, à classe imbriquée, était quadratique sur une page sans « > ») ; que la ligne soit du type 3 se teste dans le code, sur la balise


level_ft = core.level_ft    # « FL245 », « 3000 ft », « GND », « UNL » → pieds (tools/eaip_annexe15.py)


def point_label(name):
    """A printed point label, with only the measured suffix annotations removed.

    An asterisk has no inferred operational meaning. Its normalized source label is
    retained in remarks, as is a literal FIR boundary annotation.
    """
    t = re.sub(r'\s+', ' ', htmllib.unescape(name or '')).strip().upper()
    t = re.sub(r'^UNKNOWN REFERENCE:\s*', '', t)
    if len(t)>400:raise ValueError('oversize route point label')
    marked=re.fullmatch(r'([A-Z][A-Z0-9]{1,5})(\*)?(?:\s+\((FIR) BDRY\))?',t)
    if marked and (marked[2] or marked[3]):
        return {'id':marked[1],'remarks':'ENR 3.3 label: '+t}
    beacon=re.search(r'\(([A-Z0-9]{2,5})\)\s*$',t) if re.search(r'\b(?:D?VOR|DME|NDB|TACAN|VORTAC)\b',t) else None
    return {'id':beacon[1] if beacon else t}


def point_id(name):
    """The identifier of a measured point label, without inventing note meanings."""
    return point_label(name)['id']


def parse_enr33(page, *, navaid_page=None, datum=None, datum_reference=None):
    """Published legs include dir/levelDirections from the cruising-series columns;
    absent or unsupported evidence is directionUnread, never a course-derived permission.

    Les tronçons des routes de l'ENR 3.3 : [{ route, a: { id, lat, lon }, b: { id, lat, lon }, lower, upper, nm, trk }]. Une table de route suit ses points et, entre deux points, la ligne du tronçon
    (cap magnétique, distance, limites). Un tronçon sans l'un des deux points (position illisible) n'est pas rendu ; une limite absente est null."""
    if not isinstance(page,str) or len(page)>1000000:raise ValueError('ENR 3.3 input bound or type')
    from aip_html_series import read as direction_rows
    if navaid_page is not None:
        from aip_html_navaid_join import fill
        page=fill(page,navaid_page,datum=datum,datum_reference=datum_reference)
    directions=direction_rows(page,point_id)
    unknown={'directionUnread':['unmatched-direction-row']}
    direction=unknown
    out, route, prev, pend = [], None, None, {}
    point_row_pending=False
    for m in _TOK.finditer(page):
        if m.group('route'):
            route, prev, pend = m.group('route'), None, {}
            point_row_pending=False
            direction=unknown
        elif m.group('segment') is not None:
            classes=(re.search(r'\bclass="([^"]{0,200})"',m.group('segment')) or (0,''))[1].split()
            if 'Table-row-type-2' in classes:point_row_pending=True
            elif 'Table-row-type-3' in classes and point_row_pending:
                prev,pend=None,{}
                point_row_pending=False
            if 'Table-row-type-3' in (re.search(r'\bclass="([^"]{0,200})"',m.group('segment')) or (0,''))[1].split():      # la classe est testée ICI, sur la balise : un « < » dans un attribut ne donne rien (« unknown », fermé)
                direction=directions.get((route,m.group('segment')),unknown)
        elif m.group('name') is not None:
            point_row_pending=False
            la, lo = dms(m.group('lat') or ''), dms(m.group('lon') or '')
            pt = {**point_label(m.group('name')), 'lat': la, 'lon': lo} if la is not None and lo is not None and route else None
            if pt and prev and pend:
                if 'nm' not in pend or not math.isfinite(pend['nm']) or pend['nm']<=0:
                    raise ValueError('ENR 3.3 leg requires a finite positive printed NM distance')
                lower, upper = level_ft(pend.get('lo')), level_ft(pend.get('up'))
                facts={k:v for k,v in direction.items() if k not in ('_endpoints','_verticalBounds')}
                if facts.get('dir') and direction.get('_endpoints')!=[{k:p[k] for k in ('id','lat','lon')} for p in (prev,pt)]:
                    facts={'directionUnread':['unmatched-direction-endpoints']}
                if facts.get('dir') and any((lower is not None and band['upper']<lower) or (upper is not None and band['upper']>upper) for band in facts.get('directionBands',{}).values()):
                    facts={'directionUnread':['inconsistent-published-level-note'],'directionEvidence':facts.get('directionEvidence',{})}
                if facts.get('dir') and '_verticalBounds' in direction and direction['_verticalBounds']!={'lower':lower,'upper':upper}:
                    facts={'directionUnread':['unmatched-vertical-bounds'],'directionEvidence':facts.get('directionEvidence',{})}
                out.append({'route': route, 'a': prev, 'b': pt, 'lower': lower, 'upper': upper, 'nm': pend.get('nm'), 'trk': pend.get('trk'), **facts})
            prev, pend = pt, {}
            direction=unknown
        elif prev is not None:
            for k in ('nm', 'up', 'lo', 'trk'):
                if m.group(k) is not None:
                    pend[k] = float(m.group(k)) if k == 'nm' else (int(m.group(k)) if k == 'trk' and m.group(k) else m.group(k))
    return out


def to_geojson(points, segments, issue):
    """Le GeoJSON de la zone ie : un Feature `sog: 'point'` par point désigné de l'ENR 4.4, un Feature `sog: 'airway'` (LineString de deux positions) par tronçon de l'ENR 3.3 (avec la distance `nm` et le cap `trk`).
    `issue` : la date de l'édition (AAAA-MM-JJ). Les limites infinies sont écrites « UNL » (le JSON n'a pas d'infini)."""
    # Keep route-label annotations on the same own-source designated point.
    # Exact position equality is required; a name alone never merges positions.
    points=[dict(p) for p in points]
    by_id={}
    for p in points:by_id.setdefault(p['id'],[]).append(p)
    for segment in segments:
        for endpoint in (segment['a'],segment['b']):
            remark=endpoint.get('remarks')
            if not remark:continue
            records=by_id.get(endpoint['id'],[])
            if any((p['lat'],p['lon'])!=(endpoint['lat'],endpoint['lon']) for p in records):
                raise ValueError('annotated route point conflicts with ENR 4.4: '+endpoint['id'])
            for p in records:
                current=p.get('remarks','')
                if remark not in current.split('; '):p['remarks']='; '.join(x for x in (current,remark) if x)
    g = core.to_geojson(NAME, 'AirNav Ireland eAIP (ENR 4.4, ENR 3.3)', points, segments, issue, extra=('nm', 'trk'))
    # SOG-0777 : la marque que le fichier a été lu AVEC les notes de niveau (plafonds publiés, minima) : les nombres lus, 0 quand il n'y en a pas ; le lanceur la cherche pour dire si le fichier du poste a été lu ainsi
    g['levelNotes'] = {'ceilings': sum(1 for s in segments if s.get('directionBands')), 'minima': sum(1 for s in segments if s.get('directionFloors'))}
    return g


def convert(enr44, enr33, issue, *, navaid_page=None, datum=None, datum_reference=None):
    """GeoJSON and counts; unresolved route references require ENR 4.1 plus a qualified datum.

    The common intake supplies optional navaid_page/datum/datum_reference; this reader
    performs no acquisition and never infers positions from an identifier alone.
    """
    from aip_html_navaid_join import has_blank
    if navaid_page is None and has_blank(enr33):raise ValueError('ENR 3.3 has unresolved points; ENR 4.1 and a referenced datum are required')
    points, segments = parse_enr44(enr44), parse_enr33(enr33,navaid_page=navaid_page,datum=datum,datum_reference=datum_reference)
    if not points:
        raise ValueError('aucun point lu dans l’ENR 4.4 (mise en page changée ?)')
    if not segments:
        raise ValueError('aucun tronçon lu dans l’ENR 3.3 (mise en page changée ?)')
    if len(points) + len(segments) > MAX_FEATURES:
        raise ValueError('trop d’objets pour l’Irlande : ce ne sont pas les pages attendues')
    return to_geojson(points, segments, issue), len(points), len(segments)


def out_name(issue):
    """Le nom du fichier d'une édition : airnav_ie_enr_20261029.geojson (la date du cycle AIRAC y est lue par tools/aero_cycles.py)."""
    return core.out_name(NAME, issue)


def main(argv=None):
    """Development replay/capture; originals stay local, refresh is explicit."""
    import argparse
    import hashlib
    import urllib.request
    import outbound
    network=outbound.opener(what='AirNav development capture')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',nargs='?',default=os.path.join(DEV_CACHE,'replay'))
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--datum',choices=('WGS84',))
    parser.add_argument('--datum-reference')
    args=parser.parse_args(sys.argv[1:] if argv is None else argv)
    os.makedirs(DEV_CACHE,exist_ok=True)
    def get(url):
        parsed=urllib.parse.urlsplit(url)
        if parsed.scheme!='https' or parsed.netloc!=urllib.parse.urlsplit(HOST).netloc:
            raise ValueError('unsupported development source host')
        key=hashlib.sha256(url.encode()).hexdigest();path=os.path.join(DEV_CACHE,key+'.html')
        if os.path.isfile(path) and not args.refresh:
            with open(path,'rb') as f:raw=f.read(MAX_ENR44_CHARS+1)
        else:
            with network.open(urllib.request.Request(url),timeout=60) as response:
                actual_url=response.geturl()
                raw=response.read(MAX_ENR44_CHARS+1)
            if len(raw)>MAX_ENR44_CHARS:raise ValueError('development source byte bound')
            digest=hashlib.sha256(raw).hexdigest();originals=os.path.join(DEV_CACHE,'originals');os.makedirs(originals,exist_ok=True)
            original=os.path.join(originals,digest+'.html')
            if not os.path.exists(original):
                with open(original,'wb') as f:f.write(raw)
            with open(path,'wb') as f:f.write(raw)
            with open(os.path.join(DEV_CACHE,key+'-'+digest+'.manifest.json'),'w',encoding='utf-8') as f:
                json.dump({'files':[{'url':actual_url,'requestedUrl':url,'name':os.path.basename(parsed.path),'sha256':digest,'bytes':len(raw),'file':os.path.relpath(original,DEV_CACHE)}]},f)
        if len(raw)>MAX_ENR44_CHARS:raise ValueError('development source byte bound')
        return raw.decode('utf-8','replace')
    cur=current_issue(get(AIM))
    if not cur:raise ValueError('publisher edition absent from retained AIM page')
    url,issue=cur
    pages=[get(page_url(url,name)) for name in PAGES]
    g,n,m=convert(pages[0],pages[1],issue,navaid_page=pages[2],datum=args.datum,datum_reference=args.datum_reference)
    os.makedirs(args.folder,exist_ok=True);path=os.path.join(args.folder,out_name(issue))
    with open(path,'w',encoding='utf-8') as f:json.dump(g,f,ensure_ascii=False)
    print(f'{path} : {n} points, {m} segments (publisher edition {issue})')


if __name__ == '__main__':
    main()
