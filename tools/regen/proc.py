"""Le travail de lecture des procédures d'UN terrain (jeu « proc » du lanceur, V3 § 10.29 (d), frame/INTEGRATION.md § 15) — chargé par regen_jobs.load_verbs().

UN seul travail, deux verbes : `proc/eaip-fetch` (la France, par l'eAIP du SIA, sans compte) et `proc/ead-fetch` (un État dont EAD_STATES dit « read », par EAD Basic, avec le compte du poste).
Ce qui les distingue est dans la table SOURCES (qui lit quel État, avec ou sans compte, où est le cache, comment la source est lue, ce qu'on contrôle avant d'installer) ; tout le reste est
commun et écrit une fois : l'avancement et l'annulation, le journal sans secret, les comptes (`stats`), l'installation par proc_manual, le commit par regen_jobs.commit_outputs, le résultat.

Règle des États, à UN seul endroit (SOURCES[...]['sia'], proc_sia.region_of) : la France et son outre-mer (LF, NT, NW, NL, FMCZ/FMEE/FMEP, TF, SO, LFVM, LFVP : SOG-0054) se lisent par l'eAIP du SIA de leur région, jamais par EAD ; tout autre État que la page a choisi (EAD_STATES « read ») par EAD Basic ; `ead-fetch` refuse un code du SIA.
La page (aerodb.fetchProcedures) choisit le verbe d'après le code ; le lanceur REcontrôle ici : un code hors de la France est refusé (400) par `proc/eaip-fetch`, un code français par `proc/ead-fetch`.
Règle d'EAD Basic (frame/aerodb/EAD_BASIC.md § 1) : un terrain par geste de l'utilisateur, jamais une liste, jamais en masse (MIN_GAP : 30 s entre deux départs d'`ead-fetch`, le plus long gagne).
Identifiants d'EAD Basic : <secrets>/ead.json { user, password }, sinon EAD_USER / EAD_PASSWORD ; lus par la seule porte (aip.ead_take, SOG-0825), jamais journalisés, jamais rendus.

fn(job, args, ctx) : job.step(texte, fait, total, unité), job.log(ligne), job.cancelled(), job.author (le trigramme de la page, '' sans lui : sans trigramme, rien n'est validé dans data/) ;
ctx = { data, secrets, git_cmd, git_env }. Rend { ok: True, icao, procedures, warnings, commit (SHA | None), source, stats, file, … } ou { ok: False, reason: 'no-credentials' | 'no-tables' |
'cancelled' | 'failed', message?, warnings?, stats? }.
"""
import json
import os
import re
import sys
import threading
import time
import urllib.error

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import regen_jobs  # noqa: E402  (le socle : commit_outputs, merge_pending)


class _Cancelled(BaseException):
    """Annulation demandée, levée par say() et step(). BaseException : les « except Exception » de proc_ead (lecture de PDF, OCR) ne l'avalent pas ; le travail l'attrape toujours."""


class Env:
    """Ce que le travail et la lecture de la source partagent : l'identité du terrain, les dossiers, le journal sans secret, l'avancement (qui regarde l'annulation)."""

    def __init__(self, job, icao, ctx):
        self.job, self.icao, self.ctx, self.data = job, icao, ctx, ctx['data']

    def clean(self, text, n=300):      # aucun secret ne passe ici (SOG-0825 : la porte de l'EAD lit le secret et rend journal, avancement, refus et avertissements nettoyés ; le socle nettoie déjà, Job.clean)
        return str(text)[:n]

    def say(self, *parts):
        text = self.clean(' '.join(map(str, parts)), 10000)
        self.job.log(text)
        self.job.step(text[:200])
        if self.job.cancelled():
            raise _Cancelled()

    def step(self, text, done, total, unit='pages'):
        self.job.step(self.clean(text, 10000), done, total, unit)         # le nombre de pas faits sur le total : la page le montre (aerodb.fetchProcedures → onProgress)
        if self.job.cancelled():
            raise _Cancelled()

    def failed(self, message, warnings=(), stats=None):
        return {'ok': False, 'reason': 'failed', 'message': self.clean(message), 'warnings': [self.clean(w) for w in warnings][:50], **({'stats': stats} if stats else {})}


# ----------------------------------------------------------------------------------------------------------------------- les deux lectures
def _read_eaip(env):
    """Lit dans l'eAIP du SIA (France) les procédures d'UN terrain (tables de codage ARINC des pages AD 2). AUCUNE adresse ne vient de la page : le dossier AIRAC est calculé ici (cycle en
    vigueur d'après le calendrier de 28 jours, proc_sia.eaip_url). Cache data/local/eaip/<cycle>/ (jamais publié) ; les points en route sont placés d'après la base SIA du poste,
    data/sia/base/fr/<cycle>/, si elle y est, sinon à la lecture par aerodb. Le contrôle de géométrie est fait par le constructeur (proc_geometry.review : une procédure qui échoue est installée
    au statut « doubt » avec son code, jamais retirée). Rend { docs, formats, warnings, dropped, extra } ou un résultat final (la page du terrain ne cite aucune table : 'no-tables')."""
    import proc_ead
    import proc_sia
    calendar = proc_ead.lib_cycle(env.data)              # cycle en vigueur (la date du dossier AIRAC de l'eAIP)
    root = os.path.join(env.data, 'local', 'eaip')
    cycle = proc_sia.local_cycle(root, calendar, env.icao)       # une source locale d'abord (9 déc. 2026) : le cycle le plus récent du disque qui porte la page de ce terrain
    look = {}
    if not cycle and proc_sia.region_of(env.icao) in (None, 'FRANCE') and _take_package(env.job, env.data, env.ctx, calendar, [env.icao], notes=look):
        cycle = proc_sia.local_cycle(root, calendar, env.icao)  # le paquet eAIP du SIA laissé dans un dossier du lanceur, repris pour ce terrain
    cycle = cycle or calendar
    if cycle != calendar:
        env.say(f'{env.icao}: cycle {cycle} lu du disque (le cycle en vigueur est le {calendar})')
    region = proc_sia.region_of(env.icao) or 'FRANCE'     # SOG-0054 : l'eAIP du SIA de la région du terrain (FRANCE, PAC-P, PAC-N, RUN, CAR-SAM-NAM) ; le disque est celui du cycle, la date du dossier celle de la région
    eaip = proc_sia.region_eaip(cycle, region)
    if not eaip:
        raise OSError(f'the SIA eAIP of {region} is not readable (home page of the region): try again later')
    cache = os.path.join(root, cycle)
    base = os.path.join(env.data, 'sia', 'base', 'fr', cycle)
    env.cycle = cycle
    os.makedirs(cache, exist_ok=True)
    try:
        resolve = proc_sia.base_resolver(base) if os.path.isdir(base) else None
    except (OSError, ValueError, AttributeError, TypeError):      # base illisible : les points en route sont placés à la lecture
        resolve = None
    env.say(f'{env.icao}: eAIP du SIA' + (f' ({region})' if region != 'FRANCE' else '') + f', cycle {cycle}')
    doc = proc_sia.read_aerodrome(eaip, env.icao, cache, resolve, env.say, step=env.step, cycle=cycle, hosts=proc_sia.SIA_HOSTS)   # la liste fermée des hôtes, pour un geste comme pour une lecture d'office (Sécurisation, 20 déc. 2026)
    if doc is None:
        return {'ok': False, 'reason': 'no-tables'}
    dropped = [d.get('reason') or 'name' for d in doc.pop('dropped', [])]      # vraiment retirées (build_aerodrome) : un bloc sans titre qui répète une procédure nommée
    return {'docs': [doc], 'formats': doc.get('formats', []), 'warnings': list(doc.get('warnings', [])) + [crowded_sentence(f) for f in look.get('crowded', [])], 'dropped': dropped, 'extra': {'cycle': cycle}}


def crowded_sentence(f):
    """SOG-0895 : la phrase de la lecture d'UN terrain quand un dossier du lanceur est plus plein que la borne de la recherche des paquets (la même que celle que la page écrit, en français comme les autres avertissements de cette lecture) :
    { folder (le nom court, jamais un chemin), n (la borne, jamais le vrai nombre d'entrées) }."""
    return f"Le dossier « {f['folder']} » est trop plein : seules les {f['n']} premières entrées sont regardées. Si un paquet attendu n’est pas vu, retirez des fichiers de ce dossier."


def _take_package(job, data, ctx, calendar, icaos=None, notes=None):
    """Le paquet eAIP du SIA laissé dans un dossier que le lanceur connaît (ctx['downloads'] : Téléchargements…, jamais un chemin venu de la page), reconnu par sa forme et recopié dans le cache du cycle
    (eaip_fr_package.take) ; None sans paquet en vigueur, ou s'il ne se lit pas (dit au journal : le réseau reste la source)."""
    import eaip_fr_package
    eaip_fr_package.forget_cut()
    dirs = list((ctx.get('downloads') or (lambda: []))())
    if not dirs:
        return None
    try:
        return eaip_fr_package.take(data, dirs, calendar, icaos)
    except (OSError, ValueError) as e:
        job.log(f'paquet eAIP non repris : {str(e)[:60] if isinstance(e, ValueError) else type(e).__name__}')
        return None
    finally:
        if notes is not None:      # SOG-0895: a folder cut at the bound is SAID in the result (the screen writes the sentence), never in silence
            notes['crowded'] = eaip_fr_package.crowded()      # [{ folder, n }]


def _take_vac_index(job, data, ctx, calendar, cycle, state):
    """SOG-0909 (ii): a build without the index of the VAC atlas in the cache of its cycle takes it from the eAIP package left in a folder of the launcher (`eaip_fr_package.take_vac_index`: the member names of the atlas,
    zero network, nothing else copied); never an error of the build (a package that does not read is left to the absence, which the build says)."""
    import eaip_fr_package
    import proc_sia
    if os.path.isfile(os.path.join(data, 'local', 'eaip', cycle, proc_sia.VAC_INDEX)):
        return None
    dirs = list((ctx.get('downloads') or (lambda: []))())
    if not dirs:
        return None
    try:
        took = eaip_fr_package.take_vac_index(data, dirs, calendar, cycle)
    except (OSError, ValueError) as e:
        job.log(f'{state}: atlas VAC du paquet eAIP non lu : {str(e)[:60] if isinstance(e, ValueError) else type(e).__name__}')
        return None
    if took:
        job.log(f"{state}: index de l'atlas VAC pris du paquet eAIP {took['name']} (cycle {took['cycle']}) : {took['vac']} terrain(s)")
    return took


VAC_INDEX_WARNING = 'vac-index-unread'      # le code que la page et les modules traduisent (SOG-0948) ; la phrase n'est jamais écrite ici
_VAC_FAILED = {}      # (data, cycle) → l'heure du dernier échec : proc/eaip-fetch (un terrain par geste) ne redemande pas un index qui vient de manquer, « Télécharger » et « Construire » le redemandent toujours
VAC_RETRY = 600      # secondes


def _vac_index(job, data, cycle, state='', quiet=False):
    """SOG-0948 (choix (a) de l'ergonome, 18 déc. 2026) : l'index des cartes VAC du cycle est là, sinon UNE demande au SIA (`vac_index.ensure`), AVANT la lecture des terrains : le terrain dont la VAC n'est pas sur ce poste a
    alors sa ligne VAC. Rend l'avertissement `{ code }` quand l'index n'a pas pu être lu, None sinon. Jamais une exception ni un échec du travail : hors ligne, « Construire » finit. `quiet` (proc/eaip-fetch) : un échec de moins de
    VAC_RETRY secondes n'est pas redemandé, un terrain après l'autre."""
    import vac_index
    key = (os.path.realpath(data), cycle)
    if quiet and time.monotonic() - _VAC_FAILED.get(key, -VAC_RETRY) < VAC_RETRY:
        return {'code': VAC_INDEX_WARNING}
    if job.cancelled():
        return None
    got = vac_index.ensure(data, cycle)      # (data, cycle) seulement : `get` et `base` sont réservés aux essais (Sécurisation, 18 déc. 2026), jamais pris d'une requête ; les essais remplacent vac_index._get
    if got.get('ok'):
        _VAC_FAILED.pop(key, None)
        if got.get('fetched'):
            job.log(f"{state + ': ' if state else ''}index des cartes VAC du SIA lu : {got['icaos']} terrain(s) (cycle {cycle})")
        return None
    _VAC_FAILED[key] = time.monotonic()
    job.log(f"{state + ': ' if state else ''}index des cartes VAC du SIA non lu (cycle {cycle}) : les terrains dont la VAC n'est pas sur ce poste n'ont pas de ligne VAC")
    return got.get('warning') or {'code': VAC_INDEX_WARNING}


SITE_HOST = 'www.sia.aviation-civile.gouv.fr'      # = proc_sia.SIA_HOSTS[0], la liste fermée : le site nommé dans un résultat vient d'ici, jamais d'un texte du site
SITE_REFUSED_MESSAGE = 'the SIA site refused the request'      # phrase constante de repli : jamais le texte du site ; l'écran écrit les siens d'après `reason`, `status`, `host`


