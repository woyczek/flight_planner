// V3 maps — la couche « sol » : voies de circulation, postes de stationnement et points d'attente du départ et de l'arrivée
// (V3_SPECIFICATION § 10.40, SOG-0046 ; modules/maps/SPEC.md § 5.2). Les données viennent d'AeroDB (ctx.aerodb.ground(icao) : un petit
// fichier par terrain, OpenStreetMap, ODbL) ; sans cette fonction, ni couche ni bouton. Règle de coût (D68, < 16 ms par image) :
// seulement avec un terrain du vol (départ, arrivée) et à partir du zoom 13 ; traits à z ≥ 13, noms des voies à z ≥ 15, postes et
// points d'attente (points + noms) à z ≥ 16 ; jamais d'aprons remplis ; pendant un geste, les traits seuls. Le panneau est une liste
// de la feuille (copiée de choose.js) : un champ de filtre (sous-chaîne sans casse ni accent), des puces par nature, une ligne par
// élément ; le survol ou le focus d'une ligne la surligne sur la carte (setGroundHl), un toucher la cadre ; de la carte vers la liste,
// un toucher à moins de 6 px d'un trait ou d'un point (groundAt). Le fichier est une entrée non fiable (§ 10.36) : nombres bornés, noms
// tronqués et échappés, effectifs plafonnés. Alpha 7 (l'ergonome par le relais, 23 déc. 2026) : une lecture du sol qui a échoué (`failed`) est une
// faute du lanceur, dite par faultWords (frame/lib/fault_text.js) ; le message du lanceur ne va jamais à l'écran (il n'est plus gardé).
import {
  faultWords
} from '../../frame/lib/fault_text.js';

import {
  S,
  tt,
  esc,
  setData,
  onMission
} from './state.js';
import {
  TX
} from './texts.js';
import {
  openData,
  endData
} from './sheet_view.js';
import {
  schedule
} from './draw.js';
import {
  refreshAdCard
} from './vfr.js';
import {
  runwaysOf,
  runwayVector,
  runwayPoint,
  wantRunways
} from './procs.js';
import {
  Z_LINE,
  Z_NAME,
  Z_HOLD,
  Z_PARK,
  TWY_BG,
  TWY_FG,
  APRON_BG,
  APRON_FG,
  HOLD_BG,
  HOLD_FG,
  HOLD_FONT,
  HOLD_H,
  HIT_PX,
  ROWS_MAX,
  ATTRIBUTION,
  at,
  KINDS,
  CAPS,
  holdMark,
  dupHolds,
  grpOf,
  fold,
  sanitize,
  stroke,
  TWY_PX,
  TWY_ALPHA,
  RWY_M,
  RWY_PX_MIN,
  RWY_PX_MAX,
  RWY_HALO_PX,
  twyColor,
  rwyInk,
  stripsOf,
  paintStrips,
  rawCtx,
  distSeg,
  inside,
  groundShown,
  paintGround
} from './ground_paint.js'; // le peintre du sol, celui que l'aide de calage de Cartes appelle aussi
export {
  Z_LINE,
  Z_NAME,
  Z_HOLD,
  Z_PARK,
  TWY_BG,
  TWY_FG,
  APRON_BG,
  APRON_FG,
  HOLD_BG,
  HOLD_FG,
  HOLD_FONT,
  HOLD_H,
  HIT_PX,
  ROWS_MAX,
  ATTRIBUTION,
  grpOf,
  sanitize,
  TWY_PX,
  TWY_ALPHA,
  RWY_M,
  RWY_PX_MIN,
  RWY_PX_MAX,
  RWY_HALO_PX,
  twyColor,
  rwyInk,
  paintStrips
};

