// V3 maps — le profil vertical dans la feuille (modules/maps/SPEC.md § 8) : la coupe du vol (profile.js), son dessin à la
// hauteur exacte du corps, les marques NM et les points des voies, le curseur commun (doigt sur le profil, toucher sur la
// route), la ligne sous le profil, la fenêtre sur l'axe des distances (lib/axis_window.js) partagée avec la coupe météo.

import {
  classWord,
  openSpace
} from './lv.js';
import {
  ensureWinds
} from './weather.js';
import {
  canvasDpr
} from './canvas_scale.js';
import {
  S,
  keep,
  tt,
  got,
  setData,
  FT_NM,
  outLon,
  onMission,
  level,
  altTxt,
  nmTxt,
  tileLoader
} from './state.js';
import {
  verticalAt
} from '../../frame/lib/vertical_path.js'; // SOG-0927 : la seule lecture du chemin vertical de Carburant (profile.path)
import {
  flightVertical
} from '../../frame/lib/flight_path.js'; // SOG-0927 : le même chemin, refait par le cadre pour un vol écrit sans profile.path
import {
  createAxisWindow
} from './lib/axis_window.js';
import {
  clearance,
  paintClear,
  clearLine
} from './lib/profile_embed.js';
import {
  TX
} from './texts.js';
import {
  TX as CEIL_TX
} from '../fuel/ceiling.js'; // SOG-0674 : les mots des deux limites de l'aéronef, une seule source avec Carburant
import {
  schedule
} from './draw.js';
import {
  corridorBoxes,
  readOnce,
  FAILED,
  withOtherZones,
  xpNames
} from './data.js';
import {
  groupOf,
  layersNow
} from './layers.js';
import {
  status
} from './screen.js';
import {
  dataHead,
  legendSync,
  redrawSheet,
  sheetFit
} from './sheet_view.js';
import {
  drawProgressProfile,
  isStarted
} from './flight_time.js';
import {
  followTip,
  hoverHtml,
  linger,
  stay
} from './tips.js';
import {
  flownProfilePoints
} from './data.js';
import {
  drawProfileCons
} from './procs.js';
import {
  readSigmets,
  paintSigmets,
  sigmetsAt,
  sigTip,
  sigReach
} from './sigmet_coupe.js';

/** Repères de distance d'une fenêtre : un pas rond (1, 2, 5, 10, 20, 25, 50, 100, 200, 500 NM), deux repères à 40 px au
 *  moins (SPEC § 8.5). */
function nmTicks(from, to, plotW) {
  // un pas rond (1, 2, 5, 10, 20, 25, 50, 100, 250, 500, 1 000, 2 500 NM) : au moins 40 px entre deux repères, jamais plus d'une douzaine dans la fenêtre (SOG-0177)
  const step = [1, 2, 5, 10, 20, 25, 50, 100, 250, 500, 1000, 2500].find(n => plotW * n / Math.max(1e-9, to - from) >= 40 && (to - from) /
      n <= 12) || 5000,
    out = [];
  if (!((to - from) <= 1e6)) return out; // une fenêtre infinie ou absurde : pas de repères
  for (let nm = Math.ceil(from / step) * step; nm <= to + 1e-9; nm += step)
    if (nm > 0) out.push({
      nm
    });
  return out;
}
/** Coupe du vol (SPEC § 8.1) : espaces des types du profil le long de la route (sans plancher ni plafond, sans les régions),
 *  relief Terrarium, sinon MORA ; la fenêtre gardée tant que la route est la même. */
/** Espace qui encombre le profil sans le guider : route libre (FRA), zone W / d'avertissement, zone de recherche météo. */
export const profileNoise = a => /\bFREE RT\b|\bFRA\b/i.test(a?.name || '') || /^(W|WARNING)$/i.test(a?.type || '') ||
  /^W[-\s]|METRESEARCH|WARNING/i.test(a?.name || '');
