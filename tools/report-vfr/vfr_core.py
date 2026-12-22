"""Extraction, provenance, interprétations persistantes et statut par AD."""
import hashlib
import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

PARSER_VERSION = "2.1"
MAX_SOURCE_PAGES, MAX_PAGE_TEXT, MAX_SOURCE_TEXT = 2000, 200000, 4000000
MAX_AD_POINTS, MAX_AD_ROUTES, MAX_AD_NOTES = 300, 400, 60
MAX_AD_JSON = 2000000
POINT_HEADER = re.compile(r"points?\s+de\s+(?:compte[ -]?rendu|report)|reporting\s+points?", re.I)
COORD = re.compile(
    r"(?P<d1>\d{2})[°\s]+(?P<m1>\d{2})[°'’′\s]+"
    r"(?P<s1>\d{2}(?:[.,]\d+)?)[\"“”″'’′\s]*N\s*[-–]?\s*"
    r"(?P<d2>\d{3})[°\s]+(?P<m2>\d{2})[°'’′\s]+"
    r"(?P<s2>\d{2}(?:[.,]\d+)?)[\"“”″'’′\s]*(?P<h>[EW])")
RELEVANT = re.compile(r"compte[ -]?rendu|reporting|itin[ée]raire|VFR|consignes|arriv[ée]e|d[ée]part|suivre|follow", re.I)

def digest(path):
    from vac_source_contract import source_digest
    return source_digest(path)

