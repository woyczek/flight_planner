"""La coche « Je certifie utiliser les données pour mon usage personnel », tenue PAR LE LANCEUR (SOG-0238, 11 novembre 2026).

Jusqu'ici la coche vivait dans le cache de la page (cache/data/personal.json) et chaque appel la déclarait (`personal: true`) : n'importe quel code de page pouvait la passer. Le lanceur la tient maintenant lui-même, dans
data/local/personal_use.json { certified: bool, at: 'AAAA-MM-JJThh:mm:ssZ', migrated?: true } : data/local/ n'est servi à personne (hidden()), jamais synchronisé ni commité ; SEUL le lanceur l'écrit, par la route
POST /__setup/personal (ce poste seulement) quand l'utilisateur coche ou décoche. Un verbe qui lit des données sous licence personnelle (proc/lnm) lit CE fichier et ignore ce que la page dit.
Limite dite : un script de la MÊME origine peut aussi appeler la route d'écriture ; le gain est contre l'oubli et le code de page qui déclare à la place de l'utilisateur, pas contre un script hostile de la page.
`migrated: true` : la coche déjà posée dans le cache de la page, reportée UNE fois à l'ouverture de Données (le geste de l'utilisateur, daté) ; ensuite seul un clic l'écrit. Bibliothèque standard seulement."""
import json
import os
import re
import time

FILE = ('local', 'personal_use.json')
# SOG-0883 : les sources que la certification couvre (leurs identifiants du catalogue) : forme fermée, bornée
SOURCE_ID = re.compile(r'[a-z0-9_-]{1,40}')
SOURCES_MAX = 60


def sources_of(v):
    """La liste d'identifiants lue ou reçue : sans doublon, de la forme permise, bornée ; None si ce n'est pas une liste (un fichier d'avant : toutes les sources, comme avant)."""
    if not isinstance(v, list):
        return None
    out = []
    for x in v:
        if isinstance(x, str) and SOURCE_ID.fullmatch(x) and x not in out:
            out.append(x)
    return out[:SOURCES_MAX]


def path(data):
    return os.path.join(data, *FILE)


def read(data):
    """{ certified: bool, at: str | None, migrated?: True } ; { certified: False, at: None } sans fichier ou avec un fichier illisible (jamais une erreur : sans coche réelle, rien n'est lu)."""
    try:
        with open(path(data), encoding='utf-8') as f:
            v = json.load(f)
    except (OSError, ValueError):
        return {'certified': False, 'at': None}
    if not isinstance(v, dict) or v.get('certified') is not True:
        return {'certified': False, 'at': v.get('at') if isinstance(v, dict) and isinstance(v.get('at'), str) else None}
    srcs = sources_of(v.get('sources'))
    return {'certified': True, 'at': v.get('at') if isinstance(v.get('at'), str) else None, **({'migrated': True} if v.get('migrated') is True else {}), **({'sources': srcs} if srcs is not None else {})}


def certified(data):
    return read(data)['certified']


def guard(args, data):
    """SOG-0772 (la garde, la forme de Sécurisation) : `personal = []` tant que la coche du LANCEUR n'est pas posée, à l'ENTRÉE des quatre verbes base/status, base/fetch, base/update et base/build. La liste `personal` que la page envoie n'est qu'une DEMANDE : sans la coche (data/local/personal_use.json), aucune source sous licence personnelle n'est lue ni construite, par aucune voie (un autre script de la page, un geste de l'EAD) ; le reste retombe sur les raisons existantes (source non lue, coche non cochée). Rend `args` tel quel quand la coche est posée ou qu'aucune source n'est demandée."""
    if isinstance(args, dict) and args.get('personal') and not (data and certified(data)):      # sans dossier de données, rien n'est certifié
        return {**args, 'personal': []}
    # SOG-0883 : une certification qui dit les sources qu'elle couvre ne laisse partir que celles-là (une source ajoutée après elle attend le geste de l'utilisateur) ; un fichier d'avant (sans liste) couvre tout, comme avant
    if isinstance(args, dict) and isinstance(args.get('personal'), list) and data and certified(data):
        covered = read(data).get('sources')
        if covered is not None:
            return {**args, 'personal': [x for x in args['personal'] if x in covered]}
    return args


def exists(data):
    return os.path.isfile(path(data))


def check(body):
    """Le corps de POST /__setup/personal, STRICT : { certified: booléen } ou, pour le report unique du cache de la page, { certified: true, migrated: true } ; autre chose : None (400)."""
    if not isinstance(body, dict) or not isinstance(body.get('certified'), bool):
        return None
    extra = set(body) - {'certified'}
    if extra == {'sources'}:      # SOG-0883 : { certified, sources: [identifiants] } ; la liste n'a de sens que cochée, bornée, de la forme permise
        srcs = sources_of(body['sources'])
        if srcs is None or (not body['certified'] and srcs) or (isinstance(body['sources'], list) and len(body['sources']) > SOURCES_MAX):
            return None
        return {'certified': body['certified'], 'migrated': False, 'sources': srcs}
    if not extra:
        return {'certified': body['certified'], 'migrated': False}
    if extra == {'migrated'} and body['migrated'] is True and body['certified'] is True:
        return {'certified': True, 'migrated': True}
    return None


def write(data, certified, migrated=False, now=None, sources=None):
    """Écrit d'un coup (data/local/personal_use.json) ; rend l'état écrit. Un report (migrated) n'est accepté que si le fichier n'existe pas encore : sinon rend None, rien n'est écrit."""
    if migrated and exists(data):
        return None
    at = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now if now is not None else time.time()))
    rec = {'certified': bool(certified), 'at': at, **({'migrated': True} if migrated else {}), **({'sources': sources_of(sources) or []} if certified and sources is not None else {})}
    p = path(data)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    os.replace(p + '.tmp', p)
    return rec
