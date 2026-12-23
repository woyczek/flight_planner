"""Le jeu « weather » du lanceur : le synoptique mondial de l'Atmosphère (GFS de la NOAA) lu et publié sur le poste (SOG-0138) — chargé par regen_jobs.load_verbs().

La carte « monde » du module Atmosphère lit des pages publiées par tools/build_world_weather.py (un index, deux fichiers par échéance, 25 échéances de 3 h jusqu'à +72 h). Ces pages sont faites au déploiement du site (workflow pages.yml) ;
sur le poste, rien ne lançait l'outil : pas de carte. Un travail le lance.

Un verbe, `weather/world` { action?: 'build' (par défaut) | 'status' } :
  · `status` : { ok, exists, run, built, step, times: [première, dernière échéance], steps, files, bytes, age, last?, started? } — ce que la publication du poste contient (jamais d'appel réseau) ; `started` : l'heure (secondes) du dernier départ compté pour l'attente minimale de dix minutes (MIN_GAP), pour que la page dise l'heure d'une nouvelle demande sans tenter un départ refusé (SOG-0666) ; `auto` : la tenue à jour par le lanceur (tools/weather_keep.py) { next, due, fails, last_start?, reason? } ;
  · `build` : exécute tools/build_world_weather.py (bibliothèque standard ; NOMADS de la NOAA, GFS 1°, sans clé ni quota) vers un dossier de travail, CONTRÔLE ce qu'il a écrit (un index de schéma 1, des fichiers nommés par lui seul, taille et nombre bornés), puis le
    met en place d'un coup dans data/weather/world/ (SOG-0138 : data/local/ n'est servi à personne, hidden() du lanceur ; data/weather/ l'est, et n'est ni dans l'arbre du lanceur, FRAME_SKIP, ni dans git : `weather/` dans data/.gitignore et dans .git/info/exclude, posés ici s'ils manquent ; une publication de plusieurs Mo toutes les six heures n'a rien à faire dans l'historique). L'ancienne publication de data/local/weather/world/ est déplacée une fois, pas reconstruite. La publication d'avant sert de reprise
    (`--keep file://…`) : même run de GFS → rien n'est redemandé à la NOAA. Rend { ok, kept, run, built, times, steps, files, bytes, seconds, reason?, message? } ; reason : 'no-run' (aucun run publié / NOAA injoignable : l'ancienne publication reste), 'invalid' (le dossier produit n'est pas conforme : rien n'est remplacé), 'timeout', 'cancelled', 'failed'.
Rien n'est lu hors de la NOAA ; aucun chemin, aucune adresse ne vient de la page. Un départ par dix minutes au plus (MIN_GAP), compté pour les travaux qui ont lu la NOAA : un échec avant toute lecture rend `reached: False`, le délai n'en tient pas compte."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (le socle : inside, child_env)
import state_roots  # noqa: E402  (le bytecode d'un enfant `-I` va où va celui du lanceur : child_flags)
import weather_keep  # noqa: E402  (SOG-0525 (3) : la tenue à jour par le lanceur ; l'état s'en lit ici)
import low_priority  # noqa: E402  (la priorité BASSE des sous-processus lourds, décidée en un seul endroit : SOG-0437)

SCRIPT = os.path.join(TOOLS, 'build_world_weather.py')
DEST = ('weather', 'world')
WORK = ('local', 'weather_work')   # SOG-0429 : les échéances déjà lues d'une construction interrompue (data/local/ : jamais servi, jamais synchronisé) ; l'outil y garde run-<run>-<pas>/
WORK_NAME = re.compile(r'run-(\d{9,11})-(\d{1,2})\Z')
STALE_TEMP = 120                   # un dossier de travail `.world-*` plus vieux que cela (secondes) est celui d'un arrêt brutal : retiré
LEGACY = ('local', 'weather', 'world')      # là où les premières versions l'écrivaient (jamais servi par le lanceur)
TIMEOUT = 900                      # secondes pour toute la lecture (le serveur de la NOAA répond par échéance)
MAX_FILES = 2 * 25 + 1             # un index, deux fichiers par échéance, 25 échéances
MAX_BYTES = 40 * 1024 * 1024       # la publication fait quelques Mo : au-delà, refusée
FILE = re.compile(r'^(?:index|\d{4}-\d{2}-\d{2}T\d{2}(?:-alt)?)\.json\Z', re.A)
MIN_GAP = {('weather', 'world'): 600}
NOAA_HOST = 'nomads.ncep.noaa.gov'      # l'hôte de la lecture (tools/build_world_weather.py FILTER) : une constante de la suite, que l'écran peut dire (sa table fermée) ; jamais un mot de la sortie de l'outil
HTTP_RE = re.compile(r'\bHTTP(?: Error)? (\d{3})\b')


def check(a):
    """Contrôle d'arguments (→ 400 si None) : { action?: 'build' | 'status' } et rien d'autre."""
    if not isinstance(a, dict) or not set(a) <= {'action'} or a.get('action', 'build') not in ('build', 'status'):
        return None
    return {'action': a.get('action', 'build')}


def _read_index(folder):
    try:
        with open(os.path.join(folder, 'index.json'), encoding='utf-8') as f:
            idx = json.load(f)
    except (OSError, ValueError):
        return None
    ok = (isinstance(idx, dict) and idx.get('schema') == 1 and idx.get('model') == 'gfs' and isinstance(idx.get('times'), list) and idx['times'] and len(idx['times']) <= 25
          and all(isinstance(t, int) and not isinstance(t, bool) for t in idx['times']) and isinstance(idx.get('files'), list) and len(idx['files']) == len(idx['times']))
    return idx if ok else None


def _summary(folder):
    """{ exists, run, built, step, times, steps, files, bytes, age } de la publication d'un dossier (l'index lu comme une entrée non fiable), ou { exists: False }."""
    idx = _read_index(folder)
    if not idx:
        return {'exists': False}
    files = [n for n in os.listdir(folder) if FILE.match(n)]
    size = 0
    for n in files:
        try:
            size += os.path.getsize(os.path.join(folder, n))
        except OSError:
            pass
    iso = lambda t: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t)) if isinstance(t, int) and not isinstance(t, bool) else None
    return {'exists': True, 'run': iso(idx.get('run')), 'built': iso(idx.get('built')), 'step': idx.get('step') if isinstance(idx.get('step'), int) else None, 'times': [iso(idx['times'][0]), iso(idx['times'][-1])],
            'steps': len(idx['times']), 'files': len(files), 'bytes': size, 'age': max(0, int(time.time()) - idx['built']) if isinstance(idx.get('built'), int) else None}


def _valid(folder):
    """Le dossier produit par l'outil est-il conforme ? Un index de schéma 1 ; des fichiers de noms connus seulement (ni sous-dossier, ni lien) ; ceux que l'index nomme y sont tous ; nombre et taille bornés."""
    idx = _read_index(folder)
    if not idx:
        return False
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return False
    if len(entries) > MAX_FILES or any(not FILE.match(e.name) or e.is_symlink() or not e.is_file(follow_symlinks=False) for e in entries):
        return False
    names = {e.name for e in entries}
    named = [*idx['files'], *(idx.get('altFiles') or [])]
    return all(isinstance(n, str) and n in names for n in named) and sum(e.stat().st_size for e in entries) <= MAX_BYTES


RESUME = re.compile(r'^@reprise (\d{1,3})/(\d{1,3})\s*$')      # la ligne de reprise de l'outil (SOG-0429) : des échéances déjà là n'ont pas été relues
PROGRESS = re.compile(r'^@etape (\d{1,3})/(\d{1,3})\s*$')      # la ligne d'avancement de tools/build_world_weather.py (une par échéance lue)


def _read_lines(proc, job, lines, seen=None, resumed=None):
    """Lit la sortie de l'outil ligne à ligne : « @etape k/n » devient l'avancement du travail (et `seen` en garde la trace : la NOAA a été lue), le reste est gardé (les dernières lignes servent de message)."""
    for line in proc.stdout:
        m = PROGRESS.match(line)
        if m:
            if seen is not None:
                seen.append(1)
            job.step('synoptique monde : échéance %s sur %s' % m.groups(), int(m.group(1)), int(m.group(2)), 'étapes')
        elif line.strip():
            r = RESUME.match(line)
            if r:
                if resumed is not None:
                    resumed.append((int(r.group(1)), int(r.group(2))))
                job.log('reprise : %s échéances sur %s déjà là' % r.groups())      # dite tout de suite (la page la montre pendant la marche, en sa langue), pas seulement à la fin
                continue
            lines.append(line.strip())
            del lines[:-50]


def _plain(path):
    """Un vrai dossier : ni lien, ni jonction ni point d'analyse (sous Python < 3.12 os.path.islink ne voit pas une jonction Windows)."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return not os.path.islink(path) and not (hasattr(os.path, 'isjunction') and os.path.isjunction(path)) and not getattr(st, 'st_file_attributes', 0) & 0x400 and os.path.isdir(path)


