// V3 aircraft — le groupe « Coûts » de la fiche d'un aéronef dans Flotte (SOG-0990, lot 3 ; SPEC § 3 bis L7 ; direction de l'ergonome,
// 30 déc. 2026) : sur la période choisie (le sélecteur du bloc « État des aéronefs » de Mes vols : ses valeurs et ses mots), les vols comptés,
// leurs heures de vol et leur coût : heures, carburant, et la maintenance tapée sur les évènements de la période, AJOUTÉE au total
// (l'utilisateur, 30 déc. 2026 : « il faut ajouter les coûts de maintenance ») ; ce qui manque, une ligne par cause (trois au plus), et une fois le
// chemin vers Réglages › Administration › « Coûts et maintenance » quand une cause est un réglage absent. Le calcul est fleet_costs.js ;
// les mots, ici seulement. Rien n'est écrit.
//   TX ; PERIODS ; costsHtml(ctx, { costs, period }) → le groupe ; COSTS_STYLE : son style, posé par l'hôte
//   flightCostHtml(ctx, cost) → le coût d'UN vol en <dt>/<dd>, pour le détail d'un vol de Mes vols (rien sans montant) ; FLIGHT_COST_STYLE
import '../../frame/lib/esc.js';
import {
  fmtDur
} from '../../frame/lib/time.js';

const esc = globalThis.FrameEsc,
  NB = '\u00a0';

