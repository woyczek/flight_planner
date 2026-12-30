// V3 flightlog — le débriefing d'un vol (SOG-0894 L2, « Analyses » ; maquette v6 validée par l'utilisateur le 11/12/2026) : les touchers
// du vol retrouvés dans les fichiers d'atterrissage (modules/stats/landings.js), le carburant mesuré que le compte rendu a gardé
// (« Garder ce vol », measured, écrit par report) dans la forme unique de modules/stats/fuel_text.js. Rien n'est écrit : ni dans le
// compte rendu, ni ailleurs ; le mesuré ne remplace jamais le déclaré (il est dit à côté, jamais reporté dans les champs du CR).
// Calcul et HTML seulement : ni stockage, ni réseau ; les mots des quatre langues sont ici (DX), les textes passent par `tt` (le cadre)
// et chaque valeur par `esc`.
//
// API :
//   windowOf(f) → { start, end } (ms) | null : la fenêtre du vol — les heures du carburant mesuré quand le CR en a, sinon l'heure UTC
//     de la ligne (whenZ) et le bloc (3 h sans bloc connu).
//   debriefOf(f, rows) → { win, ex, median, fuel } : ex = exerciseOf(touchesOf(rows, fenêtre, type)) ; median = typeMedian du type
//     avant le vol ; fuel = le measured du CR ou null.
//   hasMeasures(f, rows) → vrai quand un toucher ou un carburant mesuré existe pour ce vol (la ligne « Débriefing du vol » n'est
//     dessinée qu'alors).
//   ratingOf(fpm) → 'veryLight' | 'light' | 'acceptable' | 'hard' | 'veryHard' | null : la classe d'un toucher par son taux (ft/min,
//     valeur absolue), les cinq classes de taux de la V2 (Landing Rate for Lua, sourceLandingRating).
//   verdictOf(ex) → { rating, flare, aggressive, complete } | null : le verdict du toucher jugé (le complet d'un exercice, le
//     toucher seul sinon) ; null sans toucher, toucher suspect ou taux inconnu.
//   debriefHtml(f, d, { tt, esc, lang, fuelText, open, wide, phasesOpen }) → le HTML de l'écran (open : l'index du toucher déplié, -1 aucun ;
//     wide : grand écran, le tableau des phases n'y est pas plié ; phasesOpen : son pli ouvert au téléphone). Le canvas [data-dbprof] du
//     profil est dessiné par l'hôte (le dessin des trajets de Mes vols).

import * as LD from '../stats/landings.js';
import {
  PHASE_KEYS
} from './model.js';
import {
  fold
} from '../../frame/lib/fold.js';

