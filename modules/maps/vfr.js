// V3 maps — points de report VFR d'un terrain (modules/maps/SPEC.md § 16) : survol d'un terrain (souris) : aperçu de ses
// points de report et de ses séquences ; toucher : épinglé, son contenu dans la feuille (points, séquences en texte, consignes
// des VAC repliées par page). Les terrains touchés RESTENT dessinés (l'utilisateur, 31 déc. 2026 : « décoller de lfbd, revenir à
// lfbd, et faire un tour à pellegrin ») : un ensemble pour le montage de l'écran (S.vfrKept), la fiche celle du dernier touché ;
// ✕ ou Échap retire CE terrain de l'ensemble. En mode VFR, départ, arrivée et dégagement montrés d'office (dessin seul). Données : aerodb.vrp (base publiée) et aerodb.vfrRoutes (sia/vfr/<OACI>.json, candidats tirés des VAC, marqués
// « à vérifier » ; leur trait est celui du peintre de tracés, lib/trace_paint.js).

import {
  natureOfCode,
  natureText
} from './nature.js';
import {
  hydroJoin
} from './hydro.js'; // SOG-0846 lot 2: the rows of a site of BASULM joined to this field
import {
  tagBoxes,
  segHits
} from './paint_aids.js';
import {
  S,
  esc,
  tt,
  dLon,
  nmTxt,
  vrpOn,
  circOn,
  vfrView,
  circDrawn,
  vfrVrpZoom
} from './state.js';
import {
  unwrapLons
} from '../../frame/lib/geo.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  openData,
  endData
} from './sheet_view.js';
import {
  cardHtml
} from './procs.js';
import {
  adChartsHtml,
  adChartsHeld,
  adWaitLeft
} from './ad_charts.js'; // SOG-0850 : la section « Cartes » de la fiche
import {
  adLabel,
  isCode
} from '../../frame/lib/adnames.js';
import {
  HOME_TX
} from '../../frame/lib/home_field.js'; // la phrase qui existe déjà pour les données d'un pays absentes de ce poste
import {
  covCard,
  covTouchRead,
  covWaiting
} from './coverage.js';
import {
  drawCircuits,
  askTraceLabels,
  reserveTraceArrows,
  traceStrokes,
  drawHandArrows,
  handArrows,
  tipHands,
  vacAutoRead,
  signCuts,
  circuitVerdict,
  circuitLine,
  circuitSlotLine,
  tracesOf,
  foundOf,
  circuitWaiting,
  signHtml
} from './circuits.js';
import {
  doubtSwatch
} from './ac_symbols.js'; // SOG-1030 (b): the legend line « sens non lu »
import {
  paint,
  paintVertex,
  traceSwatch,
  traceInk,
  inkDot
} from './lib/trace_paint.js'; // le trait des séquences : le peintre et sa table, jamais un style écrit ici
import {
  hideTips,
  followTip,
  hoverHtml,
  linger,
  stay
} from './tips.js';
import {
  consultClear
} from './consult.js';

// Survol d'un terrain (souris) : aperçu de ses points de report et de ses séquences ; toucher : épinglé, avec son contenu dans le bloc de données
// (séquences en texte, consignes des VAC repliées par page), jusqu'à ✕, Échap ou un autre terrain ; en mode VFR, départ et
// arrivée épinglés d'office (dessin seul). Données : aerodb.vfrRoutes (sia/vfr/<OACI>.json), candidats tirés des VAC,
// marqués « à vérifier », jamais un itinéraire publié ni un sens de parcours.
// séquences et tracés tirés des VAC (les points de report : MapsRender.vrpColor), couleur de la palette de la Carte
const vfrCol = () => MapsRender.palette(!!S.theme?.dark).vfr;
/** Le délai de la place réservée de la ligne du tour de piste (circSlot), compté depuis qu'elle paraît (la borne d'1 s de la fiche passée) : une lecture qui n'a pas répondu
 *  n'est plus attendue, la place dit son état (LFRS, l'ergonome, 20 déc. 2026 : « passé le délai… Jamais rien » ; un seuil, sa raison écrite ici, comme pour WAIT_MS).
 *  Sa raison : la plus longue réponse relevée des lectures du tour de piste est de 567 ms (LFRS, Optimisation, 19 déc. 2026) ; un lanceur occupé est redemandé par AeroDB
 *  après 250, 500 puis 1 000 ms (chart_pages.js local, 4 essais) : 1,75 s d'attente au plus, plus ses réponses. 4 s, c'est plus du double : au-delà, un lanceur muet, pas
 *  un poste lent. */
const CIRC_SLOT_MS = 4000;
/** Un terrain que seule la liste livrée connaît (sa fiche lue, S.adRecs : `listed` — aucune base de son pays sur ce poste) : la fiche en dit ce que la liste sait (le
 *  code et le nom, en tête) et, pour le reste, la phrase du terrain habituel (« Les données de {pays} ne sont pas encore sur ce poste. », l'ergonome, 24 déc. 2026) ;
 *  '' pour un terrain de la base, ou d'un pays sans nom connu. */
function listedLine(icao) {
  const c = S.adRecs?.get(icao)?.listed ? S.ctx.aerodb?.reference?.preview?.(icao)?.name : null;
  return Array.isArray(c) ? `<p data-ad-listed>${esc(tt(HOME_TX.notYet, { c: tt(c) }))}</p>` : '';
}
/** Le rayon d'un toucher sur un terrain : 22 px, une zone de 44 px de large (une cible de doigt), à tout zoom (SOG-0310). */
export const TAP_R = 22;
/** Terrain dessiné sous (x, y), à 22 px près (une cible de doigt) ; null sinon. */
export function adAt(x, y) {
  let best = null,
    bd = TAP_R;
  // TOUT terrain dessiné est prenable (le relais, 16 déc. 2026), une hélistation sans indicateur OACI comprise : son code est celui de sa fiche (MapsRender.adCode)
  for (const h of S.adHits || []) {
    const d = Math.hypot(h.x - x, h.y - y),
      k = MapsRender.adCode(h.a);
    if (d <= bd && k) {
      bd = d;
      best = h.a.icao === k ? h.a : {
        ...h.a,
        icao: k
      };
    }
  }
  return best;
}
/** Position à l'écran (vue de la carte) d'un point (lat, lon), sur la copie du monde la plus proche du centre ; null sans carte. */
function viewPt(lat, lon) {
  if (!S.map || !Number.isFinite(+lat) || !Number.isFinite(+lon)) return null;
  const ro = 360 * Math.round((S.map.getCenter().lng - +lon) / 360);
  return S.map.project([+lon + ro, +lat]);
}
/** Le départ et l'arrivée du vol touchés en (x, y), à TAP_R près : { icao, lat, lon, name } du plus proche ; null sinon. Ils passent avant tout autre objet sous
 *  le doigt (SOG-0310 : « toucher le terrain » ne doit pas demander un doigt précis), qu'ils soient dessinés comme terrains ou seulement comme extrémités de la route. */
export function endAt(x, y) {
  const r = S.route?.flight?.route,
    pts = S.route?.points || [];
  let best = null,
    bd = TAP_R;
  for (const id of new Set([r?.dep || pts[0]?.id, r?.arr || pts.at(-1)?.id].map(k => String(k || '').toUpperCase()).filter(k =>
      isCode(k)))) { // un code de terrain, celui d'une hélistation du SIA compris (SOG-0465 : la forme CODE d'adnames.js)
    const at = adPos(id),
      p = at && viewPt(at.lat, at.lon),
      d = p ? Math.hypot(p.x - x, p.y - y) : Infinity;
    if (d <= bd) {
      bd = d;
      best = {
        icao: id,
        ...at
      };
    }
  }
  return best;
}
/** Le terrain dont l'emprise est touchée en (x, y) : le cadre de ses seuils de piste et, quand son sol est dessiné, de ses voies et de ses postes, élargi de TAP_R ;
 *  au zoom du sol, toucher n'importe où dans le terrain ouvre sa fiche (SOG-0310), les traits du sol touchés gardant leur ligne dans le panneau. Le plus petit cadre
 *  si plusieurs ; { icao, lat, lon, name } ou null. */
export function fieldAt(x, y) {
  if (!S.map || !(S.runways instanceof Map)) return null;
  let best = null,
    ba = Infinity;
  for (const [icao, list] of S.runways) {
    const pts = (list || []).map(r => viewPt(r?.lat, r?.lon)).filter(Boolean);
    if (S.ground?.icao === icao)
      for (const h of S.ground.hits || []) pts.push(...(h.pts || [h]).filter(q => Number.isFinite(q?.x) && Number.isFinite(q?.y)));
    if (!pts.length) continue;
    const x0 = Math.min(...pts.map(q => q.x)) - TAP_R,
      x1 = Math.max(...pts.map(q => q.x)) + TAP_R,
      y0 = Math.min(...pts.map(q => q.y)) - TAP_R,
      y1 = Math.max(...pts.map(q => q.y)) + TAP_R;
    if (x < x0 || x > x1 || y < y0 || y > y1 || (x1 - x0) * (y1 - y0) >= ba) continue;
    const at = adPos(icao) || {
      lat: list.reduce((s, r) => s + +r.lat, 0) / list.length,
      lon: list.reduce((s, r) => s + +r.lon, 0) / list.length,
      name: ''
    };
    ba = (x1 - x0) * (y1 - y0);
    best = {
      icao,
      ...at
    };
  }
  return best;
}
/** Point de report sous (x, y), à 22 px près, plus proche qu'un terrain : { ad (le terrain à épingler, ou null), code,
 *  name, id } ; null sinon. Points surlignés d'un terrain (leur terrain est connu), puis ceux de la couche des VRP (le
 *  terrain de leur préfixe, « BD- » pour LFBD, à 30 NM au plus, sinon le plus proche à 5 NM). */
