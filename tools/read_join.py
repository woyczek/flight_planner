"""Joindre les lectures d'une MÊME question (31 déc. 2026) : ce qui décide si une demande en rejoint une en cours, et comment une lecture périmée laisse la place à UNE suivante.

Avant : une lecture ne rejoignait la même question que si AUCUNE écriture n'avait commencé ni fini depuis son départ (`Jobs.writes`) ; la lecture de chaque carte (la voie rapide, tools/regen_fast.py) comptait pour deux,
si bien qu'après une mise à jour des lecteurs (les cartes relues à la chaîne) plus rien ne se joignait : huit demandes de `base/cycle` donnaient six lectures neuves et deux refus 409 (l'utilisateur : « relever le cycle » 7 fois).

Règles :
  · une lecture de CARTE (`Jobs.chart_writes`, compteur à part) ne périme que les questions dont la réponse peut en dépendre : toutes, sauf la liste fermée CHART_BLIND (ce qu'elles lisent n'est jamais écrit par une lecture de carte : Téléchargements, le dossier des bases, l'index des procédures, le journal des derniers résultats, la configuration) ;
  · une vraie écriture (`Jobs.writes`) les périme toutes ; la lecture périmée finit pour ceux qui l'avaient, et UNE lecture suivante est partie (elle attend la fin de la précédente, puis prend son compteur à SON départ : jamais l'état d'avant) ; toute demande arrivée pendant qu'elle attend ou qu'elle tourne sans écriture depuis la REJOINT : au plus UNE en cours et UNE suivante par question ;
  · fichier PUR de décision : il ne lit de Jobs que ses tables (reads, writes, chart_writes, lock)."""
import time

# les questions qui ne lisent RIEN qu'une lecture de carte écrive (relu dans tools/regen/base_cycle.py : les noms de Téléchargements, sia/base, proc/<cycle>/index.json, weather/world, sia/vfr/index.json, local/last_results.json)
CHART_BLIND = frozenset({('base', 'cycle'), ('base', 'last'), ('base', 'hosts'), ('base', 'ead-plan'), ('aircraft', 'registry'), ('aircraft', 'status')})
STEP_S = 0.05


def epoch(jobs, key):
    """Le compteur des écritures qui concernent CETTE question (sous le verrou de Jobs)."""
    return jobs.writes + (0 if key in CHART_BLIND else jobs.chart_writes)


def _running(jobs, key, a):
    return [r for r in jobs.reads.values() if not r.lane and not r.released and r.cancel_at is None and r.data['state'] == 'running' and (r.data['set'], r.data['verb']) == key and r.data['args'] == a]


def same(jobs, key, a):
    """La lecture que cette demande rejoint (sous le verrou) : celle qui attend son tour (elle partira après toute écriture déjà faite) ou qui tourne sans écriture depuis son départ ; None sinon."""
    now = epoch(jobs, key)
    return next((r for r in _running(jobs, key, a) if r.waiting or r.epoch == now), None)


def stale(jobs, key, a):
    """La lecture périmée de cette question que la nouvelle doit attendre (sous le verrou) : la plus récente, ou None."""
    return max(_running(jobs, key, a), key=lambda r: r.data['started'], default=None)


def run(jobs, job, fn, a):
    """Le fil d'une lecture : attend la fin de la périmée qu'elle suit (jamais deux lectures de la même question en vol), prend alors son compteur, puis lit."""
    prev = job.after
    while prev is not None and prev.data['state'] == 'running' and not prev.released and not (prev.thread is not None and not prev.thread.is_alive()):
        time.sleep(STEP_S)
    with jobs.lock:
        job.epoch, job.waiting, job.after = epoch(jobs, (job.data['set'], job.data['verb'])), False, None
    jobs._run_read(job, fn, a)
