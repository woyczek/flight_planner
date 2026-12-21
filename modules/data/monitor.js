// V3 data — le bloc « Enregistreur de consommation (Fuel Phase Monitor) » de la carte X-Plane (21 déc. 2026, l'ergonome ; Sécurisation) : il dit où en est le script FlyWithLua du dossier d'X-Plane enregistré et le pose d'UN
// geste (verbe `stats/monitor` du lanceur, ce poste seulement). Le lanceur décide de tout (il relit le dossier à chaque appel) ; la page ne lui donne jamais un chemin : `{ action: 'status' }` ou
// `{ action: 'install', replace? }` et rien d'autre. Ses réponses sont des CODES FERMÉS, lus comme une entrée non fiable (une valeur hors liste vaut la plus prudente), jamais un texte du lanceur ; aucune phrase
// ne porte un chemin. État : S.mon = { st (l'état lu | null), dirty, reading, working, kept, result }.
// Les boutons « Installer » et « Remplacer » ne partent que d'un clic RÉEL (`isTrusted`) : « Remplacer » nomme le fichier qu'il remplace (l'écran en est la confirmation).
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
  TXM
} from './monitor_texts.js';
import {
  renderBuild
} from './panels.js';

const VERB = 'stats/monitor';
const REASONS = Object.keys(TXM.reason);
/** Le lanceur connaît-il le verbe ? Sans lui (lanceur plus ancien, page sans lanceur) le bloc n'est pas dessiné. */
const known = () => !!S?.ctx?.launcher && Array.isArray(S.known) && S.known.includes(VERB);
const mon = () => S.mon ||= {
  st: null,
  dirty: true,
  reading: false,
  working: false,
  kept: false,
  result: ''
};
const pick = (v, list, safe) => list.includes(v) ? v : safe;
/** L'état que dit le lanceur, borné : chaque champ est l'un de sa liste fermée (hors liste : la valeur qui ne propose rien) ; null sans réponse lisible. */
function statusOf(final) {
  const r = final && final.state === 'done' && final.result && typeof final.result === 'object' ? final.result : null;
  if (!r || r.ok !== true) return null;
  return {
    folder: pick(r.folder, ['unset', 'set'], 'unset'),
    xplane: pick(r.xplane, ['ok', 'missing', 'not-xplane', 'unreadable'], 'unreadable'),
    flywithlua: pick(r.flywithlua, ['present', 'absent', 'link'], 'absent'),
    scripts: pick(r.scripts, ['present', 'absent', 'link'], 'absent'),
    script: pick(r.script, ['absent', 'same', 'different', 'unreadable'], 'unreadable'),
    version: typeof r.version === 'string' && /^\d{1,3}(\.\d{1,3}){1,2}$/.test(r.version) ? r.version : ''
  };
}
/** Un appel du verbe par la file de l'écran (un travail à la fois) : la réponse finale du travail, ou null (jamais le texte d'une erreur). */
async function call(args) {
  const me = S;
  try {
    return await serial(() => me.ctx.launcher.job(ROUTE, {
      set: 'stats',
      verb: 'monitor',
      args
    }, {
      onProgress: () => {},
      signal: new AbortController().signal
    }));
  } catch {
    return null;
  }
}
/** Lit l'état du script (`status`) quand il est à relire : avec le chapitre dessiné (le niveau de la page), le verbe connu et aucune opération en cours (l'état reste « à relire » : setStatesIdle reprend). */
export async function wantMonitor() {
  const me = S,
    m = S ? mon() : null;
  if (!m || !m.dirty || m.reading || m.working || !known() || !S.xp?.data || busyNow()) return;
  if (!chapterShown(pageLevel(), 'xplane-monitor')) return; // le chapitre n'est pas dessiné à ce niveau : aucune lecture
  m.reading = true;
  m.dirty = false;
  const st = statusOf(await call({
    action: 'status'
  }));
  if (S !== me) return;
  m.reading = false;
  if (!m.dirty) m.st = st;
  renderBuild();
  if (m.dirty) await wantMonitor(); // un geste a changé pendant la lecture : elle est refaite
}
/** Le dossier d'X-Plane a changé (enregistré, effacé, relu) : l'état du script est à relire. */
export function monitorRefresh() {
  mon().dirty = true;
  wantMonitor();
}
/** L'état de l'écran d'après l'état lu (la clé du texte). */
function viewOf(st) {
  if (st.folder === 'unset') return 'unset';
  if (st.xplane !== 'ok') return 'badFolder';
  if (st.flywithlua === 'link' || st.scripts === 'link') return 'link';
  if (st.flywithlua !== 'present') return 'noFwl';
  if (st.scripts !== 'present') return 'noScripts';
  return st.script;
}
/** Le bloc : '' tant que l'état n'est pas lu (ou sans le verbe) ; sinon son titre, la phrase de l'état, le bouton (grisé pendant une opération ou quand le geste n'est pas possible) et, après un geste réussi, la
 *  phrase du résultat. `busy` : une opération tourne (la carte l'a). Chaque ligne est écrite en quatre langues dans monitor_texts.js. */
