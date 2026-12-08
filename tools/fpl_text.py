"""The ICAO flight plan « (FPL-…) » of a pilot's last IVAO / VATSIM flight, as the launcher gives it to the page (tools/launch.py, « Mon dernier vol IVAO / VATSIM » of the report): read by
shared/mission_core/text_import.js › parseFpl, the same analysis as a pasted plan. Pure functions, moved out of the launcher unchanged (8 Dec 2026, its I65 ceiling); the launcher imports them as
`_fpl_clean` and `_fpl_text`."""
import re


def clean(v):
    """Champ de plan de vol sans tiret (séparateur des cases OACI) ni retour à la ligne."""
    return re.sub(r'\s+', ' ', str(v or '').replace('-', ' ').replace('(', ' ').replace(')', ' ')).strip()


def text(callsign, rules, ftype, acft, count=1, wake='', equip='', dep='', eobt='', speed='', level='', route='', arr='',
         eet='', altn='', altn2='', item18='', endurance='', pob=None):
    """Plan de vol au format OACI « (FPL-…) », lu par text_import.js › parseFpl (même analyse qu'un plan collé)."""
    c = clean
    item9 = f"{f'{count}/' if (count or 1) > 1 else ''}{c(acft) or 'ZZZZ'}{f'/{c(wake)}' if wake else ''}"
    item19 = ' '.join(x for x in (f'E/{endurance}' if endurance else '', f'P/{pob}' if pob else '') if x)
    parts = [f'FPL-{c(callsign)}', f'{c(rules)[:1] or "I"}{c(ftype)[:1]}', item9, c(equip) or 'Z/Z', f'{c(dep) or "ZZZZ"}{eobt}',
             f'{c(speed)}{c(level)} {c(route)}'.strip(), ' '.join(x for x in (f'{c(arr) or "ZZZZ"}{eet}', c(altn), c(altn2)) if x),
             c(item18) or '0']
    if item19:
        parts.append(item19)
    return '(' + ' -'.join(parts) + ')'
