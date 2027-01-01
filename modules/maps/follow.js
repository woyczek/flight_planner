// V3 maps — le suivi du vol (SOG-0304, la maquette validée : modules/maps/maquette/suivi.html ; tranche a) : pendant un vol démarré, jamais SUR la carte — sous elle au téléphone (fermé : UNE ligne,
// tiré : le suivi entier), une colonne de 340 px à droite de la carte dès 1 000 px (elle se rétrécit), repliable en une ligne. Ne lit et n'écrit rien du vol partagé : il lit ce que la Carte sait déjà du
// vol démarré (la position réelle et son âge, progress.phase, les heures prévues du cadre, la route volée, la coupe).
// Tranche a : la ligne fermée (prochain point, temps, cap qui suit), PROCHAIN POINT, et le bandeau de trois cases (DESCENTE, PRÉVU AU POINT, SÉCURITÉ). Le contrôle (cercle de portée, « Contacté », gros
// bouton au sol), la radionav et le lien de la procédure sont les tranches b et c.
// SOG-0843 L1 (la maquette modules/maps/maquette/vol_en_cours.html, validée par l'utilisateur le 08/12) : sous le bandeau, « Direct vers… » (UN geste : le panneau
// du direct de Carburant, SOG-0088, jamais un second moteur) puis « Aides radio » (le composant de Carburant, modules/fuel/aids.js : l'ILS de l'approche choisie, puis les
// cinq aides les plus proches de la position réelle, sinon du prochain point) ; survoler une ligne à la souris ou la toucher met son point en évidence sur la carte
// (la mise en évidence d'un point de la route, S.hlPoint, reprise) ; toucher l'amène au centre, toucher de nouveau la retire.
// SOG-0843 L2 : « Cartes du vol » entre les deux (flight_charts.js) : trois plis, celui de la phase ouvert (followState().phase).
// SOG-0843 (instruments) : sous le bandeau, la ligne d'instruments et l'âge de la position — le composant de Carburant (modules/fuel/instruments.js,
// SOG-0048), un seul : vitesse sol, Badin, route suivie, altitude, puis la source et l'âge du relevé ; rien sans relevé. Elle a sa boîte, réécrite
// seule à chaque relevé et toutes les 5 s (l'âge) : le reste du suivi n'est pas redessiné pour elle (une aide survolée, un pli ouvert restent).

import {
  S,
  esc,
  tt,
  flownPts,
  nmTxt,
  level,
  flightPath
} from './state.js';
import {
  TX
} from './texts.js';
import {
  isStarted,
  etaOf,
  proceduresOf
} from '../../frame/lib/current_flight.js';
import * as AIDS from '../fuel/aids.js'; // SOG-0843 L1 : le bloc « Aides radio », un seul composant avec Carburant
import * as INS from '../fuel/instruments.js'; // SOG-0843 : la ligne d'instruments, un seul composant avec Carburant (SOG-0048)
import {
  chartsHtml,
  chartRows,
  foldTap,
  subTap,
  openTap,
  retryTap,
  dataTap
} from './flight_charts.js'; // SOG-0843 L2 : « Cartes du vol »
import {
  layTap,
  chipFit
} from './chart_overlay.js'; // SOG-0843 lot 4 : « Superposer »
import {
  landSync
} from './sheet_view.js'; // SOG-0843 (paysage) : le suivi est le contenu au repos de la feuille
import {
  schedule
} from './draw.js';
import {
  progressState,
  isArrived,
  sameCourse
} from './flight_time.js';
import {
  applyFlight
} from './data.js';
import {
  fmtZ
} from '../../frame/lib/time.js';
import {
  atcEval,
  atcCall,
  atcWhen,
  atcChip
} from './atc.js'; // SOG-0381 lot 1 : « Dans » / « Bientôt », le périmètre d'un contrôleur en ligne
import * as SG from '../fuel/sheet_gaps.js'; // la phrase commune d'une fiche incomplète (l'ergonome, 14/12 : aucun temps inventé)
import {
  rhumbCourse
} from '../../frame/lib/geo.js'; // la route d'un tronçon : la loxodromie, le chemin nominal (celle du plan de Carburant)

