// V3 fuel — les masses à l'écran (SPEC « Masses ») : les textes [fr, en, de, es] et le HTML de trois endroits : le bloc « Masses » du détail du devis et les avertissements des limites dépassées. Ce fichier ne lit
// ni n'écrit rien : le calcul est modules/fuel/mass.js, le module lui passe le devis (q.mass) et ses aides d'affichage.
//
// API : TX ; detailHtml(h, q, st, sources, fromMission) ; corrLine(h, q) ; warnHtml(h, q).
//   h = { tt (la traduction du module), esc, kgTxt (une masse en kg → « 61 200 kg », dans l'unité affichée) }.

// la fine insécable avant « : » et « ; » (typographie française, cadre du dépôt)
const NN = '\u202f';

export const TX = {
  title: ['Masses', 'Masses', 'Massen', 'Masas'],
  // la source du préremplissage : la mission du vol ; le passager et ses bagages sont un forfait, jamais une mesure
  loadMission: [`Mission${NN}: {m}`, 'Mission: {m}', 'Einsatz: {m}', 'Misión: {m}'],
  loadMissionBoth: [`Mission${NN}: {m} + {n} passagers × {p}, forfait`, 'Mission: {m} + {n} passengers × {p}, flat allowance',
    'Einsatz: {m} + {n} Passagiere × {p}, Pauschale', 'Misión: {m} + {n} pasajeros × {p}, estimación fija'
  ],
  loadMissionPax: [`Mission${NN}: {n} passagers × {p}, forfait`, 'Mission: {n} passengers × {p}, flat allowance',
    'Einsatz: {n} Passagiere × {p}, Pauschale', 'Misión: {n} pasajeros × {p}, estimación fija'
  ],
  // ce qui empêche le calcul : une phrase, et le devis reste celui d'avant
  noEmpty: [`Masse à vide du type inconnue${NN}: masses non calculées`, 'Empty mass of the type unknown: masses not calculated',
    'Leermasse des Typs unbekannt: Massen nicht berechnet', 'Masa en vacío del tipo desconocida: masas no calculadas'
  ],
  noLoad: [`Charge${NN}: aucune, masses non calculées`, 'Load: none, masses not calculated',
    'Zuladung: keine, Massen nicht berechnet', 'Carga: ninguna, masas no calculadas'
  ],
  // les quatre lignes ; « {v} / {l} max » quand la limite est connue
  zfm: ['Sans carburant', 'Zero fuel', 'Ohne Kraftstoff', 'Sin combustible'],
  tow: ['Au décollage', 'At take-off', 'Beim Start', 'Al despegue'],
  ldw: ['À l’atterrissage', 'At landing', 'Bei der Landung', 'Al aterrizaje'],
  loadLine: ['Charge', 'Load', 'Zuladung', 'Carga'],
  withMax: ['{v} / {l} max', '{v} / {l} max', '{v} / {l} max', '{v} / {l} máx.'],
  limits: [`limites${NN}: {s}`, 'limits: {s}', 'Grenzwerte: {s}', 'límites: {s}'],
  // une limite dépassée : ce que la masse compare, dit pour chacune (jamais bloquant)
  overZfm: ['Masse sans carburant ({v}) au-dessus de la MZFW ({l}).', 'Zero-fuel mass ({v}) above the MZFW ({l}).',
    'Masse ohne Kraftstoff ({v}) über der MZFW ({l}).', 'Masa sin combustible ({v}) por encima de la MZFW ({l}).'
  ],
  overTow: ['Masse au décollage ({v}) au-dessus de la MTOW ({l}).', 'Take-off mass ({v}) above the MTOW ({l}).',
    'Startmasse ({v}) über der MTOW ({l}).', 'Masa al despegue ({v}) por encima de la MTOW ({l}).'
  ],
  overLdw: ['Masse à l’atterrissage ({v}) au-dessus de la MLW ({l}).', 'Landing mass ({v}) above the MLW ({l}).',
    'Landemasse ({v}) über der MLW ({l}).', 'Masa al aterrizaje ({v}) por encima de la MLW ({l}).'
  ],
  overFuel: ['Carburant au bloc ({v}) au-dessus du carburant maximal du type ({l}).',
    'Block fuel ({v}) above the maximum fuel of the type ({l}).',
    'Block-Kraftstoff ({v}) über dem Höchstkraftstoff des Typs ({l}).',
    'Combustible en bloques ({v}) por encima del máximo del tipo ({l}).'
  ],
  // les limites inconnues : leur vérification n'est pas faite, et c'est dit
  unknownLimits: [`Limite inconnue, non vérifiée${NN}: {l}.`, 'Limit unknown, not checked: {l}.', 'Grenzwert unbekannt, nicht geprüft: {l}.',
    'Límite desconocido, no verificado: {l}.'
  ],
  limitNames: {
    zfm: ['MZFW', 'MZFW', 'MZFW', 'MZFW'],
    tow: ['MTOW', 'MTOW', 'MTOW', 'MTOW'],
    ldw: ['MLW', 'MLW', 'MLW', 'MLW'],
    fuel: ['carburant maximal', 'maximum fuel', 'Höchstkraftstoff', 'combustible máximo']
  },
  // la ligne de croisière du détail : la correction du débit par la masse (écart à la fiche, au début et à la fin de la croisière)
  corr: [`Croisière${NN}: débit corrigé de la masse${NN}: {a} au départ, {b} à l’arrivée`,
    'Cruise: fuel flow corrected for mass: {a} at the start, {b} at the end',
    'Reiseflug: Verbrauch massenkorrigiert: {a} am Anfang, {b} am Ende',
    'Crucero: consumo corregido por la masa: {a} al inicio, {b} al final'
  ],
  corrNoRef: [`Croisière${NN}: débit non corrigé de la masse${NN}: masses limites du type inconnues`,
    'Cruise: fuel flow not corrected for mass: limit masses of the type unknown',
    'Reiseflug: Verbrauch nicht massenkorrigiert: Grenzmassen des Typs unbekannt',
    'Crucero: consumo no corregido por la masa: masas límite del tipo desconocidas'
  ],
  corrNoModel: [`Croisière${NN}: débit non corrigé de la masse${NN}: modèle de performances absent`,
    'Cruise: fuel flow not corrected for mass: no performance model',
    'Reiseflug: Verbrauch nicht massenkorrigiert: kein Leistungsmodell',
    'Crucero: consumo no corregido por la masa: sin modelo de rendimiento'
  ]
};

