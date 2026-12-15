// V3 data — la table de l'état de CE poste, type par type (SOG-0754, lot 2, la règle (A) de l'ergonome du 2 décembre 2026) : lue au lanceur (`base/scope`, en lecture seule, par PAQUETS de zones), GARDÉE sur
// l'appareil (cache/data/scope.json, UN document, écrit une fois la lecture finie) avec pour clé le `builtAt` de chaque zone, et dessinée par le calque « Données » de la carte (la teinte, le titre, la fiche).
//
// La règle (A) :
//   1. L'ouverture ne change pas : base/status, la carte en un vert, tout est utilisable. base/scope part ENSUITE, sans bloquer ; jamais dans un onglet caché, jamais pendant une opération de la base.
//   2. La table gardée sert tout de suite les zones dont le builtAt n'a pas changé ; base/scope n'est rappelé que pour les zones changées, ou si rien n'est gardé. Sans écriture possible : la table reste en mémoire.
//   3. Pas de saut : la ligne du titre est réservée dès l'ouverture (lecture, bilan, échec) ; les forces et la légende changent UNE fois (les paquets lus sont mis de côté, montrés ensemble à la fin).
//   4. Une lecture d'arrière-plan ne fait JAMAIS attendre ni refuser un geste du pilote : elle lit des paquets de PACKET zones au plus (le lanceur ne tient qu'un travail à la fois) ; le geste qui part (beginRun,
//      busyNow) arrête la lecture après le paquet en cours, et son travail passe à la file de l'écran (`serial`) APRÈS ce paquet : il n'est jamais refusé (pas de « Une autre opération est en cours »). La lecture reprend ensuite.
// C'est un AFFICHAGE : ce que le lanceur décide (coche, 409, geste) est redemandé au moment du geste, jamais déduit de cette table. Sans lanceur ou sans le verbe, rien n'est lu ni écrit, et rien n'est dessiné.
//
// API : wantScope() (après chaque dessin), forgetScope() (une opération vient de finir), scopeOn(), scopeState(), scopeRow(id), scopeStep(id), scopeMixed(id),
//   scopeTitleHtml(), scopeCountHtml(attr), scopeMoreHtml(), scopeLegendHtml(ids), scopeCell(id, type), scopeHeadHtml(id).

import * as SC from './model_scope.js';
import * as R from './model_readers.js';
import {
  busyNow,
  count,
  esc,
  S,
  tt
} from './state.js';
import {
  TX
} from './texts.js';
import {
  readJob
} from './countries.js';
import {
  deferredText
} from './busy.js';
import {
  renderBuild
} from './panels.js';

export const SCOPE_FILE =
  'cache/data/scope.json'; // { at, zones: { zone: { builtAt, kinds } } } : la table de l'état du poste, une fois lue (cache/data/, Frame l'exclut de la sauvegarde de l'appareil)
const VERB = 'base/scope';
/** Les zones d'un paquet (1 à 60 au plus pour le lanceur ; 8 : environ 2,4 s de lecture, la file est libre entre deux paquets). */
export const PACKET = 8;

/** L'état de la table pour cet écran : { state: 'idle' | 'loading' | 'ready' | 'failed', table: { zone: { key, row } } (montrée), staged (lue, pas encore montrée), kept (le document gardé), ... }. */
const sc = () => S.cw.scope || (S.cw.scope = {
  state: 'idle',
  table: {},
  staged: {},
  kept: undefined,
  keptP: null,
  reading: false,
  written: ''
});
const zonesOf = () => S.status?.zones && typeof S.status.zones === 'object' ? S.status.zones : {};
/** Le lanceur dit-il base/scope ? (sans lui, ni lecture, ni écriture, ni ligne de titre). */
const offered = () => !!S.ctx.launcher && !!S.known?.includes(VERB) && !!S.status && Object.keys(zonesOf()).length > 0 && measured()
  .length > 0;