export async function buildProfile() {
  // le chemin « route + procédures » (points volés) quand il existe ; la carte d'une mission fournit ses propres points
  const f = S.route.flight,
    flown = !S.route.profilePoints && S.route.flown?.length > 1 ? S.route.flown : null,
    pts = S.route.profilePoints || (flown ? flownProfilePoints(flown, f) : S.route.points),
    A = S.ctx.aerodb;
  // la coupe montrée reste pendant qu'elle est refaite (showProf la remplace) : la feuille ne disparaît pas, sa hauteur ne bouge pas
  // un point dont la position est inconnue sur cet appareil (SOG-0420) : pas de coupe à travers le trou, la feuille le dit (drawProfile)
  if (pts.length < 2 || S.route.unknown?.length) {
    S.prof = null;
    S.geo = null;
    S.profOver = null;
    return drawProfile();
  }
  const key = S.route.updated;
  let airspaces = [];
  if (A) {
    const got = await readOnce('profile:airspaces', A.airspaces, corridorBoxes(pts, 2,
        null)), // la lecture de la coupe est gardée comme celles de la carte (SOG-0349)
      list = got === FAILED ? S?.profAirspaces || [] : got;
    if (S && got !== FAILED) S.profAirspaces = got;
    if (!S) return; // la Carte a été quittée pendant la lecture
    const p = S.vprofProfile || S.profile;
    airspaces = MapsRender.selectAirspaces(list, {
      ...withOtherZones(p, list), // la couche « Autres espaces » : le choix de la carte (data.js)
      corridorNm: 0,
      elements: {
        ...p.elements,
        zoneFloor: '',
        zoneCeil: ''
      }
    }, pts);
    // régions (FIR, UIR, UTA, FRA…) : des repères de carte, pas des volumes à franchir
    if (!onMission()) airspaces = airspaces.filter(a => groupOf(a.type) !== 'asFir');
    // espaces à route libre (FRA, codés CTA « FREE RT ASPC »), zones W / d'avertissement et de recherche météo : absents du profil
    // sauf quand la couche « Autres espaces » est allumée sur la carte (utilisateur, 29 octobre : « la pollution par les CTA »)
    if (!onMission() && !layersNow().asOther) airspaces = airspaces.filter(a => !profileNoise(a));
  }
  // les voies que la route suit : leurs segments au long de la route (coupe : bloc de la voie, SPEC § 8.2) ; pas sur une carte de mission
  const wgot = A && !onMission() ? await readOnce('profile:airways', A.airways, corridorBoxes(pts, 2, null)) : [],
    airways = wgot === FAILED ? S?.profAirways || [] : wgot;
  if (S && wgot !== FAILED) S.profAirways = wgot;
  if (!S) return;
  S.terrain ||= SiaProfile.terrainSampler(9, tileLoader(S.ctx));
  // la route modifiée sur la carte (by 'maps') : le profil de Carburant est périmé jusqu'au devis refait ; by est le dernier
  // auteur de tout l'enregistrement (le cadre y écrit progress.actual, by 'frame'), seul 'maps' périme le profil ; un
  // profile.path qui ne couvre plus la coupe est de plus écarté par MapsProfile.build
  const stale = f?.by === 'maps',
    P = stale ? null : f?.profile || null,
    // l'ergonome, 30/12 : au-dessus du plafond déclaré, le profil RÉDUIT de Carburant (overCeil, sans devis) : aucune trajectoire, ni la
    // sienne ni une que SiaProfile calculerait ; la coupe trace les limites et le niveau demandé (paintProfile), la phrase est dite (status)
    over = P?.overCeil ? P : null,
    // la trajectoire que le devis de Carburant compte (SOG-0927) : profile.path et ses repères ; un vol du devis écrit avant eux (tocNm /
    // todNm sans path) : le même chemin refait par le cadre (flightVertical, celui des vents de la route) ; jamais une trajectoire que
    // SiaProfile calculerait seul pour un vol de Carburant
    planned = !P || over ? null : P.path?.length ? {
      path: P.path,
      marks: P.marks
    } : +P.tocNm > 0 || +P.todNm > 0 ? flightVertical(f, {
      flown: flown || undefined
    }) : null,
    opts = (elevation, withMora) => ({
      levelFt: over ? 0 : S.route.levelFt,
      profile: over ? null : P && planned ? {
        ...P,
        marks: planned.marks
      } : P,
      path: planned?.path || null,
      altAt: verticalAt,
      airspaces,
      airways,
      elevation,
      mora: A && withMora ? (lat, lon) => A.mora(lat, outLon(lon)) : null
    }),
    // les échantillons sont sur la route déroulée : relief et MORA lus à la longitude enroulée
    relief = navigator.onLine === false ? null : (lat, lon) => S.terrain(lat, outLon(lon)),
    run = S.profRun = (S.profRun || 0) + 1;
  S.profOver = over;
  // la coupe d'abord sans rien à attendre — ni tuile de relief ni lecture des MORA (« relief indisponible ») : aucune attente ne
  // retient sa construction ; puis refaite avec le relief, ou à défaut les MORA des cases (les limites ASFC des espaces suivent le
  // relief : leur traversée change avec lui), elle la remplace si rien n'a changé entre-temps (SPEC § 8.3)
  S.terrainPending = true;
  const prof = await MapsProfile.build(pts, opts(null, false)).catch(() => null);
  if (!S || S.route.updated !== key || S.profRun !== run) return;
  showProf(prof, pts);
  sigRefresh(() => S.route.updated === key && S.profRun === run); // les SIGMET gardés, lus à chaque coupe construite
  const full = await MapsProfile.build(pts, opts(relief, true)).catch(() => null);
  if (!S || S.route.updated !== key || S.profRun !== run) return;
  S.terrainPending = false;
  if (full) showProf(full, pts); // relief ou MORA arrivés : la coupe complète ; sans relief la note reste (status)
}
/** Les SIGMET gardés par le cadre relus (sigmet_coupe.js : aucune requête) ; leur arrivée redessine les deux coupes, la lecture au curseur,
 *  la ligne d'état et la carte (leurs zones en vue de plan), si la coupe est toujours celle de la lecture (still). */
