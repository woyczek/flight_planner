"""La forme de la réponse que l'écran de Carburant attend de `route/compute` (SOG-0081, demande de Features SOG du 10 nov. 2026) : le plan du moteur (plan.py) rangé en alternatives, segments et remarques.

Appel : `launcher.job('regen/job', { set: 'route', verb: 'compute', args })` avec `args.action` = `compute` (Calculer A → B) ou `check` (Contrôler), communs { adep, adest, fl, rwyDep?, rwyArr?, date? } (FL en centaines de pieds),
compute : `via: [identifiants]` (passages imposés, dans l'ordre), check : `route: '<texte saisi>'` tel quel. `to_request` traduit ces arguments en la demande fermée du moteur (plan.check_request).
Réponse : { ok, alternatives: [alt], segments: [seg], issues: [{ level: 'error' | 'review', text, kind? }], rad, fra, report } ;
  alt = { id, name, route, distanceNm, fl, profile: [{ nm, ft }], sid: { id, name, runway } | null, star: idem, faults, segments: [seg] } — jusqu'à 3 pour compute, une seule (la route saisie) pour check ;
  seg = { from, to, via, state: 'ok' | 'error', reasons: [{ kind: 'RAD' | 'FRA' | 'direction' | 'floor' | 'ceiling' | 'altitude' | 'continuity', text, code, values, ruleId?, deltaFt? }] } ; `code` et `values` (SOG-0787) : ceux de la raison dans `violations`, `other` et {} sans code ;
  `profile_changes` (SOG-0401) : [{ point, end_point, from_ft, to_ft, via, kind: 'ceiling' | 'release' | 'profile', reason, limit: { via, from, to, ft } | null }] — les changements de palier que le profil vertical impose en croisière à la route de tête (au plus 60 ; `profile_changes_total` dit le total) ; [] pour une route dans ses bandes.
  `route` de chaque alternative (SOG-0401, retouche j) : le texte de la route ; celui d'une route de la RECHERCHE porte les changements de palier de `profile_changes`, un groupe « POINT/Fnnn » (le nouveau niveau en centaines de pieds) sur le point où chacun COMMENCE ; sans changement, le texte d'avant.
  `segments` du niveau supérieur = ceux de la première alternative (la proposée, ou la route saisie). Le texte des motifs est celui du moteur ; le genre est reconnu d'après lui (rien n'est inventé : un motif inconnu est « altitude »).
"""
import math
import re

from .rules_reading import RULES_READING      # SOG-0771 : le numéro de lecture des règles RAD/FRA, dit dans `rad.reading`

ACTIONS = ('compute', 'check')
EXTRA = ('proposals', 'sections', 'radius', 'speed_kt', 'terminal_speed_kt', 'climb_fpm', 'descent_fpm', 'allow_levels', 'use_procedures', 'enable_fra', 'level_strategy', 'alternative_levels', 'alternatives', 'alternatives_budget', 'objective', 'traffic', 'require_fra', 'unable_rnav', 'fra_preference', 'aircraft', 'fuel_climb', 'fuel_cruise', 'fuel_descent')
MAX_PROFILE = 200
DEFAULT_FL = 180                                                         # le défaut du moteur (engine.plan : request.get('fl', 180))


def to_request(args):
    """Les arguments de l'écran → la demande du moteur ; ValueError si ce n'est pas la forme de l'écran."""
    known = {'action', 'adep', 'adest', 'fl', 'rwyDep', 'rwyArr', 'date', 'via', 'route', 'raw'} | set(EXTRA)
    if set(args) - known:
        raise ValueError('champ inconnu : ' + sorted(set(args) - known)[0])
    action = args.get('action')
    if action not in ACTIONS:
        raise ValueError('action : compute ou check')
    req = {'dep': args.get('adep', ''), 'arr': args.get('adest', ''), 'fl': DEFAULT_FL if args.get('fl') is None else args['fl'], 'fl_basis': 'default' if args.get('fl') is None else 'request', 'use_procedures': True}      # SOG-0389 : `fl_basis` dit d'où vient le niveau (la réponse le rend dans `sections.fl_basis`)      # fl absent (ou null) : le niveau par défaut du moteur, dit ici plutôt que deviné plus bas
    for src, dst in (('rwyDep', 'dep_runway'), ('rwyArr', 'arr_runway'), ('date', 'date')):
        if args.get(src):
            req[dst] = args[src]
    for k in EXTRA:
        if k in args:
            req[k] = args[k]
    if action == 'compute':
        req.update(mode='calculate', via=args.get('via', []))
        if args.get('route'):
            raise ValueError('compute : via, pas route')
    else:
        if not isinstance(args.get('route'), str) or not args['route'].strip():
            raise ValueError('check : route')
        req.update(mode='validate', route=args['route'], alternatives=bool(args.get('alternatives', False)))
    return req