/** Les sortes mesurées que le lanceur dit à l'ouverture (`scopeSorts` de base/status, SOG-0782) : jamais une liste écrite ici ; [] : il n'en dit pas, rien de la table n'est montré. */
const measured = () => SC.measuredOf(S.status?.scopeSorts);
/** Les lignes montrées : celles dont la clé est le builtAt de base/status d'aujourd'hui. */
const rows = () => {
  const t = sc().table,
    z = zonesOf(),
    out = {};
  for (const id of Object.keys(t))
    if (Object.hasOwn(z, id) && t[id].key === SC.keyOf(z[id])) out[id] = t[id].row;
  return out;
};
const current = () => (typeof S.status?.current === 'string' ? S.status.current : null);
/** La table est-elle montrée (au moins un État décrit) ? */
export const scopeOn = () => offered() && Object.keys(rows()).length > 0;
/** L'état de la ligne du titre : 'off' (rien à dire : pas de lanceur ni de verbe), 'loading', 'ready', 'failed'. */
export function scopeState() {
  if (!offered()) return 'off';
  if (scopeOn()) return 'ready';
  return sc().state === 'failed' ? 'failed' : 'loading';
}
export const scopeRow = id => rows()[id] || null;
const summary = id => (scopeRow(id) ? SC.summaryOf(scopeRow(id), current(), measured()) : null);
/** La force de la teinte d'un État à jour (1 à 4) ; 0 : pas de table pour lui. */
export const scopeStep = id => summary(id)?.step || 0;
/** Une partie à jour, une partie à refaire. */
export const scopeMixed = id => !!summary(id)?.mixed;

/** Les États que base/status date autrement que la table (changés ou absents), l'État de la fiche ouverte d'abord : ceux qu'il reste à lire. */
function missingIds() {
  const c = sc(),
    z = zonesOf(),
    have = rows(),
    out = Object.keys(z).filter(id => !Object.hasOwn(have, id) && !(c.staged[id] && c.staged[id].key === SC.keyOf(z[id])));
  const open = S.cw.sheet;
  return open && out.includes(open) ? [open, ...out.filter(id => id !== open)] : out;
}
/** Les conditions d'une lecture : l'onglet est visible, aucune opération ne tourne, les lectures de l'ouverture sont faites (le lanceur ne tient qu'UN travail à la fois : la liste du mois et les procédures de la
 *  carte passent avant ; elles relancent la table en finissant). */
const ready = () => document.visibilityState !== 'hidden' && !busyNow() && !!S.cw.todo && !S.cw.todo.reading && S.cw.proc?.state !==
  'loading' && !S.statusP;
/** Au premier dessin utile : lit le document gardé (avant TOUTE lecture du lanceur), puis lit base/scope, par paquets, pour les zones changées ou si rien n'est gardé. Ne lève jamais, ne boucle jamais (une
 *  lecture qui a échoué ne repart qu'après une opération : forgetScope). */
export function wantScope() {
  if (!S?.cw || !S.ctx.launcher) return;
  const c = sc();
  const list = measured().join();
  if (list && c.list !==
    list
  ) { // la liste des sortes mesurées a changé (un lanceur plus récent) : ce qui a été lu avec l'autre ne vaut plus, la table est relue ENTIÈRE même si aucun builtAt n'a bougé
    if (c.list) {
      c.table = {};
      c.staged = {};
      c.state = 'idle';
    }
    c.list = list;
  }
  if (!c.vis) {
    const me = S;
    c.vis = () => {
      if (S !== me) document.removeEventListener('visibilitychange', c.vis);
      else if (document.visibilityState === 'visible') wantScope();
    };
    document.addEventListener('visibilitychange', c.vis);
  }
  if (c.kept === undefined && !c.keptP) {
    const me = S;
    c.keptP = Promise.resolve().then(() => S.ctx.data.get(SCOPE_FILE)).catch(() => null).then(doc => {
      if (S !== me) return;
      c.kept = doc && typeof doc === 'object' ? doc : null;
      c.keptP = null;
      mergeKept();
      wantScope();
      renderBuild();
    });
    return;
  }
  if (c.kept === undefined) return; // la lecture du document gardé tourne
  mergeKept();
  if (c.reading || c.state === 'failed') return;
  if (!offered() || S.statusOld || !S.status) return; // la table suit l'état LU du lanceur, jamais le dernier état connu gardé
  if (!missingIds().length) {
    commit();
    return;
  }
  if (!ready()) return;
  read();
}
/** Reprend du document gardé les États que base/status date encore de la même façon. */
function mergeKept() {
  const c = sc();
  if (!c.kept || !S.status) return;
  const {
    table
  } = SC.reuseOf(c.kept, zonesOf(), measured());
  for (const id of Object.keys(table))
    if (!c.table[id] || c.table[id].key !== SC.keyOf(zonesOf()[id])) c.table[id] = {
      key: SC.keyOf(zonesOf()[id]),
      row: table[id]
    };
}
/** Montre ce qui a été lu (d'un coup : la force, la légende et le titre changent UNE fois) et écrit le document. */
function commit() {
  const c = sc(),
    z = zonesOf(),
    staged = Object.keys(c.staged);
  for (const id of staged)
    if (Object.hasOwn(z, id) && c.staged[id].key === SC.keyOf(z[id])) c.table[id] = c.staged[id];
  c.staged = {};
  const was = c.state;
  c.state = 'ready';
  if (staged.length) {
    keep();
    renderBuild();
  } else if (was !== 'ready') renderBuild();
}
/** Lit base/scope PAR PAQUETS (PACKET zones, la fiche ouverte d'abord) ; entre deux paquets la file du lanceur est libre ; un geste qui va partir (`scopeYield`), un onglet caché ou une opération arrêtent la
 *  lecture après le paquet en cours (elle reprend au prochain dessin libre) ; la table est montrée UNE fois, quand tout est lu. */
