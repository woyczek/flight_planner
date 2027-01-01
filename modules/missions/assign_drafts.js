// V3 missions — les affectations gardées en brouillon (SOG-1016) : préparées une à une dans « Affecter cette mission », lues ensemble dans
// « À affecter » (Coordination), enregistrées en une fois. Propriétaire : la session « Création de missions ». Ni page, ni note : ce fichier
// lit et écrit par le cadre (ctx.data), il rend ce qu'il a fait ou pourquoi il ne l'a pas fait, et les mots pour le dire.
//
// Le fichier DRAFTS est sur cet appareil seulement (meta.js : policy 'cache', et device/ ne s'envoie jamais) : { drafts: [brouillon…] }. Un
// brouillon garde la SAISIE, telle que le formulaire la rend et que assign.js check la relit, et ce que check demande de la mission :
//   { id, at, mission: { id, title, departure, types, teams (leur nombre) }, form: { pilot, callsign, date, time, type, … } }
// jamais une ligne finie : qui affecte et quand se lisent à l'enregistrement. Il porte des trigrammes : une donnée personnelle, et une entrée
// non fiable comme une autre (relue par own(), bornée, repassée par check ; un brouillon qui ne se relit pas n'est pas listé, et la prochaine
// écriture l'ôte). Un brouillon par pilote et par mission : le second remplace le premier.
//
// API (ctx : { data, identity, t } — celui du module qui appelle ; il déclare les deux fichiers dans son meta.js) :
//   DRAFTS : le chemin, à suivre par ctx.data.watch. DRAFTS_MAX : tant de brouillons au plus (au-delà : error 'full', rien n'est perdu).
//   draftsOf(doc) → [brouillon] : pur ; chaque brouillon avec `value`, la saisie validée (celle de check), du plus ancien au plus récent.
//   readDrafts(data) → { drafts, why } : why : '' ; 'drafts' quand le fichier n'a pas pu être lu (drafts : []).
//   keepDraft(ctx, { mission, form, id? }) → { draft, undo } ou { error, why? } : « Garder en brouillon » ; id : le brouillon rouvert, remplacé
//     même si le pilote a changé. error 'input' : la saisie refusée, why le champ (celui de check).
//   dropDraft(ctx, id) → { draft, undo } ou { error } ('gone' : il n'y est plus).
//   linesOf({ mission, value }, { by, now }) → { line, convoy } ou { error: 'line' } : ce qu'« Affecter » écrit (convoy : null, ou la ligne du
//     convoyeur). withDrafts(doc, drafts, except = '') → une copie de l'index où les brouillons sont posés, sauf celui-là : pour juger un
//     brouillon contre tous les autres avec les règles d'une affectation enregistrée. Pures, rien n'est écrit.
//   saveDrafts(ctx, ids) → { saved: [brouillon], refused: [{ id, draft, why, v }], error, undo } : « Enregistrer ». L'index relu une fois, toutes
//     les lignes posées, UNE écriture, puis les brouillons enregistrés ôtés. La mission est relue avant : un type, une équipe ou un départ qu'elle
//     n'a plus refuse son brouillon, qui reste (sans réponse du dépôt, ce que le brouillon en gardait sert). error : rien n'est enregistré, sauf
//     'left' (tout est enregistré, les brouillons n'ont pas pu être ôtés : les enregistrer encore ne change rien).
//   undo() → { error } ('' : fait) : tout ou rien ; 'changed' quand une ligne a changé depuis. Absent quand rien n'a été écrit.
//   saveEntries(ctx, entries) → { saved, refused, error, doc, steps, updated } : le cœur de l'écriture, pour « Affecter » ({ id: '', mission, form }) ;
//     was : la ligne d'une affectation rouverte (assign.js editOf), error 'changed' quand le fichier ne la tient plus telle quelle ; seuls les
//     champs changés le sont dans cette ligne (assign.js edited, SOG-1038). same : rien n'avait changé, rien n'est écrit.
//     whole : tout ou rien, une seule refusée et rien n'est écrit (saved : [], refused : celles qui bloquent).
//   saveMoves(ctx, [{ was, form }]) → { saved, refused: [{ id, draft, why, v }], error, detail?, doc, steps, undo? } : « déplacer un vol »
//     (Coordination) : des affectations enregistrées changent d'heure, ensemble ou pas du tout, UNE écriture, celle d'« Affecter ». was et form
//     viennent d'editOf ; de form, seules les heures sont prises (HOURS : date, time, end, ferryTime), tout le reste est relu de was. La mission
//     est relue du dépôt ; sans réponse, la ligne elle-même dit ce qu'on en sait. draft : l'entrée telle que reçue. Le jour d'une heure est celui
//     de hourOf (assign.js), à dire à l'écran : l'écart en jours du fichier s'il en tient un, sinon le lendemain ou la veille.
//   readIndexSure(ctx) → { doc } ou { error, detail } ; putIndex(ctx, doc) → { error, detail } : l'index relu pour une écriture, puis écrit.
//   undoWith(ctx, doc, back, away) → { error } : défaire un enregistrement sans jamais perdre ses brouillons.
//   errorText(tt, error, detail) et refusalText(tt, { why, v }) → le texte à dire. FAIL, REFUSED : leurs mots, en quatre langues.
import * as A from './assign.js';
import {
  cut,
  TYPE
} from './assigned.js';
import {
  own
} from '../../frame/lib/untrusted.js';
import {
  midOf,
  readMission
} from '../../frame/lib/mission.js';
import {
  sure,
  yamlFile,
  TX as READ_TX
} from './sure_read.js';

