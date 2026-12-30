// V3 aircraft — la VUE de l'état des aéronefs (SOG-0988) ; le calcul est fleet_state.js. Deux endroits, un seul rendu de la ligne d'état
// (sayHtml) : dans Flotte (Maintenance et Compagnie) la ligne entre dans la ligne existante de chaque aéronef et la carte « État des
// aéronefs » ne garde que la carte des positions (mapCard) ; dans Mes vols, le bloc replié sous « Activité » a ses lignes (stateHtml). Ce
// fichier lit ce que la vue montre (la compagnie courante, sa flotte, ses défauts, les fiches des types, les positions des terrains) et
// dessine la carte avec le socle de la Carte (maps/lib/map_base.js : le fond uni tout de suite, sans réseau ; le fond à tuiles ensuite,
// demandé seulement quand la carte est à l'écran) et les signes des familles de frame/lib/icons.js. Rien n'est écrit.
//   loadFleetState(ctx, { flights, alive }) → état (fleetState + libellés, signes, positions) ; null sans aéronef
//   sayHtml(ctx, r, { wide }) → la ligne d'état d'un aéronef ; stateHtml(ctx, st, { wide, mapOpen }) → le bloc de Mes vols ;
//   mapCard(ctx, st, { wide, mapOpen }) → la carte de Flotte ; hoursNote(ctx, st) → la phrase des heures ; summaryText(ctx, st) → la phrase repliée
//   mountMap(root, ctx, st, { alive, onPick }) → { st, stop } | null ; pick(root, ad) : les lignes d'un terrain touché, marquées et ramenées
//   heldMap(root) / syncMap(root, ctx, st, { held, alive, onPick }) : la carte gardée d'un redessin de l'hôte à l'autre
import '../../frame/lib/esc.js';
import {
  fleetState,
  fleetFileOf
} from './fleet_state.js';
import {
  svg
} from '../../frame/lib/icons.js';
import {
  fold
} from '../../frame/lib/fold.js';
import {
  fmtDur
} from '../../frame/lib/time.js';
import {
  kindOf
} from '../../frame/lib/airline.js';
import {
  themeOf
} from '../../frame/lib/theme.js'; // sombre ou clair : le thème résolu du cadre (design, ton, réglage de l'appareil), lu en un seul endroit
import {
  dayText
} from '../flightlog/model.js'; // le jour tel que Mes vols l'écrit : une seule forme de date à l'écran
import {
  loadMapLibre,
  startTiles,
  styleFor,
  mapSize,
  loadRender,
  loadOutlines,
  plainView,
  drawPlain
} from '../maps/lib/map_base.js';

const esc = globalThis.FrameEsc,
  NB = '\u00a0';