def _explain_eaip(env, e):
    """Les erreurs de l'eAIP du SIA (LFPO, 23 déc. 2026). Le site a RÉPONDU par un refus (HTTP 4xx sauf 404 et 429) : `site-refused` (le code HTTP, le site de la liste fermée, jamais son texte). 404 : `failed`, le dossier du cycle n'est pas encore publié (ou
    le terrain n'a pas de page). 429, une réponse d'erreur (5xx) ou une panne de réseau : `failed` avec `cause: 'network'` (le geste du pilote peut la réessayer, pas avant NO_ANSWER_FLOOR : proc_sia). `held: true` quand la réponse est celle de la
    mémoire par adresse de proc_sia : AUCUNE demande n'est partie. Ce qui est pris est gardé sur le disque et ne se redemande pas."""
    import proc_sia
    held = {'held': True} if getattr(e, 'held', False) else {}
    if isinstance(e, urllib.error.HTTPError):
        env.job.log(f'{env.icao}: ' + ('réponse déjà reçue du site du SIA, aucune nouvelle demande' if held else "le site du SIA a répondu") + f' (HTTP {e.code})')      # le détail au journal, sans le texte du site
        if e.code == 404:
            return {**env.failed(f'eAIP page not found (HTTP 404): the AIRAC folder of cycle {getattr(env, "cycle", "?")} is not published yet on the SIA site, or {env.icao} has no AD 2 page in it'), 'status': 404, 'host': SITE_HOST, **held}
        if 400 <= e.code <= 499 and e.code not in proc_sia.CONGESTION:
            return {'ok': False, 'reason': 'site-refused', 'status': e.code, 'host': SITE_HOST, 'message': SITE_REFUSED_MESSAGE, **held}
        return {**env.failed(f'SIA site answered HTTP {e.code}'), 'status': e.code, 'cause': 'network', 'host': SITE_HOST, **held}
    if isinstance(e, (urllib.error.URLError, TimeoutError, ConnectionError)):
        env.job.log(f'{env.icao}: ' + ('panne déjà notée pour le site du SIA, aucune nouvelle demande' if held else 'le site du SIA ne répond pas'))      # le texte de l'exception n'est écrit nulle part
        return {**env.failed('the SIA site did not answer'), 'cause': 'network', 'host': SITE_HOST, **held}
    return None


def _read_ead(env):
    """Lit dans EAD Basic les procédures d'UN terrain, par LA porte (aip.ead_take.read_aerodrome, SOG-0825 : la suspension de 24 h lue avant le secret et écrite après un refus, les bornes, « Arrêter » ;
    cache local data/local/ead/, jamais publié), puis, s'il y en a un écrit par CE travail, le document des pages lues par OCR (<OACI>.ocr.json : un reste d'une lecture ancienne est ignoré). Le journal,
    l'avancement et les avertissements sortent nettoyés du secret par la porte. Rend { docs, formats, warnings, dropped, extra } ou un résultat final (la porte dit pourquoi : son état en `reason`)."""
    from aip import ead_take
    t0 = time.time()
    out = os.path.join(env.data, 'local', 'ead')
    os.makedirs(out, exist_ok=True)
    try:
        doc, clean = ead_take.read_aerodrome(env.data, env.ctx['secrets'], env.icao, out, say=env.say, step=lambda text, done, total, unit='documents': env.step(text, done, total, unit),
                                             cancelled=env.job.cancelled, library_factory=env.ctx.get('ead_library'))
    except ead_take.EadError as e:
        if e.state in ('cancelled', 'no-credentials'):
            return {'ok': False, 'reason': e.state}
        return {'ok': False, 'reason': e.state, 'message': e.message, **({'until': e.until} if e.until else {})}
    ocr = None
    ocr_path = os.path.join(out, f'{env.icao}.ocr.json')
    if os.path.isfile(ocr_path) and os.stat(ocr_path).st_mtime >= t0 - 1:          # écrit par CE travail
        with open(ocr_path, encoding='utf-8') as f:
            ocr = json.load(f)
    docs = [d for d in (doc, ocr) if d]
    return {'docs': docs, 'formats': [f for d in docs for f in d.get('formats', [])], 'warnings': [clean(w) for d in docs for w in d.get('warnings', [])], 'dropped': [],
            'extra': {'ocr': bool(ocr and ocr.get('procedures'))}}


UNKNOWN_CYCLE = '1970-01-01'      # le cycle d'un paquet dont le nom ne dit pas de date : une date très ancienne, jamais celle du jour (le lecteur sert ces SID « outdated »), et `cycle_unknown` sur la source


def _read_ukpkg(env):
    """Lit les procédures d'UN aérodrome du Royaume-Uni dans le PAQUET eAIP de NATS posé à la main sous un dossier de l'utilisateur (SOG-0374, SOG-0499 ; tools/uk_package.py, proc_uk_sid.py, proc_uk_iac.py). Le paquet est reconnu par sa FORME dans les dossiers que le lanceur connaît (ctx['downloads'], jamais un chemin venu
    de la page) ; seules les cartes utiles de l'aérodrome (SID, tables de codage, approches ; au plus uk_package.MAX_PROCEDURE_CHARTS) sont recopiées dans data/local/upload/ (sous un nom canonique, ≤ 4 Mo chacune), puis lues dans le sous-processus borné de pdf_guard : les tables de codage et les approches par leurs LIGNES ordonnées par la
    position (tools/pdf_rows_child.py, le même protocole que le sous-processus de pdf_guard), les anciennes cartes SID dessinées par leur COUCHE TEXTE brute (la première page). Une SID lue sans table de codage reste « lue en partie » (point de sortie, piste, niveau ; tracé non lu, statut `check`, champ `partial`) ; une table de codage donne la fiche
    complète et l'emporte sur la lecture partielle de la même SID ; une carte d'approche sans table rend ses FAITS (profil ILS) et un axe indicatif, jamais une procédure complète ; une carte qu'aucune lecture ne reconnaît est dite (formats, avertissements), jamais perdue en silence.
    Rend { docs, formats, warnings, dropped, extra } ou un résultat final (aucun paquet : 'no-package' ; aucune carte : 'no-tables')."""
    import pdf_guard
    import personal_use
    import proc_manual
    import proc_records
    import proc_uk_sid
    import proc_uk_iac
    import uk_package
    if not personal_use.certified(env.data):      # NATS : « usage personnel » (SOG-0238) : la coche est CELLE DU LANCEUR (data/local/personal_use.json) ; sans elle, rien n'est lu ni écrit : ces points iraient dans proc/manual/ et dans le commit de data/, donc au groupe
        return {'ok': False, 'reason': 'not-personal', 'message': 'the personal-use box is not ticked on this workstation (Settings): the UK package is read for personal use only'}
    try:
        pdf_guard.require('text')      # la bibliothèque d'abord : rien n'est posé dans data/local/upload/ si elle manque ou est trop ancienne
    except pdf_guard.PdfError as e:
        return {'ok': False, 'reason': 'failed', 'message': str(e.args[1] if len(e.args) > 1 else e)}
    downloads = env.ctx.get('downloads')
    roots = uk_package.find(list(downloads()) if callable(downloads) else [])
    if not roots:
        return {'ok': False, 'reason': 'no-package', 'message': 'no UK eAIP package (NATS, « AIRAC … ») found in the download folders: unzip it under Downloads, then read again'}
    root = roots[-1]
    env.say(f'{env.icao}: paquet du Royaume-Uni trouvé')      # jamais le nom du dossier de l'utilisateur
    try:
        page = uk_package.aerodrome_page(root, env.icao)
        index = uk_package.chart_index(page, env.icao)      # toutes les cartes de la page : le bloc `charts` du fichier (liens en ligne, lot B)
        charts = uk_package.procedure_charts(index)
    except ValueError as e:
        return {'ok': False, 'reason': 'no-tables', 'message': str(e)}
    if len(charts) > uk_package.MAX_PROCEDURE_CHARTS:      # trop de documents : rien n'est recopié ni lu (jamais une sélection tronquée en silence)
        return env.failed('too many procedure documents in this aerodrome: nothing copied or read')
    if not charts:
        return {'ok': False, 'reason': 'no-tables'}
    dest = os.path.join(env.data, 'local', 'upload')
    done, refused = uk_package.copy_charts(root, env.icao, charts, dest, limit=uk_package.MAX_PROCEDURE_CHARTS)
    procedures, warnings, formats, origin, pages, profiles = [], list(refused), [], {}, {}, []      # origin : la carte d'où chaque fiche est lue (id(fiche) → entrée de l'index) ; pages : les lignes des cartes à tables ; profiles : les faits des cartes d'approche
    day = uk_package.page_date(page) or uk_package.package_date(root)      # la date d'entrée en vigueur lue dans la page de l'aérodrome (meta EM.effectiveDateStart), sinon celle du nom du dossier ; réelle et ≤ aujourd'hui ; None sinon : cycle INCONNU, jamais la date du jour
    runway_data = uk_package.runways(page, env.icao)      # les seuils et les axes vrais PUBLIÉS (AD 2.12) : la seule source des positions de l'axe d'une approche, jamais le dessin
    partial_charts = {c['label'] for c in uk_package.sid_charts(index)}      # les anciennes cartes SID dessinées : lues par leur texte brut, première page seulement
    for k, chart in enumerate(charts):
        name = uk_package.canonical(env.icao, chart)
        env.step(f'{env.icao}: {chart["label"]}', k, len(charts), 'cartes')
        if name not in done:
            formats.append({'file': name, 'ok': False, 'reason': 'copy'})
            continue
        legacy = chart['label'] in partial_charts      # sinon : une table de codage ou une approche, lue par lignes ordonnées
        try:
            options = {} if legacy else {'child': os.path.join(TOOLS, 'pdf_rows_child.py')}      # le sous-processus des lignes ordonnées est un script de CE dépôt (jamais un chemin venu d'ailleurs), lancé par pdf_guard avec ses bornes (python -I, mémoire, délai, dossier vide)
            read = pdf_guard.read_text(env.data, os.path.join(dest, name), 0,
                                       1 if legacy else pdf_guard.MAX_PAGES, **options)
        except pdf_guard.PdfError as e:
            if e.args and e.args[0] in ('missing', 'version'):      # la bibliothèque optionnelle manque : un résultat final qui dit la commande (jamais une liste de cartes illisibles)
                return {'ok': False, 'reason': 'failed', 'message': str(e.args[1] if len(e.args) > 1 else e)}
            warnings.append(f'{chart["label"]}: {e}')
            formats.append({'file': name, 'ok': False, 'reason': 'pdf'})
            continue
        if not legacy:      # tables de codage et approches : jamais promues à une procédure complète sans table (cartes d'approche : faits et axe indicatif)
            rows = [text.splitlines() for text in read['texts']]
            iac = [proc_uk_iac.read_chart(r, env.icao, runway_data, name, day or UNKNOWN_CYCLE) for r in rows]
            iac = [p for p in iac if p]
            facts = [proc_uk_iac.read_profile(r, env.icao, name, day or UNKNOWN_CYCLE) for r in rows]
            facts = [p for p in facts if p]
            profiles += facts
            if not iac:
                iac = [p for p in (proc_uk_iac.profile_record(f, runway_data) for f in facts) if p]
            if iac or facts:
                procedures += iac
                formats.append({'file': name, 'ok': True, 'procedures': len(iac), 'layout': 'uk-iac-profile', 'scope': 'partial-profile-facts'})
            else:
                pages[name] = rows
            if read['pages'] > len(read['texts']):      # un PDF plus long que la limite de lecture : les pages au-delà ne sont pas lues, et le disent
                warnings.append(f'{chart["label"]}: pages beyond the PDF read limit were not read')
                formats.append({'file': name, 'ok': False, 'reason': 'pages'})
            continue
        found, why = proc_uk_sid.read_chart(read['texts'][0] if read['texts'] else '', chart['title'], env.icao)
        for p in found:
            origin[id(p)] = chart      # la carte d'où CETTE fiche est lue (SOG-0499 : une SID lue par ses blocs vient d'une carte dont le titre ne la nomme pas forcément)
        procedures += found
        warnings += why
        # une carte dont le texte ne donne aucune SID : code `no-table` (« carte sans table », proc_geometry.PAGE_CODES) — jamais « table non reconnue », aucune table n'est attendue sur une carte (essai de l'utilisateur sur EGGW, 18/11)
        formats.append({'file': name, 'ok': bool(found), 'procedures': len(found), **({} if found else {'reason': 'no-table'})})
    if pages:
        tables = proc_records.build_pdf_dir(env.icao, list(pages), lambda name: pages[name], day or UNKNOWN_CYCLE)
        procedures += tables['procedures']
        formats += tables['formats']
        warnings += tables['warnings']
    by_file = {uk_package.canonical(env.icao, c): c for c in charts}      # la carte d'une fiche : son fichier canonique (le nom vient de l'index, en chiffres)
    for p in procedures:
        chart = origin.get(id(p)) or by_file.get(p.get('source', {}).get('file')) or chart_of(p, charts)      # la carte lue, sinon son fichier, sinon celle dont le titre porte le désignateur
        at = p.get('source', {}).get('at')
        p['source'] = {'kind': 'ukpkg', 'ref': 'ukpkg', 'file': uk_package.canonical(env.icao, chart) if chart else None,
                       'cycle': day or UNKNOWN_CYCLE, 'at': at,
                       'chart': uk_package.chart_path(chart) if chart else None,      # « graphics/<chiffres>.pdf » : le lien « Carte » de la fiche (aerodb.js chartUrl), sous la base du fichier
                       **({} if day else {'cycle_unknown': True})}
    # une fiche complète (table de codage) l'emporte sur l'interprétation partielle d'un seul point de la même SID
    procedures = proc_manual.merge({'procedures': []}, {'procedures': procedures})['procedures']
    if not procedures:
        return {'docs': [], 'formats': formats, 'warnings': warnings, 'dropped': [], 'extra': {}}
    doc = {'schema': 1, 'icao': env.icao, 'cycle': day or UNKNOWN_CYCLE, 'updated_at': None,
           'procedures': procedures, 'formats': formats, 'warnings': warnings, 'approach_profiles': profiles,
           'notice': "Source : paquet eAIP du Royaume-Uni (NATS) posé à la main ; tables de codage lues par leur texte natif ; cartes sans table signalées ; SID sans codage lues en partie, tracé non lu. Données NON OPÉRATIONNELLES : simulation seulement."}
    if day:      # cycle connu : les liens vers les cartes EN LIGNE (base composée du cycle, chemins en chiffres) ; cycle inconnu : aucune clé `charts`
        doc['charts'] = uk_package.charts_block(index, day)
    return {'docs': [doc], 'formats': formats, 'warnings': warnings, 'dropped': [],
            'extra': {'partial': sum(bool(p.get('partial')) for p in procedures), 'cycleKnown': bool(day)}}


