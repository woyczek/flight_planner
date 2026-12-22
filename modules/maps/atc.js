// V3 maps — les contrôleurs en ligne IVAO et VATSIM sur la Carte, une teinte par réseau (SOG-0094, voie « Carte » de la feuille de route). Couche « Contrôleurs en ligne »
// (éteinte d'origine) : les flux publics (IVAO whazzup, VATSIM vatsim-data) sont lus par le veilleur du cadre (ctx.atc, SOG-0381), jamais par la Carte ;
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
  TX as ATX,
  atcParse,
  perimeterFor,
  entryOf,
  ringsOf,
  inside,
  callOf,
  whenOf,
  viewOf
} from '../../frame/lib/airspace_entry.js'; // SOG-0381 : UN calcul d'entrée, lu aussi par le veilleur du cadre (lot 2)
export {
  atcParse
};

/** Teinte de chaque réseau (deux teintes que l'on distingue de la route violette et des espaces bleus) et lettre de chaque position. IVAO : la variante 3 de
 *  l'ergonome (22 déc. 2026), un cyan #00a0c6 ; la pastille des deux réseaux porte une lettre et un liseré de 1 px BLANCS sur tout fond (le bleu profond de
 *  la nuit compris), écrits en encre fixe (MapsRender.fixedInk : ni le blanc changé en fond de nuit, ni la teinte foncée au jour). */
const TINT = {
    ivao: '#00a0c6',
    vatsim: '#e07b00'
  },
  LETTER = {
    DEL: 'D',
    GND: 'G',
    TWR: 'T',
    APP: 'A',
    DEP: 'A',
    ATIS: 'i'
  };
/** Une lecture du veilleur du cadre (ctx.atc.last() ; null : couche éteinte), gardée dans S.atc ; la Carte se redessine. Exportée pour
 *  les cas, qui donnent une lecture sans attendre le tour de 90 s du veilleur. */
export function atcTake(last) {
  if (!S) return; // la Carte démontée entre-temps
  // SOG-0381 : les contrôleurs qui OUVRENT (absents de la lecture précédente réussie de leur réseau ; la première lecture n'ouvre personne)
  const was = S.atc,
    list = Array.isArray(last?.items) ? [...last.items] : [],
    had = new Set((was?.list || []).map(c => `${c.net}:${c.callsign}`));
  S.atcOpened = new Set(list.filter(c => was && was[c.net] && !had.has(`${c.net}:${c.callsign}`)).map(c => `${c.net}:${c.callsign}`));
  S.atc = last ? {
    list,
    at: last.at,
    ivao: !!last.ok?.ivao,
    vatsim: !!last.ok?.vatsim
  } : null;
  atcPerimeters();
  schedule();
  S.onAtc?.(); // le suivi récrit ses lignes « Dans » / « Bientôt »
}
/** La Carte n'a pas de lecteur à elle (SOG-0381 ; l'utilisateur, 15 déc. 2026 : les deux flux lus toutes les 2 min, page cachée et sans vol) :
 *  le veilleur du cadre (frame/lib/atc_watch.js, ctx.atc) lit, avec ses conditions (couche voulue, page visible, vol démarré ou Carte
 *  déclarée) ; la Carte prend sa lecture (last, on). Rend l'arrêt. */
export function atcStart() {
  const A = S?.ctx.atc;
  if (!A) return () => {};
  const me = S,
    off = A.on(atcTake);
  if (A.last()) atcTake(A.last());
  return () => {
    off();
    me.atcOff?.(); // la Carte démontée ne se déclare plus (la vie du module le lève aussi)
    me.atcOff = null;
  };
}
/** À chaque dessin : la case de la Carte est la couche du veilleur (want, hors carte de mission, qui ne la dessine pas) ; la Carte qui
 *  la dessine se déclare (announcer : une lecture tout de suite si elle est due, et c'est elle qui avertit) ; case décochée, la lecture
 *  gardée est oubliée. Ne fait rien quand rien ne change. */
