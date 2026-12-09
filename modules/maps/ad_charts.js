// V3 maps — « Cartes » sur la fiche d'un terrain (SOG-0850 ; la maquette validée modules/maps/maquette/LISEZMOI.md « version 2 », ebdc7a472, contrat visuel).
// Les mots de l'utilisateur : « sur une fiche de terrain, les mêmes boutons que sur les fiches de dégagement, adep, adest. * cartes détaillées (parking,
// adc, approches, vfr...) * cartes en surimpression. » Pour TOUT terrain épinglé, après les procédures choisies du vol (départ, arrivée) et avant le
// contenu VFR : la VAC, l'ADC, les mouvements au sol et le stationnement en lignes directes (seulement celles qui existent), puis trois plis fermés
// avec leur nombre, « Approches · n », « Départs · n », « Arrivées · n » (une sorte sans carte n'est pas dessinée). Chaque ligne est celle de « Cartes
// du vol » (flight_charts.js rowHtml : le titre, « Carte », « Superposer » / « Retirer » pour une page calée).
// - Plus de sept cartes dans un pli : rangées par piste, un intitulé « Piste 27 » par groupe (TX.chRwy), dans l'ordre où les pistes paraissent ; une carte
//   de toutes les pistes sous « Toutes » (TX.chAll), en dernier. Sept ou moins : la liste simple.
// - Aucune carte calée sur le terrain : UNE ligne au bas de la section, « Aucune carte de ce terrain n’est calée : rien à superposer. ». Un pli dont aucune
//   page n'est calée, quand le terrain en a une ailleurs : « Cartes non calées : pas de surimpression. » au bas du pli (la ligne du terrain dit déjà tout
//   quand rien n'est calé : elle n'est pas répétée dans chaque pli). Ces deux lignes ne se disent que quand le calage est connu : l'index des pages lu
//   sur ce poste (chartPages « ok »), « Superposer » offert (canLay), les cartes du terrain lues.
// - Cartes sur le disque pas encore lues (AeroDB.chartsLocal : aerodromes[icao] === 'unread') : « Cartes pas encore lues. », jamais « aucune carte ».
// - L'atlas VAC absent du poste (SOG-0851, la ligne de « Cartes du vol ») : la même ligne en tête de la section.
// - Sur un téléphone, la feuille de la fiche monte (position agrandie) quand la section paraît, une fois par terrain épinglé (l'ergonome, 09/12).
// Les adresses viennent d'AeroDB seul (chartUrl, les mêmes demandes que « Cartes du vol ») ; une carte sans adresse n'a pas de ligne, la même adresse une
// seule ligne (plusieurs procédures d'une même carte : leurs noms joints quand l'index ne donne pas de titre).

import {
  S,
  esc,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  fold
} from '../../frame/lib/fold.js';
import {
  isDoubt,
  appChoices,
  rwNum,
  servesAll
} from '../../frame/lib/procedures.js';
import {
  overlayOf,
  canLay,
  layTap
} from './chart_overlay.js';
import {
  ask,
  aerodromeChart,
  wordsOf,
  indexTitle,
  rowHtml
} from './flight_charts.js';

/** Les sortes des lignes directes, dans l'ordre de la maquette. */
const DIRECT = ['VAC', 'ADC', 'GMC', 'APDC'];
/** Les plis, dans l'ordre de la maquette : la clé, la sorte des fiches, les mots du pli (ceux des groupes du choix, chGrp). */
const FOLDS = [
  ['app', 'APP'],
  ['sid', 'SID'],
  ['star', 'STAR']
];
/** Au-delà de ce nombre de cartes, un pli est rangé par piste (la maquette, l'ergonome : sept éléments au plus par groupe). */
const MAX_PLAIN = 7;
const up = v => String(v || '').trim().toUpperCase();
const safeList = v => Array.isArray(v) ? v : [];
const quiet = f => Promise.resolve().then(f).catch(() => null);

/** La piste d'une fiche ou d'une carte d'approche seule : « 27 », '' quand elle sert toutes les pistes ou n'en nomme pas. */
const rwyOf = rec => rec && !servesAll({
  runways: rec.runways || (rec.runway ? [rec.runway] : [])
}) ? rwNum((rec.runways || [rec.runway])[0]) : '';