export const DRAFTS = 'device/missions/assign_drafts.json',
  DRAFTS_MAX = 100;
const INDEX = 'missions/affectations.json',
  ID = /^[a-z0-9]{6,20}$/,
  FORM = ['pilot', 'callsign', 'date', 'time', 'type', 'registration', 'team', 'standby', 'notice', 'end', 'ferry', 'ferryFrom',
    'ferryTime',
    'ferryPilot'
  ];

/** Ce qui arrête une écriture. */
export const FAIL = {
  shape: ['Le fichier des affectations est illisible : rien n\'a été écrit.',
    'The assignments file cannot be read: nothing was written.',
    'Die Datei der Zuweisungen ist unlesbar: nichts wurde geschrieben.',
    'El archivo de asignaciones es ilegible: no se ha escrito nada.'
  ],
  size: ['Le fichier des affectations a plus de 2 000 lignes : rien n\'a été écrit.',
    'The assignments file has more than 2,000 lines: nothing was written.',
    'Die Datei der Zuweisungen hat mehr als 2 000 Zeilen: nichts wurde geschrieben.',
    'El archivo de asignaciones tiene más de 2 000 líneas: no se ha escrito nada.'
  ],
  changed: ['Cette affectation a changé depuis : rien n\'a été écrit.', 'This assignment has changed since: nothing was written.',
    'Diese Zuweisung hat sich inzwischen geändert: nichts wurde geschrieben.',
    'Esta asignación ha cambiado desde entonces: no se ha escrito nada.'
  ],
  write: ['L\'affectation n\'a pas pu être enregistrée : {e}', 'The assignment could not be saved: {e}',
    'Die Zuweisung konnte nicht gespeichert werden: {e}', 'No se pudo guardar la asignación: {e}'
  ],
  trigram: ['Aucun trigramme sur cet appareil : rien n\'a été écrit.', 'No trigram on this device: nothing was written.',
    'Kein Trigramm auf diesem Gerät: nichts wurde geschrieben.', 'Ningún trigrama en este dispositivo: no se ha escrito nada.'
  ],
  // les brouillons eux-mêmes
  drafts: ['Les brouillons n’ont pas pu être lus ou écrits sur cet appareil.', 'The drafts could not be read or written on this device.',
    'Die Entwürfe konnten auf diesem Gerät nicht gelesen oder geschrieben werden.',
    'No se pudieron leer o escribir los borradores en este dispositivo.'
  ],
  full: ['{n} brouillons au plus : enregistrez-en ou retirez-en.', '{n} drafts at most: save or remove some.',
    'Höchstens {n} Entwürfe: speichern oder entfernen Sie einige.', '{n} borradores como máximo: guarde o retire algunos.'
  ],
  gone: ['Ce brouillon n’existe plus.', 'This draft no longer exists.', 'Diesen Entwurf gibt es nicht mehr.',
    'Este borrador ya no existe.'
  ],
  left: ['Les affectations sont enregistrées, mais leurs brouillons n’ont pas pu être retirés.',
    'The assignments are saved, but their drafts could not be removed.',
    'Die Zuweisungen sind gespeichert, ihre Entwürfe konnten aber nicht entfernt werden.',
    'Las asignaciones están guardadas, pero no se pudieron retirar sus borradores.'
  ]
};
/** Pourquoi un brouillon n'a pas été enregistré : la suite de « Pas enregistrée : ». */
export const REFUSED = {
  type: ['la mission n’a plus le type {y}.', 'the mission no longer has the type {y}.', 'Die Mission hat das Muster {y} nicht mehr.',
    'la misión ya no tiene el tipo {y}.'
  ],
  team: ['la mission n’a plus cette équipe.', 'the mission no longer has this team.', 'Die Mission hat dieses Team nicht mehr.',
    'la misión ya no tiene este equipo.'
  ],
  ferryTo: ['la mission n’a plus de terrain de départ.', 'the mission no longer has a departure airfield.',
    'Die Mission hat keinen Startplatz mehr.', 'la misión ya no tiene aeródromo de salida.'
  ],
  // une affectation enregistrée qu'on déplace (saveMoves) : il n'y a pas de brouillon à rouvrir
  entry: ['une donnée de l’affectation manque ou ne se relit pas : ouvrez-la pour la corriger.',
    'something in the assignment is missing or cannot be read: open it to correct it.',
    'eine Angabe der Zuweisung fehlt oder ist nicht lesbar: öffnen Sie sie, um sie zu korrigieren.',
    'falta un dato de la asignación o no se puede leer: ábrala para corregirlo.'
  ],
  input: ['la saisie ne se relit plus : rouvrez le brouillon.', 'the entry can no longer be read: open the draft again.',
    'Die Eingabe ist nicht mehr lesbar: öffnen Sie den Entwurf erneut.', 'los datos ya no se pueden leer: abra de nuevo el borrador.'
  ]
};