const FT_NM = 6076.12;
/** La route du tronçon qui part du point i du chemin volé (pts), en degrés entiers : CELLE DU PLAN (l'ergonome, 14 déc. : le suivi disait « cap 123° »
 *  quand le plan disait 124°, l'angle de départ de l'orthodromie contre la loxodromie) — la ligne du plan de Carburant (quote.nav) de ce tronçon, dans la
 *  colonne que le plan montre (Rm quand la déclinaison est connue, sinon Rv) ; quand le plan ne suit pas ce chemin point pour point (un « Direct vers »,
 *  pas de plan), la loxodromie vraie, le même calcul que le plan. null pour le dernier point. */
export function legRoute(pts, i, nav) {
  if (!(i >= 0 && i < pts.length - 1)) return null;
  const rows = (Array.isArray(nav?.rows) ? nav.rows : []).filter(r => r?.kind === 'point'),
    same = rows.length === pts.length - 1 && rows.every((r, k) => String(r.to || '') === String(pts[k + 1].id || pts[k + 1].name || '')),
    r = same ? rows[i] : null,
    deg = r ? (nav.magKnown ? r.magDeg : r.trueDeg) : null;
  return Math.round(Number.isFinite(deg) ? deg : rhumbCourse(pts[i], pts[i + 1])) % 360;
}
/** Ce que le suivi dit à cet instant, ou null (pas de vol démarré, arrivé, une carte de mission, une route sans deux points, aucune position) :
 *  { next: { id, min, nm, hdg, then, at }, descent: { min, nm } | { now: true } | null, fuelKg, gps } ; gps faux : « d'après le plan » (pas de position réelle). */
