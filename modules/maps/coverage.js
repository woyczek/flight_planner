// V3 maps — couche « Couverture » (V3_SPECIFICATION § 10.22 ; modules/maps/SPEC.md § 6.7 et § 10) : ce que l'appareil sait donner
// des procédures de chaque terrain, vert (détenues), orange (lues en partie, ou lisibles à la demande) ou rouge (rien), lu par aerodb.coverage(icao).
// Ce fichier : les demandes (seuls les terrains visibles, regroupées par image, gardées dans l'état de la Carte), la ligne de la légende et la ligne de la carte du terrain. Le dessin de la couleur est dans render.js
// (coverPins) ; sans aerodb.coverage la couche n'est pas proposée et rien d'autre ne change.

import {
  isCode
} from '../../frame/lib/adnames.js';
import {
  S,
  esc,
  tt,
  onMission
} from './state.js';
import {
  TX
} from './texts.js';
import {
  schedule
} from './draw.js';
import {
  layersNow,
  fillLayers
} from './layers.js';
import {
  legendSync
} from './sheet_view.js';
import {
  refreshAdCard
} from './vfr.js';
import * as PRD from '../fuel/proc_read.js'; // SOG-0948 : la lecture à la demande, le bloc de Carburant

const NBSP = '\u00a0'; // l'espace insécable qui tient « · » au mot d'avant (SOG-1002)
/** SOG-1002 : un nombre ne se sépare jamais de son mot (« 1 fiche à vérifier », « SID 4 ») au passage à la ligne. */
const glue = t => String(t).replace(/(\d) /g,
  `$1${NBSP}`); // « 1 fiche », « 2 pages » ne se coupent pas après le nombre ; « SID 1 » garde son espace
/** Niveaux, du meilleur au pire, et le jeton du design qui porte leur couleur (vert, orange, rouge de la charte). */
const LEVELS = ['green', 'orange', 'red'],
  TOKEN = {
    green: 'ok',
    orange: 'warn',
    red: 'err'
  },
  up = s => String(s ?? '').trim().toUpperCase();
/** Couleur d'un niveau pour une feuille de style (pastille de la légende, de la carte du terrain). */
export const covColor = level => `var(--sog-${TOKEN[level]})`;

/** État de la couche pour ce montage : cache par OACI (undefined : demandé, réponse attendue), demandes de l'image en cours,
 *  génération (une réponse d'avant un « change » est jetée), case touchée par l'utilisateur, dernier état montré, textes des
 *  raisons (AeroCatalogue.COVERAGE : undefined en lecture, null absents). */
const C = () => S.cov ||= {
  cache: new Map(),
  want: new Set(),
  gen: 0,
  shown: false,
  texts: undefined,
  textsP: null
};

/** Vrai si aerodb sait dire la couverture : sinon la couche n'est pas proposée. */
export const covAvail = () => !!S && typeof S.ctx.aerodb?.coverage === 'function';

/** Réponse d'aerodb pour un terrain : l'objet gardé, null (code mal formé ou lecture en échec), undefined tant qu'elle n'est
 *  pas là ; un terrain inconnu est demandé (au prochain covFlush) une seule fois. */
function entry(icao) {
  const c = C(),
    k = up(icao);
  if (!isCode(k)) return null; // un code de terrain, celui d'une hélistation du SIA compris (SOG-0465)
  if (!c.cache.has(k)) {
    c.cache.set(k, undefined);
    c.want.add(k);
  }
  return c.cache.get(k);
}
/** maps.20, alpha 7 : la réponse de couverture d'un terrain (niveau, raison, comptes), lue par la ligne de procédures de la fiche (procs.js sideText) ; null sans couche ou
 *  sans réponse encore (demandée : la fiche est refaite à son arrivée, covFlush). */