const G = () => S.ground ||= {
  cache: new Map(), // ICAO → { status: 'loading' | 'ok' | 'none', items, source, attribution }
  hl: null, // id surligné
  q: '', // filtre du panneau
  kinds: {
    twy: true,
    apron: true,
    park: true,
    hold: true
  },
  icao: '', // terrain du panneau
  st: new Map(), // ICAO → { state: 'reading' | 'failed' | 'ok' | 'none' | 'busy', reason, message, procs, running } : la lecture du sol (AeroDb.groundStatus)
  auto: new Set(), // terrains dont la Carte a déjà demandé la lecture d'elle-même (une fois : un échec se dit, il ne se rejoue pas tout seul)
  drawn: new Map(), // id → vrai si son nom a trouvé une place au dernier dessin
  hits: [] // { id, x, y | segs } en coordonnées de la vue
};
/** Les terrains qui peuvent porter la couche : départ, arrivée et dégagement du vol (majuscules, quatre lettres), dans cet ordre ; puis, hors du vol
 *  (l'utilisateur, 15/12 : « on ne peut pas lire […] le sol, si ce n'est pas un AD de la route »), le terrain épinglé et celui du panneau du sol, seulement
 *  quand AeroDB a donné son sol (groundHas : rien n'est lu ni demandé de plus pour eux). */
export function groundIcaos() {
  if (onMission() || !S.ctx?.aerodb || typeof S.ctx.aerodb.ground !== 'function') return [];
  const r = S.route?.flight?.route,
    pts = S.route?.points || [],
    four = x => String(x || '').toUpperCase(),
    ids = [r?.dep || pts[0]?.id, r?.arr || pts.at(-1)?.id, S.route?.altn?.id || r?.altn].map(four).filter(x => /^[A-Z0-9]{4}$/.test(x)),
    off = [S.vfrPin, S.dpanel === 'ground' ? S.ground?.icao : ''].map(four).filter(x => recOf(x)?.items);
  return [...new Set([...ids, ...off])];
}
/** AeroDB donne-t-il le sol de ce terrain ? true, false, ou null tant que son fichier n'est pas lu (il l'est alors, une fois : la fiche épinglée de ce
 *  terrain est redite à son arrivée). La règle du bouton « Sol » d'un terrain hors du vol. */
export function groundHas(icao) {
  const k = String(icao || '').toUpperCase(),
    rec = recOf(k);
  if (!rec) {
    if (!/^[A-Z0-9]{4}$/.test(k) || typeof S.ctx?.aerodb?.ground !== 'function') return false;
    load(k);
    return null;
  }
  return rec.status === 'loading' ? null : !!rec.items;
}

/** Lit (une fois par terrain) le fichier du sol ; le dessin est redemandé à son arrivée. */
function load(icao) {
  const g = G();
  if (g.cache.has(icao)) return;
  g.cache.set(icao, {
    status: 'loading'
  });
  const ctx = S.ctx;
  Promise.resolve().then(() => ctx.aerodb.ground(icao)).catch(() => null).then(raw => {
    if (S?.ctx !== ctx) return;
    const ok = sanitize(raw);
    g.cache.set(icao, ok ? {
      status: 'ok',
      ...ok
    } : {
      status: 'none'
    });
    if (g.icao === icao && S.dpanel === 'ground') render();
    // la fiche de ce terrain dit maintenant si elle a un sol (groundHas) — seulement quand c'est elle qui est ouverte : redessinée, elle prendrait la place du panneau
    // du sol (D120)
    if (S.vfrPin === icao && S.dpanel === 'ad') refreshAdCard();
    schedule();
  });
}
const recOf = icao => G().cache.get(icao);
/** Le sol d'un terrain vient d'être lu avec les procédures (AeroDB : on('change', { ground: OACI })) : le fichier est relu, la liste du
 *  panneau (ouverte ou non) et le dessin le montrent aussitôt. Rien à faire si la Carte n'avait pas demandé ce terrain. */