export function monitorHtml(busy) {
  const m = S?.mon,
    st = m?.st;
  if (!st || !known()) return '';
  const view = viewOf(st),
    off = busy || m.working || frozen() ? ' disabled' : '',
    line = (key, cls = 'f-muted') => `<p class="${cls}" data-mon-line="${view}">${esc(tt(TXM[key]))}</p>`,
    btn = (act, key, primary = true, dis = off) => `<button type="button"${primary ? ' class="primary"' : ''} data-act="${act}"${dis}>${esc(tt(TXM[key]))}</button>`;
  let body;
  if (view === 'unset' || view === 'badFolder' || view === 'noScripts' || view === 'link') body = `${line(view, view === 'link' || view === 'badFolder' ? 'f-muted f-warn' : 'f-muted')}<p class="d-verbs">${btn('monitor-install', 'install', true, ' disabled')}</p>`;
  else if (view === 'noFwl') body = `${line('noFwl', 'f-muted f-warn')}<p class="d-verbs">${btn('monitor-install', 'install', true, ' disabled')}</p>`;
  else if (view === 'absent') body = `${line('absent')}<p class="d-verbs">${btn('monitor-install', 'install')}</p>${line('copyNote')}`;
  else if (view === 'same') body = `<p class="f-muted" data-mon-line="same" role="status">${esc(st.version ? tt(TXM.installed, {
    v: st.version
  }) : tt(TXM.installedNoVersion))}</p>`;
  else if (view === 'different') body = `${line('different', 'f-muted f-warn')}${m.kept ? '' : `${line('ask')}<p class="d-verbs">${btn('monitor-replace', 'replace')}${btn('monitor-keep', 'keep', false)}</p>`}`;
  else body = line('unreadable', 'f-muted f-warn');
  return `<div class="d-monitor" data-monitor data-mon-state="${view}"><p class="d-xp-title"><b>${esc(tt(TXM.title))}</b></p>${body}${m.result ? `<p class="f-muted f-ok" data-mon-result role="status">${esc(tt(TXM.result[m.result]))}</p>` : ''}</div>`;
}
/** Le bloc du chapitre `xplane-monitor` (niveau de la table de meta.js) : rien au-dessous de ce niveau. */
export const monitorChapter = busy => chap('xplane-monitor', monitorHtml(busy));
/** « Installer le script », « Remplacer », « Laisser tel quel » : un clic RÉEL seulement (`trusted` : event.isTrusted) ; un seul geste à la fois, jamais pendant une opération. L'échec est une notification à phrase fermée
 *  par code ; la réussite, la phrase du résultat. L'état est relu après le geste. */
export async function monitorGesture(act, trusted) {
  const me = S,
    m = S?.mon;
  if (!m || !trusted || m.working || frozen() || busyNow() || !known()) return;
  if (act === 'monitor-keep') {
    m.kept = true;
    return renderBuild();
  }
  if (act !== 'monitor-install' && act !== 'monitor-replace') return;
  m.working = true;
  m.result = '';
  renderBuild();
  const final = await call(act === 'monitor-replace' ? {
    action: 'install',
    replace: true
  } : {
    action: 'install'
  });
  if (S !== me) return;
  const r = final && final.result && typeof final.result === 'object' ? final.result : null;
  if (r?.ok === true && final.state === 'done') m.result = pick(r.state, ['installed', 'replaced', 'already'], 'installed');
  else S.ctx.notify(tt(TXM.reason[pick(r?.reason, REASONS, 'failed')]), 'err');
  m.working = false;
  m.kept = false;
  m.dirty = true;
  renderBuild();
  await wantMonitor();
}