export const TX = {
  title: ['État des aéronefs', 'Aircraft status', 'Zustand der Luftfahrzeuge', 'Estado de las aeronaves'],
  onboard: ['{q} à bord', '{q} on board', '{q} an Bord', '{q} a bordo'],
  flown: ['{h} de vol', '{h} flown', '{h} Flugzeit', '{h} de vuelo'],
  checkIn: ['révision dans {n}\u00a0h', 'check due in {n}\u00a0h', 'Wartung in {n}\u00a0h', 'revisión en {n}\u00a0h'],
  overhaulIn: ['grande révision dans {n}\u00a0h', 'overhaul due in {n}\u00a0h', 'Grundüberholung in {n}\u00a0h',
    'gran revisión en {n}\u00a0h'
  ],
  checkLate: ['révision dépassée de {n}\u00a0h', 'check overdue by {n}\u00a0h', 'Wartung {n}\u00a0h überfällig',
    'revisión superada en {n}\u00a0h'
  ],
  overhaulLate: ['grande révision dépassée de {n}\u00a0h', 'overhaul overdue by {n}\u00a0h', 'Grundüberholung {n}\u00a0h überfällig',
    'gran revisión superada en {n}\u00a0h'
  ],
  noCheck: ['aucune révision enregistrée', 'no check recorded', 'keine Wartung erfasst', 'ninguna revisión registrada'],
  // ce qui est demandé et inconnu se DIT, discret (l'ergonome, 30 déc. 2026) ; un zéro, lui, se tait
  fuelUnknown: ['carburant inconnu', 'fuel unknown', 'Kraftstoff unbekannt', 'combustible desconocido'],
  noFlight: ['aucun vol enregistré', 'no flight recorded', 'kein Flug erfasst', 'ningún vuelo registrado'],
  noInterval: ['Sans intervalle de révision\u202f: {list}.', 'No check interval: {list}.', 'Ohne Wartungsintervall: {list}.',
    'Sin intervalo de revisión: {list}.'
  ],
  site: ['(site)', '(website)', '(Website)', '(sitio)'],
  fromReports: ['Heures comptées sur les comptes rendus seuls.', 'Hours counted from reports only.',
    'Stunden nur aus den Berichten gezählt.',
    'Horas contadas solo a partir de los informes.'
  ],
  map1: ['Carte · 1\u00a0terrain', 'Map · 1\u00a0aerodrome', 'Karte · 1\u00a0Flugplatz', 'Mapa · 1\u00a0aeródromo'],
  mapN: ['Carte · {n}\u00a0terrains', 'Map · {n}\u00a0aerodromes', 'Karte · {n}\u00a0Flugplätze', 'Mapa · {n}\u00a0aeródromos'],
  ac1: ['1\u00a0aéronef', '1\u00a0aircraft', '1\u00a0Luftfahrzeug', '1\u00a0aeronave'],
  acN: ['{n}\u00a0aéronefs', '{n}\u00a0aircraft', '{n}\u00a0Luftfahrzeuge', '{n}\u00a0aeronaves'],
  at1: ['{a} sur 1\u00a0terrain', '{a} at 1\u00a0aerodrome', '{a} auf 1\u00a0Flugplatz', '{a} en 1\u00a0aeródromo'],
  atN: ['{a} sur {n}\u00a0terrains', '{a} at {n}\u00a0aerodromes', '{a} auf {n}\u00a0Flugplätzen', '{a} en {n}\u00a0aeródromos'],
  mark: ['{ad}\u202f: {a}', '{ad}: {a}', '{ad}: {a}', '{ad}: {a}'],
  out: ['hors service', 'out of service', 'außer Dienst', 'fuera de servicio'], // le mot de Flotte (sa ligne le porte aussi)
  lateOne: ['{a} · {r}\u202f: {d}', '{a} · {r}: {d}', '{a} · {r}: {d}', '{a} · {r}: {d}'],
  lateN: ['{a} · {n}\u00a0révisions dépassées', '{a} · {n}\u00a0checks overdue', '{a} · {n}\u00a0Wartungen überfällig',
    '{a} · {n}\u00a0revisiones superadas'
  ],
  mentions: ['Mentions du fond de carte', 'Map background credits', 'Quellen der Hintergrundkarte', 'Créditos del fondo de mapa']
};

/** Le signe d'une famille du catalogue : hélicoptère (H, autogire G), avion (terrestre, hydravion, amphibie) ; '' inconnue (jamais un
 *  avion par défaut : la marque est alors un point). */
const signOf = A => type => {
  const f = String(A?.classify?.(type)?.family || '');
  return f === 'H' || f === 'G' ? 'ac-helicopter' : 'LSA'.includes(f) && f ? 'ac-plane' : '';
};

/** L'état des aéronefs de la compagnie courante ; null quand sa flotte n'a aucun aéronef (le bloc ne se montre pas). `flights` : les vols
 *  de tous les comptes rendus (flightlog/reports.js crFlights, v3 et v2 réunis). */
