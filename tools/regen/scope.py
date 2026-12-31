"""Le verbe « base/scope » du lanceur : le PÉRIMÈTRE DES CARTES par zone, à la demande (SOG-0754, contrat de l'ergonome du 30 nov. 2026). L'écran de Données le demande au premier choix de « Périmètre » et le garde pour la session ;
`base/coverage` (K540) reste ce qu'il était (1,3 s, 36 Ko : il est appelé à l'ouverture de l'écran).

`base/scope` {} ou { zones: [identifiants connus, 1 à 60] } (lecture seule, rien n'est écrit, aucun réseau ; avec `zones`, seules ces zones sont calculées et rendues : environ 0,3 s pour une, contre 3 s pour toutes) → { ok, scope: { layers, states, causes, gestures, sorts, kindStates }, zones: { <zone>: { layers: { spaces, airways, procedures, ground_vfr : { state, cause, sources, reader, cycle, read, known, gesture } }, kinds: { <sorte> : { state, held, … gesture } }, other: { obstacles, mora, cities } } } } :
  · `kinds` (lot 2 Périmètre) : l'état PAR SORTE de ce poste (`sorts` : airways = voies et points, sid, star, approach, vfr, ground ; les sortes à venir s'y ajoutent) : `state` de `kindStates` (read, partial, reader-idle, none), `held` (voies : tronçons ; procédures : terrains qui en détiennent ; vfr, ground : terrains ; airspace, prd : espaces d'une source officielle), `sorts` (airspace et prd : les comptes par sorte, clés fermées), `sense`, `cycle`, `fallback` (voies), `items`, `flagged`, `known` (procédures : éléments, terrains signalés, terrains connus), `partialBy` (`station` | `reader`, seulement pour `partial`), `sources` (identifiants), `gesture` ; `fallback` (voies : `xplane` | `xplane-frozen` ; airspace, prd : `openaip` | `xplane`) ; la ligne que la table de périmètre dérive déjà, rien de plus lu ;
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


KIND_FIELDS = ('state', 'held', 'sense', 'items', 'flagged', 'known', 'sorts', 'cycle', 'fallback', 'partialBy', 'sources', 'gesture')      # lot 2 Périmètre : les champs FERMÉS d'une sorte (nombres, identifiants de source, états et gestes des listes closes) ; jamais un chemin ni un nom de fichier


def kinds_of(rows, layers=None):
    """`kinds` d'une zone : l'état de chacune des sortes (`scope_rows.SORTS` : voies et points, SID, STAR, approches, cartes à vue, sol, puis celles à venir) tel que la table de périmètre le dérive, sans rien de plus lu : { sorte : { state, held, … gesture } }.
    Deux faits dérivés des mêmes lignes : `partialBy` (seulement pour `partial`) dit D'OÙ vient le partiel — `station` : un geste de l'utilisateur peut le régler (la ligne a un geste : un fichier à fournir, une case à cocher, une reconstruction), `reader` : le lecteur ne lit qu'une partie (les procédures
    marquées par la lecture elle-même : page non lue, doute, indicateur partiel ; ou une voie sans geste) ; `fallback` des voies : l'identifiant FERMÉ du repli (`xplane`, `xplane-frozen` : l'ancien jeu entier figé) que la couche des voies retient quand il n'y a pas de lecteur officiel, sinon celui de la ligne."""
    import scope_rows
    out = {}
    for k, r in rows.items():
        if k not in scope_rows.SORTS or not isinstance(r, dict):
            continue
        row = {f: r[f] for f in KIND_FIELDS if f in r}
        if r.get('state') == 'partial':
            row['partialBy'] = 'reader' if k in ('sid', 'star', 'approach') or r.get('gesture') in (None, 'none') else 'station'
        layer = (layers or {}).get('airways') if k == 'airways' else None
        if isinstance(layer, dict) and layer.get('state') == 'fallback' and isinstance(layer.get('cause'), str):
            row['fallback'] = layer['cause']
        out[k] = row
    return out


def scope(job, args, ctx):
    """Le verbe `base/scope` : les couches de chaque zone ; { ok: False, reason: 'unreadable' } si le calcul échoue (un fichier illisible, une erreur du module) : jamais une exception vers le lanceur."""
    try:
        import scope_rows
        import scope_table
        table = scope_table.build(ctx['data'], zones=set((args or {}).get('zones') or ()) or None, today=ctx.get('today'), now=ctx.get('now'))
    except Exception:  # noqa: BLE001
        return {'ok': False, 'reason': 'unreadable'}
    return {'ok': True, 'scope': {'layers': list(scope_rows.LAYERS), 'states': list(scope_rows.LAYER_STATES), 'causes': list(scope_rows.CAUSES), 'newer': list(scope_rows.NEWER), 'gestures': list(scope_rows.GESTURES), 'sorts': list(scope_rows.SORTS), 'kindStates': list(scope_rows.STATES)},
            'zones': {st['zone']: {'layers': st['layers'], 'kinds': kinds_of(st['rows'], st['layers']), 'other': st['other'], 'unreadable': st['unreadable']} for st in table['states']}}


def check(a):
    """Contrôle d'arguments (→ 400 si None) : aucun, ou { zones: [identifiants connus, 1 à 60] } et rien d'autre (la même liste close que `base/status`) : seules ces zones sont calculées et rendues."""
    if a == {} or a is None:
        return {}
    if not isinstance(a, dict) or set(a) != {'zones'}:
        return None
    from regen import base_state
    c = base_state.check_status({'zones': a['zones']})
    return {'zones': c['zones']} if c else None


VERBS = {('base', 'scope'): (scope, check)}
