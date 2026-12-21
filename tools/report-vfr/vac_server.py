"""Loopback-only workbench; explicit, separate writes for parser corrections and target JSON."""
import argparse, copy, hashlib, json, re, secrets, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,unquote,parse_qs
from vac_parser import AD_CODE_PATTERN,DEFAULT_OUTPUT,DEFAULT_SOURCE,read,write,stamp,sha,apply_corrections,all_features,inverse_xy,correction_items

HERE=Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:sys.path.append(str(HERE.parent))
def revision(path): return sha(path) if path.exists() else None

def _render_preview(path,number):
    """Optional PDF libraries run only inside proc_pdf's timed child."""
    import io
    from pdf_guard import check_library
    check_library('pypdfium2',plain=True)      # Q-0388 (SOG-0754): the security floor of pypdfium2 holds here too; the fixed sentence leaves by SystemExit, relayed by proc_pdf.limited
    try:import pypdfium2 as pdfium
    except ImportError:raise SystemExit('PDF preview requires the optional PDF libraries: run installer_bibliotheques.cmd (Windows) or installer_bibliotheques.sh.') from None
    doc=pdfium.PdfDocument(path)
    try:
        if not 1<=number<=min(len(doc),400):raise ValueError('PDF page outside preview bounds')
        page=doc[number-1]
        width,height=page.get_size()
        if width<=0 or height<=0 or width*height*1.6**2>20_000_000:raise ValueError('PDF preview too large')
        image=page.render(scale=1.6).to_pil();out=io.BytesIO();image.save(out,format='PNG')
        body=out.getvalue()
        if len(body)>12_000_000:raise ValueError('PDF preview output too large')
        return body
    finally:doc.close()


RETAINED=re.compile(r'[0-9a-f]{64}\.pdf')
MAX_ORIGINAL=32*1024*1024

def original(data,raw,confined):
    """The path of the PDF original that a data file names. Confined (the launcher): ONLY the copy that the review retains, `sources/<sha256>.pdf` under the data folder, a real file (no link) of at most 32 MB; a file of data that names another path is refused. Not confined (the standalone server of the user): the path as the data names it."""
    path=Path(raw)
    if not confined:return path
    root=(Path(data).resolve()/'sources')
    try:real=path.resolve(strict=True)
    except (OSError,RuntimeError):raise ValueError('Original absent') from None
    if path.is_symlink() or real.parent!=root or not RETAINED.fullmatch(real.name) or not real.is_file() or real.stat().st_size>MAX_ORIGINAL:raise ValueError('Original hors de l’espace de revue')
    return real

def preview_file(data,name,confined=False):
    import re
    match=re.fullmatch(r'((?:VAC|VACH|IAC|SID|STAR)(?:-[a-f0-9]{12})?)-('+AD_CODE_PATTERN+r')-(\d+)\.png',name)
    if not match:raise ValueError('Nom d’aperçu invalide')
    kind,code,number=match[1],match[2],int(match[3]);ad=read(data/'base'/f'{code}.json')
    chart=ad['vac']['charts'][kind]
    if not any(p['pdfPage']==number for p in chart.get('pages',[])):raise ValueError('Page non géoréférencée')
    source=chart['source'];target=data/'previews'/name;metadata=target.with_suffix('.meta.json')
    file=original(data,source['file'],confined)
    if sha(file)!=source['sha256']:raise ValueError('PDF modifié : réextraire avant de consulter cet aperçu')
    if target.exists()and metadata.exists()and read(metadata).get('sha256')==source['sha256']:return target
    from proc_pdf import limited, PdfTimeout
    try:body=limited('_render_preview',str(file),number,module='vac_server',timeout=40)
    except (PdfTimeout,SystemExit) as exc:raise ValueError(str(exc)) from None
    if not isinstance(body,bytes) or not body.startswith(b'\x89PNG\r\n\x1a\n') or len(body)>12_000_000:raise ValueError('Invalid preview output')
    target.parent.mkdir(parents=True,exist_ok=True);temp=target.with_suffix('.tmp.png')
    temp.write_bytes(body);temp.replace(target)
    write(metadata,{'sha256':source['sha256'],'pdfPage':number})
    return target

