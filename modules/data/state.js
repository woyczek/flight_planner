// V3 data — l'état de l'écran monté et la petite trousse que tous les fichiers du module utilisent (SPEC § 11) : `S` (un seul écrivain, setState, appelé au montage et au démontage), les
// constantes (documents gardés, routes du lanceur) et esc / tt / lang / li / count / kind / ask / catSource / busyNow / frozen. Ne dessine rien, ne lance rien.
import {
  noPlace
} from './model_results.js'; // une lecture refusée faute de place : redemandée seule (untilPlace)
import '../../frame/lib/esc.js'; // SOG-0927 n° 7 : l'échappement HTML du cadre (FrameEsc), une seule définition
import {
  agree,
  plural
} from '../../frame/lib/plural.js';
import {
  TX
} from './texts.js';
import {
  setTickProbe
} from './model_status.js';
import {
  covers
} from './model_sets.js';
import {
  dateText as dayWritten,
  zoneNamed
} from './model_screen.js';

export const COVERAGE = 'cache/data/coverage.json'; // { zones: [id], updated_at } : la couverture de ce poste (SPEC § 3.2)
export const PERSONAL_ROUTE =
  'personal'; // le lanceur tient la coche « usage personnel » (data/local/personal_use.json, SOG-0238) : GET { certified, at }, POST { certified } à chaque clic
export const XPLANE_ROUTE =
  'xplane'; // le lanceur tient le dossier d'X-Plane de ce poste (Q-0108, `__setup/xplane`) : GET { ok, configured, state, cycle, zones }, POST { path } ("" efface) ; le LANCEUR contrôle le chemin, la page n'en garde rien
export {
  STATUS_LAST,
  STATUS_LAST_FRESH_MS
}
from './status_kept.js'; // le fichier de l'état gardé et son délai : status_kept.js, lu aussi par Carburant (SOG-0739)
export const TIMING = {
  statusLoadMs: 3e4 // la lecture de l'état de la base qui n'est pas revenue après ce délai est dite non revenue (la cause est celle du cadre) ; un objet, pour que les cas le raccourcissent
};
export const PLACE_RETRY = {
  tries: 5,
  ms: 2e3
}; // une LECTURE refusée faute de place (noPlace) est redemandée seule, sans phrase : au plus ce nombre de fois, de cet intervalle
/** Demande `ask()` (un appel au lanceur) ; refusée faute de place pour une lecture, elle est redemandée après un court délai, sans rien dire ni griser (un refus de place n'est pas une opération) ; le dernier refus est rendu s'il dure. */
export async function untilPlace(ask) {
  for (let i = 1;; i++) {
    const r = await ask();
    if (!noPlace(r) || i >= PLACE_RETRY.tries) return r;
    await new Promise(done => setTimeout(done, PLACE_RETRY.ms));
  }
}
export const STATUS_RETRY_MS =
  1e4; // une lecture COMPLÈTE de base/status qui n'a pas abouti : UNE relance automatique après ce délai, puis le bouton « Réessayer » (SOG-0511). La mesure : une lecture normale revient en quelques secondes au plus ; une seule relance dans ce délai suffit donc, la tête dit « Lecture… » jusque-là, puis l'échec et sa cause
export const PERSONAL = 'cache/data/personal.json'; // { sources: [id], updated_at } : sources personnelles cochées, mémorisées (SOG-0079)
export const JOURNAL = 'cache/data/journal.json'; // { ops: [opération], updated_at } : les 50 dernières opérations de ce poste (SPEC § 7)
export const ROUTE = 'regen/job'; // le travail du lanceur : construction de la base (verbe D5 d'aerodb)
export const VERBS_ROUTE = 'regen/verbs'; // { verbs: ['base/build', …] } : les opérations que ce lanceur connaît (lue une fois au montage)
export const STATUS_ROUTE = 'sync-status?fresh=1'; // l'état de data/ (fichiers modifiés, commits à envoyer, fusion) ; relevé refait
const LANGS = ['fr', 'en', 'de', 'es'];
export let S = null;
/** La source est-elle couverte par la certification d'usage personnel (SOG-0883) ? Une source que la page ne tient pas dans sa liste (l'EAD) suit la certification. */
export const certifiedFor = id => S?.certified === true && covers(S.certSources, id);
setTickProbe(() => S?.certified === true); // la coche d'usage personnel, lue par les bilans (SOG-0772 : la coche avant l'EAD)
/** Échappe un texte pour le HTML : l'échappement du cadre, une seule définition (SOG-0927 n° 7) ; les écrans de Données le prennent ici. */
export const esc = globalThis.FrameEsc;
/** Texte d'une ligne [fr, en, de, es] dans la langue de l'appli. */
export const tt = (row, v) => v && typeof v === 'object' ? S.ctx.t([agree(S.ctx.t(row), v, lang())], v) : S.ctx.t(row,
  v); // les marques « (s) » des textes sont résolues par le nombre qui les précède (frame/lib/plural.js)