def _partial(data):
    """Ce qu'une construction interrompue a gardé (les NOMS seulement, rien n'est ouvert) : { run (s), have (échéances dont les deux fichiers sont là), of } du dossier de travail le plus fourni, ou None."""
    root = os.path.join(data, *WORK)
    best = None
    try:
        for e in os.scandir(root):
            m = WORK_NAME.fullmatch(e.name)
            if not m or not _plain(e.path):
                continue
            names = {n for n in os.listdir(e.path) if FILE.match(n)}
            have = sum(1 for n in names if not n.endswith('-alt.json') and n != 'index.json' and n.replace('.json', '-alt.json') in names)
            if have and (best is None or have > best['have']):
                best = {'run': int(m.group(1)), 'have': min(have, 25), 'of': 25}
    except OSError:
        return None
    return best


def _clean_stale(parent):
    """Les dossiers `.world-*` que les versions d'avant (ou un arrêt brutal) ont laissés à côté de la publication sont retirés : jamais un dossier laissé."""
    try:
        for e in os.scandir(parent):
            if e.name.startswith('.world-') and _plain(e.path) and time.time() - e.stat().st_mtime > STALE_TEMP:
                shutil.rmtree(e.path, ignore_errors=True)
    except OSError:
        pass


IGNORED = ('weather', 'weather/', '/weather', '/weather/')


