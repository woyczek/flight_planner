"""La lecture du site de la compagnie par le lanceur (flotte et journal des vols, POST /__setup/defa-site) : les BORNES.

L'hôte est LIBRE par nature : c'est le site que le pilote a réglé lui-même (data/airline/settings.json, champ site, lu par `launch.airline_host`). Il n'est donc pas
une ligne de table : il est BORNÉ par des règles, toutes tenues AVANT le moindre appel et jamais décidées sur une adresse que la page donne (décision J de
l'ergonome, 23 déc. 2026) :

  · l'hôte demandé est CELUI du réglage lu par le lanceur ; sans réglage de compagnie, rien n'est demandé ;
  · le rangement V3 est UN DOSSIER PAR COMPAGNIE : `airline/<code>/settings.json` (champ `site`), `default` = l'ancienne compagnie unique, `airline/settings.json` à la racine ;
    « personnel » (`perso`) n'a jamais de site contacté. Le code courant est un réglage de l'APPAREIL : la PAGE l'envoie dans chaque appel, le lanceur n'en retient aucun ;
    le code est `default` ou 2 à 8 signes [a-z0-9] (la même expression que le cadre), tout autre (dont `perso`) est refusé sans rien lire ni écrire ;
  · une lecture d'office (`auto`) ne lit que l'hôte CONFIRMÉ, POUR CE CODE, par un GESTE de ce poste (`force` : « Relire maintenant ») : `confirmed_host` { code : hôte }, gardé
    dans tools/.defa_site.json, hors des données (rien n'est hérité d'une autre compagnie). Le réglage est synchronisé (data/airline/settings.json est dans le dépôt des données) : un réglage empoisonné n'est jamais contacté d'office, puis retenu.
    Le refus n'est pas muet : le code `denied` et un motif fermé `why` (`unset`, `unconfirmed`, `changed`) avec l'hôte du réglage s'il est public ;
  · l'ÉTAT de la lecture (la tentative du jour, les pages lues : `companies[code]` de tools/.defa_site.json) et les FICHIERS produits (`aircraft_fleet.js`, `defa_reference.js` : `company` et `host` dans leur META) DISENT de quelle
    compagnie et de quel hôte ils viennent ; ceux d'une autre compagnie, d'un autre hôte, ou d'avant les compagnies se lisent comme absents (« jamais »), sans rien effacer : le fichier qu'une lecture remplace est mis de côté (`.kept`) ; sauf l'ADOPTION : l'ancien fichier et l'ancien état sans marque sont ceux de la compagnie quand elle est seule
    sur le poste et que rien ne dit le contraire (`alone`), la marque est alors posée et rien d'autre ne change ;
  · https seul, l'hôte exact (net_hosts.host_of : ni identifiant, ni fragment, ni port autre que 443, ni nom internationalisé) ;
  · une adresse locale ou privée est refusée, d'après sa FORME : la boucle locale, le réseau privé, le lien local, l'adresse unique locale, un nom sans point,
    un nom de réseau local (.local, .lan, .internal…), une adresse écrite en chiffres autrement qu'en notation pointée (2130706433, 0x7f.0.0.1) ;
  · les redirections ne quittent pas cet hôte (net_hosts.redirects : https, l'hôte exact, trois sauts au plus) ;
  · la réponse est lue comme une entrée non fiable : un type texte, un plafond de MAX_BYTES lu par morceaux (l'en-tête Content-Length ne sert qu'à refuser plus
    tôt), une échéance de MAX_SECONDS pour l'ensemble.

CE QUE CELA NE COUVRE PAS : aucun appel réseau ni DNS ici. Un nom public qui RÉSOUT vers une adresse privée (ou qui change de réponse entre deux résolutions) n'est
pas vu par la forme du nom : https + certificat valide pour ce nom comme barrière (avis de Sécurisation) ; le lanceur d'essai a la sienne (net_guard), et le relais des pages la sienne
(launch._RelayHTTPS).
Bibliothèque standard seulement ; rien ici ne touche le réseau sauf `fetch`, par l'ouvreur de `OPENER`."""
import ipaddress
import json
import os
import re
import tempfile
import threading
import time
import urllib.parse

