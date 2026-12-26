"""« Arrêter la suite » et les travaux : ce que le lanceur demande aux travaux avant de sortir, et ce qu'il dit à la page (décision de l'ergonome du 26 déc. 2026).

« Arrêtée » doit être vrai : après le geste, plus rien de la suite ne tourne sur le poste. UNE seule voie pour couper un travail : `jobs_view.cancel_all` (les travaux
propres sont coupés, les tardifs sont DEMANDÉS, les interdits restent), jamais un second code qui coupe. Ce module n'ajoute que l'ATTENTE bornée et la coupe finale :
  1. plus aucun départ (`held = 'stopping'` : tout verbe qui démarre reçoit 409, par les trois portes) ;
  2. `cancel_all` (une exception ne l'empêche pas : l'arrêt continue) ;
  3. attente des travaux « propres » qui finissent leur unité, des travaux « interdits » (une écriture sous bouclier va à son terme, jamais coupée au milieu) et des verrous
     qui tournent (la synchronisation) ; les « tardifs » (route/compute : le moteur ne reçoit aucun point d'arrêt, son résultat est jeté) ne sont pas attendus ;
  4. à l'échéance, ce qui tourne encore est libéré comme un arrêt non obéi (le mécanisme existant de Jobs : état « cancelled », coupe `guard`, motif `cancel-ignored`, journal du
     travail, état écrit : le démarrage suivant le dit) et les processus déclarés (Job.track) de tous les travaux sont arrêtés (sous Windows un enfant ne meurt pas avec son parent).
La BORNE n'est pas inventée : un travail a READ_GRACE_S (30 s) pour obéir à un arrêt demandé (au-delà, le lanceur le libère lui-même, Jobs._sweep) et une écriture sous bouclier
est attendue YIELD_SHIELD_WAIT_S (20 s) au plus (Jobs, la cession) : 30 + 20 = 50 s (le cas K3213 compare ces deux constantes à celles de regen_jobs). Limite connue, DITE : la
synchronisation de data/ (git, jusqu'à 1800 s) n'a pas de durée bornée par ce code ; passé la borne elle n'est ni coupée ni attendue, son processus git n'est pas déclaré à Jobs.
Bibliothèque standard seulement."""
import time

import jobs_view

BOUND_S = 50      # READ_GRACE_S (30) + YIELD_SHIELD_WAIT_S (20) de tools/regen_jobs.py
STEP_S = 0.25      # le pas de l'attente


def listing(jobs):
    """Ce que la liste des travaux dit de ce qui tourne ; sans travaux du tout (aucun n'a jamais démarré), seulement les verrous."""
    if jobs is None:
        return {'place': None, 'side': None, 'reads': [], 'locks': jobs_view._locks()}
    return jobs_view.listing(jobs)


def running(snap):
    """Les travaux en cours de la liste : [{ id, set, verb, age, stop, effect, also, cause }] (la classe d'arrêt et la conséquence : des CODES de la liste fermée de jobs_view)."""
    rows = [e for e in (snap['place'], snap['side'], *snap['reads']) if e]
    return [{k: e.get(k, '') for k in ('id', 'set', 'verb', 'age', 'stop', 'effect', 'also', 'cause')} for e in rows]


def view(jobs):
    """Ce que le GET /__setup/stop dit des travaux : { jobs: [{ set, verb, age, stop, effect, also, cause }], locks: [{ kind, cause }] } (jamais un identifiant, un argument ou un chemin)."""
    snap = listing(jobs)
    return {'jobs': [{k: v for k, v in e.items() if k != 'id'} for e in running(snap)],
            'locks': [{'kind': lk['kind'], 'cause': lk['cause']} for lk in snap['locks'] if lk['state'] == 'running']}


def waiting(jobs):
    """Combien de choses l'arrêt attend : les travaux qui ne sont pas « tardifs » et les verrous qui tournent."""
    snap = listing(jobs)
    return len([e for e in running(snap) if e['stop'] != 'late']) + len([lk for lk in snap['locks'] if lk['state'] == 'running'])


def settle(jobs, deadline, sleep=time.sleep, clock=time.monotonic):
    """Plus de départ, `cancel_all`, l'attente jusqu'à `deadline` (l'horloge `clock`), puis la coupe finale. Rend { cut: n travaux libérés à l'échéance }.
    Aucune exception ne sort : un échec d'une étape ne prive jamais des suivantes."""
    if jobs is not None:
        try:
            with jobs.lock:
                jobs.held = 'stopping'
        except Exception:
            pass
        try:
            jobs_view.cancel_all(jobs)
        except Exception:
            pass
    try:
        while clock() < deadline and waiting(jobs):
            sleep(STEP_S)
    except Exception:
        pass
    return {'cut': release(jobs)}


def release(jobs):
    """La coupe finale : ce qui tourne encore est libéré comme un arrêt non obéi (Jobs._mark_released : guard, cancel-ignored, état écrit) avec une ligne au journal du travail ;
    les processus déclarés de TOUS les travaux sont arrêtés. Rend le nombre de travaux libérés. Aucune exception ne sort."""
    if jobs is None:
        return 0
    n, procs = 0, []
    try:
        with jobs.lock:
            for j in [jobs.cur, jobs.side, *jobs.reads.values()]:
                if j is None:
                    continue
                if j.data['state'] == 'running' and not j.released:
                    j.log('cancelled: the launcher stops')
                    procs += jobs._mark_released(j, jobs.vitals(j)['silent'], 'cancel-ignored')
                    n += 1
                else:
                    procs += list(j.procs)
            jobs._save()
        jobs._kill(procs)
    except Exception:
        pass
    return n
