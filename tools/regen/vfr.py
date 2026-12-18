"""Le jeu « vfr » du lanceur : les points VFR des cartes VAC de la France (V3 § 10.34 A1, module Données) — chargé par regen_jobs.load_verbs().

Trois verbes, au contrat de base/* (frame/INTEGRATION.md § 15, modules/data/SPEC.md § 5.5), un seul élément : le cycle AIRAC (« AAAA-MM-JJ »,
celui en vigueur par défaut, calendrier de 28 jours) :
  · `vfr/fetch` { cycle, icaos? } : les cartes VAC du cycle (atlas VFR du disque eAIP du SIA, adresse calculée ici : proc_sia.vac_url, jamais
    prise de la page) dans le cache du poste, data/local/vac/<cycle>/AD-2.<OACI>.pdf (local/ : jamais versionné) ; les terrains : ceux de la base
    SIA du poste pour ce cycle (sia/base/fr/<cycle>/aerodromes.json, codes LF…), ou la liste donnée ; une carte déjà en cache n'est pas
    redemandée (un cycle ne change pas) ; une carte absente (404) n'est pas un échec ; aucune carte du cycle : « not-published » (le SIA ne le
    publie pas encore) ; une pause entre deux demandes, MIN_GAP 30 s entre deux départs ;
  · `vfr/build` { cycle } : la compilation de tools/report-vfr (vfr_core.compile_corpus : points, séquences, consignes, interprétations
    persistantes) sur ce cache, le contrôle strict de tools/vfr_import.py, l'écriture de sia/vfr/ et UN commit (regen_jobs.commit_outputs, au
    nom de l'auteur) — ce que faisait la route V2 vfr-import, à partir du cache et non d'un fichier choisi dans la page ; pypdf absent :
    « no-pypdf » ; une erreur de compilation ou de contrôle : rien n'est écrit ; chaque carte est lue par le sous-processus BORNÉ de tools/pdf_guard
    (jamais par pypdf dans ce processus : SOG-0427) et le journal dit UNE ligne : « n documents lus ; dans m des polices n'ont pas pu être décodées entièrement — contournement appliqué » ;
  · `vfr/purge` { cycle?, dry } : le cache (les cartes et leur texte extrait) de ce cycle, ou de tous ; le plan d'abord (dry) ; jamais sia/vfr/
    ni un fichier suivi.
Vue : job.data['cycles'] = { <cycle>: { state, done, total, error? } } ; résultats : fetch { ok, cycle, fetched, unchanged, notPublished,
failed: [{ item, error }], remaining (les cartes encore à prendre), reason? }, build { ok, cycle, summary, commit, warning?, failed, complete, expected, missing (SOG-0191 : faux = un cache incomplet, les terrains déjà publiés qu'il ne couvre pas sont gardés), reason? }, purge { ok, dry, removed: { files, bytes },
warnings, reason? }."""
import json
import os
import re
import shutil
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import aero_cycles  # noqa: E402  (la seule fonction du cycle AIRAC en vigueur : airac_start)
import regen_jobs  # noqa: E402  (le socle : commit_outputs)

REPORT_VFR = os.path.join(TOOLS, 'report-vfr')
CYCLE = re.compile(r'\d{4}-\d{2}-\d{2}')
ICAO = re.compile(r'LF[A-Z0-9]{2}')
MAX_ICAOS = 800
ARRIVALS_MAX = MAX_ICAOS      # SOG-0953 : un travail et un commit par arrivée (un clic : un terrain ; un téléchargement : tous les terrains arrivés), jamais plus que le contrôle des arguments n'en accepte
CHUNK = 25      # SOG-0953 : la compilation d'une arrivée va par paquets de 25 terrains (un paquet de lecture de pdf_guard) ; entre deux paquets le travail lit la cession ; rien n'est écrit avant la fin
_COMPILED = {}      # SOG-0953 : { (cycle, OACI) : (file_stamp, terrain compilé) } ce qu'une compilation cédée a déjà fait : la reprise ne refait que le reste ; vidé à l'écriture (borné : ARRIVALS_MAX × 2)
_SERIES = {'snap': {}, 'codes': set()}      # SOG-0953 : la série en cours : ce que les travaux automatiques ont ÉCRIT sans l'enregistrer { chemin relatif : octets d'AVANT (le premier vu) | None } et leurs terrains ; UN commit quand la file des arrivées se vide
_JOBS = {}      # id(ctx) → les travaux du lanceur qui l'a posé (after_job) : le verbe sait ainsi lire la file pour savoir s'il est le dernier de la série
PAUSE = 0.3  # s entre deux demandes au SIA
MIN_GAP = {('vfr', 'fetch'): 30}


def cycle_in_force():
    """Cycle AIRAC en vigueur (date de début) : aero_cycles.airac_start, la seule fonction du cycle (SOG-0863, D13 : ce fichier prenait la date LOCALE, les cartes la date UTC)."""
    return aero_cycles.airac_start()


def _cycle(a):
    c = a.get('cycle') or cycle_in_force()
    return c if isinstance(c, str) and CYCLE.fullmatch(c) else None


def check_fetch(a):
    """{ cycle, icaos }" ; None si le cycle ou un code n'en est pas un (rien de deviné)."""
    c, icaos = _cycle(a), a.get('icaos', [])
    if not c or not isinstance(icaos, list) or len(icaos) > MAX_ICAOS or not all(isinstance(x, str) and ICAO.fullmatch(x) for x in icaos):
        return None
    return {'cycle': c, 'icaos': sorted(set(icaos))}


