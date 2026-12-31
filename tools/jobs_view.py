"""Les travaux du lanceur, lus et coupés d'un seul endroit (SOG-0916, « Travaux du lanceur »).

La LISTE (GET /__setup/regen/list, ce poste seulement) : la place courante, la place à côté, les lectures en cours, la file des demandes cédées à un geste, et les verrous qui
bloquent en silence (la synchronisation, le téléchargement de données aéronautiques, la passe des types d'aéronefs). Il n'y a PAS de vraie file : un travail de trop reste refusé
409 « busy ». Rien qui sorte du lanceur : ni chemin, ni jeton, ni adresse ; les arguments d'un travail sont ceux du résumé « busy » (zones, terrain, action).

Les champs posés au départ, APRÈS validation, par une liste fermée (une valeur hors liste est ignorée, le champ reste « ») : `why` (le motif), `screen` (l'écran qui a demandé) ;
« demandé par » = le trigramme (author) + screen.
`read` (un vrai booléen, sur la place, la place à côté et chaque lecture) : le verbe est une QUESTION (regen_jobs.PARALLEL : il n'écrit rien), même lancée seule (elle part alors à côté, jamais sur la PLACE, K2157) ;
le cadre ne dit pas « en cours » ni ne dit sa bonne fin pour une question, il lit ce champ (`read === true`) et ne recopie jamais la liste des verbes. `cut_by` (pilot | yield | release) est posé par Jobs.cancel, Jobs._yield_auto et la libération.

La CLASSE D'ARRÊT de chaque verbe, en liste fermée : `clean` (l'arrêt est prouvé dans le code du verbe et sa conséquence est dite), `late` (le verbe ne s'arrête pas où on le coupe),
`forbidden` (jamais coupé depuis l'écran, avec sa cause). TOUT verbe non classé ici, ou dont l'arrêt propre n'est pas prouvé, est `forbidden` / `unproven`. Bibliothèque standard seulement."""
import re
import time

import lock_watch

WHY = ('flight-plan', 'auto-level', 'keep-fresh', 'screen-open', 'update-data', 'build-base', 'import-files', 'check-state', 'report-issue', 'readers-changed', 'downloaded', 'vac-arrived', 'other')
SCREEN = ('fuel', 'maps', 'report', 'data', 'flightlog', 'website', 'settings', 'help', 'missions', 'frame')
# ALPHA 7 : le CODE de l'étape d'un travail (`step_code`, à côté du texte `step`), une liste FERMÉE : le lanceur rend un code, l'écran a les mots dans les quatre langues. Une étape sans code, ou dont le code est hors liste, n'en porte pas (« »).
# La lecture des cartes (base/charts-build) : package = copie du paquet eAIP, pages = le fichier des pages, eaip | vac | procedures (IAC, SID, STAR) = les sortes lues (regen/base_charts.py READ_KINDS : une sorte de plus, un code de plus ici).
STEP = ('package', 'pages', 'eaip', 'vac', 'procedures')
CUT_BY = ('pilot', 'yield', 'release', 'guard')      # pilot : { id } annulé ; yield : cédé à un geste ; release : place rendue par un geste (« Libérer ») ; guard : arrêté par le lanceur lui-même
CUT_WHY = ('silent', 'cancel-ignored', 'orphan')      # seulement avec guard : sans signe de vie, arrêt demandé et pas obéi, la page ne suit plus
TRIGRAM = re.compile(r'[A-Z0-9]{2,5}')
EFFECTS = ('nothing-undone', 'taken-stays', 'done-stays', 'zone-not-installed', 'runs-to-end', 'stops-between-levels', 'attempt-consumed')
CAUSES = ('sync', 'commit', 'report', 'zone-install', 'rad-write', 'no-stop', 'unproven')

