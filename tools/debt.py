"""Le registre de dette (SOG-0920) : traduction, documentation, tutoriel.

On ne traduit plus en permanence pour défaire le commit d'après : une page de manuel, d'aide ou un tutoriel peut être écrit
en français seul, À CONDITION d'inscrire la dette dans le MÊME commit. Une session dédiée la solde, obligatoirement avant
chaque version publiée.

EXCEPTION (décision de l'utilisateur, 11 déc. 2026) : un texte d'écran NEUF (une rangée de bloc TX ajoutée dans le diff) s'écrit dans
les quatre langues, dans le même commit ; `--check` le REFUSE, avec ou sans ligne « translation ». Les lignes « translation » déjà dues
restent valides (elles se soldent), `--add translation` n'est plus qu'un outil de reprise. La documentation, les tutoriels et les
traductions de l'aide (frame/help/*.md) restent acceptés.

Le registre est docs/debt.txt : UNE ligne par changement, champs séparés par « | » :

    genre | fichier | changement | quoi | par

  genre        translation (un texte d'écran écrit en français seul) · documentation (un manuel, une page d'aide) · tutorial
  fichier      le fichier changé (chemin depuis la racine du dépôt)
  changement   new (neuf) · changed (changé) · removed (retiré) · unchecked (non confronté : personne n'a relu ; JAMAIS lu comme « zéro »)
  quoi         translation : le début du texte français (60 signes, tel que `--add` le range) ; sinon la rubrique ou la fiche
  par          qui l'a demandé (SOG-nnnn), facultatif

    python tools/debt.py                  la dette, par genre : « Dette : nulle » ou « Dette : n ligne(s) »
    python tools/debt.py --check [BASE]   exit 1 si une ligne est mal formée, si un texte en français seul n'a pas sa ligne (la garde de I3), ou si le diff
                                          (arbre de travail contre BASE, HEAD par défaut) ajoute un texte d'écran en français seul ou une ligne « translation »
    python tools/debt.py --release        exit 1 tant que la dette n'est pas nulle (publish_dist.py et framagit_release.py l'appellent)
    python tools/debt.py --add translation modules/data/texts.js new "Le poste est occupé : {n}" [SOG-0920]
    python tools/debt.py --settle <fichier> [quoi]    retire les lignes soldées (par la session dédiée) ; SANS « quoi », TOUTES les lignes du fichier (voulu)
    python tools/debt.py --help-lag [REF]     les fichiers d'aide dont le français a changé depuis REF (défaut : la version publiée) sans que en, de, es suivent
    python tools/debt.py --seed-help [REF] [SOG-nnnn]    une ligne « documentation / changed » par fichier d'aide en retard
    python tools/debt.py --seed [SOG-0680]    une ligne « new » pour chaque texte en français seul qui n'en a pas (reprise de l'existant)

Un texte « en français seul » est une rangée de traduction à UNE entrée (`['Le poste est occupé : {n}']`) : le cadre la lit
dans les quatre langues, faute de mieux. Bibliothèque standard seulement."""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
LEDGER = 'docs/debt.txt'
GENRES = ('translation', 'documentation', 'tutorial')
CHANGES = ('new', 'changed', 'removed', 'unchecked')
SEP = ' | '
STRING = r"""(?:'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`)"""
# la virgule est facultative et suit SES blancs : « STRING\s*(?:,\s*)? » ne se découpe que d'une façon (l'ancien « \s*,?\s* » bloquait : 26 chaînes sans virgule derrière un « [ » non fermé prenaient 11 s)
ROW = re.compile(r'[:(=?]\s*\[\s*((?:' + STRING + r'\s*(?:,\s*)?)+)\]', re.S)
REF_OK = re.compile(r'[A-Za-z0-9][A-Za-z0-9._/~^@{}-]*')
FILE_OK = re.compile(r'[A-Za-z0-9._/-]+')
BY_OK = re.compile(r'SOG-[0-9]{1,5}')
CONTROL = re.compile(r'[\x00-\x1f\x7f\x85\u2028\u2029]')
HEADER = """# Debt register (SOG-0920): one line per change written in French only, in the commit that changes it.
# genre | file | change | what | by          genre: translation, documentation, tutorial · change: new, changed, removed
# Settled by the dedicated session, compulsorily before each published version (tools/debt.py --release). Merged by union (.gitattributes).
"""


