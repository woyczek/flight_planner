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
                        s = L.defa_state()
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