import net_hosts
import safe_json

MAX_BYTES = 4 * 1024 * 1024      # la page Flotte et le journal des vols sont des pages HTML de quelques centaines de Kio : quatre Mio laissent de la marge
MAX_SECONDS = 60                 # l'ensemble de la lecture (la socket a son propre délai de 30 s par lecture)
CHUNK = 65536
MAX_BODY = 4096                  # le corps du verbe qui écrit le site : { site } seul
MAX_SETTINGS = 1024 * 1024       # le réglage de la compagnie (data/airline/settings.json) relu avant d'y écrire le champ `site`
MAX_URL = 2048
TYPES = ('text/html', 'application/xhtml+xml', 'text/plain')
LOCAL_SUFFIXES = ('.localhost', '.local', '.localdomain', '.lan', '.internal', '.intranet', '.home', '.corp', '.private', '.home.arpa')
NAME = ['Le site de votre compagnie', 'Your airline’s website', 'Die Website Ihrer Fluggesellschaft', 'El sitio de su aerolínea']     # le nom d'écran de la ligne de la liste des sites contactés (quatre langues)


def public(host):
    """Vrai pour un hôte qui peut être le site public d'une compagnie, d'après sa forme seule : une adresse globale, ou un nom d'au moins deux étiquettes dont la
    dernière est faite de lettres et qui n'est pas un nom de réseau local. Aucun DNS : un nom public qui résout vers une adresse privée n'est pas vu ; https + certificat
    valide pour ce nom comme barrière."""
    h = str(host or '').strip().lower()
    if not h.isascii():
        return False      # une adresse écrite en Unicode n'est pas un nom retenu : sa forme ASCII (`xn--…`) est ce que le lanceur garde
    try:
        a = ipaddress.ip_address(h)
    except ValueError:
        a = None
    if a is not None:
        return (getattr(a, 'ipv4_mapped', None) or a).is_global
    labels = h.split('.')
    return len(labels) >= 2 and all(labels) and (labels[-1].isalpha() or labels[-1].startswith('xn--')) and h != 'localhost' and not h.endswith(LOCAL_SUFFIXES)


RESERVED = re.compile(r'(con|prn|aux|nul|com[0-9]|lpt[0-9])')      # les noms réservés de Windows (la liste de launch.WIN_RESERVED et de data_sync, restreinte à l'alphabet d'un code) : un dossier `airline/con`


def code_fault(code):
    """'' pour un code de compagnie permis (`default`, ou 2 à 8 signes [a-z0-9] : l'expression du cadre, sauf les noms réservés de Windows), `denied` pour `perso` (aucun site contacté), `invalid` pour tout autre."""
    if not isinstance(code, str) or not (code == 'default' or re.fullmatch(r'[a-z0-9]{2,8}', code)) or RESERVED.fullmatch(code):
        return 'invalid'
    return 'denied' if code == 'perso' else ''


def rel(code):
    """Le chemin sous data/ du réglage d'une compagnie (champ `site`), construit APRÈS la validation du code : airline/settings.json pour `default`, airline/<code>/settings.json sinon ;
    '' (aucun chemin : rien n'est lu ni écrit) pour un code refusé."""
    return '' if code_fault(code) else 'airline/settings.json' if code == 'default' else f'airline/{code}/settings.json'


def confirmed(state):
    """`confirmed_host` de l'état : { code : hôte } ; vide si l'état n'en a pas (ou en a une forme ancienne)."""
    c = state.get('confirmed_host')
    return {k: v for k, v in c.items() if isinstance(k, str) and isinstance(v, str)} if isinstance(c, dict) else {}