export function sigRefresh(still = () => true) {
  readSigmets().then(changed => {
    if (!changed || !S || !still()) return;
    drawProfile();
    strip();
    redrawSheet();
    status();
    schedule();
  });
}
/** La coupe calculée posée (S.prof) et dessinée : fenêtre gardée tant que la route est la même, la feuille, la bande, l'état. */
function showProf(prof, pts) {
  S.prof = prof;
  if (S.selSpace && !prof?.crossed?.some(c => c.a === S.selSpace)) S.selSpace =
    null; // le profil refait : l'espace choisi n'est plus traversé
  selFill();
  // fenêtre : gardée tant que la route est la même (le niveau ou les taux ont pu changer), remise dès que ses points diffèrent
  const sig = prof ? pts.map(p => `${p.id || ''}:${(+p.lat).toFixed(4)},${(+p.lon).toFixed(4)}`).join('|') : '',
    same = !!keep.win && keep.win.sig === sig;
  if (!same) keep.win = null;
  for (const w of [S.axw, S.axx].filter(Boolean)) {
    if (same) w.set(keep.win.from, keep.win.to, {
      quiet: true
    });
    else w.reset({
      quiet: true
    });
  }
  S.winSig = sig;
  performance.mark('maps:profile');
  drawProfile();
  strip();
  status();
  schedule();
  if (prof) ensureWinds(); // les barbules de la grille de la coupe, après le profil (SOG-0148) : le modèle de la coupe pèse
}
/** Taille d'un canvas à son cadre (pixels de l'écran) : { W, H, dpr }. */
function fit(c, box) {
  const r = box.getBoundingClientRect(),
    W = Math.max(1, Math.round(r.width)),
    H = Math.max(1, Math.round(r.height)),
    dpr = canvasDpr(W, H); // bornée par la surface (SOG-0067)
  if (c.width !== Math.round(W * dpr) || c.height !== Math.round(H * dpr)) {
    c.width = Math.round(W * dpr);
    c.height = Math.round(H * dpr);
  }
  return {
    W,
    H,
    dpr
  };
}
/** Fenêtre de la route en NM, ou null pour le vol entier. */
export const windowNm = () => S.axw?.zoomed ? {
  from: S.axw.from,
  to: S.axw.to
} : null;
/** Coupe dessinée à la hauteur du corps (SiaProfile), marques NM au bas du cadre, points des voies, puis le curseur ; les
 *  attributs data-* disent ce qui est dessiné (SPEC § 18). */
export function drawProfile() {
  if (!S?.pc) return;
  if (S.profBox.hidden === !!S.prof) S.profBox.hidden = !S.prof;
  // le profil indisponible parce qu'une position est inconnue ici (SOG-0420) : le dit, sans rien tracer
  const gap = S.route.unknown?.length && !S.prof ? tt(TX.gapProfile, {
    id: xpNames(S.route.unknown)
  }) : '';
  if (S.gapEl && S.gapEl.textContent !== gap) S.gapEl.textContent = gap;
  if (S.gapEl && S.gapEl.hidden === !!gap) S.gapEl.hidden = !gap;
  dataHead();
  if (!S.prof || S.dpanel) { // un contenu ouvert : le profil est redessiné à sa fermeture
    clearLine(S.pc, null); // la ligne de la marge sur le relief (posée par le bloc du profil) ne reste pas sans lui
    return;
  }
  const {
    W,
    H,
    dpr
  } = fit(S.pc, S.profBox), raw = S.pc.getContext('2d'), ctx = MapsRender.themed(raw, S.theme);
  raw.setTransform(dpr, 0, 0, dpr, 0, 0);
  // une seule passe de collision, celle de la Carte (SiaAero.pass), avec la liste fermée de la coupe (PROFILE_RANK)
  const g = S.geo = window.SiaAero.pass(ctx, (c, pl) => paintProfile(c, pl, W, H), r => PROFILE_RANK.get(r));
  S.lgCons = g.cons > 0;
  setData(S.pc, 'clear', S.clear?.level ||
    ''); // la croisière sous le relief ou à moins de 500 ft : peinte par paintProfile, dite sous la coupe (SOG-0502)
  clearLine(S.pc, S.clear, tt, {
    nm: nmTxt,
    ft: n => n.toLocaleString(S.ctx.lang())
  });
  S.lgFixes = g.fixes > 0; // la légende ne dit que ce qui est dessiné
  setData(S.pc, 'axis', g.axisOk ? '1' : '0');
  setData(S.pc, 'marks', String(g.marks));
  setData(S.pc, 'toc', g.drawn?.tocTexts?.join('|') || ''); // les étiquettes TOC / TOD écrites sur la coupe (les cas)
  // la fenêtre au centième de NM, comme la coupe (deux arrondis différents d'une même fenêtre ne se comparent pas)
  setData(S.pc, 'window', `${(g.w0 / FT_NM).toFixed(2)},${(g.w1 / FT_NM).toFixed(2)}`);
  setData(S.pc, 'scale', `${g.bottom},${g.top}`);
  setData(S.pc, 'over', S.profOver ? '1' : ''); // le profil réduit au-dessus du plafond (K3391)
  setData(S.pc, 'ceil', g.ceil ? `${g.ceil.ft},${g.ceil.drawn ? 'line' : 'edge'}` : ''); // SOG-0694 : le plafond de l'aéronef, tracé (line) ou dit au bord haut (edge)
  setData(S.pc, 'plot', `${Math.round(g.padL)},${Math.round(g.W - g.padR)}`);
  setData(S.pc, 'ticks', g.ticks.map(m => m.nm).join(','));
  legendSync();
  drawCursor();
  winSync();
}
/** La liste fermée des priorités de la coupe (SPEC § 3) : TOC / TOD, contraintes des procédures choisies, paliers, espaces,
 *  obstacles, points des voies ; la case « +n » des espaces est réservée avant tout. */