def _ignore(data):
    """`weather/` dans data/.gitignore (le dépôt des données est celui de l'utilisateur : une ligne ajoutée, jamais commitée ici) et dans .git/info/exclude (ignoré tout de suite, sans rien à commiter). 'added' si .gitignore a changé (une ligne reste à commiter), 'present', ou 'none' (pas un dépôt)."""
    gi, git = os.path.join(data, '.gitignore'), os.path.join(data, '.git')
    if not (os.path.exists(git) or os.path.isfile(gi)):
        return 'none'
    state = 'present'
    try:
        with open(gi, 'r', encoding='utf-8', newline='') as f:
            text = f.read()
    except OSError:
        text = ''
    if not any(line.strip() in IGNORED for line in text.splitlines()):
        eol = '\r\n' if '\r\n' in text else '\n'
        add = ('' if not text or text.endswith('\n') else eol) + '# Synoptique monde (GFS) construit sur le poste (travail weather/world) : jamais synchronisé ni publié' + eol + 'weather/' + eol
        try:
            with open(gi, 'a', encoding='utf-8', newline='') as f:
                f.write(add)
            state = 'added'
        except OSError:
            state = 'none'
    if os.path.isdir(git):
        ex = os.path.join(git, 'info', 'exclude')
        try:
            try:
                with open(ex, 'r', encoding='utf-8') as f:
                    cur = f.read()
            except OSError:
                cur = ''
            if not any(line.strip() in IGNORED for line in cur.splitlines()):
                os.makedirs(os.path.dirname(ex), exist_ok=True)
                with open(ex, 'a', encoding='utf-8', newline='\n') as f:
                    f.write(('' if not cur or cur.endswith('\n') else '\n') + 'weather/\n')
        except OSError:
            pass
    return state


def _migrate(data):
    """La publication d'avant (data/local/weather/world/, que le lanceur ne sert pas) est déplacée une fois vers data/weather/world/ : pas reconstruite. Si la nouvelle existe déjà, l'ancienne (conforme, de nos noms) est retirée. True si déplacée."""
    old, new = os.path.join(data, *LEGACY), os.path.join(data, *DEST)
    if not os.path.isdir(old) or os.path.islink(old):
        return False
    moved = False
    try:
        if not os.path.exists(new):
            if not _valid(old):
                return False
            os.makedirs(os.path.dirname(new), exist_ok=True)
            os.replace(old, new)
            moved = True
        elif _valid(old):
            shutil.rmtree(old, ignore_errors=True)
        for d in (os.path.dirname(old), os.path.dirname(os.path.dirname(old))):
            try:
                os.rmdir(d)          # data/local/weather, puis data/local s'ils sont vides (jamais autrement)
            except OSError:
                break
    except OSError:
        return moved
    return moved


