// V3 data — la carte du monde, les paquets de pays et la fiche d'un pays (SOG-0262) : l'entrée de la base. La carte dessine les contours des pays (ceux d'aerodb : ctx.aerodb.zoneOutlines) en SVG, cadrée sur la couverture ; les paquets sont la liste principale,
// chacun avec son état résumé, un seul ouvert à la fois ; un toucher sur un pays (de la carte ou d'un paquet) ouvre sa fiche (à droite de la carte en large, en plein écran au téléphone). Lot A : la fiche se lit (les faits du pays — construit, publié —, puis pour chaque
// source son « téléchargé » et l'inventaire de ses fichiers). Lot B : la fiche est l'endroit où l'on agit — « Mettre à jour ce pays », « Prendre le fichier téléchargé » (geste secondaire quand un fichier est vu dans Téléchargements : « Mettre à jour ce pays » est le principal, en tête de la fiche) et « Choisir le fichier… » —, et « ce qui reste à faire
// ce mois-ci » (todo.js) se lit sous la carte. Rien ici n'écrit dans data/ ; les lectures du lanceur (base/cycle, base/coverage) sont des travaux en lecture seule, passés l'un après l'autre (state.js : serial), à l'ouverture et après chaque opération.
import * as M from './model.js';
import {
  pdfEnrIds,
  sourcesIndex
} from './sources_index.js';
import {
  TX
} from './texts.js';
import {
  fmtDateZ
} from '../../frame/lib/time.js'; // heures en UTC (« 16:30Z »)
import {
  staleCycleOf,
  staleText,
  endKey,
  asksGesture,
  dayText
} from './zone_stale.js'; // SOG-0735 (2) : la phrase des voies et points périmés, la même que sous la route de Carburant
import {
  busyNow,
  catSource,
  count,
  dateText,
  dateWords,
  esc,
  frozen,
  kind,
  lang,
  li,
  pickSource,
  ROUTE,
  runText,
  S,
  handFileCount,
  launcherState,
  serial,
  tt,
  untilPlace
} from './state.js';
import {
  chap
} from './chapters.js'; // le niveau de chaque chapitre : meta.js (LEVELS), rien n'est dessiné au-dessus du niveau de la page
import {
  buildZones,
  cardAreaHtml,
  gateOf,
  greyOnce,
  opAreaHtml,
  personalPicked,
  renderBuild,
  sourcesWhy
} from './panels.js';
import {
  progressHtml,
  progressOn,
  threadHtml,
  bigHtml
} from './zoneop.js';
import {
  dataSheetHtml,
  countLineHtml,
  familiesHtml,
  layerRadioHtml,
  legendItemsHtml,
  legendListHtml,
  pathStep,
  pathTip,
  readersBusy,
  readersOn,
  sheetHtml as readersSheetHtml,
  subtitleHtml,
  summaryHtml as readersSummaryHtml,
  titleHtml as readersTitleHtml
} from './readers.js'; // SOG-0754 : le calque « Lecteurs » de la carte
import {
  newerOf
} from './model_scope.js'; // ce que base/scope dit des voies plus récentes d'une zone (la fin de la phrase « périmé » de sa fiche)
import {
  forgetScope,
  scopeCountHtml,
  scopeLegendHtml,
  scopeMoreHtml,
  scopeOn,
  scopeMixed,
  scopeStep,
  scopeTitleHtml,
  wantScope
} from './scope.js'; // SOG-0754, lot 2 : l'état de ce poste, type par type (base/scope)
import {
  nasrHint,
  refreshStatus,
  statusKnown,
  missingWord,
  needsFileOf,
  waitingFileOf,
  zoneMsgHtml,
  zoneReasons,
  zoneStateHtml
} from './status.js';
import {
  loadOutlines
} from './zonemap.js';
import {
  framesOf
} from './mapview.js';
import {
  hatchDefsHtml
} from './hatch.js';
import {
  HATCH_PX,
  unitsPerPx
} from './model_mapview.js';
import {
  BE_PAGE,
  BE_PDF,
  BE_SOURCE,
  tickOf as beTick
} from './belgium.js';
import {
  packAddHtml,
  packUpdateHtml
} from './packs.js';
import {
  updateGate
} from './update.js';
import {
  uploadHtml,
  zoneUploadOff
} from './upload.js';
import {
  waysFor
} from './ways.js';
import {
  noFileWhy,
  waysHeader
} from './ways_line.js'; // le pli des voies d'une source : le titre est la ligne du régime (le gabarit : ways.js)
import {
  collectHtml,
  isCollection,
  wantCollect
} from './collect.js'; // SOG-0741 : la collecte d'une source à plusieurs PDF (la Finlande)
import {
  eadBlocked,
  eadConfigured,
  eadSuspendedLine,
  eadHtml,
  eadReadable,
  eadRegimeLine,
  eadZoneConn,
  eadZonePlan,
  eadZoneUnread,
  nameOf as eadName,
  wantEad,
  wantEadPlan,
  wantEadZone
} from './ead.js'; // SOG-0745 : la source prise par le geste EAD (la Lituanie)
import {
  DIRCAM_MEMBER,
  DIRCAM_SOURCE
} from './zipmember.js';
import {
  todoHtml,
  todoStateOf
} from './todo.js';
import {
  lcInit,
  natAge,
  natRead,
  natStateWord
} from './later.js';
import {
  forgetSetStates,
  setStatesIdle,
  wantSetStates
} from './setstate.js';
import {
  forgetPlan,
  planKnown,
  publishGate,
  publishReason,
  wantPlan
} from './publish.js';
import {
  addZones,
  refreshFoldStates,
  removeZones
} from './screen.js';
import {
  busyCardHtml,
  deferredText,
  greyBusyHtml
} from './busy.js';
import {
  selBarHtml
} from './select.js';

/** L'état propre à cet écran, créé au montage : le pays survolé, le paquet ouvert, la fiche ouverte (et d'où), la vue du monde, la légende dépliée, les chemins SVG gardés, les lectures du lanceur (la liste du cycle d'un pays, celle de tout le cycle, les procédures), la source du dernier geste de fichier de chaque pays. */
export const cwInit = () => ({
  lc: lcInit(), // les blocs repliés sous « Publier » : plis ouverts et lecture des routes NAT (later.js)
  hover: null,
  sel: new Set(), // les pays choisis sur la carte (select.js) : Maj + clic, rectangle ; vidée après le geste
  rect: null, // le rectangle de sélection en cours (select.js)
  grp: null,
  rowsOpen: new Set(), // SOG-0918 : les lignes d'État dépliées dans un paquet ouvert (l'identifiant de la zone)
  home: false, // « Recentrer sur ma couverture » touché : la carte montre la couverture même si un groupe est ouvert (rouvrir un groupe le cadre de nouveau)
  view: null, // le zoom et le déplacement de la carte : { box, key } (mapview.js), null : le cadre de départ
  older: new Map(), // SOG-0735 (2) : zone → { phase: 'reading' | 'ready', stale } : les sortes de la zone lues à un cycle plus ancien (aerodb.staleOf), lues à l'ouverture de sa fiche
  thread: new Map(), // le fil de la dernière opération de chaque pays (zoneop.js) : identifiant → { state, steps, bilan, why }
  todoOpen: false, // le bloc « À faire ce mois-ci » : replié d'origine
  waysShut: new Set(), // les sources dont la personne a refermé le pli des voies (ouvert d'origine : ce qu'il tient se voyait déjà sans pli)
  sheet: null,
  opener: '',
  world: false,
  legend: false,
  doneOpen: false,
  hand: new Map(),
  recv: new Map(), // les fichiers que le lanceur vient de recevoir par « Choisir le fichier… » : « zone/source » → { name, size, at } ; la ligne du fichier dit « reçu » jusqu'à ce que la lecture suivante du pays dise autre chose (le fichier n'y est plus vu)
  paths: new Map(),
  pathsFor: null,
  layer: 'data', // SOG-0754 : le calque de la carte, 'data' (Données) ou 'readers' (Lecteurs : l'avancement des lecteurs officiels, readers.js)
  fam: 'all', // la famille de lecteurs choisie dans « Lecteurs » (les pastilles), 'all' ou l'identifiant d'une famille
  rd: null, // le relevé des lecteurs (frame/aerodb/reader_progress.json) : { state: 'loading' | 'ready' | 'none', rd }
  rdOpen: new Set(), // les lignes dépliées du résumé « Par type de lecteur »
  rdLeg: null, // l'entrée de la légende dépliée (le pas de teinte dont on lit les États)
  cycle: null,
  todo: null,
  last: null, // le journal du lanceur (base/last) : { state ('loading' | 'ready' | 'busy' | 'unread' | 'none'), data (M.lastOf), dirty } : le fil de la dernière opération d'un pays y est lu
  proc: null
});
/** Les paquets régionaux lisibles, ceux qui ont au moins un pays connu de la suite : [{ pack, known, state }]. */
function packList() {
  const d = S.d;
  if (!Array.isArray(d?.packs) || !Array.isArray(d.zones)) return [];
  return d.packs.filter(p => p.kind === 'region' && !p.empty && p.zones.length).map(p => ({
    pack: p,
    state: M.packState(p, d.zones, d.cov.ids),
    rows: M.packRows(p, d.zones, d.cov.ids, sourcesIndex())
  })).filter(x => x.rows
    .length
  ); // SOG-0918 : un paquet sans zone publiée mais dont les États ont un lecteur officiel y est (le constat : « en Europe, je ne les vois pas »)
}
/** La fiche ouverte voit-elle l'avancement d'un travail en place de son bouton ? */
/** Un identifiant de pays sûr (le lanceur et le dépôt de données sont des entrées non fiables). */
const ZONE_ID = /^[a-z0-9_-]{2,12}$/;
const progressHere = () => !!S.cw?.sheet && progressOn(S.cw.sheet);
/** La raison pour laquelle le choix d'un fichier est grisé : pas de lanceur, sinon une opération (la nôtre, dont l'avancement est sur la fiche, ou un envoi). */
const uploadWhy = () => !S.ctx.launcher ? 'no-launcher' : busyNow() || S.upload ? 'busy' : 'reading';
/** La raison écrite À CÔTÉ d'un bouton gris de la fiche (jamais un bouton gris seul) ; '' quand la carte de l'opération en cours, dans la fiche, la dit déjà. */
function sheetGrey(reason) {
  if (!reason || reason === 'busy' && busyCardHtml('base', 'sheet'))
    return ''; // la carte de l'opération la dit déjà dans la fiche ; la fiche est un groupe de boutons à elle : sa raison s'écrit une fois, même quand la tête de la base la dit aussi (L97 : jamais un bouton gris nu)
  return ` <span class="f-muted" data-grey="${esc(reason)}">${reason === 'busy' && progressHere() ? greyBusyHtml('sheet') : esc(tt(M.own(TX.greyReason, reason) || TX.greyReason.busy))}</span>`;
}
/** Une zone qui n'est PAS un pays (Atlantique Nord) : toutes les sources que le catalogue lui donne sont hors du groupe « base » (les routes NAT : groupe météo) — sa fiche est courte, sans cases construit ni publié (SOG-0370). */
export function offCountry(id) {
  const own = (S.d?.cat?.SOURCES || []).filter(x => Array.isArray(x.zones) && x.zones.includes(id) && x.status !== 'abandoned');
  return own.length > 0 && own.every(x => x.group !== 'base');
}
/** La phrase d'une fiche pour ce pays, ou pour une zone qui n'en est pas un (SOG-0819) : le SEUL endroit qui choisit la forme, sur offCountry. */
export function byZone(id, country, zone) {
  return offCountry(id) ? zone : country;
}
/** Les sources d'une zone hors pays : celles du catalogue qui la nomment (quel que soit leur groupe), puis celles que le lanceur dit (la liste du cycle). */
function offSources(id, cy) {
  const own = (S.d?.cat?.SOURCES || []).filter(x => Array.isArray(x.zones) && x.zones.includes(id) && x.status !== 'abandoned').map(x => x
    .id);
  return [...new Set([...own, ...M.sourcesOfZone(id, S.d.cat, S.status, cy.state === 'ready' ? cy.data : null)])].slice(0, 12);
}
/** Une source du pays est-elle publiée par ÉDITIONS (NAV Portugal) et non par cycle AIRAC ? On y écrit « édition », jamais « cycle ». */
const byEdition = id => M.sourcesOfZone(id, S.d?.cat, S.status, null).some(s => M.EDITION_SOURCES.includes(s));
/** Le pays est construit, sur ce poste ou dans la base lue, à un cycle antérieur à celui en vigueur (une source à éditions n'a pas de cycle). */
const builtBefore = id => {
  const c = Object.hasOwn(S.status?.zones || {}, id) ? S.status.zones[id].builtCycle : null;
  return !!c && !!S.airac && !byEdition(id) && M.staleLevel(S.airac, c, S.now) !== null;
};
/** Le nom d'un pays dans la langue : celui de zones() d'aerodb, à défaut celui de son contour, à défaut son identifiant. */
export function nameOf(id) {
  const z = (S.d?.zones || []).find(x => x.id === id);
  return z ? M.zoneName(S.d.zones, id, li()) : M.own(S.outlines, id)?.name?.[li()] || id;
}
/** Vrai de la première étape de la chaîne « Tout mettre à jour » à la relecture de l'état qui suit sa fin, pour les pays de sa part de la base : entre deux verbes `S.run` est vide un instant, et la publication n'est pas une étape de la base ; le pays ne repasse pas par sa teinte d'avant (SOG-0324). */
function chainHolds(id) {
  return !!S.chainHold?.has(id);
}
/** Un travail de la base lit CE pays maintenant : son lot en cours, l'opération de sa fiche ou la chaîne « Tout mettre à jour » (la teinte de la tuile et la fin « en cours » de la phrase des voies périmées de la fiche). */
function zoneBusy(id) {
  return (!!S.run && S.run.set === 'base' && S.run.verb !== 'purge' && S.ids.includes(id)) || S.zop?.zone === id || chainHolds(id);
}
/** La teinte d'un pays : celle de l'état du lanceur ; sans état lu, celle de la publication (un cycle en vigueur, daté ou non) ; 'muted' hors de la couverture. */
function tone(id) {
  const inCov = S.d.cov.ids.includes(id),
    off = inCov && offCountry(id) && !Object.hasOwn(S.status?.zones || {},
      id), // une zone hors pays sans état du lanceur : « non lu », jamais « à jour » d'après sa publication seule (SOG-0370)
    running = zoneBusy(
      id
    ), // l'opération du pays (sa fiche) et la chaîne « Tout mettre à jour » comptent aussi : entre deux verbes il n'y a pas de passage par « à faire » (SOG-0324)
    t = M.toneOf(S.status, id, inCov, running);
  if (off && !running) return 'unread';
  if (t === 'ok' && !running && depositOnly(id))
    return 'warn'; // construit sur un dépôt dont l'édition n'est pas connue : « à jour » serait faux, la tuile dit la fiche (SOG-0368)
  if (t) return t;
  if (inCov && S.ctx.launcher && statusKnown())
    return 'unread'; // l'état de la base n'est pas encore lu (ou la lecture a échoué) : neutre, jamais une teinte de défaut (SOG-0260)
  const pub = S.d.pub,
    b = M.baseOf(pub?.base, [id]),
    cycle = b ? b.cycle : null,
    mt = M.mapTone({
      inCoverage: true,
      running,
      published: b ? b.published > 0 : !!cycle,
      stale: !!cycle && S.airac && M.staleLevel(S.airac, cycle, S.now) !== null
    });
  return mt === 'accent' ? 'busy' : mt; // une opération en cours : bleue, jamais ambre (SOG-0324)
}
/** Le contour d'un pays pour le dessin : { id, d (le chemin), box, approx } ; gardé tant que les contours sont les mêmes. null sans contour. */
function pathInfo(id) {
  const c = S.cw;
  if (c.pathsFor !== S.outlines) {
    c.paths = new Map();
    c.pathsFor = S.outlines;
  }
  if (c.paths.has(id)) return c.paths.get(id);
  const o = M.own(S.outlines, id);
  let out = null;
  if (o && Array.isArray(o.box) && o.box.length === 4 && o.box.every(Number.isFinite)) {
    const rings = o.framed || o.rings || [],
      d = M.pathOf(rings, o.box);
    const main = M.mainBox(rings, o
      .box
    ); // le cadre du pays sans son outre-mer (les anneaux à plus de 3° du plus grand : les Açores, les Canaries, la Guyane ; `parts` d'aerodb les réunit à moins de FRAME_GAP, trop large pour cadrer un groupe)
    out = d ? {
      id,
      d,
      box: o.box,
      main,
      approx: M.isApproxOutline({
        ...o,
        rings
      })
    } : null;
  }
  c.paths.set(id, out);
  return out;
}
/** Le cadre [ouest, sud, est, nord] d'un pays SANS son outre-mer (le groupe d'anneaux principal) : celui qui cadre un groupe de pays et celui que touche un rectangle de sélection ; null sans contour. */
export function mainBoxOf(id) {
  return S.outlines && S.outlines !== 'loading' ? pathInfo(id)?.main || null : null;
}
/** Les pays que la carte dessine : ceux de la couverture et ceux que la suite connaît (dans l'ordre des zones), avec un contour. */
function drawn() {
  const ids = M.orderZones([...new Set([...buildZones().ids, ...(S.d.zones || []).map(z => z.id)])], S.d.zones);
  return ids.map(pathInfo).filter(Boolean);
}
/** Le nom d'un état en mot : celui de la teinte (à jour, à faire, en échec), « hors couverture » ou « état inconnu ». */
const word = t => tt(TX.cw.word[M.own(TX.cw.word, t) ? t : 'none']);
/** Ce qu'un pays À JOUR peut encore recevoir (SOG-0568) : 'redo' (une relecture, sans téléchargement), 'update' (une pièce à télécharger), null (rien : « à jour » plein). */
const redoOf = id => Object.hasOwn(S.status?.zones || {}, id) ? M.gainLevel(S.status.zones[id]) : null;
/** Un pays à jour dont SEULS des gains attendent la coche d'usage personnel (`gains.waitsTick`, SOG-0772) : rien à recevoir par une relecture, la coche est dite à la place de l'en-tête. */
const waitsOnly = id => Object.hasOwn(S.status?.zones || {}, id) && S.status.zones[id].state === 'up-to-date' && !redoOf(id) && ((S.status
  .zones[id].gains?.waitsTick?.length || 0) > 0 || (S.status.zones[id].personalUnread?.length || 0) > 0);