/** Les lignes d'une sorte de procédures : une par adresse, dans l'ordre des fiches ; le titre de l'index pour la première fiche de la carte, sinon les
 *  mots de la sorte avec les noms de toutes ses fiches ; la clé à superposer de la première fiche calée. */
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
      names = [...new Set(list.map(r => String(r?.name || '').trim()).filter(Boolean))],
      lay = canLay() ? list.map(r => overlayOf(pages, kind, r)).find(Boolean) || null : null;
    rows.push({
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
      lay
    });
  }
  return rows;
}

/** Les approches que l'AIP ne donne qu'en carte (aerodb.chartOnly : [{ name, runway, url }]) et qu'aucune fiche ne porte déjà. */
async function chartOnlyRows(A, icao, pages, seen) {
  if (typeof A?.chartOnly !== 'function') return [];
  const list = safeList(await quiet(() => A.chartOnly(icao))).filter(x => x && typeof x.url === 'string' && /^https:\/\/[^\s"'<>]+$/.test(
      x.url))
    .slice(0, 40),
    rows = [];
  for (const x of list) {
    if (seen.has(x.url)) continue;
    seen.add(x.url);
    const name = String(x.name || '').trim().slice(0, 80);
    rows.push({
      kind: 'APP',
      icao,
      url: x.url,
      rwy: rwNum(x.runway),
      title: wordsOf('APP', null, {
        name,
        runway: x.runway
      }),
      cycle: null,
      outdated: false,
      lay: null // la liste des cartes ne donne ni page ni calage
    });
  }
  return rows;
}

/** Ce que la section sait d'un terrain : { direct, folds: { app, sid, star }, unread, vac0, known } ; known : le calage est connu (les lignes « non
 *  calées » peuvent se dire). */
async function readAd(A, icao) {
  // l'état des cartes du poste (une demande) : « pas encore lues » pour ce terrain, l'atlas VAC absent (la forme d'AeroDB, celle de « Cartes du vol »)
  const [pages, local] = await Promise.all([typeof A?.chartPages === 'function' ? quiet(() => A.chartPages(icao)) : null,
      typeof A?.chartsLocal === 'function' ? quiet(() => A.chartsLocal()) : null
    ]),
    unread = local?.state === 'ok' && local.aerodromes?.[icao] === 'unread',
    seen = new Set(),
    ad = await aerodromeChart(A, icao, ''),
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
    },
    direct = [];
  for (const kind of DIRECT) {
    const got = found[kind];
    if (!got?.url || seen.has(got.url)) continue;
    seen.add(got.url);
    direct.push({
      kind,
      icao,
      url: got.url,
      title: indexTitle(pages, kind, null) || wordsOf(kind, null),
      cycle: got.cycle,
      outdated: got.outdated,
      lay: canLay() ? overlayOf(pages, kind, null) : null
    });
  }
  // les fiches du terrain, sans les fiches douteuses (règle partagée, frame/lib/procedures.js) ; les approches listées une fois (sans les transitions)
  const recs = safeList(typeof A?.procedures === 'function' ? await quiet(() => A.procedures(icao)) : []).filter(r => r && !isDoubt(r)),
    of = kind => recs.filter(r => r.kind === kind),
    folds = {};
  for (const [key, kind] of FOLDS) {
    const list = kind === 'APP' ? appChoices(of('APP')).list : of(kind);
    folds[key] = await procRows(A, icao, kind, list, pages, seen);
  }
  folds.app.push(...await chartOnlyRows(A, icao, pages, seen));
  return {
    direct,
    folds,
    unread,
    vac0: local?.state === 'ok' && local.vac === 0,
    known: pages?.state === 'ok' && canLay() && !unread
  };
}

/** Les lignes d'un pli : la liste simple jusqu'à sept, au-delà rangées par piste avec un intitulé par groupe (les pistes dans l'ordre où elles paraissent,
 *  « Toutes » en dernier). */