/** Les mots du débriefing [fr, en, de, es]. */
export const DX = {
  back: ['Mes vols', 'My flights', 'Meine Flüge', 'Mis vuelos'],
  entry: ['Débriefing du vol', 'Flight debriefing', 'Flugnachbesprechung', 'Análisis del vuelo'],
  exercise: ['Exercice : {n} touchers et un complet', 'Exercise: {n} touch-and-goes and a full stop',
    'Übung: {n} Aufsetzer und eine Landung', 'Ejercicio: {n} tomas y una completa'
  ],
  landing: ['Atterrissage', 'Landing', 'Landung', 'Aterrizaje'],
  touch: ['Toucher', 'Touch', 'Aufsetzer', 'Toma'],
  complete: ['complet', 'full stop', 'Landung', 'completa'],
  gs: ['Vit. sol', 'Ground sp.', 'Grundgeschw.', 'Vel. suelo'],
  slope: ['Pente *', 'Slope *', 'Neigung *', 'Pendiente *'],
  floatS: ['Flottement', 'Float', 'Schweben', 'Flotación'],
  flare: ['Arrondi', 'Flare', 'Abfangen', 'Recogida'],
  nose: ['Rotation du nez', 'Nose rotation', 'Bugrotation', 'Rotación del morro'],
  score: ['Score', 'Score', 'Punkte', 'Puntuación'],
  note: ['Vitesse sol mesurée par la source. ◇ estimé.', 'Ground speed measured by the source. ◇ estimated.',
    'Grundgeschwindigkeit von der Quelle gemessen. ◇ geschätzt.', 'Velocidad sobre el suelo medida por la fuente. ◇ estimado.'
  ],
  noteSlope: ['* Proposition : la pente au toucher, taux ÷ vitesse sol.', '* Proposal: the slope at touchdown, rate ÷ ground speed.',
    '* Vorschlag: die Neigung beim Aufsetzen, Sinkrate ÷ Grundgeschwindigkeit.',
    '* Propuesta: la pendiente en la toma, tasa ÷ velocidad sobre el suelo.'
  ],
  noteTap: ['Toucher une ligne pour son détail.', 'Tap a row for its detail.', 'Eine Zeile antippen für ihre Einzelheiten.',
    'Toque una fila para su detalle.'
  ],
  conclEx: ['{n} touchers puis un complet : de {a} à {b} ft/min.', '{n} touch-and-goes then a full stop: from {a} to {b} ft/min.',
    '{n} Aufsetzer, dann eine Landung: von {a} auf {b} ft/min.', '{n} tomas y luego una completa: de {a} a {b} ft/min.'
  ],
  conclOne: ['Toucher à {a} ft/min.', 'Touchdown at {a} ft/min.', 'Aufsetzen mit {a} ft/min.', 'Toma a {a} ft/min.'],
  conclMedian: ['Votre médiane sur {t} : {m} ft/min ({k} touchers).', 'Your median on the {t}: {m} ft/min ({k} touches).',
    'Ihr Median auf {t}: {m} ft/min ({k} Aufsetzer).', 'Su mediana en {t}: {m} ft/min ({k} tomas).'
  ],
  compare: {
    softer: ['Plus doux que votre médiane.', 'Softer than your median.', 'Sanfter als Ihr Median.', 'Más suave que su mediana.'],
    firmer: ['Plus ferme que votre médiane.', 'Firmer than your median.', 'Härter als Ihr Median.', 'Más firme que su mediana.'],
    close: ['Proche de votre médiane.', 'Close to your median.', 'Nahe an Ihrem Median.', 'Cerca de su mediana.']
  },
  noTouch: ['Atterrissage non retrouvé pour ce vol : aucun toucher de ce type d’aéronef à cette heure dans les fichiers d’atterrissage.',
    'Landing not found for this flight: no touch of this aircraft type at this time in the landing files.',
    'Landung für diesen Flug nicht gefunden: kein Aufsetzer dieses Luftfahrzeugmusters zu dieser Zeit in den Landedateien.',
    'Aterrizaje no encontrado para este vuelo: ninguna toma de este tipo de aeronave a esta hora en los archivos de aterrizaje.'
  ],
  fuel: ['Carburant', 'Fuel', 'Kraftstoff', 'Combustible'],
  burnt: ['Brûlé', 'Burnt', 'Verbraucht', 'Consumido'],
  cruise: ['Croisière', 'Cruise', 'Reiseflug', 'Crucero'],
  // SOG-0869 : la section « Phases et carburant » (la maquette de l'ergonome, modules/stats/maquette/mesuresb_vol_*)
  phases: ['Phases et carburant', 'Phases and fuel', 'Phasen und Kraftstoff', 'Fases y combustible'],
  phTable: ['Détail par phase', 'By phase', 'Nach Phase', 'Por fase'],
  phOther: ['Autres phases', 'Other phases', 'Andere Phasen', 'Otras fases'],
  phProfile: ['Altitude le long du trajet', 'Altitude along the track', 'Höhe entlang der Strecke',
    'Altitud a lo largo de la trayectoria'
  ],
  phase: ['Phase', 'Phase', 'Phase', 'Fase'],
  phTime: ['Durée', 'Time', 'Dauer', 'Duración'],
  phFuel: ['Carburant', 'Fuel', 'Kraftstoff', 'Combustible'],
  phMin: ['{m} min', '{m} min', '{m} min', '{m} min'],
  phSource: ['Phases\u202f: celles du fichier de mesures.', 'Phases: those of the measurement file.', 'Phasen: die der Messdatei.',
    'Fases: las del archivo de mediciones.'
  ],
  phNames: {
    TAXI: ['Roulage', 'Taxi', 'Rollen', 'Rodaje'],
    TAKEOFF: ['Décollage', 'Take-off', 'Start', 'Despegue'],
    CLIMB: ['Montée', 'Climb', 'Steigflug', 'Ascenso'],
    CRUISE: ['Croisière', 'Cruise', 'Reiseflug', 'Crucero'],
    DESCENT: ['Descente', 'Descent', 'Sinkflug', 'Descenso'],
    APPROACH: ['Approche', 'Approach', 'Anflug', 'Aproximación'],
    LANDING: ['Atterrissage', 'Landing', 'Landung', 'Aterrizaje']
  },
  phShort: {
    TAXI: ['Roul.', 'Taxi', 'Roll.', 'Rod.'],
    TAKEOFF: ['Déc.', 'T/O', 'Start', 'Desp.'],
    CLIMB: ['Mont.', 'Clb', 'Steig.', 'Asc.'],
    CRUISE: ['Croi.', 'Crz', 'Reise', 'Cruc.'],
    DESCENT: ['Desc.', 'Desc', 'Sink.', 'Desc.'],
    APPROACH: ['Appr.', 'App', 'Anfl.', 'Aprox.'],
    LANDING: ['Att.', 'Ldg', 'Land.', 'Ater.']
  },
  // le débit de croisière de la fiche de l'appareil, à côté du mesuré (maquette v6)
  // espaces insécables (U+00A0) : la parenthèse ne se coupe pas en fin de ligne
  sheetFlow: ['(fiche : {v} kg/h)', '(sheet: {v} kg/h)', '(Datenblatt: {v} kg/h)', '(ficha: {v} kg/h)'],
  rpm: ['tr/min', 'rpm', 'U/min', 'rpm'],
  noFuel: ['Carburant mesuré non retrouvé : le compte rendu de ce vol n’en a pas gardé.',
    'Measured fuel not found: the report of this flight kept none.',
    'Gemessener Kraftstoff nicht gefunden: der Bericht dieses Flugs hat keinen behalten.',
    'Combustible medido no encontrado: el informe de este vuelo no guardó ninguno.'
  ],
  // le pied ne nomme que ce qui a été retrouvé (l'ergonome, 11/12) : les deux, les touchers seuls, le carburant seul
  how: ['Touchers et carburant retrouvés par l’heure et l’aéronef.', 'Touches and fuel found by the time and the aircraft.',
    'Aufsetzer und Kraftstoff nach Uhrzeit und Luftfahrzeug gefunden.', 'Tomas y combustible encontrados por la hora y la aeronave.'
  ],
  howTouch: ['Touchers retrouvés par l’heure et l’aéronef.', 'Touches found by the time and the aircraft.',
    'Aufsetzer nach Uhrzeit und Luftfahrzeug gefunden.', 'Tomas encontradas por la hora y la aeronave.'
  ],
  howFuel: ['Carburant retrouvé par l’heure et l’aéronef.', 'Fuel found by the time and the aircraft.',
    'Kraftstoff nach Uhrzeit und Luftfahrzeug gefunden.', 'Combustible encontrado por la hora y la aeronave.'
  ],
  report: ['Compte rendu {id} du {d}', 'Report {id} of {d}', 'Bericht {id} vom {d}', 'Informe {id} del {d}'],
  reportNoId: ['Compte rendu du {d}', 'Report of {d}', 'Bericht vom {d}', 'Informe del {d}'],
  curve: ['Taux au toucher, d’un toucher à l’autre : de {a} à {b} ft/min', 'Touchdown rate, touch after touch: from {a} to {b} ft/min',
    'Sinkrate beim Aufsetzen, von Aufsetzer zu Aufsetzer: von {a} auf {b} ft/min',
    'Tasa en la toma, de una toma a otra: de {a} a {b} ft/min'
  ],
  flares: {
    veryGood: ['Très bon arrondi', 'Very good flare', 'Sehr gutes Abfangen', 'Muy buena recogida'],
    good: ['Bon arrondi', 'Good flare', 'Gutes Abfangen', 'Buena recogida'],
    goodEarly: ['Bon arrondi, mais précoce', 'Good, but early flare', 'Gut, aber zu früh abgefangen', 'Buena, pero recogida temprana'],
    goodLate: ['Bon arrondi, mais tardif', 'Good, but late flare', 'Gut, aber zu spät abgefangen', 'Buena, pero recogida tardía'],
    average: ['Arrondi moyen', 'Average flare', 'Mittelmäßiges Abfangen', 'Recogida regular'],
    poor: ['Arrondi médiocre', 'Poor flare', 'Schlechtes Abfangen', 'Recogida deficiente'],
    poorEarly: ['Arrondi médiocre et précoce', 'Poor and early flare', 'Schlecht und zu früh abgefangen',
      'Recogida deficiente y temprana'
    ],
    poorLate: ['Arrondi médiocre et tardif', 'Poor and late flare', 'Schlecht und zu spät abgefangen', 'Recogida deficiente y tardía']
  },
  aggressive: ['agressif', 'aggressive', 'aggressiv', 'agresiva'],
  // SOG-0894 landing.1 (l'ergonome, 11/12) : le verdict d'abord, franc mais sobre ; les cinq classes dans la même construction, de la
  // plus douce à la plus dure (en minuscule : la phrase met la majuscule)
  rating: {
    veryLight: ['atterrissage très doux', 'very soft landing', 'sehr sanfte Landung', 'aterrizaje muy suave'],
    light: ['atterrissage doux', 'soft landing', 'sanfte Landung', 'aterrizaje suave'],
    acceptable: ['atterrissage acceptable', 'acceptable landing', 'akzeptable Landung', 'aterrizaje aceptable'],
    hard: ['atterrissage dur', 'hard landing', 'harte Landung', 'aterrizaje duro'],
    veryHard: ['atterrissage très dur', 'very hard landing', 'sehr harte Landung', 'aterrizaje muy duro']
  },
  // le toucher jugé d'un exercice à plusieurs touchers
  verdictComplete: ['Complet : {v}', 'Full stop: {v}', 'Abschlusslandung: {v}', 'Completa: {v}']
};

