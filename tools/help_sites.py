"""The generated block of the help « Sites que la suite peut contacter » (the ergonomist, 23 Dec 2026): what the LAUNCHER reads by itself, one line per site, written from the same rows as the view of the sites
(`tools/launcher_sites.py`, derived from the closed tables of the launcher; never copied here). The words, in four languages (fr, en, de, es), live in ONE table below (`WORDS`), not in the launcher: the view
says CODES, this module says them in words.

  · `heading(lang)`: the name of the section in a language;
  · `sites_block(lang)`: the text of the block (a lead sentence, then one line « - `host` : what ; when, bound »), a pure function of the rows; `when_word(lang, row)` says what starts the read (automatically,
    when a flight needs it, when the screens named open, at your request), `pages_word(lang, codes)` joins the names of the screens;
  · `fill(text, lang)`: `text` with what lies between its two markers (`BEGIN`, `END`) replaced by the block; `text` without markers is returned as it is;
  · `python tools/help_sites.py --write | --check`: writes the block into the four manuals of the administrator (`MANUALS`), or says which one is out of date (exit 1). tools/build_docs_bundle.py calls `write()`
    first, so the bundle never carries an old list; a builder of the help (frame/help/build_help.py) fills its sources the same way: `fill(text, lang)`.
Standard library only; nothing here touches the network."""
import io
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import launcher_sites  # noqa: E402

