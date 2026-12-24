"""Site statique de la suite pour GitHub Pages (appli sans lanceur, docs/technique/APPLI_AUTONOME.md).

Copie les fichiers suivis par git (sans data/ : les données viennent du dépôt GitHub des données, par le service worker
sw.js) dans un dossier de sortie, comme le lanceur les sert :
  · empreintes ?v= réelles posées dans les pages, scripts et feuilles des designs (tools/version_stamps.serve) ;
  · config/repository_tree (sans extension, servi « octet-stream » par Pages) doublé de config/repository_tree.js,
    et les pages qui le chargent pointées vers ce dernier ;
  · config/build.js (commit affiché en pied de page) écrit depuis git ;
  · .nojekyll (fichiers et dossiers commençant par « _ » servis tels quels) ;
  · politique de sécurité du contenu (CSP) en balise meta dans chaque page (Pages n'envoie pas d'en-têtes ; l'appli iOS
    reprend ce site) : même liste que le lanceur (tools/csp_policy.py), les adresses de config/repository_tree et les
    hôtes déclarés par meta.net des modules de l'appli V3.
Les images gérées par Git LFS doivent être présentes dans la copie de travail (actions/checkout avec lfs: true) ; un
pointeur LFS restant arrête la construction.

Page de départ (--start chemin, enveloppe Capacitor de mobile/ : l'appli ouvre index.html à la racine) : la page
d'accueil du site est remplacée par un renvoi vers ce chemin (par ex. frame/index.html, l'appli Pilote de la V3),
adresse et ancre gardées ; le chemin doit faire partie du site construit.

Racine du site publié (--root-only, SOG-0278 / Q-0039) : le site porte deux versions (V2 à la racine, V3 sous /v3/ ;
.github/workflows/pages.yml) ; `--root-only _site --start v3/frame/` n'écrit QUE _site/index.html : un renvoi vers
l'appli V3 (page minimale : meta refresh, lien de secours visible, adresse et ancre gardées, aucun script tiers),
sans rien construire ni effacer — les pages V2 (apps/…), les manifestes, le service worker et /v3/ gardent leurs
adresses. Le chemin (un dossier : son index.html) doit faire partie du site déjà construit.

Usage : python tools/build_pages.py _site [--start frame/index.html]
        python tools/build_pages.py --root-only _site --start v3/frame/
"""
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import version_stamps  # noqa: E402
import csp_policy  # noqa: E402
import trial_modules  # noqa: E402

ROOT = version_stamps.ROOT
LFS_HEAD = b'version https://git-lfs.github.com/spec/v1'
SKIP = ('data/', '.github/', '_archives/')  # données : jamais publiées (dépôt privé des données, lu par le service worker) ; archives : gardées pour mémoire, jamais publiées (SOG-0152)


def git(*args):
    """Sortie d'une commande git à la racine du dépôt."""
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def version_doc():
    """Le contenu de version.json : la version de la suite pour le cadre sans lanceur (le bloc d'état, le diagnostic, « À propos »,
    « Vérifier maintenant »). La version est celle que le lanceur donne dans son statut, par la MÊME fonction (suite_update.current :
    release.version de config/repository_tree, lue par outbound.release_version, + « + » + le SHA court ; jamais `git describe`, qui
    rendait le nom d'une étiquette de sauvegarde) : une formule, un endroit. Importé ici seulement : ni le lanceur ni le réseau."""
    import suite_update
    web = re.search(r'repository:\{web:"(https://[^"\s<>]+)"', open(os.path.join(ROOT, 'config', 'repository_tree'), encoding='utf-8').read())
    return {'version': suite_update.current(ROOT)['version'][:80], 'date': git('log', '-1', '--format=%cs')[:10],
            'web': web.group(1)[:200] if web else None}


def with_csp(body, meta):
    """Page avec la balise CSP juste après <meta charset> (sinon après <head>) ; page sans <head> : inchangée."""
    m = re.search(rb'<meta\s+charset=[^>]*>', body, re.I) or re.search(rb'<head[^>]*>', body, re.I)
    return body[:m.end()] + meta + body[m.end():] if m else body


def start_page(out, start, meta):
    """Page d'accueil remplacée par un renvoi vers start (chemin relatif à la racine du site, présent dans le site)."""
    if not os.path.isfile(os.path.join(out, *start.split('/'))):
        sys.exit(f'Page de départ absente du site : {start}')
    target = json.dumps(start)
    page = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<meta http-equiv="refresh" content="0; url={start}"><title>SOG Pilote</title>'
            f'<script>location.replace({target} + location.search + location.hash)</script></head><body></body></html>\n').encode()
    with open(os.path.join(out, 'index.html'), 'wb') as f:
        f.write(with_csp(page, meta))
    print(f'page de départ : {start}')


