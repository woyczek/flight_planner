"""Import d'une compilation VFR tirée des cartes VAC (tools/report-vfr : compile_vfr.py ou refresh_vfr.py,
vfr-compiled.json, formats 1.x et 2.x) dans le dépôt des données : un fichier par terrain, sia/vfr/<OACI>.json (points de
report, séquences, consignes par page, état de l'analyse), et un index léger, sia/vfr/index.json. Bibliothèque standard
seulement.

Contrôle strict avant toute écriture : une seule erreur et rien n'est écrit (les premières erreurs sont rendues). Les
points sont rapprochés des VRP de la base publiée DU CYCLE DE LA CARTE (sia/base/fr/<cycle>/vrp.json : identifiant
« <OACI sans LF>-<code> », à moins de 0,02° près) ; sans ce cycle dans la base du poste, le plus récent sert et le fichier
du terrain le dit (source.baseCycle, source.baseMatch : exact, newest, none ; SOG-0863). Chaque fichier porte aussi le
parserVersion du lecteur qui a produit les points. Tout reste marqué « extrait des VAC, à vérifier » : rien n'est présenté comme publié.

Format 2.x (refresh_vfr.py) : points avec rôle et origine (point de report publié, point de référence du terrain « AD »,
sommet de tracé manuel « MAN-… »), routes nommées (key) avec sens, pistes, conditions et géométrie interprétée
(LineString), consignes écrites par page (instructions), état de l'analyse du terrain (calculé, interprété, obsolète,
sans relations) et sa portée. Le format 1.x n'a que les points, les séquences et le texte des pages (evidencePages).

API : plan(compiled, data_dir) → { ok, errors, files: { chemin: octets }, changed, remove, summary } ;
      write(plan, data_dir) écrit les fichiers changés et retire ceux qui ne sont plus produits (sous sia/vfr/ seulement)."""
import json, math, os, re

VFR_DIR = ('sia', 'vfr')
LABEL = 'Extrait des VAC, à vérifier'
ICAO = re.compile(r'[A-Z]{4}')
CODE = re.compile(r'[A-Z0-9][A-Z0-9-]{0,23}')
DIRECTIONS = ('forward', 'both', 'unknown')
AIRCRAFT = ('fixed', 'rotary', 'both', 'unknown')      # SOG-0253 : la sorte d'appareil d'une séquence (tour de piste, arrivée, départ) : voilure fixe (noir), tournante (vert), les deux, inconnue
MAX_AD, MAX_POINTS, MAX_ROUTES, MAX_PAGES, MAX_TEXT, MAX_GEOM = 2000, 300, 400, 60, 60000, 2000


def _num(v, lo, hi):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and lo <= v <= hi


def _text(v, n):
    return isinstance(v, str) and len(v) <= n


def _lonlat(c):
    return isinstance(c, list) and len(c) == 2 and _num(c[0], -180, 180) and _num(c[1], -90, 90)


def _read_vrp(root, cycle):
    """Les VRP d'un cycle de la base de la France : { identifiant: (lat, lon) } ; None si ce cycle n'a pas de vrp.json lisible."""
    p = os.path.join(root, cycle, 'vrp.json')
    if not os.path.isfile(p):
        return None
    try:
        d = json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None
    rows = d.get('data', d) if isinstance(d, dict) else d
    return {str(v.get('id')): (v.get('lat'), v.get('lon')) for v in rows if isinstance(v, dict) and v.get('id')} if isinstance(rows, list) else None


class _Base:
    """Les VRP de la base de la France par cycle (SOG-0863, D12). Un terrain est rapproché des VRP du cycle de SA carte VAC (source.cycle) ; sans ce cycle dans la base du poste, c'est le plus récent qui sert
    et le fichier du terrain le DIT (`baseMatch` : « newest » ; « none » sans base) avec le cycle lu (`baseCycle`) : jamais un cycle pris en silence."""

    def __init__(self, data_dir):
        self.root = os.path.join(data_dir, 'sia', 'base', 'fr')
        try:
            self.cycles = sorted(c for c in os.listdir(self.root) if CYCLE.fullmatch(c) and os.path.isfile(os.path.join(self.root, c, 'vrp.json')))
        except OSError:
            self.cycles = []
        self._rows = {}

    def rows(self, cycle):
        if cycle not in self._rows:
            self._rows[cycle] = _read_vrp(self.root, cycle)
        return self._rows[cycle]

    def pick(self, want):
        """(VRP, cycle lu, « exact » | « newest » | « none ») pour un terrain dont la carte est du cycle `want` (ou None)."""
        if want in self.cycles and self.rows(want) is not None:
            return self.rows(want), want, 'exact'
        for c in reversed(self.cycles):
            if self.rows(c) is not None:
                return self.rows(c), c, 'newest'
        return {}, None, 'none'


