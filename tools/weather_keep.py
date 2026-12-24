"""Le synoptique monde (GFS) À LA DEMANDE (l'utilisateur, 24 déc. 2026 : « Météo à la demande, au plus toutes les 6h » ; SOG-0525 tombe) : le lanceur ne lit JAMAIS la NOAA de lui-même — ni au démarrage, ni page fermée, ni à la parution d'une édition, ni sur une minuterie.

Une lecture ne part que pour un consommateur RÉEL : l'écran Météo au premier plan (la page dit seulement « j'en ai besoin » : `POST /__setup/weather/demand`, sans argument, sans corps) ou le geste « Construire » du pilote. Le lanceur décide et borne SEUL :
  · une copie du poste de moins de 6 h sert : AUCUNE requête (`fresh`) ;
  · sinon UNE prise (`started`), au plus UNE édition (un run de GFS) par période de 6 h (TAKE ; data/local/weather_auto.json, take_at et take_run, écrits au départ RÉEL, geste compris, redémarrages compris, jamais remis à zéro) ; une reprise de la MÊME édition (après un échec ou un redémarrage) n'est pas une prise : elle ne relit que les échéances qui manquent (SOG-0429) ;
  · un refus par la borne n'est pas un échec (`waiting`) : aucune requête, pas d'attente qui double, une comparaison locale ;
  · un plancher de 30 min entre deux départs, doublé après chaque échec (3 h au plus) ; un lanceur occupé (409) répond `busy` ; SOG_NO_WEATHER_AUTO=1 (ou un lanceur sans accès à la NOAA : tools/net_guard.py) répond `refused` ;
  · le geste du pilote ne part que s'il existe une édition plus récente que la copie (`due`), sinon aucune requête ; son départ réel COMPTE (`note_start`) ; il ne remet jamais le compteur à zéro.
Rien n'est lu ici hors de data/ ; la lecture de la NOAA reste celle du travail weather/world (tools/regen/weather.py), qui contrôle ce qu'il écrit. `decide`, `demand`, `note_start` et `note_end` sont purs ou sans fil (essais, tests/v3/cases/aerodb.py K407, K2680, K3069)."""
import json
import os
import time

FLOOR = 1800                 # secondes entre deux départs automatiques, au moins
BACKOFF_MAX = 3 * 3600       # l'attente après des échecs répétés ne dépasse pas cela
AVAILABLE = 4 * 3600 + 1800  # un run de GFS (heure nominale) est publié en entier à peu près 4 h 30 plus tard
RUN = 21600                  # un run toutes les six heures
TAKE = 6 * 3600              # au plus une édition prise par période de 6 h (le mot de l'utilisateur) : un départ vers une édition nouvelle attend autant après la précédente
STATE = ('local', 'weather_auto.json')    # data/local/ : jamais servi, jamais synchronisé
PUBLISHED = ('weather', 'world', 'index.json')
ENV_OFF = 'SOG_NO_WEATHER_AUTO'


def enabled(env=None):
    """Le gardien est-il permis ? (SOG_NO_WEATHER_AUTO=1 l'arrête)"""
    env = os.environ if env is None else env
    return str(env.get(ENV_OFF, '')).strip().lower() not in ('1', 'true', 'yes', 'on')


def _int(v, lo=0, hi=4102444800):
    return v if isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi else None


def _plain(path):
    """Un dossier d'état absent ou un VRAI dossier : ni lien, ni jonction, ni point d'analyse (data/local est un dossier du poste : rien ne s'y lit ni ne s'y écrit à travers un lien, comme pour le dossier gardé de tools/regen/weather.py)."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return not os.path.islink(path) and not (hasattr(os.path, 'isjunction') and os.path.isjunction(path)) and not getattr(st, 'st_file_attributes', 0) & 0x400 and os.path.isdir(path)


def load(data):
    """L'état gardé { last_start, fails, reason?, inflight? } ; un fichier absent, illisible ou d'une autre forme : l'état vide (rien n'est cru sans contrôle)."""
    if not _plain(os.path.join(str(data), STATE[0])):
        return {}
    try:
        with open(os.path.join(str(data), *STATE), encoding='utf-8') as f:
            r = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(r, dict):
        return {}
    out = {}
    if _int(r.get('last_start')):
        out['last_start'] = r['last_start']
    for key in ('take_at', 'take_run'):
        if _int(r.get(key)):
            out[key] = r[key]
    if _int(r.get('fails'), 0, 1000) is not None:
        out['fails'] = r['fails']
    if isinstance(r.get('reason'), str) and len(r['reason']) <= 30 and r['reason'].replace('-', '').replace('_', '').isalnum():
        out['reason'] = r['reason']
    if isinstance(r.get('inflight'), bool):
        out['inflight'] = r['inflight']
    return out


def save(data, st):
    """Écrit l'état (d'un coup) ; jamais d'erreur : le gardien ne doit pas tomber pour un disque plein."""
    path = os.path.join(str(data), *STATE)
    if not _plain(os.path.dirname(path)):
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(st, f)
        os.replace(tmp, path)
    except OSError:
        pass


def published_run(data):
    """Le run (secondes) de la publication du poste (data/weather/world/index.json, lu comme une entrée non fiable), ou None."""
    try:
        with open(os.path.join(str(data), *PUBLISHED), encoding='utf-8') as f:
            r = json.load(f).get('run')
    except (OSError, ValueError, AttributeError):
        return None
    return _int(r)


def expected_run(now):
    """Le run que la NOAA a publié à `now` : le dernier dont l'heure est passée depuis AVAILABLE."""
    return (now - AVAILABLE) // RUN * RUN


