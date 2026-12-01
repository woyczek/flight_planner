// V3 maps — le suivi du vol (SOG-0304, la maquette validée : modules/maps/maquette/suivi.html ; tranche a) : pendant un vol démarré, jamais SUR la carte — sous elle au téléphone (fermé : UNE ligne,
// tiré : le suivi entier), une colonne de 340 px à droite de la carte dès 1 000 px (elle se rétrécit), repliable en une ligne. Ne lit et n'écrit rien du vol partagé : il lit ce que la Carte sait déjà du
// vol démarré (la position réelle et son âge, progress.phase, les heures prévues du cadre, la route volée, la coupe).
// Tranche a : la ligne fermée (prochain point, temps, cap qui suit), PROCHAIN POINT, et le bandeau de trois cases (DESCENTE, PRÉVU AU POINT, SÉCURITÉ). Le contrôle (cercle de portée, « Contacté », gros
// bouton au sol), la radionav et le lien de la procédure sont les tranches b et c.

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
  etaOf
} from '../../frame/lib/current_flight.js';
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

const FT_NM = 6076.12,
  DEFAULT_GS = 250;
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
  // la vitesse : le sol réel quand il est donné, sinon celle du plan sur ce tronçon, sinon 250 kt
  const legMin = eta[i] && eta[i - 1] ? (Date.parse(eta[i].at) - Date.parse(eta[i - 1].at)) / 60e3 : 0,
    planGs = legMin > 0 ? (cum[i] - cum[i - 1]) / legMin * 60 : 0,
    gs = +st.actual?.gsKt > 30 ? +st.actual.gsKt : planGs > 30 ? planGs : DEFAULT_GS,
    dNm = Math.max(0, cum[i] - nm),
    next = {
      id: String(pts[i].id || pts[i].name || '').slice(0, 12),
      nm: dNm,
      min: dNm / gs * 60,
      hdg: i < pts.length - 1 ? Math.round(MapsRender.trackOf(pts[i], pts[i + 1])) : null,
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
      min: dTod / gs * 60
    } : {
      now: true,
      ft: Number.isFinite(+st.actual?.altFt) ? +st.actual.altFt : null
    };
  }
  return {
    next,
    descent,
    fuelKg: Number.isFinite(+f.progress?.fuelRemainingKg) ? Math.round(+f.progress.fuelRemainingKg) : null,
    gps: !!st.actual,
    stale: st.stale
  };
}
/** Un téléphone (sous 1 000 px) : le suivi part replié sur UNE ligne, et un seul panneau est déplié sous la carte à la fois (SOG-0363) ; sur un grand écran, la colonne est dépliée. */
const phone = () => innerWidth < 1000;
const mins = m => m < 1 ? '< 1 min' : `${Math.round(m)} min`;
/** La ligne fermée : toujours lisible (la seconde moitié, le contrôle, est la tranche b). */
function lineHtml(s) {
  return `<span class="mp-fl-a">${esc(tt(TX.followLine, {
    id: s.next.id,
    t: mins(s.next.min)
  }))}${s.next.hdg != null ? ` → ${esc(String(s.next.hdg))}°` : ''}</span>`;
}
/** Le suivi ouvert : PROCHAIN POINT, puis le bandeau de trois cases à deux lignes (la maquette). */
function fullHtml(s) {
  const d = s.descent,
    cell = (k, a, b) => `<div><div class="mp-fl-k">${esc(tt(k))}</div><div class="mp-fl-v">${esc(a)}</div><div class="mp-fl-s">${esc(b || '')}</div></div>`;
  return `<div class="mp-fl-sec"><div class="mp-fl-k">${esc(tt(TX.followNext))}</div><div class="mp-fl-v">${esc(tt(TX.followPoint, {
    id: s.next.id,
    t: mins(s.next.min),
    d: nmTxt(s.next.nm)
  }))}</div>${s.next.hdg != null && s.next.then ? `<div class="mp-fl-s">${esc(tt(TX.followThen, {
    h: s.next.hdg,
    id: s.next.then
  }))}</div>` : ''}</div>
  <div class="mp-fl-band">${cell(TX.followDescent, !d ? '—' : d.now ? tt(TX.followDescending) : mins(d.min), !d ? '' : d.now ? (d.ft != null ? level(d.ft) : '') : `${nmTxt(d.nm)} NM`)}${cell(TX.followPlanned, s.next.at || '—', s.fuelKg != null ? `${s.fuelKg} kg` : '')}${cell(TX.followSafety, '—', '')}</div>`;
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
  if (!el) return;
  const s = followState(),
    open = (S.followOpen ??= !phone()) !== false,
    folded = !!S.followFolded,
    other = S.followOther,
    why = other || s ? '' : followWhy();
  let html = '';
  // SOG-0756 : la ligne dit pourquoi le suivi n'est pas là (à la place exacte de la ligne fermée, même hauteur, sans geste) ; un vol en cours que la Carte ne montre pas passe avant
  if (other) html = `<p class="mp-fl-line mp-fl-why f-muted" data-why="other" role="status">${esc(tt(TX.followOther, {
    a: other.dep,
    b: other.arr
  }))}</p>`;
  else if (why) html = `<p class="mp-fl-line mp-fl-why f-muted" data-why="${why}" role="status">${esc(tt(TX.followWhy, {
    r: tt(TX.followWhyOf[why])
  }))}</p>`;
  else if (s) html = `<button type="button" class="mp-fl-line" data-follow-toggle aria-expanded="${open && !folded}">${lineHtml(s)}${s.gps ? '' : `<span class="mp-fl-gps">${esc(tt(TX.followPlan))}</span>`}<span class="mp-fl-ch" aria-hidden="true">${open && !folded ? '▾' : '▴'}</span></button>${open && !folded ? `<div class="mp-fl-full">${fullHtml(s)}</div>` : ''}`;
  if (el.hidden === !!html) el.hidden = !html;
  if (S.el.classList.contains('mp-has-follow') !== !!html) S.el.classList.toggle('mp-has-follow', !!html);
  if (el.dataset.html !== html) {
    el.dataset.html = html;
    el.innerHTML = html;
  }
}
/** Écoute du geste unique du suivi : replier / déplier ; rend l'arrêt. */
export function followStart() {
  const tick = setInterval(() => {
      followRender();
      followCheck();
    }, 15000),
    click = e => {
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
  S.followEl?.addEventListener('click', click);
  followRender();
  followCheck();
  return () => {
    clearInterval(tick);
    S?.followEl?.removeEventListener('click', click);
  };
}