def clean_fields(patch):
    """Each field of a correction rebuilt with its ONLY keys (id, chartKind, sourceSha256, values): a key more in the file written is dropped."""
    fields=patch.get('fields',[])
    if not isinstance(fields,list) or len(fields)>1000 or any(not isinstance(f,dict) or not isinstance(f.get('values',{}),dict) for f in fields):raise ValueError('Champs de correction invalides')
    return [{'id':f.get('id'),'chartKind':f.get('chartKind'),'sourceSha256':f.get('sourceSha256'),'values':dict(f.get('values') or {})} for f in fields]

def normalise_patch(base, patch):
    if patch.get('icao')!=base['ad']:raise ValueError('AD de correction incorrect')
    patch=dict(patch,fields=clean_fields(patch))
    tested=apply_corrections(base,patch)
    if tested['vac']['corrections']['stale']: raise ValueError('Corrections obsolètes ou sommets inconnus : '+', '.join(tested['vac']['corrections']['stale']))
    byid=correction_items(base)
    points=[]
    if len(patch.get('points',[]))!=len({p['id'] for p in patch.get('points',[])}):raise ValueError('Sommet en double')
    for change in patch.get('points',[]):
        page,f,v=byid[change['id']]; ll=change['coordinates'];cal=page.get('calibration')
        xy=inverse_xy(cal,ll)if cal else None;source_xy=v.get('pdfXY')or(inverse_xy(cal,v['coordinates'])if cal else None)
        points.append({'id':change['id'],'chartKind':f['chartKind'],'pdfPage':page['pdfPage'],'sourceSha256':f['sourceSha256'],
            'coordinates':ll,'sourceCoordinates':v['coordinates'],
            'deltaLonLat':[ll[i]-v['coordinates'][i] for i in (0,1)],
            'sourcePdfXY':source_xy,'deltaPdfXY':[xy[i]-source_xy[i] for i in (0,1)]if xy and source_xy else None,
            'reason':str(change.get('reason','Repositionnement dans le lecteur'))[:500]})
    return {'schemaVersion':'1.0','icao':base['ad'],'parserVersion':base['vac']['parserVersion'],'updatedAt':stamp(),
        'coordinateOrder':'longitude,latitude','points':points,'fields':patch.get('fields',[])}

