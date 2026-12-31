"""Site de présentation de Pilote (éditeur : ASR — Aeronautics Software Resources), construit pour GitHub Pages sous /site/ du site de la suite.

    python docs/site/build.py _site/site                 # construit le site dans ce dossier, puis le contrôle
    python docs/site/build.py _site/site --root _site    # écrit EN PLUS la page de la racine du site publié (voir plus bas)
    python docs/site/build.py --check                    # construit dans un dossier temporaire, contrôle, ne garde rien
    python docs/site/build.py --check --pointers         # le même contrôle sur une extraction SANS Git LFS (voir Contrôles)

Ce que le site contient, et d'où cela vient (une source par sujet, rien n'est recopié à la main) :
  index.<langue>.html    docs/site/index.<langue>.html (la plaquette ; son texte suit plaquette.<langue>.md du même dossier) ;
  index.html             une page d'aiguillage : elle ouvre la plaquette dans la langue du navigateur ; c'est l'adresse du
                         retour depuis la suite (« Présentation » : /site/) : elle ne renvoie jamais à l'appli ;
  tutorial/*.html        les tutoriels de docs/tutorial/ (premiers_pas, installation, installation.windows, installation.mac-linux, installation.linux, update, update.mac-linux),
                         refaits ici depuis leur Markdown avec le gabarit de docs/tutorial/build_html.py ;
  tutorial/img/*         les images que ces pages citent, et elles seules ;
  img/*                  les images de docs/site/img/ que la plaquette cite (le logo d'ASR, au pied de page seulement).
Dans le dépôt, index.<langue>.html cite ../tutorial/ (les tutoriels) et ../../frame/ (l'appli) : il s'ouvre tel quel depuis
le lanceur. Dans le site publié, ces chemins deviennent tutorial/ et ../v3/frame/ (.github/workflows/pages.yml : la V3 est
sous /v3/, ce site sous /site/).

Racine du site publié (--root DOSSIER, le dossier qui contient site/ et v3/) : DOSSIER/index.html devient une page d'aiguillage.
  · un visiteur qui arrive pour la première fois voit la plaquette, dans sa langue ;
  · dès que l'appli est RÉGLÉE sur cet appareil (un trigramme ou un terrain habituel : le cadre pose alors la marque
    `sogFrame:configured` dans localStorage, frame/lib/first_start.js), la racine le mène droit à l'appli ; qui essaie et repart
    sans rien régler retrouve la plaquette, et « Tout réinitialiser » la rend. Ce site ne pose aucune marque : il LIT celle du cadre ;
  · une adresse qui porte une ancre ou une requête (#fuel, ?join=…) va toujours à l'appli, adresse et ancre gardées
    (SOG-0278 : les liens déjà donnés ne bougent pas) ;
  · `?presentation` à la racine, ou l'adresse /site/, montrent la plaquette même sur un appareil réglé.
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
STEMS = ('premiers_pas', 'installation', 'installation.windows', 'installation.mac-linux', 'installation.linux', 'update', 'update.mac-linux')
LANGS = ('fr', 'en', 'de', 'es')
NAMES = {'fr': 'Français', 'en': 'English', 'de': 'Deutsch', 'es': 'Español'}
KEY = 'sogFrame:configured'               # la marque « appli réglée » du cadre (CONFIGURED_KEY de frame/lib/first_start.js), LUE seulement
VALUE = '1'                               # sa valeur (CONFIGURED_VALUE), écrite en clair dans le script de SWITCH
KEY_SOURCE = os.path.join(os.path.dirname(DOCS), 'frame', 'lib', 'first_start.js')   # d'où elle est recopiée (contrôlé par key_faults)
APP = '../v3/frame/'                       # l'appli publiée, vue depuis /site/
REPO = 'https://framagit.org/asr/flight_planner/-/blob/v3/docs/'   # un document du dépôt qui n'est pas dans le site
# La page où se prennent les paquets : la LISTE des versions (« /releases/latest » ne sert pas une préversion ; l'adresse d'un tag
# périmerait à chaque version). Les pages d'accueil la reçoivent ici (href="@download") ; les tutoriels et la plaquette, lus aussi
# tels quels sur la forge, l'écrivent en clair : download_faults refuse toute autre adresse de téléchargement.
DOWNLOAD = 'https://github.com/woyczek/flight_planner/releases'
# Le texte du pilote sur la page d'une version (release.yml le lit au tag et remplace les trois marques) : quel fichier prendre.
RELEASE_PAGE = os.path.join(HERE, 'release_page.md')
# la version du tag sans son « v » (6.0.0-alpha.8) ; l'adresse du site publié, AVEC sa barre finale ; la page du dépôt, SANS barre finale
RELEASE_MARKS = ('@version@', '@site@', '@repo@')
RELEASE_NOTES = '/blob/v@version@/docs/VERSION.md'   # sous @repo@ : les notes de version du tag
RELEASE_TUTORIALS = '/blob/v@version@/docs/tutorial/'   # sous @repo@ : les tutoriels du tag, en Markdown, dans les quatre langues
# Variante macOS de la page (interrupteur MACOS_PKG de release.yml) : une ligne qui COMMENCE par cette marque n'existe que si
# l'installeur macOS est joint. Éteint : la ligne entière part. Allumé : la marque part, le reste de la ligne reste. Une ligne
# NUE (rien après la marque) dit « mots attendus » : elle tient la place de la variante tant que personne n'a lu l'installeur
# sur un vrai Mac, et l'interrupteur ne peut pas s'allumer dessus (refus au tag).
RELEASE_MACOS = '@macos@'
RELEASE_ROWS = {                          # le tableau de tête : un tutoriel par ligne, le mot de son lien dans l'ordre de LANGS
    'installation.windows': ('Installer, mettre à jour', 'Install, update', 'Installieren, aktualisieren', 'Instalar, actualizar'),
    'installation.linux': ('Installer, mettre à jour', 'Install, update', 'Installieren, aktualisieren', 'Instalar, actualizar'),
    'installation': ('Installer', 'Install', 'Installieren', 'Instalar'),
    'installation.mac-linux': ('Installer', 'Install', 'Installieren', 'Instalar'),
    'update': ('Mettre à jour', 'Update', 'Aktualisieren', 'Actualizar'),
    'update.mac-linux': ('Mettre à jour', 'Update', 'Aktualisieren', 'Actualizar'),
}
DOWNLOAD_STEMS = ('installation', 'installation.mac-linux', 'update', 'update.mac-linux')   # les tutoriels qui envoient prendre le paquet (installation.linux et installation.windows n'y sont pas : les paquets Linux et l'installeur Windows ne sont pas encore proposés, ces pages ne citent aucune adresse)
BACK = {'fr': 'Pilote, présentation', 'en': 'Pilot, overview', 'de': 'Pilote, Überblick', 'es': 'Pilote, presentación'}
# Captures de téléphone (hautes) : bornées en hauteur, centrées ; les captures d'ordinateur gardent la largeur de la colonne.
PHONE_CSS = 'figure img{max-height:640px;width:auto;margin:0 auto}figure a{display:block}figcaption{text-align:center}.site-back{margin:0 0 8px}'

CHARSET = '<meta charset="utf-8">'   # la ligne après laquelle la balise CSP est posée, dans toute page du site

# La page d'aiguillage. @…@ : remplacés par `switch`. Écrite pour tout navigateur (pas de syntaxe récente) ; sans script, les liens.
SWITCH = """<!DOCTYPE html>
<html lang="@default@">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pilote — ASR</title>
<meta name="author" content="ASR — Aeronautics Software Resources">
<script>
// Aiguillage (docs/site/build.py). Cette page ne pose aucune marque et n'envoie rien : elle LIT la marque « appli réglée » que le cadre
// de la suite tient dans localStorage, et la compare à une constante. Deux destinations, deux adresses constantes ; la requête et
// l'ancre de l'adresse suivent telles quelles derrière celle de l'appli. Stockage illisible : la plaquette.
// La V2 du dépôt est servie sur la même origine : une de ses pages pourrait poser cette marque ; au pire, la destination change.
(function () {
  var langs = @langs@, fallback = '@default@', site = '@site@', app = '@app@';
  var q = location.search, h = location.hash, set = false;
  try { set = localStorage.getItem('@key@') === '@value@'; } catch (e) {}
  var ask = /[?&]presentation(=|&|$)/.test(q);
  var deep = (h && h.length > 1) || (q && q.length > 1 && !ask);
  if (app && !ask && (deep || set)) { location.replace(app + q + h); return; }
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
<p><small>ASR — <span lang="en">Aeronautics Software Resources · Aviate · Source · Release</span></small></p>
<p>@links@</p>
</main>
</body>
</html>
"""

sys.path.insert(0, TUTORIAL)
import base64  # noqa: E402
import html  # noqa: E402
import hashlib  # noqa: E402
import build_html  # noqa: E402  (le gabarit des tutoriels, importé, jamais modifié d'ici)


def site_langs():
    """Les langues dans lesquelles la plaquette est écrite (docs/site/index.<langue>.html), dans l'ordre de LANGS."""
    return [c for c in LANGS if os.path.exists(os.path.join(HERE, f'index.{c}.html'))]


def switch(root):
    """La page d'aiguillage : celle de /site/ (root faux : la langue seule, jamais l'appli) ou celle de la racine du site
    publié (root vrai : l'appli sur un appareil où elle est réglée ou pour un lien profond, la plaquette sinon)."""
    langs = site_langs()
    site = 'site/' if root else ''
    app = APP[3:] if root else ''
    links = [f'<a href="{site}index.{c}.html" lang="{c}">{NAMES[c]}</a>' for c in langs]
    if root:
        links.append(f'<a href="{app}">Pilote (application)</a>')
    page = SWITCH
    for mark, value in (('default', 'en' if 'en' in langs else langs[0]), ('langs', repr(langs)), ('site', site), ('app', app),
                        ('key', KEY), ('value', VALUE), ('links', ' · '.join(links))):
        page = page.replace(f'@{mark}@', value)
    return with_csp(page)


# La liste FERMÉE de ce qui a le droit de tourner, par classe de page (Sécurisation, 23/12) : la balise est calculée d'après le contenu,
# donc un script venu d'un .md ou d'un gabarit recevrait sa propre empreinte ; c'est cette liste qui le refuse. Changer un script du
# site demande de changer son empreinte ICI (le défaut de --check donne la nouvelle), et de la faire relire.
ALLOWED = {
    # l'aiguillage : exactement un script, celui de SWITCH (racine du site publié ; /site/), aucun gestionnaire
    'switch': {'scripts': ("'sha256-PUmEOXp2b8iAnDTKKzEEpsKX+ntRydfVAb9W76bFGmg='", "'sha256-Nl7dZ99ljgbUZWS2E4Yc/otURxn3iYZPuU4hY03fggg='"), 'count': 1,
               'handlers': ()},
    # la plaquette : aucun script, aucun gestionnaire (elle ne pose plus de marque : la racine lit celle du cadre)
    'page': {'scripts': (), 'count': 0, 'handlers': ()},
    # un tutoriel : aucun script ; au plus un gestionnaire, `location.href=this.value` du choix de langue (docs/tutorial/build_html.py)
    'tutorial': {'scripts': (), 'count': 0, 'handlers': ("'sha256-ttDBKOzA7yyY60ZoSyD/O3IQD3C0cFpPtVHqkEMvNAs='",)},
}


def key_faults():
    """Le nom et la valeur de la marque lue par l'aiguillage sont ceux du cadre : `CONFIGURED_KEY = '…'` et `CONFIGURED_VALUE = '…'` de
    frame/lib/first_start.js. Absente ou différente = défaut (la racine lirait une marque que personne n'écrit, et ne mènerait plus
    jamais à l'appli)."""
    try:
        with open(KEY_SOURCE, encoding='utf-8') as f:
            text = f.read()
    except OSError:
        text = ''
    out = []
    for name, ours in (('CONFIGURED_KEY', KEY), ('CONFIGURED_VALUE', VALUE)):
        found = re.search(rf"""\b{name}\s*=\s*['"]([^'"]+)['"]""", text)
        if not found:
            out.append(f'frame/lib/first_start.js : pas de constante {name} (la marque « appli réglée » que la racine lit)')
        elif found.group(1) != ours:
            out.append(f'la racine attend « {ours} », le cadre écrit « {found.group(1)} » ({name})')
    return out


def page_class(name):
    """La classe d'une page du site d'après son nom : 'tutorial' (tutorial/…), 'page' (index.<langue>.html), 'switch' (index.html)."""
    return 'tutorial' if name.startswith('tutorial/') else 'page' if re.fullmatch(r'index\.[a-z]{2}\.html', name) else 'switch'


def sha(text):
    """L'empreinte CSP d'un texte en ligne : sha256 de l'UTF-8, fins de ligne LF (ce que l'analyseur HTML donne au navigateur)."""
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.replace('\r\n', '\n').encode('utf-8')).digest()).decode('ascii') + "'"