function vrpAt(x, y) {
  const d = h => Math.hypot(h.x - x, h.y - y),
    a = adAt(x, y),
    // le point du terrain pris par adAt : par son code (adAt rend une copie de la fiche d'une hélistation, l'identifiant de liste en icao)
    da = a ? d((S.adHits || []).find(h => MapsRender.adCode(h.a) === a.icao)) : Infinity,
    hl = (S.vfrHits || []).filter(h => d(h) <= 22).sort((p, q) => d(p) - d(q))[0],
    ly = (S.vrpHits || []).filter(h => d(h) <= 22).sort((p, q) => d(p) - d(q))[0],
    best = [hl && [d(hl), hl], ly && [d(ly), ly]].filter(Boolean).sort((p, q) => p[0] - q[0])[0];
  if (!best || best[0] >= da) return null;
  const h = best[1];
  if (h.icao) return {
    ad: h.icao,
    id: h.p.id,
    code: h.p.code,
    name: h.p.name
  };
  const v = h.v,
    nm = (p, q) => Math.hypot(+p.lat - +q.lat, dLon(+p.lon, +q.lon) * Math.cos(+p.lat * Math.PI / 180)) * 60,
    ads = [...(S.adHits || []).map(x => x.a), ...(S.data?.data?.aerodromes || [])].filter(x => /^[A-Z]{4}$/.test(x?.icao || '')),
    pre = String(v.id).split('-')[0],
    own = ads.filter(x => x.icao.slice(2) === pre && nm(x, v) <= 30).sort((p, q) => nm(p, v) - nm(q, v))[0],
    near = ads.filter(x => nm(x, v) <= 5).sort((p, q) => nm(p, v) - nm(q, v))[0],
    ad = own || near;
  return {
    ad: ad?.icao || null,
    adRec: ad || null,
    id: v.id,
    code: String(v.id).startsWith(`${pre}-`) ? String(v.id).slice(pre.length + 1).replace(/^H-/, '') : v.id,
    name: v.name || ''
  };
}
/** Toucher d'un point de report : son terrain épinglé (le point en tête de sa liste), ou, sans terrain, l'infobulle du
 *  point seul. Vrai si traité. */
export function vrpTap(x, y) {
  const t = vrpAt(x, y);
  if (!t) return false;
  const a = t.adRec || (S.adHits || []).find(h => h.a.icao === t.ad)?.a || (S.data?.data?.aerodromes || []).find(x => x.icao === t.ad) || (
    t.ad ? {
      icao: t.ad,
      ...adPos(t.ad)
    } : null);
  if (!a || !Number.isFinite(+a.lat)) {
    stay('map');
    followTip(S.tipEl, S.box, x, y, hoverHtml([t.code, t.name].filter(Boolean).join(' '), ''));
    linger('map');
    return true;
  }
  pinAd(a, t.id, true);
  return true;
}
/** Position d'un terrain : celle de la carte (terrains dessinés, données lues), sinon celle des points de la route. */
function adPos(icao) {
  const a = (S.adHits || []).find(h => MapsRender.adCode(h.a) === icao)?.a || (S.data?.data?.aerodromes || []).find(x => MapsRender.adCode(
    x) === icao) || (S.route
    ?.points || []).find(p => p.id === icao);
  return a && Number.isFinite(+a.lat) && Number.isFinite(+a.lon) ? {
    lat: +a.lat,
    lon: +a.lon,
    name: a.name || ''
  } : null;
}
/** Points de report de la base publiée pour un terrain (aerodb.vrp) : ceux dont l'identifiant porte son préfixe
 *  (« MN- » pour LFMN), à 30 NM au plus ; à défaut, ceux à moins de 15 NM. Lus une fois par terrain ; [{ id, code, name,
 *  lat, lon }] ; undefined pendant la lecture. */
function baseVrpOf(icao) {
  const m = S.vrpBase ||= new Map();
  if (m.has(icao)) return m.get(icao);
  const at = adPos(icao);
  if (!at) return [];
  m.set(icao, undefined);
  Promise.resolve(S.ctx.aerodb?.vrp?.({
    lat: at.lat,
    lon: at.lon,
    radiusNm: 30
  })).then(list => {
    if (!S) return;
    const pre = `${icao.slice(2)}-`,
      nm = v => Math.hypot(+v.lat - at.lat, dLon(+v.lon, at.lon) * Math.cos(at.lat * Math.PI / 180)) * 60,
      all = MapsRender.dedupeVrp((list || []).filter(v => v?.id)),
      own = all.filter(v => v.id.startsWith(pre)),
      rows = (own.length ? own : all.filter(v => nm(v) <= 15)).map(v => ({
        id: v.id,
        // code tel que l'écrit la VAC : « HE » pour MN-H-HE (la couleur dit l'hélicoptère)
        code: (v.id.startsWith(pre) ? v.id.slice(pre.length) : MapsRender.vrpCode(v.id)).replace(/^H-/, ''),
        name: v.name || '',
        lat: +v.lat,
        lon: +v.lon
      })).sort((x, y) => x.code.localeCompare(y.code));
    m.set(icao, rows);
    schedule();
    if (S.vfrPin === icao && S.vfrCard) pinView(icao);
  }, () => S && m.set(icao, []));
  return undefined;
}
/** Compilation VAC d'un terrain (aerodb.vfrRoutes ; lue une fois par terrain ; null sans import) ; redessin à l'arrivée. */
function vfrOf(icao) {
  const m = S.vfr ||= new Map();
  if (!m.has(icao)) {
    m.set(icao, undefined);
    Promise.resolve(S.ctx.aerodb?.vfrRoutes?.(icao)).then(v => {
      if (!S) return;
      m.set(icao, v || null);
      schedule();
      if (S.vfrPin === icao && S.vfrCard) pinView(icao);
    }, () => S && m.set(icao, null));
  }
  return m.get(icao);
}
/** Séquences d'un terrain, une fois chacune (même suite, même page : tableau bilingue, plusieurs pistes). */
const seqsOf = v => [...new Map((v?.routes || []).map(r => [`${r.key || ''}|${r.codes.join('-')}|${pagesOf(r).join(',')}`, r])).values()];
/** Pages de la VAC d'une séquence (format 2 : pages ; format 1 : page). */
const pagesOf = r => Array.isArray(r.pages) ? r.pages : r.page ? [r.page] : [];
/** Points de report de la compilation (sans le point de référence du terrain ni les sommets de tracé de l'analyse). */
const reportOf = v => (v?.points || []).filter(p => !p.role || p.role === 'reporting_point');
/** SOG-0889 (a), l'ergonome (10/12) : l'avertissement et l'étiquette parlent de CE QUI EST DESSINÉ. 'extracted' : un élément extrait est montré (séquence, point ou sommet de la compilation VAC, son état, ses notes,
 *  ou le tour du fichier d'extraction) : la phrase entière et « VAC, à vérifier », même à côté d'un tracé relu (le plus prudent l'emporte) ; 'read' : seuls des tracés relus sont montrés : « La carte VAC fait foi. »
 *  et « VAC, relu » ; 'found' (SOG-0957, l'ergonome, 18 déc. 2026) : le seul élément à vérifier, ce sont des tracés TROUVÉS par le lecteur (vacFound) : la fiche dit
 *  « Tracés extraits de la carte VAC, à vérifier : la carte VAC fait foi. » (vfrLabelFound) et la carte « VFR, à vérifier » ; '' : rien d'extrait ni de relu (ou la
 *  compilation pas encore lue) : ni l'une ni l'autre. */
