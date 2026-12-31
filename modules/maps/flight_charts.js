// V3 maps — « Cartes du vol » dans le panneau du vol (SOG-0843 L2 ; la maquette validée modules/maps/maquette/vol_en_cours.html, contrat visuel).
// Entre « Direct vers… » et « Aides radio » : trois plis, Départ, Arrivée, Dégagement (le terrain et le nombre de cartes), UN seul ouvert, celui de la
// phase (le départ jusqu'au sommet de montée, l'arrivée ensuite) tant que le pilote n'en a pas ouvert un autre dans la même phase. Dans chaque pli, la VAC
// du terrain en tête (arrivée comprise : « J'attend toujours les cartes des procédures (y compris vfr) », l'utilisateur, 08/12), puis l'ordre décidé —
// départ : carte d'aérodrome, mouvements au sol, stationnement, SID choisie ; arrivée : STAR et approche choisies, carte d'aérodrome, stationnement ;
// dégagement : carte d'aérodrome, stationnement. Chaque ligne : le titre publié et « Carte » (l'original, dans un nouvel onglet). « Superposer » attend le
// lot 3 d'AeroDB.
// Les adresses viennent d'AeroDB seul (chartUrl, jamais composées ici, https seulement) ; une carte sans adresse n'a pas de ligne, un pli sans ligne n'est
// pas dessiné, le bloc sans pli non plus. Le titre est celui de l'index des pages (AeroDB.chartPages, lu sur CE poste quand il a son lanceur) quand une
// seule page de cette carte y est courante, sinon les mots de la maquette.
// SOG-0843 « périmé » (l'ergonome, 09/12 ; la maquette vol_en_cours_perime_390.png) : une carte d'un cycle ancien est MONTRÉE, marquée « périmé » avec son
// cycle, jamais retirée sans un mot. Le cycle et l'état viennent d'AeroDB (chartUrl(proc, { detail: true }) → { url, cycle, outdated }, 0fd8d4a19 : le
// cycle du fichier d'où vient l'adresse) ; une réponse en chaîne (une base d'avant) vaut « sans cycle » : rien n'est marqué.
// SOG-0851, SOG-0903 lot 2 : « Carte VAC pas encore sur ce poste : ouvrez-la… » par TERRAIN, en tête de son contenu, quand l'état des cartes du poste le dit
// (AeroDB.chartsLocal() : state 'ok' et le terrain hors de vacAt, ou vac === 0) et que le terrain a une ligne VAC à ouvrir ; toute autre réponse : rien n'est dit.
// La VAC d'un terrain vient d'AeroDB, de l'index des pages quand le fichier du terrain n'en liste pas (chartUrl, SOG-0851) : rien à changer ici.
// SOG-0850 (la refonte du bloc, les règles de l'ergonome du 09/12, son esquisse acceptée par l'utilisateur) : CE fichier est le bloc des cartes, le même dans le
// panneau du vol et sur la fiche d'un terrain (ad_charts.js) — une ligne de 38 px par carte au téléphone, le titre est le lien (plus de bouton « Carte »),
// « Superposer » un symbole à droite (l'icône « overlay » de frame/lib/icons.js, deux carrés décalés, pleine quand la carte est posée ; absent sans calage), « périmé » avant lui et
// indépendant de lui ; trois niveaux sans boîtes emboîtées : le pli d'un terrain (bandeau teinté, en gras), le sous-pli (intertitre léger, sans cadre), les
// lignes (filets fins) ; le contenu d'un pli décalé à droite avec un filet vertical, le sous-pli une fois de plus. Contenu et ordre : la maquette ebdc7a472
// (les sous-plis « Approches · n », « Autres approches · n » quand une approche est choisie, la même règle pour la SID et la STAR ; au-delà de sept, par piste).

import {
  S,
  esc,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  withClosed
} from './nature.js'; // « fermé » à côté du code d'un terrain fermé (l'ergonome, 24 déc. 2026)
import {
  stayUnder,
  dropUnder,
  paintUnder
} from '../fuel/in_place.js'; // le bloc d'AeroDB posé sur place sous sa ligne, gardé d'un dessin à l'autre (un mécanisme avec Carburant)
import {
  proceduresOf
} from '../../frame/lib/current_flight.js';
import {
  fold
} from '../../frame/lib/fold.js';
import {
  pdfCause as pdfCauseWords
} from '../../frame/lib/pdf_cause.js'; // SOG-0843 : la cause de la lecture des PDF et son geste, UNE fonction (quatre langues)
import {
  svg
} from '../../frame/lib/icons.js'; // SOG-0850 : le symbole « Superposer » (« overlay »)
import {
  isDoubt,
  appChoices,
  rwNum,
  servesAll,
  servesRwy
} from '../../frame/lib/procedures.js'; // SOG-0850 : les fiches listées, la règle partagée
import {
  insetsOf,
  overlaysOf,
  sheetTitle,
  sheetParts,
  sheetLabelHtml,
  canLay,
  whyNot
} from './chart_overlay.js'; // SOG-0843 lot 4 : « Superposer » (la clé cherchée dans l'index lu sur ce poste)
import {
  dayText
} from './lv.js'; // la date d'un cycle dans la langue de l'écran (« 26/11/2026 »), celle des textes d'espaces
import {
  chartsAnchor
} from './charts_link.js'; // SOG-0961 : le lien vers Maintenance › Cartes, une seule fonction pour la Carte
import {
  keptState,
  calibrateGesture,
  uncalCause,
  uncalWhy
} from '../../frame/lib/kept_charts.js'; // l'état d'une carte gardée non lue (lecture échouée, pas encore lue), les mots de Maintenance › Cartes
import {
  isCode
} from '../../frame/lib/adnames.js'; // le code d'un terrain, celui du champ commun : quatre signes, ou cinq pour une hélistation (LF418)
import {
  plural
} from '../../frame/lib/plural.js'; // l'accord d'un nom avec son nombre, la règle commune