export async function loadFleetState(ctx, {
  flights = [],
  alive = () => true
} = {}) {
  let a = null;
  try {
    a = typeof window.FrameData?.airline === 'function' ? await window.FrameData.airline() : null;
  } catch {
    a = null;
  }
  if (!alive()) return null;
  const file = fleetFileOf(a?.root),
    root = file.slice(0, -'fleet.json'.length),
    // les réglages de la compagnie COURANTE : ceux que FrameData.airline() porte, sinon son settings.json
    [fleet, settings, A] = await Promise.all([ctx.data.get(file), a?.settings && typeof a.settings === 'object' ? a.settings : Promise
      .resolve()
      .then(() => ctx.data.get(`${root}settings.json`)).catch(() => null), Promise.resolve().then(() => ctx.aerodb?.aircraft?.()).catch(() => null)
    ]);
  if (!alive() || !Array.isArray(fleet?.aircraft) || !fleet.aircraft.length) return null;
  // la fiche du type de chaque aéronef : celle que le registre d'AeroDB choisit (fiche nommée par la flotte, sinon celle du type)
  const sheets = new Map();
  await Promise.all(fleet.aircraft.map(async x => {
    try {
      const r = await A?.resolve?.(x?.registration);
      if (r?.sheetId) sheets.set(x, await A.sheets.get(r.sheetId));
    } catch {
      // registre illisible : sans fiche, la révision ne dit rien
    }
  }));
  if (!alive()) return null;
  const st = fleetState({
    aircraft: fleet.aircraft,
    flights,
    sheetOf: x => sheets.get(x) || null,
    defaults: settings?.maintenance?.defaults || null,
    airline: typeof a?.code === 'string' ? a.code : '',
    personal: kindOf(a) === 'perso' || a?.code === 'perso',
    me: String(ctx.identity?.trigram || '')
  });
  const label = type => {
      const l = String(A?.label?.(type) ?? '').replace(/[\u0000-\u001f]/g, ' ').trim(),
        m = /^(.*\S)\s+\([A-Z0-9]{2,8}\)$/.exec(l);
      return m ? m[1].slice(0, 80) : '';
    },
    sign = signOf(A);
  for (const r of st.rows) {
    r.label = label(r.type);
    r.sign = sign(r.type);
  }
  // la position de chaque terrain (index léger d'AeroDB) : un terrain inconnu de la base n'a pas de marque
  st.coords = new Map();
  await Promise.all(st.ads.map(async x => {
    const ad = await Promise.resolve().then(() => ctx.aerodb?.aerodromes?.({
      icao: x.ad
    })).then(l => l?.[0]).catch(() => null);
    if (Number.isFinite(+ad?.lat) && Number.isFinite(+ad?.lon)) st.coords.set(x.ad, {
      lat: +ad.lat,
      lon: +ad.lon
    });
  }));
  return alive() ? st : null;
}

/** Une quantité dans l'écriture de la langue (espaces de la langue entre les milliers). */
const qty = (ctx, v) => Number(v).toLocaleString({
  fr: 'fr-FR',
  en: 'en-GB',
  de: 'de-DE',
  es: 'es-ES'
} [ctx.lang?.() || 'fr'] || 'fr-FR', {
  maximumFractionDigits: 0
});
/** Les terrains placés sur la carte : ceux dont AeroDB connaît la position. */
const placed = st => st.ads.filter(x => st.coords?.has(x.ad));

/** La ligne d'état d'un aéronef (le même rendu dans Flotte et dans Mes vols) : terrain et jour (« (site) » quand le site l'a placé), carburant
 *  à bord, heures de vol, prochaine révision ; rien d'inconnu n'est dit, un zéro se tait ; '' quand il n'y a rien à dire. */
