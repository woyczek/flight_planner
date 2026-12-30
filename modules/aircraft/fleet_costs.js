// V3 aircraft — le coût d'un vol et le total par aéronef sur une période (SOG-0990, lot 3 ; SPEC § 3 bis, L7). Module ES PUR : aucune
// lecture, aucun texte d'interface. Les vols sont ceux de flightlog/model.js fromReport (block en minutes, fuelUsed et fuelUnit du compte
// rendu), comptés par la règle de fleet_state.js (une fois par jour et heure, d'après l'acquisition) ; les coûts tapés sur les évènements
// viennent de fleet_history.js. Rien n'est deviné : une part qui manque n'est pas comptée, et sa cause est rendue. Aucune somme de la
// compagnie (la balance reste un point plus tard de la feuille de route).
//   ratesOf(sheet, settings) → { hourly, price, currency, density } : les valeurs qui servent — la fiche du type d'abord, puis la compagnie
//   flightCost(f, rates) → { hours, fuel, total, missing: [cause] } : une part null quand elle ne peut se calculer ; total = la somme des parts
//     connues (null sans aucune) ; causes : 'block' (pas d'heures de bloc), 'hourly' (pas de coût horaire), 'fuel' (pas de carburant noté),
//     'price' (pas de prix du carburant), 'density' (unité du compte rendu et du prix, l'une en masse, l'autre en volume, sans densité connue)
//   aircraftCosts({ aircraft, flights, sheet, settings, since, airline, personal, me }) → { count, minutes, hours, fuel, total (les VOLS :
//     heures + carburant + maintenance : l'utilisateur, 30 déc. 2026), maintenance, maintenanceCount (les coûts tapés sur ses évènements),
//     partial, missing: { cause: nombre de vols }, currency } pour UN aéronef ; since 'AAAA-MM-JJ' ('' : tout)
//   oneFlightCost({ aircraft, flight, sheet, settings, airline, personal, me }) → { hours, fuel, total, missing, currency } pour UN vol de
//     Mes vols, compté comme aircraftCosts le compte (de la compagnie, après l'acquisition) ; null s'il n'en est pas
//   periodSince(period, now) → 'AAAA-MM-JJ' | '' : le premier jour de '7d', '30d' (maintenant moins 7 ou 30 jours), 'year' ; '' pour
//     'all' — les bornes du sélecteur des trajets de Mes vols (stats/tracks.js periodStart)
import {
  normReg
} from './registry_read.js';
import {
  flightsByReg,
  ownFlights
} from './fleet_state.js';
import {
  eventsOf
} from './fleet_history.js';
import * as FU from '../../frame/lib/fuel_units.js';

/** Un nombre fini ≥ 0 d'une entrée non fiable (un nombre, ou un texte qui en écrit un), sinon null — jamais un zéro par défaut. */
const amount = v => (typeof v === 'number' || (typeof v === 'string' && v.trim() !== '')) && Number.isFinite(+v) && +v >= 0 && +v <= 1e9 ? +
  v :
  null;
const MASS = new Set(['kg', 'lb']),
  VOLUME = new Set(['L', 'USG']);
/** Le prix du carburant de la compagnie : { value, per: 'L' | 'kg' }, l'unité toujours avec la valeur ; null sinon. */
const priceOf = p => p && typeof p === 'object' && amount(p.value) !== null && (p.per === 'L' || p.per === 'kg') ? {
  value: amount(p.value),
  per: p.per
} : null;

/** Les valeurs qui servent au coût d'un vol de cet aéronef : la fiche du type d'abord (hourlyCost, la densité de son carburant), puis les
 *  réglages de la compagnie (hourlyCost, fuel.price, currency, fuel.density) ; la densité est la règle unique de frame/lib/fuel_units.js
 *  (fiche, compagnie, valeur type de la sorte), une sorte inconnue de la fiche ne prenant que la densité de la fiche. */
export function ratesOf(sheet, settings) {
  const sh = sheet && typeof sheet === 'object' ? sheet : null,
    st = settings && typeof settings === 'object' ? settings : null,
    kind = sh?.jetFuel === true ? 'jet' : sh?.jetFuel === false ? 'avgas' : '';
  return {
    hourly: amount(sh?.hourlyCost) ?? amount(st?.hourlyCost),
    price: priceOf(st?.fuel?.price),
    currency: typeof st?.currency === 'string' && /^[A-Z]{3}$/.test(st.currency) ? st.currency : '',
    density: FU.density(kind, {
      sheet: sh,
      airline: st
    })
  };
}

