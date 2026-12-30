// V3 fuel — le chargement à l'écran (SPEC « Chargement ») : les textes [fr, en, de, es], le HTML du bloc « Chargement » de l'étape « Vol » (deux
// curseurs : Passagers et Emport de carburant), sa mise à jour SUR PLACE et la phrase de la barre du résultat rouge. Ce fichier ne lit ni
// n'écrit rien : le calcul est modules/fuel/load.js, le module lui passe le modèle (FuelLoad.view) et ses aides d'affichage.
//
// API : TX ; CSS ; draw(root, h, v, force) ; capLine(h, v) ; parseBox(text).
//   h = { tt (la traduction du module), esc, lang, hasCap (la capacité est connue : une piste pour l'emport), unit ('kg' | 'lb' : l'unité affichée), disp (kg → nombre affiché, arrondi), kgTxt (une masse en
//   kg → « 4 350 kg », dans l'unité affichée), step (le pas du curseur d'emport, unité affichée), paxKg }.
//   v = le modèle de FuelLoad.view.
//
// Règles : le bloc n'est reconstruit que si sa forme change (langue, unité, capacité connue ou non) — jamais pendant un geste : le curseur garde
// le doigt ; tout le reste (valeur, couleur, phrase, repère du devis) se met à jour sur place, une valeur inchangée n'est pas réécrite. Un rouge
// ne va jamais sans sa phrase.

// la fine insécable avant « : » (typographie française, cadre du dépôt)
const NN = '\u202f';

import {
  CSS as ACS_CSS
} from './aircraft_state_ctl.js'; // les lignes de l'état de l'aéronef, posées dans ce bloc et sous l'aéronef (SOG-0992)

export const TX = {
  title: ['Chargement', 'Load', 'Beladung', 'Carga'],
  pax: ['Passagers', 'Passengers', 'Passagiere', 'Pasajeros'],
  fuel: ['Emport de carburant', 'Fuel carried', 'Mitgeführter Kraftstoff', 'Combustible embarcado'],
  // la case à côté de l'étiquette : la valeur exacte
  paxBox: ['Passagers : valeur exacte', 'Passengers: exact value', 'Passagiere: genauer Wert', 'Pasajeros: valor exacto'],
  fuelBox: ['Emport : valeur exacte', 'Fuel carried: exact value', 'Kraftstoff: genauer Wert', 'Combustible: valor exacto'],
  // sous les passagers : le forfait, le dépassement, l'absence de masse à vide
  paxKg: ['{kg} · {p} par passager, forfait', '{kg} · {p} per passenger, flat allowance', '{kg} · {p} pro Passagier, Pauschale',
    '{kg} · {p} por pasajero, estimación fija'
  ],
  paxOver: [`Masse sans carburant dépassée de {v}${NN}: {n} au plus.`, 'Zero-fuel mass exceeded by {v}: {n} at most.',
    'Masse ohne Kraftstoff um {v} überschritten: höchstens {n}.', 'Masa sin combustible superada en {v}: {n} como máximo.'
  ],
  paxNoEmpty: [`Masse à vide du type inconnue${NN}: masses non calculées`, 'Empty mass of the type unknown: masses not calculated',
    'Leermasse des Typs unbekannt: Massen nicht berechnet', 'Masa en vacío del tipo desconocida: masas no calculadas'
  ],
  paxFit: ['{n} au plus', '{n} at most', 'höchstens {n}', '{n} como máximo'],
  paxNoLimit: ['Masse maximale sans carburant inconnue', 'Maximum zero-fuel mass unknown', 'Maximale Masse ohne Kraftstoff unbekannt',
    'Masa máxima sin combustible desconocida'
  ],
  cargo: [`Fret de la mission${NN}: {kg}`, 'Mission cargo: {kg}', 'Fracht des Einsatzes: {kg}', 'Carga de la misión: {kg}'],
  // sous l'emport
  follows: [`Suit le devis${NN}: {kg}.`, 'Follows the quote: {kg}.', 'Folgt der Berechnung: {kg}.', 'Sigue el cálculo: {kg}.'],
  below: [`Sous le devis${NN}: il manque {kg}.`, 'Below the quote: {kg} missing.', 'Unter der Berechnung: {kg} fehlen.',
    'Por debajo del cálculo: faltan {kg}.'
  ],
  more: ['{kg} de plus que le devis.', '{kg} more than the quote.', '{kg} mehr als die Berechnung.', '{kg} más que el cálculo.'],
  equal: ['Égal au devis.', 'Equal to the quote.', 'Wie die Berechnung.', 'Igual al cálculo.'],
  full: ['Réservoirs pleins : il manque {kg}.', 'Tanks full: {kg} missing.', 'Tanks voll: {kg} fehlen.',
    'Depósitos llenos: faltan {kg}.'
  ],
  // une valeur tapée au-delà de la capacité est gardée telle quelle, marquée ; le devis, lui, n'en prend que la capacité
  overTyped: [`Au-delà de la capacité${NN}: {kg} au plus (le devis retient la capacité).`, 'Beyond the capacity: {kg} at most (the quote keeps the capacity).',
    'Über der Kapazität: höchstens {kg} (die Berechnung nimmt die Kapazität).',
    'Por encima de la capacidad: {kg} como máximo (el cálculo toma la capacidad).'
  ],
  heavyTow: ['Masse au décollage dépassée de {kg}.', 'Take-off mass exceeded by {kg}.', 'Startmasse um {kg} überschritten.',
    'Masa al despegue superada en {kg}.'
  ],
  heavyLdw: ['Masse à l’atterrissage dépassée de {kg}.', 'Landing mass exceeded by {kg}.', 'Landemasse um {kg} überschritten.',
    'Masa al aterrizaje superada en {kg}.'
  ],
  back: ['Revenir au devis', 'Back to the quote', 'Zurück zur Berechnung', 'Volver al cálculo'],
  max: ['max {kg}', 'max {kg}', 'max. {kg}', 'máx. {kg}'],
  capUnknown: ['capacité inconnue', 'capacity unknown', 'Kapazität unbekannt', 'capacidad desconocida'],
  tick: ['Devis : {kg}', 'Quote: {kg}', 'Berechnung: {kg}', 'Cálculo: {kg}'],
  // la barre du résultat rouge : le devis demande plus que ce que les réservoirs reçoivent
  overCap: ['Le devis dépasse la capacité : {b} pour {u} utilisables.', 'The quote exceeds the capacity: {b} for {u} usable.',
    'Die Berechnung übersteigt die Kapazität: {b} bei {u} nutzbar.', 'El cálculo supera la capacidad: {b} para {u} utilizables.'
  ]
};