/** La classe d'un toucher par son taux (voir l'en-tête) : jusqu'à 125, 250, 350, 600 ft/min, au-delà. */
export function ratingOf(fpm) {
  const v = Math.abs(+fpm);
  if (fpm === null || fpm === undefined || !Number.isFinite(v)) return null;
  return v <= 125 ? 'veryLight' : v <= 250 ? 'light' : v <= 350 ? 'acceptable' : v <= 600 ? 'hard' : 'veryHard';
}

/** Le verdict du toucher jugé (voir l'en-tête). */
export function verdictOf(ex) {
  const x = ex?.complete;
  if (!x || x.suspect) return null;
  const rating = ratingOf(x.fpm);
  return rating ? {
    rating,
    flare: x.flare || null,
    aggressive: !!x.aggressive,
    complete: ex.kind === 'exercise'
  } : null;
}

/** La phrase du verdict : la classe (« Complet : … » dans un exercice), puis l'arrondi quand la source l'a mesuré. */
function verdictText(v, tt) {
  const up = s => s.charAt(0).toUpperCase() + s.slice(1),
    cls = tt(DX.rating[v.rating]),
    head = v.complete ? tt(DX.verdictComplete, {
      v: cls
    }) : up(cls),
    flare = v.flare ? `${tt(DX.flares[v.flare])}${v.aggressive ? `, ${tt(DX.aggressive)}` : ''}.` : '';
  return [`${head}.`, flare].filter(Boolean).join(' ');
}

