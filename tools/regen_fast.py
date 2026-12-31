"""La VOIE RAPIDE du lanceur : la lecture d'une carte que la page demande (20 déc. 2026).

RÈGLE (l'utilisateur, par l'ergonome : « il n'y a qu'un canal rapide disponible ; la relecture de tout·es quelque chose, c'est un canal
lourd ») : deux canaux, indépendants. Le canal LOURD est la place du lanceur (`Jobs.cur`) : la lecture de « tout » (base/charts-build sans
argument) y court, ne cède à rien, n'est arrêtée par rien. Le canal RAPIDE est ce fichier : la lecture de LA carte qu'on vient d'ouvrir ou
de « réessayer » (base/charts-build { kept: true, … }) n'attend plus la fin du canal lourd, ne le fait plus céder et ne tient plus la
place. Elle a ses places à elle, que le canal lourd ne prend jamais.

· PLACES = 2 lectures de carte à la fois ; au-delà, une file, dans l'ordre d'ARRIVÉE, un geste avant toute lecture de l'écran.
  UNE des deux places est GARDÉE aux gestes (l'ergonome, 22 déc. 2026 : « la cliquée ne fait jamais la queue derrière un auto ») : une lecture
  de l'écran ou du lanceur ne prend JAMAIS la dernière place libre (avec des lectures auto en attente, une seule tourne) ; un clic part aussitôt
  sur la place gardée ; un second geste attend une place et passe devant les lectures auto en attente. Le NOMBRE de lectures à la fois reste
  PLACES (la borne du bassin et de Sécurisation) : rien ne s'ajoute.
· Trois rangs : 0 un geste (clic, « Réessayer » : la page n'envoie jamais `auto`) ; 1 la lecture de la fiche d'un terrain
  (`args.auto: true`, le booléen strict contrôlé par tools/regen/base_charts.py check_build) ; 2 la file propre du lanceur
  (tools/chart_keep.py, `auto=True` de Jobs.start). L'indice ne peut que BAISSER le rang ; la classe « geste » n'est jamais posée par la page
  (G3) : c'est l'ABSENCE de l'indice, que le lanceur lit, jamais un champ que la page affirmerait.
· UNE lecture par carte à la fois, jamais deux en vol : la même demande (même `again`) arrivée pendant qu'elle attend la REPREND EN PLACE
  (le rang baisse seulement vers le geste, les arguments du geste) ; arrivée pendant qu'elle TOURNE, quel que soit son rang, elle la
  REJOINT (le même identifiant, aucune relecture : un clic sur une carte que la lecture auto est en train de lire n'attend pas la fin pour
  tout relire). Le clic qui rejoint une lecture auto hérite de ce que l'auto décide ; si elle échoue, la carte retombe sur « Réessayer »,
  et le geste SUIVANT, lui, oublie les échecs comme avant.
· Bornes : WAITING_MAX demandes en attente ; AUTO_MAX d'entre elles de rang > 0 ; au-delà : 409 `busy` tout de suite (la page d'un geste
  redemande, celle d'une lecture de l'écran ne répète pas).
· Une lecture de cette voie est une LECTURE de Jobs : son identifiant dans `Jobs.reads` (view, cancel, le balayage des lectures que plus
  personne ne suit), jamais `cur`, ni le fichier du dernier travail, ni le délai minimal.

Hors de tools/regen_jobs.py, qui est à son plafond (cas I65) : ce fichier ne lit de Jobs que ses tables (reads, held, lock) et `_keep_read` /
`_run_read`."""
import contextlib
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import low_priority  # noqa: E402

KEY = ('base', 'charts-build')
PLACES = 2  # les lectures de carte en même temps
WAITING_MAX = 12  # les demandes en attente, tous rangs
AUTO_MAX = 4  # dont celles de rang 1 ou 2
GESTURE_PLACES = 1  # les places gardées aux gestes : une lecture de rang 1 ou 2 ne prend jamais la dernière place libre (PLACES - GESTURE_PLACES au plus d'elles en même temps)
STEP_S = 0.25  # le pas où une demande en attente regarde si son tour est venu, si on l'a arrêtée, et donne signe de vie
GESTURE, SCREEN, LAUNCHER = 0, 1, 2

_MADE = threading.Lock()


def takes(key, a):
    """Vrai pour la lecture d'une carte (base/charts-build { kept: true … }) : la voie rapide la prend ; le reste (la lecture de tout, une question) suit son chemin."""
    return key == KEY and isinstance(a, dict) and a.get('kept') is True


def rank(a, auto):
    """Le rang de cette demande : 2 la file du lanceur (`auto` de Jobs.start), 1 la fiche d'un terrain (`args.auto` contrôlé), 0 un geste."""
    return LAUNCHER if auto is True else SCREEN if a.get('auto') is True else GESTURE