def _last(data):
    """SOG-0525 : le dernier résultat d'une construction (le journal du lanceur, data/local/last_results.json) : { ended, ok, reason, message } borné, ou None ; une entrée illisible ou d'une autre forme : rien."""
    try:
        with open(os.path.join(str(data), 'local', 'last_results.json'), encoding='utf-8') as f:
            r = json.load(f).get('weather/world')
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(r, dict):
        return None
    ended, ok, reason, http, host = r.get('ended'), r.get('ok'), r.get('reason'), r.get('http'), r.get('host')
    return {'ended': ended if isinstance(ended, int) and not isinstance(ended, bool) and 0 < ended < 4e9 else None,
            'ok': ok if isinstance(ok, bool) else None,
            'reason': reason[:30] if isinstance(reason, str) and re.fullmatch(r'[\w-]{1,30}', reason) else None,
            'http': http if isinstance(http, int) and not isinstance(http, bool) and 100 <= http <= 599 else None,
            'host': NOAA_HOST if host == NOAA_HOST else None}      # ALPHA 7 : ni sortie d'outil ni texte d'exception, le motif fermé, le statut (un nombre) et l'hôte de la table fermée


def _failed(job, reason, said, t0, seen):
    """La fin d'une lecture ratée (ALPHA 7, l'ergonome, 23 déc. 2026) : le motif FERMÉ (`reason`), le code HTTP (`http`) quand la sortie de l'outil en dit un (un nombre), l'hôte de la NOAA (constante) ; la sortie de l'outil, qui peut porter un chemin du poste ou un texte d'exception, va TOUTE à la console du lanceur et n'est plus dans la réponse."""
    if said:
        job.detail(said)
    m = HTTP_RE.search(said or '')
    return {'ok': False, 'reason': reason, **({'http': int(m.group(1))} if m else {}), 'host': NOAA_HOST, 'seconds': round(time.time() - t0, 1), **({} if seen else {'reached': False})}