export const errorText = (tt, error, detail = '') => error === 'unread' ? tt(FAIL.write, {
  e: tt(READ_TX.unread)
}) : tt(FAIL[error] || FAIL.write, {
  e: detail || error,
  n: DRAFTS_MAX
});
export const refusalText = (tt, r) => tt(REFUSED[r?.why] || REFUSED.input, r?.v || {});

/** Ce que check demande de la mission. */
const rulesOf = m => ({
  types: m.types,
  teams: m.teams >= 2 ? m.teams : 0,
  departure: m.departure
});

/** La mission d'un brouillon, bornée ; `teams` : leur nombre, ou la liste de leurs noms (visibleOf). null sans identifiant. */
function missionOf(m) {
  const id = midOf(own(m, 'id')),
    types = own(m, 'types'),
    teams = own(m, 'teams'),
    n = Array.isArray(teams) ? teams.length : teams;
  return id ? {
    id,
    title: cut(own(m, 'title'), 120),
    departure: cut(own(m, 'departure'), 12),
    types: (Array.isArray(types) ? types : []).slice(0, 20).filter(t => typeof t === 'string' && TYPE.test(t)),
    teams: Number.isInteger(n) && n > 0 ? Math.min(n, 25) : 0
  } : null;
}

const formOf = f => Object.fromEntries(FORM.map(k => [k, cut(own(f, k), 40)]));
const keyOf = d => `${d.mission.id}|${d.value.pilot}`;

