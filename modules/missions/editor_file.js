// V3 missions — le FICHIER de la mission dans l'atelier : le lecteur YAML chargé une fois, le fichier lu et refusé quand il ne se réécrit
// pas sans risque. Sorti d'editor_view.js le 30 déc. 2026 (cas I65 : son plafond ne monte jamais) ; propriétaire : la session « Création de missions ».
//
// API :
//   init({ TX, state, dirty, reread }) : les textes et l'état de module.js (editor_view.js les passe), le test « changé » de l'atelier (dirty(e)) et ce
//     qu'il fait d'une version arrivée d'ailleurs (reread(s, v)).
//   yamlReady() → le lecteur (globalThis.jsyaml) dès qu'il est là ; yaml() : le même chargement, sans l'attendre, jamais d'exception.
//   parse(s, v) → { doc } ou { err } : la valeur lue par la couche de données (un texte, ou un document déjà analysé), en schéma CORE ;
//     read(s, path) → { doc, pending } ou { err } : le fichier lu (le réseau attendu s'il n'est pas encore sur l'appareil), par la même règle.
//   hold(s, e, path, since) → pose sur la séance `e` le document tenu ouvert (e.held, frame/lib/held_doc.js : la règle, les questions et les
//     notes de tout formulaire qui reste ouvert ; aucun mot ici) et le rend ; `since` : l'empreinte d'un brouillon repris.
//   open(s, e, path, since) → le même résultat que read, d'après la version TENUE (celle que l'atelier montre est celle qu'il compare).
//   session(e, doc) → la séance neuve sur la version arrivée d'ailleurs : le même fichier, au même endroit de l'atelier (onglet, groupe, voile).
//   printOf(e) → l'empreinte de la version sur laquelle la saisie a commencé (le brouillon la garde), undefined sans document tenu.
//   save(e, text) → vrai quand le texte est écrit, faux quand l'auteur a gardé l'autre version (« Annuler ») : rien n'est alors écrit.
//   mayWrite(s, path, id) → vrai quand un fichier NEUF peut s'écrire là : le dépôt n'en a pas, ou l'auteur a accepté de le remplacer ; un
//     emplacement qui n'a pas pu être lu refuse (dit).
//   follow(e) : après chaque dessin, la séance à l'écran (ou null) ; le document d'une séance qui n'y est plus cesse d'être suivi.
import * as ADD from './add.js';
import * as ED from './editor.js';
import {
  EDTX
} from './editor_texts.js';
import {
  parseYaml,
  sure,
  TX as READ_TX
} from './sure_read.js';
import {
  heldDoc
} from '../../frame/lib/held_doc.js?v=0'; // le fichier de la mission est un document tenu ouvert : la règle commune du cadre

let TX, state, dirty, reread;

/** Reçoit ce que ce fichier emploie de l'atelier et du module (voir l'en-tête). */
export function init(tools) {
  ({
    TX,
    state,
    dirty,
    reread
  } = tools);
}

let YAML_LOAD = null; // le chargement de js-yaml en cours (une seule promesse partagée) ; null quand il n'y en a pas, ou après un échec
/** Charge js-yaml (une seule fois, une seule promesse pour tous) : rend le lecteur (`globalThis.jsyaml`) dès qu'il est là. Un échec REJETTE
 *  avec l'erreur de l'import et la promesse ratée est oubliée : l'appel suivant retente l'import. */
export function yamlReady() {
  if (globalThis.jsyaml) return Promise.resolve(globalThis.jsyaml);
  YAML_LOAD ??= import(new URL('../../frame/lib/js-yaml.min.js', import.meta.url).href).then(() => globalThis.jsyaml, err => {
    YAML_LOAD = null;
    throw err;
  });
  return YAML_LOAD;
}

/** Charge js-yaml (le texte du brouillon) sans l'attendre : l'atelier l'appelle à son ouverture. Jamais d'exception. */
export function yaml() {
  // un préchargement qui échoue ne laisse aucun rejet sans main : l'usage qui a besoin du lecteur le redemande
  if (!globalThis.jsyaml) yamlReady().catch(() => 0);
}

/** Le document d'une mission, d'après la valeur lue : le texte en schéma CORE (les dates restent des textes) ; { doc } ou { err }.
 *  js-yaml est déjà chargé (yamlReady). */
export function parse(s, v) {
  if (typeof v === 'string' && v.length > ADD.LIMITS.bytes) return {
    err: 'size'
  };
  try {
    const doc = typeof v === 'string' ? globalThis.jsyaml.load(v, {
      schema: globalThis.jsyaml.CORE_SCHEMA
    }) : structuredClone(v);
    const shape = doc && typeof doc === 'object' ? ED.shapeOf(doc) : '';
    if (shape) return {
      err: s.tt(shape === 'alias' ? TX.edAlias : TX.edHuge)
    };
    return doc && typeof doc === 'object' && !Array.isArray(doc) ? {
      doc
    } : {
      err: s.tt(TX.regUnread)
    };
  } catch (e) {
    return {
      err: String(e?.message || e).split('\n')[0].slice(0, 120)
    };
  }
}