def inline_hashes(page):
    """Les empreintes des textes en ligne d'une page : ses scripts, ses styles, et ses gestionnaires d'attribut (`onchange="…"` du choix
    de langue des tutoriels, écrit par docs/tutorial/build_html.py)."""
    scripts = [sha(t) for t in re.findall(r'<script>(.*?)</script>', page, re.S)]
    styles = [sha(t) for t in re.findall(r'<style>(.*?)</style>', page, re.S)]
    handlers = sorted({sha(html.unescape(t)) for t in re.findall(r'<[a-z][^<>]*?\son[a-z]+="([^"]*)"', page)})
    return scripts, styles, handlers


def csp_meta(page):
    """La balise CSP d'une page du site (Sécurisation, 23/12) : le site partage son origine avec l'appli. Rien ne tourne qui ne soit
    reconnu par son empreinte : le script d'une page (l'aiguillage, la plaquette), et un gestionnaire d'attribut ('unsafe-hashes' ne
    vaut que pour l'empreinte qui le suit). Jamais 'unsafe-inline' pour un script. Le style : par empreinte sur une page à script, en
    ligne admis sur un tutoriel. Les images viennent du site seul ; ni base, ni formulaire."""
    scripts, styles, handlers = inline_hashes(page)
    rules = ["default-src 'none'", "img-src 'self'"]
    if scripts or handlers:
        rules.append('script-src ' + ' '.join(scripts + (["'unsafe-hashes'"] + handlers if handlers else [])))
    rules.append('style-src ' + (' '.join(styles) if scripts and styles else "'unsafe-inline'"))
    return '<meta http-equiv="Content-Security-Policy" content="' + '; '.join(rules + ["base-uri 'none'", "form-action 'none'"]) + '">'