export function sayHtml(ctx, r, {
  wide = false
} = {}) {
  const t = (row, v) => ctx.t(row, v),
    bits = [];
  if (r.at) bits.push(`${r.at.ad}, ${dayText(r.at.date, wide)}${r.at.site ? ` ${t(TX.site)}` : ''}`);
  const quiet = []; // les morceaux dits en texte discret : l'inconnu
  if (r.fuel) bits.push(t(TX.onboard, {
    q: `${qty(ctx, r.fuel.value)}${NB}${r.fuel.unit}`
  }));
  else quiet[bits.push(t(TX.fuelUnknown)) - 1] = true; // absent du dernier compte rendu, ou périmé (le site l'a placé ailleurs depuis)
  if (!r.counted && !r.acquired) quiet[bits.push(t(TX.noFlight)) - 1] = true; // aucun vol compté : à la place des heures
  else if (r.minutes > 0) bits.push(t(TX.flown, {
    h: fmtDur(r.minutes, {
      wholeHour: true
    }).replace(/ /g, NB)
  }));
  let due = '';
  if (r.due?.none) due = `<span class="f-muted fs-quiet" data-due="none">${esc(t(TX.noCheck))}</span>`;
  else if (r.due) {
    const late = r.due.inH < 0;
    due = `<span class="${late ? 'fs-late' : ''}" data-due="${late ? 'late' : 'in'}">${esc(dueText(ctx, r.due))}</span>`;
  }
  return `<span class="fs-say" data-fs-state>${bits.map((b, i) => quiet[i] ? `<span class="f-muted fs-quiet">${esc(b)}</span>` : `<span>${esc(b)}</span>`).join('')}${due}</span>`;
}
/** « révision dans 46 h », « révision dépassée de 3 h » (grande révision de même) ; les heures arrondies à l'heure du dessus, 1 au moins. */
function dueText(ctx, due) {
  const late = due.inH < 0,
    n = Math.max(1, Math.ceil(Math.abs(due.inH))),
    row = due.kind === 'overhaul' ? (late ? TX.overhaulLate : TX.overhaulIn) : late ? TX.checkLate : TX.checkIn;
  return ctx.t(row, {
    n
  });
}
/** Une ligne du bloc de Mes vols : immatriculation et modèle, « hors service » (le badge de Flotte), puis la ligne d'état. */
function rowHtml(ctx, r, wide) {
  return `<li data-reg="${esc(r.reg)}"${r.at ? ` data-fs-ad="${esc(r.at.ad)}"` : ''}><b>${esc(r.reg)}${r.label ? `<small>${esc(r.label)}</small>` : ''}${r.out ? ` <span class="f-badge" data-kind="warn">${esc(ctx.t(TX.out))}</span>` : ''}</b>${sayHtml(ctx, r, { wide })}</li>`;
}
/** Les phrases sous la liste, une fois chacune : les heures quand aucune acquisition n'est notée ; les aéronefs sans intervalle de révision
 *  (ni fiche du type, ni défaut de la compagnie : rien sur leur ligne), par immatriculation, au-delà de cinq leur nombre ; '' sinon. */
export function hoursNote(ctx, st) {
  if (!st) return '';
  const none = st.rows.filter(r => !r.due).map(r => r.reg),
    list = none.length > 5 ? ctx.t(TX.acN, {
      n: none.length
    }) : none.join(', ');
  return `${st.fromReportsOnly ? `<p class="f-muted fs-how">${esc(ctx.t(TX.fromReports))}</p>` : ''}${none.length ? `<p class="f-muted fs-how" data-fs-nointerval>${esc(ctx.t(TX.noInterval, { list }))}</p>` : ''}`;
}
const mapLine = (ctx, n) => n === 1 ? ctx.t(TX.map1) : ctx.t(TX.mapN, {
  n
});

/** Le bloc de Mes vols : les lignes rangées par terrain puis par immatriculation (la carte et les lignes se répondent ; les aéronefs sans
 *  position à la fin), la phrase des heures, la carte (à côté des lignes sur un grand écran ; repliée sous « Carte · n terrains » au
 *  téléphone). Aucun terrain placé : pas de carte. */
