// V3 maps — « Superposer » : une carte du vol posée sur la Carte en semi-transparence (SOG-0843 lot 4 ; la maquette validée modules/maps/maquette/vol_en_cours.html :
// la carte posée à 50 %, sa pastille titre + « × », « Retirer » dans sa ligne, la variante « périmé » ; une seule carte posée, en poser une autre la remplace).
// L'utilisateur, 08/12 07:13 : « Où est le bouton permettant d'afficher une carte en semi transparence ? ».
// Les conditions de l'ergonome et de Sécurisation (SOG-0843_lot3_conditions.md, la note partagée de l'ergonome) :
// - le poste seul : la clé vient de l'index des pages lu sur CE poste (AeroDB.chartPages ; appairé : « paired », aucun bouton) ;
// - la clé (sha256, page) est CHERCHÉE dans l'index, jamais un chemin ni un nom : une procédure prend procedures[id].overlay (la seule page courante calée qui
//   lui est liée), une VAC, une ADC, une GMC ou une APDC la seule page courante calée de cette sorte ; sans cadre complet ou sans taille connue (bytes, au plus
//   32 Mio), « Superposer » n'est pas dessiné (« Carte » reste) — jamais un refus au toucher ;
// - les octets en mémoire de la page : AeroDB.chartOriginal(sha256, page) les donne (un ArrayBuffer), remis tels quels à pdf.js (getDocument({ data })), jamais
//   une URL, aucune copie (ni cache du service worker, ni IndexedDB) ; seul le dessin rogné reste, le temps de la pose ;
// - pdf.js 4.10.38 du dépôt (shared/vendor/pdfjs/, jamais édité, jamais un CDN), sans script ni requête dehors : les options de getDocument de la note, le
//   worker de même origine, aucun calque d'annotations ni de texte, aucun lien suivi ;
// - les coins de la page telle que pdf.js la dessine : le cadre de l'index (frame 'bl', box en points de l'espace utilisateur) posé sur le canevas par
//   viewport.convertToViewportPoint (rotation, rognage et UserUnit compris), puis cette partie du canevas placée sur la carte par ses quatre coins (une source
//   « canvas » de MapLibre : aucune URL, aucune image écrite) ; le canevas borné à 16 Mpx ;
// - la pastille paraît tout de suite avec son titre ; un échec : « Carte illisible : elle n'est pas superposée. » et la pastille est retirée. « busy » n'est pas
//   un échec (le poste lit un autre original) : redemandé plus tard tant que la pastille est là.
// La suite (le relais, 09/12) : le titre de la pastille commence par ce qui distingue la carte (« LFRS · VAC »), le nom ensuite (c'est lui que la coupe
// mange) ; ses deux marques sur une ligne quand elles tiennent. La vue ne saute jamais seule : une carte posée au moins en partie à l'écran, rien de plus ;
// entièrement hors de l'écran, la note « Carte posée hors de l'écran. » et son action « Voir » ; toucher le titre de la pastille amène aussi la vue sur la
// carte. Amener la vue est un geste du pilote (S.userMoved, comme un déplacement à la main) : rien de neuf pour le suivi de l'avion.
// Ne touche pas la vue de transit des cartes de mission (RTBA + ravitaillement).

import {
  chartsAnchor
} from './charts_link.js'; // SOG-0961 : le lien vers Maintenance › Cartes, une seule fonction pour la Carte
import {
  S,
  esc,
  tt,
  saveUi,
  layHooks
} from './state.js';
import {
  TX
} from './texts.js';
import {
  opacitySlider,
  MIN_PERCENT,
  MAX_PERCENT
} from '../../frame/lib/opacity_slider.js'; // le curseur commun, celui du calage de Maintenance › Cartes : pas de jumeau ici
import {
  isInsetSheet,
  sheetPieces
} from '../../frame/lib/kept_charts.js'; // « page n », « plan du terrain » ou « encart » (SOG-1000) : le critère et les mots de Cartes, une seule source

export const MAX_BYTES = 32 * 1024 * 1024,
  MAX_PX = 16e6,
  MAX_SCALE = 3;
/** The start of the opacity of a chart laid on the Map: 100 % (the ergonomist, 21 Dec 2026: the chart sits over the base, under the pilot — at 55 % it was
 *  unreadable); Maintenance › Cartes keeps the common start of the calibration (START_OPACITY, 55 %): a tool of calibration. */
const MAP_START = MAX_PERCENT / 100;
/** L'opacité de la carte posée (part de 1) : celle que le pilote a réglée sur CET appareil (cache/maps/ui.json `opacity`, gardée pour les cartes posées
 *  ensuite, jamais synchronisée), sinon le départ de la Carte (MAP_START, 100 %). Bornée au curseur : jamais sous 10 %. */
export const layOpacity = () => {
  const v = Number(S?.layOpacity);
  return Number.isFinite(v) && v >= MIN_PERCENT / 100 && v <= MAX_PERCENT / 100 ? v : MAP_START;
};
const SHA = /^[0-9a-f]{64}$/,
  ORIGINS = ['native', 'manual', 'automatic'],
  BUSY_MS = [1000, 2000, 4000, 8000];
const fin = v => typeof v === 'number' && Number.isFinite(v);
/** Les rectangles à vider d'une page (AeroDB 55ece7dfb `georef.blank` : le second dessin imprimé sous la carte d'une VAC, le plan d'aérodrome) : 1 à 4
 *  [x0, y0, x1, y1] du repère de `box` (PDF, bas-gauche), chacun dans la boîte (1 point de marge, la borne d'AeroDB) ; une liste hors de sa forme : aucun. */
const MAX_BLANK = 4;

function blankOf(g) {
  const r = g?.blank,
    b = g?.box,
    inside = v => Array.isArray(v) && v.length === 4 && v.every(fin) && v[2] - v[0] >= 1 && v[3] - v[1] >= 1 && v[0] >= b[0] - 1 && v[1] >=
    b[1] -
    1 && v[2] <= b[2] + 1 && v[3] <= b[3] + 1;
  return Array.isArray(r) && r.length >= 1 && r.length <= MAX_BLANK && r.every(inside) ? r.map(v => v.slice()) : [];
}

