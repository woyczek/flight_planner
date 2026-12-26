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
est attendue YIELD_SHIELD_WAIT_S (20 s) au plus (Jobs, la cession) : 30 + 20 = 50 s (le cas K3213 compare ces deux constantes à celles de regen_jobs).
LA SYNCHRONISATION (décision de l'ergonome du 26 déc., relue par Sécurisation) : le lanceur ne laisse JAMAIS un enfant derrière lui. Pendant une synchronisation, plus aucune commande git ne part
(data_sync.STOPPING : le passage s'interrompt entre deux commandes, l'état laissé est celui d'une panne que `settle` reprend au passage suivant), la commande en cours finit (son propre délai :
data_sync.TIMEOUT, 120 s ; le clone, data_sync.CLONE_TIMEOUT, 1800 s), puis le lanceur sort : la borne de CETTE attente est celle de la commande en cours (sync_bound : ce qui lui reste de son délai, plus celui d'une commande de plus, `merge --abort`), pas 50 s, et jamais plus de SYNC_BOUND_S ; elle n'est jamais coupée à 50 s
(un verrou d'index périmé bloquerait toutes les synchronisations suivantes). Les autres verrous qui tournent ne sont attendus que BOUND_S.
Bibliothèque standard seulement."""
import threading
import time

import data_sync
import jobs_view

BOUND_S = 50      # READ_GRACE_S (30) + YIELD_SHIELD_WAIT_S (20) de tools/regen_jobs.py
SYNC_BOUND_S = data_sync.CLONE_TIMEOUT + data_sync.TIMEOUT      # le plafond : un clone en cours (1800 s) puis une commande de plus (120 s)
STEP_S = 0.25      # le pas de l'attente
CALL_S = 2      # le temps donné à un appel qui prend le verrou des travaux : un fil qui le tient sans fin ne bloque ni la coupe finale ni la sortie (Sécurisation, R3)


def bounded(fn, secs=None, default=None):
    """Le résultat de fn(), ou `default` si elle ne rend pas la main en `secs` secondes (fil à part : un verrou tenu sans fin ne bloque pas l'arrêt) ; une exception rend `default`."""
    box = []
    secs = CALL_S if secs is None else secs

    def run():
        try:
            box.append(fn())
        except Exception:
            pass
    t = threading.Thread(target=run, daemon=True, name='suite-stop-call')
    t.start()
    t.join(secs)
    return box[0] if box else default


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
    """Combien de choses l'arrêt attend à la borne des travaux : les travaux qui ne sont pas « tardifs » et les verrous qui tournent."""
    snap = listing(jobs)
    return len([e for e in running(snap) if e['stop'] != 'late']) + len([lk for lk in snap['locks'] if lk['state'] == 'running'])


def sync_running():
    """Vrai si une synchronisation (le verrou « sync » : data/, une mise à jour de la suite) tourne, ou si une commande git déclarée vit hors verrou (clone du premier lancement, `git lfs pull`) : sa commande git en cours est attendue (sync_bound), pas coupée."""
    try:
        return any(lk['kind'] == 'sync' and lk['state'] == 'running' for lk in jobs_view._locks()) or data_sync.left() > 0      # le verrou, OU une commande git déclarée (le clone du premier lancement, `git lfs pull` : hors verrou)
    except Exception:
        return False


def sync_bound():
    """Combien de secondes l'arrêt attend une synchronisation : ce qui reste de son délai à la commande git en cours (120 s au plus pour une commande ordinaire, 1800 s pour un clone seulement),
    plus celui d'une commande de plus (`merge --abort` : la seule qui part encore) ; jamais plus de SYNC_BOUND_S. C'est le chiffre du repère et de la page d'attente : jamais « 1800 s » pour tout."""
    return min(SYNC_BOUND_S, data_sync.left() + data_sync.TIMEOUT)


def alive():
    """Secondes qui restent à la commande git déclarée la plus lente qui tourne (data_sync.left) ; 0 : aucune."""
    try:
        return data_sync.left()
    except Exception:
        return 0


def hold(jobs):
    """Le tout premier geste de l'arrêt : plus aucun départ (held = 'stopping', lu par les trois portes de Jobs) et plus aucune commande git dans un passage de synchronisation
    (data_sync.STOPPING). Reposé à chaque pas de l'attente : « Mettre à jour » rend `held` à '' en finissant (Jobs.release) et ne doit pas rouvrir les départs (Sécurisation, R2)."""
    data_sync.STOPPING.set()
    if jobs is not None and getattr(jobs, 'held', 'stopping') != 'stopping':
        ok = jobs.lock.acquire(timeout=CALL_S)
        try:
            jobs.held = 'stopping'
        finally:
            if ok:
                jobs.lock.release()


def settle(jobs, deadline, lock_deadline=None, sleep=time.sleep, clock=time.monotonic, ceiling=None):
    """Plus de départ, `cancel_all`, l'attente jusqu'à `deadline` des travaux et des verrous, la coupe finale des travaux, puis (s'il tourne encore) l'attente de la synchronisation jusqu'à
    `lock_deadline` (l'horloge `clock`). Rend { cut: n travaux libérés à l'échéance }. Aucune exception ne sort, aucun appel ne bloque sans fin : un échec d'une étape ne prive jamais des suivantes."""
    hold(jobs)
    if jobs is not None:
        bounded(lambda: jobs_view.cancel_all(jobs))
    try:
        while clock() < deadline and bounded(lambda: waiting(jobs), default=1):
            hold(jobs)
            sleep(STEP_S)
    except Exception:
        pass
    cut = release(jobs)
    try:
        while lock_deadline is not None and sync_running() and (clock() < lock_deadline or (ceiling is not None and clock() < ceiling and alive() > 0)):      # le verrou « sync » : jusqu'à l'estimation, puis tant qu'une commande git déclarée vit, jusqu'au plafond
            hold(jobs)
            sleep(STEP_S)
    except Exception:
        pass
    return {'cut': cut}


def release(jobs):
    """La coupe finale : ce qui tourne encore est libéré comme un arrêt non obéi (Jobs._mark_released : guard, cancel-ignored, état écrit) avec une ligne au journal du travail ;
    les processus déclarés de TOUS les travaux sont arrêtés (même si le verrou des travaux est tenu sans fin : alors sans lui). Rend le nombre de travaux libérés. Aucune exception ne sort."""
    if jobs is None:
        return 0
    n, procs = 0, []
    got = jobs.lock.acquire(timeout=CALL_S)
    try:
        for j in [jobs.cur, jobs.side, *list(jobs.reads.values())]:
            if j is None:
                continue
            if got and j.data['state'] == 'running' and not j.released:
                j.log('cancelled: the launcher stops')
                procs += jobs._mark_released(j, jobs.vitals(j)['silent'], 'cancel-ignored')
                n += 1
            else:
                procs += list(j.procs)
        if got:
            jobs._save()
    except Exception:
        pass
    finally:
        if got:
            jobs.lock.release()
    try:
        jobs._kill(procs)
    except Exception:
        pass
    return n