function vacTone(icao, v, map = false) {
  if (v === undefined) return ''; // la compilation n'est pas encore lue : on ne dit rien plutôt qu'« relu » un instant, puis « à vérifier »
  // map : l'étiquette de la CARTE, sur ce que la carte dessine (SOG-0946, l'ergonome, 18/12) — points et séquences selon la case « Points de report VFR »,
  // tours de piste et mains selon « Tours de piste VFR », là où les points de report le sont (l'ergonome, 20 déc. 2026) ; rien de dessiné, rien à dire. La fiche, elle,
  // liste tout : sa ligne garde la règle entière
  const pts = !map || vrpOn(),
    circ = !map || circDrawn(); // « Tours de piste VFR » éteinte : l'étiquette ne parle plus des tours ni des mains
  if (!pts && !circ) return '';
  // SOG-0855 (l'ergonome, 14 déc. 2026) : UNE règle sur TOUS les éléments VFR dessinés du terrain (points, séquences, tracés, mains) — au moins un élément automatique non validé :
  // « à vérifier » ; sinon tous relus par un humain : « relu » ; sinon (des mains d'une époque validée du lecteur, seules ou avec du relu) : rien. Les mains dessinées sont celles de
  // la VAC lue qu'aucun tracé relu ne couvre (V.vac, comme les flèches) ; une époque validée dit que le lecteur est fiable, pas qu'un humain a relu ce terrain.
  const A = v?.analysis || {},
    read = tracesOf(icao).filter(t => t.kind === 'report_route' || t.kind === 'helicopter_route' ? pts : circ).length > 0,
    V = circuitVerdict(icao, true),
    hands = circ && V.vac.some(w => w.verdict !== 'unread');
  // les tracés trouvés passent avant le fichier d'extraction (circuitVerdict : un seul dessin par terrain) : le XML n'est à vérifier que s'il est dessiné
  // SOG-0960 (l'ergonome, 18 déc. 2026) : un tracé trouvé d'une page jugée bonne compte comme relu ; un seul non jugé montré, et c'est « à vérifier »
  const fo = read ? [] : foundOf(icao).filter(t => t.phase || t.nature !== 'circuit' ? pts :
      circ), // la case du tracé (circuits.js foundShown)
    found = fo.some(t => !t.good),
    foundGood = fo.length > 0 && !found;
  // la fiche (l'ergonome, 18 déc. 2026) : sa phrase entière (vfrLabel) dit « ce n'est pas l'itinéraire publié » — seulement quand elle LISTE quelque chose d'extrait dans
  // sa section (points, séquences, l'état et les notes de l'analyse) ; les mains et le tour de piste ont leur ligne (« tracé extrait », « lecture en cours, à vérifier ») et ne la déclenchent pas. La Carte garde la règle entière
  const listed = v && (pts && (seqsOf(v).length || reportOf(v).length || (v.points || []).some(p => p.role === 'intermediate_waypoint')) ||
      TX
      .vfrStatus[A.status] || A.notes?.length || v.notes?.length
    ), // l'état et les notes de l'analyse sont listés aussi, sous « Points de report VFR »
    // l'ergonome, 18 déc. 2026 (K2005c, K2010) : le tour du fichier d'extraction est un SCHÉMA (« Tour de piste schématique : forme non publiée », sa ligne de
    // Couches) — aucun verdict à donner dans Maintenance, donc rien « à vérifier » : seul dessiné, il ne pose aucune étiquette
    other = hands && !V.validated;
  if (listed || map && other) return 'extracted'; // un élément à vérifier : la VAC lue non validée en est un (sur la Carte)
  if (found) return 'found'; // seuls des tracés trouvés sont à vérifier : leur phrase à eux (SOG-0957)
  return (read || foundGood) && !hands ? 'read' : '';
}
/** La phrase de la fiche pour un ton de vacTone (SOG-0889 (a), SOG-0957). */
function toneLabel(t) {
  return t === 'read' ? TX.vfrLabelRead : t === 'found' ? TX.vfrLabelFound : TX.vfrLabel;
}
/** Points de report d'un terrain à montrer, une ligne par code (sans casse ni espaces) : ceux de la base, puis ceux des
 *  VAC qui n'y sont pas ; chacun avec ses restrictions lues dans les VAC. [{ id, code, name, lat, lon, restrictions,
 *  vacNm }]. « Bug LFQN. Points de report VFR doublonnés » (25 octobre 2026) : la base SIA publiait chaque point deux fois
 *  (« QT-N » décrit, « N » nu : dedupeVrp, à la lecture de la base) et rien ne rapprochait un point des VAC dont le code
 *  est le même mais la position un peu différente.
 *  Ordre de préférence quand une source double l'autre : la description la plus riche (celle qui n'est pas égale au code :
 *  la base ; les VAC n'en ont pas), la position de la base SIA (publiée) sur celle des VAC (lue sur une carte, à vérifier),
 *  l'identifiant préfixé de la base (couleur avion / hélicoptère). Si la position des VAC en diffère de plus de 0,5 NM,
 *  la ligne le dit (vacNm), sans seconde ligne ni seconde étiquette sur la carte. */
function reportPoints(icao) {
  const base = baseVrpOf(icao) || [],
    vac = reportOf(vfrOf(icao)),
    ids = new Set(base.map(b => b.id)),
    nm = (a, b) => Math.hypot(+a.lat - +b.lat, dLon(+a.lon, +b.lon) * Math.cos(+a.lat * Math.PI / 180)) * 60,
    key = MapsRender.vrpNorm,
    // points des VAC d'un même code : une fois (le fichier peut porter la table des points et les étiquettes de la carte),
    // les restrictions réunies, le point rapproché de la base (vrp) de préférence
    byCode = new Map();
  for (const p of vac) {
    const k = key(p.code),
      q = byCode.get(k);
    if (!q) byCode.set(k, {
      ...p,
      restrictions: [...(p.restrictions || [])]
    });
    else {
      for (const r of p.restrictions || [])
        if (!q.restrictions.includes(r)) q.restrictions.push(r);
      if (!q.vrp && p.vrp) q.vrp = p.vrp;
    }
  }
  // VRP de la base d'un point VAC : son identifiant rapproché à l'import ; sinon celui de même code, le plus proche, à 5 NM
  // au plus (la VAC et la base placent le point à quelques centaines de mètres l'un de l'autre, et le préfixe de la base
  // n'est pas toujours celui du terrain : LFQN → « QT-N ») ; sinon le plus proche à 0,6 NM au plus, un code écrit autrement
  // (une compilation importée avant le rapprochement des points hélicoptères)
  const near = (p, f, max) => base.filter(f).map(b => [b, nm(b, p)]).filter(([, d]) => d <= max).sort((a, b) => a[1] - b[1])[0]?.[0],
    twin = p => (p.vrp && ids.has(p.vrp) ? base.find(b => b.id === p.vrp) : null) || near(p, b => key(b.code) === key(p.code), 5) || (!p
      .sources?.length ? near(p, () => true, .6) : null),
    byId = new Map(),
    extra = [];
  for (const p of byCode.values()) {
    const t = twin(p);
    if (t && !byId.has(t.id)) byId.set(t.id, p);
    else if (!t || p.sources?.length) extra.push(p);
  }
  return [...base.map(b => {
    const p = byId.get(b.id),
      d = p ? nm(b, p) : 0;
    return {
      ...b,
      // un nom égal au code n'est pas une description
      name: key(b.name) === key(b.code) ? '' : b.name,
      vacCode: p?.code || '',
      sources: p?.sources || [],
      chartKinds: p?.chartKinds || [],
      sha256: p?.sha256,
      page: p?.page,
      restrictions: p?.restrictions || [],
      vacNm: d > .5 ? Math.round(d * 10) / 10 : 0
    };
  }), ...extra.map(p => ({
    id: p.vrp || `${icao.slice(2)}-${p.code}`,
    sources: p.sources || [],
    chartKinds: p.chartKinds || [],
    sha256: p.sha256,
    page: p.page,
    code: p.code,
    name: '',
    lat: +p.lat,
    lon: +p.lon,
    restrictions: p.restrictions,
    vacNm: 0
  }))];
}
/** Ligne d'état d'un terrain : ses points de report, et les séquences VAC (ou « non importées »). */
function adCounts(icao) {
  const v = vfrOf(icao),
    n = reportPoints(icao).length;
  return [tt(TX.vfrBaseCount, {
    n
  }), v ? tt(TX.vfrSeqCount, {
    r: seqsOf(v).length
  }) : v === null ? tt(TX.vfrNoVac) : ''].filter(Boolean).join(' · ');
}
/** Aperçu au survol (un terrain, ou null) ; redessin seulement s'il change. */
export function previewAd(icao) {
  if ((S.vfrPreview || null) === icao) return;
  S.vfrPreview = icao;
  if (icao) {
    vfrOf(icao);
    baseVrpOf(icao);
  }
  schedule();
}
/** Infobulle de survol d'un terrain : son code, son nom, ses points de report et ses séquences VAC. */
export function adHover(a, x, y) {
  stay('map');
  followTip(S.tipEl, S.box, x, y, hoverHtml([a.icao, a.name].filter(Boolean).join(' '), tt(TX.vfrHover, {
    c: adCounts(a.icao)
  })));
}
/** Terrain épinglé (toucher) : surbrillance gardée et son contenu dans le bloc de données. `touch`: the pilot touched or clicked THIS aerodrome (not a
 *  card coming back): its VAC is read now when it is on the workstation and not read (vacAutoRead). */
