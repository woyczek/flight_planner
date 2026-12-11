// V3 data — la ligne « Zones VATSIM » du panneau de la base (SOG-0914, les mots de l'ergonome du 11 déc. 2026) : « Construire » lit aussi les limites FIR / UIR du VATSpy Data Project (VATSIM, CC BY-SA 4.0)
// par le verbe base/vatspy du lanceur (au plus une lecture par heure, jamais en arrière-plan), sans bouton de plus ; le résultat tient en UNE ligne — « Zones VATSIM : lues (commit 1a2b3c4, le 11/12/2026). » —
// suivie de la mention de la source (le dépôt, la licence, avec leurs liens). Le commit et la date viennent de la mention PUBLIÉE (AeroDB.vatsimFirs('notice'), le NOTICE.json de sia/base/vatsim/) : la ligne se redit
// donc à l'ouverture et sur tout poste, lanceur ou non. Un échec se dit en une phrase (notification d'avertissement et la ligne), les zones déjà lues sont gardées. Les adresses des liens sont des
// constantes d'ici, jamais celles d'un fichier.
//
// API : vatsimLineHtml() (la ligne, ou sa place cachée), readVatsimNotice(force) (relit la mention puis redessine), readVatsimAfterBuild(me) (le geste, à la fin d'une construction réussie).
import * as M from './model.js';
import {
  TX
} from './texts.js';
import {
  esc,
  lang,
  ROUTE,
  S,
  serial,
  tt
} from './state.js';

/** Les adresses montrées sont CELLES DU CATALOGUE des sources (l'entrée `vatsim` : `url`, `licUrl`), en https seulement ; sans catalogue, la mention reste sans lien. */
const httpsOnly = u => {
  try {
    return typeof u === 'string' && u.length <= 200 && new URL(u).protocol === 'https:' ? u : null;
  } catch {
    return null;
  }
};
/** Le lanceur connaît-il ce verbe ? (regen/verbs, lu au montage) */
const knows = v => Array.isArray(S.known) && S.known.includes(v);
/** L'état de la ligne de l'écran monté : `notice` (la mention publiée ou null), `asked`, `running`, `fail` (la raison du dernier échec sous nos yeux, ou null). */
const V = () => S.vatsim ||= {
  notice: null,
  asked: false,
  running: false,
  fail: null,
  failAt: null,
  links: null
};
/** La raison courte d'un échec du verbe (ou d'un refus du lanceur) en l'un des cinq mots de TX.vatsim.why. */
export function whyKey(reason) {
  if (reason === 'rate') return 'rate';
  if (reason === 'busy') return 'busy';
  if (reason === 'write') return 'write';
  if (reason === 'network' || reason === 'timeout' || /^http-/.test(String(reason))) return 'net';
  return 'refused';
}
/** Relit la mention publiée (une fois par ouverture ; `force` : après une lecture réussie), puis redessine la ligne. Ne lève jamais. */
export async function readVatsimNotice(force = false) {
  const me = S,
    v = V();
  if ((v.asked && !force) || typeof S.ctx.aerodb?.vatsimFirs !== 'function') return;
  v.asked = true;
  let n = null;
  try {
    n = await S.ctx.aerodb.vatsimFirs('notice');
    if (!v.links) {
      const e = (await S.ctx.aerodb.sources())?.byId?.('vatsim');
      v.links = e ? {
        repo: httpsOnly(e.url),
        licence: httpsOnly(e.licUrl)
      } : null;
    }
  } catch {
    n = n || null;
  }
  if (S !== me) return;
  // la mention vient d'un fichier du dépôt des données : revalidée ici aussi (le SHA, la date), jamais écrite telle quelle
  v.notice = n && typeof n === 'object' && typeof n.commit === 'string' && /^[0-9a-f]{40}$/.test(n.commit) && n.licence ===
    'CC BY-SA 4.0' && typeof n.readAt ===
    'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(n.readAt) ? n : null;
  renderVatsim();
}
/** Redessine la ligne en place, seulement si son texte change. */
function renderVatsim() {
  const el = S.body?.querySelector('[data-vatsim-line]');
  if (!el) return;
  const t = document.createElement('template');
  t.innerHTML = vatsimLineHtml(false);
  const fresh = t.content.firstElementChild;
  if (fresh && fresh.outerHTML !== el.outerHTML) el.replaceWith(fresh);
}
/** La ligne, ou sa place cachée (remplie quand la mention est lue) : l'état, puis la source avec ses deux liens. `ask` : la première fois, la mention est demandée. */
export function vatsimLineHtml(ask = true) {
  const v = V();
  if (ask && !v.asked) queueMicrotask(() => readVatsimNotice());
  const n = v.notice,
    date = n ? M.dateText(n.readAt, lang()) : '',
    c = n ? n.commit.slice(0, 7) : '';
  let text = '',
    tone = 'f-muted';
  if (v.running) text = tt(TX.vatsim.running);
  else if (v.fail && n) text = tt(TX.vatsim.keptFail, {
    d: date,
    c,
    f: M.dateText(v.failAt, lang()),
    m: tt(TX.vatsim.why[v.fail])
  });
  else if (v.fail) {
    text = tt(TX.vatsim.fail, {
      m: tt(TX.vatsim.why[v.fail])
    });
    tone = 'f-warn';
  } else if (n) text = tt(TX.vatsim.read, {
    c,
    d: date
  });
  else if (knows('base/vatspy')) text = tt(TX.vatsim.none);
  if (!text) return '<div data-vatsim-line hidden></div>';
  const L = v.links || {},
    link = (u, label) => u ? `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>` : esc(label),
    credit = n ? ` <span data-vatsim-source>${esc(tt(TX.vatsim.source))} ${link(L.repo, 'VATSpy Data Project (VATSIM)')}, ${esc(tt(TX.vatsim.licence))} ${link(L.licence, 'CC BY-SA 4.0')}.</span>` : '';
  return `<div class="d-vatsim" data-vatsim-line><p class="${tone}" data-vatsim-text${tone === 'f-warn' ? ' data-tone="warn"' : ''}>${esc(text)}${credit}</p></div>`;
}
/** À la fin d'une construction RÉUSSIE de la base : le verbe base/vatspy, sans bouton ni marche de plus (la file de l'écran, un travail à la fois). « recent » et « unchanged » ne disent rien de
 *  plus : la ligne dit déjà la lecture publiée. Un échec : une notification d'avertissement, la ligne, les zones déjà lues gardées. Ne lève jamais. */