/** Un écart relatif signé en pourcent entier : « +6 % », « −4 % » (le vrai signe moins). */
const pct = x => `${x < 0 ? '\u2212' : '+'}${Math.abs(Math.round(x * 100))}${NN}%`;

/** La ligne de la source de la charge (sous le tableau) : celle de la mission, le passager en forfait ; '' sans charge de mission. */
function sourceLine(h, load, fromMission) {
  if (!fromMission || !(load?.kg > 0)) return '';
  const m = load.cargoKg > 0 ? h.kgTxt(load.cargoKg) : '',
    n = load.passengers > 0 ? load.passengers : 0;
  return h.tt(m && n ? TX.loadMissionBoth : n ? TX.loadMissionPax : TX.loadMission, {
    m,
    n,
    p: h.kgTxt(h.paxKg)
  });
}

/** Les limites dépassées : une ligne d'avertissement par limite (la même forme que l'étape hors d'autonomie), jamais bloquante. */
export function warnHtml(h, q) {
  const over = (q?.mass?.kg?.checks || []).filter(c => c.over),
    row = {
      zfm: TX.overZfm,
      tow: TX.overTow,
      ldw: TX.overLdw,
      fuel: TX.overFuel
    };
  return over.map(c => `<div class="f-warn" data-massover="${c.k}">${h.esc(h.tt(row[c.k], { v: h.kgTxt(c.kg), l: h.kgTxt(c.limit) }))}</div>`).join('');
}

/** La ligne de croisière du détail : la correction du débit par la masse, ou pourquoi il n'est pas corrigé ; '' sans masses calculées.
 *  Rendue comme une rangée du tableau du détail. */
export function corrLine(h, q) {
  const c = q?.mass?.corr;
  if (!c) return '';
  const text = c.state === 'on' ? h.tt(TX.corr, {
    a: pct(c.depart),
    b: pct(c.arrive)
  }) : h.tt(c.state === 'noRef' ? TX.corrNoRef : TX.corrNoModel);
  return `<tr data-masscorr><td colspan="4" class="f-muted">${h.esc(text)}</td></tr>`;
}

/** Le bloc « Masses » du détail : st = 'ok' | 'noEmpty' | 'noLoad' (FuelMass.status) ; sans masses calculées, la phrase qui dit pourquoi ;
 *  sinon les quatre lignes (chacune « 61 200 kg / 62 500 kg max » quand sa limite est connue), la source des limites et celles qui manquent.
 *  sources : les noms des sources des limites (FuelMass.sourcesOf). */
export function detailHtml(h, q, st, sources, fromMission = false) {
  const head = `<h3 class="fu-masshead">${h.esc(h.tt(TX.title))}</h3>`;
  if (st !== 'ok' || !q?.mass) return `<div class="fu-masses" data-masses="${st}">${head}<p class="f-muted">${h.esc(h.tt(st === 'noLoad' ? TX.noLoad : TX.noEmpty))}</p></div>`;
  const {
    kg
  } = q.mass,
    by = Object.fromEntries(kg.checks.map(c => [c.k, c])),
    line = (k, label, v, c) => `<tr data-massrow="${k}"${c?.over ? ' class="f-warn"' : ''}><td>${h.esc(h.tt(label))}</td><td class="f-num">${h.esc(c?.limit ? h.tt(TX.withMax, { v: h.kgTxt(v), l: h.kgTxt(c.limit) }) : h.kgTxt(v))}</td></tr>`,
    unknown = kg.checks.filter(c => c.limit === null).map(c => h.tt(TX.limitNames[c.k])).join(', ');
  return `<div class="fu-masses" data-masses="ok">${head}<table class="f-table"><tbody>
    ${line('zfm', TX.zfm, kg.zfm, by.zfm)}${line('tow', TX.tow, kg.tow, by.tow)}${line('ldw', TX.ldw, kg.ldw, by.ldw)}${line('load', TX.loadLine, kg.load, null)}
  </tbody></table>${sourceLine(h, q.mass.load, fromMission) ? `<p class="f-muted" data-loadsrc>${h.esc(sourceLine(h, q.mass.load, fromMission))}</p>` : ''}${sources.length ? `<p class="f-muted" data-masssrc>${h.esc(h.tt(TX.limits, { s: sources.join(', ') }))}</p>` : ''}${unknown ? `<p class="f-muted" data-massunknown>${h.esc(h.tt(TX.unknownLimits, { l: unknown }))}</p>` : ''}</div>`;
}