def alone(data, raw, code, host):
    """Vrai quand UNE SEULE compagnie est réglée sur ce poste et que rien ne dit qu'il y en ait eu une autre : un FAIT LU, jamais une supposition. Les compagnies connues : `code`, celles dont un réglage existe
    (`airline/settings.json` = `default`, `airline/<code>/settings.json`), les `companies` et les `confirmed_host` de l'état ; il n'y en a qu'une, qui est celle-ci ; aucune copie `.kept` n'est dans `references/` (le signe
    qu'un fichier d'une autre compagnie a été remplacé) ; et l'hôte confirmé pour ce code, s'il y en a un, est celui du réglage d'aujourd'hui. C'est la condition de l'ADOPTION de l'ancien fichier et de l'ancien état
    (sans marque) par la compagnie : dans tous les autres cas ils se lisent comme absents. Les hôtes que gardent l'ancien état (l'adresse de ses pages) et les fichiers produits (leur META : une compagnie ou un hôte autre que ceux d'aujourd'hui) sont ceux d'aujourd'hui."""
    if code_fault(code) or not host or not data:
        return False
    known = {code, *(raw['companies'] if isinstance(raw.get('companies'), dict) else {}), *confirmed(raw)}
    try:
        root = os.path.join(data, 'airline')
        known |= {d for d in os.listdir(root) if not code_fault(d) and os.path.isfile(os.path.join(root, d, 'settings.json'))}
        if os.path.isfile(os.path.join(root, 'settings.json')):
            known.add('default')
    except OSError:
        pass
    try:
        refs = os.path.join(data, 'references')
        kept = any(n.endswith('.kept') for n in os.listdir(refs))
        for name in ('aircraft_fleet.js', 'defa_reference.js'):      # ce que disent les fichiers produits : l'entête seule (le META y est), jamais un lien suivi
            if os.path.isfile(os.path.join(refs, name)) and not os.path.islink(os.path.join(refs, name)):
                with open(os.path.join(refs, name), encoding='utf-8', errors='replace') as f:
                    who, at = owner(f.read(16384))
                kept = kept or who not in ('', code) or at not in ('', host)
    except OSError:
        kept = True      # ce qui ne se lit pas ne prouve rien : pas d'adoption
    seen = [urllib.parse.urlsplit(str(p.get('url') or '')).hostname for p in (raw['pages'] if isinstance(raw.get('pages'), dict) else {}).values() if isinstance(p, dict)]      # l'hôte d'où l'ancien état a lu
    return known == {code} and not kept and confirmed(raw).get(code, host) == host and all(h in (None, host) for h in seen)


def state(raw, code, host, data=''):
    """L'état de la lecture TEL QUE LE VOIT la compagnie `code` (la vue du fichier tools/.defa_site.json) : la tentative du jour (`last`) et les `pages` sont UN ENREGISTREMENT PAR COMPAGNIE, `companies[code]`, qui dit sa
    `company` (le code) et son `host` (l'hôte confirmé d'où il a été lu, celui du réglage maintenant). Un enregistrement qui n'a pas de compagnie, en dit une autre, ou dit un autre hôte que le réglage d'aujourd'hui (un ancien
    enregistrement, celui d'une autre compagnie, un site qui a changé) se lit comme AUCUN enregistrement : « jamais », le même état que l'absence, et la lecture n'est pas sautée. Rien n'est effacé : le fichier garde ce qu'il
    porte, la prochaine lecture de cette compagnie refait son enregistrement. EXCEPTION, l'adoption : l'ancien `last` et les anciens `pages` (sans marque, au niveau du fichier) sont ceux de la compagnie quand elle est
    SEULE sur ce poste (`alone` : `data` est le dossier des données ; les adresses des pages qu'ils gardent sont de l'hôte d'aujourd'hui) ; ils s'écrivent alors dans son enregistrement, avec sa marque, au prochain
    enregistrement de la vue. `confirmed_host` n'est montré que pour ce code ; `company` (le code, ou '' s'il n'est pas de la liste fermée : jamais la chaîne de la page), `host` et `alone` disent à `merged` et à `keep` où écrire."""
    recs = raw.get('companies') if isinstance(raw.get('companies'), dict) else {}
    rec = recs.get(code) if isinstance(code, str) else None
    one = alone(data, raw, code, host)
    mine = isinstance(rec, dict) and bool(host) and rec.get('company') == code and rec.get('host') == host
    old = raw.get('pages') if isinstance(raw.get('pages'), dict) else {}
    if not mine and rec is None and one and (raw.get('last') or old):
        rec, mine = {'last': raw.get('last'), 'pages': old}, True      # l'adoption de l'ancien état : un fait lu, la marque est posée à l'enregistrement suivant
    return {'auto': raw.get('auto', True), 'last': str(rec.get('last') or '') if mine else '', 'pages': dict(rec['pages']) if mine and isinstance(rec.get('pages'), dict) else {},
            'confirmed_host': {k: v for k, v in confirmed(raw).items() if k == code}, 'company': code if isinstance(code, str) and not code_fault(code) else '', 'host': host, 'alone': one}