/** Un brouillon relu, ou null. */
function draftOf(x) {
  const id = own(x, 'id'),
    at = Date.parse(cut(own(x, 'at'), 30)),
    mission = missionOf(own(x, 'mission')),
    form = formOf(own(x, 'form')),
    c = mission && A.check(form, rulesOf(mission));
  return c?.ok && typeof id === 'string' && ID.test(id) ? {
    id,
    at: new Date(Number.isFinite(at) ? at : 0).toISOString(),
    mission,
    form,
    value: c.value
  } : null;
}

export function draftsOf(doc) {
  try {
    const list = own(doc, 'drafts'),
      byKey = new Map();
    for (const x of Array.isArray(list) ? list.slice(0, DRAFTS_MAX) : []) {
      const d = x && typeof x === 'object' && !Array.isArray(x) ? draftOf(x) : null;
      if (d && ![...byKey.values()].some(y => y.id === d.id)) byKey.set(keyOf(d), d); // le dernier écrit de sa clé
    }
    return [...byKey.values()].sort((a, b) => a.at < b.at ? -1 : a.at > b.at ? 1 : 0);
  } catch {
    return []; // un accesseur qui lève : rien n'est listé
  }
}

/** Le fichier des brouillons : ce qu'il tient, et son texte (la condition de l'écriture). */
async function held(data) {
  const r = await sure(data, DRAFTS);
  if (r.why && r.why !== 'missing') return {
    drafts: [],
    why: 'drafts'
  };
  const text = r.why ? null : r.text ?? null,
    doc = r.why ? null : r.value ?? null;
  return {
    drafts: draftsOf(doc),
    text,
    why: String(text ?? '').trim() && !Array.isArray(own(doc, 'drafts')) ? 'drafts' : '' // un texte que personne ne lit n'est pas réécrit
  };
}
export const readDrafts = async data => {
  const {
    drafts,
    why
  } = await held(data);
  return {
    drafts,
    why
  };
};

/** Change les brouillons : `fn(liste)` rend la liste à écrire, ou un texte (l'erreur). Relu et recommencé si un autre onglet a écrit entre la
 *  lecture et l'écriture. → { error } ('' : écrit). */
async function change(data, fn) {
  try {
    for (let i = 0; i < 4; i++) {
      const now = await held(data);
      if (now.why) return {
        error: now.why
      };
      const list = fn(now.drafts);
      if (typeof list === 'string') return {
        error: list
      };
      if (list.length > DRAFTS_MAX) return {
        error: 'full'
      };
      const r = await data.put(DRAFTS, {
        drafts: list.map(({
          value: _,
          ...d
        }) => d)
      }, {
        expect: {
          text: now.text
        }
      });
      if (!r?.stale) return {
        error: ''
      };
    }
  } catch {
    // le stockage de l'appareil refuse
  }
  return {
    error: 'drafts'
  };
}

/** `back` remis parmi `list`, sauf celui dont la place est prise depuis (le même pilote sur la même mission). */
const withBack = (list, back) => [...list, ...back.filter(d => !list.some(x => x.id === d.id || keyOf(x) === keyOf(d)))];

const newId = () => [...crypto.getRandomValues(new Uint8Array(12))].map(b => (b % 36).toString(36)).join('');

export async function keepDraft(ctx, {
  mission,
  form,
  id = ''
} = {}) {
  const m = missionOf(mission),
    f = formOf(form),
    c = m ? A.check(f, rulesOf(m)) : {
      ok: false,
      why: 'mission'
    };
  if (!c.ok) return {
    error: 'input',
    why: c.why
  };
  let draft = null,
    out = [];
  const r = await change(ctx.data, list => {
    const old = list.find(x => x.id === id);
    draft = {
      id: old ? old.id : newId(),
      at: old ? old.at : new Date().toISOString(), // rouvert : il garde son adresse et sa place
      mission: m,
      form: f,
      value: c.value
    };
    out = list.filter(x => x.id === draft.id || keyOf(x) === keyOf(draft));
    return [...list.filter(x => !out.includes(x)), draft];
  });
  return r.error ? r : {
    draft,
    undo: () => change(ctx.data, list => {
      const mine = list.find(x => x.id === draft.id);
      return !mine || JSON.stringify(mine) !== JSON.stringify(draft) ? 'gone' : withBack(list.filter(x => x !== mine), out);
    })
  };
}