LANGS = ('fr', 'en', 'de', 'es')
BEGIN = '<!-- generated:launcher-sites:begin (tools/help_sites.py --write ; do not edit by hand) -->'
END = '<!-- generated:launcher-sites:end -->'
MANUALS = {'fr': 'docs/MANUEL_ADMINISTRATEUR.md', 'en': 'docs/en/MANUEL_ADMINISTRATEUR.md', 'de': 'docs/de/MANUEL_ADMINISTRATEUR.md', 'es': 'docs/es/MANUEL_ADMINISTRATEUR.md'}
HEADINGS = {'fr': 'Sites que la suite peut contacter', 'en': 'Sites the suite can contact', 'de': 'Websites, die die Suite kontaktieren kann', 'es': 'Sitios que la suite puede contactar'}
LEAD = {
    'fr': 'Lus par le lanceur, sans passer par une page (liste calculée à partir de ses tables fermées de sites ; pour chaque site, à quoi il sert, puis ce qui déclenche la lecture : '
          '« sans geste » : le lanceur la fait seul, dans la limite dite ; « quand un vol en a besoin » : un vol, ou le besoin d’un terrain ou d’un cycle, la demande, jamais d’office ; '
          '« à l’ouverture de … » : l’écran nommé la demande en s’ouvrant ; « à votre demande » : un bouton, un clic ou un import) :',
    'en': 'Read by the launcher, not through a page (list computed from its closed tables of sites; for each site, what it is for, then what starts the read: '
          '“automatically”: the launcher does it on its own, within the limit stated; “when a flight needs it”: a flight, or the need of a field or of a cycle, asks for it, never on its own; '
          '“when … opens”: the screen named asks for it as it opens; “at your request”: a button, a click or an import):',
    'de': 'Vom Starter gelesen, nicht über eine Seite (aus seinen geschlossenen Tabellen von Websites berechnete Liste; für jede Website, wozu sie dient, dann was das Lesen auslöst: '
          '„automatisch“: der Starter liest eigenständig, innerhalb der genannten Grenze; „wenn ein Flug es braucht“: ein Flug oder der Bedarf eines Platzes oder eines Zyklus verlangt es, nie von sich aus; '
          '„beim Öffnen von …“: der genannte Bildschirm verlangt es beim Öffnen; „auf Ihre Anfrage“: eine Schaltfläche, ein Klick oder ein Import):',
    'es': 'Leídos por el lanzador, sin pasar por una página (lista calculada a partir de sus tablas cerradas de sitios; para cada sitio, para qué sirve y luego qué inicia la lectura: '
          '«automáticamente»: el lanzador la hace solo, dentro del límite indicado; «cuando un vuelo lo necesita»: un vuelo, o la necesidad de un aeródromo o de un ciclo, la pide, nunca por sí solo; '
          '«al abrir …»: la pantalla nombrada la pide al abrirse; «a petición suya»: un botón, un clic o una importación):',
}
LINE = {'fr': '- `{host}` : {what} ; {when}{bound}', 'en': '- `{host}`: {what}; {when}{bound}', 'de': '- `{host}`: {what}; {when}{bound}', 'es': '- `{host}`: {what}; {when}{bound}'}
# the words of every code of the view (`what`, `when`, `bound`), by language: a code without its four words makes the generator refuse (KeyError), never a line in the wrong language. `page-open` is said with the
# NAMES of the screens that open the read (`{pages}`, PAGES, joined by `pages_word`): a `page-open` row that names none makes the generator refuse. `auto` is « sans geste » in French and « automatically » (en), « automatisch »
# (de), « automáticamente » (es), then its bound; `gesture` is « à votre demande », « at your request », « auf Ihre Anfrage », « a petición suya » (the ergonomist, 23 Dec 2026): the words of `update-data` in frame/lib/jobs_view.js, in the four languages
# (case K2833 compares them).
WORDS = {
    'fr': {'base': 'base aéronautique d’un pays', 'nat': 'routes NAT du jour (Atlantique Nord, FAA)', 'eaip': 'site d’un éditeur d’eAIP', 'procedures': 'procédures d’un terrain (SIA)', 'charts': 'cartes ouvertes par la carte',
           'aircraft': 'types d’aéronefs', 'weather': 'météo du monde (prévision mondiale)', 'bookings': 'réservations ATC de VATSIM', 'ead': 'base aéronautique EAD, avec votre compte',
           'pypi': 'bibliothèques Python facultatives', 'rad': 'RAD d’EUROCONTROL (restrictions de route)', 'fra': 'points FRA d’EUROCONTROL (espace à route libre)', 'sectors': 'secteurs des contrôleurs (VATSpy)', 'ground': 'sol d’un terrain : pistes de circulation, postes, points d’attente (OpenStreetMap)',
           'auto': 'sans geste', 'need': 'quand un vol en a besoin', 'page-open': 'à l’ouverture de {pages}', 'gesture': 'à votre demande',
           'every-6h': 'au plus une fois toutes les 6 h', 'per-cycle': 'au plus une fois par cycle AIRAC pour chaque terrain ou archive lu',
           'per-terrain-retry': 'au plus une fois par cycle AIRAC pour chaque terrain ; après un échec, {steps}'},
    'en': {'base': 'aeronautical base of a country', 'nat': 'NAT tracks of the day (North Atlantic, FAA)', 'eaip': 'site of an eAIP publisher', 'procedures': 'procedures of a field (SIA)', 'charts': 'charts that the map opens',
           'aircraft': 'aircraft types', 'weather': 'world weather (global forecast)', 'bookings': 'ATC bookings of VATSIM', 'ead': 'EAD aeronautical base, with your account',
           'pypi': 'optional Python libraries', 'rad': 'EUROCONTROL RAD (route restrictions)', 'fra': 'EUROCONTROL FRA points (free route airspace)', 'sectors': 'controller sectors (VATSpy)', 'ground': 'ground layer of a field: taxiways, stands, holding points (OpenStreetMap)',
           'auto': 'automatically', 'need': 'when a flight needs it', 'page-open': 'when {pages} opens', 'gesture': 'at your request',
           'every-6h': 'at most once every 6 h', 'per-cycle': 'at most once per AIRAC cycle for each field or archive read',
           'per-terrain-retry': 'at most once per AIRAC cycle for each field; after a failure, {steps}'},
    'de': {'base': 'Luftfahrtdatenbank eines Landes', 'nat': 'NAT-Routen des Tages (Nordatlantik, FAA)', 'eaip': 'Website eines eAIP-Herausgebers', 'procedures': 'Verfahren eines Platzes (SIA)', 'charts': 'Karten, die die Karte öffnet',
           'aircraft': 'Luftfahrzeugtypen', 'weather': 'Weltwetter (globale Vorhersage)', 'bookings': 'ATC-Reservierungen von VATSIM', 'ead': 'EAD-Luftfahrtdatenbank, mit Ihrem Konto',
           'pypi': 'optionale Python-Bibliotheken', 'rad': 'RAD von EUROCONTROL (Streckenbeschränkungen)', 'fra': 'FRA-Punkte von EUROCONTROL (Free Route Airspace)', 'sectors': 'Lotsensektoren (VATSpy)', 'ground': 'Bodenebene eines Platzes: Rollwege, Positionen, Haltepunkte (OpenStreetMap)',
           'auto': 'automatisch', 'need': 'wenn ein Flug es braucht', 'page-open': 'beim Öffnen von {pages}', 'gesture': 'auf Ihre Anfrage',
           'every-6h': 'höchstens alle 6 h einmal', 'per-cycle': 'höchstens einmal pro AIRAC-Zyklus für jeden gelesenen Platz oder jedes gelesene Archiv',
           'per-terrain-retry': 'höchstens einmal pro AIRAC-Zyklus für jeden Platz; nach einem Fehlschlag {steps}'},
    'es': {'base': 'base aeronáutica de un país', 'nat': 'rutas NAT del día (Atlántico Norte, FAA)', 'eaip': 'sitio de un editor de eAIP', 'procedures': 'procedimientos de un aeródromo (SIA)', 'charts': 'cartas que abre el mapa',
           'aircraft': 'tipos de aeronaves', 'weather': 'meteorología mundial (previsión global)', 'bookings': 'reservas ATC de VATSIM', 'ead': 'base aeronáutica EAD, con su cuenta',
           'pypi': 'bibliotecas Python opcionales', 'rad': 'RAD de EUROCONTROL (restricciones de ruta)', 'fra': 'puntos FRA de EUROCONTROL (espacio de ruta libre)', 'sectors': 'sectores de los controladores (VATSpy)', 'ground': 'plano del suelo de un aeródromo: calles de rodaje, puestos, puntos de espera (OpenStreetMap)',
           'auto': 'automáticamente', 'need': 'cuando un vuelo lo necesita', 'page-open': 'al abrir {pages}', 'gesture': 'a petición suya',
           'every-6h': 'como máximo una vez cada 6 h', 'per-cycle': 'como máximo una vez por ciclo AIRAC para cada aeródromo o archivo leído',
           'per-terrain-retry': 'como máximo una vez por ciclo AIRAC para cada aeródromo; tras un fallo, {steps}'},
}
# the names of the screens (codes of jobs_view.SCREEN), as the suite already says them (frame/lib/jobs_view.js `SCREEN`, with their article); a screen that a row names without its four names here makes the generator refuse (KeyError)
PAGES = {
    'fr': {'maps': 'la Carte', 'fuel': 'Carburant'},
    'en': {'maps': 'the Map', 'fuel': 'Fuel'},
    'de': {'maps': 'Karte', 'fuel': 'Kraftstoff'},
    'es': {'maps': 'el Mapa', 'fuel': 'Combustible'},
}
# how a list of screens is joined: (between all but the last two, before the last): « de la Carte ou de Carburant » (fr: each name takes its « de »), « the Map or Fuel », « Karte oder Kraftstoff », « el Mapa o Combustible »
JOIN = {'fr': (', de ', ' ou de '), 'en': (', ', ' or '), 'de': (', ', ' oder '), 'es': (', ', ' o ')}