def chart_of(proc, charts):
    """La carte (entrée de l'index) d'où vient une SID : la première dont le titre porte son désignateur ; None sinon."""
    import proc_uk_sid
    for c in charts:
        if any(d['name'] == proc['name'] for d in proc_uk_sid.designators(c['title'])):
            return c
    return None


def name_of(proc, charts, icao):
    """Le nom canonique de la carte d'où vient une SID (son désignateur est dans le titre de la carte : chart_of)."""
    import uk_package
    c = chart_of(proc, charts)
    return uk_package.canonical(icao, c) if c else None


def _commit_message(source, icao):
    return (f":card_file_box: Procédures {icao} lues dans l'eAIP du SIA (à la demande)" if source == 'eaip' else
            f':card_file_box: Procédures {icao} lues dans le paquet eAIP du Royaume-Uni (tables et cartes, à la demande)' if source == 'ukpkg' else
            f':card_file_box: Procédures {icao} lues dans EAD Basic (à la demande, non opérationnelles)')


# La table des sources : qui lit quel État, et ce qui change d'une lecture à l'autre. Le reste du travail est commun.
SOURCES = {
    'eaip': {
        'verb': 'eaip-fetch',
        'states': None,
        'sia': True,                   # les terrains que le SIA publie (la France et son outre-mer : proc_sia.region_of), et eux seuls : son eAIP est publié sans compte (jamais EAD, dont l'échantillon est une édition de 2015)
        'account': False,              # aucun identifiant
        'read': _read_eaip,
        'explain': _explain_eaip,      # les erreurs HTTP de l'eAIP, dites en clair
        'screen': False,               # les tables du SIA impriment le cap magnétique : proc_geometry le contrôle déjà pendant la lecture, pas de second contrôle à la main
        'replace_source': 'eaip',      # une relecture REMPLACE la précédente de la même source (ses identifiants d'avant ne restent pas à côté des nouveaux)
        'detailed_failure': False,     # « rien de lu » : le message court (la page du SIA est lue d'un bloc)
    },
    'ead': {
        'verb': 'ead-fetch',
        'states': None,                # tout autre État que la page a choisi (EAD_STATES « read ») ; le lanceur ne recontrôle pas EAD_STATES
        'sia': False,                  # … sauf les terrains du SIA (la France et son outre-mer), qui ne sont JAMAIS lus par EAD : ead-fetch refuse un code que proc_sia.region_of connaît (la règle des États est ici, à un seul endroit)
        'account': True,               # <secrets>/ead.json ou EAD_USER / EAD_PASSWORD
        'read': _read_ead,
        'explain': None,
        'screen': True,                # proc_manual.screen : une lecture qui échoue au contrôle de géométrie est refusée seule (voir proc_geometry)
        'replace_source': None,
        'detailed_failure': True,      # « rien de lu » : combien de documents et de pages vus, lus, et pourquoi pas
    },
    'ukpkg': {
        'verb': 'ukpkg-fetch',
        'states': 'EG',                # les aérodromes du Royaume-Uni seulement (le paquet est celui de NATS)
        'sia': False,
        'account': False,              # aucun identifiant : un paquet posé à la main
        'read': _read_ukpkg,
        'explain': None,
        'screen': True,                # proc_manual.screen : statut check, type SID, un point (aucun tronçon : pas de contrôle de géométrie)
        'replace_source': 'ukpkg',     # une relecture REMPLACE la précédente de la même source
        'merge_other': True,           # le fichier de l'aérodrome porte déjà d'autres procédures (STAR, approches lues dans EAD Basic) : elles sont GARDÉES, ces SID s'y ajoutent par identifiant
        'detailed_failure': True,
    },
}
MIN_GAP = {('proc', 'ead-fetch'): 30}


def check_icao(source):
    """Contrôle d'arguments d'un verbe (→ 400 si None) : { 'icao': 4 caractères [A-Z0-9] } et rien d'autre ; une liste (« LFBD,LFBO »), un joker, un champ en plus sont refusés (EAD Basic ne se
    lit pas en masse) ; et, pour une source qui n'a qu'un État (`states`), un code de cet État seulement."""
    states, excluded, sia = SOURCES[source]['states'], SOURCES[source].get('not_states'), SOURCES[source].get('sia')

    def check(a):
        if not isinstance(a, dict) or set(a) != {'icao'} or not isinstance(a['icao'], str):
            return None
        icao = a['icao'].strip().upper()
        if not re.fullmatch(r'[A-Z0-9]{4}', icao) or (states and not icao.startswith(states)) or (excluded and icao.startswith(excluded)):
            return None
        if sia is not None:
            import proc_sia
            if (proc_sia.region_of(icao) is not None) != sia:
                return None
        return {'icao': icao}
    return check


def _installed_file(data, icao):
    """Le fichier du terrain tel que proc_manual.install vient de l'écrire (data/proc/manual/<OACI>.json), relu sur le disque ; None s'il ne se lit pas. Rendu dans le résultat du travail
    (`file`) : aerodb le sert tout de suite, sans attendre que sa copie de lecture rattrape."""
    try:
        with open(os.path.join(data, 'proc', 'manual', f'{icao}.json'), encoding='utf-8') as f:
            doc = json.load(f)
        return doc if isinstance(doc, dict) and isinstance(doc.get('procedures'), list) else None
    except (OSError, ValueError):
        return None


def _summary(stats):
    """Ligne de journal d'un compte rendu `stats` : « 18 procédure(s) installée(s) ; 22 page(s) lue(s) sur 22, 4 non lue(s) … ». Les motifs sont des codes dans `stats` (proc_geometry), dits ici en
    texte : la console seule porte des phrases."""
    import proc_geometry as G
    why = '; '.join(f'{G.phrase(t)} ×{n}' for t, n in stats.get('reasons', []))
    return (f'{stats.get("procedures", 0)} procédure(s) installée(s) ; {stats.get("read", 0)} page(s) lue(s) sur {stats.get("pages", 0)}, {stats.get("rejected", 0)} non lue(s)'
            f'{"; " + str(stats["doubt"]) + " à vérifier (statut doubt, gardées dans le fichier)" if stats.get("doubt") else ""}'
            f'{"; " + str(stats["dropped"]) + " retirée(s)" if stats.get("dropped") else ""}{" (motifs : " + why + ")" if why else ""}')


def _nothing_read(formats, stats):
    """Message de l'échec « rien de lu » : combien de documents et de pages ont été vus, combien lus, et les motifs les plus fréquents des autres (« 31 document(s), 0 of 31 page(s) read
    (mise en page non reconnue ×31) ») ; Fuel l'affiche tel quel après la raison, c'est tout ce que l'utilisateur voit d'une lecture qui n'a rien donné."""
    import proc_geometry as G
    docs = len({f.get('file') for f in formats if f.get('file')})
    why = '; '.join(f'{G.phrase(t)} ×{n}' for t, n in stats.get('reasons', [])[:2])
    return f'no procedure could be read for this aerodrome: {docs} document(s), {stats.get("read", 0)} of {stats.get("pages", 0)} page(s) read' + (f' ({why})' if why else '')


def _none_read_fields(formats, stats):
    """SOG-0433 : l'échec « rien de lu » en codes : { code: 'none-read', counts: { docs, read, pages }, reasons: [[code, n], …] } — des ENTIERS et des CODES (une liste fermée : proc_geometry.PAGE_CODES pour une page non lue, proc_geometry.CODES pour une procédure à vérifier ou retirée, 'other' sinon), jamais une phrase ;
    `reasons` : les trois motifs les plus fréquents (ceux de `stats.reasons`)."""
    docs = len({f.get('file') for f in formats if f.get('file')})
    return {'code': 'none-read', 'counts': {'docs': docs, 'read': int(stats.get('read', 0)), 'pages': int(stats.get('pages', 0))}, 'reasons': [[str(k), int(n)] for k, n in stats.get('reasons', [])[:3]]}


def _all_refused_fields(formats, stats, refused_codes):
    """SOG-0374 (c) : l'échec « tout refusé » (chaque procédure lue refusée par le contrôle par procédure, proc_manual.screen) en codes, frère de _none_read_fields :
    { code: 'all-refused', counts: { docs, read, pages, refused }, reasons: [[code, n], …] } — des ENTIERS (documents distincts, pages lues, pages vues, procédures refusées) et des CODES
    (proc_manual.screen_codes : « geometry », « no-legs »), au plus trois, le plus fréquent d'abord ; jamais une phrase. `refused_codes` : { code: nombre } cumulé sur les documents."""
    docs = len({f.get('file') for f in formats if f.get('file')})
    top = sorted(((str(k), int(n)) for k, n in refused_codes.items() if int(n) > 0), key=lambda kv: (-kv[1], kv[0]))[:3]
    return {'code': 'all-refused', 'counts': {'docs': docs, 'read': int(stats.get('read', 0)), 'pages': int(stats.get('pages', 0)), 'refused': sum(int(n) for n in refused_codes.values())},
            'reasons': [[k, n] for k, n in top]}


