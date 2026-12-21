"""« Cet appareil s'oublie » : la route POST /__setup/devices/forget-me (alpha 7, « Tout réinitialiser sur cet appareil »).

Un appareil appairé (réseau local ou relais) ne peut pas effacer son propre cookie d'appairage (HttpOnly) et la révocation est réservée au poste
(`/__setup/devices/revoke`). Cette route retire de la liste UN appareil : celui de la requête, reconnu par SON cookie du canal d'ARRIVÉE, et
efface ce cookie. Règles (avis de Sécurisation, 21 déc. 2026) :
  · aucun paramètre, en-tête ni corps n'entre dans le choix de l'appareil ; l'appel est exactement `device_access.forget(device_id=…)` ;
  · le cookie lu est celui du canal d'arrivée seulement (relais : sog_relay ; réseau local : sog_lan_<port>) ; l'autre est ignoré ; sur le poste (ni l'un
    ni l'autre) aucun cookie n'est lu ;
  · la réponse est la MÊME dans tous les cas (200 {"ok": true}, effacement du cookie, pas de cache) : la route, ouverte à un appareil non appairé,
    ne dit pas si un cookie était valide ; rejouable sans erreur ;
  · le journal du lanceur dit le canal et l'heure, jamais le cookie ni l'identifiant de l'appareil ;
  · la connexion est fermée après la réponse (le corps n'est jamais lu : il ne peut pas devenir la requête suivante).
Bibliothèque standard seulement."""
import http.cookies
import time

import device_access

BODY = b'{"ok": true}'


def cookie_of(headers, name):
    """La valeur du cookie `name` de la requête ('' s'il manque ou si l'en-tête est tordu)."""
    jar = http.cookies.SimpleCookie()
    try:
        jar.load(headers.get('Cookie') or '')
    except http.cookies.CookieError:
        return ''
    return jar[name].value if name in jar else ''


def forget_me(h, say):
    """L'appareil de la requête `h` s'oublie (un gestionnaire du lanceur) ; `say` : la console du lanceur."""
    relay = h._relay()
    channel = 'relay' if relay else 'lan'
    name = device_access.RELAY_COOKIE if relay else device_access.lan_cookie(h.port)
    dev = device_access.paired(cookie_of(h.headers, name), channel) if (relay or h._lan()) else None
    if dev:
        device_access.forget(device_id=dev['id'])
        say(f'  {"Relais" if relay else "Réseau local"} : un appareil a oublié son appairage ({time.strftime("%H:%M")}).')
    h.close_connection = True
    h.send_response(200)
    h.send_header('Content-Type', 'application/json; charset=utf-8')
    h.send_header('Cache-Control', 'no-store')
    h.send_header('Content-Length', str(len(BODY)))
    h.send_header('Set-Cookie', f'{name}=; Path=/; Max-Age=0; HttpOnly; ' + ('Secure; SameSite=Lax' if relay else 'SameSite=Strict'))
    h.end_headers()
    h.wfile.write(BODY)