export function followState(now = Date.now()) {
  const f = S?.route?.flight;
  if (!f || S.missionId || !isStarted(f) || isArrived(f)) return null;
  const pts = flownPts();
  if (pts.length < 2) return null;
  const st = progressState(),
    cum = MapsRender.distances(pts),
    total = cum[cum.length - 1],
    nm = st.pa ? st.pa.nm : st.planned?.nmFromDep;
  if (!Number.isFinite(nm)) return null;
  const eta = etaOf(f, now, {
    path: pts
  }) || [];
  let i = 1;
  while (i < pts.length - 1 && cum[i] <= nm + .2) i++;
  // la vitesse : le sol réel quand il est donné, sinon celle du plan sur ce tronçon ; sans elles, AUCUN temps (l'ergonome, 14/12 : plus de 250 kt
  // en silence) — la distance et la route seules, la cause dite par la phrase commune de Carburant (sheet_gaps.js, depuis quote.nav.missing)
  const legMin = eta[i] && eta[i - 1] ? (Date.parse(eta[i].at) - Date.parse(eta[i - 1].at)) / 60e3 : 0,
    planGs = legMin > 0 ? (cum[i] - cum[i - 1]) / legMin * 60 : 0,
    gs = +st.actual?.gsKt > 30 ? +st.actual.gsKt : planGs > 30 ? planGs : null,
    dNm = Math.max(0, cum[i] - nm),
    next = {
      id: String(pts[i].id || pts[i].name || '').slice(0, 12),
      nm: dNm,
      min: gs ? dNm / gs * 60 : null,
      hdg: legRoute(pts, i, f.quote?.nav),
      then: i < pts.length - 1 ? String(pts[i + 1].id || pts[i + 1].name || '').slice(0, 12) : '',
      at: eta[i]?.at ? fmtZ(eta[i].at) : ''
    };
  // la descente : le début de descente (TOD) de la coupe, ramené sur la route volée ; passé, « en descente »
  let descent = null;
  const todFt = S.prof?.plan?.tod?.s;
  if (Number.isFinite(todFt) && S.prof.total > 0 && total > 0) {
    const dTod = todFt / S.prof.total * total - nm;
    descent = dTod > 0 ? {
      nm: dTod,
      min: gs ? dTod / gs * 60 : null
    } : {
      now: true,
      ft: Number.isFinite(+st.actual?.altFt) ? +st.actual.altFt : null
    };
  }
  // SOG-0843 L2 : la phase des cartes du vol — le départ jusqu'au sommet de montée (le TOC de la coupe ramené sur la route volée), l'arrivée ensuite ;
  // sans coupe, le départ tant que le prochain point est le premier après le départ
  const tocFt = S.prof?.plan?.toc?.s,
    phase = Number.isFinite(tocFt) && S.prof.total > 0 && total > 0 ? (nm < tocFt / S.prof.total * total ? 'dep' : 'arr') : i <= 1 ? 'dep' :
    'arr';
  return {
    next,
    descent,
    phase,
    // le carburant prévu au point vient du devis (Carburant, updateProgress : bloc − consommé) ; sans devis chiffré, une valeur restée
    // d'avant n'est pas une prévision : « — » (l'ergonome, 14/12, cas D433)
    fuelKg: +f.quote?.block > 0 && Number.isFinite(+f.progress?.fuelRemainingKg) ? Math.round(+f.progress.fuelRemainingKg) : null,
    gps: !!st.actual,
    stale: st.stale,
    // SOG-0843 L1 : d'où se mesurent les aides radio proches — la position réelle, sinon le prochain point
    from: st.actual ? {
      lat: +st.actual.lat,
      lon: +st.actual.lon
    } : {
      lat: +pts[i].lat,
      lon: +pts[i].lon
    }
  };
}
/** Un téléphone (sous 1 000 px) : le suivi part replié sur UNE ligne, et un seul panneau est déplié sous la carte à la fois (SOG-0363) ; sur un grand écran, la colonne est dépliée. */
const phone = () => innerWidth < 1000 && !document.documentElement.classList.contains(
  'f-land'); // en paysage, le suivi est dans la colonne de la feuille : déplié
const mins = m => m < 1 ? '< 1 min' : `${Math.round(m)} min`;
/** La ligne fermée : toujours lisible (la seconde moitié, le contrôle, est la tranche b). */
function lineHtml(s) {
  return `<span class="mp-fl-a">${esc(s.next.min == null ? tt(TX.followLineNm, {
    id: s.next.id,
    d: nmTxt(s.next.nm)
  }) : tt(TX.followLine, {
    id: s.next.id,
    t: mins(s.next.min)
  }))}${s.next.hdg != null ? ` → ${esc(String(s.next.hdg))}°` : ''}</span>`;
}
/** Le suivi ouvert : PROCHAIN POINT, puis le bandeau de trois cases à deux lignes (la maquette). */
function fullHtml(s) {
  const d = s.descent,
    cell = (k, a, b) => `<div><div class="mp-fl-k">${esc(tt(k))}</div><div class="mp-fl-v">${esc(a)}</div><div class="mp-fl-s">${esc(b || '')}</div></div>`;
  const gap = s.next.min == null ? SG.sayRaw('time', S.route?.flight?.quote?.nav?.missing, tt, SG.editLink) : null;
  return `<div class="mp-fl-sec"><div class="mp-fl-k">${esc(tt(TX.followNext))}</div><div class="mp-fl-v">${esc(s.next.min == null ? tt(TX.followPointNm, {
    id: s.next.id,
    d: nmTxt(s.next.nm)
  }) : tt(TX.followPoint, {
    id: s.next.id,
    t: mins(s.next.min),
    d: nmTxt(s.next.nm)
  }))}</div>${gap ? `<div class="mp-fl-s mp-fl-warn" data-follow-gap>${esc(gap.main)} <a class="f-link" href="${esc(gap.link.href)}" ${gap.link.attr}>${esc(gap.link.label)}</a></div>` : ''}${s.next.hdg != null && s.next.then ? `<div class="mp-fl-s">${esc(tt(TX.followThen, {
    h: s.next.hdg,
    id: s.next.then
  }))}</div>` : ''}${atcLines()}</div>
  <div class="mp-fl-band">${cell(TX.followDescent, !d ? '—' : d.now ? tt(TX.followDescending) : d.min == null ? '—' : mins(d.min), !d ? '' : d.now ? (d.ft != null ? level(d.ft) : '') : `${nmTxt(d.nm)} NM`)}${cell(TX.followPlanned, s.next.at || '—', s.fuelKg != null ? `${s.fuelKg} kg` : '')}${cell(TX.followSafety, '—', '')}</div>
  <div class="mp-fl-inst" data-follow-inst hidden></div>
  <section class="mp-fl-grp"><button type="button" class="mp-fl-btn" data-follow-direct>${esc(tt(TX.followDirect))}</button></section>${chartsHtml(s.phase, followRender)}${aidsHtml(s)}`;
}
/** SOG-0381 lot 1 : sous le prochain point, « Dans : ZZEX_APP 120.500 (IVAO) » (encre du thème) puis « Bientôt : … · 2 min » (encre
 *  d'avertissement, en gras), chacune précédée de la pastille du réseau (P3, l'ergonome, 22 déc. 2026) ; rien sans contrôleur tenu autour du vol ni à son altitude. */
