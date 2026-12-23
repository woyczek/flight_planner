"""La lecture du site de la compagnie par le lanceur (flotte et journal des vols, POST /__setup/defa-site) : les BORNES.

L'hôte est LIBRE par nature : c'est le site que le pilote a réglé lui-même (data/airline/settings.json, champ site, lu par `launch.airline_host`). Il n'est donc pas
une ligne de table : il est BORNÉ par des règles, toutes tenues AVANT le moindre appel et jamais décidées sur une adresse que la page donne (décision J de
l'ergonome, 23 déc. 2026) :

  · l'hôte demandé est CELUI du réglage lu par le lanceur ; sans réglage de compagnie, rien n'est demandé ;
  · une lecture d'office (`auto`) ne lit que l'hôte CONFIRMÉ par un GESTE de ce poste (`force` : « Relire maintenant ») : `confirmed_host`, gardé dans tools/.defa_site.json,
    hors des données. Le réglage est synchronisé (data/airline/settings.json est dans le dépôt des données) : un réglage empoisonné n'est jamais contacté d'office, puis retenu.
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


def gate(state, setting, force):
    """Le geste de CE poste confirme l'hôte du réglage ; une lecture d'office ne lit que l'hôte confirmé. `state` : l'état de tools/.defa_site.json (modifié : `confirmed_host`) ;
    `setting` : l'hôte du réglage lu par le lanceur ; `force` : le geste. Rend None (la lecture peut avoir lieu) ou { why, host? } : `unset` (aucun réglage public lu par le lanceur,
    par exemple le réglage de la V2 gardé par le navigateur seul), `unconfirmed` (jamais confirmé par un geste), `changed` (le réglage a changé depuis) ; `host` : le réglage, seulement
    s'il est public. Le geste confirme PUIS lit : une lecture qui échoue laisse l'hôte confirmé. Le geste est ce que la page déclare : le lanceur ne distingue pas un clic d'un `force`
    posé par une page (limite acceptée, les pages sont celles de l'appli) ; une requête qui se dit d'office (`auto`) n'est jamais un geste (launch._post_defa_site)."""
    if not public(setting):
        return {'why': 'unset'}
    host = str(setting).lower()
    if force:
        state['confirmed_host'] = host
        return None
    confirmed = str(state.get('confirmed_host') or '')
    return None if confirmed == host else {'why': 'changed' if confirmed else 'unconfirmed', 'host': host}


def view(setting, state):
    """La ligne « le site de votre compagnie » de la liste des sites contactés (GET /__setup/sites) : { company: { host, name, confirmed } } quand un site public est réglé, {} sinon."""
    host = str(setting or '').lower()
    return {'company': {'host': host, 'name': NAME, 'confirmed': str(state.get('confirmed_host') or '') == host}} if public(host) else {}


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
        return None, 'denied', refusal['why']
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
    """(url, hôte, code, raison) du corps { site } du verbe qui écrit le site : l'adresse NORMALISÉE (l'hôte en minuscules, un nom à caractères spéciaux converti UNE fois en sa forme ASCII
    `xn--…`, jamais décodée ensuite) et son hôte, ou un code : `denied` (un corps qui dit `auto`, ou une adresse locale ou privée), `invalid` (tout autre corps, une adresse qui n'est pas en
    https d'un hôte exact). Rien n'est lu au réseau."""
    if isinstance(a, dict) and 'auto' in a:
        return '', '', 'denied', 'of its own accord'
    if not isinstance(a, dict) or set(a) != {'site'} or not isinstance(a['site'], str):
        return '', '', 'invalid', 'body'
    s = a['site'].strip()
    try:
        u = urllib.parse.urlsplit(s)
        host, port = u.hostname, u.port
    except ValueError:
        return '', '', 'invalid', 'not an address'
    if not s or len(s) > MAX_URL or u.scheme != 'https' or not host or len(host) > 253 or u.username is not None or u.password is not None or port not in (None, 443):
        return '', '', 'invalid', 'not an https address of an exact host'
    if not host.isascii():
        try:
            u = u._replace(netloc=host.encode('idna').decode('ascii'))
        except UnicodeError:
            return '', '', 'invalid', 'name'
    url = urllib.parse.urlunsplit(u._replace(netloc=u.netloc.lower()))
    host = net_hosts.host_of(url, idn=True)
    if host is None:
        return '', '', 'invalid', 'not an https address of an exact host'
    return (url, host, '', '') if public(host) else ('', host, 'denied', 'local or private address')


def write(body, L):
    """(réponse, statut) de POST /__setup/company-site : le LANCEUR écrit le champ `site` de data/airline/settings.json (l'endroit où il le lit : `launch.airline_host`) et confirme dans le
    MÊME appel l'hôte qu'il vient d'écrire (`confirmed_host` : celui de la valeur reçue normalisée, jamais celui relu du fichier). Corps : { site } seul. Réponse : { ok, host } (l'hôte retenu,
    sa forme ASCII telle quelle) ou { ok: false, code, message } (400 `invalid`, 403 `denied`, 500 `failed`). Une écriture sans `site` ne confirme rien. L : le module du lanceur
    (DATA, data_file, FRAME_LOCK, _tree_forget, DEFA_LOCK, defa_state, _defa_save, say, FAULTS)."""
    a = safe_json.loads(body.decode('utf-8', 'replace'))[0] if isinstance(body, bytes) and len(body) <= MAX_BODY else None
    url, host, code, why = accept(a)
    if not code:
        code, why = 'failed', 'not written'
        full = L.data_file('airline/settings.json')
        if full and L.DEFA_LOCK.acquire(timeout=5):
            try:
                with L.FRAME_LOCK:
                    doc, reason = safe_json.read(full, MAX_SETTINGS)
                    doc = {} if reason == 'missing' else doc
                    if (not reason or reason == 'missing') and isinstance(doc, dict):
                        os.makedirs(os.path.dirname(full), exist_ok=True)
                        with tempfile.NamedTemporaryFile('w', dir=os.path.dirname(full), suffix='.tmp', delete=False, encoding='utf-8', newline='') as f:
                            f.write(json.dumps({**doc, 'site': url}, ensure_ascii=False, indent=2) + '\n')
                        try:
                            os.replace(f.name, full)
                        except OSError:
                            os.remove(f.name)      # rien n'est laissé à côté du réglage
                            raise
                        L._tree_forget()
                        s = L.defa_state()
                        s['confirmed_host'] = host
                        L._defa_save(s)
                        return {'ok': True, 'host': host}, 200
            except OSError:
                pass
            finally:
                L.DEFA_LOCK.release()
    L.say(f'site de la compagnie : refusé ({why})')
    return {'ok': False, 'code': code, 'message': L.FAULTS[code]}, {'denied': 403, 'invalid': 400}.get(code, 500)