/** Le style du bloc (jetons du cadre : --sog-accent, --sog-err, --sog-border…). Le bloc est son propre conteneur : sa largeur décide de la
 *  disposition (téléphone : étiquette et case, piste, phrase ; à partir de 440 px : UNE rangée par curseur, la phrase dessous). */
export const CSS = `${ACS_CSS}
[data-module="fuel"] .fu-load{container-type:inline-size;margin:0 0 8px}
[data-module="fuel"] .fu-loadhead{margin:0 0 4px;font-size:var(--sog-size-xs);letter-spacing:.06em;text-transform:uppercase;color:var(--sog-muted);font-weight:600}
[data-module="fuel"] .fu-sl{margin-bottom:6px}
[data-module="fuel"] .fu-sl[hidden]{display:none}
[data-module="fuel"] .fu-sltop{display:flex;align-items:center;justify-content:space-between;gap:8px}
[data-module="fuel"] .fu-sltop label{margin:0}
[data-module="fuel"] .fu-slval{display:flex;align-items:center;justify-content:flex-end;gap:6px;color:var(--sog-muted);font-size:var(--sog-size-s)}
[data-module="fuel"] .fu-slval input{width:6.5em;min-height:34px;padding:2px 8px;text-align:right;font-weight:700;font-variant-numeric:tabular-nums}
[data-module="fuel"] .fu-sltrack{position:relative;--c:var(--sog-accent)}
[data-module="fuel"] .fu-sltrack[hidden]{display:none}
/* la piste est fine (8 px), la zone qui prend le doigt fait la hauteur tactile du cadre */
[data-module="fuel"] .fu-sltrack input[type=range]{-webkit-appearance:none;appearance:none;display:block;width:100%;height:var(--sog-touch,44px);margin:0;padding:0;background:transparent;border:0;box-shadow:none;accent-color:var(--c)}
/* sur un écran tactile le curseur lui-même fait 44 px de haut au moins, même en densité compacte (28 px sur un grand écran) : c'est la hauteur de l'élément qui prend le doigt, pas la piste dessinée */
@media (pointer:coarse){
  [data-module="fuel"] .fu-sltrack input[type=range]{height:max(44px,var(--sog-touch,44px))}
}
[data-module="fuel"] .fu-sltrack input[type=range]::-webkit-slider-runnable-track{height:8px;border-radius:4px;background:linear-gradient(to right,var(--c) 0,var(--c) var(--p,0%),var(--sog-border) var(--p,0%),var(--sog-border) 100%)}
[data-module="fuel"] .fu-sltrack input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:24px;height:24px;margin-top:-8px;border-radius:50%;background:var(--sog-surface);border:3px solid var(--c);box-shadow:0 1px 3px rgba(0,0,0,.25)}
[data-module="fuel"] .fu-sltrack input[type=range]::-moz-range-track{height:8px;border-radius:4px;background:linear-gradient(to right,var(--c) 0,var(--c) var(--p,0%),var(--sog-border) var(--p,0%),var(--sog-border) 100%)}
[data-module="fuel"] .fu-sltrack input[type=range]::-moz-range-thumb{width:18px;height:18px;border-radius:50%;background:var(--sog-surface);border:3px solid var(--c)}
[data-module="fuel"] .fu-sltrack input[type=range]:focus-visible{outline:2px solid var(--c);outline-offset:-2px}
/* le repère du devis sur la piste de l'emport (la moitié de la boule de chaque côté) */
[data-module="fuel"] .fu-tick{position:absolute;top:calc(50% - 8px);width:2px;height:16px;margin-left:-1px;background:var(--sog-fg);pointer-events:none}
[data-module="fuel"] .fu-sl[data-bad]{--c:var(--sog-err)}
[data-module="fuel"] .fu-sl[data-bad] .fu-sltrack{--c:var(--sog-err)}
[data-module="fuel"] .fu-sl[data-bad] .fu-slval input{border-color:var(--sog-err);color:var(--sog-err)}
[data-module="fuel"] .fu-slsay{display:grid;gap:0}
[data-module="fuel"] .fu-say{margin:0;display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:var(--sog-size-xs);line-height:1.3;color:var(--sog-muted)}
[data-module="fuel"] .fu-say[hidden]{display:none}
[data-module="fuel"] .fu-say>span:last-child:not(:first-child){white-space:nowrap}
[data-module="fuel"] .fu-sl[data-bad] .fu-say>[data-say]{color:var(--sog-err);font-weight:600}
[data-module="fuel"] .fu-say .fu-linkbtn{min-height:0;padding:0 2px;white-space:nowrap}
@container (min-width: 440px){
  [data-module="fuel"] .fu-sl{display:grid;grid-template-columns:150px minmax(0,1fr) 138px;align-items:center;column-gap:12px;margin-bottom:4px}
  [data-module="fuel"] .fu-sltop{display:contents}
  [data-module="fuel"] .fu-sltop>label{grid-column:1;grid-row:1}
  [data-module="fuel"] .fu-sltrack{grid-column:2;grid-row:1}
  [data-module="fuel"] .fu-slval{grid-column:3;grid-row:1}
  [data-module="fuel"] .fu-slsay{grid-column:2 / -1;grid-row:2}
}
/* la barre du résultat quand le devis dépasse la capacité : bordure et chiffre dans le rouge d'erreur du cadre, la phrase sous le chiffre */
[data-module="fuel"] .fu-result[data-overcap]{border:2px solid var(--sog-err);background:color-mix(in srgb,var(--sog-err) 9%,var(--sog-surface))}
[data-module="fuel"] .fu-result[data-overcap] .fu-big{color:var(--sog-err)}
[data-module="fuel"] .fu-result .fu-capline{font-weight:600;font-size:var(--sog-size-s);margin:2px 0 4px}
`;