def merged(raw, s):
    """Le texte de l'état à écrire : le fichier tel qu'il est (les anciens `last` et `pages`, les autres compagnies, restent comme ils sont), avec la vue `s` (de `state`) : `auto`, les confirmations (par code) et
    l'enregistrement de la compagnie de la vue, `companies[code]`, écrit avec sa compagnie et son hôte quand la vue porte une tentative ou des pages (une vue vide n'écrit aucun enregistrement : elle remplacerait par rien celui d'un autre hôte)."""
    code, host = s.get('company'), s.get('host')
    out = {**raw, 'auto': s.get('auto', True), 'confirmed_host': {**{k: v for k, v in confirmed(raw).items() if k != code}, **confirmed(s)}}      # the view is the WHOLE truth for its own code: a confirmation it no longer carries (the removal of the site) is gone, not restored from the file
    if (s.get('last') or s.get('pages')) and host and isinstance(code, str) and not code_fault(code):
        out['companies'] = {**(raw['companies'] if isinstance(raw.get('companies'), dict) else {}), code: {'company': code, 'host': host, 'last': s.get('last', ''), 'pages': s.get('pages', {})}}
    return out


def _put(path, data):
    """`data` (des octets) écrit à `path` : un nom temporaire ouvert en mode exclusif (un reste ancien, ou un lien, est retiré et jamais suivi), puis `os.replace` (réessayé un peu quand Windows tient la cible ouverte) ;
    False quand c'est impossible : le fichier en place garde alors ses octets et aucun temporaire ne reste. Même forme que `_put` de tools/rad_archive.py."""
    tmp = f'{path}.{os.getpid()}.part'
    try:
        if os.path.lexists(tmp):
            os.remove(tmp)
        with open(tmp, 'xb') as f:
            f.write(data)
        for attempt in range(4):
            try:
                os.replace(tmp, path)
                return True
            except PermissionError:
                if attempt == 3:
                    raise
                time.sleep(0.15)
    except OSError:
        pass
    try:
        os.remove(tmp)
    except OSError:
        pass
    return False


SAVE_LOCK = threading.Lock()      # l'état est lu puis réécrit par les verbes et les passes : un à la fois


def save(path, s):
    """Écrit l'état de la lecture (`merged` : le fichier tel qu'il est, avec la vue `s`) : relu et réécrit sous SAVE_LOCK (aucun enregistrement perdu quand deux requêtes écrivent ensemble), par un fichier temporaire puis
    `os.replace` (un lecteur ne voit jamais un demi-fichier) ; une erreur d'écriture est ignorée, comme avant."""
    with SAVE_LOCK:
        raw = safe_json.load(path, MAX_SETTINGS, {})
        _put(path, json.dumps(merged(raw if isinstance(raw, dict) else {}, s), ensure_ascii=False, indent=1).encode('utf-8'))


def owner(text):
    """(compagnie, hôte) que dit le META d'un fichier produit ('', '' s'il n'en dit aucun : un ancien fichier) : la même marque qu'écrit AircraftDB/datafile.py (`render(..., stamp)`) et que garde shared/data_admin.js."""
    m = re.search(r'const META = (\{[^\n]*\});', text or '')
    meta = safe_json.loads(m.group(1))[0] if m else None
    return (str(meta.get('company') or ''), str(meta.get('host') or '')) if isinstance(meta, dict) else ('', '')


def owned(text, code, host):
    """Vrai quand le fichier produit dit qu'il a été lu pour `code` à `host` ; `code` None : un fichier qui n'est pas celui d'une compagnie (les appareils personnels), pas de garde."""
    return code is None or (bool(host) and owner(text) == (code, host))