const PROFILE_RANK = new Map(['plan', 'constraint', 'level', 'zone', 'awy', 'obstacle', 'fix', 'zoneLow'].map((k, i) => [k, i]));
/** Les points des voies et les balises à moins de 3 NM de la route, avec leur abscisse sur elle : projetés UNE fois pour un profil et les données lues (SOG-0305 : chaque dessin de la coupe — chaque
 *  image d'un déplacement ou d'un zoom de sa fenêtre — projetait tous les points des voies et toutes les balises de la zone lue, 104 ms avec 4 000 d'entre eux, 2 images par seconde sur un
 *  vol de 4 500 NM) ; un dessin ne fait plus que les placer. Refait quand le profil, les voies, les balises ou les points de la route changent d'objet. */
function routeFixes() {
  const d = S.data?.data,
    c = S.profFixes;
  if (c && c.prof === S.prof && c.awy === d?.airways && c.nav === d?.navaids && c.pts === S.route.points) return c.list;
  const ends = new Map();
  for (const w of d?.airways || [])
    for (const e of [w.a, w.b])
      if (e?.id) ends.set(e.id, e);
  for (const n of d?.navaids || []) ends.set(n.id, n);
  const own = new Set(S.route.points.map(p => p.id)),
    list = [];
  for (const e of ends.values()) {
    if (own.has(e.id)) continue;
    const pr = MapsProfile.project(S.prof, e.lat, e.lon);
    if (pr.s != null && pr.offNm <= 3) list.push({
      id: e.id,
      s: pr.s,
      xp: !!e.xp // un point du réseau X-Plane (non officiel) : l'encre atténuée, comme sur la carte (l'ergonome, 30 déc. 2026)
    });
  }
  S.profFixes = {
    prof: S.prof,
    awy: d?.airways,
    nav: d?.navaids,
    pts: S.route.points,
    list
  };
  return list;
}
/** Les traits du profil réduit (l'ergonome, 30/12 : au-dessus du plafond déclaré, sans devis) : la limite de montée calculée quand
 *  Carburant l'a écrite, nommée par ses mots, puis le niveau demandé (« FL160 »), au-dessus ; [] pour un autre profil. Le plafond
 *  déclaré reste le trait de toujours (ceilFt), ses mots au bord haut. */
function overLines(P) {
  return P ? [+P.climbLimitFt > 0 ? {
    ft: +P.climbLimitFt,
    text: tt(CEIL_TX.profCalc, {
      n: level(+P.climbLimitFt)
    }),
    kind: 'limit'
  } : null, {
    ft: +P.overCeil.levelFt,
    text: level(+P.overCeil.levelFt),
    kind: 'level'
  }].filter(Boolean) : [];
}
/** Un tour de la passe de la coupe (ctx, placeur pl) : la coupe (SiaProfile), les contraintes, les marques NM au bas du cadre, les
 *  points des voies ; rend la géométrie, avec cons (contraintes dessinées), ticks (marques NM) et fixes (points des voies
 *  écrits). */