def reason_of(text, why=None):
    """Un motif d'un segment (texte du moteur) → { kind, text, code, values, ruleId?, deltaFt? }. `why` (SOG-0787) : le code et les valeurs MÊMES de la raison dite à `violations` (leg_alerts), l'écran en compose la même phrase ; sans code : `other`, valeurs vides."""
    r = {'text': text, 'code': (why or {}).get('code') or 'other', 'values': dict((why or {}).get('values') or {})}
    m = re.search(r'Interdiction RAD (\S+)', text)
    delta = re.search(r'écart (\d+(?:\.\d+)?) ft', text)
    if m:
        r.update(kind='RAD', ruleId=m.group(1))
    elif 'sous le plancher' in text:
        r['kind'] = 'floor'
    elif 'au-dessus du plafond' in text:
        r['kind'] = 'ceiling'
    elif re.search(r'FRA', text):
        r['kind'] = 'FRA'
    elif re.search(r'[Ss]ens interdit|contre-sens', text):
        r['kind'] = 'direction'
    elif re.search(r'[Cc]ontinuité', text):
        r['kind'] = 'continuity'
    else:
        r['kind'] = 'altitude'
    if delta:
        r['deltaFt'] = round(float(delta.group(1)))
    return r


def segment(leg):
    reasons, said = [], []
    for r in (reason_of(t, (leg.get('alert_why') or {}).get(t)) for t in dict.fromkeys(leg.get('alerts') or [])):
        if r['code'] == 'other' or (r['code'], r['values']) not in said:      # SOG-0787 : un constat a UNE phrase : deux alertes d'une même raison (interdiction RAD et sa condition) n'en font qu'une, la première
            reasons.append(r)
            said.append((r['code'], r['values']))
    return {'from': leg['start']['id'], 'to': leg['end']['id'], 'via': leg['via'], 'state': 'error' if reasons or leg.get('compatible') is False else 'ok', 'reasons': reasons,
            **({'control': leg['control'], 'layer': leg['layer'], 'controlReason': leg['control_reason']} if leg.get('control') else {}),       # SOG-0161 : controlled | incomplete | fallback | error, la couche (SID, LOW, HIGH, FRA, STAR), pourquoi
            **({'nat': {**leg['nat'], **({'link': leg['nat_link']} if leg.get('nat_link') else {})}} if leg.get('nat') else {}),
            **({'verify': True} if leg.get('verify') else {})}       # α7 : un tronçon lu des seules pages HTML du SIA, pas encore recoupé       # SOG-0263 : { track, direction, from, to, stale, issued } ; link: entry | exit pour un raccord DCT de la couche


def nat_of(segs):
    """Le résumé NAT d'une alternative (SOG-0263) : { tracks: ['A'], issued: 'JJ/MM' | None, stale: bool } d'après les tronçons des tracks ; None sans track."""
    used = [s['nat'] for s in segs if s.get('nat') and not s.get('nat_link') and (s['via'].startswith('NAT') or s['nat'].get('out_of_window') or s['nat'].get('partial'))]
    if not used:
        return None
    return {'tracks': list(dict.fromkeys(n.get('letter') or n['track'] for n in used)), 'issued': next((n['issued'] for n in used if n.get('issued')), None), 'stale': any(n['stale'] for n in used)}


def issue_kind(text):
    if text.startswith(('Routes NAT', 'Raccord NAT', 'Route NAT')):
        return 'NAT'
    return reason_of(text)['kind'] if re.search(r'[Ss]ens interdit|[Cc]ontinuité|RAD|plancher|plafond|FRA', text) else None