/** Le mot d'un pays à jour qui peut encore recevoir quelque chose : « à jour · relecture possible » ; '' sans. */
const gainWord = id => redoOf(id) ? tt(TX.gn[redoOf(id) === 'redo' ? 'stateRedo' : 'stateUpd']) : '';
/** Les signes de hachure que la carte porte VRAIMENT, dans la rangée visible de la légende (l'ergonome, 31 déc. 2026 : un signe n'y entre que s'il existe sur la carte, un zéro se tait ; la légende est SOUS la carte, elle grandit vers le bas, la carte et ses zones ne bougent pas) : « à jour · relecture possible » (ou « une mise à jour possible ») et « en partie à refaire » (celui du tableau de l'état du poste). */
function hatchLegendHtml(list, lg) {
  const redo = list.some(p => redoOf(p.id) && !scopeMixed(p.id));
  return `${redo ? `<span class="d-lgi" data-lg-redo><span class="d-sw" data-redo></span>${esc(tt(TX.gn[list.some(p => redoOf(p.id) === 'redo') ? 'stateRedo' : 'stateUpd']))}</span>` : ''}${lg.mix || ''}`;
}
/** La carte : un SVG cadré sur la couverture, un chemin par pays (la teinte de son état, ses procédures en hachure, la bordure bleue du paquet ouvert, le plein du pays survolé) puis la légende et « Voir le monde entier » ; '' sans contours. */
function mapHtml() {
  loadOutlines();
  if (!S.outlines || S.outlines === 'loading') return '';
  const all = drawn();
  if (!all.length) return '';
  const cov = new Set(S.d.cov.ids), // la liste des pays (celle de la carte), pas la portée de « Mettre à jour »
    open = S.cw.grp ? new Set(packList().find(x => x.pack.id === S.cw.grp)?.state.known || []) : new Set(),
    procs = S.cw.proc?.zones || {},
    covBoxes = all.filter(p => cov.has(p.id)).map(p => p.box),
    grpBoxes = all.filter(p => open.has(p.id)).map(p => p
      .main), // un groupe ouvert cadre la carte sur LUI, sans l'outre-mer de ses pays (teintés quand même, visibles en dézoomant)
    frame = S.cw.world ? M.worldFrame() : (grpBoxes.length && !S.cw.home ? M.frameOf(grpBoxes) : null) || (covBoxes.length ? M.frameOf(
        covBoxes) :
      null) || M.frameOf(all.map(p => p.box)),
    rank = p => open.has(p.id) ? 2 : cov.has(p.id) ? 1 : 0,
    list = [...all].sort((a, b) => rank(a) - rank(b)),
    fr = framesOf(frame); // la vue (le zoom et le déplacement gardés), le cadre de départ et le monde (mapview.js)
  let unread = 0,
    busy = 0;
  const rdMode = readersOn(); // le calque « Lecteurs » : mêmes gestes (survol, focus, toucher), une autre teinte et une autre infobulle
  const paths = list.map(p => {
    if (rdMode) {
      const tip = pathTip(p.id);
      return `<path class="d-wz" d="${p.d}" data-zone="${esc(p.id)}" data-hz="${esc(p.id)}" data-tone="rd" data-rd="${pathStep(p.id)}" data-act="open-country" tabindex="-1" role="button" aria-label="${esc(tip)}"${p.approx ? ' data-approx' : ''}${S.cw.hover === p.id ? ' data-hover' : ''}><title>${esc(tip)}</title></path>`; // les bordures de « Données » (pays coché, paquet ouvert) ne sont pas dessinées dans ce calque
    }
    const t = tone(p.id);
    if (t === 'unread') unread++;
    if (t === 'busy') busy++;
    const code = S.status?.zones?.[p.id]?.reasons?.[0]?.code,
      why = t === 'warn' || t === 'err' ? (M.own(TX.sn, `r_${code}`) ? tt(TX.sn[`r_${code}`]) : zoneReasons(p.id)[0]) :
      '', // l'infobulle dit pourquoi une zone n'est pas verte
      label = `${nameOf(p.id)} : ${t === 'ok' && redoOf(p.id) ? gainWord(p.id) : word(t)}${why ? ` (${why})` : ''}${procs[p.id] ? `, ${tt(TX.cw.procYes, { s: procs[p.id].map(procName).join(', ') })}` : ''}`;
    return `<path class="d-wz" d="${p.d}" data-zone="${esc(p.id)}" data-hz="${esc(p.id)}" data-tone="${esc(t)}"${t === 'ok' && scopeStep(p.id) ? ` data-dn="${scopeStep(p.id)}"` : ''}${t === 'ok' && scopeMixed(p.id) ? ' data-mix' : ''}${t === 'ok' && redoOf(p.id) && !scopeMixed(p.id) ? ' data-redo' : ''} data-act="open-country" tabindex="-1" role="button" aria-label="${esc(label)}"${p.approx ? ' data-approx' : ''}${open.has(p.id) ? ' data-grp' : ''}${S.cw.hover === p.id ? ' data-hover' : ''}${S.packHl?.has(p.id) ? ' data-hl' : ''}${S.cw.sel.has(p.id) ? ' data-sel' : ''}><title>${esc(label)}</title></path>`;
  }).join('');
  const lg = rdMode ? {
    dnSw: '',
    mix: ''
  } : scopeLegendHtml(list.filter(p => tone(p.id) === 'ok').map(p => p
    .id)); // SOG-0754 lot 2 : la légende des forces, une fois la table de l'état du poste là
  const sw = t => `<span class="d-sw" data-tone="${t}"></span>`,
    gp = S.cw.grp ? packList().find(x => x.pack.id === S.cw.grp)?.pack : null,
    gname = gp ? gp.names[li()] || gp.names[0] : '';
  return `<section class="d-wmapbox d-mapsec" data-world-map${readersBusy() ? ' aria-busy="true"' : ''}><div class="d-maphead"><h3 class="d-sh">${esc(tt(TX.d2.mapTitle))} <small>${esc(tt(TX.d2.mapHelp))}</small></h3>${layerRadioHtml()}</div>${subtitleHtml()}${rdMode ? readersTitleHtml() : scopeTitleHtml()}
    <div class="d-mapbar"><span class="d-maptitle" data-map-title>${gname ? esc(tt(TX.d2.mapOpen, { g: '\u0001' })).replace('\u0001', () => `<b>${esc(gname)}</b>`) : rdMode ? '' : esc(tt(TX.d2.mapNone))}</span>
      <span class="d-maplinks" data-map-links><button type="button" class="d-link" data-act="world-toggle" aria-pressed="${S.cw.world}">${esc(tt(TX.zx.mvWorld))}</button> <button type="button" class="d-link" data-act="map-home" aria-pressed="${!S.cw.world}">${esc(tt(TX.zx.mvHome))}</button></span></div>
    <div class="d-mapframe"><svg class="d-wmap" data-wmap viewBox="${fr.view.join(' ')}" data-base="${frame.join(' ')}" data-world="${fr.world.join(' ')}" preserveAspectRatio="xMidYMid meet" style="aspect-ratio:${(frame[2] / frame[3]).toFixed(3)}" role="group" aria-label="${esc(tt(TX.cw.mapLabel))}"><defs>${hatchDefsHtml(unitsPerPx(fr.view[2], S.cw.hatch))}</defs><g data-wz>${paths}${S.cw.hover ? veilHtml(all.find(p => p.id === S.cw.hover)?.d, rdMode ? 'rd' : tone(S.cw.hover)) : ''}</g></svg>
</div>
    <p class="d-lgd" data-cw-legend><span class="d-lgl">${rdMode ? legendItemsHtml(list.map(p => p.id)) : `${['ok', 'warn', 'err'].map(t => `<span class="d-lgi"${t === 'ok' && lg.dnSw ? ' data-dn-legend' : ''}>${t === 'ok' && lg.dnSw ? lg.dnSw : t === 'ok' && lg.reserve ? '<span class="d-sw d-swwide" data-tone="ok"></span>' : sw(t)}${esc(tt(TX.mapLegendBase[t]))}</span>`).join('')}<span class="d-lgi">${sw('muted')}${esc(tt(TX.cw.outside))}</span>${hatchLegendHtml(list, lg)}`}</span><span class="d-zoom" data-map-controls><button type="button" data-act="map-zoom" data-dir="in" aria-label="${esc(tt(TX.zx.mvIn))}" title="${esc(tt(TX.zx.mvIn))}">+</button><button type="button" data-act="map-zoom" data-dir="out" aria-label="${esc(tt(TX.zx.mvOut))}" title="${esc(tt(TX.zx.mvOut))}">\u2212</button></span><button type="button" class="d-lg" data-act="legend-more" aria-expanded="${S.cw.legend}" aria-label="${esc(tt(TX.cwb.legendMore))}" title="${esc(tt(TX.cwb.legendMore))}">?</button></p>
    ${rdMode ? '' : scopeCountHtml()}
    ${S.cw.legend && !rdMode ? `<div class="f-muted" data-cw-legend-more>${scopeOn() && lg.dnSw ? `<p class="d-lgx" data-more-dn><span class="d-lgi">${lg.dnSw}${esc(tt(TX.sc.legend.dn))}</span> ${scopeMoreHtml()}</p>` : ''}${scopeCountHtml('data-dn-count-more')}${busy ? `<p class="d-lgx" data-more-busy><span class="d-lgi">${sw('busy')}${esc(tt(TX.cw.word.busy))}</span></p>` : ''}${unread ? `<p class="d-lgx" data-more-unread><span class="d-lgi">${sw('unread')}${esc(tt(TX.cw.word.unread))}</span></p>` : ''}<p class="d-lgx"><span class="d-sw" data-grp></span>${esc(tt(TX.cw.border))}${all.some(p => p.approx) ? ` · ${esc(tt(TX.mapLegendApprox))}` : ''} · ${esc(tt(TX.d2.mapTouch))} · ${esc(tt(TX.d4.selHelp))}</p></div>` : ''}${rdMode ? `${legendListHtml(list.map(p => p.id))}${familiesHtml()}${countLineHtml()}${readersSummaryHtml()}` : ''}${selBarHtml()}</section>`;
}
/** Le nom d'une origine de procédures (CIFP, eAIP, EAD) ; le code tel quel pour une autre. */
const procName = s => tt(M.own(TX.cw.procSource, s) || [s, s, s, s]);
/** La phrase du bilan d'un paquet : « 12 sur 14 à jour · 2 pas à jour · 1 en échec », puis les pays sans état et ceux hors de la couverture ; sans état lu, le nombre de pays de la couverture seul (la tête de la base dit où en est la lecture : jamais « état non lu » sur un groupe). */
export function groupSummary(tl) {
  return groupParts(tl).map(x => x[0]).join(' · ');
}
/** Les morceaux du bilan d'un paquet, chacun avec sa teinte : [[texte, teinte]] (la phrase du paquet est leur mise bout à bout). */
function groupParts(tl) {
  const T = TX.cw;
  if (!tl.inCov) return [
    [tt(T.sumNoCov), 'muted'], ...(tl.out ? [
      [tt(T.sumOut, {
        n: tl.out
      }), 'muted']
    ] : [])
  ];
  if (!(S.status && statusKnown())) return [
    [tt(T.sumCount, {
      m: tl.inCov
    }), 'muted'], ...(tl.out ? [
      [tt(T.sumOut, {
        n: tl.out
      }), 'muted']
    ] : [])
  ];
  // « n sur m à jour » n'est vert que si n = m ; sinon il a la teinte de « pas à jour » (jamais un vert au-dessus de « 0 sur 1 »)
  const parts = [
    [tt(T.sumOk, {
      n: tl.ok,
      m: tl.inCov
    }), tl.ok === tl.inCov ? 'ok' : 'warn', 'ok']
  ];
  if (tl.warn) parts.push([tt(T.sumNotOk, {
    n: tl.warn
  }), 'warn', 'stale']);
  if (tl.err) parts.push([tt(T.sumErr, {
    n: tl.err
  }), 'err']);
  if (tl.busy) parts.push([tt(T.sumBusy, {
    n: tl.busy
  }), 'busy']);
  if (tl.none) parts.push([tt(T.sumNone, {
    n: tl.none
  }), 'muted']);
  if (tl.out) parts.push([tt(T.sumOut, {
    n: tl.out
  }), 'muted']);
  return parts;
}
/** Le même bilan, une teinte par morceau (le texte est celui de groupSummary). */
function groupSummaryHtml(tl) {
  return groupParts(tl).map(([t, k, key]) => `<span data-sum-tone="${k}"${key ? ` data-sum-key="${key}"` : ''}>${esc(t)}</span>`).join(' · ');
}
/** Le signe d'un état sur une tuile de pays (jamais la couleur seule : le mot suit). */
const SIGN_OF = {
  ok: '✓',
  warn: '!',
  err: '✗',
  muted: '–',
  unread: '?',
  busy: '…'
};
/** Les gestes d'un paquet ouvert (« Ajouter les pays non définis », « Mettre à jour ce paquet ») : EN TÊTE du corps du paquet, sous sa ligne de résumé et avant ses fiches de pays — un paquet de vingt pays les rejetait sous les fiches, hors de l'écran d'un téléphone (SOG-0859, retouche de l'ergonome) ; rien (pas même un paragraphe vide) sans geste. */
function gesturesHtml(pack, state) {
  const g = [packAddHtml(pack, state), packUpdateHtml(pack, state)].filter(Boolean);
  return g.length ? `<p class="d-gup">${g.join(' ')}</p>` : '';
}
/** Ce que dit l'en-tête d'un paquet : ses pays (comme avant) ; avec des lecteurs officiels, « · 1 pays défini · 7 lecteurs officiels » (SOG-0918 : les pays définis ET les États qui ont un lecteur). */
function groupCount(pack, state, rows) {
  const nr = rows.filter(r => r.reader).length;
  if (!nr) return count(state.known.every(offCountry) ? 'zone' : 'country', state.known.length);
  const nd = pack.zones.filter(z => S.d.cov.ids.includes(z)).length,
    one = (n, k) => tt(TX.cw[`${k}${n === 1 ? 'One' : 'Many'}`], {
      n
    });
  // à zéro, l'en-tête ne dit que les lecteurs : « aucun pays défini » est déjà la ligne d'état du paquet (SOG-0918, l'ergonome, 11 déc.)
  return nd ? `· ${one(nd, 'def')} · ${one(nr, 'readers')}` : `· ${one(nr, 'readers')}`;
}
/** La ligne d'un État du paquet : la ligne EST le pli (nom · éditeur · comment le lecteur est nourri, à droite l'état ou « pas dans vos pays ») ; dépliée : le texte de l'alimentation et, pour un État dont la suite a la base, le lien vers sa fiche (SOG-0918). */
function rowHtml(r) {
  const z = r.zone,
    t = r.defined ? tone(z) : 'muted',
    open = S.cw.rowsOpen.has(z),
    rd = r.reader,
    feed = rd?.feed && TX.cw.feed[rd.feed] ? tt(TX.cw.feed[rd.feed]) : '',
    line = [rd?.publisher, feed].filter(Boolean).map(x => esc(x)).join(' · '),
    word = r.defined ? `<b aria-hidden="true">${t === 'ok' && redoOf(z) ? '○' : M.own(SIGN_OF, t) || ''}</b> ${esc(tileWord(z, t))}` : esc(tt(TX.cw.rowOutside)),
    text = rd ? [rd.feed && TX.cw.feedText[rd.feed] ? tt(TX.cw.feedText[rd.feed]) : '', rd.back ? tt(TX.cw.feedBack) : '', tt(TX.cw
      .feedAtlas)].filter(Boolean).join(' ') : '',
    id = `d-gr-${z}`;
  return `<li class="d-gr" data-zone="${esc(z)}" data-hz="${esc(z)}" data-tone="${esc(t)}"${t === 'ok' && redoOf(z) ? ` data-redo="${redoOf(z)}"` : ''}${S.cw.hover === z ? ' data-hover' : ''}${S.cw.sheet === z ? ' aria-current="true"' : ''}><button type="button" class="d-grs" data-act="row-toggle" data-zone="${esc(z)}" aria-expanded="${open}" aria-controls="${id}"><i class="d-chev" aria-hidden="true"></i><span class="d-gcn"><b>${esc(nameOf(z))}</b>${line ? ` · ${line}` : ''}</span> <span class="d-gw">${word}${S.cw.proc?.zones?.[z] ? ` <span class="d-gproc" data-has-proc><i class="d-sw" data-hatch aria-hidden="true"></i>${esc(tt(TX.d2.procShort))}</span>` : ''}</span></button><div class="d-grb" id="${id}"${open ? '' : ' hidden'}>${text ? `<p>${esc(text)}</p>` : ''}${r.known ? `<p><button type="button" class="d-link" data-act="open-country" data-zone="${esc(z)}" data-hz="${esc(z)}">${esc(tt(TX.cw.rowSheet, { c: nameOf(z) }))}</button></p>` : ''}</div></li>`;
}
/** Les lignes d'un paquet ouvert, puis UNE porte « Ajouter ou retirer des pays » (le geste du bloc des paquets, plus bas), pas une par État. */
function rowsHtml(rows) {
  return `<ul class="d-grl">${rows.map(rowHtml).join('')}</ul><p class="d-gdoor"><button type="button" class="d-link" data-act="packs-open">${esc(tt(TX.cw.door))}</button></p>`;
}
/** Plie ou déplie la ligne d'un État dans un paquet ouvert. */
export function toggleStateRow(zone) {
  if (!ZONE_ID.test(zone || '')) return;
  const o = S.cw.rowsOpen;
  if (!o.delete(zone)) o.add(zone);
  renderBuild();
}
/** La porte « Ajouter ou retirer des pays » : ouvre le bloc des paquets (replié d'origine) et le montre. */
export function openPacksDoor() {
  S.packsOpen = true;
  renderBuild();
  S.body?.querySelector('[data-packs-fold]')?.scrollIntoView?.({
    block: 'nearest'
  });
}
/** Les paquets : une ligne par paquet (nom, état résumé, chevron), un seul ouvert ; ouvert, ses pays (nom et état en mot, chacun ouvre sa fiche) puis le « Mettre à jour » du paquet. '' sans paquet. */
function groupsHtml() {
  const packs = packList();
  if (!packs.length) return '';
  const cov = S.d.cov.ids,
    // l'ordre : ceux où il y a quelque chose à faire, puis ceux à jour, puis ceux sans aucun pays de la couverture (estompés, à la fin) ; à égalité l'ordre des paquets
    rank = x => !x.tl.inCov ? 2 : x.tl.warn + x.tl.err > 0 ? 0 : 1,
    ordered = packs.map(x => ({
      ...x,
      tl: M.tally(x.state.known, cov, tone)
    })).map((x, i) => ({
      ...x,
      i
    })).sort((a, b) => rank(a) - rank(b) || a.i - b.i),
    items = ordered.map(({
      pack,
      state,
      rows,
      tl
    }) => {
      const open = S.cw.grp === pack.id,
        name = pack.names[li()] || pack.names[0];
      return `<li class="d-gp" data-group-id="${esc(pack.id)}" data-zones="${esc(state.known.filter(z => ZONE_ID.test(z)).join(','))}" data-open="${open}"${tl.inCov ? '' : ' data-nocov'}><button type="button" class="d-gh" data-act="grp-toggle" data-gid="${esc(pack.id)}" aria-expanded="${open}" aria-controls="d-gb-${esc(pack.id)}"><span class="d-gname"><span class="d-gtitle"><b>${esc(name)}</b> <span class="f-muted d-gcount">${esc(groupCount(pack, state, rows))}</span></span> <span class="d-gsum" data-group-sum>${groupSummaryHtml(tl)}</span></span><i class="d-chev" aria-hidden="true"></i></button>${open ? `<div class="d-gb" id="d-gb-${esc(pack.id)}" data-group-body>${gesturesHtml(pack, state)}
        ${rowsHtml(rows)}${opAreaHtml('base', 'group')}</div>` : ''}</li>`;
    });
  return `<section class="d-groups" data-cw-groups><h3 class="d-sh">${esc(tt(TX.cw.groupsTitle))} (${packs.length}) <small>${esc(tt(TX.d2.groupsHelp, { n: count('country', new Set(packs.flatMap(x => x.rows.map(r => r.zone))).size) }))}</small></h3><ul class="d-gl">${items.join('')}</ul></section>`;
}
/** L'échec de la dernière prise d'une source de ce pays : celui que la page vient de voir (base/fetch), à défaut celui du journal du lanceur ; null sans (SOG-0368). */
function failOf(zone, sid) {
  const r = S.result,
    live = r?.set === 'base' && r.verb === 'fetch' ? (r.out?.failed || []).find(f => f.zone === zone && f.source === sid) : null;
  return live || M.fetchFailOf(S.cw?.last?.data, zone, sid);
}
/** La carte d'une source dont la dernière prise a échoué (SOG-0368) : ce qui a échoué (le motif et le statut), le détail du lanceur (l'adresse essayée, « n pages lues sur m », la phrase du serveur : du texte, toujours échappé) ; le dépôt à la main est le geste de la carte. Aucun lien : l'adresse de la source est dite UNE fois par bloc (`pageLineHtml`, SOG-0835). '' sans échec. */
function fetchFailHtml(sid, zone) {
  const f = failOf(zone, sid);
  if (!f) return '';
  const T = TX.cw,
    bits = [f.pages ? tt(T.pagesRead, {
      n: f.pages.read,
      m: f.pages.of
    }) : '', f.message || '', f.stopped ? tt(T.stoppedBy, {
      s: f.stopped
    }) : ''].filter(Boolean);
  return `<div class="d-fail" data-source-failed="${esc(sid)}"><p class="f-warn">${esc(f.message ? tt(TX.cwb.failedBare) : tt(TX.cwb.failedLine, { r: sourcesWhy([{ source: sid, code: f.error, status: f.status ?? null, offline: f.offline === true, host: f.host || '' }]) }))}</p>${bits.length ? `<p class="f-muted" data-failed-detail>${esc(bits.join(' · '))}</p>` : ''}</div>`;
}
/** Un lien https en texte sûr (nouvel onglet, sans référent, `title` : « Ouvrir {source} dans un nouvel onglet ») ; sans adresse en https, le libellé seul. */
const link = (url, label, title = '') => M.isHttps(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer"${title ? ` title="${esc(title)}"` : ''}>${esc(label)}</a>` : esc(label);
/** Une coche posée par l'outil, UN des quatre signes (jamais la couleur ou la forme seule : le mot les accompagne) : ✓ fait (vert), ○ à faire (cercle vide, ton neutre), ✗ en échec (rouge : un vrai échec, avec sa raison, seulement), — sans objet ou pas encore possible (gris).
 *  `ok` : 'yes' | 'todo' | 'no' | 'na'. */
export function tickHtml(key, ok, detail, wordKey = '', mark = '') {
  const sign = M.SIGNS.includes(ok) ? ok : 'na',
    word = tt(TX.zx[wordKey || {
      yes: 'twYes',
      todo: 'twTodo',
      no: 'twNo',
      na: 'twNa'
    } [sign]]);
  return `<li data-tick="${key}" data-ok="${sign}"><span class="d-tk" aria-hidden="true">${mark || M.SIGN[sign]}</span> <b>${esc(tt(TX.cw.tick[{ download: 'dlTick', build: 'buildTick', publish: 'pubTick' }[key]]))}</b> <span class="d-tkw" data-tick-word>(${esc(word)})</span> : <span data-tick-text>${esc(detail)}</span></li>`;
}
/** Une date « jj/mm » (« 05/10 ») : le mot court d'une cellule de la fiche ; '' sans date lisible. */
export function shortDate(iso) {
  const d = new Date(iso);
  return !iso || Number.isNaN(+d) ? '' : new Intl.DateTimeFormat(lang() === 'en' ? 'en-GB' : String(lang()), {
    day: '2-digit',
    month: '2-digit',
    timeZone: 'UTC'
  }).format(d);
}
/** La date utile d'un jeu que le lanceur dit (`datasets`, K207), en mots : la météo « prévision du … » (le run), les procédures « cycle 2611 · 3 069 terrains » (le cycle de la ligne CIFP la plus récente
 *  et les terrains lus : les nombres au format de la langue) ; '' pour un jeu qui n'en dit pas (la date de son fichier suffit). Rien n'est lu au-delà de ce que le lanceur a dit. */
export function datasetUseful(d) {
  const T = TX.d6,
    unit = n => tt(TX.unit.aerodrome[n === 1 ? 0 : 1]),
    num = n => `${n.toLocaleString(lang())} ${unit(n)}`;
  if (d.id === 'weather' && d.run) return tt(T.run, {
    d: runText(d.run)
  });
  if (d.id === 'procedures') {
    const at = d.cycle ? Date.parse(`${d.cycle}T12:00:00Z`) : NaN,
      id = S.airac && Number.isFinite(at) ? S.airac.cycleOf(at)?.id : '',
      c = d.counts || {},
      n = c.cifp > 0 && c.eaip > 0 ? `${num(c.cifp)} CIFP · ${num(c.eaip)} eAIP` : c.cifp > 0 ? num(c.cifp) : c.eaip > 0 ? num(c.eaip) : '';
    return [id ? tt(T.procCycle, {
      c: id
    }) : dateText(d.cycle), n].filter(Boolean).join(' · ');
  }
  return '';
}
/** Une cellule d'état de la fiche (construit, publié) :le signe, le MOT court (« à faire », « à jour », « le 05/10 ») et, à part, la phrase longue qui va sur sa propre ligne, sous les trois cellules (une phrase entière ne tient pas dans une cellule étroite). Rend { li, note }. */
function factCell(key, ok, word, short, long) {
  const sign = M.SIGNS.includes(ok) ? ok : 'na',
    label = tt(TX.cw.tick[{
      build: 'buildTick',
      publish: 'pubTick'
    } [key]]);
  return {
    li: `<li data-tick="${key}" data-ok="${sign}"><span class="d-tk" aria-hidden="true">${M.SIGN[sign]}</span> <b>${esc(label)}</b> <span class="d-tkw" data-tick-word>(${esc(word)})</span>${short ? ` <span data-tick-text>${esc(short)}</span>` : ''}</li>`,
    note: long ? `<p class="d-cellnote" data-cell-note="${key}" data-ok="${sign}"><b>${esc(label)}</b> ${esc(long)}</p>` : ''
  };
}
/** La cellule « construit » du pays : à jour, la date en mot court (la phrase longue ne garde que le cycle) ; sinon « à faire » et, sur sa ligne, pourquoi pas et la dernière construction. */
function buildFact(id, z, step = null) {
  const T = TX.cw,
    word = k => tt(TX.zx[k]);
  if (!z) return factCell('build', 'na', word('twNa'), tt(T.dlUnread), '');
  const last = z.state === 'never-built' ? '' : builtDetail(z, id); // jamais construit : rien sur une construction précédente (SOG-0368)
  // construit sur un dépôt à la main dont l'édition n'est pas connue : « ✓ le … · sur un dépôt du 16/11, édition non connue », jamais « à jour » (SOG-0368)
  if (z.state === 'up-to-date' && step?.k === 'edition-unknown') return factCell('build', 'yes', word('twYes'), [z.builtAt ? shortDate(z
    .builtAt) : '', tt(T.builtOnDeposit, {
    d: shortDate(step.date)
  })].filter(Boolean).join(' · '), '');
  if (z.state === 'up-to-date') return factCell('build', 'yes', tt(TX.d4.cellOk), z.builtAt ? tt(T.on, {
    d: shortDate(z.builtAt)
  }) : '', z.builtCycle && S.airac && !byEdition(id) ? tt(T.cycleOf, {
    c: M.cycleName(S.airac, z.builtCycle)
  }) : '');
  // un fichier plus récent attend (non constructible) : le pays EST construit, d'une édition (ou d'un cycle) précédente — « ✓ le 12/11 · édition précédente », pas « (à faire) » (SOG-0370)
  // SOG-0823 : « précédent(e) » ne s'écrit que si le cycle construit est antérieur à celui en vigueur, ou l'édition construite à celle qui attend
  if (needsFileOf(id) && z.builtAt && z.buildable === false) {
    const waits = (z.reasons || []).find(r => ['pickup-waiting', 'source-newer'].includes(r.code) && typeof r.cycle === 'string')?.cycle,
      older = byEdition(id) ? !!z.builtCycle && !!waits && z.builtCycle < waits : builtBefore(id),
      d = shortDate(z.builtAt);
    return factCell('build', 'yes', word('twYes'), older ? tt(byEdition(id) ? T.builtPrevEdition : T.builtPrevCycle, {
      d
    }) : d, '');
  }
  // « jamais construit » se dit SEUL (l'ergonome, 15 déc. 2026 : « pas à jour : Jamais construite » se contredisait) ; « pas à jour » ne précède que la raison d'un pays qui a déjà été construit
  const why = zoneReasons(id)[0] || tt(TX.zst[z.state]);
  return factCell('build', z.state === 'failed' ? 'no' : 'todo', word(z.state === 'failed' ? 'twNo' : 'twTodo'), '', (z.state ===
    'never-built' ? why : tt(T.buildNot, {
      r: why
    })) + (last ? ` · ${tt(T.buildLast, { b: last })}` : ''));
}
/** La cellule « publié » : seulement quand le lanceur le dit ; null sinon (un état inconnu ne dit rien). */
function publishFact(z) {
  const p = z?.publish;
  if (!p || p.state === 'unknown') return null;
  const word = k => tt(TX.zx[k]);
  // la publication réelle se lit toujours ; « sans objet » seulement pour un pays jamais construit (SOG-0370 : « ce pays n'est pas construit » était dit d'un pays construit le 12/11)
  if (z.state !== 'up-to-date' && p.state !== 'published' && !z.builtAt) return factCell('publish', 'na', word('twNa'), '', tt(TX.zx
    .pubWaitBuild));
  if (p.state === 'published' && z.builtAt && p.at && Date.parse(p.at) < Date.parse(z.builtAt)) return factCell('publish', 'todo', word(
    'twTodo'), tt(TX.cw
    .pubBeforeBuild, { // ce qui est publié date d'AVANT la construction affichée : la case le dit, elle n'est pas verte
      d: shortDate(p.at)
    }), '');
  return p.state === 'published' ? factCell('publish', 'yes', word('twYes'), p.at ? tt(TX.cw.on, {
    d: shortDate(p.at)
  }) : '', '') : factCell('publish', 'todo', word('twTodo'), '', tt(TX.cw.pubNo));
}
/** Les parties du territoire d'un pays quand aerodb les NOMME (`AeroCatalogue.partNamesOf(zone)` : [[fr, en, de, es], …] dans l'ordre d'affichage, ou null) : « 3 zones : continent, Madère, Açores » ; '' sans noms (rien n'est inventé : un pays d'un seul tenant, ou dont les parties ne sont pas nommées, n'a pas de sous-titre de zones). */
function partsText(id) {
  const parts = typeof S.d?.cat?.partNamesOf === 'function' ? S.d.cat.partNamesOf(id) : null,
    names = (Array.isArray(parts) ? parts : []).slice(0, 12).map(n => Array.isArray(n) ? String(n[li()] ?? n[0] ?? '').replace(
      /[\p{Cc}]/gu, ' ').trim().slice(0, 40) : '').filter(Boolean);
  return names.length > 1 ? tt(TX.d4.subZones, {
    n: names.length,
    z: names.join(', ')
  }) : '';
}
/** L'âge d'un fichier en mots (« lu aujourd'hui », « 1 jour », « 40 jours ») ; '' sans âge. */
const ageText = n => !Number.isInteger(n) || n < 0 ? '' : n === 0 ? tt(TX.cw.ageToday) : tt(n === 1 ? TX.cw.ageOneDay : TX.cw.ageDays, {
  n
});
/** Les contenus d'un pays que la liste du cycle dit PAS à jour (SOG-0369) : une phrase calme par contenu — « espaces : openAIP seulement, du 16/11 » (aucune source primaire ne le donne), « points : en retard (NATS) » ; un contenu à jour ne s'écrit pas ; '' sans. */
function contentsHtml(cy) {
  const list = cy.zv?.contents || [],
    T = TX.cw,
    // SOG-0812, suite : dans une puce, le nom COURT (la partie avant le tiret) et des noms joints par la langue (« openAIP et X-Plane », « A, B et C »)
    nm = s => srcName(s, cy).split(' — ')[0],
    joined = new Intl.ListFormat(lang() === 'en' ? 'en-GB' : lang(), {
      type: 'conjunction'
    }),
    // SOG-0812 : jamais « ? » à la place d'un nom : à défaut d'une source qui l'a pris, celles de la liste du cycle qui donnent ce contenu, au même rang (primaire ou secondaire)
    who = (ids, k, primary) => joined.format((ids.length ? ids : (cy.zv.order || []).filter(s => (cy.zv.sources[s].rank === 'primary') ===
      primary && cy
      .zv.sources[s].content.includes(k))).map(nm)),
    lines = list.filter(c => c.state !== 'done').map(c => {
      const what = tt(M.own(T.content, c.id));
      if (c.state === 'secondary-only') {
        const at = c.secondary.map(s => cy.zv.sources[s]?.download?.at).find(Boolean);
        return tt(T.contentOnly, {
          c: what,
          s: who(c.secondary, c.id, false) || tt(T.contentSecondary),
          d: at ? tt(T.contentOnlyDate, {
            d: shortDate(at)
          }) : ''
        });
      }
      const s = who(c.by, c.id, true);
      return tt(s ? T.contentLine : T.contentBare, {
        c: what,
        w: tt(M.own(T.contentState, c.state)),
        s
      });
    });
  return lines.length ? `<ul class="d-contents f-muted" data-contents>${lines.map(l => `<li>${esc(l)}</li>`).join('')}</ul>` : '';
}
/** La coche « téléchargé » d'une source pour ce pays : d'abord la liste du cycle (l'état du fichier, sa date, son édition), à défaut ce que base/status dit des sources que le lanceur télécharge, sinon « non lu ». */
export function downloadTick(id, item, z) {
  const T = TX.cw,
    d = item?.download;
  // une source SECONDAIRE (openAIP) ou sans rythme n'alerte jamais : sa date et son âge, en gris (SOG-0369)
  if ((item?.rank === 'secondary' || item?.rhythm === 'none') && d && (d.state === 'done' || d.state === 'late') && d.datedBy !== 'file')
    return tickHtml('download', 'yes', [dateText(d.at), ageText(d.ageDays)].filter(Boolean).join(' · ') || '—');
  // l'ENR 3.2 de Belgique : le lanceur dit les jeux déposés (en vigueur, publié à l'avance), la ligne les juge à la date du jour (SOG-0541)
  const be = id === BE_SOURCE ? beTick(item) : null;
  if (be) return tickHtml('download', be.sign, be.text);
  if (absentUnused(id, item, z)) return tickHtml('download', 'na', tt(z.builtAt ? T.dlBuiltWithout : T.dlPublished), 'twAbsent', SIGN_OF
    .muted);
  // un dépôt à la main n'a pas d'édition : « déposé le …, édition non connue », jamais « fait » ni « à jour » (SOG-0368)
  if (d?.datedBy === 'file') return tickHtml('download', 'todo', tt(T.depositedUnknown, {
    d: dateWords(d.deposited || d.at)
  }), 'twDeposit');
  if (d?.state) {
    const cyc = d.cycle && S.airac && !M.isEadSource(id) ? tt(T
      .cycleOf, { // une prise EAD dit le JOUR : « cycle » ne vaut que pour une source AIRAC, l'amendement est dans la ligne d'en dessous (SOG-0764)
        c: M.cycleName(S.airac, d.cycle)
      }) : '';
    if (d.state === 'done') return tickHtml('download', 'yes', [d.at ? tt(T.on, {
      d: dateWords(d.at)
    }) : '', d.edition ? tt(T.edition, {
      e: d.edition
    }) : cyc].filter(Boolean).join(' · ') || '—');
    if (d.state === 'late') return tickHtml('download', 'todo', d.cycle && S.airac ? tt(T.dlLate, {
      c: M.cycleName(S.airac, d.cycle)
    }) : tt(M.own(T.why, 'older-than-cycle')));
    if (d.state === 'n/a') return tickHtml('download', 'na', tt(T.dlNone));
    // l'édition déjà prise (la couche que le poste a lue : status `download.sources`) reste dite quand la suivante attend : les deux sont vraies (SOG-0318)
    const taken = d.state === 'waiting' ? z?.download?.list?.[id] : null,
      then = taken?.present && taken.at ? ` · ${tt(T.dlTaken, { d: dateWords(taken.at) })}` : '';
    if (then) return tickHtml('download', 'todo', tt(M.EDITION_SOURCES.includes(id) ? T.dlTakenEdition : T
      .dlTakenNewer, { // « édition prise le 11/11/2026 · une plus récente attend dans Téléchargements » : une seule phrase (SOG-0370)
        d: dateWords(taken.at)
      }), 'twTake'); // un fichier est VU dans Téléchargements : « (à prendre) », pas « (à faire) »
    return tickHtml('download', d.state === 'failed' ? 'no' : 'todo', tt(d.state === 'waiting' ? T.dlWaiting : M.own(T.why, item.why) || T
      .dlMissing), d.state === 'waiting' ? 'twTake' : '');
  }
  const auto = z?.download?.list?.[id];
  if (auto) return auto.present ? tickHtml('download', 'yes', auto.at ? tt(T.on, {
    d: dateWords(auto.at)
  }) : '—') : tickHtml('download', 'todo', tt(T.dlNot));
  // « non lu » ne se dit que si l'état n'a PAS été lu (base/status absent ou en échec : S.status vide) ; un état lu qui ne dit rien de cette source (prise seule par le lanceur) : pas de case « téléchargé », jamais « non lu » à côté de « À jour » (SOG-0741)
  return S.status ? '' : tickHtml('download', 'na', tt(T.dlUnread));
}
/** SOG-0823 (B1) : une source que le lanceur prend, absente du poste, sur un pays à jour où rien ne la prendrait (« Mettre à jour » saute un pays à jour ; aucun gain ne la nomme) : sa case dit qu'elle n'est pas là et pourquoi
 *  (le poste lit la base publiée, ou le pays est construit sans elle), jamais « (à faire) », et le bord de son bloc est neutre. */
function absentUnused(id, item, z) {
  if (regimeOf(id, item) !== 'auto')
    return false; // une source à la main, en paquet ou à l'EAD : le geste revient au pilote, sa case l'appelle toujours
  if (z?.state !== 'up-to-date' || (z.gains?.update || []).some(g => !g.source || g.source === id) || id === BE_SOURCE &&
    beTick(item)) return false;
  const d = item?.download;
  if (d?.state) return d.datedBy !== 'file' && d.state === 'missing' && item.why === 'not-downloaded';
  const auto = z.download?.list?.[id];
  return !d?.datedBy && !!auto && !auto.present;
}
/** La liste des coches « téléchargé » d'une source ; rien quand il n'y a pas de coche à dire. */
const tickList = (id, item, z) => {
  const t = downloadTick(id, item, z);
  return t ? `<ul class="d-ticks d-cells d-cells1">${t}</ul>` : '';
};
/** Le détail d'une construction : la date et le cycle (« le 5 oct. · cycle 2610 ») ; '' quand le pays n'a jamais été construit sur ce poste. */
function builtDetail(z, id) {
  const T = TX.cw;
  return [z?.builtAt ? tt(T.on, {
    d: dateWords(z.builtAt)
  }) : '', z?.builtCycle && S.airac && !(id && byEdition(id)) ? tt(T
    .cycleOf, { // « cycle » ne s'écrit que pour une source à cycle AIRAC (SOG-0370)
      c: M.cycleName(S.airac, z.builtCycle)
    }) : ''].filter(Boolean).join(' · ');
}
/** La lecture de la liste du cycle pour la fiche ouverte : { state ('loading' | 'ready' | 'busy' | 'unread' | 'none'), data, zv (la vue par zone du lanceur, K182) } ; la lecture d'un autre pays n'est pas la sienne. */
function cycleOf(id) {
  const c = S.cw.cycle;
  return c && c.zone === id ? {
    state: c.state,
    data: c.data || null,
    zv: c.data?.zoneView?.zone === id ? c.data.zoneView : null
  } : {
    state: null,
    data: null,
    zv: null
  };
}
/** Le nom d'une source tel que les blocs de la fiche l'écrivent : celui du catalogue, sans la parenthèse. */
const srcLabel = id => (catSource(id)?.n?.[li()] || id).replace(/\s*\(.*\)\s*$/, '');
/** SOG-0835 : la page où prendre le fichier soi-même, UNE phrase par bloc de source, sous le nom et le régime, pour tout régime et tout état : « Ouvrez la page de la source » (le lien sur « la page de la source ») et, quand le catalogue a un repli, « (si ce lien ne répond plus : la page d'accueil du site) ».
 *  L'adresse est `steps.page.url` du catalogue, à défaut l'adresse de la source (`url`) et la phrase est alors « Ouvrez la page d'accueil du site ». Seulement ce que le catalogue dit, en https : jamais une adresse du lanceur, du poste ou d'une page ; sans adresse, pas de ligne. */
function pageLineHtml(id) {
  const T = TX.steps,
    src = catSource(id),
    steps = filesOf(id, null).steps,
    direct = steps?.page?.url,
    own = typeof S.d?.cat?.urlOf === 'function' && src ? S.d.cat.urlOf(src, S.cycleId) : src?.url,
    url = [direct, own].find(M.isHttps),
    home = steps?.page?.home,
    name = srcLabel(id);
  if (!url) return '';
  const title = tt(TX.openTitle, {
      s: name
    }),
    // l'adresse du catalogue est une PAGE (celle des étapes, ou une adresse de la source qui a un chemin) ou seulement l'accueil du site : la phrase le dit comme l'adresse le montre
    isPage = url === direct || /^https:\/\/[^/\s]+\/[^\s]/.test(url);
  return `<p class="f-muted" data-source-page="${esc(id)}">${tt(T.page, { l: link(url, tt(isPage ? T.pageName : T.homeName), title) })}${url === direct && M.isHttps(home) && home !== url ? ` <span data-source-home>${tt(T.home, { l: link(home, tt(T.homeName), title) })}</span>` : ''}</p>`;
}
/** Où trouver un fichier, une seule ligne : « Où : <chemin rubrique par rubrique> — <lien> », puis « (chemin à vérifier) » en fin de ligne quand le catalogue ne l'a pas vérifié. UN seul lien, dont le mot dit ce que l'adresse ouvre : « télécharger le fichier » quand c'est le fichier lui-même
 *  (`url`, sans `link`), « ouvrir la page » sinon (la page de CE fichier `link`). Un fichier sans adresse propre n'a pas de lien : la page de la source est dite une fois par bloc (`pageLineHtml`, SOG-0835). Jamais une adresse du lanceur, du poste ou d'une page : seulement le catalogue. */
function whereHtml(f, name) {
  const T = TX.cw,
    path = Array.isArray(f.where) ? String(f.where[li()] ?? f.where[0] ?? '').slice(0, 400) : '',
    word = S.d?.cat?.PATH_TO_CHECK?.[li()] || tt(T.pathCheck),
    check = path && f.verified === false && !/v[ée]rifi|check|pr[üu]f|verific|comprob/i.test(path) ? word :
    '', // le catalogue peut déjà dire « chemin à vérifier » / « path to be checked » dans le chemin : jamais deux fois (SOG-0772)
    href = [f.link, f.url].find(M
      .isHttps
    ), // SOG-0835 : l'adresse de la source est dite UNE fois par bloc (pageLineHtml) ; « Où » ne garde un lien que si CE fichier a le sien (jamais l'adresse du lanceur)
    a = href ? link(href, tt(href === f.url && href !== f.link ? T.fileLink : T.pageLink), tt(TX.openTitle, {
      s: name
    })) : '';
  if (!path && !a) return '';
  const body = [path ? `<span data-file-path>${esc(path)}</span>` : '', a ? `<span data-file-link>${a}</span>` : ''].filter(Boolean).join(' — ');
  return `<span class="d-fl" data-file-where>${esc(tt(T.wherePath, { p: '\u0001' })).replace('\u0001', () => body)}${check ? ` <em data-path-check>(${esc(check)})</em>` : ''}</span>`;
}
/** L'identifiant de la source dans le catalogue d'aerodb (le NASR de la FAA s'y nomme `adds`, le lanceur le dit `faa`). */
const catId = id => id === 'faa' ? 'adds' : id;
/** Les fichiers à prendre d'une source à la main : ceux du catalogue (`stepsOf`), à défaut les noms que le lanceur attend ; huit au plus. */
function filesOf(id, item) {
  const stepsOf = typeof S.d?.cat?.stepsOf === 'function' ? S.d.cat.stepsOf : null,
    steps = stepsOf ? stepsOf(catId(id), S.cycleId) : null;
  return {
    steps,
    files: (steps && Array.isArray(steps.files) && steps.files.length ? steps.files : (item?.hand?.expected || []).map(name => ({
      name
    }))).slice(0, 8)
  };
}
/** L'inventaire des fichiers d'une source prise à la main, UNE fiche de trois lignes par fichier : ce que c'est en mots de pilote (le titre), « Où : … — <lien> (chemin à vérifier) », « Fichier : <nom> — vu dans Téléchargements / manquant » (le lanceur dit ce qu'il y voit). */
function inventoryHtml(id, item, cy, zone = '', names = [], deposit = false) {
  const coll = isCollection(
      id
    ), // une collection : ni « vu / manque », ni « Fichier : … manquant » (l'état est celui de la réserve et du jeu installé, collect.js)
    T = TX.cw,
    got = S.cw.recv.get(`${zone}/${id}`) || null, // ce que le lanceur a reçu de cette source à l'instant
    {
      steps,
      files
    } = filesOf(id, item),
    hand = item?.hand || null,
    ready = cy.state === 'ready' && !!hand,
    byContent = !!catSource(id)?.fetch
    ?.pick; // une source prise par son CONTENU (le Portugal) : « vu » = un fichier est là, jamais le nom exact du catalogue (SOG-0370)
  if (!files.length) return '';
  const isGot = f => !!got && got.name === f.name,
    isSeen = f => isGot(f) || (byContent ? names.length > 0 : ready && (M.fileSeen(f.name, hand.inDownloads) || M.fileSeen(String(f.file ||
        f.name), hand
      .inDownloads))),
    nSeen = files.filter(isSeen).length;
  return `<div data-inventory="${esc(id)}">${coll ? '' : `<p class="d-invh d-sh d-sh2"><b>${esc(tt(deposit ? T.handDeposit : T.inventory))}</b>${!coll && !deposit && (ready || nSeen) ? ` <small data-inventory-count>${esc(tt(TX.d2.invSeen, { n: nSeen }))}${files.length > nSeen ? ` · ${esc(tt(TX.d2.invMiss, { n: files.length - nSeen }))}` : ''}</small>` : ''}</p>`}${!ready && !coll ? `<p class="f-muted" data-inventory-state="${esc(cy.state || 'none')}"${cy.state === 'loading' && busyNow() ? ' data-deferred' : ''}>${esc(cy.state === 'loading' && busyNow() ? deferredText(T.cycleState.deferred, T.cycleState.deferredNamed) : tt(M.own(T.cycleState, cy.state) || T.inDlUnread))}</p>` : ''}<ul class="d-inv">${files.map(f => {
    const shown = String(f.file || f.name),
      recv = isGot(f),
      seen = recv ? true : byContent ? names.length > 0 || (ready ? false : null) : ready ? M.fileSeen(f.name, hand.inDownloads) || M.fileSeen(shown, hand.inDownloads) : null,
      what = Array.isArray(f.what) ? f.what : f.gives;
    return `<li data-file="${esc(f.name)}"${seen === null ? '' : ` data-seen="${seen}"`}>${Array.isArray(what) ? `<b data-file-what>${esc(String(what[li()] ?? what[0] ?? ''))}</b>` : ''}
      ${whereHtml(f, srcLabel(id))}
      ${coll ? '' : `<span class="d-fl" data-file-name>${esc(tt(T.name, { n: '\u0001' })).replace('\u0001', () => `<code>${esc(shown)}</code>`)}${seen === null || (deposit && !seen) ? '' : ` — <span class="d-fs" data-file-state="${recv ? 'received' : seen ? 'seen' : 'missing'}">${seen ? '✓' : '○'} ${esc(recv ? tt(TX.cwb.zip.recvLine, { name: got.name, b: M.fmtBytes(got.size, lang()), d: dateWords(got.at) }) : seen && byContent ? tt(T.seenName, { n: names[0] }) : tt(seen ? T.seen : T.missing))}</span>`}</span>`}</li>`;
  }).join('')}</ul></div>`;
}
/** Le régime d'une source : celui de la liste du cycle, à défaut celui que le catalogue dit (un fichier pris à la main, lu sur ce poste, pris par le lanceur) ; '' sans. */
export function regimeOf(id, item) {
  if (M.isEadSource(id))
    return 'ead'; // SOG-0745 : prise PAR GESTE avec l'accès EAD de l'utilisateur (la voie d'entrée `ead` seule) : ni « à la main », ni « prise seule »
  if (M.isPackageSource(id))
    return 'package'; // SOG-0746 : le paquet complet se prend au GESTE de l'utilisateur sur le site de l'éditeur (`fetch` ET `deposit-package`) : ni « prise seule » (elle laisserait croire à une prise automatique) ni « à la main » seul
  const s = catSource(id);
  // une source que le lanceur lit sur le site (`auto`) mais dont le catalogue dit que le fichier se PREND À LA MAIN (`fetch.pick` : le disque ISO du Portugal) est une source à la main pour l'écran : « Prise seule par le lanceur : rien à déposer » serait faux quand un fichier attend dans Téléchargements (SOG-0318)
  const byHand = item?.handMode === 'fallback' ? false : !!(s?.fetch?.how === 'pick' || s?.fetch
    ?.pick
  ); // `handMode` de la liste du cycle : « fallback » (Avians) = prise par le lanceur, le dépôt à la main n'est qu'un repli après un échec (SOG-0368) ; « only » (Portugal, SIA, NATS…) = à la main
  if (item?.regime && !(item.regime === 'auto' && byHand)) return item.regime;
  return !s ? '' : byHand ? 'hand' : s.localOnly ? 'local' : s.fetch ? 'auto' : '';
}
/** La source n'est-elle plus offerte par son éditeur ? { since, note } d'après la liste du cycle (`unavailable`, ou l'état `unavailable` du téléchargement) et le catalogue (`stepsOf(id).unavailable`) ; null sinon. Rien n'est inventé : la note est celle du catalogue. */
export function unavailableOf(id, item) {
  const stepsOf = typeof S.d?.cat?.stepsOf === 'function' ? S.d.cat.stepsOf : null,
    cat = stepsOf ? stepsOf(id, S.cycleId)?.unavailable : null;
  if (!item?.unavailable && item?.download?.state !== 'unavailable' && !cat) return null;
  const since = item?.unavailable?.since || (typeof cat?.since === 'string' ? cat.since.slice(0, 10) : ''),
    note = Array.isArray(cat?.note) ? String(cat.note[li()] ?? cat.note[0] ?? '').slice(0, 400) : '';
  return {
    since,
    note
  };
}
/** Une source indisponible chez son éditeur, dite à part : son nom, depuis quand, la note du catalogue ; ni coche, ni inventaire, ni « en retard ». */
function unavailableHtml(id, item, un) {
  const name = (catSource(id)?.n?.[li()] || item?.label?.[li()] || id).replace(/\s*\(.*\)\s*$/, '');
  return `<section class="d-src" data-sheet-source="${esc(id)}" data-unavailable><div class="d-srch"><h4>${esc(name)}</h4>${pageLineHtml(id)}</div><p class="f-muted" data-unavailable-line>${esc(tt(TX.cw.unavailable, { d: un.since || '?' }))}${un.note ? ` ${esc(un.note)}` : ''}</p></section>`;
}
/** Un fichier de cette source est-il VU dans Téléchargements ? La liste du cycle (`hand.inDownloads` non vide) ou le statut du lanceur (`pickup-waiting` avec son zip) le dit. */
function handSeen(sid, z, item, cy) {
  return seenNamesOf(sid, z, item, cy).length > 0;
}
/** L'étape de la PRISE qui parle pour tout le pays (SOG-0368), d'après la dernière prise (vue ou journal) et les dépôts à la main : { k: 'fetch-failed' (la prise a échoué, rien n'est à jour), 'edition-unknown' (construit sur un dépôt dont l'édition n'est pas connue : jamais « à jour »),
 *  'kept' (reste à jour d'une prise antérieure, la dernière a échoué : rien n'a changé), sid, date } ; null sans. */
function takingStepOf(id, z, cy, avail, split) {
  if (!z || z.state === 'building') return null;
  const items = avail.map(s => [s, split.find(x => x.id === s)?.item]),
    dep = items.find(([, it]) => it?.download?.datedBy === 'file'),
    bad = avail.find(s => failOf(id, s)),
    up = z.state === 'up-to-date';
  if (up && dep) return {
    k: 'edition-unknown',
    sid: dep[0],
    date: dep[1].download.deposited || dep[1].download.at
  };
  if (bad && up) return {
    k: 'kept',
    sid: bad,
    date: z.builtAt
  };
  if (bad && !waitingFileOf(id)) return {
    k: 'fetch-failed',
    sid: bad
  };
  return null;
}
/** Le mot court de la tuile d'un pays dans son groupe : l'ÉTAPE (« un fichier à prendre », « à reconstruire », « jamais construit ») quand la teinte est « à faire », sinon le mot de la teinte. */
function tileWord(z, t) {
  if (t === 'ok' && redoOf(z)) return gainWord(
    z); // le vert de « à jour », strié : ses données servent, une relecture ou une mise à jour apporterait quelque chose (SOG-0568)
  const st = t === 'warn' && Object.hasOwn(S.status?.zones || {}, z) ? S.status.zones[z].state : '';
  if (t === 'warn' && st === 'up-to-date' && depositOnly(z)) return tt(TX.zst.editionUnknownShort);
  return st === 'stale' ? tt(needsFileOf(z) || waitingFileOf(z) ? missingWord(z, true) : TX.zst.staleShort) : st ===
    'never-built' ? tt(TX.zst.neverShort) :
    word(t);
}
/** Les noms des fichiers VUS dans Téléchargements pour une source à la main : ceux de la liste du cycle (`hand.inDownloads`) et celui que le statut du lanceur dit (`pickup-waiting` avec son zip) ; huit au plus. Ce sont des noms du lanceur : toujours écrits par esc (SOG-0370). */
function seenNamesOf(sid, z, item, cy) {
  const dl = cy.state === 'ready' ? item?.hand?.inDownloads || [] : [],
    st = (z?.reasons || []).filter(r => r.code === 'pickup-waiting' && typeof r.zip === 'string' && r.zip && (!r.source || r.source ===
      sid)).map(r => r.zip);
  return [...new Set([...dl, ...st].filter(n => typeof n === 'string' && n).map(n => n.replace(/[\p{Cc}\p{Cf}]/gu, ' ').slice(0, 150)))]
    .slice(0,
      8);
}
/** Le fichier vu que la règle de nom du lanceur refuse VRAIMENT (sources à jeux : SIA, NATS, LFV ; M.pickupNameOk) : son nom, ou '' (une source prise par son contenu ne refuse jamais un nom). Sert au bandeau « renommez… » et fait disparaître le bouton (SOG-0370). */
function renameOf(sid, z, item, cy) {
  if (!Object.hasOwn(M.PICKUP_DEST, sid)) return '';
  const names = seenNamesOf(sid, z, item, cy);
  return names.length && names.every(n => !M.pickupNameOk(n)) ? names[0] : '';
}
/** Ce que la ligne DIRCAM dit du fichier à choisir, en mots : l'archive du SIA (son nom d'après le catalogue, `files[].file`, jamais un nom inventé), lue sur cet appareil, dont seul le PDF de l'ENR 5.7 part au lanceur ; '' pour toute autre source. */
function chooseHintHtml(sid) {
  if (sid === BE_SOURCE)
    return `<p class="f-muted" data-choose-hint="${esc(sid)}">${esc(tt(TX.be.howto))} <span data-be-pdf>${link(BE_PDF, tt(TX.be.pdf))}</span> <span data-be-page>${link(BE_PAGE, tt(TX.be.page))}</span></p>`; // l'ENR 3.2 de Belgique : la forme à déposer, puis le lien de la page officielle (SOG-0656 : « donner la source » ; SOG-0541 n'en mettait aucun)
  if (sid !== DIRCAM_SOURCE) return '';
  const f = filesOf(sid, null).files[0],
    arc = typeof f?.file === 'string' && f.file !== f.name ? ` (${f.file.replace(/[\p{Cc}]/gu, ' ').slice(0, 80)})` : '';
  return `<p class="f-muted" data-choose-hint="${esc(sid)}">${esc(tt(TX.cwb.zip.hint, { f: arc, p: DIRCAM_MEMBER.split('/').pop() }))}</p>`;
}
/** Les gestes d'une source prise à la main, UN seul but : un fichier vu dans Téléchargements — « Prendre le fichier téléchargé » (blanc : le geste secondaire, qui montre les fichiers dans une question avant de prendre CETTE source seule ; le bouton principal est « Mettre à jour ce pays », en tête de la fiche) et « Choisir un autre fichier… » un lien dessous ; rien de vu — « Choisir le fichier… » seul.
 *  Le bouton de choix dit sa source (`data-source`) : la ligne DIRCAM lit l'ENR 5.7 dans l'archive du SIA (upload.js). `msg` : l'avancement de l'envoi et ce que le dernier geste a dit (reçu, manquant, refusé) restent sur le bloc de la source du dernier geste. */
/** La ligne du dernier dépôt refusé (SOG-0766), sous « Choisir le fichier… » : lue de `item.lastRefusal` de base/cycle, la même ligne pendant la séance et après un rechargement, aux mêmes mots ; à l'encre ordinaire. Avec l'édition de l'éditeur : « Dernier dépôt refusé — édition du {date} : {cause}. Rien n'est installé. {suite} » ; sans : « … le {jour} : … ».
 *  La cause et la suite viennent de la table des codes (TX.up.readRefusal) ; un refus de transport (trop gros, type, occupé, fusion en attente) n'est pas noté par le lanceur : pas de ligne. '' sans refus. */
const refusedLine = item => {
  const r = item?.lastRefusal;
  if (!r || !Object.hasOwn(TX.up.readRefusal.cause, r.code)) return '';
  const T = TX.up,
    text = tt(r.edition ? T.lastRefusedEd : T.lastRefusedAt, {
      d: dateWords(r.edition || r.at),
      cause: tt(T.readRefusal.cause[r.code]),
      next: tt(T.readRefusal.next[M.REFUSAL_NEXT[r.code]])
    });
  return `<p data-last-refused="${esc(r.code)}" data-family="${esc(r.family)}">${esc(text)}</p>`;
};

function handHtml(sid, zone, z, item, cy, msg) {
  if (isCollection(sid)) return collectHtml(sid, zone); // une collection : ses PDF en réserve, « Installer cette collection » (collect.js)
  const busy = busyNow(),
    seen = handSeen(sid, z, item, cy),
    choose = (cls, label) => `<button type="button"${cls} data-act="zone-upload" data-zone="${esc(zone)}" data-source="${esc(sid)}"${zoneUploadOff() ? ' disabled' : ''}>${esc(tt(label))}</button>${zoneUploadOff() && !S.pkg?.job ? sheetGrey(uploadWhy()) : ''}`,
    hint = chooseHintHtml(sid),
    rename = seen ? renameOf(sid, z, item, cy) : '';
  if (rename) return `<div class="d-hand" data-hand="${esc(sid)}" data-hand-state="rename"><p class="f-warn" data-hand-rename>${esc(tt(TX.now.rename, { n: rename }))}</p>
    <p class="d-zact d-zalt" data-hand-alt="${esc(sid)}">${choose(' class="d-link"', TX.up.chooseOther)}</p>${refusedLine(item)}${hint}${msg ? uploadHtml(zone) + zoneMsgHtml(zone) : ''}</div>`; // le lanceur refuse ce nom : le bouton est absent, le bandeau le dit (SOG-0370)
  // la voie 3 que la table dit possible (le lanceur lit Téléchargements pour cette source) mais qu'aucun fichier ne permet : le bouton éteint, sa cause écrite une fois dessous (c'est lui qui apprend que la suite lit ce dossier)
  const folder = waysFor(sid, catSource(sid)).folder === 1 ? filesOf(sid, item).files[0] : null,
    off3 = folder ? `<button type="button" data-way="folder" disabled>${esc(tt(TX.pickup))}</button>${noFileWhy(folder.file || folder.name)}` : '';
  if (!seen) return `<div class="d-hand" data-hand="${esc(sid)}" data-hand-state="none"><p class="d-zact">${off3}${choose('', TX.up.choose)}</p>${refusedLine(item)}${hint}${msg ? uploadHtml(zone) + zoneMsgHtml(zone) : ''}</div>`;
  const g = gateOf('base', 1, [M.PICKUP.verb]).verbs[M.PICKUP.verb],
    off = busy || g.disabled,
    grey = greyOnce(busy ? 'busy' : g.reason, 'base',
      'sheet'); // un bouton gris dit pourquoi, à côté de lui (la carte de l'opération en cours le dit déjà : pas deux fois)
  return `<div class="d-hand" data-hand="${esc(sid)}" data-hand-state="seen"><p class="d-zact"><span class="f-muted" data-hand-seen>${esc(tt(TX.cwb.seenLine))}</span> <button type="button" data-verb="pickup" data-zones="${esc(zone)}" data-source="${esc(sid)}"${off ? ' disabled' : ''}>${esc(tt(TX.pickup))}</button>${off && grey ? ` <span class="f-muted" data-hand-grey data-grey="${esc(grey)}">${esc(tt(grey === 'busy' && progressHere() ? TX.zx.greyBusy : TX.greyReason[grey]))}</span>` : ''}</p>
    <p class="d-zact d-zalt" data-hand-alt="${esc(sid)}">${choose(' class="d-link"', TX.up.chooseOther)}</p>${refusedLine(item)}${hint}${msg ? uploadHtml(zone) + zoneMsgHtml(zone) : ''}</div>`;
}
/** La source calculée sur ce poste que base/cycle dit à part (`local`, K185) : { id, label[4], at, personal, zoneCount } ; null sans. */
const localSource = (cy, id) => cy.data?.local?.find(x => x.id === id) || null;
/** Une source calculée sur ce poste (MORA, X-Plane…) : un FAIT du pays (« MORA : calculée le 5 oct. »), jamais une ligne à faire ni une coche « téléchargé ». La date : celle de son fichier dans la fiche du pays, à défaut celle de `local`, à défaut la construction du pays. */
function computedHtml(name, item, z, loc) {
  const at = item?.download?.at || loc?.at || z?.builtAt || '';
  return `<p class="f-muted" data-computed-fact>${esc(at ? tt(TX.zx.computed, { s: name, d: dateWords(at) }) : tt(TX.zx.computedHere, { s: name }))}</p>`;
}
/** « Pourquoi à la main » : seulement ce que le catalogue en dit (`steps.why`, une phrase par langue) ; '' sans — jamais un texte inventé. */
function handWhyHtml(id) {
  const w = filesOf(id, null).steps?.why,
    t = Array.isArray(w) ? String(w[li()] ?? w[0] ?? '').replace(/[\p{Cc}]/gu, ' ').trim().slice(0, 400) : '';
  return t ? `<p class="d-why" data-hand-why><b class="d-cl">${esc(tt(TX.d4.whyHand))}</b> ${esc(t)}</p>` : '';
}
/** Une source du pays : son nom, son régime, sa coche « téléchargé » (dans la couverture seulement ; « construit » et « publié » sont des faits du PAYS, en tête de la fiche) et, pour un fichier pris à la main, l'inventaire puis ses gestes. */
function sourceHtml(id, zone, z, inCov, msg) {
  const cy = cycleOf(zone),
    loc = cy.state === 'ready' ? localSource(cy, id) : null,
    item = cy.state === 'ready' ? cy.zv?.sources[id] || cy.data.items[id] || null : null,
    reg = regimeOf(id, item || (loc ? {
      regime: 'local'
    } : null)),
    name = (catSource(id)?.n?.[li()] || item?.label?.[li()] || loc?.label?.[li()] || id).replace(/\s*\(.*\)\s*$/, '');
  const ds = item?.download?.state,
    fb = item?.handMode === 'fallback', // prise par le lanceur, dépôt à la main en repli
    eadFirst = reg === 'ead' && M.isEadDeposit(id) && eadConfigured() !==
    false, // SOG-0772 R3 : avec un compte configuré, l'EAD d'abord, le dépôt à la main ensuite
    handUi = reg === 'hand' || reg === 'package' || (reg === 'ead' && M.isEadDeposit(id)) || (fb && (!!failOf(zone, id) || ds !==
      'done')), // un repli ne s'ouvre qu'après un échec, ou tant qu'aucune prise n'a réussi
    tone = absentUnused(id, item, z) ? 'muted' : item?.rank === 'secondary' ? ds === 'done' || ds === 'late' ? 'ok' : 'muted' : ds ===
    'done' ? item?.download?.datedBy ===
    'file' ? 'warn' : 'ok' : ds === 'failed' ? 'err' : !ds || ds === 'n/a' || ds ===
    'unavailable' ? 'muted' :
    'warn'; // la couleur du bord gauche du bloc : l'état de CETTE source
  // L'ordre d'une source : son nom, sa ligne du régime (le TITRE du pli des voies, mot pour mot), le corps du pli = les voies dans l'ordre (2 : l'accès EAD ; 3 et 4 : le bloc à la main, ses attributs `data-*` inchangés), puis les coches, l'inventaire.
  const regime = reg ? reg === 'ead' ? eadRegimeLine(id) : tt(reg === 'auto' && fb ? TX.cw.regime.autoFallback : TX.cw.regime[reg]) : '',
    personal = reg === 'ead' && sourcesIndex().find(x => x.id === id)?.personal === true ? `<p class="f-muted" data-personal-line>${esc(tt(TX.personalLine.licence))}</p>` : '';
  return `<section class="d-src" data-sheet-source="${esc(id)}" data-src-tone="${tone}"${reg ? ` data-regime="${reg}"` : ''}>${waysHeader(id, {
    h4: `<h4>${esc(name)}</h4>`,
    regime,
    regimeAttrs: 'data-regime-line',
    page: pageLineHtml(id),
    hand: `${reg === 'ead' ? eadHtml(id, zone, item) : ''}${handUi ? handHtml(id, zone, z, item, cy, msg) : ''}`,
    open: !S.cw.waysShut.has(id)
  })}${personal}
    ${inCov && !M.isComputed(reg) && !isCollection(id) ? `${tickList(id, item, z)}${fetchFailHtml(id, zone)}` : ''}${inCov && M.isComputed(reg) ? computedHtml(name, item, z, loc) : ''}${M.isComputed(reg) || (fb && !handUi) ? '' : handWhyHtml(id)}${handUi ? inventoryHtml(id, item, cy, zone, seenNamesOf(id, z, item, cy), eadFirst) : ''}</section>`;
}
/** Jamais construit (ni lu par l'appli, ni construit d'après le lanceur) : le geste de la fiche dit « Construire », « Mettre à jour » ensuite (l'ergonome, 14 déc. 2026). */
const neverBuilt = id => M.neverBuilt(id, S.d.pub?.base?.[id], S.status?.zones?.[id]?.state);
/** Ce qu'il faut faire MAINTENANT pour un pays, d'après l'état du lanceur : { k: 'fresh' | 'pick' | 'file' | 'tick' | 'update' } (une seule chose) ; null quand rien n'est dit (pas de lanceur, état non lu, geste grisé pour une autre raison). La phrase de tête de la fiche et le bouton « Mettre à jour ce pays » le lisent
 *  tous deux : ils ne peuvent pas se contredire (SOG-0318). `seenAny` : un fichier est vu dans Téléchargements pour une source à la main du pays. */
function nowOf(id, seenAny, rename = '') {
  const gate = updateGate([id]),
    plan = S.status && statusKnown() ? M.downloadPlan(S.status, [id]) : null;
  if (gate.disabled || !plan) return null;
  if (plan.upToDate.includes(id)) return {
    k: redoOf(id) ? 'gain' : waitsOnly(id) ? 'waits-tick' :
      'fresh' // un pays à jour qui peut encore recevoir quelque chose : pas « Rien à faire », le bloc des gains dit quoi (SOG-0568)
  };
  if (plan.waiting.includes(id)) return {
    k: rename ? 'rename' : seenAny ? 'pick' : 'file'
  };
  if (plan.ead.includes(id)) return null; // SOG-0745 : le geste « Lire avec l'EAD » est sur la fiche, la phrase de tête n'a rien à dire
  if (plan.personal.includes(id)) return {
    k: 'tick'
  };
  return {
    k: 'update'
  };
}
/** SOG-0820 : la ligne du plan EAD qu'une suspension en cours retient pour ce pays (des documents à lire avec l'EAD) ; null sinon. */
const eadHeldRow = id => eadBlocked() && !offCountry(id) ? eadZonePlan(id).rows.find(r => r.state === 'blocked') || null : null;
/** La phrase de tête de la fiche d'un pays : UNE chose à faire maintenant (prendre le fichier vu, déposer le fichier attendu, cocher, mettre à jour, rien) ; '' sans lanceur ou sans état lu. */
function nowHtml(id, seenAny, rename = '', step = null, cy = null, needs = [], avail = []) {
  if (
    step
  ) { // l'étape de la PRISE parle pour tout le pays : jamais « Rien à faire : ce pays est à jour » au-dessus d'une prise échouée (SOG-0368)
    const pick = catSource(step.sid)?.fetch?.pick,
      w = tt(/\.html?$/i.test(String(pick?.glob || '')) ? TX.cw.whatPages : TX.cw.whatFile),
      text = step.k === 'fetch-failed' ? tt(TX.now.fetchFailed, {
        s: srcName(step.sid, cy),
        w
      }) : step.k === 'kept' ? tt(TX.now.kept, {
        b: dateWords(step.date)
      }) : tt(TX.now.editionUnknown, {
        d: dateWords(step.date)
      });
    return `<p class="d-now" data-sheet-now data-now="${step.k}"><b>${esc(text)}</b></p>`;
  }
  const n = nowOf(id, seenAny, rename);
  if (n && (n.k === 'update' || n.k === 'file' && !pdfEnrIds().includes(needs[0]?.sid)) && needs
    .length
  ) { // « Rien à déposer » ne s'écrit que si aucune source à la main n'attend de fichier : la ligne nomme l'étape qui BLOQUE (SOG-0368)
    const w = needs[0];
    return `<p class="d-now" data-sheet-now data-now="hand"><b>${esc(tt(neverBuilt(id) ? w.n > 1 ? TX.now.handFilesOptional : TX.now.handFileOptional : w.n > 1 ? TX.now.handFiles : TX.now.handFile, { s: srcName(w.sid, cy), n: w.n }))}</b></p>`;
  }
  // SOG-0812 : sans accès EAD configuré, « fait le reste » promettrait aussi la source que seul l'EAD donne : la phrase nomme ce qui ne sera pas lu (le bouton reste : il a autre chose à lire)
  const left = n?.k === 'update' && eadConfigured() === false ? avail.filter(s => M.isEadSource(s) && !M.isEadDeposit(s)) : [];
  if (left.length) return `<p class="d-now" data-sheet-now data-now="ead-access"><b>${esc(tt(neverBuilt(id) ? TX.now.eadAccessBuild : TX.now.eadAccess, { s: left.map(s => eadName(s)).join(', ') }))}</b></p>`;
  if (n?.k === 'fresh' && asksGesture(olderEnd(id)))
    return ''; // 31 déc. 2026 (l'ergonome) : une ligne « périmé » dont la fin demande un geste (déposer, EAD, coche, relecture échouée) ne s'écrit pas sous « Rien à faire » : deux phrases qui se contredisent
  if (n?.k === 'gain' || n?.k === 'waits-tick')
    return ''; // SOG-0568 : « Rien à faire » n'est pas dessiné quand un gain attend la coche (la phrase est fausse : le pays a été lu avant) ; la ligne de la coche et ses fragments sont à la place de l'en-tête (gainsBlockHtml)
  if (n?.k === 'update' && (eadHeldRow(id) || eadZoneUnread(id)))
    return ''; // SOG-0820, SOG-0824 : pendant une suspension, sans la coche, ou après une tentative ratée, « fait le reste » serait faux ; rien à la place : la ligne sous le bouton dit ce qui n'est pas lu
  return n ? `<p class="d-now" data-sheet-now data-now="${n.k}"><b>${esc(tt(n.k === 'rename' ? TX.now.rename : n.k === 'pick' && byEdition(id) ? TX.now.pickEdition : n.k === 'fresh' && builtBefore(id) ? TX.now.freshOlder : n.k === 'update' && neverBuilt(id) ? TX.now.build : n.k === 'file' && !neverBuilt(id) && S.status?.zones?.[id]?.reasons?.[0]?.code === 'source-missing' ? handCountOf(id, S.status.zones[id].reasons[0].source) > 1 ? TX.now.filesBuilt : TX.now.fileBuilt : TX.now[n.k], { n: rename, s: srcName(S.status?.zones?.[id]?.reasons?.[0]?.source, cy || {}) }))}</b></p>` : '';
}
/** SOG-0824 : la part « lire {n} documents avec votre accès EAD » de la ligne du bouton ; '' quand rien ne se lira. */
const eadReadPart = id => {
  const n = eadReadable() ? eadZonePlan(id).docs : 0;
  return n ? tt(n === 1 ? TX.ead.readOwnOne : TX.ead.readOwn, {
    n
  }) : '';
};
/** Le nombre de fichiers à prendre à la main de la source `s` pour ce pays : celui de la liste de la fiche (UN seul compte, handFileCount). */
function handCountOf(id, s) {
  const cy = cycleOf(id);
  return handFileCount(s, cy.state === 'ready' ? cy.zv?.sources[s] || cy.data.items[s] || null : null);
}
/** Le geste « Mettre à jour ce pays » : TOUJOURS le bouton principal de la fiche quand il est actif (SOG-0509), posé sous la phrase d'état. Le même chemin que le bouton du haut et celui d'un paquet, pour CE pays seul : il prend le fichier vu dans Téléchargements, télécharge ce qui manque, puis construit le pays, sans question ; la ligne dessous dit ce qu'il va faire ;
 *  gris (sans la classe `primary`), il écrit pourquoi (pas de lanceur, ce pays attend un fichier à la main ou la coche d'usage personnel, il est à jour ; l'opération en cours, la carte la dit déjà) ; en cours, il devient son avancement. `seenAny` : un fichier vu dans Téléchargements : la ligne dit alors « prendre le fichier, construire ». */
function updateBlockHtml(id, seenAny = false, step = null) {
  const T = TX.cwb,
    gate = updateGate([id]),
    plan = S.status && statusKnown() ? M.downloadPlan(S.status, [id]) : null;
  if (progressOn(id)) return `<div class="d-upd" data-sheet-update data-running>${progressHtml(id)}</div>`; // le bouton DEVIENT son avancement, sur place : l'étape, « n sur m », la barre, « Arrêter »
  let retake = false,
    off = gate.disabled,
    why = gate.disabled && greyOnce(gate.reason, 'base', 'sheet', true) ? [gate.reason, gate.reason === 'busy' && S.pkg?.job ? tt(TX.pkg
        .takingNote) : tt(TX.greyReason[gate.reason]), gate.reason === 'busy' &&
      !S.pkg?.job ? greyBusyHtml('sheet') : null
    ] :
    null, // `own` : la tête de la base peut dire la même raison, la fiche l'écrit AUSSI, à côté de SON bouton (jamais gris sans sa cause) ; l'opération y est nommée, par la fonction de « Tout mettre à jour » (greyBusyHtml)
    line = '',
    tick = false;
  if (!off && plan) {
    if (plan.upToDate.includes(id)) {
      if (step?.k ===
        'edition-unknown'
      ) { // construit sur un dépôt dont l'édition n'est pas connue : le bouton reste actif, c'est le geste pour retenter la prise sur le site (SOG-0368)
        retake = true;
        why = ['edition-unknown', tt(T.depositReason)];
      } else return gainsBlockHtml(
        id
      ); // jamais un bouton grisé (SOG-0568) : un pays à jour sans rien à recevoir n'a pas de « Mettre à jour » ; sinon la relecture et la mise à jour, chacune avec son geste
    } else if (plan.waiting.includes(id) && seenAny) line = tt(T
      .doLine, { // un fichier est vu dans Téléchargements : le geste le prend, lit avec l'EAD ce qu'il y a à lire (SOG-0824), puis construit
        l: [tt(TX.zx.doPick), eadReadPart(id), tt(T.doBuild)].filter(Boolean).join(', ')
      });
    else if (plan.waiting.includes(id))[off, why] = [true, ['waits-file', S.status.zones?.[id]?.reasons?.[0]?.code === 'source-missing' && !
      neverBuilt(id) ? tt(handCountOf(id, S.status.zones[id].reasons[0].source) > 1 ? T.waitsFilesBuilt : T.waitsFileBuilt) : tt(T
        .waitsFile)
    ]]; // un pays construit sans le fichier à la main de sa source n'a pas de porte fermée : la base est faite
    else if (plan.ead.includes(
        id
      )) { // SOG-0772 (Q-0173 : « Mettre à jour la lance, la fiche aussi ») : « Mettre à jour ce pays » lit les documents avec l'accès EAD quand il est configuré ; sinon il dit que rien n'est lu
      const acc = eadConfigured(),
        ez = eadZonePlan(id);
      if (acc === true && eadBlocked())[off, why] = [true, ['waits-ead', eadSuspendedLine(ez.rows[0]?.source)]];
      else if (acc === true && ez.docs) line = tt(ez.docs === 1 ? TX.ead.doEadOne : TX.ead.doEad, {
        n: ez.docs
      });
      else if (acc === true && eadZoneUnread(id)) { // SOG-0824 : rien à lire et rien à construire : éteint, avec sa cause
        const u = eadZoneUnread(id);
        [off, why, tick] = [true, [u.k, u.line], u.k === 'waits-tick'];
      } else if (acc === true && ez.already.length)[off, why] = [true, ['waits-ead', tt(TX.ead.already, {
        s: eadName(ez.already[0].source)
      })]];
      else if (acc === true) line = tt(T.doLine, { // le plan n'est pas encore lu
        l: tt(T.doBuild)
      });
      else [off, why] = [true, ['waits-ead', acc === false ? tt(TX.ead.noAccess, {
        s: ez.rows.map(r => eadName(r.source))[0] || ''
      }) : tt(TX.stateReading)]]; // l'accès n'est pas encore connu : la lecture du plan, dite (jamais un bouton gris sans phrase)
    } else if (plan.pkg.includes(id)) line = tt(T
      .doLine, { // SOG-0746 amendé : le paquet complet de CE pays, pris par le même geste que « Mettre à jour » (package.js), sans question ; la ligne du paquet dit le poids et porte « Annuler ce paquet »
        l: [tt(T.doPkg), tt(T.doBuild)].join(', ')
      });
    else if (plan.personal.includes(id))[off, why, tick] = [true, ['waits-tick', tt(T.waitsTick)], true];
    else line = tt(T.doLine, {
      l: [plan.fetch.includes(id) ? tt(T.doDl) : '', eadReadPart(id), plan.build.includes(id) ? tt(T.doBuild) : ''].filter(Boolean)
        .join(
          ', ')
    });
    const conn = !off && line ? eadZoneConn(id) :
      ''; // SOG-0824 : la ligne qui annonce une lecture avec l'EAD finit par la connexion de CE pays
    if (conn) line += ` ${conn}`;
  }
  // SOG-0820 : pendant une suspension, toute fiche qui a des documents EAD à lire le dit, bouton allumé ou éteint (éteint par elle : la phrase est déjà sa cause, dite une fois)
  const held = why?.[0] !== 'waits-ead' ? eadHeldRow(id) : null,
    unread = offCountry(id) || held || /^waits-(ead|tick)$/.test(why?.[0] || '') ? null : eadZoneUnread(
      id
    ); // SOG-0824 : ce que le geste ne lira pas, dit sous la ligne ; une fois : un bouton éteint par l'EAD ou par la coche a déjà dit sa cause, et la suspension passe devant
  return `<div class="d-upd" data-sheet-update><p class="d-verbs"><button type="button"${off ? '' : ' class="primary"'} data-act="sheet-update" data-zone="${esc(id)}"${retake ? ' data-retake="1"' : ''}${off ? ' disabled' : ''}>${esc(tt(id === 'nat' ? byZone(id, T.update, T.updateNat) : neverBuilt(id) ? byZone(id, T.build, T.buildZone) : byZone(id, T.update, T.updateZone)))}</button></p>${line && !offCountry(id) ? `<p class="f-muted" data-sheet-update-plan>${esc(line)}</p>` : ''}${held ? `<p class="f-muted" data-sheet-ead-suspended>${esc(eadSuspendedLine(held.source))}</p>` : ''}${unread ? `<p class="f-muted" data-sheet-ead-unread>${esc(unread.line)}</p>` : ''}${why ? `<p class="f-muted" data-sheet-update-reason="${esc(why[0])}" data-grey="${esc(why[0])}">${why[2] ?? esc(why[1])}${tick ? ` <button type="button" class="d-link" data-act="zone-certify">${esc(tt(TX.toCertify))}</button>` : ''}</p>` : ''}</div>`;
}
/** Ce qu'une relecture et une mise à jour apporteraient à un pays à jour (SOG-0568) : une ligne par geste, chacune avec son verbe — « Relire ce pays » (sans téléchargement : le lecteur de la suite relit les sources déjà sur le
 *  poste) et « Mettre à jour ce pays » (une pièce jamais lue : une page à télécharger). Les phrases des gains sont écrites dans la table du lanceur (tools/base_gains.py), une par langue ; '' sans gain. */
function gainsBlockHtml(id) {
  const g = Object.hasOwn(S.status?.zones || {}, id) ? S.status.zones[id].gains : null,
    T = TX.gn;
  const unread = Object.hasOwn(S.status?.zones || {}, id) ? S.status.zones[id].personalUnread || [] :
[]; // SOG-0773 : les sources personnelles dont le fichier est sur le poste, non lues faute de coche
  if (!g || !(g.redo.length || g.update.length || g.waitsTick.length || unread.length)) return '';
  // deux gains aux mêmes mots (les horaires des zones, v29, aux États-Unis et au Canada avec un fichier openAIP) : la phrase le dit une fois
  const said = a => new Set(a.map(x => x.label[li()])),
    list = a => [...said(a)].join(', ');
  // SOG-0777 : les pages que la mise à jour reprend (celles que le lanceur COMPTE, une pour une ligne qui n'en dit rien) ; à partir de deux : « Avec téléchargement de {n} pages. », et la lecture actuelle est REMPLACÉE (les données d'avant ne sont pas « gardées »)
  // les pages se comptent par SOURCE distincte, une fois : le maximum des lignes qui la nomment, jamais leur somme (deux lignes d'une même source : « 2 pages », pas quatre) ; une ligne sans source se compte seule
  const bySource = new Map();
  for (const x of g.update) bySource.set(x.source || x.id, Math.max(bySource.get(x.source || x.id) || 1, x.pages || 1));
  const pages = [...bySource.values()].reduce((n, v) => n + v, 0),
    counted = g.update.some(x => x.pages) && pages >= 2;
  // SOG-0772 : le gain d'une source sous licence personnelle NON déclarée ne s'apporte pas par une relecture : la phrase existante de la coche, son lien, AUCUN bouton « Relire » (aucun mot neuf)
  const tick = g.waitsTick.length || unread.length ? `<div class="d-gain" data-gain="waits-tick"><p class="f-muted" data-sheet-update-reason="waits-tick" data-grey="waits-tick">${esc(tt(TX.cwb.waitsTick))} <button type="button" class="d-link" data-act="zone-certify">${esc(tt(TX.toCertify))}</button></p>${unread.length ? `<p class="f-muted" data-unread-line>${esc(tt(TX.cwb.unreadNoTick, { s: unread.map(x => srcName(x, {})).join(', ') }))}</p>` : ''}${g.waitsTick.length ? `<p class="f-muted" data-gain-fragments>${esc(tt(T.afterTick, { list: list(g.waitsTick) }))}</p>` : ''}</div>` : '';
  return `<div class="d-upd d-gains" data-sheet-update data-gains>
    ${tick}
    ${g.redo.length ? `<div class="d-gain" data-gain="redo"><p><b>${esc(tt(T.redoLine, { list: list(g.redo) }))}</b></p><p class="f-muted">${esc(tt(T.redoNote))}</p><p class="d-verbs"><button type="button" class="primary" data-act="sheet-reread" data-zone="${esc(id)}">${esc(tt(T.btnRedo))}</button></p></div>` : ''}
    ${g.update.length ? `<div class="d-gain" data-gain="update"><p><b>${esc(tt(T.updLine, { list: list(g.update) }))}</b></p><p class="f-muted" data-upd-note>${esc(counted ? tt(T.updNotePages, { n: pages }) : tt(T.updNote))}</p><p class="d-verbs"><button type="button"${g.redo.length ? '' : ' class="primary"'} data-act="sheet-update" data-zone="${esc(id)}" data-gain="1">${esc(tt(byZone(id, TX.cwb.update, TX.cwb.updateZone)))}</button></p><p class="f-muted" data-keep>${esc(tt(counted ? T.replaced : T.keep))}</p></div>` : ''}</div>`;
}
/** Le téléchargement de ce pays qui vient d'échouer (la fin de « Mettre à jour » le dit) : ce que le site a répondu ; le fichier choisi à la main reste le chemin (la FAA : l'abonnement du cycle, UN fichier). '' sans échec. */
function failedHtml(id) {
  const ff = S.result?.set === 'base' && S.result.verb === 'fetch' ? (S.result.out?.failed || []).filter(f => f.zone === id) : [];
  if (!ff.length) return '';
  const nasr = ff.some(f => f.source === 'faa' || f.source === 'faaclass');
  return `<div class="d-src" data-sheet-failed>${S.cw.thread.has(id) ? '' : `<p class="f-warn">${esc(tt(TX.cwb.failedLine, { r: sourcesWhy(ff.map(f => ({ source: f.source, code: f.error, status: f.status ?? null, offline: f.offline === true, host: f.host || '', sentence: !!f.message }))) }))}</p>`}${nasr ? `<p class="f-muted" data-nasr-hint>${nasrHint()}</p>` : ''}${nasr || pickSource(id) ? `<p class="d-zact"><button type="button" data-act="zone-upload" data-zone="${esc(id)}" data-source=""${zoneUploadOff() ? ' disabled' : ''}>${esc(tt(TX.up.choose))}</button>${zoneUploadOff() ? sheetGrey(uploadWhy()) : ''}</p>` : ''}</div>`;
}
/** Le nom court d'une source (celui du catalogue, à défaut celui de la liste du cycle ou son identifiant), sans la parenthèse de ses formats. */
const srcName = (id, cy) => String(catSource(id)?.n?.[li()] || cy.data?.items?.[id]?.label?.[li()] || id).replace(/\s*\(.*\)\s*$/, '');
/** « Ajouter à ma couverture » pour un pays qui n'y est pas : ce que cela demandera (base/cycle { zone } : `addWillAsk` — les sources que le lanceur télécharge seul, celles à prendre à la main avec leurs fichiers attendus, celles qui demandent la coche « Je certifie… », celles déposées et pas encore lues), puis le bouton ; ajouter n'écrit que la couverture, rien n'est téléchargé. Le bouton n'est offert que pour un pays que la suite connaît. */
function addHtml(id, cy) {
  const T = TX.lc,
    w = cy.zv?.addWillAsk,
    known = (S.d?.zones || []).some(z => z.id === id);
  if (!w) return cy.state === 'loading' ? `<p class="f-muted" data-add-state="loading">${esc(tt(byZone(id, T.addReading, T.addReadingZone)))}</p>` : '';
  const nm = s => srcName(s, cy),
    li4 = (key, attr, text) => `<li data-ask="${key}"${attr}>${esc(text)}</li>`,
    hand = w.hand.map(h => `${nm(h.id)}${h.expected.length ? ` (${h.expected.join(', ')})` : ''}`),
    asks = [w.auto.length ? li4('auto', '', tt(T.addAuto, {
        s: w.auto.map(nm).join(', ')
      })) : '', hand.length ? li4('hand', '', tt(T.addHand, {
        s: hand.join(' ; ')
      })) : '', w.personal.length ? li4('personal', '', tt(T.addPersonal, {
        s: w.personal.map(nm).join(', ')
      })) : '',
      w.noReader.length ? li4('noreader', ' data-sheet-noreader', tt(T.addNoReader, {
        s: w.noReader.map(nm).join(', ')
      })) : ''
    ].filter(Boolean);
  return `<div class="d-addask" data-add-ask><p><b>${esc(tt(byZone(id, T.addTitle, T.addTitleZone)))}</b></p><ul>${asks.join('') || li4('nothing', '', tt(T.addNothing))}</ul>${known ? `<p class="d-verbs"><button type="button" class="primary" data-act="add-country" data-zone="${esc(id)}"${frozen() ? ' disabled' : ''}>${esc(tt(byZone(id, T.addBtn, T.addBtnZone)))}</button>${frozen() ? sheetGrey('busy') : ''}</p><p class="f-muted">${esc(tt(byZone(id, T.addNote, T.addNoteZone)))}</p>` : ''}</div>`;
}
/** « Retirer de ma couverture » au pied de la fiche d'un pays de la couverture : un lien, la question d'abord (ses fichiers ne sont jamais purgés). */
function removeHtml(id) {
  return `<p class="d-zact d-remove" data-sheet-remove><button type="button" class="d-link" data-act="remove-country" data-zone="${esc(id)}"${frozen() ? ' disabled' : ''}>${esc(tt(byZone(id, TX.lc.removeBtn, TX.lc.removeZone)))}</button>${frozen() ? sheetGrey('busy') : ''}</p>`;
}
/** « Publier cette zone… » sur la fiche d'un pays construit et pas encore envoyé : ouvre le même plan, pour cette zone (le lanceur sait établir le plan) ; rien sinon. */
function sheetPublishHtml(id, z) {
  if (!planKnown() || z?.publish?.state !== 'unpublished') return '';
  return chap('sheet-publish', `<p class="d-verbs" data-sheet-publish><button type="button" data-act="sheet-publish" data-zone="${esc(id)}"${publishGate().disabled ? ' disabled' : ''}>${esc(tt(TX.lc.sheetPublish))}</button>${publishGate().disabled ? ` <span class="f-muted" data-grey="${esc(publishGate().reason || '')}">${esc(publishReason(publishGate().reason))}</span>` : ''}</p>`);
}
/** Une source d'une zone hors pays : son nom et l'âge de ce qu'elle a lu (routes NAT : leur validité ; autre : la date de son fichier, ou « rien lu ») ; ni coche « téléchargé », ni inventaire (SOG-0370). */
function offSourceHtml(sid, cy) {
  const name = srcName(sid, cy),
    at = cy.zv?.sources?.[sid]?.download?.at || cy.data?.items?.[sid]?.download?.at || '',
    age = sid === 'nat' ? natAge() || tt(TX.cw.offUnread) : at ? tt(TX.cw.on, {
      d: dateWords(at)
    }) : tt(TX.cw.offUnread);
  return `<section class="d-src" data-sheet-source="${esc(sid)}" data-off-source><div class="d-srch"><h4>${esc(name)}</h4>${pageLineHtml(sid)}</div><p class="f-muted" data-off-age>${esc(age)}</p></section>`;
}
/** « copie publiée du … » d'une zone hors pays : la date de ce que le dépôt des données porte (la publication), '' sans. */
function offCopyHtml(id) {
  const b = M.baseOf(S.d?.pub?.base, [id]);
  return b.published && b.at ? `<p class="f-muted" data-off-copy>${esc(tt(TX.cw.offPublished, { d: dateWords(b.at) }))}</p>` : '';
}
/** Les sources d'un pays pour sa fiche : leurs identifiants, chacune avec sa ligne de la liste du cycle (si lue) et son indisponibilité, et celles qui sont disponibles chez leur éditeur (les autres sont dites à part). */
function viewOf(id, cy, off) {
  const ids = off ? offSources(id, cy) : M.sourcesOfZone(id, S.d.cat, S.status, cy.state === 'ready' ? cy.data : null),
    split = ids.map(s => {
      const item = cy.state === 'ready' ? cy.zv?.sources[s] || cy.data.items[s] || null : null;
      return {
        id: s,
        item,
        un: unavailableOf(s, item)
      };
    });
  return {
    ids,
    split,
    avail: split.filter(x => !x.un).map(x => x.id)
  };
}
/** Le pays est construit sur un dépôt à la main dont l'édition n'est pas connue (SOG-0368) : la tuile, les compteurs du groupe et la carte disent ce que dit sa fiche, jamais « à jour ». Le lanceur le dit dans base/status (`datedBy: 'file'`) pour tous les pays ; à défaut (un lanceur plus ancien), la fiche ouverte, dont la liste du cycle est lue, le sait. */
function depositOnly(id) {
  const cy = cycleOf(id),
    z = Object.hasOwn(S.status?.zones || {}, id) ? S.status.zones[id] : null;
  if (!S.d.cov.ids.includes(id) || offCountry(id) || z?.state !== 'up-to-date') return false;
  if (z.datedBy === 'file') return true; // le lanceur le dit pour CHAQUE pays de la liste (base/status) : pas besoin d'ouvrir la fiche
  if (cy.state !== 'ready') return false;
  const v = viewOf(id, cy, false);
  return takingStepOf(id, z, cy, v.avail, v.split)?.k === 'edition-unknown';
}
/** Le texte de la ligne « Procédures : non » et sa RAISON, dite par le lanceur (`procReader`, SOG-0615) : aucun lecteur pour cet État, ou lecture jamais vérifiée ; sans valeur (un lanceur qui ne la dit pas) : « Procédures : non » seul, comme avant. */
const procReasonOf = reader => reader === 'none' ? TX.cw.procNoReader : reader === 'unchecked' ? TX.cw.procUnchecked : TX.cw.procNo;
/** Le bloc d'une source que la suite NE LIT PAS (Naviair) dans la fiche : une ligne neutre, sans bouton de prise ni ligne orange ; les fichiers déjà déposés sont comptés (leurs noms sont dans le bloc replié « Vu par le poste, non lu par la suite »), rien n'est supprimé (SOG-0615). */
function noReaderSourceHtml(id, cy) {
  const T = TX.cw,
    n = (cy.data?.unread || []).find(u => u.id === id)?.files.length || 0;
  return `<section class="d-src" data-sheet-source="${esc(id)}" data-src-tone="muted" data-noreader-src><div class="d-srch"><h4>${esc(srcName(id, cy))}</h4>${pageLineHtml(id)}</div><p class="f-muted" data-noreader-line>${esc(tt(T.noReaderSrc))}</p>${n ? `<p class="f-muted" data-noreader-files>${esc(tt(T.noReaderFiles, { n }))}</p><p class="f-muted" data-noreader-kept>${esc(tt(T.noReaderKept))}</p>` : ''}</section>`;
}
/** SOG-0823 : la pastille d'une fiche, décidée en UN SEUL endroit : l'en-tête, la case ÉTAT et la conclusion de la dernière opération (zoneop.js) la lisent.
 *  { tone, text, pending (la lecture qui décide la pastille est en cours : la vue du pays, la validité des routes d'une zone hors pays), step, stepWord, tn (la teinte) }. */
export function badgeOf(id) {
  const inCov = S.d.cov.ids.includes(id),
    cy = cycleOf(id),
    z = Object.hasOwn(S.status?.zones || {}, id) ? S.status.zones[id] : inCov && cy.zv?.state ? cy.zv.state : null,
    off = inCov && offCountry(id),
    {
      split,
      avail
    } = viewOf(id, cy, off),
    nrIds = inCov && !off ? cy.zv?.addWillAsk.noReader || [] : [],
    step = inCov && !off ? takingStepOf(id, z, cy, avail.filter(s => !nrIds.includes(s)), split) : null,
    tn = tone(id),
    offSt = off ? natStateWord() : null,
    stepWord = step && step.k !== 'kept' ? tt(step.k === 'fetch-failed' ? TX.zst.fetchFailed : TX.zst.editionUnknown) :
    '', // l'étape de la prise : la pastille, la case ÉTAT et le bandeau disent la même chose (SOG-0368)
    badgeTone = off && offSt.text ? offSt.tone : stepWord ? step.k === 'fetch-failed' ? 'err' : 'warn' : tn,
    badgeText = off ? offSt.text || tt(TX.cw.offUnread) : stepWord || (inCov && z?.state === 'stale' && needsFileOf(id) ? tt(missingWord(
        id)) : inCov && ['stale', 'never-built'].includes(z?.state) ? tt(TX.zst[z.state]) :
      tn === 'ok' && scopeMixed(id) ? `${word(tn)} \u00b7 ${tt(TX.sc.legend.mix)}` : tn === 'ok' && redoOf(id) ? gainWord(id) :
      word( // la pastille dit le mot de la case ÉTAT (SOG-0370) ; UN état, celui que la carte dessine : la hachure vert / orange prime sur « relecture possible » (SOG-0754 lot 2), que la fiche dit par son bloc
        tn));
  return {
    tone: badgeTone,
    text: badgeText,
    pending: off && !offSt.text || inCov && !off && cy.state === 'loading',
    step,
    stepWord,
    tn
  };
}
/** La fiche d'un pays : son nom et son état ; les FAITS du pays (construit, publié : une seule fois, jamais sous chaque source) ; « Mettre à jour ce pays » (le bouton principal, juste sous la phrase d'état, ou son avancement) ; la carte de l'opération en cours quand le geste a été refusé et la marche ; ses procédures ; ses sources avec leur « téléchargé »,
 *  l'inventaire de leurs fichiers et leurs gestes de fichier. Un « Fermer » en croix en large, « ← Retour » au téléphone (plein écran) ; '' sans pays ouvert. */
function sheetHtml() {
  const id = S.cw.sheet;
  if (!id) return '';
  const T = TX.cw,
    inCov = S.d.cov.ids.includes(id),
    cy = cycleOf(id),
    z = Object.hasOwn(S.status?.zones || {}, id) ? S.status.zones[id] : inCov && cy.zv?.state ? cy.zv.state :
    null, // l'état du lanceur ; à défaut celui de la vue par pays
    name = nameOf(id),
    procs = S.cw.proc?.zones?.[id],
    off = inCov && offCountry(id), // une zone hors pays (Atlantique Nord) : fiche courte (SOG-0370)
    {
      ids,
      split,
      avail: availAll
    } = viewOf(id, cy, off),
    // SOG-0615 : une source SANS lecteur (le lanceur le dit : addWillAsk.noReader) n'est pas une source à la main — ni prise, ni « édition non connue », ni invitation à déposer ; son bloc est neutre
    nrIds = inCov && !off ? cy.zv?.addWillAsk.noReader || [] : [],
    avail = availAll.filter(s => !nrIds.includes(s)),
    gone = split.filter(x => x.un),
    noReader = (cy.zv?.addWillAsk.noReader || []).map(x => (catSource(x)?.n?.[li()] || x).replace(/\s*\(.*\)\s*$/, '')),
    hands = avail.filter(s => regimeOf(s, split.find(x => x.id === s)?.item) === 'hand'),
    msgSrc = inCov && hands.length ? hands.includes(S.cw.hand.get(id)) ? S.cw.hand.get(id) : hands[0] :
    null, // la source du dernier geste de fichier garde l'avancement et le message
    // un fichier VU dans Téléchargements se prend, que sa source soit « à la main » ou un paquet complet (navpt) : la phrase de tête dit « prenez-la », comme le plan (SOG-0370)
    seenAny = inCov && avail.some(s => ['hand', 'package'].includes(regimeOf(s, split.find(x => x.id === s)?.item)) && handSeen(s, z, split
      .find(x => x.id === s)?.item, cy)),
    needs = inCov && !off ? hands.map(s => {
      const it = split.find(x => x.id === s)?.item,
        st = it?.download?.state;
      return (st === 'late' || st === 'missing') && !handSeen(s, z, it, cy) ? {
        sid: s,
        n: handFileCount(s, it) // le MÊME nombre que la liste de la fiche (« fichiers à prendre ») et que la tête
      } : null;
    }).filter(Boolean) : [], // les sources à la main qui attendent un fichier et dont rien n'est vu
    rename = inCov ? hands.map(s => renameOf(s, z, split.find(x => x.id === s)?.item, cy)).find(Boolean) || '' :
    '', // un fichier vu que la règle de nom refuse vraiment : le bandeau le dit, le bouton est absent
    op = cardAreaHtml('base', 'sheet')
    .trim(); // la carte de l'opération qui a refusé le geste de CETTE fiche ; la fiche ne montre que son pays (son fil), jamais le bilan d'une autre opération ; le fil, la carte et l'avancement de la dernière opération sont SOUS l'état, avant les sources (visibles sans parcourir les inventaires)
  const gp = M.homePack(id, packList().map(x => x.pack), S.cw.grp,
      mainBoxOf), // SOG-0588 : le paquet ouvert, sinon celui de la partie principale du pays, jamais le premier du fichier
    sub = [id.toUpperCase(), gp ? tt(TX.d2.subGroup, {
      g: gp.names[li()] || gp.names[0]
    }) : '', partsText(id)].filter(Boolean).join(' \u00b7 '),
    bd = badgeOf(id),
    {
      step,
      stepWord,
      tn,
      tone: badgeTone,
      text: badgeText
    } = bd,
    facts = inCov && !off ? [buildFact(id, z, step), publishFact(z)].filter(Boolean) : [];
  return chap('sheet-state', `<section class="d-sheet" data-sheet="${esc(id)}" role="region" aria-label="${esc(tt(byZone(id, T.sheetLabel, T.sheetLabelZone), { c: name }))}">
    <header class="d-sheeth"><button type="button" class="d-back" data-act="sheet-close">${esc(tt(T.back))}</button><div class="d-sheett"><h3 data-sheet-name>${esc(name)}</h3><p class="d-sheetsub f-muted" data-sheet-sub>${esc(sub)}</p></div><span class="d-sbadge" data-tone="${esc(badgeTone)}"${badgeText.length > 24 ? ' data-long' : ''} data-sheet-badge><b aria-hidden="true">${M.own(SIGN_OF, badgeTone) || ''}</b> ${esc(badgeText)}</span><button type="button" class="d-x" data-act="sheet-close" aria-label="${esc(tt(TX.cwb.close))}" title="${esc(tt(TX.cwb.close))}"><span aria-hidden="true">\u2715</span></button></header>
    ${readersOn() ? readersSheetHtml(id) : dataSheetHtml(id)}
    ${inCov ? `<div class="d-cells3"><div class="d-sheetst d-cell" data-sheet-state><span class="d-cl">${esc(tt(TX.d2.stateCell))}</span>${off ? `<span class="d-st" data-off-state>${esc(badgeText)}</span>` : stepWord ? `<span class="d-st" data-step-state="${esc(step.k)}"><i class="f-dot" aria-hidden="true"${kind(badgeTone)}></i>${esc(stepWord)}</span>` : zoneStateHtml(id) || `<span class="d-st">${esc(word(tn))}</span>`}</div>${off ? '' : `<ul class="d-ticks d-facts d-cells" data-sheet-facts>${facts.map(f => f.li).join('')}</ul>`}</div>${facts.some(f => f.note) ? `<div class="d-cellnotes" data-cell-notes>${facts.map(f => f.note).join('')}</div>` : ''}` : `<p data-sheet-out>${esc(tt(byZone(id, T.notInCoverage, T.notInCoverageZone), { c: name }))}</p>`}
    ${inCov && !off ? nowHtml(id, seenAny, rename, step, cy, needs, avail) : ''}${inCov ? updateBlockHtml(id, seenAny && !rename, step) : ''}${inCov && !off ? contentsHtml(cy) : ''}${inCov && !off ? olderHtml(id) : ''}
    ${S.cw.proc?.state === 'ready' && !off ? `<p class="f-muted" data-sheet-proc${procs ? '' : ` data-proc-reader="${esc(S.cw.proc.readers?.[id] || '')}"`}>${esc(procs ? tt(T.procYes, { s: procs.map(procName).join(', ') }) : tt(procReasonOf(S.cw.proc.readers?.[id])))}</p>` : ''}
    ${noReader.length && inCov ? `<p class="f-muted" data-sheet-noreader>${esc(tt(T.noReader, { s: noReader.join(', ') }))}</p>` : ''}
    ${inCov ? '' : addHtml(id, cy)}
    ${op ? `<div data-sheet-op>${op}</div>` : ''}${inCov ? threadHtml(id) : ''}${inCov ? bigHtml(id) : ''}${inCov ? failedHtml(id) : ''}
    <h4 class="d-sh">${esc(tt(byZone(id, T.sourcesTitle, T.sourcesZone)))}</h4>${ids.length || nrIds.length ? `${avail.map(s => off ? offSourceHtml(s, cy) : sourceHtml(s, id, z, inCov, s === msgSrc)).join('')}${nrIds.map(s => noReaderSourceHtml(s, cy)).join('')}${S.ctx.launcher ? '' : `<p class="f-muted" data-sheet-more>${esc(tt(T.moreAtPost))}</p>`}${off ? offCopyHtml(id) : ''}${gone.length ? `<h4 data-unavailable-title>${esc(tt(T.unavailableTitle))}</h4>${gone.map(g => unavailableHtml(g.id, g.item, g.un)).join('')}` : ''}` : `<p class="f-muted" data-sheet-nosource>${esc(tt(S.ctx.launcher ? byZone(id, T.noSources, T.noSourcesZone) : T.sourcesAtPost))}</p>`}
    ${inCov && !off ? sheetPublishHtml(id, z) : ''}
    ${inCov && !msgSrc ? `<div data-sheet-msg>${uploadHtml(id)}${zoneMsgHtml(id)}</div>` : ''}${inCov ? removeHtml(id) : ''}</section>`);
}
/** Le bloc de la base sous la barre d'état : la carte (et la fiche à sa droite quand un pays est ouvert, en large), puis « ce qui reste à faire ce mois-ci », puis les paquets. */
export function countriesHtml() {
  if (!S.cw || !S.d) return '';
  const map = chap('map', mapHtml()),
    sheet = sheetHtml(),
    todo = chap('todo', todoHtml()),
    groups = chap('packs', groupsHtml());
  if (!map && !sheet && !groups && !todo) return '';
  return `<div class="d-cw" data-countries${todoStateOf() ? ` data-todo-state="${todoStateOf()}"` : ''}><div class="d-cwtop"${sheet ? ' data-sheet-open' : ''}>${map}${sheet || (map ? `<aside class="d-sheetph" data-sheet-empty><b>${esc(tt(TX.d2.emptyTitle))}</b><p class="f-muted">${esc(tt(TX.d2.emptyHint))}</p></aside>` : '')}</div>${rereadAllHtml()}${todo}${groups}</div>`;
}
/** « Relire tous les pays (n) » (SOG-0568), UN SEUL geste au-dessus de toutes les listes : les pays à jour dont une relecture apporterait quelque chose, le lecteur de la suite relisant ce que le poste détient — aucun téléchargement, aucun hôte.
 *  Offert à partir de deux pays seulement ; jamais lancé tout seul ; pas de bouton grisé : pendant une opération, il n'est pas montré (la marche parle). Il n'a pas d'équivalent pour « Mettre à jour » : les hôtes officiels se lisent un pays à la fois. */
function rereadAllHtml() {
  const ids = S.status && statusKnown() ? M.rereadIds(S.status, S.d?.cov?.ids || []) : [];
  if (ids.length < 2 || S.run || S.zop || S.asking) return '';
  // la durée : une ESTIMATION d'après la taille des pays (1,4 s par Mo, mesuré sur la France : 11,9 s pour 8,3 Mo), dite « environ » ; sans taille connue, la phrase n'en dit pas
  const kb = M.sizeKb(ids, S.d?.zones),
    secs = kb.known === kb.total && kb.total > 0 ? kb.kb / 1024 * 1.4 : 0,
    time = secs >= 90 ? `${Math.round(secs / 60)} min` : secs > 0 ? `${Math.max(10, Math.round(secs / 10) * 10)} s` : '',
    note = time ? tt(TX.gn.allNote, {
      t: time
    }) : tt(TX.gn.allNoteBare);
  return `<p class="d-rereadall" data-reread-all><button type="button" data-act="reread-all">${esc(tt(TX.gn.rereadAll, { n: ids.length }))}</button> <span class="f-muted" data-reread-note>${esc(note)}</span></p>`;
}
/** Le sélecteur qui retrouve l'élément touché après un redessin (le focus lui revient à la fermeture de la fiche). */
function selectorOf(el, zone) {
  const z = CSS.escape(zone);
  return el.closest('[data-wmap]') ? `[data-wmap] [data-zone="${z}"]` : el.closest('[data-todo]') ? `[data-todo] [data-act="open-country"][data-zone="${z}"]` : el.closest('[data-cw-groups]') ? `[data-cw-groups] [data-act="open-country"][data-zone="${z}"]` :
    `[data-act="open-country"][data-zone="${z}"]`;
}
/** Ouvre la fiche d'un pays (toucher sur la carte, dans un paquet ou dans la liste de la phrase d'état) ; sans pays connu, rien. Le focus passe au bouton « Retour ». */
export function openCountry(el) {
  const id = el?.dataset?.zone;
  if (!S.d || !/^[a-z0-9_-]{2,12}$/.test(id || '')) return;
  S.cw.opener = selectorOf(el, id);
  S.cw.sheet = id;
  wantCycle(id);
  wantCollect(id); // la réserve des sources à PDF de ce pays (SOG-0741)
  wantEad(id); // le compte des documents d'une source EAD de ce pays (SOG-0745)
  wantEadPlan(); // SOG-0820 : relu ici si la suspension que le plan disait est passée (sinon rien)
  wantEadZone(id); // SOG-0824 : la durée de la connexion de CE pays
  readNatFor(id);
  readOlderFor(id);
  renderBuild();
  closeControl()?.focus({
    preventScroll: true
  });
}
/** SOG-0735 (2) : les sortes de la zone lues à un cycle plus ancien que le sien (aerodb.staleOf, le fait d'AeroDB : le moteur de route lit la même base), à l'ouverture de sa fiche ; la fiche se
 *  redessine à la réponse. Sans l'accesseur (une base plus ancienne) ou sans réponse : rien n'est dit. Une zone n'est lue qu'une fois par ouverture de l'écran. */
function readOlderFor(id) {
  const ab = S.ctx?.aerodb,
    me = S;
  if (S.cw.older.has(id) || typeof ab?.staleOf !== 'function' || !S.d?.cov?.ids?.includes(id)) return;
  S.cw.older.set(id, {
    phase: 'reading',
    stale: null
  });
  Promise.resolve().then(() => ab.staleOf(id)).catch(() => null).then(async stale => {
    if (S !== me) return;
    const old = !!staleCycleOf(stale);
    S.cw.older.set(id, {
      phase: 'ready',
      stale: old ? stale : null,
      newer: null
    });
    if (S.cw?.sheet === id) renderBuild();
    // ce que le lanceur dit des voies plus récentes (base/scope, la zone seule : une lecture, jamais d'écriture) ; sans lanceur, la fiche le dit (« sur un poste avec le lanceur »)
    if (!old || !S.ctx.launcher) return;
    const final = await readJob('scope', {
      zones: [id]
    });
    if (S !== me) return;
    const n = final?.state === 'done' ? newerOf(final.result, id) : null;
    S.cw.older.set(id, {
      ...S.cw.older.get(id),
      newer: n
    });
    if (n && S.cw?.sheet === id) renderBuild();
  });
}
/** La fin de la ligne « périmé » de la fiche d'un pays (clé de zone_stale.js ENDS, ou null : aucune fin) ; null aussi quand la zone n'a pas de cycle ancien. Lue par la phrase et par la règle « Rien à faire » (nowHtml). */
function olderEnd(id) {
  const o = S.cw.older.get(id);
  return staleCycleOf(o?.stale) ? endKey(o?.newer?.code, {
    place: 'sheet',
    launcher: !!S.ctx.launcher,
    running: zoneBusy(id)
  }) : null;
}
/** La ligne des voies et points périmés d'une zone lue à un cycle ancien (SOG-0735 (2)) : la phrase est celle de zone_stale.js, la même que sous la route de Carburant, au singulier ici ; '' sinon. */
function olderHtml(id) {
  const o = S.cw.older.get(id),
    cycle = staleCycleOf(o?.stale),
    end = olderEnd(id);
  return cycle ? `<p class="f-warn" data-sheet-older data-older="${esc(cycle)}"${end ? ` data-older-end="${esc(end)}"` : ''}>${esc(staleText([{
    name: nameOf(id),
    date: dateWords(cycle),
    end,
    day: o?.newer?.day ? dayText(o.newer.day, lang()) : ''
  }], tt))}</p>` : '';
}
/** Une zone hors pays qui lit les routes NAT : la validité se lit à l'ouverture de sa fiche (rien demandé au réseau : aerodb.natState), puis la fiche se redessine (SOG-0370). */
function readNatFor(id) {
  if (id !== 'nat' || !S.d?.cov?.ids?.includes(id)) return;
  const me = S;
  Promise.resolve(natRead()).then(() => {
    if (S === me && S.cw?.sheet === id) renderBuild();
  });
}
/** Le contrôle de fermeture visible de la fiche : la croix « Fermer » en large, « ← Retour » au téléphone (l'autre est masqué par la mise en page). */
function closeControl() {
  return [...(S.body?.querySelectorAll('[data-sheet] [data-act="sheet-close"]') || [])].find(b => b.offsetParent !== null) || null;
}
/** Ouvre la fiche d'un pays par son identifiant (le lien #data?zone=<id>), sans élément touché. */
export function openCountryById(id) {
  if (!S.d || !/^[a-z0-9_-]{2,12}$/.test(id || '')) return;
  S.cw.opener = '';
  S.cw.sheet = id;
  wantCycle(id);
  wantCollect(id); // la réserve des sources à PDF de ce pays (SOG-0741)
  wantEad(id); // le compte des documents d'une source EAD de ce pays (SOG-0745)
  wantEadPlan(); // SOG-0820 : relu ici si la suspension que le plan disait est passée (sinon rien)
  wantEadZone(id); // SOG-0824 : la durée de la connexion de CE pays
  readNatFor(id);
  readOlderFor(id);
}
/** Ferme la fiche et rend le focus à ce qui l'avait ouverte. */
export function closeSheet() {
  if (!S.cw?.sheet) return;
  const back = S.cw.opener;
  S.cw.sheet = null;
  renderBuild();
  const el = back ? S.body?.querySelector(back) : null;
  (el || S.body?.querySelector('[data-cw-groups] [aria-expanded="true"], [data-wmap]'))?.focus?.({
    preventScroll: true
  });
}
/** Ouvre le paquet touché et ferme les autres (un seul à la fois) ; le même touché le referme. */
export function toggleGroup(id) {
  S.cw.grp = S.cw.grp === id ? null : id;
  S.cw.world = false; // le groupe ouvert cadre la carte, sa fermeture la rend à la couverture
  S.cw.home = false;
  S.cw.view = null;
  renderBuild();
}
/** Le « ? » de la légende : la seconde ligne (hachure, bordure, pointillé) se montre ou se cache. */
export function toggleLegend() {
  S.cw.legend = !S.cw.legend;
  renderBuild();
}
/** « Ajouter à ma couverture » : le pays entre dans la couverture de ce poste (écrite, rien n'est téléchargé : il passe dans « à faire ») ; la fiche, l'état des pays et la liste du mois se relisent. */
export function addCountry(zone) {
  if (!S.d || frozen() || !/^[a-z0-9_-]{2,12}$/.test(zone || '')) return;
  if (!addZones([zone])) return;
  S.ctx.notify(tt(TX.lc.added, {
    c: nameOf(zone)
  }), 'ok');
  forgetReads(false, true);
  renderBuild();
}
/** « Retirer de ma couverture » : une question d'abord (les fichiers du pays restent où ils sont, jamais purgés), puis le pays sort de la couverture de ce poste ; la fiche reste ouverte, comme celle d'un pays hors couverture. */
export async function removeCountry(zone) {
  const me = S;
  if (!S.d || frozen() || !S.d.cov.ids.includes(zone)) return;
  const yes = await S.ctx.ask(tt(TX.lc.removeAsk, {
    c: nameOf(zone)
  }), {
    ok: tt(TX.lc.removeBtn)
  });
  if (S !== me || !yes) return;
  if (!removeZones([zone])) return;
  S.ctx.notify(tt(TX.lc.removed, {
    c: nameOf(zone)
  }), 'ok');
  forgetReads(false, true);
  renderBuild();
}
/** Le pli « Déjà faits » de « ce qui reste à faire » : son état est retenu d'un dessin à l'autre. */
export function toggleDone() {
  S.cw.doneOpen = !S.cw.doneOpen;
}
/** Le pays survolé (souris) : un VOILE clair par-dessus son remplissage sur la carte (jamais un contour : le contour est le signe de la sélection, SOG-0901) et sa ligne marquée dans son paquet ; `id` vide : plus rien. Le voile est un
 *  tracé de plus, de même contour que le pays, posé juste au-dessus de lui (un tracé n'a qu'un remplissage : le sien, plein ou vide, reste ce qu'il est) ; seuls les attributs bougent et le voile est posé ou retiré, rien n'est redessiné. */
export function hoverZone(id) {
  if (!S?.cw || S.cw.hover === (id || null)) return;
  S.cw.hover = id || null;
  for (const el of S.body?.querySelectorAll('[data-hover]') || []) el.removeAttribute('data-hover');
  for (const el of S.body?.querySelectorAll('[data-wveil]') || []) el.remove();
  if (!id) return;
  const sel = `[data-hz="${CSS.escape(id)}"]`,
    path = S.body?.querySelector(`[data-wmap] ${sel}`);
  for (const el of S.body?.querySelectorAll(sel) || []) el.setAttribute('data-hover', '');
  if (!path?.parentNode) return;
  path.parentNode.append(path); // le pays survolé passe au-dessus de ses voisins
  path.parentNode.insertAdjacentHTML('beforeend', veilHtml(path.getAttribute('d'), path.dataset.tone));
}
/** Le voile du pays survolé : un tracé de plus, de même contour, au-dessus de tout (la carte redessinée pendant le survol le reçoit de même). Un pays qui a une teinte d'état (« full ») reçoit un voile léger qui la laisse reconnaître ;
 *  un pays sans état (« empty » : à jour de rien, non lu) un voile franc, qui se voit sur le fond clair. */
const veilHtml = (d, tn) => `<path class="d-wveil" data-wveil="${tn === 'muted' || tn === 'unread' ? 'empty' : 'full'}" data-vt="${esc(tn || '')}" d="${esc(d || '')}" aria-hidden="true"></path>`;
/** Surligne sur la carte les pays d'un paquet de la liste « Ajouter ou retirer » (survol, appui) ; `ids` vide : plus rien. Seuls les attributs bougent. */
export function highlightZones(ids) {
  const set = new Set(ids || []);
  if (set.size === (S.packHl?.size || 0) && [...set].every(z => S.packHl?.has(z))) return;
  S.packHl = set;
  for (const el of S.body?.querySelectorAll('[data-wmap] [data-hl]') || []) el.removeAttribute('data-hl');
  for (const z of set) S.body?.querySelector(`[data-wmap] [data-zone="${CSS.escape(z)}"]`)?.setAttribute('data-hl', '');
}
/** Lit une fois par fiche ouverte (et après chaque opération), sans écrire, la vue du lanceur sur ce pays (base/cycle `{ zone }` : toutes ses sources avec leurs trois étapes, Téléchargements, ce qu'ajouter le pays demandera) : jamais avant l'ouverture, jamais pour un lanceur qui ne
 *  connaît pas le verbe ; refusée tant qu'un autre travail tourne (« occupée », relue dès que l'écran est libre). Pendant la relecture d'une fiche déjà lue, l'ancienne lecture reste affichée (les états « vu » / « manquant » ne clignotent pas). Ne lève jamais. */
export async function wantCycle(zone) {
  const L = S?.ctx?.launcher,
    c = S?.cw?.cycle;
  if (!zone || (c && c.zone === zone && (c.reading || (!c.dirty && (c.state === 'loading' || c.state === 'ready' || c.state ===
      'none'))))) return;
  if (!L || !S.known?.includes('base/cycle')) {
    S.cw.cycle = {
      zone,
      state: 'none'
    };
    return;
  }
  const me = S,
    keep = c && c.zone === zone && c.state === 'ready' ? c.data : null,
    mine = S.cw.cycle = keep ? {
      zone,
      state: 'ready',
      data: keep,
      reading: true
    } : {
      zone,
      state: 'loading',
      reading: true
    };
  if (S.statusP) await S.statusP.catch(() => null);
  if (S !== me) return;
  const final = await readJob('cycle', {
    zone,
    personal: personalPicked(buildZones().ids)
  });
  if (S !== me || S.cw.cycle !== mine) return; // un autre pays a été ouvert pendant la lecture : sa lecture est la sienne
  const data = M.cycleRead(final);
  S.cw.cycle = data ? {
    zone,
    state: 'ready',
    data
  } : final?.status === 409 ? keep ? {
    zone,
    state: 'ready',
    data: keep,
    dirty: true,
    at: Date.now(),
    tries: (c?.tries || 0) + 1
  } : {
    zone,
    state: 'busy',
    at: Date.now(),
    tries: (c?.tries || 0) + 1
  } : {
    zone,
    state: 'unread'
  };
  if (data)
    for (const k of [...S.cw.recv.keys()]) { // la lecture du pays fait foi : un fichier reçu qu'elle ne voit plus n'est plus dit « reçu »
      const [z, src] = k.split('/'),
        r = S.cw.recv.get(k),
        it = z === zone ? data.zoneView?.sources?.[src] || data.items?.[src] : null;
      if (z === zone && !M.fileSeen(r.name, it?.hand?.inDownloads)) S.cw.recv.delete(k);
    }
  renderBuild();
}
/** Lit, sans écrire, le journal du lanceur (base/last, K191) : la dernière opération de la prise, du téléchargement, de la construction et de la mise à jour, qui survit au rechargement de la page ; la fiche d'un pays en tire le fil de sa dernière opération (zoneop.js : threadOf).
 *  Lue une fois à l'ouverture de l'écran et après chaque fin d'opération, par la file de l'écran (serial) comme les autres lectures ; un lanceur qui n'a pas le verbe n'est pas interrogé (le fil reste celui que la page tient en mémoire). L'ancienne lecture reste affichée pendant la relecture. Ne lève jamais. */
export async function wantLast() {
  const L = S?.ctx?.launcher,
    c = S?.cw?.last;
  if (c && (c.reading || (!c.dirty && (c.state === 'loading' || c.state === 'ready' || c.state === 'none')))) return;
  if (!L || !S.known?.includes('base/last')) {
    S.cw.last = {
      state: 'none'
    };
    return;
  }
  const me = S,
    keep = c && c.state === 'ready' ? c.data : null,
    mine = S.cw.last = keep ? {
      state: 'ready',
      data: keep,
      reading: true
    } : {
      state: 'loading',
      reading: true
    };
  if (S.statusP) await S.statusP.catch(() => null);
  if (S !== me) return;
  const final = await readJob('last', {});
  if (S !== me || S.cw.last !== mine) return;
  const data = M.lastOf(final);
  S.cw.last = data ? {
    state: 'ready',
    data
  } : final?.status === 409 ? keep ? {
    state: 'ready',
    data: keep,
    dirty: true,
    at: Date.now(),
    tries: (c?.tries || 0) + 1
  } : {
    state: 'busy',
    at: Date.now(),
    tries: (c?.tries || 0) + 1
  } : {
    state: 'unread'
  };
  renderBuild();
}
/** Un travail du lanceur en lecture seule (le verbe `base/<verb>`), passé à la file de l'écran ; refusé (`{ status: 409 }`, sans appel) quand une opération tourne à l'instant du départ ; null si le lanceur n'a pas répondu. Ne lève jamais. */
export async function readJob(verb, args) {
  const L = S?.ctx?.launcher;
  try {
    return await serial(() => busyNow() ? {
      status: 409
    } : untilPlace(() => L.job(ROUTE, {
      set: 'base',
      verb,
      args,
      why: M.jobWhy(verb) // SOG-0916 b (c)
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    })));
  } catch {
    return null;
  }
}
/** Lit « ce qui reste à faire ce mois-ci » : la liste du cycle (base/cycle sans pays) lue une fois à l'ouverture de l'écran, puis après chaque opération ; sans lanceur ni verbe, rien n'est lu (le bloc n'est pas dessiné). L'ancienne liste reste affichée pendant la relecture. Ne lève jamais. */
export async function wantTodo() {
  const L = S?.ctx?.launcher,
    c = S?.cw?.todo;
  if (c && (c.reading || (!c.dirty && (c.state === 'loading' || c.state === 'ready' || c.state === 'none')))) return;
  if (!L || !S.known?.includes('base/cycle')) {
    S.cw.todo = {
      state: 'none'
    };
    return;
  }
  const me = S,
    keep = c && c.state === 'ready' ? c.data : null,
    mine = S.cw.todo = keep ? {
      state: 'ready',
      data: keep,
      reading: true
    } : {
      state: 'loading',
      reading: true
    };
  if (!keep) renderBuild();
  if (S.statusP) await S.statusP.catch(() => null);
  if (S !== me) return;
  const final = await readJob('cycle', {
    personal: personalPicked(buildZones().ids)
  });
  if (S !== me || S.cw.todo !== mine) return;
  const data = M.cycleRead(final),
    said = data || final?.status === 409 ? null : await launcherState(
      final); // la cause d'une lecture qui échoue : dite par la fonction du cadre, une fois
  if (S !== me || S.cw.todo !== mine) return;
  S.cw.todo = data ? {
    state: 'ready',
    data
  } : final?.status === 409 ? keep ? {
    state: 'ready',
    data: keep,
    dirty: true,
    at: Date.now(),
    tries: (c?.tries || 0) + 1
  } : {
    state: 'busy',
    at: Date.now(),
    tries: (c?.tries || 0) + 1
  } : {
    state: 'unread',
    said: said?.text || ''
  };
  renderBuild();
  refreshFoldStates(); // les plis des autres jeux disent ce que la liste du cycle vient d'en lire (`datasets`)
}
/** Lit une fois, sans écrire, d'où viennent les procédures de chaque pays (base/coverage : `procSources`, SOG-0264) pour la hachure de la carte ; pas de lecture sans lanceur ni sans le verbe, ni pendant un autre travail (relue au prochain dessin). Ne lève jamais. */
export async function wantProc() {
  const L = S?.ctx?.launcher;
  if (!L || !S.known?.includes('base/coverage') || S.cw.proc?.state === 'loading' || S.cw.proc?.state === 'ready') return;
  const me = S;
  if (S.cov?.rows) { // le tableau de couverture a déjà lu la même chose
    S.cw.proc = {
      state: 'ready',
      zones: M.procZonesOf(S.cov.rows),
      readers: M.procReadersOf(S.cov.rows)
    };
    return renderBuild();
  }
  const cw = S.cw;
  cw.proc = {
    state: 'loading',
    zones: {},
    readers: {}
  };
  cw.procP = new Promise(done => {
    cw.procDone = done; // le tableau « Couverture par pays » qui s'ouvre pendant la lecture l'attend (covtable.js)
  });
  try {
    if (S.statusP) await S.statusP.catch(() => null);
    if (S !== me) return;
    if (busyNow()) {
      cw.proc = null;
      return;
    }
    const final = await readJob('coverage', {});
    if (S !== me) return;
    const rows = final?.status === 409 ? null : M.coverageOf(final);
    cw.proc = {
      state: rows ? 'ready' : 'unread',
      zones: rows ? M.procZonesOf(rows) : {},
      readers: rows ? M.procReadersOf(rows) : {}
    };
    cw.procRows = rows; // le tableau « Couverture par pays » reprend cette lecture à sa première ouverture (une seule lecture)
    if (rows) renderBuild();
  } finally {
    cw.procDone();
    cw.procP = null;
  }
}
/** Ce qui se lit après un dessin complet de l'écran : les procédures par pays (la hachure), la liste du cycle (« ce qui reste à faire ») et, si une fiche est ouverte, la vue de son pays. */
export function afterDraw() {
  if (!S?.cw) return;
  wantSetStates(); // l'état des autres jeux, dit par les verbes d'état du lanceur (SOG-0119)
  wantProc();
  wantScope
    (); // SOG-0754 lot 2 : l'état de ce poste, type par type, APRÈS le reste (jamais avant la carte, jamais dans un onglet caché, jamais pendant une opération)
  wantTodo();
  wantLast();
  wantPlan(); // ce que « Publier » emporterait (base/publish à blanc)
  if (S.cw.sheet) wantCycle(S.cw.sheet);
  if (S.cw.sheet) wantCollect(S.cw.sheet); // la réserve des sources à PDF de ce pays (base/collect, état)
  if (S.cw.sheet) wantEad(S.cw.sheet); // le compte des documents d'une source EAD (base/ead, état)
  wantEadPlan(); // SOG-0772 : le plan de l'EAD (base/ead-plan : une lecture, aucune requête vers l'EAD), une fois par montage
}
/** Les lectures à refaire (une opération vient de finir, un fichier a été envoyé : les fichiers ont bougé). La liste du cycle et la vue du pays ouvert sont marquées « à relire » (elles restent affichées jusqu'à la réponse) ; `all` : les procédures aussi (après un rechargement des données). */
export function forgetReads(all = true, status = false) {
  if (!S?.cw) return;
  if (S.cw.cycle) S.cw.cycle.dirty = true;
  if (S.cw.todo) S.cw.todo.dirty = true;
  if (S.cw.last) S.cw.last.dirty = true;
  S.cw.older.clear(); // SOG-0735 (2) : une opération a pu changer le cycle lu d'une zone ; celle de la fiche ouverte se relit tout de suite
  if (S.cw.sheet) readOlderFor(S.cw.sheet);
  forgetSetStates();
  forgetPlan();
  forgetScope();
  if (S.cw.sheet) readNatFor(S.cw.sheet); // SOG-0823 : la validité des routes se relit aussi : la pastille et la conclusion suivent la même
  if (all && S.cw.proc?.state !== 'loading') S.cw.proc = null;
  if (status) S.cw.statusDirty =
    true; // un fichier a bougé sans rechargement des données (une prise, un envoi, un plan) : l'état des pays se relit aussi
}
/** Quand l'écran est libre (aucune opération) : relit ce qui est « à relire » ou qu'une opération avait refusé — appelée à chaque redessin des panneaux, ne relit jamais une lecture qui a échoué (pas de boucle). */
export function readsIdle() {
  const c = S?.cw;
  if (!c || !S.d || busyNow()) return;
  if (c.statusDirty) {
    c.statusDirty = false;
    refreshStatus(S.d.cov.ids); // les lectures qui suivent attendent celle-ci (S.statusP)
  }
  // une lecture que le lanceur a refusée (une autre opération tourne chez lui sans que la page la connaisse) est retentée tout de suite deux fois (la fin d'une opération la débloque), puis au plus toutes les 4 s : chaque relecture redessine l'écran, qui rappelle readsIdle, et le lanceur occupé faisait tourner la page en boucle
  const due = r => !!r && (r.dirty || r.state === 'busy') && !(r.tries >= 3 && Date.now() - r.at < 4000);
  if (c.sheet && due(c.cycle)) wantCycle(c.sheet);
  if (due(c.todo)) wantTodo();
  if (due(c.last)) wantLast();
  setStatesIdle(); // l'état des autres jeux : relu quand il est « à relire » ou qu'un refus l'a laissé en attente
  wantScope
    (); // SOG-0754 lot 2 : l'état de ce poste par type (la table attend une opération qui finit, un onglet qui redevient visible, l'état lu)
  wantPlan(); // le plan de « Publier » : lu dès que l'état des zones l'est, relu quand il est « à relire »
}
/** La mise en page propre à la carte, aux paquets et à la fiche (à côté de STYLE, jetons du cadre). En large la fiche est à droite de la carte ; au téléphone elle recouvre l'écran (position fixe, son propre défilement). */
export const CW_STYLE = `
[data-module="data"]{--d-ok-bg:color-mix(in srgb,var(--sog-ok) 12%,var(--sog-surface));--d-warn-bg:color-mix(in srgb,var(--sog-warn) 13%,var(--sog-surface));--d-err-bg:color-mix(in srgb,var(--sog-err) 11%,var(--sog-surface));--d-soft:color-mix(in srgb,var(--sog-muted) 9%,var(--sog-surface));--d-acc-bg:color-mix(in srgb,var(--sog-accent) 9%,var(--sog-surface));--d-sea:color-mix(in srgb,var(--sog-accent) 7%,var(--sog-surface));--d-ok-line:color-mix(in srgb,var(--sog-ok) 40%,var(--sog-surface));--d-err-line:color-mix(in srgb,var(--sog-err) 40%,var(--sog-surface));--d-warn-line:color-mix(in srgb,var(--sog-warn) 45%,var(--sog-surface))}
/* l'en-tête du cycle : le titre, sa barre, la phrase d'état en légende, le bouton et, à côté, ce qu'il fait (la forme de la maquette validée, lot D2) */
[data-module="data"] [data-data-head]{border:0;background:none;box-shadow:none;padding:0;margin:0 0 6px}
[data-module="data"] [data-data-head] p{margin:2px 0}
[data-module="data"] .d-title{margin:6px 0 6px;font-size:1.25rem;font-weight:700;line-height:1.25}
[data-module="data"] .d-title-ok{color:var(--sog-ok)}
[data-module="data"] .d-cbar{height:8px;background:var(--d-soft);border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);overflow:hidden}
[data-module="data"] .d-cbar>i{display:block;height:100%;background:var(--sog-ok)}
[data-module="data"] .d-lastop{margin:10px 0 0;color:var(--sog-muted);font-size:.7rem;letter-spacing:.03em}[data-module="data"] .d-lastop b{font-weight:400;text-transform:uppercase}[data-module="data"] [data-result-text]{margin:2px 0 8px;font-weight:400}
[data-module="data"] .d-pi{white-space:nowrap}
[data-module="data"] .d-cap .d-pi button{margin-block:-6px}
[data-module="data"] .d-cap{margin:6px 0 2px;color:var(--sog-muted);font-size:var(--sog-size-xs,.8rem);line-height:1.4}
[data-module="data"] .d-cap button{min-height:var(--sog-touch);padding:0 2px;border:0;background:none;color:var(--sog-link);text-decoration:underline;font:inherit}
[data-module="data"] .d-cap button[aria-expanded="true"]{font-weight:700;outline:0}
[data-module="data"] [data-choose-hint=aimbe] [data-be-pdf],[data-module="data"] [data-choose-hint=aimbe] [data-be-page]{display:block}
[data-module="data"] .d-go{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:center;margin:4px 0}
[data-module="data"] .d-go>.d-verbs{margin:0}
[data-module="data"] .d-go>[data-update-reason]{flex:1 1 100%;margin:0}
[data-module="data"] .d-go [data-verb="update"]{min-width:230px;font-weight:600}
[data-module="data"] .d-what{flex:1 1 260px;min-width:0;font-size:.85rem}
[data-module="data"] .d-what p{margin:2px 0}
/* la page : une colonne ; en large, deux (la fiche d'un pays est une carte collante à droite, tout le reste à gauche) */
[data-module="data"] .d-page{min-width:0}
[data-module="data"] .d-page>.f-card{margin-bottom:var(--sog-gap)}
[data-module="data"] .d-cw{display:grid;gap:12px;margin:4px 0 12px;min-width:0}
[data-module="data"] .d-cwtop{display:grid;gap:12px;min-width:0}
/* les titres de section : petites capitales, leur aide sur la même ligne */
[data-module="data"] .d-sh{margin:18px 0 8px;padding:0 0 6px;border-bottom:1px solid var(--sog-border);font-size:.8em;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--sog-muted);line-height:1.4}
[data-module="data"] .d-sh small{font-size:1em;font-weight:400;letter-spacing:0;text-transform:none}
[data-module="data"] .d-sh2{margin:12px 0 4px;padding:0;border:0}
/* la carte */
[data-module="data"] .d-wmapbox{margin:0;min-width:0}
[data-module="data"] .d-mapbar{display:flex;flex-wrap:wrap;gap:0 12px;align-items:center;justify-content:space-between;min-height:var(--sog-touch)}
[data-module="data"] .d-maplinks{display:inline-flex;flex-wrap:wrap;gap:0 12px}
[data-module="data"] .d-maplinks .d-link{margin-left:0}
[data-module="data"] .d-mapframe{position:relative;border:1px solid var(--sog-border);background:var(--d-sea);overflow:hidden}
[data-module="data"] .d-wmap{display:block;width:100%;height:auto;max-height:clamp(240px,calc(100vh - 480px),380px);margin:0 auto;border:0;background:none;touch-action:pan-y;cursor:grab;user-select:none}
[data-module="data"] .d-zoom{flex:none;display:inline-flex;gap:4px}
[data-module="data"] .d-zoom button{min-width:var(--sog-touch);min-height:var(--sog-touch);padding:0;font-size:1.2rem;font-weight:700}
[data-module="data"] .d-wz{stroke-width:1.1px;vector-effect:non-scaling-stroke;fill-opacity:.3;cursor:pointer;stroke:var(--sog-muted);fill:var(--sog-muted);outline:none}
[data-module="data"] .d-wz[data-tone=ok]{stroke:var(--sog-ok);fill:var(--sog-ok)}
[data-module="data"] .d-wz[data-tone=warn]{stroke:var(--sog-warn);fill:var(--sog-warn)}
[data-module="data"] .d-wz[data-redo]{fill:url(#d-redo);fill-opacity:1}
/* SOG-0754 lot 2 : la force du vert d'un pays à jour = les types présents sur ce poste (quatre pas, une fois la table là) ; la hachure vert / orange : une partie à jour, une partie à refaire */
[data-module="data"] .d-wz[data-tone=ok][data-dn="1"]{fill-opacity:.2}
[data-module="data"] .d-wz[data-tone=ok][data-dn="2"]{fill-opacity:.4}
[data-module="data"] .d-wz[data-tone=ok][data-dn="3"]{fill-opacity:.6}
[data-module="data"] .d-wz[data-tone=ok][data-dn="4"]{fill-opacity:.8}
[data-module="data"] .d-wz[data-mix]{fill:url(#d-mix);fill-opacity:1}
[data-module="data"] .d-sw4{display:inline-flex;margin-right:4px}
[data-module="data"] .d-lgd .d-sw.d-swwide{width:56px;border-radius:6px}
[data-module="data"] .d-lgx{margin:4px 0}
[data-module="data"] .d-lgd .d-sw4 .d-sw,[data-module="data"] [data-cw-legend-more] .d-sw4 .d-sw{width:14px;height:12px;margin:0;border-radius:0;border:1px solid var(--sog-ok)}
[data-module="data"] [data-dn-more]{display:block;margin-top:2px}
[data-module="data"] .d-sw[data-dn="1"]{background:color-mix(in srgb,var(--sog-ok) 20%,var(--d-sea))}
[data-module="data"] .d-sw[data-dn="2"]{background:color-mix(in srgb,var(--sog-ok) 40%,var(--d-sea))}
[data-module="data"] .d-sw[data-dn="3"]{background:color-mix(in srgb,var(--sog-ok) 60%,var(--d-sea))}
[data-module="data"] .d-sw[data-dn="4"]{background:color-mix(in srgb,var(--sog-ok) 80%,var(--d-sea))}
[data-module="data"] .d-sw[data-mix]{background:repeating-linear-gradient(-45deg,var(--sog-ok) 0 ${HATCH_PX.mix / 2}px,var(--sog-warn) ${HATCH_PX.mix / 2}px ${HATCH_PX.mix}px);border-color:var(--sog-ok)}
[data-module="data"] .d-rdtitle.d-dntitle{min-height:2lh}
@container data (min-width:900px){
[data-module="data"] [data-dn-count]{display:none}
}
@container data (max-width:899px){
[data-module="data"] [data-dn-count-more]{display:none}
}
@media (min-width:900px){
[data-module="data"] .d-rdtitle.d-dntitle{min-height:1lh}
}
[data-module="data"] .f-dot[data-redo]{background:transparent;box-shadow:inset 0 0 0 2px var(--sog-ok)}
[data-module="data"] .d-sw[data-redo]{background:repeating-linear-gradient(135deg,var(--sog-ok) 0 ${HATCH_PX.redo / 2}px,var(--sog-surface) ${HATCH_PX.redo / 2}px ${HATCH_PX.redo}px);border-color:var(--sog-ok)}
[data-module="data"] .d-gcb[data-redo]{position:relative;border-left-color:transparent}
[data-module="data"] .d-gcb[data-redo]::before{content:"";position:absolute;left:-6px;top:-1px;bottom:-1px;width:6px;background:repeating-linear-gradient(135deg,var(--sog-ok) 0 ${HATCH_PX.redo / 2}px,var(--sog-surface) ${HATCH_PX.redo / 2}px ${HATCH_PX.redo}px)}
[data-module="data"] .d-gains .d-gain{border-left:3px solid var(--sog-border);padding:2px 0 2px 9px;margin:0 0 8px}
[data-module="data"] .d-gains .d-gain p{margin:0 0 6px}
[data-module="data"] .d-wz[data-tone=err]{stroke:var(--sog-err);fill:var(--sog-err)}
[data-module="data"] .d-wz[data-tone=muted]{fill-opacity:.1}
[data-module="data"] .d-wz[data-tone=unread]{fill-opacity:.12;stroke-dasharray:3 2}
[data-module="data"] .d-wz[data-tone=busy]{stroke:var(--sog-accent);fill:var(--sog-accent)}
[data-module="data"] .d-wz[data-tone=rd]{fill-opacity:1;stroke-width:1px}
[data-module="data"] .d-wz[data-rd="0"]{fill:var(--sog-muted);fill-opacity:.25;stroke:none}
[data-module="data"] .d-sw[data-rd="0"]{background:color-mix(in srgb,var(--sog-muted) 25%,var(--sog-surface));border:0}
[data-module="data"] .d-wz[data-rd="1"]{fill:var(--sog-muted);fill-opacity:.25}
[data-module="data"] .d-sw[data-rd="1"]{background:transparent}
[data-module="data"] .d-wz[data-rd="2"],[data-module="data"] .d-sw[data-rd="2"]{fill:color-mix(in srgb,var(--sog-reader) 35%,var(--sog-surface));background:color-mix(in srgb,var(--sog-reader) 35%,var(--sog-surface))}
[data-module="data"] .d-wz[data-rd="3"],[data-module="data"] .d-sw[data-rd="3"]{fill:color-mix(in srgb,var(--sog-reader) 65%,var(--sog-surface));background:color-mix(in srgb,var(--sog-reader) 65%,var(--sog-surface))}
[data-module="data"] .d-wz[data-rd="4"],[data-module="data"] .d-sw[data-rd="4"]{fill:var(--sog-reader);background:var(--sog-reader)}
[data-module="data"] .d-wz[data-rd="1"],[data-module="data"] .d-wz[data-rd="2"],[data-module="data"] .d-wz[data-rd="3"],[data-module="data"] .d-wz[data-rd="4"]{stroke:var(--sog-reader);stroke-opacity:1}
[data-module="data"] .d-sw[data-rd="1"],[data-module="data"] .d-sw[data-rd="2"],[data-module="data"] .d-sw[data-rd="3"],[data-module="data"] .d-sw[data-rd="4"]{border:1px solid var(--sog-reader)}
[data-module="data"] .d-lgb{border:0;background:none;color:inherit;font:inherit;padding:0;min-height:32px;cursor:pointer}
[data-module="data"] .d-lgb[aria-expanded="true"]{text-decoration:underline}
[data-module="data"] .d-rdleglist{list-style:none;margin:4px 0;padding:0;columns:2 180px;max-height:12em;overflow:auto}
[data-module="data"] .d-rdleglist button{min-height:32px}
[data-module="data"] .d-layers{display:flex;margin:8px 0;border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);overflow:hidden}
[data-module="data"] .d-layers button{flex:1 1 50%;min-height:var(--sog-touch, 44px);border:0;border-radius:0;background:var(--sog-surface);color:var(--sog-fg);font:inherit}
[data-module="data"] .d-layers button[aria-checked="true"]{background:var(--sog-fg);color:var(--sog-surface)}
[data-module="data"] .d-mapsub{margin:0 0 4px}
[data-module="data"] .d-vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
[data-module="data"] .d-rdfam th{padding-top:12px;font-size:.85em;letter-spacing:.03em;text-transform:uppercase;color:var(--sog-muted)}
@media (min-width:900px){
[data-module="data"] .d-maphead{display:flex;align-items:flex-end;justify-content:space-between;gap:12px;margin:4px 0 2px;padding:0 0 6px;border-bottom:1px solid var(--sog-border)}
/* L102 en allemand à 1280 (rouge hérité) : la phrase « Votre base » tient sur une ligne (liens à 4 px au lieu de 8) et le texte à côté du bouton « Tout mettre à jour » sur deux (le bouton prend la largeur de ses mots au lieu de 230 px) : la première rangée de paquets tient à l'écran, sans un mot changé, sans taille de police changée, et sans rien resserrer au-dessus de « La carte » (le radio y recouvrirait le texte) */
[data-module="data"] .d-statehead [data-state-sentence] [data-filter]{padding:0 4px}
[data-module="data"] .d-page [data-build]>.d-statehead .d-all .d-go button[data-verb]{min-width:0}
[data-module="data"] .d-maphead .d-sh{margin:0;padding:0;border:0;flex:1 1 auto}
[data-module="data"] .d-maphead .d-layers{margin:-16px 0 -6px;flex:0 0 auto;min-width:220px}
[data-module="data"] .d-maphead .d-layers button{min-height:32px}
[data-module="data"] .d-mapsub{display:none}
}
[data-module="data"] .d-rdtitle{margin:6px 0}
[data-module="data"] .d-rdfams{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
[data-module="data"] .d-rdfams button{min-height:var(--sog-touch, 44px);padding:0 12px;border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);background:var(--sog-surface);color:inherit;font:inherit}
[data-module="data"] .d-rdfams button[aria-pressed="true"]{background:var(--sog-fg);color:var(--sog-surface)}
[data-module="data"] .d-rdsum{margin:12px 0 0}
[data-module="data"] .d-rdlist{list-style:none;margin:0;padding:0}
[data-module="data"] .d-rdrow{border-top:1px solid var(--sog-border)}
[data-module="data"] .d-rdhead{display:block;width:100%;min-height:var(--sog-touch, 44px);padding:10px 0;text-align:left;border:0;background:none;color:inherit;font:inherit}
/* le signe de dépliage du résumé suit le DERNIER mot : une espace insécable en tête du pseudo-élément le colle à lui, jamais seul sur une ligne */
[data-module="data"] .d-rdchev::before{content:"\\00a0▸";margin-left:2px}
[data-module="data"] button.d-rdhead[aria-expanded="true"] .d-rdchev::before{content:"\\00a0▾"}
[data-module="data"] .d-rdmore{padding:0 0 10px 12px}
[data-module="data"] .d-rdmore p{margin:2px 0}
[data-module="data"] .d-rdsheet{margin:8px 0}
[data-module="data"] .d-rdtable{width:100%;border-collapse:collapse;margin:8px 0}
[data-module="data"] .d-dnt{display:flex;align-items:center;gap:8px;width:100%;min-height:var(--sog-touch, 44px);padding:4px 0;border:0;background:none;color:inherit;font:inherit;text-align:left;cursor:pointer}
[data-module="data"] .d-dnt .d-chev{flex:none;width:7px;height:7px;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(-45deg);margin:0 4px 0 2px}
[data-module="data"] .d-dnt[aria-expanded=true] .d-chev{transform:rotate(45deg)}
[data-module="data"] .d-rdtable th,[data-module="data"] .d-rdtable td{padding:6px 4px;border-top:1px solid var(--sog-border);text-align:left;vertical-align:top}
[data-module="data"] .d-rdtable .d-rdst{text-align:right;white-space:nowrap}
[data-module="data"] .d-now{margin:10px 0 4px;padding:8px 10px;border-left:4px solid var(--sog-accent);background:var(--d-acc-bg)}
[data-module="data"] .d-now[data-now=fresh]{border-left-color:var(--sog-ok)}
[data-module="data"] .d-wz[data-approx]{stroke-dasharray:4 3}
[data-module="data"] .d-wz[data-grp],[data-module="data"] .d-wz[data-hl],[data-module="data"] .d-wz[data-sel]{stroke:var(--sog-accent);stroke-width:2.6px;stroke-dasharray:none}
/* le survol pose un voile clair par-dessus le remplissage, quelle que soit la teinte du pays (plein ou vide), jamais un contour (SOG-0901, l'ergonome, 10 déc.) ; la sélection allume son seul contour, sans toucher au remplissage */
[data-module="data"] .d-wveil{fill:var(--sog-on-status);fill-opacity:.35;stroke:none;pointer-events:none}
[data-module="data"] .d-wveil[data-vt=ok]{fill:color-mix(in srgb,var(--sog-ok) 55%,var(--sog-on-status))}
[data-module="data"] .d-wveil[data-vt=warn]{fill:color-mix(in srgb,var(--sog-warn) 55%,var(--sog-on-status))}
[data-module="data"] .d-wveil[data-vt=err]{fill:color-mix(in srgb,var(--sog-err) 55%,var(--sog-on-status))}
[data-module="data"] .d-wveil[data-vt=busy]{fill:color-mix(in srgb,var(--sog-accent) 55%,var(--sog-on-status))}
[data-module="data"] .d-wveil[data-vt=rd]{fill:color-mix(in srgb,var(--sog-reader) 55%,var(--sog-on-status))}
[data-module="data"] .d-wveil[data-wveil=empty]{fill:color-mix(in srgb,var(--sog-accent) 30%,var(--sog-on-status));fill-opacity:.55}
[data-module="data"] .d-wz:focus-visible{stroke:var(--sog-text,currentColor);stroke-width:3px}
[data-module="data"] .d-sw[data-grp]{background:transparent;border:2px solid var(--sog-accent)}
[data-module="data"] .d-lgd{display:flex;align-items:flex-start;gap:8px;margin:4px 0 0}
[data-module="data"] .d-lgl{flex:1;min-width:0}
[data-module="data"] .d-lgl{display:flex;flex-wrap:wrap;gap:2px 14px;font-size:.85em;min-height:var(--sog-touch);align-content:center}
[data-module="data"] .d-lgi{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
[data-module="data"] .d-lgd .d-sw,[data-module="data"] [data-cw-legend-more] .d-sw{margin:0 4px 0 0;border-radius:50%;width:12px;height:12px}
[data-module="data"] .d-lg{flex:none;min-width:var(--sog-touch);min-height:var(--sog-touch);padding:0;border-radius:50%}
[data-module="data"] [data-cw-legend-more]{margin:2px 0 0}
/* la page suit SA largeur (celle de l'écran, que la barre ou le rail du cadre fait varier), pas celle de la fenêtre : requêtes de conteneur sur l'enveloppe de l'écran */
[data-module="data"] [data-body]{container:data / inline-size}
/* les groupes de pays : des cartes en deux colonnes ; le groupe ouvert, encadré de bleu sur toute la largeur, ses pays en tuiles */
[data-module="data"] .d-groups{min-width:0}
[data-module="data"] .d-gl{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:minmax(0,1fr);gap:6px;border:0}
[data-module="data"] .d-gp{min-width:0;border:1px solid var(--sog-border);background:var(--sog-surface);border-radius:var(--sog-radius-s)}
[data-module="data"] .d-gp[data-open=true]{grid-column:1/-1;border:2px solid var(--sog-accent);background:var(--d-acc-bg)}
[data-module="data"] .d-gh{display:flex;align-items:center;gap:8px;width:100%;min-height:var(--sog-touch, 44px);padding:calc(var(--sog-pad-y, 12px) - 7px) calc(var(--sog-pad-x, 14px) - 2px);background:none;border:0;color:inherit;font:inherit;text-align:left;cursor:pointer}
[data-module="data"] .d-gname{flex:1;min-width:0;display:grid;gap:1px;overflow-wrap:anywhere}
[data-module="data"] .d-gtitle b{font-weight:700}
[data-module="data"] .d-gcount{margin-left:6px}
[data-module="data"] .d-gsum{font-size:.88em}
[data-module="data"] [data-sum-tone=ok]{color:var(--sog-ok)}
[data-module="data"] [data-sum-tone=warn]{color:var(--sog-warn);font-weight:600}
[data-module="data"] [data-sum-tone=err]{color:var(--sog-err);font-weight:600}
[data-module="data"] [data-sum-tone=busy]{color:var(--sog-accent);font-weight:600}
[data-module="data"] [data-sum-tone=muted]{color:var(--sog-muted)}
[data-module="data"] .d-gh .d-chev{order:-1;flex:none;width:7px;height:7px;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(-45deg);margin:0 4px 0 2px}
[data-module="data"] .d-gh[aria-expanded=true] .d-chev{transform:rotate(45deg)}
[data-module="data"] .d-gb{padding:0 10px 10px}
[data-module="data"] .d-gc{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
[data-module="data"] .d-gcb{display:flex;flex-direction:column;align-items:flex-start;justify-content:center;gap:0;width:100%;height:100%;min-height:48px;padding:4px 8px 4px 10px;background:var(--sog-surface);border:1px solid var(--sog-border);border-left:6px solid var(--d-c,var(--sog-muted));border-radius:var(--sog-radius-s);color:inherit;font:inherit;text-align:left;cursor:pointer;min-width:0}
[data-module="data"] .d-gcb[data-tone=ok]{--d-c:var(--sog-ok)}
[data-module="data"] .d-gcb[data-tone=warn]{--d-c:var(--sog-warn)}
[data-module="data"] .d-gcb[data-tone=err]{--d-c:var(--sog-err)}
[data-module="data"] .d-gcb[data-tone=busy]{--d-c:var(--sog-accent)}
[data-module="data"] .d-gcb[data-hover]{background:var(--d-acc-bg)}
[data-module="data"] .d-gcb[aria-current=true]{outline:3px solid var(--sog-fg);outline-offset:-1px}
[data-module="data"] .d-grl{list-style:none;margin:6px 0 0;padding:0;border-top:1px solid var(--sog-border)}
[data-module="data"] .d-gr{border-bottom:1px solid var(--sog-border)}
[data-module="data"] .d-grs{display:flex;align-items:center;gap:8px;width:100%;min-height:var(--sog-touch, 44px);padding:0 2px;background:none;border:0;color:inherit;font:inherit;text-align:left;cursor:pointer}
[data-module="data"] .d-grs .d-chev{flex:none;width:7px;height:7px;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(-45deg);margin:0 4px 0 2px;transition:transform .15s}
[data-module="data"] .d-grs[aria-expanded=true] .d-chev{transform:rotate(45deg)}
[data-module="data"] .d-grs .d-gcn{flex:1 1 auto;min-width:0;font-weight:400}
[data-module="data"] .d-grs .d-gcn b{font-weight:600}
[data-module="data"] .d-grs .d-gw{flex:none;margin-left:auto;text-align:right;white-space:nowrap}
[data-module="data"] .d-gr[data-tone=muted] .d-gcn{color:var(--sog-muted)}
[data-module="data"] .d-gr[data-tone=ok] .d-gw{color:var(--sog-ok)}
[data-module="data"] .d-gr[data-tone=warn] .d-gw{color:var(--sog-warn)}
[data-module="data"] .d-gr[data-tone=err] .d-gw{color:var(--sog-err)}
[data-module="data"] .d-gr[data-tone=busy] .d-gw{color:var(--sog-accent)}
[data-module="data"] .d-gr[data-hover]{background:var(--d-acc-bg)}
[data-module="data"] .d-gr[aria-current=true]{outline:3px solid var(--sog-fg);outline-offset:-1px}
[data-module="data"] .d-grb{padding:0 2px 6px 26px;font-size:.87em;color:var(--sog-muted)}
[data-module="data"] .d-grb p{margin:0 0 6px}
[data-module="data"] .d-gdoor{margin:8px 0 2px}
[data-module="data"] .d-gcn{font-weight:600;font-size:.93em;line-height:1.2;overflow-wrap:anywhere}
[data-module="data"] .d-gw{display:block;font-size:.8em;line-height:1.25;color:var(--sog-muted);white-space:normal}
[data-module="data"] .d-gproc{white-space:nowrap}
[data-module="data"] .d-gproc .d-sw{margin:0 3px 0 0;width:10px;height:10px;vertical-align:-1px}
[data-module="data"] .d-gup{margin:6px 0 10px}
/* la fiche d'un pays : une carte (cadre, ombre) ; un bloc par source, bord gauche à la couleur de son état ; les étapes en cellules sur fond teinté ; les gestes en bas, pleine largeur */
[data-module="data"] .d-sheet,[data-module="data"] .d-sheetph{min-width:0;box-sizing:border-box;border:1px solid var(--sog-border);background:var(--sog-surface);box-shadow:var(--sog-shadow);border-radius:var(--sog-radius-s)}
[data-module="data"] .d-sheet{display:flex;flex-direction:column;padding:0 12px 12px}
[data-module="data"] .d-sheetph{padding:14px;border-style:dashed;box-shadow:none;background:var(--d-soft);display:none}
[data-module="data"] .d-sheetph p{margin:4px 0 0}
[data-module="data"] .d-sheeth{display:flex;flex-wrap:wrap;align-items:flex-start;gap:8px;padding:10px 0 6px}
[data-module="data"] .d-sheeth .d-x{order:1}
[data-module="data"] .d-sbadge[data-long]{order:3;flex:1 0 100%;white-space:normal;line-height:1.25}
[data-module="data"] .d-sheett{flex:1;min-width:0}
[data-module="data"] .d-sheett h3{margin:0;font-size:1.3rem;line-height:1.2;overflow-wrap:anywhere}
[data-module="data"] .d-sheetsub{margin:2px 0 0}
[data-module="data"] .d-sbadge{flex:none;margin-top:3px;padding:4px 6px;border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);background:var(--d-soft);color:var(--sog-muted);font-size:.78em;font-weight:700;line-height:1;white-space:nowrap}
[data-module="data"] .d-sbadge[data-tone=ok]{background:var(--d-ok-bg);border-color:var(--d-ok-line);color:var(--sog-ok)}
[data-module="data"] .d-sbadge[data-tone=warn]{background:var(--d-warn-bg);border-color:var(--d-warn-line);color:var(--sog-warn)}
[data-module="data"] .d-sbadge[data-tone=busy]{background:color-mix(in srgb,var(--sog-accent) 12%,var(--sog-surface));border-color:var(--sog-accent);color:var(--sog-accent)}
[data-module="data"] .d-sbadge[data-tone=err]{background:var(--d-err-bg);border-color:var(--d-err-line);color:var(--sog-err)}
[data-module="data"] .d-back{min-height:var(--sog-touch);min-width:var(--sog-touch)}
[data-module="data"] .d-x{flex:none;margin:-6px -8px 0 0;min-width:var(--sog-touch);min-height:var(--sog-touch);padding:0;display:none;border:0;background:none;font-size:1.4rem;color:var(--sog-muted)}
[data-module="data"] .d-sheet p{margin:4px 0}
[data-module="data"] .d-sheet h4{margin:12px 0 4px}
[data-module="data"] .d-sheet .d-sh{margin:14px 0 4px}
[data-module="data"] .d-cells3{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:6px;margin:8px 0}
[data-module="data"] .d-cells3>.d-cells{display:contents}
[data-module="data"] .d-cells1{display:grid;grid-template-columns:minmax(0,1fr);gap:6px;margin:4px 0}
[data-module="data"] .d-cells{list-style:none;margin:0;padding:0}
[data-module="data"] .d-cells>li,[data-module="data"] .d-cell{display:flex;flex-wrap:wrap;align-content:flex-start;gap:1px 4px;min-width:0;padding:6px 7px;border:1px solid var(--sog-border);background:var(--d-soft);font-size:0;line-height:1.3;overflow-wrap:anywhere}
[data-module="data"] .d-cell{font-size:.85rem}
[data-module="data"] .d-cells>li>b,[data-module="data"] .d-cl{order:0;flex:1 1 100%;font-size:.7rem;font-weight:400;letter-spacing:.03em;text-transform:uppercase;color:var(--sog-muted)}
[data-module="data"] .d-cells>li>.d-tk{order:1;width:auto;font-size:.85rem}
[data-module="data"] .d-cells>li>.d-tkw{order:2;font-size:.85rem;font-weight:700;color:var(--sog-muted)}
[data-module="data"] .d-cells>li>[data-tick-text]{order:3;flex:1 1 100%;font-size:.75rem;color:var(--sog-fg)}
[data-module="data"] .d-cells>li[data-ok=yes]{background:var(--d-ok-bg);border-color:var(--d-ok-line)}
[data-module="data"] .d-cells>li[data-ok=yes] .d-tkw{color:var(--sog-ok)}
[data-module="data"] .d-cells>li[data-ok=no]{background:var(--d-err-bg);border-color:var(--d-err-line)}
[data-module="data"] .d-cells>li[data-ok=no] .d-tkw{color:var(--sog-err)}
[data-module="data"] .d-cells>li[data-ok=todo]{background:var(--sog-surface)}
[data-module="data"] .d-cells1>li{grid-column:1/-1}
[data-module="data"] .d-cell .d-st{display:flex;flex-wrap:wrap;gap:2px 6px;min-height:0;padding:0;justify-content:flex-start;white-space:normal;text-align:left;overflow-wrap:normal;word-break:normal}
[data-module="data"] .d-cell .d-whyhint{flex:1 1 100%}
[data-module="data"] .d-src{margin:10px 0 0;padding:10px;border:1px solid var(--sog-border);border-left:5px solid var(--d-c,var(--sog-border));background:var(--sog-surface)}
[data-module="data"] .d-src[data-src-tone=ok]{--d-c:var(--sog-ok)}
[data-module="data"] .d-src[data-src-tone=warn]{--d-c:var(--sog-warn)}
[data-module="data"] .d-src[data-src-tone=err]{--d-c:var(--sog-err)}
[data-module="data"] .d-src[data-src-tone=none]{border-left-width:1px}
[data-module="data"] .d-srch{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin-bottom:6px}
[data-module="data"] .d-srch h4{flex:1 1 140px;margin:0}
[data-module="data"] details.d-wf{margin:0}
[data-module="data"] details.d-wf>summary.d-srch{cursor:pointer;list-style:none;min-height:0;padding:10px 0;margin:-10px 0 -4px;flex-direction:column;align-items:flex-start;gap:4px}
[data-module="data"] details.d-wf>summary.d-srch::before{display:none}
[data-module="data"] details.d-wf>summary.d-srch h4{flex:none}
[data-module="data"] details.d-wf .d-nw{white-space:nowrap}
[data-module="data"] details.d-wf>summary.d-srch::-webkit-details-marker{display:none}
[data-module="data"] details.d-wf>summary .d-chev{display:inline-block;flex:none;width:7px;height:7px;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(-45deg);margin:0 2px 1px 8px;vertical-align:middle}
[data-module="data"] details.d-wf[open]>summary .d-chev{transform:rotate(45deg)}
[data-module="data"] .d-ways{display:grid;gap:8px;margin:0 0 8px}
[data-module="data"] details.d-wf[open]>.d-wb{padding:8px 12px;margin:0 0 8px;border:1px solid var(--sog-border);background:var(--sog-surface)}
[data-module="data"] .d-ways button,[data-module="data"] .d-ways a{min-height:var(--sog-touch);display:flex;align-items:center;justify-content:center;text-align:center}
[data-module="data"] .d-regbadge{flex:0 1 auto;min-width:0;max-width:100%;margin:0;padding:0;border:0;background:none;font-size:.78em;line-height:1.25;overflow-wrap:anywhere}
[data-module="data"] .d-ticks,[data-module="data"] .d-inv{list-style:none;margin:4px 0;padding:0;display:grid;gap:4px}
[data-module="data"] .d-ticks li,[data-module="data"] .d-inv li{overflow-wrap:anywhere}
[data-module="data"] .d-tk{display:inline-block;width:1.2em;text-align:center;font-weight:700}
[data-module="data"] .d-ticks li[data-ok=yes] .d-tk{color:var(--sog-ok)}
[data-module="data"] .d-ticks li[data-ok=no] .d-tk,[data-module="data"] .d-thr li[data-ok=no] .d-tk{color:var(--sog-err)}
[data-module="data"] .d-ticks li[data-ok=todo] .d-tk,[data-module="data"] .d-ticks li[data-ok=na] .d-tk,[data-module="data"] .d-thr li[data-ok=todo] .d-tk{color:var(--sog-muted)}
[data-module="data"] .d-thr li[data-ok=yes] .d-tk{color:var(--sog-ok)}
[data-module="data"] .d-tkw{font-size:var(--sog-size-s);color:var(--sog-muted)}
[data-module="data"] .d-thr{list-style:none;margin:4px 0;padding:0;display:grid;gap:4px}
[data-module="data"] .d-thr li{overflow-wrap:anywhere}
[data-module="data"] .d-prog p{margin:4px 0}
[data-module="data"] .d-thread{border-top:1px solid var(--sog-border);margin-top:8px;padding-top:4px}
[data-module="data"] .d-inv li{display:grid;gap:2px;padding:6px 0;border-top:1px solid var(--sog-border)}
[data-module="data"] .d-inv li:first-child{border-top:0}
[data-module="data"] .d-fl{font-size:var(--sog-size-s)}
[data-module="data"] .d-fl code{padding:1px 5px;border:1px solid var(--sog-border);border-radius:var(--sog-radius-s);background:var(--d-soft);font:.9em var(--sog-font-mono);overflow-wrap:anywhere}
[data-module="data"] .d-fs{white-space:normal;font-weight:700}
[data-module="data"] .d-fs[data-file-state=seen]{color:var(--sog-ok)}
[data-module="data"] .d-fs[data-file-state=missing]{color:var(--sog-muted)}
[data-module="data"] .d-src .d-hand{margin:8px 0 0}
[data-module="data"] .d-src .d-zact{display:flex;flex-direction:column;align-items:stretch;gap:2px;margin:0 0 4px}
[data-module="data"] .d-src .d-hand button:not(.d-link),[data-module="data"] [data-sheet-update] button:not(.d-link){width:100%}
[data-module="data"] .d-src .d-hand .d-link,[data-module="data"] [data-sheet-update] .d-link{align-self:flex-start}
[data-module="data"] [data-sheet-update-reason] .d-link{min-height:0;margin-left:0;line-height:inherit;padding:10px 4px;margin-block:-10px}   /* le lien EN LIGNE d'une phrase (« Aller à la coche ») : la zone de toucher déborde, la ligne garde son interligne (SOG-0772) */
[data-module="data"] .d-facts{margin:0}
[data-module="data"] .d-hand{margin-top:6px}
[data-module="data"] .d-zalt{margin:2px 0}
[data-module="data"] .d-upd{margin:8px 0 0}
[data-module="data"] .d-upd p{margin:4px 0}
[data-module="data"] .d-lg{min-width:var(--sog-touch)}
/* « Publier » : un bloc encadré, son bouton sur toute la largeur */
[data-module="data"] .f-card[data-publish]{margin:20px 0 var(--sog-gap);padding:12px;border:1px solid var(--sog-fg)}
[data-module="data"] [data-publish] h2{margin:0 0 6px;font-size:1.1rem}
[data-module="data"] [data-publish] [data-verb="publish"]{display:block;width:100%}
@media (pointer:fine){
[data-module="data"] .d-cap button,[data-module="data"] .d-mapbar{min-height:32px}
[data-module="data"] .d-lg,[data-module="data"] .d-zoom button{min-width:32px;min-height:32px}
[data-module="data"] .d-lgl{min-height:32px}
}
@media (min-width:900px) and (pointer:fine){
[data-module="data"] .d-mapbar .d-link{min-height:32px}
}
@container data (min-width:640px){
[data-module="data"] .d-gl{grid-template-columns:repeat(2,minmax(0,1fr))}
[data-module="data"] .d-gc{grid-template-columns:repeat(3,minmax(0,1fr))}
}
@container data (min-width:900px){
[data-module="data"] .d-back{display:none}
[data-module="data"] .d-x{display:inline-flex;align-items:center;justify-content:center}
[data-module="data"] .d-page{display:grid;grid-template-columns:minmax(0,3fr) minmax(300px,2fr);column-gap:24px;row-gap:0;align-items:start}
[data-module="data"] .d-page>[data-build],[data-module="data"] .d-cw,[data-module="data"] .d-cwtop{display:contents}
[data-module="data"] .d-page>*,[data-module="data"] .d-page>[data-build]>*,[data-module="data"] .d-cw>*,[data-module="data"] .d-cwtop>*{grid-column:1;min-width:0}
[data-module="data"] .d-page>[data-build]>*{margin-bottom:var(--sog-gap)}
[data-module="data"] .d-cw>*{margin-bottom:calc(var(--sog-gap) / 2)}
[data-module="data"] .d-cwtop>.d-sheet,[data-module="data"] .d-cwtop>.d-sheetph{display:flex;grid-column:2;grid-row:1/span 80;position:sticky;top:8px;align-self:start;margin:0;max-height:calc(100vh - 24px);overflow:auto}
[data-module="data"] .d-cwtop>.d-sheetph{display:block}
}
@container data (max-width:899px){
[data-module="data"] .d-sheet{position:fixed;inset:0;z-index:15;overflow:auto;overscroll-behavior:contain;padding:0 16px 24px;border:0;border-radius:0;background:var(--sog-bg,var(--sog-surface))}
[data-module="data"] .d-wmap{max-height:min(40vh,300px)}
}
`;
