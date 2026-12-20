"""La lecture d'OFFICE des procédures du SIA à l'ouverture d'une fiche (20 déc. 2026).

RÈGLE (l'utilisateur : « Oui, ainsi que ses procédures » ; l'ergonome ; Sécurisation, grille de la fiche VAC / procédures) : le verbe
`proc/eaip-fetch` — celui-là SEUL, jamais `proc/ead-fetch`, jamais un autre — peut partir `auto` (le booléen strict `auto: true` du corps
du POST regen/job, tools/launch.py). C'est le mécanisme de reprise de SOG-0841 : il cède à tout geste, est remis en file, reprend seul
(Jobs._yield_auto, resume_tick) ; il ne passe JAMAIS par les deux places de geste de la voie rapide des cartes (tools/regen_fast.py).

Les LIMITES sont tenues ici, côté lanceur, jamais par la page : un terrain du SIA seulement, une demande par terrain et par cycle, un
seul terrain à la fois, un échec rejoué une fois par session du lanceur, au plus AUTO_LIMIT départs par session, tout en mémoire
(regen/proc.py auto_claim : juge ET marque « en cours » en une étape, sous un verrou).
Un jugement qui REFUSE refuse le POST (409, le mot fermé `auto-refused` ou `auto-limit`) : une demande `auto` n'est JAMAIS rétrogradée en
geste, car ce serait une lecture du réseau que le pilote n'a pas demandée.

Hors de tools/regen_jobs.py, qui est à son plafond (cas I65)."""

KEY = ('proc', 'eaip-fetch')
CLOSED = ('auto-limit', 'auto-refused')      # les mots du refus d'office : jamais passagers (le plafond ne change plus, un terrain lu reste lu) ; la reprise (Jobs.resume_tick) JETTE l'entrée, elle n'affame pas les autres


def allowed(a):
    """Vrai pour la forme des arguments (le seul terrain demandé) : le jugement des limites est celui de claim, jamais un « faux » silencieux qui rétrograderait la demande en geste."""
    return isinstance(a, dict) and isinstance(a.get('icao'), str)


def claim(jobs, key, a, page_auto, resume):
    """Sous le verrou de Jobs.start, juste avant le départ : None (rien à refuser : un autre verbe, ou la lecture est prise et marquée « en cours ») ou la réponse REFUSÉE de la demande `auto`."""
    if key != KEY or not (page_auto is True or resume) or not allowed(a):
        return None
    import importlib
    why = importlib.import_module('regen.proc').auto_claim(jobs.ctx.get('data'), a['icao'])
    return None if why is None else {'ok': False, 'status': 409, 'reason': why, 'message': f'automatic read refused ({why})'}
