// V3 cpco — « Coordination », le module de l'application Compagnie qui reprend en V3 l'affectation des missions du Centre de la V2
// (SOG-0099, SOG-0826). Lot L1 : une vue, « Mes disponibilités » (#cpco?view=dispos, la vue par défaut tant qu'il n'y en a pas d'autre) —
// le pilote déclare SES disponibilités de la semaine (dispos_view.js ; le calcul pur dans dispos.js). Les lots suivants ajouteront la
// « Semaine » du centre (le planning), puis l'affectation depuis cette semaine.
import {
  meta
} from './meta.js'; // SOG-0728 : la meta du module (littéraux, sans import), lue par le cadre sans ouvrir ce fichier
import {
  createDisposView
} from './dispos_view.js';

export {
  meta
};

/** Les vues du module (?view=) ; la première est celle par défaut. */
const VIEWS = {
  dispos: createDisposView
};

let view = null;

/** Monte la vue demandée par l'adresse (une vue inconnue : la vue par défaut) ; un démontage pendant la lecture arrête tout. */
export async function mount(el, ctx) {
  const q = ctx.query?.view,
    make = typeof q === 'string' && Object.hasOwn(VIEWS, q) ? VIEWS[q] : VIEWS.dispos, // une clé propre : jamais « constructor »
    mine = make(el, ctx, {
      title: meta.title
    });
  view = mine;
  await mine.start();
}

/** Arrête la vue montée (observateurs, écouteurs) ; le cadre vide el. */
export function unmount() {
  view?.stop();
  view = null;
}
