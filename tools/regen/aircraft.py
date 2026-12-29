"""Le jeu « aircraft » du lanceur : types et performances des aéronefs (V3 § 10.34 A1, module Données) — chargé par regen_jobs.load_verbs().

Quatre verbes, au contrat de base/* (frame/INTEGRATION.md § 15, modules/data/SPEC.md § 5.5) :
  · `aircraft/fetch` { codes } : les sources des types (OACI Doc 8643), de leurs performances (EUROCONTROL APD) et des consommations (SimBrief) dans les
    caches du poste (AircraftDB/aircraft_http_cache.json, AircraftDB/icao_doc8643_cache/), jamais versionnés ; la base elle-même n'est pas touchée (le
    script écrit dans des copies jetées) ;
  · `aircraft/build` { codes } : AircraftDB/aircraft_db.js et aircraft_perf.js reconstruits depuis ces caches, sans réseau (la passe APD relit son cache
    HTTP ; un code jamais téléchargé y reste sans performances) ; ces fichiers du poste ne sont pas versionnés : c'est `aircraft/publish` qui les met
    dans le dépôt des données ; sans dépôt (pas de data/.git), ils sont posés dans data/AircraftDB/, seul endroit où l'application les lit ;
  · `aircraft/purge` { dry } : les caches seulement, le plan d'abord (dry), jamais un fichier suivi par git ni la base ;
  · `aircraft/publish` { dry } : la base du poste publiée dans AircraftDB/ du dépôt des données (aircraft_publish du lanceur) : dry, le plan
    { remove, copy } ; sinon l'écriture, un commit au nom de l'auteur, puis une passe de synchronisation.
Codes : des désignateurs OACI (2 à 8 lettres ou chiffres) ; liste vide : les types de la flotte de la compagnie (airline/fleet.json).
Éléments de la vue : les étapes (types, apd, simbrief), chacune { state, error? } ; result { ok, codes, steps, failed: [{ item, error }], reason? } (build : 'no-types' quand la base construite
ne porte aucun type, les alias ne comptant pas).
Le script tools/../AircraftDB/update_aircraft_db.py fait le travail (bibliothèque standard, réseau poli : pause entre requêtes) ; il tourne en
sous-processus, son journal ligne à ligne, l'annulation l'arrête."""
import json
import os
import re
import subprocess
import sys
import tempfile
import shutil

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (le socle : environnement réduit des sous-processus, règle commune des purges)
import state_roots  # noqa: E402  (le bytecode d'un enfant `-I` va où va celui du lanceur : child_flags)
import pdf_guard  # noqa: E402  (la porte des PDF : les dossiers de paquets que le script `-I` ne voit pas sans qu'on les lui dise)
import low_priority  # noqa: E402  (la priorité BASSE des sous-processus lourds, décidée en un seul endroit : SOG-0437)
ADB = os.path.join(ROOT, 'AircraftDB')
SCRIPT = os.path.join(ADB, 'update_aircraft_db.py')
OUTPUTS = ('aircraft_db.js', 'aircraft_perf.js')
CACHES = ('aircraft_http_cache.json', 'icao_doc8643_cache')  # sous AircraftDB/ : ce que fetch remplit et que purge retire
CODE = re.compile(r'[A-Z0-9]{2,8}')
MAX_CODES = 200
MAX_FLEET_BYTES = 1_048_576      # SOG-0841 : airline/fleet.json, que n'importe quel pilote peut écrire : au-delà, la flotte est illisible (échec fermé : [])
STEPS = ('types', 'apd', 'simbrief')
MIN_GAP = {('aircraft', 'fetch'): 30}  # OACI, EUROCONTROL, SimBrief : pas deux départs coup sur coup


def check_codes(a):
    """{ codes: [désignateurs] } ; None si un code n'en est pas un (rien de deviné)."""
    codes = a.get('codes', [])
    if not isinstance(codes, list) or len(codes) > MAX_CODES:
        return None
    out = []
    for c in codes:
        if not isinstance(c, str) or not CODE.fullmatch(c.strip().upper()):
            return None
        out.append(c.strip().upper())
    return {'codes': sorted(set(out))}


def check_dry(a):
    return {'dry': a.get('dry', True) is not False}


def fleet_codes(data):
    """Les types de la flotte de la compagnie (airline/fleet.json : { aircraft: [{ type }] }), triés ; [] sans flotte lisible (un fichier de plus de MAX_FLEET_BYTES, 1 Mio, n'est pas lu : SOG-0841)."""
    try:
        path = os.path.join(data, 'airline', 'fleet.json')
        if os.path.getsize(path) > MAX_FLEET_BYTES:
            return []
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return []
    lst = doc.get('aircraft') if isinstance(doc, dict) else None
    types = {str(x.get('type') or '').strip().upper() for x in lst or [] if isinstance(x, dict)}
    return sorted(c for c in types if CODE.fullmatch(c))[:MAX_CODES]


