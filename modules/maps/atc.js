// V3 maps — les contrôleurs en ligne IVAO et VATSIM sur la Carte, une teinte par réseau (SOG-0094, voie « Carte » de la feuille de route). Couche « Contrôleurs en ligne »
// (éteinte d'origine) : les flux publics (IVAO whazzup, VATSIM vatsim-data) sont lus par ctx.net, tous les 90 s tant que la couche est allumée (jamais de minuterie couche éteinte) ;
// un contrôleur dont l'indicatif commence par le code OACI d'un terrain (LFPG_TWR, LFPG_N_APP, LFPG_ATIS) est posé à ce terrain, en petites pastilles (D G T A i) de la teinte
// de son réseau ; son survol dit l'indicatif, la fréquence et le réseau. Les centres (CTR, FSS) n'ont pas de position dans les flux : ils ne sont pas dessinés.
// Aucun hôte nouveau : api.ivao.aero et data.vatsim.net sont déjà ouverts au cadre.
import {
  S,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  layersNow
} from './layers.js';
import {
  entryOf,
  ringsOf,
  inside
} from './atc_zone.js'; // SOG-0381 lot 1 : l'entrée qui vient (le périmètre est celui d'AeroDB)

const IVAO = 'https://api.ivao.aero/v2/tracker/whazzup',
  VATSIM = 'https://data.vatsim.net/v3/vatsim-data.json',
  EVERY = 90e3,
  /** Teinte de chaque réseau (deux teintes que l'on distingue de la route violette et des espaces bleus) et lettre de chaque position. */
  TINT = {
    ivao: '#1f6fe0',
    vatsim: '#e07b00'
  },
  LETTER = {
    DEL: 'D',
    GND: 'G',
    TWR: 'T',
    APP: 'A',
    DEP: 'A',
    ATIS: 'i'
  },
  CALL =
  /^([A-Z]{4})(?:_[A-Z0-9]{1,3})?_(DEL|GND|TWR|APP|DEP|ATIS|CTR)$/; // SOG-0381 : CTR, un centre (sa FIR) : sans pastille, sans terrain
