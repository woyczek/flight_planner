// V3 fuel — le plafond de l'aéronef (SOG-0562) : la valeur que « Auto » ne dépasse pas, la ligne sous le champ Niveau et le motif sur la
// carte d'une route au-dessus de lui. Sorti de module.js (règle « on extrait ce qu'on touche », SOG-0674), sans changer le comportement.
// Ce fichier ne lit ni n'écrit rien.
//
// API : ceilOf(C) → le plafond en pieds, ou null ; ceilLine(C, levelFt, type, tt) → « Au-dessus du plafond du {type} (FL…). » ou « » ;
//   ceilMotif(C, fl, tt) → « au-dessus du plafond (FL…) » ou « » ; C : le devis de module.js (sheet, perf) ; tt(rangée, valeurs) : la
//   traduction du module. ceilingsOf(C) → { declared, calc } (SOG-0674 : le plafond déclaré et la limite que le modèle calcule).
//   profileCeilings(C) → { declaredCeilingFt?, climbLimitFt? } (ce que Carburant écrit dans profile du vol). TX : les textes (profCeil et
//   profCalc : les mots du bord haut du profil vertical de la Carte, qui les importe d'ici : une seule source). overLine(C, levelFt, type, tt) →
//   « Pas de devis : au-dessus du plafond du {type} (FL…). » (la barre du résultat : un niveau au-dessus du plafond n'est jamais chiffré,
//   quote_calc.js) ou « ». markLevel(el, over) : la marque du champ Niveau au-dessus du plafond déclaré (K2858).
//   calcName(C, tt) → « Limite de montée calculée : FL… » (K2859 : le nom du trait rouge de la décision du niveau) ou « ».

export const TX = {
  lvlCeil: ['Au-dessus du plafond du {type} (FL{c}).', 'Above the ceiling of the {type} (FL{c}).',
    'Über der Dienstgipfelhöhe der {type} (FL{c}).',
    'Por encima del techo del {type} (FL{c}).'
  ],
  rAboveCeil: ['au-dessus du plafond (FL{c})', 'above the ceiling (FL{c})', 'über der Dienstgipfelhöhe (FL{c})',
    'por encima del techo (FL{c})'
  ],
  // SOG-0674 (l'ergonome, 26/11) : la limite que le modèle de performance calcule (le vario y tombe au vario résiduel) n'est jamais dite
  // « plafond » (ni « ceiling », « Dienstgipfelhöhe », « techo ») : ces mots restent au plafond déclaré ; les quatre langues, ses mots du 03/12
  lvlCalc: ['Au-dessus de la limite de montée calculée du {type} (FL{c}).', 'Above the calculated climb limit of the {type} (FL{c}).',
    'Über der berechneten Steiggrenze der {type} (FL{c}).', 'Por encima del límite de ascenso calculado del {type} (FL{c}).'
  ],
  lvlCalcD: ['Au-dessus de la limite de montée calculée du {type} (FL{c}) ; plafond déclaré : FL{d}.',
    'Above the calculated climb limit of the {type} (FL{c}); declared ceiling: FL{d}.',
    'Über der berechneten Steiggrenze der {type} (FL{c}); angegebene Dienstgipfelhöhe: FL{d}.',
    'Por encima del límite de ascenso calculado del {type} (FL{c}); techo declarado: FL{d}.'
  ],
  // la barre du résultat sans devis : les mots de sheet_gaps.js (« Pas de devis : … »), puis la ligne du plafond
  noQuote: ['Pas de devis\u202f: {w}', 'No quote: {w}', 'Keine Berechnung: {w}', 'Sin cálculo: {w}'],
  rAboveCalc: ['au-dessus de la limite de montée calculée (FL{c})', 'above the calculated climb limit (FL{c})',
    'über der berechneten Steiggrenze (FL{c})', 'por encima del límite de ascenso calculado (FL{c})'
  ],
  // SOG-0674 appliqué au profil vertical de la Carte (l'ergonome, 24/12) : la ligne du bord haut nomme la plus basse des deux limites par
  // les mots ci-dessus, entiers, dans la langue de l'écran ; {n} : le niveau (« FL121 »)
  profCeil: ['Plafond : {n}', 'Ceiling: {n}', 'Dienstgipfelhöhe: {n}', 'Techo: {n}'],
  profCalc: ['Limite de montée calculée : {n}', 'Calculated climb limit: {n}', 'Berechnete Steiggrenze: {n}',
    'Límite de ascenso calculado: {n}'
  ],
  // K2859 (l'ergonome, 23 déc. 2026) : le nom du trait rouge de la décision du niveau, à la place de la phrase sous le champ Niveau
  calcName: ['Limite de montée calculée\u202f: FL{c}', 'Calculated climb limit: FL{c}', 'Berechnete Steiggrenze: FL{c}',
    'Límite de ascenso calculado: FL{c}'
  ]
};