export const TX = {
  legend: ['Coûts', 'Costs', 'Kosten', 'Costes'],
  // les mots du sélecteur de période du bloc « État des aéronefs » de Mes vols (flightlog/tracks_view.js), tels quels
  period: ['Période', 'Period', 'Zeitraum', 'Período'],
  d30: ['30 jours', '30 days', '30 Tage', '30 días'],
  d7: ['7 jours', '7 days', '7 Tage', '7 días'],
  year: ['Cette année', 'This year', 'Dieses Jahr', 'Este año'],
  all: ['Tout', 'All', 'Alles', 'Todo'],
  noFlight: ['Aucun vol sur cette période.', 'No flight in this period.', 'Kein Flug in diesem Zeitraum.',
    'Ningún vuelo en este periodo.'
  ],
  flight1: ['1 vol', '1 flight', '1 Flug', '1 vuelo'],
  flightN: ['{n} vols', '{n} flights', '{n} Flüge', '{n} vuelos'],
  // la forme de l'état des aéronefs (fleet_state_read.js, « {h} de vol »)
  flown: ['{h} de vol', '{h} flown', '{h} Flugzeit', '{h} de vuelo'],
  atLeast: ['au moins {c}', 'at least {c}', 'mindestens {c}', 'al menos {c}'],
  hours: ['heures {c}', 'hours {c}', 'Stunden {c}', 'horas {c}'],
  fuel: ['carburant {c}', 'fuel {c}', 'Kraftstoff {c}', 'combustible {c}'],
  // la maintenance de la période, troisième part du total (l'utilisateur, 30 déc. 2026), son nombre d'évènements entre parenthèses
  maint1: ['maintenance {c} (1 évènement)', 'maintenance {c} (1 event)', 'Wartung {c} (1 Ereignis)', 'mantenimiento {c} (1 evento)'],
  maintN: ['maintenance {c} ({n} évènements)', 'maintenance {c} ({n} events)', 'Wartung {c} ({n} Ereignisse)',
    'mantenimiento {c} ({n} eventos)'
  ],
  // ce qui manque, par cause (le nombre de vols) ; la cause d'un réglage absent mène une fois à « Coûts et maintenance »
  hourly1: ['1 vol sans coût des heures\u202f: coût horaire non réglé', '1 flight without an hours cost: no hourly cost set',
    '1 Flug ohne Stundenkosten: keine Stundenkosten eingestellt', '1 vuelo sin coste de horas: coste por hora no ajustado'
  ],
  hourlyN: ['{n} vols sans coût des heures\u202f: coût horaire non réglé', '{n} flights without an hours cost: no hourly cost set',
    '{n} Flüge ohne Stundenkosten: keine Stundenkosten eingestellt', '{n} vuelos sin coste de horas: coste por hora no ajustado'
  ],
  price1: ['1 vol sans coût du carburant\u202f: prix du carburant non réglé', '1 flight without a fuel cost: no fuel price set',
    '1 Flug ohne Kraftstoffkosten: kein Kraftstoffpreis eingestellt',
    '1 vuelo sin coste de combustible: precio del combustible no ajustado'
  ],
  priceN: ['{n} vols sans coût du carburant\u202f: prix du carburant non réglé', '{n} flights without a fuel cost: no fuel price set',
    '{n} Flüge ohne Kraftstoffkosten: kein Kraftstoffpreis eingestellt',
    '{n} vuelos sin coste de combustible: precio del combustible no ajustado'
  ],
  density1: ['1 vol sans coût du carburant\u202f: densité du carburant inconnue', '1 flight without a fuel cost: fuel density not known',
    '1 Flug ohne Kraftstoffkosten: Kraftstoffdichte unbekannt', '1 vuelo sin coste de combustible: densidad del combustible desconocida'
  ],
  densityN: ['{n} vols sans coût du carburant\u202f: densité du carburant inconnue',
    '{n} flights without a fuel cost: fuel density not known',
    '{n} Flüge ohne Kraftstoffkosten: Kraftstoffdichte unbekannt',
    '{n} vuelos sin coste de combustible: densidad del combustible desconocida'
  ],
  fuel1: ['1 vol sans carburant noté dans son compte rendu', '1 flight with no fuel noted in its report',
    '1 Flug ohne im Bericht notierten Kraftstoff', '1 vuelo sin combustible anotado en su informe'
  ],
  fuelN: ['{n} vols sans carburant noté dans leur compte rendu', '{n} flights with no fuel noted in their report',
    '{n} Flüge ohne im Bericht notierten Kraftstoff', '{n} vuelos sin combustible anotado en su informe'
  ],
  block1: ['1 vol sans heures de bloc dans son compte rendu', '1 flight with no block times in its report',
    '1 Flug ohne Blockzeiten im Bericht', '1 vuelo sin horas de calzos en su informe'
  ],
  blockN: ['{n} vols sans heures de bloc dans leur compte rendu', '{n} flights with no block times in their report',
    '{n} Flüge ohne Blockzeiten im Bericht', '{n} vuelos sin horas de calzos en su informe'
  ],
  // le coût d'UN vol, dans son détail de Mes vols : le libellé, puis ce qui manque, sans nombre de vols ni lien (l'ergonome, 30 déc. 2026 :
  // le pilote n'y peut rien, le chemin vers les réglages vit sur la fiche de Flotte)
  oneLabel: ['Coût', 'Cost', 'Kosten', 'Coste'],
  one_hourly: ['Coût horaire non réglé.', 'No hourly cost set.', 'Keine Stundenkosten eingestellt.', 'Coste por hora no ajustado.'],
  one_price: ['Prix du carburant non réglé.', 'No fuel price set.', 'Kein Kraftstoffpreis eingestellt.',
    'Precio del combustible no ajustado.'
  ],
  one_density: ['Densité du carburant inconnue.', 'Fuel density not known.', 'Kraftstoffdichte unbekannt.',
    'Densidad del combustible desconocida.'
  ],
  one_fuel: ['Aucun carburant noté dans le compte rendu.', 'No fuel noted in the report.', 'Kein Kraftstoff im Bericht notiert.',
    'Ningún combustible anotado en el informe.'
  ],
  one_block: ['Aucune heure de bloc dans le compte rendu.', 'No block times in the report.', 'Keine Blockzeiten im Bericht.',
    'Ninguna hora de calzos en el informe.'
  ],
  // un compte rendu illisible : ses vols manquent au total (fleet_state_read.js)
  unread1: ['1 compte rendu illisible\u202f: ses vols ne sont pas comptés', '1 unreadable report: its flights are not counted',
    '1 unlesbarer Bericht: seine Flüge werden nicht gezählt', '1 informe ilegible: sus vuelos no se cuentan'
  ],
  unreadN: ['{n} comptes rendus illisibles\u202f: leurs vols ne sont pas comptés',
    '{n} unreadable reports: their flights are not counted',
    '{n} unlesbare Berichte: ihre Flüge werden nicht gezählt', '{n} informes ilegibles: sus vuelos no se cuentan'
  ],
  // le titre de la carte de Réglages (frame/settings/admin_links.js), tel quel
  settings: ['Coûts et maintenance', 'Costs and maintenance', 'Kosten und Wartung', 'Costes y mantenimiento']
};
/** Les périodes, dans l'ordre et sous les valeurs du sélecteur des trajets de Mes vols. */
export const PERIODS = ['30d', '7d', 'year', 'all'];
const WORD = {
  '30d': 'd30',
  '7d': 'd7',
  year: 'year',
  all: 'all'
};
/** Les causes qu'un réglage de la compagnie lève (le lien vers « Coûts et maintenance »). */
const SETTING = new Set(['hourly', 'price', 'density']);
const SETTINGS_HREF = '#settings?card=admin&panel=costs';