def norm(text):
    """Le texte d'un littéral JavaScript, rangé pour servir de clef : échappements lus, blancs (U+00A0, U+202F) en espace simple, « | » en « / », 60 signes."""
    t = re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), text)
    t = re.sub(r'\\(.)', r'\1', t)
    t = re.sub(r'[\s  ]+', ' ', t).replace('|', '/').strip()
    return t[:60].strip()


def scope(root=ROOT):
    """Les fichiers où un texte d'écran est écrit en rangées de traduction (chemins depuis la racine, avec « / »)."""
    pats = ('modules/*/*.js', 'frame/app.js', 'frame/lib/*.js', 'frame/settings/*.js', 'frame/help/*.js')
    found = set()
    for p in pats:
        found.update(os.path.relpath(f, root).replace(os.sep, '/') for f in glob.glob(os.path.join(root, *p.split('/'))))
    return sorted(found)


def french_only(root=ROOT):
    """[(fichier, ligne, texte rangé)] de chaque rangée de traduction à UNE entrée qui porte une phrase (un blanc ou une lettre accentuée), hors chemins et noms de fichier."""
    out = []
    for rel in scope(root):
        with open(os.path.join(root, *rel.split('/')), encoding='utf-8') as fh:
            out += [(rel, n, t) for n, t in _french_only_src(fh.read())]
    return out


# La règle « un texte d'écran neuf s'écrit dans les quatre langues » vaut à partir du 11 déc. 2026, 15 h (heure de Paris) : une ligne « translation » dont le commit (date d'AUTEUR, qui survit aux
# rebases et aux cherry-picks) est plus ancien reste une dette déjà due, même si elle est neuve dans le diff d'un gel contre origin/v3 ; une ligne pas encore commitée est de maintenant.
CUTOFF = 1796997600      # 2026-12-11T15:00:00+01:00 (14:00 UTC)
NEW_TEXT = "Un texte d'écran neuf s'écrit dans les quatre langues, dans le même commit."


