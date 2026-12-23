// V3 maps — le mode Édition (modules/maps/SPEC.md § 12), chargé au premier appui sur « Édition » (meta.lazy) : déplacer un
// point tournant (appui à 22 px, posé sur un point à 20 px ou libre), ajouter (« + » armé, appui long), la carte d'un point
// (niveau, « Retirer »), les paliers glissés sur le profil, « Annuler » ; chaque geste montré tout de suite, l'enregistrement
// du vol écrit 400 ms après le dernier par le seul écrivain de frame/lib/current_flight.js (setRoute, ce que la Carte a changé depuis sa lecture, by 'maps').

import {
  S,
  keep,
  esc,
  tt,
  setLabel,
  setPressed,
  flightPath,
  outLon,
  dLon,
  level,
  four,
  failNote,
  holdMemory,
  releaseMemory
} from './state.js';
import {
  unwrapLons
} from '../../frame/lib/geo.js';
import {
  textFromPoints,
  icaoCoord
} from '../../frame/lib/route_text.js';
import {
  setRoute,
  changesOf,
  routeBase
} from '../../frame/lib/current_flight.js';
import {
  TX
} from './texts.js';
import {
  withClosed
} from './nature.js'; // « fermé » à côté du code d'un terrain fermé (l'ergonome, 24 déc. 2026)
import {
  schedule
} from './draw.js';
import {
  pointsOf,
  buildPath
} from './data.js';
import {
  closePanels
} from './layers.js';
import {
  header,
  syncButtons
} from './screen.js';
import {
  buildProfile,
  drawCursor,
  setCursor,
  yAtAlt,
  altAtY,
  drawProfile
} from './profile_view.js';
import {
  hitTest,
  anchorsOf,
  snapTo,
  createUndo,
  dragHandles,
  tapPosition
} from './lib/map_edit.js';
import {
  hideTips,
  showTip,
  directHtml,
  mapTip,
  llAt as llOf
} from './tips.js';

/** Rayon d'appui sur un point de la route (px) et rayon d'accroche d'un point où se poser (px). */
const HIT = 22,
  SNAP = 20;
/** Retenue de l'annulation (gestes gardés en mémoire, lib/map_edit.js createUndo). */
const UNDO_MAX = 20;

const placed = p => Number.isFinite(+p?.lat) && Number.isFinite(+p?.lon);
/** Le vol tel que la Carte l'a lu : ce que l'édition modifie et écrit. S.route.flight porte en plus les positions que ce poste connaît des points d'X-Plane (SOG-0420), qui ne partent jamais au dépôt (SOG-0375). */
const rawFlight = () => S.route.raw || S.route.flight;
/** Points de l'enregistrement aux longitudes continues, tous leurs champs gardés (wind, via, awy…). Un point nommé SANS position (lu dans
 *  X-Plane, { id, local: 'xplane' } : sa position ne part pas avec le vol, SOG-0375) n'est pas ici : la Carte ne le dessine pas, ne le
 *  déplace pas ; withUnplaced le remet à sa place à l'écriture. */
const rawPoints = () => unwrapLons((rawFlight()?.route?.points || []).filter(placed));
/** Les points posés d'un geste (pts : les points AVEC position, dans l'ordre d'après le geste) et les points sans position de l'ancien
 *  enregistrement (old), chacun entre les mêmes voisins : après le point posé qui le précédait (même nom, le plus proche de son rang), sinon
 *  avant celui qui le suivait (un point déplacé change de nom), sinon à son rang. Rien n'est inventé, rien n'est retiré, leur ordre est gardé. */