def with_csp(page):
    """La page avec sa balise CSP juste après le charset (donc avant tout script) ; rendue telle quelle si elle n'a pas cette ligne (le
    contrôle dira alors « pas de balise CSP »)."""
    return page.replace(CHARSET, CHARSET + '\n' + csp_meta(page), 1)


def csp_faults(page, name, kind=None):
    """Les défauts de la CSP d'une page CONSTRUITE : balise absente, en double, placée après un script ou un gestionnaire, script d'une
    forme que l'empreinte ne couvre pas (attributs, src), ou balise qui n'est pas celle que le contenu de la page demande (un caractère
    changé dans un script, un style ou un gestionnaire change son empreinte) ; et tout script ou gestionnaire qui n'est pas dans la
    liste fermée de sa classe de page (ALLOWED), même correctement couvert par la balise."""
    found = re.findall(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n?', page)
    if len(found) != 1:
        return [f'{name} : pas de balise CSP' if not found else f'{name} : plusieurs balises CSP']
    bare = page.replace(found[0], '', 1)
    out = []
    first = re.search(r'<script|\son[a-z]+="', bare)
    if first and page.index(found[0]) > first.start():
        out.append(f'{name} : la balise CSP est après un script')
    if len(re.findall(r'<script[\s>]', bare)) != len(inline_hashes(bare)[0]):
        out.append(f'{name} : un script n’est pas un script en ligne simple (attribut ou src) : son empreinte ne le couvre pas')
    if found[0].strip() != csp_meta(bare):
        out.append(f'{name} : la balise CSP n’est pas celle du contenu de la page (empreinte d’un script, d’un style ou d’un gestionnaire)')
    allowed, (scripts, _, handlers) = ALLOWED[kind or page_class(name)], inline_hashes(bare)
    if len(scripts) != allowed['count']:
        out.append(f'{name} : {len(scripts)} script(s) en ligne, {allowed["count"]} attendu(s) pour cette classe de page')
    for what, got, ok in (('script', scripts, allowed['scripts']), ('gestionnaire', handlers, allowed['handlers'])):
        out += [f'{name} : {what} hors de la liste fermée (ALLOWED), empreinte {h}' for h in got if h not in ok]
    if len(re.findall(r'\son[a-z]+="', bare)) > len(allowed['handlers']):
        out.append(f'{name} : plus de gestionnaires d’attribut que la liste fermée n’en admet')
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


def download_faults(pages):
    """Le lien de téléchargement : une seule adresse (DOWNLOAD), ouverte dans un nouvel onglet sans référent, et présente sur chaque
    page d'accueil et sur chaque tutoriel qui envoie prendre le paquet."""
    faults = []
    for name, page in sorted(pages.items()):
        for tag in re.findall(r'<a [^>]*>', page):
            url = (re.search(r'href="([^"]*)"', tag) or [None, ''])[1]
            if url.startswith('@') or (re.match(r'https?://(www\.)?github\.com/', url) and '/releases' in url and url != DOWNLOAD):
                faults.append(f'{name} : « {url} » n’est pas l’adresse de téléchargement (DOWNLOAD)')
            elif url == DOWNLOAD and not ('target="_blank"' in tag and 'rel="noopener noreferrer"' in tag):
                faults.append(f'{name} : le lien de téléchargement doit s’ouvrir dans un nouvel onglet, rel="noopener noreferrer"')
        stem = name[len('tutorial/'):].rsplit('.', 2)[0] if name.startswith('tutorial/') else None
        if (re.match(r'index\.[a-z]{2}\.html$', name) or stem in DOWNLOAD_STEMS) and f'href="{DOWNLOAD}"' not in page:
            faults.append(f'{name} : pas de lien de téléchargement')
    return faults


def release_variant(text, macos):
    """La page d'une version dans une position de l'interrupteur macOS : (texte, lignes marquées, lignes nues). Voir RELEASE_MACOS."""
    out, marked, bare = [], 0, 0
    for line in text.split('\n'):
        if not line.startswith(RELEASE_MACOS):
            out.append(line)
            continue
        marked += 1
        rest = line[len(RELEASE_MACOS):]
        if not rest.strip():
            bare += 1
        elif macos:
            out.append(rest)
    return '\n'.join(out), marked, bare


def release_faults(pages, text=None):
    """release_page.md dans les deux positions de l'interrupteur macOS (release_variant). Éteint : toujours jugée. Allumé :
    jugée dès que toutes ses lignes marquées ont leurs mots ; tant qu'une ligne nue attend les siens, rien n'est jugé de ce côté
    (release.yml refuse alors d'allumer). Une page sans aucune ligne marquée est un défaut : la variante a perdu sa place."""
    name = os.path.basename(RELEASE_PAGE)
    if text is None:
        if not os.path.exists(RELEASE_PAGE):
            return [f'{name} : fichier absent (release-page-absent)']
        try:
            text = open(RELEASE_PAGE, encoding='utf-8', newline='').read().replace('\r\n', '\n')   # comme l'objet du dépôt, lu au tag
        except UnicodeDecodeError:
            return [f'{name} : pas du texte UTF-8 (release-page-not-text)']
    off, marked, bare = release_variant(text, False)
    faults = release_text_faults(pages, off)
    # les refus de release.yml, mêmes codes : éteint, aucun fichier « -macos.pkg » nommé hors des lignes de variante ; le titre
    # « ## Integrity » est celui que le workflow ajoute sous la page (il l'exige une seule fois dans le texte final) ; une ligne nue
    # ferait « release-page-macos-words-missing » interrupteur allumé : ce n'est pas un défaut ici, c'est l'état « mots attendus »
    if '-macos.pkg' in off:
        faults.append(f'{name} : « -macos.pkg » nommé hors des lignes « {RELEASE_MACOS} » (release-page-macos-named)')
    if '\n## Integrity\n' in '\n' + text + '\n':
        faults.append(f'{name} : le titre « ## Integrity » (release.yml l’ajoute lui-même, une seule fois)')
    if re.search(r'[0-9A-Fa-f]{64}', text):
        faults.append(f'{name} : une suite de 64 chiffres hexadécimaux, une empreinte écrite d’avance (notes-digest-above)')
    if not marked:
        faults.append(f'{name} : aucune ligne « {RELEASE_MACOS} », la variante macOS n’a plus sa place (release-page-macos-absent)')
    elif not bare:
        faults += [f'{fault} [macOS allumé]' for fault in release_text_faults(pages, release_variant(text, True)[0])]
    return faults


def release_text_faults(pages, text):
    """Le texte de la page d'une version (release_page.md). Deux étages. Le nôtre : les trois marques y sont ; chaque lien « @site@… »
    mène à une page du site construit (« @site@ » seul : la racine) ; « @repo@ » mène au dépôt lui-même, aux notes de version du
    tag ou à un tutoriel du tag (docs/tutorial/*.md) ; le tableau de tête donne chaque tutoriel de RELEASE_ROWS sur une ligne, dans
    les quatre langues, sous ses mots, et aucun de ces tutoriels ne cite de numéro de version (lu au tag, il vaut pour ce tag et
    les suivants) ; aucune version en dur. Celui de release.yml, REPRIS À L'IDENTIQUE (mêmes motifs, même ordre : bloc « PAGE, page, repo = » du
    workflow) pour qu'un défaut sorte ici avant de sortir au tag ; rien ne tient les deux contrôles ensemble sinon cette recopie : un
    motif changé là-bas se change ici."""
    name = os.path.basename(RELEASE_PAGE)
    faults = [f'{name} : la marque « {mark} » manque' for mark in RELEASE_MARKS if mark not in text]
    for url in sorted(set(re.findall(r'@site@([^\s)>"]*)', text))):
        target = url.split('#')[0]
        if target and not (target.startswith('site/') and target[len('site/'):] in pages):
            faults.append(f'{name} : « @site@{url} » ne mène à aucune page du site')
    for url in sorted(set(re.findall(r'@repo@([^\s)>"]*)', text))):
        if url.startswith(RELEASE_TUTORIALS):
            if not os.path.isfile(os.path.join(DOCS, 'tutorial', url[len(RELEASE_TUTORIALS):] or '.')) or '/' in url[len(RELEASE_TUTORIALS):]:
                faults.append(f'{name} : « @repo@{url} » ne mène à aucun fichier de docs/tutorial/')
        elif url not in ('', RELEASE_NOTES):
            faults.append(f'{name} : « @repo@{url} » n’est ni le dépôt, ni ses notes de version du tag, ni un de ses tutoriels')
    # le tableau de tête : les lignes qui mènent à un tutoriel dans les QUATRE langues (plus bas, chaque langue cite les siens)
    lines = [line for line in text.split('\n') if all(re.search(r'@repo@' + re.escape(RELEASE_TUTORIALS) + r'[^)\s]*\.' + lang + r'\.md\)', line) for lang in LANGS)]
    for stem, words in RELEASE_ROWS.items():
        want = ' | '.join(f'[{word}](@repo@{RELEASE_TUTORIALS}{stem}.{lang}.md)' for word, lang in zip(words, LANGS))
        if sum(want in line for line in lines) != 1:
            faults.append(f'{name} : le tableau de tête ne donne pas « {stem} » sur une ligne, dans les quatre langues ({", ".join(LANGS)}), sous ses mots')
        for lang in LANGS:
            path = os.path.join(DOCS, 'tutorial', f'{stem}.{lang}.md')
            if os.path.isfile(path) and re.search(r'xplane-web-suite-\d|\b(?:alpha|beta|rc)[. ]?\d|\d+\.\d+\.\d+-', open(path, encoding='utf-8').read(), re.I):
                faults.append(f'tutorial/{stem}.{lang}.md : un numéro de version (la page de chaque version y mène : rien n’y date)')
    if len(lines) != len(RELEASE_ROWS):
        faults.append(f'{name} : {len(lines)} ligne(s) de liens vers les tutoriels, {len(RELEASE_ROWS)} attendue(s)')
    if re.search(r'\d+\.\d+\.\d+', text):
        faults.append(f'{name} : un numéro de version en dur (écrire @version@)')
    # ---- l'étage de release.yml : les marques remplacées comme au tag (le dépôt est celui de DOWNLOAD, la version n'importe laquelle)
    owner, repo_name = DOWNLOAD.split('/')[3:5]
    site, home = f'https://{owner}.github.io/{repo_name}/', f'https://github.com/{owner}/{repo_name}'
    page = text
    for mark, value in (('@version@', '0.0.0'), ('@site@', site), ('@repo@', home)):
        page = page.replace(mark, value)
    left = set(re.findall(r'@[A-Za-z_]{1,30}@', page))
    if left:
        faults.append(f'{name} : marque inconnue {sorted(left)} (release-page-mark-left)')
    targets = (re.findall(r'\]\(\s*<?([^)\s>]*)', page) + re.findall(r'<([A-Za-z/!?][^>\n]*)', page)
               + re.findall(r'^[ \t]*\[[^\]\n]*\]:[ \t]*<?(\S*)', page, re.M)
               + re.findall(r'(?:[A-Za-z][A-Za-z0-9+.-]*:/|\bwww\.|\b(?:mailto|javascript|data|vbscript|file|tel):)[^\s<>)\]`]*', page, re.I))
    foreign = {t for t in targets if not (t.startswith(site) or t == home or t.startswith(home + '/'))}
    if foreign:
        faults.append(f'{name} : lien ou balise hors du site et du dépôt {sorted(foreign)} (release-page-foreign-link)')
    dotted = {t for t in targets if re.search(r'\.\.|%2e|%2f|%5c|\\', t, re.I)}
    if dotted:
        faults.append(f'{name} : lien qui remonte ou s’écrit en codé {sorted(dotted)} (release-page-dotted-link)')
    if '@' in page:
        faults.append(f'{name} : un « @ » hors des trois marques (release-page-at-sign)')
    if not page.strip() or len(page) > 60000 or '\0' in page:
        faults.append(f'{name} : texte vide, trop long (60 000 signes) ou porteur d’un octet nul (release-page-size)')
    return faults


def refs(page):
    """Les adresses relatives citées par une page (href et src), sans ancre ni adresse complète."""
    out = []
    for url in re.findall(r'(?:href|src|srcset)="([^"]+)"', page):
        url = url.split('#')[0].split('?')[0]
        if url and not re.match(r'[a-z]+:', url):
            out.append(url)
    return out


def build(out, root=None, pointers=False, key=False):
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
        pages[f'index.{lang}.html'] = (index.replace('../tutorial/', 'tutorial/').replace('../../frame/', APP).replace('href="@download"', f'href="{DOWNLOAD}"')
                                       .replace('<!--langues-->', others))
    pages['index.html'] = switch(False)
    with tempfile.TemporaryDirectory() as tmp:
        for stem in STEMS:
            for lang in LANGS:
                page = tutorial(stem, lang, tmp)
                if page:
                    pages[f'tutorial/{stem}.{lang}.html'] = page
    faults += download_faults(pages)
    faults += release_faults(pages)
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
        if name != 'index.html':           # l'aiguillage porte déjà la sienne
            page = pages[name] = with_csp(page)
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
    # La CSP se lit sur les pages ÉCRITES (relues du disque), pas sur le gabarit : toutes celles du site, et celle de la racine si elle
    # est construite ; sans --root, la page de la racine est contrôlée telle qu'elle serait écrite.
    built = [(os.path.join(out, name), name) for name in sorted(pages)] + ([(os.path.join(root, 'index.html'), 'racine index.html')] if root else [])
    for path, name in built:
        with open(path, encoding='utf-8', newline='') as f:
            faults += csp_faults(f.read(), name, None if name in pages else 'switch')
    if not root:
        faults += csp_faults(switch(True), 'racine index.html (non écrite)', 'switch')
    # le nom de la marque : contrôlé quand la page de la RACINE est écrite (elle seule la lit) et par --check ; jamais pour /site/ seul,
    # dont les pages ne lisent aucune clé (un écart de nom ne doit pas retirer la plaquette de /site/)
    if root or key:
        faults += key_faults()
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
            pages, images, faults = build(out, pointers=pointers, key=True)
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