/** Les contrôleurs des deux flux, à plat : [{ net, callsign, icao, kind, freq }] ; ce qui n'a pas la forme d'un indicatif de terrain est écarté. */
export function atcParse(ivao, vatsim) {
  const out = [],
    add = (net, callsign, freq) => {
      const m = CALL.exec(String(callsign || '').toUpperCase());
      if (m) out.push({
        net,
        callsign: String(callsign).toUpperCase(),
        icao: m[1],
        kind: m[2],
        freq: Number.isFinite(+freq) && +freq > 0 ? (+freq).toFixed(3) : ''
      });
    };
  for (const a of ivao?.clients?.atcs || []) add('ivao', a?.callsign, a?.atcSession?.frequency ?? a?.frequency);
  for (const a of vatsim?.controllers || []) add('vatsim', a?.callsign, a?.frequency);
  for (const a of vatsim?.atis || []) add('vatsim', a?.callsign, a?.frequency);
  return out;
}
/** Un flux par ctx.net ; null s'il ne vient pas (hors ligne, relais absent, erreur). */
async function get(url) {
  try {
    const r = await S.ctx.net.fetch(url, {
      headers: {
        accept: 'application/json'
      }
    });
    if (!r.ok || r.headers?.get?.('x-sog-offline') || r.headers?.get?.('x-sog-unreachable')) return null;
    return await r.json();
  } catch {
    return null;
  }
}
/** Lecture des deux flux (en parallèle), gardée dans S.atc ; la Carte se redessine. */
export async function atcRead() {
  const me = S;
  if (!me?.ctx.net?.fetch) return;
  const [a, b] = await Promise.all([get(IVAO), get(VATSIM)]);
  if (S !== me) return;
  // SOG-0381 : les contrôleurs qui OUVRENT (absents de la lecture précédente réussie de leur réseau ; la première lecture n'ouvre personne)
  const was = S.atc,
    list = atcParse(a, b),
    had = new Set((was?.list || []).map(c => `${c.net}:${c.callsign}`));
  S.atcOpened = new Set(list.filter(c => was && was[c.net] && !had.has(`${c.net}:${c.callsign}`)).map(c => `${c.net}:${c.callsign}`));
  S.atc = {
    list,
    at: Date.now(),
    ivao: !!a,
    vatsim: !!b
  };
  atcPerimeters();
  schedule();
  S.onAtc?.(); // le suivi récrit ses lignes « Dans » / « Bientôt »
}
/** Écoute : à chaque tour, si la couche est allumée, les flux sont lus (tout de suite à l'allumage, puis toutes les 90 s) ; rend l'arrêt. */
export function atcStart() {
  let t = 0;
  const tick = () => {
    clearTimeout(t);
    if (S && layersNow().atc && Date.now() - (S.atc?.at || 0) >= EVERY - 1000) atcRead();
    t = setTimeout(tick, 5e3); // vérifier l'allumage de la couche : seulement lire (jamais demander) quand elle est éteinte
  };
  tick();
  return () => clearTimeout(t);
}
/** Les pastilles aux terrains dessinés : [{ x, y, w, h, icao, items }] pour les infobulles. */
export function drawAtc(ctx, toC) {
  const hits = [],
    by = new Map();
  for (const c of S.atc?.list || []) {
    const k = c.icao;
    if (!by.has(k)) by.set(k, []);
    by.get(k).push(c);
  }
  if (!by.size) return hits;
  ctx.save();
  ctx.font = 'bold 9px system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  // les terrains dessinés, puis ceux du vol (départ, arrivée, dégagement) qui ne le seraient pas
  const places = new Map();
  for (const h of S.adHits || []) places.set(String(h.a?.icao || '').toUpperCase(), {
    x: h.x,
    y: h.y
  });
  for (const p of [...(S.route?.points || []), ...(S.route?.altn ? [S.route.altn] : [])]) {
    const id = String(p?.id || '').toUpperCase();
    if (/^[A-Z]{4}$/.test(id) && !places.has(id)) places.set(id, toC(+p.lat, +p.lon));
  }
  for (const [icao, h] of places) {
    const list = by.get(icao);
    if (!list) continue;
    // une pastille par position et par réseau, en rangée sous le terrain
    const seen = [];
    for (const c of list) {
      const key = `${c.net}:${LETTER[c.kind]}`;
      if (!seen.some(s => s.key === key)) seen.push({
        key,
        net: c.net,
        letter: LETTER[c.kind],
        items: []
      });
      seen.find(s => s.key === key).items.push(c);
    }
    const w = 13,
      total = seen.length * (w + 2) - 2,
      x0 = h.x - total / 2,
      y0 = h.y + 12;
    seen.forEach((s, i) => {
      const x = x0 + i * (w + 2);
      ctx.fillStyle = TINT[s.net];
      ctx.fillRect(x, y0, w, w);
      ctx.strokeStyle = S.theme?.bg || '#fff';
      ctx.lineWidth = 1.5;
      ctx.strokeRect(x + .75, y0 + .75, w - 1.5, w - 1.5);
      ctx.fillStyle = '#fff';
      ctx.fillText(s.letter, x + w / 2, y0 + w / 2 + .5);
    });
    hits.push({
      x: h.x - total / 2,
      y: y0,
      w: total,
      h: w,
      icao,
      items: list
    });
  }
  ctx.restore();
  return hits;
}
/** Rang d'une position, du sol vers le haut (SOG-0382) : ATIS, DEL, GND, TWR, APP / DEP (CTR : au-delà, quand il sera lu). */
const RANK = {
    ATIS: 0,
    DEL: 1,
    GND: 2,
    TWR: 3,
    APP: 4,
    DEP: 4,
    CTR: 5
  },
  /** Lignes montrées au plus ; le reste est compté (« + 3 autres »). */
  MAX_ROWS = 8;
/** Les contrôleurs d'un terrain, une position par ligne avec sa fréquence et son réseau (« TWR 118.800 · VATSIM »), du sol vers le haut ;
 *  au-delà de MAX_ROWS lignes, les premières puis « + n autres ». L'indicatif et la fréquence viennent d'un réseau tiers : du texte, que
 *  l'appelant écrit échappé. */