export const covOf = icao => covAvail() ? entry(icao) || null : null;
/** La ligne de couverture d'un terrain attend encore sa réponse (SOG-0945 : la fiche l'attend avec sa section, au plus 1 s). */
// sans réponse encore, ou redemandée (une base changée garde l'ancienne réponse en place jusqu'à la nouvelle, covClear) : demandée ou en route
export const covWaiting = icao => {
  const c = S?.cov,
    k = up(icao);
  return !!c && covAvail() && isCode(k) && (c.cache.has(k) && c.cache.get(k) === undefined || c.want.has(k) || !!c.flying?.has(k));
};
/** Niveau d'un terrain ('green' | 'orange' | 'red'), ou rien tant que la réponse n'est pas là. */
export function covLevel(icao) {
  const e = entry(icao);
  return LEVELS.includes(e?.level) ? e.level : undefined;
}
/** Les demandes de l'image en cours partent ensemble ; la carte, la case et la carte du terrain sont refaites une fois, à
 *  l'arrivée du lot. */
export function covFlush() {
  const c = S?.cov;
  if (!c?.want.size || !covAvail()) return;
  const list = [...c.want],
    gen = c.gen,
    A = S.ctx.aerodb;
  c.want.clear();
  c.flying ||= new Set(); // les terrains dont la réponse est en route (covWaiting)
  list.forEach(k => c.flying.add(k));
  Promise.all(list.map(k => Promise.resolve().then(() => A.coverage(k)).catch(() => null))).then(rows => {
    list.forEach(k => c.flying.delete(k));
    if (!S || S.cov !== c || c.gen !== gen) return;
    list.forEach((k, i) => c.cache.set(k, rows[i] || null));
    if (c.touch && list.includes(c.touch)) covTouchRead(c.touch); // B2 (b) : le terrain touché attendait sa réponse
    schedule();
    refreshAdCard();
  });
}
/** SOG-0948 : le geste « Lire les procédures de {icao} » de la fiche d'un terrain (délégué : la fiche est refaite) ; rend la fonction d'arrêt. La lecture
 *  est celle de Carburant (une seule à la fois sur l'appareil) ; la fiche redessine son bouton occupé au départ, et se redessine à la fin. */
export function covEvents() {
  const el = S.dbodyEl,
    click = e => {
      // « non lues » de la ligne des procédures (procs.js) : le geste « Lire » de la même fiche est amené à la vue, et le focus sur son bouton
      if (S?.dpanel === 'ad' && e.target.closest?.('[data-ad-goread]')) {
        e.preventDefault();
        const to = el.querySelector('[data-ad-read]');
        to?.scrollIntoView({
          block: 'nearest',
          behavior: 'smooth'
        });
        to?.querySelector('button')?.focus({
          preventScroll: true
        });
        return;
      }
      const b = S?.dpanel === 'ad' && e.target.closest?.('[data-ad-read] [data-do="procfetch"]');
      if (!b || b.disabled) return;
      e.preventDefault();
      const ctx = S.ctx;
      void PRD.readProcedures(ctx, b.dataset.icao, {
        started: refreshAdCard
      }).then(() => refreshAdCard());
    };
  el.addEventListener('click', click);
  return () => el.removeEventListener('click', click);
}
/** B2 (b) (l'ergonome, 23 déc. 2026 : « un geste au lieu de trois » ; l'utilisateur, 20 déc. : « Oui, ainsi que ses procédures », 23 déc. : « doit-il télécharger
 *  tout de suite sa VAC et son sol ? oui. ») : le TOUCHER d'un terrain lisible à la demande (le même critère que l'offre de la fiche, covCard) lit ses procédures
 *  tout de suite, pour un terrain DU VOL (départ, arrivée, dégagement : décision 46 du 23 déc., « procédures au clic pour un terrain hors du vol, ou sur un
 *  geste (recommandé : geste) » — hors du vol, le bouton de la fiche reste le geste, en attendant son mot) — le geste de Carburant (PRD.readProcedures : une lecture à la fois sur l'appareil, ses mots, ses refus), sans « Lire les procédures » à presser ;
 *  son sol suit comme après le bouton (AeroDB, readGroundAfter) et sa fin redessine la fiche (AeroDB annonce { procedures } : pistes relues, ligne VAC). Une fois par terrain et par montage ; rien pour un terrain détenu ou
 *  sans voie de lecture, rien sans lanceur sur CE poste (un appareil relié, hors ligne : la fiche garde la phrase de Carburant). Sans réponse de couverture
 *  encore, le terrain attend la sienne (covFlush). */