/** Comment une page est calée, dit par AeroDB (calageState : { state: 'automatic' | 'verified', how }) ou null — un AeroDB sans elle, une réponse hors de sa
 *  forme, une erreur. La Carte ne refait jamais ce calcul. */
export function calOf(g) {
  try {
    const r = S?.ctx?.aerodb?.calageState?.(g);
    return r && typeof r === 'object' ? r : null;
  } catch {
    return null;
  }
}

/** La réserve de la bannière d'une carte posée (SOG-0843, l'ergonome, 14 déc.) : un calage AUTOMATIQUE — graduations d'une VAC ou d'une approche — dit
 *  « calage automatique, à vérifier », toujours, quoi que les points publiés en confirment (`confirmed`, un fait de la page Planches, jamais dit sur la Carte).
 *  L'état d'AeroDB d'abord (calageState) ; sans lui, l'origine du calage. Rend une entrée de TX, ou null (un calage natif ou à la main). */
export function reserveOf(L) {
  if (!L) return null;
  const auto = L.calState ? L.calState === 'automatic' : L.origin === 'automatic';
  return auto ? TX.flLayAuto : null;
}

/** Pourquoi une carte d'approche ne se superpose pas (l'ergonome, 14 déc. : aucun texte neuf, les phrases de la VAC) : 'absent' — aucune page liée à ses
 *  fiches n'est lue sur ce poste (« pas encore sur ce poste : ouvrez-la, le lanceur la garde ») ; sinon 'failed' — son calage automatique a échoué, quelle qu'en
 *  soit la raison d'AeroDB (`page.why` : graduations, cadre, points publiés qui le contredisent), un fait de la page Maintenance › Cartes, pas un mot de la
 *  Carte. Plusieurs pages calées ne sont jamais une cause : chacune a sa ligne (overlaysOf). */
export function whyNot(read, ids) {
  if (read?.state !== 'ok' || !Array.isArray(read.pages)) return 'absent';
  const keys = (Array.isArray(ids) ? ids : []).flatMap(id => typeof id === 'string' && Array.isArray(read.procedures?.[id]?.pages) ? read
      .procedures[id]
      .pages : []),
    pages = keys.map(k => read.pages.find(p => p && k && p.sha256 === k.sha256 && p.page === k.page)).filter(Boolean);
  return pages.length ? 'failed' : 'absent';
}
/** Le mot court d'une sorte, celui des cartes publiées (une approche aux instruments : IAC). */
const SHORT = {
  APP: 'IAC'
};
const AWAY = 'maps-chart-away';
const sleep = ms => new Promise(r => setTimeout(r, ms));

/** Le cadre d'une page de l'index est complet et dans ses bornes : frame 'bl', box [x0, y0, x1, y1] (x0 < x1, y0 < y1), quatre coins [lon, lat] finis et
 *  bornés, la taille de l'original connue (1 octet à 32 Mio). */
function frameOk(p) {
  const g = p?.georef,
    b = g?.box,
    c = g?.corners;
  return !!g && g.frame === 'bl' && Array.isArray(b) && b.length === 4 && b.every(fin) && b[0] < b[2] && b[1] < b[3] && Array.isArray(c) &&
    c.length === 4 && c
    .every(q => Array.isArray(q) && q.length === 2 && fin(q[0]) && fin(q[1]) && Math.abs(q[0]) <= 180 && Math.abs(q[1]) <= 90) && Number
    .isInteger(p.bytes) &&
    p.bytes >= 1 && p.bytes <= MAX_BYTES;
}

/** Les clés des feuilles à poser pour une sorte (ou pour une fiche de procédure), cherchées dans l'index lu (chartPages) : [{ id, sha256, page, name, origin, cycle, outdated, box,
 *  corners, blank, calState }], vide quand il n'y a rien à superposer (pas d'index sur ce poste, aucune page calée, un cadre ou une taille qui manquent). kind : la sorte de la ligne ; rec : la fiche d'une
 *  procédure (sa seule page à superposer), ou { overlay } : la clé qu'AeroDB donne avec une approche publiée en carte seule (chartOnly). SOG-0843, 14 déc. (l'ergonome) : le correctif est général, n feuilles — TOUTES les pages courantes calées de la sorte, de tous les fichiers (les deux
 *  feuilles d'un atlas VAC, deux cartes d'aérodrome), chacune sa ligne ; avant, « une seule page calée » exigée, et rien n'était offert dès qu'il y en avait deux. `name` : le TITRE de la
 *  feuille lu dans l'index quand c'en est un (titleFrom `page`, jamais le nom du fichier « AD-2.<OACI> »), sinon ''. Aucun numéro de page ne se dit à l'écran. */