function paintProfile(ctx, pl, W, H) {
  const g = MapsProfile.draw(ctx, S.prof, {
    W,
    H,
    scale: W < 500 ? .78 : 1,
    window: windowNm(),
    select: S.selSpace,
    // SOG-0694 : le glisser d'un palier élargit l'échelle ; les bandes des SIGMET aussi
    reach: Math.max(S.edit?.reach || 0, sigReach()),
    levelFt: S.route?.levelFt || 0,
    ceilFt: (S.profOver ? +S.profOver.declaredCeilingFt : S.route?.ceilFt) ||
      0, // SOG-0694 : la plus basse des deux limites de l'aéronef (tracée si elle tombe dans l'échelle, sinon dite au bord haut)
    // SOG-0674 : nommée par les mots de Carburant (ceiling.js), dans la langue de l'écran : la limite calculée n'est jamais « plafond »
    ceilText: S.profOver?.declaredCeilingFt > 0 ? tt(CEIL_TX.profCeil, {
      n: level(+S.profOver.declaredCeilingFt)
    }) : S.route?.ceilFt > 0 ? tt(S.route.ceilCalc ? CEIL_TX.profCalc : CEIL_TX.profCeil, {
      n: level(S.route.ceilFt)
    }) : '',
    lines: overLines(S.profOver), // le profil réduit : la limite de montée calculée et le niveau demandé, au-dessus du plafond
    placer: pl
  });
  // la marge de la croisière sur le relief lu (SOG-0502) : la part fautive de la ligne et son chiffre, peints par le bloc du profil
  paintClear(ctx, g, S.prof, S.clear = clearance(S.prof), {
    scale: W < 500 ? .78 : 1
  });
  // paliers de contraintes des procédures choisies, sur la trajectoire prévue
  g.cons = onMission() ? 0 : drawProfileCons(ctx, g);
  // les SIGMET de la route (maquette sigmet_coupe.html) : leurs bandes et la trajectoire épaissie en rouge dedans
  paintSigmets(ctx, g, pl, a => yAtAlt(g, a));
  // marques NM (celles de la carte) ; dans une fenêtre, des repères au pas rond de ce qui est visible
  const yb = g.H - g.padB,
    inX = x => x >= g.padL - .5 && x <= g.W - g.padR + .5,
    ticks = g.ticks = nmTicks(g.zoomed ? g.w0 / FT_NM : 0, g.zoomed ? g.w1 / FT_NM : S.prof.total / FT_NM, g.W - g.padL - g.padR).filter(
      m => inX(MapsProfile
        .xOf(g, m.nm * FT_NM)));
  ctx.save();
  ctx.strokeStyle = '#8e24aa';
  ctx.fillStyle = '#8e24aa';
  ctx.font = '600 9px Arial,sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  // les chiffres passent SOUS l'axe, sur la ligne des noms de terrains : le tracé ne les barre plus ; un chiffre trop près d'un nom (ou du chiffre posé avant lui) se tait,
  // son trait reste (aucun chevauchement de boîtes, mesuré à la largeur du texte)
  const sc = W < 500 ? .78 : 1,
    ly = yb + 12 * sc;
  let lastX1 = -Infinity;
  for (const m of ticks) {
    const x = MapsProfile.xOf(g, m.nm * FT_NM),
      hw = ctx.measureText(String(m.nm)).width / 2 + 3;
    ctx.beginPath();
    ctx.moveTo(x, yb - 4);
    ctx.lineTo(x, yb + 4);
    ctx.stroke();
    if (x - hw < lastX1 || (g.names || []).some(n => x + hw > n.x0 && x - hw < n.x1)) continue;
    lastX1 = x + hw;
    ctx.fillText(String(m.nm), x, ly);
  }
  // points des voies et balises à moins de 3 NM de la route : petit triangle et nom, 30 px au moins entre deux, jamais sur un
  // libellé d'espace ; une coupe basse (moins de 90 px de tracé) n'en a pas
  const marks = [];
  for (const e of g.H - g.padT - g.padB < 90 ? [] : routeFixes())
    if (inX(MapsProfile.xOf(g, e.s))) marks.push({
      id: e.id,
      x: MapsProfile.xOf(g, e.s),
      xp: e.xp
    });
  marks.sort((a, b) => a.x - b.x);
  ctx.fillStyle = S.theme.fg;
  ctx.strokeStyle = S.theme.fg;
  let lastX = -Infinity,
    nFix = 0;
  for (const m of marks) {
    const y = yb - 22,
      w = ctx.measureText(m.id).width / 2 + 2;
    if (m.x - lastX < 30 || !MapsRender.kit.ask(pl, {
        layer: 'profile',
        rank: 'fix',
        key: `fx:${m.id}`,
        boxes: [{
          x0: m.x - w,
          y0: y - 14,
          x1: m.x + w,
          y1: y + 3
        }]
      })) continue;
    lastX = m.x;
    nFix++;
    ctx.beginPath();
    ctx.moveTo(m.x, y - 4);
    ctx.lineTo(m.x + 3.5, y + 2);
    ctx.lineTo(m.x - 3.5, y + 2);
    ctx.closePath();
    // une seule règle : non officiel = atténué, partout où il est dessiné (X-Plane, xplane.js)
    ctx.fillStyle = ctx.strokeStyle = m.xp ? S.theme.muted : S.theme.fg;
    ctx.stroke();
    ctx.fillText(m.id, m.x, y - 5);
  }
  ctx.restore();
  g.fixes = nFix;
  return g;
}
/** Le repère de la route (le nom sous la coupe) à 12 px au plus de l'abscisse x du cadre, le plus proche, ou null ; seuls les points
 *  de la fenêtre et de la route (pas ceux des voies) comptent. */