KEPT_MAX = 9      # les copies mises de côté, par fichier et par compagnie : la dixième est refusée
KEPT_BYTES = 32 * 1024 * 1024


def _plain(path):
    """Les octets d'un fichier ORDINAIRE (jamais un lien, jamais plus de KEPT_BYTES), None s'il n'y en a pas ; OSError pour un lien, ce qui n'est pas un fichier ordinaire, ou trop gros : data/references/ est un
    dossier du dépôt des données que n'importe quel pilote peut remplir, rien n'y est suivi."""
    if os.path.islink(path):
        raise OSError('link')
    if not os.path.lexists(path):
        return None
    if not os.path.isfile(path) or os.path.getsize(path) > KEPT_BYTES:
        raise OSError('not a plain file')
    with open(path, 'rb') as f:
        return f.read(KEPT_BYTES + 1)


def keep(path, code, host, alone=False):
    """Avant qu'une lecture ne remplace un fichier produit, ce qu'il faut en faire. Un fichier absent, ou celui de `code` à `host`, est laissé. Un fichier SANS marque (ancien) que la compagnie ADOPTE (`alone` : elle est
    seule sur ce poste et rien ne dit le contraire, `company_site.alone` ; son hôte, s'il le garde, est celui d'aujourd'hui) reçoit sa marque, dans son META, et RIEN d'autre : ni les lignes ni les dates ne changent, aucune
    copie. Tout autre fichier (celui d'une autre compagnie, d'un autre hôte, un ancien dans un autre cas) est mis de côté, à côté, avant d'être refait : `<fichier>.<compagnie ou legacy>.kept`, puis `.2.kept` … `.9.kept` quand
    le contenu diffère de ce qui y est déjà (une copie n'écrase jamais l'autre ; un contenu identique ne crée rien) ; rend alors 'reread' (le code fermé de la note de l'écran), sinon ''. Jamais un lien suivi : OSError
    (la page n'est alors pas lue, le fichier n'est pas remplacé) pour un lien, ce qui n'est pas un fichier ordinaire, ou la dixième copie ; la copie passe par `_put`."""
    raw = _plain(path)
    if raw is None:
        return ''
    text = raw.decode('utf-8')
    if owned(text, code, host):
        return ''
    who, at = owner(text)
    m = re.search(r'const META = (\{[^\n]*\});', text)
    meta = safe_json.loads(m.group(1))[0] if m else None
    if alone and not who and at in ('', host) and isinstance(meta, dict):
        if not _put(path, (text[:m.start(1)] + json.dumps({**meta, 'company': code, 'host': host}, ensure_ascii=False, separators=(',', ':')) + text[m.end(1):]).encode('utf-8')):
            raise OSError('stamp')
        return ''
    base = path + '.' + (who if re.fullmatch(r'[a-z0-9]{2,8}', who) else 'legacy')
    for n in range(1, KEPT_MAX + 1):
        dest = base + ('.kept' if n == 1 else f'.{n}.kept')
        have = _plain(dest)
        if have is None:
            if not _put(dest, raw):
                raise OSError('copy')
            return 'reread'
        if have == raw:
            return 'reread'
    raise OSError('too many copies')


def gate(state, setting, force, code='default'):
    """Le geste de CE poste confirme l'hôte du réglage DE CE CODE ; une lecture d'office ne lit que l'hôte confirmé pour ce code. `state` : l'état de tools/.defa_site.json (modifié :
    `confirmed_host`) ; `setting` : l'hôte du réglage de ce code lu par le lanceur ; `force` : le geste ; `code` : la compagnie que la page envoie. Rend None (la lecture peut avoir lieu) ou
    { why, host? } : `code` (code refusé : `code` du refus = `invalid` ou `denied`, rien n'est lu ni confirmé), `unset` (aucun réglage public lu par le lanceur,
    par exemple le réglage de la V2 gardé par le navigateur seul), `unconfirmed` (jamais confirmé par un geste), `changed` (le réglage a changé depuis) ; `host` : le réglage, seulement
    s'il est public. Le geste confirme PUIS lit : une lecture qui échoue laisse l'hôte confirmé. Le geste est ce que la page déclare : le lanceur ne distingue pas un clic d'un `force`
    posé par une page (limite acceptée, les pages sont celles de l'appli) ; une requête qui se dit d'office (`auto`) n'est jamais un geste (launch._post_defa_site)."""
    if code_fault(code):
        return {'why': 'code', 'code': code_fault(code)}
    if not public(setting):
        return {'why': 'unset'}
    host = str(setting).lower()
    if force:
        state['confirmed_host'] = {**confirmed(state), code: host}
        return None
    before = confirmed(state).get(code, '')
    return None if before == host else {'why': 'changed' if before else 'unconfirmed', 'host': host}