export function groundChanged(icao, failed = false) {
  const k = String(icao || '').toUpperCase();
  if (!S) return;
  status(k); // l'état de la lecture du sol (AeroDB.groundStatus : lecture, lu, non lu et pourquoi) : le panneau le dit
  if (failed || !S.ground?.cache.has(k)) return;
  S.ground.cache.delete(k);
  load(k);
}
/** L'état de la lecture du sol d'un terrain (AeroDb.groundStatus, tenu par le lanceur, même après un rechargement) : gardé, la liste redessinée. */
async function status(icao) {
  const api = S?.ctx?.aerodb;
  if (typeof api?.groundStatus !== 'function') return;
  const ctx = S.ctx;
  let st = null;
  try {
    st = await api.groundStatus(icao);
  } catch {
    st = null;
  }
  if (S?.ctx !== ctx || !st || typeof st !== 'object') return;
  G().st.set(icao, {
    state: ['reading', 'failed', 'ok', 'none', 'busy'].includes(st.state) ? st.state : 'none',
    procs: st.procs === true, // SOG-0841 (2a) : les procédures du terrain lues, son sol jamais tenté
    running: st.running && typeof st.running === 'object' ? st.running : null, // lu par busy.text du cadre seulement (champs bornés)
    reason: ['busy', 'too-soon', 'failed', 'no-data'].includes(st.reason) ? st.reason : 'failed'
  });
  if (st.state === 'ok' && !recOf(icao)?.items) { // le fichier est arrivé sans qu'on l'attende
    G().cache.delete(icao);
    load(icao);
  }
  render();
}
/** Le sol d'un terrain du vol qui doit être dessiné n'a jamais été lu (état « none », SOG-0203 : procédures lues avant SOG-0135) : la Carte le demande d'elle-même, une
 *  seule fois par terrain, sauf si le lanceur dit qu'une lecture est en cours ou qu'elle a échoué (le panneau dit alors pourquoi et offre « Réessayer »).
 *  SOG-0841 (2a, D) : une lecture SANS geste, par l'entrée d'AeroDB (readGroundAuto : il la marque, elle cède à tout geste du pilote, un poste
 *  occupé la tait) ; l'état dit est celui d'AeroDB (groundStatus, redemandé une fois la lecture partie), jamais déduit ici. */
function autoRead(icao) {
  const g = G(),
    api = S.ctx.aerodb;
  if (g.auto.has(icao) || typeof api?.readGroundAuto !== 'function') return;
  g.auto.add(icao);
  const ctx = S.ctx;
  status(icao).then(() => {
    if (S?.ctx !== ctx) return;
    const st = g.st.get(icao)?.state;
    // SOG-0841 (2a) : « busy » est « pas maintenant » (le lanceur reprend la lecture sans geste) : la Carte ne la redemande pas
    if (['failed', 'reading', 'ok', 'busy'].includes(st)) return;
    const done = (async () => api.readGroundAuto(icao, {
      why: 'screen-open' // SOG-0916 b (c) : la Carte s'ouvre : le sol du terrain se lit (la liste des travaux du lanceur le dit)
    }))().catch(() => null); // partie tout de suite : l'état redemandé la voit
    status(icao);
    setTimeout(() => S?.ctx === ctx && status(icao), 1500);
    done.then(() => S?.ctx === ctx && groundChanged(icao, false));
  });
}
/** « Réessayer » : la lecture du sol seule (AeroDb.fetchGround), sans relire les procédures ; l'état dit « en cours » tout de suite. */
async function retry(icao) {
  const api = S?.ctx?.aerodb,
    g = G();
  if (typeof api?.fetchGround !== 'function' || g.st.get(icao)?.state === 'reading') return;
  g.st.set(icao, {
    state: 'reading',
    reason: '',
    message: ''
  });
  render();
  try {
    await api.fetchGround(icao);
  } catch {
    /* l'état dit pourquoi */
  }
  groundChanged(icao, false);
}

/** Les bandes de piste des terrains `icaos` de la Carte : stripsOf (ground_paint.js) sur les pistes lues (S.runways). */
export const runwayStrips = (icaos, toC) => stripsOf(icaos, toC, icao => S.runways?.get(icao) || []);
/** SOG-0957 (l'ergonome, 18 déc. 2026 : « là où un numéro de seuil, un vecteur ou une flèche de main est dessiné, la piste l'est aussi ») : les bandes des terrains `icaos`
 *  (ceux dont la Carte dessine les pistes, draw.js), sur leurs seuils connus (S.runways : jamais une position devinée) — jamais deux fois : un terrain dont la couche du sol
 *  peint déjà la bande (`gnd.shown`, à partir du zoom 13 avec un fichier de sol) est laissé. Peintes DERRIÈRE ce qui est déjà posé (« destination-over », la route du pilote
 *  reste dessus), sur le contexte brut, comme la bande du sol (paintGround). Les bandes peintes restent dans S.rwBands (les cas). */
