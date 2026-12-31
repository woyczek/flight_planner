// V3 data — la ligne « Paquet eAIP du SIA » du panneau Procédures (les mots de l'ergonome, 31 déc. 2026 ; l'accord écrit de BUGS pour ce fichier). Le SIA ne donne son paquet (les cartes AD 2 et l'atlas des VAC, un zip de plus
// de 250 Mo) que par un panier, avec une licence à accepter : la suite ne le télécharge pas, elle dit ce qui est sur ce poste et prend ce que le pilote y a déposé. La ligne dit UN état parmi quatre (jamais deux) :
// pas encore sur ce poste (le lien de la page de l'éditeur), trouvé dans Téléchargements (cycle en cours, ou d'un cycle passé), cartes prises. L'état est lu par base/charts { action: 'package' } (lecture seule : un zip n'est
// ouvert que pour lister ses noms, rien n'est copié, aucun chemin dans la réponse) ; « Prendre le fichier téléchargé » est la lecture des cartes du poste (base/charts-build), qui copie d'abord les cartes du paquet puis lit :
// SEULE, ni proc/fetch ni réseau. Les voies (ways.js, source `eaip_fr_package`) : la page de l'éditeur (adresse fixée ici, nouvel onglet) et le fichier de Téléchargements ; « Choisir le fichier… » n'a pas de lecteur (not-built).
//
// API : siaPackageHtml() (la ligne, ou rien).
import * as M from './model.js';
import {
  plain
} from '../../frame/lib/untrusted.js'; // SOG-0468 (c) : « un objet simple », défini une fois par le cadre
import {
  busyNow,
  esc,
  frozen,
  ROUTE,
  S,
  serial,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  TXS
} from './sia_package_texts.js';
import {
  chap
} from './chapters.js';
import {
  greyReasonHtml
} from './busy.js';
import {
  waysFor,
  waysParts
} from './ways.js';
import {
  waysWords
} from './ways_line.js';
import {
  startCharts
} from './charts.js';

/** La page du SIA où le paquet se commande (fixée par le code : jamais une adresse du lanceur ; la suite n'y envoie rien, c'est un lien). */
const SIA_URL = 'https://www.sia.aviation-civile.gouv.fr/produits-numeriques-en-libre-disposition/eaip.html';
const DAY = /^\d{4}-\d{2}-\d{2}$/;
const BUILD = `${M.CHARTS.set}/${M.CHARTS.verb}`;
/** L'état lu de l'écran monté : `state` (la réponse revalidée, ou null), `asked` (la lecture est demandée), `taking` (le geste tourne). */
const P = () => S.sia ||= {
  state: null,
  asked: false,
  taking: false
};

/** La réponse de { action: 'package' } revalidée : { found, cycle, past, taken, older, heldCycle } ou null ; chaque champ est de sa forme (un jour, ou rien ; `older` un booléen, `heldCycle` un jour, tous deux absents d'un lanceur d'avant : faux, rien), sinon toute la réponse est refusée. */
export function packageOf(res) {
  const r = plain(res);
  if (!r || r.ok !== true || typeof r.found !== 'boolean' || typeof r.past !== 'boolean') return null;
  const day = v => v === null ? null : typeof v === 'string' && DAY.test(v) ? v : undefined;
  const cycle = day(r.cycle),
    taken = day(r.taken),
    held = day(r.heldCycle ?? null),
    older = r.older ?? false;
  return cycle === undefined || taken === undefined || held === undefined || typeof older !== 'boolean' || r.found !== (cycle !== null) ?
    null : {
      found: r.found,
      cycle,
      past: r.past,
      taken,
      older: older && r.found && held !== null,
      heldCycle: held
    };
}

/** Le mot de l'état et le cycle qu'il dit : « prises » quand la dernière copie complète est celle du paquet trouvé (ou que plus aucun paquet n'est là : les cartes restent) ; sinon le paquet qui attend (« plus ancien » quand le poste tient des cartes d'un cycle plus récent : le mot est
 *  alors suivi de ce cycle, `[mot, cycle du paquet, cycle des cartes]` ; le geste reste libre), ou « pas encore ». */
export function stateOf(st) {
  if (!st) return null;
  if (st.taken && (!st.found || st.cycle <= st.taken)) return ['taken', st.taken];
  if (st.found && st.older && st.heldCycle) return ['older', st.cycle, st.heldCycle];
  return st.found ? [st.past ? 'past' : 'found', st.cycle] : ['none', null];
}