/** Langue de l'appli (« fr », « en », « de », « es »). */
export const lang = () => S.ctx.lang?.() || 'fr';
/** La fin d'une opération qui a échoué SANS motif connu (l'ergonome, 1er janv. 2027) : « Rien n'a été importé, et la raison n'est pas connue. Signalez-le par « {bouton} », en haut de l'écran. » ; `head` : la première phrase
 *  (TX.unknownEnd.import, .publish). Le nom du bouton est lu du bouton de l'en-tête lui-même (`#fSignal`, son `aria-label` que le cadre écrit dans la langue), jamais d'une copie ; le bouton caché ou absent : la première phrase seule.
 *  Le message libre du lanceur n'est jamais dit (il peut nommer un dossier du poste) : un motif inconnu remonte par le signalement et devient un motif connu. */
export function unknownEnd(head) {
  const b = document.getElementById('fSignal'),
    name = b && b.getClientRects().length ? String(b.getAttribute('aria-label') || '').replace(/[\p{Cc}<>]/gu, ' ').replace(/\s+/g, ' ')
    .trim().slice(0, 80) : '';
  return name ? `${tt(head)} ${tt(TX.unknownEnd.report, { b: name })}` : tt(head);
}
/** Le toucher d'un bouton est-il EN COURS (l'activation transitoire du navigateur) ? Lu à l'ENTRÉE du geste (un clic, avant tout `await`), jamais plus tard : sert au booléen fermé `gesture` de `base/fetch` (« Mettre à jour »
 *  de la France prend alors aussi la liste des hélistations du SIA, AeroDB 0b72afc2e5 ; sans lui, jamais). Un navigateur qui ne dit pas l'activation : faux (la liste ne se prend pas). */
export const touched = () => window.navigator?.userActivation?.isActive === true;
/** « 01/10/2026 » : la date d'un « AAAA-MM-JJ… » dans l'écriture de la langue de l'appli ; null si absente ou illisible (jamais une chaîne vide :
 *  l'appelant qui omet la date se sert du null, SOG-0927 n° 8). */
export const dateText = v => dayWritten(v, lang());
/** La date écrite pour l'écran, ou « ? » (TX.noDate) quand elle est absente ou illisible : LE seul écrivain de date de Données, sans copie
 *  par fichier ; une date qui ne se lit pas n'est plus rendue telle quelle. */
export const dateWords = v => dateText(v) ?? tt(TX.noDate);
/** « 2026-11-10T06:00 » (le run de la météo, du monde, tel que le lanceur le dit) écrit « 10/11/2026 06:00Z » (UTC, comme les autres heures de l'écran) ; '' sans run, un texte d'une autre forme tel quel (borné par le modèle). */
export const runText = run => typeof run === 'string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(run) ? `${dateWords(run)} ${run.slice(11, 16)}Z` : run ? String(run) : '';
/** Rang de la langue de l'appli dans une ligne [fr, en, de, es]. */
export const li = () => Math.max(0, LANGS.indexOf(lang()));
/** Le nom d'une zone pour l'écran, dans la langue : celui de `zones` ; à défaut `other` (un autre nom connu, le contour) ; à défaut « zone sans nom ({code}) » (TX.zoneUnnamed) : LE seul écrivain du repli, jamais le code nu ; le code est une donnée (jamais traduit ni décodé). */
export const zoneText = (zones, id, other = '') => zoneNamed(zones, id, li()) || other || tt(TX.zoneUnnamed, {
  code: id
});
/** Le « s » du pluriel d'un participe accordé avec n (« 1 pays ajouté », « 14 pays ajoutés ») : '' ou 's' ; le cadre accorde les marques « (s) » d'après un nombre `{n}`, pas d'après « 14 pays » (count). */
export const sOf = n => plural(lang(), n, ['', 's']);
/** « 3 zones » : le nombre et le nom de l'unité, au singulier ou au pluriel (TX.unit). */
export const count = (unit, n) => `${n} ${tt(TX.unit[unit][plural(lang(), n, [0, 1])])}`;
/** Attribut data-kind d'un badge ou d'un point, absent quand il n'y a pas de couleur. */
export const kind = k => k ? ` data-kind="${esc(k)}"` : '';
/** Un appel d'aerodb qui ne lève jamais : sa réponse, ou null s'il manque, échoue ou ne répond rien. */
export async function ask(name) {
  const ab = S.ctx.aerodb;
  try {
    return typeof ab?.[name] === 'function' ? (await ab[name]()) ?? null : null;
  } catch {
    return null;
  }
}
/** Une opération tourne-t-elle sur ce poste, de n'importe quel jeu ? Le nôtre, un autre travail du lanceur, la question d'une purge ou d'une
 *  publication de fiches, une publication, la lecture du réseau X-Plane : une opération à la fois, tous panneaux confondus. */