def stable_id(prefix, value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return prefix + ":" + hashlib.sha256(raw).hexdigest()[:16]

def current_airac(day=None):
    day = day or date.today()
    epoch = date(2020, 1, 2)
    effective = epoch + timedelta(days=((day - epoch).days // 28) * 28)
    jan1 = date(effective.year, 1, 1)
    first = epoch + timedelta(days=math.ceil((jan1 - epoch).days / 28) * 28)
    cycle = (effective - first).days // 28 + 1
    return {"id": f"{effective.year % 100:02d}{cycle:02d}", "effectiveFrom": effective.isoformat(),
            "effectiveUntil": (effective + timedelta(days=27)).isoformat()}

def glyph_char(m):
    """Le caractère d'un nom de glyphe /MTnnn (nnn = le code du signe, en cp1252 : l'encodage WinAnsi de ces PDF). Les codes 0x80 à 0x9F y sont l'apostrophe typographique (0x92), les guillemets, les tirets… : lus en Latin-1 ils
    sortaient en caractères de commande (le code 0x92 de « l'Erdre », SOG-0427). Un code que cp1252 ne définit pas (0x81, 0x8D, 0x8F, 0x90, 0x9D) ou hors de 32 à 255 : le nom reste tel quel."""
    n = int(m[1])
    if 128 <= n <= 159:
        try:
            return bytes([n]).decode("cp1252")
        except UnicodeDecodeError:
            return m[0]
    return chr(n) if 32 <= n <= 255 else m[0]

def normalise(text):
    # Certains PDF exposent les noms de glyphes /MT65 au lieu de leur caractère.
    return re.sub(r"/MT(\d{1,3})(?!\d)", glyph_char, text)

def coordinates(m):
    d1, n1, s1, d2, n2, s2 = [float(m[k].replace(",", ".")) for k in ("d1", "m1", "s1", "d2", "m2", "s2")]
    if not (d1 <= 90 and d2 <= 180 and n1 < 60 and n2 < 60 and s1 < 60 and s2 < 60) or d1 == 90 and (n1 or s1) or d2 == 180 and (n2 or s2):
        return None
    return [round((d2 + n2/60 + s2/3600) * (-1 if m["h"] == "W" else 1), 8), round(d1 + n1/60 + s1/3600, 8)]

def point_code(text, match):
    start = text.rfind("\n", 0, match.start()) + 1
    end = text.find("\n", match.end())
    if end < 0:
        end = len(text)
    before, after = text[start:match.start()].strip(), text[match.end():end].strip()
    from vac_named_references import row_code
    code = row_code(before, after)
    return code, text[start:end], 'published_coordinate_row' if code else None

def extract_document(icao, pages, source):
    if not isinstance(pages,list) or len(pages)>MAX_SOURCE_PAGES:raise ValueError('VFR source page bound')
    seen=set();size=0
    for p in pages:
        if not isinstance(p,dict) or type(p.get('pdfPage'))is not int or not 1<=p['pdfPage']<=MAX_SOURCE_PAGES or p['pdfPage']in seen or not isinstance(p.get('text'),str) or len(p['text'])>MAX_PAGE_TEXT:raise ValueError('VFR source page values')
        seen.add(p['pdfPage']);size+=len(p['text'])
        if size>MAX_SOURCE_TEXT:raise ValueError('VFR source text bound')
    pages=sorted(pages,key=lambda p:p['pdfPage'])
    used=len(json.dumps(pages,ensure_ascii=False).encode('utf-8'))+1000
    def charge(value):
        nonlocal used
        used+=len(json.dumps(value,ensure_ascii=False).encode('utf-8'))
        if used>MAX_AD_JSON:raise ValueError('VFR JSON output bound')
    charge({})
    points, conflicts, instructions, unresolved = {}, [], [], []
    for page in pages:
        text, number = normalise(page["text"]), page["pdfPage"]
        if RELEVANT.search(text) or re.search(r"\bTXT\s*\d", text):
            instructions.append({"id": f"{icao}:page:{number}", "pdfPage": number, "text": text,
                                 "kind": "source_instructions", "origin": "published",
                                 "textExtraction": "automatic", "structuredInterpretation": False})
        if len(instructions)>MAX_AD_NOTES:raise ValueError('VFR note output bound')
        if instructions and instructions[-1]['pdfPage']==number:charge(instructions[-1])
        header = POINT_HEADER.search(text)
        if not header and not re.search(r"specific\s+points?",text,re.I):
            continue
        for m in COORD.finditer(text, header.end() if header else 0):
            pos = coordinates(m)
            code, raw, method = point_code(text, m)
            if len(raw)>2000:raise ValueError('VFR coordinate row bound')
            if pos is None:
                unresolved.append({'pdfPage':number,'text':raw,'coordinates':None,'reason':'coordinate-unread'})
                if len(unresolved)>MAX_AD_POINTS:raise ValueError('VFR unread output bound')
                charge(unresolved[-1]);continue
            if code is None:
                unresolved.append({"pdfPage": number, "text": raw, "coordinates": pos})
                if len(unresolved)>MAX_AD_POINTS:raise ValueError('VFR unread output bound')
                charge(unresolved[-1]);continue
            p = {"id": f"{icao}:{code}", "code": code, "coordinates": pos,
                 "role": "reporting_point", "origin": "published", "extractionMethod": method,
                 "status": "candidate", "pdfPage": number, "sourceText": raw}
            if source.get('sha256'):
                p.update(sha256=source['sha256'],page=number,chartKind=source.get('chartKind','VAC'),sources=[{'sha256':source['sha256'],'page':number,'chartKind':source.get('chartKind','VAC')}])
                if code in points and points[code]['coordinates']==pos:p['sources']=points[code].get('sources',[])+[r for r in p['sources']if r not in points[code].get('sources',[])]
            if code in points and points[code]["coordinates"] != pos:
                conflicts.append({"code": code, "first": points[code], "other": p})
            else:
                if code not in points:charge(p)
                points[code] = p
            if len(points)>MAX_AD_POINTS or len(conflicts)>MAX_AD_POINTS:raise ValueError('VFR point output bound')
    routes = []
    if points:
        token = "(?:" + "|".join(map(re.escape, sorted([icao, *points], key=len, reverse=True))) + ")"
        seq = re.compile(r"(?<![A-Z0-9])" + token + r"(?:\s*(?:-{1,}>?|==|→)\s*" + token + r"){1,}(?=$|[^A-Z0-9]|[A-Z]{1,3}\d)")
        for page in pages:
            context=normalise(page["text"]);text = context.replace(icao, "\n" + icao)
            # Les altitudes intercalées sont retirées uniquement pour repérer les séquences.
            search = re.sub(r"\(\s*\d{2,5}\s*(?:MAX|MIN)?\s*\)", " ", text)
            for m in seq.finditer(search):
                codes = re.split(r"\s*(?:-{1,}>?|==|→)\s*", m[0])
                signature = {"codes": codes, "page": page["pdfPage"], "text": m[0]}
                route = {"id": stable_id(icao + ":auto", signature), "pointCodes": codes,
                         "pointRefs": [f"{icao}:{c}" if c != icao else icao for c in codes],
                         "kind": "explicit_text_sequence", "origin": "automatic", "status": "candidate",
                         "direction": "unknown", "runways": None, "conditions": None,
                         "publishedGeometry": None, "isFragmentPossible": True,
                         "pdfPage": page["pdfPage"], "sourceText": m[0], "context": context,
                         "instructionRefs": [f"{icao}:page:{page['pdfPage']}"],
                         "geometryPointRefs": None, "geometry": None,
                         "reviewRequired": ["séquence", "sens", "conditions", "géométrie"]}
                if not any(r["id"] == route["id"] for r in routes):
                    charge(route);routes.append(route)
                    if len(routes)>MAX_AD_ROUTES:raise ValueError('VFR route output bound')
    if len(points)>MAX_AD_POINTS or len(routes)>MAX_AD_ROUTES or len(instructions)>MAX_AD_NOTES:raise ValueError('VFR source output bound')
    if len(unresolved)+len(conflicts)>MAX_AD_POINTS:raise ValueError('VFR unread output bound')
    return {"icao": icao, "source": source, "status": "calculé", "interpretationScope": "none",
            "points": list(points.values()), "pointConflicts": conflicts,
            "unresolvedCoordinateRows": unresolved, "routes": routes,
            "instructions": instructions, "evidencePages": [{"pdfPage": p["pdfPage"], "text": normalise(p["text"])} for p in pages],
            "relations": [], "coverage": "candidates_found" if routes else "no_sequence_extracted",
            "requiresChartReview": True}

def apply_interpretation(ad, patch):
    ad["interpretation"] = {k: v for k, v in patch.items() if k not in ("points", "routes", "pointUpdates")}
    ad["lastInterpretation"] = {"at": patch.get("analysedAt"), "airac": patch.get("analysedDuringAirac"),
                               "sourceSha256": patch.get("sourceSha256"), "scope": patch.get("scope")}
    if patch.get("sourceSha256") != ad["source"]["sha256"]:
        ad["status"] = "obsolète"
        ad["interpretation"]["applied"] = False
        ad["interpretation"]["reason"] = "Source PDF différente de celle analysée ; points et relations manuels non appliqués."
        return
    ad["automaticRouteCandidates"] = ad["routes"]
    bycode = {p["code"]: p for p in ad["points"]}
    for p in patch.get("points", []):
        code = p["code"]
        if code in bycode and p.get("origin") == "manual":
            raise ValueError(f"Collision point manuel/publié : {ad['icao']}:{code}")
        p = {**p, "id": f"{ad['icao']}:{code}"}
        bycode[code] = p
    for code, values in patch.get("pointUpdates", {}).items():
        if code not in bycode:
            raise ValueError(f"Point mis à jour absent : {ad['icao']}:{code}")
        bycode[code].update(values)
    ad["points"] = list(bycode.values())
    if "routes" in patch:
        ad["routes"] = []
        for item in patch["routes"]:
            r = {**item, "origin": "manual_interpretation", "status": "interpreted", "isFragmentPossible": False}
            r["id"] = f"{ad['icao']}:{r['key']}"
            r["pointRefs"] = [f"{ad['icao']}:{c}" for c in r["pointCodes"]]
            path = r.get("geometryPointCodes")
            if path:
                if any(c not in bycode for c in path):
                    raise ValueError(f"Géométrie avec point inconnu : {r['id']}")
                r["geometryPointRefs"] = [bycode[c]["id"] for c in path]
                r["geometry"] = {"type": "LineString", "coordinates": [bycode[c]["coordinates"] for c in path],
                                 "origin": "manual_interpretation", "accuracyM": None,
                                 "isOfficialGeometry": False}
            else:
                r["geometry"] = None
                r["geometryPointRefs"] = None
            r["instructionRefs"] = [f"{ad['icao']}:page:{n}" for n in r.get("sourcePages", [])]
            ad["routes"].append(r)
    ad["status"] = "sans relations" if patch.get("noRelationsConfirmed") else "interprété"
    ad["interpretationScope"] = patch.get("scope", "partial")
    ad["interpretation"]["applied"] = True
    ad["requiresChartReview"] = patch.get("scope") != "complete"

def finish_graph(ad):
    known = {p["id"]: p for p in ad["points"]}
    for r in ad["routes"]:
        refs = r["pointRefs"]
        if any(ref not in known and ref != ad["icao"] for ref in refs):
            raise ValueError(f"Référence inconnue dans {r['id']}")
        if len(refs) < 2:
            raise ValueError(f"Séquence trop courte {r['id']}")
        r["missingCoordinates"] = [ref for ref in refs if ref not in known]
        r["schematicCoordinates"] = None if r["missingCoordinates"] else [known[ref]["coordinates"] for ref in refs]
        r.setdefault("geometry", None)
        for i, (start, end) in enumerate(zip(refs, refs[1:])):
            ad["relations"].append({"id": stable_id(ad["icao"] + ":relation", [r["id"], i]),
                                    "from": start, "to": end, "routeRef": r["id"],
                                    "relationType": "report_sequence",
                                    "direction": r.get("direction", "unknown"), "origin": r["origin"],
                                    "aircraft": r.get("aircraft", "unknown"),
                                    "conditions": r.get("conditions"), "instructionRefs": r.get("instructionRefs", [])})
        if r.get("geometryPointRefs"):
            path = r["geometryPointRefs"]
            for i, (start, end) in enumerate(zip(path, path[1:])):
                ad["relations"].append({"id": stable_id(ad["icao"] + ":geometry-leg", [r["id"], i]),
                                        "from": start, "to": end, "routeRef": r["id"],
                                        "relationType": "geometry_leg", "origin": "manual_interpretation",
                                        "direction": r.get("direction", "unknown"),
                                        "aircraft": r.get("aircraft", "unknown"),
                                        "conditions": r.get("conditions"), "instructionRefs": r.get("instructionRefs", [])})
    ad["relationsStatus"] = "available" if ad["relations"] else ("confirmed_none" if ad["status"] == "sans relations" else "not_extracted")

def merge_documents(documents):
    import copy
    from vac_source_contract import source_cycle,reader_stamp
    if not isinstance(documents,list) or not 1<=len(documents)<=2:raise ValueError('VFR document family bound')
    documents=sorted(documents,key=lambda d:(d['source'].get('chartKind')!='VAC',d['source']['sha256']))
    out=copy.deepcopy(documents[0]);out['points']=[];out['routes']=[];out['instructions']=[];out['evidencePages']=[];out['pointConflicts']=[];out['unresolvedCoordinateRows']=[];out['relations']=[]
    points={};sources={};seen=set()
    for d in documents:
        src=d['source'];sha=src['sha256'];kind=src.get('chartKind','VAC');cycle,status=source_cycle([p['text']for p in d['evidencePages']])
        record=sources.setdefault(sha,{'sha256':sha,'file':str(src['file']).replace('\\','/').rsplit('/',1)[-1],'chartKinds':[],'cycle':cycle,'cycleStatus':status})
        record['chartKinds']=sorted(set(record['chartKinds'])|{kind})
        if sha in seen:continue
        seen.add(sha)
        def locate(row):
            row=copy.deepcopy(row);row.update(sha256=sha,page=row['pdfPage'],chartKind=kind);row.setdefault('sources',[{'sha256':sha,'page':row['pdfPage'],'chartKind':kind}]);return row
        for original in d['points']:
            p=locate(original);code=p['code']
            if code in points:
                if points[code]['coordinates']!=p['coordinates']:raise ValueError('VFR conflicting source positions: '+code)
                points[code]['sources'].extend(r for r in p['sources']if r not in points[code]['sources'])
            else:points[code]=p
        if d['pointConflicts']:raise ValueError('VFR conflicting point rows')
        for name in ('instructions','evidencePages','unresolvedCoordinateRows'):
            for original in d[name]:
                row=locate(original)
                if name=='instructions' and d is not documents[0]:row['id']+=':'+sha[:12]
                out[name].append(row)
        for original in d['routes']:
            r=locate(original)
            if d is not documents[0]:
                r['id']+=':'+sha[:12];r['instructionRefs']=[ref+':'+sha[:12]for ref in r['instructionRefs']]
            out['routes'].append(r)
    out['points']=[points[k]for k in sorted(points)];out['sources']=list(sources.values())
    if len(out['points'])>MAX_AD_POINTS or len(out['routes'])>MAX_AD_ROUTES or len(out['instructions'])>MAX_AD_NOTES:raise ValueError('VFR assembled output bound')
    out['readerStamp']=reader_stamp('vfr_core',PARSER_VERSION,out['sources'])
    out['inputStamp']=[PARSER_VERSION,sorted([[kind,r['sha256']]for r in out['sources']for kind in r['chartKinds']])]
    if len(json.dumps(out,ensure_ascii=False).encode('utf-8'))>MAX_AD_JSON:raise ValueError('VFR assembled JSON bound')
    return out

def compile_corpus(source_dir, cache_dir=None, interpretations_dir=None, calculation_airac=None, source_airac=None, reader=None, prefetch=None, only=None):
    """`reader` (SOG-0427) : une fonction `reader(chemin du PDF) → [{ pdfPage, text }]` qui lit le PDF HORS de ce processus (le lanceur : tools/pdf_guard, un sous-processus borné, où le journal de pypdf est réglé une fois) ;
    `prefetch(chemins) → { chemin: [{ pdfPage, text }] | une exception }` lit PAR PAQUETS tous les PDF dont le texte n'est pas déjà gardé (le démarrage d'un sous-processus se paie par paquet, pas par carte) : une exception
    donnée pour un chemin est celle de ce terrain (dite dans `errors`), les autres sont compilés ; sans l'un ni l'autre (la ligne de commande de tools/report-vfr) le PDF est lu ici par pypdf, comme avant."""
    PdfReader = None
    try:
        if reader is None and prefetch is None:
            from pypdf import PdfReader
    except ImportError:
        raise SystemExit('pypdf manque : lancez installer_bibliotheques.cmd (Windows) ou sh installer_bibliotheques.sh (macOS / Linux), dans le dossier de la suite (dépendance facultative de tools/report-vfr ; voir README.md).')
    source_dir = Path(source_dir)
    patches = {}
    if interpretations_dir:
        for file in sorted(Path(interpretations_dir).glob("*.json")):
            patch = json.loads(file.read_text(encoding="utf-8"))
            if patch["icao"] in patches:
                raise ValueError("Interprétation en double : " + patch["icao"])
            patches[patch["icao"]] = patch
    ads, errors = [], []
    generated = datetime.now(timezone.utc).isoformat()
    cycle = calculation_airac or current_airac()["id"]
    files = sorted(p for p in source_dir.glob("AD-[23].*.pdf") if re.fullmatch(r"AD-[23]\.[A-Z]{4}", p.stem) and (only is None or p.stem[5:] in only))      # `only` (SOG-0953) : les terrains de cet ensemble seuls ; None : tout le dossier
    if not files:
        raise ValueError("Aucun PDF VAC/VACH AD-2.OACI.pdf ou AD-3.OACI.pdf trouve")
    if len(files)>4000:raise ValueError('VFR source collection bound')
    def cache_of(file):
        name=file.stem[5:] if file.stem.startswith('AD-2.') else file.stem
        return Path(cache_dir)/(name+'.json') if cache_dir else None
    def parameters(file):return {'icao':file.stem[5:],'chartKind':'VAC' if file.stem.startswith('AD-2.') else 'VACH','sourceAirac':source_airac}
    def valid_cache(saved,file):return isinstance(saved,dict) and saved.get('sha256')==digest(file) and saved.get('readerVersion')==PARSER_VERSION and saved.get('parameters')==parameters(file)
    prefetched = {}
    if prefetch is not None:
        need = []      # les cartes dont le texte n'est pas déjà gardé (même empreinte) : lues d'un coup, par paquets
        for file in files:
            try:
                cached = cache_of(file)
                saved = json.loads(cached.read_text(encoding="utf-8")) if cached and cached.exists() else None
                if valid_cache(saved,file):
                    continue
            except Exception:
                pass      # illisible : la boucle ci-dessous le dit pour ce terrain
            need.append(file)
        prefetched = prefetch(need) if need else {}
    for file in files:
        icao = file.stem[5:]
        try:
            fp = digest(file)
            pages = None
            cache = cache_of(file)
            if cache and cache.exists():
                saved = json.loads(cache.read_text(encoding="utf-8"))
                if valid_cache(saved,file):
                    pages = saved["pages"]
            if pages is None:
                if file in prefetched:
                    pages = prefetched[file]
                    if isinstance(pages, BaseException):
                        raise pages
                elif reader is not None:
                    pages = reader(file)
                else:
                    if PdfReader is None:
                        raise RuntimeError("PDF non lu : aucun lecteur")
                    pdf = PdfReader(file)
                    pages = [{"pdfPage": i, "text": p.extract_text() or ""} for i, p in enumerate(pdf.pages, 1)]
                if cache:
                    cache.parent.mkdir(parents=True, exist_ok=True)
                    cache.write_text(json.dumps({"sha256": fp, "readerVersion":PARSER_VERSION,"parameters":parameters(file),"pages": pages}, ensure_ascii=False), encoding="utf-8")
            ad = extract_document(icao, pages, {"file": str(file.resolve()), "sha256": fp,
                                             "publisher": "SIA", "airac": source_airac,"chartKind":parameters(file)["chartKind"]})
            ad["fingerprint"] = fp
            ad["lastCalculation"] = {"at": generated, "airac": cycle, "parserVersion": PARSER_VERSION,
                                     "sourceAirac": source_airac, "sourceSha256": fp}
            ads.append(ad)
        except Exception as error:
            errors.append({"icao": icao, "file": str(file), "error": f"{type(error).__name__}: {error}"})
    groups={};failed={e['icao']for e in errors}
    for ad in ads:groups.setdefault(ad['icao'],[]).append(ad)
    ads=[]
    for icao,documents in sorted(groups.items()):
        if icao in failed:continue
        try:
            ad=merge_documents(documents)
            if icao in patches:
                apply_interpretation(ad,patches[icao])
                if len(ad['sources'])>1:ad['interpretationScope']='partial';ad['requiresChartReview']=True
            for name in ('points','routes','instructions'):
                for row in ad[name]:
                    if 'sources'not in row:
                        ref={'sha256':ad['source']['sha256'],'chartKind':ad['source'].get('chartKind','VAC')}
                        if type(row.get('pdfPage'))is int:ref['page']=row['pdfPage']
                        row['sources']=[ref]
            finish_graph(ad);ads.append(ad)
        except ValueError as error:errors.append({'icao':icao,'error':str(error)})
    return {"schemaVersion": "2.0", "generatedAt": generated, "calculationAirac": cycle,
            "sourceAirac": source_airac, "parserVersion": PARSER_VERSION,
            "datasetStatus": "automatic_extraction_with_traceable_manual_interpretations",
            "coordinateReferenceSystem": "EPSG:4326", "coordinateOrder": "longitude,latitude",
            "scope": "PDF présents dans le dossier fourni ; exhaustivité nationale non présumée",
            "statusDefinitions": {"calculé": "Extraction automatique effectuée ; analyse non achevée.",
                                  "interprété": "Interprétation appliquée à la même empreinte ; voir sa portée.",
                                  "obsolète": "Source changée depuis l'interprétation ; couche manuelle désactivée.",
                                  "sans relations": "Absence de relations confirmée explicitement après lecture."},
            "limitations": ["Les géométries manuelles sont des interprétations cartographiques, pas des géométries officielles.",
                            "AIRAC du calcul et AIRAC des sources sont deux informations distinctes.",
                            "Aucune relation reconnue ne signifie pas aucune relation publiée."],
            "summary": {"aerodromes": len(ads), "points": sum(len(a["points"]) for a in ads),
                        "manualPoints": sum(p["origin"] == "manual" for a in ads for p in a["points"]),
                        "routes": sum(len(a["routes"]) for a in ads),
                        "relations": sum(len(a["relations"]) for a in ads),
                        "manualGeometries": sum(bool(r.get("geometry")) for a in ads for r in a["routes"]),
                        "byStatus": {s: sum(a["status"] == s for a in ads) for s in ("calculé", "interprété", "obsolète", "sans relations")},
                        "errors": len(errors)}, "aerodromes": ads, "errors": errors}

def geojson(dataset):
    features = []
    for ad in dataset["aerodromes"]:
        for p in ad["points"]:
            features.append({"type": "Feature", "id": p["id"],
                             "geometry": {"type": "Point", "coordinates": p["coordinates"]},
                             "properties": {"icao": ad["icao"], "code": p["code"], "origin": p["origin"],
                                            "role": p["role"], "adStatus": ad["status"], "lastCalculationAirac": ad["lastCalculation"]["airac"],
                                            "sourceSha256": ad["fingerprint"], "pdfPage": p.get("pdfPage"),
                                            "reason": p.get("reason"), "accuracyM": p.get("accuracyM"),
                                            "isOfficialReportingPoint": p.get("isOfficialReportingPoint", p["role"] == "reporting_point")}})
        for r in ad["routes"]:
            geom = r.get("geometry")
            if geom:
                features.append({"type": "Feature", "id": r["id"], "geometry": {"type": "LineString", "coordinates": geom["coordinates"]},
                                 "properties": {"icao": ad["icao"], "routeRef": r["id"], "origin": geom["origin"],
                                                "isOfficialGeometry": False, "geometryPartial": r.get("geometryPartial", False),
                                                "direction": r["direction"], "aircraft": r.get("aircraft", "unknown"), "conditions": r.get("conditions"),
                                                "instructionRefs": r.get("instructionRefs"), "adStatus": ad["status"]}})
    return {"type": "FeatureCollection", "features": features}
