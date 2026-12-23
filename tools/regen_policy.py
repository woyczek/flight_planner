"""La politique de la reprise d'OFFICE du lanceur : qui peut partir sans geste du pilote, qui cède, comment on reprend (tools/regen_jobs.py).

Déplacée telle quelle hors de tools/regen_jobs.py (dette du plafond de 1 500 lignes, I65 ; 20 déc. 2026) : AUTO_OK (la liste FERMÉE des travaux qu'une page peut marquer
`auto: true`), auto_allowed (le jugement sur les arguments NORMALISÉS), les bornes et les silences de la reprise (RESUME_*), la file d'après un travail (FOLLOW_UP, DOWNLOADS) et ce
qui se garde d'un lancement à l'autre (PERSIST_QUEUE). tools/regen_jobs.py les importe sous leurs noms : rien ne change pour lui ni pour ses cas.
Le verbe `proc/eaip-fetch` y juge sa forme par tools/regen_auto.py ; ses limites, au départ (Jobs.start)."""
import regen_auto

# SOG-0841 (lot 2) : deux travaux que la PAGE lance sans geste du pilote (ground/fetch après la lecture des procédures d'un terrain, base/update de la zone `nat` à l'ouverture d'un écran) tiennent la place seule : un geste du pilote
# était refusé 409 « occupé ». La page peut les marquer `auto: true` (corps du POST de regen/job SEULEMENT, et seulement le booléen `true`) : ils CÈDENT alors la place à un geste (_yield_auto) et sont repris seuls (Jobs.resume_tick).
# La liste est FERMÉE et jugée sur les arguments NORMALISÉS (après check et la garde de l'usage personnel), jamais sur le JSON brut ; le drapeau ne rend préemptible que SON travail et n'est jamais recopié (ni dans les arguments, ni dans
# la vue d'un autre travail, ni dans le journal) ; sur tout autre verbe, un dry, une autre zone ou un non-booléen il est ignoré en silence : un travail ordinaire, jamais cédé.
AUTO_OK = {('ground', 'fetch'), ('base', 'update'), ('base', 'charts-build'), ('vfr', 'build'), ('proc', 'eaip-fetch'), ('route', 'rad-take')}
ARRIVALS_MAX = 800      # SOG-0953 : les terrains d'un vfr/build lancé après l'arrivée de cartes : tous ceux qui sont arrivés, un seul travail et un seul commit (regen/vfr.py ARRIVALS_MAX = MAX_ICAOS)
AUTO_NAT = {'zones': ['nat'], 'personal': [], 'fetch': True}


def auto_allowed(key, a):
    """Vrai si ce verbe, avec ces arguments NORMALISÉS, peut être lancé `auto` : ground/fetch (pas à blanc), ou base/update de la zone nat seule, sans source personnelle, avec téléchargement."""
    if not isinstance(a, dict):
        return False
    if key == ('ground', 'fetch'):
        return a.get('dry') is False
    if key == ('base', 'update'):
        return a == AUTO_NAT or regen_auto.country_form(a)      # la zone nat seule, ou UN pays (24 déc. 2026, le pays dont le vol a besoin : sans EAD ni source personnelle ; ses limites sont jugées par regen_auto.claim)
    if key == ('vfr', 'build'):      # SOG-0953 : jamais la construction du cache ENTIER sans geste : seulement la forme { cycle, icaos } (des codes, 10 au plus), même si la page pose `auto: true`
        icaos = a.get('icaos')
        return isinstance(icaos, list) and 0 < len(icaos) <= ARRIVALS_MAX
    if key == ('proc', 'eaip-fetch'):
        return regen_auto.allowed(a)      # 20 déc. : la forme seule ; les limites (un terrain du SIA, une fois par cycle…) sont jugées par regen_auto.claim, qui REFUSE
    if key == ('route', 'rad-take'):
        return regen_auto.rad_allowed(a)      # 23 déc. : la forme seule ; les faits du vol (VFR, niveau, États, cycles, classeur tenu) sont jugés par le verbe, avant le réseau (regen_auto.claim_early)
    if key == ('base', 'charts-build'):
        return a == {}      # SOG-0929 : sans argument (pas la forme { kept: true } d'une carte gardée, qui ne lit aucune carte d'un paquet)
    return False