export function covTouchRead(icao) {
  const k = up(icao);
  if (!covAvail() || !isCode(k)) return;
  const c = C(),
    e = entry(k);
  c.touch = e === undefined ? k : null; // la réponse est en route : covFlush rappelle
  const fr = S.route?.flight?.route || {};
  if (!e || (c.read ||= new Set()).has(k) || ![fr.dep, fr.arr, fr.altn].some(v => up(v) === k)) return;
  if (e.level !== 'orange' || !Object.hasOwn(TX.covOnDemand, e.reason) || PRD.launcherState(S.ctx) !== 'ok' || navigator.onLine === false)
    return;
  // une lecture court déjà (une à la fois sur l'appareil) : rien, pas même « une lecture est en cours » pour un geste que le pilote n'a pas fait —
  // le prochain toucher redemandera ; un terrain refusé par le site n'est jamais relu de lui-même (décision 43 : la fiche dit le refus)
  if (PRD.procReading() || PRD.wasRefused(k)) return;
  c.read.add(k);
  const ctx = S.ctx;
  void PRD.readProcedures(ctx, k, {
    started: refreshAdCard
  }).then(() => S?.ctx === ctx && refreshAdCard());
}
/** Base d'aerodb changée (what.coverage ou what.refreshed) : tout ce qui était connu est redemandé au prochain dessin, en un lot ;
 *  les anciennes réponses restent en place jusqu'à l'arrivée des nouvelles (la couche ne clignote pas), celles d'un lot parti
 *  avant le changement sont jetées. */
export function covClear() {
  const c = S?.cov;
  if (!c) return;
  c.gen++;
  for (const k of c.cache.keys()) c.want.add(k);
}

/** La couche est-elle montrée : sa case seulement (ou le choix de la compagnie ; plus d'allumage automatique, § 10.29 h). Jamais
 *  sans aerodb.coverage, ni sur une carte de mission. */
export function covShown() {
  if (!covAvail() || onMission()) return false;
  return !!layersNow().cov;
}
/** Avant un dessin : la couche est-elle montrée ? Si son état a changé (allumage ou extinction automatique), la case des Couches
 *  et la légende le disent. Rend la fonction qui donne le niveau d'un terrain (render.js : cov), ou null. */
export function covSync() {
  const on = covShown(),
    c = C();
  if (c.shown !== on) {
    c.shown = on;
    fillLayers();
    legendSync();
  }
  return on ? covLevel : null;
}

// ---------------------------------------------------------------- légende et carte du terrain
/** Lignes de la légende de la couche, une par niveau, seulement quand elle est montrée ; sw(forme, couleur) : le symbole. */
export const covRows = sw => covShown() ? LEVELS.map(l => [sw('pin', covColor(l)), esc(tt(TX.lgCov[l]))]) : [];

/** Textes des raisons du catalogue du cadre (AeroCatalogue.COVERAGE[raison] = [fr, en, de, es]) : undefined tant qu'il se charge
 *  (la carte du terrain est refaite à son arrivée), null s'il ne les donne pas. */
function covTexts() {
  const c = C();
  if (c.texts !== undefined) return c.texts;
  const A = S.ctx.aerodb;
  if (typeof A?.sources !== 'function') return c.texts = null;
  c.textsP ||= Promise.resolve().then(() => A.sources()).then(src => {
    if (!S || S.cov !== c) return;
    c.texts = src?.COVERAGE || null;
    refreshAdCard();
  }, () => {
    if (S?.cov === c) c.texts = null;
  });
  return undefined;
}
/** Ligne de la carte du terrain épinglé : une pastille de la couleur du niveau, le niveau, la raison (catalogue du cadre), « périmé »
 *  et, pour un terrain dont on détient les procédures, SID · STAR · APP ; lu en partie (raison `partial`, orange), le niveau
 *  « détenues en partie » (« détenues » quand aucune page ne manque), les pages non lues et les fiches à vérifier, puis SID · STAR · APP (une sorte à zéro se tait). '' sans aerodb.coverage ou tant que la réponse n'est pas
 *  là (la carte est refaite à son arrivée). */
