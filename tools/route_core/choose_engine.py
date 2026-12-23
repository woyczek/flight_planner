"""Le moteur de route de CE poste : Python (par défaut) ou le cœur Rust compilé (tools/route_core/compiler_coeur), pour les développeurs.

À lancer à la main (tools/route_core/choisir_moteur.sh ou .cmd), jamais par le lanceur ni par une page :
  · sans argument : dit le moteur choisi, si un module est compilé pour ces sources, et le moteur du prochain démarrage du lanceur ;
  · « python » : le moteur Python, même avec un module compilé (le module n'est plus chargé) ;
  · « rust » : le cœur Rust compilé ; sans module compilé (ou compilé sur d'autres sources), renvoie à compiler_coeur, ne compile rien.
Le choix est le fichier tools/route_core/py/target/engine-choice (ignoré par git), lu par tools/route_engine/rust_core.py seul (la seule
bascule). Il vaut au prochain démarrage du lanceur : aucun lanceur n'est arrêté ni relancé ici. Bibliothèque standard seulement.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from route_engine import rust_core      # noqa: E402  (le dossier tools/, posé juste au-dessus)


def say(text=''):
    print(text, flush=True)


def module_state():
    """('absent' | 'sources' | 'error' | 'hash' | 'unrecorded' | 'shipped' | None) : le module compilé de ce poste, essayé dans CE processus sans tenir compte du choix (None : il sert)."""
    rust_core._state.update(module=False, cause=None, source=None, provenance=None)
    saved, rust_core.python_chosen = rust_core.python_chosen, lambda: False
    try:
        return None if rust_core.active() is not None else rust_core._state['cause']
    finally:
        rust_core.python_chosen = saved


def tell():
    chosen = 'python' if rust_core.python_chosen() else 'rust'
    state = module_state()
    say(f'Moteur choisi sur ce poste : {"Python" if chosen == "python" else "cœur Rust (s’il est compilé)"}.')
    say({None: 'Module Rust : compilé pour ces sources.', 'absent': 'Module Rust : pas compilé sur ce poste.',
         'sources': 'Module Rust : compilé pour d’autres sources (à recompiler).', 'error': 'Module Rust : illisible (à recompiler).',
         'hash': 'Module Rust : refusé par la vérification d’intégrité (à recompiler).',
         'unrecorded': 'Module Rust : présent sans relevé de ce poste (à enregistrer par compiler_coeur).',
         'shipped': 'Module Rust : livré, non reconnu (réinstaller la suite).'}.get(state, f'Module Rust : {state}.'))
    nxt = 'cœur Rust' if chosen == 'rust' and state is None else 'Python'
    say(f'Au prochain démarrage du lanceur : moteur {nxt}.')
    return 0


def main(argv):
    want = argv[0].strip().lower() if argv else ''
    if not want:
        return tell()
    if want not in ('python', 'rust'):
        say('Usage : choisir_moteur [python|rust] (sans argument : l’état).')
        return 2
    if want == 'python':
        rust_core.CHOICE.parent.mkdir(parents=True, exist_ok=True)
        rust_core.CHOICE.write_text('python\n', encoding='utf-8')
        say('Moteur Python choisi : il vaut au prochain démarrage du lanceur. Pour revenir au cœur Rust : choisir_moteur rust.')
        return 0
    try:
        rust_core.CHOICE.unlink()
    except FileNotFoundError:
        pass
    state = module_state()
    if state is None:
        say('Cœur Rust choisi : il vaut au prochain démarrage du lanceur.')
        return 0
    say('Cœur Rust choisi, mais ' + ('aucun module n’est compilé sur ce poste' if state == 'absent' else 'le module compilé ne sert pas (à recompiler)') + ' :')
    say('compilez-le avec tools/route_core/compiler_coeur (sh ou cmd). D’ici là, le moteur reste en Python.')
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