export async function dropDraft(ctx, id) {
  let draft = null;
  const r = await change(ctx.data, list => {
    draft = list.find(x => x.id === id) || null;
    return draft ? list.filter(x => x !== draft) : 'gone';
  });
  return r.error ? r : {
    draft,
    undo: () => change(ctx.data, list => withBack(list, [draft]))
  };
}

export function linesOf({
  mission,
  value
}, opts) {
  const line = A.lineOf(mission, value, opts),
    other = value?.ferry?.pilot && value.ferry.pilot !== value.pilot, // un autre convoyeur : sa ligne `convoyage`
    convoy = other ? A.convoyLineOf(mission, value, opts) : null;
  return line && (!other || convoy) ? {
    line,
    convoy
  } : {
    error: 'line'
  };
}

export function withDrafts(doc, drafts, except = '') {
  const opts = {
    by: 'AAA', // jamais écrit : la copie ne sert qu'à juger
    now: Date.now()
  };
  let cur = doc;
  for (const d of drafts) {
    const l = d.id === except ? null : linesOf(d, opts),
      r = l && !l.error ? A.affected(cur, l, opts) : null;
    if (r?.doc) cur = r.doc;
  }
  return cur;
}

/** L'index relu pour une écriture. Le cadre rend null pour un JSON cassé comme pour un fichier absent : c'est son TEXTE qui les distingue. Un
 *  texte que personne ne lit (coupé, marqueurs de fusion) n'est jamais remplacé (30 déc. 2026, N407) ; un fichier absent s'écrit. Une copie que
 *  cet appareil ne tient pas est attendue un instant ; sans réponse, la ligne s'écrit et le cadre réunit les deux fichiers à la synchronisation
 *  (meta.js, `keyed`). */
export async function readIndexSure(ctx) {
  let doc;
  try {
    const got = await ctx.data.read(INDEX, {
      wait: true,
      detail: true
    });
    // trop gros, ou une lecture qui a échoué : rien n'est écrit ; hors ligne, une limite, la file : la ligne s'écrit
    if (got?.unreadable && !['offline', 'limit', 'queued'].includes(got.why)) return {
      error: 'unread'
    };
    doc = got?.value ?? null;
    if (doc === null && String(got?.text ?? '').trim()) return {
      error: 'shape'
    };
  } catch (e) {
    return {
      error: 'write',
      detail: String(e?.message || e).slice(0, 120)
    };
  }
  const r = A.readIndex(doc);
  return r.ok ? {
    doc
  } : {
    error: r.why
  };
}

export async function putIndex(ctx, doc) {
  try {
    await ctx.data.put(INDEX, doc);
  } catch (e) {
    return {
      error: 'write',
      detail: String(e?.message || e).slice(0, 120)
    };
  }
  // les autres appareils (le pilote affecté) le liront à leur synchronisation : un passage demandé tout de suite (drawers_view.js)
  Promise.resolve().then(() => ctx.data.sync?.()).catch(() => {});
  return {
    error: ''
  };
}

/** La mission telle que le dépôt la tient aujourd'hui (sa partie visible), ou ce que le brouillon en gardait quand elle ne se lit pas. */
async function missionNow(ctx, paths, kept) {
  const file = `/mission${kept.id}.yaml`.toUpperCase(),
    path = paths.find(p => typeof p === 'string' && p.toUpperCase().endsWith(file));
  if (!path) return kept;
  const got = await yamlFile(ctx, path).catch(() => null);
  return missionOf(got?.doc ? A.visibleOf(kept.id, readMission(got.doc)) : null) || kept;
}