def csp_meta():
    """La balise meta de la politique de sécurité des pages (avant tout script) : liste fixe, adresses de la configuration
    et hôtes que les bibliothèques des modules V3 appellent elles-mêmes (meta.net)."""
    with open(os.path.join(ROOT, 'config', 'repository_tree'), encoding='utf-8') as f:
        policy = csp_policy.value([*csp_policy.config_sites(f.read()), *csp_policy.module_hosts(ROOT)], meta=True)
    return f'<meta http-equiv="Content-Security-Policy" content="{policy}">'.encode()


def root_only(out, start):
    """SOG-0278 : écrit SEUL le index.html de la racine du site déjà construit, un renvoi vers `start` (un dossier du site,
    avec son index.html, relatif à la racine : le site peut être servi sous un préfixe, jamais d'adresse absolue) ; rien
    n'est effacé ni reconstruit. Page minimale : meta refresh, lien de secours visible, script de la page seul (il garde
    la recherche et l'ancre de l'adresse), aucun script ni ressource tiers."""
    out = os.path.abspath(out)
    start = start.strip('/')
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_./-]*', start) or '..' in start.split('/'):
        sys.exit(f'--root-only : chemin de départ invalide : {start!r}')
    if not os.path.isfile(os.path.join(out, *start.split('/'), 'index.html')):
        sys.exit(f'--root-only : le site construit ne contient pas {start}/index.html')
    href = f'{start}/'
    page = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<meta http-equiv="refresh" content="0; url={href}"><title>SOG</title>'
            f'<script>location.replace({json.dumps(href)} + location.search + location.hash)</script></head>'
            f'<body><p><a href="{href}">Ouvrir la suite · Open the suite</a></p></body></html>\n').encode()
    with open(os.path.join(out, 'index.html'), 'wb') as f:
        f.write(with_csp(page, csp_meta()))
    print(f'racine : renvoi vers {href}')


def planned(tracked):
    """Le plan du site : les chemins suivis par git (liste de chemins) que la construction emporte (ni les modules d'essai, tools/trial_modules.py)."""
    return [f for f in tracked if f and not f.startswith(SKIP) and not trial_modules.is_trial(f)]


def main(out, start=''):
    out = os.path.abspath(out)
    if os.path.isdir(out):
        shutil.rmtree(out)
    files = planned(git('ls-files', '-z').split('\0'))
    meta = csp_meta()
    pointers = []
    for rel in files:
        src = os.path.join(ROOT, rel)
        if not os.path.isfile(src):
            continue
        dst = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if version_stamps.stamped(src):
            body, _ = version_stamps.serve(src)
        else:
            body = open(src, 'rb').read()
            if body.startswith(LFS_HEAD):
                pointers.append(rel)
        # pages : repository_tree chargé par sa copie .js (type MIME de Pages)
        if rel.endswith('.html'):
            body = re.sub(rb'(config/repository_tree)(\?v=)', rb'\1.js\2', body)
            body = with_csp(body, meta)
        open(dst, 'wb').write(body)
    if pointers:
        sys.exit(f'Pointeurs Git LFS non résolus ({len(pointers)}, ex. {pointers[0]}) : checkout avec lfs: true.')
    tree = os.path.join(out, 'config', 'repository_tree')
    shutil.copyfile(tree, tree + '.js')
    sha, branch = git('rev-parse', 'HEAD'), git('rev-parse', '--abbrev-ref', 'HEAD')
    with open(os.path.join(out, 'config', 'build.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'window.REPOSITORY_BUILD = {{ sha: "{sha}", branch: "{branch}", tag: "" }};\n')
    with open(os.path.join(out, 'version.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(version_doc(), f)
    open(os.path.join(out, '.nojekyll'), 'w').close()
    if start:
        start_page(out, start.strip('/'), meta)
    print(f'{len(files)} fichiers → {out}')


if __name__ == '__main__':
    args = sys.argv[1:]
    only = '--root-only' in args
    if only:
        args.remove('--root-only')
    start = ''
    if '--start' in args:
        i = args.index('--start')
        start = args[i + 1] if i + 1 < len(args) else ''
        del args[i:i + 2]
        if not start:
            sys.exit('--start : chemin de la page de départ attendu (ex. frame/index.html)')
    if only:
        if not start:
            sys.exit('--root-only : --start v3/frame/ attendu (le dossier du site où renvoyer la racine)')
        root_only(args[0] if args else '_site', start)
    else:
        main(args[0] if args else '_site', start)
