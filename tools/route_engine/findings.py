"""Les CODES des constats que le moteur dit en français (SOG-0788 : un constat a UNE phrase, composée par l'écran dans les quatre langues).

`text` reste la phrase française du moteur (journaux, rapport, recherche) ; `code` et `values` disent le même fait sans phrase. Les noms et leurs valeurs : frame/aerodb/INTEGRATION.md, « The codes of the findings of the
route check ». Fonctions pures, bibliothèque standard seulement."""


class Refused(ValueError):
    """Un refus de la lecture d'un point, avec le code et les valeurs de sa règle ; `str()` reste la phrase du moteur."""

    def __init__(self, text, code=None, **values):
        super().__init__(text)
        self.code = code
        self.values = values


def args(error):
    """Les arguments `code` et valeurs d'un refus, pour `issue` du moteur ; {} pour un ValueError sans code."""
    if isinstance(error, Refused) and error.code:
        return dict(error.values, code=error.code)
    return {}


def rnav(required, edge, via, start, end):
    """SOG-0788 : le refus « sans RNAV » d'un tronçon, en DEUX faits : la voie EST RNAV (`rnav_required`) ou rien ne dit qu'elle se suit sans RNAV (`rnav_unproven`) ; `kind` : ce que le tronçon est (airway, procedure, free_route,
    direct)."""
    kind = {'SID': 'procedure', 'STAR': 'procedure', 'APPROACH_LINK': 'procedure', 'FRA': 'free_route'}.get(edge.get('kind'), 'direct' if edge['route'] == 'DCT' else 'airway')
    return {'code': 'rnav_required' if required else 'rnav_unproven', 'via': via, 'from': start, 'to': end, 'kind': kind}


def coverage(fra_loaded, direction):
    """« Ce que le contrôle ne couvre pas » : chaque entrée porte son `code` (et `values`), à côté du nom et de la phrase française du rapport ; `direction` : l'entrée structurée du sens des voies (déjà codée), à sa place."""
    return [dict(code='coverage_free_route', values={'listed': bool(fra_loaded)}, name='FRA : géométrie et NPZ',
                 reason='Points FRA, rôles E/X/I/A/D, niveaux numériques et horaires simples utilisés. Volumes des FRA, NPZ et règles complexes non fournis par la liste de points : les liaisons sont des candidates à contrôler.'
                 if fra_loaded else 'Aucune liste FRA ne couvre cette date. Les DCT ne sont pas des autorisations FRA.'),
            *direction,
            dict(code='coverage_speed_limits', values={}, name='Vitesses limites', reason='Limites de vitesse absentes des fichiers airways ; vitesse sol saisie utilisée pour le profil.'),
            dict(code='coverage_rad', values={}, name='RAD complet',
                 reason='Le vol entier, SID/STAR développées comprises, est le périmètre du contrôle. Seules les formes de conditions explicitement prises en charge sont décidées. Conditions complexes, doublons ambigus, '
                 'plafonnements conditionnels et géométrie des espaces restent à interpréter.'),
            dict(code='coverage_procedures', values={}, name='Procédures et environnement',
                 reason='SID/STAR complètes sélectionnées depuis AeroDB, selon la piste. Tracé entre points codés, sans modèle de virage ni certification ARINC. Approche finale, IAS, parité, QNH, vent, performances, relief, NOTAM '
                 'et activations EAUP/EUUP non évalués.')]


LIMITATION = 'Précontrôle de simulation, jamais une validation IFPS. Les mentions RAD sont des pistes à examiner, pas des infractions établies.'
LIMITATION_CODE = 'simulation_check'