function atcLines() {
  const n = S.atcNow;
  return `${n?.inn ? `<div class="mp-fl-s mp-fl-atc" data-atc="in">${atcChip(n.inn.c)}${esc(tt(TX.atcIn, {
    c: atcCall(n.inn.c)
  }))}</div>` : ''}${n?.soon ? `<div class="mp-fl-s mp-fl-atc" data-atc="soon">${atcChip(n.soon.c)}${esc(tt(TX.atcSoon, {
    c: atcCall(n.soon.c),
    t: atcWhen(n.soon)
  }))}</div>` : ''}`;
}
/** SOG-0843 L1 : les aides du suivi { ils, near }, ou null tant que la base n'a pas répondu. La base est lue (aids.js) quand le lieu change d'un dixième de degré, que
 *  l'approche ou la base changent ; le tri des plus proches est refait à chaque dessin, depuis la position du moment. */
function aidsOf(s) {
  const A = S.ctx?.aerodb,
    f = S.route.flight,
    arr = String(f?.route?.arr || '').toUpperCase(),
    kind = AIDS.ilsKindOf(S.procs?.app, proceduresOf(f).arr?.appChart),
    key = `${s.from.lat.toFixed(1)},${s.from.lon.toFixed(1)}|${arr}|${kind ? kind.kind + kind.rwy : ''}|${S.dataEpoch || 0}`;
  if (S.followAids?.key !== key) {
    const me = S;
    S.followAids = {
      key,
      list: null,
      ils: null
    };
    // SOG-0906 : la lecture de Carburant (aids.js aidsAt), une seule fonction pour les deux écrans
    AIDS.aidsAt(s.from, A, arr, kind).then(
      ({
        list,
        ils
      }) => {
        if (S !== me || S.followAids?.key !== key) return;
        S.followAids = {
          key,
          list,
          ils
        };
        followRender();
      }, () => {});
  }
  const a = S.followAids;
  return a.list ? {
    ils: a.ils,
    near: AIDS.nearestOf(s.from, a.list)
  } : null;
}
/** SOG-0843 L1 : le groupe « Aides radio » (la maquette) : une ligne par aide — indicatif ; fréquence et genre ; relèvement et distance (l'ILS : son terrain) ; la
 *  ligne touchée est marquée (aria-pressed). La phrase dit d'où se mesurent les aides ; rien en base : la phrase de Carburant. */
