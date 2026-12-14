"""Politique de sécurité du contenu (CSP) de la suite, commune au lanceur (en-tête, tools/launch.py) et au site sans
lanceur (balise meta posée dans chaque page par tools/build_pages.py : GitHub Pages n'envoie pas d'en-têtes ; l'appli
iOS reprend ce site). Les pages ne contactent (fetch, cartes, workers) que la suite et les services prévus : un script
injecté ne peut plus envoyer les données ailleurs par requête. Scripts : ceux de la suite (dont pdf.js, dans shared/vendor/pdfjs/), en ligne
(pages actuelles), et acorn épinglé. Images : celles de la suite, en données (data:) ou locales (blob:) seulement (SOG-0574, décision de l'ergonome du
23 nov. 2026 : une image d'un autre hôte est refusée ; les fonds de carte passent par fetch, donc par connect-src, pas par img-src). Liens et
navigation : non restreints (liens d'aide) — fuite résiduelle documentée (docs/technique/AUDIT_SECURITE_2026-10-07.md, M2 ; APPLI_AUTONOME_SECURITE.md, S1).
"""
import os
import re
import urllib.parse

CONNECT = [
    # fonds de carte, relief, points OSM (map_planner, map_parser, sia_base, profil vertical)
    'https://tiles.openfreemap.org', 'https://tiles.versatiles.org', 'https://vector.openstreetmap.org',
    'https://tile.openstreetmap.org', 'https://a.tile.opentopomap.org', 'https://b.tile.opentopomap.org',
    'https://c.tile.opentopomap.org', 'https://s3.amazonaws.com/elevation-tiles-prod/', 'https://overpass-api.de',
    # plans de vol, réseaux, météo
    'https://www.simbrief.com', 'https://dispatch.simbrief.com', 'https://api.ivao.aero', 'https://data.vatsim.net',
    # dépôt des données par l'API GitHub (accès aux données, shared/github_data.js)
    'https://api.github.com',
    # dépôt des données sur une instance GitLab publique, appelée par la page sans lanceur (frame/store/transport_gitlab.js,
    # api https://<hôte>/api/v4) : les hôtes de SogConfig.PROVIDER_TABLE.gitlab.hosts (frame/settings/config.js) — une seule
    # liste à tenir à jour, citée des deux côtés (Python ne lit pas le JS) ; ils servent CORS. 31 oct. 2026 : le téléphone de
    # l'utilisateur, servi par github.io, voyait l'appel bloqué ici avant de partir (« unreachable: gitlab.com (TypeError) »)
    'https://gitlab.com', 'https://framagit.org',
    'https://metar.vatsim.net', 'https://api.open-meteo.com', 'https://archive-api.open-meteo.com',
    # TAF sans lanceur (appli Pilote V3, clé personnelle de l'appareil ajoutée par le cadre)
    'https://avwx.rest',
    # base mondiale des aérodromes (sources.airports) et purge de son cache
    'https://cdn.jsdelivr.net', 'https://purge.jsdelivr.net',
]
SCRIPTS = ['https://cdnjs.cloudflare.com/ajax/libs/acorn/']      # pdf.js n'est plus chargé d'un CDN : il est dans shared/vendor/pdfjs/ (Q-0140, lot C, 29 nov. 2026) ; jsDelivr reste en connect-src seulement (base mondiale des aérodromes)
ORIGIN_RE = re.compile(r'^(?:https://[a-z0-9-]+(?:\.[a-z0-9-]+)+(?::\d{1,5})?|http://(?:localhost|127\.0\.0\.1|\[::1\])(?::\d{1,5})?)$')


def site_origin(url):
    """Origine (schéma, hôte, port) d'une adresse https (ou http de cette machine) ; '' sinon."""
    try:
        u = urllib.parse.urlsplit(str(url or '').strip())
        o = f'{u.scheme}://{u.hostname}' + (f':{u.port}' if u.port else '') if u.scheme and u.hostname else ''
    except ValueError:
        return ''
    return o.lower() if ORIGIN_RE.match(o.lower()) else ''


def config_sites(config_text):
    """Origines des adresses https du texte de la configuration (config/repository_tree : dépôt de la suite, sources),
    réglées par le code, pas par la page."""
    return sorted({site_origin(u) for u in re.findall(r'https://[^\s"\'`]+', config_text or '')} - {''})


# ---- V3 : hôtes publics qu'une bibliothèque d'un module appelle elle-même (meta.net, frame/SPEC.md § 3.2 : MapLibre et
# ses tuiles), jamais par ctx.net ni par le lanceur ; https seulement ; « hôte » ou « hôte/chemin » (préfixe de chemin)
NET_RE = re.compile(r'^[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/[A-Za-z0-9._~/-]*)?$')


class MetaError(OSError):
    """La meta d'un module n'est pas lisible (SOG-0728 T1) : pas de meta.js, ou rien de lisible dans son `export const meta`.
    Une ERREUR, jamais un avertissement : une politique faite sans les hôtes d'un module casserait ses cartes sans un mot. C'est une
    OSError : le lanceur (SOG-0219, une lecture qui échoue garde la politique précédente, ou la base, la plus stricte) la traite comme
    une lecture ratée ; la publication (tools/build_pages.py) et les cas de test, eux, s'arrêtent dessus."""