export function pinAd(a, focus = null, touch = false) {
  hideTips();
  if (S.consult && S.consult.icao !== a.icao)
    consultClear(); // la procédure consultée vit avec la fiche de SON terrain : un autre épinglé la retire
  S.vfrPin = a.icao;
  keepAd(a.icao); // il reste dessiné quand un autre terrain est touché (l'ensemble de l'écran)
  S.circSlot = null; // un geste : la place réservée de la ligne du tour de piste (un poste lent) ne vaut plus, ni son délai
  S.circLate = null;
  clearTimeout(S.circSlotT);
  S.vfrCard = {
    name: a.name || '',
    lat: +a.lat,
    lon: +a.lon,
    focus, // identifiant du point de report touché : en tête de la liste, en gras
    // la nature d'AeroDB portée par ce qui l'ouvre (le terrain dessiné, la proposition de la recherche)
    nature: S.ctx.aerodb?.natureOf?.(a) || null
  };
  vfrOf(a.icao);
  baseVrpOf(a.icao);
  if (touch) vacAutoRead(a.icao), covTouchRead(a.icao); // B2 (b) : un geste — la VAC détenue lue, les procédures lisibles à la demande lues
  pinView(a.icao);
  schedule();
}
/** The set of the aerodromes touched on this screen (S.vfrKept), bounded: KEPT_ADS, the oldest touched leaves when one more comes (a bounded store evicts, it
 *  never refuses; the ergonomist, 31 Dec 2026). Touching one again makes it the newest. « Nouveau vol » does not empty it. */
export const KEPT_ADS = 8;

function keepAd(icao) {
  const k = S.vfrKept ||= new Set();
  k.delete(icao);
  k.add(icao);
  while (k.size > KEPT_ADS) k.delete(k.values().next().value);
}
/** Terrain épinglé : la carte se rapproche de ses points de report s'ils sont serrés à l'écran (moins de 160 px ; c'est
 *  le geste de l'utilisateur, la caméra reste ensuite la sienne), et son contenu s'ouvre dans le bloc de données
 *  (« … » tant que la base ou la compilation sont en lecture). */
function pinView(icao) {
  const c = S.vfrCard;
  if (!c) return;
  if (S.vfrZoomed === icao || !vrpOn() || baseVrpOf(icao) === undefined || vfrOf(icao) === undefined || !S.map) return showAdCard(
    icao); // la case décochée : pas de cadrage sur des points que la carte ne dessine pas (SOG-0946)
  S.vfrZoomed = icao; // une seule fois par épinglage
  // un terrain près de la ligne de changement de date : points d'un seul tenant, sur la copie du monde de la vue
  const un = unwrapLons([...reportPoints(icao), ...(vfrOf(icao)?.points || []).filter(p => p.role === 'intermediate_waypoint'), c].filter(
      p => Number.isFinite(+p.lat) && Number.isFinite(+p.lon))),
    ro = un.length ? 360 * Math.round((S.map.getCenter().lng - un[0].lon) / 360) : 0,
    pts = ro ? un.map(p => ({
      ...p,
      lon: +p.lon + ro
    })) : un;
  if (pts.length < 2) return showAdCard(icao);
  const px = pts.map(p => S.map.project([+p.lon, +p.lat])),
    span = Math.max(Math.max(...px.map(q => q.x)) - Math.min(...px.map(q => q.x)), Math.max(...px.map(q => q.y)) - Math.min(...px.map(q =>
      q.y)));
  if (span >= 160) return showAdCard(icao);
  // le contenu du terrain est dans le bloc de données, sous la carte : le cadrage prend toute la carte (sous les boutons du
  // haut, à droite des modes et des couches)
  showAdCard(icao);
  S.map.fitBounds([
    [Math.min(...pts.map(p => +p.lon)), Math.min(...pts.map(p => +p.lat))],
    [Math.max(...pts.map(p => +p.lon)), Math.max(...pts.map(p => +p.lat))]
  ], {
    padding: {
      top: 56,
      bottom: 40,
      left: 64,
      right: 40
    },
    maxZoom: 11,
    duration: 500
  });
}

/** Contenu du terrain épinglé refait (une réponse arrivée : couverture des procédures, textes de ses raisons) — s'il est encore celui de la feuille : un
 *  autre contenu ouvert par-dessus (« Sol », la fiche d'un espace) reste, une réponse tardive ne le reprend jamais (D374 : le tour de piste, 836267bf9d,
 *  relisait la fiche après le toucher de « Sol » ; une fois sur trois, le panneau du sol était remplacé par la fiche). */
export function refreshAdCard() {
  if (S?.vfrPin && S.vfrCard && S.dkey === `ad:${S.vfrPin}`) pinView(S.vfrPin);
}
/** Terrain relâché (la surbrillance s'arrête) ; le bloc de données n'est pas touché. */
export function releaseAd() {
  // la fiche d'une hélistation sans code (ad_bare.js) : son bloc d'AeroDB est défait (il n'écrit plus, ne répond plus)
  if (S.bareBlk) S.bareBlk.dispose?.(), S.bareBlk = null;
  if (!S.vfrPin) return;
  consultClear(); // désépingler ou fermer la fiche retire la procédure consultée (l'ergonome, 15/12)
  S.vfrPin = null;
  S.vfrCard = null;
  S.adChartsUp = null;
  S.vfrZoomed = null;
  schedule();
}
/** Contenu du terrain fermé (✕, Échap) : le terrain est relâché, il quitte l'ensemble des terrains touchés (les autres restent), et le profil vertical
 *  revient. Un autre contenu ouvert par-dessus (releaseAd seul) le laisse dans l'ensemble. */
export function unpinAd() {
  const k = S.vfrPin;
  endData('ad');
  releaseAd();
  if (k && S.vfrKept?.delete(k)) schedule();
}
/** Contenu d'un terrain épinglé, dans le bloc de données (à la place du profil vertical) : ses points de report (base
 *  publiée, couleur avion ou hélicoptère, nom long), puis, si la compilation VAC est importée, l'analyse, les séquences,
 *  les points restreints, les sommets manuels et les consignes repliées par page ; sinon « séquences VAC : non
 *  importées ». */
