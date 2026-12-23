"""Site de présentation de Pilote (éditeur : ASR), construit pour GitHub Pages sous /site/ du site de la suite.

    python docs/site/build.py _site/site      # construit le site dans ce dossier, puis le contrôle
    python docs/site/build.py --check         # construit dans un dossier temporaire, contrôle, ne garde rien

Ce que le site contient, et d'où cela vient (une source par sujet, rien n'est recopié à la main) :
  index.html             docs/site/index.fr.html (la plaquette ; son texte suit plaquette.fr.md du même dossier) ;
  tutorial/*.html        les tutoriels de docs/tutorial/ (premiers_pas, installation, installation.mac-linux, update),
                         refaits ici depuis leur Markdown avec le gabarit de docs/tutorial/build_html.py ;
  tutorial/img/*         les images que ces pages citent, et elles seules.
Dans le dépôt, index.fr.html cite ../tutorial/ (les tutoriels) et ../../frame/ (l'appli) : il s'ouvre tel quel depuis le
lanceur. Dans le site publié, ces chemins deviennent tutorial/ et ../v3/frame/ (.github/workflows/pages.yml : la V3 est
sous /v3/, ce site sous /site/).

Contrôles, qui arrêtent la construction (code de sortie 1) : aucun caractère de contrôle dans une page (le gabarit en a
écrit : voir `typo`), aucun pointeur Git LFS à la place d'une image, tout lien et toute image relatifs trouvent leur
fichier dans le site (sauf l'appli, hors de ce dossier). Bibliothèque standard seulement, aucun accès au réseau."""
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
APP = '../v3/frame/'                       # l'appli publiée, vue depuis /site/
REPO = 'https://framagit.org/asr/flight_planner/-/blob/v3/docs/'   # un document du dépôt qui n'est pas dans le site
BACK = {'fr': 'Pilote, présentation', 'en': 'Pilote, overview', 'de': 'Pilote, Überblick', 'es': 'Pilote, presentación'}
# Captures de téléphone (hautes) : bornées en hauteur, centrées ; les captures d'ordinateur gardent la largeur de la colonne.
PHONE_CSS = 'figure img{max-height:640px;width:auto;margin:0 auto}figure a{display:block}figcaption{text-align:center}.site-back{margin:0 0 8px}'

sys.path.insert(0, TUTORIAL)
import build_html  # noqa: E402  (le gabarit des tutoriels, importé, jamais modifié d'ici)


def typo(text):
    """Les espaces fines insécables du français, posées AVANT le gabarit : sa propre règle écrit le caractère 0x01 à la place de
    la ponctuation (chaîne non brute) ; une fois les espaces posées ici, elle ne trouve plus rien à remplacer."""
    text = re.sub('[ \u00a0]([:;!?»])', '\u202f\\1', text)
    return re.sub('«[ \u00a0]', '«\u202f', text)


def tutorial(stem, lang, tmp):
    """La page d'un tutoriel, depuis son Markdown ; None si la langue n'est pas écrite."""
    src = os.path.join(TUTORIAL, f'{stem}.{lang}.md')
    if not os.path.exists(src):
        return None
    md = open(src, encoding='utf-8').read()
    if lang == 'fr':
        md = typo(md)
    # liens entre tutoriels : le gabarit ne connaît pas premiers_pas ; les autres documents du dépôt sont cités à leur adresse
    md = re.sub(r'\]\(\.\./([A-Za-z0-9_./-]+\.md)\)', lambda m: f']({REPO}{m.group(1)})', md)
    # un tutoriel pas encore écrit dans cette langue : sa page anglaise (les pages de et es de « update » citent installation.de/es)
    md = re.sub(r'\]\(((?:%s))\.(fr|en|de|es)\.md\)' % '|'.join(re.escape(x) for x in STEMS),
                lambda m: f']({m.group(1)}.{m.group(2) if os.path.exists(os.path.join(TUTORIAL, m.group(1) + "." + m.group(2) + ".md")) else "en"}.md)', md)
    md = re.sub(r'\]\((premiers_pas)\.(fr|en|de|es)\.md\)', r'](\1.\2.html)', md)
    path = os.path.join(tmp, f'{stem}.{lang}.md')
    open(path, 'w', encoding='utf-8', newline='\n').write(md)
    build_html.LANG = lang  # le gabarit lit la langue dans cette variable de module (sa boucle principale la pose)
    page = build_html.page(path, lang, stem)
    page = page.replace('</style>', PHONE_CSS + '</style>', 1)
    return page.replace('<main>\n', f'<main>\n<p class="site-back"><a href="../index.html">← {BACK[lang]}</a></p>\n', 1)


def refs(page):
    """Les adresses relatives citées par une page (href et src), sans ancre ni adresse complète."""
    out = []
    for url in re.findall(r'(?:href|src)="([^"]+)"', page):
        url = url.split('#')[0].split('?')[0]
        if url and not re.match(r'[a-z]+:', url):
            out.append(url)
    return out


def build(out):
    """Écrit le site dans `out` (créé au besoin ; les fichiers du site y sont remplacés) ; rend la liste des défauts trouvés."""
    faults = []
    os.makedirs(os.path.join(out, 'tutorial', 'img'), exist_ok=True)
    pages = {}
    index = open(os.path.join(HERE, 'index.fr.html'), encoding='utf-8').read()
    pages['index.html'] = index.replace('../tutorial/', 'tutorial/').replace('../../frame/', APP)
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
            if target.startswith('tutorial/img/'):
                images.add(target)
            elif url == APP or target.rstrip('/') == os.path.normpath(APP).replace('\\', '/'):
                continue  # l'appli : hors de ce dossier, publiée par le même déploiement
            elif target not in pages:
                faults.append(f'{name} : « {url} » ne mène à aucune page du site')
        with open(os.path.join(out, name), 'w', encoding='utf-8', newline='\n') as f:
            f.write(page)
    for target in sorted(images):
        src = os.path.join(DOCS, target)
        if not os.path.exists(src):
            faults.append(f'image absente : docs/{target}')
            continue
        with open(src, 'rb') as f:
            if f.read(40).startswith(b'version https://git-lfs'):
                faults.append(f'pointeur Git LFS à la place de l’image : docs/{target} (extraction sans lfs)')
                continue
        shutil.copyfile(src, os.path.join(out, target))
    return pages, images, faults


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    if argv[0] == '--check':
        with tempfile.TemporaryDirectory() as out:
            pages, images, faults = build(out)
    else:
        pages, images, faults = build(os.path.abspath(argv[0]))
    print(f'{len(pages)} page(s), {len(images)} image(s), {len(faults)} défaut(s)')
    for fault in faults:
        print('  ' + fault)
    return 1 if faults else 0


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    sys.exit(main(sys.argv[1:]))