def site_moved(rel, text, full):
    """Vrai quand un changement du lot générique du cadre (POST /__setup/frame, `frame_batch`) changerait le champ `site` du réglage d'une compagnie (airline/settings.json, airline/<code>/settings.json, code permis) :
    le lot réécrit le TEXTE entier du fichier et remettrait une ancienne valeur par-dessus celle que le verbe vient d'écrire et de confirmer (« confirmé = écrit »). `text` : le texte reçu (None : une suppression,
    non gardée) ; `full` : le fichier actuel. Un texte qui n'est pas un objet JSON n'est pas jugé ici (le lot l'écrit comme avant) ; un fichier absent ou illisible n'a pas de `site`. C'est le garde d'un contrat :
    aucun écran ne doit pouvoir produire un tel lot, ce n'est pas le refus d'un geste."""
    m = re.fullmatch(r'airline/(?:([^/]+)/)?settings\.json', rel, re.I)      # sans la casse : sous Windows et macOS `Airline/Settings.json` est le même fichier
    if not m or text is None or code_fault((m.group(1) or 'default').lower()):
        return False
    new = safe_json.loads(text)[0]
    old = safe_json.read(full, MAX_SETTINGS)[0]
    return isinstance(new, dict) and new.get('site') != (old.get('site') if isinstance(old, dict) else None)


def view(setting, state, code='default'):
    """La ligne « le site de votre compagnie » de la liste des sites contactés (GET /__setup/sites?code=…) : { company: { host, name, confirmed } } quand un site public est réglé pour ce code,
    {} sinon ; `confirmed` : l'hôte confirmé POUR CE CODE est celui du réglage."""
    host = str(setting or '').lower()
    return {'company': {'host': host, 'name': NAME, 'confirmed': confirmed(state).get(code, '') == host}} if public(host) else {}


def check(url, setting):
    """(hôte, code, raison) de l'adresse demandée par la page, avant tout appel : code '' si elle est permise, sinon `invalid` (une adresse qui n'est pas une adresse
    d'hôte exacte en https) ou `denied` (une adresse bien formée mais refusée) ; raison : un mot constant pour la console. `setting` : l'hôte du réglage du lanceur."""
    s = str(url)
    if len(s) > MAX_URL:
        return '', 'invalid', 'too long'
    u = urllib.parse.urlsplit(s)
    # un hôte écrit en capitales est le même hôte : comparé en minuscules (le nom de l'hôte, jamais le chemin)
    host = net_hosts.host_of(urllib.parse.urlunsplit(u._replace(netloc=u.netloc.lower())), idn=True) if u.scheme == 'https' else None
    if host is None:
        return '', 'invalid', 'not an https address of an exact host'
    if not setting:
        return host, 'denied', 'no company site set'
    if not public(host) or not public(setting):
        return host, 'denied', 'local or private address'
    if host != str(setting).lower():
        return host, 'denied', 'not the company site'
    return host, '', ''


def _opener(host):
    """L'ouvreur de la lecture : celui du lanceur, sans quitter cet hôte (net_hosts.opener) ; remplacé par un faux dans les cas."""
    return net_hosts.opener(({host},), what='site de la compagnie', idn=True)


OPENER = _opener