export function busyNow() {
  return !!S.run || !!S.zop || !!S.other || !!S.asking || !!S.pub.phase || !!S.chain || !!S.route?.phase || S.world?.phase === 'running' ||
    !!S.hydro?.phase || !!S.scoop?.phase ||
    !!S
    .updating || !!S.collect?.job || !!S.ead?.job || !!S.pkg?.job || !!S.upload || !!S.move
    ?.phase || S.xp?.build?.state ===
    'running'; // S.upload : un envoi de fichier au lanceur (SOG-0199) ; S.move.phase : le rangement des sources brutes (SOG-0030), plan ou exécution ou question
}
/** La phrase d'un refus de départ (M.refusal) : celle de sa clé, puis la raison que le lanceur a donnée (« Le lanceur dit : … »). */
export const refusedText = f => (f?.key === 'offline' && f.said ? f.said : tt(TX.refused[f?.key] || TX.refused.failed, {
  n: f?.wait
})) + (f?.why ? ` ${tt(TX.refusedWhy, { m: f.why })}` : '');
/** L'ÉTAT du lanceur dit par le cadre (SOG-0929, 16 déc. 2026) : `ctx.launcher.state(res)` d'après la réponse d'UNE demande → { kind, tone, text } ; « ne répond pas » ne se dit que de
 *  l'injoignable, un lanceur occupé nomme son travail, « pas de dépôt » n'a pas de phrase (l'appelant dit la sienne). Sans cadre qui le sache, ou sur une erreur : { kind: '', tone: '', text: '' }
 *  (l'appelant garde alors sa phrase neutre, jamais « ne répond pas » deviné). Ne lève jamais. */
export async function launcherState(res) {
  const none = {
    kind: '',
    tone: '',
    text: ''
  };
  try {
    const st = await S?.ctx.launcher?.state?.(res);
    return st && typeof st === 'object' ? {
      kind: typeof st.kind === 'string' ? st.kind : '',
      tone: typeof st.tone === 'string' ? st.tone : '',
      text: typeof st.text === 'string' ? st.text : ''
    } : none;
  } catch {
    return none;
  }
}
/** Une demande sans réponse du lanceur (`offline`) porte la phrase du cadre (`said`), dite UNE fois à l'instant de l'échec ; toute autre réponse passe telle quelle. L'appelant revérifie `S !== me` après. */
export async function withSaid(r) {
  return r && typeof r === 'object' && r.offline === true && typeof r.said !== 'string' ? {
    ...r,
    said: (await launcherState(r)).text
  } : r;
}
/** Les choix des panneaux sont-ils figés ? Pendant une marche et pendant toute la chaîne (y compris entre deux de ses opérations). */
export const frozen = () => !!S.run || !!S.chain || !!S.zop;
/** Une source du catalogue d'aerodb par son identifiant (byId, à défaut une recherche dans SOURCES) ; undefined si elle n'y est pas. */
export function catSource(id) {
  const cat = S.d.cat;
  return cat?.byId ? cat.byId(id) : cat?.SOURCES?.find(s => s.id === id);
}
/** La source du catalogue qui offre « Choisir le fichier… » d'emblée sur la ligne de sa zone (`fetch.pick` : { glob, name }, SOG-0244 : le Portugal) ; undefined sans. */
export function pickSource(zone) {
  const list = S.d?.cat?.SOURCES;
  return Array.isArray(list) ? list.find(s => s?.fetch?.pick && typeof s.fetch.pick === 'object' && Array.isArray(s.zones) && s.zones
    .includes(zone)) : undefined;
}
/** Passe `fn` (un travail du lanceur en lecture : l'état, les procédures, la liste du cycle) à la file de l'écran : le lanceur ne tient qu'UN travail à la fois, deux lectures lancées ensemble s'en refuseraient une (409). `fn` part quand la précédente a fini, qu'elle ait réussi ou non ; rend sa réponse. */
export function serial(fn) {
  const run = (S.lane || Promise.resolve()).then(() => fn());
  S.lane = run.catch(() => null);
  return run;
}
/** Remplace l'état de l'écran monté (`S`) : le seul endroit où `S` change de valeur (au montage, puis `null` au démontage) ; les autres fichiers lisent `S` (une liaison vivante) et écrivent ses champs. */
export function setState(v) {
  S = v;
}

/** Le NOMBRE de fichiers à prendre à la main d'une source : celui que la fiche liste (le catalogue d'aerodb, `stepsOf(...).files`), à défaut ce que le lanceur attend (`item.hand.expected`) ; huit au plus, un au moins. UN seul compte, pour la tête, l'encadré
 *  de la fiche, le bloc « fichiers à prendre » et la note du bouton : le singulier et le pluriel de chacun le suivent (l'ergonome, 18/12/2026). */
export function handFileCount(source, item = null) {
  const steps = typeof S?.d?.cat?.stepsOf === 'function' ? S.d.cat.stepsOf(source === 'faa' ? 'adds' : source, S.cycleId) : null;
  return Math.min(8, steps && Array.isArray(steps.files) && steps.files.length ? steps.files.length : (item?.hand?.expected || [])
    .length) || 1;
}