export function atcRows(items) {
  const rows = [...items].sort((a, b) => (RANK[a.kind] ?? 9) - (RANK[b.kind] ?? 9) || (a.kind === 'DEP') - (b.kind === 'DEP') || a.callsign
    .localeCompare(b.callsign) || a.net.localeCompare(b.net)).map(c =>
    `${c.callsign.replace(/^[A-Z]{4}_/, '')}${c.freq ? ` ${c.freq}` : ''} · ${tt(TX.atcNet[c.net])}`);
  return rows.length > MAX_ROWS ? [...rows.slice(0, MAX_ROWS), tt(TX.atcMore, {
    n: rows.length - MAX_ROWS
  })] : rows;
}
/** Les contrôleurs sous (x, y) : leur infobulle (le titre puis une ligne par position ; `list` la dit au dessin) ou null. */
export function atcAt(x, y) {
  const h = (S.atcHits || []).find(q => x >= q.x - 3 && x <= q.x + q.w + 3 && y >= q.y - 3 && y <= q.y + q.h + 3);
  if (!h) return null;
  return Object.assign([tt(TX.atcTitle, {
    a: h.icao
  }), ...atcRows(h.items), ...(h.items.some(atcUnknown) ? [tt(TX.atcNoPerimeter)] :
[])], { // SOG-0381 : la base ne dit pas son périmètre
    list: true
  });
}

// ---------------------------------------------------------------- SOG-0381 lot 1 : le périmètre tenu, l'entrée qui vient
// (la maquette 0d333bc5e, validée par l'ergonome le 10/12/2026, et ses cinq retouches). Le périmètre d'un contrôleur est lu dans AeroDB
// (atc_zone.js, la règle du lot 1) une fois par terrain et par position ; la bande est tracée sur le CONTOUR EXTÉRIEUR de la famille
// seulement (les limites entre parties restent le trait fin des espaces), ~10 px vers l'intérieur, sous les objets de la carte ; la
// position du vol démarré dit « Dans » ou « Bientôt » (2 min ou 5 NM, à l'altitude du moment) ; une note par contrôleur. Tout vit avec
// la Carte (le choix (a) de l'ergonome) : la Carte fermée, rien n'est calculé ni dit.
const LINE_H = 15,
  RIGHT_PX = 68, // la colonne des boutons de la carte, à droite : l'étiquette n'y passe pas
  BAND_PX = 10, // la largeur visible de la bande, vers l'intérieur (l'ergonome : « une dizaine de pixels à 390 »)
  NOTE_MS = 8000, // la note se ferme seule : la ligne « Bientôt » garde l'information
  SLICE_DEG = 1 / 120, // les côtés sont coupés en morceaux d'une demi-NM au plus pour le tri intérieur / extérieur
  EPS_DEG = 2e-4, // le pas de côté du tri (une vingtaine de mètres)
  SPEC_RANK = {
    TWR: 0,
    APP: 1,
    DEP: 1,
    CTR: 2
  };
