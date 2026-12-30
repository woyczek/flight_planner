// V3 missions — un fichier lu AVANT d'être réécrit (30 déc. 2026, règle de l'ergonome : un fichier qu'on n'a pas su lire n'est jamais
// réécrit, et « pas pu lire » n'est pas « absent »). Propriétaire : la session « Création de missions ».
//
// Le cadre rend null pour un JSON cassé, un fichier absent et une lecture qui échoue ; ici les trois se distinguent, et un fichier n'est
// absent (« missing ») que si la lecture a répondu que le dépôt ne l'a pas.
//
// API :
//   sure(data, path, patient) → l'enveloppe du cadre { text, value, … } ; sinon { why: 'missing' } ou { why: 'unread', cause } — cause :
//     'offline' | 'limit' | 'queued' | 'toobig' | 'error'. `patient` : une lecture retenue (limite, file) est attendue jusqu'au bout.
//   jsonFile(data, path) → { doc } ; sinon { why: 'missing' | 'unread' | 'broken' } (broken : un texte qui n'est pas du JSON).
//   yamlFile(ctx, path, { registry, max, alias, at }) → { doc } ; sinon { why: 'missing' } ; { why: 'unreadable', err } (YAML invalide, un
//     registre sans liste de missions, ou un fichier qui n'a pas pu être lu : `err` le dit) ; { why: 'late', later } au-delà de WAIT_MS
//     (later : la même réponse, à l'arrivée du fichier).
//   parseYaml(ctx, text, opts) → la même réponse, d'après un texte déjà lu. TX : les mots (la cause d'un refus).
import * as MS from '../../frame/lib/mission.js';

export const TX = {
  unread: ['le fichier n\'a pas pu être lu', 'the file could not be read', 'die Datei konnte nicht gelesen werden',
    'no se pudo leer el archivo'
  ],
  broken: ['fichier illisible', 'file unreadable', 'Datei unlesbar', 'archivo ilegible'],
  noList: ['la liste des missions manque', 'the list of missions is missing', 'die Liste der Missionen fehlt',
    'falta la lista de misiones'
  ]
};

const WAIT_MS = 8000; // attente d'un fichier pas encore sur l'appareil, au-delà : « pas encore sur l'appareil », la lecture continue
const HELD = ['limit', 'queued']; // une lecture retenue par le cadre, qui la reprend seul

/** L'enveloppe d'un fichier, ou pourquoi il n'y en a pas (voir l'en-tête). Jamais d'exception. */
export async function sure(data, path, patient = false) {
  let cause = 'error';
  try {
    for (let i = 0; i < 4; i++) {
      const r = await data.read(path, {
        wait: true,
        detail: true
      });
      if (!r) return {
        why: 'missing'
      };
      if (!r.unreadable) return r;
      cause = r.why;
      if (!patient || !HELD.includes(cause)) break;
      // la même lecture, attendue jusqu'au bout ; sans réponse, la question est reposée : « absent » ou « pas pu lire »
      const late = await data.read(path, {
        wait: true
      });
      if (late) return late;
    }
  } catch {
    // une lecture qui lève n'a rien répondu
  }
  return {
    why: 'unread',
    cause
  };
}

/** Un document JSON du dépôt (voir l'en-tête). */
export async function jsonFile(data, path) {
  const r = await sure(data, path);
  if (r.why) return r;
  const doc = r.value ?? null;
  if (doc !== null) return {
    doc
  };
  return {
    why: String(r.text ?? '').trim() ? 'broken' : 'missing' // un fichier vide ne tient rien
  };
}

/** Un fichier YAML du dépôt, lu en attendant le réseau s'il n'est pas encore sur l'appareil (data.get rendait null tout de suite : la
 *  plupart des missions se disaient « illisibles » sur un appareil neuf). Voir l'en-tête. */
export async function yamlFile(ctx, path, opts = {}) {
  const job = sure(ctx.data, path, true).then(r => r.why === 'missing' ? r : r.why ? {
      why: 'unreadable',
      err: ctx.t(TX.unread)
    } : parseYaml(ctx, r.value ?? r.text ?? null, opts)),
    late = Symbol('late'),
    first = await Promise.race([job, new Promise(res => setTimeout(() => res(late), WAIT_MS))]);
  return first === late ? {
    why: 'late',
    later: job
  } : first;
}

/** Le document d'un texte YAML (js-yaml du cadre, chargé une fois) : { doc }, { why: 'missing' } sans texte, { why: 'unreadable', err }. */
export async function parseYaml(ctx, text, {
  registry = false,
  max = MS.NODES_MAX,
  alias,
  at
} = {}) {
  const seen = doc => registry && !Array.isArray(doc?.missions) ? {
    why: 'unreadable',
    err: ctx.t(TX.noList) // un texte qui se lit sans être un registre (coupé avant sa liste) : le réécrire effacerait ce qu'il était
  } : {
    doc
  };
  if (text && typeof text === 'object') return seen(text);
  if (typeof text !== 'string' || !text.trim()) return {
    why: 'missing'
  };
  try {
    if (!globalThis.jsyaml) await import(new URL('../../frame/lib/js-yaml.min.js', import.meta.url).href);
    // SOG-0522 (Sécurisation) : au schéma CORE, comme l'atelier — une date non quotée reste un texte (le lecteur et la réécriture du
    // registre l'attendent), aucune étiquette !!set, !!binary ni clé de fusion « << » n'est construite ; une étiquette inconnue lève :
    // « fichier illisible », dit à sa ligne
    const doc = globalThis.jsyaml.load(text, {
      schema: globalThis.jsyaml.CORE_SCHEMA
    });
    // audit 186 : un registre ou une mission à ancres YAML (n'importe quel pilote écrit le dépôt) se dit illisible, et n'est donc jamais
    // réécrit (le registre ne se réécrit pas quand il ne se lit pas : regPut, edRegister)
    if (MS.shapeOf(doc, max)) return {
      why: 'unreadable',
      err: alias ? ctx.t(alias) : 'YAML aliases'
    };
    return seen(doc);
  } catch (e) {
    const line = Number.isInteger(e?.mark?.line) ? e.mark.line + 1 : 0,
      reason = String(e?.reason || e?.message || e).split('\n')[0].slice(0, 120);
    return {
      why: 'unreadable',
      err: line && at ? ctx.t(at, {
        l: line,
        r: reason
      }) : line ? `${line}: ${reason}` : reason
    };
  }
}