export function stateHtml(ctx, st, {
  wide = false,
  mapOpen = true
} = {}) {
  const n = placed(st).length,
    rows = [...st.rows].sort((x, y) => (x.at ? 0 : 1) - (y.at ? 0 : 1) || String(x.at?.ad || '').localeCompare(String(y.at?.ad || '')) ||
      x.key.localeCompare(y.key)),
    list = `<ul class="fs-list">${rows.map(r => rowHtml(ctx, r, wide)).join('')}</ul>${hoursNote(ctx, st)}`,
    map = '<div class="fs-map" data-fs-map></div>';
  if (!n) return `<div class="fs" data-fleet-state>${list}</div>`;
  return wide ? `<div class="fs fs-wide" data-fleet-state><div class="fs-cols"><div>${list}</div>${map}</div></div>` :
    `<div class="fs" data-fleet-state>${list}${fold({ cls: 'fs-mapfold', key: 'fs-map', open: mapOpen, title: mapLine(ctx, n), body: map })}</div>`;
}

/** La carte de Flotte : la carte des positions seule, au-dessus de la liste, OUVERTE d'office (« il faut qu'on voie une carte ») ; au téléphone,
 *  repliable sous « Carte · n terrains » (le repli est retenu par l'hôte) et haute d'un tiers de l'écran environ ; '' sans terrain placé. */
export function mapCard(ctx, st, {
  wide = false,
  mapOpen = true
} = {}) {
  const n = st ? placed(st).length : 0;
  if (!n) return '';
  const map = '<div class="fs-map" data-fs-map></div>';
  return wide ? `<section class="f-card fs-wide" data-fleet-block data-fleet-state><h2>${esc(ctx.t(TX.title))}</h2>${map}</section>` :
    `<section class="f-card fs-mapcard" data-fleet-block data-fleet-state>${fold({ cls: 'fs-mapfold', key: 'fs-map', open: mapOpen, title: mapLine(ctx, n), body: map })}</section>`;
}

/** La phrase du pli replié : « 4 aéronefs sur 2 terrains » (les aéronefs situés ; « 3 aéronefs » sans aucune position), suivie de la révision
 *  dépassée quand il y en a une (« · F-XQ34 : révision dépassée de 3 h » ; plusieurs : leur nombre) ; rien à signaler : rien de plus. */
export function summaryText(ctx, st) {
  const t = (row, v) => ctx.t(row, v),
    k = st.rows.filter(r => r.at).length,
    m = st.ads.length,
    acs = n => n === 1 ? t(TX.ac1) : t(TX.acN, {
      n
    }),
    a = !k ? acs(st.rows.length) : m === 1 ? t(TX.at1, {
      a: acs(k)
    }) : t(TX.atN, {
      a: acs(k),
      n: m
    }),
    late = st.rows.filter(r => r.due && !r.due.none && r.due.inH < 0);
  return !late.length ? a : late.length === 1 ? t(TX.lateOne, {
    a,
    r: late[0].reg,
    d: dueText(ctx, late[0].due)
  }) : t(TX.lateN, {
    a,
    n: late.length
  });
}

/** Un terrain touché sur la carte : sa marque et les lignes de ce terrain (`data-fs-ad`, dans Flotte comme dans Mes vols) prennent le même
 *  surlignage, la première ligne ramenée à l'écran ; le reste démarqué. Avec toggle (Mes vols), la marque déjà choisie touchée de nouveau
 *  rend tout à sa place ; '' : rien de choisi. scroll faux (un redessin de l'hôte) : le surlignage seul, la page ne bouge pas — elle ne
 *  défile que quand le pilote vient de toucher la marque. */
export function pick(root, ad, {
  toggle = false,
  scroll = true
} = {}) {
  if (toggle && ad && root?.querySelector?.(`[data-fs-pick="${CSS.escape(ad)}"][data-fs-hit]`)) ad = '';
  let first = null;
  for (const el of root?.querySelectorAll?.('[data-fs-ad]') || []) {
    const on = !!ad && el.dataset.fsAd === ad;
    el.toggleAttribute('data-fs-hit', on);
    if (on && !first) first = el;
  }
  for (const b of root?.querySelectorAll?.('[data-fs-pick]') || []) b.toggleAttribute('data-fs-hit', !!ad && b.dataset.fsPick === ad);
  if (scroll) first?.scrollIntoView?.({
    block: 'nearest'
  });
  return ad;
}