def fetch(name):
    """Le travail de la source `name` (une clé de SOURCES) : fn(job, args, ctx)."""
    src = SOURCES[name]

    def run(job, args, ctx):
        icao = args['icao']
        data = ctx['data']
        if regen_jobs.merge_pending(ctx):                  # rien n'est écrit dans data/ tant qu'une fusion y attend (aerodb lit « failed » et son message)
            return {'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing installed; "Synchronise" settles it'}
        if src['account'] and not ctx.get('secrets'):      # jamais un dossier relatif ; l'accès lui-même n'est lu que par la porte de l'EAD (SOG-0825 : jamais pendant une suspension)
            return {'ok': False, 'reason': 'no-credentials'}
        import proc_geometry as G
        import proc_manual
        import proc_records
        env = Env(job, icao, ctx)
        stats = None                                       # les comptes de ce qui a été vu, rendus aussi quand la lecture échoue (aerodb les passe : { ok: false, reason: 'failed', message, stats })
        try:
            got = src['read'](env)
            if 'docs' not in got:                          # un résultat final de la lecture : connexion refusée, aucune table de codage
                return got
            if job.cancelled():
                raise _Cancelled()
            todo, warnings, formats, dropped = [d for d in got['docs'] if d.get('procedures')], got['warnings'], got['formats'], got['dropped']

            def count(installed):
                return proc_records.stats_of(formats, installed, dropped, G.doubt_codes(p for d in todo for p in d['procedures']))
            stats = count(0)                               # sans procédure installée ; remplacé par le compte final en cas de succès
            if not todo:
                job.log(env.clean(_summary(stats)))
                kept = False
                for d in got['docs']:                      # LFOE (12/11) : « aucune procédure lue » ne perd plus les PISTES : la page AD 2.12 les a rendues, le fichier du terrain est écrit sans procédure (cartes, pistes, comptes) ; le travail dit toujours l'échec
                    if d.get('icao') == icao and d.get('runways') and not any(p.get('icao') != icao for p in d.get('procedures') or []):
                        try:
                            proc_manual.install({**d, 'procedures': []}, os.path.join(data, 'proc'), replace=False, replace_source=src['replace_source'])
                            kept = True
                        except (SystemExit, OSError, ValueError):
                            pass
                if kept:
                    job.log(f'{icao}: aucune procédure lue ; les pistes de l’AIP sont gardées dans le fichier du terrain')
                res = env.failed(_nothing_read(formats, stats) if src['detailed_failure'] else 'no procedure could be read for this aerodrome', warnings, stats)
                res.update(_none_read_fields(formats, stats))      # SOG-0433 : le même échec en CODES et en nombres (l'écran l'écrit dans la langue de l'utilisateur ; `message` reste la phrase anglaise de repli)
                return {**res, 'runwaysKept': True} if kept else res
            if src['screen']:
                refused, refused_codes = [], {}
                for k, d in enumerate(todo):               # ce que fait proc_manual.main() avant d'installer : le fichier, puis chaque procédure (une lecture à la main qui échoue est refusée seule)
                    problems = proc_manual.file_problems(d)
                    if problems:
                        job.log(env.clean(_summary(stats)))
                        return env.failed('interpretation file refused: ' + '; '.join(problems[:3]), warnings, stats)
                    for code, n in proc_manual.screen_codes(d).items():      # SOG-0374 (c) : les refus comptés par code, pour l'échec « tout refusé »
                        refused_codes[code] = refused_codes.get(code, 0) + n
                    todo[k], bad = proc_manual.screen(d)
                    refused += bad
                warnings += [f'REFUSÉE: {x}' for x in refused]
                todo = [d for d in todo if d['procedures']]
                stats = count(0)
                if not todo:                               # plus aucune procédure : le fichier n'est refusé que s'il n'en reste aucune
                    job.log(env.clean(_summary(stats)))
                    res = env.failed('geometry check failed: ' + '; '.join(refused[:3]), warnings, stats)
                    res.update(_all_refused_fields(formats, stats, refused_codes))      # SOG-0374 (c) : le même échec en CODES et en entiers (l'écran l'écrit dans la langue de l'utilisateur ; `message` reste la phrase anglaise de repli)
                    return res
            wrong = [d for d in todo if d.get('icao') != icao or any(p.get('icao') != icao for p in d['procedures'])]
            if wrong:                                      # le fichier écrit doit être celui que commit_outputs valide (proc/manual/<OACI>.json) : celui du terrain demandé, et d'aucun autre
                job.log(env.clean(_summary(stats)))
                return env.failed(f"the file read is not {icao}'s (aerodrome {wrong[0].get('icao')!r} in the document): nothing installed", warnings, stats)
            installed = 0
            env.say(f'{icao}: installation de {sum(len(d["procedures"]) for d in todo)} procédure(s)')
            for d in todo:
                try:
                    proc_manual.install(d, os.path.join(data, 'proc'), replace=bool(src.get('merge_other')), replace_source=src['replace_source'])
                    installed += len(d['procedures'])
                except SystemExit as e:                    # procédures d'une autre source dans le fichier du terrain : rien n'est écrit
                    if not installed:
                        return env.failed(e, warnings, stats)
                    warnings.append(str(e))                # le premier document est déjà installé : le suivant est signalé
        except _Cancelled:
            return {'ok': False, 'reason': 'cancelled'}
        except (SystemExit, Exception) as e:               # réseau (URLError, délai), pypdf manquant (SystemExit), PDF illisible, HTTP de l'eAIP…
            return (src['explain'] and src['explain'](env, e)) or env.failed(e, stats=stats)
        # une fois les fichiers écrits, le travail va jusqu'au commit (sinon data/ resterait sali) ; le commit est celui du socle, de l'auteur de la page, sans push
        done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), [f'proc/manual/{icao}.json', 'proc/manual/index.json'], _commit_message(name, icao))
        if done.get('warning'):
            warnings.append('git: ' + done['warning'])
        stats = count(installed)                           # pages = documents lus (une entrée par page de tableau vue)
        job.log(env.clean(_summary(stats)))
        return {'ok': True, 'icao': icao, 'procedures': installed, 'warnings': [env.clean(w) for w in warnings][:50], 'commit': done.get('commit'), 'source': name, 'stats': stats,
                'file': _installed_file(data, icao), **got['extra']}
    run.__name__ = f'fetch_{name}'
    return run


def _with_charts(fn):
    """SOG-0941 (2) : la lecture d'un terrain de l'eAIP du SIA peut poser des cartes : `chartsNext` quand une carte nouvelle est là, quoi que dise la lecture des procédures (jamais sur un arrêt)."""
    def run(job, args, ctx):
        before = regen_jobs.chart_names(ctx)
        res = fn(job, args, ctx)
        if isinstance(res, dict) and res.get('reason') != 'cancelled' and not job.cancelled() and regen_jobs.new_charts(ctx, before):
            res = {**res, 'chartsNext': True}
        return res
    run.__name__ = fn.__name__
    return run


VERBS = {('proc', src['verb']): (_with_charts(fetch(name)) if src['verb'] == 'eaip-fetch' else fetch(name), check_icao(name)) for name, src in SOURCES.items()}


def _with_vac_index(fn):
    """SOG-0948 : la lecture à la demande d'un terrain français commence par l'index des cartes VAC du cycle qu'elle lira (`_vac_index`, une demande par cycle, jamais par terrain : un échec n'est pas redemandé avant VAC_RETRY s) ;
    l'échec est dit dans `notices` ([{ code }], jamais dans `warnings` : les textes de ce champ sont montrés tels quels) et ne fait jamais échouer la lecture."""
    def run(job, args, ctx):
        notice = None
        try:      # la préparation ne fait jamais échouer la lecture : un dossier de cycle illisible, un code étrange → pas d'index demandé, la lecture dit elle-même ce qu'elle trouve
            import proc_ead
            import proc_sia
            icao, data = str(args['icao']).strip().upper(), ctx['data']      # le code propre, comme check_icao
            if proc_sia.region_of(icao) in (None, 'FRANCE') and not regen_jobs.merge_pending(ctx):      # l'atlas VAC est celui du disque de la France métropolitaine
                calendar = proc_ead.lib_cycle(data)
                notice = _vac_index(job, data, proc_sia.local_cycle(os.path.join(data, 'local', 'eaip'), calendar, icao) or calendar, icao, quiet=True)
        except Exception:  # noqa: BLE001
            notice = None
        res = fn(job, args, ctx)
        return {**res, 'notices': [notice]} if notice and isinstance(res, dict) else res
    run.__name__ = fn.__name__
    return run


# --------------------------------------------------------------------------------- la lecture d'office (l'ouverture d'une fiche : l'utilisateur, 20 déc. 2026)
# La page peut lancer `proc/eaip-fetch` SANS geste (`auto: true` dans le corps du POST, tools/regen_jobs.py AUTO_OK) : la lecture cède alors la place à tout geste et reprend seule. Les CONDITIONS du verbe sont ici, tout en mémoire du lanceur
# (jamais le réseau ni le disque) : un terrain du SIA seulement (jamais EAD), UNE demande par terrain et par cycle, un échec rejoué UNE fois par session du lanceur, UN terrain à la fois ; une lecture cédée à un geste ou annulée n'est pas un échec.
AUTO_FAILS = 2          # le premier essai et un seul de plus
AUTO_RUN_TTL = 45 * 60      # une lecture d'office « en cours » qu'aucune fin n'a effacée est oubliée après ce temps : un peu plus que la durée d'un terrain (proc_sia.RECEIVE_SECONDS_MAX, 30 min)
AUTO_MEMORY = 500       # terrains gardés en mémoire (le plus ancien s'en va)
AUTO_CUTS = 2          # une tranche d'office INTERROMPUE deux fois par un geste dans la même session du lanceur ne repart plus d'office (`auto-gave-up`) : le pilote travaille, l'office se retire (l'ergonome, 24 déc. 2026)
AUTO_LIMIT = 200        # départs de lectures d'office dans une session du lanceur (Sécurisation : un pilote touche quelques dizaines de terrains ; la mémoire de 500 terrains n'est pas une borne de demandes)
_AUTO_STARTS = [0]      # les départs d'office de la session (une lecture cédée puis reprise compte chaque départ)
_LOCK = threading.Lock()
_AUTO = {}              # (dossier de données, cycle, OACI) -> { held: bool, fails: int }
_AUTO_RUN = [None]      # ((clé), horloge) de la lecture d'office en cours
_now = time.monotonic


def _auto_key(data, icao, cycle):
    import proc_ead
    return (os.path.realpath(data), cycle or proc_ead.lib_cycle(data), icao)


def auto_reason(data, icao, cycle=None):
    """None si une lecture d'office de ce terrain peut partir ; sinon le mot FERMÉ du refus : `auto-limit` (AUTO_LIMIT départs d'office dans cette session du lanceur : un bug de page qui parcourt une liste ne martèle pas le SIA ; le compte est celui du lanceur, jamais du
    corps), `auto-running` (une lecture d'office tourne déjà : un seul terrain à la fois), `auto-nothing` (ce terrain est déjà lu pour ce cycle), `auto-gave-up` (l'office a échoué deux fois et se retire : le geste reste possible) ou `auto-invalid` (un code qui n'est pas celui d'un terrain du SIA). Un mot, UNE cause. Mémoire seule : aucun réseau, aucun disque."""
    import proc_sia
    try:
        if not (isinstance(data, str) and data and isinstance(icao, str) and re.fullmatch(r'[A-Z0-9]{4}', icao) and proc_sia.region_of(icao)):
            return 'auto-invalid'
        key = _auto_key(data, icao, cycle)
    except (OSError, ValueError, TypeError):
        return 'auto-invalid'
    if _AUTO_STARTS[0] >= AUTO_LIMIT:
        return 'auto-limit'
    run = _AUTO_RUN[0]
    if run and _now() - run[1] < AUTO_RUN_TTL:      # une lecture d'office tourne : un seul terrain à la fois
        return 'auto-running'
    st = _AUTO.get(key) or {}
    if st.get('held'):      # un terrain lu reste lu
        return 'auto-nothing'
    return 'auto-gave-up' if st.get('fails', 0) >= AUTO_FAILS else None


def auto_allowed(data, icao, cycle=None):
    """Vrai si une lecture d'office de ce terrain peut partir (booléen strict : auto_reason est None)."""
    return auto_reason(data, icao, cycle) is None


def auto_claim(data, icao, cycle=None):
    """Juge ET marque « en cours » en UNE étape, sous un verrou (huit demandes au même instant : une seule est prise) : None si la lecture est prise, sinon le mot de refus d'auto_reason. La marque est celle de `_noting` ; `auto_release` la rend quand le travail ne part pas."""
    with _LOCK:
        why = auto_reason(data, icao, cycle)
        if why is None:
            _AUTO_RUN[0] = (_auto_key(data, icao, cycle), _now())
        return why


def auto_release(data, icao, cycle=None):
    """Rend la marque de `auto_claim` (le travail n'a pas démarré) ; la marque d'un autre terrain n'est jamais touchée."""
    with _LOCK:
        try:
            key = _auto_key(data, icao, cycle)
        except (OSError, ValueError, TypeError):
            return
        if _AUTO_RUN[0] and _AUTO_RUN[0][0] == key:
            _AUTO_RUN[0] = None


def _auto_note(key, res, cancelled):
    """Ce que la fin d'une lecture dit du terrain : lu (rien de plus à demander), sans table ou sans compte (la réponse ne changera pas : fermé), cédée ou annulée (rien : elle peut reprendre), sinon UN échec."""
    if cancelled or isinstance(res, dict) and res.get('reason') in ('cancelled', 'yielded', 'merge-pending'):
        return
    st = _AUTO.pop(key, None) or {'held': False, 'fails': 0}
    if isinstance(res, dict) and res.get('ok') is True:
        st['held'] = True
    elif isinstance(res, dict) and res.get('reason') in ('no-tables', 'no-credentials', 'site-refused'):
        st['fails'] = AUTO_FAILS
    else:
        st['fails'] += 1
    _AUTO[key] = st
    while len(_AUTO) > AUTO_MEMORY:
        _AUTO.pop(next(iter(_AUTO)))


def _noting(fn, cycle_of=None):
    """Le travail `fn` (job, args, ctx), avec la mémoire de la lecture d'office : une lecture lancée d'office (`job.auto`) est « en cours » le temps qu'elle tourne, et toute lecture de ce verbe note sa fin."""
    def run(job, args, ctx):
        try:
            import proc_ead
            key = _auto_key(ctx['data'], args['icao'], (cycle_of or proc_ead.lib_cycle)(ctx['data']))
        except (OSError, ValueError, TypeError, KeyError):
            return fn(job, args, ctx)
        auto = getattr(job, 'auto', False) is True
        if auto:
            with _LOCK:
                _AUTO_RUN[0] = (key, _now())
                _AUTO_STARTS[0] += 1
        res = None
        try:
            res = fn(job, args, ctx)
            return res
        finally:
            with _LOCK:      # l'état du terrain est écrit AVANT que la marque « en cours » soit effacée, sous le même verrou : une prise du même terrain ne voit jamais un état vierge entre les deux
                _auto_note(key, res, bool(getattr(job, 'cancelled', lambda: False)()))
                if auto and _AUTO_RUN[0] and _AUTO_RUN[0][0] == key:
                    _AUTO_RUN[0] = None
    run.__name__ = fn.__name__
    return run


# --- la mise à jour d'office d'UN pays, TRANCHE par tranche (le lot « ce dont le vol a besoin », 24 déc. 2026) : la MÊME mémoire des arrêts d'office que ci-dessus (_AUTO, _AUTO_RUN, _LOCK), la même « session » (un
# lancement du lanceur), les mêmes mots fermés (`auto-running`, `auto-nothing`, `auto-gave-up`, `auto-invalid`, `auto-limit`) et deux de plus, `manual`, `not-personal` ; la clé est (dossier de données, cycle AIRAC, 'zone:<pays>:<tranche>'). Une tranche publiée pour le cycle n'est jamais
# redemandée, un échec n'est rejoué qu'UNE fois, une mise à jour d'office à la fois ; un geste du pilote n'est JAMAIS arrêté par cette mémoire (elle ne juge que `auto`, regen_auto.claim) et son succès la remplit.
# Le PLAFOND de sécurité (Sécurisation P1) est en REQUÊTES PRÉVUES par (site, tranche) : regen/slices.py REQUEST_LIMIT, compté ici à chaque départ d'office, refus `auto-limit`.
_AUTO_REQ = {}          # (site, tranche) -> requêtes prévues par les départs d'office de la session