/** Une saisie contre la mission d'aujourd'hui : { mission, value }, ou { why, v }. */
function judged(mission, form) {
  const c = A.check(form, rulesOf(mission));
  if (!c.ok) return {
    why: ['type', 'ferryTo'].includes(c.why) ? c.why : 'input',
    v: {
      y: form.type
    }
  };
  // check lit une équipe inconnue comme « aucune » : ici, l'affectation changerait sans un mot
  return form.team && !c.value.team ? {
    why: 'team',
    v: {}
  } : {
    mission,
    value: c.value
  };
}

/** Les lignes d'une saisie neuve, ou { why, v }. */
function fromEntry(x, opts) {
  const j = judged(x.mission, x.form),
    l = j.why ? j : linesOf(j, opts);
  return l.error ? {
    why: 'input'
  } : l;
}

/** Les lignes d'une affectation rouverte (assign.js edited), ou { why, v } ; `whole` : déplacée, un type ou une équipe que la mission n'a plus la
 *  refuse aussi (Coordination le demande ; la feuille, elle, enregistre ce que personne n'a touché). */
function rewritten(doc, x, opts, whole) {
  const {
    type,
    team
  } = x.form,
    rules = rulesOf(x.mission),
    lost = x.why || (!whole ? '' : type && !rules.types.includes(type) ? 'type' : team && team.charCodeAt(0) - 65 >= rules.teams ? 'team' :
      ''),
    l = lost ? {
      why: lost
    } : A.edited(doc, x.was, rules, x.form, {
      ...opts,
      alone: whole // « déplacer un vol » donne lui-même toutes les affectations d'un convoyage commun
    });
  return l.why ? {
    why: ['type', 'team', 'ferryTo'].includes(l.why) ? l.why : 'entry',
    v: {
      y: type
    }
  } : l;
}

export async function saveEntries(ctx, entries, {
  whole = false
} = {}) {
  const stopped = why => ({
      saved: [],
      refused: [],
      ...why
    }),
    by = A.meOf(ctx.identity?.trigram);
  if (!by) return stopped({
    error: 'trigram'
  });
  const got = await readIndexSure(ctx);
  if (got.error) return stopped(got);
  if (entries.some(x => x.was && !A.isStill(got.doc, x.was))) return stopped({
    error: 'changed' // rouverte ici, changée ou retirée ailleurs
  });
  const opts = {
      by,
      now: Date.now()
    },
    out = {
      saved: [],
      refused: [],
      error: '',
      doc: got.doc,
      steps: [],
      updated: false
    };
  for (const x of entries) {
    const l = x.was ? rewritten(out.doc, x, opts, whole) : fromEntry(x, opts);
    if (l.why) {
      out.refused.push({
        id: x.id,
        draft: x,
        why: l.why,
        v: l.v || {}
      });
      continue;
    }
    const r = A.affected(out.doc, l, opts);
    if (r.error) return stopped({
      error: r.error === 'line' ? 'write' : r.error
    });
    out.doc = r.doc;
    out.updated = r.updated;
    out.steps.push(...r.steps);
    out.saved.push(x);
  }
  if (whole && out.refused.length) return stopped({
    error: '',
    refused: out.refused
  });
  if (!out.saved.length) return out;
  // rien touché : le fichier dit déjà tout, il n'est pas réécrit
  if (entries.every(x => x.was) && out.steps.every(st => st.wrote === st.before)) return {
    ...out,
    same: true
  };
  const put = await putIndex(ctx, out.doc);
  return put.error ? stopped(put) : out;
}

/** « Annuler » un enregistrement qui avait pris des brouillons : `back` les remet D'ABORD (le plafond atteint entre-temps : rien n'est défait,
 *  aucune saisie perdue), puis l'index d'avant est écrit ; refusé, `away` les ôte de nouveau. → { error }. */
export async function undoWith(ctx, doc, back, away) {
  const r = await back();
  if (r.error) return r;
  const put = await putIndex(ctx, doc);
  if (put.error) await away();
  return put;
}

/** L'index d'avant des écritures, relu puis défait ligne par ligne : { doc } ou { error }. */
async function undone(ctx, steps) {
  const got = await readIndexSure(ctx);
  if (got.error) return got;
  const r = A.restoredAll(got.doc, steps, {
    now: Date.now()
  });
  return r.error === 'gone' ? {
    error: 'changed'
  } : r;
}