/** La marque d'un terrain : une seule famille, son signe (un seul aéronef : le signe sans « 1 ») ; familles mêlées ou famille inconnue : le
 *  nombre seul, sans signe (jamais le signe de l'avion pour un hélicoptère). */
function markEl(ctx, st, x) {
  const rows = st.rows.filter(r => r.at?.ad === x.ad),
    sign = rows.every(r => r.sign && r.sign === rows[0].sign) ? rows[0].sign : '',
    b = document.createElement('button');
  b.type = 'button';
  b.className = 'fs-mark';
  b.dataset.fsPick = x.ad;
  b.setAttribute('aria-label', ctx.t(TX.mark, {
    ad: x.ad,
    a: rows.length === 1 ? ctx.t(TX.ac1) : ctx.t(TX.acN, {
      n: rows.length
    })
  }));
  b.innerHTML = `${sign ? svg(sign, { size: 18 }) : ''}${!sign || rows.length > 1 ? `<span class="fs-n">${rows.length}</span>` : ''}<span class="fs-ad">${esc(x.ad)}</span>`;
  return b;
}

/** L'emprise des terrains placés, avec une marge ; un seul terrain : un demi-degré autour. */
function fitOf(pts) {
  const lat = pts.map(p => p.lat),
    lon = pts.map(p => p.lon),
    pad = (lo, hi) => Math.max(0.25, (hi - lo) * 0.25);
  const s = Math.min(...lat),
    n = Math.max(...lat),
    w = Math.min(...lon),
    e = Math.max(...lon);
  return {
    s: s - pad(s, n),
    n: n + pad(s, n),
    w: w - pad(w, e),
    e: e + pad(w, e)
  };
}

/** Ce que la carte dessine d'un état : les terrains placés, leur position, le nombre et le signe de leurs aéronefs ; deux états de même
 *  empreinte donnent la même carte (rien n'est redessiné). */
function marksOf(st) {
  return placed(st).map(x => {
    const rows = st.rows.filter(r => r.at?.ad === x.ad);
    return [x.ad, st.coords.get(x.ad).lat, st.coords.get(x.ad).lon, rows.length, rows.map(r => r.sign || '-').join(',')];
  });
}
/** Le style du fond de la carte : celui de nuit quand le thème résolu du cadre est sombre (frame/lib/theme.js themeOf), sinon celui de jour. */
export const mapStyle = () => styleFor({
  dark: themeOf().dark
});

/** La carte du bloc, quand son cadre est à l'écran : le fond uni tout de suite (Mercator, contours des pays, aucun réseau), puis le fond à
 *  tuiles du socle s'il vient (UNE demande par montage) ; les marques sont des boutons (un toucher : onPick). La carte reste montée d'une
 *  relecture à l'autre : update(st) ne déplace que les marques, et ne fait rien quand elles n'ont pas changé ; stop() retire la carte. */