def pages_word(lang, codes):
    """The names of the screens `codes`, joined in the language (« la Carte ou de Carburant »: the sentence adds the first « de »); a list that is empty makes the generator refuse."""
    if not codes:
        raise ValueError('a page-open row without a screen')
    names = [PAGES[lang][c] for c in codes]
    comma, last = JOIN[lang]
    return names[0] if len(names) == 1 else comma.join(names[:-1]) + last + names[-1]


# the steps of the wait after a failure (`bound` `per-terrain-retry`), said from the list `[[failures, seconds], …]` that the view carries (`regen.ground.RETRY_STEPS`, read by launcher_sites, never copied here):
# the first step is « no new attempt before … » (after the first failure), the next ones « before … after n failures », joined by a semicolon; fr: « pas de nouvel essai avant 10 min ; avant 1 h après 3 échecs ; avant 6 h après 6 échecs »
STEP = {
    'fr': ('pas de nouvel essai avant {d}', 'avant {d} après {n} échecs', ' ; '),
    'en': ('no new attempt before {d}', 'before {d} after {n} failures', '; '),
    'de': ('kein neuer Versuch vor {d}', 'vor {d} nach {n} Fehlschlägen', '; '),
    'es': ('ningún nuevo intento antes de {d}', 'antes de {d} tras {n} fallos', '; '),
}


