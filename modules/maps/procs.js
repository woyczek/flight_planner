// V3 maps — les procédures choisies du vol (SID, STAR, approche : V3_SPECIFICATION § 10.20) sur la carte, dans le profil et sur
// la carte du terrain (modules/maps/SPEC.md § 5, § 8, § 10). Le chemin « route + procédures » vient de
// frame/lib/current_flight.js (expandedPath, flownPath, rangés dans S.route par data.js) ; ce fichier ne fait que le dessin et
// les libellés : le tracé depuis le seuil de piste, la transition et l'approche interrompue en tireté, le tronçon sans point
// (VA, CA, VM, FM) en trait de 2 NM puis tireté, l'arc RF en arc, le raccord avec la route, les contraintes en notation AIP.
// Une procédure non choisie n'est jamais dessinée ; la Carte n'écrit jamais route.procedures.

import {
  S,
  tt,
  esc,
  level,
  FT_NM,
  onMission
} from './state.js';
import {
  nearLon,
  gcNm
} from '../../frame/lib/geo.js';
import {
  proceduresOf
} from '../../frame/lib/current_flight.js';
import {
  displayName,
  isDoubt
} from '../../frame/lib/procedures.js';
import * as CN from '../../frame/lib/chart_notes.js'; // SOG-0821 : ce que la carte publiée d'une approche imprime (avec Carburant)
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  runwayAxis
} from '../../frame/lib/wind.js';
import {
  refreshAdCard
} from './vfr.js';
import {
  consultOf
} from './consult.js';
import {
  groundHas
} from './ground.js';

/** Teintes des procédures, de jour puis de nuit (utilisateur, 29 octobre : « des couleurs de contraste autres que violet (vert ?
 *  orange ? bleu ?) ») : SID en vert, STAR en orange, approche (et son approche interrompue) en bleu ciel — ni le violet de la
 *  route et des voies hautes, ni le bleu foncé des voies basses. */
/** La teinte des procédures DU VOL (SOG-0569, contrat de la maquette v2) : celle de la route, tracée de la même épaisseur ; seuls les
 *  dégagements (alts.js) gardent les jetons --sog-map-* de colOf. */
export const flightCol = () => MapsRender.palette(!!S?.theme?.dark).route;
/** L'épaisseur de la route (render_route.js : le liseré 7,5 puis le trait 4, à l'échelle 1) : les procédures du vol la prennent. */
export const ROUTE_HALO = 7.5,
  ROUTE_W = 4;
export const colOf = origin => {
  const P = MapsRender.palette(!!S?.theme?.dark),
    k = origin === 'missed' ? 'app' : origin;
  return P[k === 'sid' || k === 'star' || k === 'app' ? k : 'app'];
};
/** Sans seuils (page d'essai) : les contraintes et les noms des points s'écrivent à partir de 300 px par degré. */
const NEAR_PX = 300;
/** Longueur du trait d'un tronçon sans point, le long de sa route (NM). */
const STUB_NM = 2;
const RAD = Math.PI / 180;
const up = v => String(v ?? '').trim().toUpperCase();
const num = v => v !== null && v !== undefined && v !== '' && Number.isFinite(+v);

// ---------------------------------------------------------------- contraintes en notation AIP
/** Altitude d'une contrainte : les pieds seuls jusqu'à l'altitude de transition comprise (« 3500 », « 5000 » quand elle est
 *  de 5000 ft, comme l'AIP), « FL070 » au-dessus. */
const altText = ft => +ft > (+S?.ctx.airline?.transitionFt || 5000) ? level(ft) : String(Math.round(+ft));
/** Contrainte d'un point en morceaux de texte [{ t, u (souligné), o (surligné) }] : souligné = au moins, surligné = au plus,
 *  les deux = exactement, « 5000–7000 » entre deux altitudes (le bas souligné, le haut surligné) ; null sans contrainte. */
export function altParts(alt) {
  if (!alt || !num(alt.ft)) return null;
  const t = alt.type;
  if (t === 'between' && num(alt.ft2)) {
    const lo = Math.min(+alt.ft, +alt.ft2),
      hi = Math.max(+alt.ft, +alt.ft2);
    return [{
      t: altText(lo),
      u: true
    }, {
      t: '–'
    }, {
      t: altText(hi),
      o: true
    }];
  }
  return [{
    t: altText(alt.ft),
    u: t === 'min' || t === 'at',
    o: t === 'max' || t === 'at'
  }];
}
/** Limite de vitesse indiquée d'un point (« ≤ 220 kt »), ou null. */
export const speedText = kt => num(kt) && +kt > 0 ? `≤ ${Math.round(+kt)} kt` : null;
/** Lignes de texte d'un point [[morceaux]] : son nom (points de procédure seulement), sa contrainte d'altitude, sa vitesse ;
 *  vide si rien à dire. */
function linesOf(p, near, nameOnly = false) {
  const out = [],
    id = p.origin !== 'route' && p.id ? p.id : '';
  if ((near || nameOnly) && id) out.push({
    parts: [{
      t: id,
      b: true
    }]
  });
  const alt = near ? altParts(p.alt) : null,
    kt = near ? speedText(p.kt) : null;
  if (alt) out.push({
    parts: alt
  });
  if (kt) out.push({
    parts: [{
      t: kt
    }]
  });
  return out;
}

// ---------------------------------------------------------------- libellés des procédures
/** L'UN état d'une procédure écrit sur son tracé, après son nom (SOG-0569) : « à vérifier » (une approche en doute) l'emporte sur « périmé » (une donnée gardée
 *  après son cycle : le mot, jamais « ⌛ », qui se lit « calcul en cours ») ; l'autre reste dans l'infobulle et la liste. Vide si rien n'est à dire. */
export const stateOf = rec => rec && isDoubt(rec) ? tt(TX.procDoubt) : rec?.outdated ? tt(TX.procStale) : '';
/** Nom d'une procédure, la règle du choix et de Carburant (displayName de frame/lib/procedures.js) : « AMOLO 7A », « ILS 06 »
 *  (une finale par son libellé court), une transition par sa transition ; jamais le nom brut de la base (« ILS CAT I or CAT II… »).
 *  key : 'trans' / 'appTrans' pour une transition. */
const nameOf = (rec, id, key = null) => displayName(rec, {
  key,
  id
}) || String(id || '').split('.')[2] || '';
/** « AMOLO 7A » sur la carte (sa teinte dit la famille), « SID AMOLO 7A » dans une liste (kind), suivi de l'état de la source :
 *  « X-Plane, local », « Little Navmap, local », puis « périmé » (le MOT, jamais « ⌛ » : SOG-0602) quand elle est périmée (SPEC § 5). */
export function procLabel(kind, rec, id, key = null, withSource = true) {
  const tags = [];
  if (rec && isDoubt(rec)) tags.push(tt(TX.procDoubt)); // une approche en doute choisie à la main : son panonceau « à vérifier » (SOG-0232)
  // la source (X-Plane, Little Navmap) : dite par la fiche du terrain, l'infobulle d'un point et la liste du mode « choisir », jamais sur le tracé (SOG-0569)
  if (withSource && rec?.status === 'xplane') tags.push(tt(TX.procX));
  else if (withSource && rec?.status === 'lnm') tags.push(tt(TX.procLnm));
  if (rec?.outdated) tags.push(tt(TX
    .procStale)); // une donnée gardée après son cycle : le mot (SOG-0602), jamais « ⌛ », qui se lit « calcul en cours »
  return [`${kind || ''} ${nameOf(rec, id, key)}`.trim(), ...tags].join(' · ');
}

// ---------------------------------------------------------------- tracé sur la carte
/** Point à nm de a le long du cap crs (degrés ; plan local, le trait est court). */
const ahead = (a, crs, nm) => ({
  lat: a.lat + nm / 60 * Math.cos(crs * RAD),
  lon: a.lon + nm / 60 * Math.sin(crs * RAD) / Math.max(.2, Math.cos(a.lat * RAD))
});
/** Le trou entre la fin d'une arrivée (A) et le début d'une approche qui n'y est pas rattachée (B) : { a, b } deux points du chemin, ou
 *  null. Rattachée (un point commun), l'approche reprend la fin de la STAR et rien ne les sépare (flight_path.js) ; sinon AUCUN
 *  tronçon n'est dessiné de A à B (une coupure, jamais un trait inventé) et la Carte dit le fait en une phrase (SOG-0569). */