const knows = v => Array.isArray(S.known) && S.known.includes(v);
const cycleWord = iso => iso && S.airac ? M.cycleName(S.airac, iso) : iso || '';
/** Pourquoi « Prendre le fichier téléchargé » est gris, en un mot du lanceur ; '' quand il est libre. Rien n'est trouvé : la phrase de l'état le dit, le bouton reste éteint sans autre texte. */
const greyWhy = () => !S.ctx.launcher ? 'no-launcher' : busyNow() || P().taking ? 'busy' : !knows(BUILD) ? 'unknown-verb' : '';

function lineBlock(ask) {
  if (!knows('base/charts')) return '';
  if (ask && !P().asked) queueMicrotask(() => readPackage());
  const s = stateOf(P().state);
  if (!s) return '<div data-sia-package hidden></div>';
  const [kind, cycle, held] = s,
  off = kind === 'none',
    why = greyWhy(),
    body = waysParts('eaip_fr_package', waysFor('eaip_fr_package', null), {
      esc,
      words: waysWords(),
      pageUrl: SIA_URL,
      gestures: {
        folder: {
          label: tt(TX.pickup),
          attrs: 'data-sia-act="take"',
          cls: 'f-btn primary',
          off: off || !!why,
          why: why ? `<span class="f-muted" data-sia-why="${why}">${greyReasonHtml(why)}</span>` : ''
        }
      }
    }).body;
  return `<div class="d-charts" data-sia-package data-sia-state="${kind}"><p data-sia-text>${esc(tt(TXS[kind], {
    cycle: cycleWord(cycle),
    held: cycleWord(held)
  }))}</p>${body}</div>`;
}

/** La ligne du paquet eAIP du SIA, sous « Cartes du poste » (même niveau de chapitre : local, interruptible) ; '' sans lanceur qui sache lire les cartes. */
export const siaPackageHtml = (ask = true) => {
  wire();
  return chap('charts-line', lineBlock(ask));
};

/** Le poste vient de se libérer (renderBuild, à la fin de chaque travail) : relit l'état que le premier dessin n'a pas pu demander parce qu'un travail tournait. Sans demande en attente, rien. */
export function siaPackageIdle() {
  if (S?.sia?.late && !busyNow()) readPackage();
}

/** Redessine la ligne en place, seulement si elle change. */
function render() {
  const el = S.body?.querySelector('[data-sia-package]'),
    t = document.createElement('template');
  t.innerHTML = siaPackageHtml(false);
  const fresh = t.content.firstElementChild;
  if (!el) return;
  if (!fresh) return el.remove();
  if (fresh.outerHTML !== el.outerHTML) el.replaceWith(fresh);
}

/** Lit l'état du paquet (une fois par montage ; `force` : après un geste). Un poste occupé, un lanceur qui ne répond pas : rien n'est dit (jamais « pas encore sur ce poste » sans l'avoir lu). Ne lève jamais. */
async function readPackage(force = false) {
  const me = S;
  if (!S.ctx.launcher || (P().asked && !force)) return;
  if (busyNow() && !P().taking) {
    P().late =
      true; // un poste occupé : la lecture est redemandée dès qu'il se libère (siaPackageIdle, appelée par renderBuild), jamais perdue
    return;
  }
  P().late = false;
  P().asked = true;
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'charts',
      args: {
        action: 'package'
      }
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    }));
  } catch {
    final = null; // jamais le texte de l'erreur
  }
  if (S !== me) return;
  const st = final?.state === 'done' ? packageOf(final.result) : null;
  if (!st) P().asked = false; // rien de lisible : redemandé au prochain dessin
  else P().state = st;
  render();
}

/** « Prendre le fichier téléchargé » : la lecture des cartes du poste (base/charts-build) prend d'abord les cartes du paquet, puis lit ; seule. La fin relit l'état ; si rien n'a été pris, la phrase le dit. */
async function take() {
  const me = S,
    p = P();
  if (!p.state?.found || greyWhy() || frozen()) return;
  p.taking = true;
  render();
  try {
    await startCharts();
  } finally {
    if (S === me) {
      p.taking = false;
      await readPackage(true);
    }
  }
  if (S !== me) return;
  const got = stateOf(P().state);
  if (got && got[0] !== 'taken' && !busyNow()) S.ctx.notify(tt(TXS.nothing), 'err');
}

let wired = false;
/** Le clic du bouton, une seule écoute pour toute la vie de la page (délégation : le bouton est redessiné à chaque état) ; l'écoute ne répond que dans l'écran monté. */
function wire() {
  if (wired || typeof document === 'undefined') return;
  wired = true;
  document.addEventListener('click', e => {
    const b = e.target instanceof Element ? e.target.closest('[data-sia-act="take"]') : null;
    if (b && S.body?.contains(b) && !b.disabled) take();
  });
}