function withUnplaced(old, pts) {
  const all = (old || []).filter(Boolean);
  if (all.every(placed)) return pts;
  const was = all.filter(placed),
    key = p => String(p?.id ?? '').toUpperCase(),
    find = (p, near) => {
      let at = -1;
      pts.forEach((q, i) => {
        if (key(q) === key(p) && (at < 0 || Math.abs(i - near) < Math.abs(at - near))) at = i;
      });
      return at;
    },
    gaps = pts.map(() => []).concat([
      []
    ]); // gaps[g] : les points sans position posés AVANT pts[g] (g = pts.length : après le dernier)
  let rank = -1; // le rang, parmi les points posés de l'ancien enregistrement, du dernier posé rencontré
  for (const p of all) {
    if (placed(p)) {
      rank++;
      continue;
    }
    const before = rank >= 0 ? find(was[rank], rank) : -1,
      after = before < 0 && rank + 1 < was.length ? find(was[rank + 1], rank + 1) : -1;
    gaps[before >= 0 ? before + 1 : after >= 0 ? after : Math.min(Math.max(rank + 1, 0), pts.length)].push(p);
  }
  return gaps.flatMap((g, i) => i < pts.length ? [...g, pts[i]] : g);
}
/** Un point que la mission impose (rendez-vous, cible, source ; Carburant le marque lock: 'mission', SOG-0193 L3) : la Carte ne le déplace ni ne le retire, elle le garde tel quel à l'écriture. */
const locked = p => p?.lock === 'mission';
/** Point de la route sous (x, y) : son rang, ou null ; movable : sans le départ, l'arrivée ni un point imposé par la mission. */
function pointAt(x, y, movable = false) {
  const pts = rawPoints();
  return hitTest(movable ? pts.map((p, i) => i === 0 || i === pts.length - 1 || locked(p) ? null : p) : pts, S.toC, x, y, HIT);
}
/** Points où se poser : balises, terrains, points des voies, points RNAV et de report des données lues (gardés par lecture). */
function anchors() {
  const d = S.data?.data;
  if (!d) return [];
  if (S.edit.anchorsFor === d) return S.edit.anchors;
  S.edit.anchorsFor = d;
  return S.edit.anchors = anchorsOf(d);
}
/** Position sous (x, y) arrondie au millionième de degré, longitude dans [-180, 180[ ; null sans carte. */
function llAt(x, y) {
  const p = llOf(x, y);
  return p && {
    lat: Math.round(p.lat * 1e6) / 1e6,
    lon: Math.round(p.lon * 1e6) / 1e6
  };
}
/** Point où se poser le plus proche de (x, y), à moins de SNAP px ; null sinon. */
function snapAt(x, y) {
  return snapTo(anchors(), S.toC, x, y, SNAP);
}

// ---------------------------------------------------------------- le mode
/** Mode Édition ouvert ou fermé : bouton pressé, colonne de cinq boutons (SPEC § 4), aide dite une fois par page. */
export function setEdit(on) {
  install();
  S.edit.on = on;
  S.edit.drag = null;
  closePanels();
  setPressed(S.editBtn, on);
  setLabel(S.editBtn, tt(on ? TX.editDone : TX.editHelp));
  setAdding(false);
  if (S.el.classList.contains('mp-editing') !== on) S.el.classList.toggle('mp-editing', on);
  S.undoBtn.disabled = !S.edit.undo.size();
  syncButtons();
  hideTips();
  schedule();
}
/** « + » armé ou non : le prochain toucher ajoute un point (son aide est dans le pli « Comment faire », jamais en note). */
export function setAdding(on) {
  S.edit.adding = on;
  setPressed(S.addBtn, on);
}