def _zone_key(data, zone, cycle=None):
    import aero_cycles
    return (os.path.realpath(data), cycle or str(aero_cycles.airac_start()), 'zone:' + zone)


def _slice_key(data, zone, slice_, cycle=None):
    return _zone_key(data, zone, cycle)[:2] + (f'zone:{zone}:{slice_}',)


def _catalogue():
    """(sources de la zone, catalogue) de base/fetch, ou None : lus dans l'espace du verbe enregistré, jamais une seconde copie du module."""
    import regen_jobs as R
    e = R.REGISTRY.get(('base', 'fetch'))
    g = e[0].__globals__ if e else None
    return (g['sources_of'], g['SOURCES']) if g and 'sources_of' in g and 'SOURCES' in g else None


def _country_todo(data, zone, slices, cycle=None):
    """(tranches à prendre, None) ou ([], mot fermé) pour une mise à jour d'office : `not-personal` (la source qui donne une tranche est sous licence, la coche d'usage personnel manque) ou `manual` (aucune source sans compte ne
    la donne, ou un paquet posé à la main : le pays reste proposé au geste), `auto-nothing` (toutes les tranches prenables sont déjà prises pour ce cycle), `auto-gave-up` (une tranche a échoué deux fois ou a été interrompue deux fois par un geste : l'office se retire, le geste reste possible), `auto-invalid` (le catalogue est illisible). Mémoire seule."""
    import importlib
    SL = importlib.import_module('regen.slices')
    cat = _catalogue()
    if cat is None:
        return [], 'auto-invalid'
    ids = cat[0](zone)
    got = SL.takeable(ids, cat[1], slices)
    if not got:
        return [], 'not-personal' if 'not-personal' in SL.left(ids, cat[1], slices).values() else 'manual'
    mem = {t: _AUTO.get(_slice_key(data, zone, t, cycle)) or {} for t in got}
    todo = [t for t in got if not mem[t].get('held') and mem[t].get('fails', 0) < AUTO_FAILS and mem[t].get('cuts', 0) < AUTO_CUTS]
    if todo:
        return todo, None
    return [], ('auto-gave-up' if any(not mem[t].get('held') for t in got) else 'auto-nothing')      # chaque tranche prenable est prise (rien à prendre) ou, pour l'une au moins, abandonnée d'office


def country_claim(data, zone, slices, cycle=None):
    """Juge ET marque « en cours » en UNE étape, sous le verrou (comme auto_claim) : None si la mise à jour est prise, sinon le mot fermé du refus : `auto-running` (une mise à jour ou une lecture d'office tourne déjà), `auto-nothing`, `auto-gave-up`, `auto-invalid` et `manual` (voir _country_todo), `auto-limit` (les requêtes prévues dépasseraient REQUEST_LIMIT pour un site et une tranche). Les requêtes ne sont comptées que pour une demande prise."""
    import importlib
    import net_hosts
    SL = importlib.import_module('regen.slices')
    with _LOCK:
        try:
            key = _zone_key(data, zone, cycle)
        except (OSError, ValueError, TypeError):
            return 'auto-invalid'
        run = _AUTO_RUN[0]
        if run and _now() - run[1] < AUTO_RUN_TTL:
            return 'auto-running'
        todo, why = _country_todo(data, zone, slices, cycle)
        if why:
            return why
        cat = _catalogue()
        want = SL.requests(cat[0](zone), cat[1], net_hosts.BASE_SOURCES, todo)
        if any(_AUTO_REQ.get(k, 0) + n > SL.REQUEST_LIMIT for k, n in want.items()):
            return 'auto-limit'
        for k, n in want.items():
            _AUTO_REQ[k] = _AUTO_REQ.get(k, 0) + n
        _AUTO_RUN[0] = (key, _now())
        return None


def _country_note(data, zone, slices, given, res, auto, cancelled):
    """Ce que la fin d'une mise à jour dit des tranches du pays (sous le verrou) : prise (publiée : plus rien à demander) ; pour une mise à jour d'OFFICE seulement, un échec en compte un ; cédée ou annulée (rien : elle
    peut reprendre). `given` : la demande portait `slices` (sinon elle visait le pays entier : un pays à jour vaut toutes ses tranches). Un geste n'inscrit que ses réussites."""
    import importlib
    SL = importlib.import_module('regen.slices')
    f = res.get('fetched') if isinstance(res, dict) else None
    after = (res.get('after') or {}).get(zone) if isinstance(res, dict) and isinstance(res.get('after'), dict) else None
    if cancelled or isinstance(res, dict) and res.get('reason') in ('cancelled', 'yielded', 'merge-pending'):
        if auto and cancelled:      # une coupure par un geste : aucun échec, mais la tranche compte une interruption (deux, et l'office s'en retire)
            for t in slices:
                key = _slice_key(data, zone, t)
                _AUTO[key] = {**{'held': False, 'fails': 0}, **(_AUTO.pop(key, None) or {})}
                _AUTO[key]['cuts'] = _AUTO[key].get('cuts', 0) + 1
        return
    cat = _catalogue()
    failed = {x.get('source') for x in (f.get('failed') or []) if isinstance(x, dict) and x.get('zone') == zone} if isinstance(f, dict) else set()
    for t in slices:
        key = _slice_key(data, zone, t)
        st = _AUTO.pop(key, None) or {'held': False, 'fails': 0}
        mine = SL.sources_for(cat[0](zone), cat[1], t) if cat else set()
        if given and isinstance(f, dict) and not (mine & failed) and mine:
            st['held'], st['fails'] = True, 0      # un succès (le geste aussi) lève l'arrêt d'office : la tranche est prise pour ce cycle
        elif not given and isinstance(after, dict) and after.get('state') == 'up-to-date':
            st['held'] = True
        elif auto and given and isinstance(f, dict) and mine & failed:
            st['fails'] += 1
        elif auto and not isinstance(f, dict):
            st['fails'] += 1
        _AUTO[key] = st
    if given and isinstance(f, dict) and cat:      # une source en bloc a apporté TOUT ce qu'elle porte (N2) : seulement ce que ses sources `download` ont réellement donné, jamais ce qu'un paquet manuel absent donnerait
        for s, layers in SL.plan(cat[0](zone), cat[1], slices).items():
            if layers is None and s not in failed:
                for t in SL.WHOLE[s][0]:
                    if t not in slices and (s, t) not in SL.PARTIAL:      # PARTIAL : le bloc ne donne pas toute la tranche (les zones P/R/D, pas les espaces contrôlés)
                        key = _slice_key(data, zone, t)
                        _AUTO[key] = {**{'held': False, 'fails': 0}, **(_AUTO.pop(key, None) or {}), 'held': True}
    while len(_AUTO) > AUTO_MEMORY:
        _AUTO.pop(next(iter(_AUTO)))


def country_noting(fn):
    """La mise à jour `fn` (job, args, ctx) de base/update, avec la mémoire des arrêts d'office : une mise à jour d'office d'UN pays (`job.auto`, regen_auto.country_form) est « en cours » le temps qu'elle tourne et ne prend que
    les tranches encore à prendre ; toute fin d'un pays (geste ou office) inscrit ce qu'elle a pris, à son heure et sous le même verrou."""
    def run(job, args, ctx):
        import importlib
        import regen_auto
        SL = importlib.import_module('regen.slices')
        data = ctx['data']
        try:
            zones = args['zones'] if isinstance(args, dict) and len(args['zones']) == 1 else None
            key = _zone_key(data, zones[0]) if zones else None
        except (OSError, ValueError, TypeError, KeyError):
            key = None
        if key is None:
            return fn(job, args, ctx)
        given = bool(args.get('slices'))
        auto = getattr(job, 'auto', False) is True and regen_auto.country_form(args)
        slices = list(args['slices']) if given else list(SL.TAKEN)
        given_slices = tuple(slices)
        if auto:
            with _LOCK:
                todo, why = _country_todo(data, zones[0], slices)
                _AUTO_RUN[0] = (key, _now())
            if not todo:      # entre le départ et ici, un geste a pris ce que l'office devait prendre : rien à faire
                with _LOCK:
                    if _AUTO_RUN[0] and _AUTO_RUN[0][0] == key:
                        _AUTO_RUN[0] = None
                return {'ok': True, 'fetched': None, 'before': {}, 'built': [], 'failed': [], 'waiting': [], 'notBuildable': [], 'upToDate': [], 'after': {}, 'nothing': True}
            slices, args = todo, {**args, 'slices': todo}
            cat = _catalogue()
            left = SL.left(cat[0](zones[0]), cat[1], list(given_slices)) if cat else {}
        res = None
        try:
            res = fn(job, args, ctx)
            if auto and isinstance(res, dict):
                res = {**res, 'slices': {'taken': todo, 'left': left}}      # ce qui part et ce qui reste au geste, avec son motif fermé (`manual`, `not-personal`)
            return res
        finally:
            with _LOCK:      # l'état du pays est écrit AVANT que la marque « en cours » soit effacée, sous le même verrou
                _country_note(data, zones[0], slices, given, res, bool(auto), bool(getattr(job, 'cancelled', lambda: False)()))
                if auto and _AUTO_RUN[0] and _AUTO_RUN[0][0] == key:
                    _AUTO_RUN[0] = None
    run.__name__ = getattr(fn, '__name__', 'update')
    return run


VERBS[('proc', 'eaip-fetch')] = (_noting(_with_vac_index(VERBS[('proc', 'eaip-fetch')][0])), VERBS[('proc', 'eaip-fetch')][1])


# ---------------------------------------------------------------------------------------------------- l'outre-mer du SIA (SOG-0054)
def regions(job, args, ctx):
    """`proc/regions` {} : l'adresse de l'eAIP de chaque région du SIA (FRANCE, PAC-P, PAC-N, RUN, CAR-SAM-NAM) pour le cycle en vigueur : data/proc/sia-regions.json = { schema, cycle, updated_at,
    regions: { <RÉGION>: { date (celle de son dossier AIRAC, lue dans sa page d'accueil), base (…/<RÉGION>/AIRAC-<date>/html/eAIP/) } } } et UN commit. Une demande par région, une pause entre deux. aerodb s'en
    sert pour l'adresse de la page d'un terrain d'outre-mer (chartsUrl, chartUrl) sans que ce terrain ait été lu ; la date d'une région n'est pas sur le calendrier (RUN et CAR-SAM-NAM : un cycle de retard le 29 oct. 2026).
    Une région dont la page d'accueil ne se lit pas n'y est pas (dite) ; rien de lu : « failed », rien n'est écrit. Résultat { ok, cycle, regions: [noms], missing: [noms], commit, warnings }."""
    import proc_ead
    import proc_sia
    data = ctx['data']
    if regional_pending(ctx):
        return {'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing installed; "Synchronise" settles it'}
    cycle = proc_ead.lib_cycle(data)
    found, missing = {}, []
    for k, region in enumerate(proc_sia.SIA_REGIONS):
        if job.cancelled():
            return {'ok': False, 'reason': 'cancelled'}
        job.step(f'{region}: page d’accueil', k, len(proc_sia.SIA_REGIONS), 'régions')
        url = proc_sia.region_eaip(cycle, region)
        if url:
            found[region] = {'date': proc_sia.AIRAC_IN_URL.search(url).group(1), 'base': url + '/html/eAIP/'}
        else:
            missing.append(region)
        time.sleep(EAIP_PAUSE)
    if not found:
        return {'ok': False, 'reason': 'failed', 'message': 'no region page of the SIA eAIP could be read (the disc of this cycle is not published yet?)', 'warnings': [f'{r}: page non lue' for r in missing]}
    path = os.path.join(data, 'proc', 'sia-regions.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'schema': 1, 'cycle': cycle, 'updated_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'regions': found}, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, path)
    done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), ['proc/sia-regions.json'], f":card_file_box: Eaip du SIA par région, cycle {cycle} : {', '.join(found)}")
    warnings = [f'{r}: page d’accueil non lue, région absente du fichier' for r in missing] + ([f'git: {done["warning"]}'] if done.get('warning') else [])
    return {'ok': True, 'cycle': cycle, 'regions': sorted(found), 'missing': missing, 'commit': done.get('commit'), 'warnings': warnings}


def regional_pending(ctx):
    return regen_jobs.merge_pending(ctx)


VERBS[('proc', 'regions')] = (regions, lambda a: {} if a == {} else None)