def make_handler(data,token,mount=''):
    data=Path(data).resolve()
    lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,fmt,*args): print(fmt%args)
        def response(self,status,value,content_type='application/json; charset=utf-8'):
            body=value if isinstance(value,bytes) else json.dumps(value,ensure_ascii=False,allow_nan=False).encode('utf8')
            self.send_response(status);self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
        def code(self,path):
            import re
            code=path.rsplit('/',1)[-1]
            if not re.fullmatch(AD_CODE_PATTERN,code):raise ValueError('Code AD invalide')
            return code
        def guard(self):
            allowed={f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}',f'[::1]:{self.server.server_port}'}
            if self.headers.get('Host') not in allowed: return False
            origin=self.headers.get('Origin')
            return origin is None or origin in {'http://'+h for h in allowed}
        def do_GET(self):
            if not self.guard(): return self.response(403,{'error':'Origine refusée'})
            path=unquote(urlparse(self.path).path)
            if mount:
                if not path.startswith(mount+'/'):return self.response(404,{'error':'Unknown review path'})
                path=path[len(mount):]
            try:
                if path in ('/','/index.html'):
                    html=(HERE/'vac-workbench.html').read_text(encoding='utf8').replace('__VAC_TOKEN__',token).replace('__VAC_ROOT__',mount)
                    if mount:html=html.replace('https://unpkg.com/maplibre-gl@5.6.1/dist/','/modules/maps/lib/')
                    return self.response(200,html.encode('utf8'),'text/html; charset=utf-8')
                if path in ('/vac-app.js','/vac-app.css','/pdf-overlay.css','/chart-review-ui.js','/chart-workbench.js'):
                    return self.response(200,(HERE/path[1:]).read_bytes(),'text/javascript; charset=utf-8' if path.endswith('js') else 'text/css; charset=utf-8')
                if path=='/api/inventory':
                    from chart_work import inventory
                    return self.response(200,inventory(data,read(data/'index.json')))
                if path.startswith('/api/ad/'):
                    code=self.code(path);base_path=data/'base'/f'{code}.json'
                    if not base_path.exists():return self.response(404,{'error':'AD inventorié, extraction non réalisée pour ce terrain.'})
                    base=read(base_path);patch_path=data/'corrections'/f'{code}.json';patch=read(patch_path) if patch_path.exists() else {'icao':code,'points':[],'fields':[]}
                    target_path=data/f'{code}.json';target_patch=read(target_path).get('vac',{}).get('correctionPatch',{'points':[],'fields':[]}) if target_path.exists() else {'points':[],'fields':[]}
                    feedback=data/'feedback'/f'{code}.json'
                    return self.response(200,{'base':base,'ad':apply_corrections(base,patch),'patch':patch,'targetPatch':target_patch,
                        'feedback':read(feedback) if feedback.exists() else {'icao':code,'findings':[]},'feedbackRevision':revision(feedback),
                        'patchRevision':revision(patch_path),'targetRevision':revision(data/f'{code}.json')})
                if path.startswith('/previews/'):
                    name=path.split('/')[-1]
                    if '/' in path[len('/previews/'):] or not name.endswith('.png'):raise ValueError('Chemin invalide')
                    with lock:preview=preview_file(data,name,bool(mount))
                    return self.response(200,preview.read_bytes(),'image/png')
                if path.startswith('/source/'):
                    parts=path.split('/');kind=parts[2];code=self.code('/'+parts[3]); index=read(data/'index.json')
                    entry=next(a for a in index['aerodromes'] if a['icao']==code);src=entry['sources'][kind]
                    if len(parts)>4:
                        if len(parts)!=5 or not parts[4].isdigit():raise ValueError('Complément PDF invalide')
                        src=src.get('supplements',[])[int(parts[4])]
                    return self.response(200,original(data,src['file'],bool(mount)).read_bytes(),'application/pdf')
                return self.response(404,{'error':'Page introuvable'})
            except (FileNotFoundError,StopIteration,KeyError):return self.response(404,{'error':'Fichier absent'})
            except (ValueError,IndexError) as exc:return self.response(400,{'error':str(exc)})
        def do_POST(self):
            if not self.guard() or not secrets.compare_digest(str(self.headers.get('X-VAC-Token') or ''),token):return self.response(403,{'error':'Session invalide'})
            path=urlparse(self.path).path
            if mount:
                if not path.startswith(mount+'/'):return self.response(404,{'error':'Unknown review path'})
                path=path[len(mount):]
            try:
                if not (path.startswith('/api/corrections/') or path.startswith('/api/target/') or path.startswith('/api/feedback/')):return self.response(404,{'error':'Action inconnue'})
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<5_000_000:raise ValueError('Taille de requête invalide')
                payload=json.loads(self.rfile.read(length));code=self.code(path)
                with lock:
                    base=read(data/'base'/f'{code}.json')
                    if path.startswith('/api/feedback/'):
                        from chart_feedback import normalise
                        target=data/'feedback'/f'{code}.json'
                        if payload.get('expectedRevision')!=revision(target):return self.response(409,{'error':'Visual review changed; reload before saving.'})
                        for src in base['vac']['sources'].values():
                            if sha(original(data,src['file'],bool(mount)))!=src['sha256']:return self.response(409,{'error':'Visual source changed; rebuild before saving.'})
                        value=normalise(base,payload['feedback']);value['updatedAt']=stamp()
                        if target.exists():write(data/'history'/code/('feedback-'+stamp().replace(':','-')+'.json'),read(target))
                        write(target,value)
                        return self.response(200,{'revision':revision(target),'feedback':value})
                    patch=normalise_patch(base,payload['patch'])
                    correction='/corrections/' in path
                    target=data/'corrections'/f'{code}.json' if correction else data/f'{code}.json'
                    if payload.get('expectedRevision')!=revision(target):return self.response(409,{'error':'Fichier modifié dans une autre session ; recharge le terrain avant d’enregistrer.'})
                    # Recheck every source fingerprint immediately before accepting a manual write.
                    for src in [s for source in base['vac']['sources'].values()for s in [source,*source.get('supplements',[])]]:
                        if sha(original(data,src['file'],bool(mount)))!=src['sha256']:return self.response(409,{'error':'PDF source modifié : relance le parseur avant enregistrement.'})
                    value=patch if correction else apply_corrections(base,patch)
                    if not correction: value['generatedAt']=stamp()
                    if target.exists():
                        backup=data/'history'/code/(('corrections-' if correction else 'target-')+stamp().replace(':','-')+'.json')
                        write(backup,read(target))
                    write(target,value)
                    return self.response(200,{'path':str(target),'revision':revision(target),'patch':patch,
                        'savedPoints':len(patch['points']),'savedFields':len(patch['fields'])})
            except (ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:return self.response(400,{'error':str(exc)})
            except OSError as exc:return self.response(500,{'error':str(exc)})
    return Handler


_MOUNTS={}
_MOUNT_LOCK=threading.Lock()


EMPTY=('Aucun lot de cartes à vérifier sur ce poste. Cet atelier relit un lot préparé à part, avec l’outil de vérification des cartes ; il n’y a rien à afficher tant que ce lot n’existe pas. Vous pouvez fermer cet onglet.',
       'No batch of charts to review on this workstation. This workbench reviews a batch prepared separately, with the chart review tool; there is nothing to show until that batch exists. You can close this tab.',
       'Auf diesem Rechner gibt es keinen Kartenstapel zur Prüfung. Diese Werkstatt geht einen separat mit dem Kartenprüfwerkzeug vorbereiteten Stapel noch einmal durch; solange dieser Stapel nicht existiert, gibt es nichts anzuzeigen. Sie können diesen Tab schließen.',
       'No hay ningún lote de cartas por verificar en este puesto. Este taller vuelve a revisar un lote preparado aparte, con la herramienta de verificación de cartas; no hay nada que mostrar mientras ese lote no exista. Puede cerrar esta pestaña.')

def empty_page(request):
    """The state of a workbench with no batch: a page that SAYS so, in the language of the page (`?lang=`, French by default); static text, nothing from a file."""
    import html
    lang=parse_qs(urlparse(request.path).query).get('lang',['fr'])[0]
    index=['fr','en','de','es'].index(lang) if lang in ('fr','en','de','es') else 0
    body=f'<!doctype html><html lang="{["fr","en","de","es"][index]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>—</title></head><body><p>{html.escape(EMPTY[index])}</p></body></html>'.encode('utf8')
    request.send_response(200);request.send_header('Content-Type','text/html; charset=utf-8');request.send_header('Cache-Control','no-store');request.send_header('Content-Length',str(len(body)));request.end_headers()
    request.wfile.write(body)

def mounted(request,data,mount):
    """Reuse this handler on the launcher's socket, headers and loopback guards."""
    if request._lan() or request._relay() or not request._local_host() or not request._same_origin():
        return request._json({'error':'workstation only'},403)
    data=Path(data).resolve()
    if not (data/'index.json').is_file():
        if request.command=='GET' and urlparse(request.path).path.rstrip('/')==mount:return empty_page(request)
        return request._json({'error':'Chart review batch not built'},404)
    key=(str(data),mount)
    with _MOUNT_LOCK:
        if key not in _MOUNTS:_MOUNTS[key]=make_handler(data,secrets.token_urlsafe(32),mount)
        cls=_MOUNTS[key]
    adapter=object.__new__(cls)
    adapter.__dict__.update(request.__dict__)
    # Keep the launcher's CSP, cache policy and security headers on every response.
    for name in ('send_response','send_header','end_headers'):
        setattr(adapter,name,getattr(request,name))
    return getattr(adapter,'do_'+request.command)()

def serve(data,port=8766,open_browser=False):
    token=secrets.token_urlsafe(32)
    server=ThreadingHTTPServer(('127.0.0.1',port),make_handler(data,token))
    url=f'http://127.0.0.1:{server.server_port}/';print('VAC workbench:',url,flush=True)
    if open_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',default=DEFAULT_OUTPUT);p.add_argument('--port',type=int,default=8766);p.add_argument('--open',action='store_true')
    a=p.parse_args();serve(a.data,a.port,a.open)
