// V3 maps — la couche « itinéraires proposés » (modules/maps/SPEC.md § 5.4 ; contrat : modules/fuel/INTEGRATION.md § 3 bis, SOG-0134 a) :
// les routes que Carburant calcule ou contrôle (« Calculer A → B », « Contrôler ») sont résolues en positions par Carburant et publiées
// (l'événement de fenêtre fuel-route-alts, le document cache/fuel/route_alts.json) ; la Carte les dessine — le choisi en plein, les
// autres estompés, le survolé épaissi, les tronçons fautifs en rouge — et rend le choix (un appui sur un tracé ou sur sa ligne :
// maps-route-alt en vue double, #fuel?ralt=<index> sur une Carte seule). Tout ce qui est lu est borné : un index est un entier de la
// liste, le reste du document n'est jamais pris tel quel.

import {
  S,
  esc,
  tt,
  onMission,
  setHtml
} from './state.js';
import {
  text
} from './lib/safe_text.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  colOf
} from './procs.js';
import {
  xpAltsRetry
} from './data.js';
import * as RA from '../../frame/lib/route_alts.js'; // la règle de péremption, celle de Carburant (une seule fonction)
import *
as RL from '../../frame/lib/route_legend.js'; // la légende commune avec Carburant : les natures, leurs mots et leurs motifs (une seule source)

const DOC = 'cache/fuel/route_alts.json',
  MAX_ROUTES = 8,
  MAX_POINTS = 400,
  HIT_PX = 9,
  RED = '#d6173f';
/** Ce que le moteur dit d'un tronçon (route/compute) : contrôlé, incomplet, repli, erreur. */
const CONTROLS = ['controlled', 'incomplete', 'fallback', 'error'];
/** La couche d'un tronçon (route/compute) : SID, voies basses ou hautes, route libre, STAR, approche. */
const LAYERS = ['SID', 'LOW', 'HIGH', 'FRA', 'STAR', 'APP'];
const num = (v, lo, hi) => Number.isFinite(+v) && +v >= lo && +v <= hi;
// un texte sans signes de contrôle, sans < > ni marques de format (U+202E… : un nom ne se lit pas à l'envers) : le garde du socle, comme les terrains de dégagement (SOG-0468 (1) : il manquait ici)
const clean = text;

/** Le détail d'un itinéraire que Carburant garde (schéma 2, `answer.alternatives[i]`) : seulement des champs bornés, jamais l'objet ; null sans rien. */
function detailOf(x) {
  if (!x || typeof x !== 'object') return null;
  const d = {
    route: clean(x.route, 200),
    nm: num(x.distanceNm, 0, 19999) ? Math.round(+x.distanceNm) : null,
    fl: num(x.fl, 0, 700) ? Math.round(+x.fl) : null,
    faults: num(x.faults, 0, 999) ? Math.round(+x.faults) : 0,
    incomplete: x.incomplete === true
  };
  return d.route || d.nm != null ? d : null;
}
/** L'âge du calcul et s'il est périmé : la règle de Carburant, UNE fonction (frame/lib/route_alts.js `isStale`) — nouvel AIRAC, base changée (son tampon, S.baseStamp), ou le lendemain
 *  (UTC) pour une route par les NAT ; jamais à cause de l'âge seul (SOG-0224, mot de l'utilisateur : « un cache, qui périme uniquement au changement d'airac, ou s'il passe par les nats »). */
const ageOf = A => {
  const t = Date.parse(A?.computedAt || '');
  return Number.isFinite(t) ? {
    t,
    stale: RA.isStale({
      computed_at: A.computedAt,
      base: A.base,
      answer: A.nat ? {
        alternatives: [{
          nat: true
        }]
      } : null
    }, S.baseStamp || '')
  } : null;
};
/** Le détail et l'âge sous les lignes : la ligne montrée dit son itinéraire, sa distance, son niveau et ses écarts ; l'âge du calcul, ou « périmé » avec « Recalculer ». */
function detailHtml(A) {
  const a = A.list.find(x => x.index === S.altShow) || A.list.find(x => x.index === A.open),
    d = a?.detail,
    ag = ageOf(A),
    bits = d ? [d.route, d.nm != null ? `${d.nm} NM` : '', d.fl != null ? `FL${d.fl}` : '', d.faults ? tt(TX.altFaultN, {
      n: d.faults
    }) : '', d.incomplete ? tt(TX.altIncomplete) : ''].filter(Boolean) : [],
    z = ag ? new Date(ag.t).toISOString().slice(11, 16) + 'Z' : '';
  return `${bits.length ? `<p class="mp-al-det f-muted" data-altdetail>${esc(bits.join(' · '))}</p>` : ''}${ag ? ag.stale ? `<p class="mp-al-det" data-altstale>${esc(tt(TX.altStale))} <button type="button" class="f-btn" data-altredo>${esc(tt(TX.altRedo))}</button></p>` : `<p class="mp-al-det f-muted" data-altage>${esc(tt(TX.altAge, { t: z }))}</p>` : ''}`;
}
/** Les routes NAT écartées par le calcul, lues dans les sections de la réponse (answer.sections.rejected : [{ track, code, text, levels, at, entry, from, to }], 40 au plus) : l'ensemble de leurs
 *  lettres (majuscules, 1 à 4 signes), ou null quand la réponse ne porte pas cette liste (vol sans calcul : la Carte juge elle-même). Le document est une entrée non fiable. */
