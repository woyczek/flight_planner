// V3 data — le pli « Moteur de route » du groupe des procédures (31 déc. 2026, l'ergonome ; contrat amendé du module compilé) : en forme ARCHIVE, le module compilé du moteur de route n'est pas dans l'archive, c'est un complément par système que le pilote
// prend sur la page de la version, puis donne ici (« Prendre le fichier téléchargé » : le zip nommé dans Téléchargements ; « Choisir le fichier… » : le sélecteur du système). Le lanceur le juge AVANT de le poser (verbes `engine/plan` et `engine/take`, tools/regen/engine.py :
// système, version, empreinte, octets du module) ; le module ne sert qu'au prochain démarrage du lanceur. La page ne donne au lanceur que `{}` (l'état) ou `{ from }` (d'où prendre le fichier) ; ses réponses sont lues comme une entrée non fiable (états et refus d'une liste fermée, nom du
// fichier de forme fermée), jamais un texte de lui ni un chemin. Le pli n'est PAS dessiné quand le lanceur répond « rien à donner » : forme installée (le module est posé par l'installeur, l'état est dit dans Réglages › À propos, Diagnostic), système hors de la table, module compilé sur ce poste,
// version de la suite sans module pour ce système. Les gestes ne partent que d'un clic RÉEL (`isTrusted`). Dessin : la ligne des voies existante (ways_line.js, libellés existants) ; D et E (module posé, module chargé) : une ligne d'état seule, sans chevron. État : S.eng = { plan, open, working }.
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
  chap,
  pageLevel
} from './chapters.js';
import {
  chapterShown
} from './levels.js';
import {
  renderBuild
} from './panels.js';
import {
  TX
} from './texts.js';
import {
  TXE
} from './engine_texts.js';
import {
  waysHeader
} from './ways_line.js';

const PLAN = 'engine/plan';
const TAKE = 'engine/take';
const STATES = ['absent', 'unrecognised', 'placed', 'loaded'];
const REASONS = Object.keys(TXE.reason);
const NAME =
  /^route-core-[A-Za-z0-9._+-]{1,60}-(?:windows|linux|macos)-[a-z0-9_]{1,16}\.zip$/; // le nom attendu du complément : celui que le lanceur construit (jamais un nom de la page)
const MAX_BYTES = 4 *
  1048576; // un zip plus gros n'est pas envoyé : le plafond de la Ferme, le même que celui du dépôt (en-tête X-SOG-Source: route_core) et du lanceur
const PAGE =
  'https://github.com/woyczek/flight_planner/releases'; // la page de l'éditeur, où le complément est publié avec la version (https, nouvel onglet : le lien de la ligne des voies)
const eng = () => S.eng ||= {
  plan: null,
  open: false,
  working: false
};
/** Le lanceur connaît-il le verbe ? Sans lui (lanceur plus ancien, page sans lanceur) le pli n'est pas dessiné. */
const known = verb => !!S?.ctx?.launcher && Array.isArray(S.known) && S.known.includes(verb);
/** Ce que le lanceur répond à engine/plan, borné : { state, file } ; null quand rien n'est à donner (draw faux), ou sans réponse lisible. */
function planOf(r) {
  if (!r || typeof r !== 'object' || r.ok !== true || r.draw !== true) return null;
  const state = STATES.includes(r.state) ? r.state : '',
    file = typeof r.file === 'string' && NAME.test(r.file) ? r.file : '';
  return state && file ? {
    state,
    file
  } : null;
}
/** Le pli s'ouvre ou se ferme (module.js : FOLD_EFFECT, clé `ways:route_core`) : replié d'origine, l'ouverture à la main est gardée d'un dessin à l'autre. */
export function engineOpen(open) {
  if (S) eng().open = !!open;
}
/** L'état du pli, lu du lanceur (engine/plan : une lecture, rien n'est écrit ni chargé), à l'ouverture de la page et après une prise ; le pli est dessiné à la réponse. */
export async function engineRead() {
  const me = S;
  if (!known(PLAN)) return;
  let final = null;
  try {
    final = await me.ctx.launcher.job(ROUTE, {
      set: 'engine',
      verb: 'plan',
      args: {}
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    });
  } catch {
    final = null; // jamais le texte de l'erreur
  }
  if (S !== me) return;
  eng().plan = final && final.state === 'done' ? planOf(final.result) : null;
  renderBuild();
}
/** Le pli, sous la ligne Route : '' sans le verbe ou sans « rien à donner » ; absent / non reconnu : la phrase, le fichier attendu et les deux voies (le bord orange pour « non reconnu », aucun bord sinon : l'absence du module est l'état normal de l'archive) ;
 *  posé / chargé : la ligne d'état seule. */