export function overlaysOf(read, kind, rec) {
  if (read?.state !== 'ok' || !Array.isArray(read.pages)) return [];
  const cur = p => !!p && p.state === 'current' && frameOk(p) && typeof p.sha256 === 'string' && SHA.test(p.sha256) && Number.isInteger(p
    .page) && p.page >= 1;
  let pages = [];
  if (rec?.id || rec?.overlay) {
    // la clé d'une fiche (procedures[id].overlay), ou celle qu'AeroDB donne avec une approche publiée en carte seule (chartOnly), cherchée dans l'index
    // la clé d'AeroDB nomme la PAGE entière, jamais son plan (chart_pages.js overlay) : le plan de la même page, rangé avant elle, ne prend pas sa place (K2752) ;
    // la clé d'une feuille gardée par la vue (layAgain) dit sa feuille (drawing « plan ») : le plan revient en plan (K1967)
    const k = rec.id ? read.procedures?.[rec.id]?.overlay : rec.overlay,
      one = k ? read.pages.find(p => p?.sha256 === k.sha256 && p.page === k.page && (p.drawing === 'plan') === (k.drawing === 'plan')) ||
      null :
      null,
      // sans clé choisie par AeroDB, TOUTES les pages calées liées à la fiche : une ligne par page, chacune son geste (la règle du lot A ; l'ergonome, 14 déc. :
      // « plusieurs pages calées » n'est jamais une cause) ; une page liée (sha256, page) est chacune de ses feuilles, son plan compris (K2752 : il n'était jamais offert)
      linked = !k && rec.id ? (read.procedures?.[rec.id]?.pages || []).flatMap(l => read.pages.filter(p => p?.sha256 === l?.sha256 && p
        .page === l?.page)) : [];
    pages = k ? (cur(one) ? [one] : []) : linked.filter(cur);
  } else {
    pages = read.pages.filter(p => cur(p) && Array.isArray(p.genres) && p.genres.includes(kind));
  }
  // les fichiers dans l'ordre où l'index les donne, les feuilles de chacun dans l'ordre des pages, le plan d'une page juste après elle. La clé d'une feuille est
  // (sha256, page, dessin) (l'ergonome, 19 déc. 2026, LFRN) : la page entière couvre son plan d'un aplat blanc (georef.blank), le plan a donc SA ligne ; dédoublonner
  // par (sha256, page) le faisait disparaître
  const first = new Map(),
    seen = new Set(),
    plan = p => p.drawing === 'plan' ? 1 : 0,
    keyOf = p => `${p.sha256}:${p.page}${plan(p) ? ':plan' : ''}`;
  pages.forEach(p => first.has(p.sha256) || first.set(p.sha256, first.size));
  pages.sort((x, y) => first.get(x.sha256) - first.get(y.sha256) || x.page - y.page || plan(x) - plan(y));
  return pages.filter(p => !seen.has(keyOf(p)) && seen.add(keyOf(p))).map(page => {
    const g = page.georef,
      cal = calOf(g);
    return {
      id: keyOf(page), // le geste, la carte posée et son échec : la feuille, jamais sa voisine de la même page
      ...namedSheet(read, page, kind),
      origin: ORIGINS.includes(g.origin) ? g.origin : '',
      cycle: typeof page.cycle === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(page.cycle) ? page.cycle : null,
      outdated: page.outdated === true,
      box: g.box.slice(),
      corners: g.corners.map(q => [q[0], q[1]]),
      blank: blankOf(g), // l'aplat blanc du second dessin (render)
      calState: cal?.state === 'automatic' || cal?.state === 'verified' ? cal.state :
        '' // l'état d'AeroDB (calageState) : la réserve de la bannière
    };
  });
}

/** De quoi nommer la feuille d'une page de l'index (sheetParts), calée ou non : sa clé, son titre lu sur la page et le nombre de pages-cartes de son fichier. */
function namedSheet(read, page, kind) {
  const t = typeof page.title === 'string' ? page.title.replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80) : '';
  return {
    sha256: page.sha256,
    page: page.page,
    sight: page.sight === 'landing' || page.sight === 'approach' ? page.sight :
    '', // « atterrissage à vue », « approche à vue » (SOG-1030) : son nom (sheetParts)
    drawing: page.drawing === 'plan' ? 'plan' : '', // la feuille plan de la page : le lien de la marque l'ouvre (SOG-0961)
    // de quoi dire le mot de sa feuille plan (planWordOf, kept_charts.js : « encart » pour une hélistation ou un encart, SOG-1000) : la sorte de sa ligne et le nom
    // de son fichier, jamais montrés
    kind: kind === 'VAC' || kind === 'VACH' ? kind : '',
    file: t,
    // les pages entières de son fichier qui sont des cartes (courantes, pas jugées « pas un plan »), calées ou non : le nom d'une feuille dit son numéro de page dès
    // qu'il y en a plusieurs, quel que soit le nombre de feuilles calées (l'ergonome, 23 déc. 2026 : jamais un rang, qui changeait quand une autre page se calait)
    sheets: new Set(read.pages.filter(p => p?.sha256 === page.sha256 && p.drawing !== 'plan' && p.state === 'current' && p.cause !==
      'not-a-map' && Number.isInteger(p.page)).map(p => p.page)).size,
    name: page.titleFrom === 'page' && t && t !== `AD-2.${page.aerodrome}` && t !== `AD-3.${page.aerodrome}` ? t : '' // jamais un nom de fichier (VAC, VACH)
  };
}

/** Les feuilles plan NON calées d'une sorte (la page `drawing: 'plan'` sans calage qu'AeroDB donne pour l'encart d'une VAC ou VACH, SOG-1000) : rien à superposer,
 *  mais chacune a sa ligne (flight_charts.js insetRows), nommée comme la feuille plan calée. */
export function insetsOf(read, kind) {
  if (read?.state !== 'ok' || !Array.isArray(read.pages)) return [];
  return read.pages.filter(p => p?.state === 'current' && p.drawing === 'plan' && !p.georef && p.cause !== 'not-a-map' && Array.isArray(p
        .genres) && p.genres.includes(kind) && typeof p.sha256 === 'string' && SHA.test(p.sha256) && Number.isInteger(p.page) && p.page >=
      1)
    .sort((x, y) => x.page - y.page).map(p => {
      const l = namedSheet(read, p, kind);
      // la cause de la feuille non calée, un code d'AeroDB (lu par uncalWhy, jamais montré tel quel) ; sans piste, la feuille d'un encart a SA clé (le critère
      // de Cartes, isInsetSheet : « pas de piste pour la caler », l'ergonome, 31 déc. 2026)
      return {
        ...l,
        cause: p.cause === 'no-thresholds' && isInsetSheet({
          drawing: l.drawing,
          kind: l.kind,
          name: l.file
        }) ? 'no-thresholds-inset' : typeof p.cause === 'string' ? p.cause : ''
      };
    });
}

/** Le nom d'une feuille à l'écran, le même sur sa ligne, sur la pastille de la carte posée et à son retour au montage (layAgain) : `title`, les mots de la carte ;
 *  `l`, la feuille d'overlaysOf ; `alone`, la seule feuille calée de sa ligne ; `kind`, la sorte de la ligne. Plusieurs feuilles : son titre lu dans l'index, sinon
 *  « {title} · page {n} » quand son fichier a plusieurs pages-cartes, n le NUMÉRO DE PAGE du PDF, celui de Maintenance › Cartes (l'ergonome, 23 déc. 2026 : avant,
 *  « feuille n », son rang parmi les feuilles calées) ; seule, les mots de la carte, avec « · page {n} » pour une VAC (VACH) dont le fichier a d'autres pages-cartes.
 *  Le plan d'une page : le nom de sa page, puis « · plan du terrain », ou « · encart » pour une hélistation ou un encart (planWordOf, SOG-1000). */