// ---------------------------------------------------------------- les gestes appliqués
/** Geste appliqué : points (et niveau du premier tronçon) montrés tout de suite, écrits 400 ms après le dernier geste. */
function commit(points, levelFt = null) {
  const f = rawFlight() || {},
    pts = points.map(p => ({
      ...p,
      lat: Math.round(+p.lat * 1e6) / 1e6,
      lon: Math.round(outLon(+p.lon) * 1e6) / 1e6 // écrite dans [-180, 180[
    })),
    dist = pts.length >= 2 ? MapsRender.distances(unwrapLons(pts)).pop() : 0,
    // les points nommés sans position de l'enregistrement gardent leur place (écrits, nommés dans le texte ; ni dessinés ni comptés)
    all = withUnplaced(f.route?.points, pts),
    route = {
      points: all,
      // texte refait depuis les points : les voies des tronçons restés intacts sont gardées
      text: textFromPoints(all, f.route?.text || '', f.route?.points || null),
      distanceNm: Math.round(dist * 10) / 10,
      trackDeg: pts.length >= 2 ? Math.round(MapsRender.trackOf(pts[0], pts[pts.length - 1])) : f.route?.trackDeg,
      from: 'points',
      manual: false
    },
    rec = {
      ...f,
      // route.procedures est le choix de Carburant : la Carte ne l'écrit pas et ne le retire jamais (Carburant remet à « aucune »
      // le côté dont le terrain a changé, et les lecteurs vérifient l'aérodrome)
      route: {
        ...(f.route || {}),
        ...route
      },
      ...(levelFt > 0 ? {
        level: {
          ...(f.level || {}),
          ft: levelFt
        }
      } : {}),
      by: 'maps',
      updated_at: new Date().toISOString()
    };
  S.route = {
    ...S.route,
    flight: rec,
    points: pointsOf(rec),
    levelFt: +rec.level?.ft || 0,
    updated: rec.updated_at
  };
  buildPath(); // le chemin « route + procédures » et les marques NM suivent les nouveaux points
  S.undoBtn.disabled = !S.edit.undo.size();
  header();
  schedule();
  buildProfile();
  // écriture 400 ms après le dernier geste ; le démontage l'envoie tout de suite (S.edit.flush)
  const ctx = S.ctx,
    path = flightPath(),
    base = S.route.base; // ce que la Carte a lu : seul ce qu'elle en a changé est écrit
  clearTimeout(S.edit.saveT);
  S.edit.flush = () => {
    S && (S.edit.saveT = 0, S.edit.flush = null);
    return saveRoute(ctx, path, base, {
      route: rec.route,
      level: rec.level ?? null
    });
  };
  S.edit.saveT = setTimeout(S.edit.flush, 400);
}
/** Écrit ce que la Carte a changé de la route et du niveau depuis sa lecture (base : routeBase de l'enregistrement lu ; mine : sa copie),
 *  par le seul écrivain de frame/lib (setRoute : relit l'enregistrement, applique les clés de route changées et le niveau s'il a changé,
 *  by 'maps') : ce qu'un autre module a écrit entre-temps reste (SOG-0013, SOG-0004) ; rien d'autre (progress, quote, profile sont à
 *  Carburant ou au cadre, route.procedures à Carburant). La base repart de l'enregistrement rendu. */
const ROUTE_NOTE =
  'maps:routeRefused'; // la clé de la note du refus : l'écriture confirmée la retire (le refus d'avant n'est plus vrai : SOG-0607)
let saving = 0, // l'écriture la plus récente seule dit l'état (une plus ancienne qui finit après elle ne le change pas)
  failNoted =
  false; // la note d'échec n'est levée qu'au PREMIER échec ; relevée après une écriture réussie suivie d'un nouvel échec (SOG-0608)
async function saveRoute(ctx, path, base, mine) {
  const mark = ++saving,
    settle = () => {
      // écriture CONFIRMÉE : plus rien de refusé pour ce vol
      if (mark === saving) {
        keep.refused.delete(path);
        releaseMemory(`route:${path}`);
        if (failNoted) ctx.dismissNote?.(
          ROUTE_NOTE); // la note « Route non enregistrée » dirait une chose fausse : elle part avec le refus
      }
      failNoted = false;
    };
  try {
    const ch = changesOf(base, mine);
    if (!ch) return settle();
    const next = await setRoute(ctx.data, path, ch, {
      by: 'maps'
    });
    settle();
    if (S?.ctx === ctx && S.route) S.route.base = routeBase(next);
  } catch (e) {
    // refusée (stockage plein, panne) : l'édition est gardée EN MÉMOIRE pour la réécrire, même si la Carte est quittée (SOG-0608) ; chaque geste, et le remontage, la retentent
    if (mark === saving) keep.refused.set(path, {
      base,
      mine
    });
    // le cadre est dit « tenu en mémoire seulement » (son avertissement du navigateur, sa ligne d'état) ; la note : ma tête, la cause est celle du cadre
    holdMemory(ctx, `route:${path}`, four(TX.memRoute), e);
    if (!failNoted) {
      failNoted = true;
      ctx.notify?.(failNote(ctx, ctx.t(TX.saveHead), e, path), 'err', {
        key: ROUTE_NOTE
      });
    }
  }
}
/** Au montage de la Carte : l'édition de ce vol que le stockage avait refusée est réécrite (setRoute applique sur le vol relu ce que la Carte avait changé : ce
 *  qu'un autre module a écrit entre-temps reste) ; la Carte n'ajoute rien à son écran (le cadre dit l'état) ; refusée encore, elle reste gardée. */
