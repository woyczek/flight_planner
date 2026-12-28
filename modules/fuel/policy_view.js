// V3 fuel — ce que le devis dit de ses règles de carburant (SPEC § 3 bis) : les lignes du détail (réserve de route, réserve finale,
// supplément), le bloc « Repères » du pied du devis et le champ « Supplément ». Les règles elles-mêmes sont dans policy.js (pur) ; ici,
// seulement les phrases (quatre langues, produites à la source par le tt du module) et leur mise en tableau. Aucune écriture, aucun état :
// tout vient des arguments.
//
// API :
//   TEXTS (les rangées [fr, en, de, es], étalées dans TX de module.js),
//   rowsHtml(q, tt, esc, fuelTxt, unit, lang) → { cont, reserve, extra } : trois <tr> du détail (extra : '' sans supplément),
//   reperesHtml(q, tt, esc, fuelTxt, unit) → le bloc « Repères » (chaîne vide sans devis),
//   extraField(tt, esc, kg, eu, fromKg) → le champ « Supplément » de la boîte des réglages du devis (kg : la valeur gardée, fromKg : celle du cadre),
//   footDraw($, box, q, tt, fuelTxt, unit) → à chaque dessin du devis : les indications des champs « Réserve » et « Contingence » (la valeur que
//   le devis prend) et la source du supplément sous son champ.
// Le français met une espace fine insécable (U+202F) devant « : ».

export const TEXTS = {
  contPct: ['Réserve de route\u202f: {p} % de l\u2019étape', 'Contingency: {p} % of the trip', 'Streckenreserve: {p} % der Strecke',
    'Reserva de ruta: {p} % de la etapa'
  ],
  contPctSheet: ['Réserve de route\u202f: {p} % de l\u2019étape (fiche)', 'Contingency: {p} % of the trip (sheet)',
    'Streckenreserve: {p} % der Strecke (Datenblatt)', 'Reserva de ruta: {p} % de la etapa (ficha)'
  ],
  contHold: ['Réserve de route\u202f: {m} min d\u2019attente (minimum\u202f; {p} % de l\u2019étape donnerait {f})',
    'Contingency: {m} min of holding (minimum; {p} % of the trip would give {f})',
    'Streckenreserve: {m} min Warteschleife (Minimum; {p} % der Strecke ergäben {f})',
    'Reserva de ruta: {m} min de espera (mínimo; {p} % de la etapa daría {f})'
  ],
  resPiston: ['Réserve finale\u202f: {m} min (moteur à pistons)', 'Final reserve: {m} min (piston engine)',
    'Endreserve: {m} min (Kolbenmotor)', 'Reserva final: {m} min (motor de pistones)'
  ],
  resTurbine: ['Réserve finale\u202f: {m} min (turbine)', 'Final reserve: {m} min (turbine)', 'Endreserve: {m} min (Turbine)',
    'Reserva final: {m} min (turbina)'
  ],
  resSetting: ['Réserve finale\u202f: {m} min (votre réglage)', 'Final reserve: {m} min (your setting)',
    'Endreserve: {m} min (Ihre Einstellung)', 'Reserva final: {m} min (su ajuste)'
  ],
  resUnknown: ['Réserve finale\u202f: {m} min (moteur non renseigné)', 'Final reserve: {m} min (engine not given)',
    'Endreserve: {m} min (Triebwerk nicht angegeben)', 'Reserva final: {m} min (motor no indicado)'
  ],
  extraRowSheet: ['Supplément (de la fiche)', 'Extra fuel (from the sheet)', 'Zusatzmenge (aus dem Datenblatt)',
    'Combustible extra (de la ficha)'
  ],
  extraRowEntry: ['Supplément (saisi pour ce vol)', 'Extra fuel (entered for this flight)',
    'Zusatzmenge (für diesen Flug eingegeben)', 'Combustible extra (introducido para este vuelo)'
  ],
  extraLabel: ['Supplément de ce vol ({u})', 'Extra fuel for this flight ({u})', 'Zusatzmenge für diesen Flug ({u})',
    'Combustible extra de este vuelo ({u})'
  ],
  extraFromSheet: ['de la fiche', 'from the sheet', 'aus dem Datenblatt', 'de la ficha'],
  extraFromEntry: ['saisi pour ce vol', 'entered for this flight', 'für diesen Flug eingegeben', 'introducido para este vuelo'],
  extraNone: ['aucun', 'none', 'keine', 'ninguno'],
  reperes: ['Repères', 'Reference figures', 'Richtwerte', 'Referencias'],
  repTakeoff: ['Carburant minimum au décollage', 'Minimum fuel at take-off', 'Mindestmenge beim Start', 'Combustible mínimo al despegue'],
  repLanding: ['Carburant attendu à l\u2019atterrissage', 'Fuel expected at landing', 'Erwartete Menge bei der Landung',
    'Combustible previsto al aterrizaje'
  ],
  repDiversion: ['Carburant minimum du déroutement à destination', 'Minimum fuel for the diversion at destination',
    'Mindestmenge für die Ausweichung am Ziel', 'Combustible mínimo del desvío en destino'
  ],
  repHigh: ['vent inconnu\u202f: borne haute', 'wind unknown: high end', 'Wind unbekannt: obere Grenze',
    'viento desconocido: extremo alto'
  ],
  repLow: ['vent inconnu\u202f: borne basse', 'wind unknown: low end', 'Wind unbekannt: untere Grenze',
    'viento desconocido: extremo bajo'
  ],
  repAltn: ['dégagement {id} + réserve finale', 'alternate {id} + final reserve', 'Ausweichflugplatz {id} + Endreserve',
    'alternativo {id} + reserva final'
  ],
  repNoAltn: ['sans dégagement\u202f: la réserve finale', 'no alternate: the final reserve', 'ohne Ausweichflugplatz: die Endreserve',
    'sin alternativo: la reserva final'
  ],
  repAltnOff: ['dégagement non compté\u202f: la réserve finale', 'alternate not counted: the final reserve',
    'Ausweichflugplatz nicht gezählt: die Endreserve', 'alternativo no contado: la reserva final'
  ]
};

