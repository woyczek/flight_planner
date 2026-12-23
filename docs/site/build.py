"""Site de présentation de Pilote (éditeur : ASR — Aeronautics Software Resources), construit pour GitHub Pages sous /site/ du site de la suite.

    python docs/site/build.py _site/site                 # construit le site dans ce dossier, puis le contrôle
    python docs/site/build.py _site/site --root _site    # écrit EN PLUS la page de la racine du site publié (voir plus bas)
    python docs/site/build.py --check                    # construit dans un dossier temporaire, contrôle, ne garde rien
    python docs/site/build.py --check --pointers         # le même contrôle sur une extraction SANS Git LFS (voir Contrôles)

Ce que le site contient, et d'où cela vient (une source par sujet, rien n'est recopié à la main) :
  index.<langue>.html    docs/site/index.<langue>.html (la plaquette ; son texte suit plaquette.<langue>.md du même dossier) ;
  index.html             une page d'aiguillage : elle ouvre la plaquette dans la langue du navigateur ; c'est l'adresse du
                         retour depuis la suite (« Présentation » : /site/) : elle ne renvoie jamais à l'appli ;
  tutorial/*.html        les tutoriels de docs/tutorial/ (premiers_pas, installation, installation.mac-linux, update),
                         refaits ici depuis leur Markdown avec le gabarit de docs/tutorial/build_html.py ;
  tutorial/img/*         les images que ces pages citent, et elles seules ;
  img/*                  les images de docs/site/img/ que la plaquette cite (le logo d'ASR, au pied de page seulement).
Dans le dépôt, index.<langue>.html cite ../tutorial/ (les tutoriels) et ../../frame/ (l'appli) : il s'ouvre tel quel depuis
le lanceur. Dans le site publié, ces chemins deviennent tutorial/ et ../v3/frame/ (.github/workflows/pages.yml : la V3 est
sous /v3/, ce site sous /site/).

Racine du site publié (--root DOSSIER, le dossier qui contient site/ et v3/) : DOSSIER/index.html devient une page d'aiguillage.
  · un visiteur qui arrive pour la première fois voit la plaquette, dans sa langue ;
  · dès qu'il a ouvert l'appli depuis la plaquette, son navigateur s'en souvient (localStorage, clé `asr.pilote.presentation` :
    rien n'est envoyé à aucun serveur) et la racine le mène droit à l'appli ;
  · une adresse qui porte une ancre ou une requête (#fuel, ?join=…) va toujours à l'appli, adresse et ancre gardées
    (SOG-0278 : les liens déjà donnés ne bougent pas) ;
  · `?presentation` à la racine, ou l'adresse /site/, montrent la plaquette même à qui l'a déjà vue.
Sans --root, la racine n'est pas touchée (elle reste le renvoi vers l'appli écrit par tools/build_pages.py --root-only).

Contrôles, qui arrêtent la construction (code de sortie 1) : aucun caractère de contrôle dans une page (le gabarit en a
écrit : voir `typo`), aucun pointeur Git LFS à la place d'une image, tout lien et toute image relatifs trouvent leur
fichier dans le site (sauf l'appli, hors de ce dossier). Ces contrôles lisent les pages construites, pas le dossier de sortie :
ils valent quel que soit ce dossier. --pointers (avec --check seulement, jamais pour publier) accepte un pointeur Git LFS à la
place d'une image : l'action de contrôle n'a alors aucun objet LFS à tirer ; l'image doit toujours exister dans le dépôt.
Bibliothèque standard seulement, aucun accès au réseau."""
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
TUTORIAL = os.path.join(DOCS, 'tutorial')
STEMS = ('premiers_pas', 'installation', 'installation.mac-linux', 'update')
LANGS = ('fr', 'en', 'de', 'es')
NAMES = {'fr': 'Français', 'en': 'English', 'de': 'Deutsch', 'es': 'Español'}
KEY = 'asr.pilote.presentation'           # la mémoire « présentation déjà vue » du navigateur (index.<langue>.html l'écrit)
APP = '../v3/frame/'                       # l'appli publiée, vue depuis /site/
REPO = 'https://framagit.org/asr/flight_planner/-/blob/v3/docs/'   # un document du dépôt qui n'est pas dans le site
BACK = {'fr': 'Pilote, présentation', 'en': 'Pilot, overview', 'de': 'Pilote, Überblick', 'es': 'Pilote, presentación'}
# Captures de téléphone (hautes) : bornées en hauteur, centrées ; les captures d'ordinateur gardent la largeur de la colonne.
PHONE_CSS = 'figure img{max-height:640px;width:auto;margin:0 auto}figure a{display:block}figcaption{text-align:center}.site-back{margin:0 0 8px}'