/** Un instant lisible en ms, ou null. */
const ms = v => {
  const t = typeof v === 'number' ? v : Date.parse(String(v ?? ''));
  return Number.isFinite(t) ? t : null;
};

/** La fenêtre du vol (voir l'en-tête). */
export function windowOf(f) {
  const m = f?.measured,
    a = ms(m?.startUtc),
    b = ms(m?.endUtc);
  if (a !== null && b !== null && b >= a) return {
    start: a,
    end: b
  };
  const x = /^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})Z$/.exec(String(f?.whenZ || ''));
  if (!x) return null;
  const start = Date.parse(`${x[1]}T${x[2]}:00Z`),
    block = Number.isFinite(+f.block) && +f.block > 0 && +f.block < 1440 ? +f.block : 180;
  return Number.isFinite(start) ? {
    start,
    end: start + block * 60000
  } : null;
}

/** Les touchers, la médiane et le carburant d'un vol (voir l'en-tête). */
export function debriefOf(f, rows) {
  const win = windowOf(f),
    touches = win ? LD.touchesOf(rows || [], {
      ...win,
      icao: f?.type
    }) : [];
  return {
    win,
    ex: LD.exerciseOf(touches),
    median: win ? LD.typeMedian(rows || [], f?.type, {
      before: win.start
    }) : null,
    fuel: f?.measured || null
  };
}

