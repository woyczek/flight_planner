"""Les ALERTES d'un tronçon (SOG-0787, l'ergonome : un constat a UNE phrase, la même partout).

`leg['alerts']` reste la liste des textes français du moteur (journaux, export). Pour celles qui disent une raison à code, `leg['alert_why']` garde, sous leur texte, le code et les valeurs MÊMES de la raison (la forme de
`violations`) : view.reason_of les rend au tronçon, et l'écran y compose la phrase qu'il compose pour la règle. Une alerte qui n'y est pas n'a pas de code : `other`, avec le texte du moteur."""


def add(leg, text, why=None):
    """Une alerte de plus ; `why` : la raison { code, values, … } qu'elle dit sur ce tronçon, ou rien."""
    leg.setdefault('alerts', []).append(text)
    if why and why.get('code'):
        leg.setdefault('alert_why', {})[text] = {'code': why['code'], 'values': why.get('values') or {}}


def known(texts, whys):
    """`alert_why` d'une liste NEUVE d'alertes : `whys` suit `texts` depuis le début (None pour une alerte sans code)."""
    return {t: {'code': w['code'], 'values': w['values']} for t, w in zip(texts, whys) if w}


def rule_of(issues, sheet, row):
    """La raison déjà dite de la règle RAD de cette feuille et de cette ligne (interdiction simple ou condition), la dernière d'abord ; None sinon."""
    return next((x for x in reversed(issues) if x.get('code') in ('rad_block', 'rad_rule') and x['values'].get('sheet') == sheet and x['values'].get('row') == row), None)