def _title(text):
    """Titre d'une page : sa première ligne qui n'est pas le nom du terrain (en capitales en tête de chaque page)."""
    lines = [l.strip() for l in text.splitlines() if len(l.strip()) >= 3]  # restes de carte (« x », cotes) écartés
    if len(lines) > 1 and lines[0].isupper():
        lines = lines[1:]
    return (lines[0] if lines else '')[:120]


def _dump(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + '\n').encode('utf-8')


def _pages_of(a):
    """Consignes du terrain : les consignes écrites (2.x, instructions), sinon le texte des pages repérées (1.x)."""
    ins = a.get('instructions')
    return ins if isinstance(ins, list) and ins else a.get('evidencePages') or []


def _check(compiled):
    errors = []

    def err(msg):
        if len(errors) < 20:
            errors.append(msg)

    if not isinstance(compiled, dict):
        return ['Le fichier n’est pas un objet JSON.']
    if not re.match(r'[12]\.', str(compiled.get('schemaVersion', ''))):
        err(f"schemaVersion « {compiled.get('schemaVersion')} » : 1.x ou 2.x attendue (tools/report-vfr).")
    ads = compiled.get('aerodromes')
    if not isinstance(ads, list) or not ads or len(ads) > MAX_AD:
        return errors + ['aerodromes : liste de 1 à 2000 terrains attendue.']
    seen = set()
    for a in ads:
        if not isinstance(a, dict) or not isinstance(a.get('icao'), str) or not ICAO.fullmatch(a['icao']):
            err(f"terrain sans code OACI valide : {str(a)[:60]}")
            continue
        k = a['icao']
        if k in seen:
            err(f'{k} : terrain en double.')
        seen.add(k)
        pts, rts, pgs = a.get('points') or [], a.get('routes') or [], _pages_of(a)
        if not all(isinstance(x, list) for x in (pts, rts, pgs)) or len(pts) > MAX_POINTS or len(rts) > MAX_ROUTES or len(pgs) > MAX_PAGES:
            err(f'{k} : points, routes ou consignes mal formés ou trop nombreux.')
            continue
        srcs=a.get('sources')
        if srcs is not None:
            if len(_dump(a))>2000000:
                err(k+': VFR JSON bound.');continue
            if not isinstance(srcs,list) or not 1<=len(srcs)<=2 or any(not isinstance(r,dict) or not re.fullmatch('[a-f0-9]{64}',str(r.get('sha256',''))) or not isinstance(r.get('chartKinds'),list) or not 1<=len(r['chartKinds'])<=2 or any(x not in ('VAC','VACH')for x in r['chartKinds'])for r in srcs):
                err(k+': invalid original sources.');continue
            known={r['sha256']for r in srcs}
            if len(known)!=len(srcs) or any(set(r)-{'sha256','file','chartKinds','cycle','cycleStatus'} or not _text(r.get('file'),160) or '/'in r['file'] or '\\'in r['file'] or r['chartKinds']!=sorted(set(r['chartKinds'])) or r.get('cycleStatus')not in ('read','unread','conflict') or (r.get('cycleStatus')=='read' and _cycle(r.get('cycle')) is None) or (r.get('cycleStatus')!='read' and r.get('cycle')is not None) for r in srcs):
                err(k+': invalid original metadata.');continue
            expected={'schema':1,'reader':{'name':'vfr_core','version':compiled.get('parserVersion')},'sources':[{'sha256':r['sha256'],'cycle':r.get('cycle'),'cycleStatus':r['cycleStatus']}for r in sorted(srcs,key=lambda r:r['sha256'])]}
            if a.get('readerStamp')!=expected or a.get('inputStamp')!=[compiled.get('parserVersion'),sorted([[kind,r['sha256']]for r in srcs for kind in r['chartKinds']])]:err(k+': invalid VFR input stamp.')
            if any(not isinstance(a.get(name,[]),list) or len(a.get(name,[]))>300 for name in ('unresolvedCoordinateRows','pointConflicts')):err(k+': invalid VFR unread bound.')
            for row in [*pts,*rts,*pgs]:
                if not isinstance(row,dict):err(k+': invalid provenance row.');continue
                refs=row.get('sources')
                if not isinstance(refs,list) or not 1<=len(refs)<=128 or any(not isinstance(r,dict) or not {'sha256','chartKind'}<=set(r)<={'sha256','page','chartKind'} or not isinstance(r['sha256'],str) or r['sha256']not in known or ('page'in r and (type(r['page'])is not int or not 1<=r['page']<=2000)) or r['chartKind']not in next(s['chartKinds']for s in srcs if s['sha256']==r['sha256'])for r in refs):err(k+': invalid row provenance.');continue
                if not any(all(field not in row or row[field]==ref.get(field) for field in ('sha256','page','chartKind'))for ref in refs):err(k+': mismatched row provenance.');continue
        codes = {k, 'AD'}  # le terrain lui-même : son code OACI (1.x) ou « AD » (2.x)
        for p in pts:
            if not isinstance(p, dict) or not isinstance(p.get('code'), str) or not CODE.fullmatch(p['code']):
                err(f'{k} : point sans code valide ({str(p)[:60]}).')
            elif not _lonlat(p.get('coordinates')):
                err(f"{k} {p['code']} : coordonnées [longitude, latitude] invalides.")
            elif p.get('pdfPage') is not None and not _num(p.get('pdfPage'), 1, 2000):
                err(f"{k} {p['code']} : page invalide.")
            elif p.get('usageRestrictions') is not None and not (isinstance(p['usageRestrictions'], list) and len(p['usageRestrictions']) <= 10
                                                                and all(_text(x, 300) for x in p['usageRestrictions'])):
                err(f"{k} {p['code']} : restrictions d'usage mal formées.")
            else:
                codes.add(p['code'])
        for r in rts:
            if not isinstance(r, dict):
                err(f'{k} : séquence mal formée.')
                continue
            pc, gc, g = r.get('pointCodes'), r.get('geometryPointCodes'), r.get('geometry')
            if not isinstance(pc, list) or len(pc) < 2 or not all(isinstance(c, str) and c in codes for c in pc):
                err(f'{k} : séquence dont un point est inconnu ({str(pc)[:60]}).')
            elif gc is not None and not (isinstance(gc, list) and all(isinstance(c, str) and c in codes for c in gc)):
                err(f'{k} : tracé dont un sommet est inconnu ({str(gc)[:60]}).')
            elif g is not None and not (isinstance(g, dict) and g.get('type') == 'LineString' and isinstance(g.get('coordinates'), list)
                                        and 2 <= len(g['coordinates']) <= MAX_GEOM and all(_lonlat(c) for c in g['coordinates'])):
                err(f'{k} : géométrie de séquence invalide.')
            elif r.get('direction') is not None and r['direction'] not in DIRECTIONS:
                err(f"{k} : sens « {r['direction']} » inconnu.")
            elif r.get('aircraft') is not None and r['aircraft'] not in AIRCRAFT:
                err(f"{k} : sorte d'appareil « {str(r['aircraft'])[:20]} » inconnue.")
            elif not _text(r.get('sourceText', ''), 2000) or not _text(r.get('key', ''), 80):
                err(f'{k} : texte ou nom de séquence trop long.')
        for g in pgs:
            if not isinstance(g, dict) or not _num(g.get('pdfPage'), 1, 2000) or not _text(g.get('text'), MAX_TEXT):
                err(f'{k} : page de consignes mal formée.')
    return errors