/** Chaque mission relue une fois, toutes ensemble. `kept` : Map id → ce qu'on en sait déjà ; → la même Map, à jour. */
async function missionsNow(ctx, kept) {
  const paths = await Promise.resolve().then(() => ctx.data.list('missions/')).then(l => Array.isArray(l) ? l : []).catch(() => []);
  return new Map(await Promise.all([...kept].map(async ([id, m]) => [id, await missionNow(ctx, paths, m)])));
}

const HOURS = ['date', 'time', 'end', 'ferryTime'];

/** La mission telle qu'une ligne enregistrée la dit : ce qui sert quand le dépôt ne répond pas. */
const missionIn = (was, form) => missionOf({
  id: own(was, 'mission'),
  title: own(was, 'title'),
  departure: own(was, 'departure'),
  types: form.type ? [form.type] : [],
  teams: form.team ? Math.max(2, form.team.charCodeAt(0) - 64) : 0
});
/** Plusieurs lignes de la même mission : les types et les équipes de toutes. */
const joined = (a, b) => a ? {
  ...b,
  types: [...new Set([...a.types, ...b.types])],
  teams: Math.max(a.teams, b.teams)
} : b;

export async function saveMoves(ctx, moves) {
  const list = moves.map(x => {
      const old = A.editOf({
        assignments: [x.was]
      }, x.was);
      return {
        x,
        old: old?.form,
        mission: old && missionIn(x.was, old.form)
      };
    }),
    told = new Map();
  for (const {
      mission: m
    }
    of list)
    if (m) told.set(m.id, joined(told.get(m.id), m));
  const fresh = await missionsNow(ctx, told),
    out = await saveEntries(ctx, list.map(({
      x,
      old,
      mission
    }) => {
      const now = mission && fresh.get(mission.id),
        form = {
          ...old,
          ...Object.fromEntries(HOURS.map(k => [k, own(x.form, k) ?? old?.[k] ?? '']))
        };
      return {
        id: '',
        x,
        was: x.was,
        mission: now || {},
        form,
        ...(now ? {} : {
          why: 'entry'
        })
      };
    }), {
      whole: true
    });
  return {
    ...out,
    saved: out.saved.map(s => s.x),
    refused: out.refused.map(r => ({
      ...r,
      draft: r.draft.x
    })),
    ...(out.saved.length && !out.same ? {
      undo: async () => {
        const r = await undone(ctx, out.steps);
        return r.error ? r : putIndex(ctx, r.doc);
      }
    } : {})
  };
}

export async function saveDrafts(ctx, ids) {
  const now = await held(ctx.data),
    asked = now.drafts.filter(d => ids.includes(d.id));
  if (now.why || !asked.length) return {
    saved: [],
    refused: [],
    error: now.why || 'gone'
  };
  const fresh = await missionsNow(ctx, new Map(asked.map(d => [d.mission.id, d.mission]))),
    out = await saveEntries(ctx, asked.map(d => ({
      ...d,
      mission: fresh.get(d.mission.id)
    }))),
    saved = asked.filter(d => out.saved.some(x => x.id === d.id)),
    same = d => saved.some(x => JSON.stringify(x) === JSON.stringify(d)); // un brouillon changé entre-temps (un autre onglet) reste
  const res = {
    saved,
    refused: out.refused,
    error: out.error,
    ...(out.detail ? {
      detail: out.detail
    } : {})
  };
  if (!saved.length) return res;
  const left = await change(ctx.data, list => list.filter(d => !same(d)));
  return {
    ...res,
    error: left.error ? 'left' : '',
    undo: async () => {
      const r = await undone(ctx, out.steps);
      if (r.error) return r;
      return undoWith(ctx, r.doc, () => change(ctx.data, list => withBack(list, saved)), () => change(ctx.data, list => list.filter(d =>
        !
        same(d))));
    }
  };
}