export function procGap(path) {
  const at = p => p && p.lat !== null && p.lon !== null && Number.isFinite(+p.lat) && Number.isFinite(+p.lon),
    pts = (path || []).filter(at),
    P = S.procs || {},
    // la fin de la STAR telle que l'enregistrement la donne : quand l'approche commence par ce point, flight_path.js les fond en un seul
    // (de l'origine de l'approche), et rien ne les sépare ; même règle que le sien (même nom à moins de 3 NM, sinon à moins de 0,3 NM)
    e = [...((P.star || P.starTrans)?.points || [])].reverse().find(at),
    same = (x, y) => !!x && !!y && gcNm(x, y) < (x.id && y.id && String(x.id).toUpperCase() === String(y.id).toUpperCase() ? 3 : .3);
  for (let i = 1; i < pts.length; i++)
    if (pts[i - 1].origin === 'star' && pts[i].origin === 'app' && !same(e, pts[i])) return {
      a: pts[i - 1],
      b: pts[i]
    };
  return null;
}
/** La note du trou A – B (SOG-0569) : « Aucune liaison publiée entre A (fin de la STAR) et B (début de l'approche). », en HTML pour les
 *  notes de la feuille ; vide sans trou. La phrase est celle de Carburant et du choix de l'approche (TX.procNoLink, mot pour mot). */
export function gapNote() {
  const g = procGap(S.route?.path);
  if (!g?.a.id || !g.b.id) return '';
  const f = proceduresOf(S.route.flight),
    P = S.procs || {},
    arrivee = nameOf(P.star || P.starTrans, f.arr?.star || f.arr?.trans, P.star ? null : 'trans');
  return `<p data-proc-gap>${esc(tt(TX.procNoLink, {
    fin: g.a.id,
    arrivee,
    debut: g.b.id
  }))}</p>`;
}
/** SOG-0760 (d) : le nom de la SID ou de la STAR du vol pour le profil vertical (« AMOLO 7A »), la règle du nom sur la carte (nameOf) ; '' sans fiche lue. */
export function flightProcName(origin) {
  const P = S.procs || {},
    f = proceduresOf(S.route?.flight),
    [rec, id, key] = origin === 'sid' ? [P.sid || P.sidTrans, f.dep?.sid || f.dep?.trans, P.sid ? null : 'trans'] : [P.star || P.starTrans,
      f.arr?.star || f.arr?.trans, P.star ? null : 'trans'
    ];
  return rec ? nameOf(rec, id, key) : '';
}
/** Polylignes de la route : les suites de points « route » du chemin (le tronçon que la SID ou la STAR dessine n'est pas
 *  redessiné par la route) ; null sans procédure dessinée, la route est alors tout le chemin (SPEC § 5). Longitudes continues. */
export function routeLines() {
  const path = S.route?.path;
  if (!path?.length || path.every(p => p.origin === 'route')) return null;
  const out = [];
  let run = [];
  for (const p of path) {
    if (p.origin === 'route' && num(p.lat) && num(p.lon)) run.push({
      lat: +p.lat,
      lon: +p.lon
    });
    else {
      if (run.length > 1) out.push(run);
      run = [];
    }
  }
  if (run.length > 1) out.push(run);
  return out;
}
/** Une chose à écrire près de q (ou de l'une des places qs, dans l'ordre : un nom qui glisse le long de sa trace), dans un
 *  rectangle de la taille w × h : le premier des quatre coins qui ne recouvre rien de déjà placé, sinon null ; force : posé au
 *  premier coin de la première place quoi qu'il arrive. within : le rectangle { x0, y0, x1, y1 } dans lequel la boîte tient tout entière (un nom ne passe pas le bord de la carte : SOG-0569) ; une
 *  place dont la boîte en sort n'est pas proposée. */
export function place(pl, q, w, h, force, key = '', within = null, rank = 'procedure', gap = 0) {
  const qs = Array.isArray(q) ? q : [q];
  w += 2 *
    gap; // SOG-0760 : un écart visible autour d'un nom (gap, px écran) ; la boîte rendue est celle qui le contient, innerOf donne celle du texte
  h += 2 * gap;
  return MapsRender.kit.ask(pl, {
    layer: 'screenLabels',
    rank,
    key,
    anchor: qs[0],
    force: force ? 'paint' : false,
    boxes: qs.flatMap(p => [
      [7, -h - 3],
      [7, 4],
      [-w - 7, -h - 3],
      [-w - 7, 4]
    ].map(([dx, dy]) => ({
      x0: p.x + dx,
      y0: p.y + dy,
      x1: p.x + dx + w,
      y1: p.y + dy + h
    })).filter(b => !within || b.x0 >= within.x0 && b.y0 >= within.y0 && b.x1 <= within.x1 && b.y1 <= within.y1))
  });
}
export const LINE_H = 16;
/** Écart visible (px écran) laissé autour du nom d'une procédure ou de son point : jamais collé à un autre nom (SOG-0760). */
const NAME_GAP_PX = 4;
/** La boîte du texte dans la boîte de place() rendue : l'écart en moins de chaque côté. */
const innerOf = (r, gap) => ({
  ...r,
  x0: r.x0 + gap,
  y0: r.y0 + gap,
  x1: r.x1 - gap,
  y1: r.y1 - gap
});
/** Distance (px écran) sous laquelle un point de procédure est « sur le terrain » : son nom n'est pas écrit à tout zoom (SOG-0760). */
const ON_AD_PX = 34;
/** Largeur d'une ligne de morceaux (la police du libellé étant posée). */
const widthOf = (ctx, line) => line.parts.reduce((w, c) => {
  ctx.font = `${c.b ? 700 : 600} 11px Arial,sans-serif`;
  return w + ctx.measureText(c.t).width;
}, 0);

/** Mise en page du chemin à l'écran (projection toC, échelle pxDeg en px par degré) : { segs (traits), dots (points de procédure),
 *  names (libellés « SID NOM » à placer), pts (points à écrire), reserve(pl), labels } ; null sans procédure dessinée. Les
 *  libellés se réservent dans le placeur de la carte (reserve), après ceux de la route : un libellé qui n'a pas de place n'est
 *  pas écrit (le nom d'une procédure l'est toujours). */
