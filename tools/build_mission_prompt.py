"""Construit « modules/missions/mission_prompt.js » à partir de docs/technique/PROMPT_GENERATEUR_MISSIONS.md (bloc ```text).

« Demander des missions à un assistant » (Compagnie, « Ajouter des missions » : modules/missions/ask.js) lit la demande dans ce
fichier JavaScript. Le générateur de la V2 en lit une copie, apps/cpco/mission_prompt.js, écrite ici tant qu'il est livré : le jour de
son retrait, sa ligne sort de OUTS.
Le document reste la source unique : relancer cet outil après l'avoir modifié (tools/bump_versions.py le
fait aussi à chaque changement de version).

Usage (à la racine du dépôt) :  python tools/build_mission_prompt.py
"""
import io, json, os, re, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC = os.path.join(ROOT, 'docs', 'technique', 'PROMPT_GENERATEUR_MISSIONS.md')
# fichiers écrits, identiques : la V3, puis le générateur de la V2 (à retirer avec lui)
OUTS = [os.path.join(ROOT, 'modules', 'missions', 'mission_prompt.js'),
        os.path.join(ROOT, 'apps', 'cpco', 'mission_prompt.js')]


def build(verbose=True):
    """Écrit mission_prompt.js depuis le bloc ```text du document, seulement s'il change ; verbose : bilan affiché."""
    text = io.open(SRC, encoding='utf-8').read().replace('\r\n', '\n')
    m = re.search(r'```text\n(.*?)\n```', text, re.S)
    if not m:
        sys.exit('Bloc ```text introuvable dans ' + SRC)
    js = ('// Demande de missions à un assistant, GÉNÉRÉE par tools/build_mission_prompt.py depuis\n'
          '// docs/technique/PROMPT_GENERATEUR_MISSIONS.md : ne pas éditer à la main.\n'
          'window.MISSION_PROMPT = ' + json.dumps(m.group(1), ensure_ascii=False) + ';\n')
    changed = []
    for out in OUTS:
        old = io.open(out, encoding='utf-8').read() if os.path.exists(out) else ''
        if js != old:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            io.open(out, 'w', encoding='utf-8', newline='\n').write(js)
            changed.append(os.path.relpath(out, ROOT).replace(os.sep, '/'))
    if verbose:
        print(f'régénéré ({len(m.group(1))} caractères) : {", ".join(changed)}' if changed else 'mission_prompt.js à jour.')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build()
