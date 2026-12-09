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
// SOG-0851 (le relais, 09/12) : « Cartes VAC absentes de ce poste : à télécharger dans Données. », UNE fois, en tête du bloc, quand l'état des cartes du poste
// le dit (AeroDB.chartsLocal() : state 'ok' et vac === 0, la forme donnée par AeroDB) ; toute autre réponse (vac null, un autre état, vac > 0) : rien n'est dit.
// La VAC d'un terrain vient d'AeroDB, de l'index des pages quand le fichier du terrain n'en liste pas (chartUrl, SOG-0851) : rien à changer ici.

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
  overlayOf,
  canLay
} from './chart_overlay.js'; // SOG-0843 lot 4 : « Superposer » (la clé cherchée dans l'index lu sur ce poste)
import {
  dayText
} from './lv.js'; // la date d'un cycle dans la langue de l'écran (« 26/11/2026 »), celle des textes d'espaces

const SAFE = /^https:\/\/[^\s"'<>]+$/;
/** Les sortes de chaque pli, dans l'ordre décidé (la maquette, la VAC en tête de chacun). */
export const ORDER = {
  dep: ['VAC', 'ADC', 'GMC', 'APDC', 'SID'],
  arr: ['VAC', 'STAR', 'APP', 'ADC', 'APDC'],
  altn: ['VAC', 'ADC', 'APDC']
};
const up = v => String(v || '').trim().toUpperCase();
const icaoOk = k => /^[A-Z0-9]{4}$/.test(k);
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
/** L'atlas VAC est-il absent de ce poste ? Seulement quand l'état des cartes du poste le dit : { state: 'ok', vac: 0 } ; false pour toute autre réponse, une
 *  erreur ou un AeroDB sans chartsLocal (jamais deviné). */
export const vacAbsent = A => typeof A?.chartsLocal === 'function' ? Promise.resolve().then(() => A.chartsLocal()).then(l => l?.state ===
  'ok' && l
  .vac === 0,
  () => false) : Promise.resolve(false);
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

/** Les lignes d'un pli : [{ kind, title, url, cycle, outdated, lay }] dans l'ordre décidé ; une carte sans adresse n'en a pas. lay : la clé de la carte à
 *  superposer (chart_overlay.js), null quand rien n'est superposable. */
async function foldRows(A, side, icao, p) {
  const pages = typeof A?.chartPages === 'function' ? await Promise.resolve().then(() => A.chartPages(icao)).catch(() => null) : null,
    rwy = side === 'altn' ? '' : p.rwy[side],
    ad = await aerodromeChart(A, icao, rwy),
    found = {
      VAC: await ask(A, {
        icao,
        kind: 'VAC'
      }) || ad.vac || null,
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
  if (side === 'arr') {
    if (p.recs.STAR) found.STAR = await ask(A, p.recs.STAR);
    if (p.recs.APP) found.APP = await ask(A, p.recs.APP);
    else if (p.appChart && typeof A?.chartOnly === 'function') {
      // l'approche choisie par sa carte (SOG-0298) : la carte de la base de même nom et de même piste, comme Carburant
      const list = await Promise.resolve().then(() => A.chartOnly(icao)).catch(() => []),
        hit = (Array.isArray(list) ? list : []).find(x => String(x?.name || '').trim() === p.appChart.name && up(x?.runway).replace(/^RW/,
          '') === p.appChart.runway);
      found.APP = detailOf(hit?.url); // la liste des cartes ne donne pas de cycle : rien n'est marqué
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
    rows.push({
      kind,
      icao,
      url,
      title: indexTitle(pages, kind, rec) || wordsOf(kind, rec, kind === 'APP' ? p.appChart : null),
      cycle: got.cycle,
      outdated: got.outdated,
      lay: canLay() ? overlayOf(pages, kind, rec) : null
    });
  }
  return rows;
}

/** Ce que le bloc sait : { key, folds: { dep, arr, altn } | null, vacAbsent } ; la lecture est refaite quand les terrains, les choix ou la base changent, puis `done`
 *  redessine le panneau. */
function chartsOf(done) {
  const A = S.ctx?.aerodb,
    p = plan(),
    key = [p.dep, p.arr, p.altn, p.rwy.dep, p.rwy.arr, p.recs.SID?.id, p.recs.STAR?.id, p.recs.APP?.id, p.appChart?.name, p.appChart
      ?.runway,
      S.dataEpoch || 0, S.ctx?.lang?.() || ''
    ].join('|');
  if (S.flCharts?.key !== key) {
    const me = S;
    S.flCharts = {
      key,
      folds: null,
      vacAbsent: false
    };
    const sides = [
      ['dep', p.dep],
      ['arr', p.arr],
      ['altn', p.altn !== p.arr ? p.altn : '']
    ].filter(([, k]) => icaoOk(k));
    Promise.all([Promise.all(sides.map(([side, k]) => foldRows(A, side, k, p).then(rows => [side, {
      icao: k,
      rows
    }]))), vacAbsent(A)]).then(([list, absent]) => {
      if (S !== me || S.flCharts?.key !== key) return;
      S.flCharts = {
        key,
        folds: Object.fromEntries(list),
        vacAbsent: absent
      };
      done();
    }, () => {});
  }
  return S.flCharts.folds;
}

/** Toutes les lignes du bloc lu (les trois plis). */
export const chartRows = () => Object.values(S?.flCharts?.folds || {}).flatMap(f => f?.rows || []);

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

/** La ligne d'une carte (la maquette ; la même sur la fiche du terrain, SOG-0850) : le titre, « périmé » avec son cycle, « Carte » (l'original, dans un nouvel
 *  onglet), « Superposer » pour une page calée ou « Retirer » pour la carte posée (rien sans clé). */
export function rowHtml(r) {
  const on = !!r.lay && S.laid?.id === r.lay.id,
    // SOG-0843 lot 4 : « Superposer » pour une page calée, « Retirer » pour la carte posée ; rien sans clé
    lay = r.lay ? `<button type="button" class="mp-fl-lay" data-lay="${esc(r.lay.id)}" aria-pressed="${on}">${esc(tt(on ? TX.remove : TX.flLay))}</button>` : '',
    // SOG-0843 « périmé » : le mot des procédures périmées (procStale) et le cycle de la carte ; le sens dans l'infobulle
    old = r.outdated ? ` <span class="mp-fl-old" data-chart-old title="${esc(tt(TX.flChartOld))}">${esc(r.cycle ? tt(TX.flChartCycle, {
      w: tt(TX.procStale),
      c: dayText(r.cycle)
    }) : tt(TX.procStale))}</span>` : '';
  return `<li data-chart-kind="${esc(r.kind)}"><span class="mp-fl-t">${esc(r.title)}${old}</span><span class="mp-fl-acts"><a class="mp-fl-open" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(tt(TX.adProcChart))}</a>${lay}</span></li>`;
}

/** Le bloc « Cartes du vol » (la maquette) ; '' tant que la base n'a pas répondu, et quand aucun pli n'a de ligne et que rien n'est à dire de l'atlas VAC. */
export function chartsHtml(phase, done) {
  const folds = chartsOf(done);
  if (!folds) return '';
  const open = openFold(phase),
    label = {
      dep: TX.adProcDep,
      arr: TX.adProcArr,
      altn: TX.flFoldAltn
    },
    html = ['dep', 'arr', 'altn'].filter(k => folds[k]?.rows.length).map(k => {
      const f = folds[k];
      // le pli commun de la suite (frame/lib/fold.js) ; l'ouverture est celle de ce bloc (openFold), jamais retenue ailleurs
      return fold({
        cls: 'mp-fl-fold',
        key: k,
        open: k === open,
        head: `${esc(tt(label[k]))} <span class="mp-fl-n">${esc(f.icao)} · ${f.rows.length}</span>`,
        sumAttrs: {
          'data-fold-tap': k
        },
        body: `<ul class="mp-fl-charts">${f.rows.map(rowHtml).join('')}</ul>`
      });
    }).join('');
  // SOG-0851 : la ligne de tête, une seule fois, avant les plis ; le bloc est dessiné pour elle seule quand aucun pli n'a de ligne (sans elle, le pilote devinerait)
  const head = S.flCharts?.vacAbsent ? `<p class="mp-fl-vac0" data-charts-vac-absent>${esc(tt(TX.flVacAbsent))}</p>` : '';
  return html || head ? `<section class="mp-fl-grp" data-follow-charts><h3 class="mp-fl-h">${esc(tt(TX.flCharts))}</h3>${head}${html}</section>` : '';
}