export function layout(ctx, toC, pxDeg, zoomOn = null) {
  const path = S.route?.path;
  if (!path?.length || path.every(p => p.origin === 'route')) return null;
  // seuils de la page des seuils (procNames, procCons : layers.js) ; sans eux, 300 px par degré
  const near = zoomOn ? zoomOn('procCons') : pxDeg >= NEAR_PX,
    showNames = zoomOn ? zoomOn('procNames') : true,
    pos = p => num(p.lat) && num(p.lon),
    at = p => ({
      ...toC(+p.lat, +p.lon),
      src: p
    }),
    routePts = path.filter(p => p.origin === 'route' && pos(p)),
    last = routePts.at(-1),
    isEnd = p => p === path[0] || p === last,
    isRwy = p => !!p.rwy || /^RW\d{2}[LRC]?$/.test(p.id || ''),
    detail =
    near, // le détail vient avec le zoom, sans bouton : l'approche interrompue paraît avec les noms de points (seuil procCons), grise, en pointillé, son nom dessus
    gap = procGap(path),
    unord = new Set(['sid', 'star', 'app'].filter(o => (S.procs || {})[o]
      ?.unordered)), // ordre des points inconnu : points seuls, sans tracé
    flight = flightCol(),
    missCol = S.theme.muted || flight,
    segs = [],
    dots = [],
    pts = [];
  let cur = null,
    vec = false,
    inMissed = false,
    anchor = null;
  for (const p of path) {
    const missed = p.origin === 'missed';
    if (missed && !detail)
      continue; // de loin, l'approche interrompue n'est pas dessinée (SOG-0569) ; de près, avec les noms de points, elle l'est
    if (missed && !inMissed) {
      // l'approche interrompue part de l'extrémité de l'approche (le seuil), non du terrain d'arrivée qui ferme le chemin
      inMissed = true;
      if (anchor) cur = anchor;
      vec = false;
    }
    if (!pos(p)) {
      // tronçon sans point (VA, CA, VM, FM) : un trait de 2 NM le long de son cap, puis le tireté jusqu'au point suivant
      if (cur && num(p.crs)) {
        const e = ahead(cur, +p.crs, STUB_NM),
          b = {
            ...toC(e.lat, e.lon),
            lat: e.lat,
            lon: e.lon,
            src: p
          };
        if (!unord.has(p.origin)) segs.push({
          a: cur,
          b,
          dash: missed,
          dot: missed,
          col: missed ? missCol : flight,
          o: p.origin
        });
        cur = b;
        vec = true;
      }
      continue;
    }
    const q = at(p);
    q.lat = +p.lat;
    q.lon = +p.lon;
    if (cur) {
      const from = cur.src,
        // jonctions marquées par expandedPath (§ 10.29 c) : un direct, ou un tronçon dont le prédécesseur n'est pas codé, en tireté
        direct = p.join === 'direct' || p.join === 'gap',
        // la route dessine ses propres tronçons ; le terrain et le seuil de la piste se touchent
        skip = (p.origin === 'route' && from?.origin === 'route') || (isRwy(p) && from?.origin === 'route' && isEnd(from)) ||
        (p.origin === 'route' && isEnd(p) && from && isRwy(from)),
        viaTrans = p.origin === 'route' && p.join === 'common' && p.joinPhase === 'trans';
      // A – B : la fin de l'arrivée et le début d'une approche non rattachée ne sont reliés par AUCUN tronçon ; une procédure sans ordre n'en a pas
      const cut = (gap && p === gap.b) || unord.has(p.origin) || unord.has(from?.origin);
      if (!skip && !cut) {
        const seg = {
          a: cur,
          b: q,
          dash: vec || direct || viaTrans || p.phase === 'trans' || missed,
          dot: missed,
          col: missed ? missCol : flight,
          o: p.origin !== 'route' ? p.origin : from?.origin
        };
        if (p.arc?.centre && num(p.arc.centre.lat) && num(p.arc.centre.lon)) {
          seg.arc = {
            c: toC(+p.arc.centre.lat, nearLon(+p.arc.centre.lon, +p.lon)),
            turn: p.turn
          };
        }
        segs.push(seg);
      }
    }
    cur = q;
    vec = false;
    if (!missed && (p.origin === 'star' || p.origin === 'app')) anchor = q;
    // un point d'ARC (jambe RF : { arc: true, id: null }, sans nom) fait passer le trait mais n'est ni un point, ni un libellé, ni une cible (AeroDB, SOG-0248)
    if (p.arc === true) {
      cur = q;
      vec = false;
      continue;
    }
    if (p.origin !== 'route' && !isRwy(p)) dots.push(q);
    if (unord.has(p.origin)) q.unord = true; // son code est toujours écrit
    if (gap && (p === gap.a || p === gap.b)) q.gapEnd =
      true; // les deux bouts d'une liaison manquante sont nommés à tout zoom : la phrase les cite
    if (p.origin !== 'route' || p.alt || p.kt) pts.push(q);
  }
  // les noms : « SID ROYAN6P » au point du milieu de la procédure
  const P = S.procs || {},
    f = proceduresOf(S.route.flight),
    names = [];
  // une fiche en doute (choisie à la main, jamais d'office) est tracée en pointillé, comme l'approche interrompue : on ne la prend pas
  // pour une procédure publiée sûre (SOG-0232 ; SOG-0816 : la SID et la STAR comme l'approche, une seule règle)
  for (const [o, main, tr] of [
      ['sid', P.sid, P.sidTrans],
      ['star', P.star, P.starTrans],
      ['app', P.app, P.appTrans]
    ])
    if ((main && isDoubt(main)) || (!main && tr && isDoubt(tr))) {
      for (const s of segs)
        if (s.o === o) s.dash = true;
    }
  roundTurns(segs, toC); // les virages de plus de 45° à rayon constant (SOG-0093)
  // les places du nom le long de la trace (SPEC § 3, rang procédure) : le milieu du plus long tronçon, puis glissé sur lui et sur
  // les autres tronçons, du plus long au plus court ; sans place nulle part, le premier (le nom n'est jamais perdu)
  const placesOf = own => {
    const legs = [];
    for (let i = 1; i < own.length; i++) {
      const a = at(own[i - 1]),
        b = at(own[i]);
      legs.push({
        a,
        b,
        d: Math.hypot(b.x - a.x, b.y - a.y)
      });
    }
    legs.sort((x, y) => y.d - x.d);
    const qs = legs.flatMap(({
      a,
      b
    }) => [.5, .3, .7, .15, .85, .05, .95, .4, .6, .2, .8].map(t => ({
      x: a.x + (b.x - a.x) * t,
      y: a.y + (b.y - a.y) * t
    })));
    if (!qs.length) qs.push(at(own[0]));
    return qs;
  };
  for (const [origin, rec, id, key] of [
      ['sid', P.sid || P.sidTrans, f.dep?.sid || f.dep?.trans, P.sid ? null : 'trans'],
      ['star', P.star || P.starTrans, f.arr?.star || f.arr?.trans, P.star ? null : 'trans'],
      ['app', P.app || P.appTrans, f.arr?.app || f.arr?.appTrans, P.app ? null : 'appTrans']
    ]) {
    if (!showNames) break;
    // ses points hors seuil, sinon (une approche donnée par son entrée : un ou deux points) tous ses points placés ; le nom au
    // milieu de son plus long tronçon, jamais perdu
    let own = path.filter(p => p.origin === origin && pos(p) && !isRwy(p));
    if (own.length < 2) own = path.filter(p => (p.origin === origin || (detail && origin === 'app' && p.origin === 'missed')) && pos(p));
    if (!own.length) continue;
    const qs = placesOf(own);
    names.push({
      q: qs[0],
      qs,
      // SOG-0760 : sans place qui laisse lisibles les noms et les anneaux des terrains du vol, la route, TOC et TOD, le nom se pose au bout de son trait, côté jonction avec la route
      end: origin === 'sid' ? at(own.at(-1)) : origin === 'star' ? at(own[0]) : null,
      text: nameOf(rec, id, key), // le nom SEUL ; son état (un seul) vient après, stateOf
      state: stateOf(rec),
      old: !!rec?.outdated,
      origin
    });
  }
  // l'approche interrompue, de près seulement (avec les noms de points) : son nom est écrit sur son tracé, rien d'autre
  if (showNames && detail) {
    const own = path.filter(p => p.origin === 'missed' && pos(p));
    if (own.length) {
      const qs = placesOf(own);
      names.push({
        q: qs[0],
        qs,
        text: tt(TX.procMissed),
        old: false,
        origin: 'missed'
      });
    }
  }
  // SOG-0760 : les points de la SID et de la STAR DU VOL sont nommés comme ceux de la route, à tout zoom, quand une place est libre (après les points de la
  // route) ; la place qui manque : le point de jonction avec la route d'abord (sauf s'il est déjà nommé comme point de route), puis l'autre bout, puis les
  // intermédiaires dans l'ordre du trait, jamais un nom du milieu posé seul. L'approche et l'approche interrompue gardent le zoom (procCons).
  // Un point sur le terrain (à moins de ON_AD_PX d'un bout du vol) n'est pas nommé : le terrain porte déjà son nom, un second nom collé à lui ferait un amas.
  const routeIds = new Set(routePts.map(p => up(p.id)).filter(Boolean)),
    ends = [path[0], last].filter(p => p && pos(p)).map(at),
    onAd = q => ends.some(e => Math.hypot(e.x - q.x, e.y - q.y) < ON_AD_PX),
    spots = [];
  if (showNames) {
    for (const origin of ['sid', 'star']) {
      const run = pts.filter(q => q.src.origin === origin && !q.unord && !q.gapEnd && q.src.arc !== true && q.src.id && !isRwy(q.src) && !
        onAd(q));
      if (!run.length) continue;
      const join = origin === 'sid' ? run.at(-1) : run[0],
        far = origin === 'sid' ? run[0] : run.at(-1),
        first = [join, far].filter((q, i, a) => a.indexOf(q) === i),
        mid = run.filter(q => !first.includes(q));
      spots.push({
        // le point de jonction déjà écrit par la route : on passe au suivant dans l'ordre
        head: first.filter(q => q !== join || !routeIds.has(up(q.src.id))),
        mid
      });
    }
  }
  const L = {
    flight,
    missCol,
    segs,
    dots,
    names,
    pts,
    near,
    labels: [],
    /** Réserve dans le placeur pl : les noms des procédures, puis (de près) les noms de points et les contraintes ; rejouée par
     *  chaque tour de la passe unique, elle repart d'une liste vide. */
    reserve(pl) {
      L.labels.length = 0;
      ctx.save();
      // les points du vol, posés dans l'ordre des demandes du premier tour (l'ordre des appels ne change pas : la passe retrouve ses décisions par rang d'apparition) ;
      // SOG-0760 : le nom d'une procédure passe avant ses points, ceux dont le nom le toucherait sont retirés plus bas
      if (near || pts.some(q => q.unord || q.gapEnd))
        for (const q of pts) {
          const lines = linesOf(q.src, near || q.unord, q.gapEnd);
          if (!lines.length) continue;
          const w = Math.max(...lines.map(l => widthOf(ctx, l))) + 2,
            r = place(pl, q, w, lines.length * LINE_H, false, '', null,
              'procTag'); // SOG-0760 : après la route, TOC / TOD et les terrains, que ses boîtes ne recouvrent jamais
          if (r) L.labels.push({
            r,
            lines,
            col: q.src?.origin === 'missed' ? missCol : flight
          });
        }
      // SOG-0760 : le nom d'une procédure passe AVANT ses points (deux noms du vol ne se couvrent jamais) : posé d'abord ; un point dont le nom le toucherait se tait (le nom forcé
      // sans place libre n'est pas réservé par le placeur : c'est ici qu'on l'évite)
      const taken = [],
        touches = r => taken.some(t => r.x0 < t.x1 && r.x1 > t.x0 && r.y0 < t.y1 && r.y1 > t.y0);
      for (const n of names) {
        ctx.font = '700 12px Arial,sans-serif';
        const tail = n.state ? ` · ${n.state}` : '', // l'état, en gris, après le nom
          w = ctx.measureText(n.text + tail).width,
          // glissé le long de sa trace, à un rang APRÈS la route, TOC / TOD et les terrains (ils restent lisibles : aucune boîte ne les recouvre, un écart visible autour) ;
          // SOG-0760 : ce qui est dessiné est nommé — sans place libre (un voisinage dense), le nom se pose au bout de son trait, côté jonction, quoi qu'il arrive
          tag = n.origin === 'sid' || n.origin ===
          'star', // l'écart visible et le repli au bout du trait : la SID et la STAR ; l'approche et l'approche interrompue gardent leur place
          gap = tag ? NAME_GAP_PX : 0,
          r0 = place(pl, n.qs, w + 2, LINE_H, false, '', null, 'procTag', gap),
          rEnd = !r0 && n.end ? place(pl, [n.end], w + 2, LINE_H, true, `end:${n.origin}`, null, 'procTag', gap) : null,
          r = r0 || rEnd ? innerOf(r0 || rEnd, gap) : null;
        if (!r) continue; // toutes ses places hors de la vue : rien à écrire
        taken.push(r);
        // l'état en gris (jeton muted), le nom dans la couleur des procédures
        L.labels.push({
          r,
          lines: [{
            parts: [{
              t: n.text,
              b: true
            }, ...(tail ? [{
              t: tail,
              b: true,
              m: true
            }] : [])]
          }],
          name: true,
          col: n.origin === 'missed' ? missCol : flight
        });
      }
      // un point de la procédure dont le nom toucherait le sien se tait (le nom forcé sans place libre n'est pas réservé par le placeur)
      L.labels = L.labels.filter(l => l.name || !touches(l.r));
      // SOG-0760 : après les noms des procédures (« ce qui est dessiné est nommé » : leur nom d'abord), les noms des points de la SID et de la STAR du vol, hors du zoom des contraintes
      if (!near)
        for (const {
            head,
            mid
          }
          of spots) {
          let any = false;
          for (const q of [...head, ...mid]) {
            if (!head.includes(q) && !any) continue; // jamais un nom du milieu posé seul
            const lines = linesOf(q.src, false, true),
              w = Math.max(...lines.map(l => widthOf(ctx, l))) + 2,
              r0 = place(pl, q, w, lines.length * LINE_H, false, '', null, 'procTag', NAME_GAP_PX);
            if (!r0 || touches(innerOf(r0, NAME_GAP_PX))) continue;
            L.labels.push({
              r: innerOf(r0, NAME_GAP_PX),
              lines,
              col: flight
            });
            any = true;
          }
        }
      ctx.restore();
    }
  };
  return L;
}