/** Le texte d'une case de saisie → un entier ≥ 0 (les espaces, fines insécables et autres signes sont ignorés) ; null si rien de lisible. */
export function parseBox(text) {
  const d = String(text ?? '').replace(/\D/g, '');
  return d ? parseInt(d, 10) : null;
}

/** Une rangée de curseur : étiquette liée à la piste (for), case de la valeur exacte, piste, phrase (aria-describedby). */
function row(h, k, label, boxLabel, unitTxt, track) {
  const {
    tt,
    esc
  } = h;
  return `<div class="fu-sl" data-sl="${k}" hidden>
    <div class="fu-sltop"><label for="fu-ld${k}">${esc(tt(label))}</label><span class="fu-slval"><input data-k="ld${k}n" id="fu-ld${k}n" inputmode="numeric" autocomplete="off" aria-label="${esc(tt(boxLabel))}">${unitTxt ? esc(unitTxt) : ''}</span></div>
    <div class="fu-sltrack" data-track${track ? '' : ' hidden'}><input type="range" data-k="ld${k}" id="fu-ld${k}" min="0" aria-describedby="fu-ld${k}say">${k === 'fuel' ? '<span class="fu-tick" data-tick aria-hidden="true"></span>' : ''}</div>
    <div class="fu-slsay" id="fu-ld${k}say"><p class="fu-say"><span data-say></span><span data-max></span></p>${k === 'pax' ? '<p class="fu-say" data-cargo hidden><span></span></p>' : ''}</div>
  </div>`;
}

