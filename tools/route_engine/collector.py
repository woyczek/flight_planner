"""Le ramasse-miettes des cycles pendant les calculs de route (plan.compute) : en pause le temps d'un calcul, et son passage fait APRÈS la
réponse, quand le moteur est au repos, au lieu de dans la réponse elle-même.

Le calcul ne fait pas de cycles, mais il garde d'une retouche à la suivante des graphes de centaines de milliers d'objets. Remis en marche
à la fin du calcul, le ramasse-miettes les parcourait aussitôt, avant que la réponse ne parte, à chaque demande et à chaque niveau d'une
série de niveaux (route/levels). Le passage est fait LATER_S plus tard, par un fil à part, quand le verrou des calculs est libre ; il trouve
ce que trouvait celui d'avant.
"""
import gc
import threading

LATER_S = 2.0      # le pilote lit la route qu'il vient de demander : le passage, une fraction de seconde, tombe pendant cette lecture
MAX_PENDING = 2_000_000      # la borne de mémoire : au-delà de ces objets suivis en attente, le passage est fait tout de suite, dans la
# réponse, comme avant ; une retouche d'un vol long en laisse moins


class Collector:
    """Le ramasse-miettes vu par les calculs de route. `paused` est vrai quand c'est un calcul qui l'a mis en pause : lui seul le remet en
    marche ; mis en pause par quelqu'un d'autre, il le reste. Un seul passage attend à la fois."""

    def __init__(self, lock, later_s=LATER_S):
        self.lock = lock      # le verrou des calculs (plan.SOLVER_LOCK) : le passage le prend sans attendre (un fil qui ne part pas : sans lui)
        self.later_s = later_s
        self.paused = False
        self.timer = None
        self.guard = threading.Lock()      # garde `paused` et `timer`, lus par le fil du calcul et par celui du passage

    def pause(self):
        """Au début d'un calcul : le ramasse-miettes en pause s'il tournait. Un passage en attente est annulé : la fin de ce calcul le
        reprogramme."""
        with self.guard:
            if self.timer is not None:
                self.timer.cancel()
                self.timer = None
            if gc.isenabled():
                gc.disable()
                self.paused = True

    def resume_later(self):
        """À la fin d'un calcul, réponse ou erreur : le passage dû est programmé `later_s` plus tard, ou fait tout de suite au-delà de
        MAX_PENDING objets en attente. Rien si ce n'est pas un calcul qui a mis le ramasse-miettes en pause."""
        with self.guard:
            if not self.paused or self.timer is not None:
                return
            if gc.get_count()[0] > MAX_PENDING:
                self._collect()
                return
            self._schedule()

    def _schedule(self):
        """Le passage programmé `later_s` plus tard (sous `guard`), par un fil qui ne retient pas la fin du lanceur. Un fil qui ne peut pas
        partir (RuntimeError, sous une pression de mémoire ou de fils) : le passage est fait tout de suite ; l'erreur ne remplace jamais
        la réponse du calcul et ne laisse aucun passage promis sans fil."""
        timer = threading.Timer(self.later_s, self.run)
        timer.daemon = True
        try:
            timer.start()
        except RuntimeError:
            self.timer = None
            self._collect()
            return
        self.timer = timer

    def run(self):
        """Le passage programmé, si le verrou des calculs est libre ; sinon il est reprogrammé (un calcul qui commence l'annule, et sa fin
        le reprogramme) : le ramasse-miettes n'est jamais laissé en pause sans un passage qui l'attend."""
        if not self.lock.acquire(blocking=False):
            with self.guard:
                self.timer = None
                if self.paused:
                    self._schedule()
            return
        try:
            with self.guard:
                if self.timer is not None and self.timer is not threading.current_thread():
                    self.timer.cancel()      # appelé hors de son fil (un essai) : le passage programmé n'a plus lieu d'être
                self.timer = None
                if not self.paused:
                    return
                self._collect()
        finally:
            self.lock.release()

    def _collect(self):
        """Le passage (sous `guard`). La génération est celle que le ramasse-miettes aurait choisie seul : la 1 quand son compte a
        atteint son seuil, sinon la 0 ; la 2 reste à son propre déclenchement, comme avant. Puis il est remis en marche."""
        counts, limits = gc.get_count(), gc.get_threshold()
        gc.collect(1 if counts[1] + 1 >= limits[1] else 0)
        gc.enable()
        self.paused = False