export function paintRunwayBands(c, toC, icaos, gnd) {
  const own = new Set((gnd?.shown || []).map(s => s.it.icao)),
    strips = runwayStrips(new Set([...icaos].filter(i => i && !own.has(i))), toC),
    dark = !!S.theme?.dark;
  S.rwBands = strips;
  if (!strips.length) return;
  c.save();
  c.globalCompositeOperation = 'destination-over';
  paintStrips(rawCtx(c), strips, dark, dark ? 'rgba(0,0,0,.55)' : 'rgba(255,255,255,.7)', true);
  c.restore();
}
/** Le sol d'un terrain du vol que la vue montre n'a pas de fichier (ou sa lecture a échoué) : l'écran le dit en une ligne, une fois par terrain, au lieu de ne rien montrer (SOG-0319 : « plus de
 *  taxiways »). Pas pendant une lecture en cours, ni quand le lanceur peut encore la faire (autoRead) et ne s'est pas prononcé. */
function sayAbsent(icao) {
  const g = G(),
    st = g.st.get(icao)?.state,
    cannot = typeof S.ctx?.aerodb?.fetchGround !== 'function';
  if ((g.said ||= new Set()).has(icao) || st === 'reading' || st === 'ok' || !(cannot || g.auto.has(icao))) return;
  g.said.add(icao);
  S.ctx.notify?.(tt(TX.gAbsent, {
    icao
  }), 'warn');
}
/** La couche de ce dessin : { paint(c, pl), shown } ou null (pas de terrain du vol, zoom trop petit, rien de lu). toC : (lat, lon) → { x, y }
 *  de la vue. Le surlignement d'une piste se calcule de sa fiche (runwayVector), pas des vecteurs tracés : il ne dépend pas de runwayZoom. */
/** Le bouton « chercher une voie, un poste » de la carte (SOG-0297) : visible quand la vue montre le départ ou l'arrivée du vol, de plus près que le zoom 11, et que le sol peut être lu ; il porte le terrain
 *  (le plus proche du centre de la vue) dans data-ground, ce que lit déjà le clic des fiches (groundEvents) ; écrit seulement s'il change. */
const Z_BTN = 11;