export async function retryRefused() {
  const me = S,
    path = me && flightPath(),
    e = path && keep.refused.get(path);
  if (!e) return;
  await saveRoute(me.ctx, path, e.base, e.mine);
}
/** L'état d'avant le geste gardé pour « Annuler ». */
function remember() {
  S.edit.undo.push({
    points: rawPoints(),
    level: +rawFlight()?.level?.ft || 0
  });
}
/** Point i posé sur a : son nom et sa position, son palier gardé ; son vent et sa voie d'arrivée tombent (il a bougé). */
function movePoint(i, a) {
  const pts = rawPoints(),
    old = pts[i];
  if (locked(old)) return; // imposé par la mission : jamais déplacé
  remember();
  pts[i] = {
    id: a.id,
    lat: a.lat,
    lon: a.lon,
    ...(old?.alt_ft != null ? {
      alt_ft: old.alt_ft
    } : {})
  };
  commit(pts);
}
/** Point a inséré dans le tronçon qu'il allonge le moins. */
function insertPoint(a) {
  const pts = rawPoints();
  if (pts.length < 2) return;
  const gc = (p, q) => MapsRender.distances([p, q]).pop();
  let at = 1,
    best = Infinity;
  for (let i = 0; i < pts.length - 1; i++) {
    const p = {
        lat: +pts[i].lat,
        lon: +pts[i].lon
      },
      q = {
        lat: +pts[i + 1].lat,
        lon: +pts[i + 1].lon
      },
      add = gc(p, a) + gc(a, q) - gc(p, q);
    if (add < best) {
      best = add;
      at = i + 1;
    }
  }
  remember();
  pts.splice(at, 0, {
    id: a.id,
    lat: a.lat,
    lon: a.lon
  });
  commit(pts);
}
/** Pourquoi le lieu a ne s'ajoute pas à la route : 'none' (sans vol, ou un lieu sans nom ni position), 'dep' (il est déjà son départ), 'arr' (son
 *  arrivée), 'in' (un de ses points) ; null : il s'ajoute. La SEULE règle : addPlace la suit, la loupe éteint « Ajouter à la route » par elle (find.js). */
export function addRefusal(a) {
  const pts = rawPoints();
  if (!a?.id || !Number.isFinite(+a.lat) || !Number.isFinite(+a.lon) || pts.length < 2) return 'none';
  const i = pts.findIndex(p => p.id === a.id && Math.abs(+p.lat - a.lat) < 1e-3 && Math.abs(dLon(+p.lon, a.lon)) < 1e-3);
  return i < 0 ? null : i === 0 ? 'dep' : i === pts.length - 1 ? 'arr' : 'in';
}
/** Un lieu ajouté à la route (la loupe, « Ajouter à la route » : SOG-0491) : posé là où il rallonge le moins la route, comme un point ajouté au doigt ; faux quand
 *  addRefusal le refuse (sans vol, le lieu déjà sur la route). */