/** La clé du périmètre d'un contrôleur : le terrain (ou la FIR) et la position (DEP tenu comme APP). */
const perKey = c => `${c.icao}:${c.kind === 'DEP' ? 'APP' : c.kind}`;
/** L'indicatif, sa fréquence et son réseau : « ZZEX_APP 120.500 (IVAO) » (indicatif et fréquence d'un réseau tiers : du texte). */
export const atcCall = c => tt(TX.atcCall, {
  cs: c.callsign,
  f: c.freq || '',
  n: tt(TX.atcNet[c.net])
}).replace(/\s+\(/, ' (').replace(/ {2,}/g, ' ');
/** Le temps ou la distance d'une entrée, insécables (l'ergonome, retouche 1) : « 2 min », « < 1 min », sinon « 5 NM ». */
export const atcWhen = e => Number.isFinite(e?.min) ? (e.min < 1 ? '<\u00a01\u00a0min' : `${Math.round(e.min)}\u00a0min`) :
  `${Math.max(1, Math.round(+e?.nm || 0))}\u00a0NM`;

/** Les côtés EXTÉRIEURS d'une famille (géographiques, une fois par famille) : un morceau de côté est extérieur quand l'un de ses deux
 *  flancs n'est dans aucune partie ; une limite entre deux parties (ses deux flancs dans la famille) n'en est pas. [[[lat, lon]…]…] */
export function outerEdges(parts) {
  const rings = parts.map(ringsOf),
    inAny = (la, lo, skip) => rings.some((r, k) => k !== skip && inside(la, lo, r)),
    out = [];
  rings.forEach((rs, k) => {
    for (const r of rs) {
      let run = [];
      for (let i = 0; i < r.length; i++) {
        const a = r[i],
          b = r[(i + 1) % r.length],
          n = Math.max(1, Math.min(64, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / SLICE_DEG)));
        for (let j = 0; j < n; j++) {
          const p = [a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n],
            q = [a[0] + (b[0] - a[0]) * (j + 1) / n, a[1] + (b[1] - a[1]) * (j + 1) / n],
            mla = (p[0] + q[0]) / 2,
            mlo = (p[1] + q[1]) / 2,
            len = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1,
            nla = -(q[1] - p[1]) / len * EPS_DEG,
            nlo = (q[0] - p[0]) / len * EPS_DEG,
            // un flanc hors de cette partie et des autres : le morceau borde l'extérieur de la famille
            outer = (!inside(mla + nla, mlo + nlo, rs) && !inAny(mla + nla, mlo + nlo, k)) || (!inside(mla - nla, mlo - nlo, rs) && !
              inAny(mla - nla,
                mlo - nlo, k));
          if (outer) {
            if (!run.length) run.push(p);
            run.push(q);
          } else if (run.length) {
            out.push(run);
            run = [];
          }
        }
      }
      if (run.length) out.push(run);
    }
  });
  return out;
}

/** Les périmètres des contrôleurs en ligne : ceux d'AeroDB (aerodb.perimeter() : perimeterOf(icao) → ctr pour une tour, tma pour une
 *  approche ; firOfCentre(indicatif) pour un centre ; null = aucun ou ambigu : « Périmètre non connu de la base. »), lus une fois par clé (S.atcPer : clé → { parts, family, edges } | { unknown }) ;
 *  la Carte est redessinée et le suivi récrit à chaque réponse. */
export function atcPerimeters() {
  const A = S?.ctx?.aerodb,
    per = S.atcPer ||= new Map();
  if (!A?.perimeter) return;
  for (const c of S.atc?.list || []) {
    const k = perKey(c);
    if (per.has(k) || !['TWR', 'APP', 'DEP', 'CTR'].includes(c.kind)) continue;
    per.set(k, null); // en lecture
    const me = S;
    (async () => {
      const P = await A.perimeter();
      let x = null;
      if (c.kind === 'CTR') {
        const f = await P.firOfCentre(c.callsign);
        x = f?.ok && f.fir ? {
          family: f.code,
          parts: [f.fir]
        } : null;
      } else {
        const r = await P.perimeterOf(c.icao);
        x = r?.ok ? (c.kind === 'TWR' ? r.ctr : r.tma) : null;
      }
      return x?.parts?.length ? {
        family: x.family,
        parts: x.parts,
        edges: outerEdges(x.parts)
      } : {
        unknown: true
      };
    })().catch(() => ({
      unknown: true
    })).then(r => {
      if (S !== me) return;
      per.set(k, r || {
        unknown: true
      });
      schedule();
      S.onAtc?.();
    });
  }
}
/** Le périmètre connu d'un contrôleur ({ parts, family, edges }), ou null. */
const perOf = c => {
  const r = S?.atcPer?.get(perKey(c));
  return r?.parts ? r : null;
};
/** Le contrôleur dont le périmètre est inconnu de la base (la pastille le dit). */
export const atcUnknown = c => !!S?.atcPer?.get(perKey(c))?.unknown;