function groundBtnSync(toC, zReal, W, H) {
  const b = S.groundBtn;
  if (!b) return;
  let icao = '';
  if (!onMission() && !S.choose && at(zReal, Z_BTN)) {
    const pts = S.route?.points || [],
      r = S.route?.flight?.route,
      ok = new Set(groundIcaos());
    let best = Infinity;
    for (const [id, p] of [
        [r?.dep || pts[0]?.id, pts[0]],
        [r?.arr || pts.at(-1)?.id, pts.at(-1)]
      ]) {
      const k = String(id || '').toUpperCase();
      if (!p || !ok.has(k)) continue;
      const q = toC(p.lat, p.lon),
        d = Math.hypot(q.x - W / 2, q.y - H / 2);
      if (q.x >= 0 && q.x <= W && q.y >= 0 && q.y <= H && d < best) {
        best = d;
        icao = k;
      }
    }
  }
  if ((b.dataset.ground || '') === icao) return;
  if (icao) b.dataset.ground = icao;
  else delete b.dataset.ground;
  b.hidden = !icao;
}
/** Une carte de mission ou le choix sur la carte : pas de bouton de recherche du sol ; rend null (la couche n'est pas dessinée). */
export function groundBtnHide() {
  const b = S.groundBtn;
  if (b && !b.hidden) {
    delete b.dataset.ground;
    b.hidden = true;
  }
  return null;
}
export function groundLayout(toC, zReal, W, H) {
  groundBtnSync(toC, zReal, W, H);
  if (!groundIcaos().length) { // pas de terrain du vol, ou AeroDB ne sait pas donner le sol : ni couche ni état
    if (S.ground) { // (les touchers et les marques ne gardent pas l'image d'avant : la liste se remplace à la fin de chaque dessin)
      S.ground.hits = [];
      S.ground.drawn = new Map();
    }
    return null;
  }
  const g = G();
  if (!at(zReal, Z_LINE)) {
    g.drawn = new Map();
    g.hits = [];
    return null;
  }
  const items = [];
  for (const icao of groundIcaos()) {
    const rec = recOf(icao);
    if (!rec) load(icao);
    else if (rec.items) {
      const dup = dupHolds(rec);
      items.push(...rec.items.map(it => ({
        ...it,
        icao,
        ...(dup.has(it.id) ? {
          sameAsTwy: true // son nom est celui de sa voie : pas d'étiquette, son trait rouge reste
        } : {})
      })));
    } else if (rec.status === 'none') {
      // seulement un terrain que cette vue montre (celui d'à côté ne se lit pas parce qu'on regarde l'autre)
      const at0 = (S.route?.points || []).find(p => String(p.id || '').toUpperCase() === icao) || (String(S.route?.altn?.id || '')
        .toUpperCase() === icao ? S.route.altn : null);
      if (at0 && inside([toC(at0.lat, at0.lon)], W, H)) {
        autoRead(icao);
        sayAbsent(icao);
      }
    }
  }
  if (!items.length && !(g.hl || '').startsWith('rwy:')) return null;
  const dark = !!S.theme?.dark,
    shown = groundShown(items, toC, zReal, W, H, g.kinds, g.hl);
  const hl = g.hl,
    hv = g.hover && g.hover !== hl ? g.hover : null; // survolé (pas déjà choisi)
  return {
    shown,
    paint(c, pl) {
      // le peintre du sol (ground_paint.js, celui que l'aide de calage de Cartes appelle aussi) ; ce qu'il a posé reste ici pour les touchers et les cas
      const rw = hl?.startsWith('rwy:') ? runwayVector(toC, g.icao, hl.slice(4), S.theme.accent) : null;
      Object.assign(g, paintGround(c, pl, {
        shown,
        toC,
        zReal,
        W,
        H,
        dark,
        accent: S.theme.accent,
        runwaysOf: icao => S.runways?.get(icao) || [],
        hl,
        hover: hv,
        rw
      }));
      if (S.dpanel === 'ground') marks();
    }
  };
}
/** Le dessin léger d'un geste : les traits seuls (D68), sans noms ni postes. project : ll → { x, y } du canvas. */
export function groundLight(g2, project, zoom, dpr = 1) {
  if (!at(zoom, Z_LINE)) return;
  const g = G(),
    dark = !!S.theme?.dark;
  g2.save();
  g2.setTransform(dpr, 0, 0, dpr, 0, 0);
  g2.lineCap = 'round';
  g2.lineJoin = 'round';
  const icaos = [];
  for (const icao of groundIcaos()) {
    const rec = recOf(icao);
    if (!rec?.items) continue;
    icaos.push(icao);
    for (const it of rec.items)
      if (it.kind === 'twy' && g.kinds.twy) stroke(g2, it.line.map(p => project({
        lng: p[0],
        lat: p[1]
      })), TWY_PX, twyColor(dark));
  }
  // SOG-0857 : la bande de piste aussi pendant un geste (par-dessus les voies, comme au dessin complet)
  paintStrips(g2, runwayStrips(icaos, (lat, lon) => project({
    lng: lon,
    lat
  })), dark, dark ? 'rgba(0,0,0,.55)' : 'rgba(255,255,255,.7)');
  g2.restore();
}

// ---------------------------------------------------------------- de la carte vers la liste
/** L'élément du sol sous (x, y) (vue) à moins de HIT_PX, ou null ; le plus proche. */
export function groundAt(x, y) {
  let best = null,
    d = HIT_PX;
  for (const h of G().hits || []) {
    const e = h.pts ? Math.min(...h.pts.slice(1).map((p, i) => distSeg(x, y, h.pts[i], p))) : Math.hypot(x - h.x, y - h.y);
    if (e < d) {
      d = e;
      best = h.grp;
    }
  }
  return best;
}
/** Survol de la carte en (x, y) : l'élément du sol dessous (une voie, un poste, une attente…) se surligne sur la carte et sa ligne se place sous les yeux dans la liste du volet du bas quand elle est ouverte
 *  (SOG-0254) ; plus rien dessous, plus de surlignage. Écrit seulement si l'élément change. */