def wait_after(fails):
    """L'attente entre deux départs : le plancher, doublé à chaque échec, BACKOFF_MAX au plus."""
    return min(FLOOR << min(max(fails, 0), 8), BACKOFF_MAX)


def decide(now, pub_run, st):
    """{ go, due, at } à `now` (s) : `due` (la publication est plus ancienne que le run attendu, ou absente), `go` (due et l'attente est passée), `at` (l'heure de la prochaine tentative : celle où l'attente finit si due, sinon celle du prochain run publié)."""
    st = st or {}
    last = _int(st.get('last_start'), 0) or 0
    last = min(last, now)      # une horloge qui a reculé ne repousse pas la tentative hors d'atteinte
    ready = last + wait_after(_int(st.get('fails'), 0, 1000) or 0) if last else now
    take_at = min(_int(st.get('take_at'), 0) or 0, now)
    if take_at and _int(st.get('take_run'), 0) != expected_run(now):      # une édition NOUVELLE : pas avant 6 h après la prise d'avant (une reprise de la même n'attend pas cela)
        ready = max(ready, take_at + TAKE)
    due = pub_run is None or pub_run < expected_run(now)
    nxt = expected_run(now) + RUN + AVAILABLE
    at = max(ready, now) if due else max(nxt, ready)
    return {'go': due and now >= ready, 'due': due, 'at': at}


def published_built(data):
    """L'heure (secondes) où la copie du poste a été construite (`built` de data/weather/world/index.json, lu comme une entrée non fiable), ou None."""
    try:
        with open(os.path.join(str(data), *PUBLISHED), encoding='utf-8') as f:
            r = json.load(f).get('built')
    except (OSError, ValueError, AttributeError):
        return None
    return _int(r)


def due(now, pub_run):
    """Existe-t-il une édition plus récente que la copie (à `now`, d'après l'horloge de la NOAA : un run toutes les six heures) ? Sans copie, oui."""
    return pub_run is None or pub_run < expected_run(now)


def note_start(data, now):
    """Un départ RÉEL vers la NOAA (le geste ou une demande) : l'heure est écrite AVANT de lire, la borne de 6 h compte l'édition visée ; une reprise de la même garde l'heure de sa prise. Jamais d'erreur."""
    st = load(data)
    if st.get('inflight'):
        st['reason'] = 'interrupted'      # une lecture coupée par un arrêt du lanceur : un échec qui le dit, l'attente ne grandit pas (ce n'est pas la NOAA qui a refusé), le plancher tient
    st.update(last_start=now, inflight=True)
    if st.get('take_run') != expected_run(now):      # une prise : l'édition visée change
        st.update(take_at=now, take_run=expected_run(now))
    save(data, st)


def note_end(data, result, now, pub_run):
    """Le travail est fini : l'état dit l'échec ou la réussite. Arrêté par un geste : pas un échec. Une lecture qui ne ramène pas le run attendu compte comme un échec (la NOAA n'a pas fini de publier)."""
    st = load(data)
    r = result if isinstance(result, dict) else {}
    st['inflight'] = False
    if r.get('reason') == 'cancelled':
        st['reason'] = 'cancelled'
        save(data, st)
        return
    reason = r.get('reason') if isinstance(r.get('reason'), str) else ('' if r.get('ok') else 'failed')
    reason = reason[:30] if reason and reason.replace('-', '').replace('_', '').isalnum() else ('' if r.get('ok') else 'failed')
    if pub_run is not None and pub_run >= expected_run(now):      # ce que dit la publication, pas le seul résultat du travail : une lecture manuelle entre-temps compte
        st.pop('reason', None)
        st['fails'] = 0
    else:
        st['fails'] = min(st.get('fails', 0) + 1, 1000)
        st['reason'] = reason or 'lag'
    save(data, st)


def demand(start, data, now=None, built=None, published=None, trial=False):
    """La demande d'un écran qui MONTRE la météo du monde : { ok: True, state, at? } avec state dans fresh | started | waiting | busy | refused (des mots fermés : ni adresse, ni hôte, ni texte d'exception).
    `start(set, verb, args, auto=True)` lance un travail (Jobs.start) ; `built`, `published` et `now` sont des crochets d'essai. Aucune requête ici : la lecture est celle du travail lancé."""
    if trial or not enabled():      # `trial` : le lanceur tourne sur une COPIE d'essai (--data), posé par main() et jamais par la page : aucune requête vers la NOAA depuis un essai ni un rejeu
        return {'ok': True, 'state': 'refused'}
    now = int(time.time()) if now is None else now
    b = published_built(data) if built is None else built()
    if b is not None and now - b < TAKE:
        return {'ok': True, 'state': 'fresh'}      # une copie de moins de 6 h sert : aucune requête
    d = decide(now, published_run(data) if published is None else published(), load(data))
    if not d['go']:
        return {'ok': True, 'state': 'waiting', 'at': d['at']}      # la borne (6 h, plancher, attente après échec) : une comparaison locale, pas un échec
    try:
        r = start('weather', 'world', {'action': 'build'}, auto=True)      # auto : cède la place à tout geste du pilote (Jobs._yield_auto)
    except Exception:
        return {'ok': True, 'state': 'refused'}
    if isinstance(r, dict) and r.get('ok'):
        return {'ok': True, 'state': 'started'}
    if isinstance(r, dict) and r.get('status') == 409:
        return {'ok': True, 'state': 'busy'}      # le lanceur fait autre chose : pas une tentative
    if isinstance(r, dict) and r.get('status') == 429 and isinstance(r.get('wait'), int) and 0 < r['wait'] <= 86400:
        return {'ok': True, 'state': 'waiting', 'at': now + r['wait']}      # le délai du lanceur (MIN_GAP) : la borne aussi
    return {'ok': True, 'state': 'refused'}