function showAdCard(icao) {
  const v = vfrOf(icao),
    base = baseVrpOf(icao),
    c = S.vfrCard;
  if (!c) return;
  // en-tête (SOG-0850, l'ergonome, 09/12) : « LFBD · Bordeaux-Mérignac », le code seul sans nom (la règle du nom partagée, adLabel) ; « Points de
  // report VFR » devient un intertitre du contenu VFR (la fiche porte aussi les procédures et les cartes)
  const name = adLabel({
      icao,
      name: c.name
    }),
    // « XXFE · fermé · Nom » : la nature juste après le code, avant le nom (la ligne trop longue se coupe par la fin, fitTitle)
    nat = natureText(natureOfCode(icao)), // toute nature d'AeroDB, une seule règle (nature.js)
    head = nat ? tt(TX.adCardTitle, {
      ad: icao,
      n: nat
    }) : icao,
    title = name ? tt(TX.adCardTitle, {
      ad: head,
      n: name
    }) : head,
    label = title,
    page = p => p ? ` <span class="f-muted">(${esc(tt(TX.vfrPage, { p }))})</span>` : '',
    pts = (l => c.focus ? [...l.filter(p => p.id === c.focus), ...l.filter(p => p.id !== c.focus)] : l)(reportPoints(icao)),
    heli = pts.some(p => MapsRender.vrpRotary(p.id)),
    // a point read on the helicopter chart ALONE (chartKinds of the compilation: only VACH) says so after its name (the ergonomist, 29 Dec 2026: « HA (hélicoptères) »)
    heliOnly = p => Array.isArray(p.chartKinds) && p.chartKinds.length > 0 && p.chartKinds.every(k => k === 'VACH'),
    dot = p => `<i class="mp-vfr-dot" style="background:${MapsRender.vrpColor(p.id)}"></i>`;
  let body = '';
  if (base === undefined || v === undefined) body = '<p class="f-muted">…</p>';
  else {
    body = pts.length ? `<div><b>${esc(tt(TX.vfrPoints, { n: pts.length }))}</b>${heli ? ` <span class="f-muted">${esc(tt(TX.vfrLegend))}</span>` : ''}</div><ul class="mp-vfr-pts">${pts.map(p => `<li${p.id === c.focus ? ' class="mp-vfr-focus"' : ''}>${dot(p)}<span class="mp-vfr-pn"><b style="color:${MapsRender.vrpColor(p.id)}">${esc(p.code)}</b> ${esc(p.name)}${heliOnly(p) ? ` <span class="f-muted">(${esc(tt(TX.lgVfr.inks.rotary))})</span>` : ''}${p.vacNm ? ` <span class="f-muted">(${esc(tt(TX.vfrVacOff, { n: nmTxt(p.vacNm) }))})</span>` : ''}${p.restrictions.length ? ` <span class="mp-vfr-warn">(${esc(p.restrictions.join(' ; '))})</span>` : ''}</span></li>`).join('')}</ul>` : `<p class="f-muted">${esc(tt(TX.vfrNone))}</p>`;
    // SOG-0957 (l'ergonome, 18 déc. 2026) : sans compilation, la phrase de la VAC suit aussi ce qui est extrait (tracés trouvés, mains lues, XML) : « à vérifier », pas seulement « relu »
    if (!v) body += `<p class="f-muted">${esc(tt(TX.vfrNoVac))}</p>${(t => t ? `<p class="mp-vfr-warn">${esc(tt(toneLabel(t)))}</p>` : '')(vacTone(icao, v))}`;
    else {
      const pages = ps => ps.length > 1 ? ` <span class="f-muted">(${esc(tt(TX.vfrPages, { p: ps.join(', ') }))})</span>` : page(ps[0]),
        seqs = seqsOf(v),
        part = seqs.some(r => r.fragment),
        A = v.analysis || {},
        st = TX.vfrStatus[A.status],
        // conditions lues par l'analyse : altitude par défaut, visibilité minimale ; le reste est dans les consignes
        cond = r => {
          const k = r.conditions || {},
            a = k.defaultAltitude,
            vis = Array.isArray(k.minVisibilityMByLeg) ? Math.max(...k.minVisibilityMByLeg.filter(Number.isFinite)) : null;
          return [r.runways?.length ? tt(TX.vfrRunways, {
            r: r.runways.join(', ')
          }) : '', a?.value ? tt(TX.vfrAlt, {
            a: `${a.value} ${a.unit || 'ft'} ${a.reference || ''}`.trim()
          }) : '', Number.isFinite(vis) && vis > 0 ? tt(TX.vfrVis, {
            v: vis
          }) : '', r.direction === 'forward' ? tt(TX.vfrOneWay) : ''].filter(Boolean).join(' · ');
        },
        item = r => {
          const k = cond(r);
          return `<li>${r.key ? `<b>${esc(r.key)}</b> : ` : ''}${esc(r.codes.join(' – '))}${pages(pagesOf(r))}${k ? `<br><span>${esc(k)}</span>` : ''}${r.omission ? `<br><span class="f-muted">${esc(r.omission)}</span>` : ''}</li>`;
        },
        manual = (v.points || []).filter(p => p.role === 'intermediate_waypoint'),
        accs = manual.map(p => p.accuracyM).filter(Number.isFinite),
        man = manual.length ? `<p class="f-muted">${esc(accs.length === manual.length ? tt(TX.vfrAccuracy, { n: manual.length, m: Math.max(...accs) }) : tt(TX.vfrManual, { n: manual.length }))}</p>` : '';
      const tone = vacTone(icao, v);
      body += `${tone ? `<p class="mp-vfr-warn">${esc(tt(toneLabel(tone)))}</p>` : ''}${st ? `<p><b>${esc(tt(st, { s: tt(TX.vfrScope[A.scope] || TX.vfrScope.partial) }))}</b></p>` : ''}${A.notes?.length ? `<ul class="mp-vfr-seq">${A.notes.map(n => `<li>${esc(n)}</li>`).join('')}</ul>` : ''}${seqs.length ? `<div><b>${esc(tt(TX.vfrSeqCount, { r: seqs.length }))}</b>${part ? ` <span class="f-muted">${esc(tt(TX.vfrPart))}</span>` : ''}</div><ul class="mp-vfr-seq">${seqs.map(item).join('')}</ul>` : ''}${man}${v.notes?.length ? `<div><b>${esc(tt(TX.vfrNotes))}</b></div>${v.notes.map(n => `<details class="mp-vfr-note"><summary>${esc(n.title || tt(TX.vfrPage, { p: n.page }))}${page(n.page)}</summary><div>${esc(n.text)}</div></details>`).join('')}` : ''}`;
    }
  }
  // piste et procédures choisies dans Carburant pour ce terrain (départ ou arrivée du vol), avec « Changer » ; la Carte ne les écrit jamais
  // SOG-0850 : la section « Cartes » après les procédures choisies, avant la couverture et le contenu VFR, sous son intertitre
  // une réponse tardive de CETTE fiche (la section, la fin de l'attente) ne la rouvre que si elle est encore montrée : un autre contenu ouvert entre-temps (« Sol », un autre
  // terrain) reste (la règle de ground.js ; D113, D115, D374)
  circuitLine(icao,
    v); // la ligne du tour de piste demande ses lectures dès l'épingle : la fiche les attend avec la section (circuitWaiting)
  // la Carte quittée (S nul) ou remontée (un autre S) pendant l'attente : la réponse tardive ne touche à rien (D43, le relais, 30 déc. 2026)
  const mine = S,
    late = () => S === mine && S.dkey === `ad:${icao}` && refreshAdCard(),
    charts = adChartsHtml(icao, late),
    cov = covCard(icao),
    left = adWaitLeft(),
    hold = left && ((!charts && adChartsHeld()) || covWaiting(icao) || circuitWaiting(icao)) ? left :
    0; // SOG-0957 : la cause des tracés trouvés aussi ; et l'état de la VAC sur ce poste (la ligne du tour de piste, LFRN)
  // La borne : WAIT_MS (ad_charts.js), 1 s, fondée sur la mesure de K1894 — la section à 627 ms, deux allers-retours de 300 ms (une tablette appairée) ; les lectures du tour de
  // piste mesurées par Optimisation sur LFRS (19 déc. 2026) répondent entre 518 et 567 ms : dessous, avec marge. Au-delà (un poste plus lent), le corps paraît et la ligne du tour
  // garde sa place réservée (circSlot, plus bas)
  // SOG-0945 (l'ergonome, 18/12) : tant que la section, ou la ligne de couverture qui la suit, peut encore venir (au plus 1 s, WAIT_MS), la tête seule — le terrain et les lignes du choix du vol, la
  // réponse au geste ; la section et tout ce qui la suit paraissent ensemble, dans l'ordre, quand elle a répondu (on n'ajoute que par le bas). Pas de mot
  // d'attente, pas de place réservée, pas d'intertitre vide ; la feuille du téléphone ne monte pas encore (elle monte avec la section, un seul mouvement)
  if (hold) {
    // la ligne du tour de piste attend ses réponses avec le corps : peinte avant elles, elle disait « non lu » une demi-seconde puis partait (le corps remontait)
    openData('ad', `ad:${icao}`, title, () => cardHtml(icao) + listedLine(icao) + hydroJoin(icao) + (circuitWaiting(icao) ? '' : circuitLine(
      icao, v)), label);
    clearTimeout(S.adHoldT);
    S.adHoldT = setTimeout(late, hold + 20);
    return;
  }
  // SOG-0917 (l'ergonome, 11 déc.) : la ligne du tour de piste vit dans le bloc du terrain (elle se nomme elle-même en gras), pas sous « Points de report VFR » : un tour de piste n'en est pas un
  // un poste lent : une lecture du tour de piste encore attendue quand le corps se peint (la borne passée), sa place est réservée — deux lignes, vides — jusqu'au prochain
  // geste ; la ligne s'y écrit à sa réponse, sans rien pousser (une ligne « non lu » peinte puis retirée faisait remonter le corps : la règle du relais, rien ne bouge sans un geste)
  // La place ne reste jamais vide sans un mot (LFRS, l'ergonome, 20 déc. 2026 : « un refus muet, interdit ») : chaque réponse attendue relit la fiche (circuits.js cardAnswered) ;
  // une lecture muette n'est plus attendue passé CIRC_SLOT_MS — la ligne s'écrit avec ce qui a répondu ; une ligne qui ne dit rien laisse la phrase de circuitSlotLine
  const waitC = circuitWaiting(icao) && S.circLate !== icao;
  if (waitC && S.circSlot !== icao) {
    S.circSlot = icao;
    const me = S;
    clearTimeout(S.circSlotT);
    S.circSlotT = setTimeout(() => {
      if (S !== me || S.circSlot !== icao) return;
      S.circLate = icao;
      refreshAdCard();
    }, CIRC_SLOT_MS);
  }
  const cl = waitC ? '' : circuitLine(icao, v),
    slot = cl || (waitC ? '' : circuitSlotLine(icao)),
    // la place réservée ne reste que si elle a quelque chose à dire ou attend encore (une hélistation dont rien n'est lu : ni ligne, ni place)
    circ = S.circSlot === icao && (slot || waitC) ? `<div class="mp-vfr-circslot" data-circuit-slot>${slot}</div>` : cl;
  // un terrain que seule la liste livrée connaît : sans point ni VAC, la section VFR n'affirmerait qu'une absence (« aucun point », « non importées ») que la base
  // manquante explique, et que la phrase de listedLine dit déjà : elle n'est pas écrite (l'ergonome, 28 déc. 2026)
  const vfrSec = S.adRecs?.get(icao)?.listed && !pts.length && !v ? '' : `<h3 class="mp-fl-h mp-vfr-h">${esc(tt(TX.vfrSub))}</h3>` + (vrpOn() || !reportPoints(icao).length ? '' :
    `<p class="f-muted" data-vrp-off>${esc(tt(TX.vfrOffMap, { l: tt(TX.layerNames.vrp), c: tt(TX.layers) }))}</p>`) + body;
  body = cardHtml(icao) + listedLine(icao) + hydroJoin(icao) + circ + charts + cov +
    vfrSec; // a site of BASULM joined to this field: its rows (hydro.js)
  openData('ad', `ad:${icao}`, title, () => body, label);
  // sur un téléphone, la feuille monte pour montrer la section, une fois par terrain épinglé (le pilote peut la redescendre)
  if (charts && S.adChartsUp !== icao && innerWidth < 1000 && innerHeight > innerWidth && S.sh?.pos === 'default') {
    S.adChartsUp = icao;
    S.sh.set('expanded', true);
  }
}
/** VRP de la base que la surbrillance dessine (terrains montrés) : la couche des VRP ne les redessine pas. */
export function vfrVrpIds() {
  const out = new Set();
  for (const icao of vfrShown())
    for (const b of baseVrpOf(icao) || []) out.add(b.id);
  return out;
}
/** Vue VFR : les pistes dont le sens du tour de piste est connu (une flèche de main y est dessinée, handArrows), « OACI|piste », pour
 *  les terrains montrés ; vide hors de la vue VFR. Leur vecteur de seuil n'est pas tracé (l'utilisateur, 14 déc. 2026 : « vue vfr, fleches
 *  indiquant la main du TDP, et/ou tracé. pas la peine de rajouter une flèche si on a un sens de tdp ») ; leur numéro l'est. */