/** Le squelette du bloc : sa forme ne dépend que de la langue, de l'unité et de la capacité connue ou non (pas de piste sans capacité). */
function skeleton(h, v) {
  return `<h3 class="fu-loadhead">${h.esc(h.tt(TX.title))}</h3>${row(h, 'pax', TX.pax, TX.paxBox, '', true)}${row(h, 'fuel', TX.fuel, TX.fuelBox, h.unit, h.hasCap)}`;
}

/** Écrit un texte, seulement s'il change. */
const setText = (el, t) => {
  if (el && el.textContent !== t) el.textContent = t;
};

/** Écrit un HTML, seulement s'il change (une phrase qui porte « Revenir au devis »). */
const setHtml = (el, html) => {
  if (el && el.dataset.h !== html) {
    el.innerHTML = html;
    el.dataset.h = html;
  }
};

/** Un attribut, seulement s'il change. */
const setAttr = (el, k, val) => {
  if (el && el.getAttribute(k) !== String(val)) el.setAttribute(k, String(val));
};

/** La valeur d'une piste : posée seulement si elle diffère, avec la part remplie (--p) pour la couleur de la piste. */
function setRange(rng, value, max, step) {
  setAttr(rng, 'max', max);
  setAttr(rng, 'step', step);
  value = Math.min(value, max); // une valeur tapée au-delà de la piste : le curseur reste au bout (la case garde ce qui a été tapé)
  if (+rng.value !== value) rng.value = value;
  const p = max > 0 ? `${Math.min(100, Math.max(0, value / max * 100))}%` : '0%';
  if (rng.style.getPropertyValue('--p') !== p) rng.style.setProperty('--p', p);
}

/** La case de la valeur exacte : jamais réécrite pendant la frappe (le focus) sauf au geste qui vient d'elle (force). */
function setBox(inp, text, force) {
  if (inp && inp.value !== text && (force || document.activeElement !== inp)) inp.value = text;
}

/** Dessine le bloc dans root : le squelette si sa forme a changé, puis la mise à jour sur place (voir l'en-tête). force : 'pax' | 'fuel', la
 *  case dont la saisie vient d'être validée (sa valeur est reformulée même avec le focus). */