const rejectedOf = a => Array.isArray(a?.sections?.rejected) ? new Set(a.sections.rejected.slice(0, 40).map(r => String(r?.track ?? '')
  .toUpperCase()).filter(t => /^[A-Z0-9]{1,4}$/.test(t))) : null;
/** Le départ que le calcul a pris, lu dans les sections de la réponse (answer.sections.depart : { time, basis }) : { ms, basis } ou null ; l'heure doit être une date ISO UTC en Z, la base est bornée (le document est une entrée non fiable). */
const departOf = a => {
  const d = a?.sections?.depart,
    t = typeof d?.time === 'string' ? d.time.slice(0, 32) : '';
  return /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,3})?)?Z$/.test(t) && Number.isFinite(Date.parse(t)) ? {
    ms: Date.parse(t),
    basis: clean(d.basis, 12)
  } : null;
};
/** Le document ou l'événement de Carburant, nettoyé : { mode, dep, arr, chosen, hovered, list: [{ index, name, faulty (Set), points }] } ou null.
 *  Schéma 1 ou 2 : le schéma 2 (SOG-0224, Carburant garde le détail) porte tout le schéma 1 ; ce qu'il ajoute n'est pas lu ici. */
export function altsSanitize(raw) {
  if (!raw || typeof raw !== 'object' || (raw.schema !== 1 && raw.schema !== 2) || !Array.isArray(raw.alternatives)) return null;
  const list = [];
  for (const a of raw.alternatives.slice(0, MAX_ROUTES)) {
    if (!a || typeof a !== 'object' || !Array.isArray(a.points)) continue;
    const points = a.points.slice(0, MAX_POINTS).filter(p => Array.isArray(p) && num(p[0], -90, 90) && num(p[1], -180, 180)).map(p => ({
      lat: +p[0],
      lon: +p[1]
    }));
    if (points.length < 2) continue;
    // control (SOG-0161) : une entrée par tronçon points[k] → points[k + 1] ; lu seulement si aucun point n'a été écarté (les indices resteraient justes)
    const control = Array.isArray(a.control) && a.points.length === points.length && a.points.length <= MAX_POINTS ?
      a.control.slice(0, points.length - 1).map(v => CONTROLS.includes(v) ? v : null) : [];
    // via (SOG-0134 b) : par tronçon, l'identifiant de la voie, DCT ou FRA ; layer : sa couche ; mêmes indices que control. Vides sans le champ.
    const whole = a.points.length === points.length && a.points.length <= MAX_POINTS,
      via = Array.isArray(a.via) && whole ? a.via.slice(0, points.length - 1).map(v => typeof v === 'string' && /^[A-Z0-9]{1,16}$/i.test(
        v) ? v.toUpperCase() : '') : [],
      layer = Array.isArray(a.layer) && whole ? a.layer.slice(0, points.length - 1).map(v => LAYERS.includes(v) ? v : '') : [],
      ids = Array.isArray(a.ids) && a.ids.length === points.length && whole ? a.ids.map(v => typeof v === 'string' && /^[A-Z0-9._-]{1,12}$/i
        .test(v) ? v.toUpperCase() : '') : [];
    list.push({
      control,
      via,
      layer,
      ids,
      index: Number.isInteger(a.index) ? a.index : list.length,
      detail: detailOf(raw.answer?.alternatives?.[Number.isInteger(a.index) ? a.index : list.length]),
      name: clean(a.name, 60) || clean(a.route, 60),
      faulty: new Set((Array.isArray(a.faulty) ? a.faulty : []).filter(k => Number.isInteger(k) && k >= 0 && k < points.length - 1)
        .slice(0, MAX_POINTS)),
      points
    });
  }
  const ixs = list.map(a => a.index);
  return {
    mode: raw.mode === 'check' ? 'check' : 'compute',
    dep: clean(raw.dep, 8).toUpperCase(),
    arr: clean(raw.arr, 8).toUpperCase(),
    chosen: ixs.includes(raw.chosen) ? raw.chosen : null,
    computedAt: raw.schema === 2 ? clean(raw.computed_at, 30) :
    '', // le schéma 2 (SOG-0224) : l'heure du calcul et la ligne dont le détail est ouvert, gardés par Carburant
    open: raw.schema === 2 && ixs.includes(raw.open) ? raw.open : null,
    base: raw.schema === 2 ? clean(raw.base, 16) : '',
    nat: raw.schema === 2 && RA.natRoute(raw.answer), // une route par les NAT : périmée le lendemain (UTC)
    rejected: raw.schema === 2 ? rejectedOf(raw.answer) :
    null, // les routes NAT que le calcul a écartées (answer.sections.rejected) : la Carte met en retrait exactement celles-là
    depart: raw.schema === 2 ? departOf(raw.answer) :
    null, // le départ que le calcul a pris (answer.sections.depart : { time, basis }), pour juger les routes NAT (SOG-0391 c)
    hovered: ixs.includes(raw.hovered) ? raw.hovered : null,
    list
  };
}
/** Les itinéraires à dessiner : ceux du couple départ / arrivée du vol montré (une Carte d'un autre couple ne dessine rien), jamais sur une carte
 *  de mission. */
