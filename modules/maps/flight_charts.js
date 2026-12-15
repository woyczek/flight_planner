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
// SOG-0851, SOG-0903 lot 2 : « Carte VAC absente de ce poste : ouvrez-la… » par TERRAIN, en tête de son contenu, quand l'état des cartes du poste le dit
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
  overlaysOf,
  canLay,
  whyNot
} from './chart_overlay.js'; // SOG-0843 lot 4 : « Superposer » (la clé cherchée dans l'index lu sur ce poste)
import {
  dayText
} from './lv.js'; // la date d'un cycle dans la langue de l'écran (« 26/11/2026 »), celle des textes d'espaces
import {
  isCode
} from '../../frame/lib/adnames.js'; // le code d'un terrain, celui du champ commun : quatre signes, ou cinq pour une hélistation (LF418)

const SAFE = /^https:\/\/[^\s"'<>]+$/;
/** Les sortes de chaque pli, dans l'ordre décidé (la maquette, la VAC en tête de chacun). SOG-0843 (l'ergonome, 14 déc.) : la carte d'hélistation de
 *  l'atlas VFR (VACH, AeroDB 643816c95) suit la VAC — une hélistation n'a qu'elle, un terrain peut avoir les deux. */
export const ORDER = {
  dep: ['VAC', 'VACH', 'ADC', 'GMC', 'APDC', 'SID'],
  arr: ['VAC', 'VACH', 'STAR', 'APP', 'ADC', 'APDC'],
  altn: ['VAC', 'VACH', 'ADC', 'APDC'],
  ad: ['VAC', 'VACH', 'ADC', 'GMC', 'APDC'] // SOG-0850 : la fiche d'un terrain
};
/** Les lignes d'une carte selon ses feuilles calées (SOG-0843, 14 déc., l'ergonome) : aucune ou une feuille, la ligne seule (avec son geste s'il y a une feuille) ; n feuilles, UNE LIGNE PAR FEUILLE, chacune
 *  avec son geste « Superposer » / « Retirer » à côté de son lien. Une feuille se nomme par son TITRE lu dans l'index, sinon par les mots de la carte et « feuille n » ; jamais un numéro de page. */
function sheetRows(row, lays) {
  if (lays.length < 2) return [{
    ...row,
    lay: lays[0] || null
  }];
  return lays.map((l, i) => ({
    ...row,
    lay: l,
    title: l.name || `${row.title} · ${tt(TX.flSheet, {
      n: i + 1
    })}`
  }));
}
/** Au-delà de ce nombre de cartes, une liste est rangée par piste (la maquette ebdc7a472 : sept éléments au plus par groupe). */
const MAX_PLAIN = 7;
const up = v => String(v || '').trim().toUpperCase();
const icaoOk = k => isCode(k); // une hélistation (cinq signes) a ses plis comme un terrain
const urlOf = v => typeof v === 'string' && SAFE.test(v) ? v : null;
/** La réponse d'AeroDB lue dans ses bornes : { url, cycle, outdated } ou null. Une chaîne (une base d'avant { detail }) : l'adresse, sans cycle ; un cycle
 *  hors de la forme AAAA-MM-JJ est absent ; « périmé » seulement pour true strict. */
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
    outdated: v.outdated === true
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
 *  EXACTE « AD-2.<OACI> » de son terrain (le nom du fichier de l'atlas VAC) n'est pas un titre : il est ignoré, la ligne garde les mots de la sorte. */
export function indexTitle(read, kind, rec) {
  if (read?.state !== 'ok' || !Array.isArray(read.pages)) return null;
  const linked = rec?.id ? (read.procedures?.[rec.id]?.pages || []).map(l => read.pages.find(p => p.sha256 === l.sha256 && p.page === l
      .page)) : read.pages.filter(p => Array.isArray(p.genres) && p.genres.includes(kind)),
    titles = [...new Set(linked.filter(p => p && p.state === 'current' && typeof p.title === 'string' && p.title.trim() && p.title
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
async function procRows(A, icao, kind, recs, pages, seen) {
  const got = await Promise.all(recs.map(rec => ask(A, rec))),
    by = new Map();
  recs.forEach((rec, i) => {
    const d = got[i];
    if (!d || seen.has(d.url)) return;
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
      names = [...new Set(list.map(r => String(r?.name || '').trim()).filter(Boolean))];
    rows.push(...sheetRows({
      kind,
      icao,
      url,
      rwy: rwyOf(first),
      title: indexTitle(pages, kind, first) || wordsOf(kind, names.length > 1 ? {
        ...first,
        name: names.join(', ')
      } : first),
      cycle: d.cycle,
      outdated: d.outdated,
      ids: list.map(r => r?.id).filter(Boolean) // les fiches de la ligne : la cause d'une approche qui ne se superpose pas (whyNot)
    }, canLay() ? list.map(r => overlaysOf(pages, kind, r)).find(l => l.length) || [] : []));
  }
  return rows;
}

/** Les approches que l'AIP ne donne qu'en carte (aerodb.chartOnly : [{ name, runway, url }]) et qu'aucune ligne ne porte déjà. */
async function chartOnlyRows(A, icao, seen, pages) {
  if (typeof A?.chartOnly !== 'function') return [];
  const list = safeList(await quiet(() => A.chartOnly(icao))).filter(x => x && typeof x.url === 'string' && SAFE.test(x.url)).slice(0,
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
      cycle: null,
      outdated: false,
      ids: []
    }, canLay() && x.overlay ? overlaysOf(pages, 'APP', {
      overlay: x.overlay
    }) : []));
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
export async function foldData(A, side, icao, p, local) {
  const pages = typeof A?.chartPages === 'function' ? await quiet(() => A.chartPages(icao)) : null,
    rwy = side === 'dep' || side === 'arr' ? p.rwy[side] : '',
    ad = await aerodromeChart(A, icao, rwy),
    found = {
      VAC: await ask(A, {
        icao,
        kind: 'VAC'
      }) || ad.vac || null,
      // la carte d'hélistation : son adresse vient d'AeroDB (chartUrl, genre VACH) ; sans elle, pas de ligne (une ligne promet une carte à ouvrir)
      VACH: await ask(A, {
        icao,
        kind: 'VACH'
      }),
      ADC: ad.adc || null,
      GMC: await ask(A, {
        icao,
        kind: 'GMC'
      }),
      APDC: await ask(A, {
        icao,
        kind: 'APDC'
      })
    };
  if (side === 'dep' && p.recs.SID) found.SID = await ask(A, p.recs.SID);
  let appKey = null; // la clé de l'approche choisie par sa carte (chartOnly), quand AeroDB la donne
  if (side === 'arr') {
    if (p.recs.STAR) found.STAR = await ask(A, p.recs.STAR);
    if (p.recs.APP) found.APP = await ask(A, p.recs.APP);
    else if (p.appChart && typeof A?.chartOnly === 'function') {
      // l'approche choisie par sa carte (SOG-0298) : la carte de la base de même nom et de même piste, comme Carburant
      const list = await quiet(() => A.chartOnly(icao)),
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
      url = got?.url;
    if (!url || seen.has(url)) continue;
    seen.add(url);
    const rec = ['SID', 'STAR', 'APP'].includes(kind) ? p.recs[kind] : null;
    rows.push(...sheetRows({
      kind,
      icao,
      url,
      // SOG-0850 (l'ergonome, 09/12) : une carte dont le GENRE est connu (VAC, ADC, GMC, APDC) garde les mots de la suite ; le titre de l'index ne
      // sert que pour ce qui distingue une procédure
      title: (kind === 'VACH' ? vachTitle(pages, icao) : TX.flChartKind[kind] ? '' : indexTitle(pages, kind, rec)) || wordsOf(kind,
        rec, kind ===
        'APP' ? p.appChart : null),
      cycle: got.cycle,
      outdated: got.outdated,
      ids: rec?.id ? [rec.id] : []
    }, canLay() ? overlaysOf(pages, kind, rec || (kind === 'APP' ? appKey : null)) : []));
  }
  // SOG-0850 : les autres procédures du terrain, sans les fiches douteuses (règle partagée) ; les approches listées une fois (sans les transitions), puis
  // celles que l'AIP ne donne qu'en carte ; à l'arrivée, celles de la piste choisie d'abord
  const recs = safeList(typeof A?.procedures === 'function' ? await quiet(() => A.procedures(icao)) : []).filter(r => r && !isDoubt(r)),
    of = kind => recs.filter(r => r.kind === kind),
    subs = [];
  for (const [key, kind] of SUBS[side]) {
    let list = kind === 'APP' ? appChoices(of('APP')).list : of(kind);
    if (rwy && side === 'arr') list = [...list.filter(r => !servesAll(r) && servesRwy(r, rwy)), ...list.filter(r => servesAll(r) || !
      servesRwy(r, rwy))];
    const got = await procRows(A, icao, kind, list, pages, seen);
    if (kind === 'APP') got.push(...await chartOnlyRows(A, icao, seen, pages));
    if (got.length) subs.push({
      key,
      other: !!found[kind],
      rows: got
    });
  }
  const unread = local?.state === 'ok' && local.aerodromes?.[icao] === 'unread',
    known = pages?.state === 'ok' && canLay() && !unread;
  // SOG-0843 lot B (l'ergonome, 14 déc.) : chaque carte d'approche sans « Superposer » dit SA cause sur sa ligne ; rien tant que le calage n'est pas connu (la
  // ligne du terrain le dit)
  if (known) {
    for (const r of [...rows, ...subs.flatMap(s => s.rows)]) {
      if (r.kind === 'APP' && !r.lay) r.why = whyNot(pages, r.ids);
    }
  }
  return {
    icao,
    rows,
    subs,
    unread,
    known,
    // SOG-0843 (14 déc.) : de quoi dire la CAUSE quand rien ne se superpose — les feuilles VAC et IAC lues sur ce poste, l'atlas absent, la lecture des PDF du lanceur (true / false / null : pas dit)
    read: pages?.state === 'ok' ? {
      VAC: pages.pages.filter(x => x?.state === 'current' && Array.isArray(x.genres) && x.genres.includes('VAC')).length,
      VACH: pages.pages.filter(x => x?.state === 'current' && Array.isArray(x.genres) && x.genres.includes('VACH')).length,
      IAC: pages.pages.filter(x => x?.state === 'current' && Array.isArray(x.genres) && x.genres.includes('IAC')).length
    } : {
      VAC: 0,
      VACH: 0,
      IAC: 0
    },
    vacHere: vacHere(local, icao),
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
    localOf(A).then(local => Promise.all(sides.map(([side, k]) => foldData(A, side, k, p, local).then(d => [side, d]))).then(list => [list,
        local
      ]))
      .then(([list, local]) => {
        if (S !== me || S.flCharts?.key !== key) return;
        S.flCharts = {
          key,
          folds: Object.fromEntries(list)
        };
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

/** L'entrée Maintenance › Cartes (la vue Planches de Données), où une carte se cale à la main. */
const MAINT_CHARTS = '?app=maintenance#data?view=planches';

/** « {s} non superposable : son calage automatique a échoué. Calez-la à la main dans Maintenance › Cartes. », le lien compris (HTML échappé) ; la seule
 *  écriture de la phrase (la ligne d'une approche, la ligne d'une VAC ou d'une VACH). */
export function noCalHtml(s) {
  const [a, b] = esc(tt(TX.flCauseNoCal, {
    s,
    link: '\u0001'
  })).split('\u0001');
  return `${a}<a href="${MAINT_CHARTS}" data-nocal-go>${esc(tt(TX.flNoCalWhere))}</a>${b ?? ''}`;
}

/** La ligne d'une carte (SOG-0850, la refonte du bloc : une ligne de 38 px au téléphone) : le TITRE est le lien qui ouvre la carte (l'original, dans un nouvel
 *  onglet ; coupé à la fin s'il est trop long), puis « périmé » avec son cycle, puis le symbole « Superposer » / « Retirer » (l'icône « overlay » de la suite,
 *  pleine quand la carte est posée) pour une page calée ; « périmé » et le symbole sont indépendants (une page périmée et calée porte les deux). */
export function rowHtml(r, said = false) {
  const on = !!r.lay && S.laid?.id === r.lay.id,
    word = tt(on ? TX.remove : TX.flLay),
    lay = r.lay ? `<button type="button" class="mp-fl-lay" data-lay="${esc(r.lay.id)}" aria-pressed="${on}" aria-label="${esc(word)}" title="${esc(word)}">${svg('overlay', { size: 18, filled: on })}</button>` : '',
    // SOG-0843 « périmé » ; SOG-0850 (l'ergonome, 09/12) : le mot seul sur la ligne, le cycle et le sens dans l'infobulle ; rien quand le terrain ou
    // le sous-pli le dit déjà (said)
    // SOG-0903 : une carte que le lanceur garde (ouverte dans cette session) et que rien ne pose encore : la raison est dite, jamais un « Superposer » qui manque sans mot
    kept = !r.lay && !(r.told && S.chKept?.get(r.url) === 'kept') && S.chKept?.get(r.url),
    // SOG-0843 lot B : la cause d'une approche non calée ; une carte que le lanceur lit encore (ou lira à la mise à jour) le dit d'abord
    why = !r.lay && (r.why === 'absent' || r.why === 'failed') && kept !== 'reading' && kept !== 'later' ? r.why : '',
    // les phrases de la VAC, au sigle de l'approche (IAC) : absente du poste, ou son calage automatique a échoué
    keptLine = why ? `<span class="mp-fl-kept" data-chart-why="${why}">${why === 'absent' ? esc(tt(TX.flVacAbsentOne, {
      s: 'IAC'
    })) : noCalHtml('IAC')}</span>` : kept ?
    `<span class="mp-fl-kept" data-chart-kept="${kept}">${esc(tt(kept === 'reading' ? TX.flChartReading : kept === 'later' ? TX.flChartLater : TX.flChartKept))}</span>` : '',
    old = r.outdated && !said ? `<span class="mp-fl-old" data-chart-old title="${esc([tt(TX.flChartOld), r.cycle ? tt(TX.flChartCycle, {
      w: tt(TX.procStale),
      c: dayText(r.cycle)
    }) : ''].filter(Boolean).join(' — '))}">${esc(tt(TX.procStale))}</span>` : '';
  return `<li class="mp-fl-row" data-chart-kind="${esc(r.kind)}"><a class="mp-fl-open" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer" title="${esc(r.title)}"><span class="mp-fl-t">${esc(r.title)}</span></a>${old}${lay}${keptLine}</li>`;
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
    (S.chKept ??= new Map()).set(url, r.kept || 'kept');
    done?.();
    if (r.kept === 'reading') awaitRead(me, A, url, done);
  }, () => {});
  return true;
}

/** SOG-0903 lot 2 : le lanceur lit et cale la carte en tâche de fond. Sa page paraît alors dans l'index de SON terrain (son titre est le nom publié du fichier) : on le relit toutes les 3 s,
 *  2 minutes au plus (une lecture du lanceur, pas un rattrapage du DOM), puis le bloc est relu et « Superposer » offert s'il y a un calage, sinon la ligne dit « pas encore calée ». */
async function awaitRead(me, A, url, done) {
  const name = decodeURIComponent(url.split('/').pop() || '').replace(/\.pdf$/i, ''),
    icao = /^AD[-_]2[._]([A-Z0-9]{4})(?![A-Z0-9])/.exec(name)?.[1];
  let read = false;
  for (let n = 0; icao && !read && n < 40 && S === me; n++) {
    await new Promise(ok => setTimeout(ok, 3000));
    const pages = await quiet(() => A.chartPages(icao));
    read = !!pages?.pages?.some(p => p?.title === name);
  }
  if (S !== me) return;
  S.chKept.set(url, read ? 'kept' : 'later');
  S.chStamp = (S.chStamp || 0) + 1; // la clé des blocs change : ils relisent l'index, la carte vient d'y entrer
  done?.();
}

/** Les lignes d'une liste : simple jusqu'à sept, au-delà rangées par piste avec un intitulé par groupe (« Piste 27 », dans l'ordre où les pistes paraissent ;
 *  une carte de toutes les pistes sous « Toutes », en dernier). */
export function listHtml(rows, said = false) {
  const row = r => rowHtml(r, said);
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
    vacs = d.rows.filter(r => r.kind === 'VAC'),
    absent = d.vacHere === false && !!vacs.length && !vacs.some(r => S.chKept?.has(r.url)),
    away = absent ? `<p class="mp-fl-vac0" data-charts-vac-absent>${esc(tt(vacs.length > 1 ? (d.vacNone ? TX.flVacAbsentAll : TX.flVacAbsent) : (d.vacNone ? TX.flVacAbsentOneAll : TX.flVacAbsentOne), {
      s: 'VAC'
    }))}</p>` : '',
    pdfCause = d.pdf === false && !!d.pdfCause && d.vacHere !== false && vacRow,
    unread = d.unread && !pdfCause ? `<p class="f-muted mp-fl-say" data-charts-unread>${esc(tt(TX.adChUnread))}</p>` : '',
    subs = d.subs.map(s => {
      const id = `${scope}:${d.icao}:${s.key}`,
        // les départs et les arrivées : une ligne de cause au bas de leur pli (l'ergonome, 14 déc. : « star sid, c'est demandé depuis la première demande »), tant
        // que leur calage n'est pas là ; les approches n'en ont plus (SOG-0843 lot B, l'ergonome, 14 déc.) : chaque carte dit la sienne sur sa ligne
        none = s.key !== 'app' && d.known && !s.rows.some(r => r.lay) ? `<p class="f-muted mp-fl-say" data-cause="${s.key}">${esc(tt(TX.flCauseSidStar))}</p>` :
        '',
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
        body: `<ul class="mp-fl-charts">${listHtml(s.rows, allOld !== null || subOld !== null)}</ul>${none}`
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
    vac = pdfCause ? esc(tt(pdfCauseWords(d.pdfCause))) : noCalVac ? noCalHtml('VAC') : null,
    // la VACH de même (l'ergonome, 14 déc.) : lue sur ce poste et aucune feuille calée (une page sans graticule n'est pas calée) — sa cause, une ligne
    vachRow = d.rows.some(r => r.kind === 'VACH') && !d.rows.some(r => r.kind === 'VACH' && r.lay),
    vach = !pdfCause && d.known && vachRow && d.read.VACH > 0 ? noCalHtml('VACH') : null,
    // la cause dite, la ligne « pas encore calée » de la même carte se tait : une seule raison
    rows = vac || vach ? d.rows.map(r => (vac && r.kind === 'VAC') || (vach && r.kind === 'VACH') ? {
      ...r,
      told: true
    } : r) : d.rows,
    nolay = (vac ? `<p class="f-muted mp-fl-say" data-cause="vac">${vac}</p>` : '') + (vach ?
      `<p class="f-muted mp-fl-say" data-cause="vach">${vach}</p>` : '') || (why ? `<p class="f-muted mp-fl-say" data-nolay="${d.noLay}">${esc(tt(why))}</p>` : '');
  return `<div class="mp-fl-in">${away}${head}${unread}${rows.length ? `<ul class="mp-fl-charts">${rows.map(r => rowHtml(r, allOld !== null)).join('')}</ul>` : ''}${nolay}${subs}</div>`;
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
    html = ['dep', 'arr', 'altn'].filter(k => termRows(folds[k]).length || folds[k]?.unread).map(k => {
      const f = folds[k];
      // le pli commun de la suite (frame/lib/fold.js) ; l'ouverture est celle de ce bloc (openFold), jamais retenue ailleurs
      return fold({
        cls: 'mp-fl-fold',
        key: k,
        open: k === open,
        head: `${esc(tt(label[k]))} <span class="mp-fl-n">${esc(f.icao)} · ${termRows(f).length}</span>`,
        sumAttrs: {
          'data-fold-tap': k
        },
        body: termBody('fl', f)
      });
    }).join('');
  return html ? `<section class="mp-fl-grp" data-follow-charts><h3 class="mp-fl-h">${esc(tt(TX.flCharts))}</h3>${html}</section>` : '';
}