def _run(job, args, ctx):
    data = ctx['data']
    dest = os.path.join(data, *DEST)
    moved = _migrate(data)
    if args['action'] == 'status':
        part = _partial(data)
        last = _last(data)
        gap = ctx.get('gap_started')
        started = gap(('weather', 'world')) if callable(gap) else None
        return {'ok': True, **_summary(dest), **({'migrated': True} if moved else {}), **({'partial': part} if part else {}), **({'last': last} if last else {}), 
                **({'started': int(started)} if isinstance(started, (int, float)) and 0 < started < 4e9 else {})}
    base = os.path.realpath(data)
    parent = os.path.dirname(dest)
    if not regen_jobs.inside(parent, base):
        return {'ok': False, 'reason': 'failed', 'reached': False}
    os.makedirs(parent, exist_ok=True)
    _clean_stale(parent)
    work_root = os.path.join(data, *WORK)
    # le dossier gardé : data/local ET data/local/weather_work, vrais dossiers (ni lien ni jonction) dont le chemin réel reste sous data/ (absents : l'outil les crée) — sinon la construction se fait sans reprise
    keep_work = all(not os.path.lexists(x) or _plain(x) for x in (os.path.dirname(work_root), work_root)) and regen_jobs.inside(os.path.dirname(work_root), base) and regen_jobs.inside(work_root, base)
    ignored = _ignore(data)
    t0 = time.time()
    work = tempfile.mkdtemp(prefix='.world-', dir=parent)
    out = os.path.join(work, 'world')
    cmd = [sys.executable, '-I', *state_roots.child_flags(), ctx.get('script') or SCRIPT, out]           # ctx['script'] : crochet des essais (jamais posé par le lanceur), un faux outil
    if _read_index(dest):
        cmd += ['--keep', 'file:///' + dest.replace('\\', '/').lstrip('/') + '/']
    if keep_work:
        cmd += ['--work', work_root]      # SOG-0429 : chaque échéance lue est gardée dès qu'elle l'est ; la construction suivante du même run la reprend      # la publication d'avant : même run de GFS → rien n'est redemandé à la NOAA
    job.step('synoptique monde : lecture de GFS (NOAA)', 0, 1, 'étapes')
    try:
        proc = job.track(subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=regen_jobs.child_env(), cwd=work, **low_priority.popen_args()))      # déclaré : un travail libéré (SOG-0245) l'arrête ; priorité BASSE (SOG-0437)
        lines, seen, resumed, end = [], [], [], t0 + ctx.get('timeout', TIMEOUT)
        reader = threading.Thread(target=_read_lines, args=(proc, job, lines, seen, resumed), daemon=True)      # l'avancement (« @etape k/n », une ligne par échéance) monte au fur et à mesure ; lire la sortie en continu évite aussi qu'un tube plein ne fige l'outil
        reader.start()
        while proc.poll() is None:
            if job.cancelled() or time.time() > end:
                proc.kill()
                proc.wait()
                return {'ok': False, 'reason': 'cancelled' if job.cancelled() else 'timeout', 'seconds': round(time.time() - t0, 1), **({} if seen else {'reached': False})}
            time.sleep(0.3)
        reader.join(5)
        lines = lines[-6:]
        for line in lines:
            job.log(line[:300])
        said = ' '.join(lines)
        if proc.returncode != 0:
            return _failed(job, 'failed', said, t0, seen)      # sorti en erreur sans avoir lu une échéance : la NOAA n'a pas été lue, le délai ne compte pas
        if not os.path.isdir(out):
            return _failed(job, 'no-run', said, t0, seen)      # aucune publication écrite : l'ancienne reste ; le départ n'est rendu que si aucune échéance n'a été lue (sondes légères) : sinon la NOAA a été lue, l'attente tient
        if not _valid(out):
            return {'ok': False, 'reason': 'invalid', 'seconds': round(time.time() - t0, 1), **({} if seen else {'reached': False})}
        old = dest + '.old'
        shutil.rmtree(old, ignore_errors=True)
        if os.path.isdir(dest):
            os.replace(dest, old)
        os.replace(out, dest)
        shutil.rmtree(old, ignore_errors=True)
        if keep_work:
            shutil.rmtree(work_root, ignore_errors=True)      # publiée : ce qui était gardé n'a plus d'objet
        return {'ok': True, 'kept': any('publication reprise' in x for x in lines), **({'resumed': resumed[0][0], 'of': resumed[0][1]} if resumed else {}), **_summary(dest), 'gitignore': ignored, **({'migrated': True} if moved else {}), 'seconds': round(time.time() - t0, 1)}
    except OSError as e:
        job.detail(str(e)[:200])      # ALPHA 7 : le texte d'une exception va à la console du lanceur, jamais à la réponse
        return {'ok': False, 'reason': 'failed', 'seconds': round(time.time() - t0, 1), 'reached': False}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def run(job, args, ctx):
    """Le travail : `status` (jamais d'appel réseau) ou `build`. 24 déc. 2026 (la météo À LA DEMANDE, tools/weather_keep.py) : une construction ne part que s'il existe une édition de GFS plus récente que la copie du poste, sinon AUCUNE requête (le résultat `kept` existant,
    `reached: False` : le délai n'est pas armé) ; un départ RÉEL (le geste ou la demande d'un écran) est écrit dans la borne de 6 h (`note_start`) et son issue aussi (`note_end`) ; le geste ne remet jamais la borne à zéro."""
    if args.get('action') == 'status':
        return _run(job, args, ctx)
    data = ctx['data']
    now = int((ctx.get('weather_clock') or time.time)())
    if not weather_keep.due(now, weather_keep.published_run(data)):
        return {'ok': True, 'kept': True, 'reached': False, **_summary(os.path.join(data, *DEST))}
    weather_keep.note_start(data, now)
    res = _run(job, args, ctx)
    try:
        weather_keep.note_end(data, res, int((ctx.get('weather_clock') or time.time)()), weather_keep.published_run(data))
    except Exception:
        pass      # le compte ne fait jamais échouer la lecture
    return res


VERBS = {('weather', 'world'): (run, check)}
