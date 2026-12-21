// V3 maps — « Cartes » sur la fiche d'un terrain (SOG-0850 ; la maquette ebdc7a472 pour le contenu et l'ordre, la refonte du bloc du 09/12 pour la forme).
// Les mots de l'utilisateur : « sur une fiche de terrain, les mêmes boutons que sur les fiches de dégagement, adep, adest. * cartes détaillées (parking,
// adc, approches, vfr...) * cartes en surimpression. » Pour TOUT terrain épinglé, après les procédures choisies du vol et avant la couverture et le contenu
// VFR : le bloc des cartes de « Cartes du vol » (flight_charts.js foldData / termBody : la VAC, l'ADC, les mouvements au sol, le stationnement en lignes
// directes, puis les sous-plis « Approches · n », « Départs · n », « Arrivées · n » ; par piste au-delà de sept ; la cause de ce qui ne se superpose pas (une ligne par genre),
// « pas encore lues », « Carte VAC absente »), sous le titre « Cartes ». Ce fichier garde l'état de la fiche et ses gestes.
// Sur un téléphone, la feuille de la fiche monte (position agrandie) quand la section paraît, une fois par terrain épinglé (l'ergonome, 09/12).

import {
  isCode
} from '../../frame/lib/adnames.js'; // le code d'un terrain, celui du champ commun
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
  termRows,
  waiting,
  watchIndex,
  termBody,
  subTap,
  openTap,
  retryTap,
  dataTap
} from './flight_charts.js';

/** La fiche n'a aucun choix du vol : ni piste, ni procédure. */
const NONE = {
  rwy: {},
  recs: {},
  appChart: null
};

/** SOG-0945 (l'ergonome, 18/12 : « la tête tout de suite, le corps d'un coup ») : la fiche attend sa section au plus WAIT_MS avant de dessiner ce qui vient à partir
 *  d'elle (la section, la couverture, le contenu VFR), pour que rien ne s'insère au-dessus d'un contenu déjà dessiné. 1 s : la mesure de K1894 (deux allers-retours
 *  à 300 ms, la section à 627 ms) tient dessous avec marge ; au-delà, le pilote ne doit pas attendre sans rien lire — le corps paraît sans la section, qui s'insère
 *  à sa place quand elle arrive (le saut ne reste que sur un poste lent). */
export const WAIT_MS = 1000;
/** Le dernier terrain demandé : ce qu'il reste de son attente bornée (ms, `win` : 0 quand elle est passée, ou quand aucune section ne viendra), et vrai tant que sa
 *  section n'a pas répondu (`held`). La fiche attend avec la section les réponses de ce qui la suit (la ligne de couverture), dans la même borne. */
let win = 0,
  held = false;
export const adWaitLeft = () => win;
export const adChartsHeld = () => held;

/** Toutes les lignes de la section lue (pour « Superposer »). */
export const adChartRows = () => termRows(S?.adCharts?.data);

/** La section « Cartes » de la fiche d'un terrain ; '' tant qu'AeroDB n'a pas répondu, et quand il n'y a rien à dire. La lecture est refaite quand le
 *  terrain, la base ou la langue changent, puis `done` redessine la fiche. */
export function adChartsHtml(icao, done) {
  const A = S.ctx?.aerodb,
    k = String(icao || '').trim().toUpperCase();
  win = 0;
  held = false;
  // le code d'un terrain, ou d'une hélistation à cinq signes (LF418 : le motif du champ commun, isCode) — sa carte d'hélistation (VACH) a sa section
  if (!(/^[A-Z0-9]{3,4}$/.test(k) || isCode(k)) || typeof A?.chartUrl !== 'function') return '';
  const key = [k, S.dataEpoch || 0, S.chStamp || 0, S.ctx?.lang?.() || ''].join('|');
  if (S.adCharts?.key !== key) {
    const me = S;
    S.adCharts = {
      key,
      data: null,
      done,
      t0: performance.now() // le début de l'attente bornée (WAIT_MS)
    };
    foldData(A, 'ad', k, NONE, localOf(A)).then(data => { // l'état du poste demandé avec le reste (SOG-0945)
      if (S !== me || S.adCharts?.key !== key) return;
      S.adCharts = {
        ...S.adCharts, // le début de l'attente gardé : la ligne de couverture s'attend encore dans la même borne
        key,
        data,
        done
      };
      if (waiting(data)) watchIndex(k, done, data.sig); // en attente : l'index est relu, la section suit sans rechargement
      done();
    }).catch(e => {
      // une fiche qui perd sa section ne se tait pas (le relais, 14 déc. : un catch vide a caché une table de textes amputée) : l'exception va à la console
      console.error('Maps: the « Cartes » section of the aerodrome card could not be read', e);
      // la section ne viendra pas : le corps n'attend plus
      if (S === me && S.adCharts?.key === key) {
        S.adCharts.failed = true;
        done();
      }
    });
  }
  S.adCharts.done = done;
  const d = S.adCharts.data;
  win = Number.isFinite(S.adCharts.t0) ? Math.max(0, S.adCharts.t0 + WAIT_MS - performance.now()) : 0;
  held = !d && !S.adCharts.failed;
  if (!d) return '';
  if (!d.unread && !d.reading && !termRows(d).length) return '';
  return `<section class="mp-fl-grp mp-ad-charts" data-ad-charts><h3 class="mp-fl-h">${esc(tt(TX.adCharts))}</h3>${termBody('ad', d)}</section>`;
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
      if (e.target.closest('[data-ad-charts]') && retryTap(e, redraw)) return; // « Réessayer » sur la ligne d'une carte (lecture échouée)
      if (e.target.closest('[data-ad-charts]') && dataTap(e)) return; // « Données » sous le niveau Complet : la mise à jour sur place
      if (e.target.closest('[data-ad-charts], [data-circuit-open]') && openTap(e, redraw))
        return; // SOG-0903 : le titre d'une carte : le lanceur la garde et l'onglet s'ouvre sur sa copie ; « Consultez la VAC » de la ligne du tour de piste, le même geste (LFRN)
      const b = e.target.closest('[data-ad-charts] [data-lay]');
      if (b) layTap(b.dataset.lay, adChartRows(), redraw);
    };
  el.addEventListener('click', click);
  return () => el.removeEventListener('click', click);
}