export async function readVatsimAfterBuild(me) {
  const v = V();
  if (S !== me || !S.ctx.launcher || !knows('base/vatspy') || v.running) return;
  v.running = true;
  v.fail = null;
  renderVatsim();
  let r = null;
  try {
    r = await serial(() => S.ctx.launcher.job(ROUTE, {
      set: 'base',
      verb: 'vatspy',
      args: {}
    }, {}));
  } catch {
    r = null;
  }
  if (S !== me) return;
  v.running = false;
  const out = r?.state === 'done' && r.result !== null && typeof r.result === 'object' ? r.result : null;
  if (out?.ok === true) {
    if (out.reason === 'read') await readVatsimNotice(true);
    return renderVatsim();
  }
  const refused = r && r.ok === false ? M.refusal(r).key :
    null; // un départ refusé par le lanceur : occupé / trop tôt → « occupé », hors ligne → « ne répond pas »
  v.fail = out ? whyKey(out.reason) : refused === 'busy' || refused === 'updating' || refused === 'tooSoon' ? 'busy' : refused &&
    refused !== 'offline' ? 'refused' : 'net';
  renderVatsim();
  v.failAt = new Date().toISOString().slice(0, 19) + 'Z';
  renderVatsim();
  if (!v.notice) S.ctx.notify(tt(TX.vatsim
    .fail, { // l'avertissement ne part QUE sans zone lue : avec des zones gardées, la ligne le dit (pas d'alerte à chaque construction hors ligne)
      m: tt(TX.vatsim.why[v.fail])
    }), 'warn');
}