export function engineHtml() {
  const p = S?.eng?.plan;
  if (!p || !known(TAKE)) return '';
  const m = eng(),
    fresh = p.state === 'absent' || p.state === 'unrecognised',
    off = busyNow() || m.working || frozen();
  return `<section class="d-src" data-engine data-engine-state="${p.state}" data-src-tone="${p.state === 'unrecognised' ? 'warn' : 'none'}">${waysHeader('route_core', {
    h4: `<h4>${esc(tt(TXE.title))}</h4>`,
    regime: tt(TXE.state[p.state]),
    regimeAttrs: 'data-engine-line',
    page: fresh ? `<p class="f-muted">${esc(tt(TXE.what))}</p><p class="f-muted" data-engine-file>${esc(tt(TXE.file, { f: p.file }))}</p>` : '',
    pageUrl: fresh ? PAGE : '',
    gestures: fresh ? {
      folder: {
        label: tt(TX.pickup),
        attrs: 'data-act="engine-take"',
        off
      },
      choose: {
        label: tt(TX.up.choose),
        attrs: 'data-act="engine-choose"',
        off
      }
    } : {},
    open: m.open
  })}</section>`;
}
/** Le pli du chapitre `route-engine` (niveau de la table de meta.js) : rien au-dessous de ce niveau. */
export const engineChapter = () => chap('route-engine',
  `<div data-engine-box>${engineHtml()}</div>`
); // dans sa boîte : renderBuild la redessine (panels.js redrawPanel) quand la réponse d'engine/plan arrive après le premier dessin, et après une prise
/** La prise : engine/take `{ from }`, un seul à la fois ; la réussite est une notification et l'état est relu, un refus est une notification à phrase fermée par code (le code précis est au journal du lanceur). */
async function take(me, from) {
  const m = eng();
  m.working = true;
  renderBuild();
  let final = null;
  try {
    final = await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'engine',
      verb: 'take',
      args: {
        from
      }
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    }));
  } catch {
    final = null; // jamais le texte de l'erreur
  }
  if (S !== me) return;
  const r = final && final.state === 'done' && final.result && typeof final.result === 'object' ? final.result : null;
  m.working = false;
  if (r && r.ok === true) {
    me.ctx.notify(tt(TXE.state.placed), 'ok');
    return engineRead();
  }
  const reason = REASONS.includes(r?.reason) ? r.reason : 'invalid',
    file = reason === 'no-file' && typeof r?.file === 'string' && NAME.test(r.file) ? r.file : m.plan?.file || '';
  me.ctx.notify(tt(TXE.reason[reason], {
    f: file
  }), 'err');
  renderBuild();
}
/** « Prendre le fichier téléchargé » et « Choisir le fichier… » : un clic RÉEL seulement, jamais pendant une opération. Le second ouvre le sélecteur du système ; le fichier choisi arrive à `startEngineUpload` (module.js). */
export async function engineGesture(act, trusted) {
  const me = S,
    m = S?.eng;
  if (!m?.plan || !trusted || m.working || frozen() || busyNow() || !known(TAKE) || !chapterShown(pageLevel(), 'route-engine')) return;
  if (act === 'engine-choose') {
    S.uploadZone = '';
    S.uploadSource = 'route_core';
    S.body?.querySelector('[data-upload-input]')?.click();
    return;
  }
  if (act === 'engine-take') return take(me, 'downloads');
}
/** Le fichier choisi : envoyé au lanceur par le dépôt existant (`base/upload`, en-tête `X-SOG-Source: route_core` : le plafond de taille est posé avant la lecture), qui le reconnaît à son annuaire seul et le pose sous le nom fixe ; puis pris comme un fichier
 *  de Téléchargements (engine/take `{ from: 'upload' }`), où le jugement est fait. Un envoi refusé est dit par la phrase du refus (disque : « n'a pas pu être écrit », sinon « pas le module attendu »). */
export async function startEngineUpload(file) {
  const me = S,
    m = S?.eng;
  if (!file || !m?.plan || m.working || frozen() || busyNow() || !known(TAKE)) return;
  if (file.size === 0 || file.size > MAX_BYTES) return S.ctx.notify(tt(TXE.reason.invalid), 'err');
  m.working = true;
  renderBuild();
  const r = await S.ctx.launcher.upload('base/upload', file, {
    name: 'route-core.zip',
    source: 'route_core'
  });
  if (S !== me) return;
  if (r?.ok && r.body?.ok !== false && r.body?.source === 'route_core') return take(me, 'upload');
  m.working = false;
  me.ctx.notify(tt(TXE.reason[(r?.body?.reason ?? r?.reason) === 'disk' ? 'write-failed' : 'invalid']), 'err');
  renderBuild();
}