def fetch(url, setting, refusal=None):
    """(octets, code, raison) de la page : le refus de `gate` s'il y en a un (`denied`), `check` ensuite (rien n'est ouvert sans eux), puis la lecture bornée ; octets None dès qu'un
    code est rendu, jamais une page coupée. Codes : `denied` et `invalid` (check, ou un type ou une taille hors des bornes), `network` (le site n'a pas répondu, une redirection refusée, l'échéance)."""
    if refusal:
        return None, refusal.get('code', 'denied'), refusal['why']
    host, code, why = check(url, setting)
    if code:
        return None, code, why
    try:
        with OPENER(host).open(url, timeout=30) as f:
            kind = str(f.headers.get('Content-Type') or '').split(';')[0].strip().lower()
            if kind not in TYPES:
                return None, 'invalid', 'type of the answer'
            try:
                size = int(f.headers.get('Content-Length') or 0)
            except ValueError:
                return None, 'invalid', 'length of the answer'
            if size > MAX_BYTES:
                return None, 'invalid', 'answer too large'
            parts, got, until = [], 0, time.monotonic() + MAX_SECONDS
            while True:
                part = f.read(min(CHUNK, MAX_BYTES + 1 - got))
                if not part:
                    return b''.join(parts), '', ''
                got += len(part)
                if got > MAX_BYTES:
                    return None, 'invalid', 'answer too large'
                if time.monotonic() > until:
                    return None, 'network', 'answer too slow'
                parts.append(part)
    except Exception as e:      # tout échec de la lecture est refusé fermé (une lecture coupée, http.client.IncompleteRead, n'est pas une OSError et ce module n'importe pas http.client : K2414) ; le détail est dit à la console par l'ouvreur (outbound.log), ici un mot constant
        return None, 'network', 'no answer' if isinstance(e, OSError) else 'unreadable answer'


def accept(a):
    """(url, hôte, compagnie, code, raison) du corps { site, code } du verbe qui écrit le site (`code` : la compagnie que la page envoie, `default` sans lui ; `author` : le trigramme du commit, obligatoire, les règles de frame_batch) : l'adresse NORMALISÉE (l'hôte en minuscules, un nom à caractères spéciaux converti UNE fois en sa forme ASCII
    `xn--…`, jamais décodée ensuite) et son hôte (la chaîne vide, après le strip, est le RETRAIT : adresse et hôte vides, sans code), ou un code : `denied` (un corps qui dit `auto`, ou une adresse locale ou privée), `invalid` (tout autre corps, une adresse qui n'est pas en
    https d'un hôte exact). Rien n'est lu au réseau."""
    if isinstance(a, dict) and 'auto' in a:
        return '', '', '', 'denied', 'of its own accord'
    if not isinstance(a, dict) or not {'site', 'author'} <= set(a) <= {'site', 'code', 'author'} or not isinstance(a['site'], str) or not isinstance(a['author'], str):
        return '', '', '', 'invalid', 'body'
    if not re.fullmatch(r'[A-Z0-9]{2,5}', a['author'].upper()) or a['author'].upper() == 'ANON':      # les règles de frame_batch : jamais un nom d'auteur libre
        return '', '', '', 'invalid', 'author'
    company = a.get('code', 'default')
    if code_fault(company):
        return '', '', '', code_fault(company), 'company code'
    s = a['site'].strip()
    if not s:
        return '', '', company, '', ''      # `site: ''` (nothing after the strip): NO site, the removal ; `null`, an absent field or another value is refused below, as before
    try:
        u = urllib.parse.urlsplit(s)
        host, port = u.hostname, u.port
    except ValueError:
        return '', '', '', 'invalid', 'not an address'
    if not s or len(s) > MAX_URL or u.scheme != 'https' or not host or len(host) > 253 or u.username is not None or u.password is not None or port not in (None, 443):
        return '', '', '', 'invalid', 'not an https address of an exact host'
    if not host.isascii():
        try:
            u = u._replace(netloc=host.encode('idna').decode('ascii'))
        except UnicodeError:
            return '', '', '', 'invalid', 'name'
    url = urllib.parse.urlunsplit(u._replace(netloc=u.netloc.lower()))
    host = net_hosts.host_of(url, idn=True)
    if host is None:
        return '', '', '', 'invalid', 'not an https address of an exact host'
    return (url, host, company, '', '') if public(host) else ('', host, company, 'denied', 'local or private address')