# (classe, conséquence, seconde conséquence). Chaque ligne a été relue dans le code du verbe : l'arrêt est lu entre deux unités de travail et ce qui est écrit l'est par un
# remplacement atomique, ou le verbe s'arrête avant d'écrire ; la conséquence dit ce qui reste.
BY_VERB = {
    ('base', 'fetch'): ('clean', 'taken-stays', ''),                    # entre deux sources ; un fichier est posé par .tmp puis remplacement
    ('base', 'pickup'): ('clean', 'taken-stays', ''),
    ('base', 'purge'): ('clean', 'done-stays', ''),                     # ce qui est déjà retiré le reste
    ('base', 'update'): ('clean', 'taken-stays', 'attempt-consumed'),   # la prise, la lecture par l'EAD (une tentative par source et par cycle, comptée à l'arrêt) puis la construction
    ('base', 'ead'): ('clean', 'taken-stays', 'attempt-consumed'),      # « Arrêter » est lu avant chaque document ; rien n'est installé après
    ('base', 'ead-update'): ('clean', 'taken-stays', 'attempt-consumed'),
    ('base', 'build'): ('clean', 'zone-not-installed', ''),             # l'installation d'une zone (fichiers, échange, commit) est sous bouclier : jamais coupée au milieu
    ('ground', 'fetch'): ('clean', 'nothing-undone', ''),               # les écritures (fichier, index, commit) sont sous bouclier
    ('base', 'charts-build'): ('clean', 'done-stays', ''),              # SOG-0929 : la lecture des cartes (de fond) est lue avant chaque carte, ce qui est lu est gardé (point de reprise écrit par remplacement atomique) : « Ce qui est déjà fait reste »
    ('vfr', 'fetch'): ('clean', 'taken-stays', ''),
    ('vfr', 'build'): ('clean', 'nothing-undone', ''),                  # l'arrêt est lu avant d'écrire
    ('vfr', 'purge'): ('clean', 'done-stays', ''),
    ('aircraft', 'purge'): ('clean', 'done-stays', ''),
    ('weather', 'world'): ('clean', 'nothing-undone', ''),              # la publication d'avant reste tant que la nouvelle n'est pas entière
    ('route', 'compute'): ('late', 'runs-to-end', ''),                  # le moteur ne reçoit aucun point d'arrêt : il va à son terme, le résultat est jeté, le cache de résultats est déjà écrit
    ('route', 'levels'): ('late', 'stops-between-levels', ''),          # lu entre deux niveaux, jamais pendant un niveau ; les niveaux déjà jugés sont gardés
    ('route', 'rad-take'): ('clean', 'taken-stays', ''),                # 23 déc. : la prise du RAD : le transfert et l'écriture sont sous bouclier (jamais coupés), l'arrêt est lu avant et après ; l'archive reçue reste, la lecture reprend à la reprise
}
FORBIDDEN = {
    ('route', 'import-rad'): 'rad-write',      # l'écriture des deux fichiers, de l'index et du commit n'est pas sous bouclier
    ('signalement', 'ajouter'): 'report',
    ('signalement', 'noter'): 'report',
    ('signalement', 'commenter'): 'report',
}
LOCK_CAUSE = {'sync': 'sync', 'aero-fetch': 'no-stop', 'aircraft-pass': 'no-stop'}
# La FORME de chaque argument montré, pas seulement sa clé : un terrain ou une zone en minuscules/majuscules et chiffres (8 signes au plus), une action en minuscules, chiffres, tiret (24 au plus) ; tout le reste est écarté
ARG_ZONE = re.compile(r'[a-z0-9_-]{1,8}')
ARG_ICAO = re.compile(r'[A-Za-z0-9]{2,8}')
ARG_ACTION = re.compile(r'[a-z0-9_-]{1,24}')
NONE = {'stop': '', 'effect': '', 'also': '', 'cause': ''}


def code(value, allowed):
    """Le code de la liste fermée, ou « » : une valeur hors liste (ou qui n'est pas du texte) est ignorée, jamais refusée."""
    return value if isinstance(value, str) and value in allowed else ''


def stop_of(key):
    """{ stop, effect, also, cause } du verbe (jeu, verbe) : toujours les quatre clés, « » quand elles ne s'appliquent pas."""
    import regen_jobs
    key = tuple(key)
    if key in regen_jobs.PARALLEL:
        return {**NONE, 'stop': 'clean', 'effect': 'nothing-undone'}      # une lecture pure n'écrit rien, pas même un cache (cas K1461)
    if key in BY_VERB:
        stop, effect, also = BY_VERB[key]
        return {**NONE, 'stop': stop, 'effect': effect, 'also': also}
    if key[0] == 'proc' and key not in FORBIDDEN:
        return {**NONE, 'stop': 'clean', 'effect': 'taken-stays'}        # un terrain à la fois : l'arrêt est lu avant d'écrire et avant le commit du terrain
    return {**NONE, 'stop': 'forbidden', 'cause': FORBIDDEN.get(key, 'unproven')}


def trigram(value):
    """Le trigramme (2 à 5 signes, majuscules et chiffres) ou « » : qui demande, jamais plus."""
    return value if isinstance(value, str) and TRIGRAM.fullmatch(value) else ''


def who(a, paired=False):
    """Le tag d'un verrou de synchronisation : { author, screen, paired } d'une demande (le corps d'un POST) ; le trigramme et l'écran sont validés, `paired` dit seulement « depuis un appareil appairé »."""
    a = a if isinstance(a, dict) else {}
    return {'author': trigram(a.get('author')), 'screen': code(a.get('screen'), SCREEN), 'paired': bool(paired)}