CYCLE = re.compile(r'\d{4}-\d{2}-\d{2}')


def _cycle(v):
    """Un cycle AIRAC « AAAA-MM-JJ », ou None (jamais une valeur lue d'un fichier prise telle quelle)."""
    return v if isinstance(v, str) and CYCLE.fullmatch(v) else None


def _kept_entries(data_dir, compiled_ads):
    """SOG-0191 : les terrains déjà publiés que cette compilation ne porte pas, avec leur cycle (celui de l'index, sinon celui de leur fichier, sinon None : publié avant que le cycle soit écrit)."""
    folder = os.path.join(data_dir, *VFR_DIR)
    try:
        old = json.load(open(os.path.join(folder, 'index.json'), encoding='utf-8')).get('aerodromes') or []
    except (OSError, ValueError, AttributeError):
        return []
    kept = []
    for e in old if isinstance(old, list) else []:
        k = e.get('ad') if isinstance(e, dict) else None
        if not isinstance(k, str) or not ICAO.fullmatch(k) or k in compiled_ads or not os.path.isfile(os.path.join(folder, k + '.json')):
            continue
        cyc = _cycle(e.get('cycle'))
        if cyc is None and 'cycle' not in e:
            try:
                cyc = _cycle((json.load(open(os.path.join(folder, k + '.json'), encoding='utf-8')).get('source') or {}).get('cycle'))
            except (OSError, ValueError, AttributeError):
                cyc = None
        kept.append({**{x: e[x] for x in ('ad', 'points', 'routes', 'notes', 'unmatched', 'analysis', 'baseCycle', 'baseMatch') if x in e}, 'cycle': cyc})
    return kept