/** Les traits des tracés VFR dessinés d'un terrain montré (circuits.js traceStrokes), [] pour un autre : les places de son numéro de piste les évitent (draw.js). */
export const vfrStrokes = (toC, icao) => vfrShown().has(icao) ? traceStrokes(toC, icao) : [];
/** The lines the VFR view draws for its shown aerodromes — their tracks (traceStrokes) and their sequence lines (seqLines: an itinerary read, a straight line
 *  between reporting points) — as segments { a, b } through toC: the code of a minor aerodrome keeps off them (render.js offLines; the ergonomist, 23 Dec 2026, K2937). */
export function vfrLines(toC) {
  const out = [];
  for (const icao of vfrShown()) {
    out.push(...traceStrokes(toC, icao));
    for (const l of seqLines(icao))
      for (const run of l.runs)
        for (let i = 1; i < run.length; i++) out.push({
          a: toC(run[i - 1].lat, run[i - 1].lon),
          b: toC(run[i].lat, run[i].lon)
        });
  }
  return out;
}
export function vfrHandRunways(toC) {
  const out = new Set();
  if (!circDrawn())
    return out; // les mains suivent la règle des points de report (l'ergonome, 20 déc. 2026) : les terrains montrés, la case « Tours de piste VFR »
  for (const icao of vfrShown()) {
    for (const h of handArrows(icao, toC)) out.add(`${icao}|${h.runway}`);

    // the head of the runway's own circuit is its sign too: one sign per threshold, never a vector beside it
    for (const k of tipHands(icao)) out.add(`${icao}|${k.split('|')[0]}`);
  }
  return out;
}
/** The aerodromes drawn in the view that the VFR layer shows besides the touched ones, at the zoom of the reporting points with « Points de report VFR » or
 *  « Tours de piste VFR » ticked (the user, 31 Dec 2026: « si on coche, et qu'on a le bon niveau de zoom, on doit pouvoir les voir et les suivre »): the VIEW_ADS
 *  nearest to the centre, so that a dense area reads a bounded number of small files and launcher answers (never a VAC: the download stays with a gesture and the
 *  flight). Set from the aerodromes of the LAST full drawing (draw.js, at rest only: a gesture reads nothing); a set that changes asks one more drawing. */
export const VIEW_ADS = 6;
export function vfrViewSync(W, H) {
  const on = S.vfrZoom?.vrp === true && (vrpOn() || circOn()),
    d = h => Math.hypot(h.x - W / 2, h.y - H / 2),
    ads = on ? [...new Set((S.adHits || []).filter(h => h.x >= 0 && h.x <= W && h.y >= 0 && h.y <= H).sort((a, b) => d(a) - d(b)).map(h =>
      MapsRender
      .adCode(h.a)).filter(isCode))].slice(0, VIEW_ADS) : [],
    k = ads.join();
  if (k === (S.vfrViewAds || []).join()) return;
  S.vfrViewAds = ads;
  schedule();
}
/** Terrains montrés : l'aperçu, l'épinglé et les terrains touchés de l'écran (S.vfrKept), ceux de la vue au bon zoom (vfrViewSync), et en mode VFR le départ,
 *  l'arrivée et le dégagement. */
function vfrShown() {
  const out = new Set([S.vfrPreview, S.vfrPin, ...(S.vfrKept || []), ...(S.vfrZoom?.vrp ? S.vfrViewAds || [] : [])].filter(Boolean));
  if (vfrView()) {
    const pts = S.route?.points || [];
    for (const p of [pts[0], pts[pts.length - 1], ...[S.route?.altn].flat()])
      if (isCode(String(p?.id || '').toUpperCase())) out.add(p.id);
  }
  return out;
}
/** Surbrillance des terrains montrés : séquences par le peintre de tracés (le tracé lu par l'analyse en trait plein et fin, « à vérifier » dit par l'étiquette ; sans tracé lu, la droite
 *  entre les points de report en « schéma » ; aucune quand l'auteur a relu les itinéraires du terrain : le relu l'emporte, jamais les deux), sommets manuels en petits points,
 *  points de report cerclés et nommés (avions en noir, hélicoptères en vert ; usage restreint : cercle tireté),
 *  « VAC, à vérifier » près du terrain quand un élément extrait est montré, « VAC, relu » quand seuls des tracés relus le sont (vacTone). */
// D (the ergonomist, 20 Dec 2026, « ordre de peinture en vue VFR »): drawn in two parts by the collision pass of the Map (render.js, the hooks `under` and
// `signs`) — 'strokes', the lines of the tracks right after the airspaces and the airways, under the aerodromes, the runways, the beacons and the route (« une
// piste n'est jamais cachée par un tracé »); 'signs', after the route: their heads, the hand arrows and the reporting points. Every text comes after them
// (render.js, the late texts; draw.js, the runway numbers and the labels of the tracks). 'all' (no part): both, one after the other — a drawing outside
// the pass (the cases that read what is drawn).
export function drawVfr(ctx, toC, part = 'all') {
  if (part === 'all') {
    drawVfr(ctx, toC, 'strokes');
    drawVfr(ctx, toC, 'signs');
    return;
  }
  const ads = vfrShown();
  if (part === 'strokes') {
    S.vfrHits = [];
    S.lgVfrNow = new Set(); // les états de tracé dessinés à ce tour (la légende sous « Tours de piste VFR » : circLegendSync)

    // computed once per drawing: every track of the aerodrome is interrupted around its arrows (circuits.js signCuts)
    S.trkCuts = new Map([...ads].map(icao => [icao, signCuts(ctx, toC, icao)]));
  }
  try {
    drawVfrAds(ctx, toC, ads, part);
  } finally {
    const k = [...S.lgVfrNow || []].sort().join(',');
    if (part === 'signs' && k !== S.lgVfrKey) {
      S.lgVfrKey = k;
      circLegendSync();
    }
  }
}
/** The reporting points of the compilation of an aerodrome: their box (« Points de report VFR ») and, C (the ergonomist, 20 Dec 2026), their zoom — but for
 *  the aerodrome pinned or hovered (state.js vfrVrpZoom, 21 Dec 2026). */
const vrpDrawn = icao => vrpOn() && vfrVrpZoom(icao);

/** The sequence lines of an aerodrome as drawVfrAds paints them: [{ r, read, runs }], `runs` in { lat, lon }. The reference point of the aerodrome (its code,
 *  « AD ») is never linked: a missing integration is not replaced by a line to its centre. None when the author reviewed its itineraries (the reviewed wins:
 *  never both, the ergonomist, 14 Dec 2026), when the reporting points are not drawn (vrpDrawn), and for a straight line that gives way to the itineraries found
 *  on the chart (SOG-0957, 18 Dec 2026: never two drawings of one link, never none; a found circuit or departure does not replace a link). */
function seqLines(icao) {
  const v = vfrOf(icao);
  if (!v || !vrpDrawn(icao) || tracesOf(icao).some(t => t.kind === 'report_route')) return [];

  const at = new Map(v.points.filter(p => p.role !== 'aerodrome_reference_point' && p.code !== 'AD').map(p => [p.code, p])),
    foundDrawn = !tracesOf(icao).length && foundOf(icao).some(t => t.nature !== 'circuit' && t.phase !== 'departure'),
    out = [];
  for (const r of v.routes) {
    const read = r.geometry?.length > 1;
    if (!read && foundDrawn) continue;

    // the line read by the analysis; otherwise the straight line between the known reporting points, cut where one is missing
    const runs = [
      []
    ];
    for (const q of read ? r.geometry.map(([lat, lon]) => ({
        lat,
        lon
      })) : r.codes.map(c => at.get(c)).map(p => p ? {
        lat: +p.lat,
        lon: +p.lon
      } : null)) {
      if (q) runs[runs.length - 1].push(q);
      else if (runs[runs.length - 1].length) runs.push([]);
    }
    out.push({
      r,
      read,
      runs
    });
  }
  return out;
}

/** Does the Map draw a VFR element of this aerodrome inside the view (W × H px): one of its tracks (circuits.js traceStrokes, the same tracks as the drawing),
 *  one of its sequence lines, a hand arrow or a reporting point? The state tag of the aerodrome is painted only then: it qualifies a drawing, it never stands
 *  alone (the ergonomist, 20 Dec 2026: at zoom 7 « VFR, à vérifier » was painted with no track drawn; her reading: a stroke, a hand arrow or a reporting
 *  point of THIS aerodrome). */