/** Écrit des lignes de morceaux dans le rectangle r (la cartouche du noyau, sans cadre : un liseré du fond autour du texte), souligné
 *  ou surligné (SPEC § 5). */
function drawLines(ctx, lines, r, col) {
  MapsRender.cartouche(ctx, r, {
    lineH: LINE_H,
    halo: S.theme.bg,
    rows: lines.map(line => ({
      runs: line.parts.map(c => ({
        t: c.t,
        color: c.m ? S.theme.muted || col : col,
        font: `${c.b ? 700 : 600} 11px Arial,sans-serif`,
        u: c.u,
        o: c.o,
        deco: col
      }))
    }))
  });
}
/** Vitesse indiquée (kt) d'un virage quand le point n'en porte pas : par phase de la procédure. */
const TURN_KT = {
  sid: 190,
  star: 220,
  app: 170,
  trans: 200
};
/** Les virages de plus de 45° d'une procédure (un virage de 60°, une épingle, un retournement) tracés à rayon constant selon la vitesse indiquée : le coin de deux tronçons consécutifs est remplacé par un arc
 *  tangent aux deux (virage « fly-by »), de rayon r = V / 62,8 NM (virage de taux 1, 3 °/s) avec V la contrainte de vitesse du point (≤ 220 kt) ou la vitesse de la phase ; le rayon est réduit pour
 *  que l'arc tienne dans la moitié du plus court des deux tronçons ; en dessous de 3 px, ou sous 45°, le coin reste un coin. Tronçons d'une même procédure seulement (jamais la route, ni
 *  l'approche interrompue, ni un tireté, ni un arc déjà donné : SOG-0093). segs est modifié en place. */
export function roundTurns(segs, toC) {
  const out = [];
  for (let i = 0; i < segs.length; i++) {
    const s1 = segs[i],
      s2 = segs[i + 1];
    out.push(s1);
    if (!s2 || s1.arc || s2.arc || s1.dash || s2.dash || !s1.o || s1.o === 'route' || s1.o === 'missed' || s1.o !== s2.o || Math.hypot(s1.b
        .x - s2.a.x, s1.b.y - s2.a.y) > .5) continue;
    const v = s1.b,
      l1 = Math.hypot(v.x - s1.a.x, v.y - s1.a.y),
      l2 = Math.hypot(s2.b.x - v.x, s2.b.y - v.y);
    if (l1 < 6 || l2 < 6) continue;
    const d1 = [(v.x - s1.a.x) / l1, (v.y - s1.a.y) / l1],
      d2 = [(s2.b.x - v.x) / l2, (s2.b.y - v.y) / l2],
      delta = Math.min(Math.acos(Math.max(-1, Math.min(1, d1[0] * d2[0] + d1[1] * d2[1]))), 170 * Math.PI / 180);
    if (delta <= Math.PI / 4 + .01) continue; // plus de 45° (SOG-0093 : 90° n'arrivait presque jamais sur une vraie procédure)
    const kt = Math.min(220, num(v.src?.kt) && +v.src.kt > 0 ? +v.src.kt : TURN_KT[s1.o] || 190),
      a = Number.isFinite(v.lat) ? toC(v.lat, v.lon) : null,
      b = Number.isFinite(v.lat) ? toC(v.lat + 1 / 60, v.lon) : null,
      pxNm = a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
    if (!(pxNm > 0)) continue;
    let r = kt / 62.8 * pxNm;
    const tan = Math.tan(delta / 2),
      tMax = .48 * Math.min(l1, l2);
    if (r * tan > tMax) r = tMax / tan;
    if (r < 3) continue;
    const t = r * tan,
      right = d1[0] * d2[1] - d1[1] * d2[0] > 0, // sur l'écran (y vers le bas) : un virage à droite tourne dans le sens des aiguilles
      p1 = {
        x: v.x - d1[0] * t,
        y: v.y - d1[1] * t,
        src: v.src
      },
      p2 = {
        x: v.x + d2[0] * t,
        y: v.y + d2[1] * t,
        src: v.src
      },
      c = right ? {
        x: p1.x - d1[1] * r,
        y: p1.y + d1[0] * r
      } : {
        x: p1.x + d1[1] * r,
        y: p1.y - d1[0] * r
      };
    s1.b = p1;
    s2.a = p2;
    out.push({
      a: p1,
      b: p2,
      dash: false,
      o: s1.o,
      arc: {
        c,
        turn: right ? 'R' : 'L'
      }
    });
  }
  segs.splice(0, segs.length, ...out);
  return segs;
}
/** Dessine la mise en page L (layout) par-dessus la route : traits (liseré du fond puis la teinte de la procédure), points,
 *  libellés. */