export function atcSync(mission, on) {
  const A = S?.ctx.atc;
  if (!A) return;
  if (!mission) A.want(!!on);
  const draws = !mission && !!on;
  if (draws && !S.atcOff) S.atcOff = A.announcer();
  else if (!draws && S.atcOff) {
    S.atcOff();
    S.atcOff = null;
  }
  if (!mission && !on && S.atc) atcTake(null);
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
      MapsRender.fixedInk(ctx, () => {
        ctx.fillStyle = TINT[s.net];
        ctx.fillRect(x, y0, w, w);
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 1;
        ctx.strokeRect(x + .5, y0 + .5, w - 1, w - 1);
        ctx.fillStyle = '#ffffff';
        ctx.fillText(s.letter, x + w / 2, y0 + w / 2 + .5);
      });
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
    `${c.callsign.replace(/^[A-Z]{4}_/, '')}${c.freq ? ` ${c.freq}` : ''} · ${tt(ATX.net[c.net])}`);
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
// (frame/lib/airspace_entry.js) une fois par terrain et par position ; la bande est tracée sur le CONTOUR EXTÉRIEUR de la famille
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
/** L'indicatif, sa fréquence et son réseau : « ZZEX_APP 120.500 (IVAO) » (l'écrivain du cadre, des champs fermés seulement). */
export const atcCall = c => callOf(c, tt);
/** Le temps ou la distance d'une entrée, insécables (l'ergonome, retouche 1) : « 2 min », « < 1 min », sinon « 5 NM ». */
export const atcWhen = whenOf;
/** La pastille du réseau devant un texte (le suivi : « Dans », « Bientôt », la forme courte ; l'ergonome, 22 déc. 2026 : aucun texte à la teinte
 *  d'un réseau, nulle part — le texte à l'encre du thème, précédé de LA pastille de la Carte, qui dit le réseau) : la teinte, la lettre de la
 *  position (C pour un centre) et le liseré blancs ; la lettre écrite par la feuille de style (hors du texte de la ligne), le réseau dit aux lecteurs d'écran. */
export const atcChip = c => `<span class="mp-atc-chip" data-net="${c.net === 'vatsim' ? 'vatsim' : 'ivao'}" data-letter="${LETTER[c.kind] || (c.kind === 'CTR' ? 'C' : '·')}" style="background:${TINT[c.net] || TINT.ivao}" role="img" aria-label="${c.net === 'vatsim' ? 'VATSIM' : 'IVAO'}"></span>`;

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
      const P = S.atcP = await A.perimeter(),
        x = await perimeterFor(P, c); // le périmètre d'AeroDB, par l'écrivain commun
      if (!x || x.retry) return x ? null : {
        unknown: true
      }; // la base pas encore prête : rien de gardé, redemandé à la lecture suivante (Sécurisation, 10/12)
      return x.parts?.length ? {
        family: x.family,
        parts: x.parts,
        edges: outerEdges(x.parts)
      } : {
        unknown: true
      };
    })().catch(() => null).then(r => {
      if (S !== me) return;
      if (!r) return void per.delete(k); // pas une réponse de la base : redemandée à la lecture suivante
      per.set(k, r);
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
    const e = entryOf(fix, r.parts, {
      read: S.atcP?.limitRead // le lecteur de limites d'AeroDB ; sans lui, celui de la Carte
    });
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
      note(tt(ATX.noteSoon, {
        c: atcCall(x.c),
        t: atcWhen(x)
      }), x);
    }
  for (const x of ins)
    if (S.atcOpened?.has(`${x.c.net}:${x.c.callsign}`) && !told.has(key(x.c, 'open'))) {
      told.add(key(x.c, 'open'));
      note(tt(ATX.noteOpen, {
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
  const v = S?.map && viewOf(r?.parts);
  if (v) S.map.fitBounds([
    [v[0], v[1]],
    [v[2], v[3]]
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
    out = [];
  ctx.save();
  ctx.font = '600 11px system-ui, sans-serif';
  ctx.textBaseline = 'top';
  for (const c of S.atc?.list || []) {
    const r = perOf(c);
    if (!r) continue;
    const who = `${c.callsign}${c.freq ? ` ${c.freq}` : ''} · ${tt(ATX.net[c.net])}`;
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
      // la cartouche de la Carte (le seul dessinateur des étiquettes encadrées, SPEC § 3) : le fond et l'encre des libellés de la carte,
      // un cadre à la teinte du réseau ; tout le TEXTE à l'encre ordinaire du thème, jamais à la teinte (l'ergonome, 22 déc. 2026, variante 3)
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
            color: S.theme?.fg || '#17202a',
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