export function covCard(icao) {
  if (!covAvail()) return '';
  const e = entry(icao);
  covFlush();
  if (!e || !LEVELS.includes(e.level)) return '';
  const T = covTexts(),
    parts = [];
  // lisible à la demande (sia, ead) : la source rejoint le niveau, une seule ligne (covOnDemand) ; sans le catalogue du cadre, le niveau seul, comme avant
  const ask = e.level === 'orange' && T?.[e.reason] && TX.covOnDemand[e.reason];
  // the reason `held` says what the green level already says (« Procédures : détenues · Procédures détenues », LFRN, the ergonomist, 20 Dec 2026: a twin
  // refused): the level alone says it
  // SOG-1002 (LFTH, the ergonomist, 31 Dec 2026: « informations contradictoires »): the fixed sentence of `partial` (« pages non lues ou procédures à vérifier »)
  // said what the counts after it say, and a missing page that was not missing: never on the card
  if (T?.[e.reason] && !ask && e.reason !== 'held' && e.reason !== 'partial') parts.push(tt(T[e.reason]));
  if (e.outdated) parts.push(tt(TX.procStale)); // le mot, jamais « ⌛ » (SOG-0602)
  // lu en partie (V3 § 10.26) : ce qui manque, puis les procédures détenues comme pour un terrain vert
  const part = e.reason === 'partial' ? e.partial || {} : null;
  if (part) {
    for (const [n, row] of [
        [+part.pages || 0, TX.covPages],
        [+part.doubt || 0, TX.covDoubt]
      ])
      if (n > 0) parts.push(tt(n === 1 ? row.one : row.many, {
        n
      }));
  }
  // a kind with none held is silent (SOG-1002: « STAR 0 » is no information); none at all, no counts
  const counts = (e.level === 'green' || part) && e.counts ? ['SID', 'STAR', 'APP'].map(k => [k, Math.max(0, Math.round(+e.counts[k] ||
      0))])
    .filter(([, n]) => n > 0).map(([k, n]) => tt(TX.covCount, {
      k,
      n
    })).join(' · ') : '';
  if (counts) parts.push(counts);
  // no page missing (only records to check): the procedures are held, « détenues » — « en partie » would say a page that is not missing (SOG-1002)
  const lv = tt(part ? +part.pages > 0 ? TX.covLevel.partial : TX.covLevel.green : ask || TX.covLevel[e.level]);
  // SOG-1002 (the ergonomist, 31 Dec 2026: a second line that began with an orphan « · »): the line flows as text, each « · » held to the word before it
  const html = `<p class="mp-ad-cov" data-level="${e.level}"${part ? ' data-reason="partial"' : ''}${e.outdated ? ` title="${esc(tt(TX.procOutdated))}"` : ''}><i class="mp-cov-dot" style="background:${covColor(e.level)}"></i><span class="mp-cov-lv">${esc(lv)}</span>${parts.map(p => `${NBSP}· ${esc(glue(p))}`).join('')}</p>`;
  // SOG-0948 (l'ergonome, 18 déc., SIG-54ea3c527d : « si on n'a aucun chemin pour les lire, on ne risque pas de le faire ») : un terrain lisible à la demande
  // offre la lecture sous sa ligne — le geste, les mots et les refus de Carburant (un seul bloc, modules/fuel/proc_read.js) ; à la fin, AeroDB annonce le
  // changement (on('change')) et la fiche se redessine : procédures, cartes, ligne VAC. L'offre tient à la RAISON (sia, ead), jamais au catalogue du cadre
  // (covTexts : une réponse à part, demandée après celle de la couverture) : elle vient avec la ligne, sinon elle pousserait la fiche (K1902, K2018)
  const readable = e.level === 'orange' && Object.hasOwn(TX.covOnDemand, e.reason);
  return html + (readable ? `<div class="mp-ad-read" data-ad-read>${PRD.readOfferHtml(S.ctx, up(icao), 'f-btn mp-ad-readbtn')}</div>` : '');
}