const current = () => {
  const A = S?.alts,
    r = S?.route?.flight?.route;
  if (!A || !A.list.length || onMission() || S.choose) return null;
  // la route du vol a changé depuis que les itinéraires sont arrivés (un itinéraire pris, la route modifiée, un autre vol) : ils sont périmés, la couche est vidée — jamais un
  // tracé sans sa ligne dans la liste de Carburant (SOG-0134 : « un artefact de calcul a-b est resté ») ; dans la seconde qui suit leur arrivée, la route lue est leur référence
  const key = routeKey();
  if (key !== S.altsRoute) {
    if (Date.now() - (S.altsAt || 0) < 1500) S.altsRoute = key;
    else {
      S.alts = null;
      altsCard();
      return null;
    }
  }
  return r && String(r.dep || '').toUpperCase() === A.dep && String(r.arr || '').toUpperCase() === A.arr ? A : null;
};
/** Vue double : Carburant est à côté (le volet ou la page principale), il écoute maps-route-alt ; seule, la Carte renvoie vers lui. */
const dual = () => S?.ctx?.query?.pane === '1' || !!S?.ctx?.query?.with;

/** La nature d'un tronçon d'un itinéraire proposé : celle de la table commune (frame/lib/route_legend.js : awy, dct, fra, sid, star, app) d'après ce que le moteur
 *  en dit (via, layer), ou plain (non dite : plein). Un écart ne change pas la nature : le trait garde son motif, la teinte rouge dit l'écart (fault). */
const natureOf = (a, k) => RL.natureOf(a.via[k], a.layer[k]) || 'plain';
const faultAt = (a, k) => a.faulty.has(k) || a.control[k] === 'error';
/** SOG-1027 (l'utilisateur : « tracé double. denu3A n'annule pas le trajet via T604 ») : la part d'un itinéraire que les procédures choisies du vol
 *  remplacent. Le chemin du vol (S.route.path, flight_path.js expandedPath) reprend la route au point qui suit la SID et la quitte au point qui
 *  précède la STAR (ou l'approche) ; d'un itinéraire, seul ce qui est entre ces deux points se dessine. Un point se reconnaît à son identifiant ou à
 *  sa place ; absent de l'itinéraire, ce côté n'est pas coupé. Rend { lo, hi }, les indices des points gardés. */
