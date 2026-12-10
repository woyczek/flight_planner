// V3 frame/lib (propriétaire : Features SOG ; relu par V3 Frame et Sécurisation) — SOG-0381 : l'ENTRÉE qui vient dans le périmètre d'un
// contrôleur en ligne IVAO ou VATSIM. UN seul calcul, lu par la Carte (modules/maps/atc.js : les lignes « Dans » et « Bientôt » du suivi,
// ses notes) et par le veilleur du cadre (frame/lib/atc_watch.js, lot 2 : la note quand la Carte n'est pas montée). Le périmètre est celui
// d'AeroDB (`(await aerodb.perimeter())` : perimeterOf(icao) → la CTR d'une tour, la famille de TMA d'une approche ; firOfCentre(indicatif)
// → la FIR d'un centre ; aucun ou ambigu : rien) ; les limites se lisent par son lecteur (`P.limitRead`, la règle de SiaAero.limitRead).
// Pur : ni page, ni stockage, ni réseau, ni horloge ; aucune fonction ne lève. Les flux des réseaux et les espaces sont des entrées non
// fiables, lus bornés ; le texte d'une note n'écrit que des champs FERMÉS (indicatif de forme connue, fréquence de la bande aviation,
// réseau, durée ou distance calculées), jamais un champ libre d'un flux (ATIS, nom) — la règle de Sécurisation.
//
//   TX                       les lignes [fr, en, de, es] des notes et de l'indicatif
//   atcParse(ivao, vatsim)   [{ net, callsign, icao, kind, freq }] : les contrôleurs de terrain et les centres des deux flux
//   perimeterFor(P, c)       Promise<{ family, parts } | null | { retry: true }> : le périmètre d'un contrôleur dans AeroDB (retry : la base
//                            n'a pas répondu, à redemander plus tard ; jamais gardé)
//   entryOf(fix, parts, o)   { state: 'in', part } | { state: 'soon', part, nm, min } | null : ce que la position dit d'un périmètre
//   callOf(c, t), whenOf(e)  « ZZEX_APP 120.500 (IVAO) » ; « 2 min », « < 1 min » ou « 5 NM » (insécables)
//   viewOf(parts)            [ouest, sud, est, nord] de la famille, en degrés, ou null
//   announceOf({ fix, items, opened, perimeter, read, t })
//                            Promise<[{ key, state, text, view }]> : les ANNONCES vraies à cet instant ('open' puis 'soon') ; « dans »
//                            ne s'annonce pas (la ligne du suivi le dit) ; la mémoire « déjà dit » est celle de l'appelant

export const TX = Object.freeze({
  call: ['{cs} {f} ({n})', '{cs} {f} ({n})', '{cs} {f} ({n})', '{cs} {f} ({n})'],
  noteSoon: ['{c} : entrée dans {t}.', '{c}: entering in {t}.', '{c}: Einflug in {t}.', '{c}: entrada en {t}.'],
  noteOpen: ['{c} vient d’ouvrir : vous êtes dans son espace.', '{c} has just opened: you are in its airspace.',
    '{c} hat gerade geöffnet: Sie sind in seinem Luftraum.', '{c} acaba de abrir: está en su espacio.'
  ],
  net: Object.freeze({
    ivao: ['IVAO', 'IVAO', 'IVAO', 'IVAO'],
    vatsim: ['VATSIM', 'VATSIM', 'VATSIM', 'VATSIM']
  })
});

const CALL =
  /^([A-Z]{4})(?:_[A-Z0-9]{1,3})?_(DEL|GND|TWR|APP|DEP|ATIS|CTR)$/, // l'indicatif d'un terrain ou d'un centre ; le reste est écarté
  MAX_FEED = 5000, // contrôleurs lus au plus par liste d'un flux
  MAX_CS = 16, // longueur lue au plus d'un indicatif (la forme connue en fait 13 au plus)
  MAX_ITEMS = 2000, // contrôleurs regardés au plus par announceOf
  MAX_PARTS = 24, // parties d'une famille regardées au plus
  MAX_PTS = 4000, // sommets d'un anneau lus au plus
  NM_DEG = 60,
  HELD = new Set(['TWR', 'APP', 'DEP', 'CTR']), // les positions qui tiennent un périmètre
  RANK = {
    TWR: 0,
    APP: 1,
    DEP: 1,
    CTR: 2
  };

/** Le traducteur de secours (français, valeurs remplies) quand l'appelant n'en donne pas. */
const fr = (row, v = {}) => String(row?.[0] ?? '').replace(/\{(\w+)\}/g, (m, k) => v[k] ?? '');
const tr = t => typeof t === 'function' ? t : fr;