/** Ce que la position du vol démarré dit des périmètres tenus : { inn: { c, part } | null, soon: { c, part, min, nm } | null } ; null
 *  sans position. Une note par contrôleur, à la première entrée annoncée, et quand un contrôleur ouvre alors que le vol est déjà dans
 *  son espace. */
export function atcEval(fix) {
  S.atcFix = fix || null; // l'étiquette se pose hors du repère de l'avion
  if (!fix || !S?.atc?.list?.length) return S.atcNow = null;
  const ins = [],
    soons = [];
  for (const c of S.atc.list) {
    const r = perOf(c);
    if (!r) continue;
    const e = entryOf(fix, r.parts);
    if (e?.state === 'in') ins.push({
      c,
      part: e.part,
      r
    });
    else if (e?.state === 'soon') soons.push({
      c,
      part: e.part,
      r,
      min: e.min,
      nm: e.nm
    });
  }
  ins.sort((a, b) => (SPEC_RANK[a.c.kind] ?? 9) - (SPEC_RANK[b.c.kind] ?? 9));
  soons.sort((a, b) => a.nm - b.nm);
  const told = S.atcTold ||= new Set(),
    key = (c, w) => `${w}:${c.net}:${c.callsign}`,
    note = (text, x) => S.ctx?.notify?.(text, 'warn', {
      key: key(x.c, 'atc'),
      ms: NOTE_MS,
      tap: () => atcShow(x
        .r) // o.tap (V3 Frame) : un toucher sur le texte montre l'espace ; sans effet tant que le cadre ne la connaît pas
    });
  for (const x of soons)
    if (!told.has(key(x.c, 'soon'))) {
      told.add(key(x.c, 'soon'));
      note(tt(TX.atcNoteSoon, {
        c: atcCall(x.c),
        t: atcWhen(x)
      }), x);
    }
  for (const x of ins)
    if (S.atcOpened?.has(`${x.c.net}:${x.c.callsign}`) && !told.has(key(x.c, 'open'))) {
      told.add(key(x.c, 'open'));
      note(tt(TX.atcNoteOpen, {
        c: atcCall(x.c)
      }), x);
    }
  return S.atcNow = {
    inn: ins[0] || null,
    soon: soons[0] || null
  };
}
/** Montre l'espace d'un périmètre : la carte cadre sa famille. */
function atcShow(r) {
  if (!S?.map || !r?.parts) return;
  let w = 180,
    s = 90,
    e = -180,
    n = -90;
  for (const a of r.parts)
    for (const ring of ringsOf(a))
      for (const [la, lo] of ring) w = Math.min(w, lo), e = Math.max(e, lo), s = Math.min(s, la), n = Math.max(n, la);
  if (w < e && s < n) S.map.fitBounds([
    [w, s],
    [e, n]
  ], {
    padding: 40,
    duration: 0
  });
}

/** La bande des périmètres tenus, sous les objets de la carte : le contour extérieur de chaque famille, coupé à la famille (la moitié
 *  intérieure du trait seule), dans la teinte du réseau. Mesuré (S.atcBandMs) : le coût au téléphone se dit avant tout repli. */
export function drawAtcBand(ctx, toC) {
  const t0 = performance.now(),
    done = new Set(),
    dark = !!S.theme?.dark;
  for (const c of S.atc?.list || []) {
    const r = perOf(c);
    if (!r || done.has(r)) continue;
    done.add(r);
    const clip = new Path2D();
    for (const a of r.parts)
      for (const ring of ringsOf(a)) ring.forEach(([la, lo], i) => {
        const q = toC(la, lo);
        i ? clip.lineTo(q.x, q.y) : clip.moveTo(q.x, q.y);
      }), clip.closePath();
    const line = new Path2D();
    for (const run of r.edges) run.forEach(([la, lo], i) => {
      const q = toC(la, lo);
      i ? line.lineTo(q.x, q.y) : line.moveTo(q.x, q.y);
    });
    ctx.save();
    ctx.clip(clip);
    ctx.globalAlpha = dark ? .38 : .26;
    ctx.strokeStyle = TINT[c.net];
    ctx.lineWidth = BAND_PX * 2;
    ctx.lineJoin = ctx.lineCap = 'round';
    ctx.stroke(line);
    ctx.restore();
  }
  S.atcBandMs = performance.now() - t0;
}