export function sheetTitle(title, l, alone, kind, desig) {
  const p = sheetParts(title, l, alone, kind, desig);
  return [p.lead, p.tail].filter(Boolean).join(' · ');
}
/** Les deux parts du nom d'une feuille (sheetTitle les joint) : `lead`, son titre lu dans l'index ou les mots de la carte ; `tail`, ce qui la distingue de ses
 *  sœurs — « page {n} », « plan du terrain » — que la pastille ne coupe jamais ; `generic`, vrai quand `lead` n'est que les mots de la carte (la pastille d'une VAC
 *  les tait : son genre est déjà dit, l'ergonome, 23 déc. 2026) ; `short`, le nom de la pastille, qui suit le genre : la DÉSIGNATION de la procédure (`desig`, le
 *  champ de sa fiche : « RNP RWY 05 ») quand `lead` n'est que nos mots autour d'elle (« Approche RNP RWY 05 » : « Approche » après « IAC » redit le genre,
 *  l'ergonome, 23 déc. 2026) ; un titre lu dans l'index (un titre d'éditeur) reste entier, on n'y retire jamais un mot. */
export function sheetParts(title, l, alone, kind, desig = '') {
  // the one place where a sheet gets its name: a landing or an approach page (`sight`, SOG-1030) replaces OUR words of the kind, never a title read on the page
  const own = l.sight === 'landing' ? TX.flChartLanding[kind] : l.sight === 'approach' ? TX.flChartApproach[kind] : null,
    words = own && title === tt(TX.flChartKind[kind]) ? tt(own) : title,
    lead = !alone && l.name ? l.name : words,
    num = alone ? l.sheets > 1 && (kind === 'VAC' || kind === 'VACH') : !l.name && l.sheets > 1;
  return {
    lead,
    tail: sheetPieces({
      page: l.page,
      drawing: l.drawing,
      kind: l.kind,
      name: l.file
    }, num, tt).join(' · '),
    generic: lead === words,
    short: lead === words && desig ? desig : lead
  };
}

/** Le libellé d'une feuille à l'écran, en deux morceaux (l'ergonome, 23 déc. 2026) : `a`, CE QUE C'EST (du HTML déjà échappé : la pastille y met le terrain et le
 *  genre, la liste le nom) ; `b`, QUELLE FEUILLE (« page 2 · plan du terrain », sheetParts tail). Une ligne quand ils tiennent ; sinon `b` passe à la ligne, ENTIER, et
 *  les points de suspension ne mangent que `a`. La mise en page seule en décide (style.js .mp-sn), aucune mesure : la hauteur est celle du geste, rien ne saute
 *  après. Le « · » qui les sépare tombe hors de la boîte quand `b` commence une ligne ; il est muet pour un lecteur d'écran (aria-hidden), qui lit les deux
 *  morceaux l'un après l'autre. */
export const sheetLabelHtml = (a, b) =>
  `<span class="mp-sn"><span class="mp-sn-i"><span class="mp-sn-a">${a}</span>${b ? `<span class="mp-sn-b"><span class="mp-sn-d" aria-hidden="true"> · </span>${esc(b)}</span>` : ''}</span></span>`;

/** Superposer est offert : AeroDB sait donner l'original (le poste, non appairé : chartPages l'a déjà dit en répondant « ok »). */
export const canLay = () => typeof S?.ctx?.aerodb?.chartOriginal === 'function';

/** Toucher « Superposer » ou « Retirer » d'une ligne (rows : les lignes du bloc, { title, lay }) : la même carte retirée, une autre posée à sa place. */
export function layTap(id, rows, done) {
  const row = rows.find(r => r.lay?.id === id);
  if (!row) return;
  if (S.laid?.id === id) return unlay(done);
  unlay();
  S.layFail?.delete(id); // un nouvel essai : la ligne « original absent » part, elle revient si l'original manque encore
  S.layWant = null; // un geste du pilote : « Réessayer » de la note du lanceur ne repose plus une carte d'avant
  lay(row, done); // SOG-0967 : la caméra ne bouge pas (« Voir » cadre, à la demande du pilote)
}

/** Poser une carte : la pastille tout de suite, puis l'original lu, dessiné et placé. */
function lay(row, done) {
  const L = {
    ...row.lay,
    title: row.title,
    parts: row.parts || null, // les parts de son nom (sheetParts) : la pastille les prend telles quelles
    kind: row.kind,
    icao: row.icao, // la carte dans Cartes (le lien de la marque, SOG-0961)
    url: row.url, // le lien d'origine : « rouvrez » d'un original absent (fail)
    row, // la ligne, reposée par « Réessayer » de la note du lanceur (fail 'down')
    head: [row.icao, SHORT[row.kind] || row.kind].filter(Boolean).join(' · '),
    state: 'loading',
    ctrl: new AbortController(),
    pic: null,
    done // le redessin du bloc (« Superposer » ou « Retirer » de la ligne)
  };
  S.laid = L;
  missionLine(true);
  chipDraw();
  done();
  S.laidChanged?.(); // SOG-0966 : la Carte garde la clé dans sa vue (view_state.js) ; Maintenance › Cartes ne pose pas de crochet
  load(S, L, done);
}

/** SOG-0966 (l'ergonome, 18 déc. 2026) : la carte posée d'un montage précédent, reposée au montage par sa clé { icao, sha256, page } (view_state.js, lue comme
 *  une entrée non fiable). La clé est cherchée dans l'index des pages lu sur CE poste (chartPages) : une page courante, calée, au cadre complet — le calage en
 *  vigueur aujourd'hui, jamais un calage gardé. Absente de l'index (fichier remplacé, page plus calée), sans index, appairé : rien n'est posé, sans un mot. La
 *  caméra ne bouge pas (SOG-0967) ; la fiche ouverte ne revient pas. */