function procCut(a) {
  const path = S.route?.path || [],
    n = a.points.length,
    same = (i, p) => !!p && ((a.ids[i] && a.ids[i] === String(p.id || '').toUpperCase()) || Math.abs(a.points[i].lat - p.lat) < 1e-3 && Math
      .abs(
        ((a.points[i].lon - p.lon + 540) % 360) - 180) < 1e-3), // the path's longitudes are unrolled
    lastSid = path.findLastIndex(p => p.origin === 'sid'),
    firstArr = path.findIndex(p => p.origin === 'star' || p.origin === 'app'),
    join = lastSid >= 0 ? path.slice(lastSid + 1).find(p => p.origin === 'route') : null,
    leave = firstArr >= 0 ? path.slice(0, firstArr).findLast(p => p.origin === 'route') : null;
  let lo = 0,
    hi = n - 1;
  if (join)
    for (let i = 0; i < n - 1; i++)
      if (same(i, join)) {
        lo = i;
        break;
      }
  if (leave)
    for (let i = n - 1; i > lo; i--)
      if (same(i, leave)) {
        hi = i;
        break;
      }
  return {
    lo,
    hi
  };
}
/** L'itinéraire réduit à ses points lo..hi, ses tronçons avec eux (mêmes champs qu'altsSanitize). */
const sliceAlt = (a, lo, hi) => lo === 0 && hi === a.points.length - 1 ? a : {
  ...a,
  points: a.points.slice(lo, hi + 1),
  ids: a.ids.slice(lo, hi + 1),
  via: a.via.slice(lo, hi),
  layer: a.layer.slice(lo, hi),
  control: a.control.slice(lo, hi),
  faulty: new Set([...a.faulty].filter(k => k >= lo && k < hi).map(k => k - lo))
};
/** Un itinéraire dit-il la nature de ses tronçons ? Sinon, le dessin de SOG-0161 (contrôlé plein, incomplet tireté, repli pointillé). */
const natureKnown = a => a.via.some(Boolean) || a.layer.some(Boolean);
/** Les itinéraires, sur la couche des écrans (après la carte) ; rend les tracés touchables : [{ index, q }] en coordonnées de la vue. Le trait a
 *  l'épaisseur de la route du vol (le choisi plein, les autres estompés, le survolé plus épais) ; il dit la nature du tronçon (SOG-0134) :
 *  voie = plein avec son nom le long, DCT = tirets, FRA = pointillé, SID / STAR / approche = la teinte des procédures, faute = rouge, un tronçon
 *  non contrôlé en entier est plus fin ; les points du choisi sont marqués et nommés, désencombrés au zoom large. */