def _git_show(root, base, rel):
    """Le contenu de `rel` à la révision `base`, '' s'il n'y existe pas ; None sans dépôt git ou révision refusée (pas de diff : rien n'est jugé neuf)."""
    if not base or base.startswith('-') or not REF_OK.fullmatch(base):
        return None
    p = subprocess.run(['git', 'show', f'{base}:{rel}'], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
    if p.returncode == 0:
        return p.stdout
    ok = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', '--end-of-options', f'{base}^{{commit}}'], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
    return '' if ok.returncode == 0 else None


def base_status(root, base):
    """« ok » : `base` se résout en une révision ; « missing » : on est dans un dépôt git et `base` ne se résout pas (faute de frappe, branche absente, argument qui n'est pas une révision) ;
    « nogit » : pas de dépôt git (le comportement d'avant : rien n'est jugé neuf)."""
    g = subprocess.run(['git', 'rev-parse', '--git-dir'], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
    if g.returncode:
        return 'nogit'
    if not base or base.startswith('-') or not REF_OK.fullmatch(base):
        return 'missing'
    p = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', '--end-of-options', f'{base}^{{commit}}'], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
    return 'ok' if p.returncode == 0 else 'missing'


def _changed(root, base):
    """Les fichiers du champ qui ont bougé depuis `base` (l'arbre de travail contre `base`, les fichiers neufs non suivis compris) : UN `git diff --name-only` et UN `git ls-files --others`,
    jamais deux appels par fichier du champ (13,9 s pour 400 fichiers) ; None si git ne répond pas."""
    pats = ['modules/*/*.js', 'frame/app.js', 'frame/lib/*.js', 'frame/settings/*.js', 'frame/help/*.js']
    d = subprocess.run(['git', 'diff', '--name-only', '--no-renames', '--end-of-options', base, '--', *pats], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
    u = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard', '--', *pats], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
    if d.returncode or u.returncode:
        return None
    return {x.strip() for x in (d.stdout + chr(10) + u.stdout).splitlines() if x.strip()}


def _french_only_src(src):
    return [(src.count('\n', 0, m.start()) + 1, norm(re.findall(STRING, m.group(1))[0][1:-1])) for m in ROW.finditer(src) if _one_phrase(m)]


def _one_phrase(m):
    els = re.findall(STRING, m.group(1))
    if len(els) != 1:
        return False
    e = els[0]
    return bool((re.search(r'\s', e[1:-1]) or re.search(r'[À-ÿ]', e)) and '/' not in e and '.js' not in e)


def new_french_only(root=ROOT, base='HEAD'):
    """[(fichier, ligne, texte)] des textes d'écran en français seul AJOUTÉS dans le diff (l'arbre de travail contre `base`) : une rangée de bloc TX qui n'existait pas à `base`.
    Un texte déjà dû (déjà à `base`) n'est pas neuf ; sans dépôt git ou sans `base`, rien n'est jugé neuf."""
    out = []
    if not base or base.startswith('-') or not REF_OK.fullmatch(base) or base_status(root, base) != 'ok':
        return []
    changed = _changed(root, base)      # un seul diff, puis on ne lit que les fichiers qui ont bougé
    if changed is None:
        return []
    for rel in scope(root):
        if rel not in changed:
            continue
        before = _git_show(root, base, rel)
        if before is None:
            return []
        with open(os.path.join(root, *rel.split('/')), encoding='utf-8') as fh:
            now = fh.read()
        if now == before:
            continue
        old = {t for _n, t in _french_only_src(before)}
        out += [(rel, n, t) for n, t in _french_only_src(now) if t not in old]
    return out


def _author_times(root):
    """{ligne du registre: (commit, date d'auteur)} d'après `git blame` ; {} si git ne répond pas (la garde échoue alors du côté du refus : rien n'est excusé)."""
    p = subprocess.run(['git', 'blame', '--line-porcelain', '--', LEDGER], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
    if p.returncode:
        return {}
    out, cur = {}, None
    for line in p.stdout.split(chr(10)):
        m = re.match(r'([0-9a-f]{40}) \d+ (\d+)', line)      # « sha ligne-d'origine ligne-finale [n] » : la ligne FINALE est celle du fichier
        if m:
            cur = [m.group(1), int(m.group(2)), 0]
        elif cur and line.startswith('author-time '):
            cur[2] = int(line.split()[1])
        elif cur and line.startswith(chr(9)):      # la ligne de contenu ferme l'entrée
            out[cur[1]] = (cur[0], cur[2])
            cur = None
    return out


def new_translation_lines(root=ROOT, base='HEAD'):
    """[(ligne, fichier, quoi)] des lignes « translation » (new ou changed, hors aide .md) AJOUTÉES au registre dans le diff : jamais une dette de traduction neuve."""
    before = _git_show(root, base, LEDGER)
    if before is None:
        return []
    keep = {(r['genre'], r['file'], r['change'], r['what']) for r in _rows_of(before)}
    added = [r for r in read(root)
             if r['genre'] == 'translation' and r['change'] in ('new', 'changed') and not r['file'].endswith('.md') and not r['error'] and (r['genre'], r['file'], r['change'], r['what']) not in keep]
    when = _author_times(root) if added else {}
    zero = '0' * 40
    return [(r['n'], r['file'], r['what']) for r in added if not (r['n'] in when and when[r['n']][0] != zero and when[r['n']][1] < CUTOFF)]


def ledger_path(root=ROOT):
    return os.path.join(root, *LEDGER.split('/'))


def read(root=ROOT):
    """[{n, genre, file, change, what, by, error}] : une entrée par ligne du registre (les lignes vides et les commentaires « # » sautés) ; `error` dit pourquoi une ligne est mal formée, '' sinon."""
    p = ledger_path(root)
    if not os.path.isfile(p):
        return []
    with open(p, encoding='utf-8') as fh:
        return _rows_of(fh.read())


def _rows_of(text):
    rows = []
    for n, raw in enumerate(text.replace('\r\n', '\n').split('\n'), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        f = [x.strip() for x in line.split(SEP.strip(), 4)]
        f += [''] * (5 - len(f))
        row = {'n': n, 'genre': f[0], 'file': f[1], 'change': f[2], 'what': f[3], 'by': f[4], 'error': ''}
        if f[0] not in GENRES:
            row['error'] = f'genre « {f[0]} » : {", ".join(GENRES)}'
        elif f[2] not in CHANGES:
            row['error'] = f'changement « {f[2]} » : {", ".join(CHANGES)}'
        elif not f[1] or not f[3]:
            row['error'] = 'fichier et quoi sont obligatoires'
        elif not FILE_OK.fullmatch(f[1]):
            row['error'] = 'fichier : [A-Za-z0-9._/-]+ seulement'
        elif f[4] and not BY_OK.fullmatch(f[4]):
            row['error'] = 'par : SOG-nnnn ou vide'
        rows.append(row)
    return rows


def missing(root=ROOT, rows=None):
    """Les textes en français seul qui n'ont pas leur ligne : [(fichier, ligne, texte)]."""
    have = {(r['file'], r['what']) for r in (read(root) if rows is None else rows) if r['genre'] == 'translation' and not r['error']}
    return [x for x in french_only(root) if (x[0], x[2]) not in have]


def registry_ok(root=ROOT):
    """Le registre est-il un fichier ordinaire (vide permis) ? Absent ou remplacé par un dossier, il ne dit pas « nulle » : il efface la dette sans rien dire."""
    return os.path.isfile(ledger_path(root))


def problems(root=ROOT, base='HEAD'):
    """Ce que la garde refuse : le registre absent, les lignes mal formées, les textes en français seul sans ligne, et (le diff contre `base`) un texte d'écran NEUF
    en français seul ou une ligne « translation » ajoutée : « Un texte d'écran neuf s'écrit dans les quatre langues, dans le même commit. »"""
    out = [] if registry_ok(root) else [f'{LEDGER} : registre de dette absent (un fichier ordinaire, vide permis)']
    out += [f'{LEDGER}:{r["n"]} : {r["error"]}' for r in read(root) if r['error']]
    if base != 'HEAD' and base_status(root, base) == 'missing':
        out.append(f'BASE « {str(base)[:60]} » introuvable : rien n\'est jugé (une faute de frappe ne donne jamais un feu vert)')
    out += [f'{f}:{n} : « {t[:40]} » : {NEW_TEXT}' for f, n, t in new_french_only(root, base)]
    out += [f'{LEDGER}:{n} : ligne « translation » ajoutée pour « {t[:40]} » ({f}) : {NEW_TEXT}' for n, f, t in new_translation_lines(root, base)]
    out += [f'{f}:{n} : texte en français seul sans ligne de dette « {t[:40]} » (python tools/debt.py --add translation {f} new "…")' for f, n, t in missing(root)]
    return out


def state(root=ROOT):
    """« nulle » ou « n ligne(s) » : le nombre de lignes du registre, plus les textes en français seul qui n'en ont pas."""
    n = len(read(root)) + len(missing(root))
    return 'nulle' if n == 0 else f'{n} ligne(s)'


def gate(root=ROOT):
    """Appelée par les outils de version publiée : arrête (SystemExit) tant que la dette n'est pas nulle."""
    if not registry_ok(root):
        raise SystemExit(f'Registre de dette absent ({LEDGER}) : un fichier ordinaire, vide permis (SOG-0920).')
    n = len(read(root)) + len(missing(root))
    if n:
        raise SystemExit(f'Dette non nulle : {n} ligne(s) (python tools/debt.py) — la session dédiée la solde avant la version publiée (SOG-0920).')


def has(root, file, what, genre='translation'):
    """Le registre a-t-il la ligne de ce fichier et de ce quoi ? `debt.has(root, 'modules/data/texts.js', 'Le poste est occupé : {n}')` (la dette déjà due d'un texte ; un texte d'écran NEUF n'a plus de ligne : `--check` le refuse)."""
    w = norm(what) if genre == 'translation' else what
    return any(r['genre'] == genre and r['file'] == file and r['what'] == w and not r['error'] for r in read(root))


def release_version(root, ref=None):
    """La version publiée de config/repository_tree (bloc release) à la révision `ref` (None : le disque) ; None si illisible."""
    try:
        if ref is None:
            with open(os.path.join(root, 'config', 'repository_tree'), encoding='utf-8') as fh:
                tree = fh.read()
        else:
            p = subprocess.run(['git', 'show', f'{ref}:config/repository_tree'], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
            if p.returncode:
                return None
            tree = p.stdout
    except OSError:
        return None
    block = re.search(r'release\s*:\s*\{([^}]*)\}', tree)
    m = block and re.search(r'version\s*:\s*"([^"]+)"', block.group(1))
    return m.group(1) if m else None


def bumped(root=ROOT):
    """La révision courante (HEAD) change-t-elle la version publiée par rapport à son premier parent ? C'est le commit de version : la dette doit y être nulle."""
    now, before = release_version(root, 'HEAD'), release_version(root, 'HEAD~1')
    return bool(now and before and now != before)


HELP_GLOBS = ('modules/*/help/', 'frame/*/help/', 'frame/help/')
LANGS = ('en', 'de', 'es')


def help_lag(root=ROOT, ref=None):
    """[(fichier français, [langues en retard])] : les fichiers d'aide (modules/*/help/{fr,en,de,es}.md, frame/*/help/ idem, frame/help/<nom>.{fr,en,de,es}.md) dont le français a changé depuis `ref` (défaut : le tag de la version publiée) et dont au moins une des autres langues n'a pas changé depuis ; une langue absente est en retard. [] si `ref` est introuvable."""
    ref = ref or (f'v{release_version(root)}' if release_version(root) else None)
    if not ref or ref.startswith('-') or not REF_OK.fullmatch(ref):
        return []      # une révision ne commence jamais par un tiret (« --output=x » serait une option de git) : refusée, jamais passée à git
    p = subprocess.run(['git', 'diff', '--name-only', '--no-renames', '--end-of-options', ref, 'HEAD'], cwd=root, capture_output=True, encoding='utf-8', errors='replace')
    if p.returncode:
        return []
    changed = {x.strip() for x in p.stdout.splitlines()}
    out = []
    for f in sorted(changed):
        m = re.fullmatch(r'((?:modules/[^/]+/help|frame/[^/]+/help)/)fr\.md|(frame/help/(?:[^/]+/)?[^/]+)\.fr\.md', f)
        if not m:
            continue
        mk = (lambda l: f'{m.group(1)}{l}.md') if m.group(1) else (lambda l: f'{m.group(2)}.{l}.md')
        lag = [l for l in LANGS if mk(l) not in changed]
        if lag:
            out.append((f, lag))
    return out


def seed_help(root=ROOT, ref=None, by=''):
    """Une ligne « changed » par fichier d'aide en retard (documentation ; tutorial pour frame/help/tutorial/) qui n'en a pas encore : le nombre de lignes ajoutées."""
    have = {(r['genre'], r['file']) for r in read(root)}
    n = 0
    for f, lag in help_lag(root, ref):
        genre = 'tutorial' if '/tutorial/' in f else 'documentation'      # les tutoriels de l'aide (frame/help/tutorial/) sont des tutoriels
        if (genre, f) not in have:
            append(root, genre, f, 'changed', f'{", ".join(lag)}: not followed since {ref or "v" + str(release_version(root))}', by)
            n += 1
    return n


def append(root, genre, file, change, what, by=''):
    """Ajoute une ligne au registre (la crée avec son en-tête s'il n'existe pas) ; la valide d'abord."""
    if genre not in GENRES or change not in CHANGES:
        raise ValueError(f'genre {GENRES}, changement {CHANGES}')
    # un champ qui porte un « | » ou un caractère de contrôle décalerait les champs ou forgerait une ligne : refusé, jamais « réparé » en silence
    file = str(file).replace('\\', '/')
    if not FILE_OK.fullmatch(file):
        raise ValueError(f'fichier « {file[:60]} » : [A-Za-z0-9._/-]+ seulement')
    if by and not BY_OK.fullmatch(str(by)):
        raise ValueError(f'par « {str(by)[:30]} » : SOG-nnnn (1 à 5 chiffres) ou vide')
    what = norm(what) if genre == 'translation' else str(what).replace('|', '/').strip()
    if CONTROL.search(what) or not what:
        raise ValueError('quoi : vide, ou un caractère de contrôle (saut de ligne compris)')
    p = ledger_path(root)
    new = not os.path.isfile(p)
    with open(p, 'a', encoding='utf-8', newline='\n') as fh:
        if new:
            fh.write(HEADER)
        fh.write(SEP.join([genre, file, change, what] + ([by] if by else [])) + '\n')


def settle(root, file, what=None):
    """Retire les lignes d'un fichier (et d'un quoi s'il est donné) : le nombre retiré."""
    p = ledger_path(root)
    if not os.path.isfile(p):
        return 0
    with open(p, encoding='utf-8') as fh:
        lines = fh.read().replace('\r\n', '\n').split('\n')
    keep, gone = [], 0
    rows = {r['n']: r for r in read(root)}
    for i, line in enumerate(lines, 1):
        r = rows.get(i)
        if r and r['file'] == file.replace('\\', '/') and (what is None or r['what'] == norm(what) or r['what'] == what):
            gone += 1
            continue
        keep.append(line)
    part = p + '.part'
    with open(part, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(keep))
    os.replace(part, p)      # atomique : jamais un registre à moitié écrit
    return gone


def listing(root=ROOT):
    rows = read(root)
    miss = missing(root, rows)
    out = []
    for g in GENRES:
        mine = [r for r in rows if r['genre'] == g]
        unchecked = [r for r in mine if r['change'] == 'unchecked']
        # un « non confronté » n'est pas un zéro : le genre le dit, il n'affiche jamais « 0 ligne(s) » à sa place
        out.append(f'{g} : {len(mine)} ligne(s)' + (f', dont {len(unchecked)} non confrontée(s) : personne ne les a relues' if unchecked else ''))
        out += [f'  {r["file"]} · {r["change"]} · {r["what"]}' + (f' · {r["by"]}' if r['by'] else '') + (f'   ! {r["error"]}' if r['error'] else '') for r in mine]
    out += [f'sans ligne : {f}:{n} « {t[:40]} »' for f, n, t in miss]
    out.append(f'Dette : {state(root)}' + (f' (dont {sum(r["change"] == "unchecked" for r in rows)} non confrontée(s))' if any(r['change'] == 'unchecked' for r in rows) else ''))
    return out


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    if '--check' in argv:
        a = argv[argv.index('--check') + 1:]
        if a and a[0].startswith('-'):
            print(f'Argument « {a[0][:40]} » refusé : --check [BASE] attend une révision, jamais une option')
            return 1
        bad = problems(ROOT, a[0] if a else 'HEAD')
        print('\n'.join(bad) if bad else 'Registre de dette : en règle.')
        return 1 if bad else 0
    if '--release' in argv:
        print(f'Dette : {state()}' if registry_ok() else 'Registre de dette absent')
        return 1 if (not registry_ok() or read() or missing()) else 0
    if '--add' in argv:
        a = argv[argv.index('--add') + 1:]
        if len(a) < 4:
            print('--add genre fichier changement quoi [par]')
            return 2
        append(ROOT, *a[:4], by=a[4] if len(a) > 4 else '')
        return 0
    if '--settle' in argv:
        a = argv[argv.index('--settle') + 1:]
        if not a:
            print('--settle fichier [quoi]')
            return 2
        print(f'{settle(ROOT, a[0], a[1] if len(a) > 1 else None)} ligne(s) retirée(s)')
        return 0
    if '--help-lag' in argv:
        a = argv[argv.index('--help-lag') + 1:]
        lag = help_lag(ROOT, a[0] if a else None)
        print('\n'.join(f'{f} : {", ".join(l)} en retard' for f, l in lag) if lag else "aucun fichier d'aide en retard (ou version de référence introuvable)")
        return 0
    if '--seed-help' in argv:
        a = argv[argv.index('--seed-help') + 1:]
        ref = a[0] if a and not a[0].startswith('SOG-') else None
        print(f'{seed_help(ROOT, ref, next((x for x in a if x.startswith("SOG-")), ""))} ligne(s) ajoutée(s)')
        return 0
    if '--seed' in argv:
        a = argv[argv.index('--seed') + 1:]
        by = a[0] if a else ''
        todo = sorted({(f, t) for f, n, t in missing()})
        for f, t in todo:
            append(ROOT, 'translation', f, 'new', t, by)
        print(f'{len(todo)} ligne(s) ajoutée(s)')
        return 0
    print('\n'.join(listing()))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