def write(body, L):
    """(réponse, statut) de POST /__setup/company-site : le LANCEUR écrit le champ `site` du réglage de la compagnie (airline/settings.json pour `default`, airline/<code>/settings.json sinon :
    l'endroit où il le lit, `launch.airline_host`) et confirme dans le MÊME appel, POUR CE CODE, l'hôte qu'il vient d'écrire (celui de la valeur reçue normalisée, jamais celui relu du fichier).
    Corps : { site, author, code } (`author` : le trigramme au nom duquel le fichier est commité, les règles de frame_batch ; `code` : la compagnie que la page envoie ; `default` sans lui ; rien d'autre).
    Le fichier est écrit ET commité par `launch.frame_batch` (`site_ok=True` : il passe SEUL son propre garde du champ `site`), le même chemin que les autres réglages : un fichier écrit sans commit
    resterait « modifié » dans l'arbre de data/ ; si data/ n'est pas un dépôt git, il est écrit sans commit, comme frame_batch. Réponse : { ok, host, head } (l'hôte retenu, sa forme ASCII telle quelle ;
    head : la tête de l'arbre après le commit, celle de frame_batch ; `warning: 'merge-pending'` seulement quand une fusion attend dans data/ : frame_batch écrit alors SANS commit, l'hôte est confirmé, la page traduit le code) ou { ok: false, code, message } (400 `invalid`, 403 `denied`, 404 `missing` : le dossier d'une compagnie qui n'existe pas n'est
    pas créé, 500 `failed`). Une écriture refusée ne commite rien ni ne confirme rien. L : le module du lanceur
    (DATA, data_file, FRAME_LOCK, _tree_forget, DEFA_LOCK, defa_state, _defa_save, say, FAULTS)."""
    a = safe_json.loads(body.decode('utf-8', 'replace'))[0] if isinstance(body, bytes) and len(body) <= MAX_BODY else None
    url, host, company, code, why = accept(a)
    if not code:
        code, why = 'failed', 'not written'
        full = L.data_file(rel(company))
        if full and company != 'default' and not os.path.isdir(os.path.dirname(full)):
            code, why, full = 'missing', 'no folder for this company', ''
        if full and L.DEFA_LOCK.acquire(timeout=5):
            try:
                with L.FRAME_LOCK:      # la tête et le réglage lus ensemble ; frame_batch reprend le verrou : sa tête `parent` garde l'écriture contre un lot arrivé entre-temps
                    L._tree_forget()
                    head = L.frame_tree()[0]
                    doc, reason = safe_json.read(full, MAX_SETTINGS)
                doc = {} if reason == 'missing' else doc
                if (not reason or reason == 'missing') and isinstance(doc, dict):
                    text = json.dumps({**doc, 'site': url} if url else {k: v for k, v in doc.items() if k != 'site'}, ensure_ascii=False, indent=2) + '\n'
                    r, st = L.frame_batch({'parent': head, 'author': a['author'], 'message': f'{a["author"].upper()} : site de la compagnie', 'changes': [{'path': rel(company), 'text': text}]}, site_ok=True) if url or 'site' in doc else ({'ok': True, 'head': head}, 200)      # a removal with no `site` to remove writes nothing, commits nothing
                    if r.get('ok'):
                        s = L.defa_state(company)
                        s['confirmed_host'] = {**confirmed(s), company: host} if url else {k: v for k, v in confirmed(s).items() if k != company}      # the removal erases the host confirmed for THIS code with the field
                        L._defa_save(s)
                        return {'ok': True, 'host': host, 'head': r['head'], **({'warning': 'merge-pending'} if r.get('warning') else {})}, 200
                    why = f'not written ({st})'
            except OSError:
                pass
            finally:
                L.DEFA_LOCK.release()
    L.say(f'site de la compagnie : refusé ({why})')
    return {'ok': False, 'code': code, 'message': L.FAULTS[code]}, {'denied': 403, 'invalid': 400, 'missing': 404}.get(code, 500)