/** Un montant dans la forme de la langue, sans décimale (la forme de l'historique), sa monnaie en code ; le nombre seul sans monnaie. */
function money(ctx, v, currency) {
  const n = Number(v).toLocaleString({
    en: 'en-GB',
    de: 'de-DE',
    es: 'es-ES'
  } [ctx.lang?.() || 'fr'] || 'fr-FR', {
    maximumFractionDigits: 0
  }).replace(/[\s\u202f]/g, NB);
  return currency ? `${n}${NB}${currency}` : n;
}

/** Le groupe « Coûts » (voir l'en-tête) ; costs : aircraftCosts de fleet_costs.js, null tant que l'état n'est pas lu (rien n'est dessiné). */
export function costsHtml(ctx, {
  costs = null,
  period = '30d'
} = {}) {
  if (!costs) return '';
  const t = (row, v) => ctx.t(row, v),
    c = costs,
    cur = c.currency,
    opts = PERIODS.map(p => `<option value="${p}"${p === period ? ' selected' : ''}>${esc(t(TX[WORD[p]]))}</option>`).join(''),
    head = `<div class="ac-chead"><h3>${esc(t(TX.legend))}</h3><select data-k="acperiod" aria-label="${esc(t(TX.period))}">${opts}</select></div>`;
  const lines = [];
  // la maintenance de la période, une part du total ; un zéro se tait
  const maint = c.maintenanceCount && c.maintenance ? t(c.maintenanceCount === 1 ? TX.maint1 : TX.maintN, {
    c: money(ctx, c.maintenance, cur),
    n: c.maintenanceCount
  }) : '';
  if (!c.count) {
    lines.push(`<p class="f-muted" data-cost-none>${esc(t(TX.noFlight))}</p>`);
    if (maint) lines.push(`<p class="ac-cline f-muted" data-cost-parts><span>${esc(maint)}</span></p>`);
  } else {
    const sum = c.total,
      total = sum || c.partial ? money(ctx, sum, cur) : '',
      // morceaux insécables ; un zéro se tait, sauf quand il est l'information (rien de compté : le total ne se dit pas du tout)
      bits = [t(c.count === 1 ? TX.flight1 : TX.flightN, {
        n: c.count
      }), c.minutes > 0 ? t(TX.flown, {
        h: fmtDur(c.minutes).replace(/ /g, NB)
      }) : '', sum ? c.partial ? t(TX.atLeast, {
        c: total
      }) : total : ''].filter(Boolean),
      parts = [c.hours ? t(TX.hours, {
        c: money(ctx, c.hours, cur)
      }) : '', c.fuel ? t(TX.fuel, {
        c: money(ctx, c.fuel, cur)
      }) : '', maint].filter(Boolean);
    lines.push(`<p class="ac-cline" data-cost-flights>${bits.map(b => `<span>${esc(b)}</span>`).join('')}</p>`);
    if (parts.length) lines.push(`<p class="ac-cline f-muted" data-cost-parts>${parts.map(b => `<span>${esc(b)}</span>`).join('')}</p>`);
  }
  // ce qui manque : les causes les plus fréquentes d'abord, trois au plus ; le chemin vers Réglages une fois, sous elles
  // un compte rendu illisible n'est jamais coupé des trois (Sécurisation, 30 déc. 2026) : il prend la troisième place s'il n'y est pas
  const all = Object.entries(c.missing || {}).sort((x, y) => y[1] - x[1]),
    causes = all.slice(0, 3),
    unread = all.find(([k]) => k === 'unread');
  if (unread && !causes.includes(unread)) causes.splice(2, 1, unread);
  if (causes.length) {
    lines.push(`<ul class="ac-cmiss" data-cost-missing>${causes.map(([k, n]) => `<li data-cause="${esc(k)}">${esc(t(TX[`${k}${n === 1 ? 1 : 'N'}`], { n }))}</li>`).join('')}</ul>`);
    if (causes.some(([k]) => SETTING.has(k))) lines.push(`<p class="ac-cline" data-cost-settings><a href="${SETTINGS_HREF}">→ ${esc(t(TX.settings))}</a></p>`);
  }
  return `<section class="ac-costs" data-costs>${head}${lines.join('')}</section>`;
}