async function read() {
  const c = sc(),
    me = S;
  c.reading = true;
  c.state = 'loading';
  let done = false;
  try {
    for (;;) {
      if (S !== me) return;
      const miss = missingIds();
      if (!miss.length) {
        done = true;
        break;
      }
      if (!ready())
        return; // la lecture cède (un geste part, l'onglet se cache) : elle reprendra (wantScope, après le geste ou quand l'onglet redevient visible)
      const packet = miss.slice(0, PACKET);
      let final = null;
      try {
        final = await readJob('scope', {
          zones: packet
        });
      } catch {
        final = null;
      }
      if (S !== me) return;
      if (final?.status === 409) { // une autre opération tourne chez le lanceur : la lecture reviendra au prochain dessin libre
        c.state = 'idle';
        return;
      }
      const t = final?.state === 'done' ? SC.parseScope(final.result, measured()) : null;
      if (!t) {
        c.state = 'failed';
        renderBuild();
        return;
      }
      const z = zonesOf();
      for (const id of packet)
        if (Object.hasOwn(z, id)) c.staged[id] = {
          key: SC.keyOf(z[id]),
          row: Object.hasOwn(t, id) ? t[id] : {} // une zone dont le lanceur ne dit rien n'est pas relue en boucle
        };
    }
  } finally {
    if (S === me) c.reading = false;
  }
  if (done) commit();
}
/** Écrit la table UNE fois la lecture finie ; un document qui ne change rien n'est pas réécrit ; un échec d'écriture garde la table en mémoire. */
function keep() {
  const c = sc();
  try {
    const flat = {};
    for (const id of Object.keys(c.table)) flat[id] = c.table[id].row;
    const doc = SC.persistable(flat, zonesOf(), measured()),
      key = JSON.stringify([doc.sorts, doc.zones]);
    if (key === c.written) return;
    c.written = key;
    const w = S.ctx.data.put(SCOPE_FILE, doc);
    if (w && typeof w.catch === 'function') w.catch(() => {
      c.written = '';
    });
  } catch {}
}
/** Une opération vient de finir : une lecture qui avait échoué peut repartir, les États changés sont relus (leur builtAt n'est plus celui de la table). */
export function forgetScope() {
  if (!S?.cw?.scope) return;
  if (S.cw.scope.state === 'failed') S.cw.scope.state = 'idle';
}