# ---------------------------------------------------------------------------------------------------- par État (V3 § 10.34 A1)
# Trois verbes au contrat de base/* pour le module Données, un élément par État (préfixe OACI : LF, K), le cycle en vigueur :
#   · proc/fetch { states } : les documents du cycle dans le cache du poste, jamais versionné — LF : page AD 2 et PDF de chaque terrain du
#     menu de l'eAIP du SIA (data/local/eaip/<cycle>/, proc_sia.download_aerodrome ; une pause entre deux terrains) ; K : le CIFP de la FAA
#     (data/local/cifp/<cycle>/CIFP_<aammjj>.zip) ; un État d'EAD Basic : refusé sans aucun appel (« ead-per-aerodrome » : un terrain par
#     geste, jamais en masse, frame/aerodb/EAD_BASIC.md § 1 ; le geste reste proc/ead-fetch) ; un autre préfixe : « no-source » ;
#   · proc/build { states } : depuis ce cache seul, proc/<cycle>/<OACI>.json et l'index du cycle (fusionné : les terrains des autres États
#     restent), UN commit par État ;
#   · proc/purge { states, dry } : le cache seulement (jamais proc/, proc/manual/ ni un fichier suivi), le plan d'abord.
# Vue : job.data['states'] = { <préfixe>: { state, done, total, error? } }.
STATES = {'LF': 'eaip', 'K': 'cifp'}
STATE = re.compile(r'[A-Z]{1,2}')
EAIP_PAUSE = 0.5
CIFP_URL = 'https://aeronav.faa.gov/Upload_313-d/cifp/{name}'
MIN_GAP[('proc', 'fetch')] = 30


def check_states(a):
    """{ states: [préfixes] } ; None si la liste est vide ou un préfixe n'en est pas un."""
    s = a.get('states')
    if not isinstance(s, list) or not s or len(s) > 40 or not all(isinstance(x, str) and STATE.fullmatch(x) for x in s):
        return None
    return {'states': sorted(set(s))}


def check_states_purge(a):
    b = check_states(a)
    return b and {**b, 'dry': a.get('dry', True) is not False}


def _cycle(data):
    import proc_ead
    return proc_ead.lib_cycle(data)  # cycle en vigueur (calendrier de 28 jours)


def _cifp_name(cycle):
    y, m, d = cycle.split('-')
    return f'CIFP_{y[2:]}{m}{d}.zip'


def _get(url, timeout=120):
    """Les octets d'une adresse calculée ici (eAIP du SIA, CIFP de la FAA) : plafonnée, redirection vers un autre hôte refusée ; une
    erreur HTTP lève OSError."""
    status, body = regen_jobs.download(url, timeout)
    if status != 200:
        raise OSError(f'http-{status}')
    return body


GET = _get  # remplacé par les essais (aucun appel réel)


class _States:
    def __init__(self, job, states):
        self.job = job
        job.data['states'] = {s: {'state': 'waiting', 'done': 0, 'total': 0} for s in states}

    def set(self, s, **kw):
        self.job.data['states'][s] = {**self.job.data['states'][s], **kw}


def _ead_states():
    """Les États lus par EAD Basic (frame/aerodb : EAD_STATES « read »), d'après le catalogue ; [] s'il est illisible."""
    try:
        with open(os.path.join(os.path.dirname(TOOLS), 'frame', 'aerodb', 'catalogue.js'), encoding='utf-8') as f:
            text = f.read()
        return sorted(set(re.findall(r"\b([A-Z]{2}):\s*\{[^}]*outcome:\s*'read'", text)))
    except OSError:
        return []


def _built_current(data, states, cycle):
    """Les États dont les procédures du cycle en vigueur sont déjà CONSTRUITES (data/proc/<cycle>/index.json, venu de ce poste ou du dépôt des données) : { préfixe: nombre de terrains }.
    C'est ce que la ligne de l'État dit « à jour » (state_records) : rien n'est à télécharger ni à reconstruire pour lui."""
    try:
        _cy, recs = state_records(data, [s for s in states if s in STATES], cycle)
    except (OSError, ValueError):
        return {}
    return {s: r['built']['aerodromes'] for s, r in recs.items() if r['state'] == 'up-to-date' and r.get('built') and r['built'].get('cycle') == cycle}


def states_fetch(job, args, ctx):
    """Verbe proc/fetch (voir l'en-tête de cette partie)."""
    import proc_sia
    data, cycle = ctx['data'], _cycle(ctx['data'])
    view, ead = _States(job, args['states']), set(_ead_states())
    charts = regen_jobs.chart_names(ctx)      # SOG-0941 (2) : ce qu'il y avait avant : seule une carte NOUVELLE met la lecture en file
    fetched = unchanged = 0
    crowded = []
    failed, current = [], _built_current(data, args['states'], cycle)
    asked = []      # SOG-0948: the warning of the VAC index, asked once for the cycle (never for a State up to date)
    for s in args['states']:
        if job.cancelled():
            break
        if s in current:      # une source « à jour » ne fait AUCUNE requête pour son État (9 déc. 2026) : ses procédures du cycle en vigueur sont déjà construites
            view.set(s, state='done', upToDate=True)
            job.log(f'{s} : à jour, procédures du cycle {cycle} déjà construites ({current[s]} terrain(s)) ; rien à télécharger')
            continue
        if s in ead:
            failed.append({'state': s, 'error': 'ead-per-aerodrome'})
            view.set(s, state='failed', error='ead-per-aerodrome')
            continue
        kind = STATES.get(s)
        if not kind:
            failed.append({'state': s, 'error': 'no-source'})
            view.set(s, state='failed', error='no-source')
            continue
        view.set(s, state='fetching')
        try:
            if kind == 'cifp':
                folder = os.path.join(data, 'local', 'cifp', cycle)
                os.makedirs(folder, exist_ok=True)
                dest = os.path.join(folder, _cifp_name(cycle))
                view.set(s, total=1)
                if os.path.isfile(dest) and os.path.getsize(dest) > 0:
                    unchanged += 1
                else:
                    job.step(f'{s}: {_cifp_name(cycle)}', 0, 1, 'files')
                    body = GET(CIFP_URL.format(name=_cifp_name(cycle)))
                    if not body.startswith(b'PK'):
                        raise ValueError('not-a-zip')
                    with open(dest + '.tmp', 'wb') as f:
                        f.write(body)
                    os.replace(dest + '.tmp', dest)
                    fetched += 1
                view.set(s, state='done', done=1)
            else:
                eaip = proc_sia.eaip_url(cycle)
                cache = os.path.join(data, 'local', 'eaip', cycle)
                os.makedirs(cache, exist_ok=True)
                look = {}
                took = _take_package(job, data, ctx, cycle, notes=look)      # une source locale d'abord : le paquet eAIP du SIA laissé dans un dossier du lanceur, recopié dans le cache
                for f in look.get('crowded', []):      # SOG-0895: one line per folder cut (the short name, never a path)
                    if f['folder'] not in [x['folder'] for x in crowded]:
                        crowded.append(f)
                        job.log(f"{s}: dossier {f['folder']} trop plein, seules les {f['n']} premières entrées sont regardées")
                if took:
                    job.log(f"{s}: paquet eAIP {took['name']} (cycle {took['cycle']}) : {took['copied']} fichier(s) repris, {took['unchanged']} déjà là")
                if not asked:      # SOG-0948: the index of the atlas of the cycle, once, before the aerodromes (the same one for the other States of the eAIP)
                    asked.append(_vac_index(job, data, cycle, s))
                menu, local = proc_sia.cache_page(cache, proc_sia.MENU_NAME, f'{eaip}/html/eAIP/{proc_sia.MENU_NAME}', GET)      # le menu gardé dans le cache : un cache complet ne fait aucune demande
                fetched += 0 if local else 1
                icaos = proc_sia.icao_list(menu.decode('utf-8', 'replace'))
                view.set(s, total=len(icaos))
                bad = 0
                for n, icao in enumerate(icaos):
                    if job.cancelled():
                        break
                    job.step(f'{s}: {icao}', n, len(icaos), 'aerodromes')
                    try:
                        r = proc_sia.download_aerodrome(eaip, icao, cache, get=GET)
                        fetched += r['fetched']
                        unchanged += r['unchanged']
                        if r['fetched'] and EAIP_PAUSE:
                            time.sleep(EAIP_PAUSE)
                    except (OSError, ValueError, regen_jobs.TooLarge) as e:  # un terrain seulement : le suivant est demandé
                        bad += 1
                        job.log(f'{icao}: {e.__class__.__name__}')
                    view.set(s, done=n + 1)
                if bad == len(icaos) and icaos:
                    raise RuntimeError('every aerodrome failed')
                view.set(s, state='cancelled' if job.cancelled() else 'done', **({'error': f'{bad} aerodrome(s) failed'} if bad else {}))
        except (OSError, ValueError, RuntimeError, regen_jobs.TooLarge) as e:  # réseau, réponse illisible ou trop grande : cet État seulement
            failed.append({'state': s, 'error': e.__class__.__name__ if not isinstance(e, ValueError) else str(e)[:60]})
            view.set(s, state='failed', error=failed[-1]['error'])
    job.log(f'{cycle} : {fetched} fichier(s) téléchargé(s), {unchanged} déjà là, {len(failed)} État(s) en échec')
    ok_states = [s for s in args['states'] if job.data['states'][s]['state'] == 'done']
    reason = 'cancelled' if job.cancelled() else 'failed' if failed and not ok_states else 'partial' if failed else None
    res = {'ok': reason is None, 'cycle': cycle, 'fetched': fetched, 'unchanged': unchanged, 'failed': failed, **({'upToDate': sorted(current)} if current else {}), **({'crowded': crowded} if crowded else {})}
    if asked and asked[0]:
        res['warnings'] = [asked[0]]      # SOG-0948: a code, the page says the sentence (four languages)
    if reason:
        res['reason'] = reason
    if reason != 'cancelled' and regen_jobs.new_charts(ctx, charts):
        res['chartsNext'] = True
    return res


def _merge_index(folder, cycle, entries):
    """index.json du cycle : la fusion est UNE fonction, proc_sia.merge_index (la ligne de commande de proc_sia passe par la même) ; rend { 'reset': bool } (un index illisible est gardé en `.refused`, SOG-0866)."""
    import proc_sia
    return proc_sia.merge_index(folder, cycle, entries)