function markAt(x) {
  const g = S.geo;
  let best = null,
    bd = 12.5;
  for (const m of S.prof?.marks || []) {
    const d = m.name && !m.proc ? Math.abs(MapsProfile.xOf(g, m.s) - x) :
      Infinity; // SOG-0760 (d) : un point de la SID ou de la STAR n'est pas un point de la route (celui de Carburant)
    if (d < bd) {
      bd = d;
      best = m.name;
    }
  }
  return best;
}
/** SOG-0321 : le point de la route sous le pointeur sur la coupe, dit à la Carte par l'événement de fenêtre « route-point-hover » { id }
 *  (celui de la liste de Carburant, un seul contrat) ; { id: null } hors d'un point, à la sortie et au démontage. Un envoi par changement. */
function pointSay(id) {
  if ((S.profHl ?? null) === id) return;
  S.profHl = id;
  window.dispatchEvent(new CustomEvent('route-point-hover', {
    detail: {
      id
    }
  }));
}
/** « Vol entier » : dans l'en-tête, devant un dessin, tant que la fenêtre est resserrée ; écrit seulement s'il change. */
export function winSync() {
  if (!S?.wholeBtn || !S.axw) return;
  const on = (S.dpanel === 'weather' ? !!S.wxGeo : !S.dpanel && !!S.prof) && S.axw.zoomed;
  if (S.wholeBtn.hidden === on) S.wholeBtn.hidden = !on;
}
let profRaf = 0;
/** Fenêtre changée par un geste (profil ou coupe) : gardée le temps de la page, le dessin montré redessiné au prochain tour
 *  d'animation (un seul). */
export function onWindow() {
  keep.win = S.axw.zoomed ? {
    sig: S.winSig,
    from: S.axw.from,
    to: S.axw.to
  } : null;
  if (!profRaf) profRaf = requestAnimationFrame(() => {
    profRaf = 0;
    if (!S) return;
    if (S.dpanel === 'weather') redrawSheet();
    else drawProfile();
  });
}
/** Dessin de fenêtre abandonné (démontage). */
export function cancelProfile() {
  if (profRaf) cancelAnimationFrame(profRaf);
  profRaf = 0;
}
/** Curseur sur le profil (trait vertical, point à l'altitude prévue), sur son canvas ; progression d'un vol démarré ; le
 *  palier en cours de glisser du mode Édition. */
export function drawCursor() {
  if (!S?.pcur || !S.geo) return;
  const {
    W,
    H,
    dpr
  } = fit(S.pcur, S.profBox), ctx = S.pcur.getContext('2d'), g = S.geo;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  ctx.save();
  ctx.beginPath();
  ctx.rect(g.padL, 0, g.W - g.padL - g.padR, H); // rien hors du cadre de tracé
  ctx.clip();
  if (!onMission() && isStarted(S.route.flight)) drawProgressProfile(ctx);
  ctx.restore();
  if (S.edit.ldrag) got('edit')?.drawLevelDrag(ctx);
  if (S.axSel) { // le rectangle de Maj + glisser (lib/axis_window.js) : une bande sur la hauteur du tracé
    const x0 = Math.max(g.padL, MapsProfile.xOf(g, S.axSel.from * FT_NM)),
      x1 = Math.min(g.W - g.padR, MapsProfile.xOf(g, S.axSel.to * FT_NM));
    if (x1 > x0) {
      ctx.save();
      ctx.globalAlpha = .18;
      ctx.fillStyle = S.theme.accent;
      ctx.fillRect(x0, g.padT, x1 - x0, g.H - g.padT - g.padB);
      ctx.globalAlpha = .9;
      ctx.strokeStyle = S.theme.accent;
      ctx.lineWidth = 1;
      ctx.strokeRect(x0 + .5, g.padT + .5, x1 - x0 - 1, g.H - g.padT - g.padB - 1);
      ctx.restore();
    }
  }
  if (S.cursor == null) return;
  const x = MapsProfile.xOf(g, S.cursor),
    info = MapsProfile.at(S.prof, S.cursor);
  if (x < g.padL - .5 || x > g.W - g.padR + .5) return; // hors de la fenêtre
  ctx.save();
  ctx.strokeStyle = S.theme.accent;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(x, g.padT);
  ctx.lineTo(x, g.H - g.padB);
  ctx.stroke();
  if (info.alt != null) {
    ctx.beginPath();
    ctx.arc(x, yAtAlt(g, info.alt), 5, 0, Math.PI * 2);
    ctx.fillStyle = S.theme.accent;
    ctx.fill();
  }
  ctx.restore();
}
/** Hauteur y du profil pour une altitude (ft), bornée au cadre, et l'inverse. */
export const yAtAlt = (g, a) => g.padT + (g.H - g.padT - g.padB) * (1 - (Math.min(Math.max(a, g.bottom), g.top) - g.bottom) / (g.top - g
  .bottom));