class _View:
    """Les éléments du travail à la racine de sa vue : job.data['steps'] = { étape: { state, error? } }."""

    def __init__(self, job):
        self.job = job
        job.data['steps'] = {s: {'state': 'waiting'} for s in STEPS}

    def set(self, step, **kw):
        self.job.data['steps'][step] = {**self.job.data['steps'][step], **kw}


def _run(job, cmd):
    """Le script en sous-processus, dans AircraftDB/ ; chaque ligne au journal ; l'annulation l'arrête. Rend le code de sortie (None : annulé)."""
    # environnement réduit (regen_jobs.child_env) : le script ne voit pas les identifiants du lanceur
    p = subprocess.Popen(cmd, cwd=ADB, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=regen_jobs.child_env(), text=True, encoding='utf-8',
                         errors='replace', **low_priority.popen_args())      # priorité BASSE (SOG-0437)
    try:
        for line in p.stdout:
            job.log(line.rstrip())
            if job.cancelled():
                p.terminate()
                return None
        return p.wait()
    finally:
        if p.poll() is None:
            p.kill()


def _commands(codes, db, perf, offline, data):
    """Les trois étapes : types (OACI Doc 8643), performances (EUROCONTROL APD), consommations (SimBrief) ; les corrections
    manuelles lues du dépôt des données servi (references/aircraft_overrides.json)."""
    py, net = [sys.executable, '-I', *state_roots.child_flags()], ['--no-network'] if offline else []      # `-I` (Sécurisation, B1) : ni dossier courant ni variables PYTHON* ; les paquets du lanceur sont dits au script (--lib-dirs), comme à tout enfant de PDF
    libs = ['--lib-dirs', json.dumps(pdf_guard._dirs())]
    overrides = os.path.join(data, 'references', 'aircraft_overrides.json')
    return {'types': [*py, SCRIPT, '--only', *codes, '--overrides', overrides, '--db', db, '--out', db, *libs, *net],
            'apd': [*py, SCRIPT, '--apd', *codes, '--db', db, '--out', db, '--perf-out', perf, *libs],
            'simbrief': [*py, SCRIPT, '--simbrief', '--perf-out', perf, *net]}


def _steps(job, args, ctx, offline):
    """fetch (offline faux) dans des copies jetées, build (offline vrai) sur la base du poste ; mêmes étapes, même vue."""
    if not os.path.isfile(SCRIPT):
        return {'ok': False, 'reason': 'no-script', 'message': 'AircraftDB/update_aircraft_db.py absent de cette installation'}
    codes = args['codes'] or fleet_codes(ctx['data'])
    if not codes:
        return {'ok': False, 'reason': 'no-codes', 'message': 'no codes given and no fleet to read them from'}
    view, failed, done = _View(job), [], []
    with tempfile.TemporaryDirectory(prefix='sog-aircraft-') as td:
        if offline:  # build : la base du poste elle-même
            db, perf = os.path.join(ADB, OUTPUTS[0]), os.path.join(ADB, OUTPUTS[1])
        else:  # fetch : des copies, jetées à la fin ; seuls les caches du script restent
            db, perf = os.path.join(td, OUTPUTS[0]), os.path.join(td, OUTPUTS[1])
            for src, dst in ((os.path.join(ADB, OUTPUTS[0]), db), (os.path.join(ADB, OUTPUTS[1]), perf)):
                if os.path.isfile(src):
                    shutil.copyfile(src, dst)
        cmds = _commands(codes, db, perf, offline, ctx['data'])
        for n, s in enumerate(STEPS):
            if job.cancelled():
                break
            job.step(s, n, len(STEPS), 'steps')
            view.set(s, state='running')
            code = _run(job, cmds[s])
            if code is None:
                view.set(s, state='cancelled')
                break
            if code:
                view.set(s, state='failed', error=f'exit-{code}')
                failed.append({'item': s, 'error': f'exit-{code}'})
            else:
                view.set(s, state='done')
                done.append(s)
        job.step('', len(done) + len(failed), len(STEPS), 'steps')
    reason = 'cancelled' if job.cancelled() else 'failed' if failed and not done else 'partial' if failed else None
    res = {'ok': reason is None, 'codes': codes, 'steps': done, 'failed': failed, 'commit': None}
    if reason:
        res['reason'] = reason
    return res


def fetch(job, args, ctx):
    """Verbe aircraft/fetch (voir l'en-tête du module)."""
    return _steps(job, args, ctx, offline=False)