export function drawAlts(ctx, toC, avoid = []) {
  const A = current();
  if (A || (S.altsEl && !S.altsEl.hidden)) altsCard(); // la liste suit ce qui est dessiné (écrite seulement si elle change)
  if (!A) return [];
  const dark = !!S.theme?.dark,
    col = MapsRender.palette(dark).route,
    tint = {
      sid: colOf('sid'),
      star: colOf('star'),
      app: colOf('app')
    },
    bg = S.theme?.bg || '#fff',
    fg = S.theme?.fg || '#17202a',
    hov = S.altHover ?? (S.altAuto ? null : S.altShow) ?? A
    .hovered, // le survolé, sinon le montré (un appui), sinon celui que la liste de Carburant survole
    rank = a => a.index === hov ? 2 : a.index === A.chosen ? 1 : 0,
    hits = [],
    // les cadres des noms déjà posés (jamais deux noms l'un sur l'autre), ceux de la route du vol d'abord (avoid : ses étiquettes, en coordonnées de la vue)
    taken = avoid.map(r => ({
      x: r.x0,
      y: r.y0,
      w: r.x1 - r.x0,
      h: r.y1 - r.y0
    })),
    // les points que la route du vol nomme déjà (même identifiant ou même place) : la couche des itinéraires ne les nomme pas une seconde fois
    own = new Set((S.route?.points || []).map(p => String(p.id || p.name || '').toUpperCase()).filter(Boolean)),
    ownPx = (S.route?.points || []).map(p => toC(p.lat, p.lon));
  const free = (x, y, w, h) => !taken.some(r => x < r.x + r.w && x + w > r.x && y < r.y + r.h && y + h > r.y);
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.font = '700 11px sans-serif';
  ctx.textBaseline = 'middle';
  for (const whole of [...A.list].sort((x, y) => rank(x) - rank(y))) {
    // le choisi, ou la route contrôlée (une seule, celle du vol) : ce que la SID et la STAR choisies remplacent n'est pas tracé deux fois ; les autres
    // propositions restent entières (SOG-1027)
    const cut = whole.index === A.chosen || A.mode === 'check' ? procCut(whole) : null,
      a = cut ? sliceAlt(whole, cut.lo, cut.hi) : whole;
    if (a.points.length < 2) continue;
    const q = a.points.map(p => toC(p.lat, p
        .lon)), // les indices des tronçons restent ceux de la route ; un point à moins d'un pixel du dernier tracé est sauté (SOG-0156)
      on = rank(a) > 0,
      w = a.index === hov ? 6.5 : 4, // 4 px : l'épaisseur de la route du vol ; le survolé l'emporte sur elle
      known = natureKnown(a),
      run = (from, to) => {
        ctx.beginPath();
        ctx.moveTo(q[from].x, q[from].y);
        let last = q[from];
        for (let i = from + 1; i <= to; i++) {
          if (i < to && Math.abs(q[i].x - last.x) < 1 && Math.abs(q[i].y - last.y) < 1) continue;
          ctx.lineTo(q[i].x, q[i].y);
          last = q[i];
        }
        ctx.stroke();
      },
      // la sorte d'un tronçon : sa nature (si le moteur la dit) et s'il est contrôlé en entier ; sans nature, le dessin de SOG-0161
      thin = k => known && (a.control[k] === 'incomplete' || a.control[k] === 'fallback'),
      // sorte : nature, écart (!), fin (.thin) ; le motif est celui de la table commune (px à l'échelle 1) ; sans nature dite, les motifs de SOG-0161
      kind = k => known ? `${natureOf(a, k)}${faultAt(a, k) ? '!' : ''}${thin(k) ? '.thin' : ''}` : faultAt(a, k) ? 'plain!' : a.control[k] === 'incomplete' ?
      'incomplete' : a.control[k] === 'fallback' ? 'fallback' : 'plain',
      dash = s => RL.NATURES.find(n => n.id === s.split(/[!.]/)[0])?.dash.slice() || (s === 'fallback' ? [.1, w * 2] : s === 'incomplete' ?
        [w * 2.6, w * 1.6] : []);
    ctx
      .save(); // les traits passent sous les étiquettes de la route du vol (rien n'est barré), les noms de cette couche sont posés ensuite, hors de ce découpage
    if (avoid.length) {
      ctx.beginPath();
      ctx.rect(-1e4, -1e4, 2e4, 2e4);
      for (const r of avoid) ctx.rect(r.x0 - 1, r.y0 - 1, r.x1 - r.x0 + 2, r.y1 - r.y0 + 2);
      ctx.clip('evenodd');
    }
    ctx.globalAlpha = on ? 1 : .38;
    ctx.strokeStyle = bg;
    ctx.lineWidth = w + 3.5;
    run(0, q.length - 1);
    for (let k = 0; k < q.length - 1;) { // des suites de tronçons de même sorte
      const s = kind(k);
      let e = k + 1;
      while (e < q.length - 1 && kind(e) === s) e++;
      ctx.strokeStyle = s.includes('!') ? RED : tint[s.split(/[!.]/)[0]] || col;
      ctx.lineWidth = s.endsWith('.thin') ? w * .6 : w;
      ctx.setLineDash(dash(s));
      run(k, e);
      k = e;
    }
    ctx.setLineDash([]);
    ctx.restore();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.font = '700 11px sans-serif';
    ctx.textBaseline = 'middle';
    if (on && known) { // le nom de la voie le long du trait, sur le plus long tronçon de chaque suite, quand il y tient
      ctx.fillStyle = fg;
      ctx.strokeStyle = bg;
      ctx.lineWidth = 3;
      ctx.textAlign = 'center';
      for (let k = 0; k < q.length - 1;) {
        const v = a.via[k];
        let e = k + 1;
        while (e < q.length - 1 && a.via[e] === v) e++;
        if (natureOf(a, k) === 'awy') {
          let best = k;
          for (let i = k + 1; i < e; i++)
            if (Math.hypot(q[i + 1].x - q[i].x, q[i + 1].y - q[i].y) > Math.hypot(q[best + 1].x - q[best].x, q[best + 1].y - q[best].y))
              best = i;
          const p0 = q[best],
            p1 = q[best + 1],
            len = Math.hypot(p1.x - p0.x, p1.y - p0.y),
            tw = ctx.measureText(v).width;
          if (len >= tw + 16) {
            let ang = Math.atan2(p1.y - p0.y, p1.x - p0.x);
            if (ang > Math.PI / 2 || ang < -Math.PI / 2) ang += Math.PI; // le nom se lit toujours à l'endroit
            // quelques places le long du tronçon, d'un côté puis de l'autre du trait ; la première où le cadre (englobant, le texte étant incliné) ne chevauche
            // aucun nom posé (les étiquettes de la route du vol comprises) ; sans place, le nom n'est pas écrit
            const dir = Math.atan2(p1.y - p0.y, p1.x - p0.x),
              nx = -Math.sin(dir),
              ny = Math.cos(dir),
              bw = Math.abs(Math.cos(ang)) * tw + Math.abs(Math.sin(ang)) * 14,
              bh = Math.abs(Math.sin(ang)) * tw + Math.abs(Math.cos(ang)) * 14;
            place: for (const f of [.5, .36, .64, .24, .76])
              for (const side of [-1, 1]) {
                const mx = p0.x + (p1.x - p0.x) * f + nx * 9 * side,
                  my = p0.y + (p1.y - p0.y) * f + ny * 9 * side;
                if (!free(mx - bw / 2, my - bh / 2, bw, bh)) continue;
                taken.push({
                  x: mx - bw / 2,
                  y: my - bh / 2,
                  w: bw,
                  h: bh
                });
                ctx.save();
                ctx.translate(mx, my);
                ctx.rotate(ang);
                ctx.strokeText(v, 0, 0);
                ctx.fillText(v, 0, 0);
                ctx.restore();
                break place;
              }
          }
        }
        k = e;
      }
    }
    if (on) { // les points de l'itinéraire : l'entrée, la sortie et les changements de voie toujours, les autres quand ils sont assez loin
      const key = i => i === 0 || i === q.length - 1 || (known && (a.via[i - 1] !== a.via[i] || a.layer[i - 1] !== a.layer[i]));
      let lastX = -1e9,
        lastY = -1e9;
      ctx.textAlign = 'left';
      for (let i = 0; i < q.length; i++) {
        const far = Math.hypot(q[i].x - lastX, q[i].y - lastY) >= 70;
        if (!key(i) && !far) continue;
        if (own.has(a.ids[i]) || ownPx.some(o => Math.hypot(o.x - q[i].x, o.y - q[i].y) < 10))
          continue; // déjà nommé (et marqué) par la route du vol
        const id = a.ids[i],
          tw = id ? ctx.measureText(id).width : 0,
          ok = !id || free(q[i].x + 6, q[i].y - 14, tw, 12);
        if (!key(i) && !ok) continue;
        ctx.setLineDash([]);
        ctx.beginPath();
        ctx.arc(q[i].x, q[i].y, 3.6, 0, Math.PI * 2);
        ctx.fillStyle = bg;
        ctx.fill();
        ctx.strokeStyle = col;
        ctx.lineWidth = 2;
        ctx.stroke();
        lastX = q[i].x;
        lastY = q[i].y;
        if (id && ok) {
          taken.push({
            x: q[i].x + 6,
            y: q[i].y - 14,
            w: tw,
            h: 12
          });
          ctx.strokeStyle = bg;
          ctx.lineWidth = 3;
          ctx.fillStyle = fg;
          ctx.strokeText(id, q[i].x + 6, q[i].y - 8);
          ctx.fillText(id, q[i].x + 6, q[i].y - 8);
        }
      }
    }
    hits.push({
      index: a.index,
      q
    });
  }
  ctx.restore();
  return hits;
}
const segDist = (x, y, a, b) => {
  const dx = b.x - a.x,
    dy = b.y - a.y,
    l2 = dx * dx + dy * dy,
    t = l2 ? Math.max(0, Math.min(1, ((x - a.x) * dx + (y - a.y) * dy) / l2)) : 0;
  return Math.hypot(x - (a.x + t * dx), y - (a.y + t * dy));
};
/** L'itinéraire proposé sous (x, y) (vue), le plus proche à 9 px, ou -1. */
export function altAt(x, y) {
  let best = -1,
    d = HIT_PX;
  for (const h of S.altHits || [])
    for (let i = 1; i < h.q.length; i++) {
      const e = segDist(x, y, h.q[i - 1], h.q[i]);
      if (e < d) {
        d = e;
        best = h.index;
      }
    }
  return best;
}
/** Le survol de la carte en (x, y) : un tracé proposé dessous est surligné (comme sa ligne dans la liste) ; la carte seule le lâche en le quittant. */
export function altsHover(x, y) {
  if (!S.altHits?.length) return;
  const i = altAt(x, y),
    h = i >= 0 ? i : null;
  if (S.altHoverMap === h) return;
  S.altHoverMap = h;
  S.altHover = h;
  schedule();
}
/** Les lignes de la légende des itinéraires, d'après ce que le moteur dit des tronçons de ceux qui sont dessinés : [[symbole (svg), texte]] ; les natures et leurs
 *  mots sont ceux de la table commune avec Carburant (frame/lib/route_legend.js), le trait fin est le mot de la Carte. */
