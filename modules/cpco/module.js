// V3 cpco — « Coordination », le module de l'application Compagnie qui reprend en V3 l'affectation des missions du Centre de la V2
// (SOG-0099, SOG-0826). Quatre vues, choisies par quatre onglets en tête du module (le bloc d'onglets du cadre, .f-tabs, celui d'Aéronefs :
// Flotte / Fiches) et par l'adresse :
//   · « Mes disponibilités » (#cpco?view=dispos, la vue par défaut, le premier onglet) — le pilote déclare SES disponibilités de la
//     semaine (lot L1, dispos_view.js ; le calcul pur dans dispos.js) ;
//   · « Semaine » (#cpco?view=week) — la semaine du centre : qui est disponible quand, ce qui est déjà affecté, en lecture seule (lot L2,
//     week_view.js ; le calcul pur dans week.js) ;
//   · « À affecter » (#cpco?view=todo) — les missions du registre auxquelles aucun pilote n'est affecté, les retirées d'abord ;
//     « Affecter… » ouvre le formulaire de Missions (E4, todo_view.js ; le calcul pur dans todo.js) ;
//   · « Journal » (#cpco?view=journal) — qui a affecté ou retiré quel pilote, sur quelle mission, quand, par quel poste, la plus récente
//     d'abord, en lecture seule (lot L5, journal_view.js ; le calcul pur dans journal.js).
import {
  meta
} from './meta.js'; // SOG-0728 : la meta du module (littéraux, sans import), lue par le cadre sans ouvrir ce fichier
import {
  createDisposView,
  TX as DTX
} from './dispos_view.js';
import {
  createWeekView,
  TX as WTX
} from './week_view.js';
import {
  createTodoView,
  TX as OTX
} from './todo_view.js';
import {
  createJournalView,
  TX as JTX
} from './journal_view.js';
import '../../frame/lib/esc.js'; // l'échappement HTML du cadre (FrameEsc), une seule définition

export {
  meta
};

/** Échappe un texte pour du HTML. */
const esc = globalThis.FrameEsc;

/** Les vues du module (?view=) ; « Mes disponibilités » est celle par défaut. */
const VIEWS = {
  dispos: createDisposView,
  week: createWeekView,
  todo: createTodoView,
  journal: createJournalView
};

/** Les onglets, dans l'ordre de l'écran : [vue, libellé]. */
const TABS = [
  ['dispos', DTX.heading],
  ['week', WTX.tab],
  ['todo', OTX.tab],
  ['journal', JTX.tab]
];

/** La coque du module : les onglets sous le titre de la vue. La vue dessine son h1 dans son propre bloc ; ce bloc s'efface de la mise en
 *  page (display: contents) pour que le h1 passe avant les onglets et le reste de la vue après. */
const SHELL = `
.cp-shell{display:flex;flex-direction:column}
.cp-body{display:contents}
.cp-body>h1{order:-1}
.cp-tabs>button{min-height:44px}
`;

let view = null;

/** Monte la vue demandée par l'adresse (une vue inconnue : la vue par défaut) sous ses onglets ; un démontage pendant la lecture arrête
 *  tout. Un onglet touché change l'adresse : le cadre remonte le module sur l'autre vue. */
export async function mount(el, ctx) {
  const q = ctx.query?.view,
    key = typeof q === 'string' && Object.hasOwn(VIEWS, q) ? q : 'dispos'; // une clé propre : jamais « constructor »
  el.innerHTML = `<style>${SHELL}</style><div class="cp-shell"><div class="f-tabs cp-tabs" role="group" aria-label="${esc(ctx.t(meta.title))}">${TABS.map(([k, tx]) => `<button type="button" data-tab="${k}" aria-pressed="${k === key}">${esc(ctx.t(tx))}</button>`).join('')}</div><div class="cp-body"></div></div>`;
  el.querySelector('.cp-tabs').addEventListener('click', e => {
    const b = e.target.closest('[data-tab]');
    if (b && b.dataset.tab !== key) location.hash = `#cpco?view=${b.dataset.tab}`;
  });
  const mine = VIEWS[key](el.querySelector('.cp-body'), ctx, {
    title: meta.title
  });
  view = mine;
  ctx.helpAnchor?.(`cpco-${key}`); // le « ? » du cadre ouvre le chapitre de l'aide au paragraphe de l'onglet affiché (help/<langue>.md)
  await mine.start();
}

/** Arrête la vue montée (observateurs, écouteurs) ; le cadre vide el. */
export function unmount() {
  view?.stop();
  view = null;
}