function vfrInView(toC, icao, W, H) {
  const box = {
      x0: 0,
      y0: 0,
      x1: W,
      y1: H
    },
    inside = p => p && p.x >= 0 && p.x <= W && p.y >= 0 && p.y <= H,
    cross = (a, b) => inside(a) || inside(b) || segHits(a, b, box, 0);
  if (traceStrokes(toC, icao).some(s => cross(s.a, s.b))) return true;
  if (handArrows(icao, toC).some(a => inside(a.s) || inside(a.e))) return true;
  if (vrpDrawn(icao) && reportPoints(icao).some(p => inside(toC(p.lat, p.lon)))) return true;
  return seqLines(icao).some(({
    runs
  }) => runs.some(run => run.map(p => toC(p.lat, p.lon)).some((q, i, a) => i > 0 && cross(a[i - 1], q))));
}

/** Les terrains VFR montrés, dessinés (drawVfr) : `part` 'strokes' (les traits) ou 'signs' (les pointes, les mains, les points de report). */
function drawVfrAds(ctx, toC, ads, part) {
  if (!ads.size || !S.trkCuts) return;
  const lines = part === 'strokes',
    tp = lines ? 'strokes' : 'heads'; // the part of each track for the painter (trace_paint.js paint)
  ctx.save();
  ctx.lineJoin = 'round';
  for (const icao of ads) {
    const v = vfrOf(icao),
      pts = reportPoints(icao);
    drawCircuits(ctx, toC, icao, true,
      tp); // SOG-0957 : les tracés trouvés par le lecteur, DESSOUS (les séquences lues sont peintes dessus)
    if (v) {
      const theme = {
        bg: S.theme.bg,
        dark: !!S.theme.dark
      };
      for (const {
          r,
          read,
          runs
        }
        of seqLines(icao)) {
        // la légende (circLegendSync) : un itinéraire lu, fin, noir, à vérifier ; sans tracé lu, la droite entre les points de report
        if (lines)
          for (const k of read ? ['itinerary', 'ink:fixed', 'state:unreviewed'] : ['route']) S.lgVfrNow.add(`vrp:${k}`);
        paint(ctx, toC, {
          aircraft: 'fixed', // une séquence ne porte pas encore de famille : noir, la couleur par défaut de la table
          kind: 'route',
          segments: runs,
          arrows: r.direction === 'forward' ? 'end' : [], // sens unique lu par l'analyse : une flèche au bout
          label: null
        }, {
          state: read ? 'unreviewed' : 'schema',
          theme,
          clear: S.trkCuts.get(icao) || [],
          part: tp
        });
      }
      // sommets de tracé de l'analyse : ni points de report, ni noms ; à la couleur des séquences, par le peintre des tracés (son style de sommet)
      for (const p of lines && vrpDrawn(icao) ? v.points.filter(p => p.role === 'intermediate_waypoint') : []) {
        const q = toC(+p.lat, +p.lon);
        paintVertex(ctx, q.x, q.y, null, {
          theme
        });
      }
    }
    drawCircuits(ctx, toC, icao, false, tp); // les tours de piste extraits (SOG-0253) : sous les noms des points de report
    if (lines) continue;
    if (circDrawn()) drawHandArrows(ctx, toC,
      icao
    ); // SOG-0958 : le test ici, le peintre n'en a plus (Cartes l'appelle avec ses pistes) ; la règle des points de report (l'ergonome, 20 déc. 2026) ; SOG-0855 : la flèche de la main lue, un symbole (jamais un tracé), à l'encre de sa famille (SOG-0957)
    ctx.font = '700 11px Arial,sans-serif';
    ctx.textBaseline = 'middle';
    for (const p of vrpDrawn(icao) ? pts : []) {
      const q = toC(p.lat, p.lon),
        col = MapsRender.vrpColor(p.id),
        name = p.code; // sur la carte, le code court seul (lisibilité) ; le nom long est dans l'infobulle et dans le bloc de données
      ctx.beginPath();
      ctx.arc(q.x, q.y, 7, 0, Math.PI * 2);
      ctx.fillStyle = MapsRender.withAlpha(col, .12);
      ctx.fill();
      ctx.strokeStyle = col;
      ctx.lineWidth = 2;
      if (p.restrictions.length) ctx.setLineDash([3, 2]); // usage restreint : cercle tireté (le bloc de données dit lequel)
      ctx.stroke();
      ctx.setLineDash([]); // its code: asked to the pass of the labels (vfrTags), not painted here
      S.vfrHits.push({
        x: q.x,
        y: q.y,
        p,
        icao
      });
    }
  }
  ctx.restore();
}
/** L'étiquette du terrain montré (vacTone) : « VFR, à vérifier » quand un élément extrait ou lu est montré, « VFR, relu » quand seuls des tracés relus le sont. Demandée à la
 *  passe de collision de la Carte (le crochet adTags de render.js, juste après les pistes, rang « aerodrome ») : elle prend la première place libre autour du terrain — dessous à
 *  droite, dessous à gauche, dessus à droite, dessus à gauche, à droite, à gauche, puis centrée de plus en plus loin dessous et dessus (un nom long et la place gardée au-dessus
 *  du symbole couvrent les six premières : l'étiquette passe sous le nom) — et ne couvre jamais son nom ; sans place libre, elle est peinte à la première (un avertissement
 *  ne se tait pas). Le relais, 14 déc. 2026 : le mécanisme commun, jamais un décalage à la main. */
export function vfrTags(ctx, toC, pl) {
  // les étiquettes des tracés (l'ergonome, 20 déc. 2026 : « la cote doit se lire ») : demandées à la même passe, peintes après les traits (circuits.js paintTraceLabels) ;
  // les places de ce tour seulement (la passe joue deux tours : celles du dernier restent)
  S.trkLab = [];
  S.acSyms = []; // SOG-1030 (b): the aircraft symbols of this turn (ac_symbols.js askPlanes), and their circles for the touch
  S.acHits = [];
  // les flèches d'abord (mains, pointes des tracés) : leurs boîtes réservées, une étiquette leur cède (l'ergonome, 20 déc. 2026)
  S.trkArrows = [...vfrShown()].flatMap(icao => reserveTraceArrows(ctx, toC, icao, pl)); // gardées pour le cas K2115
  for (const icao of vfrShown()) {
    const ad = adPos(icao); // the aerodrome: a label is measured from its runway, else from it (circuits.js traceAxis)
    askTraceLabels(ctx, toC, icao, pl, ad ? toC(ad.lat, ad.lon) : null);
    // the reporting points (K2864, the ergonomist, 23 Dec 2026): their ring reserved as a symbol, their code asked to the ONE placement at the rank of the reporting
    // points (render.js drawVrp), at its right then its left; no place, it is silent (the touch says it, tips.js)
    ctx.font = '700 11px Arial,sans-serif';
    for (const p of vrpDrawn(icao) ? reportPoints(icao) : []) {
      const q = toC(p.lat, p.lon),
        w = ctx.measureText(p.code).width,
        row = (x0, x1) => ({
          x0,
          y0: q.y - 7,
          x1,
          y1: q.y + 7
        });
      pl?.add?.(row(q.x - 9, q.x + 9), 'vrpSymbol');
      MapsRender.kit.ask(pl, {
        layer: 'vrp',
        rank: 'vrp',
        key: `${p.id}@${(+p.lat).toFixed(4)},${(+p.lon).toFixed(4)}`,
        anchor: q,
        boxes: [row(q.x + 9, q.x + 11 + w), row(q.x - 11 - w, q.x - 9)],
        paint: r => {
          ctx.save();
          ctx.font = '700 11px Arial,sans-serif';
          ctx.textAlign = 'left';
          ctx.textBaseline = 'middle';
          ctx.strokeStyle = S.theme.bg;
          ctx.lineWidth = 3;
          ctx.strokeText(p.code, r.x0 + 1, q.y);
          ctx.fillStyle = MapsRender.vrpColor(p.id);
          ctx.fillText(p.code, r.x0 + 1, q.y);
          ctx.restore();
        }
      });
    }
  }
  const view = S.box?.getBoundingClientRect?.(),
    // the aerodromes of the route and the alternate: their name is asked at the rank 'aerodrome' (render.js routeAds) — their label keeps that rank, right after it
    ends = new Set([...(S.route?.points || []), ...[S.route?.altn].flat()].map(p => String(p?.id || '').toUpperCase()));
  for (const icao of vfrShown()) {
    const v = vfrOf(icao),
      tone = vacTone(icao, v, true),
      ad = tone && adPos(icao);
    if (!ad || !view || !vfrInView(toC, icao, view.width, view.height)) continue;
    const q = toC(ad.lat, ad.lon),
      t = tt(tone === 'read' ? TX.vfrMapRead : TX.vfrMap);
    ctx.font = 'italic 600 10px Arial,sans-serif';
    const w = Math.ceil(ctx.measureText(t).width),
      h = 12;
    MapsRender.kit.ask(pl, {
      layer: 'points',
      rank: ends.has(icao) ? 'aerodrome' : 'adTag', // any other aerodrome: its code first, the label yields (render.js RANK)
      key: `vfrtag:${icao}`,
      anchor: q,
      boxes: tagBoxes(q, w,
        h), // le mécanisme commun de collision (paint_aids.js), aussi celui des noms sous une planche à caler (SOG-0954)
      force: 'paint',
      paint: r => {
        ctx.save();
        ctx.font = 'italic 600 10px Arial,sans-serif';
        ctx.textAlign = 'left';
        ctx.textBaseline = 'middle';
        ctx.strokeStyle = S.theme.bg;
        ctx.lineWidth = 3;
        ctx.strokeText(t, r.x0, r.cy);
        ctx.fillStyle = vfrCol();
        ctx.fillText(t, r.x0, r.cy);
        ctx.restore();
      }
    });
  }
}