def duration(seconds):
    """A wait in words, « 10 min » or « 1 h », the same in the four languages: only a whole number of hours or of minutes can be said (anything else raises: a constant that changes into a wait that cannot be said is red)."""
    if not isinstance(seconds, int) or isinstance(seconds, bool) or seconds <= 0:
        raise ValueError(f'a wait is a whole number of seconds above zero: {seconds!r}')
    if seconds % 3600 == 0:
        return f'{seconds // 3600} h'
    if seconds % 60 == 0:
        return f'{seconds // 60} min'
    raise ValueError(f'a wait that is neither whole hours nor whole minutes cannot be said: {seconds} s')


def steps_word(lang, steps):
    """The steps `[[failures, seconds], …]` in words; the first is for one failure, the counts and the waits only grow (anything else raises)."""
    if not steps or steps[0][0] != 1 or any(b[0] <= a[0] or b[1] <= a[1] for a, b in zip(steps, steps[1:])):
        raise ValueError(f'steps that start at one failure and only grow: {steps!r}')
    first, then, glue = STEP[lang]
    return glue.join([first.format(d=duration(steps[0][1]))] + [then.format(d=duration(s), n=n) for n, s in steps[1:]])


def bound_word(lang, row):
    """The words of the bound of a row: the word of its code, made with its `steps` when it has them (a bound with steps and a row without refuses)."""
    word = WORDS[lang][row['bound']]
    return word.format(steps=steps_word(lang, row.get('steps'))) if '{steps}' in word else word


def when_word(lang, row):
    """The words that say what starts the read of a row; `page-open` names the screens of the row (`page`, a list of codes)."""
    code = row['when']
    return WORDS[lang][code].format(pages=pages_word(lang, row.get('page') or ())) if code == 'page-open' else WORDS[lang][code]


def heading(lang):
    """The name of the section in a language."""
    return HEADINGS[lang]


def sites_block(lang, rows=None):
    """The text of the block in a language: the lead sentence, a blank line, one line per row of the view of the launcher's sites (default environment: the keeper of the world weather allowed)."""
    words = WORDS[lang]
    rows = launcher_sites.rows(env={}) if rows is None else rows
    lines = [LINE[lang].format(host=r['host'], what=words[r['what']], when=when_word(lang, r), bound=(', ' + bound_word(lang, r)) if r['bound'] else '') + '.' for r in rows]
    return LEAD[lang] + '\n\n' + '\n'.join(lines)


def fill(text, lang):
    """`text` (lines ended by \\n) with what lies between BEGIN and END replaced by the block of the language; without the two markers in that order, `text` as it is."""
    i = text.find(BEGIN)
    j = text.find(END, i + 1) if i >= 0 else -1
    if i < 0 or j < 0:
        return text
    return text[:i + len(BEGIN)] + '\n' + sites_block(lang) + '\n' + text[j:]


def write(check=False):
    """Fills the four manuals of the administrator (the file's own line ends are kept); returns the list of those that were out of date (written unless `check`)."""
    stale = []
    for lang, rel in MANUALS.items():
        path = os.path.join(ROOT, *rel.split('/'))
        with io.open(path, encoding='utf-8', newline='') as f:
            raw = f.read()
        eol = '\r\n' if '\r\n' in raw else '\n'
        new = fill(raw.replace('\r\n', '\n'), lang).replace('\n', eol)
        if new != raw:
            stale.append(rel)
            if not check:
                with io.open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(new)
    return stale


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    only_check = '--check' in sys.argv[1:]
    if not only_check and '--write' not in sys.argv[1:]:
        sys.exit('usage: python tools/help_sites.py --write | --check')
    out = write(check=only_check)
    print(('out of date: ' if only_check else 'written: ') + ', '.join(out) if out else 'the four manuals are up to date')
    sys.exit(1 if only_check and out else 0)