def _level(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and 10 <= v <= 660 else None


def _args(args, key=()):
    """Les arguments que la liste montre : ceux du résumé « busy », bornés, et le NIVEAU d'une route (un entier de 10 à 660, sans départ ni arrivée : `level` pour un calcul ou un seul niveau demandé, `levels` s'il y en a plusieurs)."""
    a = args if isinstance(args, dict) else {}
    out = {}
    if isinstance(a.get('zones'), list):
        zones = [x for x in a['zones'][:12] if isinstance(x, str) and ARG_ZONE.fullmatch(x)]
        if zones:
            out['zones'] = zones
    if isinstance(a.get('icao'), str) and ARG_ICAO.fullmatch(a['icao']):
        out['icao'] = a['icao']
    if isinstance(a.get('action'), str) and ARG_ACTION.fullmatch(a['action']):
        out['action'] = a['action']
    if tuple(key) == ('route', 'compute') and _level(a.get('fl')) is not None:
        out['level'] = a['fl']
    if tuple(key) == ('route', 'levels') and isinstance(a.get('levels'), list):
        lv = [x for x in a['levels'][:12] if _level(x) is not None]
        if len(lv) == 1:
            out['level'] = lv[0]
        elif lv:
            out['levels'] = lv
    return out


def entry(jobs, j):
    """Un travail en cours : le résumé « busy » (identité, âge, étape, avancement, signes de vie) et qui l'a demandé, pourquoi, et comment il s'arrête."""
    import regen_jobs
    d = j.data
    s = jobs._summary(j)
    s['args'] = _args(d.get('args'), (d['set'], d['verb']))      # la FORME de chaque valeur est bornée ici, pas seulement la clé (le résumé « busy » reste tel qu'il est)
    return {**{'failed': 0}, **s, 'author': d.get('author') or '', 'screen': d.get('screen') or '', 'why': d.get('why') or '', 'auto': bool(getattr(j, 'auto', False)),
            'read': (d['set'], d['verb']) in regen_jobs.PARALLEL, **_counted(d.get('why'), d.get('n'), d.get('args')), **stop_of((d['set'], d['verb']))}


def _count(v, top):
    return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= top else 0


def _counted(why, n, args):
    """Le compte que porte une cause : « downloaded » (SOG-0941) : le nombre de cartes à lire, dit avec elle ; « vac-arrived » (SOG-0953) : le nombre de terrains de la demande (`icaos`), jamais un champ posé par la page."""
    if why == 'downloaded':
        return {'n': _count(n, 100000)}
    if why == 'vac-arrived':
        icaos = args.get('icaos') if isinstance(args, dict) else None
        return {'n': _count(len(icaos) if isinstance(icaos, list) else 0, 100000)}
    return {}


def _queued(jobs, e, now):
    """Une demande en file : les MÊMES champs d'avancement qu'un travail en cours (done, total, step, unit, rank, ranks : où le travail cédé en était, rien d'un travail jamais parti), pour que la pastille lise tout d'UNE liste."""
    last = e.get('last') if isinstance(e.get('last'), dict) else {}
    ranked = 1 <= _count(last.get('rank'), 20) <= _count(last.get('ranks'), 20)
    return {'id': e['origin'], 'set': e['key'][0], 'verb': e['key'][1], 'args': _args(e['args'], e['key']), 'author': e.get('author') or '', 'screen': e.get('screen') or '', 'why': e.get('why') or '',
            **_counted(e.get('why'), e.get('n'), e.get('args')), 'tries': e['tries'], 'age': max(0, int(now - e['born'])), 'done': _count(last.get('done'), 10 ** 9), 'total': _count(last.get('total'), 10 ** 9), 'step': str(last.get('step') or '')[:200], 'step_code': code(last.get('step_code'), STEP), 'unit': str(last.get('unit') or '')[:20],
            **({'rank': last['rank'], 'ranks': last['ranks']} if ranked else {}), 'failed': _count(last.get('failed'), 100000), 'background': True, **NONE, 'stop': 'clean', 'effect': 'nothing-undone'}


def _locks():
    rows = []
    for name, v in lock_watch.states():
        cause = LOCK_CAUSE.get(name, 'no-stop')
        base = {**NONE, 'stop': 'forbidden', 'cause': cause}
        tag = lambda t: {k: (t or {}).get(k, d) for k, d in (('author', ''), ('screen', ''), ('paired', False))} if name == 'sync' else {}      # qui, seulement pour la synchronisation (le seul travail qui vient d'un autre appareil)
        if v.get('running') is not None:
            rows.append({'kind': name, 'state': 'running', 'age': int(v['running']), **base, **tag(v.get('who')), **({'queued': int(v['queued'])} if 'queued' in v else {})})
        for age, t in v.get('waiting') or []:
            rows.append({'kind': name, 'state': 'waiting', 'age': int(age), **base, **tag(t)})
    return rows


def listing(jobs):
    """La liste des travaux du lanceur (voir l'en-tête). Une lecture : rien n'est modifié."""
    with jobs.lock:
        cur, side, held = jobs.cur, jobs.side, jobs.held
        reads = [r for r in jobs.reads.values() if r.data['state'] == 'running']
        queue = list(jobs.queue)
        down = jobs.failed_reread
    running = lambda j: j is not None and j.data['state'] == 'running'
    now = jobs.clock()
    return {'ok': True, 'at': int(time.time()), 'held': held, 'place': entry(jobs, cur) if running(cur) else None, 'side': entry(jobs, side) if running(side) else None,
            'reads': [entry(jobs, r) for r in reads], 'max_reads': jobs.MAX_READS, 'queue': [_queued(jobs, e, now) for e in queue], 'failed': _broken(jobs, down), 'locks': _locks()}


def broken(j):
    """Ce que la liste et la ligne « Cartes du poste » disent d'une relecture des cartes en panne : des CODES seulement, jamais un texte du lanceur (le texte de l'exception va au journal du travail) : { why (la cause du travail),
    reason (la cause connue de l'échec : `cause` quand le résultat en dit une (read-failed : disk, reader-not-started, internal), sinon son `reason` ; `unknown` pour l'imprévu, une exception) }."""
    res = j.data.get('result') if isinstance(j.data.get('result'), dict) else {}
    ok = lambda v: isinstance(v, str) and re.fullmatch(r'[a-z0-9-]{1,60}', v)
    return {'why': code(j.data.get('why'), WHY), 'reason': res['cause'] if ok(res.get('cause')) else res['reason'] if ok(res.get('reason')) else 'unknown'}


def _broken(jobs, j):
    """La relecture des cartes en panne que la liste garde (Jobs.failed_reread), ou None : l'entrée d'un travail, son état (error | done) et ses codes d'échec (broken)."""
    return None if j is None else {**entry(jobs, j), 'state': j.data['state'], **broken(j)}


def _find(jobs, id_):
    with jobs.lock:
        for j in (jobs.cur, jobs.side, jobs.reads.get(id_)):
            if j is not None and j.id == id_ and j.data['state'] == 'running':
                return j
    return None


def cancel(jobs, a):
    """POST /__setup/regen/job/cancel. { id } : comme avant. { id, via: 'list' } : l'écran des travaux ; un travail interdit est refusé (409 forbidden, sa cause), un autre répond sa classe et sa
    conséquence. { all: true } : « Tout annuler » = la même annulation répétée sur chaque travail, selon sa classe."""
    a = a if isinstance(a, dict) else {}
    if a.get('all') is True:
        return cancel_all(jobs, trigram(a.get('author')))
    id_ = str(a.get('id') or '')[:40]
    seen = None
    if a.get('via') == 'list':
        j = _find(jobs, id_)
        if j is not None:
            seen = stop_of((j.data['set'], j.data['verb']))
            if seen['stop'] == 'forbidden':
                return {'ok': False, 'status': 409, 'reason': 'forbidden', 'cause': seen['cause'], 'job': id_}
    v = jobs.cancel(id_, author=trigram(a.get('author')), leaving=a.get('via') != 'list')      # { id } seul : la page qui suivait la lecture s'en va, elle ne retire que sa part d'une lecture partagée (Jobs._start_read) ; l'arrêt de la liste coupe tout de suite, pour tout le monde
    return {**v, **{k: seen[k] for k in ('stop', 'effect', 'also')}} if seen and v.get('ok') else v


def cancel_all(jobs, author=''):
    """« Tout annuler » : coupe les travaux propres (la file cédée et les lectures comprises), DEMANDE l'arrêt des tardifs, laisse les interdits et les nomme (les verrous aussi)."""
    snap = listing(jobs)
    cut, asked, kept = [], [], []
    for e in snap['queue']:
        if jobs.cancel(e['id'], author=author).get('ok'):
            cut.append(e['id'])
    for e in [x for x in [snap['place'], snap['side'], *snap['reads']] if x]:
        if e['stop'] == 'forbidden':
            kept.append({'id': e['id'], 'set': e['set'], 'verb': e['verb'], 'cause': e['cause']})
        elif jobs.cancel(e['id'], author=author).get('ok'):
            (cut if e['stop'] == 'clean' else asked).append(e['id'])
    for lk in snap['locks']:
        kept.append({'kind': lk['kind'], 'state': lk['state'], 'cause': lk['cause']})
    return {'ok': True, 'cut': cut, 'asked': asked, 'kept': kept}