/** Un toucher ou un carburant mesuré existe pour ce vol (voir l'en-tête). */
export function hasMeasures(f, rows) {
  if (f?.measured) return true;
  const d = debriefOf(f, rows);
  return !!d.ex;
}

/** Un nombre écrit dans la langue (virgule en français, en allemand et en espagnol), `n` décimales. */
const num = (v, n, lang) => Number.isFinite(v) ? v.toLocaleString(lang === 'en' ? 'en-GB' : lang, {
  minimumFractionDigits: n,
  maximumFractionDigits: n
}) : '—';
/** Une date « AAAA-MM-JJ » écrite dans la langue (« 14/11/2026 ») ; telle quelle si elle est illisible. */
const dateTxt = (d, lang) => {
  const x = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(d || ''));
  return x ? new Date(Date.UTC(+x[1], +x[2] - 1, +x[3])).toLocaleDateString(lang === 'en' ? 'en-GB' : lang, {
    timeZone: 'UTC'
  }) : String(d || '');
};
/** « HH:MMZ » d'un instant en ms. */
const hmZ = t => Number.isFinite(t) ? `${new Date(t).toISOString().slice(11, 16)}Z` : '';

/** La courbe des taux d'un exercice (un trait par toucher, les extrémités écrites) : SVG décoratif doublé d'un nom. */
function curveSvg(rates, label, esc) {
  const w = 330,
    h = 64,
    l = 30,
    r = 30,
    t = 10,
    b = 14,
    lo = Math.min(...rates),
    hi = Math.max(...rates),
    span = hi - lo || 1,
    xs = rates.map((_, i) => l + i * (w - l - r) / (rates.length - 1)),
    ys = rates.map(v => t + (hi - v) * (h - t - b) / span),
    pts = xs.map((x, i) => `${x.toFixed(0)},${ys[i].toFixed(0)}`).join(' '),
    dots = xs.map((x, i) => `<circle cx="${x.toFixed(0)}" cy="${ys[i].toFixed(0)}" r="${i === xs.length - 1 ? 4 : 3}" fill="currentColor"/>`)
    .join('');
  return `<svg class="fl-dbcurve" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}"><polyline points="${pts}" fill="none" ` +
    `stroke="currentColor" stroke-width="2"/>${dots}<text x="${xs[0].toFixed(0)}" y="${h - 1}" text-anchor="middle">${rates[0]}</text>` +
    `<text x="${xs.at(-1).toFixed(0)}" y="${h - 1}" text-anchor="middle">${rates.at(-1)}</text>` +
    `<text x="${w / 2}" y="${h - 1}" text-anchor="middle">ft/min</text></svg>`;
}