/** Un niveau de vol sur trois chiffres (« FL055 » s'écrit « 055 »). */
const fl3 = ft => String(Math.floor(ft / 100)).padStart(3, '0');

/** SOG-0562 : le plafond de l'aéronef, en pieds — le plus bas de celui de la fiche (cruise.ceilingFt) et de celui du modèle de
 *  performance (perf.ceiling : il lit le plafond EUROCONTROL du type) ; null sans l'un ni l'autre. */
export function ceilOf(C) {
  const v = [+C?.sheet?.cruise?.ceilingFt, +C?.perf?.ceiling].filter(x => x > 0);
  return v.length ? Math.min(...v) : null;
}

/** SOG-0674 (l'ergonome) : les deux limites d'un niveau, en pieds — declared, le plafond que la fiche DÉCLARE (cruise.ceilingFt), sinon
 *  le plafond EUROCONTROL du type (perf.ceilingGiven) ; calc, la limite de montée que le modèle de performance calcule (perf.modelCeiling),
 *  seulement quand elle est plus basse que le plafond déclaré ; null pour une limite absente. */
export function ceilingsOf(C) {
  const sheet = +C?.sheet?.cruise?.ceilingFt,
    given = +C?.perf?.ceilingGiven,
    model = +C?.perf?.modelCeiling,
    declared = sheet > 0 ? sheet : given > 0 ? given : null;
  return {
    declared,
    calc: model > 0 && (!declared || model < declared) ? model : null
  };
}

/** SOG-0694, SOG-0674 (l'ergonome, 24/12) : les deux limites que Carburant écrit dans profile du vol, chacune sous SON nom et au cent
 *  pieds — declaredCeilingFt, le plafond déclaré ; climbLimitFt, la limite de montée calculée, seulement quand elle reste plus basse que
 *  lui une fois arrondie. Une clé absente : pas de limite. La Carte trace la plus basse et la nomme (profCeil ou profCalc). */
export function profileCeilings(C) {
  const {
    declared,
    calc
  } = ceilingsOf(C),
    h = v => v > 0 ? Math.round(v / 100) * 100 : null,
    d = h(declared),
    l = h(calc),
    out = {};
  if (d) out.declaredCeilingFt = d;
  if (l && (!d || l < d)) out.climbLimitFt = l;
  return out;
}

/** SOG-0562 (l'ergonome) : sous le champ Niveau, toujours visible quand le niveau du vol (tapé, d'un OFP, de la fiche) dépasse une
 *  limite : au-dessus du plafond déclaré, « Au-dessus du plafond du {type} (FL{plafond}). » ; SOG-0674 : au-dessus de la seule limite que
 *  le modèle calcule, « Au-dessus de la limite de montée calculée du {type} (FL{c}) ; plafond déclaré : FL{d}. » — dit, jamais refusé ;
 *  « » sinon. */
export function ceilLine(C, levelFt, type, tt) {
  return limitsLine(ceilingsOf(C), levelFt, type, tt);
}

/** La ligne de ceilLine pour deux limites données { declared, calc } (pieds ou null) : celles du devis (ceilingsOf), ou celles qu'un profil
 *  réduit porte (overWords, la Carte). */