/** La fréquence d'un flux, bornée à la bande aviation (118 à 137 MHz) et écrite à trois décimales ; hors bande : '' (un champ fermé). */
function freqOf(x) {
  const f = typeof x === 'number' ? x : (typeof x === 'string' && x.length <= 12 ? +x : NaN);
  return Number.isFinite(f) && f >= 118 && f <= 137 ? f.toFixed(3) : '';
}

/** Les contrôleurs des deux flux, à plat : [{ net, callsign, icao, kind, freq }]. Seul un indicatif de la forme connue (terrain ou centre)
 *  est gardé ; tout le reste (types inattendus, listes trop longues, champs libres) est ignoré. Ne lève jamais. */
export function atcParse(ivao, vatsim) {
  const out = [],
    list = x => Array.isArray(x) ? x.slice(0, MAX_FEED) : [],
    add = (net, callsign, freq) => {
      if (typeof callsign !== 'string' || callsign.length > MAX_CS) return;
      const cs = callsign.toUpperCase(),
        m = CALL.exec(cs);
      if (m) out.push({
        net,
        callsign: cs,
        icao: m[1],
        kind: m[2],
        freq: freqOf(freq)
      });
    };
  try {
    for (const a of list(ivao?.clients?.atcs)) add('ivao', a?.callsign, a?.atcSession?.frequency ?? a?.frequency);
    for (const a of list(vatsim?.controllers)) add('vatsim', a?.callsign, a?.frequency);
    for (const a of list(vatsim?.atis)) add('vatsim', a?.callsign, a?.frequency);
  } catch (e) {
    /* un flux d'une forme inattendue : ce qui est lu reste */
  }
  return out;
}

/** La clé du périmètre d'un contrôleur : le terrain (ou la FIR) et la position (DEP tenu comme APP). */
export const perKey = c => `${c?.icao}:${c?.kind === 'DEP' ? 'APP' : c?.kind}`;

/** Les périmètres déjà demandés, par objet `perimeter` d'AeroDB (une base neuve repart de zéro) : un cache, pas un état de vérité ; seule
 *  une RÉPONSE de la base y reste (un périmètre, ou « aucun » / « ambigu ») — une base pas encore prête (ok faux) ou qui lève n'y reste
 *  pas (Sécurisation, 10/12 : un nul gardé à vie taisait la couche). */
const MEMO = new WeakMap();

/** Le périmètre d'un contrôleur dans AeroDB : { family, parts } (parties gelées, lues seulement), null (aucun, ambigu, position qui
 *  n'en tient pas, base absente), ou { retry: true } (la base n'a pas répondu : pas encore prête, ou une erreur ; à redemander). */
export function perimeterFor(P, c) {
  if (!P || typeof P !== 'object' || !HELD.has(c?.kind)) return Promise.resolve(null);
  let m = MEMO.get(P);
  if (!m) MEMO.set(P, m = new Map());
  const k = perKey(c),
    RETRY = {
      retry: true
    };
  if (!m.has(k)) {
    const job = (async () => {
      let x = null;
      if (c.kind === 'CTR') {
        const f = await P.firOfCentre?.(c.callsign);
        if (!f?.ok) return RETRY;
        x = f.fir ? {
          family: f.code,
          parts: [f.fir]
        } : null;
      } else {
        const r = await P.perimeterOf?.(c.icao);
        if (!r?.ok) return RETRY;
        x = c.kind === 'TWR' ? r.ctr : r.tma;
      }
      return Array.isArray(x?.parts) && x.parts.length ? {
        family: x.family,
        parts: x.parts.slice(0, MAX_PARTS)
      } : null;
    })().catch(() => RETRY).then(v => {
      if (v === RETRY && m.get(k) === job) m.delete(k); // pas une réponse : redemandée au prochain appel
      return v;
    });
    m.set(k, job);
  }
  return m.get(k);
}

/** Les anneaux d'un espace, lus bornés : [[[lat, lon]…]…] (au moins trois sommets valides), ou []. */
export function ringsOf(a) {
  const out = [];
  for (const r of Array.isArray(a?.rings) ? a.rings.slice(0, 16) : []) {
    if (!Array.isArray(r)) continue;
    const pts = [];
    for (const p of r.slice(0, MAX_PTS)) {
      const la = +p?.[0],
        lo = +p?.[1];
      if (Number.isFinite(la) && Number.isFinite(lo) && Math.abs(la) <= 90 && Math.abs(lo) <= 540) pts.push([la, lo]);
    }
    if (pts.length >= 3) out.push(pts);
  }
  return out;
}