export function altsLegendRows() {
  const A = current();
  if (!A) return [];
  const seen = new Set(),
    lang = S.ctx.lang?.() || 'fr',
    thin = A.list.some(a => natureKnown(a) && a.control.some(c => c === 'incomplete' || c === 'fallback')),
    P = MapsRender.palette(!!S.theme?.dark);
  for (const a of A.list)
    for (let k = 0; k < a.points.length - 1; k++) {
      if (natureKnown(a)) seen.add(natureOf(a, k));
      if (faultAt(a, k)) seen.add('fault');
    }
  const tintOf = t => t === 'route' ? P.route : t === 'err' ? RED : colOf(t),
    sw = (c, dash = [], wd = 3) => `<svg class="mp-al-sw" width="30" height="8" viewBox="0 0 30 8" aria-hidden="true"><line x1="2" x2="28" y1="4" y2="4" stroke="${c}" stroke-width="${wd}" stroke-linecap="round"${dash.length ? ` stroke-dasharray="${dash.join(' ')}"` : ''}/></svg>`,
    rows = RL.NATURES.filter(n => seen.has(n.id)).map(n => [sw(tintOf(n.tint), n.dash), esc(`${n.label[Math.max(0, RL.LANGS.indexOf(lang))]}${n.hint ? ` (${n.hint[Math.max(0, RL.LANGS.indexOf(lang))]})` : ''}`)]);
  if (thin) rows.push([sw(P.route, [], 1.8), esc(tt(TX.altLgThin))]);
  return rows;
}
/** Prendre l'itinéraire i : seulement un entier de la liste, et seulement pour un calcul (un contrôle n'a rien à choisir). */
export function altsPick(i) {
  const A = current();
  if (!A || A.mode !== 'compute' || !Number.isInteger(i) || !A.list.some(a => a.index === i)) return false;
  if (dual()) window.dispatchEvent(new CustomEvent('maps-route-alt', {
    detail: {
      index: i
    }
  }));
  else location.hash = `#fuel?ralt=${i}`;
  // le choix est fait : les autres propositions, leurs traits pâles et la liste disparaissent tout de suite, sans attendre que Carburant le publie (SOG-0224 : « faire disparaître les alternatives ») ;
  // Carburant publie ensuite une liste vide (alternatives: []), qui dit la même chose
  if (S) {
    S.alts = null;
    S.altShow = null;
    S.altHover = null;
    S.altsSig = '';
    altsCard();
    schedule();
  }
  return true;
}
/** Un itinéraire proposé MONTRÉ (SOG-0134 : un appui sur un tracé ne le choisit pas) : surligné, gardé jusqu'à un autre appui ; Carburant en est prévenu (l'événement maps-route-alt-show,
 *  { index } ou { index: null }) pour surligner sa ligne ; le choisir est un autre geste (le bouton de sa liste, ou ci-dessous pour une Carte seule). */