def check_build(a):
    """{ cycle } (le cache entier), ou { cycle, icaos } (SOG-0953 : les points de CES terrains seulement, triés, une fois chacun) ; None si le cycle ou un code n'en est pas un, ou une liste vide (rien de deviné)."""
    c, icaos = _cycle(a), a.get('icaos')
    if not c:
        return None
    if icaos is None:
        return {'cycle': c}
    if not isinstance(icaos, list) or not icaos or len(icaos) > MAX_ICAOS or not all(isinstance(x, str) and ICAO.fullmatch(x) for x in icaos):
        return None
    return {'cycle': c, 'icaos': sorted(set(icaos))}


def check_purge(a):
    c = a.get('cycle')
    if c is not None and not (isinstance(c, str) and CYCLE.fullmatch(c)):
        return None
    return {'cycle': c, 'dry': a.get('dry', True) is not False}


def cache_dir(data, cycle):
    return os.path.join(data, 'local', 'vac', cycle)


def text_dir(data, cycle):
    return os.path.join(data, 'local', 'vac-text', cycle)


MAX_BASE_BYTES = 20_000_000      # SOG-0841 : la base des terrains de la France (sia/base/fr/<cycle>/aerodromes.json), même borne que MAX_INDEX de proc.py
MAX_STATE_BYTES = 1_048_576      # SOG-0841 : _state.json du cache d'un cycle


def base_icaos(data, cycle):
    """Les codes LF… des terrains de la base SIA du poste pour ce cycle ; [] sans elle (ou si le fichier dépasse MAX_BASE_BYTES, 20 Mio : SOG-0841, échec fermé — vfr/status dit alors « no-base »)."""
    try:
        path = os.path.join(data, 'sia', 'base', 'fr', cycle, 'aerodromes.json')
        if os.path.getsize(path) > MAX_BASE_BYTES:
            return []
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return []
    rows = doc.get('data') if isinstance(doc, dict) else None
    return sorted({r.get('icao') for r in rows or [] if isinstance(r, dict) and isinstance(r.get('icao'), str) and ICAO.fullmatch(r['icao'])})


STATE = '_state.json'  # dans le cache du cycle : { cycle, expected, absent: [OACI non publiés], done, cancelled, at } (SOG-0191 ; done et cancelled : SOG-0951)


def _state_doc(data, cycle):
    """L'état écrit pour CE cycle (un objet), ou None : sans fichier, plus de 1 Mio (SOG-0841, échec fermé), illisible ou d'un autre cycle."""
    try:
        path = os.path.join(cache_dir(data, cycle), STATE)
        if os.path.getsize(path) > MAX_STATE_BYTES:
            return None
        with open(path, encoding='utf-8') as f:
            st = json.load(f)
    except (OSError, ValueError):
        return None
    return st if isinstance(st, dict) and st.get('cycle') == cycle else None


def read_state(data, cycle):
    """Les terrains que le SIA ne publie pas (404) lors d'un téléchargement de ce cycle : [OACI] ; [] sans état ou état d'un autre cycle (jamais pris tel quel)."""
    st = _state_doc(data, cycle)
    absent = st.get('absent') if st else None
    return sorted({x for x in absent if isinstance(x, str) and ICAO.fullmatch(x)}) if isinstance(absent, list) else []


def read_pass(data, cycle):
    """Comment s'est arrêtée la dernière passe de téléchargement de ce cycle : 'stopped' (par le geste du pilote : `cancelled`), 'interrupted' (sans lui : l'état écrit en route n'a jamais été clos, le lanceur s'est arrêté) ou None
    (passe finie, ou état d'avant SOG-0951 qui n'a pas ces champs : jamais deviné)."""
    st = _state_doc(data, cycle)
    if not st:
        return None
    return 'stopped' if st.get('cancelled') is True else 'interrupted' if st.get('ended') is False else None