/** Le point (lat, lon) est-il dans l'espace (règle pair-impair sur tous ses anneaux : un trou en est exclu) ? */
export function inside(lat, lon, rings) {
  let k = false;
  for (const r of rings)
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [ya, xa] = r[i],
        [yb, xb] = r[j];
      if ((ya > lat) !== (yb > lat) && lon < (xb - xa) * (lat - ya) / (yb - ya) + xa) k = !k;
    }
  return k;
}

/** La tranche verticale d'une partie en pieds au-dessus de la mer : { lo, up } ; une limite relative au sol (ASFC) y ajoute le sol
 *  donné (groundFt ; inconnu : 0, la surface) ; une limite illisible ou sans lecteur : plancher 0, plafond infini (on ne cache jamais un
 *  contrôle). read(texte, plafond) → { ft, rel, unl, ok } : le lecteur d'AeroDB (P.limitRead), sinon celui de la Carte s'il est chargé. */
export function bandOf(a, groundFt = 0, read = globalThis.SiaAero?.limitRead) {
  const g = Number.isFinite(+groundFt) ? +groundFt : 0,
    one = (t, top) => {
      let r = null;
      try {
        r = typeof read === 'function' ? read(t, top) : null;
      } catch (e) {
        r = null;
      }
      if (!r || !r.ok) return top ? Infinity : 0;
      if (r.unl) return Infinity;
      return (Number.isFinite(+r.ft) ? +r.ft : (top ? Infinity : 0)) + (r.rel ? g : 0);
    };
  return {
    lo: one(a?.lower, false),
    up: one(a?.upper, true)
  };
}

/** Plan local autour de (lat0, lon0), en NM : [x vers l'est, y vers le nord]. */
const plane = (lat0, lon0) => {
  const k = Math.cos(lat0 * Math.PI / 180);
  return (la, lo) => [(lo - lon0) * NM_DEG * k, (la - lat0) * NM_DEG];
};

/** Où le segment p→q (plan local) entre-t-il d'abord dans les anneaux ? La fraction t ∈ [0, 1] de la première arête coupée, ou null. */
function firstCut(p, q, rings, toP) {
  let best = null;
  const dx = q[0] - p[0],
    dy = q[1] - p[1];
  for (const r of rings)
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const a = toP(r[j][0], r[j][1]),
        b = toP(r[i][0], r[i][1]),
        ex = b[0] - a[0],
        ey = b[1] - a[1],
        den = dx * ey - dy * ex;
      if (Math.abs(den) < 1e-12) continue;
      const t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / den,
        u = ((a[0] - p[0]) * dy - (a[1] - p[1]) * dx) / den;
      if (t >= 0 && t <= 1 && u >= 0 && u <= 1 && (best === null || t < best)) best = t;
    }
  return best;
}

/** Ce que la position dit d'un périmètre : { state: 'in', part } (dans une partie, à son altitude), { state: 'soon', part, min, nm }
 *  (l'entrée vient dans `aheadMin` minutes OU `aheadNm` NM, la plus longue portée, sur la route suivie, à l'altitude du moment ; sous
 *  30 kt, la distance seule : min null), ou null (rien à dire : loin, ou l'altitude hors de toutes les parties). fix : { lat, lon, altFt,
 *  aglFt?, trackDeg, gsKt }. */
export function entryOf(fix, parts, o) {
  const {
    aheadMin = 2,
      aheadNm = 5,
      read
  } = o || {}; // null compris : aucune fonction ne lève
  const la = +fix?.lat,
    lo = +fix?.lon,
    alt = +fix?.altFt;
  if (!Number.isFinite(la) || !Number.isFinite(lo) || !Number.isFinite(alt) || !Array.isArray(parts) || !parts.length) return null;
  const ground = Number.isFinite(+fix?.aglFt) ? alt - +fix.aglFt : 0,
    atAlt = parts.slice(0, MAX_PARTS).filter(a => {
      const b = bandOf(a, ground, read);
      return alt >= b.lo && alt <= b.up;
    });
  if (!atAlt.length) return null; // l'altitude hors de l'espace ne donne rien
  for (const a of atAlt)
    if (inside(la, lo, ringsOf(a))) return {
      state: 'in',
      part: a
    };
  const gs = +fix?.gsKt,
    trk = +fix?.trackDeg;
  if (!Number.isFinite(trk)) return null;
  const v = Number.isFinite(gs) && gs > 30 ? gs : 0,
    reach = Math.max(aheadNm, v * aheadMin / 60), // la portée : 2 min ou 5 NM, la plus longue
    toP = plane(la, lo),
    r = trk * Math.PI / 180,
    p = [0, 0],
    q = [Math.sin(r) * reach, Math.cos(r) * reach];
  let best = null;
  for (const a of atAlt) {
    const t = firstCut(p, q, ringsOf(a), toP);
    if (t !== null && (!best || t < best.t)) best = {
      t,
      part: a
    };
  }
  if (!best) return null;
  const nm = best.t * reach;
  return {
    state: 'soon',
    part: best.part,
    nm,
    min: v ? nm / v * 60 : null
  };
}