def plan(compiled, data_dir, keep_others=False):
    """Contrôle la compilation et prépare les fichiers (rien n'est écrit). keep_others (SOG-0191) : la compilation ne couvre qu'une partie des terrains (téléchargement interrompu) : les terrains déjà publiés
    qu'elle ne porte pas sont GARDÉS (jamais retirés), avec leur propre cycle ; l'index dit le cycle de chaque part (`cycles`, `unknown`) et `complete`."""
    errors = _check(compiled)
    if errors:
        return {'ok': False, 'errors': errors, 'files': {}, 'changed': [], 'remove': [], 'summary': {}}
    bases = _Base(data_dir)
    parser = compiled.get('parserVersion') if isinstance(compiled.get('parserVersion'), str) and len(compiled['parserVersion']) <= 24 else None      # SOG-0863 : le lecteur qui a produit les points
    files, index, unmatched, newest = {}, [], [], []
    n_base = 0
    n_pts = n_rts = n_notes = n_int = 0
    for a in sorted(compiled['aerodromes'], key=lambda x: x['icao']):
        k = a['icao']
        pts, rts, pgs = a.get('points') or [], a.get('routes') or [], _pages_of(a)
        if not (pts or rts or pgs):
            continue
        src = a.get('source') if isinstance(a.get('source'), dict) else {}
        cyc = _cycle(src.get('cycle')) or _cycle(src.get('airac')) or _cycle(src.get('sourceAirac')) or _cycle(compiled.get('sourceAirac'))  # le compilateur écrit `airac` (jamais `cycle`) : le cycle se perdait ici
        base, base_cycle, base_match = bases.pick(cyc)      # SOG-0863 (D12) : les VRP du cycle de la carte, sinon le plus récent, DIT
        n_base = max(n_base, len(base))
        if base_match == 'newest':
            newest.append(k)
        out_pts, vrp_of = [], {}
        for p in pts:
            lon, lat = p['coordinates']
            role = p.get('role') or 'reporting_point'
            # identifiant de la base : « MN-WA » (avions) ou « MN-H-HE » (hélicoptères, la VAC écrit « HE »)
            vid, b = next(((i, base[i]) for i in (f"{k[2:]}-{p['code']}", f"{k[2:]}-H-{p['code']}") if i in base), (None, None))
            if role != 'reporting_point':
                vid, b = None, None
            ok = b is not None and _num(b[0], -90, 90) and _num(b[1], -180, 180) and abs(b[0] - lat) < .02 and abs(b[1] - lon) < .02
            vrp_of[p['code']] = vid if ok else None
            if role == 'reporting_point' and not ok:
                unmatched.append(f"{k} {p['code']}")
            out_pts.append({
                'code': p['code'],
                'vrp': vrp_of[p['code']],
                'lat': round(lat, 6),
                'lon': round(lon, 6),
                'role': role,  # reporting_point, aerodrome_reference_point, intermediate_waypoint (sommet de tracé)
                'origin': p.get('origin') or 'published',
                'page': p.get('page',p.get('pdfPage')),
                **({name:p[name]for name in ('sha256','chartKind','sources')if name in p}),
                **({'chartKinds':sorted({r['chartKind']for r in p['sources']})}if p.get('sources')else {}),
                'text': str(p.get('sourceText') or p.get('reason') or '')[:200],
                # usage restreint (panne radio, sur instruction du contrôle, hélicoptères…), tel que lu dans la VAC
                'restrictions': [str(x) for x in p.get('usageRestrictions') or []],
                # sommet placé à la main : précision (m, null si non mesurée) et sa note
                **({
                    'accuracyM': p.get('accuracyM') if _num(p.get('accuracyM'), 0, 1e5) else None,
                    'accuracyNote': str(p.get('accuracyNote') or '')[:300] or None
                } if role == 'intermediate_waypoint' else {})
            })
        out_rts = []
        for r in rts:
            g = r.get('geometry')
            pages = r.get('sourcePages') if isinstance(r.get('sourcePages'), list) else [r.get('pdfPage')] if r.get('pdfPage') else []
            out_rts.append({
                'key': r.get('key') or None,
                **({name:r[name]for name in ('sha256','page','chartKind','sources')if name in r}),
                'codes': r['pointCodes'],
                'vrps': [vrp_of.get(c) for c in r['pointCodes']],
                'pages': [x for x in pages if _num(x, 1, 2000)],
                'text': str(r.get('sourceText') or ''),
                'fragment': bool(r.get('isFragmentPossible')),
                'status': 'interpreted' if r.get('status') == 'interpreted' else 'candidate',
                'direction': r.get('direction') if r.get('status') == 'interpreted' else 'unknown',  # sens : analyse seulement
                'aircraft': r.get('aircraft') if r.get('status') == 'interpreted' and r.get('aircraft') in AIRCRAFT else 'unknown',  # SOG-0253 : sorte d'appareil, analyse seulement
                'runways': r.get('runways') if isinstance(r.get('runways'), list) else None,
                'conditions': r.get('conditions') if isinstance(r.get('conditions'), dict) else None,
                # tracé interprété [[lat, lon], …] ; partiel : l'intégration près des pistes n'est pas tracée
                'geometry': [[round(c[1], 6), round(c[0], 6)] for c in g['coordinates']] if isinstance(g, dict) else None,
                'partial': bool(r.get('geometryPartial')),
                'omission': str(r.get('geometryOmission') or '')[:300] or None
            })
        notes = [{'page': g['pdfPage'], 'title': _title(g['text']), 'text': g['text'],**({name:g[name]for name in ('sha256','chartKind','sources')if name in g})} for g in sorted(pgs, key=lambda g: g['pdfPage'])]
        it = a.get('interpretation') if isinstance(a.get('interpretation'), dict) else {}
        analysis = {
            'status': a.get('status') if isinstance(a.get('status'), str) and a.get('status') != 'unreviewed' else None,
            'scope': a.get('interpretationScope') if isinstance(a.get('interpretationScope'), str) else None,
            'notes': [str(n)[:400] for n in it.get('notes') or [] if isinstance(n, str)][:20]
        }
        n_int += analysis['status'] == 'interprété'
        output_path='/'.join(VFR_DIR + (f'{k}.json', ))
        files[output_path] = _dump({
            'schema': 2,
            'ad': k,
            'status': 'candidate',
            'label': LABEL,
            'analysis': analysis,
            'source': {'file': os.path.basename(str(src.get('file') or '').replace('\\', '/')),
                       'sha256': src.get('sha256') or a.get('fingerprint'), 'cycle': cyc,
                       'baseCycle': base_cycle, 'baseMatch': base_match},      # SOG-0863 : le cycle de la base dont viennent les rapprochements, et s'il est celui de la carte
            'parserVersion': parser,
            **({name:a[name]for name in ('sources','readerStamp','inputStamp','unresolvedCoordinateRows','pointConflicts')if name in a}),
            'generatedAt': compiled.get('generatedAt'),
            'points': out_pts,
            'routes': out_rts,
            'notes': notes
        })
        if len(files[output_path])>2000000:return {'ok':False,'errors':[k+': VFR file bound.'],'files':{},'changed':[],'remove':[],'summary':{}}
        index.append({'ad': k, 'points': sum(1 for p in out_pts if p['role'] == 'reporting_point'), 'routes': len(out_rts),
                      'notes': len(notes), 'unmatched': sum(1 for p in out_pts if p['role'] == 'reporting_point' and not p['vrp']),
                      'analysis': analysis['status'], 'cycle': cyc, 'baseCycle': base_cycle, 'baseMatch': base_match})
        n_pts, n_rts, n_notes = n_pts + index[-1]['points'], n_rts + len(out_rts), n_notes + len(notes)
    n_compiled = len(index)
    kept = _kept_entries(data_dir, {e['ad'] for e in index}) if keep_others else []
    index = sorted(index + kept, key=lambda e: e['ad'])
    cycles, unknown = {}, 0
    for e in index:
        if e.get('cycle'):
            cycles[e['cycle']] = cycles.get(e['cycle'], 0) + 1
        else:
            unknown += 1
    files['/'.join(VFR_DIR + ('index.json', ))] = _dump({
        'schema': 2,
        'status': 'candidate',
        'label': LABEL,
        'generatedAt': compiled.get('generatedAt'),
        'sourceSchema': str(compiled.get('schemaVersion')),
        'parserVersion': parser,

        'datasetStatus': compiled.get('datasetStatus'),
        # SOG-0191 : le cycle de chaque part. `cycle` est le PLUS ANCIEN (un jeu n'est à jour que si toutes ses parts le sont) ; None dès qu'une part n'a pas de cycle connu ; `cycles` : combien de terrains par cycle ; `complete` : faux = compilation partielle
        'cycle': None if unknown or not cycles else min(cycles),
        'cycles': dict(sorted(cycles.items())),
        'unknown': unknown,
        'complete': not keep_others,
        'aerodromes': index
    })
    folder = os.path.join(data_dir, *VFR_DIR)
    remove = []
    kept_names = {e['ad'] + '.json' for e in kept}
    if os.path.isdir(folder):
        remove = sorted('/'.join(VFR_DIR + (f, )) for f in os.listdir(folder) if f.endswith('.json') and '/'.join(VFR_DIR + (f, )) not in files and f not in kept_names)
    changed = [p for p, b in files.items() if not os.path.isfile(os.path.join(data_dir, *p.split('/'))) or
               open(os.path.join(data_dir, *p.split('/')), 'rb').read() != b]
    return {
        'ok': True,
        'errors': [],
        'files': files,
        'changed': changed,
        'remove': remove,
        'summary': {'aerodromes': len(index), 'compiled': n_compiled, 'kept': len(kept), 'cycles': dict(sorted(cycles.items())), 'unknown': unknown, 'points': n_pts, 'routes': n_rts, 'notes': n_notes, 'interpreted': n_int,
                    'unmatched': unmatched[:40], 'unmatchedCount': len(unmatched), 'baseNewest': newest[:40], 'baseNewestCount': len(newest), 'parserVersion': parser,
 'changed': len(changed), 'remove': len(remove),
                    'bytes': sum(len(b) for b in files.values()), 'base': n_base}
    }


def write(p, data_dir):
    """Écrit les fichiers changés du plan et retire ceux qui ne sont plus produits (sous sia/vfr/ seulement)."""
    folder = os.path.join(data_dir, *VFR_DIR)
    os.makedirs(folder, exist_ok=True)
    for path in p['changed']:
        assert path.startswith('/'.join(VFR_DIR) + '/') and '..' not in path
        with open(os.path.join(data_dir, *path.split('/')), 'wb') as f:
            f.write(p['files'][path])
    for path in p['remove']:
        assert path.startswith('/'.join(VFR_DIR) + '/') and '..' not in path
        os.remove(os.path.join(data_dir, *path.split('/')))
