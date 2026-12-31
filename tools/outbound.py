"""Requêtes sortantes du lanceur et de ses travaux (V3, 30 oct. 2026).

- Un seul User-Agent, nommé : « SOG-launcher/<version> (+adresse du projet) ». Certains services refusent celui de urllib
  (« Python-urllib/3.x ») : la découverte OpenID d'IVAO, derrière Cloudflare, répondait 403.
- Une ligne de console pour chaque échec : le service, l'hôte, le chemin et le code (« HTTP 403 ») ou la nature de l'erreur
  réseau ; jamais les paramètres de l'adresse, un en-tête, un corps ni un jeton.

Les ouvreurs du lanceur se construisent ici (opener) ; urlopen remplace urllib.request.urlopen. Bibliothèque standard seulement.
"""
import http.client
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

import host_gate  # 23 déc. 2026 : une requête à la fois vers le SIA (l'ergonome ; accord de BUGS)

PROJECT = 'https://framagit.org/asr/flight_planner'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def release_version(root=ROOT):
    """La version de la suite (config/repository_tree, release.version) du dossier root ; '' si elle est illisible."""
    for p in (os.path.join(root, 'config', 'repository_tree'), os.path.join(root, 'repository_tree')):
        try:
            with open(p, encoding='utf-8') as f:
                m = re.search(r'release\s*:\s*\{[^}]*?version\s*:\s*"([0-9A-Za-z.+-]{1,40})"', f.read())
            if m:
                return m.group(1)
        except OSError:
            pass
    return ''


def release_stamp(root=ROOT, web=None):
    """{ version, date, time, web } de la suite d'après son seul bloc « release » (config/repository_tree) : la forme que le
    statut du lanceur sert à une suite sans git (installée par un paquet ou une archive), qui ne sait pas dire son SHA ni l'heure
    d'un commit ; None si la version est illisible. La date est celle de la version (AAAA-MM-JJ), '' si elle manque."""
    version = release_version(root)
    if not version:
        return None
    date = ''
    for p in (os.path.join(root, 'config', 'repository_tree'), os.path.join(root, 'repository_tree')):
        try:
            with open(p, encoding='utf-8') as f:
                m = re.search(r'release\s*:\s*\{[^}]*?date\s*:\s*"(\d{4}-\d{2}-\d{2})"', f.read())
        except OSError:
            continue
        if m:
            date = m.group(1)
            break
    return {'version': version[:80], 'date': date, 'time': '', 'web': web}


def _version():
    """La version de la suite (release_version) ; « 0 » si elle est illisible."""
    return release_version() or '0'


VERSION = _version()
UA = f'SOG-launcher/{VERSION} (+{PROJECT})'


def where(url):
    """« hôte/chemin » d'une adresse, sans identifiants, requête ni ancre (ce qui peut porter un jeton) ; chaque segment du
    chemin coupé à son premier « ; » (EAD Basic y met « ;jsessionid=… », que urlsplit laisse dans le chemin) ; 160 signes au plus."""
    try:
        u = urllib.parse.urlsplit(str(url))
        path = '/'.join(s.split(';')[0] for s in (u.path or '/').split('/'))
        return f'{u.hostname or "?"}{path}'[:160]
    except ValueError:
        return '?'


def reason(e):
    """« HTTP 403 » pour une réponse d'erreur ; sinon la nature de l'échec réseau (« URLError (timeout) », « TimeoutError »)."""
    if isinstance(e, urllib.error.HTTPError):
        return f'HTTP {e.code}'
    if isinstance(e, urllib.error.URLError):
        r = e.reason
        return f'URLError ({type(r).__name__ if isinstance(r, BaseException) else str(r)[:60]})'
    return type(e).__name__


def log(url, e, what=''):
    """La ligne de console d'un échec sortant (jamais un secret : where et reason seulement)."""
    import console_log      # SOG-0265 : horodaté, les répétitions comptées
    console_log.emit(f'[sortant] échec{" " + what if what else ""} : {where(url)} : {reason(e)}')


class SameHost(urllib.request.HTTPRedirectHandler):
    """Une redirection n'est suivie que vers le même hôte (et en https si l'adresse l'était) ; sinon une erreur : les contrôles
    faits sur une adresse (lue sur une page, calculée par un verbe) valent pour toute la requête, pas pour la première seulement."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        a, b = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if b.hostname != a.hostname or (a.scheme == 'https' and b.scheme != 'https'):
            raise urllib.error.HTTPError(newurl, code, f'redirect to another host refused: {b.hostname}', headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def opener(*handlers, what='', quiet=()):
    """Un ouvreur urllib qui pose UA (si la requête n'a pas le sien), ne suit une redirection que sur le même hôte (SameHost,
    sauf si un gestionnaire de redirection est donné : _NoRedirect d'OpenID et de GitLab, _RelayRedirect du relais, StayOnHost
    d'EAD) et journalise chaque échec (sauf les codes de quiet : une absence attendue, 404 d'une carte non publiée, que le
    travail dit lui-même)."""
    redirect = any(isinstance(h, type) and issubclass(h, urllib.request.HTTPRedirectHandler)
                   or isinstance(h, urllib.request.HTTPRedirectHandler) for h in handlers)
    op = urllib.request.build_opener(*handlers, *(() if redirect else (SameHost,)))
    op.addheaders = [('User-agent', UA)]
    raw = op.open

    def open_(req, data=None, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, what=what):
        # what : le service dit en console, celui de l'ouvreur ou celui de l'appel (un ouvreur partagé : IVAO, GitLab, relais)
        try:
            url = getattr(req, 'full_url', req)      # la porte par hôte (tools/host_gate.py) : une requête à la fois vers le SIA, le geste d'abord ; transparente pour le reste
            method = req.get_method() if hasattr(req, 'get_method') else ('POST' if data is not None else 'GET')
            return host_gate.open_through(url, method, what == 'cartes', lambda: raw(req, data, timeout))
        except urllib.error.HTTPError as e:
            if e.code not in quiet:
                log(getattr(req, 'full_url', req), e, what)
            raise
        except (OSError, ValueError) as e:
            log(getattr(req, 'full_url', req), e, what)
            raise
    op.open = open_
    return op


_DEFAULT = opener()
_QUIET = opener(quiet=(404, 410))


def urlopen(req, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, absent_ok=False):
    """urllib.request.urlopen avec UA et le journal des échecs ; absent_ok : un 404 / 410 n'est pas écrit (absence attendue)."""
    return (_QUIET if absent_ok else _DEFAULT).open(req, timeout=timeout)


# 31 déc. 2026 (tools/fra_archive.py ; Sécurisation, G6 : une sortie nouvelle passe par ce module, jamais par un import réseau de plus) : ce que la prise des points FRA emprunte, AJOUTÉ sans changer un ouvreur existant.
class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Un gestionnaire qui ne suit AUCUNE redirection (`opener(NoRedirect())` : la requête que l'on suivrait est déjà partie) : la réponse 3xx devient une erreur HTTP, un refus du site."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


Request = urllib.request.Request
NET_ERRORS = (OSError, http.client.HTTPException, ValueError)      # ce qu'une requête peut lever sans que ce soit une faute du programme (réseau, réponse mal formée)


def not_resolved(e):
    """Vrai quand le nom de l'hôte n'a pas été résolu (rien n'a quitté la machine) : l'échec d'une requête qui n'a jamais été envoyée."""
    return isinstance(e, socket.gaierror) or isinstance(getattr(e, 'reason', None), socket.gaierror)
