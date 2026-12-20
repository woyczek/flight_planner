"""La réponse d'une QUESTION du lanceur rendue dans la réponse de son POST (19 déc. 2026).

RÈGLE (l'utilisateur, par l'ergonome : « Ne peut-on pas trouver un système pour récupérer les lots ? ») : quand la page la demande
(`answer: true`, le booléen strict, tools/launch.py), le POST regen/job d'un verbe de PARALLEL (une question, jamais un geste ni un
travail) attend la fin de la question, borné, et rend { ok, job, view } ; la page n'a plus à la relever (GET job?id). Au-delà de la
borne : l'identifiant seul, comme avant, et la page relève : c'est le repli. Le côté page est frame/lib/launcher.js (V3 Frame).

Hors de tools/regen_jobs.py, qui est à son plafond (cas I65) : ce fichier ne lit de Jobs que ses tables (reads, cur, lock) et sa vue."""
import threading
import time

import regen_jobs

# ANSWER_WAIT_S : la plus longue question relevée sur la boucle du pilote (ouverture d'un vol, fiche du terrain de départ, 19 déc. 2026)
# est base/charts `local`, 1 434 ms sous la charge de l'ouverture ; les autres sous 0,7 s (status 665, circuits 468, candidates 422,
# page 398). C'est aussi le plus long temps où un fil du lanceur est tenu par la connexion d'une question (ce poste seulement : la route
# refuse le réseau local).
# ANSWER_MAX : au plus trois réponses attendues à la fois ; le navigateur n'ouvre que six connexions par hôte, trois restent libres pour
# tout le reste de la page. La quatrième : l'identifiant seul.
ANSWER_WAIT_S = 1.5
ANSWER_MAX = 3
ANSWER_STEP_S = 0.005  # le pas de l'attente de la fin (5 ms : rien devant les 100 à 200 ms du relevé qu'elle remplace)

_MADE = threading.Lock()  # la création, une seule fois par Jobs, du compte des réponses attendues


def slots(jobs):
    """Le compte des réponses attendues en même temps sur ce Jobs (ANSWER_MAX au plus), créé à sa première question."""
    with _MADE:
        if not hasattr(jobs, 'answering'):
            jobs.answering = threading.BoundedSemaphore(ANSWER_MAX)
        return jobs.answering


def answer(jobs, res):
    """`res` est ce que Jobs.start a rendu ({ ok: True, job }). Pour une clé de PARALLEL seulement (à côté, _start_read, ou seule sur la
    place), attend sa fin au plus jobs.answer_wait_s (ANSWER_WAIT_S par défaut) et rend { ok, job, view } : `view` est EXACTEMENT ce que
    GET job?id rend (Jobs.view, qui compte ce suivi : la lecture n'est pas jugée abandonnée). Sinon (un travail, une question plus longue
    que la borne, ANSWER_MAX réponses déjà attendues) : `res` tel quel, et la page relève comme avant."""
    jid = res.get('job') if isinstance(res, dict) and res.get('ok') is True else None
    if not isinstance(jid, str):
        return res
    with jobs.lock:
        j = jobs.reads.get(jid) or (jobs.cur if jobs.cur is not None and jobs.cur.id == jid else None)
    if j is None or (j.data.get('set'), j.data.get('verb')) not in regen_jobs.PARALLEL:
        return res
    held = slots(jobs)
    if not held.acquire(blocking=False):
        return res
    try:
        end = time.monotonic() + getattr(jobs, 'answer_wait_s', ANSWER_WAIT_S)
        # `ended` : posé après le résultat, la vue est alors complète
        while (j.data['state'] == 'running' or not j.data.get('ended')) and time.monotonic() < end:
            time.sleep(ANSWER_STEP_S)
    finally:
        held.release()
    if j.data['state'] == 'running' or not j.data.get('ended'):
        return res
    v = jobs.view(jid)
    return {**res, 'view': v} if isinstance(v, dict) and v.get('id') == jid and v.get('state') not in (None, 'running') else res