export function addPlace(a) {
  install();
  if (addRefusal(a)) return false;
  insertPoint({
    id: a.id,
    lat: +a.lat,
    lon: +a.lon
  });
  return true;
}
/** Point i retiré (jamais le départ ni l'arrivée). */
function removePoint(i) {
  const pts = rawPoints();
  if (i <= 0 || i >= pts.length - 1 || locked(pts[i])) return; // ni le départ, ni l'arrivée, ni un point imposé par la mission
  remember();
  pts.splice(i, 1);
  commit(pts);
}
/** Dernier geste repris : points et niveau du vol d'avant. */
export function undoEdit() {
  const prev = S.edit.undo.undo();
  if (!prev) return;
  hideTips();
  commit(prev.points, prev.level);
}
/** Niveau tenu sur le tronçon qui part du point i : celui du point s'il en porte un, sinon le précédent, sinon level.ft. */
function heldLevel(i) {
  const pts = rawPoints();
  let l = +rawFlight()?.level?.ft || 0;
  for (let k = 1; k <= i && k < pts.length - 1; k++)
    if (+pts[k].alt_ft > 0) l = +pts[k].alt_ft;
  return l;
}
/** Palier du tronçon qui part du point i (pas de 1 000 ft) : au départ level.ft, ailleurs alt_ft du point, retiré quand il
 *  redevient celui du tronçon précédent. */
function setLevel(i, ft) {
  const pts = rawPoints();
  ft = Math.max(1000, Math.round(ft / 1000) * 1000);
  if (i < 0 || i >= pts.length - 1 || ft === heldLevel(i)) return;
  remember();
  if (i === 0) return commit(pts, ft);
  const p = {
    ...pts[i]
  };
  if (ft === heldLevel(i - 1)) delete p.alt_ft;
  else p.alt_ft = ft;
  pts[i] = p;
  commit(pts);
}
/** Tronçon du profil sous la distance s (mètres de la coupe) : { i (point qui l'ouvre), s0, s1 }. Les points de la route sont
 *  placés sur la coupe par leur échantillon le plus proche (la coupe suit le chemin « route + procédures », plus long que la
 *  route seule), jamais en arrière du précédent. */
function segmentAt(s) {
  const pts = rawPoints().map(p => ({
      lat: +p.lat,
      lon: +p.lon
    })),
    total = S.geo.total,
    cum = pts.map((p, i) => i === 0 ? 0 : i === pts.length - 1 ? total : MapsProfile.project(S.prof, p.lat, p.lon).s ?? 0);
  for (let i = 1; i < cum.length; i++) cum[i] = Math.max(cum[i], cum[i - 1]);
  for (let i = 0; i < pts.length - 1; i++)
    if (s <= cum[i + 1] || i === pts.length - 2) return {
      i,
      s0: cum[i],
      s1: cum[i + 1]
    };
  return null;
}