function limitsLine({
  declared,
  calc
}, levelFt, type, tt) {
  const lv = +levelFt || 0,
    t = String(type || '').toUpperCase().slice(0, 12);
  if (declared && lv > declared) return tt(TX.lvlCeil, {
    type: t,
    c: fl3(declared)
  });
  if (calc && lv > calc) return tt(declared ? TX.lvlCalcD : TX.lvlCalc, {
    type: t,
    c: fl3(calc),
    d: declared ? fl3(declared) : ''
  });
  return '';
}

/** SOG-0562 : sur la carte d'une route à un niveau (fl, en centaines de pieds) au-dessus du plafond déclaré : « au-dessus du plafond
 *  (FL…) » ; SOG-0674 : au-dessus de la seule limite calculée : « au-dessus de la limite de montée calculée (FL…) » ; « » sinon. */
export function ceilMotif(C, fl, tt) {
  const {
    declared,
    calc
  } = ceilingsOf(C);
  if (!Number.isInteger(fl)) return '';
  if (declared && fl * 100 > declared) return tt(TX.rAboveCeil, {
    c: fl3(declared)
  });
  return calc && fl * 100 > calc ? tt(TX.rAboveCalc, {
    c: fl3(calc)
  }) : '';
}

/** K2859 : le nom du trait rouge quand il est la limite de montée calculée (sous le plafond déclaré) : « Limite de montée calculée : FL131 » ;
 *  « » sans elle. */
export function calcName(C, tt) {
  const c = ceilingsOf(C).calc;
  return c ? tt(TX.calcName, {
    c: fl3(c)
  }) : '';
}

/** K2858 (l'ergonome, 23 déc. 2026 : jamais deux fois la même phrase) : le champ Niveau d'un niveau au-dessus du plafond déclaré porte la
 *  marque des champs marqués (aria-invalid), sans phrase dessous — la barre du résultat dit la cause ; la marque posée ici seulement est
 *  retirée ici (data-ceilmark : jamais celle d'une saisie invalide, entry_check.js). */
export function markLevel(el, over) {
  if (!el || !over && !el.hasAttribute('data-ceilmark')) return;
  el.toggleAttribute('data-ceilmark', over);
  if (over) el.setAttribute('aria-invalid', 'true');
  else el.removeAttribute('aria-invalid');
}

/** L'ergonome (23 déc. 2026, point c) : la barre du résultat d'un niveau au-dessus du plafond — « Pas de devis : » et la ligne du plafond
 *  (ceilLine), sa première lettre en minuscule ; « » sinon. */
export function overLine(C, levelFt, type, tt) {
  return noQuoteOf(ceilLine(C, levelFt, type, tt), tt);
}

/** Le profil RÉDUIT qu'écrit Carburant au-dessus du plafond déclaré (l'ergonome, 30/12) : aucun devis, donc ni chemin, ni repères, ni
 *  TOC / TOD, ni taux ; le champ fermé overCeil { levelFt, type } le distingue d'un profil calculé (la Carte trace les limites et le
 *  niveau demandé, la météo le lit comme l'absence de profil), et les deux limites sous leur nom (profileCeilings). null sinon. */
export function reducedProfile(C, type) {
  return C?.overCeil && +C.levelFt > 0 ? {
    overCeil: {
      levelFt: +C.levelFt,
      type: String(type || '').toUpperCase().slice(0, 12)
    },
    ...profileCeilings(C)
  } : null;
}

/** La phrase de la barre de Carburant (overLine) lue sur un profil réduit (reducedProfile) : « Pas de devis : au-dessus du plafond du
 *  {type} (FL…). » ; « » pour un autre profil. La Carte la dit sous sa coupe : les mêmes mots, une seule source. */
export function overWords(P, tt) {
  return P?.overCeil ? noQuoteOf(limitsLine({
    declared: +P.declaredCeilingFt || null,
    calc: +P.climbLimitFt || null
  }, P.overCeil.levelFt, P.overCeil.type, tt), tt) : '';
}

/** « Pas de devis : {la ligne, sa majuscule baissée} » ; « » sans ligne. */
function noQuoteOf(l, tt) {
  return l ? tt(TX.noQuote, {
    w: l.charAt(0).toLowerCase() + l.slice(1)
  }) : '';
}