RESUME_MAX = 8                 # demandes cédées gardées en file (la plus ancienne s'en va, dite « gaveUp »)
RESUME_TRIES = 5               # cessions supportées par une demande ; la sixième : abandon
RESUME_TTL_S = 900             # horloge monotone : une demande cédée il y a plus de quinze minutes n'est plus reprise
RESUME_QUIET_S = {('ground', 'fetch'): 10.0, ('base', 'update'): 3.0, ('base', 'charts-build'): 5.0, ('proc', 'eaip-fetch'): 5.0}      # silence exigé après le dernier départ ou la dernière fin de travail : une rafale de gestes n'est pas interrompue de nouveau ; ground/fetch : 10 s (Overpass, Sécurisation)
# Pourquoi 3 s, 5 s et 10 s (SOG-0929, demande de l'ergonome) : la fenêtre de silence doit dépasser le temps que met la PAGE à enchaîner ses gestes, sinon la reprise part entre deux étapes d'une chaîne et est cédée aussitôt. Ce temps est celui du suivi de la page :
# un travail suivi par une seconde (launcher.js, `poll = 1000`), l'étape suivante part dans la seconde ou les deux qui suivent la fin. base/update (la zone nat, courte, sans réseau lourd) : 3 s. ground/fetch : 10 s, la politesse envers Overpass (OVERPASS_GAP_S, Sécurisation).
# base/charts-build : 5 s, parce que sa reprise coûte (le point de reprise relu, des enfants lancés) et qu'une cession à chaque étape d'une chaîne la ferait recommencer pour rien ; 5 s font plus de deux relevés de la page. C'est une MARGE sur ce relevé d'une seconde, pas une mesure.
# SOG-0929 (lot 4, l'utilisateur : « il faut que ça tourne en tâche de fond, et on revient quand c'est fini ») : la lecture des cartes (base/charts-build, 654 cartes de France, plus d'une heure) n'est plus la fin de « Procédures · Construire » : la construction finit, dite finie ;
# le lanceur met LUI-MÊME la lecture en file (FOLLOW_UP : le résultat de proc/build porte `chartsNext: true`), elle part seule quand la place est libre, CÈDE à tout geste du pilote et est reprise seule, comme les travaux de SOG-0841 (AUCUN second mécanisme).
# Ses bornes de reprise sont les siennes : une lecture d'une heure cédée par une chaîne de travaux épuiserait RESUME_TRIES (5) et RESUME_TTL_S (15 min), faits pour ground/fetch. (cessions, durée en secondes, horloge monotone)
RESUME_BOUNDS = {('base', 'charts-build'): (60, 12 * 3600), ('proc', 'eaip-fetch'): (5, 1800), ('base', 'update'): (8, 3600)}      # base/update d'office : la zone nat (courte) et UN pays (téléchargement puis construction : des minutes, recommencés à chaque cession) : huit cessions, une heure
# SOG-0941 (2) : un « Télécharger » qui pose une carte nouvelle met aussi la lecture en file (les verbes ne disent `chartsNext` que dans ce cas)
DOWNLOADS = (('proc', 'fetch'), ('proc', 'eaip-fetch'), ('vfr', 'fetch'))
FOLLOW_UP = {k: ('base', 'charts-build') for k in (('proc', 'build'), *DOWNLOADS)}      # le travail qui finit → le travail de fond mis en file après lui (liste FERMÉE ; seulement si son résultat porte `chartsNext: true`)
PERSIST_QUEUE = {('base', 'charts-build')}      # les entrées de la file que le lanceur garde d'un lancement à l'autre (tools/.regen_last.json, `pending`) : fermé pendant la lecture, il la reprend à la relance ; les cartes lues sont gardées par le verbe (rien n'est relu)