export const altAtY = (g, y) => g.bottom + (1 - (y - g.padT) / (g.H - g.padT - g.padB)) * (g.top - g.bottom);
/** Ligne sous le profil (feuille agrandie) : distance, altitude prévue, relief ou MORA, espaces sous le curseur du plus haut
 *  au plus bas, ou « hors des espaces montrés » ; vide sans curseur. */
/** Plus d'espace choisi dans le profil (un autre volet s'ouvre : la légende, la météo, les couches, les modes ; SOG-0192) : sa pastille « nom, limites, Fiche » s'en va. */
export function clearSel() {
  if (!S?.selSpace) return;
  S.selSpace = null;
  S.selList = null;
  selFill();
  drawProfile();
}
/** L'espace choisi dans le profil (SOG-0163) : son nom et ses limites et le bouton « Fiche », sur le profil (la ligne dessous n'est visible que feuille ouverte à fond) ; écrit seulement s'il change. */
function selFill() {
  const el = S?.selEl;
  if (!el) return;
  const sel = S.selSpace && S.prof ? MapsRender.sia(S.selSpace, classWord)[0] : '';
  if (el.dataset.k === sel) return;
  el.dataset.k = sel;
  const was = !el.hidden;
  el.hidden = !sel;
  // le bandeau, une ligne à lui au-dessus du tracé (SOG-0790) : la feuille grandit ou rend sa ligne dans la même image, le tracé
  // ne bouge pas sous le doigt (sheetFit lit sa hauteur)
  const fit = () => {
    if (was !== !el.hidden) {
      sheetFit();
      S.sh?.settle?.();
    }
  };
  if (!sel) {
    el.replaceChildren();
    return fit();
  }
  const b = document.createElement('button'),
    t = document.createElement('span');
  b.type = 'button';
  b.className = 'f-btn mp-sp-btn';
  b.dataset.spfiche = '1';
  b.textContent = tt(TX.spBtn);
  t.textContent = sel;
  el.replaceChildren(t, b);
  fit();
}

function strip() {
  if (!S?.stripEl) return;
  let text = '';
  if (S.prof && S.cursor != null) {
    const i = MapsProfile.at(S.prof, S.cursor),
      zones = MapsRender.sortAirspacesTopDown(i.zones).map(z => MapsRender.sia(z, classWord)[0]);
    text = [tt(TX.dist, {
      d: i.nm.toFixed(i.nm < 10 ? 1 : 0)
    }), i.alt != null ? tt(TX.planned, {
      a: level(i.alt)
    }) : '', i.terrain != null ? tt(TX.terrain, {
      h: altTxt(i.terrain)
    }) : Number.isFinite(i.mora) ? tt(TX.mora, {
      h: altTxt(i.mora)
    }) : '', i.alt != null && i.terrain != null ? tt(TX.agl, {
      h: altTxt(i.alt - i.terrain)
    }) : '', zones.length ? zones.join(', ') : tt(TX.noZoneHere), ...sigmetsAt(S.cursor).map(x => x.head)].filter(Boolean).join(' · ');
  }
  if (S.stripEl.textContent !== text) {
    S.stripEl.textContent = text;
    S.stripEl.title = text;
  }
}
/** Curseur commun à la distance s (mètres ; null : effacé) : profil, carte, ligne et coupe le suivent ; data-cursor-nm. */
export function setCursor(s) {
  S.cursor = s;
  setData(S.mapEl, 'cursorNm', s == null ? '' : String(Math.round(s / FT_NM * 10) / 10));
  drawCursor();
  strip();
  schedule();
  redrawSheet();
}

/** Gestes du profil : la fenêtre (deux doigts, double toucher, Ctrl + molette ; jamais un seul doigt, désarmée en mode
 *  Édition et sous un autre contenu) et le curseur commun avec l'infobulle des espaces traversés. Rend les fonctions d'arrêt. */