/** La légende des tracés VFR sous la case « Tours de piste VFR » (l'ergonome, 18 déc. 2026 : le pilote apprend un trait là où il l'allume ; la forme de la légende de
 *  Maintenance › Cartes, un échantillon peint par le peintre commun puis le nom). Sa règle (l'ergonome, 19 déc. 2026, B) : due dès qu'un tracé est dessiné, au plus sept
 *  lignes, chacune seulement quand sa marque est à l'écran à ce tour (S.lgVfrNow, rempli par drawCircuits et drawVfr), dans cet ordre — [épais] « Tour de piste » ;
 *  [fin] « Itinéraire VFR » ; [droite] l'itinéraire non lu ; [les encres présentes] « Noir : avions ; vert : hélicoptères ; violet : départ » ; les signes des types ; « Planeur : écrit sur le
 *  trait » ; « À vérifier : lu sur la carte VAC, pas encore relu » ; « Relu sur la carte VAC ». Les deux dernières n'ont pas d'échantillon : l'état n'est plus dessiné,
 *  l'étiquette du terrain le dit. Rien de dessiné : la liste est cachée. Écrite seulement quand elle change.
 *  Each line sits under the box that draws its mark: the itineraries, the departures and the arrivals under « Points de
 *  report VFR », the circuits under « Tours de piste VFR » — the pilot learns a stroke where they switch it on. */
const LG_PIECE =
  88, // px: the piece of its own trace under each sign of the legend (long enough to show the dashes on both sides of the sign)
  LG_INKS = ['fixed', 'rotary', 'departure'],
  LG_SIGNS = ['ac-helicopter', 'ac-plane', 'ac-glider', 'ac-tug',
    'ac-microlight'
  ]; // the signs of the aircraft types, in the order of the ergonomist
export function circLegendSync() {
  const circ = S?.layersEl?.querySelector('[data-circ-lg]');
  if (!circ) return;

  // the itineraries go under « Points de report VFR »; without that row, under its name at the head of the list of the circuits
  const vrp = S.layersEl.querySelector('[data-vrp-lg]'),
    vrpRows = legendRows('vrp');
  if (vrp) legendFill(vrp, vrpRows);
  const head = vrp || !vrpRows.length ? [] : [
    ['vrpHead', '', tt(TX.layerNames.vrp)]
  ];
  legendFill(circ, [...head, ...(vrp ? [] : vrpRows), ...legendRows('circ')]);
}

/** One sign of the legend (the ergonomist, 23 Dec 2026): the sign astride a piece of ITS OWN trace (plain for the plane and the helicopter, dashes for the glider and the
 *  microlight, dash-dot for the tug: the stroke the Map gives it), its word below. */
function signPiece(k) {
  const aircraft = k === 'ac-helicopter' ? 'rotary' : 'fixed',
    cv = `<canvas data-swatch="sign-${k}" data-sw='${esc(JSON.stringify({ sign: k, aircraft }))}' style="position:absolute;left:0;top:19px"></canvas>`;
  return `<span style="display:inline-flex;flex-direction:column;align-items:center;gap:2px"><span style="position:relative;display:block;width:${LG_PIECE}px;height:50px">${cv}<span style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);display:inline-flex;color:${traceInk({ aircraft }, !!S.theme?.dark)}">${signHtml(k, 90)}</span></span><span>${esc(tt(TX.lgVfr.typeNames[k]))}</span></span>`;
}

/** The lines of the legend for the marks one box draws at this drawing (`g`: 'circ' or 'vrp', the prefix of S.lgVfrNow). */
function legendRows(g) {
  const has = k => !!S.lgVfrNow?.has(`${g}:${k}`),
    inks = LG_INKS.filter(k => has(`ink:${k}`)),
    signs = LG_SIGNS.filter(k => has(`sign:${k}`)),
    sw = (k, o) => `<canvas data-swatch="${k}" data-sw='${esc(JSON.stringify(o))}'></canvas>`,
    rows = [
      has('circuit') && ['circuit', sw('circuit', {}), tt(TX.lgVfr.circuit)],
      has('itinerary') && ['itinerary', sw('itinerary', {
        kind: 'route'
      }), tt(TX.lgVfr.itinerary)],
      has('route') && ['route', sw('route', {
        kind: 'route',
        state: 'schema'
      }), tt(TX.lgVfr.route)],
      // les encres : des pastilles pleines, pas des bouts de trait (l'ergonome, 20 déc. 2026 : côte à côte, ils se lisaient comme un tireté) ; chaque
      // pastille suivie de son mot, sans nom de couleur (l'ergonome, 24 déc. 2026 : de nuit la voilure fixe est blanche, la pastille dit l'encre)
      inks.length && ['inks', inks.map(k => `<span data-ink="${k}" style="display:inline-flex;align-items:center;gap:4px;white-space:nowrap">${sw(`ink-${k}`, {
        dot: true,
        aircraft: k === 'rotary' ? 'rotary' : 'fixed',
        phase: k === 'departure' ? 'departure' : null
      })}<span>${esc(tt(TX.lgVfr.inks[k]))}</span></span>`).join(''), ''],
      // E: the grey of a circuit of another runway, one dot of that ink (the ink the Map gives the threshold vectors not chosen)
      has('other') && ['other', sw('ink-other', {
        dot: true,
        other: true,
        otherInk: S.theme?.muted || null
      }), tt(TX.lgVfr.other)],
      // the types on the tracks are SIGNS (28 px, l'ergonome et l'utilisateur, 23 déc. 2026), no longer words: the signs present, side by side, no word of ours
      // each sign over its word (the ergonomist, 23 Dec 2026: « un mot par signe »), side by side and wrapping
      signs.length && ['types', signs.map(signPiece).join(''), ''],
      // SOG-1030 (b, the ergonomist, 1 Jan 2027): the dashed circle of an aircraft symbol whose direction is not read, only when the view shows one
      has('doubt') && ['doubt', doubtSwatch(), tt(TX.lgVfr.doubt)],
      has('state:unreviewed') && ['toCheck', '', tt(TX.lgVfr.toCheck)],
      has('state:reviewed') && ['reviewed', '', tt(TX.lgVfr.reviewed)]
    ].filter(Boolean);
  return rows;
}

/** Writes the lines into one list of the legend, only when they change, and paints their samples. */
function legendFill(ul, rows) {
  // the rows whose words are inside the samples (types: a word under each sign; inks: a word after each dot) wrap in the sample's place
  const inner = {
      types: 'gap:6px 8px;align-items:flex-end',
      inks: 'gap:4px 14px;align-items:center'
    },
    key = `${rows.map(r => r[2] + (inner[r[0]] ? r[1] : '')).join('|')}|${S.theme?.dark ? 1 : 0}`;
  if (ul.dataset.key === key) return;
  ul.dataset.key = key;
  ul.hidden = !rows.length;
  ul.innerHTML = rows.map(([k, s, t]) => `<li data-lg="${k}"><i${inner[k] ? ` style="width:auto;height:auto;flex-wrap:wrap;${inner[k]};font-style:normal;color:var(--sog-fg);flex:1 1 0;min-width:0"` : ' aria-hidden="true"'}>${s}</i><span>${esc(t)}</span></li>`).join('');
  const dpr = window.devicePixelRatio || 1,
    h = 12;
  for (const cv of ul.querySelectorAll('canvas[data-swatch]')) {
    const o = JSON.parse(cv.dataset.sw),
      w = o.dot ? 12 : o.sign ? LG_PIECE : 28; // trois pastilles côte à côte tiennent dans la place d'un échantillon
    cv.width = w * dpr;
    cv.height = h * dpr;
    cv.style.width = `${w}px`;
    const ctx = cv.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (o.dot) inkDot(ctx, w / 2, h / 2, 4.5, o, {
      bg: S.theme?.bg,
      dark: !!S.theme?.dark
    });
    else traceSwatch(ctx, 0, 0, w, h, null, {
      state: o.state || 'reviewed',
      kind: o.kind || 'circuit',
      aircraft: o.aircraft || 'fixed',
      phase: o.phase || null,
      sign: o.sign || null,
      theme: {
        bg: S.theme?.bg,
        dark: !!S.theme?.dark
      }
    });
  }
}
