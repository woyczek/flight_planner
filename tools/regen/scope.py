"""Le verbe « base/scope » du lanceur : le PÉRIMÈTRE DES CARTES par zone, à la demande (SOG-0754, contrat de l'ergonome du 30 nov. 2026). L'écran de Données le demande au premier choix de « Périmètre » et le garde pour la session ;
`base/coverage` (K540) reste ce qu'il était (1,3 s, 36 Ko : il est appelé à l'ouverture de l'écran).

`base/scope` {} (lecture seule, rien n'est écrit, aucun réseau) → { ok, scope: { layers, states, causes, gestures, sorts, kindStates }, zones: { <zone>: { layers: { spaces, airways, procedures, ground_vfr : { state, cause, sources, reader, cycle, read, known, gesture } }, kinds: { <sorte> : { state, held, … gesture } }, other: { obstacles, mora, cities } } } } :
  · `kinds` (lot 2 Périmètre) : l'état PAR SORTE de ce poste (`sorts` : airways = voies et points, sid, star, approach, vfr, ground ; les sortes à venir s'y ajoutent) : `state` de `kindStates` (read, partial, reader-idle, none), `held` (voies : tronçons ; procédures : terrains qui en détiennent ; vfr, ground : terrains), `sense`, `cycle`, `fallback` (voies), `items`, `flagged`, `known` (procédures : éléments, terrains signalés, terrains connus), `sources` (identifiants), `gesture` ; la ligne que la table de périmètre dérive déjà, rien de plus lu ;
  · QUATRE couches (`spaces` : les espaces ; `airways` : les voies et les points ; `procedures` : les départs, les arrivées et les approches ; `ground_vfr` : le sol et les cartes à vue) ; « parseur autonome ou repli » n'est pas une couche : c'est l'état `fallback` de chacune ;
  · CINQ états (`current` : à jour ; `redo` : à reprendre ; `not-done` : pas faites ; `fallback` : repli ; `none` : inexistantes), le plus défavorable l'emporte quand plusieurs sources se mêlent ;
  · une CAUSE par état (liste close) : `old-cycle`, `old-reader`, `partial` pour redo ; `never-read` pour not-done ; `no-reader` pour none ; l'identifiant de la source de repli (openaip, xplane, legacy…) pour fallback ; null pour current ;
  · le GESTE attendu de l'utilisateur (liste close : none, read-procedures, deposit-file, rebuild, tick-personal), seulement pour ce qui dépend de lui : une lecture en partie n'a AUCUN geste ;
  · `other` : un objet à part, SANS état : les obstacles, la grille MORA et les villes de la base de la zone, présents ou absents ;
  · `known` (lus / connus) : null tant qu'aucune source ne publie d'index.
Aucun texte traduit, aucun chemin, rien d'un fichier déposé. La dérivation est PURE (tools/scope_rows.py : une seule logique avec la table `python tools/scope_table.py`), la lecture est dans tools/scope_table.py. Bibliothèque standard seulement.
"""
import os
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)


KIND_FIELDS = ('state', 'held', 'sense', 'items', 'flagged', 'known', 'cycle', 'fallback', 'sources', 'gesture')      # lot 2 Périmètre : les champs FERMÉS d'une sorte (nombres, identifiants de source, états et gestes des listes closes) ; jamais un chemin ni un nom de fichier


def kinds_of(rows):
    """`kinds` d'une zone : l'état de chacune des sortes (`scope_rows.SORTS` : voies et points, SID, STAR, approches, cartes à vue, sol, puis celles à venir) tel que la table de périmètre le dérive, sans rien de plus lu : { sorte : { state, held, … gesture } }."""
    import scope_rows
    return {k: {f: r[f] for f in KIND_FIELDS if f in r} for k, r in rows.items() if k in scope_rows.SORTS and isinstance(r, dict)}


def scope(job, args, ctx):
    """Le verbe `base/scope` : les couches de chaque zone ; { ok: False, reason: 'unreadable' } si le calcul échoue (un fichier illisible, une erreur du module) : jamais une exception vers le lanceur."""
    try:
        import scope_rows
        import scope_table
        table = scope_table.build(ctx['data'])
    except Exception:  # noqa: BLE001
        return {'ok': False, 'reason': 'unreadable'}
    return {'ok': True, 'scope': {'layers': list(scope_rows.LAYERS), 'states': list(scope_rows.LAYER_STATES), 'causes': list(scope_rows.CAUSES), 'gestures': list(scope_rows.GESTURES), 'sorts': list(scope_rows.SORTS), 'kindStates': list(scope_rows.STATES)},
            'zones': {st['zone']: {'layers': st['layers'], 'kinds': kinds_of(st['rows']), 'other': st['other'], 'unreadable': st['unreadable']} for st in table['states']}}


def check(a):
    """Contrôle d'arguments (→ 400 si None) : aucun."""
    return {} if a == {} or a is None else None


VERBS = {('base', 'scope'): (scope, check)}