export function groundHover(x, y) {
  const g = G();
  if (!g.icao) return;
  const id = groundAt(x, y) || null;
  if (id === (g.hover || null)) return;
  g.hover = id;
  for (const b of S.dbodyEl?.querySelectorAll('.mp-gd-row') || []) setData(b, 'hover', b.dataset.id === id ? '1' : '0');
  if (id && S.dpanel === 'ground') S.dbodyEl?.querySelector(`.mp-gd-row[data-id="${CSS.escape(id)}"]`)?.scrollIntoView({
    block: 'nearest'
  });
  schedule();
}
/** Un toucher sur la carte : l'élément du sol touché ouvre sa ligne dans le panneau (vrai), sinon rien (faux). */
export function groundTap(x, y) {
  const id = groundAt(x, y);
  if (!id || !G().icao) return false;
  openFor(G().icao);
  setGroundHl(id, true);
  return true;
}

// ---------------------------------------------------------------- le panneau
const kindText = k => tt(TX.gKinds[k]);
const rowsOf = icao => {
  const g = G(),
    rec = recOf(icao),
    q = fold(g.q),
    rows = [];
  for (const w of runwaysOf(icao)) rows.push({ // les pistes de la fiche du terrain (pas celles qu'on voit tracées)
    id: `rwy:${w.name}`,
    kind: 'rwy',
    name: w.name
  });
  // les pistes d'abord, puis les voies, les postes, les attentes ; dans chaque nature, par nom (« A1 » avant « A10 »)
  const nat = (a, b) => KINDS.indexOf(a.kind) - KINDS.indexOf(b.kind) || a.name.localeCompare(b.name, 'en', {
    numeric: true
  });
  const groups = new Map();
  for (const it of (rec?.items || []).filter(it => g.kinds[it.kind] && it.name && (!q || fold(it.name).includes(q)))) {
    const k = grpOf(it);
    if (!groups.has(k)) groups.set(k, {
      id: k,
      kind: it.kind,
      name: it.name,
      ids: []
    });
    groups.get(k).ids.push(it.id);
  }
  rows.push(...[...groups.values()].sort(nat));
  return rows.filter(r => r.kind === 'rwy' ? !q || fold(r.name).includes(q) : true);
};
/** Vrai si le nom de la ligne a été demandé au dernier dessin et qu'aucun de ses tronçons n'a trouvé de place. */
const notDrawn = r => {
  const d = (r.ids || [r.id]).filter(i => G().drawn.has(i));
  return d.length > 0 && d.every(i => G().drawn.get(i) === false);
};
const rowHtml = r => `<button type="button" class="mp-gd-row" data-id="${esc(r.id)}" data-kind="${r.kind}" data-hl="${G().hl === r.id ? 1 : 0}" data-hover="${G().hover === r.id ? 1 : 0}" data-drawn="${notDrawn(r) ? 0 : 1}"><span class="mp-gd-k">${esc(r.kind === 'rwy' ? tt(TX.gRunway) : kindText(r.kind))}</span><b>${esc(r.name)}</b><span class="mp-gd-no">${esc(tt(TX.gNotDrawn))}</span></button>`;
/** Pas de fichier du sol : il se lit avec les procédures du terrain (SOG-0135), un seul geste, dans Carburant : la phrase et le lien.
 *  SOG-0841 (2a) : ses procédures lues et son sol jamais tenté, « Sol pas encore lu » et « Lire le sol » (fetchGround, un geste exprès),
 *  là où « Réessayer » serait ; le poste occupé (busy), la phrase d'attente du cadre (ctx.launcher.busy.text), sans bouton. */
