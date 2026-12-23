"""Les modules d'essai du cadre V3 : des démonstrations (modules/hello, modules/keepdemo, modules/keepmap), listées par le cadre sur un poste de
développement seulement (frame/app.js, localStorage « sogFrame:dev »). Ils ne sont pas dans le catalogue publié : le site GitHub
Pages (tools/build_pages.py) et l'archive de livraison (tools/publish_dist.py) ne les emportent pas. Leurs fichiers restent dans
le dépôt. Le catalogue du cadre n'est pas lisible d'ici (la table des applis de frame/app.js n'est pas un texte lisible, voir
tools/csp_policy.py) : cette table fermée, écrite UNE fois, est celle que les deux constructeurs lisent."""
TRIAL_MODULES = ('hello', 'keepdemo', 'keepmap')


def is_trial(path):
    """Vrai pour un fichier d'un module d'essai (chemin relatif au dépôt, séparateur « / »)."""
    parts = path.split('/')
    return len(parts) > 2 and parts[0] == 'modules' and parts[1] in TRIAL_MODULES