function altsShow(i) {
  // une Carte seule : un appui CHANGE le choix courant, il ne le retire pas (le bouton « Choisir » n'est jamais mort, SOG-0224) ; en vue double, la ligne de Carburant reste un interrupteur
  S.altShow = !dual() ? i : S.altShow === i ? null : i;
  S.altAuto = false;
  window.dispatchEvent(new CustomEvent('maps-route-alt-show', {
    detail: {
      index: S.altShow
    }
  }));
  altsCard();
  schedule();
}
/** Un appui sur la carte en (x, y) : sur un tracé proposé, il est montré, pas choisi (vrai) ; sinon rien (faux). */
export function altsTap(x, y) {
  const i = altAt(x, y);
  if (i < 0) return false;
  altsShow(i);
  return true;
}
/** La liste des itinéraires au-dessus de la carte (une Carte seule : en vue double Carburant a la sienne) : une ligne par route, le choisi
 *  marqué, une faute dite ; un appui prend. Écrite seulement si elle change. */
export function altsCard() {
  const el = S?.altsEl;
  if (!el) return;
  const A = current(),
    has = !!A && A.list.length > 0,
    // la MÊME fenêtre à côté de Carburant et sur la Carte seule (SOG-0224 : « comme pour les missions »), mais à côté de Carburant elle ne répète PAS la liste que Carburant montre : seulement le détail de la ligne
    // ouverte (ou montrée), sans lui rien (D126)
    shownRow = has ? A.list.find(a => a.index === S.altShow) || A.list.find(a => a.index === A.open) : null,
    on = has && (!dual() || !!shownRow?.detail);
  // une Carte seule : le PREMIER itinéraire est montré et pris pour choix courant dès l'ouverture (tracé surligné, ligne marquée) : « Choisir cet itinéraire » est toujours actif et prend ce choix (SOG-0224 :
  // « inefficient » — le bouton était grisé tant qu'aucune ligne n'était touchée, sans un mot)
  if (on && A.mode === 'compute' && !A.list.some(a => a.index === S.altShow) && A.list.some(a => a.index === A
      .open)) { // la ligne ouverte que Carburant a gardée (elle survit au changement de carte, d'écran et au rechargement)
    S.altShow = A.open;
    S.altAuto = false;
  } else if (on && !dual() && A.mode === 'compute' && !A.list.some(a => a.index === S.altShow)) {
    S.altShow = A.list[0].index;
    S.altAuto = true; // posé par défaut, pas touché : le tracé ne s'épaissit pas (le survol et l'appui l'épaississent)
  }
  const
    said = on && A.list.some(a => a.control.some(Boolean)), // le moteur dit ses tronçons : la clef du dessin
    legend = on ? altsLegendRows() : [];
  let html = on ? `<b class="mp-al-t">${esc(tt(A.mode === 'check' ? TX.altCheck : TX.altTitle))}</b>${said && !A.list.some(natureKnown) ? `<span class="mp-al-key f-muted">${esc(tt(TX.altKey))}</span>` : ''}${legend.length ? `<details class="mp-al-leg"><summary>${esc(tt(TX.altLegend))}</summary><ul>${legend.map(r => `<li>${r[0]}<span>${r[1]}</span></li>`).join('')}</ul></details>` : ''}${A.list.map(a => `<button type="button" class="mp-al-row" data-alt="${a.index}" data-chosen="${a.index === A.chosen ? 1 : 0}" data-shown="${a.index === S.altShow ? 1 : 0}" data-faulty="${a.faulty.size ? 1 : 0}"${A.mode === 'compute' ? '' : ' disabled'}><span class="mp-al-n">${esc(a.name || `#${a.index + 1}`)}</span>${a.index === A.chosen ? `<span class="mp-al-k">${esc(tt(TX.altChosen))}</span>` : ''}${a.faulty.size ? `<span class="mp-al-f">${esc(tt(TX.altFaulty))}</span>` : ''}</button>`).join('')}${detailHtml(A)}${A.mode === 'compute' && !dual() ? `<button type="button" class="f-btn mp-al-take" data-alttake${A.list.some(a => a.index === S.altShow) ? '' : ' disabled'}>${esc(tt(TX.altTake))}</button>` : ''}` : '';
  if (on && dual()) html = `<b class="mp-al-t">${esc(tt(A.mode === 'check' ? TX.altCheck : TX.altTitle))}</b>${detailHtml(A)}`;
  if (el.hidden === on) el.hidden = !on;
  setHtml(el, html); // écrite seulement si elle change (SOG-0392 ; state.js)
}
/** La route du vol telle que les itinéraires proposés la voient : départ, arrivée et texte. */
const routeKey = () => {
  const r = S?.route?.flight?.route || {};
  return JSON.stringify([String(r.dep || ''), String(r.arr || ''), String(r.text || '')]);
};
/** Ce que Carburant publie, posé (null : rien ou effacé) et redessiné. */
function put(raw) {
  if (!S) return;
  S.alts = altsSanitize(raw);
  xpAltsRetry(); // un point d'X-Plane resté de position inconnue est peut-être dans ces itinéraires (SOG-0420)
  S.altsSeq = (S.altsSeq || 0) + 1; // une publication de plus : le dessin le dira une fois (maps-route-alts-drawn)
  S.altsRoute = routeKey();
  S.altsAt = Date.now();
  const sig = S.alts ? JSON.stringify(S.alts.list.map(a => a.points)) : '';
  if (sig !== S.altsSig || !S.alts?.list.some(a => a.index === S.altShow)) S.altShow =
    null; // un nouveau calcul (d'autres tracés) : plus rien de montré ; un survol de Carburant (mêmes tracés), si
  S.altsSig = sig;
  if (S.alts && !S.alts.list.length) S.alts = null; // effacé : nouvelle demande, autre couple, refus
  S.altHover = null;
  altsCard();
  schedule();
}
/** Écoute (l'événement de la vue double, le document pour une Carte ouverte ensuite) et lit le document une fois ; rend l'arrêt. */
export function altsStart() {
  const stops = [],
    onEvt = e => put(e.detail),
    readDoc = async () => {
      const d = await S?.ctx.data.get(DOC).catch(() => null);
      if (S && !S.altsLive) put(d);
    };
  // l'événement est plus frais que le document : il l'emporte (le document, écrit à chaque changement sauf le survol, le suit)
  const evt = e => {
    if (S) {
      S.altsLive = true;
      onEvt(e);
    }
  };
  window.addEventListener('fuel-route-alts', evt);
  stops.push(() => window.removeEventListener('fuel-route-alts', evt));
  Promise.resolve().then(() => S?.ctx?.aerodb?.status?.()).then(st => {
    const k = RA.baseStampOf(st);
    if (S && k !== S.baseStamp) {
      S.baseStamp = k;
      altsCard();
    }
  }, () => {});
  readDoc();
  if (S.ctx.data.watch) stops.push(S.ctx.data.watch('cache/fuel/', paths => {
    if (S && (paths || []).some(p => p === DOC)) readDoc();
  }));
  S.altsEl?.addEventListener('click', e => {
    if (e.target.closest('[data-altredo]')) return void(location.hash = '#fuel'); // périmé : Carburant recalcule
    if (e.target.closest('[data-alttake]')) return Number.isInteger(S.altShow) && altsPick(S.altShow);
    const b = e.target.closest('[data-alt]');
    if (b && !b.disabled) altsShow(+b.dataset.alt);
  });
  // un redessin seulement quand la ligne survolée change (pas à chaque élément traversé : un redessin par mouvement)
  const hover = v => {
    if ((S.altHover ?? null) === v) return;
    S.altHover = v;
    schedule();
  };
  S.altsEl?.addEventListener('pointerover', e => {
    const b = e.target.closest('[data-alt]');
    hover(b ? +b.dataset.alt : null);
  });
  S.altsEl?.addEventListener('pointerleave', () => hover(null));
  return () => stops.forEach(f => f());
}