export async function layAgain(key) {
  const me = S,
    A = me?.ctx?.aerodb;
  if (!key || me.laid || !canLay() || typeof A?.chartPages !== 'function') return;
  const read = await Promise.resolve().then(() => A.chartPages(key.icao)).catch(() => null);
  if (S !== me || me.laid) return; // démontée, ou une carte posée par le pilote entre-temps : la sienne reste
  // la clé COMPLÈTE : une page a parfois deux feuilles (la page entière, puis son plan : même sha256, même page) — la feuille posée, jamais sa voisine
  const sheets = read?.state === 'ok' && Array.isArray(read.pages) ? read.pages.filter(p => p?.sha256 === key.sha256 && p.page === key
      .page && (p
        .drawing === 'plan' ? 'plan' : '') === key.drawing) : [],
    one = overlaysOf({
      ...read,
      pages: sheets
    }, '', {
      overlay: {
        sha256: key.sha256,
        page: key.page,
        drawing: key.drawing
      }
    })[0];
  if (!one) return;
  const page = sheets[0],
    kind = ['VAC', 'VACH', 'ADC', 'GMC', 'APDC', 'IAC', 'SID', 'STAR'].find(g => Array.isArray(page?.genres) && page.genres.includes(
      g)) ||
    '',
    words = TX.flChartKind[kind] ? tt(TX.flChartKind[kind]) : kind || key.icao,
    // une carte de terrain (VAC, ADC…) : le nom de sa ligne (sheetTitle), sa page comprise — une pastille sans elle ne disait plus laquelle des feuilles était posée
    proc = ['IAC', 'SID', 'STAR'].includes(kind) || !TX.flChartKind[kind],
    // les feuilles de la sorte dans l'index ENTIER (one n'a vu que la sienne : ses pages-cartes, et si elle est seule)
    all = proc ? [] : overlaysOf(read, kind, null);
  lay({
    lay: one,
    icao: key.icao,
    kind,
    title: proc ? one.name || words : sheetTitle(words, all.find(l => l.id === one.id) || one, all.length < 2, kind),
    ...(proc ? {} : {
      parts: sheetParts(words, all.find(l => l.id === one.id) || one, all.length < 2, kind)
    })
  }, () => {});
}

/** À l'écran étroit seulement (le seuil du cadre, 760 px et moins), poser une carte replie la fenêtre de la mission à sa ligne de titre ; retirer la
 *  carte lui rend l'état qu'elle avait avant (l'ergonome, 16 déc. 2026, K1861). Repliée par le pilote (« − », la fenêtre cachée), absente ou posant sa
 *  question d'abandon, elle ne bouge pas ; un geste du pilote sur la fenêtre (« + », « − ») la lui rend, et retirer la carte ne la touche plus. Sur
 *  grand écran, rien ne bouge. La fenêtre se redessine par S.mbarRefill (mission_view.js bannerFill : ce bloc, lu aussi par Maintenance › Cartes,
 *  n'importe pas la Carte). */
function missionLine(laying) {
  if (laying ? S.mbarLine || S.mbarFold || S.mbarAsk || !S.mbarEl || S.mbarEl.hidden || !matchMedia('(max-width: 760px)').matches : !S
    .mbarLine)
    return;
  S.mbarLine = laying;
  S.mbarRefill?.();
}

/** Retirer la carte posée (la source et sa couche, le dessin rendu à la mémoire, la pastille). */
export function unlay(done) {
  const L = S?.laid;
  if (!L) return;
  S.laid = null;
  missionLine(false);
  S.laidChanged?.(); // SOG-0966 : retirer la carte l'efface de la vue gardée
  L.ctrl.abort();
  L.handle?.remove();
  S.ctx?.dismissNote?.(AWAY); // « Carte posée hors de l'écran » ne tient plus
  if (L.pic) L.pic.canvas.width = 0;
  L.pic = null;
  chipDraw();
  done?.();
}

/** Les refus de la route de l'original (AeroDB.chartOriginal) qui disent que l'original de CETTE page n'est pas, ou plus, sur ce poste : le fichier manque, l'index ne
 *  le connaît plus, ou il a changé depuis la lecture. Rouvrir la carte le fait garder de nouveau par le lanceur ; SOG-0999 : « Superposer » le reprend d'office (refetch). */
const ABSENT = ['not-on-disk', 'unknown', 'hash-mismatch'];
/** Le lanceur ne répond pas (AeroDB.chartOriginal : 'unavailable', ou une exception) : ce n'est pas la carte qui est illisible. Le 403 des gardes ('refused') n'en est pas : il reste
 *  « Carte illisible » (l'ergonome, 19 déc. 2026 : lui dire « relancez-le » serait faux). */
const DOWN = ['unavailable'];

/** L'échec, la pastille retirée (l'ergonome, 19 déc. 2026 : trois échecs, trois phrases ; « Superposer » reste offert, jamais éteint) :
 *  'absent' — l'original absent de ce poste : la ligne de la carte le dit, avec « rouvrez » en lien (S.layFail, lu par flight_charts.js rowHtml ; pas de note en double) ;
 *  'down' — le lanceur ne répond pas : la note du cadre (ctx.sayLauncher, « Le lanceur du poste ne répond pas : relancez-le, puis réessayez. », UNE note pour plusieurs échecs) ; son
 *  « Réessayer », le lanceur retrouvé, repose la DERNIÈRE carte qui a échoué ainsi, sans autre geste, si aucune carte n'a été posée entre-temps (S.layWant) ;
 *  'bad' — tout autre refus, une page que pdf.js ne dessine pas, : « Carte illisible » (since 21 Dec 2026 the background no longer refuses a chart read: the Map paints it on its own canvas, put). */
function fail(L, done, why = 'bad') {
  if (S?.laid !== L) return;
  S.layFail ??= new Map();
  if (why === 'absent') S.layFail.set(L.id, L.url);
  else S.layFail.delete(L.id);
  unlay(done);
  if (why === 'down') {
    const me = S;
    S.layWant = L.id;
    // sans ctx.sayLauncher (un cadre plus ancien) : la phrase d'avant
    if (S.ctx?.sayLauncher?.('down', {
        retry: () => S === me && !S.laid && S.layWant === L.id && (S.layWant = null, lay(L.row, L.done))
      })) return;
  }
  if (why !== 'absent') S.ctx?.notify?.(tt(TX.flLayBad), 'warn', {
    key: 'maps-chart-laid'
  });
}

