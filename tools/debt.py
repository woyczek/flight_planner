"""Le registre de dette (SOG-0920) : traduction, documentation, tutoriel.

On ne traduit plus en permanence pour défaire le commit d'après : un texte, une page de manuel ou un tutoriel peut être écrit
en français seul, À CONDITION d'inscrire la dette dans le MÊME commit. Une session dédiée la solde, obligatoirement avant
chaque version publiée.

Le registre est docs/debt.txt : UNE ligne par changement, champs séparés par « | » :

    genre | fichier | changement | quoi | par

  genre        translation (un texte d'écran écrit en français seul) · documentation (un manuel, une page d'aide) · tutorial
  fichier      le fichier changé (chemin depuis la racine du dépôt)
  changement   new (neuf) · changed (changé) · removed (retiré)
  quoi         translation : le début du texte français (60 signes, tel que `--add` le range) ; sinon la rubrique ou la fiche
  par          qui l'a demandé (SOG-nnnn), facultatif

    python tools/debt.py                  la dette, par genre : « Dette : nulle » ou « Dette : n ligne(s) »
    python tools/debt.py --check          exit 1 si une ligne est mal formée ou si un texte en français seul n'a pas sa ligne (la garde de I3)
    python tools/debt.py --release        exit 1 tant que la dette n'est pas nulle (publish_dist.py et framagit_release.py l'appellent)
    python tools/debt.py --add translation modules/data/texts.js new "Le poste est occupé : {n}" [SOG-0920]
    python tools/debt.py --settle <fichier> [quoi]    retire les lignes soldées (par la session dédiée)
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
CHANGES = ('new', 'changed', 'removed')
SEP = ' | '
STRING = r"""(?:'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`)"""
ROW = re.compile(r'[:(=?]\s*\[\s*((?:' + STRING + r'\s*,?\s*)+)\]', re.S)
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
            src = fh.read()
        for m in ROW.finditer(src):
            els = re.findall(STRING, m.group(1))
            if len(els) != 1:
                continue
            e = els[0]
            if (re.search(r'\s', e[1:-1]) or re.search(r'[À-ÿ]', e)) and '/' not in e and '.js' not in e:
                out.append((rel, src.count('\n', 0, m.start()) + 1, norm(e[1:-1])))
    return out


def ledger_path(root=ROOT):
    return os.path.join(root, *LEDGER.split('/'))


def read(root=ROOT):
    """[{n, genre, file, change, what, by, error}] : une entrée par ligne du registre (les lignes vides et les commentaires « # » sautés) ; `error` dit pourquoi une ligne est mal formée, '' sinon."""
    p = ledger_path(root)
    if not os.path.isfile(p):
        return []
    rows = []
    with open(p, encoding='utf-8') as fh:
        for n, raw in enumerate(fh.read().replace('\r\n', '\n').split('\n'), 1):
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
            rows.append(row)
    return rows


def missing(root=ROOT, rows=None):
    """Les textes en français seul qui n'ont pas leur ligne : [(fichier, ligne, texte)]."""
    have = {(r['file'], r['what']) for r in (read(root) if rows is None else rows) if r['genre'] == 'translation' and not r['error']}
    return [x for x in french_only(root) if (x[0], x[2]) not in have]


def problems(root=ROOT):
    """Ce que la garde refuse : les lignes mal formées et les textes en français seul sans ligne."""
    out = [f'{LEDGER}:{r["n"]} : {r["error"]}' for r in read(root) if r['error']]
    out += [f'{f}:{n} : texte en français seul sans ligne de dette « {t[:40]} » (python tools/debt.py --add translation {f} new "…")' for f, n, t in missing(root)]
    return out


def state(root=ROOT):
    """« nulle » ou « n ligne(s) » : le nombre de lignes du registre, plus les textes en français seul qui n'en ont pas."""
    n = len(read(root)) + len(missing(root))
    return 'nulle' if n == 0 else f'{n} ligne(s)'


def gate(root=ROOT):
    """Appelée par les outils de version publiée : arrête (SystemExit) tant que la dette n'est pas nulle."""
    n = len(read(root)) + len(missing(root))
    if n:
        raise SystemExit(f'Dette non nulle : {n} ligne(s) (python tools/debt.py) — la session dédiée la solde avant la version publiée (SOG-0920).')


def has(root, file, what, genre='translation'):
    """Le registre a-t-il la ligne de ce fichier et de ce quoi ? Pour les gardes qui exigent quatre langues d'un texte précis et acceptent « français + ligne de dette » : `debt.has(root, 'modules/data/texts.js', 'Le poste est occupé : {n}')`."""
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


def append(root, genre, file, change, what, by=''):
    """Ajoute une ligne au registre (la crée avec son en-tête s'il n'existe pas) ; la valide d'abord."""
    if genre not in GENRES or change not in CHANGES:
        raise ValueError(f'genre {GENRES}, changement {CHANGES}')
    what = norm(what) if genre == 'translation' else what.replace('|', '/').strip()
    p = ledger_path(root)
    new = not os.path.isfile(p)
    with open(p, 'a', encoding='utf-8', newline='\n') as fh:
        if new:
            fh.write(HEADER)
        fh.write(SEP.join([genre, file.replace('\\', '/'), change, what] + ([by] if by else [])) + '\n')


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
    with open(p, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(keep))
    return gone


def listing(root=ROOT):
    rows = read(root)
    miss = missing(root, rows)
    out = []
    for g in GENRES:
        mine = [r for r in rows if r['genre'] == g]
        out.append(f'{g} : {len(mine)} ligne(s)')
        out += [f'  {r["file"]} · {r["change"]} · {r["what"]}' + (f' · {r["by"]}' if r['by'] else '') + (f'   ! {r["error"]}' if r['error'] else '') for r in mine]
    out += [f'sans ligne : {f}:{n} « {t[:40]} »' for f, n, t in miss]
    out.append(f'Dette : {state(root)}')
    return out


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    if '--check' in argv:
        bad = problems()
        print('\n'.join(bad) if bad else 'Registre de dette : en règle.')
        return 1 if bad else 0
    if '--release' in argv:
        print(f'Dette : {state()}')
        return 1 if (read() or missing()) else 0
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