def app_modules(root):
    """Identifiants des modules de la suite V3 : chaque dossier de modules/ qui a un module.js ou un meta.js (SOG-0728 T1 : la
    table des applis de frame/app.js n'est plus un texte lisible ici, `APP` y est une fonction) ; [] sans dossier modules/."""
    base = os.path.join(root, 'modules')
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return []
    return [m for m in names if os.path.isfile(os.path.join(base, m, 'module.js')) or os.path.isfile(os.path.join(base, m, 'meta.js'))]


def module_files(root):
    """Meta de chaque module de la suite V3 (modules/<id>/meta.js, SOG-0728 T1 : la meta n'est plus dans module.js)."""
    return [os.path.join(root, 'modules', m, 'meta.js') for m in app_modules(root)]


def module_hosts_by(root):
    """{ identifiant du module : [sources CSP] } des hôtes déclarés par meta.net de chaque module de la suite V3 (https://hôte ou https://hôte/chemin/), dans l'ordre des modules ; un module
    sans hôte n'y est pas ; une entrée qui n'est pas un hôte public écrit simplement est ignorée. Lève MetaError si la liste des modules est vide, si un module n'a pas de meta.js, ou si sa meta
    n'y est pas lisible."""
    mods = app_modules(root)
    if not mods:
        raise MetaError('modules/ : aucun module trouvé (ni module.js ni meta.js) — une politique sans la lecture des modules n\'a pas de sens')
    by = {}
    for m in mods:
        p = os.path.join(root, 'modules', m, 'meta.js')
        try:
            with open(p, encoding='utf-8') as f:
                text = f.read()
        except OSError as e:
            raise MetaError(f'{os.path.relpath(p, root)} : meta du module illisible ({e.__class__.__name__}) — chaque module a son meta.js') from e
        meta = re.search(r'export const meta = \{(.*?)\n\};', text, re.S)
        if not meta:
            raise MetaError(f'{os.path.relpath(p, root)} : pas de « export const meta = {{ … }}; » lisible')
        net = re.search(r'\bnet\s*:\s*\[([^\]]*)\]', meta.group(1))
        out = []
        for a, b in re.findall(r"'([^']*)'|\"([^\"]*)\"", net.group(1) if net else ''):
            host = (a or b).strip().lower().removeprefix('https://')
            if not NET_RE.match(host) or host.split('/')[0] in ('localhost',) or re.fullmatch(r'[\d.]+', host.split('/')[0]):
                continue
            src = 'https://' + host if '/' not in host else 'https://' + host.rstrip('/') + '/'
            if src not in out:
                out.append(src)
        if out:
            by[m] = out
    return by


def module_hosts(root):
    """Sources CSP des hôtes déclarés par meta.net des modules, dans l'ordre, sans doublon (la liste de `module_hosts_by`, à plat) ; mêmes erreurs."""
    out = []
    for hosts in module_hosts_by(root).values():
        out += [h for h in hosts if h not in out]
    return out


# Une page d'outil qui appelle un hôte de plus (SOG-0083, apps/outils/pelicandromes/ : le fond satellite d'Esri, voulu par l'utilisateur le 10 nov. 2026 :
# « oui pour esri ») : la politique de CETTE page seulement, jamais celle des autres ; { chemin de la page, en minuscules : [hôtes de connect-src] } ; rien pour
# script-src (les bibliothèques de la page sont celles du dépôt).
PAGES = {
    '/apps/outils/pelicandromes/index.html': ['https://server.arcgisonline.com'],
    # la vue satellite du cadre (frame/SPEC.md § 3.13) : le document porte SA politique, plus étroite (tools/satview_page.py) ; inscrit ici pour que Réglages la montre
    '/__setup/satview': ['https://server.arcgisonline.com'],
}
# le nom d'écran d'une page de PAGES (fr, en, de, es), que Réglages montre à la place de son chemin (sans nom : le chemin) ; une page ajoutée à PAGES ajoute ici le sien
PAGE_NAMES = {
    '/apps/outils/pelicandromes/index.html': ['Pélicandromes, vérification GPS', 'Pelican sites, GPS check', 'Löschwasserstellen, GPS-Prüfung', 'Puntos de carga de agua, verificación GPS'],
    '/__setup/satview': ['Fond satellite de Maintenance', 'Satellite imagery in Maintenance', 'Satellitenbild in der Wartung', 'Fondo satelital de Mantenimiento'],
}


def value(extra=(), meta=False, page=''):
    """Valeur de la politique : connect-src (liste fixe, puis extra : configuration, sites autorisés) ; meta : sans
    frame-ancestors (ignoré dans une balise meta ; le site sans lanceur n'a pas d'en-tête pour l'imposer) ; page : le chemin d'une page de PAGES, dont
    les hôtes s'ajoutent à connect-src."""
    connect = ' '.join(dict.fromkeys(["'self'", *CONNECT, *extra, *PAGES.get(str(page).lower(), ())]))
    return (f"connect-src {connect}; worker-src 'self' blob:; script-src 'self' 'unsafe-inline' {' '.join(SCRIPTS)}; "
            "img-src 'self' data: blob:; object-src 'none'; base-uri 'self'; form-action 'self'" + ('' if meta else "; frame-ancestors 'self'"))
