"""Écrit « frame/aerodb/reader_progress.json » : l'AVANCEMENT DES LECTEURS par État, pour la couche « Voies et points » (SOG-0754, lot 1, 1er déc. 2026).

Un fichier GÉNÉRÉ et COMMITÉ, jamais retouché à la main (comme `frame/aerodb/sources/index.json`) : la vue « Périmètre » de frame le LIT, sans lanceur et sans calcul (le téléphone aussi). Il vient d'UNE fonction pure (`aip.progress.derive`) appliquée aux profils de `frame/aerodb/sources/` et à la table des références publiques `frame/aerodb/source_references.json` ; rien n'est lu du poste, rien du réseau, bibliothèque standard seulement. Le cas K796 dit le fichier PÉRIMÉ s'il diverge de la fonction.

Le contenu est PUBLIC : codes d'État et de section, comptes, famille du lecteur (son identifiant), éditeur du profil, date de l'édition (le jour de l'ÉDITEUR, jamais un dépôt). Aucun chemin, aucune adresse, rien de l'atlas ni du poste de l'utilisateur.

Usage (racine du dépôt) : python tools/build_reader_progress.py [--out <fichier>] [--check]
  --check : n'écrit rien ; sort avec le code 1 si le fichier n'est pas celui que la fonction donne.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safe_json  # noqa: E402
from aip import progress, sources  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'frame', 'aerodb', 'reader_progress.json')
REFERENCES = os.path.join(ROOT, 'frame', 'aerodb', 'source_references.json')
MAX_REFERENCES = 8 * 1024 * 1024


def build(profiles, references, registry=None, spaces=None, charts=None):
    """The table (a dict) from the profiles, the `states` of the table of the references and the register of the procedure readers: the layer « Voies et points » (`layer`, `sections`, `states`) and the layer « Procédures » (`procedures`: `layer`, `sections`, `states`)."""
    if registry is None:
        import proc_readers
        registry = proc_readers.READERS
    if spaces is None:
        import space_register
        spaces = space_register.READERS
    if charts is None:
        import chart_register
        charts = chart_register.READERS
    import chart_register
    import scope_rows
    others = {p['zone'] for p in profiles.values() if isinstance(p, dict) and isinstance(p.get('zone'), str)} | {z for e in registry if isinstance(e, dict) and e.get('reader') for z in e.get('zones') or () if isinstance(z, str)}      # les États qu'un lecteur officiel d'un AUTRE type sert : connus
    return {'schema': 1, 'layer': progress.LAYER, 'sections': list(progress.SECTIONS), 'states': progress.derive(profiles, references),
            'procedures': {'layer': 'procedures', 'sections': list(progress.PROC_KINDS), 'states': progress.derive_procedures(registry, references)},
            **{k: {'layer': k, 'sections': list(scope_rows.SPACE_OWED[k] + scope_rows.SPACE_COUNTED[k]), 'states': progress.derive_spaces(spaces, k, references, others)} for k in scope_rows.SPACE_TYPES},      # SOG-0836: the layers « Ground », « VAC » and « VACH » (the register `chart_register.READERS`): a State has a line only when the register names it
            **{k: {'layer': k, 'sections': list(chart_register.OWED[k] + chart_register.COUNTED[k]), 'states': progress.derive_charts(charts.get(k, ()), k)} for k in chart_register.TYPES}}


def text(table):
    return json.dumps(table, ensure_ascii=False, indent=1, sort_keys=True) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', default=OUT)
    parser.add_argument('--references', default=REFERENCES)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    value, why = safe_json.read(args.references, MAX_REFERENCES, encoding='utf-8')
    if why or not isinstance(value, dict) or not isinstance(value.get('states'), dict):
        print(f'references unreadable: {why or "not a table"}', file=sys.stderr)
        return 2
    body = text(build(sources.load(), value['states']))
    try:
        with open(args.out, encoding='utf-8') as f:
            current = f.read()
    except OSError:
        current = None
    debts = sorted(z for z, v in json.loads(body)['states'].items() if not v['referenced'])      # the layer « Voies et points » (the ENR)
    if debts:      # a debt of the reference (the atlas of the user lacks the State), said at each run
        print('debt of the reference: a reader exists and the reference has no line for ' + ', '.join(debts), file=sys.stderr)
    if args.check:
        print('table up to date' if current == body else 'table differs from the one the function gives')
        return 0 if current == body else 1
    if current == body:
        print('table up to date')
        return 0
    tmp = args.out + '.part'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(body)
    os.replace(tmp, args.out)
    print(f'table written ({len(body)} bytes)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