export function mountMap(root, ctx, st, {
  alive = () => true,
  onPick = ad => pick(root, ad, {
    toggle: true
  })
} = {}) {
  const box = root?.querySelector?.('[data-fs-map]');
  // à l'écran seulement : un pli fermé ne monte rien (aucune tuile demandée), même quand son contenu garde une boîte
  if (!box || box.dataset.fsOn || box.closest('details:not([open])') || !box.getClientRects().length) return box?._fs || null;
  box.dataset.fsOn = '1';
  let gone = false,
    map = null,
    taken = false,
    ready = false, // la projection du fond uni (maps/render.js) chargée
    sig = '',
    fit = null,
    els = [],
    markers = [];
  const live = () => !gone && alive() && box.isConnected,
    canvas = document.createElement('canvas'),
    marks = document.createElement('div');
  canvas.className = 'fs-plain';
  marks.className = 'fs-marks';
  box.append(canvas, marks);
  // le fond uni et les marques placées par sa projection (tant que les tuiles n'ont pas pris la relève)
  const plain = () => {
    if (!live() || taken || !fit || !ready) return;
    const W = Math.max(1, box.clientWidth),
      H = Math.max(1, box.clientHeight),
      dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    canvas.style.width = `${W}px`;
    canvas.style.height = `${H}px`;
    const g = canvas.getContext('2d');
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const v = plainView(fit, W, H, 28);
    drawPlain(g, v.toC, W, H);
    for (const {
        p,
        el
      }
      of els) {
      const c = v.toC(p.lat, p.lon);
      el.style.left = `${c.x}px`;
      el.style.top = `${c.y}px`;
      if (el.parentNode !== marks) marks.append(el);
    }
  };
  // les marques sur le fond à tuiles
  const pin = () => {
    for (const m of markers) m.remove();
    markers = els.map(({
      p,
      el
    }) => {
      el.style.left = el.style.top = '';
      return new window.maplibregl.Marker({
        element: el
      }).setLngLat([p.lon, p.lat]).addTo(map);
    });
  };
  const handle = {
    st,
    /** Un nouvel état : rien quand ses marques sont les mêmes ; sinon les marques refaites et l'emprise recadrée, la carte gardée. */
    update(next) {
      handle.st = next;
      const k = JSON.stringify(marksOf(next));
      if (k === sig) return;
      sig = k;
      const pts = placed(next).map(x => ({
        ...x,
        ...next.coords.get(x.ad)
      }));
      const chosen = els.find(x => x.el.hasAttribute('data-fs-hit'))?.p.ad ||
        ''; // le terrain choisi reste choisi quand les marques bougent
      for (const {
          el
        }
        of els) el.remove();
      els = pts.map(p => ({
        p,
        el: markEl(ctx, next, p)
      }));
      for (const x of els) x.el.toggleAttribute('data-fs-hit', !!chosen && x.p.ad === chosen);
      const f = fitOf(pts),
        moved = !fit || ['s', 'n', 'w', 'e'].some(c => Math.abs(f[c] - fit[c]) > 1e-6);
      fit = f;
      if (taken) {
        if (moved) map.fitBounds([
          [fit.w, fit.s],
          [fit.e, fit.n]
        ], {
          padding: 28,
          animate: false
        });
        pin();
      } else plain();
    },
    stop() {
      gone = true;
      box.removeEventListener('click', onClick);
      try {
        map?.remove();
      } catch {
        // déjà retirée
      }
    }
  };
  handle.update(st);
  loadRender().then(() => {
    ready = true;
    plain();
    loadOutlines(ctx.aerodb).then(plain, () => {});
  }, () => {});
  const onClick = e => {
    const b = e.target.closest?.('[data-fs-pick]');
    if (b) onPick(b.dataset.fsPick);
  };
  box.addEventListener('click', onClick);
  // le fond à tuiles : demandé maintenant que la carte est à l'écran (jamais plus tôt), une fois ; il remplace le fond uni s'il vient
  const gl = document.createElement('div');
  gl.className = 'fs-gl';
  box.append(gl);
  loadMapLibre().then(() => live() && startTiles(gl, {
    style: mapStyle(),
    bounds: [
      [fit.w, fit.s],
      [fit.e, fit.n]
    ],
    padding: 28,
    attributionControl: {
      compact: true
    },
    alive: live
  })).then(m => {
    if (!m) return gl.remove();
    if (!live()) return m.remove();
    map = m;
    gl.querySelector('.maplibregl-ctrl-attrib-button')?.setAttribute('aria-label', ctx.t(TX.mentions));
    mapSize(map, gl);
    // la relève une fois le fond à tuiles dessiné : jusque-là, le fond uni et ses marques restent (aucun instant de carte vide)
    const take = () => {
      if (!live()) return;
      taken = true;
      box.classList.add('fs-tiles');
      map.fitBounds([
        [fit.w, fit.s],
        [fit.e, fit.n]
      ], {
        padding: 28,
        animate: false
      }); // l'emprise a pu changer pendant le chargement
      pin();
    };
    if (map.loaded?.()) take();
    else map.once('idle', take); // startTiles rend la carte à son « load » : « idle » vient quand ses tuiles sont dessinées
  }, () => gl.remove());
  box._fs = handle;
  return handle;
}