// ---------------------------------------------------------------- dessins du mode
/** Palier en cours de glisser sur le profil (canvas du curseur) : trait tireté du tronçon au nouveau niveau, et son nom. */
export function drawLevelDrag(ctx) {
  const d = S.edit.ldrag;
  if (!d?.moved || !S.geo) return;
  const g = S.geo,
    x0 = MapsProfile.xOf(g, d.s0),
    x1 = MapsProfile.xOf(g, d.s1),
    y = yAtAlt(g, d.ft),
    t = level(d.ft);
  ctx.save();
  ctx.strokeStyle = S.theme.accent;
  ctx.lineWidth = 3;
  ctx.setLineDash([7, 4]);
  ctx.beginPath();
  ctx.moveTo(x0, y);
  ctx.lineTo(x1, y);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.font = '700 13px Arial,sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'bottom';
  ctx.lineJoin = 'round';
  ctx.strokeStyle = S.theme.bg;
  ctx.lineWidth = 3;
  ctx.strokeText(t, (x0 + x1) / 2, y - 4);
  ctx.fillStyle = S.theme.accent;
  ctx.fillText(t, (x0 + x1) / 2, y - 4);
  ctx.restore();
}
/** Poignées des points tournants, élastique et point visé (cerclé, nommé) pendant un glisser. */
export function drawEdit(ctx, toC) {
  const pts = rawPoints(),
    acc = S.theme.accent,
    d = S.edit.drag;
  ctx.save();
  ctx.lineWidth = 2;
  ctx.strokeStyle = acc;
  pts.forEach((p, i) => {
    if (i === 0 || i === pts.length - 1 || d?.i === i) return;
    const q = toC(+p.lat, +p.lon);
    ctx.beginPath();
    if (locked(p)) { // imposé par la mission : un carré plein, pas la poignée ronde d'un point qu'on glisse
      ctx.fillStyle = acc;
      ctx.rect(q.x - 5, q.y - 5, 10, 10);
      ctx.fill();
      return;
    }
    ctx.arc(q.x, q.y, 9, 0, Math.PI * 2);
    ctx.stroke();
  });
  if (d?.moved) {
    const a = toC(+pts[d.i - 1].lat, +pts[d.i - 1].lon),
      b = toC(+pts[d.i + 1].lat, +pts[d.i + 1].lon),
      at = d.snap ? toC(d.snap.lat, d.snap.lon) : {
        x: d.x,
        y: d.y
      };
    ctx.setLineDash([6, 4]);
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(at.x, at.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.beginPath();
    ctx.arc(at.x, at.y, d.snap ? 12 : 7, 0, Math.PI * 2);
    ctx.fillStyle = MapsRender.withAlpha(acc, d.snap ? .3 : .15);
    ctx.fill();
    ctx.stroke();
    // nom du point visé, sinon celui du point libre (coordonnées OACI)
    const ll = d.snap ? null : llAt(d.x, d.y),
      name = d.snap ? d.snap.id : ll ? icaoCoord(ll.lat, ll.lon) : '';
    if (name) {
      ctx.font = '700 12px Arial,sans-serif';
      ctx.textBaseline = 'middle';
      ctx.lineJoin = 'round';
      ctx.strokeStyle = S.theme.bg;
      ctx.lineWidth = 3;
      ctx.strokeText(name, at.x + 15, at.y - 12);
      ctx.fillStyle = acc;
      ctx.fillText(name, at.x + 15, at.y - 12);
    }
  }
  ctx.restore();
}

// ---------------------------------------------------------------- touchers
/** Carte d'un point de la route (dans la boîte de la carte) : nom, départ / arrivée ou niveau tenu avec « − » / « + »,
 *  « Retirer » pour un point tournant. */
function openCard(i) {
  const pts = rawPoints(),
    p = pts[i];
  if (!p) return;
  const end = i === 0 || i === pts.length - 1,
    held0 = locked(p),
    lvl = +p.alt_ft > 0 ? tt(TX.ptLevel, {
      l: level(+p.alt_ft)
    }) : tt(TX.ptSame),
    held = i < pts.length - 1 ? heldLevel(i) : 0,
    btn = (d, label, sign) => `<button type="button" class="f-btn" data-lvl="${i}" data-d="${d}" aria-label="${esc(label)}" title="${esc(label)}">${sign}</button>`,
    step = held ? `<div class="mp-lvl">${btn(-1000, tt(TX.lvlDown), '−')}<b>${esc(level(held))}</b>${btn(1000, tt(TX.lvlUp), '+')}</div>` : '',
    html = `<div><b>${esc(p.id ? withClosed(p.id) : icaoCoord(+p.lat, outLon(+p.lon)))}</b></div><div class="f-muted">${esc(i === 0 ? tt(TX.ptDep) : end ? tt(TX.ptArr) : lvl)}</div>${step}${end ? '' : directHtml(p.id, p.lat, outLon(+p.lon))}${end ? '' : held0 ? `<div class="f-muted">${esc(tt(TX.ptLocked))}</div>` : `<button type="button" class="f-btn" data-remove="${i}">${esc(tt(TX.remove))}</button>`}`,
    q = S.toC(+p.lat, +p.lon);
  hideTips();
  showTip(S.cardEl, S.box, q.x, q.y, html);
}
/** Toucher en mode Édition : un point de la route ouvre sa carte ; « + » armé : ajout ; sinon l'infobulle, jamais d'ajout. */
export function editTap(x, y) {
  if (performance.now() - (S.edit.tapGuard || 0) < 450) return; // le clic qui suit un glisser : déjà traité
  if (!S.cardEl.hidden) return hideTips();
  const i = pointAt(x, y);
  if (i != null) return openCard(i);
  if (!S.edit.adding) {
    const ll = llAt(x, y);
    return ll && mapTip(ll.lat, ll.lon, x, y);
  }
  addAt(x, y);
}
/** Ajoute le point où se poser sous (x, y), sinon un point libre nommé par ses coordonnées OACI ; « + » désarmé. */
function addAt(x, y) {
  const ll = llAt(x, y),
    a = snapAt(x, y) || (ll ? {
      id: icaoCoord(ll.lat, ll.lon),
      lat: ll.lat,
      lon: ll.lon
    } : null);
  if (a && !rawPoints().some(p => p.id === a.id && Math.abs(+p.lat - a.lat) < 1e-3 && Math.abs(dLon(+p.lon, a.lon)) < 1e-3)) insertPoint(a);
  setAdding(false);
}

// ---------------------------------------------------------------- gestes posés une fois, au premier chargement
let installed = null;
/** Pose les écouteurs du mode (une fois par montage) ; ils ne font rien hors du mode. */
function install() {
  if (installed === S) return;
  installed = S;
  S.edit.undo = createUndo(UNDO_MAX); // la retenue de l'annulation, une par montage
  // l'aide du mode : un pli « Comment faire » dans l'écran (fermé), montré tant que le mode est ouvert (classe mp-editing) ; plus de note flottante (l'utilisateur, 11 nov. 2026)
  const how = document.createElement('details');
  how.className = 'mp-howto';
  how.dataset.mp = 'howto';
  how.innerHTML = `<summary>${esc(tt(TX.howTo))}</summary><p>${esc(tt(TX.editHint))}</p><p>${esc(tt(TX.addHint))}</p>`;
  S.box.append(how);
  mapGestures();
  levelGestures();
}
/** Gestes du mode sur la carte (lib/map_edit.js) : appui sur un point tournant (poignée à 22 px, prise avant MapLibre), glisser, lâcher ; appui
 *  long hors d'un point de la route : ajout là où le doigt reste. */
function mapGestures() {
  const box = S.box,
    ui = e => e.target.closest('.mp-mode-opts, .mp-tip, .mp-layers, .f-ov-btn'),
    // le cadre de la carte sans fond MapLibre (fond uni) : le canevas de la Carte donne les deux sens
    view = {
      toXY: (lat, lon) => S.toC(lat, lon),
      toLL: (x, y) => llOf(x, y)
    },
    drag = dragHandles(view, box, {
      hit: HIT,
      ignore: e => !S?.edit.on || !S.toC || !!ui(e),
      handles: () => S?.edit.on && S.toC ? rawPoints().map((p, i, a) => ({
        id: i,
        lat: +p.lat,
        lon: +p.lon,
        kind: 'point',
        movable: !(i === 0 || i === a.length - 1 || locked(p))
      })) : [],
      snap: snapAt,
      onStart: h => {
        S.edit.drag = {
          i: h.id,
          x0: h.x,
          y0: h.y,
          x: h.x,
          y: h.y,
          moved: false,
          snap: null
        };
        hideTips();
      },
      onMove: m => {
        const d = S?.edit.drag;
        if (!d) return;
        d.x = m.x;
        d.y = m.y;
        d.moved = m.moved;
        d.snap = m.snap;
        schedule();
      },
      onEnd: m => {
        const i = S.edit.drag?.i;
        S.edit.drag = null;
        S.edit.tapGuard = performance.now();
        if (i != null) {
          if (m.snap) movePoint(i, m.snap);
          else {
            const ll = llAt(m.x, m.y); // loin de tout point où se poser : point libre (VFR, hélicoptère)
            if (ll) movePoint(i, {
              id: icaoCoord(ll.lat, ll.lon),
              lat: ll.lat,
              lon: ll.lon
            });
          }
        }
        schedule();
      },
      onTap: h => {
        S.edit.drag = null;
        S.edit.tapGuard = performance.now();
        openCard(h.id);
        schedule();
      },
      onCancel: () => {
        S.edit.drag = null;
        S.edit.tapGuard = performance.now();
        schedule();
      }
    }),
    tap = tapPosition(view, box, {
      ignore: e => !S?.edit.on || !!S.edit.drag || !!ui(e),
      onLongPress: p => {
        if (!S) return;
        S.edit.tapGuard = performance.now() + 300; // le toucher qui finit l'appui long n'est pas un toucher simple
        addAt(p.x, p.y);
      }
    });
  S.stops.push(() => {
    drag.stop();
    tap.stop();
  });
  // l'appui long n'ouvre pas le menu du navigateur pendant le mode
  box.addEventListener('contextmenu', e => {
    if (S?.edit.on && !ui(e)) e.preventDefault();
  });
  S.cardEl.addEventListener('click', e => {
    const lv = e.target.closest('[data-lvl]');
    if (lv) {
      const i = +lv.dataset.lvl;
      setLevel(i, heldLevel(i) + +lv.dataset.d);
      return openCard(i); // la carte reste ouverte, niveau à jour
    }
    const i = e.target.closest('[data-remove]')?.dataset.remove;
    if (i == null) return;
    hideTips();
    removePoint(+i);
  });
}
/** Gestes du mode sur le profil : un glisser vertical (plus de 6 px) règle le palier du tronçon touché ; un toucher sans
 *  glisser place le curseur. */
function levelGestures() {
  const box = S.profBox,
    pos = e => {
      const r = box.getBoundingClientRect();
      return [e.clientX - r.left, e.clientY - r.top];
    };
  box.addEventListener('pointerdown', e => {
    if (!S?.edit.on || !S.geo || e.button > 0 || e.target.closest('.mp-tip')) return;
    const [x, y] = pos(e),
      seg = segmentAt(MapsProfile.sOf(S.geo, x));
    if (!seg) return;
    e.stopPropagation();
    e.preventDefault();
    S.edit.ldrag = {
      ...seg,
      id: e.pointerId,
      x,
      y0: y,
      ft: heldLevel(seg.i),
      moved: false
    };
    try {
      box.setPointerCapture(e.pointerId);
    } catch {
      /* capture refusée : le glisser suit tant que le doigt reste sur le profil */
    }
  }, true);
  box.addEventListener('pointermove', e => {
    const d = S?.edit.ldrag;
    if (!d || e.pointerId !== d.id) return;
    e.stopPropagation();
    const [, y] = pos(e);
    if (!d.moved && Math.abs(y - d.y0) > 6) d.moved = true;
    if (!d.moved) return;
    // SOG-0694 : tiré vers le haut, le palier n'est pas arrêté par le haut de l'échelle : elle s'agrandit (3 000 ft de plus à chaque fois que le doigt est à moins de 500 ft du haut, jusqu'à FL600)
    if (altAtY(S.geo, y) > S.geo.top - 500 && S.geo.top < 60000) {
      S.edit.reach = Math.min(60000, S.geo.top + 3000);
      drawProfile();
    }
    d.ft = Math.max(1000, Math.min(S.geo.top, Math.round(altAtY(S.geo, y) / 1000) * 1000));
    drawCursor();
  }, true);
  const end = e => {
    const d = S?.edit.ldrag;
    if (!d || e.pointerId !== d.id) return;
    e.stopPropagation();
    S.edit.ldrag = null;
    if (S.edit.reach) { // le glisser est fini : l'échelle revient à celle de la route (le niveau écrit l'a déjà montée, s'il le faut)
      S.edit.reach = 0;
      if (e.type === 'pointercancel') drawProfile();
    }
    if (e.type === 'pointercancel') return drawCursor();
    if (d.moved) setLevel(d.i, d.ft);
    else setCursor(MapsProfile.sOf(S.geo, d.x));
    drawCursor();
  };
  box.addEventListener('pointerup', end, true);
  box.addEventListener('pointercancel', end, true);
}
