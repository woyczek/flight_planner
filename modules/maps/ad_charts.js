// V3 maps — « Cartes » sur la fiche d'un terrain (SOG-0850 ; la maquette ebdc7a472 pour le contenu et l'ordre, la refonte du bloc du 09/12 pour la forme).
// Les mots de l'utilisateur : « sur une fiche de terrain, les mêmes boutons que sur les fiches de dégagement, adep, adest. * cartes détaillées (parking,
// adc, approches, vfr...) * cartes en surimpression. » Pour TOUT terrain épinglé, après les procédures choisies du vol et avant la couverture et le contenu
// VFR : le bloc des cartes de « Cartes du vol » (flight_charts.js foldData / termBody : la VAC, l'ADC, les mouvements au sol, le stationnement en lignes
// directes, puis les sous-plis « Approches · n », « Départs · n », « Arrivées · n » ; par piste au-delà de sept ; la cause de ce qui ne se superpose pas (une ligne par genre),
// « pas encore lues »), sous le titre « Cartes », et la ligne de tête de l'atlas VAC absent (SOG-0851). Ce fichier garde l'état de la fiche et ses gestes.
// Sur un téléphone, la feuille de la fiche monte (position agrandie) quand la section paraît, une fois par terrain épinglé (l'ergonome, 09/12).

import {
  S,
  esc,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  layTap
} from './chart_overlay.js';
import {
  foldData,
  localOf,
  vacZero,
  termRows,
  termBody,
  subTap,
  openTap
} from './flight_charts.js';

/** La fiche n'a aucun choix du vol : ni piste, ni procédure. */
const NONE = {
  rwy: {},
  recs: {},
  appChart: null
};

/** Toutes les lignes de la section lue (pour « Superposer »). */
export const adChartRows = () => termRows(S?.adCharts?.data);

/** La section « Cartes » de la fiche d'un terrain ; '' tant qu'AeroDB n'a pas répondu, et quand il n'y a rien à dire. La lecture est refaite quand le
 *  terrain, la base ou la langue changent, puis `done` redessine la fiche. */
export function adChartsHtml(icao, done) {
  const A = S.ctx?.aerodb,
    k = String(icao || '').trim().toUpperCase();
  if (!/^[A-Z0-9]{3,4}$/.test(k) || typeof A?.chartUrl !== 'function') return '';
  const key = [k, S.dataEpoch || 0, S.chStamp || 0, S.ctx?.lang?.() || ''].join('|');
  if (S.adCharts?.key !== key) {
    const me = S;
    S.adCharts = {
      key,
      data: null,
      vac0: false,
      done
    };
    localOf(A).then(local => foldData(A, 'ad', k, NONE, local).then(data => {
      if (S !== me || S.adCharts?.key !== key) return;
      S.adCharts = {
        key,
        data,
        vac0: vacZero(local),
        done
      };
      done();
    })).catch(() => {});
  }
  S.adCharts.done = done;
  const d = S.adCharts.data;
  if (!d) return '';
  const head = S.adCharts.vac0 ? `<p class="mp-fl-vac0" data-charts-vac-absent>${esc(tt(TX.flVacAbsent))}</p>` : '';
  if (!head && !d.unread && !termRows(d).length) return '';
  return `<section class="mp-fl-grp mp-ad-charts" data-ad-charts><h3 class="mp-fl-h">${esc(tt(TX.adCharts))}</h3>${head}${termBody('ad', d)}</section>`;
}

/** Les gestes de la section (délégués : la fiche est redessinée) : le symbole « Superposer » / « Retirer » (chart_overlay.js, une seule carte posée), un
 *  intertitre de sous-pli (ouvert ou fermé, gardé) ; la fiche redessinée. Rend la fonction d'arrêt. */
export function adChartsEvents() {
  const el = S.dbodyEl,
    redraw = () => S?.adCharts?.done?.(),
    click = e => {
      if (S?.dpanel !== 'ad') return;
      const sub = e.target.closest('[data-ad-charts] [data-sub-tap]');
      if (sub) {
        e.preventDefault();
        return subTap(sub.dataset.subTap, redraw);
      }
      if (e.target.closest('[data-ad-charts]') && openTap(e, redraw))
        return; // SOG-0903 : le titre d'une carte : le lanceur la garde et l'onglet s'ouvre sur sa copie
      const b = e.target.closest('[data-ad-charts] [data-lay]');
      if (b) layTap(b.dataset.lay, adChartRows(), redraw);
    };
  el.addEventListener('click', click);
  return () => el.removeEventListener('click', click);
}