def build(job, args, ctx):
    """Verbe aircraft/build (voir l'en-tête du module)."""
    res = _steps(job, args, ctx, offline=True)
    fn = ctx.get('aircraft_publish')
    if not res.get('steps') or res.get('reason') == 'cancelled':
        return res
    if _db_codes(os.path.join(ADB, OUTPUTS[0]), aliases_too=False) == set():  # jamais « construction finie » pour une base lue SANS type (rien de téléchargé)
        return {**res, 'ok': False, 'reason': 'no-types'}
    if callable(fn):
        r = fn(job.author, True, local=True) or {}  # le lanceur décide : sans dépôt il pose la base là où l'application la lit, avec un dépôt rien
        if not r.get('ok'):
            job.log(str(r.get('message') or '')[:300])
            res.update(ok=False, reason='partial', failed=res['failed'] + [{'item': 'publish', 'error': 'not-laid'}])
    return res


def _tracked(ctx, rels):
    """Chemins (relatifs au dossier de la suite) suivis par git : jamais retirés par une purge."""
    git = ctx.get('git_cmd')
    if not git:
        return set()
    p = subprocess.run(git('-C', ROOT, 'ls-files', '-z', '--', *rels), capture_output=True, env=regen_jobs.git_child_env(), timeout=60)
    if p.returncode:
        raise RuntimeError('git ls-files failed')
    return {x for x in p.stdout.decode('utf-8', 'replace').split('\0') if x}


def purge(job, args, ctx):
    """Verbe aircraft/purge : les caches du script (dry : ce qui partirait), jamais un fichier suivi ni la base."""
    dry, files, size, kept, removed = args['dry'], 0, 0, 0, []
    cands, refused = [], 0
    base = os.path.realpath(ADB)
    for c in CACHES:  # chaque chemin résolu sous AircraftDB/ (regen_jobs.inside : un lien ou une jonction vers ailleurs est refusé)
        full = os.path.join(ADB, c)
        if not os.path.lexists(full):
            continue
        if not regen_jobs.inside(full, base):
            refused += 1
        elif os.path.isfile(full):
            cands.append(full)
        elif os.path.isdir(full):
            fs, bad = regen_jobs.files_under(full, base)
            cands += fs
            refused += bad
    rels = [os.path.relpath(f, ROOT).replace(os.sep, '/') for f in cands]
    try:
        tracked = _tracked(ctx, rels) if rels else set()
    except (OSError, RuntimeError, subprocess.SubprocessError):  # on ne devine pas ce qui est suivi : rien n'est retiré
        return {'ok': False, 'reason': 'failed', 'message': 'git ls-files failed: nothing removed', 'removed': {}, 'warnings': []}
    job.step('purge', 0, len(cands), 'files')
    for n, (full, rel) in enumerate(zip(cands, rels)):
        if job.cancelled():
            break
        if rel in tracked:
            kept += 1
            continue
        if not regen_jobs.inside(full, base):  # revérifié juste avant le retrait
            refused += 1
            continue
        try:
            nb = os.lstat(full).st_size
            if not dry:
                os.remove(full)
        except OSError as e:
            job.log(f'{rel} non retiré ({e.__class__.__name__})')
            continue
        files += 1
        size += nb
        removed.append(rel)
        job.step('purge', n + 1, len(cands), 'files')
    top = os.path.join(ADB, CACHES[1])
    if not dry and not job.cancelled() and os.path.isdir(top) and regen_jobs.inside(top, base):
        regen_jobs.prune_empty(top, base)  # les dossiers vidés ; jamais au travers d'une jonction
    job.log(f"{'à retirer' if dry else 'retiré'} : {files} fichier(s), {size // 1024} Ko" + (f', {kept} suivi(s) par git gardé(s)' if kept else ''))
    res = {'ok': not job.cancelled(), 'dry': dry, 'removed': {'files': files, 'bytes': size},
           'warnings': ([{'code': 'kept-tracked', 'count': kept}] if kept else []) + ([{'code': 'unsafe-path', 'count': refused}] if refused else [])}
    if job.cancelled():
        res['reason'] = 'cancelled'
    return res