const noneHtml = icao => {
  const st = G().st.get(icao),
    busy = st?.state === 'busy' && typeof S.ctx?.launcher?.busy?.text === 'function' ? S.ctx.launcher.busy.text(st) : '';
  if (busy) return `<p class="mp-gd-msg mp-gd-none" data-gbusy aria-live="polite">${esc(busy)}</p>`;
  if (st?.state === 'none' && st.procs && typeof S.ctx?.aerodb?.fetchGround === 'function') return `<p class="mp-gd-msg mp-gd-none" data-gnotyet>${esc(tt(TX.gNotYet))} <button type="button" class="f-btn mp-gd-retry" data-gretry="${esc(icao)}" data-gread>${esc(tt(TX.gRead))}</button></p>`;
  if (st?.state === 'reading') return `<p class="mp-gd-msg mp-gd-none" aria-live="polite">${esc(tt(TX.gReading))}</p>`;
  // alpha 7 : `failed` est une faute du lanceur (faultWords, l'action nommée avec le terrain) ; les autres raisons gardent leur phrase
  if (st?.state === 'failed') return `<p class="mp-gd-msg mp-gd-none mp-gd-fail" role="alert">${esc(st.reason === 'failed' ? tt(faultWords('failed',
    TX.gAction.map(a => a.replace('{icao}', icao)), {
      paired: !!S.ctx?.launcher?.info?.()?.lan
    })) : tt(TX.gFailed, {
    r: tt(TX.gWhy[st.reason] || TX.gWhy.failed)
  }))} <button type="button" class="f-btn mp-gd-retry" data-gretry="${esc(icao)}">${esc(tt(TX.gRetry))}</button></p>`;
  const side = String(S.route?.flight?.route?.dep || S.route?.points?.[0]?.id || '').toUpperCase() === icao ? 'dep' : 'arr';
  return `<p class="mp-gd-msg mp-gd-none">${esc(tt(TX.gNone))} <button type="button" class="f-btn mp-gd-procs" data-go="fuel?focus=${side}">${esc(tt(TX.gToProcs))}</button></p>`;
};
/** La date du fichier du sol (« cycle » : le jour de sa lecture, avec les procédures) : « Sol lu avec les procédures du … ». */
const srcHtml = rec => rec.cycle ? `<p class="mp-gd-msg mp-gd-src">${esc(tt(TX.gSrc, {
  d: rec.cycle
}))}</p>` : '';
const listHtml = icao => {
  const rec = recOf(icao);
  if (!rec || rec.status === 'loading') return `<p class="mp-gd-msg">${esc(tt(TX.gLoading))}</p>`;
  if (rec.status === 'none') return noneHtml(icao);
  const rows = rowsOf(icao),
    tw = rec.items.filter(it => it.kind === 'twy'),
    unnamed = tw.filter(it => !it.name).length,
    // la source ne nomme pas tout (OpenStreetMap : LFST, 13 voies nommées sur 213) : dit, pour qu'une carte sans noms ne passe pas pour un défaut (SOG-0232)
    said = unnamed ? `<p class="mp-gd-msg f-muted mp-gd-unnamed">${esc(tt(TX.gUnnamed, {
      n: unnamed,
      m: tw.length
    }))}</p>` : '';
  if (!rows.length) return said + `<p class="mp-gd-msg">${esc(tt(TX.gNoMatch))}</p>`;
  return srcHtml(rec) + said + rows.slice(0, ROWS_MAX).map(rowHtml).join('') + (rows.length > ROWS_MAX ? `<p class="mp-gd-msg">${esc(tt(TX.gMore, {
    n: rows.length - ROWS_MAX
  }))}</p>` : '');
};
const shell = icao => `<div class="mp-gd" data-icao="${esc(icao)}"><input type="search" class="mp-gd-q" placeholder="${esc(tt(TX.gFilter))}" aria-label="${esc(tt(TX.gFilter))}" autocomplete="off" spellcheck="false"><div class="mp-gd-chips" role="group">${KINDS.map(k => `<button type="button" class="mp-gd-chip" data-kind="${k}" aria-pressed="${G().kinds[k]}">${esc(kindText(k))}</button>`).join('')}</div><div class="mp-gd-list" role="list">${listHtml(icao)}</div><button type="button" class="f-btn primary mp-gd-done" data-gdone>${esc(tt(TX.gDone))}</button></div>`;