class Lane:
    """Les places de la voie rapide d'un Jobs."""

    def __init__(self, jobs):
        self.jobs = jobs
        self.cv = threading.Condition()
        self.waiting, self.running, self.seq = [], [], 0

    def _same(self, again, among):
        return next((e for e in among if e['again'] == again), None)

    def submit(self, key, fn, a, author, why, screen, auto):
        import regen_jobs
        jobs = self.jobs
        with jobs.lock:
            held = jobs.held
        if held:
            return {'ok': False, 'status': 409, 'reason': held, 'message': f'no job starts now ({held})'}
        r, again = rank(a, auto), a.get('again')
        with self.cv:
            wait = self._same(again, self.waiting)
            if wait is not None:      # la même carte attend : UNE lecture, reprise en place par le plus haut des deux rangs (et, pour un geste, son arrivée)
                if r < wait['rank']:
                    self.seq += 1
                    wait['rank'], wait['a'], wait['seq'] = r, a, self.seq      # il compte comme arrivé maintenant : derrière les gestes d'avant, devant les lectures de l'écran
                    wait['job'].data['args'] = a
                    self.cv.notify_all()
                return {'ok': True, 'job': wait['job'].id}
            run = self._same(again, self.running)
            if run is not None:      # la même carte se lit déjà, de quelque rang que ce soit : on REJOINT ce travail (le même identifiant, le verbe n'est pas rappelé), jamais deux lectures de la même carte en vol
                return {'ok': True, 'job': run['job'].id}
            if len(self.waiting) >= WAITING_MAX or r > GESTURE and sum(1 for e in self.waiting if e['rank'] > GESTURE) >= AUTO_MAX:
                return {'ok': False, 'status': 409, 'reason': 'busy', 'message': 'a job is already running', 'waiting': len(self.waiting), 'max_waiting': WAITING_MAX}
            job = regen_jobs.Job(*key, a, clean=lambda t: regen_jobs.clean_error(t, jobs.ctx), author=author, why=why, screen=screen)
            job.lane = True      # elle a ses places (PLACES, WAITING_MAX) : les questions de Jobs._start_read (MAX_READS) ne la comptent pas
            self.seq += 1
            e = {'job': job, 'fn': fn, 'a': a, 'rank': r, 'seq': self.seq, 'again': again}
            self.waiting.append(e)
        with jobs.lock:
            jobs._keep_read(job)
        job.thread = threading.Thread(target=self._go, args=(e,), daemon=True)
        job.thread.start()
        return {'ok': True, 'job': job.id}

    def _turn(self, e):
        """Sous le verrou de la voie : c'est le tour de e (une place libre, le premier de la file en rang puis en arrivée, parmi ceux dont la carte ne se lit pas déjà)."""
        if len(self.running) >= PLACES:
            return False
        reading = {x['again'] for x in self.running}
        first = next((w for w in sorted(self.waiting, key=lambda w: (w['rank'], w['seq'])) if w['again'] not in reading), None)
        if first is not e:
            return False
        return e['rank'] == GESTURE or len(self.running) < PLACES - GESTURE_PLACES      # une lecture auto ne prend jamais la place gardée aux gestes

    def _go(self, e):
        job = e['job']
        with self.cv:
            while not self._turn(e):
                if job.cancelled() or job.released:      # arrêtée en attente (l'écran est parti, un « Annuler ») : elle ne part jamais
                    self.waiting.remove(e)
                    job.data.update(state='cancelled', result={'ok': False, 'cancelled': True}, ended=int(time.time()))
                    job.drop()
                    self.cv.notify_all()
                    return
                job.seen = time.time()      # elle vit : le balayage ne la dit pas « ne répond plus »
                self.cv.wait(STEP_S)
            self.waiting.remove(e)
            self.running.append(e)
        with self.jobs.lock:
            self.jobs.chart_writes += 1      # la lecture d'une carte ÉCRIT (la carte lue) : compteur À PART, elle ne périme que les questions qui en dépendent (tools/read_join.py), jamais `base/cycle`
        try:
            with (low_priority.gesture() if e['rank'] == GESTURE else contextlib.nullcontext()):      # a gesture only (the clicked chart): its children one notch above the background, ONE at a time (tools/low_priority.py)
                self.jobs._run_read(job, e['fn'], e['a'])
            self._after(job)
        finally:
            with self.jobs.lock:
                self.jobs.chart_writes += 1      # et elle a fini
            with self.cv:
                self.running.remove(e)
                self.cv.notify_all()

    def _after(self, job):
        """Ce que la fin d'un travail de la place faisait (Jobs._run) et que cette lecture doit encore à la suite : son rang dans le journal des derniers résultats, la construction des points VFR des
        terrains dont une VAC vient d'arriver (SOG-0953, regen/vfr.after_job), le silence que la reprise exige. Jamais une exception : une commodité de fond."""
        jobs = self.jobs
        if job.released or job.data['state'] == 'running':
            return
        try:
            with jobs.lock:
                jobs.activity = jobs.clock()
            jobs._remember(job)
            jobs._follow_up(job)
            jobs._kick()
        except Exception:  # noqa: BLE001
            pass


def submit(jobs, key, fn, a, author, why, screen, auto):
    """Une lecture de carte dans la voie rapide de `jobs` (créée à la première) : { ok, job } | { ok: False, 409 … }."""
    with _MADE:
        if not hasattr(jobs, 'fast'):
            jobs.fast = Lane(jobs)
    return jobs.fast.submit(key, fn, a, author, why, screen, auto)