const typeName = t => tt(TX.rd.type[t]);
/** La ligne du titre du calque « Données » : réservée dès l'ouverture (trois états), vide sans lanceur ni verbe. */
export function scopeTitleHtml() {
  const st = scopeState();
  if (st === 'off') return '';
  const p = st === 'ready' ? SC.percentOf(rows(), Object.keys(rows()), current(), measured()) : null;
  // la lecture ne part pas pendant une opération (règle (A), n° 1) : le titre le dit au lieu de « lecture… » qui ne finit pas (SOG-0929 d)
  const deferred = st === 'loading' && busyNow(),
    text = st === 'ready' ? tt(TX.sc.title, {
      pc: String(p.pct)
    }) : deferred ? deferredText(TX.sc.deferred, TX.sc.deferredNamed) : tt(TX.sc[st]);
  return `<p class="d-rdtitle d-dntitle" data-dn-title data-scope-state="${st}"${deferred ? ' data-deferred' : st === 'loading' ? ' aria-live="polite"' : ''}><b>${esc(text)}</b></p>`;
}
/** « Compté sur {n} types décrits, toutes sources confondues ; pas encore décrits : … » : sous la légende au téléphone, dans le « ? » de la légende dès 900 px (le même contenu) ; `attr` : l'attribut qui le marque. */
export function scopeCountHtml(attr = 'data-dn-count') {
  if (scopeState() === 'off')
    return ''; // elle ne dépend PAS de la table (base/status dit les sortes mesurées dès l'ouverture) : écrite dans les trois états, pour que rien ne descende à l'arrivée de la table
  const nd = SC.undescribedTypes(R.TYPES, measured()),
    n = R.TYPES.length - nd.length;
  return `<p class="f-muted" ${attr}>${esc(tt(TX.sc.count, {
    n,
    s: nd.map(typeName).join(', ')
  }))}</p>`;
}
/** Ce que « complet » compte, dit dans le « ? » de la légende : les types mesurés, leur nombre LU (jamais écrit en lettres), leurs noms dans l'ordre des familles. */
export function scopeMoreHtml() {
  if (!scopeOn()) return '';
  const types = R.TYPES.filter(t => SC.sortOf(t, measured()));
  return `<span data-dn-more>${esc(tt(TX.sc.legend.more, {
    n: types.length,
    s: types.map(typeName).join(', ')
  }))}</span>`;
}
/** La légende des forces : { dnSw : la pastille des quatre verts du pâle au foncé (ce que la rangée de la légende pose devant « à jour »), mix : l'entrée de la hachure vert / orange (« en partie à refaire »), dite dans le « ? » } ; '' sans table. */
export function scopeLegendHtml(ids) {
  const reserve = scopeState() !==
    'off'; // la place de la pastille des quatre verts est tenue DÈS L'OUVERTURE (une pastille pleine de la même largeur) : l'entrée d'« à jour » ne s'élargit pas à l'arrivée de la table, la rangée de la légende ne passe à aucune rangée de plus (au téléphone en anglais elle en prenait une troisième)
  if (!scopeOn()) return {
    dnSw: '',
    mix: '',
    reserve
  };
  const withStep = ids.filter(id => scopeStep(id)),
    mixed = ids.filter(scopeMixed);
  return {
    dnSw: withStep.length ? `<span class="d-sw4">${[1, 2, 3, 4].map(k => `<span class="d-sw" data-dn="${k}"></span>`).join('')}</span>` : '',
    reserve,
    mix: mixed.length ? `<span class="d-lgi" data-mix-legend><span class="d-sw" data-mix></span>${esc(tt(TX.sc.legend.mix))}</span>` : ''
  };
}
/** Le mot, puis le nombre avec son unité en petit gris : la cellule de « Ce poste » d'un type pour un État ; null : le type n'est pas mesuré (« pas encore décrit »), '' : cellule vide (aucune source, aucun repli). */
export function scopeCell(id, type) {
  const sort = SC.sortOf(type, measured());
  if (!sort) return null;
  const k = scopeRow(id)?.[sort],
    w = SC.wordOf(k, current());
  if (!w || w.word === 'none') return '';
  const src = w.source && sourceName(w.source, sort);
  const word = w.word === 'fallback' && src ? tt(TX.sc.word.fallbackSrc, {
      s: src
    }) : tt(TX.sc.word[w.word]),
    n = w.n === null ? '' :
    `<br><span class="f-muted d-cn" data-cell-n>${esc(count(SC.UNIT_OF[sort], w.n))}</span>`; // deux lignes : le mot, puis le nombre avec son unité (le compte « autres » reste dans la donnée, il n'est pas écrit)
  return `<span data-cell-word="${w.word}">${esc(word)}</span>${n}`;
}
/** Le nom d'un repli : pour les voies, le réseau (ou l'ancien jeu) X-Plane ; pour les espaces et les zones, le jeu lui-même (X-Plane, openAIP). */
const sourceName = (s, sort) => {
  const key = (sort === 'airspace' || sort === 'prd') && s === 'xplane' ? 'xplaneSpaces' : s;
  return Object.hasOwn(TX.sc.source, key) ? tt(TX.sc.source[key]) : '';
};
/** La phrase de tête de la fiche, côté poste, échappée : « Ce poste : 4 types présents sur 6 mesurés, dont 1 à refaire. » ; '' sans table pour cet État. */
export function scopeHeadText(id) {
  const s = summary(id);
  if (!s) return '';
  return esc(tt(TX.sc.head, {
    p: s.present,
    k: measured().length
  }) + (s.old ? tt(TX.sc.headOld, {
    r: s.old
  }) : tt(TX.sc.headEnd)));
}
/** La même phrase sous celle des lecteurs, dans la fiche ouverte depuis « Lecteurs ». */
export const scopeHeadHtml = id => {
  const text = scopeHeadText(id);
  return text ? `<p data-dn-head>${text}</p>` : '';
};