/** SOG-0999 (l'utilisateur, 31 déc. 2026, LF304 : « original absent » sur les deux VACH, rien de posé) : l'original absent de ce poste est repris d'office, UNE fois par geste
 *  « Superposer » (un `L` par geste), par le chemin d'une carte touchée — le même `prepare` du lanceur qu'AeroDB.openChart, sans onglet (AeroDB.keepChart) ; la ligne dit
 *  « reprise en cours… » (S.layRefetch, flight_charts.js), sans lien ni bouton. Rend vrai quand le lanceur l'a gardée (l'original relu une fois) ; faux sinon : la ligne
 *  d'échec (fail 'absent'), jamais un nouvel essai, jamais une boucle. Sans keepChart (un AeroDB plus ancien, un appareil appairé) : faux tout de suite. */
async function refetch(me, L) {
  const A = me.ctx?.aerodb;
  if (L.refetched || !L.url || typeof A?.keepChart !== 'function') return false;
  L.refetched = true;
  S.layRefetch = L.id;
  L.done?.();
  const k = await Promise.resolve().then(() => A.keepChart(L.url)).catch(() => null);
  if (S !== me) return false;
  if (S.layRefetch === L.id) S.layRefetch = null;
  if (S.laid !== L) return L.done?.(), false;
  if (k?.ok !== true) return false;
  L.done?.();
  return true;
}

/** Lire l'original (AeroDB.chartOriginal), le dessiner et le poser ; « busy » redemandé plus tard tant que la pastille est là. */
async function load(me, L, done) {
  const A = me.ctx?.aerodb;
  for (let n = 0;; n++) {
    if (S !== me || S.laid !== L) return;
    const r = canLay() ? await Promise.resolve().then(() => A.chartOriginal(L.sha256, L.page, {
      signal: L.ctrl.signal
    })).catch(() => ({
      ok: false,
      error: 'unavailable' // une exception de la lecture : le lanceur n'a pas répondu
    })) : null;
    if (S !== me || S.laid !== L) return;
    if (r?.ok === false && r.error === 'busy') {
      await sleep(BUSY_MS[Math.min(n, BUSY_MS.length - 1)]);
      continue;
    }
    if (r?.ok !== true && ABSENT.includes(r?.error) && await refetch(me, L)) continue;
    if (r?.ok !== true || !(r.bytes instanceof ArrayBuffer) || !r.bytes.byteLength || r.bytes.byteLength > MAX_BYTES) return fail(L,
      done, ABSENT.includes(r?.error) ? 'absent' : DOWN.includes(r?.error) ? 'down' : 'bad');
    let pic = null;
    try {
      pic = await render(r.bytes, L);
    } catch {
      pic = null;
    }
    if (S !== me || S.laid !== L) {
      if (pic) pic.canvas.width = 0;
      return;
    }
    if (!pic) return fail(L, done);
    L.pic = pic;
    put();
    placed(L, done);
    return;
  }
}

/** La carte posée : la pastille le dit, le bloc se redessine, et la note « hors de l'écran » si elle l'est. */
function placed(L, done) {
  L.state = 'on';
  chipDraw();
  done();
  awayNote(L);
}

/** pdf.js du dépôt, chargé à la demande (le poste seul : jamais dans le service worker). */
async function pdfjs() {
  const base = new URL('../../shared/vendor/pdfjs/', import.meta.url).href,
    lib = await import(`${base}pdf.min.mjs`);
  if (lib.GlobalWorkerOptions.workerSrc !== `${base}pdf.worker.min.mjs`) lib.GlobalWorkerOptions.workerSrc = `${base}pdf.worker.min.mjs`;
  return lib;
}

/** Les octets dessinés par pdf.js, le cadre de l'index posé sur le canevas par la transformation de la page, puis cette partie rognée : { canvas, coordinates }
 *  (les coins [lon, lat] du haut-gauche, haut-droit, bas-droit et bas-gauche du dessin, ce que veut une source « canvas »). */
export async function render(bytes, L) {
  const lib = await pdfjs(),
    task = lib.getDocument({
      data: bytes,
      isEvalSupported: false,
      enableScripting: false,
      enableXfa: false,
      disableAutoFetch: true,
      disableStream: true,
      disableRange: true,
      useSystemFonts: false,
      stopAtErrors: true
    });
  try {
    const doc = await task.promise;
    if (L.page > doc.numPages) return null;
    const page = await doc.getPage(L.page),
      one = page.getViewport({
        scale: 1
      }),
      scale = Math.min(MAX_SCALE, Math.sqrt(MAX_PX / Math.max(1, one.width * one.height))),
      vp = page.getViewport({
        scale
      }),
      cv = document.createElement('canvas');
    cv.width = Math.max(1, Math.floor(vp.width));
    cv.height = Math.max(1, Math.floor(vp.height));
    await page.render({
      canvasContext: cv.getContext('2d'),
      viewport: vp,
      annotationMode: lib.AnnotationMode?.DISABLE ?? 0
    }).promise;
    // le second dessin d'une VAC (le plan d'aérodrome imprimé sous la carte) : couvert d'un APLAT BLANC sans bord, la couleur du papier, dans le dessin
    // même — il suit donc la transparence de la carte posée (l'utilisateur, 14 déc. : « un blanc. plus simple, plus efficace »)
    const g2 = cv.getContext('2d');
    g2.fillStyle = '#ffffff';
    for (const [bx0, by0, bx1, by1] of Array.isArray(L.blank) ? L.blank : []) {
      const q = [vp.convertToViewportPoint(bx0, by0), vp.convertToViewportPoint(bx1, by1)];
      g2.fillRect(Math.min(q[0][0], q[1][0]), Math.min(q[0][1], q[1][1]), Math.abs(q[1][0] - q[0][0]), Math.abs(q[1][1] - q[0][1]));
    }
    // le cadre : (x0, y0), (x1, y0), (x1, y1), (x0, y1) de l'espace utilisateur, dans l'ordre des coins de l'index
    const [x0, y0, x1, y1] = L.box,
      pts = [
        [x0, y0],
        [x1, y0],
        [x1, y1],
        [x0, y1]
      ].map(([x, y]) => vp.convertToViewportPoint(x, y)),
      xs = pts.map(p => p[0]),
      ys = pts.map(p => p[1]),
      left = Math.max(0, Math.floor(Math.min(...xs))),
      top = Math.max(0, Math.floor(Math.min(...ys))),
      right = Math.min(cv.width, Math.ceil(Math.max(...xs))),
      bottom = Math.min(cv.height, Math.ceil(Math.max(...ys))),
      w = right - left,
      h = bottom - top;
    if (!(w >= 2 && h >= 2)) {
      cv.width = 0;
      return null;
    }
    const out = document.createElement('canvas');
    out.width = w;
    out.height = h;
    out.getContext('2d').drawImage(cv, left, top, w, h, 0, 0, w, h);
    cv.width = 0;
    // chaque coin du dessin rogné reçoit le coin de l'index qui y tombe (la rotation de la page les a peut-être permutés)
    const nearest = (cx, cy) => pts.reduce((b, p, i) => Math.hypot(p[0] - cx, p[1] - cy) < Math.hypot(pts[b][0] - cx, pts[b][1] - cy) ?
        i : b, 0),
      at = [nearest(left, top), nearest(right, top), nearest(right, bottom), nearest(left, bottom)];
    if (new Set(at).size !== 4) {
      out.width = 0;
      return null;
    }
    return {
      canvas: out,
      coordinates: at.map(i => L.corners[i].slice())
    };
  } finally {
    task.destroy();
  }
}