/** La section « Phases et carburant » (SOG-0869, l'ergonome, 30 déc. 2026) sous la ligne de carburant : la bande des phases (leurs
 *  durées) et sa phrase, le tableau, puis EN DERNIER le profil d'altitude du trajet gardé sous son étiquette (son canvas, dessiné par
 *  l'hôte : celui des trajets de Mes vols ; absent sans trajet, et retiré avec son étiquette s'il ne peut se dessiner),
 *  puis le tableau Phase · Durée · Carburant, plié au téléphone au-delà de quatre lignes ; « au moins » sur une phase qui a des minutes
 *  sans débit (la cause est dite une fois, par la ligne « Brûlé ») ; « Autres phases » quand le total en garde hors des sept. '' sans
 *  phases gardées (un compte rendu gardé avant ce lot). */
function phasesHtml(m, {
  tt,
  esc,
  lang,
  fuelText,
  wide,
  open,
  track
}) {
  const ph = m?.phases;
  if (!ph) return '';
  const rows = PHASE_KEYS.filter(k => ph[k]),
    mins = v => tt(DX.phMin, {
      m: num(v, 0, lang)
    }),
    kg = p => p.fuelKg === null ? '—' : fuelText(p.fuelKg, p.unknownMin || 0, lang).kg,
    // le tableau fait le total : le carburant des phases hors des sept (ou que le lecteur n'a pas prises) en « Autres phases », jamais
    // une perte muette ; arrondi au dixième comme fuel_text, rien sous 0,05 kg
    known = rows.reduce((a, k) => a + (ph[k].fuelKg || 0), 0),
    other = Math.round((+m.fuelKg - known) * 10) / 10,
    band = `<div class="fl-dbband" data-dbband>${rows.map(k => `<span data-ph="${k}"><b>${esc(tt(DX.phShort[k]))}</b><small>${esc(mins(ph[k].minutes))}` +
      `</small></span>`).join('')}</div>`,
    line = (k, name, time, fuel) => `<tr data-ph="${k}"><td>${k ? '<i aria-hidden="true"></i>' : ''}${esc(name)}</td><td>${esc(time)}</td><td>${esc(fuel)}</td></tr>`,
    table = `<table class="f-table fl-dbtable fl-dbph" data-dbphtable><thead><tr><th>${esc(tt(DX.phase))}</th><th>${esc(tt(DX.phTime))}</th>` +
    `<th>${esc(tt(DX.phFuel))}</th></tr></thead><tbody>${rows.map(k => line(k, tt(DX.phNames[k]), mins(ph[k].minutes), kg(ph[k]))).join('')}` +
    `${other > 0.05 ? line('', tt(DX.phOther), '', fuelText(other, 0, lang).kg) : ''}</tbody></table>`;
  // l'ordre de l'ergonome : la bande, sa phrase, le tableau, et le profil EN DERNIER sous son étiquette (la bande n'est pas son axe)
  return `<div class="fl-dbphases" data-dbphases><h3>${esc(tt(DX.phases))}</h3>${band}<p class="f-muted fl-dbhow">${esc(tt(DX.phSource))}</p>` +
    `${rows.length > 4 && !wide ? fold({ key: 'dbphases', open, title: tt(DX.phTable), body: table }) : table}` +
    `${track ? `<div class="fl-dbprofbox" data-dbprofbox><p class="f-muted fl-dbhow">${esc(tt(DX.phProfile))}</p>` +
      '<canvas class="trk-coupe fl-dbprof" data-dbprof aria-hidden="true"></canvas></div>' : ''}</div>`;
}
/** La première lettre en capitale (une phrase de fuel_text.js posée seule). */
const cap = t => t ? t[0].toUpperCase() + t.slice(1) : t;