def write_state(data, cycle, expected, absent, done=0, cancelled=False, ended=True):
    """L'état d'une passe de téléchargement. `done` : les cartes rangées dans le cache parmi les `expected` de la passe (prises maintenant ou déjà là) ; `cancelled` : la passe s'est arrêtée en route (SOG-0951 : une passe arrêtée à 30 sur 40
    avait la forme d'une passe finie, et le pilote croyait avoir les terrains d'après). `ended` : la passe est close ; écrit False AU DÉPART de la passe et True à sa fin : un lanceur arrêté en route laisse donc un état « non clos »
    (read_pass : 'interrupted'), sans écriture en route ni seuil."""
    path = os.path.join(cache_dir(data, cycle), STATE)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump({'cycle': cycle, 'expected': expected, 'absent': sorted(absent), 'done': done, 'cancelled': bool(cancelled), 'ended': bool(ended), 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, f)
    os.replace(tmp, path)


def coverage(data, cycle, expected=None):
    """Ce que le cache d'un cycle porte au regard de ce que la base de la France attend : (cartes en cache, terrains attendus, restant à prendre = attendus ni en cache ni connus non publiés)."""
    folder = cache_dir(data, cycle)
    try:
        have = {n[5:9] for n in os.listdir(folder) if re.fullmatch(r'AD-2\.[A-Z0-9]{4}\.pdf', n) and os.path.getsize(os.path.join(folder, n)) > 0}
    except OSError:
        have = set()
    expected = base_icaos(data, cycle) if expected is None else expected
    absent = set(read_state(data, cycle))
    return have, expected, [i for i in expected if i not in have and i not in absent]


class _View:
    """L'élément du travail (le cycle) à la racine de sa vue."""

    def __init__(self, job, cycle):
        self.job, self.cycle = job, cycle
        job.data['cycles'] = {cycle: {'state': 'waiting', 'done': 0, 'total': 0}}

    def set(self, **kw):
        self.job.data['cycles'][self.cycle] = {**self.job.data['cycles'][self.cycle], **kw}


def _get(url, timeout=60):
    """(statut, octets) ; statut 404 / 410 : absente. Réponse plafonnée, redirection vers un autre hôte refusée (regen_jobs.download)."""
    return regen_jobs.download(url, timeout, max_bytes=50 * 1024 * 1024)


GET = _get  # remplacé par les essais (aucun appel réel)


def fetch(job, args, ctx):
    """Verbe vfr/fetch (voir l'en-tête du module)."""
    import proc_sia
    data, cycle = ctx['data'], args['cycle']
    view = _View(job, cycle)
    icaos = args['icaos'] or base_icaos(data, cycle)
    if not icaos:
        view.set(state='failed', error='no-base')
        return {'ok': False, 'cycle': cycle, 'reason': 'no-base', 'message': f'no SIA base for {cycle} on this workstation: build it first, or give the aerodromes'}
    folder = cache_dir(data, cycle)
    os.makedirs(folder, exist_ok=True)
    eaip = proc_sia.eaip_url(cycle)
    charts = regen_jobs.chart_names(ctx)      # SOG-0941 (2) : ce qu'il y avait avant : seule une carte NOUVELLE met la lecture en file
    fetched = unchanged = absent = 0
    failed = []
    not_published = set(read_state(data, cycle)) & set(icaos)  # SOG-0191 : ce que le SIA ne publie pas, retenu d'une passe à l'autre (« reprendre où il s'est arrêté » sait ce qui manque vraiment)
    view.set(state='fetching', total=len(icaos))
    try:
        write_state(data, cycle, len(icaos), not_published, 0, False, False)      # SOG-0951 : la passe commence, pas terminée ; un lanceur tué en route laisse CET état (« interrompu »), jamais celui d'une passe finie
    except OSError:
        pass      # un état non écrit (disque plein, fichier verrouillé) n'arrête pas le téléchargement : les cartes sont prises, l'état de la fin dira le reste
    import chart_keep      # these VACs are wanted by this reading: click copies no more, never removed to make room
    chart_keep.claim(data, [f'vac/{os.path.basename(folder)}/AD-2.{icao}.pdf' for icao in icaos])
    for n, icao in enumerate(icaos):
        if job.cancelled():
            break
        job.step(icao, n, len(icaos), 'aerodromes')
        dest = os.path.join(folder, f'AD-2.{icao}.pdf')
        if os.path.isfile(dest) and os.path.getsize(dest) > 0:  # une carte d'un cycle ne change pas
            unchanged += 1
            not_published.discard(icao)
        else:
            try:
                status, body = GET(proc_sia.vac_url(eaip, icao))
                if status in (404, 410):
                    absent += 1
                    not_published.add(icao)
                elif status != 200 or not body.startswith(b'%PDF'):
                    failed.append({'item': icao, 'error': f'http-{status}' if status != 200 else 'not-a-pdf'})
                else:
                    tmp = dest + '.tmp'
                    with open(tmp, 'wb') as f:
                        f.write(body)
                    os.replace(tmp, dest)
                    fetched += 1
            except (OSError, ValueError, regen_jobs.TooLarge) as e:  # réseau, délai, réponse trop grande : cette carte seulement
                failed.append({'item': icao, 'error': e.__class__.__name__})
            time.sleep(PAUSE)
        view.set(done=n + 1)
    job.step('', len(icaos), len(icaos), 'aerodromes')
    write_state(data, cycle, len(icaos), not_published, fetched + unchanged, job.cancelled())
    have, _, remaining = coverage(data, cycle, icaos)
    job.log(f'{cycle} : {fetched} téléchargée(s), {unchanged} déjà là, {absent} absente(s), {len(failed)} échec(s), {len(remaining)} restante(s)')
    if job.cancelled():
        reason = 'cancelled'
    elif absent == len(icaos):
        reason = 'not-published'  # aucune carte : le SIA ne publie pas encore ce cycle
    elif failed and not (fetched or unchanged):
        reason = 'failed'
    else:
        reason = 'partial' if failed else None
    view.set(state='failed' if reason in ('failed', 'not-published') else 'cancelled' if reason == 'cancelled' else 'done',
             **({'error': reason} if reason else {}))
    res = {'ok': reason is None, 'cycle': cycle, 'fetched': fetched, 'unchanged': unchanged, 'notPublished': absent, 'failed': failed, 'remaining': len(remaining)}  # remaining : les cartes encore à prendre (une passe arrêtée ou en échec ; 0 : le cache est complet)
    if reason:
        res['reason'] = reason
    if reason != 'cancelled' and regen_jobs.new_charts(ctx, charts):
        res['chartsNext'] = True
    return res


def fonts_line(read, fonts):
    """UNE ligne par travail (SOG-0427) à la place d'une ligne d'avertissement par police et par page : combien de documents ont été lus et dans combien d'entre eux des polices n'ont pas pu être décodées
    entièrement (fontTools absent de pypdf : le texte brut porte alors des noms de glyphes /MTnnn, que tools/report-vfr/vfr_core.normalise décode : le contournement). Des nombres seulement."""
    read, fonts = int(read), int(fonts)
    if fonts:
        return f'{read} documents lus ; dans {fonts} des polices n’ont pas pu être décodées entièrement — contournement appliqué'
    return f'{read} document(s) lu(s)'


def file_stamp(data, cycle, icao):
    """(taille, date en ns) de la carte AD-2.<OACI>.pdf du cache d'un cycle, ou None : ce qui dit qu'un PDF a changé depuis qu'on l'a essayé."""
    try:
        st = os.stat(os.path.join(cache_dir(data, cycle), f'AD-2.{icao}.pdf'))
    except OSError:
        return None
    return (st.st_size, st.st_mtime_ns)


def arrivals(data, cycle, skip=None, limit=ARRIVALS_MAX):
    """SOG-0953 : les terrains dont la VAC est dans le cache du cycle (data/local/vac/<cycle>/AD-2.<OACI>.pdf, cliquée ou téléchargée) et dont les points VFR ne sont pas construits à ce cycle : leurs codes, triés, `limit` au plus.
    Le code est celui du module (ICAO : jamais un nom qui ne le serait pas) ; `skip` : { (cycle, OACI) : file_stamp } les terrains déjà essayés par ce lanceur, sautés tant que leur PDF n'a pas changé (un PDF illisible ne
    bloque pas les autres, et rien ne boucle). Rien n'est écrit ; ne lève jamais."""
    skip = skip or {}
    try:
        names = sorted(os.listdir(cache_dir(data, cycle)))[:5000]
        built = built_cycles(data)
    except OSError:
        return []
    out = []
    for n in names:
        m = re.fullmatch(r'AD-2\.([A-Z]{4})\.pdf', n)
        if not m or not ICAO.fullmatch(m[1]) or built.get(m[1]) == cycle:
            continue
        stamp = file_stamp(data, cycle, m[1])
        if stamp is None or skip.get((cycle, m[1])) == stamp:
            continue
        out.append(m[1])
        if len(out) >= limit:
            break
    return out


ARRIVAL_AFTER = {('base', 'charts-build'), ('vfr', 'fetch')}      # la fin d'un de ces travaux (une carte cliquée, des cartes téléchargées) fait chercher les terrains dont les points sont à construire


def after_job(jobs, job):
    """SOG-0953, appelée par Jobs._follow_up à la fin de chaque travail : après l'arrivée d'une VAC — la fin d'une lecture des cartes (le clic la lance) ou d'un téléchargement — les terrains dont la carte est au cache et
    dont les points VFR ne sont pas construits à ce cycle sont mis en file : UN travail vfr/build { cycle, icaos } (10 au plus), de fond, qui cède aux gestes et commite en LOCAL au nom de l'auteur (jamais un push). Il se
    relance seul à sa fin tant qu'il reste des arrivées ; un terrain essayé (construit, ou en erreur) est sauté tant que son PDF n'a pas changé : un PDF illisible ne bloque ni les autres ni la suite. Sans trigramme
    connu, rien. Une entrée en file attend : les codes s'y ajoutent (10 au plus) ; un vfr/build qui court : la suite part à sa fin. Ne lève jamais : une commodité de fond, « Construire » reste."""
    nxt, state = ('vfr', 'build'), job.data.get('state')
    _JOBS[id(jobs.ctx)] = jobs
    key = (job.data.get('set'), job.data.get('verb'))
    args = job.data.get('args') if isinstance(job.data.get('args'), dict) else {}
    chain = key == nxt and getattr(job, 'auto', False) and isinstance(args.get('icaos'), list) and state in ('done', 'error')
    if not (chain or (key in ARRIVAL_AFTER and state == 'done')) or nxt not in jobs.registry:
        return
    author = job.author if isinstance(job.author, str) and regen_jobs.TRIGRAM.fullmatch(job.author) else jobs.last_author
    data = jobs.ctx.get('data')
    if not author or not data:
        return
    try:
        cycle = args['cycle'] if chain and isinstance(args.get('cycle'), str) else cycle_in_force()
        if chain:      # ce qui vient d'être essayé ne l'est plus : en erreur de compilation, ceux que le verbe nomme ; sinon (construit, refusé, échec) tout le paquet
            res = job.data.get('result') if isinstance(job.data.get('result'), dict) else {}
            named = {f.get('item') for f in res.get('failed') or [] if isinstance(f, dict)} & set(args['icaos']) if res.get('reason') == 'failed' else set()
            for k in (named or set(args['icaos'])):
                stamp = file_stamp(data, cycle, k)
                if stamp is not None:
                    jobs.vfr_skip[(cycle, k)] = stamp
            while len(jobs.vfr_skip) > 5000:
                jobs.vfr_skip.pop(next(iter(jobs.vfr_skip)))
        icaos = arrivals(data, cycle, jobs.vfr_skip, ARRIVALS_MAX)
    except Exception:  # noqa: BLE001
        return
    if not icaos:
        return
    with jobs.lock:
        if any(j and j.data['state'] == 'running' and (j.data.get('set'), j.data.get('verb')) == nxt for j in (jobs.cur, jobs.side)):
            return      # il court : la suite part à sa fin (si c'est lui qui a été lancé sans geste) ou à la prochaine arrivée
        waiting = next((e for e in jobs.queue if e['key'] == nxt), None)
        if waiting is not None:
            same = waiting['args'].get('cycle') == cycle and isinstance(waiting['args'].get('icaos'), list)
            waiting['args'] = {'cycle': cycle, 'icaos': sorted(set(icaos) | (set(waiting['args']['icaos']) if same else set()))[:ARRIVALS_MAX]}
        else:
            jobs.queue.append({'key': nxt, 'args': {'cycle': cycle, 'icaos': icaos}, 'author': author, 'tries': 0, 'born': jobs.clock(), 'origin': '', 'why': 'vac-arrived', 'screen': ''})
        jobs._save()


def _snapshot(data, p):
    """Les fichiers que le plan va écrire ou retirer, tels qu'ils sont : { chemin relatif : octets | None (absent) } : de quoi remettre sia/vfr/ dans l'état d'avant si le commit échoue."""
    out = {}
    for rel in list(p['changed']) + list(p['remove']):
        try:
            with open(os.path.join(data, *rel.split('/')), 'rb') as f:
                out[rel] = f.read()
        except OSError:
            out[rel] = None
    return out


def _more(ctx, job, data, cycle, only):
    """SOG-0953 : y a-t-il encore des arrivées à construire APRÈS ce travail (une entrée de la file, un autre vfr/build qui court, des terrains au cache pas encore construits ni essayés) ? Oui : la série continue, rien n'est enregistré.
    Non, ou hors du lanceur : ce travail est le dernier, il enregistre la série en UN commit. Lu AVANT le bouclier (jamais le verrou des travaux tenu pendant une écriture)."""
    jobs = _JOBS.get(id(ctx))
    if jobs is None:
        return False
    nxt = ('vfr', 'build')
    with jobs.lock:
        if any(e['key'] == nxt for e in jobs.queue) or any(j and j is not job and j.data['state'] == 'running' and (j.data.get('set'), j.data.get('verb')) == nxt for j in (jobs.cur, jobs.side)):
            return True
        skip = dict(jobs.vfr_skip)
    for k in only:
        stamp = file_stamp(data, cycle, k)
        if stamp is not None:
            skip[(cycle, k)] = stamp
    return bool(arrivals(data, cycle, skip, 1))


def _series_add(snap, only):
    for rel, old in snap.items():
        _SERIES['snap'].setdefault(rel, old)
    _SERIES['codes'] |= set(only)


def _series_end():
    snap = dict(_SERIES['snap'])
    _SERIES['snap'].clear()
    _SERIES['codes'].clear()
    return snap


def _compile_arrival(job, vfr_core, folder, texts, cycle, only, prefetch, data):
    """SOG-0953 : la compilation des terrains d'une arrivée, par paquets de CHUNK, sans rien écrire : entre deux paquets la cession à un geste est lue (rend None : rien n'est perdu, les terrains compilés restent en
    mémoire et la reprise ne refait que le reste ; le texte des cartes est de plus gardé sur le disque par empreinte). Rend le résultat de compile_corpus pour l'ensemble."""
    key = lambda k: (cycle, k)
    if len(_COMPILED) > 2 * ARRIVALS_MAX:
        _COMPILED.clear()      # la borne est appliquée AVANT de lire la mémoire : ce qui est lu ensuite ne disparaît plus en cours de route
    done = {k: _COMPILED[key(k)][1] for k in sorted(only) if key(k) in _COMPILED and file_stamp(data, cycle, k) is not None and _COMPILED[key(k)][0] == file_stamp(data, cycle, k)}      # copie locale : le résultat n'est assemblé que de elle, jamais relu de la mémoire partagée
    todo = [k for k in sorted(only) if k not in done and file_stamp(data, cycle, k) is not None]      # un code sans carte dans le cache n'est jamais demandé au compilateur
    head = dict(_COMPILED.get(key(''), (None, {}))[1])
    errors, interp = [], os.path.join(REPORT_VFR, 'interpretations')
    for i in range(0, len(todo), CHUNK):
        if job.cancelled():
            return None
        part = todo[i:i + CHUNK]
        got = vfr_core.compile_corpus(folder, texts, interp, source_airac=cycle, prefetch=prefetch, only=set(part))
        errors += got.get('errors') or []
        for ad in got.get('aerodromes') or []:
            done[ad['icao']] = ad
            _COMPILED[key(ad['icao'])] = (file_stamp(data, cycle, ad['icao']), ad)      # la mémoire sert à la reprise seulement
        head = {k: v for k, v in got.items() if k not in ('aerodromes', 'errors')}      # l'en-tête (version, date, cycle) du dernier paquet
        _COMPILED[key('')] = (None, head)
        job.step('compilation', min(i + CHUNK, len(todo)), len(todo), 'aerodromes')
    if job.cancelled():
        return None
    ads = [done[k] for k in sorted(only) if k in done]
    if ads and not head:      # tout était déjà fait et l'en-tête (version, date) manque : jamais un jeu sans version ni date
        return {'errors': [{'icao': k, 'error': 'incomplete'} for k in sorted(only)[:1]], 'aerodromes': [], 'summary': {}}
    return {**head, 'aerodromes': ads, 'errors': errors, 'summary': {**(head.get('summary') or {}), 'aerodromes': len(ads), 'errors': len(errors)}}


def _unstage(ctx, data, rels):
    """L'index remis comme avant pour ces chemins (un commit échoué après un `git add` réussi les y laisserait en attente) : mêmes garde-fous que commit_outputs (chemins littéraux, borne, pas pendant une fusion)."""
    git = ctx.get('git_cmd')
    if not git or not rels or not os.path.isdir(os.path.join(data, '.git')) or os.path.exists(os.path.join(data, '.git', 'MERGE_HEAD')):
        return
    try:
        subprocess.run(git('-C', data, 'reset', '-q', '--', *rels), capture_output=True, timeout=60, env=dict(ctx.get('git_env', dict)(), GIT_LITERAL_PATHSPECS='1'))
    except (OSError, subprocess.SubprocessError):
        pass


def _restore(data, snap):
    for rel, old in snap.items():
        path = os.path.join(data, *rel.split('/'))
        try:
            if old is None:
                if os.path.lexists(path):
                    os.remove(path)
            else:
                with open(path, 'wb') as f:
                    f.write(old)
        except OSError:
            pass      # le reste est remis ; un fichier qui résiste est dit par l'échec


def build(job, args, ctx):
    """Verbe vfr/build (voir l'en-tête du module)."""
    data, cycle = ctx['data'], args['cycle']
    view = _View(job, cycle)
    auto = bool(getattr(job, 'auto', False)) and bool(args.get('icaos'))      # SOG-0953 : lancé par le lanceur après l'arrivée d'une carte, sans geste : même commit LOCAL que « Construire », au nom de l'auteur ; sans trigramme, rien du tout
    if auto and not regen_jobs.TRIGRAM.fullmatch(job.author or ''):
        view.set(state='failed', error='no-author')
        return {'ok': False, 'cycle': cycle, 'reason': 'no-author', 'message': 'no author: nothing built'}
    import pdf_guard
    try:
        pdf_guard.require('text')      # pypdf absent ou trop ancien : SANS l'importer ici (SOG-0427 : le lanceur ne lit aucun PDF dans son processus) ; le texte est FIXE : le nom du script, jamais une commande pip
    except pdf_guard.PdfError as e:
        view.set(state='failed', error='no-pypdf')
        return {'ok': False, 'cycle': cycle, 'reason': 'no-pypdf', 'message': str(e)}
    folder = cache_dir(data, cycle)
    only = set(args.get('icaos') or [])      # SOG-0953 : les terrains demandés seuls (l'arrivée d'une carte) ; vide : tout le cache
    names = {f'AD-2.{k}.pdf' for k in only} if only else None
    if not os.path.isdir(folder) or not any(n.startswith('AD-2.') and (names is None or n in names) for n in os.listdir(folder)):
        view.set(state='failed', error='no-cache')
        return {'ok': False, 'cycle': cycle, 'reason': 'no-cache', 'message': f'no VAC of {cycle} on this workstation: download them first'}
    if REPORT_VFR not in sys.path:
        sys.path.insert(0, REPORT_VFR)
    import vfr_core
    import vfr_import
    view.set(state='building', total=3)
    job.step('compilation', 0, 3, 'steps')
    stats = {'read': 0, 'fonts': 0}

    def prefetch(paths):
        """Les cartes VAC dont le texte n'est pas encore gardé, lues PAR PAQUETS de 25 par le sous-processus borné de tools/pdf_guard (SOG-0427), pas dans ce processus et pas un sous-processus par carte : le journal de pypdf y est
        réglé une fois, ses avertissements « fontTools absent » y sont comptés. → { chemin : les pages | l'erreur de ce terrain } ; une carte illisible n'emporte pas son paquet."""
        def alive(done, total):      # un signe de vie avant chaque paquet ; faux : l'arrêt demandé, la suite n'est pas lue
            job.beat()
            job.step('lecture des cartes', done, total, 'documents')
            return not job.cancelled()
        out = {}
        for path, res in zip(paths, pdf_guard.read_many(data, paths, on_pack=alive)):
            if 'error' in res:
                out[path] = RuntimeError('PDF illisible (' + str(res['error']) + ')')      # un code fermé, jamais le texte d'une exception
                continue
            stats['read'] += 1
            stats['fonts'] += 1 if res.get('fonts') else 0
            out[path] = [{'pdfPage': n, 'text': t} for n, t in enumerate(res['texts'], 1)]
        return out
    compiled = _compile_arrival(job, vfr_core, folder, text_dir(data, cycle), cycle, only, prefetch, data) if only else \
        vfr_core.compile_corpus(folder, text_dir(data, cycle), os.path.join(REPORT_VFR, 'interpretations'), source_airac=cycle, prefetch=prefetch)
    job.log(fonts_line(stats['read'], stats['fonts']))
    if compiled is None or job.cancelled():
        view.set(state='cancelled')
        return {'ok': False, 'cycle': cycle, 'reason': 'cancelled'}
    failed = [{'item': e.get('icao', '?'), 'error': str(e.get('error', ''))[:200]} for e in compiled.get('errors') or []]
    if failed:  # compilation incomplète : publication refusée, comme compile_vfr.py
        view.set(state='failed', error='compile')
        return {'ok': False, 'cycle': cycle, 'reason': 'failed', 'failed': failed, 'summary': compiled.get('summary', {})}
    view.set(done=1)
    job.step('contrôle', 1, 3, 'steps')
    # SOG-0191 : un cache incomplet (téléchargement arrêté) ne remplace pas ce qui est déjà publié : les terrains qu'il ne porte pas sont GARDÉS avec leur cycle, jamais retirés (la construction du 10 nov. 2026
    # sur 28 cartes avait retiré 390 terrains publiés) ; sans base de la France, on ne peut pas prouver que le cache est complet : même prudence
    have, expected, missing = coverage(data, cycle)
    complete = bool(expected) and not missing and not only      # des terrains demandés seuls : jamais « complet », et les terrains déjà publiés sont gardés
    p = vfr_import.plan(compiled, data, keep_others=not complete)
    if not p['ok']:
        view.set(state='failed', error='invalid')
        return {'ok': False, 'cycle': cycle, 'reason': 'invalid', 'failed': [{'item': 'plan', 'error': str(e)[:200]} for e in p['errors'][:20]],
                'summary': p['summary']}
    view.set(done=2)
    job.step('écriture', 2, 3, 'steps')
    s = p['summary']
    more = _more(ctx, job, data, cycle, only) if auto else False
    part = f", en partie : {s.get('compiled', 0)} compilé(s) au cycle {cycle}, {s.get('kept', 0)} gardé(s) d'un cycle antérieur ou inconnu" if not complete else ''
    try:
        with regen_jobs.shielded(job):      # SOG-0953 (Sécurisation E) : l'écriture, le commit et la restauration ne sont pas coupés : une cession attend leur fin (jamais un geste qui lit un dossier à moitié écrit)
            if regen_jobs.merge_pending(ctx):  # rien n'est écrit dans data/ tant qu'une fusion y attend
                view.set(state='failed', error='merge-pending')
                return {'ok': False, 'cycle': cycle, 'reason': 'merge-pending', 'failed': [], 'summary': p['summary']}
            snap = _snapshot(data, p) if auto else None
            vfr_import.write(p, data)
            if auto:
                _series_add(snap, only)
            if auto and more:      # la série continue : rien n'est enregistré tant que la file des arrivées n'est pas vide (UN commit à la fin, pas un par arrivée)
                c = {'commit': None, 'pending': True}
            elif auto:
                codes = sorted(_SERIES['codes'])
                said = ', '.join(codes[:5]) + (f' et {len(codes) - 5} autre(s)' if len(codes) > 5 else '')
                c = regen_jobs.commit_outputs(ctx, job.author, ['sia/vfr/'], f'Points VFR de {said} (VAC arrivée), cycle {cycle} ({job.author})')
                done_snap = _series_end()
                if c.get('commit') is None and not str(c.get('warning') or '').startswith('nothing changed'):      # le commit n'a pas eu lieu : jamais un dossier laissé modifié, ni dans l'index (Sécurisation F) : toute la série est remise
                    _restore(data, done_snap)
                    _unstage(ctx, data, sorted(done_snap))
                    view.set(state='failed', error='commit')
                    return {'ok': False, 'cycle': cycle, 'reason': 'commit-failed', 'failed': [], 'summary': s, 'message': str(c.get('warning') or '')[:200]}
            else:
                c = regen_jobs.commit_outputs(ctx, job.author, ['sia/vfr/'], f"Points VFR des VAC, cycle {cycle} : {s.get('aerodromes', '?')} terrain(s){part} ({job.author or '?'})")
                if c.get('commit') is not None:
                    _series_end()      # le dossier entier est enregistré : ce qu'une série laissait en attente l'est aussi
    except regen_jobs.Cancelled:      # cédé avant la première écriture : rien n'est écrit, ce qui est compilé reste pour la reprise
        view.set(state='cancelled')
        return {'ok': False, 'cycle': cycle, 'reason': 'cancelled'}
    for k in only:
        _COMPILED.pop((cycle, k), None)
    view.set(done=3, state='done')
    job.step('', 3, 3, 'steps')
    # complete faux : le cache ne couvre pas toute la base (missing : combien de cartes manquent) ; summary.cycles / unknown : combien de terrains par cycle publié
    res = {'ok': True, 'cycle': cycle, 'summary': s, 'commit': c['commit'], 'failed': [], 'complete': complete, 'expected': len(expected), 'missing': len(missing)}
    if c.get('warning'):
        res['warning'] = c['warning']
    if c.get('pending'):
        res['pending'] = True      # écrit, pas encore enregistré : le dernier travail de la série l'enregistre (jamais une note à chaque arrivée)
    return res


def _tracked(ctx, rels):
    git = ctx.get('git_cmd')
    if not git:
        return set()
    p = subprocess.run(git('-C', ctx['data'], 'ls-files', '-z', '--', *rels), capture_output=True, env=regen_jobs.git_child_env(), timeout=60)
    if p.returncode:
        raise RuntimeError('git ls-files failed')
    return {x for x in p.stdout.decode('utf-8', 'replace').split('\0') if x}


def purge(job, args, ctx):
    """Verbe vfr/purge : le cache de ce cycle (ou de tous), le plan d'abord ; jamais sia/vfr/ ni un fichier suivi."""
    data, dry = ctx['data'], args['dry']
    roots = [os.path.join(data, 'local', 'vac'), os.path.join(data, 'local', 'vac-text')]
    if args['cycle']:
        roots = [os.path.join(r, args['cycle']) for r in roots]
    cands, refused = [], 0
    base = os.path.realpath(os.path.join(data, 'local'))
    for r in roots:  # chaque chemin résolu sous data/local/ (regen_jobs.inside : un lien ou une jonction vers ailleurs est refusé)
        if not os.path.lexists(r):
            continue
        if not regen_jobs.inside(r, base):
            refused += 1
            continue
        fs, bad = regen_jobs.files_under(r, base)
        cands += fs
        refused += bad
    rels = [os.path.relpath(f, data).replace(os.sep, '/') for f in cands]
    try:
        tracked = _tracked(ctx, rels) if rels else set()
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return {'ok': False, 'reason': 'failed', 'message': 'git ls-files failed: nothing removed', 'removed': {}, 'warnings': []}
    import chart_keep      # the one answer to « may this PDF be removed? » (SOG-0941)
    spared = chart_keep.judged(data)
    files = size = kept = judged = 0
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
        if rel.lower().endswith('.pdf') and chart_keep.protected(full, spared):      # a chart the owner judged or calibrated by hand stays (dry too)
            judged += 1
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
        job.step('purge', n + 1, len(cands), 'files')
    if not dry and not job.cancelled():
        for r in roots:
            if os.path.isdir(r) and regen_jobs.inside(r, base):
                regen_jobs.prune_empty(r, base)  # les dossiers vidés ; jamais au travers d'une jonction
    job.log(f"{'à retirer' if dry else 'retiré'} : {files} fichier(s), {size // 1024} Ko" + (f', {kept} suivi(s) par git gardé(s)' if kept else ''))
    res = {'ok': not job.cancelled(), 'dry': dry, 'removed': {'files': files, 'bytes': size},
           'warnings': ([{'code': 'kept-tracked', 'count': kept}] if kept else []) + ([{'code': 'unsafe-path', 'count': refused}] if refused else []) + ([{'code': 'kept-unread' if spared is None else 'kept-judged', 'count': judged}] if judged else [])}
    if job.cancelled():
        res['reason'] = 'cancelled'
    return res


MAX_BUILT = 2000      # fichiers de sia/vfr/ lus au plus (l'état est borné)
MAX_BUILT_BYTES = 2_000_000      # octets lus par fichier : au-delà, le fichier compte comme « cycle inconnu »


def built_cycles(data):
    """Les points VFR construits (sia/vfr/LF??.json) : { OACI: cycle de la carte lue, ou None (fichier d'avant que le cycle soit gardé, ou illisible) } ; {} sans dossier."""
    folder = os.path.join(data, 'sia', 'vfr')
    try:
        names = sorted(n for n in os.listdir(folder) if re.fullmatch(r'LF[A-Z0-9]{2}\.json', n))[:MAX_BUILT]
    except OSError:
        return {}
    out = {}
    for n in names:
        cycle = None
        try:
            if os.path.getsize(os.path.join(folder, n)) <= MAX_BUILT_BYTES:
                with open(os.path.join(folder, n), encoding='utf-8') as f:
                    src = (json.load(f) or {}).get('source')
                c = src.get('cycle') if isinstance(src, dict) else None
                cycle = c if isinstance(c, str) and CYCLE.fullmatch(c) else None
        except (OSError, ValueError, AttributeError):
            cycle = None
        out[n[:4]] = cycle
    return out


def viewer_date(folder=None):
    """La date (AAAA-MM-JJ) de la compilation que charge l'ancienne visionneuse (tools/report-vfr/affichage-vfr.html) : `generatedAt`, lu dans
    les premiers octets de data/vfr-compiled.json ; None sans la page, sans le fichier, derrière un lien, ou sans date lisible."""
    folder = folder or REPORT_VFR
    path = os.path.join(folder, 'data', 'vfr-compiled.json')
    if not os.path.isfile(os.path.join(folder, 'affichage-vfr.html')) or os.path.islink(path):
        return None
    try:
        with open(path, 'rb') as f:
            head = f.read(4096)
    except OSError:
        return None
    m = re.search(rb'"generatedAt"\s*:\s*"(\d{4}-\d{2}-\d{2})T', head)
    return m.group(1).decode('ascii') if m else None


def status(job, args, ctx):
    """Verbe vfr/status (SOG-0119) : LECTURE SEULE (ni réseau, ni écriture ; les noms du cache, la liste des terrains de la base de la France et le cycle de chaque fichier construit). Rend
    { ok, cycle, state: 'up-to-date' | 'stale' | 'missing', reasons: [{ code }], cached: { have, expected, remaining }, built: { total, atCycle, older, unknown } } ; l'état dit la vérité de
    ce que le poste a PUBLIÉ pour ce cycle : à jour = chaque terrain attendu (base de la France du cycle, moins ceux que le SIA ne publie pas) construit pour CE cycle ; codes : 'partial'
    ({ have, expected }), 'older-than-cycle' (des terrains construits pour un cycle passé), 'unknown-cycle' (construits avant que le cycle soit gardé : à refaire pour le savoir), 'no-base'
    (sans la base de la France du cycle, on ne peut pas prouver qu'un jeu est complet), 'not-fetched' (aucune carte en cache), 'not-built' (le cache est là, rien de construit)."""
    data, cycle = ctx['data'], args['cycle']
    have, expected, remaining = coverage(data, cycle)
    absent = set(read_state(data, cycle))
    built = built_cycles(data)
    at = {i for i, c in built.items() if c == cycle}
    older = {i for i, c in built.items() if c and c < cycle}
    unknown = {i for i, c in built.items() if c is None}
    want = [i for i in expected if i not in absent]
    reasons = []
    if not built:
        state = 'missing'
        reasons.append({'code': 'not-built' if have else 'not-fetched'})
    else:
        if not expected:
            reasons.append({'code': 'no-base'})
        elif any(i not in at for i in want):
            reasons.append({'code': 'partial', 'have': len([i for i in want if i in at]), 'expected': len(want)})
        if older:
            reasons.append({'code': 'older-than-cycle', 'count': len(older)})
        if unknown:
            reasons.append({'code': 'unknown-cycle', 'count': len(unknown)})
        state = 'stale' if reasons else 'up-to-date'
    old = viewer_date()  # la ligne « Comparer avec l'ancienne visionneuse » de Données ; elle part avec l'outil
    how = read_pass(data, cycle) if remaining else None      # SOG-0951 : la dernière passe s'est arrêtée en route (geste du pilote) ou a été interrompue, et il reste des cartes : la page le dit
    return {'ok': True, 'cycle': cycle, 'state': state, 'reasons': reasons, 'cached': {'have': len(have), 'expected': len(expected), 'remaining': len(remaining)}, **({'pass': how} if how else {}),
            'built': {'total': len(built), 'atCycle': len(at), 'older': len(older), 'unknown': len(unknown)}, **({'viewer': old} if old else {})}


def circuits(job, args, ctx):
    """Verbe vfr/circuits (SOG-0253) : LECTURE SEULE du fichier `data/local/upload/vfr_circuits.xml` déposé par la page (l'extracteur de l'utilisateur : tools/vfr_circuits.py, format `VfrCircuits`) ; rend { ok, airac, extractor, aerodromes: { OACI: { state:
    'current' | 'unchecked' | 'obsolete', source, circuits: [{ id, runways, aircraft, altitude, closed, hand, status, points: [{ lat, lon, code? }] }] } }, counts, warnings } ou { ok: False, reason: 'no-file' | 'refused', message }. Un terrain dont l'empreinte du PDF
    n'est plus celle que la compilation a lue est `obsolete` (ses circuits ne sont pas rendus). Jamais écrit, jamais publié : la page garde le résultat en mémoire (couche locale, comme les points FRA)."""
    import vfr_circuits
    path = os.path.join(ctx['data'], 'local', 'upload', 'vfr_circuits.xml')
    try:
        size = os.path.getsize(path)
        if os.path.islink(path) or size > vfr_circuits.MAX_BYTES:
            return {'ok': False, 'reason': 'refused', 'message': 'fichier trop gros ou lien : refusé'}
        with open(path, 'rb') as f:
            raw = f.read(vfr_circuits.MAX_BYTES + 1)
    except OSError:
        return {'ok': False, 'reason': 'no-file', 'message': 'aucun fichier vfr_circuits.xml déposé'}
    try:
        res, warnings = vfr_circuits.parse_bytes(raw, vfr_circuits.compiled_sha(ctx['data']))
    except vfr_circuits.Refused as e:
        return {'ok': False, 'reason': 'refused', 'message': str(e)[:200]}
    return {'ok': True, **res, 'warnings': warnings}


VERBS = {
    ('vfr', 'circuits'): (circuits, lambda a: {} if a == {} else None),
    ('vfr', 'fetch'): (fetch, check_fetch),
    ('vfr', 'build'): (build, check_build),
    ('vfr', 'purge'): (purge, check_purge),
    ('vfr', 'status'): (status, check_build),
}