/** L'étiquette d'un périmètre tenu : la ligne du contrôleur sous le nom que la carte a posé pour la partie (« ZZEX_APP 120.500 · IVAO ») ;
 *  sans nom posé, pour la partie où le vol est ou entre, un cartouche : le nom, ses limites par l'écrivain unique (retouche 5), la ligne. */
export function drawAtcLabels(ctx, toC) {
  const hits = S.zoneHits || [],
    same = (a, b) => a && b && String(a.name) === String(b.name) && String(a.type) === String(b.type),
    focus = [S.atcNow?.inn, S.atcNow?.soon].filter(Boolean),
    dark = !!S.theme?.dark,
    out = [];
  ctx.save();
  ctx.font = '600 11px system-ui, sans-serif';
  ctx.textBaseline = 'top';
  for (const c of S.atc?.list || []) {
    const r = perOf(c);
    if (!r) continue;
    const who = `${c.callsign}${c.freq ? ` ${c.freq}` : ''} · ${tt(TX.atcNet[c.net])}`;
    for (const a of r.parts) {
      const h = hits.find(z => same(z.a, a)),
        f = focus.find(x => x.c === c && x.part === a);
      if (!h && !f) continue;
      let x, y, lines;
      if (h) x = Math.min(h.x0, (S.box?.clientWidth || 390) - RIGHT_PX - ctx.measureText(who).width - 14), y = h.y1 + 1, lines = [who];
      else {
        let x0 = Infinity,
          y0 = Infinity,
          x1 = -Infinity;
        for (const ring of ringsOf(a))
          for (const [la, lo] of ring) {
            const q = toC(la, lo);
            x0 = Math.min(x0, q.x), x1 = Math.max(x1, q.x), y0 = Math.min(y0, q.y);
          }
        lines = [`${String(a.name || '').slice(0, 40)} · ${MapsRender.siaPair(a.lower, a.upper)}`, who];
        const w = Math.max(...lines.map(s => ctx.measureText(s).width)) + 12;
        x = Math.max(4, Math.min((S.box?.clientWidth || 390) - RIGHT_PX - w, (x0 + x1) / 2 - w / 2)), y = y0 + BAND_PX +
          4; // hors de la colonne des boutons
      }
      const w = Math.max(...lines.map(s => ctx.measureText(s).width)) + 14,
        hgt = lines.length * LINE_H + 4,
        me = S.atcFix ? toC(+S.atcFix.lat, +S.atcFix.lon) : null;
      // le repère de l'avion (dessiné par-dessus) ne couvre jamais l'étiquette : elle passe sous lui
      if (me && me.x > x - 22 && me.x < x + w + 22 && me.y > y - 22 && me.y < y + hgt + 22) y = me.y + 24;
      const tint = c.net === 'vatsim' ? (dark ? '#ffb35c' : '#a65600') : (dark ? '#8fb8ff' : TINT.ivao);
      // la cartouche de la Carte (le seul dessinateur des étiquettes encadrées, SPEC § 3) : le fond et l'encre des libellés de la carte,
      // un cadre à la teinte du réseau ; la ligne du contrôleur dans cette teinte
      MapsRender.cartouche(ctx, {
        x0: x,
        y0: y,
        x1: x + w,
        y1: y + hgt
      }, {
        fill: S.theme?.bg || '#fff',
        fillAlpha: .94,
        frame: TINT[c.net],
        pad: 2,
        inset: 7,
        lineH: LINE_H,
        rows: lines.map((t, i) => ({
          runs: [{
            t,
            color: i === lines.length - 1 ? tint : (S.theme?.fg || '#17202a'),
            font: '600 11px system-ui, sans-serif'
          }]
        }))
      });
      out.push({
        x,
        y,
        w,
        h: hgt,
        c
      });
    }
  }
  ctx.restore();
  return out;
}