export function profileEvents() {
  const routeNm = () => S.prof ? S.prof.total / FT_NM : 0;
  S.axw = createAxisWindow(S.profBox, {
    total: routeNm,
    min: 5,
    plot: () => S.geo ? {
      x0: S.geo.padL,
      x1: S.geo.W - S.geo.padR
    } : null,
    enabled: () => !S.edit.on && !S.dpanel,
    onSelect: sel => { // Maj + glisser : le rectangle se montre sur la couche du curseur, jusqu'à la levée
      S.axSel = sel;
      drawCursor();
    },
    onChange: (f, t) => {
      S.axx?.set(f, t, {
        quiet: true
      }); // la coupe porte la même fenêtre
      onWindow();
    }
  });
  S.wholeBtn.addEventListener('click', () => S.axw.reset());
  const onProf = e => {
    if (S.axw.active || !S?.geo || S.edit.ldrag || (e.type === 'pointermove' && !e.buttons && e.pointerType !== 'mouse')) return;
    const r = S.profBox.getBoundingClientRect(),
      x = e.clientX - r.left;
    setCursor(MapsProfile.sOf(S.geo, x));
    pointSay(markAt(x));
    profTip(x, e.clientY - r.top);
  };
  /** La bulle du profil au point du curseur (x, y : px dans le profil). SOG-0790 (l'ergonome, 03/12) : un espace choisi est déjà nommé sur
   *  le profil (.mp-spsel, avec « Fiche ») : la bulle ne dit que les AUTRES espaces du point, pas de bulle s'il n'y en a pas, et elle reste
   *  dans le tracé : à droite de l'axe vertical, au-dessus du sol et de ses repères de distance (les repères restent lisibles) ; la même règle de
   *  place sans espace choisi (l'ergonome, 03/12). */
  const TICKS_PX = 18; // la rangée des repères de distance (police de 9 px posée à 7 px au-dessus du sol) : la bulle reste au-dessus
  const profTip = (x, y) => {
    const zones = MapsProfile.at(S.prof, S.cursor).zones,
      shown = S.selSpace ? zones.filter(z => z.a !== S.selSpace) : zones,
      sig = sigmetsAt(S.cursor); // un SIGMET sous le curseur : la bulle le lit d'abord (maquette sigmet_coupe.html)
    if (!zones.length && !sig.length) return linger('prof');
    stay('prof');
    if (!shown.length && !sig.length) {
      S.ptipEl.hidden = true;
      return;
    }
    const l = shown.map(z => MapsRender.sia(z, classWord)[0]),
      tip = sigTip(S.cursor, null, l); // la bulle d'un SIGMET, la même dans la coupe météo (sigmet_coupe.js)
    followTip(S.ptipEl, S.profBox, x, y, tip || hoverHtml(l[0], l.length > 2 ? `${l[1]} ${tt(TX.tipMore, {
      n: l.length - 2
    })}` : l[1] || ''), {
      left: S.geo.padL,
      bottom: S.geo.H - S.geo.padB - (S.geo.ticks?.length ? TICKS_PX : 0)
    });
  };
  S.profBox.addEventListener('pointerleave', e => {
    pointSay(null);
    if (e.pointerType === 'mouse') linger('prof');
  });
  S.profBox.addEventListener('pointerup', e => {
    if (e.pointerType !== 'mouse') {
      pointSay(null); // le surlignage de la carte ne reste pas après le doigt
      linger('prof'); // doigt levé : l'infobulle reste 5 s
    }
  });
  S.profBox.addEventListener('pointercancel', () => pointSay(null));
  S.profBox.addEventListener('pointerdown', onProf);
  S.profBox.addEventListener('pointermove', onProf);
  // un appui sur un bloc d'espace du profil : sa fiche (SOG-0163) — le bloc dont les limites contiennent l'altitude touchée, le plus étroit
  // d'abord ; un appui ailleurs ne fait que placer le curseur
  S.profBox.addEventListener('click', e => {
    const g = S.geo;
    if (!g || S.axw.active || S.edit.on || S.dpanel || !S.prof) return;
    const r = S.profBox.getBoundingClientRect(),
      ft = g.bottom + (1 - (e.clientY - r.top - g.padT) / (g.H - g.padT - g.padB)) * (g.top - g.bottom),
      SA = window.SiaAero,
      zones = MapsProfile.at(S.prof, S.cursor).zones.filter(z => z.a),
      lo = a => SA?.limitFt?.(a.lower, false) || 0,
      up = a => {
        const v = SA?.limitFt?.(a.upper, true);
        return Number.isFinite(v) ? v : Infinity;
      },
      hit = zones.filter(z => ft >= lo(z.a) && ft <= up(z.a)).sort((x, y) => (up(x.a) - lo(x.a)) - (up(y.a) - lo(y.a)))[0];
    if (!hit) { // un appui hors d'un bloc : plus d'espace choisi (le profil n'est jamais remplacé sans geste explicite)
      if (S.selSpace) {
        S.selSpace = null;
        drawProfile();
        selFill();
      }
      return;
    }
    if (S.selSpace === hit.a) return openSelected(zones.map(z => z.a)); // le second appui sur le bloc choisi ouvre sa fiche
    S.selList = zones.map(z => z
      .a); // la pile du point touché : celle de la fiche, même si la souris, en allant au bouton « Fiche », déplace le curseur
    S.selSpace = hit.a; // le premier le choisit : surligné, son nom et ses limites et le bouton « Fiche » sur le profil
    drawProfile();
    selFill();
    profTip(e.clientX - r.left, e.clientY - r.top); // la bulle ne le redit pas (SOG-0790)
  });
  S.selEl?.addEventListener('click', e => {
    if (e.target.closest?.('[data-spfiche]') && S.selSpace) openSelected(S.selList?.length ? S.selList : S.prof ? MapsProfile.at(S.prof,
        S.cursor).zones.map(z => z.a)
      .filter(Boolean) : []);
  });
  const openSelected = list => openSpace(S.selSpace, list.includes(S.selSpace) ? list : [S.selSpace, ...list]);
  return [() => {
    pointSay(null);
    S.axw.stop();
  }];
}