def failure_values(p):
    """Les valeurs du code d'un calcul qui échoue : celles du refus (SOG-0788) ; « aucune route à ce niveau » dit aussi `level_free` (un passage imposé n'est sur aucune voie : un autre niveau ne change rien, l'écran a deux phrases)."""
    values = dict(p.get('error_values') or {})
    if p.get('error_code') in ('no_route_at_level', 'below-airways'):      # O3 : « sous les voies » dit aussi `level_free` (faux : un autre niveau change la réponse)
        values['level_free'] = bool(p.get('level_free'))
    return values


def level_of(text):
    return 'error' if text == 'ERREUR' else 'review'


def procedure(plan_result, kind):
    for p in plan_result.get('procedures_used') or []:
        if f'.{kind}.' in str(p.get('id')):
            return {'id': p['id'], 'name': p.get('name') or '', 'runway': (p.get('runways') or [''])[0] or None}
    return None


def thin(points):
    pts = [{'nm': round(p['distance_nm'], 1), 'ft': round(p['altitude_ft'])} for p in points or []]
    if len(pts) <= MAX_PROFILE:
        return pts
    step = -(-len(pts) // MAX_PROFILE)
    return pts[::step] + ([pts[-1]] if pts[-1] != pts[::step][-1] else [])


def name_of(r, requested_fl):
    legs = r.get('legs') or []
    airways = [w for w in dict.fromkeys(l['via'] for l in legs if l['via'] not in ('DCT',) and l.get('kind') in ('AIRWAY', None))]
    base = 'Direct FRA' if any(l.get('kind') == 'FRA' for l in legs) and not airways else ('Via ' + ' · '.join(airways[:2])) if airways else 'Direct'
    return base + (f' · FL{r["fl"]}' if r.get('fl') != requested_fl else '')


MAX_POINTS = 600
MAX_UNKNOWN_SPACES = 100      # revue de Sécurisation (18 nov.) : les espaces inconnus de la RAD et leurs règles sont bornés (items l'est à 1500)
MAX_UNKNOWN_RULES = 50
MAX_TERRAIN_RULES = 100      # SOG-0539 : les références rangées par terrain (l'écran en montre 40 au plus : `total` dit le reste)
MAX_CHANGES = 60
MAX_VIOLATED_IDS = 64      # SOG-0915 : les identifiants de règles violées rendus (distincts, triés) ; le compte exact `violated_n` dit le reste
MAX_ID_CHARS = 80      # SOG-0915 (revue de Sécurisation) : un identifiant vient du fichier RAD du pilote : coupé à 80 signes AVANT le tri et la déduplication (64 ids de 1 Mo ne font plus un bloc de 64 Mo, répété dans chaque ligne de `levels`)


def points_of(r):
    """Les POSITIONS des points d'un itinéraire, dans l'ordre (SOG-0372 c) : { id, lat, lon } sans doublon, nombres finis arrondis, au plus MAX_POINTS. « Prendre » copie le texte de la route dans le champ de Carburant : un point que le moteur connaît
    (NICSO, ajouté par la couche NAT) mais qu'aucune zone lue par le navigateur ne porte y devenait « point inconnu » ; la page lit ces positions. Rien de plus n'est écrit dans data/."""
    out, seen = [], set()
    for leg in r.get('legs') or []:
        for k in ('start', 'end'):
            p = leg.get(k) or {}
            i, la, lo = p.get('id'), p.get('lat'), p.get('lon')
            if isinstance(i, str) and isinstance(la, (int, float)) and isinstance(lo, (int, float)) and math.isfinite(la) and math.isfinite(lo):
                key = (i, round(la, 5), round(lo, 5))
                if key not in seen:
                    seen.add(key)
                    out.append({'id': i[:40], 'lat': key[1], 'lon': key[2], **({'local': 'xplane'} if p.get('local') == 'xplane' else {})})      # SOG-0474 suite : la marque d'un point venu d'X-Plane : sa position ne part pas au dépôt du groupe
    return out[:MAX_POINTS]


def level_rule_of(r):
    """SOG-0530 : `level_rule` de la réponse, borné : { cycle, checked, warnings, undecided, zones (au plus 10, des États en minuscules), unlocated, legs, table_missing } ; None sans contrôle. « La route sort de France » = `zones` non vide ou `unlocated` > 0."""
    x = r.get('level_rule')
    if not isinstance(x, dict):
        return None
    return {'cycle': x.get('cycle'), 'checked': x.get('checked') or 0, 'warnings': x.get('warnings') or 0, 'undecided': x.get('undecided') or 0, 'zones': [z for z in (x.get('zones') or [])[:10] if isinstance(z, str)], 'unlocated': x.get('unlocated') or 0, 'legs': x.get('legs') or 0, 'table_missing': bool(x.get('table_missing'))}


def alternative(i, r, requested_fl):
    segs = [segment(l) for l in r.get('legs') or []]
    errors = [x for x in r.get('issues') or [] if x['level'] == 'ERREUR']
    return {'id': f'alt{i}', 'verdict': r.get('verdict'), 'violations': r.get('violations') or [], 'unverifiable': r.get('unverifiable') or [], 'warnings': r.get('warnings') or [], 'levelRule': level_rule_of(r), 'notVerified': r.get('not_verified') or [], 'points': points_of(r), 'name': name_of(r, requested_fl), 'route': r.get('route', ''), 'distanceNm': r.get('distance_nm'), 'fl': r.get('fl'), 'profile': thin((r.get('profile') or {}).get('points')),
            'sid': procedure(r, 'SID'), 'star': procedure(r, 'STAR'), 'faults': max(sum(1 for s in segs if s['state'] == 'error'), len(errors)), 'incomplete': bool(r.get('data_gaps')), 'segments': segs,
            'verifySegments': sum(1 for s in segs if s.get('verify')),       # α7 (l'ergonome, 23 déc. 2026) : verify_segments du moteur, sous la forme de l'écran
            **({'nat': nat_of(segs)} if nat_of(segs) else {}),       # SOG-0263
            **({'control': {'controlledPct': r['control']['controlled_pct'], 'incompletePct': r['control']['incomplete_pct'], 'fallbackPct': r['control']['fallback_pct'], 'errorPct': r['control']['error_pct'],
                            'sections': [{'layer': s['layer'], 'control': s['control'], 'from': s['from'], 'to': s['to'], 'nm': s['nm'], 'reason': s['reason']} for s in r['control']['sections']]}} if r.get('control') else {})}


def bounded_request(request):
    """SOG-0401 : la demande telle que le moteur l'a prise, BORNÉE (au plus 60 champs, 600 signes par texte, aucun champ interne `_…`) : un signalement se rejoue à l'identique."""
    out = {}
    for k, v in list((request or {}).items())[:60]:
        if isinstance(k, str) and not k.startswith('_'):
            out[k] = v[:600] if isinstance(v, str) else v[:60] if isinstance(v, (list, tuple)) else v
    return out


def terrain_rules_of(summary):
    """SOG-0539 : [{ role: 'dep' | 'arr', ad, rules: [références triées, au plus MAX_TERRAIN_RULES, chacune coupée à 20 signes], total, cut }] : les règles du RAD qui nomment le terrain du vol ET visent un espace que la base ne lit pas, par terrain ; elles restent « non vérifiables » (le verdict et les comptes ne changent pas)."""
    out = []
    for x in (summary or {}).get('terrain_rules') or []:
        if isinstance(x, dict) and x.get('role') in ('dep', 'arr') and isinstance(x.get('rules'), list):
            ids = [str(r)[:20] for r in x['rules'] if isinstance(r, str)]
            out.append({'role': x['role'], 'ad': str(x.get('ad'))[:8], 'rules': ids[:MAX_TERRAIN_RULES], 'total': len(ids), 'cut': len(ids) > MAX_TERRAIN_RULES})
    return out


def violated_block(res):
    """SOG-0915 (l'état « fautive » de l'écran) : { violated_ids, violated_n, budget_out } de la route de tête d'un résultat du moteur. `violated_ids` : les identifiants DISTINCTS des règles violées (`violations[].values.id`, textes non vides), triés, 64 au plus ; `violated_n` : le nombre exact d'identifiants distincts, COUPÉS à 80 signes (même au-delà de 64) ;
    `budget_out` : vrai quand la route est fautive (violated_n > 0) ET qu'une reprise RAD ou du contrôle, ou le calcul, s'est arrêté sur un budget d'états ou de temps (une reprise notée `budget`, le calcul `interrupted`, la recherche « Budget de recherche atteint ») ; faux quand la recherche a fini sans trouver de route conforme."""
    p = res.get('primary') or {}
    ids = sorted({i[:MAX_ID_CHARS] for i in ((x.get('values') or {}).get('id') for x in p.get('violations') or [] if isinstance(x, dict)) if isinstance(i, str) and i})      # l'identifiant d'une règle est un TEXTE (jamais un entier : str() d'un entier de 5 000 chiffres lève ValueError)
    tried = [*(res.get('rad_search_attempts') or []), *((p.get('judge') or {}).get('attempts') or [])]
    out = bool(ids) and bool(res.get('interrupted') or any(isinstance(a, dict) and a.get('budget') for a in tried) or 'Budget de recherche atteint' in str(p.get('error') or ''))
    return {'violated_ids': ids[:MAX_VIOLATED_IDS], 'violated_n': len(ids), 'budget_out': out}


def rad_view(p):
    """SOG-0401 : la RAD de la réponse : { title, start, decided (conditions décidées), review (à examiner), findings (constats), total (mentions), listed, cut (la borne a coupé : dit), unknown_spaces, items } ; la liste ENTIÈRE jusqu'à plan.MAX_RAD, chaque mention sans ses en-têtes NI ses valeurs (feuille, ligne, identifiant, raison, évaluation, validité) ; None sans RAD."""
    if not p.get('rad_source'):
        return None
    summary = p.get('rad_summary') or {}
    items = [{k: m.get(k) for k in ('sheet', 'row', 'id', 'reason', 'assessment', 'validity')} for m in p.get('rad') or []]      # sans `values` (578 Ko → la liste entière reste légère : le texte de la règle se lit au classeur, par sa feuille et sa ligne)
    total = p.get('rad_count') or len(items)
    return {'reading': RULES_READING, 'title': p['rad_source'].get('title'), 'start': p['rad_source'].get('start'), 'decided': summary.get('evaluated_conditions'), 'review': summary.get('review_conditions'), 'findings': len(summary.get('findings') or []),
            'total': total, 'listed': len(items), 'cut': total > len(items), 'unknown_spaces': [dict(u, rules=(u.get('rules') or [])[:MAX_UNKNOWN_RULES]) for u in (summary.get('unknown_spaces') or [])[:MAX_UNKNOWN_SPACES] if isinstance(u, dict)], 'terrain_rules': terrain_rules_of(summary), 'items': items}


def _with_violated(rad, res):
    """Le bloc `rad` de la réponse porte aussi les identifiants violés et le drapeau de budget (SOG-0915) ; None sans RAD."""
    return None if rad is None else {**rad, **violated_block(res)}


def to_view(plan_result, request, include_raw=False):
    """Le plan du moteur → la réponse de l'écran. `request` : la demande du moteur (le FL demandé)."""
    p = plan_result['primary']
    fl = request.get('fl')
    if not p.get('ok'):
        issues = [dict({'level': 'error', 'text': p.get('error') or p.get('status') or 'Calcul impossible'}, **({'code': p['error_code'], 'values': failure_values(p)} if isinstance(p.get('error_code'), str) else {}))]      # le code de la raison, comme les autres (`code`, `values`)
        alts = []
    else:
        issues = [dict({'level': level_of(x['level']), 'text': x['text']}, **({'kind': issue_kind(x['text'])} if issue_kind(x['text']) else {}), **({'code': x['code'], 'values': x.get('values') or {}} if x.get('code') else {})) for x in p.get('issues') or []]      # SOG-0532 / SOG-0531 : le code et les valeurs d'une raison (l'écran compose la phrase dans la langue)
        alts = [alternative(1, p, fl)]
    if request.get('mode') == 'calculate':
        accepted = bool(p.get('ok')) and not any(x['level'] == 'ERREUR' for x in p.get('issues') or [])
        alts = ([alternative(1, p, fl)] if accepted else []) + [alternative(i, a, fl) for i, a in enumerate(plan_result.get('alternatives') or [], 2 if accepted else 1)]
        alts = alts[:3]
        if not alts and p.get('ok'):      # SOG-0532 (3) : aucune route conforme : la MEILLEURE est rendue, marquée fautive (`faulty`, `verdict: violates`, ses `violations`) ; elle n'est jamais « calculée et acceptée »
            alts = [dict(alternative(1, p, fl), faulty=True)]
    # SOG-0161 : sans route calculée ni alternative, les propositions de repli du moteur (recovery : un direct, des tronçons raccordés, un repli FRA) sont rendues comme des alternatives `proposal: true`, `incomplete: true` : jamais « contrôlées »,
    # leur part de distance contrôlée est dans `control` ; la page les montre comme telles (route partielle à examiner)
    if request.get('mode') == 'calculate' and request.get('proposals') and not alts:      # opt-in : `proposals: true` dans la demande de l'écran (le contrat d'avant : aucune alternative sans route calculée)
        props = [x for x in ((plan_result.get('recovery') or {}).get('proposals') or []) if x.get('legs')]
        props.sort(key=lambda x: (-((x.get('control') or {}).get('controlled_pct') or 0), x.get('distance_nm') or 0))
        alts = [dict(alternative(i, x, fl), proposal=True, incomplete=True) for i, x in enumerate(props[:3], 1)]
    for x in plan_result.get('alternative_failures') or []:
        if not alts:
            issues.append({'level': 'review', 'text': x})
    # SOG-0161 : `status` dit ce que l'écran a reçu — 'computed' (une route calculée et acceptée), 'proposal' (rien de calculé : des propositions de repli, routes PARTIELLES à examiner : `proposal: true` sur chacune), 'none' ; la phrase `message` le dit ; `ok` reste vrai (la réponse est valide)
    status = ('interrupted' if plan_result.get('interrupted') else 'none') if not alts else 'proposal' if alts[0].get('proposal') else 'faulty' if alts[0].get('faulty') else 'computed'      # SOG-0524 : 'interrupted' : le garde-fou de temps a joué (le poste est trop lent) et rien n'est calculé : ce n'est PAS une absence de route (`issues` le dit)
    why = str(p.get('error') or '').strip()
    message = f"Aucune route calculée{(' : ' + why[:160].rstrip('. ')) if why else ''}. Propositions de repli à examiner : routes partielles, une part n’est pas contrôlée." if status == 'proposal' else plan_result.get('alternative_message', '')
    changes = (p.get('profile_changes') or [])[:MAX_CHANGES] if p.get('ok') else []
    return {'ok': True, 'request': bounded_request(request), 'alternatives': alts, 'segments': alts[0]['segments'] if alts else [], 'issues': issues[:300], 'not_verified': p.get('not_verified') or [], 'rad': _with_violated(rad_view(p), plan_result), 'base': plan_result.get('base'), 'dct_limits': p.get('dct_limits') if p.get('ok') else None, 'fra_floors': p.get('fra_floors') if p.get('ok') else None,
            'fra': {'start': (p.get('fra_source') or {}).get('start')} if p.get('fra_source') else None, 'report': p.get('report', ''), 'message': message, 'status': status, 'skippedSegments': plan_result.get('skipped_segments') or 0, 'budget': plan_result.get('budget'), 'timing': plan_result.get('timing'), 'sections': plan_result.get('sections'), 'gaps': p.get('gaps') or [], 'limitation': p.get('limitation', ''), 'limitation_code': p.get('limitation_code'),
            'profile_changes': changes, 'profile_changes_total': p.get('profile_changes_total', len(changes)) if p.get('ok') else 0,       # SOG-0401 : de la route de tête seulement
            **({'window': plan_result['window']} if plan_result.get('window') else {}),      # la fenêtre du résultat (clock.py) : le cache des résultats la lit ici
            **({'plan': plan_result} if include_raw else {})}