def states_build(job, args, ctx):
    """Verbe proc/build (voir l'en-tête de cette partie)."""
    data, cycle = ctx['data'], _cycle(ctx['data'])
    view = _States(job, args['states'])
    if regen_jobs.merge_pending(ctx):  # rien n'est écrit dans data/ tant qu'une fusion y attend
        return {'ok': False, 'cycle': cycle, 'reason': 'merge-pending', 'built': {}, 'commits': {}, 'failed': []}
    out = os.path.join(data, 'proc', cycle)
    built, commits, failed, cycles, noBase, indexReset, kept, repl, noVac = {}, {}, [], {}, {}, {}, {}, {}, {}
    asked, warns = {}, []      # SOG-0948: the cycles whose VAC index was asked (cycle → warning | None), the warnings of the result
    current = _built_current(data, args['states'], cycle)
    for s in args['states']:
        if job.cancelled():
            break
        kind = STATES.get(s)
        if not kind:
            failed.append({'state': s, 'error': 'no-source'})
            view.set(s, state='failed', error='no-source')
            continue
        if s in current and _cached_of(data, s, cycle)['state'] == 'missing':      # déjà construit pour le cycle en vigueur (venu du dépôt des données) et rien à relire ici : à jour, pas un échec
            view.set(s, state='done', upToDate=True)
            job.log(f'{s} : à jour, procédures du cycle {cycle} déjà construites ({current[s]} terrain(s)) ; rien à construire')
            continue
        view.set(s, state='building')
        try:
            if kind == 'cifp':
                src = os.path.join(data, 'local', 'cifp', cycle, _cifp_name(cycle))
                if not os.path.isfile(src):
                    raise FileNotFoundError('no-cache')
                import proc_cifp
                job.step(f'{s}: CIFP', 0, 1, 'files')
                before = set(os.listdir(out)) if os.path.isdir(out) else set()
                proc_cifp.main([src, '--out', os.path.join(data, 'proc')])
                built[s] = len({n for n in os.listdir(out) if n.endswith('.json') and n != 'index.json'} - before) if os.path.isdir(out) else 0
                view.set(s, done=1, total=1)
            else:
                import proc_sia
                at = proc_sia.local_cycle(os.path.join(data, 'local', 'eaip'), cycle) or cycle      # une source locale d'abord : le cycle le plus récent du disque (jamais un cycle à venir)
                if at != cycle:
                    job.log(f'{s}: cycle {at} lu du disque (le cycle en vigueur est le {cycle})')
                notes = {}
                _take_vac_index(job, data, ctx, cycle, at, s)      # SOG-0909 (ii): the atlas of the package on this workstation, before the aerodromes are read
                if at not in asked:      # SOG-0948: the index of the atlas of this cycle, ONE request for all the States (never one per aerodrome), and the work goes on whatever the answer
                    asked[at] = _vac_index(job, data, at, s)
                if asked[at] and asked[at] not in warns:
                    warns.append(asked[at])
                n_ok = _build_eaip(job, view, s, data, at, os.path.join(data, 'proc', at), notes)
                built[s] = n_ok
                cycles[s] = at
                if notes.get('unplaced') and not notes.get('base'):      # SOG-0864 (B6) : sans la base SIA du cycle les points en route restent à placer ; le résultat le DIT (jamais un silence)
                    noBase[s] = {'cycle': at, 'unplaced': notes['unplaced'], 'aerodromes': notes['without']}
                    job.log(f"{s} : base du cycle {at} absente, {notes['unplaced']} point(s) en route non placé(s) sur {notes['without']} terrain(s). Construisez la base, puis les procédures.")
                if notes.get('indexReset'):      # SOG-0866 (A2): an unreadable index is no more reset in silence (kept as index.json.refused, said here and in the result)
                    indexReset[s] = at
                    job.log(f"L'index des procédures du cycle {at} était illisible : il est refait avec les États de cette construction seulement. Reconstruisez les autres États.")
                if notes.get('kept'):      # SOG-0866 (A4): the aerodromes whose file of another source was kept (bounded: the count, the first KEPT_LIST, the kinds of source)
                    kept[s] = {'count': len(notes['kept']), 'aerodromes': [i for i, _k in notes['kept'][:KEPT_LIST]], 'sources': sorted({k for _i, k in notes['kept']})[:KEPT_SOURCES]}
                if n_ok and not notes.get('vac'):      # SOG-0909 (ii): not one VAC put (the build is without the network: the VAC cache of the cycle or the index of the eAIP package, `vac_local`): said, never a silent file without VAC
                    noVac[s] = {'cycle': at, 'aerodromes': n_ok}
                    job.log(f'{s} : aucune VAC posée : atlas du cycle {at} absent de ce poste.')
                if notes.get('replaced'):      # Q-0357: a file of another source of an earlier cycle replaced by this eAIP (bounded like `kept`)
                    repl[s] = {'count': len(notes['replaced']), 'aerodromes': [i for i, _c in notes['replaced'][:KEPT_LIST]]}
            c = regen_jobs.commit_outputs(ctx, job.author, [f'proc/{cycles.get(s, cycle)}/'], f'Procédures {s} du cycle {cycles.get(s, cycle)} ({job.author or "?"})')
            commits[s] = c['commit']
            if c.get('warning'):
                job.log(f'{s}: git: {c["warning"]}')
            view.set(s, state='done')
        except (OSError, ValueError, SystemExit, regen_jobs.TooLarge) as e:  # un zip du CIFP trop grand ou trop profond : cet État seulement
            err = 'no-cache' if isinstance(e, FileNotFoundError) and str(e) == 'no-cache' else str(e)[:120] or e.__class__.__name__
            failed.append({'state': s, 'error': err})
            view.set(s, state='failed', error=err)
    reason = 'cancelled' if job.cancelled() else 'failed' if failed and not built else 'partial' if failed else None
    res = {'ok': reason is None, 'cycle': cycle, 'built': built, 'commits': commits, 'failed': failed, **({'cycles': cycles} if cycles else {}), **({'noBase': noBase} if noBase else {}), **({'indexReset': indexReset} if indexReset else {}), **({'kept': kept} if kept else {}), **({'replaced': repl} if repl else {}), **({'noVac': noVac} if noVac else {}), **({'warnings': warns} if warns else {}),
           **({'upToDate': sorted(s for s in current if s not in built)} if any(s not in built for s in current) else {})}
    if reason:
        res['reason'] = reason
    if (built or res.get('upToDate')) and not job.cancelled():      # « à jour » too: the charts of the workstation may have come since (the eAIP package, SOG-0843)
        res['chartsNext'] = True      # SOG-0929 (lot 4): the reading of the charts is no more the end of « Construire »: the launcher queues `base/charts-build` itself (regen_jobs.FOLLOW_UP), a background work that cedes to every gesture
    return res


KEPT_LOG = 20      # the aerodromes kept for another source that the journal names, one line each (the result carries the count and the first ones)
KEPT_LIST = 20
KEPT_SOURCES = 8      # the kinds of source that the result lists (closed by the form of the name, bounded here)
ASIDE_MAX = 99      # copies of one aerodrome set aside in one cycle (the name gets -2, -3…); beyond it the file is kept
OTHER_SOURCE_MAX = 8 << 20      # a file of procedures of one aerodrome: 8 MB is far above a real one; a hostile folder never costs gigabytes at each build


def _other_source(path, eaip_cycle=None):
    """SOG-0866 (A4) and Q-0357: (kind, cycle, verdict) of a file of procedures of an aerodrome. `kind` is the `source.kind` of the first procedure when it is NOT the eAIP's (`eaip`); a file that is missing,
    unreadable, of the eAIP or without a source gives ('', '', '') and is replaced, as before. The rule of the user (Q-0357, « au sens AIRAC ») is made HERE, in one place: of the two files, the one with the
    later AIRAC cycle stays. `cycle` is the latest `source.cycle` of the procedures of the file (a date AAAA-MM-JJ; never `updated_at`, the date of a reading) and the comparison is made on the strings.
    `verdict`: 'replace' (the eAIP of `eaip_cycle` is STRICTLY later), 'keep-later' (the file is later), 'keep-same' (the same cycle: the file installed by hand wins, as before), 'keep-unknown' (a cycle
    that is empty, not a date, or `cycle_unknown` — a NATS package without a date — on either side: nothing is guessed, the file in place stays). Without `eaip_cycle`, any other source is kept."""
    import safe_json
    doc, why = safe_json.read(path, OTHER_SOURCE_MAX)
    procs = doc.get('procedures') if not why and isinstance(doc, dict) and isinstance(doc.get('procedures'), list) else []
    first = procs[0] if procs else None
    kind = (first.get('source') or {}).get('kind') if isinstance(first, dict) and isinstance(first.get('source'), dict) else None
    if not (isinstance(kind, str) and re.fullmatch(r'[a-z0-9-]{1,24}', kind) and kind != 'eaip'):
        return '', '', ''
    days = [src['cycle'] for p in procs if isinstance(p, dict) and isinstance(src := p.get('source'), dict) and not src.get('cycle_unknown')
            and isinstance(src.get('cycle'), str) and DAY.match(src['cycle'])]
    cycle = max(days, default='')
    if not (eaip_cycle and isinstance(eaip_cycle, str) and DAY.match(eaip_cycle) and cycle):
        return kind, cycle, 'keep-unknown'
    return kind, cycle, 'replace' if eaip_cycle > cycle else 'keep-later' if eaip_cycle < cycle else 'keep-same'


def _set_aside(data, cycle, icao, path):
    """Q-0357: the file that the eAIP replaces is never destroyed: its bytes go to data/local/proc-replaced/<cycle>/<OACI>.json (never versioned: commit_outputs publishes proc/ only), or <OACI>-2.json, -3.json… when
    a copy is already there (a second set aside of the same aerodrome in the same cycle never overwrites the first). The source is read ONCE, bounded (OTHER_SOURCE_MAX, a link refused), and the copy is made from
    what was read, so it cannot change between the check and the copy; the destination is created exclusively (`xb`) and an existing name, a link included, is passed over. True when the copy is made."""
    folder = os.path.join(data, 'local', 'proc-replaced', cycle)
    try:
        if os.path.islink(path) or os.path.islink(os.path.dirname(folder)) or os.path.islink(folder):
            return False
        os.makedirs(folder, exist_ok=True)
        with open(path, 'rb') as f:
            raw = f.read(OTHER_SOURCE_MAX + 1)
        if len(raw) > OTHER_SOURCE_MAX:
            return False
        for n in range(1, ASIDE_MAX + 1):
            dest = os.path.join(folder, f'{icao}.json' if n == 1 else f'{icao}-{n}.json')
            if os.path.lexists(dest):
                continue
            try:
                out = open(dest, 'xb')
            except FileExistsError:
                continue
            try:      # the file is OURS from here: a write that fails (a full disk) must not leave a truncated copy under the name that a later set aside would then pass over
                with out:
                    out.write(raw)
            except OSError:
                try:
                    os.unlink(dest)
                except OSError:
                    pass
                return False
            return True
    except OSError:
        pass
    return False


def _build_eaip(job, view, s, data, cycle, out, notes=None):
    """Les terrains de la France depuis le cache seul (aucun appel) : proc/<cycle>/<OACI>.json, l'index fusionné ; rend leur nombre. `notes` (un dict) reçoit ce que la base a donné (SOG-0864) :
    `base` (le résolveur existait), `unplaced` (points en route non placés, tous terrains), `without` (terrains qui en ont)."""
    import proc_sia
    cache = os.path.join(data, 'local', 'eaip', cycle)
    pages = sorted(n for n in os.listdir(cache) if re.fullmatch(r'FR-AD-2\.[A-Z0-9]{4}-fr-FR\.html', n)) if os.path.isdir(cache) else []
    if not pages:
        raise FileNotFoundError('no-cache')
    eaip = proc_sia.eaip_url(cycle)

    def offline(url):  # le cache seul : un document absent est une erreur de ce terrain, jamais un appel
        p = os.path.join(cache, url.rsplit('/', 1)[-1])
        with open(p, 'rb') as f:
            return f.read()
    base = os.path.join(data, 'sia', 'base', 'fr', cycle)
    try:
        resolve = proc_sia.base_resolver(base) if os.path.isdir(base) else None
    except (OSError, ValueError, AttributeError, TypeError):
        resolve = None
    os.makedirs(out, exist_ok=True)
    entries, n_ok, kept, replaced = {}, 0, [], []
    if notes is not None:
        notes.update(base=resolve is not None, unplaced=0, without=0, indexReset=False, kept=kept, replaced=replaced, vac=0)
    view.set(s, total=len(pages))
    for n, page in enumerate(pages):
        if job.cancelled():
            break
        icao = page[len('FR-AD-2.'):len('FR-AD-2.') + 4]
        job.step(f'{s}: {icao}', n, len(pages), 'aerodromes')
        try:
            d = proc_sia.read_aerodrome(eaip, icao, cache, resolve, lambda *t: job.log(' '.join(map(str, t))), get=offline,
                                        vac_exists=lambda url, i=icao: proc_sia.vac_local(cache, i))      # la VAC d'après le disque : le cache des cartes VAC du cycle, ou le paquet eAIP repris
        except (OSError, ValueError, SystemExit) as e:
            job.log(f'{icao}: {e.__class__.__name__}')
            d = None
        text = None
        path = os.path.join(out, f'{icao}.json')
        other, held, verdict = _other_source(path, cycle)
        if d and other and verdict == 'replace' and not _set_aside(data, cycle, icao, path):
            verdict = 'keep-unknown'      # the file to replace could not be set aside: it is kept, never lost
        if d and other and verdict == 'replace':      # Q-0357: a file of another source of an EARLIER cycle: the eAIP of this cycle takes the place, said (the old file is set aside)
            replaced.append((icao, held))
            if len(replaced) <= KEPT_LOG:
                job.log(f"{icao} : procédures de l'eAIP (cycle {cycle}) prises, plus récentes que celles de {other} (cycle {held}) ; l'ancien fichier est mis de côté.")
        elif d and other:      # SOG-0866 (A4) and Q-0357: a file of another source (a manual installation, the CIFP, the DFS, NATS) that is later, of the same cycle or of an unknown date is KEPT: said, never replaced in silence
            kept.append((icao, other))
            if len(kept) <= KEPT_LOG:
                job.log(f"{icao} : procédures de {other} (cycle {held}) gardées, plus récentes que l'eAIP (cycle {cycle})." if verdict == 'keep-later' else
                        f"{icao} : cycle inconnu pour {other} : ses procédures sont gardées, non remplacées par l'eAIP." if verdict == 'keep-unknown' else
                        f"{icao} : procédures de {other} gardées, même cycle {cycle} que l'eAIP.")
            d = None
        if d:
            try:
                text = json.dumps(d, ensure_ascii=False, indent=1, allow_nan=False) + '\n'      # jamais « Infinity » / « NaN » (JSON invalide pour la page) : un fichier qui en porterait n'est pas écrit, et le terrain est dit
            except ValueError:
                job.log(f'{icao}: nombre non fini dans la lecture, fichier non écrit')
        if text is not None:
            with open(os.path.join(out, f'{icao}.json'), 'w', encoding='utf-8') as f:
                f.write(text)
            entries.update(proc_sia.index_of({icao: d}, cycle)['aerodromes'])
            n_ok += 1
            if notes is not None and (d.get('charts') or {}).get('vac'):
                notes['vac'] += 1
            if notes is not None and (d.get('reader') or {}).get('unplaced'):
                notes['unplaced'] += d['reader']['unplaced']
                notes['without'] += 1
        view.set(s, done=n + 1)
    if entries:
        r = _merge_index(out, cycle, entries)
        if notes is not None:
            notes['indexReset'] = bool(r.get('reset'))
    return n_ok