/** Le champ « Supplément » : sa valeur gardée en kg (vide : rien de saisi), dite dans l'unité du devis `eu` ; sa source se dit SOUS la grille des champs (footDraw) : dans
 *  l'étiquette du champ, elle l'agrandissait et décentrait la case de 12 px (F105 : chaque case centrée sur son libellé). */
export function extraField(tt, esc, kg, eu, fromKg) {
  const shown = Number.isFinite(+kg) && kg !== '' && kg !== null ? Math.round(fromKg(+kg, eu) * 10) / 10 : '';
  return `<label class="f-field">${esc(tt(TEXTS.extraLabel, { u: eu }))}<input data-k="extra" inputmode="decimal" value="${esc(shown)}"></label>`;
}

/** Les indications et la source du supplément, redites à chaque dessin du devis (voir l'en-tête). */
export function footDraw($, box, q, tt, fuelTxt, unit) {
  for (const [k, v] of [
      ['reserveMin', q?.reserveMin],
      ['contPct', q?.contingencyPct]
    ]) $(`[data-k="${k}"]`)?.setAttribute('placeholder', v ?? '');
  // la ligne de source : une sœur de la grille, juste après elle (la grille est redessinée par innerHTML, la ligne reste) ; pas de champ, pas de ligne
  let src = box.parentElement?.querySelector(':scope > [data-extrasrc]') || null;
  if (!box.querySelector('[data-k="extra"]')) return void src?.remove();
  if (!src) {
    src = box.ownerDocument.createElement('p');
    src.className = 'f-muted';
    src.dataset.extrasrc = '';
    box.after(src);
  }
  src.textContent = q?.extra > 0 ? `${fuelTxt(q.extra, unit)} · ${tt(TEXTS[q.extraSrc === 'sheet' ? 'extraFromSheet' : 'extraFromEntry'])}` : tt(TEXTS.extraNone);
}

