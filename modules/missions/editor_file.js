// V3 missions — le FICHIER de la mission dans l'atelier : le lecteur YAML chargé une fois, le fichier lu et refusé quand il ne se réécrit
// pas sans risque. Sorti d'editor_view.js le 30 déc. 2026 (cas I65 : son plafond ne monte jamais) ; propriétaire : la session « Création de missions ».
//
// API :
//   init({ TX }) : les textes du module (editor_view.js les passe : ceux de module.js).
//   yamlReady() → le lecteur (globalThis.jsyaml) dès qu'il est là ; yaml() : le même chargement, sans l'attendre, jamais d'exception.
//   parse(s, v) → { doc } ou { err } : la valeur lue par la couche de données (un texte, ou un document déjà analysé), en schéma CORE ;
//     read(s, path) → { doc, pending } ou { err } : le fichier lu (le réseau attendu s'il n'est pas encore sur l'appareil), par la même règle.
import * as ADD from './add.js';
import * as ED from './editor.js';

let TX;

/** Reçoit les textes du module (voir l'en-tête). */
export function init(tools) {
  TX = tools.TX;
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