/** L'indicatif, sa fréquence et son réseau : « ZZEX_APP 120.500 (IVAO) » (des champs fermés seulement). */
export const callOf = (c, t) => {
  const T = tr(t);
  return T(TX.call, {
    cs: c?.callsign || '',
    f: c?.freq || '',
    n: T(TX.net[c?.net] || TX.net.ivao)
  }).replace(/\s+\(/, ' (').replace(/ {2,}/g, ' ');
};

/** Le temps ou la distance d'une entrée, insécables (l'ergonome, retouche 1) : « 2 min », « < 1 min », sinon « 5 NM ». */
export const whenOf = e => Number.isFinite(e?.min) ? (e.min < 1 ? '< 1 min' : `${Math.round(e.min)} min`) :
  `${Math.max(1, Math.round(+e?.nm || 0))} NM`;

/** L'emprise d'une famille : [ouest, sud, est, nord] en degrés, ou null. */
export function viewOf(parts) {
  let w = 180,
    s = 90,
    e = -180,
    n = -90;
  for (const a of Array.isArray(parts) ? parts.slice(0, MAX_PARTS) : [])
    for (const ring of ringsOf(a))
      for (const [la, lo] of ring) w = Math.min(w, lo), e = Math.max(e, lo), s = Math.min(s, la), n = Math.max(n, la);
  return w < e && s < n ? [w, s, e, n] : null;
}

/** Les annonces vraies à cet instant pour la position `fix` (voir l'en-tête) : un contrôleur qui OUVRE alors que le vol est dans son
 *  périmètre ('open' : sa clé est dans `opened`, l'ensemble des clés neuves depuis la lecture réussie précédente de son réseau, calculé par
 *  l'appelant), puis une entrée qui VIENT ('soon'), triées par distance puis tour, approche, centre. key : `atc:<réseau>:<indicatif>`, une
 *  par contrôleur ; text : déjà écrit par `t` ; view : l'emprise de la famille. Ne lève jamais : [] au moindre doute. */
export async function announceOf(o) {
  try {
    const {
      fix,
      items,
      opened,
      perimeter,
      read,
      t
    } = o || {}; // null compris : aucune fonction ne lève
    if (!fix || !Array.isArray(items) || !items.length || !perimeter) return [];
    const T = tr(t),
      rd = read ?? perimeter.limitRead,
      opens = [],
      soons = [];
    for (const c of items.slice(0, MAX_ITEMS)) {
      if (!HELD.has(c?.kind)) continue;
      const x = await perimeterFor(perimeter, c);
      if (!x?.parts) continue; // aucun, ambigu, ou la base pas encore prête (redemandée au prochain appel)
      const e = entryOf(fix, x.parts, {
          read: rd
        }),
        key = `atc:${c.net}:${c.callsign}`;
      if (e?.state === 'in' && opened?.has?.(key)) opens.push({
        c,
        key,
        x,
        nm: 0
      });
      else if (e?.state === 'soon') soons.push({
        c,
        key,
        x,
        e,
        nm: e.nm
      });
    }
    const rank = (a, b) => (a.nm - b.nm) || ((RANK[a.c.kind] ?? 9) - (RANK[b.c.kind] ?? 9));
    opens.sort(rank);
    soons.sort(rank);
    const out = [],
      seen = new Set();
    for (const o of opens) {
      if (seen.has(o.key)) continue;
      seen.add(o.key);
      out.push({
        key: o.key,
        state: 'open',
        text: T(TX.noteOpen, {
          c: callOf(o.c, T)
        }),
        view: viewOf(o.x.parts)
      });
    }
    for (const o of soons) {
      if (seen.has(o.key)) continue;
      seen.add(o.key);
      out.push({
        key: o.key,
        state: 'soon',
        text: T(TX.noteSoon, {
          c: callOf(o.c, T),
          t: whenOf(o.e)
        }),
        view: viewOf(o.x.parts)
      });
    }
    return out;
  } catch (e) {
    return [];
  }
}