# La page d'aiguillage. @…@ : remplacés par `switch`. Écrite pour tout navigateur (pas de syntaxe récente) ; sans script, les liens.
SWITCH = """<!DOCTYPE html>
<html lang="@default@">
<head>
<meta charset="utf-8">
@csp@
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pilote — ASR</title>
<meta name="author" content="ASR — Aeronautics Software Resources">
<script>
// Aiguillage (docs/site/build.py). Rien ne quitte le navigateur : la mémoire « présentation déjà vue » est dans localStorage.
(function () {
  var langs = @langs@, fallback = '@default@', site = '@site@', app = '@app@';
  var q = location.search, h = location.hash, seen = false;
  try { seen = localStorage.getItem('@key@') === 'seen'; } catch (e) {}
  var ask = /[?&]presentation(=|&|$)/.test(q);
  var deep = (h && h.length > 1) || (q && q.length > 1 && !ask);
  if (app && !ask && (deep || seen)) { location.replace(app + q + h); return; }
  var want = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ''], lang = fallback;
  for (var i = 0; i < want.length; i++) {
    var c = String(want[i]).slice(0, 2).toLowerCase();
    if (langs.indexOf(c) >= 0) { lang = c; break; }
  }
  location.replace(site + 'index.' + lang + '.html');
})();
</script>
<style>body{margin:0;background:#0f1318;color:#e8edf3;font:17px/1.6 "Segoe UI",system-ui,sans-serif}main{max-width:34em;margin:18vh auto;padding:0 24px}a{color:#5aa2ff}small{color:#9aa7b6}</style>
</head>
<body>
<main>
<h1>Pilote</h1>
<p><small>ASR — <span lang="en">Aeronautics Software Resources · Aviate, Source, Release</span></small></p>
<p>@links@</p>
</main>
</body>
</html>
"""

sys.path.insert(0, TUTORIAL)
import base64  # noqa: E402
import hashlib  # noqa: E402
import build_html  # noqa: E402  (le gabarit des tutoriels, importé, jamais modifié d'ici)


def site_langs():
    """Les langues dans lesquelles la plaquette est écrite (docs/site/index.<langue>.html), dans l'ordre de LANGS."""
    return [c for c in LANGS if os.path.exists(os.path.join(HERE, f'index.{c}.html'))]


def switch(root):
    """La page d'aiguillage : celle de /site/ (root faux : la langue seule, jamais l'appli) ou celle de la racine du site
    publié (root vrai : l'appli pour qui a déjà vu la plaquette ou suit un lien profond, la plaquette sinon)."""
    langs = site_langs()
    site = 'site/' if root else ''
    app = APP[3:] if root else ''
    links = [f'<a href="{site}index.{c}.html" lang="{c}">{NAMES[c]}</a>' for c in langs]
    if root:
        links.append(f'<a href="{app}">Pilote (application)</a>')
    page = SWITCH
    for mark, value in (('default', 'en' if 'en' in langs else langs[0]), ('langs', repr(langs)), ('site', site), ('app', app),
                        ('key', KEY), ('links', ' · '.join(links))):
        page = page.replace(f'@{mark}@', value)
    return page.replace('@csp@', csp_meta(page))


def inline_hashes(page):
    """Les empreintes CSP (`'sha256-…'`) des scripts et des styles en ligne d'une page d'aiguillage : le texte exact entre les balises,
    en UTF-8, fins de ligne LF (ce que l'analyseur HTML donne au navigateur)."""
    def of(tag):
        return ["'sha256-" + base64.b64encode(hashlib.sha256(t.replace('\r\n', '\n').encode('utf-8')).digest()).decode('ascii') + "'"
                for t in re.findall(rf'<{tag}>(.*?)</{tag}>', page, re.S)]
    return of('script'), of('style')