export function draw(ctx, L) {
  ctx.save();
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  const trace = s => {
    ctx.setLineDash(s.dot ? [1, 7] : s.dash ? [7, 5] : []);
    ctx.beginPath();
    ctx.moveTo(s.a.x, s.a.y);
    const c = s.arc?.c;
    if (c) {
      const ra = Math.hypot(s.a.x - c.x, s.a.y - c.y),
        rb = Math.hypot(s.b.x - c.x, s.b.y - c.y),
        r = (ra + rb) / 2,
        a0 = Math.atan2(s.a.y - c.y, s.a.x - c.x),
        a1 = Math.atan2(s.b.y - c.y, s.b.x - c.x);
      if (r > 0 && r < 1e5) {
        // virage à gauche : sens inverse des aiguilles sur la carte ; sans le sens, l'arc le plus court
        const ccw = s.arc.turn === 'L' ? true : s.arc.turn === 'R' ? false : ((a1 - a0 + 3 * Math.PI) % (2 * Math.PI)) - Math.PI < 0;
        ctx.arc(c.x, c.y, r, a0, a1, ccw);
        return ctx.stroke();
      }
    }
    ctx.lineTo(s.b.x, s.b.y);
    ctx.stroke();
  };
  ctx.strokeStyle = S.theme.bg;
  ctx.globalAlpha = .8;
  for (const s of L.segs) {
    ctx.lineWidth = s.dot ? 5 : ROUTE_HALO; // l'approche interrompue, plus fine : pas la route
    trace(s);
  }
  ctx.globalAlpha = 1;
  for (const s of L.segs) {
    ctx.lineWidth = s.dot ? 3 : ROUTE_W; // les procédures du vol : la couleur et l'épaisseur de la route
    ctx.strokeStyle = s.col;
    trace(s);
  }
  ctx.setLineDash([]);
  for (const q of L.dots) {
    ctx.beginPath();
    ctx.arc(q.x, q.y, 3.2, 0, Math.PI * 2);
    ctx.fillStyle = S.theme.bg;
    ctx.fill();
    ctx.lineWidth = 1.8;
    ctx.strokeStyle = q.src?.origin === 'missed' ? L.missCol : L.flight;
    ctx.stroke();
  }
  ctx.restore();
}
/** Libellés de la mise en page L (noms des procédures, puis points et contraintes) : peints en dernier, par-dessus les traits
 *  et les cartouches des voies, pour qu'aucun ne soit couvert. */
export function drawLabels(ctx, L) {
  ctx.save();
  for (const l of L.labels) drawLines(ctx, l.lines, l.r, l.col);
  ctx.restore();
}

// ---------------------------------------------------------------- contraintes dans le profil
/** Paliers de contraintes sur le profil (SPEC § 8.6) : à chaque point volé qui porte une contrainte d'altitude, un trait à
 *  l'altitude (souligné : montée au moins jusque-là, flèche vers le haut ; surligné : flèche vers le bas ; les deux : un rond),
 *  une barre verticale entre deux altitudes, et la contrainte écrite quand il y a la place. g : la géométrie du profil. Rend le
 *  nombre de paliers dessinés. */