function foldList(rows) {
  if (rows.length <= MAX_PLAIN) return rows.map(rowHtml).join('');
  const groups = new Map();
  for (const r of rows) {
    const k = r.rwy || '';
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(r);
  }
  const keys = [...groups.keys()].filter(Boolean);
  if (groups.has('')) keys.push('');
  return keys.map(k => `<li class="mp-fl-rwy" data-rwy="${esc(k)}">${esc(k ? tt(TX.chRwy, { r: k }) : tt(TX.chAll))}</li>${groups.get(k).map(rowHtml).join('')}`)
    .join('');
}

/** Toutes les lignes de la section lue (pour « Superposer »). */
export const adChartRows = () => {
  const d = S?.adCharts?.data;
  return d ? [...d.direct, ...Object.values(d.folds).flat()] : [];
};

/** La section « Cartes » de la fiche d'un terrain ; '' tant qu'AeroDB n'a pas répondu, et quand il n'y a rien à dire. La lecture est refaite quand le
 *  terrain, la base ou la langue changent, puis `done` redessine la fiche. */
export function adChartsHtml(icao, done) {
  const A = S.ctx?.aerodb,
    k = up(icao);
  if (!/^[A-Z0-9]{3,4}$/.test(k) || typeof A?.chartUrl !== 'function') return '';
  const key = [k, S.dataEpoch || 0, S.ctx?.lang?.() || ''].join('|');
  if (S.adCharts?.key !== key) {
    const me = S;
    S.adCharts = {
      key,
      data: null,
      done
    };
    readAd(A, k).then(data => {
      if (S !== me || S.adCharts?.key !== key) return;
      S.adCharts = {
        key,
        data,
        done
      };
      done();
    }, () => {});
  }
  S.adCharts.done = done;
  const d = S.adCharts.data;
  if (!d) return '';
  const all = adChartRows(),
    anyLay = all.some(r => r.lay),
    head = d.vac0 ? `<p class="mp-fl-vac0" data-charts-vac-absent>${esc(tt(TX.flVacAbsent))}</p>` : '',
    unread = d.unread ? `<p class="f-muted mp-ad-ch-unread" data-charts-unread>${esc(tt(TX.adChUnread))}</p>` : '',
    direct = d.direct.length ? `<ul class="mp-fl-charts">${d.direct.map(rowHtml).join('')}</ul>` : '',
    folds = FOLDS.filter(([key]) => d.folds[key].length).map(([key]) => {
      const rows = d.folds[key],
        none = d.known && anyLay && !rows.some(r => r.lay) ? `<p class="f-muted mp-ad-ch-line" data-fold-nolay>${esc(tt(TX.adChFoldNoLay))}</p>` : '';
      // le pli commun de la suite, fermé au premier dessin ; data-keep : la feuille garde son ouverture quand la fiche est redessinée
      return fold({
        cls: 'mp-fl-fold',
        key,
        attrs: {
          'data-keep': `adch-${key}`
        },
        head: `${esc(tt(TX.chGrp[key]))} <span class="mp-fl-n">· ${rows.length}</span>`,
        body: `<ul class="mp-fl-charts">${foldList(rows)}</ul>${none}`
      });
    }).join(''),
    nolay = d.known && all.length && !anyLay ? `<p class="f-muted mp-ad-ch-line" data-nolay>${esc(tt(TX.adChNoLay))}</p>` : '';
  if (!head && !unread && !direct && !folds) return '';
  return `<section class="mp-fl-grp mp-ad-charts" data-ad-charts><h3 class="mp-fl-h">${esc(tt(TX.adCharts))}</h3>${head}${unread}${direct}${folds}${nolay}</section>`;
}

/** « Superposer » / « Retirer » touché sur la fiche d'un terrain (délégué : la fiche est redessinée) : la carte posée ou retirée (chart_overlay.js, une
 *  seule carte posée), la fiche redessinée ; rend la fonction d'arrêt. */
export function adChartsEvents() {
  const el = S.dbodyEl,
    click = e => {
      if (S?.dpanel !== 'ad') return;
      const b = e.target.closest('[data-ad-charts] [data-lay]');
      if (b) layTap(b.dataset.lay, adChartRows(), () => S?.adCharts?.done?.());
    };
  el.addEventListener('click', click);
  return () => el.removeEventListener('click', click);
}