const cell = (esc, label, fuel, attrs) => `<tr ${attrs}><td>${esc(label)}</td><td></td><td></td><td class="f-num">${fuel}</td></tr>`,
  // les pourcentages et les minutes sans zéro inutile (5, 7,5)
  nTxt = (n, lang) => (Math.round((+n || 0) * 10) / 10).toLocaleString(lang || undefined);

/** Les trois lignes du détail du devis (voir l'en-tête). */
export function rowsHtml(q, tt, esc, fuelTxt, unit, lang) {
  const hold = q.contingencyRule === 'hold',
    cont = hold ? tt(TEXTS.contHold, {
      m: nTxt(q.contingencyHoldMin, lang),
      p: nTxt(q.contingencyPct, lang),
      f: fuelTxt(q.contingencyPctFuel, unit)
    }) : tt(q.contingencySrc === 'sheet' ? TEXTS.contPctSheet : TEXTS.contPct, {
      p: nTxt(q.contingencyPct, lang)
    }),
    res = tt({
      setting: TEXTS.resSetting,
      piston: TEXTS.resPiston,
      turbine: TEXTS.resTurbine
    } [q.reserveSrc] || TEXTS.resUnknown, {
      m: nTxt(q.reserveMin, lang)
    });
  return {
    cont: cell(esc, cont, esc(fuelTxt(q.contingency, unit)), `data-controw="${hold ? 'hold' : 'pct'}"`),
    reserve: cell(esc, res, esc(fuelTxt(q.reserve, unit)), `data-reserverow="${esc(q.reserveSrc || 'unknown')}"`),
    extra: q.extra > 0 ? cell(esc, tt(q.extraSrc === 'sheet' ? TEXTS.extraRowSheet : TEXTS.extraRowEntry), esc(fuelTxt(q.extra, unit)),
      `data-extrarow="${q.extraSrc === 'sheet' ? 'sheet' : 'entry'}"`) : ''
  };
}

/** Les trois repères en données (le bloc « Repères » et le brief du vol les disent de la même façon) : [{ k ('takeoff' | 'landing' | 'diversion'),
 *  label (la phrase), fuel (la quantité, unité du devis), why (ce qui la qualifie : « vent inconnu : borne haute », le dégagement…) }] ; [] sans devis. */
export function reperesOf(q, tt) {
  const R = window.FuelPolicy?.reperes(q);
  if (!R) return [];
  const div = R.diversionKind === 'ok' ? tt(TEXTS.repAltn, {
    id: R.altnId
  }) : tt(R.diversionKind === 'none' ? TEXTS.repNoAltn : TEXTS.repAltnOff);
  return [{
    k: 'takeoff',
    label: tt(TEXTS.repTakeoff),
    fuel: R.takeoff,
    why: R.range ? tt(TEXTS.repHigh) : ''
  }, {
    k: 'landing',
    label: tt(TEXTS.repLanding),
    fuel: R.landing,
    why: R.range ? tt(TEXTS.repLow) : ''
  }, {
    k: 'diversion',
    label: tt(TEXTS.repDiversion),
    fuel: R.diversion,
    why: div
  }];
}

/** Le bloc « Repères » du pied du devis (voir l'en-tête) ; vide sans devis. */
export function reperesHtml(q, tt, esc, fuelTxt, unit) {
  const rows = reperesOf(q, tt);
  if (!rows.length) return '';
  const line = r => `<div data-rep="${r.k}"><span>${esc(r.label)}</span> <b>${esc(fuelTxt(r.fuel, unit))}</b>${r.why ? ` <span class="f-muted">(${esc(r.why)})</span>` : ''}</div>`;
  return `<div class="fu-reperes" data-reperes><h3>${esc(tt(TEXTS.reperes))}</h3>${rows.map(line).join('')}</div>`;
}