def csp_meta(page):
    """La balise CSP de la page d'aiguillage (Sécurisation, 23/12) : la racine partage son origine avec l'appli, donc rien n'y tourne
    que SON script et SON style, reconnus par leur empreinte (jamais 'unsafe-inline') ; aucune autre source, ni base, ni formulaire."""
    scripts, styles = inline_hashes(page)
    return ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src ' + ' '.join(scripts) + '; style-src '
            + ' '.join(styles) + '; base-uri \'none\'; form-action \'none\'">')


def csp_faults(page, name):
    """Les défauts de la CSP d'une page d'aiguillage CONSTRUITE : balise absente ou placée après le script, 'unsafe-inline', directive
    manquante, empreinte qui n'est pas celle du script ou du style de la page."""
    m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', page)
    if not m:
        return [f'{name} : pas de balise CSP']
    out, policy = [], m.group(1)
    if m.start() > page.index('<script>'):
        out.append(f'{name} : la balise CSP est après le script')
    for need in ("default-src 'none'", "base-uri 'none'", "form-action 'none'"):
        if need not in policy:
            out.append(f'{name} : CSP sans {need}')
    if 'unsafe' in policy:
        out.append(f"{name} : CSP avec 'unsafe-…'")
    for kind, hashes in zip(('script-src', 'style-src'), inline_hashes(page)):
        got = re.search(rf'{kind} ([^;]*)', policy)
        if not hashes or not got or got.group(1).split() != hashes:
            out.append(f'{name} : {kind} n’est pas l’empreinte du texte en ligne de la page')
    return out


def typo(text):
    """Les espaces fines insécables du français, posées AVANT le gabarit : sa propre règle écrit le caractère 0x01 à la place de
    la ponctuation (chaîne non brute) ; une fois les espaces posées ici, elle ne trouve plus rien à remplacer."""
    text = re.sub('[ \u00a0]([:;!?»])', '\u202f\\1', text)
    return re.sub('«[ \u00a0]', '«\u202f', text)


def fallback(m):
    """Le lien vers un tutoriel pas encore écrit dans cette langue : sa page anglaise."""
    stem, lang = m.group(1), m.group(2)
    if not os.path.exists(os.path.join(TUTORIAL, f'{stem}.{lang}.md')):
        lang = 'en'
    return f']({stem}.{lang}.md)'


def tutorial(stem, lang, tmp):
    """La page d'un tutoriel, depuis son Markdown ; None si la langue n'est pas écrite."""
    src = os.path.join(TUTORIAL, f'{stem}.{lang}.md')
    if not os.path.exists(src):
        return None
    md = open(src, encoding='utf-8').read()
    if lang == 'fr':
        md = typo(md)
    # les autres documents du dépôt sont cités à leur adresse ; un tutoriel absent dans cette langue : sa page anglaise (les pages
    # de et es de « update » citent installation.de/es) ; le gabarit ne connaît pas premiers_pas : son lien est réécrit ici
    md = re.sub(r'\]\(\.\./([A-Za-z0-9_./-]+\.md)\)', lambda m: f']({REPO}{m.group(1)})', md)
    md = re.sub(r'\]\((%s)\.(fr|en|de|es)\.md\)' % '|'.join(re.escape(x) for x in STEMS), fallback, md)
    md = re.sub(r'\]\((premiers_pas)\.(fr|en|de|es)\.md\)', r'](\1.\2.html)', md)
    path = os.path.join(tmp, f'{stem}.{lang}.md')
    open(path, 'w', encoding='utf-8', newline='\n').write(md)
    build_html.LANG = lang  # le gabarit lit la langue dans cette variable de module (sa boucle principale la pose)
    page = build_html.page(path, lang, stem)
    page = page.replace('</style>', PHONE_CSS + '</style>', 1)
    home = f'../index.{lang}.html' if lang in site_langs() else '../index.html'
    return page.replace('<main>\n', f'<main>\n<p class="site-back"><a href="{home}">← {BACK[lang]}</a></p>\n', 1)


def refs(page):
    """Les adresses relatives citées par une page (href et src), sans ancre ni adresse complète."""
    out = []
    for url in re.findall(r'(?:href|src|srcset)="([^"]+)"', page):
        url = url.split('#')[0].split('?')[0]
        if url and not re.match(r'[a-z]+:', url):
            out.append(url)
    return out