/** The chart laid on the Map: no longer a layer of MapLibre (everything the Map paints went over it) but its own canvas between the base's and the pilot's
 *  (laid_split.js, painted by draw.js at each full drawing and each image of a gesture; the ergonomist, 21 Dec 2026); its opacity is the style of that canvas
 *  (the slider repaints nothing). Maintenance › Cartes keeps its layer of MapLibre (lib/map_base.js layCanvas). Always true: nothing to refuse any more —
 *  a change of the background's style does not lose it (layRestore, which laid it again on a new style, is gone). */
export function put() {
  const L = S?.laid;
  if (!L?.pic) return true;
  L.handle = {
    setOpacity: o => {
      if (S?.chartCv) S.chartCv.style.opacity = String(o);
    },
    setCoordinates: c => {
      L.pic.coordinates = c;
      layHooks.draw();
    },
    remove: () => {
      layHooks.off();
      layHooks.draw();
    }
  };
  layHooks.draw();
  return true;
}

/** La pastille de la carte posée, en haut à gauche de la carte (la maquette) : son titre, « périmé » s'il l'est, « calage automatique, à vérifier » pour un calage
 *  automatique (les marques passent sous le titre quand la place manque), « × » qui la retire ; en seconde ligne, toujours visible tant qu'une carte est posée, le
 *  curseur d'opacité commun (l'ergonome, 16 déc. 2026 : sans libellé écrit, « Opacité de la carte » pour le lecteur d'écran ; la Carte de mission l'a aussi). La
 *  ligne du titre est réécrite à chaque changement, le curseur jamais : un geste en cours n'est pas interrompu par un dessin. */
export function chipDraw() {
  const box = S?.box;
  if (!box) return;
  let el = box.querySelector(':scope > .mp-lay-chip');
  const L = S.laid;
  if (!L) {
    el?.remove();
    return;
  }
  if (!el) {
    el = document.createElement('div');
    el.className = 'mp-lay-chip';
    const row = document.createElement('div');
    row.className = 'mp-lay-r';
    el.append(row);
    el.addEventListener('click', e => {
      if (e.target.closest('[data-lay-off]')) unlay(S?.laid?.done);
      else if (e.target.closest('[data-lay-go]')) layGo();
    });
    const op = opacitySlider(el, {
      name: tt(TX.layOpacity),
      lang: () => S?.ctx?.lang?.() || 'fr',
      value: layOpacity(),
      className: 'mp-lay-op',
      onChange: v => {
        S.layOpacity = v;
        S.laid?.handle?.setOpacity?.(v);
        clearTimeout(S.layOpSave);
        S.layOpSave = setTimeout(() => S && saveUi(), 400); // gardée sur l'appareil, une fois le geste posé
      }
    });
    // le geste sur le curseur reste au curseur : ni la carte dessous (glisser, zoomer), ni « Voir » ni « × »
    for (const t of ['pointerdown', 'mousedown', 'touchstart', 'wheel', 'dblclick', 'click']) op.el.addEventListener(t, e => e
      .stopPropagation(), {
        passive: true
      });
    box.append(el);
  }
  const marks =
    `${L.outdated ? `<span class="mp-lay-old">${esc(tt(TX.procStale))}</span>` : ''}${reserveOf(L) ? chartsAnchor(tt(reserveOf(L)), { icao: L.icao, sha: L.sha256, page: L.page, drawing: L.drawing }, { cls: 'mp-lay-auto', data: 'data-lay-cal' }) : ''}`, // SOG-0961 : la marque EST le lien vers cette carte dans Maintenance › Cartes, pas un mot de plus ; le texte nu là où Cartes n'est pas atteignable
    // ce que c'est : le terrain, le genre, le nom — que l'on tait quand il ne fait que redire le genre (une VAC sans titre propre : « LFXC · VAC ») ; puis quelle
    // feuille (« page 2 · plan du terrain »), entière, à la ligne si elle ne tient pas (sheetLabelHtml, l'ergonome, 23 déc. 2026)
    P = L.parts,
    bare = !!P && P.generic && (L.kind === 'VAC' || L.kind === 'VACH'),
    name = bare ? '' : P ? P.short || P.lead : L.title,
    what = [L.head ? `<span class="mp-lay-k">${esc(L.head)}</span>` : '', name ? `<span class="mp-lay-n">${esc(name)}</span>` : ''].filter(Boolean).join(' · '),
    html = `<span class="mp-lay-c"><button type="button" class="mp-lay-t" data-lay-go title="${esc(tt(TX.flLaySeeTip))}">${sheetLabelHtml(what, P?.tail || '')}</button>${marks ? `<span class="mp-lay-m">${marks}</span>` : ''}</span><button type="button" data-lay-off aria-label="${esc(tt(TX.flLayOff))}">×</button>`;
  el.dataset.state = L.state;
  const row = el.querySelector(':scope > .mp-lay-r');
  if (row.dataset.html !== html) {
    row.dataset.html = html;
    row.innerHTML = html;
  }
  chipsTop();
}