/** Lit le fichier d'une mission pour l'éditeur : { doc, pending } ou { err }. */
export async function read(s, path) {
  if (!globalThis.jsyaml) await yamlReady();
  const r = await Promise.resolve().then(() => s.ctx.data.read(path, {
      wait: true
    })).catch(e => ({
      err: e
    })),
    v = r?.value ?? r?.text ?? null;
  if (r?.err || v === null) return {
    err: String(r?.err?.message || r?.err || s.tt(TX.regUnread)).slice(0, 120)
  };
  const got = parse(s, v);
  return got.err ? got : {
    ...got,
    pending: !!r.pending
  };
}

/** Tient ouvert le fichier de la mission qu'on modifie (voir l'en-tête) : changé ailleurs sans saisie en cours, l'atelier montre la version
 *  arrivée ; avec une saisie, rien ne bouge et « Enregistrer » pose la question de l'outil. */
export function hold(s, e, path, since) {
  e.held?.stop();
  e.since = since; // l'empreinte d'origine, tant que la version tenue n'est pas encore lue
  const shown = () => state() === s && s.ed?.held === held, // la séance à l'écran est bien celle de ce document
    held = heldDoc(s.ctx, path, {
      text: true, // un fichier YAML : la comparaison porte sur son texte
      apply: v => shown() && reread(s, v),
      dirty: () => shown() && (s.ed.busy || dirty(s.ed)),
      since
    });
  e.held = held;
  return held;
}

/** Lit la mission à modifier et la tient ouverte (voir l'en-tête) ; un fichier refusé n'est pas suivi. */
export async function open(s, e, path, since) {
  const got = await read(s, path);
  if (got.err || state() !== s) return got;
  const held = await hold(s, e, path, since).ready.catch(() => null),
    kept = parse(s, held?.value ?? null);
  if (kept.err) e.held.stop();
  return {
    ...kept,
    pending: got.pending
  };
}

// ce qu'une séance relue garde de celle d'avant : sa mission, l'endroit de l'atelier, les catalogues déjà lus, le document tenu
const KEPT = ['mode', 'path', 'regIdx', 'regId', 'origId', 'regSeries', 'step', 'tab', 'veil', 'cat', 'mine', 'held'];
/** La séance neuve sur la version `doc` (voir l'en-tête) : aucune saisie de la séance `e` n'y passe. */
export function session(e, doc) {
  const cadre = ED.cadreOf(doc);
  return {
    ...Object.fromEntries(KEPT.map(k => [k, e[k]])),
    base: doc,
    cadre,
    cadreAuto: {
      dep: cadre.dep,
      arr: cadre.arr
    },
    pending: false,
    veilHide: ED.veilHidden(doc)
  };
}

/** L'empreinte à ranger dans le brouillon (voir l'en-tête). */
export const printOf = e => e.held ? e.held.print || e.since : undefined;

/** Écrit le texte de la mission sur la version que l'atelier tient (voir l'en-tête) ; changée encore pendant la question, elle est reposée. */
export async function save(e, text) {
  let r;
  do r = await e.held.save(text); while (r.stale && !r.cancelled);
  return !!r.ok;
}

/** Un fichier neuf peut-il s'écrire là (voir l'en-tête) ? Un autre pilote a pu y ranger une mission depuis que l'identifiant est choisi. */
export async function mayWrite(s, path, id) {
  const there = await sure(s.ctx.data, path);
  if (there.why === 'missing') return true;
  if (there.why) {
    s.ctx.notify(`${s.tt(EDTX.saveFailed)} : ${s.tt(READ_TX.unread)}`, 'err');
    return false;
  }
  // la question dit CE QUI est perdu, par son titre quand il se lit ; elle détruit : le départ sur « Annuler » (l'ergonome, 30 déc. 2026)
  const t = (await parseYaml(s.ctx, there.value ?? there.text ?? null)).doc?.title,
    title = typeof t === 'string' ? t.trim().slice(0, 80) : '';
  return !!(await s.ctx.ask([`${id} ${s.tt(TX.exists)}`, title ? s.tt(EDTX.replaceLost, {
    t: title
  }) : s.tt(EDTX.replaceLostAny)], {
    ok: s.tt(EDTX.replaceOk),
    danger: true
  }));
}

let FOLLOWED = null; // le document tenu par la séance à l'écran
/** Un seul document suivi à la fois, celui de la séance à l'écran (voir l'en-tête). */
export function follow(e) {
  const held = e?.held || null;
  if (FOLLOWED !== held) FOLLOWED?.stop();
  FOLLOWED = held;
}