def publish(job, args, ctx):
    """Verbe aircraft/publish : dry, le plan { remove, copy } ; sinon la publication dans le dépôt des données, commit au nom de l'auteur, synchronisation."""
    fn = ctx.get('aircraft_publish')
    if not callable(fn):
        return {'ok': False, 'reason': 'unsupported', 'message': 'this launcher cannot publish the aircraft base'}
    if not args['dry'] and not job.author:
        return {'ok': False, 'reason': 'no-author', 'message': 'a trigram is needed to commit'}
    if not args['dry'] and regen_jobs.merge_pending(ctx):  # rien n'est écrit dans data/ tant qu'une fusion y attend
        return {'ok': False, 'reason': 'merge-pending', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing written; "Synchronise" settles it'}
    job.step('publish', 0, 1, 'steps')
    r = fn(job.author, not args['dry']) or {}
    job.step('publish', 1, 1, 'steps')
    res = {'ok': bool(r.get('ok')), 'dry': args['dry'], 'remove': r.get('remove') or [], 'copy': r.get('copy') or [],
           'message': str(r.get('message') or '')[:300]}
    if not res['ok']:
        res['reason'] = 'failed'
    return res


MAX_DB_BYTES = 5_000_000      # octets : une base plus grosse n'est pas lue (SOG-0119 : l'état ne lit que ce qu'il peut borner)


def _db_codes(path, aliases_too=True):
    """Les types que porte aircraft_db.js (`window.AIRCRAFT_DB = { … };` : les clés, et celles de `__aliases`) : un ensemble ; None si le fichier manque, est trop gros ou illisible."""
    try:
        if os.path.getsize(path) > MAX_DB_BYTES:
            return None
        with open(path, encoding='utf-8') as f:
            text = f.read()
        doc, _ = json.JSONDecoder().raw_decode(text[text.index('{'):])
    except (OSError, ValueError):
        return None
    if not isinstance(doc, dict):
        return None
    aliases = doc.get('__aliases') if aliases_too else None
    return {k for k in doc if isinstance(k, str) and not k.startswith('__')} | ({k for k in aliases if isinstance(k, str)} if isinstance(aliases, dict) else set())


def _sha(path):
    import hashlib
    try:
        if os.path.getsize(path) > MAX_DB_BYTES * 4:
            return None
        with open(path, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def status(job, args, ctx):
    """Verbe aircraft/status (SOG-0119) : LECTURE SEULE (ni réseau, ni écriture, aucun sous-processus). Rend { ok, state: 'up-to-date' | 'stale' | 'missing', reasons: [{ code }],
    files: { db, perf: { state: 'present' | 'missing', bytes, at } }, cached (les caches du poste : 'present' | 'missing'), fleet: { codes, inDb, missing: [≤ 20 codes] }, published:
    'same' | 'differs' | 'absent' } ; la base n'a pas de cycle : à jour = ses deux fichiers sont là et portent chaque type de la flotte de la compagnie ; codes : 'no-db' (un des deux
    fichiers manque ou le premier est illisible), 'fleet-types-missing' ({ count }). `published` dit si les deux fichiers du dépôt des données (data/AircraftDB/) sont ceux du poste : une
    information pour « Publier », pas un état de la base."""
    import time
    data = ctx['data']
    files = {}
    for key, name in (('db', OUTPUTS[0]), ('perf', OUTPUTS[1])):
        p = os.path.join(ADB, name)
        try:
            st = os.stat(p)
            files[key] = {'state': 'present', 'bytes': st.st_size, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(st.st_mtime))}
        except OSError:
            files[key] = {'state': 'missing', 'bytes': 0, 'at': None}
    codes = _db_codes(os.path.join(ADB, OUTPUTS[0])) if files['db']['state'] == 'present' else None
    fleet = fleet_codes(data)
    missing = sorted(c for c in fleet if codes is None or c not in codes)
    reasons = []
    if codes is None or files['perf']['state'] != 'present':
        state, reasons = 'missing', [{'code': 'no-db'}]
    elif missing:
        state, reasons = 'stale', [{'code': 'fleet-types-missing', 'count': len(missing)}]
    else:
        state = 'up-to-date'
    pub = [(_sha(os.path.join(ADB, n)), _sha(os.path.join(data, 'AircraftDB', n))) for n in OUTPUTS]
    published = 'absent' if any(b is None for _, b in pub) else 'same' if all(a == b for a, b in pub) else 'differs'
    cached = 'present' if any(os.path.exists(os.path.join(ADB, c)) for c in CACHES) else 'missing'
    return {'ok': True, 'state': state, 'reasons': reasons, 'files': files, 'cached': cached,
            'fleet': {'codes': len(fleet), 'inDb': len(fleet) - len(missing), 'missing': missing[:20]}, 'published': published}


VERBS = {
    ('aircraft', 'fetch'): (fetch, check_codes),
    ('aircraft', 'build'): (build, check_codes),
    ('aircraft', 'purge'): (purge, check_dry),
    ('aircraft', 'publish'): (publish, check_dry),
    ('aircraft', 'status'): (status, lambda a: {} if a == {} else None),
}
