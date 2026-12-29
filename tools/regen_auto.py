"""La lecture d'OFFICE des procédures du SIA à l'ouverture d'une fiche (20 déc. 2026).

RÈGLE (l'utilisateur : « Oui, ainsi que ses procédures » ; l'ergonome ; Sécurisation, grille de la fiche VAC / procédures) : le verbe
`proc/eaip-fetch` — celui-là SEUL, jamais `proc/ead-fetch`, jamais un autre — peut partir `auto` (le booléen strict `auto: true` du corps
du POST regen/job, tools/launch.py). C'est le mécanisme de reprise de SOG-0841 : il cède à tout geste, est remis en file, reprend seul
(Jobs._yield_auto, resume_tick) ; il ne passe JAMAIS par les deux places de geste de la voie rapide des cartes (tools/regen_fast.py).

Les LIMITES sont tenues ici, côté lanceur, jamais par la page : un terrain du SIA seulement, une demande par terrain et par cycle, un
seul terrain à la fois, un échec rejoué une fois par session du lanceur, au plus AUTO_LIMIT départs par session, tout en mémoire
(regen/proc.py auto_claim : juge ET marque « en cours » en une étape, sous un verrou).
Un jugement qui REFUSE refuse le POST (409, un mot fermé de CLOSED : `auto-running`, `auto-nothing`, `auto-gave-up`, `auto-invalid`, `auto-limit`, une cause chacun) : une demande `auto` n'est JAMAIS rétrogradée en
geste, car ce serait une lecture du réseau que le pilote n'a pas demandée.

Le pays dont le vol a besoin (24 déc. 2026) : `base/update` d'UN pays (`country_form`) part `auto` de la même façon, mais seulement avec `slices` (les tranches que le vol lit, regen/slices.py) : il cède à tout geste (_yield_auto), est remis en file, et ses arrêts sont dits par la MÊME mémoire (regen/proc.py country_claim, clé (pays, tranche, cycle)) avec les mêmes mots fermés, plus `manual` ; le plafond de requêtes par site et par tranche y est jugé aussi.

Hors de tools/regen_jobs.py, qui est à son plafond (cas I65)."""

import re

KEY = ('proc', 'eaip-fetch')
AUTO_WORDS = ('auto-gave-up', 'auto-invalid', 'auto-limit', 'auto-nothing', 'auto-running')      # UNE cause chacun : un travail d'office tourne déjà ; rien à prendre (tout est pris pour ce cycle) ; abandon d'office (deux échecs, ou deux arrêts par un geste) ; demande non admise ou catalogue illisible ; le plafond de requêtes de la session
CLOSED = AUTO_WORDS + ('manual', 'not-personal')      # les mots du refus d'office : jamais passagers (le plafond ne change plus, un terrain lu reste lu, un paquet posé à la main le reste) ; la reprise (Jobs.resume_tick) JETTE l'entrée, elle n'affame pas les autres


def allowed(a):
    """Vrai pour la forme des arguments (le seul terrain demandé) : le jugement des limites est celui de claim, jamais un « faux » silencieux qui rétrograderait la demande en geste."""
    return isinstance(a, dict) and isinstance(a.get('icao'), str)


def country_form(a):
    """Vrai pour la forme EXACTE de la mise à jour d'office d'UN pays (base/update, arguments normalisés) : une zone de deux lettres minuscules (un pays : jamais `nat`, jamais une zone sans code de pays), sans source personnelle, avec téléchargement, SANS l'EAD (`ead: false` : aucun hôte à compte n'est contacté d'office), et avec `slices` : les TRANCHES que le vol lit (regen/slices.py), jamais le pays entier. Tout autre forme est un travail ordinaire, jamais cédé : un `auto`
    sur un pays sans `slices` est REFUSÉ par claim."""
    import importlib
    z = a.get('zones') if isinstance(a, dict) else None
    s = a.get('slices') if isinstance(a, dict) else None
    return (isinstance(z, list) and len(z) == 1 and isinstance(z[0], str) and re.fullmatch(r'[a-z]{2}', z[0]) is not None and z[0] != 'nat'
            and isinstance(s, list) and importlib.import_module('regen.slices').normalize(s) == s
            and a == {'zones': z, 'personal': [], 'fetch': True, 'ead': False, 'slices': s})


def claim(jobs, key, a, page_auto, resume):
    """Sous le verrou de Jobs.start, juste avant le départ : None (rien à refuser : un autre verbe, ou la lecture est prise et marquée « en cours ») ou la réponse REFUSÉE de la demande `auto`."""
    if not (page_auto is True or resume):
        return None
    import importlib
    if key == ('base', 'update') and country_form(a):      # le pays dont le vol a besoin (24 déc. 2026) : la MÊME mémoire des arrêts d'office que les procédures (regen/proc.py), les mêmes mots fermés
        why = importlib.import_module('regen.proc').country_claim(jobs.ctx.get('data'), a['zones'][0], a['slices'])
    elif key == ('base', 'update') and page_auto is True and not resume and not importlib.import_module('regen_policy').auto_allowed(key, a):      # `auto` sur une mise à jour qui n'est ni la zone nat ni les tranches d'UN pays : refusée, jamais rétrogradée en geste (un pays entier d'office, c'est ce que le lot interdit)
        why = 'auto-invalid'
    elif key == KEY and allowed(a):
        why = importlib.import_module('regen.proc').auto_claim(jobs.ctx.get('data'), a['icao'])
    else:
        return None
    return None if why is None else {'ok': False, 'status': 409, 'reason': why, 'message': f'automatic read refused ({why})'}