def states_purge(job, args, ctx):
    """Verbe proc/purge : le cache de ces États (jamais proc/, proc/manual/ ni un fichier suivi), le plan d'abord."""
    data, dry = ctx['data'], args['dry']
    base = os.path.realpath(os.path.join(data, 'local'))
    roots = [os.path.join(data, 'local', {'eaip': 'eaip', 'cifp': 'cifp'}[STATES[s]]) for s in args['states'] if s in STATES]
    cands, refused = [], 0
    for r in roots:
        if not os.path.lexists(r):
            continue
        if not regen_jobs.inside(r, base):
            refused += 1
            continue
        fs, bad = regen_jobs.files_under(r, base)
        cands += fs
        refused += bad
    rels = [os.path.relpath(f, data).replace(os.sep, '/') for f in cands]
    tracked = set()
    if rels and ctx.get('git_cmd'):
        import subprocess
        p = subprocess.run(ctx['git_cmd']('-C', data, 'ls-files', '-z', '--', *rels), capture_output=True, env=regen_jobs.git_child_env(), timeout=60)
        if p.returncode:
            return {'ok': False, 'reason': 'failed', 'message': 'git ls-files failed: nothing removed', 'removed': {}, 'warnings': []}
        tracked = {x for x in p.stdout.decode('utf-8', 'replace').split('\0') if x}
    import chart_keep      # the one answer to « may this PDF be removed? » (SOG-0941)
    spared = chart_keep.judged(data)
    files = size = kept = judged = 0
    for full, rel in zip(cands, rels):
        if job.cancelled():
            break
        if rel in tracked:
            kept += 1
            continue
        if not regen_jobs.inside(full, base):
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
    if not dry and not job.cancelled():
        for r in roots:
            if os.path.isdir(r) and regen_jobs.inside(r, base):
                regen_jobs.prune_empty(r, base)
    res = {'ok': not job.cancelled(), 'dry': dry, 'removed': {'files': files, 'bytes': size},
           'warnings': ([{'code': 'kept-tracked', 'count': kept}] if kept else []) + ([{'code': 'unsafe-path', 'count': refused}] if refused else []) + ([{'code': 'kept-unread' if spared is None else 'kept-judged', 'count': judged}] if judged else [])}
    if job.cancelled():
        res['reason'] = 'cancelled'
    return res


MAX_INDEX = 20_000_000      # octets : un index de cycle plus gros n'est pas lu (SOG-0119 : l'état ne lit que ce qu'il peut borner)


def _index_entries(folder):
    """Les entrées de l'index d'un dossier de cycle (proc/<cycle>/index.json) : { identifiant: entrée (un dict, {} sinon) } ; vide sans index lisible ou trop gros."""
    path = os.path.join(folder, 'index.json')
    try:
        if os.path.getsize(path) > MAX_INDEX:
            return {}
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
    except (OSError, ValueError):
        return {}
    ad = doc.get('aerodromes') if isinstance(doc, dict) else None
    return {k: v if isinstance(v, dict) else {} for k, v in ad.items() if isinstance(k, str)} if isinstance(ad, dict) else {}


def _index_of(folder):
    """Les identifiants de l'index d'un dossier de cycle : un ensemble."""
    return set(_index_entries(folder))


def _reader_version(kind):
    """SOG-0864 : la version COURANTE du lecteur d'un État (une seule définition, dans le lecteur : proc_sia.READER, proc_cifp.READER)."""
    if kind == 'cifp':
        import proc_cifp
        return proc_cifp.READER['version']
    import proc_sia
    return proc_sia.READER['version']


def _built_reasons(data, s, built, mine_ids, can_rebuild=True):
    """SOG-0864 (A3 : la garde « à jour » comparait seulement « un index existe ») : pourquoi des procédures construites pour le cycle ne sont PLUS à jour, par les estampilles de leurs entrées d'index :
    `reader-changed` (le lecteur a changé depuis : une entrée sans estampille compte, elle vient d'avant) et, pour l'eAIP, `base-came` (construites sans la base SIA du cycle, qui est là maintenant :
    leurs points en route sont encore à placer). Chaque raison dit combien de terrains sur combien. Une entrée SANS estampille ne compte que si le poste PEUT reconstruire (`can_rebuild` : le cache
    de l'État est là) : un poste qui ne tient que les procédures du dépôt des données n'a aucun geste pour lever un « périmé » (l'ergonome, 9 déc. 2026) ; une estampille d'une version plus ancienne compte toujours."""
    entries = {k: v for k, v in _index_entries(os.path.join(data, 'proc', built['cycle'])).items() if k in mine_ids}
    if not entries:
        return []
    out, want = [], _reader_version(STATES[s])
    old = sum(1 for e in entries.values() if (isinstance(e.get('reader'), int) and e['reader'] < want) or (not isinstance(e.get('reader'), int) and can_rebuild))
    if old:
        out.append({'code': 'reader-changed', 'count': old, 'expected': len(entries)})
    if STATES[s] == 'eaip':
        base = os.path.join(data, 'sia', 'base', 'fr', built['cycle'])
        blind = sum(1 for e in entries.values() if isinstance(e.get('reader'), int) and e.get('base') is None)
        if blind and any(os.path.isfile(os.path.join(base, n)) for n in ('points.json', 'navaids.json')):
            import proc_sia
            try:
                came = proc_sia.base_resolver(base) is not None      # the SAME test as the build's: a base without one readable point is none (else « stale » would never go out after a rebuild)
            except (OSError, ValueError, AttributeError, TypeError):
                came = False
            if came:
                out.append({'code': 'base-came', 'count': blind, 'expected': len(entries)})
        # SOG-0862 (fragility 7, the ergonomist): `base-changed` — the base of the cycle was REBUILT since, with other positions than those the procedures were built on. Only an entry that carries the
        # print of the positions it read (`baseSig`) counts (an entry without one keeps the existing rule: nothing is guessed), only when the station can build again (`can_rebuild`: the cache of the
        # State is there), and only when the base of the cycle has a readable point NOW (the same test as the build's: a rebuild reads that very folder, so the reason goes out after « Construire »).
        stamped = [e for e in entries.values() if isinstance(e.get('baseSig'), str) and SIG.fullmatch(e['baseSig'])]      # an index of the data repository is untrusted input: a print is 16 lowercase hexadecimal signs or it is no print
        if stamped and can_rebuild:
            now = _base_sig(base)
            changed = sum(1 for e in stamped if e['baseSig'] != now) if now else 0
            if changed:
                out.append({'code': 'base-changed', 'count': changed, 'expected': len(entries)})
    return out


SIG = re.compile(r'[0-9a-f]{16}\Z')
_BASE_SIG = {}      # (folder, size and date of the two files) -> print: the guard is asked often, the base is read again only when its files changed


def _base_sig(base):
    """The print of the positions that a build now would read in the folder of the base (None without a readable point: nothing to compare)."""
    key = [base]
    for n in ('navaids.json', 'points.json'):
        try:
            st = os.stat(os.path.join(base, n))
            key.append((n, st.st_size, st.st_mtime_ns))
        except OSError:
            key.append((n, None))
    key = tuple(key)
    if key not in _BASE_SIG:
        import proc_sia
        try:
            r = proc_sia.base_resolver(base) if os.path.isdir(base) else None
        except (OSError, ValueError, AttributeError, TypeError):
            r = None
        if len(_BASE_SIG) > 32:
            _BASE_SIG.clear()
        _BASE_SIG[key] = getattr(r, 'sig', None)
    return _BASE_SIG[key]


def _cached_of(data, s, cycle):
    """Ce que le cache du poste porte pour cet État et ce cycle : { state: 'present' | 'missing', files } (jamais ouvert : les NOMS seulement)."""
    folder = os.path.join(data, 'local', STATES[s], cycle)
    if STATES[s] == 'cifp':
        p = os.path.join(folder, _cifp_name(cycle))
        try:
            return {'state': 'present', 'files': 1} if os.path.getsize(p) > 0 else {'state': 'missing', 'files': 0}
        except OSError:
            return {'state': 'missing', 'files': 0}
    try:
        names = os.listdir(folder)
    except OSError:
        return {'state': 'missing', 'files': 0}
    n = len({m.group(1) for m in (re.match(r'AD_2_([A-Z0-9]{4})_', x) or re.match(r'FR-AD-2\.([A-Z0-9]{4})', x) for x in names) if m and m.group(1).startswith(s)})
    return {'state': 'present' if n else 'missing', 'files': n}


DAY = re.compile(r'\d{4}-\d{2}-\d{2}\Z', re.A)      # ASCII seulement : un chiffre d'une autre écriture ne passe pas pour un cycle (relecture de Sécurisation)


def _manual_held(data):
    """Les terrains LUS À LA MAIN (data/proc/manual/index.json) : { identifiant OACI: cycle (AAAA-MM-JJ, '' s'il n'est pas lisible) } ; vide sans index lisible ou trop gros. L'index est relu comme une entrée non sûre."""
    path = os.path.join(data, 'proc', 'manual', 'index.json')
    try:
        if os.path.getsize(path) > MAX_INDEX:
            return {}
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
    except Exception:       # illisible (RecursionError comprise) : aucun terrain à la main
        return {}
    ad = doc.get('aerodromes') if isinstance(doc, dict) else None
    if not isinstance(ad, dict):
        return {}
    return {k: (v.get('cycle') if isinstance(v, dict) and isinstance(v.get('cycle'), str) and DAY.match(v['cycle']) else '') for k, v in ad.items() if isinstance(k, str) and re.fullmatch(r'[A-Z0-9]{3,4}', k)}


def state_records(data, states, cycle=None):
    """L'enregistrement de chaque État (UNE vérité, SOG-0428) : { <préfixe>: { state: 'up-to-date' | 'stale' | 'missing' | 'n/a', cached: { state, files }, built: { cycle, aerodromes } | null,
    held: { aerodromes, cycle (le plus récent), older (ceux d'un cycle passé) } | null, reasons } }, avec le cycle en vigueur. Construit EN ENTIER (un dossier de cycle) ou, à défaut, des terrains lus à la main :
    à jour quand tous sont du cycle en vigueur (rien n'est attendu de l'utilisateur), périmé (`held-older`) sinon ; ni l'un ni l'autre : manquant (téléchargé sans construire : `not-built`, rien : `not-fetched`)."""
    cycle = cycle or _cycle(data)      # le cycle en vigueur que l'appelant donne (base/cycle : le sien), à défaut celui du calendrier du jour
    ead, out = set(_ead_states()), {}
    proc = os.path.join(data, 'proc')
    try:
        folders = sorted((n for n in os.listdir(proc) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', n) and n <= cycle), reverse=True)
    except OSError:
        folders = []
    others = tuple(x for x in STATES if STATES[x] == 'eaip')      # les États en bloc qui ont leurs préfixes à eux (le CIFP prend le reste)
    manual = _manual_held(data)

    def mine(s, ids):
        return {i for i in ids if i.startswith(s)} if STATES.get(s) == 'eaip' else {i for i in ids if not i.startswith(others)}
    for s in states:
        if s not in STATES:
            out[s] = {'state': 'n/a', 'cached': None, 'built': None, 'held': None, 'reasons': [{'code': 'ead-per-aerodrome' if s in ead else 'no-source'}]}
            continue
        cached, built = _cached_of(data, s, cycle), None
        for f in folders:       # le cycle le plus récent qui porte au moins un terrain de cet État (jamais un cycle à venir)
            n = len(mine(s, _index_of(os.path.join(proc, f))))
            if n:
                built = {'cycle': f, 'aerodromes': n}
                break
        mm = {i: c for i, c in manual.items() if i in mine(s, manual)}
        held = {'aerodromes': len(mm), 'cycle': max((c for c in mm.values() if c), default=None), 'older': sum(1 for c in mm.values() if c < cycle)} if mm else None
        if built and built['cycle'] == cycle:
            reasons = _built_reasons(data, s, built, mine(s, _index_of(os.path.join(proc, built['cycle']))), cached['state'] == 'present')
            state = 'stale' if reasons else 'up-to-date'
        elif built:
            state, reasons = 'stale', [{'code': 'older-than-cycle', 'cycle': built['cycle']}]
        elif held:
            state, reasons = ('stale', [{'code': 'held-older', 'count': held['older'], 'cycle': min(c for c in mm.values() if c < cycle) or None}]) if held['older'] else ('up-to-date', [])
        else:
            state, reasons = 'missing', [{'code': 'not-built' if cached['state'] == 'present' else 'not-fetched'}]
        out[s] = {'state': state, 'cached': cached, 'built': built, 'held': held, 'reasons': reasons}
    return cycle, out


def states_status(job, args, ctx):
    """Verbe proc/status (SOG-0119) : LECTURE SEULE (ni réseau, ni écriture ; les noms du cache et l'index de chaque cycle seulement). Rend
    { ok, cycle (en vigueur), states: { <préfixe>: { state: 'up-to-date' | 'stale' | 'missing' | 'n/a', cached: { state, files }, built: { cycle, aerodromes } | null,
    reasons: [{ code }] } }, counts } ; codes : 'older-than-cycle' (construit pour un cycle passé : `cycle`), 'not-fetched' (rien dans le cache), 'not-built' (le cache est là,
    rien de construit), 'ead-per-aerodrome' (un État d'EAD Basic : un terrain par geste, jamais en masse), 'no-source' (aucune source en masse). Construit : les terrains de l'index du
    cycle (LF : les LF… ; K : ceux qu'aucun autre État en masse ne réclame)."""
    cycle, out = state_records(ctx['data'], args['states'])
    counts = {}
    for v in out.values():
        counts[v['state']] = counts.get(v['state'], 0) + 1
    return {'ok': True, 'cycle': cycle, 'states': out, 'counts': counts}


VERBS.update({('proc', 'fetch'): (states_fetch, check_states), ('proc', 'build'): (states_build, check_states),
              ('proc', 'purge'): (states_purge, check_states_purge), ('proc', 'status'): (states_status, check_states)})