export function drawProfileCons(ctx, g) {
  const flown = S.route?.flown || [],
    Y = ft => g.padT + (g.H - g.padT - g.padB) * (1 - (Math.min(Math.max(ft, g.bottom), g.top) - g.bottom) / (g.top - g.bottom)),
    X = nm => g.padL + (g.W - g.padL - g.padR) * (nm * FT_NM - g.w0) / ((g.w1 - g.w0) || 1),
    inX = x => x >= g.padL - .5 && x <= g.W - g.padR + .5;
  let n = 0,
    lastX = -Infinity;
  ctx.save();
  ctx.beginPath();
  ctx.rect(g.padL, g.padT, g.W - g.padL - g.padR, g.H - g.padT - g.padB);
  ctx.clip();
  ctx.lineWidth = 2;
  ctx.lineCap = 'round';
  for (const p of flown) {
    const a = p.alt;
    if (!a || !num(a.ft) || !num(p.nm)) continue;
    // la teinte de la procédure du point (un point de la route qui porte une contrainte : celle de l'approche)
    const col = colOf(p.origin);
    ctx.strokeStyle = col;
    ctx.fillStyle = col;
    const x = X(p.nm);
    if (!inX(x)) continue;
    n++;
    const lo = a.type === 'between' && num(a.ft2) ? Math.min(+a.ft, +a.ft2) : +a.ft,
      hi = a.type === 'between' && num(a.ft2) ? Math.max(+a.ft, +a.ft2) : +a.ft,
      y0 = Y(lo),
      y1 = Y(hi);
    ctx.beginPath();
    if (a.type === 'between') {
      ctx.moveTo(x, y0);
      ctx.lineTo(x, y1);
      ctx.moveTo(x - 5, y0);
      ctx.lineTo(x + 5, y0);
      ctx.moveTo(x - 5, y1);
      ctx.lineTo(x + 5, y1);
    } else {
      ctx.moveTo(x - 6, y0);
      ctx.lineTo(x + 6, y0);
      if (a.type === 'min') { // au moins : la flèche monte
        ctx.moveTo(x - 3, y0 - 4);
        ctx.lineTo(x, y0 - 8);
        ctx.lineTo(x + 3, y0 - 4);
      } else if (a.type === 'max') {
        ctx.moveTo(x - 3, y0 + 4);
        ctx.lineTo(x, y0 + 8);
        ctx.lineTo(x + 3, y0 + 4);
      }
    }
    ctx.stroke();
    if (a.type === 'at') {
      ctx.beginPath();
      ctx.arc(x, y0, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }
    // le texte quand il reste 40 px depuis le précédent, à une place libre de la coupe (g.placer, la passe de la coupe : après
    // TOC / TOD, avant les paliers, les espaces et les obstacles) : au-dessus à droite, à gauche, puis dessous ; sans place, le
    // palier seul (parcours du 30/10, point 15)
    if (x - lastX >= 40) {
      const parts = altParts(a),
        w = parts.reduce((s, c) => (ctx.font = '600 10px Arial,sans-serif', s + ctx.measureText(c.t).width), 0),
        at = v => Math.min(g.H - g.padB - 8, Math.max(g.padT + 8, v)),
        box = ([bx, by]) => ({
          x0: bx - 1,
          y0: by - 7,
          x1: bx + w + 1,
          y1: by + 7,
          bx,
          by
        }),
        spot = MapsRender.kit.ask(g.placer, {
          layer: 'profile',
          rank: 'constraint',
          key: `cons:${p.id || ''}@${p.nm}`,
          boxes: [
            [x + 8, at(y1 - 12)],
            [x - 8 - w, at(y1 - 12)],
            [x + 8, at(y0 + 12)],
            [x - 8 - w, at(y0 + 12)]
          ].map(box).filter(r => r.x0 >= g.padL && r.x1 <= g.W - g.padR)
        });
      if (!spot) continue;
      lastX = x;
      let tx = spot.bx,
        y = spot.by;
      ctx.textBaseline = 'middle';
      ctx.textAlign = 'left';
      for (const c of parts) {
        ctx.font = '600 10px Arial,sans-serif';
        const cw = ctx.measureText(c.t).width;
        ctx.lineWidth = 3;
        ctx.strokeStyle = S.theme.bg;
        ctx.lineJoin = 'round';
        ctx.strokeText(c.t, tx, y);
        ctx.fillStyle = col;
        ctx.fillText(c.t, tx, y);
        ctx.lineWidth = 1.2;
        ctx.strokeStyle = col;
        if (c.u || c.o) {
          ctx.beginPath();
          if (c.u) {
            ctx.moveTo(tx, y + 6);
            ctx.lineTo(tx + cw, y + 6);
          }
          if (c.o) {
            ctx.moveTo(tx, y - 6);
            ctx.lineTo(tx + cw, y - 6);
          }
          ctx.stroke();
        }
        tx += cw;
      }
      ctx.lineWidth = 2;
    }
  }
  ctx.restore();
  return n;
}

// ---------------------------------------------------------------- carte du terrain
/** Texte d'un côté du choix pour la carte du terrain : « piste 23 · SID ROYAN6P · transition ABC » ; null si le côté n'est pas
 *  choisi, '' si le pilote a choisi « aucune ». */
function sideText(side, kinds) {
  if (side === null) return tt(TX.adProcNone);
  const out = [],
    P = S.procs || {};
  if (side?.rwy) out.push(tt(TX.adProcRwy, {
    r: String(side.rwy).replace(/^RW/i, '')
  }));
  for (const [key, kind, rec, tkey, trec] of kinds) {
    const id = side?.[key];
    if (!id) continue;
    const r = P[rec];
    // SOG-0821 : l'approche choisie dit ce que sa carte publiée imprime, comme sa ligne dans Carburant (l'écrivain commun)
    const note = kind === 'APP' && r ? CN.chartNote(r, tt) : '';
    out.push(r ? [procLabel(kind, r, id), note].filter(Boolean).join(' · ') : tt(TX.adProcLost, {
      id: `${kind} ${nameOf(null, id) || id}`
    }));
    const tid = side?.[tkey];
    if (tid) out.push(tt(TX.adProcTrans, {
      t: P[trec]?.transition || String(tid).split('.')[4] || nameOf(P[trec], tid)
    }));
  }
  return out.length ? out.join(' · ') : null;
}
/** Fiches choisies d'un côté qui ont une page (S.procs : celles que loadProcedures a lues) : [[sorte, fiche]]. */
const sideRecs = side => {
  const P = S.procs || {};
  return (side === 'dep' ? [
    ['SID', P.sid]
  ] : [
    ['STAR', P.star],
    ['APP', P.app]
  ]).filter(([, r]) => r);
};
/** Adresse publique de la page d'une fiche (source.url d'aerodb, V3 § 10.25) : seulement en https, sinon null. */
const pageUrl = rec => {
  const u = String(rec?.source?.url ?? '').trim();
  return /^https:\/\/[^\s"'<>]+$/i.test(u) ? u : null;
};
/** SOG-0760 : l'adresse de la carte d'une procédure choisie, demandée une fois à aerodb (chartUrl, SOG-0045 : celle du lien « Carte » de Carburant ; jamais
 *  composée ici, https seulement) : une adresse, null (aucune carte connue), ou null tant que la réponse n'est pas venue (la fiche est refaite à son arrivée). */
const chartOfProc = new Map();

function procChart(rec) {
  const A = S.ctx?.aerodb;
  if (!rec?.id || typeof A?.chartUrl !== 'function') return null;
  const key = `${rec.icao}|${rec.id}`;
  if (!chartOfProc.has(key)) {
    chartOfProc.set(key, null);
    Promise.resolve().then(() => A.chartUrl(rec)).catch(() => null).then(url => {
      const ok = typeof url === 'string' && /^https:\/\/[^\s"'<>]+$/.test(url) ? url : null;
      chartOfProc.set(key, ok);
      if (ok) refreshAdCard();
    });
  }
  return chartOfProc.get(key);
}
/** Liens d'un côté : « Source » (la page de chaque fiche choisie : « Source STAR », « Source APP » quand les deux en ont une), puis « Carte SID » (départ),
 *  « Carte STAR », « Carte APP » (arrivée) : la carte de chaque procédure choisie (SOG-0760, comme Carburant ; jamais « Carte » seul, qui ferait deux sens à côté de
 *  « Choisir sur la carte » ; pas quand elle n'est que la page de la fiche), chacun dans un nouvel onglet. '' sans lien. */
function sourceLinks(side) {
  const got = sideRecs(side).map(([k, r]) => [k, pageUrl(r)]).filter(([, u]) => u),
    word = tt(TX.adProcSource),
    tip = tt(TX.adProcSourceTip),
    chartTip = tt(TX.adProcChartTip),
    charts = sideRecs(side).map(([k, r]) => [k, procChart(r), pageUrl(r)]).filter(([, u, page]) => u && u !== page);
  return got.map(([k, u]) => ` <a class="mp-ad-src" href="${esc(u)}" target="_blank" rel="noopener noreferrer" title="${esc(tip)}">${esc(got.length > 1 ? `${word} ${k}` : word)}</a>`).join('') +
    charts.map(([k, u]) => ` <a class="mp-ad-chart" data-chart="${k}" href="${esc(u)}" target="_blank" rel="noopener noreferrer" title="${esc(chartTip)}">${esc(`${tt(TX.adProcChart)} ${k}`)}</a>`).join('');
}
/** Infobulle d'un côté dont les fiches n'ont pas de page publique (EAD, lecture d'image, saisie) : le nom de leur document. */
function docTitle(side) {
  const docs = [...new Set(sideRecs(side).filter(([, r]) => !pageUrl(r)).map(([, r]) => String(r.source?.file || r.source?.ref ||
    r.source?.name || '').trim()).filter(Boolean))];
  return docs.length ? ` title="${esc(docs.join(' · '))}"` : '';
}
/** Piste et procédures choisies pour le terrain icao, pour sa carte (SPEC § 10) : une ligne par côté du vol que ce terrain est
 *  (départ, arrivée), le choix, et « Changer » vers Carburant (#fuel?focus=dep / arr) ; la Carte n'écrit jamais le choix.
 *  Un terrain où rien ne s'écrit dans le vol (le dégagement, tout autre terrain : seeHtml) a la ligne de la consultation. */
export function cardHtml(icao) {
  const f = S.route?.flight,
    r = f?.route;
  if (!icao) return '';
  if (!f) return seeHtml(icao, 'off');
  const v = proceduresOf(f),
    k = up(icao),
    rows = [];
  if (k === up(r?.dep || r?.points?.[0]?.id)) {
    rows.push(['dep', TX.adProcDep, sideText(v.dep, [
      ['sid', 'SID', 'sid', 'trans', 'sidTrans']
    ])]);
  }
  if (k === up(r?.arr || r?.points?.at?.(-1)?.id)) {
    rows.push(['arr', TX.adProcArr, sideText(v.arr, [
      ['star', 'STAR', 'star', 'trans', 'starTrans'],
      ['app', 'APP', 'app', 'appTrans',
        'appTrans'
      ]
    ])]);
  }
  if (!rows.length) return seeHtml(k, k === up(S.route?.altn?.id || r?.altn) ? 'altn' : 'off');
  const change = tt(TX.adProcChange),
    tip = tt(TX.adProcChangeTip),
    pick = tt(TX.adProcChoose),
    pickTip = tt(TX.adProcChooseTip),
    // « Sol » (§ 10.40) : la liste des voies et des postes du terrain, seulement quand AeroDB sait les donner
    ground = typeof S.ctx?.aerodb?.ground === 'function' ? `<button type="button" class="f-btn mp-ad-ground" data-ground="${esc(k)}" title="${esc(tt(TX.gBtnTip))}">${esc(tt(TX.gBtn))}</button>` : '';
  // « Choisir sur la carte » : le mode choix de ce côté, sur la famille qui manque (choose.js, sans rechargement) ; pleine largeur
  // sur un téléphone (style.js) ; « Changer » ouvre Carburant sur la ligne du côté
  // « Arrivée : … » : le mot et son deux-points restent ensemble (SOG-0760) — en français une espace fine insécable avant « : », ailleurs rien entre les deux ; le tout est UN élément de la ligne (flex : sinon le mot et le texte se coupent en deux lignes)
  const colon = (S.ctx.lang?.() || 'fr') === 'fr' ? '\u202f:' : ':';
  return rows.map(([side, label, text]) =>
    `<p class="mp-ad-proc" data-proc="${side}"${docTitle(side)}><span><b>${esc(tt(label))}</b>${colon} ${esc(text ?? tt(TX.adProcUnset))}</span>${sourceLinks(side)} <button type="button" class="f-btn" data-go="fuel?focus=${side}" title="${esc(tip)}" aria-label="${esc(tip)}">${esc(change)}</button><button type="button" class="f-btn primary mp-ad-choose" data-choose="${side}" data-icao="${esc(k)}" title="${esc(pickTip)}">${esc(pick)}</button>${ground}</p>`
  ).join('');
}

/** La ligne d'un terrain où rien ne s'écrit dans le vol (l'utilisateur, 15/12 : « on ne peut pas lire les procédures d'approche, ni le sol, si ce n'est
 *  pas un AD de la route, ou un AD de dégagement ? corriger. » ; l'ergonome, 15/12 : la voie (A)) : « Dégagement » (role 'altn') ou « Consultation »
 *  (role 'off'), la procédure consultée ou « aucune affichée », « Voir sur la carte » (le volet de choose.js en consultation, consult.js) — jamais
 *  « Changer » ni « Choisir sur la carte » — et « Sol » : celui du dégagement comme pour le départ et l'arrivée (la couche le lit), celui d'un
 *  autre terrain seulement quand AeroDB le donne (ground.js groundHas). Rien sur une carte de mission. */
function seeHtml(icao, role) {
  if (onMission()) return '';
  const k = up(icao),
    seen = consultOf(k),
    canGround = typeof S.ctx?.aerodb?.ground === 'function' && (role === 'altn' || groundHas(k) === true),
    ground = canGround ? `<button type="button" class="f-btn mp-ad-ground" data-ground="${esc(k)}" title="${esc(tt(TX.gBtnTip))}">${esc(tt(TX.gBtn))}</button>` : '',
    colon = (S.ctx.lang?.() || 'fr') === 'fr' ? '\u202f:' : ':',
    tip = tt(TX.adProcSeeTip);
  // avant toute consultation, le bouton seul (l'ergonome, 15/12 : la ligne ne se dessine pas vide) ; ensuite, le nom de la procédure affichée
  const said = seen ? `<span><b>${esc(tt(role === 'altn' ? TX.adProcAltn : TX.adProcOff))}</b>${colon} ${esc(seen.name)}</span> ` : '';
  return `<p class="mp-ad-proc" data-proc="${role}">${said}<button type="button" class="f-btn primary mp-ad-choose" data-consult="${role}" data-icao="${esc(k)}" title="${esc(tip)}">${esc(tt(TX.adProcSee))}</button>${ground}</p>`;
}

// ---------------------------------------------------------------- les pistes en vecteur de seuil (V3_SPECIFICATION § 10.30)
/** Longueur du vecteur (px écran, jamais géographique). */
const VEC_PX = 24;
const rwNo = id => String(id ?? '').trim().toUpperCase().replace(/^RW/, '');
/** Déclinaison (degrés, + à l'est) d'un terrain d'après sa fiche (les terrains lus pour la vue, indexés une fois par lecture) ; null
 *  sinon. */
const magVars = new WeakMap();
const magVarOf = icao => {
  const list = S.data?.data?.aerodromes || [];
  let m = magVars.get(list);
  if (!m) magVars.set(list, m = new Map(list.filter(a => num(a?.magVar)).map(a => [String(a.icao || a.id || '').toUpperCase(), +a
    .magVar
  ])));
  return m.get(String(icao || '').toUpperCase()) ?? null;
};
/** Vecteurs de seuil des pistes du vol (V3 § 10.30) : toutes les pistes connues des terrains de départ et d'arrivée (S.runways, lues
 *  avec le vol), celle choisie dans route.procedures en gras et dans la teinte de son côté, les autres fines ; puis celles des autres
 *  terrains dessinés, fines ; seulement à partir du seuil de zoom de la compagnie (S.runwayZoom, readSettings) ; [] en dessous. zoom :
 *  le zoom réel de la vue (MapsRender.zoomOf). */
export function runwayArrows(toC, zoom) {
  if (!(zoom >= S.runwayZoom)) return [];
  const f = S.route?.flight,
    v = f ? proceduresOf(f) : null,
    r = f?.route || {},
    P = S.procs || {},
    out = [];
  for (const [side, icao] of [
      ['dep', r.dep || r.points?.[0]?.id],
      ['arr', r.arr || r.points?.at?.(-1)?.id]
    ]) {
    const list = S.runways?.get(String(icao || '').toUpperCase()) || [],
      chosen = rwNo(v?.[side]?.rwy),
      col = colOf(side === 'dep' ? 'sid' : P.app ? 'app' : 'star');
    for (const rw of list) {
      const on = !!chosen && rwNo(rw.id) === chosen,
        a = arrowOf(toC, rw, list, magVarOf(icao), on ? col : S.theme.muted);
      if (!a) continue;
      a.icao = String(icao || '').toUpperCase(); // le terrain : la vue VFR retire le vecteur d'une piste dont la main est connue (draw.js)
      a.side = side;
      a.lw = on ? 3.5 : 2;
      out.push(a);
    }
  }
  // les autres terrains dessinés (S.adHits du dernier dessin), leurs pistes lues à la demande (wantDrawnRunways), fines
  const own = new Set([r.dep, r.arr].filter(Boolean).map(x => String(x).toUpperCase()));
  for (const h of S.adHits || []) {
    const icao = String(h.a?.icao || '').toUpperCase(),
      list = S.runways?.get(icao);
    if (!icao || own.has(icao) || !list?.length) continue;
    for (const rw of list) {
      const a = arrowOf(toC, rw, list, num(h.a.magVar) ? +h.a.magVar : null, S.theme.muted);
      if (!a) continue;
      a.icao = icao;
      a.lw = 1.6;
      out.push(a);
    }
  }
  return out;
}
/** Les pistes d'un terrain pour la liste du sol : [{ name }] des fiches de S.runways (lues avec le vol) qui ont une position, sans dépendre
 *  des vecteurs de seuil dessinés ni du zoom. */
export const runwaysOf = icao => (S.runways?.get(String(icao || '').toUpperCase()) || []).filter(rw => num(rw?.lat) && num(rw?.lon) && rwNo(
  rw.id)).map(rw => ({
  name: rwNo(rw.id)
}));
/** Le vecteur de seuil de la piste `name` du terrain `icao`, calculé à la demande de la fiche (le surlignement ne dépend pas de
 *  runwayZoom) ; null sans fiche, sans position ni relèvement. */
export function runwayVector(toC, icao, name, col) {
  const k = String(icao || '').toUpperCase(),
    list = S.runways?.get(k) || [],
    rw = list.find(r => rwNo(r.id) === name);
  return rw ? arrowOf(toC, rw, list, magVarOf(k), col) : null;
}
/** La position d'un seuil (lat, lon) de la piste `name` du terrain `icao` : { lat, lon } ou null. */
export function runwayPoint(icao, name) {
  const rw = (S.runways?.get(String(icao || '').toUpperCase()) || []).find(r => rwNo(r.id) === name);
  return rw && num(rw.lat) && num(rw.lon) ? {
    lat: +rw.lat,
    lon: +rw.lon
  } : null;
}
/** Les pistes des terrains : une seule réserve, S.runways (Map OACI → fiches d'aerodb ; undefined : demandée, [] : rien), un seul
 *  chemin (refonte R-M4) : les codes pas encore demandés partent à aerodb en un lot, la carte est redessinée à l'arrivée du lot. */
export function wantRunways(icaos) {
  const A = S?.ctx.aerodb;
  if (!A?.runways) return;
  const M = S.runways ||= new Map(),
    ask = [...new Set((icaos || []).map(i => String(i || '').toUpperCase()).filter(i => /^[A-Z0-9]{4}$/.test(i) && !M.has(i)))];
  if (!ask.length) return;
  for (const i of ask) M.set(i, undefined);
  return Promise.all(ask.map(i => Promise.resolve().then(() => A.runways(i)).then(l => [i, l || []], () => [i, []]))).then(got => {
    if (!S || S.runways !== M) return;
    for (const [i, l] of got) M.set(i, l);
    schedule();
  });
}
/** Les pistes des terrains dessinés au dernier dessin, de près (au-dessus de runwayZoom). */
export function wantDrawnRunways(zoom) {
  if (zoom >= S.runwayZoom) wantRunways((S.adHits || []).map(h => h.a?.icao));
}
/** Vecteur de seuil d'une piste rw (fiche d'aerodb) parmi les pistes list du terrain : { a (le seuil), b (VEC_PX plus loin le long du
 *  relèvement vrai, sur l'écran), name, col } ; null sans position ni relèvement. Partagé avec le mode « choisir sur la carte »
 *  (choose.js), qui les dessine toutes. */
export function arrowOf(toC, rw, list, magVar, col) {
  if (!num(rw?.lat) || !num(rw?.lon)) return null;
  const brg = runwayAxis(rw, {
    list,
    magVar
  });
  if (brg === null) return null;
  // le sens sur l'écran : un point 1 NM plus loin, projeté ; le vecteur a toujours VEC_PX, quel que soit le zoom
  const end = ahead({
      lat: +rw.lat,
      lon: +rw.lon
    }, brg, 1),
    a = toC(+rw.lat, +rw.lon),
    e = toC(end.lat, nearLon(end.lon, +rw.lon)),
    len = Math.hypot(e.x - a.x, e.y - a.y) || 1;
  return {
    a,
    b: {
      x: a.x + (e.x - a.x) / len * VEC_PX,
      y: a.y + (e.y - a.y) / len * VEC_PX
    },
    name: rwNo(rw.id),
    col
  };
}
/** Les places du numéro d'un vecteur de seuil (SOG-0319) : le CARTOUCHE entier, tel qu'il est dessiné (blanc sur noir, 16 px de haut, le texte plus 8 px de large, 16 px au moins), liseré d'un pixel
 *  compris — pas la boîte plus étroite de l'ancien dessin, que le nom du terrain pouvait déborder ; d'abord en queue, derrière le seuil, puis plus loin derrière, puis de chaque côté : quand la
 *  première est prise, c'est tout le cartouche (fond et texte ensemble) qui se déplace à la suivante. Chaque place porte son centre (cx, cy). */
function numPlaces(ctx, w) {
  // la deuxième place dans l'axe, plus loin derrière, est celle du vecteur quand il est tracé (vecFrom) : elle ne sert qu'à une piste sans vecteur
  const dx = w.b.x - w.a.x,
    dy = w.b.y - w.a.y,
    len = Math.hypot(dx, dy) || 1,
    ux = dx / len,
    uy = dy / len;
  ctx.font = '700 11px Arial,sans-serif';
  const bw = Math.max(16, ctx.measureText(w.name).width + 8),
    side = bw / 2 + 11;
  return [
    [11, 0],
    ...(w.noVec ? [
      [27, 0]
    ] : []),
    [14, side],
    [14, -side],
    [30, side],
    [30, -side]
  ].map(([back, lat]) => {
    const cx = w.a.x - ux * back - uy * lat,
      cy = w.a.y - uy * back + ux * lat;
    return {
      x0: cx - bw / 2 - 1,
      y0: cy - 9,
      x1: cx + bw / 2 + 1,
      y1: cy + 9,
      cx,
      cy,
      bw
    };
  });
}
/** Le cartouche d'un numéro de piste sur le contexte brut `raw` : blanc sur noir, liseré blanc, centré en (nx, ny), large de bw. */
function numSign(raw, name, nx, ny, bw) {
  raw.fillStyle = '#000000';
  raw.fillRect(nx - bw / 2, ny - 8, bw, 16);
  raw.lineWidth = 1;
  raw.strokeStyle = '#ffffff';
  raw.strokeRect(nx - bw / 2 + .5, ny - 7.5, bw - 1, 15);
  raw.fillStyle = '#ffffff';
  raw.fillText(name, nx, ny);
}
/** SOG-0388 (l'utilisateur, 16/11 : « z-order des cartouches rwy sous les twy » ; l'ergonome : les surfaces, puis les traits, puis TOUS
 *  les cartouches) : repeint, à la place prise par drawRunways (w.numAt), chaque numéro de piste au-dessus de ce que la couche sol vient
 *  de peindre (le surlignage d'une voie, une barre d'attente). Un dessin seul : rien n'est lu ni écrit hors du canevas ; au tour muet de
 *  la passe de collision, rien. */
export function repaintRunwayNumbers(ctx, arrows) {
  // le contexte muet du premier tour de la passe (aero_symbols.js) : rien (en prendre le canevas écrirait pour de bon, SOG-0626)
  if (!arrows?.length || Object.prototype.hasOwnProperty.call(ctx, 'measureText')) return;
  const raw = ctx.canvas?.getContext?.('2d') || ctx;
  raw.save();
  raw.font = `700 11px Arial,sans-serif`;
  raw.textAlign = 'center';
  raw.textBaseline = 'middle';
  for (const w of arrows)
    if (w.numAt) numSign(raw, w.name, w.numAt.nx, w.numAt.ny, w.numAt.bw);
  raw.restore();
}
/** Réserve dans la passe de collision la place des numéros de piste avant les balises (l'utilisateur, 30/10 : « a minima le numéro
 *  de piste au seuil » ; une balise cachée coûte moins qu'une piste muette) : w.num = la place prise, ou false. */
export function reserveRunways(ctx, arrows, pl) {
  if (!arrows?.length || !pl) return;
  ctx.save();
  for (const w of arrows) w.num = MapsRender.kit.ask(pl, {
    layer: 'points',
    rank: 'runway',
    key: `rwy:${w.name}@${Math.round(w.a.x)},${Math.round(w.a.y)}`,
    anchor: w.a,
    boxes: numPlaces(ctx, w)
  }) || false;
  ctx.restore();
}
/** Le vecteur de seuil d'une piste, hors de la piste (l'utilisateur, 14 déc. 2026 : « vue ifr : flèche au delà de la piste ») : sur le
 *  prolongement de l'axe, côté approche, derrière la place du numéro (11 px derrière le seuil, la demi-longueur du cartouche dans l'axe et
 *  4 px d'air), long de VEC_PX et pointé vers le seuil, dans le sens de la piste. Jamais sur la piste ni sur la bande de la couche sol : la
 *  flèche peinte contre le numéro, sur le seuil, se lisait comme une marque au sol (« retour du bug de la flèche sur le seuil de piste »).
 *  Rend { tail, head, ux, uy } en px de la vue. */
export function vecFrom(w, bw = 16) {
  const dx = w.b.x - w.a.x,
    dy = w.b.y - w.a.y,
    len = Math.hypot(dx, dy) || 1,
    ux = dx / len,
    uy = dy / len,
    back = 11 + (bw / 2 + 1) * Math.abs(ux) + 9 * Math.abs(uy) + 4;
  return {
    head: {
      x: w.a.x - ux * back,
      y: w.a.y - uy * back
    },
    tail: {
      x: w.a.x - ux * (back + VEC_PX),
      y: w.a.y - uy * (back + VEC_PX)
    },
    ux,
    uy
  };
}
/** Dessine les vecteurs de seuil (vecFrom : hors de la piste, côté approche, derrière le numéro, pointés vers le seuil ; épaisseur lw,
 *  liseré du fond, une petite pointe), puis l'indicatif derrière le seuil (à la place réservée par reserveRunways, sinon à une place
 *  libre de pl). Une piste marquée `noVec` (vue VFR, sa main connue : draw.js) n'a que son numéro. */
export function drawRunways(ctx, arrows, pl = null) {
  if (!arrows?.length) return;
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  for (const w of arrows) {
    ctx.font = '700 11px Arial,sans-serif';
    const {
      head,
      tail,
      ux,
      uy
    } = vecFrom(w, Math.max(16, ctx.measureText(w.name).width + 8)),
      lw = w.lw || 2,
      h = 5 + lw,
      base = {
        x: head.x - ux * h,
        y: head.y - uy * h
      };
    if (!w.noVec) {
      for (const [col, k] of [
          [S.theme.bg, lw + 3],
          [w.col, lw]
        ]) {
        ctx.strokeStyle = col;
        ctx.lineWidth = k;
        ctx.beginPath();
        ctx.moveTo(tail.x, tail.y);
        ctx.lineTo(base.x, base.y);
        ctx.stroke();
      }
      ctx.fillStyle = w.col;
      ctx.strokeStyle = S.theme.bg;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(head.x, head.y);
      ctx.lineTo(base.x - uy * h * .55, base.y + ux * h * .55);
      ctx.lineTo(base.x + uy * h * .55, base.y - ux * h * .55);
      ctx.closePath();
      ctx.stroke();
      ctx.fill();
    }
    // l'indicatif en queue, derrière le seuil
    ctx.font = `${lw > 2.5 ? 700 : 600} 11px Arial,sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    // le cartouche entier à la place prise (réservée d'avance par reserveRunways, sinon demandée ici à la passe de collision) ; sans placeur, derrière le seuil
    w.numAt = null; // SOG-0388 : posé plus bas si le numéro est écrit à cette image
    if (w.num === false) continue;
    const place = w.num || (pl ? MapsRender.kit.ask(pl, {
      layer: 'points',
      rank: 'runway',
      key: `rwy:${w.name}@${Math.round(w.a.x)},${Math.round(w.a.y)}`,
      anchor: w.a,
      boxes: numPlaces(ctx, w)
    }) : numPlaces(ctx, w)[0]);
    if (!place) continue; // sans place, le numéro n'est pas écrit (le vecteur reste)
    const nx = place.cx,
      ny = place.cy;
    // le numéro de piste : blanc sur noir, comme sur le tarmac (SOG-0297 : le code couleur du terrain, pas celui du design)
    ctx.font = `700 11px Arial,sans-serif`;
    const bw = place.bw;
    w.numAt = {
      nx,
      ny,
      bw
    }; // SOG-0388 : la place du cartouche écrit, pour le repeindre au-dessus de la couche sol (repaintRunwayNumbers)
    const
      // le contexte brut : le contexte thématique de la Carte remplacerait le noir pur par l'encre du design et foncerait un blanc trop proche du fond (render.js themed) ; SAUF au tour MUET de la passe de
      // collision (aero_symbols.js pass : un contexte muet, dont les écritures ne vont nulle part) : en prendre le canevas le ferait écrire pour de bon, et chaque numéro serait écrit DEUX fois, au premier tour
      // à sa place d'essai (sous le voile du mode « choisir » : un pavé grisé) et au second à sa place retenue (SOG-0626)
      raw = Object.prototype.hasOwnProperty.call(ctx, 'measureText') ? ctx : ctx.canvas?.getContext?.('2d') || ctx;
    numSign(raw, w.name, nx, ny, bw);
    (S.rwySigns ||= []).push({
      name: w.name,
      fs: 11,
      bg: '#000000',
      fg: '#ffffff'
    });
  }
  ctx.restore();
}