def build(out, root=None, pointers=False):
    """Écrit le site dans `out` (créé au besoin ; les fichiers du site y sont remplacés) et, si `root` est donné, la page
    d'aiguillage de la racine du site publié dans `root`/index.html ; rend les pages, les images et la liste des défauts."""
    faults = []
    os.makedirs(os.path.join(out, 'tutorial', 'img'), exist_ok=True)
    os.makedirs(os.path.join(out, 'img'), exist_ok=True)
    pages = {}
    langs = site_langs()
    for lang in langs:
        index = open(os.path.join(HERE, f'index.{lang}.html'), encoding='utf-8').read()
        others = ''.join(f'<a href="index.{c}.html" lang="{c}" hreflang="{c}">{NAMES[c]}</a>' for c in langs if c != lang)
        pages[f'index.{lang}.html'] = (index.replace('../tutorial/', 'tutorial/').replace('../../frame/', APP)
                                       .replace('<!--langues-->', others))
    pages['index.html'] = switch(False)
    with tempfile.TemporaryDirectory() as tmp:
        for stem in STEMS:
            for lang in LANGS:
                page = tutorial(stem, lang, tmp)
                if page:
                    pages[f'tutorial/{stem}.{lang}.html'] = page
    images = set()
    for name, page in pages.items():
        if re.search('[\x00-\x08\x0b\x0c\x0e-\x1f]', page):
            faults.append(f'{name} : caractère de contrôle dans la page')
        for url in refs(page):
            target = os.path.normpath(os.path.join(os.path.dirname(name), url)).replace('\\', '/')
            if target.startswith('tutorial/img/') or target.startswith('img/'):
                images.add(target)
            elif url == APP:
                continue  # l'appli : hors de ce dossier, publiée par le même déploiement
            elif target not in pages:
                faults.append(f'{name} : « {url} » ne mène à aucune page du site')
        with open(os.path.join(out, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(page)
    for target in sorted(images):
        src = os.path.join(HERE if target.startswith('img/') else DOCS, target)   # img/ : docs/site/img ; tutorial/img/ : docs/tutorial/img
        if not os.path.exists(src):
            faults.append(f'image absente : {os.path.relpath(src, os.path.dirname(DOCS))}')
            continue
        with open(src, 'rb') as f:
            if f.read(40).startswith(b'version https://git-lfs') and not pointers:
                faults.append(f'pointeur Git LFS à la place de l’image : {os.path.relpath(src, os.path.dirname(DOCS))} (extraction sans lfs)')
                continue
        shutil.copyfile(src, os.path.join(out, target))
    if root:
        if not os.path.isdir(os.path.join(root, 'v3', 'frame')):
            faults.append('--root : pas de v3/frame/ dans ce dossier (l’appli se construit avant la page de la racine)')
        with open(os.path.join(root, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(switch(True))
    # La CSP se lit sur les pages ÉCRITES (relues du disque), pas sur le gabarit : celle de /site/ toujours, celle de la racine si elle est
    # construite ; sans --root, la page de la racine est contrôlée telle qu'elle serait écrite.
    built = [(os.path.join(out, 'index.html'), 'index.html')] + ([(os.path.join(root, 'index.html'), 'racine index.html')] if root else [])
    for path, name in built:
        with open(path, encoding='utf-8', newline='') as f:
            faults += csp_faults(f.read(), name)
    if not root:
        faults += csp_faults(switch(True), 'racine index.html (non écrite)')
    return pages, images, faults


def main(argv):
    root = None
    if '--root' in argv:
        k = argv.index('--root')
        if k + 1 >= len(argv):
            print(__doc__)
            return 2
        root = os.path.abspath(argv[k + 1])
        argv = argv[:k] + argv[k + 2:]
    pointers = '--pointers' in argv
    argv = [a for a in argv if a != '--pointers']
    if len(argv) != 1 or (pointers and (argv[0] != '--check' or root)):
        print(__doc__)
        return 2
    if argv[0] == '--check':
        with tempfile.TemporaryDirectory() as out:
            pages, images, faults = build(out, pointers=pointers)
    else:
        out = os.path.abspath(argv[0])
        if root and os.path.dirname(out) != root:
            print('--root : le dossier donné doit être celui qui contient le site (par exemple _site pour _site/site)')
            return 2
        pages, images, faults = build(out, root)
    print(f'{len(pages)} page(s), {len(images)} image(s), {len(faults)} défaut(s)')
    for fault in faults:
        print('  ' + fault)
    return 1 if faults else 0


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