/** La carte montée de root, gardée hors du DOM le temps d'un redessin de l'hôte (innerHTML) : rendue par syncMap. */
export const heldMap = root => root?.querySelector?.('[data-fs-map][data-fs-on]') || null;
/** Après un redessin ou une relecture : la carte gardée reprend sa place et ne reçoit que le nouvel état (update : les marques seules,
 *  rien quand elles n'ont pas changé ; aucune tuile redemandée) ; sans place pour elle (plus de terrain placé), elle s'arrête ; sans carte
 *  montée, celle du dessin se monte si elle est à l'écran. */
export function syncMap(root, ctx, st, {
  held = null,
  alive = () => true,
  onPick
} = {}) {
  const slot = root?.querySelector?.('[data-fs-map]');
  if (held?._fs && slot && st) {
    if (held !== slot) slot.replaceWith(held);
    held._fs.update(st);
    return held._fs;
  }
  if (held && held !== slot) held._fs?.stop();
  return st && slot ? mountMap(root, ctx, st, {
    alive,
    ...(onPick ? {
      onPick
    } : {})
  }) : null;
}

/** Le style de la vue, posé par chaque hôte dans son <style> (jetons du cadre ; aucune règle propre à un hôte). */
export const FS_STYLE = `[data-fleet-state] .fs-list{list-style:none;margin:0;padding:0}
[data-fleet-state] .fs-list>li{display:grid;gap:2px;padding:8px 4px;border-top:1px solid var(--sog-border)}
[data-fleet-state] .fs-list>li:first-child{border-top:0}
[data-fs-hit]{background:color-mix(in srgb, var(--sog-accent) 12%, var(--sog-surface))}
[data-fleet-state] .fs-list b small{font-weight:400;color:var(--sog-muted);margin-left:6px}
[data-fleet-state] .fs-list b .f-badge{font-weight:400}
.fs-say{display:flex;flex-wrap:wrap;gap:0 12px;font-size:var(--sog-size-s)}
.f-item .fs-say{flex-basis:100%;color:var(--sog-text)}
.fs-say .fs-late{color:var(--sog-warn);font-weight:600}
.fs-how{font-size:var(--sog-size-s);margin:8px 0 0}
[data-fleet-state] .fs-cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(280px,420px);gap:12px;align-items:start}
[data-fleet-state] details.fs-mapfold>summary{padding:10px 4px}
[data-fleet-state] .fs-map{position:relative;height:clamp(160px, 33vh, 300px);border:1px solid var(--sog-border);background:var(--sog-surface-2, var(--sog-surface));overflow:hidden}
[data-fleet-state].fs-wide .fs-map{height:300px}
[data-fleet-state] .fs-plain,[data-fleet-state] .fs-gl,[data-fleet-state] .fs-marks{position:absolute;inset:0}
[data-fleet-state] .fs-marks{pointer-events:none}
[data-fleet-state] .fs-tiles .fs-plain{display:none}
[data-fleet-state] .fs-map:not(.fs-tiles) .fs-gl{visibility:hidden}
[data-fleet-state] .fs-mark{position:absolute;transform:translate(-50%,-50%);pointer-events:auto;display:flex;align-items:center;gap:4px;min-height:32px;min-width:32px;padding:2px 6px;margin:0;background:var(--sog-surface);color:var(--sog-text);border:1px solid var(--sog-border);font:inherit;font-size:var(--sog-size-s);cursor:pointer}
[data-fleet-state] .fs-mark .fs-n{font-weight:700}
[data-fleet-state] .fs-mark[data-fs-hit]{background:color-mix(in srgb, var(--sog-accent) 12%, var(--sog-surface));border-color:var(--sog-accent);box-shadow:0 0 0 2px var(--sog-accent)}
[data-fleet-state] .fs-mark .fs-ad{position:absolute;top:100%;left:50%;transform:translateX(-50%);font-size:11px;font-weight:400;color:var(--sog-muted);white-space:nowrap}`;