function aidsHtml(s) {
  const a = aidsOf(s),
    pin = S.aidPin || null,
    row = (x, mid, right) => `<li><button type="button" class="mp-fl-aid" data-aid="${esc(x.id)}" data-lat="${x.lat.toFixed(5)}" data-lon="${x.lon.toFixed(5)}" aria-pressed="${pin === x.id}"><b>${esc(x.id)}</b><span><span class="mp-fl-f">${esc(x.freq)}</span> <span class="mp-fl-g">${esc(mid)}</span></span><span class="mp-fl-d">${esc(right)}</span></button></li>`,
    rows = a ? [...(a.ils ? [row(a.ils, `${a.ils.kind} ${a.ils.rwy}`, a.ils.ad)] : []), ...a.near.map(x => row(x, AIDS.kindText(x.kind),
      `${String(x.brg).padStart(3, '0')}° · ${Math.round(x.nm)} NM`))] : [],
    say = a && !rows.length ? tt(TX.followAidsNone) : `${tt(s.gps ? TX.followAidsPos : TX.followAidsNext)} ${tt(TX.followAidsTap)}`;
  return `<section class="mp-fl-grp" data-follow-aids><h3 class="mp-fl-h">${esc(tt(TX.followAids))}</h3><p class="mp-fl-say">${esc(say)}</p>${rows.length ? `<ul class="mp-fl-aids">${rows.join('')}</ul>` : ''}</section>`;
}
/** Une vitesse en nœuds : l'unité de la Carte (les distances en NM, les vents en kt). */
const ktTxt = v => `${Math.round(v).toLocaleString(S.ctx.lang())} kt`;
/** SOG-0843 : la ligne d'instruments du suivi (instruments.js de Carburant) dans sa boîte, réécrite seulement si elle change ; cachée sans relevé.
 *  fix : le relevé (ctx.live.last du cadre, une entrée non fiable : lineHtml lit chaque valeur dans ses bornes). Le couple des deux dernières
 *  positions (la route suivie déduite pour Little Navmap, IVAO et VATSIM) est tenu à chaque relevé, la boîte dessinée ou non. */
function instDraw(fix = S?.ctx?.live?.last) {
  if (!S) return;
  S.followPair = INS.remember(S.followPair, fix);
  const box = S.followEl?.querySelector('[data-follow-inst]');
  if (!box) return;
  const html = INS.lineHtml(fix, {
    tt,
    started: true, // la boîte n'est dessinée que pour un vol démarré (followState)
    pair: S.followPair,
    sourceName: S.ctx.live?.sourceName,
    speedTxt: ktTxt,
    flTxt: level
  });
  if (box.hidden === !!html) box.hidden = !html;
  if (box.dataset.html !== html) {
    box.dataset.html = html;
    box.innerHTML = html;
  }
}
/** SOG-0843 L1 : le point d'une aide mis en évidence sur la carte (null : plus rien) — la mise en évidence d'un point de la route (S.hlPoint, draw.js), avec sa
 *  position quand l'aide n'est pas sur la route (S.hlAt). */
function aidLight(a) {
  S.hlAt = a;
  S.hlPoint = a ? a.id : null;
  schedule();
}
const aidAt = b => ({
  id: b.dataset.aid,
  lat: +b.dataset.lat,
  lon: +b.dataset.lon
});
/** Toucher une aide : son point en évidence et la carte amenée sur lui ; toucher la même : retirée. */
function aidTap(b) {
  const a = aidAt(b);
  if (S.aidPin === a.id) {
    S.aidPin = null;
    aidLight(null);
  } else {
    S.aidPin = a.id;
    aidLight(a);
    if (S.map && Number.isFinite(a.lat) && Number.isFinite(a.lon)) {
      S.userMoved = true; // un geste du pilote : la carte ne revient pas d'elle-même sur le vol
      S.map.easeTo({
        center: [a.lon, a.lat],
        animate: false
      });
    }
  }
  followRender();
}
/** SOG-0756 : POURQUOI le suivi n'a rien à dire d'un vol démarré — la raison, jamais une disparition muette. Les conditions sont celles de followState ;
 *  null quand aucun vol n'est démarré (rien à dire) ou quand le suivi parle. Valeurs fermées : 'mission' (une carte de mission est affichée), 'arrived' (le vol est
 *  arrivé), 'short' (la route a moins de deux points), 'noquote' (ni position, ni devis de Carburant : aucun devis écrit dans le vol), 'position' (le devis est écrit et ne donne aucune position : ni réelle ni prévue). */