/** Le HTML du débriefing (voir l'en-tête). */
export function debriefHtml(f, d, {
  tt,
  esc,
  lang,
  fuelText,
  open = -1,
  sheetKgH = null,
  wide = false,
  phasesOpen = false
}) {
  const ex = d.ex,
    est = (x, k) => x.estimated?.includes(k) ? ' ◇' : '',
    route = [f.dep, f.arr].filter(Boolean).join(' → '),
    head = [f.callsign, route].filter(Boolean).join(' · ') || '—',
    when = [dateTxt(f.date, lang), d.win ? `${hmZ(d.win.start)} – ${hmZ(d.win.end)}` : ''].filter(Boolean).join(' · '),
    rate = v => Number.isFinite(v) ? String(Math.round(v)) : '—';
  // la phrase de tête : la progression d'un exercice, ou le toucher seul face à la médiane du type
  let concl = '';
  if (ex) {
    concl = ex.kind === 'exercise' ? tt(DX.conclEx, {
      n: ex.touches.length - 1,
      a: rate(ex.rates[0]),
      b: rate(ex.rates.at(-1))
    }) : tt(DX.conclOne, {
      a: rate(ex.rates[0])
    });
    if (d.median) {
      const cmp = ex.kind === 'landing' ? LD.compareRate(ex.complete.fpm, d.median.fpm) : null;
      concl += ` ${cmp ? tt(DX.compare[cmp]) + ' ' : ''}${tt(DX.conclMedian, {
        t: f.type,
        m: rate(d.median.fpm),
        k: d.median.n
      })}`;
    }
  }
  // le verdict d'abord (rien sans toucher retrouvé), les chiffres ensuite
  const vd = verdictOf(ex),
    verdict = vd ? verdictText(vd, tt) : '';
  // les touchers : une ligne chacun, le dernier « complet » ; une ligne touchée déplie son détail
  const row = (x, i) => {
    const last = i === ex.touches.length - 1,
      slope = LD.slopeDeg(x.fpm, x.gsKt),
      detail = i === open ? `<tr class="fl-dbopen"><td colspan="5"><dl class="f-dl">
        <dt>${esc(tt(DX.floatS))}</dt><dd>${esc(num(x.floatS, 1, lang))} s${est(x, 'floatS')}</dd>
        <dt>${esc(tt(DX.flare))}</dt><dd>${esc(x.flare ? tt(DX.flares[x.flare]) : '—')}${x.aggressive ? `, ${esc(tt(DX.aggressive))}` : ''}</dd>
        <dt>${esc(tt(DX.nose))}</dt><dd>${esc(num(x.noseDegS, 1, lang))} °/s${est(x, 'noseDegS')}</dd>
        <dt>${esc(tt(DX.score))}</dt><dd>${Number.isFinite(x.score) ? `${esc(String(Math.round(x.score)))} / 100` : '—'}${est(x, 'score')}</dd></dl></td></tr>` : '';
    return `<tr${last ? ' class="fl-dbland"' : ''} data-dbtouch="${i}"><td><button type="button" class="fl-dbrow" data-do="dbtouch" data-i="${i}" ` +
      `aria-expanded="${i === open}">${i === open ? '▾' : '▸'} ${esc(hmZ(x.at))}${last && ex.kind === 'exercise' ? ` · ${esc(tt(DX.complete))}` : ''}</button></td>` +
      `<td>${esc(rate(x.fpm))}${est(x, 'fpm')}</td><td>${esc(num(x.g, 2, lang))}${est(x, 'g')}</td>` +
      `<td>${Number.isFinite(x.gsKt) ? `${esc(String(Math.round(x.gsKt)))} kt` : '—'}</td>` +
      `<td class="fl-dbprop">${slope === null ? '—' : `${esc(num(slope, 1, lang))}°`}</td></tr>${detail}`;
  };
  const land = ex ? `<section class="f-card" data-dbland><h2>${esc(ex.kind === 'exercise' ? tt(DX.exercise, { n: ex.touches.length - 1 }) : tt(DX.landing))}</h2>
    ${ex.kind === 'exercise' ? curveSvg(ex.rates.map(v => Math.round(v)), tt(DX.curve, { a: rate(ex.rates[0]), b: rate(ex.rates.at(-1)) }), esc) : ''}
    <table class="f-table fl-dbtable"><thead><tr><th>${esc(tt(DX.touch))}</th><th>ft/min</th><th>G</th><th>${esc(tt(DX.gs))}</th><th class="fl-dbprop">${esc(tt(DX.slope))}</th></tr></thead>
    <tbody>${ex.touches.map(row).join('')}</tbody></table>
    <p class="f-muted fl-dbhow">${esc(tt(DX.note))} <span class="fl-dbprop">${esc(tt(DX.noteSlope))}</span> ${esc(tt(DX.noteTap))}</p></section>` :
    `<section class="f-card" data-dbland><h2>${esc(tt(DX.landing))}</h2><p class="fl-dbnone">${esc(tt(DX.noTouch))}</p></section>`;
  // le carburant : la forme unique de fuel_text.js (« au moins … — mesures de carburant incomplètes … » dans la même case)
  const m = d.fuel,
    fk = m ? fuelText(+m.fuelKg, +m.fuelUnknownMin || 0, lang) : null,
    c = m?.cruise,
    cruise = c && [Number.isFinite(c.rpm) ? `${num(c.rpm, 0, lang)} ${tt(DX.rpm)}` : '', Number.isFinite(c.altFt) ? `${num(c.altFt, 0, lang)} ft` : '',
      Number.isFinite(c.flowKgH) ? `${num(c.flowKgH, 1, lang)} kg/h${sheetKgH > 0 ? ` ${tt(DX.sheetFlow, { v: num(sheetKgH, 1, lang) })}` : ''}` : ''
    ].filter(Boolean).join(' · ');
  // le pied : ce qui a été retrouvé, rien d'autre
  const how = ex && m ? DX.how : ex ? DX.howTouch : m ? DX.howFuel : null;
  const fuel = m ? `<section class="f-card" data-dbfuel><h2>${esc(tt(DX.fuel))}</h2><dl class="f-dl">
    <dt>${esc(tt(DX.burnt))}</dt><dd data-dbkg>${esc(fk.gap ? `${fk.kg} — ${fk.gap}` : fk.kg)}</dd>
    ${cruise ? `<dt>${esc(tt(DX.cruise))}</dt><dd>${esc(cruise)}</dd>` : ''}</dl>${phasesHtml(m, { tt, esc, lang, fuelText, wide, open: phasesOpen,
      track: !!m.track })}</section>` :
    `<section class="f-card" data-dbfuel><h2>${esc(tt(DX.fuel))}</h2><p class="fl-dbnone">${esc(tt(DX.noFuel))}</p></section>`;
  const cr = f.source === 'cr' && f.path ? `<p><button type="button" class="fl-dblink" data-do="open">${esc(f.crId ? tt(DX.report, { id: f.crId, d: dateTxt(f.date, lang) }) : tt(DX.reportNoId, { d: dateTxt(f.date, lang) }))}</button></p>` : '';
  return `<div class="fl-db" data-debrief>
    <p><button type="button" class="fl-dbback" data-do="dbback">← ${esc(tt(DX.back))}</button></p>
    <div class="f-card fl-dbhead"><b>${esc(head)}</b><p>${esc(when)}</p><p class="f-muted">${esc([f.type, f.reg].filter(Boolean).join(' '))}</p></div>
    ${verdict ? `<p class="fl-dbverdict" data-dbverdict><b>${esc(verdict)}</b></p>` : ''}
    ${concl ? `<p class="fl-dbconcl" data-dbconcl>${esc(concl)}</p>` : ''}
    ${land}${fuel}${how ? `<p class="f-muted fl-dbhow" data-dbhow>${esc(tt(how))}</p>` : ''}${cr}</div>`;
}