const SAFE = /^https:\/\/[^\s"'<>]+$/;
/** Les sortes de chaque pli, dans l'ordre décidé (la maquette, la VAC en tête de chacun). SOG-0843 (l'ergonome, 14 déc.) : la carte d'hélistation de
 *  l'atlas VFR (VACH, AeroDB 643816c95) suit la VAC — une hélistation n'a qu'elle, un terrain peut avoir les deux. */
export const ORDER = {
  dep: ['VAC', 'VACH', 'ADC', 'GMC', 'APDC', 'SID'],
  arr: ['VAC', 'VACH', 'STAR', 'APP', 'ADC', 'APDC'],
  altn: ['VAC', 'VACH', 'ADC', 'APDC'],
  ad: ['VAC', 'VACH', 'ADC', 'GMC', 'APDC'] // SOG-0850 : la fiche d'un terrain
};
/** Le genre de l'index d'une sorte de ligne de procédure (une approche : sa carte est une IAC). */
const GENRE = {
  SID: 'SID',
  STAR: 'STAR',
  APP: 'IAC'
};
/** Le nom du fichier publié d'une adresse : son dernier segment, décodé, sans « .pdf » ('' s'il ne se lit pas). */
export function stemOf(url) {
  try {
    return decodeURIComponent(String(url || '').split(/[?#]/)[0].split('/').pop() || '').replace(/\.pdf$/i, '');
  } catch {
    return '';
  }
}
/** Les cartes que la page a écartées (chart_unread.js setAside : données refusées) : une Map nom de fichier → sha256 de la carte. Le titre, revalidé seul, sert
 *  SEULEMENT à rattacher une ligne (Sécurisation, 19 déc. 2026 : jamais affiché) ; le sha256, à relire CETTE carte (chartsRetry({ sha256 }) : une carte par clic). */
export const asideOf = read => new Map(read?.state === 'ok' && Array.isArray(read.setAside) ? read.setAside.filter(x => x?.cause ===
  'refused-data' && typeof x
  .title === 'string' && /^[0-9a-f]{64}$/.test(x.sha256)).map(x => [x.title, x.sha256]) : []);
/** Les pages de l'index qui SONT la carte d'une ligne (AeroDB, 15/12 : une page de l'eAIP lue sur ce poste porte title = le nom du fichier publié sans .pdf,
 *  titleFrom « file », et son cycle) : celles de son nom de fichier et de son cycle quand les deux le disent. */
function filePages(read, url, cycle) {
  const stem = stemOf(url);
  return stem && read?.state === 'ok' && Array.isArray(read.pages) ? read.pages.filter(p => p?.titleFrom === 'file' && p.title === stem && (
    !p.cycle ||
    !cycle || p.cycle === cycle)) : [];
}
/** Les feuilles calées d'une ligne de procédure (SID, STAR, approche) : celles de sa fiche (overlaysOf, la clé d'AeroDB ou les pages liées), et À DÉFAUT celles de SA
 *  carte (l'ergonome, 15/12 : « superposer, c'est poser l'image calée : il ne faut que la carte et son calage » — la fiche ne sert qu'à tracer la procédure). Le même
 *  overlaysOf, sur les pages de la carte, au genre de la carte. Une ligne sans fiche ni clé ne prend JAMAIS la page calée d'une autre carte du même genre
 *  (D389 : l'ILS 13L calée n'est pas la carte de la RNP 31R). */
function procLays(read, kind, rec, url, cycle) {
  // sans fiche ni clé, rien de « sa fiche » : overlaysOf sans fiche rend TOUTES les pages calées du genre (celle d'une autre approche du terrain)
  const mine = rec?.id || rec?.overlay ? overlaysOf(read, kind, rec) : [];
  return mine.length || !GENRE[kind] ? mine : overlaysOf({
    ...read,
    pages: filePages(read, url, cycle)
  }, GENRE[kind], null);
}
/** Les lignes d'une carte selon ses feuilles calées (SOG-0843, 14 déc., l'ergonome) : aucune ou une feuille, la ligne seule (avec son geste s'il y a une feuille) ; n feuilles, UNE LIGNE PAR FEUILLE, chacune
 *  avec son geste « Superposer » / « Retirer » à côté de son lien. Le nom d'une feuille : sheetTitle (chart_overlay.js), le même sur la pastille de la carte posée — son TITRE lu
 *  dans l'index, sinon les mots de la carte et « page n », le numéro de page du PDF (l'ergonome, 23 déc. 2026), jamais un rang ; le plan d'une page (l'ergonome, 19 déc.
 *  2026, LFRN) : SA ligne, juste sous celle de sa page (overlaysOf les range ainsi), le nom de sa page suivi de « · plan du terrain ». */
function sheetRows(row, lays) {
  if (lays.length < 2) return [{
    ...row,
    words: row.title, // les mots de la carte, avant le nom de la feuille (insetRows)
    lay: lays[0] || null,
    ...(lays[0] ? {
      title: sheetTitle(row.title, lays[0], true, row.kind),
      parts: sheetParts(row.title, lays[0], true, row.kind, desigOf(
        row)) // la pastille de la carte posée (chart_overlay.js chipDraw)
    } : {})
  }];
  return lays.map(l => ({
    ...row,
    words: row.title,
    lay: l,
    title: sheetTitle(row.title, l, false, row.kind),
    parts: sheetParts(row.title, l, false, row.kind, desigOf(row))
  }));
}
/** La désignation d'une procédure, quel que soit son genre (l'ergonome, 23 déc. 2026) : quand le titre de sa ligne n'est que NOS mots autour de ses champs
 *  (wordsOf, `row.own`), ce titre sans le mot du genre que nous y avons posé — « RNP RWY 05 » de « Approche RNP RWY 05 », « RWY 21 — LUGEN 1A » de « SID RWY 21 —
 *  LUGEN 1A », « NEPIX 2M » de « STAR — NEPIX 2M » ; la pastille la dit après le genre (sheetParts short), qu'elle ne redit jamais. Le mot du genre : nos mots, les
 *  champs vides. Un titre lu chez l'éditeur (index, VACH) n'en a aucune : on n'y retire jamais un mot ; une carte de terrain non plus (ses mots ne sont que son genre). */
function desigOf(row) {
  if (!row?.own) return '';
  const word = wordsOf(row.kind, {
      name: ''
    }, null).replace(/[\s\u2014]+$/, ''),
    title = String(row.title || '');
  return word && title.startsWith(word) ? title.slice(word.length).replace(/^[\s\u2014]+/, '').trim() : '';
}
/** Les autres pages d'une VAC dont au moins une feuille est calée (l'ergonome, 23 déc. 2026) : ni silence, ni une ligne par page (une VAC a des pages de texte
 *  qui ne se caleront jamais). Les pages entières courantes de la VAC lues sur ce poste, SANS calage, sauf celles jugées « pas un plan » dans Cartes (cause
 *  not-a-map : le lecteur seul ne distingue pas une page de texte) : leur nombre sur la DERNIÈRE ligne VAC calée (`more` : { n, at }, la ligne groupée de rowHtml,
 *  son lien sur la première de ces pages dans Maintenance › Cartes) ; rien à zéro, rien quand aucune feuille n'est calée (la cause de la VAC le dit). */
function vacMore(rows, read, icao) {
  const vac = rows.filter(r => r.kind === 'VAC' && r.lay);
  if (!vac.length || read?.state !== 'ok' || !Array.isArray(read.pages)) return;
  const left = read.pages.filter(p => p?.state === 'current' && Array.isArray(p.genres) && p.genres.includes('VAC') && p.drawing !==
      'plan' && !p
      .georef && p.cause !== 'not-a-map' && typeof p.sha256 === 'string' && Number.isInteger(p.page)).sort((x, y) => x.page - y.page),
    n = new Set(left.map(p => `${p.sha256}:${p.page}`)).size;
  if (n) vac[vac.length - 1].more = {
    n,
    at: {
      icao,
      sha: left[0].sha256,
      page: left[0].page
    }
  };
}
/** Le plan du terrain NON calé d'une page VAC ou VACH (SOG-1000, l'ergonome) : SA ligne, juste sous celle de sa page (à défaut de ligne pour sa page, sous la
 *  dernière de sa sorte), nommée comme la feuille plan calée, avec « non calée » et « Caler à la main » (&drawing=plan), sans « Superposer ». Posées en dernier :
 *  ni cause ni état de la carte entière ne les touchent. La ligne groupée des autres pages (vacMore) reste sous la dernière feuille. */
function insetRows(rows, read, icao) {
  for (const kind of ['VAC', 'VACH']) {
    for (const l of insetsOf(read, kind)) {
      const of = rows.filter(r => r.kind === kind);
      if (!of.length) break;
      const at = rows.indexOf(of.findLast(r => r.lay?.sha256 === l.sha256 && r.lay.page === l.page) || of [of.length - 1]),
        {
          url,
          rwy,
          words,
          cycle,
          outdated,
          more
        } = rows[at];
      delete rows[at].more;
      rows.splice(at + 1, 0, {
        kind,
        icao,
        url,
        rwy,
        words,
        cycle,
        outdated,
        more,
        ids: [],
        here: true, // l'index de ce poste la porte
        lay: null,
        title: sheetTitle(words, l, false, kind),
        parts: sheetParts(words, l, false, kind),
        inset: {
          icao,
          sha: l.sha256,
          page: l.page,
          drawing: 'plan'
        },
        insetWhy: l.cause // sa cause (insetsOf), dite sur SA ligne
      });
    }
  }
}
/** Au-delà de ce nombre de cartes, une liste est rangée par piste (la maquette ebdc7a472 : sept éléments au plus par groupe). */
const MAX_PLAIN = 7;
const up = v => String(v || '').trim().toUpperCase();
const icaoOk = k => isCode(k); // une hélistation (cinq signes) a ses plis comme un terrain
const urlOf = v => typeof v === 'string' && SAFE.test(v) ? v : null;
/** La réponse d'AeroDB lue dans ses bornes : { url, cycle, outdated } ou null. Une chaîne (une base d'avant { detail }) : l'adresse, sans cycle ; un cycle
 *  hors de la forme AAAA-MM-JJ est absent ; « périmé » seulement pour true strict. `chart: false` (AeroDB 0b59e5e70b, strict) : the address is NOT a chart —
 *  the coding page of a record whose chart AeroDB does not name (two charts fit, never guessed); kept so that the record makes no chart row. */
export function detailOf(v) {
  if (typeof v === 'string') return urlOf(v) ? {
    url: v,
    cycle: null,
    outdated: false
  } : null;
  const url = urlOf(v?.url);
  return url ? {
    url,
    cycle: typeof v.cycle === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v.cycle) ? v.cycle : null,
    outdated: v.outdated === true,
    ...(v.chart === false ? {
      chart: false
    } : {})
  } : null;
}
/** L'état des cartes du poste (AeroDB.chartsLocal), demandé une fois par lecture du bloc ; null pour un AeroDB sans lui ou un échec. */
export const localOf = A => Promise.all([typeof A?.chartsLocal === 'function' ? quiet(() => A.chartsLocal()) : null,
  typeof A?.pdfReady === 'function' ? quiet(() => A.pdfReady()) : null
]).then(([l, pdf]) => typeof A?.chartsLocal === 'function' || pdf ? {
  ...(l || {}),
  pdf: pdf?.state === 'ok' ? pdf.ready :
  null, // la lecture des PDF du lanceur : true / false seulement quand pdf/status l'a dit, sinon null
  pdfCause: pdf?.state === 'ok' && pdf.ready === false ? pdf.cause ?? null :
    null // le code fermé de ce qui manque (absent | old | new), sinon null
} : null);
/** L'atlas VAC est-il absent de ce poste (SOG-0851) ? Seulement quand l'état des cartes le dit : { state: 'ok', vac: 0 } ; jamais deviné. */
export const vacZero = l => l?.state === 'ok' && l.vac === 0;
/** La VAC de CE terrain est-elle sur ce poste (SOG-0903 lot 2) ? true / false quand l'état des cartes le dit, sinon null : jamais devinée. */
export const vacHere = (l, icao) => l?.state !== 'ok' ? null : Array.isArray(l.vacAt) ? l.vacAt.includes(icao) : l.vac === 0 ? false : null;
/** Une carte demandée à AeroDB, avec son cycle : { url, cycle, outdated } ; null pour un refus, une erreur ou une adresse qui n'est pas https. */
export const ask = (A, proc) => typeof A?.chartUrl === 'function' ? Promise.resolve().then(() => A.chartUrl(proc, {
  detail: true
})).then(detailOf, () => null) : Promise.resolve(null);

/** Les terrains et les choix du vol : { dep, arr, altn } (codes), les fiches choisies (S.procs : sid, star, app) et l'approche choisie par sa carte. */
function plan() {
  const f = S?.route?.flight,
    r = f?.route || {},
    v = proceduresOf(f),
    ac = v.arr?.appChart;
  return {
    dep: up(r.dep || r.points?.[0]?.id),
    arr: up(r.arr || r.points?.at?.(-1)?.id),
    altn: up(r.altn),
    rwy: {
      dep: up(v.dep?.rwy),
      arr: up(v.arr?.rwy)
    },
    recs: {
      SID: S.procs?.sid || null,
      STAR: S.procs?.star || null,
      APP: S.procs?.app || null
    },
    appChart: ac && typeof ac === 'object' && typeof ac.name === 'string' && !S.procs?.app ? {
      name: ac.name.replace(/[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60),
      runway: up(ac.runway).replace(/^RW/, '')
    } : null
  };
}

/** Le titre d'une ligne d'après l'index des pages (AeroDB.chartPages lu sur ce poste) : celui de la seule page courante de la fiche (une procédure) ou de
 *  la sorte (VAC, ADC, GMC, APDC) ; null sinon (aucune, plusieurs titres, l'index absent ou refusé). SOG-0851 (l'ergonome, 09/12) : un titre de la forme
 *  EXACTE « AD-2.<OACI> » de son terrain (le nom du fichier de l'atlas VAC) n'est pas un titre : il est ignoré, la ligne garde les mots de la sorte.
 *  A title taken from the FILE name (titleFrom 'file', a chart of the eAIP folder: « AD_2_LFRN_IAC_RWY28_RNP ») is no title either (LFRN, the ergonomist,
 *  20 Dec 2026: the row is written by the same function as its neighbours, « Approche RNP RWY 28 »); the rule of vachTitle. */
export function indexTitle(read, kind, rec) {
  if (read?.state !== 'ok' || !Array.isArray(read.pages)) return null;
  const linked = rec?.id ? (read.procedures?.[rec.id]?.pages || []).map(l => read.pages.find(p => p.sha256 === l.sha256 && p.page === l
      .page)) : read.pages.filter(p => Array.isArray(p.genres) && p.genres.includes(kind)),
    titles = [...new Set(linked.filter(p => p && p.state === 'current' && p.titleFrom !== 'file' && typeof p.title === 'string' && p.title
      .trim() && p.title
      .trim() !==
      `AD-2.${p.aerodrome}`).map(p => p.title.trim()))];
  return titles.length === 1 ? titles[0] : null;
}

/** Le nom d'une VACH (l'ergonome, 14 déc.) : le TITRE PUBLIÉ lu sur la page (titleFrom 'page'), seul titre des pages courantes de ce genre ;
 *  jamais un nom de fichier (« AD-3.<code> », titleFrom 'file') ; null sinon : la ligne garde les mots de la sorte. */
export function vachTitle(read, icao) {
  if (read?.state !== 'ok' || !Array.isArray(read.pages)) return null;
  const titles = [...new Set(read.pages.filter(p => p && p.state === 'current' && Array.isArray(p.genres) && p.genres.includes('VACH') && p
    .titleFrom === 'page' && typeof p.title === 'string' && p.title.trim() && !/^AD-[23]\./.test(p.title.trim())).map(p => p.title
    .replace(
      /[\u0000-\u001f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80)))];
  return titles.length === 1 ? titles[0] : null;
}

/** Les mots de la maquette quand l'index ne donne pas de titre : la sorte, ou la procédure par son nom (« SID RWY 21 — LUGEN 1A », « STAR — NEPIX 2M »,
 *  « Approche ILS RWY 31R »). */
export function wordsOf(kind, rec, appChart) {
  if (TX.flChartKind[kind]) return tt(TX.flChartKind[kind]);
  const name = String(rec?.name || appChart?.name || '').trim(),
    rwy = up(rec?.runways?.[0] || rec?.runway || appChart?.runway).replace(/^RW/, '');
  if (kind === 'SID') return tt(TX.flChartSid, {
    r: rwy ? `RWY ${rwy} ` : '',
    n: name
  });
  if (kind === 'STAR') return tt(TX.flChartStar, {
    n: name
  });
  return tt(TX.flChartApp, {
    n: name
  });
}

/** L'adresse de la carte d'aérodrome : chartUrl({ kind: 'ADC' }) quand AeroDB le sait, sinon celle de la piste (chartUrl({ kind: 'RWY' }) : l'ADC du terrain,
 *  sinon la VAC de l'atlas VFR, aerodb.js) — celle-ci n'est l'ADC que hors de l'atlas VFR. { adc, vac } : l'une ou l'autre. */
export async function aerodromeChart(A, icao, rwy) {
  const adc = await ask(A, {
    icao,
    kind: 'ADC'
  });
  if (adc) return {
    adc
  };
  const r = rwy || '00',
    u = await ask(A, {
      icao,
      kind: 'RWY',
      id: `${icao}.RWY.${r}`,
      name: r,
      runways: rwy ? [rwy] : []
    });
  return u && /\/Atlas-VAC\//.test(u.url) ? {
    vac: u
  } : {
    adc: u
  };
}

/** La piste d'une fiche ou d'une carte d'approche seule : « 27 », '' quand elle sert toutes les pistes ou n'en nomme pas. */
const rwyOf = rec => rec && !servesAll({
  runways: rec.runways || (rec.runway ? [rec.runway] : [])
}) ? rwNum((rec.runways || [rec.runway])[0]) : '';
const quiet = f => Promise.resolve().then(f).catch(() => null);
const safeList = v => Array.isArray(v) ? v : [];

/** Les lignes d'une sorte de procédures (SOG-0850) : une par adresse, dans l'ordre des fiches ; le titre de l'index pour la première fiche de la carte, sinon
 *  les mots de la sorte avec les noms de toutes ses fiches ; la clé à superposer de la première fiche calée. Une adresse déjà montrée (seen) n'est pas reprise. */
async function procRows(A, icao, kind, recs, pages, seen, asked = ask) {
  const got = await Promise.all(recs.map(rec => asked(A, rec))),
    by = new Map();
  recs.forEach((rec, i) => {
    const d = got[i];
    // a record whose chart is not named (chart: false) has no chart row: the list is a list of CHARTS — its candidate charts are on their own rows, a
    // coding page never shows under a chart title (LFRN « ILS RWY 28 · absente », the ergonomist, 20 Dec 2026, (a))
    if (!d || d.chart === false || seen.has(d.url)) return;
    if (!by.has(d.url)) by.set(d.url, {
      d,
      recs: []
    });
    by.get(d.url).recs.push(rec);
  });
  const rows = [];
  for (const [url, {
      d,
      recs: list
    }] of by) {
    seen.add(url);
    const first = list[0],
      names = [...new Set(list.map(r => String(r?.name || '').trim()).filter(Boolean))],
      fromIndex = indexTitle(pages, kind, first);
    rows.push(...sheetRows({
      kind,
      icao,
      url,
      rwy: rwyOf(first),
      title: fromIndex || wordsOf(kind, names.length > 1 ? {
        ...first,
        name: names.join(', ')
      } : first),
      own: !fromIndex, // nos mots autour de ses champs : sa désignation se lit (desigOf)
      cycle: d.cycle,
      outdated: d.outdated,
      ids: list.map(r => r?.id).filter(Boolean) // les fiches de la ligne : la cause d'une approche qui ne se superpose pas (whyNot)
    }, canLay() ? list.map(r => overlaysOf(pages, kind, r)).find(l => l.length) || procLays(pages, kind, null, url, d.cycle) : []));
  }
  return rows;
}

/** Les approches que l'AIP ne donne qu'en carte (aerodb.chartOnly : [{ name, runway, url }]) et qu'aucune ligne ne porte déjà. */
async function chartOnlyRows(A, icao, seen, pages, listP = null) {
  if (typeof A?.chartOnly !== 'function') return [];
  const list = safeList(await (listP || quiet(() => A.chartOnly(icao)))).filter(x => x && typeof x.url === 'string' && SAFE.test(x.url))
    .slice(0,
      40),
    rows = [];
  for (const x of list) {
    if (seen.has(x.url)) continue;
    seen.add(x.url);
    // SOG-0843 lot B : la clé qu'AeroDB donne avec la carte quand UNE page calée de l'index est elle (overlay), revalidée contre l'index ; sans elle, pas de
    // « Superposer » (la liste des cartes ne donne ni page ni calage)
    rows.push(...sheetRows({
      kind: 'APP',
      icao,
      url: x.url,
      rwy: rwNum(x.runway),
      title: wordsOf('APP', null, {
        name: String(x.name || '').trim().slice(0, 80),
        runway: x.runway
      }),
      own: true,
      cycle: null,
      outdated: false,
      ids: []
    }, canLay() ? procLays(pages, 'APP', x.overlay ? {
      overlay: x.overlay
    } : null, x.url, null) : []));
  }
  return rows;
}

/** Les sous-plis de chaque pli (la maquette ebdc7a472) : la sorte des fiches, et les mots quand une procédure de cette sorte est choisie (« Autres … »). La fiche
 *  du terrain (ad) n'a aucun choix : Approches, Départs, Arrivées. */
const SUBS = {
  dep: [
    ['sid', 'SID']
  ],
  arr: [
    ['star', 'STAR'],
    ['app', 'APP']
  ],
  altn: [
    ['app', 'APP']
  ],
  ad: [
    ['app', 'APP'],
    ['sid', 'SID'],
    ['star', 'STAR']
  ]
};

/** Ce qu'un pli sait d'un terrain : { icao, rows, subs: [{ key, other, rows }], unread, known }. rows : les lignes directes dans l'ordre décidé (la sorte, puis
 *  les procédures choisies du vol) ; subs : les autres procédures du terrain, par sorte (other : une procédure de cette sorte est choisie, « Autres … ») ; à
 *  l'arrivée, celles de la piste choisie d'abord. unread : les cartes du terrain sont sur le disque, pas encore lues (chartsLocal) ; known : le calage est
 *  connu (l'index lu, « Superposer » offert, les cartes lues), les phrases « non calées » peuvent se dire. local : la réponse de chartsLocal, demandée une fois. */
export async function foldData(A, side, icao, p, localP) {
  // SOG-0945 (RBR, 17/12, tablette : « 4" d'affichage des cartes après clic sur un AD ») : chaque question à AeroDB traverse le réseau jusqu'au lanceur
  // (un appareil appairé) ; les questions indépendantes partent ENSEMBLE — l'index, les cartes du terrain, ses procédures et la carte de chacune,
  // les cartes seules, la cause de la lecture — jamais l'une après l'autre (12 allers-retours mesurés, 3 à 4 ensuite : K1894). L'ordre des lignes
  // et le tri (seen) restent ceux de la suite : seules les réponses sont attendues plus tôt. localP : l'état des cartes du poste, ou sa promesse.
  const rwy = side === 'dep' || side === 'arr' ? p.rwy[side] : '',
    pre = new Map(), // la carte de chaque fiche du terrain, demandée dès que les fiches sont lues
    asked = (A, rec) => pre.get(rec) || ask(A, rec),
    pagesP = typeof A?.chartPages === 'function' ? quiet(() => A.chartPages(icao)) : Promise.resolve(null),
    adP = aerodromeChart(A, icao, rwy),
    kindP = kind => ask(A, {
      icao,
      kind
    }),
    vacP = kindP('VAC'),
    // la carte d'hélistation : son adresse vient d'AeroDB (chartUrl, genre VACH) ; sans elle, pas de ligne (une ligne promet une carte à ouvrir)
    vachP = kindP('VACH'),
    gmcP = kindP('GMC'),
    apdcP = kindP('APDC'),
    chosen = {
      SID: side === 'dep' && p.recs.SID ? ask(A, p.recs.SID) : null,
      STAR: side === 'arr' && p.recs.STAR ? ask(A, p.recs.STAR) : null,
      APP: side === 'arr' && p.recs.APP ? ask(A, p.recs.APP) : null
    },
    onlyP = typeof A?.chartOnly === 'function' ? quiet(() => A.chartOnly(icao)) : Promise.resolve(null),
    recsP = (typeof A?.procedures === 'function' ? quiet(() => A.procedures(icao)) : Promise.resolve([])).then(v => {
      const list = safeList(v).filter(r => r && !isDoubt(r));
      for (const r of list) pre.set(r, ask(A, r));
      return list;
    }),
    // l'état des cartes du poste déjà en main est passé à AeroDB (785f09c2cf) : chartReadCause ne relance pas base/charts local (Optimisation : la section « Cartes » sous 1 s)
    readP = Promise.resolve(localP).then(l => l?.state === 'ok' && l.aerodromes?.[icao] === 'unread' && typeof A?.chartReadCause ===
      'function' ? quiet(() => A.chartReadCause(icao, l)) : null);
  // une question partie tôt et qui échoue reste dite par l'attente qui la lit (la console de la section, D436) ; jamais une promesse rejetée sans lecteur
  // quand le fil principal s'arrête avant elle
  for (const q of [recsP, readP]) q.catch(() => {});
  const pages = await pagesP,
    ad = await adP,
    found = {
      VAC: await vacP || ad.vac || null,
      VACH: await vachP,
      ADC: ad.adc || null,
      GMC: await gmcP,
      APDC: await apdcP
    };
  if (chosen.SID) found.SID = await chosen.SID;
  let appKey = null; // la clé de l'approche choisie par sa carte (chartOnly), quand AeroDB la donne
  if (side === 'arr') {
    if (chosen.STAR) found.STAR = await chosen.STAR;
    if (chosen.APP) found.APP = await chosen.APP;
    else if (p.appChart && typeof A?.chartOnly === 'function') {
      // l'approche choisie par sa carte (SOG-0298) : la carte de la base de même nom et de même piste, comme Carburant
      const list = await onlyP,
        hit = safeList(list).find(x => String(x?.name || '').trim() === p.appChart.name && up(x?.runway).replace(/^RW/, '') === p.appChart
          .runway);
      found.APP = detailOf(hit?.url); // la liste des cartes ne donne pas de cycle : rien n'est marqué
      appKey = hit?.overlay ? {
        overlay: hit.overlay
      } : null;
    }
  }
  const rows = [],
    seen = new Set();
  for (const kind of ORDER[side]) {
    const got = found[kind],
      url = got?.chart === false ? null : got?.url; // the chosen record whose chart is not named: no chart row either (procRows)
    if (!url || seen.has(url)) continue;
    seen.add(url);
    const rec = ['SID', 'STAR', 'APP'].includes(kind) ? p.recs[kind] : null,
      fromIndex = kind === 'VACH' ? vachTitle(pages, icao) : TX.flChartKind[kind] ? null : indexTitle(pages, kind, rec);
    rows.push(...sheetRows({
      kind,
      icao,
      url,
      // SOG-0850 (l'ergonome, 09/12) : une carte dont le GENRE est connu (VAC, ADC, GMC, APDC) garde les mots de la suite ; le titre de l'index ne
      // sert que pour ce qui distingue une procédure
      title: fromIndex || wordsOf(kind,
        rec, kind ===
        'APP' ? p.appChart : null),
      own: !fromIndex,
      cycle: got.cycle,
      outdated: got.outdated,
      ids: rec?.id ? [rec.id] : []
    }, canLay() ? (GENRE[kind] ? procLays(pages, kind, rec || (kind === 'APP' ? appKey : null), url, got.cycle) : overlaysOf(pages,
      kind, null)) : []));
  }
  // SOG-0850 : les autres procédures du terrain, sans les fiches douteuses (règle partagée) ; les approches listées une fois (sans les transitions), puis
  // celles que l'AIP ne donne qu'en carte ; à l'arrivée, celles de la piste choisie d'abord
  const recs = await recsP,
    of = kind => recs.filter(r => r.kind === kind),
    subs = [];
  for (const [key, kind] of SUBS[side]) {
    let list = kind === 'APP' ? appChoices(of('APP')).list : of(kind);
    if (rwy && side === 'arr') list = [...list.filter(r => !servesAll(r) && servesRwy(r, rwy)), ...list.filter(r => servesAll(r) || !
      servesRwy(r, rwy))];
    const got = await procRows(A, icao, kind, list, pages, seen, asked);
    if (kind === 'APP') got.push(...await chartOnlyRows(A, icao, seen, pages, onlyP));
    if (got.length) subs.push({
      key,
      other: !!found[kind],
      rows: got
    });
  }
  vacMore(rows, pages, icao);
  // « gardée sur ce poste » se relit de l'index à chaque lecture du bloc : une page de l'index EST la carte (son fichier lu ici, filePages). Jamais d'une variable de la
  // session seule : revenir sur la page la redit (le relais, 17/12, sur le Mac de l'utilisateur : LFRN, K1881)
  for (const r of [...rows, ...subs.flatMap(s => s.rows)]) r.here = filePages(pages, r.url, r.cycle).length > 0;
  // « Cartes pas encore lues. » ne se dit que si AUCUNE carte du terrain n'est lue (l'ergonome, 17/12, K1891) : une seule page de l'index suffit à la taire. Chaque
  // carte encore à lire dit alors SA marque (« gardée sur ce poste, calage en cours », keptOf : le lanceur la lit, AeroDB 003465e611), par son nom (AeroDB chartsLocal
  // unreadAt, ef36bf2188) ; une carte qu'aucune lecture n'a prise (unreadable) s'ouvre par son titre, sans geste ni ligne de cause. Les titres sont un texte
  // de tiers : comparés au nom du fichier, jamais écrits.
  const local = await localP,
    all = [...rows, ...subs.flatMap(s => s.rows)],
    some = pages?.state === 'ok' && Array.isArray(pages.pages) && pages.pages.length > 0,
    raw = local?.state === 'ok' && local.aerodromes?.[icao] === 'unread',
    named = k => new Set(Array.isArray(local?.[k]?.[icao]) ? local[k][icao] : []),
    todo = named('unreadAt'),
    none = named('unreadable'),
    // les cartes gardées non lues de CE terrain (chart_unread.js), chacune avec son état (l'ergonome, 19 déc. 2026)
    kl = local?.state === 'ok' && Array.isArray(local.unread) ? local.unread.filter(e => e?.icao === icao) : [],
    entryOf = r => kl.find(e => e.kind === r.kind || e.kind === sigOf(r.kind)),
    aside = asideOf(pages);
  for (const r of all) {
    // toutes les pages de sa carte écartées (« pas un plan », b4b62cc3d9) : « gardée sur ce poste » seul, ni « non calée » ni cause (l'ergonome, 17/12)
    const own = rowPages(pages, r);
    r.notMap = own.length > 0 && own.every(p => p.cause === 'not-a-map');
    r.todo = some && todo.has(stemOf(r.url));
    // une carte qu'aucune lecture n'a prise : seulement si l'index ne la porte pas — une page de l'index ou une feuille calée, c'est une carte LUE (l'utilisateur,
    // 18/12, essai-train-22 : la VAC calée perdait « Superposer » sur un poste où deux lectures récentes avaient échoué, K1896)
    r.noread = !r.here && !r.lay && none.has(stemOf(r.url));
    // gardée et non lue, la lecture échouée ou pas encore faite : la ligne dit SON état, en gris, avec les mots de keptState (Cartes, kept_charts.js)
    const e = !r.here && !r.lay ? entryOf(r) : null;
    r.keptSt = e && ['failed', 'no-library', 'unread'].includes(e.why) ? keptState({
      why: e.why,
      icao,
      kind: e.kind,
      ...(typeof e.reason === 'string' ? {
        reason: e.reason
      } : {})
    }) : null;
    // la page de sa carte écartée par la page (chart_unread.js setAside, données refusées) : la cause sur SA ligne, « Réessayer » ; jamais de compte au niveau du terrain (l'ergonome)
    r.aside = !r.here && !r.lay ? aside.get(stemOf(r.url)) || '' : ''; // le sha256 de la carte écartée
    if (r.aside && !r.keptSt) r.keptSt = keptState({
      why: 'failed',
      icao,
      kind: sigOf(r.kind),
      reason: 'refused-data'
    });
  }
  // « Cartes pas encore lues. » part quand chaque carte non lue du terrain dit son état sur sa ligne : deux mots pour un même état (l'ergonome, 19 déc. 2026, la règle de Cartes)
  const told = kl.length > 0 && kl.every(e => all.some(r => !r.here && !r.lay && entryOf(r) === e && (r.keptSt || keptOf(r))));
  // « Lecture des cartes de ce poste en cours. » reste au niveau du terrain (l'ergonome, 17/12) : sur l'état brut, même quand une carte est déjà lue ; tant
  // qu'elle tourne, les lignes ne disent pas de cause (elle peut encore changer)
  const reading = raw && (await readP) === 'reading',
    unread = raw && !some && !told,
    known = pages?.state === 'ok' && canLay() && !unread && !reading;
  // SOG-0843 lot B (l'ergonome, 14 déc.) : chaque carte d'approche sans « Superposer » dit SA cause sur sa ligne ; rien tant que le calage n'est pas connu (la
  // ligne du terrain le dit)
  // la cause de chaque page que rien ne pose (b4b62cc3d9) : toute carte lue dont une page la porte, quelle que soit la sorte de sa ligne (une VAC, une ADC)
  if (known) {
    for (const r of all)
      if (!r.lay && !r.noread && !r.aside && (r.kind === 'APP' || r.kind === 'SID' || r.kind === 'STAR' || (r.here && r.kind !== 'VAC' &&
          r.kind !==
          'VACH' && rowPages(pages, r).some(p =>
            typeof p.cause === 'string')))) Object.assign(r, chartCause(r,
        pages, local,
        icao));
  }
  insetRows(rows, pages, icao);
  return {
    icao,
    rows,
    subs,
    sig: indexSig(local, pages, icao), // ce que la section a lu (watchIndex)
    unread,
    // la quatrième cause (AeroDB.chartReadCause, 6d4cf3af74) : le terrain pas encore lu en entier ET la lecture des cartes qui tourne — elles le seront sans rien faire
    reading,
    known,
    // SOG-0843 (14 déc.) : de quoi dire la CAUSE quand rien ne se superpose — les feuilles VAC et IAC lues sur ce poste, l'atlas absent, la lecture des PDF du lanceur (true / false / null : pas dit)
    read: pages?.state === 'ok' ? {
      VAC: pages.pages.filter(x => x?.state === 'current' && x.cause !== 'not-a-map' && Array.isArray(x.genres) && x.genres.includes(
        'VAC')).length,
      VACH: pages.pages.filter(x => x?.state === 'current' && x.cause !== 'not-a-map' && Array.isArray(x.genres) && x.genres.includes(
        'VACH')).length,
      IAC: pages.pages.filter(x => x?.state === 'current' && x.cause !== 'not-a-map' && Array.isArray(x.genres) && x.genres.includes(
        'IAC')).length
    } : {
      VAC: 0,
      VACH: 0,
      IAC: 0
    },
    vacHere: vacHere(local, icao),
    // la phrase a : la feuille que le lien du calage échoué ouvre dans Cartes — la seule feuille VAC (VACH) lue de ce terrain, sinon le terrain seul
    // la cause de ses feuilles (b4b62cc3d9, f32aa1d4b4) : « jugé faux » quand toutes l'ont été, sinon l'échec du calage automatique
    calWhy: Object.fromEntries(['VAC', 'VACH'].map(g => [g, causeWhy(pages?.state === 'ok' && Array.isArray(pages.pages) ? pages.pages
      .filter(x => x
        ?.state === 'current' && Array.isArray(x.genres) && x.genres.includes(g)) : []) === 'bad' ? 'bad' : 'failed'])),
    calAt: Object.fromEntries(['VAC', 'VACH'].map(g => {
      const got = pages?.state === 'ok' ? pages.pages.filter(x => x?.state === 'current' && x.cause !== 'not-a-map' && Array
          .isArray(x.genres) && x.genres
          .includes(g)) : [],
        one = new Set(got.map(x => x.sha256)).size === 1 ? got[0] : null;
      return [g, {
        icao,
        sha: one?.sha256 || '',
        page: Number.isInteger(one?.page) ? one.page : 1
      }];
    })),
    vacNone: vacZero(local) && !local.vacAt?.length,
    pdf: typeof local?.pdf === 'boolean' ? local.pdf : null,
    pdfCause: pdfCauseWords(local?.pdfCause) ? local.pdfCause : null,
    // SOG-0850 (l'ergonome, 09/12) : pourquoi rien ne se dit de la superposition — pas de lanceur ici, le lanceur d'un autre poste (`paired`),
    // sinon l'index des pages pas lu sur ce poste (absent, occupé, indisponible, refusé)
    noLay: !canLay() || pages?.state === 'no-launcher' ? 'nolauncher' : pages?.state === 'paired' ? 'paired' : pages?.state !== 'ok' ?
      'unread' : ''
  };
}

/** Ce que le bloc sait : { key, folds: { dep, arr, altn } | null } ; la lecture est refaite quand les terrains, les choix ou la base changent, puis `done`
 *  redessine le panneau. */
function chartsOf(done) {
  const A = S.ctx?.aerodb,
    p = plan(),
    key = [p.dep, p.arr, p.altn, p.rwy.dep, p.rwy.arr, p.recs.SID?.id, p.recs.STAR?.id, p.recs.APP?.id, p.appChart?.name, p.appChart
      ?.runway,
      S.dataEpoch || 0, S.chStamp || 0, S.ctx?.lang?.() || ''
    ].join('|');
  if (S.flCharts?.key !== key) {
    const me = S;
    S.flCharts = {
      key,
      folds: null
    };
    const sides = [
      ['dep', p.dep],
      ['arr', p.arr],
      ['altn', p.altn !== p.arr ? p.altn : '']
    ].filter(([, k]) => icaoOk(k));
    // l'état des cartes du poste, demandé une fois : l'atlas VAC absent (SOG-0851), les cartes pas encore lues d'un terrain (SOG-0850)
    const localP = localOf(A); // demandé avec le reste (SOG-0945), une fois pour les trois plis
    Promise.all(sides.map(([side, k]) => foldData(A, side, k, p, localP).then(d => [side, d])))
      .then(list => {
        if (S !== me || S.flCharts?.key !== key) return;
        S.flCharts = {
          key,
          folds: Object.fromEntries(list)
        };
        for (const [, d] of list)
          if (waiting(d)) watchIndex(d.icao, done, d.sig);
        done();
      }, () => {});
  }
  return S.flCharts.folds;
}

/** Toutes les lignes d'un terrain lu (les lignes directes et celles des sous-plis). */
export const termRows = d => d ? [...d.rows, ...d.subs.flatMap(s => s.rows)] : [];
/** Toutes les lignes du bloc lu (les trois plis). */
export const chartRows = () => Object.values(S?.flCharts?.folds || {}).flatMap(termRows);

/** Le pli ouvert : celui que le pilote a ouvert dans cette phase, sinon celui de la phase. */
function openFold(phase) {
  const u = S.flChartsOpen;
  return u && u.phase === phase ? u.open : phase;
}

/** Toucher le titre d'un pli : il s'ouvre et les autres se ferment ; toucher le pli ouvert le ferme. Gardé pour la phase en cours. */
export function foldTap(side, phase, done) {
  S.flChartsOpen = {
    phase,
    open: openFold(phase) === side ? null : side
  };
  done();
}

/** Toucher l'intertitre d'un sous-pli : il s'ouvre ou se ferme (les autres restent comme ils sont) ; gardé dans l'état de la Carte, le panneau et la fiche
 *  étant redessinés (id : « portée:terrain:sorte »). */
export function subTap(id, done) {
  const o = S.chSubOpen ??= new Set();
  if (o.has(id)) o.delete(id);
  else o.add(id);
  done();
}

/** SOG-0850 (l'ergonome, 09/12) : le cycle commun de lignes TOUTES périmées, '' pour un cycle inconnu ; null quand une ligne ne l'est pas, ou
 *  que deux cycles diffèrent (« périmé » se dit alors plus bas). */
function oldCycle(rows) {
  if (!rows.length || !rows.every(r => r.outdated)) return null;
  const c = new Set(rows.map(r => String(r.cycle || '')));
  return c.size === 1 ? [...c][0] : null;
}

/** « {s} non superposable : son calage automatique a échoué. Calez-la à la main dans Maintenance › Cartes. », le lien compris (HTML échappé) ; la seule
 *  écriture de la phrase (la ligne d'une approche, la ligne d'une VAC ou d'une VACH). at : la carte que le lien ouvre dans Cartes (charts_link.js chartsHref) ; many : la phrase
 *  au pluriel du pied d'un groupe (flCauseMany.failed, le lien sur le terrain seul). */
export function noCalHtml(s, at = null, many = false, why = 'failed') {
  // why : 'failed' (le calage automatique a échoué, toute cause), 'noauto' (pas de calage automatique pour ce genre de carte, la cause no-auto d'AeroDB ; plus les SID ni les STAR depuis dcad890aac ; la cause de la table commune,
  // frame/lib/kept_charts.js), 'bad' (son calage jugé faux, sans dire qui l'a jugé ; l'ergonome, 17/12) — la phrase de la cause, puis le geste « Caler à la main »
  const key = many ? TX.flCauseMany[why] || TX.flCauseMany.failed : why === 'noauto' ? TX.flCauseNoAuto : why === 'bad' ? TX.flCauseBad : TX
    .flCauseNoCal,
    said = esc(tt(key, {
      s,
      cause: why === 'noauto' ? tt(uncalCause('no-auto')) : ''
    }));
  return `${said}${calibrateHtml(at)}`;
}
/** « Caler à la main » (l'utilisateur, 22 déc. 2026 : « sur cartes, on peut vérifier un calage, mais pas faire un calage, si le calage auto a échoué » ; l'ergonome) :
 *  toute carte NON CALÉE l'offre juste après sa cause, DANS la phrase (aucune hauteur en plus). Le geste est celui de la table commune (kept_charts.js
 *  calibrateGesture) : l'adresse de CETTE carte dans Maintenance › Cartes en calage à la main (&hand=1 ; le pied d'un groupe : les Cartes du terrain), ou éteint
 *  avec sa raison (« — Au niveau Courant (Réglages) », « — Sur le poste du lanceur »), le motif des gestes fermés. Pas de second outil de calage sur la Carte. */
/** SOG-1000 (l'ergonome, 31 déc. 2026) : sur la ligne d'un encart, « Caler à la main » sur SA ligne, sous la cause, comme sur la ligne de la page. */
const insetGo = at => {
  const h = calibrateHtml(at);
  return h ? `<br>${h}` : ''; // l'espace de tête gardée : le texte lu reste « … caler Caler à la main »
};

function calibrateHtml(at) {
  const ctx = S.ctx,
    g = calibrateGesture(at || {}, {
      level: Number(ctx?.level) || 1,
      launcher: ctx?.launcherState?.() || 'none'
    });
  if (!g?.label) return '';
  const word = esc(tt(g.label));
  // allumé : la zone de toucher invisible du cadre (f-tap, au moins 44 × 44, aucune hauteur de plus sur la ligne ; Frame 7fc7eb5298) ; éteint, ce n'est pas une cible
  if (!g.off && g.href) return ` <a class="f-tap" href="${esc(g.href)}" data-calibrate data-nocal-go>${word}</a>`;
  const why = esc(tt(g.off || []));
  return ` <span class="f-muted" data-calibrate data-locked aria-disabled="true" title="${why}">${word}</span> <span class="f-muted" data-calibrate-why>— ${why}</span>`;
}

/** Une phrase dont {link} est « Maintenance › Cartes » en lien vers Cartes (charts_link.js chartsAnchor, at : { icao, sha, page, drawing }), HTML échappé — le lien des cartes non superposables,
 *  repris par les tracés trouvés non dessinés (SOG-0957, circuits.js foundCauseLine). */
export function chartsLinkHtml(key, at = null, vars = {}) {
  const [a, b] = esc(tt(key, {
    ...vars,
    link: '\u0001'
  })).split('\u0001');
  return `${a}${chartsAnchor(tt(TX.flNoCalWhere), at)}${b ?? ''}`; // le lien, ou le texte nu là où Cartes n'est pas atteignable (SOG-0961)
}

/** La tête de Données, où est le bouton de mise à jour de la base (le cycle passé, l'ergonome, 16/12). */
const DATA_HOME = '?app=maintenance#data';
/** Le cycle passé, poste pas à jour : « … Mettez la base à jour dans Données. », « Données » en lien vers la tête de la page, HTML échappé. */
function oldHtml(key, s) {
  const [a, b] = esc(tt(key, {
    s,
    link: '\u0001'
  })).split('\u0001');
  return `${a}<a href="${DATA_HOME}" data-data-go>${esc(tt(TX.flDataWhere))}</a>${b ?? ''}`;
}

/** Le niveau où Données s'ouvre (Maintenance › Données). */
const DATA_LEVEL = 3;
/** « Mettez la base à jour dans Données » sous le niveau Complet, où Données est fermé à l'appareil (l'ergonome, 21 déc. 2026 : sur place, le
 *  bloc complet d'AeroDB, baseAbsent({ home }) — la phrase, les sites nommés avant, la mise à jour, l'avancement et « Arrêter ») : le bloc se
 *  pose sous la ligne qui porte le lien et y reste ; au niveau Complet, le lien vers Données suit son cours. Rend true quand le clic est pris. */
export function dataTap(e) {
  const a = e.target?.closest?.('a[data-data-go]'),
    ctx = S.ctx;
  if (!a || (Number(ctx?.level) || 1) >= DATA_LEVEL || typeof ctx?.aerodb?.baseAbsent !== 'function') return false;
  e.preventDefault();
  const body = a.closest('[data-module]') || document.body,
    // la ligne de la cause « cycle passé » : le pied du groupe, ou la ligne de la carte
    anchor = b => b.querySelector('[data-cause-foot="old"]') || b.querySelector('[data-chart-why="old"]')?.closest('li') || null,
    {
      el,
      fresh
    } = stayUnder(body, 'base', anchor);
  if (!fresh) return true;
  el.dataset.baseblock = '';
  const id = typeof ctx.identity === 'function' ? ctx.identity() : ctx.identity;
  Promise.resolve(ctx.aerodb.baseAbsent({
    home: typeof id?.home === 'string' ? id.home : ''
  })).then(r => {
    if (!r) {
      dropUnder(body, 'base');
      return ctx.notify?.(tt(TX.flDataNothing), 'info');
    }
    if (r.state === 'stale' || r.canUpdate) return paintUnder(body, el, r, ctx, tt, esc);
    // rien à lancer d'ici (pas de lanceur, appareil appairé) : la phrase d'AeroDB, qui dit où cela se fait
    el.innerHTML = `<p>${esc(tt(r.text))}</p>`;
    anchor(body)?.after(el);
  }).catch(() => dropUnder(body, 'base'));
  return true;
}

/** La cause VRAIE d'une carte de procédure qui ne se superpose pas (la phrase a), UN seul mécanisme pour tous les genres (l'ergonome, 16/12 : une SID ou une STAR
 *  absente dit sa cause comme une IAC) : { why, at? }. Lue sur ce poste (une page de l'index est elle, par une fiche ou par son fichier) et pas calée : 'failed' pour
 *  une approche (son calage automatique a échoué), 'noauto' pour un genre que le lecteur ne tente pas (la cause no-auto d'AeroDB, K1787 ; les SID et STAR sont tentées depuis dcad890aac et disent l'échec comme une approche, K2997), le lien sur
 *  SA page ; absente : 'old' (cycle passé : le lanceur ne garde pas une carte d'un cycle purgé), sinon 'absent' (l'ouvrir suffit : le lanceur la garde et la lit,
 *  toujours tout de suite : AeroDB e7245973e0). « reliée à aucune procédure » ne se dit sur aucune ligne. */
function chartCause(r, pages, local, icao) {
  const lost = causeWhy(rowPages(pages, r)),
    mine = filePages(pages, r.url, r.cycle).find(x => typeof x.sha256 === 'string' && x.cause !== 'not-a-map');
  if (lost === '') return {
    why: ''
  }; // toutes ses pages sont écartées (« pas un plan ») : « gardée sur ce poste » seul, sans ligne de cause (r.notMap)
  if (whyNot(pages, r.ids) === 'failed') return {
    why: lost,
    at: pageAt(pages, r.ids, icao)
  };
  if (mine) return {
    why: lost,
    at: {
      icao,
      sha: mine.sha256,
      page: Number.isInteger(mine.page) ? mine.page : 1
    }
  };
  return {
    // un cycle passé (l'ergonome, 16/12) : le cycle de l'entrée comparé à celui du poste (chartsLocal) — le poste plus récent que l'entrée et à jour : le VOL cite une
    // carte qui n'est plus publiée ('gone') ; sinon le poste est resté à l'ancien cycle ('old')
    why: r.outdated ? local?.outdated !== true && !!local?.cycle && !!r.cycle && r.cycle < local.cycle ? 'gone' : 'old' : 'absent'
  };
}

/** Les pages de l'index qui sont la carte d'une ligne : celles de sa fiche (procedures[id].pages) et celles de son fichier (filePages). */
function rowPages(read, r) {
  const keys = (Array.isArray(r.ids) ? r.ids : []).flatMap(id => typeof id === 'string' && Array.isArray(read?.procedures?.[id]?.pages) ?
      read
      .procedures[id].pages : []),
    byKey = read?.state === 'ok' && Array.isArray(read.pages) ? keys.map(k => read.pages.find(p => p && k && p.sha256 === k.sha256 && p
      .page === k
      .page)).filter(Boolean) : [];
  return [...new Set([...byKey, ...filePages(read, r.url, r.cycle)])];
}
/** La cause d'une carte lue et non calée, par la cause FERMÉE qu'AeroDB donne à chaque page que rien ne superpose (b4b62cc3d9 : la liste et la règle de la file de
 *  Maintenance › Cartes, une seule table ; l'ergonome, 17/12) : 'noauto' pour un genre sans calage automatique (no-auto), 'failed' pour un échec ou une page sans
 *  cause, 'bad' quand ses plans ont été jugés « faux » ; '' quand TOUTES ses pages sont écartées (not-a-map : « gardée sur ce poste » seul) ; 'failed' sans page (la fiche désigne une page absente). Une page
 *  « pas un plan » se tait dès qu'une autre page de la carte est un plan. */
function causeWhy(list) {
  if (list.length && list.every(p => p.cause === 'not-a-map')) return '';
  const plan = list.filter(p => p.cause !== 'not-a-map'),
    all = c => plan.length > 0 && plan.every(p => p.cause === c);
  // 'bad' (f32aa1d4b4) : le seul plan, ou tous, jugés « faux » — la phrase dit le verdict, jamais qui l'a rendu (l'ergonome, 17/12)
  return all('no-auto') ? 'noauto' : all('bad') ? 'bad' : 'failed';
}

/** La première page de l'index qu'une fiche de la ligne désigne (procedures[id].pages : sha256, page), pour le lien vers Cartes : { icao, sha, page } ou le terrain seul. */
function pageAt(read, ids, icao) {
  const k = (Array.isArray(ids) ? ids : []).flatMap(id => typeof id === 'string' && Array.isArray(read?.procedures?.[id]?.pages) ? read
      .procedures[id].pages : [])
    .find(x => x && typeof x.sha256 === 'string');
  return {
    icao,
    sha: k?.sha256 || '',
    page: Number.isInteger(k?.page) ? k.page : 1
  };
}

/** L'état « gardée » d'une ligne : 'kept' quand l'index du poste porte sa carte (r.here, relu à chaque lecture du bloc : la même source au retour sur la page) ;
 *  sinon la réponse du lanceur à un clic de CETTE session (S.chKept : 'reading', il la lit ; 'kept'). Une carte du poste encore à lire
 *  (r.todo, unreadAt) : 'reading' — le lanceur redemande tant qu'une carte ouverte reste non lue (AeroDB 003465e611), plus de « Lire les cartes », le temps que l'index la porte ; null. */
const keptOf = r => r.noread ? null : r.here ? 'kept' : S.chKept?.get(r.url) === 'reading' || r.todo ? 'reading' : S.chKept?.get(r
    .url) ||
  null;
/** K3681 : le lanceur a ouvert la carte de ce clic sans la garder (un mot fermé de chart_open.js KEPT hors de KEPT_OK : no-place, no-room…) —
 *  jamais « gardée sur ce poste », jamais « l'ouvrir suffit » ; la ligne garde son lien, sans attente ni relecture. */
const KEPT_OK = ['kept', 'reading', 'exists']; // gardée, en train de l'être, ou déjà là : tout autre mot fermé est un refus
const refusedOf = r => !r.here && !!S.chRefused?.get(r.url);

/** La cause d'une ligne qui ne se superpose pas (la phrase a), ou '' : 'absent' (l'ouvrir suffit : le lanceur la lit), 'old' (cycle passé), 'failed' (calage échoué, ou la carte lue ici et
 *  pas calée) ; rien quand le lanceur lit encore la carte ouverte : sa ligne le dit d'abord. */
// LFRN (the ergonomist, 21 Dec 2026): once the launcher has answered that it KEEPS the chart (keptOf, a click of this session), the line never again says that it
// is not on this workstation — « gardée sur ce poste » at once, then the state read at the next look; a refusal or no answer in 12 s keeps nothing, the cause stays
function causeOf(r) {
  const kept = !r.lay && !(r.told && keptOf(r) === 'kept') && keptOf(r);
  if (r.why === 'absent' && (['kept', 'reading'].includes(keptOf(r)) || refusedOf(r)))
    return ''; // K3681 : ouverte sans être gardée, « l'ouvrir suffit » serait faux
  return !r.lay && !r.noread && ['absent', 'old', 'gone', 'failed', 'noauto', 'bad'].includes(r.why) && kept !== 'reading' ? r.why : '';
}
/** Les causes que deux lignes ou plus d'un même groupe partagent (l'ergonome, 15/12) : chaque ligne dit alors la cause courte et la phrase vient une fois au pied. */
function repeated(rows) {
  const n = new Map();
  for (const r of rows) {
    const k = causeOf(r);
    if (k) n.set(k, (n.get(k) || 0) + 1);
  }
  return new Set([...n].filter(([, c]) => c > 1).map(([k]) => k));
}
/** Le pied d'un groupe : la phrase de chaque cause répétée, au pluriel, avec son geste, dans l'ordre absent, cycle passé, calage échoué, pas de calage automatique ;
 *  au sigle des cartes du groupe (IAC pour les approches, SID, STAR). */
function causeFoot(rows, icao) {
  const rep = repeated(rows),
    // les sigles des cartes qui la partagent, chacun une fois (« Cartes ADC, APDC non superposables… ») : une ligne directe d'ADC et une d'APDC
    // peuvent avoir la même cause depuis la table de Cartes (b4b62cc3d9)
    sOf = k => [...new Set(rows.filter(r => causeOf(r) === k).map(r => sigOf(r.kind)))].join(', ');
  return ['absent', 'old', 'gone', 'failed', 'noauto', 'bad'].filter(k => rep.has(k)).map(k =>
    `<p class="f-muted mp-fl-say" data-cause-foot="${k}">${k === 'failed' || k === 'noauto' || k === 'bad' ? noCalHtml(sOf(k), {
      icao
    }, true, k) : k === 'old' ? oldHtml(TX.flCauseMany.old, sOf(k)) : esc(tt(TX.flCauseMany[k], {
      s: sOf(k)
    }))}</p>`).join('');
}
/** Le sigle d'une carte dans une phrase de cause : IAC pour une approche, sinon sa sorte (SID, STAR). */
const acrOf = kind => kind === 'SID' || kind === 'STAR' ? kind : 'IAC';
/** Le sigle d'une carte dans la phrase de son calage (non calée, pas de calage automatique, jugé faux) : IAC pour une approche, sinon sa sorte — l'ADC,
 *  l'APDC, la GMC disent la leur depuis que la cause vient de l'index pour toute sorte (b4b62cc3d9 ; avant, « IAC » pour une ADC). */
const sigOf = kind => kind === 'APP' || !kind ? 'IAC' : kind;

/** La ligne d'une carte (SOG-0850, la refonte du bloc : une ligne de 38 px au téléphone) : le TITRE est le lien qui ouvre la carte (l'original, dans un nouvel
 *  onglet ; coupé à la fin s'il est trop long), puis « périmé » avec son cycle, puis le symbole « Superposer » / « Retirer » (l'icône « overlay » de la suite,
 *  pleine quand la carte est posée) pour une page calée ; « périmé » et le symbole sont indépendants (une page périmée et calée porte les deux). */
export function rowHtml(r, said = false, rep = null) {
  const on = !!r.lay && S.laid?.id === r.lay.id,
    word = tt(on ? TX.remove : TX.flLay),
    lay = r.lay ? `<button type="button" class="mp-fl-lay" data-lay="${esc(r.lay.id)}" aria-pressed="${on}" aria-label="${esc(word)}" title="${esc(word)}">${svg('overlay', { size: 18, filled: on })}</button>` : '',
    // SOG-0843 « périmé » ; SOG-0850 (l'ergonome, 09/12) : le mot seul sur la ligne, le cycle et le sens dans l'infobulle ; rien quand le terrain ou
    // le sous-pli le dit déjà (said)
    // SOG-0903 : une carte que le lanceur garde (ouverte dans cette session) et que rien ne pose encore : la raison est dite, jamais un « Superposer » qui manque sans mot
    kept = !r.lay && !(r.told && keptOf(r) === 'kept') && keptOf(r),
    // SOG-0843 lot B : la cause d'une approche non calée ; une carte que le lanceur lit encore (ou lira à la mise à jour) le dit d'abord
    why = causeOf(r),
    // la phrase a : une phrase par cause réelle, au sigle de l'approche (IAC) ; une cause que d'autres lignes du groupe partagent se dit courte, en gris (rep : repeated)
    // — sa phrase est au pied du groupe (causeFoot)
    acr = acrOf(r.kind),
    whyHtml = !why ? '' : rep?.has(why) ? esc(tt(TX.flCauseShort[why] || '')) : why === 'absent' ? esc(tt(TX.flCauseAbsent, {
      s: acr
    })) : why === 'old' ? oldHtml(TX.flCauseOld,
      acr) : why === 'gone' ? esc(tt(TX.flCauseGone, {
      s: acr
    })) : why === 'failed' ?
    noCalHtml(sigOf(r.kind), r.at) : why === 'noauto' || why === 'bad' ? noCalHtml(sigOf(r.kind), r.at, false, why) : '',
    // l'état d'une carte gardée non lue (keptState) : la phrase sans le nom de la carte, que la ligne porte déjà ; « calage en cours » quand le lanceur la lit
    // son geste (Sécurisation, 19 déc. 2026) : « Réessayer » (retry, la carte connue par son sha256) ou « Lire les cartes » (retry ou read sans sha256), JAMAIS un autre code
    // de keptState — « Caler à la main » (calibrate) n'est pas une relecture : sur une ligne « non calée », aucun bouton data-chart-retry
    st = !whyHtml && kept !== 'reading' && r.keptSt ? tt(r.keptSt.line).replace(/^\{s\}[\s\u202f]*:\s*/, '').replace(/\.$/, '') : '',
    // l'original de la page absent de ce poste quand « Superposer » l'a demandé (chart_overlay.js fail) : « rouvrez » est le lien de la carte (openTap)
    gone = r.lay && S.layFail?.has(r.lay.id) ? tt(TX.flLayAbsent).split(/\{a\}|\{\/a\}/) : null,
    // SOG-0999 : l'original repris d'office (chart_overlay.js refetch) — la phrase seule, sans lien ni bouton
    again = r.lay && S.layRefetch === r.lay.id ? tt(TX.flLayRefetch) : '',
    // SOG-1000 (l'ergonome, 31 déc. 2026) : chaque ligne porte SON état et SON lien — la phrase de la VAC (VACH) sur la ligne de sa page quand un encart la suit (termBody) ;
    // l'encart, sa cause (« pas de piste pour la caler »), sinon « gardée sur ce poste, non calée », puis « Caler à la main » sur SA feuille
    keptLine = r.say ? `<span class="mp-fl-kept" data-cause="${r.kind === 'VACH' ? 'vach' : 'vac'}">${r.say}</span>` : r.inset ? `<span class="mp-fl-kept" data-chart-inset>${esc(tt(uncalWhy(r.insetWhy) || TX.flChartKept))}${insetGo(r.inset)}</span>` : whyHtml ? `<span class="mp-fl-kept${rep?.has(why) ? ' mp-fl-short' : ''}" data-chart-why="${why}">${whyHtml}</span>` : again ? `<span class="mp-fl-kept" data-lay-refetch>${esc(again)}</span>` : gone ?
    `<span class="mp-fl-kept" data-lay-absent>${esc(gone[0])}<a class="mp-fl-open" href="${esc(r.url)}"${isCode(r.icao || '') ? ` data-icao="${esc(r.icao)}"` : ''} target="_blank" rel="noopener noreferrer">${esc(gone[1] || '')}</a>${esc(gone[2] || '')}</span>` : st ?
    `<span class="mp-fl-kept" data-chart-kept-state="${esc(r.keptSt.state)}"${r.aside ? ' data-chart-aside' : ''}${r.keptSt.cause ? ` title="${esc(tt(r.keptSt.cause))}"` : ''}>${esc(st)}</span>${['retry', 'read'].includes(r.keptSt.gesture?.code) && isCode(r.icao || '') ? ` <button type="button" class="f-btn f-link" data-chart-retry="${esc(r.icao)}"${r.aside ? ` data-sha256="${esc(r.aside)}"` : ''}>${esc(tt(r.aside ? r.keptSt.gesture.label : TX.flReadAll))}</button>` : ''}` : kept ?
    `<span class="mp-fl-kept" data-chart-kept="${kept}">${esc(tt(kept === 'reading' ? acr === 'IAC' ? TX.flChartReading : TX.flChartReadingRead : r.notMap ? TX.flChartKeptOnly : TX.flChartKept))}</span>` : '',
    old = r.outdated && !said ? `<span class="mp-fl-old" data-chart-old title="${esc([tt(TX.flChartOld), r.cycle ? tt(TX.flChartCycle, {
      w: tt(TX.procStale),
      c: dayText(r.cycle)
    }) : ''].filter(Boolean).join(' — '))}">${esc(tt(TX.procStale))}</span>` : '';
  // la ligne groupée des autres pages de la VAC (vacMore), juste sous sa dernière feuille : l'encre ordinaire, le lien vers cette VAC dans Cartes, aucun geste
  const more = r.more ? `<li class="mp-fl-row" data-vac-more="${r.more.n}">${chartsAnchor(tt(plural(S.ctx?.lang?.() || 'fr', r.more.n, TX.flPagesUncal), {
    n: r.more.n
  }), r.more.at)}</li>` : '';
  return `<li class="mp-fl-row" data-chart-kind="${esc(r.kind)}"><a class="mp-fl-open" href="${esc(r.url)}"${isCode(r.icao || '') ? ` data-icao="${esc(r.icao)}"` : ''}${!r.here && !r.lay ? ' data-nopage' : ''} target="_blank" rel="noopener noreferrer" title="${esc(r.title)}"><span class="mp-fl-t">${r.parts ? sheetLabelHtml(esc(r.parts.lead), r.parts.tail) : esc(r.title)}</span></a>${old}${lay}${keptLine}</li>${more}`;
}

/** Le geste de keptState sur la ligne d'une carte (l'ergonome, 19 déc. 2026 : un geste, une place — la ligne de la carte, pas celle du tour de piste) : « Réessayer » relit
 *  CETTE carte quand la ligne connaît son sha256 (chartsRetry({ sha256 }), une carte écartée), sinon « Lire les cartes » relit les cartes ouvertes non lues (chartsRetry() :
 *  Sécurisation, jamais « Réessayer » pour ce geste lourd) ; le bouton éteint pendant la demande ; les tracés du terrain oubliés et son index relu (watchIndex) : la ligne suit
 *  sans rechargement. Rend true quand le clic est pris. */
export function retryTap(e, done) {
  const b = e.target.closest('[data-chart-retry]');
  if (!b) return false;
  e.preventDefault();
  const icao = b.dataset.chartRetry,
    A = S.ctx?.aerodb,
    me = S;
  if (!isCode(icao) || typeof A?.chartsRetry !== 'function' || b.disabled) return true;
  b.disabled = true;
  const sha = /^[0-9a-f]{64}$/.test(b.dataset.sha256 || '') ? b.dataset.sha256 : '',
    forget = () => S === me && import('./circuits.js').then(m => S === me && m.circuitsForget(
      icao)); // la ligne du tour de piste dit la lecture
  Promise.resolve().then(() => sha ? A.chartsRetry({
    sha256: sha
  }) : A.chartsRetry()).catch(() => null).then(forget);
  setTimeout(forget, 400);
  watchIndex(icao, done);
  return true;
}

/** SOG-0903 : le clic sur le titre d'une carte (le lien d'origine, un nouvel onglet) passe par AeroDB.openChart — « préparer puis ouvrir » : le lanceur de ce poste garde la carte et l'onglet
 *  s'ouvre sur sa copie (jamais vide : « Préparation de la carte… »), sur le lien d'origine au moindre refus. Un clic avec Ctrl, Maj, Alt, Méta ou le bouton du milieu, un AeroDB sans la
 *  fonction, ou sa réponse « rien fait » (null : pas de lanceur, appareil appairé, fenêtre refusée) laissent le lien faire son travail. `done` redessine le bloc quand le lanceur a gardé la carte
 *  (sa ligne « gardée sur ce poste »). Rend true quand le clic est pris. */
export function openTap(e, done) {
  const a = e.target.closest('.mp-fl-open');
  if (!a || e.defaultPrevented || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return false;
  const url = a.getAttribute('href'),
    A = S.ctx?.aerodb,
    p = typeof A?.openChart === 'function' ? A.openChart(url, {
      wait: tt(TX.flChartWait),
      title: tt(TX.flChartWait)
    }) : null;
  if (!p) return false;
  e.preventDefault();
  const me = S;
  p.then(r => {
    if (S !== me || r?.via !== 'launcher') return;
    // K3681 : un refus de garder (un mot fermé hors de KEPT_OK) n'est jamais « gardée » : la ligne garde son lien, rien n'est attendu ni relu
    if (r.kept && !KEPT_OK.includes(r.kept)) {
      (S.chRefused ??= new Map()).set(url, r.kept);
      S.chKept?.delete(url);
      done?.();
      return;
    }
    S.chRefused?.delete(url);
    (S.chKept ??= new Map()).set(url, r.kept || 'kept');
    // gardée sans lecture annoncée sur une ligne sans page de l'index : la lecture peut encore venir (un travail déjà en file) — l'index du terrain est relu (watchIndex)
    // against what the card SHOWS (shownSig): a chart read since the card was drawn is already in the index when the click is answered — compared with a fresh
    // read, the watch would never see a change and the row would keep « gardée sur ce poste » (LFRN, 21 Dec 2026)
    if (!r.kept && a.hasAttribute('data-nopage') && isCode(a.dataset.icao || '')) watchIndex(a.dataset.icao, done, shownSig(a.dataset
      .icao));
    for (const [id, u] of S.layFail || []) // l'original rouvert : la ligne « original absent » part
      if (u === url) S.layFail.delete(id);
    // LFRN : la ligne du tour de piste du terrain se relit (« calage en cours », puis ses mains une fois lue)
    if (isCode(a.dataset.icao || '')) import('./circuits.js').then(m => S === me && m.circuitsForget(a.dataset.icao));
    done?.();
    if (r.kept === 'reading') awaitRead(me, A, url, done, a.dataset.icao);
  }, () => {});
  return true;
}

/** What the card or the folds of the flight have read of an aerodrome (its indexSig, foldData), or null: the base of a watch started by a click. */
function shownSig(icao) {
  const ad = S.adCharts?.data;
  if (ad?.icao === icao) return ad.sig ?? null;
  return Object.values(S.flCharts?.folds || {}).find(d => d?.icao === icao)?.sig ?? null;
}

/** L'état d'un terrain qui peut encore changer sans geste (le relais, 19 déc. 2026, LFRN et LFRD : la fiche restait sur « pas encore lues » après la fin de la lecture) :
 *  ce que la section a lu de lui, résumé — l'état du terrain dans chartsLocal et les pages de son index (clé, feuille, état, calée ou non). */
const indexSig = (local, pages, icao) => JSON.stringify([local?.state === 'ok' ? local.aerodromes?.[icao] ?? null : local?.state ?? null,
  pages?.state ?? null,
  Array.isArray(pages?.pages) ? pages.pages.map(x => [x?.sha256, x?.page, x?.drawing || '', x?.state, !!x?.georef]) : null
]);
const WATCH_FAST = 40, // relu toutes les 3 s les deux premières minutes, puis toutes les 30 s jusqu'à dix minutes
  WATCH_ALL = 56;
/** Relire l'index d'un terrain tant qu'il est en attente — « pas encore lues », « lecture en cours », une carte que le lanceur lit, ou un clic qui a gardé une carte sans
 *  annoncer sa lecture sur une ligne sans page : chartsLocal et chartPages relus (borné : 3 s, puis 30 s, dix minutes au plus) ; dès que l'état lu change, la clé des blocs
 *  change (S.chStamp), les tracés du terrain sont oubliés (circuitsForget) et `done` redessine : la fiche dit « lue, calée » sans rechargement. Un seul guet par terrain
 *  (le dernier `done` gardé) ; `base` : l'état que la section a affiché (indexSig), sinon celui lu au départ. */
export function watchIndex(icao, done, base = null) {
  const A = S?.ctx?.aerodb;
  if (!S || !isCode(icao) || typeof A?.chartPages !== 'function') return;
  S.chWatch ||= new Map();
  const had = S.chWatch.get(icao);
  if (had) {
    had.done = done;
    return;
  }
  const me = S,
    w = {
      done
    },
    now = () => Promise.all([typeof A.chartsLocal === 'function' ? quiet(() => A.chartsLocal()) : null, quiet(() => A.chartPages(icao))])
    .then(([l, p]) =>
      indexSig(l, p, icao));
  S.chWatch.set(icao, w);
  (async () => {
    const first = base ?? await now();
    // started against what the card shows (base, a click kept with no reading announced): the first look is at once — the index may already hold the chart
    // read, and its row would say « gardée sur ce poste, non calée » for 3 s over a chart calibrated (the ergonomist, 21 Dec 2026, LFRN)
    for (let n = 0; n < WATCH_ALL && S === me; n++) {
      await new Promise(ok => setTimeout(ok, n === 0 && base != null ? 0 : n < WATCH_FAST ? 3000 : 30000));
      if (S !== me || S.chWatch?.get(icao) !== w) return;
      if (await now() === first || S !== me) continue;
      S.chWatch.delete(icao);
      S.chStamp = (S.chStamp || 0) + 1; // la clé des blocs change : ils relisent l'index
      import('./circuits.js').then(m => S === me && m.circuitsForget(icao)); // les tracés du terrain lu, sans autre geste
      w.done?.();
      return;
    }
    if (S === me && S.chWatch?.get(icao) === w) S.chWatch.delete(icao);
  })();
}
/** Le terrain d'une section en attente (watchIndex) : rien à lire encore, une lecture qui tourne, ou une carte que le lanceur lit. */
export const waiting = d => !!d && (d.unread || d.reading || termRows(d).some(r => keptOf(r) === 'reading'));

/** SOG-0903 lot 2 : le lanceur lit et cale la carte en tâche de fond. Sa page paraît alors dans l'index de SON terrain (son titre est le nom publié du fichier) : on le relit toutes les 3 s
 *  les deux premières minutes, puis toutes les 30 s, SANS FIN tant que la Carte est la même (une lecture peut durer : la relecture générale des cartes ; une carte
 *  gardée ne redevient jamais « absente » : l'ergonome, 20 déc. 2026, K2220) (une lecture du lanceur, pas un rattrapage du DOM), puis le bloc est relu et « Superposer » offert s'il y a un calage, sinon la ligne dit « pas encore calée ». */
async function awaitRead(me, A, url, done, at = '') {
  // le terrain de la ligne (data-icao) ; à défaut celui du nom d'une VAC (AD-2.<OACI>) — la phrase a : une carte d'approche ne porte pas ce nom, et sans terrain l'attente
  // s'arrêtait aussitôt sur « calée à la prochaine mise à jour », alors que le lanceur la lisait
  const name = stemOf(url),
    icao = isCode(at) ? at : /^AD[-_]2[._]([A-Z0-9]{4})(?![A-Z0-9])/.exec(name)?.[1];
  let read = false;
  // la ligne dit « calage en cours » (ou « lecture en cours ») jusqu'à la lecture : le lanceur ne l'abandonne pas (AeroDB 003465e611) ; relu toutes les 3 s les deux
  // premières minutes, puis toutes les 30 s, tant que la Carte est la même
  for (let n = 0; icao && !read && S === me; n++) {
    await new Promise(ok => setTimeout(ok, n < 40 ? 3000 : 30000));
    const pages = await quiet(() => A.chartPages(icao));
    read = !!pages?.pages?.some(p => p?.title === name);
  }
  if (S !== me || !read) return;
  S.chKept.set(url, 'kept');
  import('./circuits.js').then(m => S === me && m.circuitsForget(
    icao)); // LFRN : les mains et les tracés trouvés de la VAC lue, sans autre geste
  S.chStamp = (S.chStamp || 0) + 1; // la clé des blocs change : ils relisent l'index, la carte vient d'y entrer
  done?.();
}

/** Les lignes d'une liste : simple jusqu'à sept, au-delà rangées par piste avec un intitulé par groupe (« Piste 27 », dans l'ordre où les pistes paraissent ;
 *  une carte de toutes les pistes sous « Toutes », en dernier). */
export function listHtml(rows, said = false) {
  const rep = repeated(rows),
    row = r => rowHtml(r, said, rep);
  if (rows.length <= MAX_PLAIN) return rows.map(row).join('');
  const groups = new Map();
  for (const r of rows) {
    const k = r.rwy || '';
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(r);
  }
  const keys = [...groups.keys()].filter(Boolean);
  if (groups.has('')) keys.push('');
  return keys.map(k => `<li class="mp-fl-rwy" data-rwy="${esc(k)}">${esc(k ? tt(TX.chRwy, { r: k }) : tt(TX.chAll))}</li>${groups.get(k).map(row).join('')}`)
    .join('');
}

/** Le contenu d'un terrain, le même sur la fiche et dans un pli du panneau (SOG-0850) : décalé à droite avec un filet vertical ; « Cartes pas encore lues. » en
 *  tête ; les lignes directes ; la CAUSE de ce qui ne se superpose pas, une ligne par genre (VAC, approches : SOG-0843) ; les sous-plis (un intertitre léger, sans cadre, décalés une fois de plus). scope : « fl » (le panneau) ou « ad » (la fiche). */
export function termBody(scope, d) {
  const all = termRows(d),
    open = S.chSubOpen || new Set(),
    // SOG-0850 (l'ergonome, 09/12) : « périmé » se dit UNE fois, au niveau le plus haut entièrement périmé d'un même cycle — toutes les cartes du
    // terrain : une ligne en tête ; sinon tout un sous-pli : son intertitre ; sinon la ligne seule
    allOld = oldCycle(all),
    head = allOld === null ? '' : `<p class="mp-fl-say mp-fl-oldall" data-charts-old>${esc(allOld ? tt(TX.flOldAll, { c: dayText(allOld) }) : tt(TX.flOldAll0))}</p>`,
    // SOG-0843 (l'ergonome, 14 déc.) : une seule ligne de cause, la première qui tient ; la lecture des PDF absente du lanceur passe EN PREMIER — un lanceur sans elle ne lit aucune feuille
    // (le terrain est « pas encore lu ») : « Cartes pas encore lues. » s'efface devant elle
    vacRow = d.rows.some(r => r.kind === 'VAC') && !d.rows.some(r => r.kind === 'VAC' && r.lay),
    // SOG-0903 lot 2 : la VAC de CE terrain absente du poste se dit ici, par terrain (au pluriel s'il en a plusieurs ; « ou téléchargez-les toutes » quand
    // aucune VAC n'est sur le poste) ; dès qu'une de ses cartes est ouverte ou gardée, la ligne s'efface et c'est la ligne de la carte qui parle
    vacs = d.rows.filter(r => r.kind === 'VAC' && !r.inset),
    absent = d.vacHere === false && !!vacs.length && !vacs.some(keptOf),
    away = absent ? `<p class="mp-fl-vac0" data-charts-vac-absent>${esc(tt(vacs.length > 1 ? (d.vacNone ? TX.flVacAbsentAll : TX.flVacAbsent) : (d.vacNone ? TX.flVacAbsentOneAll : TX.flVacAbsentOne), {
      s: 'VAC'
    }))}</p>` : '',
    pdfCause = d.pdf === false && !!d.pdfCause && d.vacHere !== false && vacRow,
    unread = (d.unread || d.reading) && !pdfCause ? `<p class="f-muted mp-fl-say" data-charts-unread${d.reading ? '="reading"' : ''}>${esc(tt(d.reading ? TX.adChReading : TX.adChUnread))}</p>` : '',
    subs = d.subs.map(s => {
      const id = `${scope}:${d.icao}:${s.key}`,
        subOld = allOld === null ? oldCycle(s.rows) : null,
        // « · périmées », puis le cycle s'il tient sur la ligne de l'intertitre (sinon rien : la ligne suivante de l'intertitre est cachée)
        oldHead = subOld === null ? '' : ` <span class="mp-fl-subold" data-sub-old>· ${esc(tt(TX.flOldSub))}</span>${subOld ? `<span class="mp-fl-cyc"> · ${esc(tt(TX.flOldCyc, { c: dayText(subOld) }))}</span>` : ''}`;
      // le pli commun de la suite (frame/lib/fold.js), sans clé data-fold (les plis des terrains la portent) ; l'ouverture gardée par subTap
      return fold({
        cls: 'mp-fl-sub',
        attrs: {
          'data-sub': s.key
        },
        open: open.has(id),
        head: `${esc(tt(s.other ? TX.flOther[s.key] : TX.chGrp[s.key]))} <span class="mp-fl-n">· ${s.rows.length}</span>${oldHead}`,
        sumAttrs: {
          'data-sub-tap': id
        },
        body: `<ul class="mp-fl-charts">${listHtml(s.rows, allOld !== null || subOld !== null)}</ul>${causeFoot(s.rows, d.icao)}`
      });
    }).join(''),
    // SOG-0850 : sans index lu ni lanceur, la cause en une ligne au même endroit (jamais rien ; « pas encore lues » de la base déjà dite en tête : rien de plus)
    why = !d.known && !d.unread && all.length ? {
      nolauncher: TX.adChNoLauncher,
      paired: TX.adChPaired,
      unread: TX.adChUnread
    } [d.noLay] : null,
    // SOG-0843 (14 déc., l'ergonome) : « rien à superposer » ne se dit plus nulle part ; la VAC dont aucune feuille n'est superposable dit sa CAUSE, une ligne, la première qui tient : la VAC absente du terrain (dite en tête),
    // la lecture des PDF absente du lanceur (seulement quand pdf/status le dit), le calage automatique qui a échoué
    // en HTML : la phrase du calage échoué porte son lien (noCalHtml)
    noCalVac = d.known && d.vacHere !== false && vacRow && d.read.VAC > 0,
    vac = pdfCause ? esc(tt(pdfCauseWords(d.pdfCause))) : noCalVac ? noCalHtml('VAC', d.calAt?.VAC, false, d.calWhy?.VAC) : null,
    // la VACH de même (l'ergonome, 14 déc.) : lue sur ce poste et aucune feuille calée (une page sans graticule n'est pas calée) — sa cause, une ligne
    vachRow = d.rows.some(r => r.kind === 'VACH') && !d.rows.some(r => r.kind === 'VACH' && r.lay),
    vach = !pdfCause && d.known && vachRow && d.read.VACH > 0 ? noCalHtml('VACH', d.calAt?.VACH, false, d.calWhy?.VACH) : null,
    // la cause dite, la ligne « pas encore calée » de la même carte se tait : une seule raison
    told = vac || vach ? d.rows.map(r => (vac && r.kind === 'VAC') || (vach && r.kind === 'VACH') ? {
      ...r,
      told: true
    } : r) : d.rows,
    // SOG-1000 (l'ergonome, 31 déc. 2026) : chaque ligne porte son état et son lien collés à elle — la phrase de la VAC (VACH) passe sur la ligne de la page que suit
    // son encart non calé, jamais sous la ligne de l'encart ; sans encart, sa place d'avant, sous la liste
    glued = new Set(),
    rows = told.map((r, i) => {
      const say = r.kind === 'VAC' ? vac : r.kind === 'VACH' ? vach : null;
      if (!say || r.inset || glued.has(r.kind) || !(told[i + 1]?.inset && told[i + 1].kind === r.kind)) return r;
      glued.add(r.kind);
      return {
        ...r,
        say
      };
    }),
    nolay = (vac && !glued.has('VAC') ? `<p class="f-muted mp-fl-say" data-cause="vac">${vac}</p>` : '') + (vach && !glued.has('VACH') ?
      `<p class="f-muted mp-fl-say" data-cause="vach">${vach}</p>` : '') || (why ? `<p class="f-muted mp-fl-say" data-nolay="${d.noLay}">${esc(tt(why))}</p>` : '');
  const rep = repeated(rows);
  return `<div class="mp-fl-in">${away}${head}${unread}${rows.length ? `<ul class="mp-fl-charts">${rows.map(r => rowHtml(r, allOld !== null, rep)).join('')}</ul>${causeFoot(rows, d.icao)}` : ''}${nolay}${subs}</div>`;
}

/** Le bloc « Cartes du vol » (la maquette, la refonte de SOG-0850) ; '' tant que la base n'a pas répondu, et quand aucun pli n'a de ligne.
 *  Le nombre d'un pli compte toutes ses cartes, sous-plis compris. */
export function chartsHtml(phase, done) {
  const folds = chartsOf(done);
  if (!folds) return '';
  const open = openFold(phase),
    label = {
      dep: TX.adProcDep,
      arr: TX.adProcArr,
      altn: TX.flFoldAltn
    },
    html = ['dep', 'arr', 'altn'].filter(k => termRows(folds[k]).length || folds[k]?.unread || folds[k]?.reading).map(k => {
      const f = folds[k];
      // le pli commun de la suite (frame/lib/fold.js) ; l'ouverture est celle de ce bloc (openFold), jamais retenue ailleurs
      return fold({
        cls: 'mp-fl-fold',
        key: k,
        open: k === open,
        head: `${esc(tt(label[k]))} <span class="mp-fl-n">${esc(withClosed(f.icao))} · ${termRows(f).length}</span>`,
        sumAttrs: {
          'data-fold-tap': k
        },
        body: termBody('fl', f)
      });
    }).join('');
  return html ? `<section class="mp-fl-grp" data-follow-charts><h3 class="mp-fl-h">${esc(tt(TX.flCharts))}</h3>${html}</section>` : '';
}
