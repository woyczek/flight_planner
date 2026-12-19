// V3 data — Maintenance › Cartes, volet « Planches » : les cartes gardées sur ce poste qu'aucun lecteur d'aujourd'hui n'a lues (l'ergonome, 19 déc. 2026).
// UNE vérité pour « cartes lues » : la file (chartQueue) ne montre que ce qui est lu ; ce qui est gardé sur le disque et pas lu vient de la MÊME liste que la ligne « Cartes du poste »
// de Données et que la fiche du terrain de la Carte, AeroDB.chartsLocal().unread, dite par frame/lib/kept_charts.js (l'état, la cause, le geste ; quatre langues). Une carte ouverte
// depuis la Carte est lue tout de suite : ce qui reste est un défaut dit avec sa cause, jamais un renvoi vers « Lire les cartes ».
//
// API : readKept(A) (async : { local, kept, pdf }, ne lève jamais), keptHtml(data, o) (le bloc ou '' ; la page entière quand la file est absente), retryKept(A) (le geste : AeroDB.chartsRetry).
import {
  keptList,
  keptCount,
  keptReadGesture
} from '../../frame/lib/kept_charts.js';
import {
  plural
} from '../../frame/lib/plural.js';
import {
  fill,
  num
} from './planches_model.js';

/** Lit l'état des cartes de ce poste : la réponse de chartsLocal() (jamais une exception), ses lignes `unread`, et, seulement s'il y a une cause de bibliothèque à dire, celle de pdfReady(). */
export async function readKept(A) {
  const local = await Promise.resolve().then(() => A?.chartsLocal?.()).catch(() => null),
    ok = local?.state === 'ok' ? local : null,
    kept = keptList(ok);
  let pdf = null;
  if (kept.items.some(i => i.why === 'no-library')) {
    const r = await Promise.resolve().then(() => A?.pdfReady?.()).catch(() => null);
    pdf = ['absent', 'old', 'new'].includes(r?.cause) ? r.cause : null;
  }
  return {
    local: ok,
    kept: pdf ? keptList(ok, {
      pdf
    }) : kept,
    pdf
  };
}

/** Le geste : relancer la lecture des cartes gardées (AeroDB.chartsRetry) ; `o` : { sha256, signal } pour UNE carte (elle attend sans limite que le lanceur soit libre, jusqu'au signal : { state: 'aborted' }) → { state } ('ok' | 'busy' | 'refused' | 'no-launcher' | 'paired' | 'unavailable') ; jamais une exception. */
export async function retryKept(A, o) {
  if (typeof A?.chartsRetry !== 'function') return {
    state: 'unavailable'
  };
  return Promise.resolve().then(() => A.chartsRetry(o)).catch(() => ({
    state: 'unavailable'
  }));
}

/** Le bloc des cartes gardées non lues, ou '' sans carte à dire.
 *  data : le retour de readKept ; o : { t, lang, TXP, esc, withMap, queue } — `queue` : la file existe (le compte dit « autres cartes »), sinon c'est la page entière (la file est absente). */
export function keptHtml(data, o) {
  const {
    t,
    lang,
    TXP,
    esc
  } = o,
  K = TXP.kept,
    kept = data?.kept,
    total = kept ? kept.items.length + kept.cut : 0,
    onDisk = Number.isInteger(data?.local?.onDisk) ? data.local.onDisk : 0,
    kindName = k => t(TXP.kinds[k] || TXP.kinds.OTHER),
    mapLink = `<a href="?app=pilot#maps" data-go-map>${esc(t(K.openMap))}</a>`;
  if (!total) {
    // la file est absente et rien n'est gardé non lu : soit le poste n'a aucune carte, soit la lecture des cartes tourne ; jamais « lancez Lire les cartes »
    if (o.queue) return '';
    if (data?.local?.reading === true) return `<p class="pl-state" role="status" data-kept-reading>${esc(t(TXP.absentReading))}</p>`;
    if (onDisk > 0) return `<p class="pl-state" role="status" data-kept-head>${esc(fill(t(plural(lang(), onDisk, [K.one, K.many])), {
      n: num(onDisk, lang(), 0)
    }))}</p>`;
    return `<p class="pl-state" role="status" data-kept-none>${esc(t(K.none))} ${mapLink}</p>`;
  }
  const head = o.queue ? plural(lang(), total, [K.moreOne, K.moreMany]) : plural(lang(), total, [K.one, K.many]),
    // chaque ligne dit son état, sans bouton : un geste posé sur UNE ligne qui relance TOUTES les cartes promettrait autre chose que ce qu'il fait
    lines = kept.items.map(i => {
      const s = esc(`${i.icao} · ${kindName(i.kind)}`);
      return `<li data-kept-line data-why="${esc(i.why)}" data-icao="${esc(i.icao)}"><span data-kept-text>${esc(t(i.state.line)).replace('{s}', s)}</span></li>`;
    }).join(''),
    // l'état du lanceur (la lecture des PDF) n'est pas celui d'une carte : sa cause se dit UNE fois, sous le geste
    lib = kept.items.find(i => i.state.cause)?.state.cause,
    // UN geste en tête de la liste, qui dit ce qu'il fait (une carte, ou plusieurs, à relancer) ; éteint quand rien n'est à relancer (toutes en cours, ou retenues par la bibliothèque), sa raison à côté
    todo = kept.items.filter(i => i.state.gesture).length,
    why = lib ? `<p class="pl-why" data-kept-lib>${esc(t(lib))}</p>` : todo ? '' : `<p class="pl-why" data-kept-why>${esc(t(TXP.absentReading))}</p>`;
  return `<section class="pl-kept" data-kept><p class="${o.queue ? 'pl-why' : 'pl-state'}" role="status" data-kept-head>${esc(fill(t(head), {
    n: num(total, lang(), 0)
  }))}</p><button type="button" class="f-btn" data-kept-do="read"${todo ? '' : ' disabled'}>${esc(t(keptReadGesture(Math.max(todo, 1), lang())))}</button>${why}<ul class="pl-kept-list">${lines}</ul>${kept.cut ? `<p class="pl-why" data-kept-cut>${esc(fill(t(K.cut), {
    n: num(kept.cut, lang(), 0)
  }))}</p>` : ''}</section>`;
}

/** Le compte que la page dit : celui de kept_charts.js, le même sur chaque écran. */
export const keptTotal = data => keptCount(data?.local);