export function followWhy() {
  const f = S?.route?.flight;
  if (!f || !isStarted(f) || followState()) return null;
  return S.missionId ? 'mission' : isArrived(f) ? 'arrived' : flownPts().length < 2 ? 'short' : Array.isArray(f.quote?.legs) && f.quote.legs
    .length ? 'position' : 'noquote';
}
/** SOG-0756 : le document du vol du CADRE (relu toutes les 15 s) est la VÉRITÉ, celui de la Carte une copie. Quand le vol relu est démarré, sur le MÊME trajet, et que la copie de la Carte en diffère par
 *  le démarrage ou la phase (non démarrée, ou « arrivée » alors que le vol relu ne l'est pas), la Carte REPREND le vol relu (hors de l'édition de la route : une saisie en cours n'est jamais écrasée) et le suivi
 *  revient sans phrase. « La Carte affiche une autre route » ne se dit que si le TRAJET diffère vraiment : { dep, arr, key } ; la ligne le dit à sa place, sans geste. Relu à l'ouverture et toutes les 15 s ; écrit
 *  seulement s'il change. L'objet du vol de la Carte gardé à travers un await n'est jamais lu après : il est relu. */
export async function followCheck() {
  const me = S;
  if (!me?.ctx?.data) return;
  const stored = await me.ctx.data.get(flightPath()).catch(() => null);
  if (S !== me) return;
  const copy = () => S.route?.raw || S.route?.flight,
    behind = (a, b) => !!a && isStarted(a) && !!b && sameCourse(a, b) && (!isStarted(b) || b.started?.at !== a.started?.at || (isArrived(
      b) && !isArrived(a)));
  if (!S.missionId && !S.edit?.on && behind(stored, copy())) {
    await applyFlight(true); // la Carte reprend le vol du cadre (elle le relit : jamais un objet gardé à travers l'attente)
    if (S !== me) return;
  }
  const shown = copy(),
    short = v => String(v || '?').slice(0, 8),
    other = stored && isStarted(stored) && !S.missionId && shown && !sameCourse(stored, shown) ? {
      dep: short(stored.route?.dep),
      arr: short(stored.route?.arr)
    } : null,
    key = other ? `${other.dep}>${other.arr}` : '';
  if ((S.followOther?.key || '') === key) return followRender();
  S.followOther = other ? {
    ...other,
    key
  } : null;
  followRender();
}
/** Dessine le suivi (écrit seulement s'il change) ; appelé à chaque progression lue et toutes les 15 s (le temps avant le point). */
export function followRender() {
  const el = S?.followEl;
  if (!el || !S.followOn)
    return; // SOG-0874 (D349) : la ligne n'est dessinée qu'avec son écouteur (followStart) : un toucher donné dès sa première image n'est jamais perdu
  const s = followState(),
    open = (S.followOpen ??= !phone()) !== false,
    folded = !!S.followFolded,
    other = S.followOther,
    why = other || s ? '' : followWhy();
  // SOG-0381 : la position réelle du vol dit ce qu'elle sait des périmètres tenus (une note par contrôleur)
  atcEval(s?.gps && S.atc?.list?.length ? progressState().actual : null);
  let html = '';
  // SOG-0756 : la ligne dit pourquoi le suivi n'est pas là (à la place exacte de la ligne fermée, même hauteur, sans geste) ; un vol en cours que la Carte ne montre pas passe avant
  if (other) html = `<p class="mp-fl-line mp-fl-why f-muted" data-why="other" role="status">${esc(tt(TX.followOther, {
    a: other.dep,
    b: other.arr
  }))}</p>`;
  else if (why) html = `<p class="mp-fl-line mp-fl-why f-muted" data-why="${why}" role="status">${esc(tt(TX.followWhy, {
    r: tt(TX.followWhyOf[why])
  }))}</p>`;
  else if (s) html = `<button type="button" class="mp-fl-line" data-follow-toggle aria-expanded="${open && !folded}">${lineHtml(s)}${s.gps ? '' : `<span class="mp-fl-gps">${esc(tt(TX.followPlan))}</span>`}${S.atcNow?.soon && !(open && !folded) ? `<span class="mp-fl-atcs" data-atc="short">${atcChip(S.atcNow.soon.c)}${esc(`${S.atcNow.soon.c.callsign} ${atcWhen(S.atcNow.soon)}`)}</span>` : ''}<span class="mp-fl-ch" aria-hidden="true">${open && !folded ? '▾' : '▴'}</span></button>${open && !folded ? `<div class="mp-fl-full">${fullHtml(s)}</div>` : ''}`;
  // le suivi déplié dit la cause d'un vol sans temps : la tête du plan de navigation ne la répète pas (l'ergonome, 14/12, D433) ; la vue
  // du plan ouverte est redessinée quand cela change (nav_view.js pose S.navRedraw)
  const gap = !other && !why && !!s && open && !folded && s.next.min == null;
  if (S.followGap !== gap) {
    S.followGap = gap;
    if (S.dpanel === 'nav' && S.dkey === 'nav') S.navRedraw?.();
  }
  if (el.hidden === !!html) el.hidden = !html;
  if (S.el.classList.contains('mp-has-follow') !== !!html) S.el.classList.toggle('mp-has-follow', !!html);
  if (el.dataset.html !== html) {
    el.dataset.html = html;
    el.innerHTML = html;
  }
  instDraw(); // SOG-0843 : la ligne d'instruments dans sa boîte (neuve après une réécriture)
  landSync(); // SOG-0843 (paysage) : sa place (la feuille ou la carte) et ce que la feuille montre
  chipFit(); // SOG-0843 lot 4 : la pastille de la carte posée avant les boutons de la carte
}
/** Écoute du geste unique du suivi : replier / déplier ; rend l'arrêt. */
export function followStart() {
  const tick = setInterval(() => {
      followRender();
      followCheck();
    }, 15000),
    click = e => {
      if (e.target.closest('[data-follow-direct]')) { // SOG-0843 L1 : le panneau du direct de Carburant (SOG-0088), son champ prêt
        const q = S.ctx?.query || {};
        location.hash = `#fuel?focus=direct${q.pane === '1' || q.with ? '&with=maps' : ''}`;
        return;
      }
      const aid = e.target.closest('[data-aid]');
      if (aid) return aidTap(aid);
      // SOG-0843 lot 4 : « Superposer » pose la carte (une seule ; une autre la remplace), « Retirer » la retire
      if (retryTap(e, followRender)) return; // « Réessayer » sur la ligne d'une carte (lecture échouée)
      if (dataTap(e)) return; // « Données » sous le niveau Complet : la mise à jour sur place (flight_charts.js)
      if (openTap(e, followRender)) return; // SOG-0903 : le titre d'une carte : le lanceur la garde et l'onglet s'ouvre sur sa copie
      const layB = e.target.closest('[data-lay]');
      if (layB) return layTap(layB.dataset.lay, chartRows(), followRender);
      // SOG-0850 : un sous-pli (Approches, Autres approches…) s'ouvre ou se ferme, gardé (le panneau est redessiné) ; avant le pli qui le contient
      const sub = e.target.closest('[data-sub-tap]');
      if (sub) {
        e.preventDefault();
        return subTap(sub.dataset.subTap, followRender);
      }
      // SOG-0843 L2 : un pli des cartes du vol s'ouvre et ferme les autres (le dessin seul dit lequel est ouvert)
      const fold = e.target.closest('[data-fold-tap]');
      if (fold) {
        e.preventDefault();
        return foldTap(fold.dataset.foldTap, followState()?.phase || 'dep', followRender);
      }
      if (!e.target.closest('[data-follow-toggle]')) return;
      S.followOpen = !(S.followOpen ?? !phone());
      if (S.followOpen && phone() && S.sh && S.sh.pos !==
        'collapsed') { // déplier le suivi replie le volet à sa poignée (un seul panneau déplié, SOG-0363)
        S.sheetBeforeFollow = S.sh.pos;
        S.sh.set('collapsed', true);
      } else if (!S.followOpen && phone() && S.sheetBeforeFollow && S.sh?.pos === 'collapsed') { // replié, le volet reprend sa place
        S.sh.set(S.sheetBeforeFollow, true);
        S.sheetBeforeFollow = null;
      }
      followRender();
    };
  // ouvrir le volet (le profil, un contenu) replie le suivi à sa ligne
  S.onSheetPos = pos => {
    if (phone() && pos !== 'collapsed' && S.followOpen) {
      S.followOpen = false;
      S.sheetBeforeFollow = null;
      followRender();
    }
  };
  // SOG-0843 L1 : à la souris, survoler une aide la met en évidence, en sortir la retire (une aide touchée reste, jusqu'au second toucher)
  const over = e => {
      const b = e.pointerType === 'mouse' && !S.aidPin ? e.target.closest?.('[data-aid]') : null;
      if (b) aidLight(aidAt(b));
    },
    out = e => {
      const b = e.pointerType === 'mouse' && !S.aidPin ? e.target.closest?.('[data-aid]') : null;
      if (b && !b.contains(e.relatedTarget)) aidLight(null);
    };
  const turned = () => requestAnimationFrame(() => S && followRender()); // l'écran tourné : le cadre a posé ou retiré html.f-land
  // SOG-0843 : la ligne d'instruments à chaque relevé (l'abonnement du cadre, coupé au démontage) et toutes les 5 s (l'âge, puis la perte)
  const me = S,
    offFix = S.ctx?.live?.watch?.(f => S === me && instDraw(f)),
    instTick = setInterval(() => S === me && instDraw(), 5e3);
  addEventListener('resize', turned);
  S.followEl?.addEventListener('click', click);
  S.followEl?.addEventListener('pointerover', over);
  S.followEl?.addEventListener('pointerout', out);
  S.followOn = true;
  S.onAtc = () => S === me && followRender(); // SOG-0381 : une lecture des contrôleurs ou d'un périmètre récrit les lignes
  // « La Carte affiche une autre route » est rejugé dès que la Carte pose un vol (data.js applyFlight) : la copie relue au retour d'une autre page (le profil que Carburant vient
  // d'écrire) ne garde pas la phrase, ni la ligne sans son bouton, jusqu'au tour suivant de 15 s (K1881 sous charge, K3709)
  S.onFlight = () => S === me && S.followOther && followCheck();
  followRender();
  followCheck();
  return () => {
    clearInterval(tick);
    clearInterval(instTick);
    if (typeof offFix === 'function') offFix();
    removeEventListener('resize', turned);
    if (S) S.followOn = false, S.onAtc = null, S.onFlight = null;
    S?.followEl?.removeEventListener('click', click);
    S?.followEl?.removeEventListener('pointerover', over);
    S?.followEl?.removeEventListener('pointerout', out);
  };
}