function render() {
  const g = G(),
    list = S.dbodyEl?.querySelector('.mp-gd-list');
  if (list && S.dpanel === 'ground') {
    const h = listHtml(g.icao);
    if (list.innerHTML !== h) list.innerHTML = h;
  }
}
/** Met à jour la marque « non dessiné » des lignes ouvertes (sans refaire la liste). */
function marks() {
  const g = G();
  const rows = new Map(rowsOf(g.icao).map(r => [r.id, r]));
  for (const b of S.dbodyEl?.querySelectorAll('.mp-gd-row') || []) {
    const r = rows.get(b.dataset.id);
    setData(b, 'drawn', r && notDrawn(r) ? '0' : '1');
  }
}
/** Ouvre le panneau du sol d'un terrain (départ ou arrivée du vol). */
export function openFor(icao) {
  const g = G();
  g.icao = icao;
  if (!recOf(icao)) load(icao);
  status(icao);
  Promise.resolve(wantRunways([icao])).then(() => S && S.dpanel === 'ground' && g.icao === icao &&
    render()); // les pistes arrivent après la liste
  const title = tt(TX.gTitle, {
    icao
  });
  openData('ground', `ground:${icao}`, title, () => shell(icao), title);
  const q = S.dbodyEl.querySelector('.mp-gd-q');
  if (q && q.value !== g.q) q.value = g.q;
  schedule();
}
/** Surligne l'élément id (ligne, point ou trait) ou plus rien ; fromMap : sa ligne vient sous les yeux. */
export function setGroundHl(id, fromMap = false) {
  const g = G();
  id = id || null;
  if (g.hl === id) return;
  g.hl = id;
  for (const b of S.dbodyEl?.querySelectorAll('.mp-gd-row') || []) setData(b, 'hl', b.dataset.id === id ? '1' : '0');
  if (id && fromMap) S.dbodyEl?.querySelector(`.mp-gd-row[data-id="${CSS.escape(id)}"]`)?.scrollIntoView({
    block: 'nearest'
  });
  schedule();
}
/** « Voir » : cadre l'élément (la boîte d'un trait, le point au zoom 17). */
function see(id) {
  if (id.startsWith('rwy:')) { // une piste : son seuil, assez près pour voir les voies qui y mènent
    const p = runwayPoint(G().icao, id.slice(4));
    if (p && S.map) S.map.easeTo({
      center: [p.lon, p.lat],
      zoom: Math.max(16, S.map.getZoom()),
      animate: false
    });
    return;
  }
  const its = [...G().cache.values()].flatMap(r => r.items || []).filter(x => grpOf(x) === id),
    it = its[0];
  if (!it || !S.map) return;
  const box = its.reduce((b, x) => [Math.min(b[0], x.box[0]), Math.min(b[1], x.box[1]), Math.max(b[2], x.box[2]), Math.max(b[3], x.box[3])],
    its[0].box);
  if (it.line) S.map.fitBounds([
    [box[0], box[1]],
    [box[2], box[3]]
  ], {
    padding: 60,
    maxZoom: 17,
    animate: false
  });
  else S.map.easeTo({
    center: it.point,
    zoom: 17,
    animate: false
  });
}
/** Gestes du panneau (délégués : la liste est refaite) et du bouton de la carte du terrain ; rend la fonction d'arrêt. */
export function groundEvents() {
  const el = S.dbodyEl,
    host = S.mapEl || el,
    on = () => S?.dpanel === 'ground',
    clickAny = e => {
      const b = e.target.closest?.('[data-ground]');
      if (b) openFor(b.dataset.ground);
    },
    click = e => {
      if (!on()) return;
      if (e.target.closest('[data-gdone]')) return endData('ground');
      const rb = e.target.closest('[data-gretry]');
      if (rb) return retry(rb.dataset.gretry);
      const chip = e.target.closest('.mp-gd-chip');
      if (chip) {
        const k = chip.dataset.kind;
        G().kinds[k] = !G().kinds[k];
        chip.setAttribute('aria-pressed', String(G().kinds[k]));
        render();
        return schedule();
      }
      const row = e.target.closest('.mp-gd-row');
      if (row) {
        setGroundHl(row.dataset.id);
        see(row.dataset.id);
      }
    },
    input = e => {
      if (!on() || !e.target.matches?.('.mp-gd-q')) return;
      G().q = e.target.value;
      render();
    },
    over = e => {
      if (on()) setGroundHl(e.target.closest?.('.mp-gd-row')?.dataset.id ?? null);
    },
    out = e => {
      if (on() && !e.relatedTarget?.closest?.('.mp-gd-row')) setGroundHl(null);
    },
    ev = [
      ['click', click],
      ['input', input],
      ['pointerover', over],
      ['focusin', over],
      ['pointerout', out],
      ['focusout', out]
    ];
  for (const [k, f] of ev) el.addEventListener(k, f);
  document.addEventListener('click', clickAny);
  return () => {
    for (const [k, f] of ev) el.removeEventListener(k, f);
    document.removeEventListener('click', clickAny);
    void host;
  };
}