/** Le coût d'un vol (voir l'en-tête) ; les montants arrondis au centième. */
export function flightCost(f, rates) {
  const r = rates || {},
    missing = [],
    cents = v => v === null ? null : Math.round(v * 100) / 100,
    block = amount(f?.block);
  let hours = null,
    fuel = null;
  if (!block) missing.push('block');
  else if (r.hourly === null || r.hourly === undefined) missing.push('hourly');
  else hours = cents(block / 60 * r.hourly);
  const used = amount(f?.fuelUsed),
    unit = String(f?.fuelUnit || '');
  if (used === null || !FU.UNITS.includes(unit)) missing.push('fuel');
  else if (!r.price) missing.push('price');
  else if (unit === r.price.per) fuel = cents(used * r.price.value); // même unité : aucune densité
  else if (MASS.has(unit) && MASS.has(r.price.per) || VOLUME.has(unit) && VOLUME.has(r.price.per) || r.density) {
    // l'un en masse, l'autre en volume : la densité ; sinon kg ↔ lb, L ↔ USG, sans elle
    const kg = FU.toKg(used, unit, r.density),
      perKg = FU.pricePerKg(r.price, r.density);
    if (kg === null || perKg === null) missing.push('density');
    else fuel = cents(kg * perKg);
  } else missing.push('density');
  return {
    hours,
    fuel,
    total: hours === null && fuel === null ? null : cents((hours || 0) + (fuel || 0)),
    missing
  };
}

/** Le total d'un aéronef sur une période (voir l'en-tête). */
export function aircraftCosts({
  aircraft = null,
  flights = [],
  sheet = null,
  settings = null,
  since = '',
  airline = '',
  personal = false,
  me = ''
} = {}) {
  const reg = normReg(aircraft?.registration),
    rates = ratesOf(sheet, settings),
    ev = aircraft && typeof aircraft === 'object' ? eventsOf(aircraft) : [],
    acq = ev.filter(e => e.kind === 'acquisition').pop() || null,
    inPeriod = d => !since || String(d || '') >= since,
    list = reg ? ownFlights(flightsByReg(flights, {
      airline,
      personal,
      me
    }).get(reg), acq).filter(f => inPeriod(f.date)) : [],
    out = {
      count: list.length,
      minutes: 0,
      hours: 0,
      fuel: 0,
      maintenance: 0,
      maintenanceCount: 0,
      total: 0,
      partial: false,
      missing: {},
      currency: rates.currency
    };
  for (const f of list) {
    const c = flightCost(f, rates);
    out.minutes += amount(f.block) || 0;
    out.hours += c.hours || 0;
    out.fuel += c.fuel || 0;
    for (const k of c.missing) out.missing[k] = (out.missing[k] || 0) + 1;
    if (c.missing.length) out.partial = true;
  }
  // les coûts tapés sur les évènements de la période (révisions, changements d'état) ; l'acquisition n'est pas un coût d'exploitation
  for (const e of ev)
    if (e.kind !== 'acquisition' && e.cost !== undefined && inPeriod(e.date)) {
      out.maintenance += e.cost;
      out.maintenanceCount++;
    }
  const cents = v => Math.round(v * 100) / 100;
  out.hours = cents(out.hours);
  out.fuel = cents(out.fuel);
  out.maintenance = cents(out.maintenance);
  out.total = cents(out.hours + out.fuel + out
    .maintenance); // la maintenance AJOUTÉE (l'utilisateur, 30 déc. 2026 : « il faut ajouter les coûts de maintenance »)
  out.minutes = Math.round(out.minutes);
  return out;
}

/** Le premier jour d'une période : '30d' (les 30 derniers jours, aujourd'hui compris), 'year' (le 1er janvier) ; '' pour 'all'. */
export function periodSince(period, now = new Date()) {
  const d = now instanceof Date && Number.isFinite(now.getTime()) ? now : new Date();
  if (period === 'year') return `${d.getUTCFullYear()}-01-01`;
  const days = {
    '7d': 7,
    '30d': 30
  } [period];
  if (days) return new Date(d.getTime() - days * 864e5).toISOString().slice(0, 10);
  return '';
}

/** Le coût d'UN vol (voir l'en-tête) : la règle d'aircraftCosts, réduite à ce vol ; null s'il n'est pas compté pour cet aéronef. */
export function oneFlightCost({
  aircraft,
  flight,
  sheet,
  settings,
  airline = '',
  personal = false,
  me = ''
} = {}) {
  if (!aircraft || typeof aircraft !== 'object' || !flight || typeof flight !== 'object') return null;
  const ev = eventsOf(aircraft),
    acq = ev.filter(e => e.kind === 'acquisition').pop() || null,
    mine = ownFlights(flightsByReg([flight], {
      airline,
      personal,
      me
    }).get(normReg(aircraft.registration)) || [], acq);
  if (!mine.length) return null;
  const rates = ratesOf(sheet, settings);
  return {
    ...flightCost(flight, rates),
    currency: rates.currency
  };
}