/** Le coût d'UN vol (oneFlightCost de fleet_costs.js) en paire <dt>/<dd> du détail de Mes vols : le total (« au moins » quand une part
 *  manque), ses parts dessous, puis ce qui manque, une phrase courte par cause, sans lien. '' sans montant du tout (ni coût horaire ni prix
 *  du carburant réglés : la compagnie ne se sert pas de la fonction, la fiche de Flotte dit les causes une fois), et sans coût (vol hors
 *  flotte, d'une autre compagnie, perso, avant l'acquisition, état pas encore lu). */
export function flightCostHtml(ctx, c) {
  if (!c || c.total === null) return '';
  const t = (row, v) => ctx.t(row, v),
    cur = c.currency || '',
    parts = [];
  if (c.hours !== null) parts.push(`<span>${esc(t(TX.hours, { c: money(ctx, c.hours, cur) }))}</span>`);
  if (c.fuel !== null) parts.push(`<span>${esc(t(TX.fuel, { c: money(ctx, c.fuel, cur) }))}</span>`);
  const total = money(ctx, c.total, cur),
    miss = c.missing.map(k => `<span data-cause="${esc(k)}">${esc(t(TX[`one_${k}`]))}</span>`).join('');
  return `<dt>${esc(t(TX.oneLabel))}</dt><dd class="ac-cone" data-flcost><span class="ac-cline" data-cost-flights><span>${esc(c.missing.length ?
    t(TX.atLeast, { c: total }) : total)}</span></span><span class="ac-cline f-muted" data-cost-parts>${parts.join('')}</span>${miss ?
    `<span class="ac-cmiss" data-cost-missing>${miss}</span>` : ''}</dd>`;
}

export const COSTS_STYLE = `[data-module="aircraft"] .ac-costs{margin:12px 0;padding-top:8px;border-top:1px solid var(--sog-border)}
[data-module="aircraft"] .ac-chead{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px}
[data-module="aircraft"] .ac-chead h3{margin:0}
[data-module="aircraft"] .ac-cline{display:flex;flex-wrap:wrap;gap:0 1em;margin:6px 0}
[data-module="aircraft"] .ac-cline>span{white-space:nowrap}
[data-module="aircraft"] .ac-cmiss{margin:6px 0;padding-left:1.2em;color:var(--sog-muted);font-size:var(--sog-size-s)}`;
/** Le style du coût d'un vol, posé par Mes vols : ses lignes l'une sous l'autre, les morceaux insécables. */
export const FLIGHT_COST_STYLE = `.ac-cone>span{display:block}
.ac-cone .ac-cline{display:flex;flex-wrap:wrap;gap:0 1em;margin:0}
.ac-cone .ac-cline>span{white-space:nowrap}
.ac-cone .ac-cmiss{color:var(--sog-muted);font-size:var(--sog-size-s)}
.ac-cone .ac-cmiss>span{display:block}`;