/** Les pastilles du haut de la carte, la carte posée puis la procédure consultée (consult.js), sous la fenêtre de la mission quand elle est là :
 *  elle les couvrait sur une carte de mission, et « Voir », « × » et le curseur ne se touchaient plus (l'ergonome, 16 déc. 2026, K1860). La fenêtre
 *  repliée ou absente : en haut de la carte (la règle de style). Appelée quand une pastille ou la fenêtre se redessine ; la largeur suit (chipFit), sauf pour `fit` faux : la procédure consultée se replace à chaque
 *  dessin de la carte, sans relire tous les boutons de l'écran. */
export function chipsTop(fit = true) {
  const box = S?.box;
  if (!box) return;
  const mb = S.mbarEl && !S.mbarEl.hidden && S.mbarEl.parentElement === box ? S.mbarEl : null,
    lay = box.querySelector(':scope > .mp-lay-chip'),
    cs = box.querySelector(':scope > .mp-cs-chip'),
    under = e => `${e.offsetTop + e.offsetHeight + 6}px`,
    put = (e, top) => {
      if (e && e.style.top !== top) e.style.top = top;
    };
  put(lay, mb ? under(mb) : '');
  put(cs, lay ? under(lay) : mb ? under(mb) : '');
  if (fit) chipFit();
}

/** Les bornes [[ouest, sud], [est, nord]] des quatre coins de la carte posée. */
function laidBounds(L) {
  const lo = L.corners.map(c => c[0]),
    la = L.corners.map(c => c[1]);
  return [
    [Math.min(...lo), Math.min(...la)],
    [Math.max(...lo), Math.max(...la)]
  ];
}

/** La carte posée est-elle au moins en partie dans la vue ? (la boîte de ses coins contre celle de la vue) */
export function laidSeen(L = S?.laid) {
  const m = S?.map;
  if (!L || !m?.getBounds) return true;
  const v = m.getBounds(),
    [
      [w, s],
      [e, n]
    ] = laidBounds(L);
  return !(e < v.getWest() || w > v.getEast() || n < v.getSouth() || s > v.getNorth());
}

/** Ce que la planche ne doit pas rencontrer (l'ergonome, 14 déc. : « le bord nord de la planche passe derrière le bandeau ») : la hauteur du BANDEAU de la carte posée en haut de la carte et celle de la
 *  FEUILLE visible en bas (au téléphone : de sa poignée au bas de la carte ; sans poignée à l'écran, rien), en pixels de la carte, plus `edge` de marge (30 px au
 *  cadrage de « Voir ») ; la marge seule à gauche et à droite. Chaque marge est bornée à 40 % de la carte, pour que le cadrage reste possible. */
function framePad(edge = 30) {
  const m = S?.map,
    r = m?.getContainer?.().getBoundingClientRect(),
    chip = S?.box?.querySelector(':scope > .mp-lay-chip')?.getBoundingClientRect(),
    grip = S?.gripEl?.getBoundingClientRect();
  if (!r || !(r.height > 0)) return {
    top: edge,
    bottom: edge,
    left: edge,
    right: edge
  };
  const top = chip && chip.height > 0 ? Math.max(0, chip.bottom - r.top) : 0,
    bottom = grip && grip.width > 0 && grip.top > r.top ? Math.max(0, r.bottom - grip.top) : 0,
    cap = v => Math.min(v + edge, Math.floor(r.height * 0.4));
  return {
    top: cap(top),
    bottom: cap(bottom),
    left: edge,
    right: edge
  };
}

/* SOG-0967 (l'utilisateur, woyczek/flight_planner#1, 18 déc. 2026 : « Ne pas recentrer la carte (zoom surtout) si on clique sur « afficher en transparence » /
 * « ne plus afficher en transparence ». Ça nuit à l'ergonomie. ») : poser ou retirer une carte garde la caméra telle quelle, centre et zoom — le cadrage à la pose
 * (l'ergonome, 14 déc.) est retiré. Cadrer reste un geste du pilote : « Voir » de la pastille (layGo) ; posée entièrement hors de l'écran, la note « Carte posée
 * hors de l'écran. » le propose (awayNote). */

/** Amener la vue sur la carte posée : un geste du pilote (la Carte ne revient plus d'elle-même sur le vol, comme après un déplacement à la main). */
export function layGo() {
  const L = S?.laid,
    m = S?.map;
  if (!L || !m) return;
  S.userMoved = true;
  S.ctx?.dismissNote?.(AWAY);
  m.fitBounds(laidBounds(L), {
    padding: framePad(),
    animate: false
  });
}

/** Posée entièrement hors de l'écran : la note flottante et son action « Voir » (la vue ne saute jamais seule). */
function awayNote(L) {
  if (S?.laid !== L || laidSeen(L)) return;
  S.ctx?.notify?.(tt(TX.flLayAway), 'info', {
    key: AWAY,
    action: {
      label: tt(TX.flLaySee),
      run: () => S?.laid === L && layGo()
    }
  });
}

/** La pastille s'arrête avant le premier bouton visible à sa droite sur sa hauteur (les boutons de la carte, celui du plein écran quand il paraît) : son titre
 *  se coupe (« … ») plutôt que de passer dessous ; refait à chaque dessin du suivi. */
export function chipFit() {
  const el = S?.box?.querySelector(':scope > .mp-lay-chip');
  if (!el) return;
  const r = el.getBoundingClientRect(),
    b = S.box.getBoundingClientRect();
  let right = b.right - 10;
  for (const x of document.querySelectorAll('button, a[href], [role="button"]')) {
    if (el.contains(x) || !x.offsetParent) continue;
    const q = x.getBoundingClientRect();
    // sur toute la hauteur de la pastille : la ligne du curseur compte (l'ergonome, 16 déc. 2026)
    if (q.bottom > r.top && q.top < Math.max(r.bottom, r.top + 48) && q.left > r.left + 40 && q.left < right && q.right > b.left) right = q
      .left;
  }
  const w = `${Math.max(120, Math.floor(right - 8 - r.left))}px`;
  if (el.style.maxWidth !== w) el.style.maxWidth = w;
}