export function draw(root, h, v, force) {
  const key = JSON.stringify([h.lang, h.unit, !!h.hasCap]);
  if (root.dataset.key !== key) {
    root.innerHTML = skeleton(h, v);
    root.dataset.key = key;
  }
  const {
    tt
  } = h,
  q = s => root.querySelector(s),
    px = v.pax,
    pr = q('[data-sl="pax"]');
  // --- passagers : rouge quand IL fait dépasser la masse sans carburant ---
  pr.hidden = false;
  pr.toggleAttribute('data-bad', px.bad);
  setRange(pr.querySelector('input[type=range]'), px.value, px.sliderMax, 1);
  setAttr(pr.querySelector('[data-k="ldpaxn"]'), 'maxlength', String(px.boxMax).length);
  setBox(pr.querySelector('[data-k="ldpaxn"]'), String(px.value), force === 'pax');
  setText(pr.querySelector('[data-say]'), px.noEmpty ? tt(TX.paxNoEmpty) : px.bad ? tt(TX.paxOver, {
    v: h.kgTxt(px.overKg),
    n: px.fits
  }) : tt(TX.paxKg, {
    kg: h.kgTxt(px.loadKg - px.cargoKg),
    p: h.kgTxt(h.paxKg)
  }));
  setText(pr.querySelector('[data-max]'), px.known ? tt(TX.paxFit, {
    n: px.fits
  }) : px.noEmpty ? '' : tt(TX.paxNoLimit));
  const cg = pr.querySelector('[data-cargo]');
  cg.hidden = !(px.cargoKg > 0);
  if (!cg.hidden) setText(cg.firstChild, tt(TX.cargo, {
    kg: h.kgTxt(px.cargoKg)
  }));
  // --- emport : rouge sous le devis ou quand il fait dépasser une masse ---
  const fr = q('[data-sl="fuel"]'),
    f = v.fuel;
  fr.hidden = !f;
  if (!f) return;
  fr.toggleAttribute('data-bad', f.bad);
  const cap = f.capKg,
    capShown = cap != null ? h.disp(cap) : null,
    rng = fr.querySelector('input[type=range]'),
    shown = h.disp(f.valueKg),
    typed = f.typedKg != null ? h.disp(f.typedKg) : shown; // la case garde la valeur tapée au-delà de la capacité
  if (cap != null) {
    setRange(rng, shown, capShown, h.step);
    const tick = fr.querySelector('[data-tick]'),
      at = `calc(12px + (100% - 24px) * ${Math.min(1, f.requiredKg / cap)})`;
    if (tick.style.left !== at) tick.style.left = at;
    setAttr(tick, 'title', tt(TX.tick, {
      kg: h.kgTxt(f.requiredKg)
    }));
  }
  setBox(fr.querySelector('[data-k="ldfueln"]'), typed.toLocaleString(h.lang), force === 'fuel');
  const back = f.auto ? '' : ` <button type="button" class="fu-linkbtn" data-do="ldback">${h.esc(tt(TX.back))}</button>`,
    said = fuelSaid(h, f);
  setHtml(fr.querySelector('[data-say]'), `${h.esc(said)}${back}`);
  setText(fr.querySelector('[data-max]'), cap != null ? tt(TX.max, {
    kg: h.kgTxt(cap)
  }) : tt(TX.capUnknown));
}

/** La phrase sous l'emport (le bloc « Chargement » et le brief du vol la disent mot pour mot) : f = v.fuel de FuelLoad.view. */
export function fuelSaid(h, f) {
  const {
    tt
  } = h;
  return f.overTyped ? tt(TX.overTyped, {
    kg: h.kgTxt(f.capKg)
  }) : f.overCap ? tt(TX.full, {
    kg: h.kgTxt(f.requiredKg - (f.capKg ?? 0))
  }) : f.short ? tt(TX.below, {
    kg: h.kgTxt(f.missingKg)
  }) : f.heavy ? tt(f.heavy === 'tow' ? TX.heavyTow : TX.heavyLdw, {
    kg: h.kgTxt(f.heavyKg)
  }) : f.auto ? tt(TX.follows, {
    kg: h.kgTxt(f.requiredKg)
  }) : Math.round(f.moreKg) > 0 ? tt(TX.more, {
    kg: h.kgTxt(f.moreKg)
  }) : tt(TX.equal);
}

/** La phrase de la barre du résultat rouge : « Le devis dépasse la capacité : 9 400 kg pour 9 000 kg utilisables. » ; '' sinon. */
export function capLine(h, v) {
  const r = v?.result;
  return r?.overCap ? h.tt(TX.overCap, {
    b: h.kgTxt(r.requiredKg),
    u: h.kgTxt(r.capKg)
  }) : '';
}
