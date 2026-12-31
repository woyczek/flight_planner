// modules/aircraft/registry_ask.js — la question au registre français des immatriculations, UNE pour la Flotte (Compagnie › Flotte,
// SOG-0270, SOG-0341) et pour le champ d'aéronef commun de Carburant (frame/lib/aircraft_field.js, crochet host.registry ; l'utilisateur,
// 31 déc. 2026 : « toujours pas de recherche des aéronefs français depuis l'imat ? »). Avec le lanceur du poste : son verbe
// aircraft/registry (regen/job, route déjà déclarée par l'écran ; il lit lui-même le fichier publié quand le poste n'a pas d'export).
// Sans lanceur (le téléphone, le site publié) : registry/fr_immat.json reconstruit comme une entrée non sûre (registry_read.js). Le
// registre ne rend aucun nom de personne (cinq colonnes) ; son type est un LIBELLÉ, rapproché des types de la base locale, jamais deviné.
// L'aéronef choisi depuis le champ est gardé dans la flotte « Personnel » du pilote (pilot/<trigramme>/airline/perso/fleet.json), jamais
// dans celle d'une compagnie.
//
// API :
//   REG_TX : les mots du registre (ceux de la Flotte, une seule définition) ; REG_DATA_HREF : « Le déposer dans Données »
//   regOfQuery(q) → « F-BHHH » d'un texte en forme d'immatriculation, '' sinon ; frenchReg(q) → la forme française complète, '' sinon
//   regKey(args), regText(v, n), regRow(r) : la clé d'une question, un texte borné, une ligne du contrat
//   publishedRegistry(ctx) → Promise<registre reconstruit | null> (lu une fois par contexte ; publishedWhy(ctx) : 'absent' | 'unreadable')
//   askRegistry(ctx, { reg [, prefix] } | { type }) → Promise<{ rows, source, date, truncated } | { absent: true, rows: [] }
//     | { unreadable: true, rows: [] } (la complétion seule ; le lanceur dit sa raison, une chaîne) | null>
//   typeCandidates(ctx, row) → Promise<[{ code, label }]> : les types de la base dont le libellé porte EXACTEMENT un mot du modèle
//   regLabel(tt, row), regDate(lang, d), regSays(tt, lang, row, date) : les mots d'une ligne
//   personalFleetPath(ctx) → le fichier de la flotte « Personnel » du pilote, '' sans trigramme ; personalFleet(ctx) → ses aéronefs lus
//   keepPersonal(ctx, { registration, type }) → Promise<true | false | 'unread'> : l'aéronef écrit dans cette flotte ; 'unread' : le
//     fichier n'a pas pu être lu sur l'appareil (pas encore là, hors ligne, limite), jamais réécrit (Sécurisation, 31 déc. 2026 : une
//     copie faite d'après un fichier pas lu gagnerait le fichier entier à la synchronisation) (un fichier illisible n'est jamais
//     réécrit ; déjà là : rien n'est écrit)
//   createRegistryHook(ctx, { tt, lang, level }) → host.registry(reg) du champ commun
//   createRegistryRowsHook(ctx, { tt, exit }) → host.registryRows(text) : le registre en complétion (« F » et deux à quatre lettres ; l'immatriculation
//     complète : la réponse du crochet de sortie `exit`, une seule question)
import * as RR from './registry_read.js';
import * as FL from './fleet.js';

/** Les mots du registre, dans les quatre langues (SOG-0270 : ceux de la Flotte). */
export const REG_TX = {
  regLine: ['{reg} : {type} (registre français, données du {date})', '{reg}: {type} (French register, data of {date})',
    '{reg}: {type} (französisches Register, Stand {date})', '{reg}: {type} (registro francés, datos del {date})'
  ],
  regNoMaker: ['{model} · constructeur non précisé', '{model} · maker not given', '{model} · Hersteller nicht angegeben',
    '{model} · fabricante no indicado'
  ],
  regAbsent: ['Registre français non déposé sur ce poste.', 'French register not deposited on this workstation.',
    'Französisches Register auf diesem Rechner nicht hinterlegt.', 'Registro francés no depositado en este equipo.'
  ],
  regDataLink: ['Le déposer dans Données', 'Deposit it in Data', 'In Daten hinterlegen', 'Depositarlo en Datos'],
  createReg: ['Créer {reg}', 'Create {reg}', '{reg} anlegen', 'Crear {reg}'],
  // l'ergonome, 31 déc. 2026 : jamais une fin muette après « Recherche dans le registre français… »
  regNotIn: ['{reg} n’est pas dans le registre français (données du {date}).', '{reg} is not in the French register (data of {date}).',
    '{reg} steht nicht im französischen Register (Stand {date}).', '{reg} no está en el registro francés (datos del {date}).'
  ],
  regUnread: ['Le registre français n’a pas pu être lu.', 'The French register could not be read.',
    'Das französische Register konnte nicht gelesen werden.', 'No se pudo leer el registro francés.'
  ],
  // l'ergonome, 31 déc. 2026 : la question part à la sortie du champ ; la réponse attendue, la ligne sous le champ de Carburant
  regWait: ['Recherche dans le registre français…', 'Searching the French register…', 'Suche im französischen Register …',
    'Buscando en el registro francés…'
  ],
  regOne: ['{reg} : {type} · {label} (registre français).', '{reg}: {type} · {label} (French register).',
    '{reg}: {type} · {label} (französisches Register).', '{reg}: {type} · {label} (registro francés).'
  ],
  regTake: ['Prendre {reg}', 'Take {reg}', '{reg} übernehmen', 'Tomar {reg}'],
  // Sécurisation, 31 déc. 2026 : la flotte « Personnel » pas lue sur l'appareil n'est jamais réécrite, et le geste le dit ; {fleet} : son nom
  // dans la langue, lu au catalogue des genres (frame/lib/airline.js KIND_NAMES.perso), jamais recopié ici (l'ergonome, 31 déc. 2026)
  keepUnread: ['{reg} est dans le vol ; pas gardé dans « {fleet} » : cette flotte n’a pas pu être lue sur cet appareil.',
    '{reg} is in the flight; not kept in “{fleet}”: this fleet could not be read on this device.',
    '{reg} ist im Flug; nicht in „{fleet}“ behalten: diese Flotte konnte auf diesem Gerät nicht gelesen werden.',
    '{reg} está en el vuelo; no guardado en «{fleet}»: esta flota no se pudo leer en este dispositivo.'
  ],
  regWhich: ['{reg} : {label} (registre français). Quel type ?', '{reg}: {label} (French register). Which type?',
    '{reg}: {label} (französisches Register). Welcher Typ?', '{reg}: {label} (registro francés). ¿Qué tipo?'
  ],
  // l'entrée de la Flotte dans l'application Compagnie (frame/app.js : « Compagnie », « Flotte »)
  fleetWhere: ['Compagnie › Flotte', 'Company › Fleet', 'Gesellschaft › Flotte', 'Compañía › Flota']
};
/** « Le déposer dans Données » (SOG-0315) : l'écran Données de l'application Maintenance, son pli « Registre français » ouvert. */
export const REG_DATA_HREF = '?app=maintenance#data?registry=1';
/** « Créer F-BHHH — Compagnie › Flotte » : la Flotte ouverte sur la recherche de cette immatriculation (sa ligne du registre et
 *  « Créer à l'identique »). */
export const fleetRegHref = reg => `?app=company#aircraft?view=fleet&reg=${encodeURIComponent(reg)}`;

/** Ce qui a été tapé, mis en forme d'immatriculation quand il en a la forme (« fbhhh » → « F-BHHH ») ; '' sinon. */
export function regOfQuery(q) {
  const t = String(q || '').trim().toUpperCase();
  if (!/^[A-Z0-9-]{3,10}$/.test(t)) return '';
  if (t.includes('-') || /^N\d/.test(t)) return t; // déjà écrite ainsi, ou un N américain (sans tiret)
  return /^[A-Z]{5}$/.test(t) ? `${t[0]}-${t.slice(1)}` : t;
}
/** La forme française complète (« F-BHHH », « fbhhh ») mise en forme, '' pour tout autre texte (Sécurisation, 31 déc. 2026 : le champ
 *  ne demande au registre que sur elle). */
export const frenchReg = q => {
  const m = /^F-?([A-Z]{4})$/.exec(String(q || '').trim().toUpperCase());
  return m ? `F-${m[1]}` : '';
};
/** Une clé de question au registre ; null si la question n'a pas la forme que le verbe accepte (rien n'est alors demandé). */
export function regKey(args) {
  if (args.prefix) return /^F-?[A-Z]{2,4}$/.test(args.reg || '') ? `p:${args.reg.replace(/-/g, '')}` : null;
  if (args.reg) return /^[A-Z0-9 -]{2,12}$/.test(args.reg) ? `r:${args.reg.replace(/-/g, '')}` : null;
  const t = String(args.type || '').trim().toLowerCase().replace(/\s+/g, ' ');
  return t.length >= 3 && t.length <= 60 && /^[\p{L}\p{N}_ .+/-]+$/u.test(t) ? `t:${t}` : null;
}
/** Un texte du registre, borné (une entrée non fiable). */
export const regText = (v, n) => String(v ?? '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n);
/** Une ligne du registre, gardée seulement si son immatriculation en a la forme ; les seuls champs du contrat. */
export function regRow(r) {
  const reg = regText(r?.reg, 12).toUpperCase();
  if (!/^[A-Z0-9-]{2,12}$/.test(reg) || !regText(r.model, 60)) return null; // une ligne sans modèle ne dit rien d'utile
  return {
    reg,
    maker: regText(r.maker, 60),
    model: regText(r.model, 60),
    base: regText(r.base, 40)
  };
}

/** Le registre publié reconstruit, une fois par contexte de montage ; null s'il est absent ou d'une autre forme. Pourquoi il manque
 *  (l'ergonome, 31 déc. 2026 : « pas pu lire » n'est pas « absent ») : 'absent', aucun fichier sur l'appareil ; 'unreadable', un fichier
 *  d'une autre forme ou une lecture qui a échoué. */
const PUB = new WeakMap(),
  WHY = new WeakMap();
export function publishedRegistry(ctx) {
  if (!PUB.has(ctx)) PUB.set(ctx, Promise.resolve().then(() => ctx.data?.get?.(RR.REG_PATH)).then(doc => {
    const reb = RR.rebuildRegistry(doc);
    if (!reb) WHY.set(ctx, doc == null ? 'absent' : 'unreadable');
    return reb;
  }).catch(() => (WHY.set(ctx, 'unreadable'), null)));
  return PUB.get(ctx);
}
export const publishedWhy = ctx => WHY.get(ctx) || '';
/** La réponse du registre publié, dans la forme de celle du verbe ; null sans registre publié lisible. */
async function fromPublished(ctx, args, key) {
  const reb = await publishedRegistry(ctx);
  // la complétion dit pourquoi (pied de liste « non déposé » / « pas pu être lu ») ; la sortie du champ garde « pas pu être lu »
  if (!reb) return args.prefix ? {
    [publishedWhy(ctx) || 'unreadable']: true,
    rows: []
  } : null;
  const models = await Promise.resolve().then(() => ctx.data?.get?.(RR.MODELS_PATH)).then(doc => RR.rebuildModels(doc, reb)).catch(() =>
      null),
    res = RR.lookupRegistry(reb, args.reg ? {
      reg: args.reg,
      prefix: !!args.prefix
    } : {
      type: key.slice(2)
    }, args.reg ? 5 : 50, models);
  return {
    rows: res.rows.map(regRow).filter(Boolean),
    source: RR.REG_CREDIT,
    date: reb.date,
    truncated: res.truncated,
    origin: 'published'
  };
}
/** Une question au registre (voir l'en-tête) ; null : lanceur occupé, réponse illisible ou aucun registre (rien n'est dit). */
export async function askRegistry(ctx, args) {
  const key = regKey(args);
  if (!key) return null;
  if (typeof ctx.launcher?.job !== 'function') return fromPublished(ctx, args, key).catch(() => null);
  try {
    const r = await ctx.launcher.job('regen/job', {
        set: 'aircraft',
        verb: 'registry',
        args: {
          ...(args.reg ? {
            reg: args.reg,
            ...(args.prefix ? {
              prefix: true
            } : {})
          } : {
            type: key.slice(2)
          }),
          limit: args.reg ? 5 : 50
        }
      }),
      x = r?.result;
    if (!x || typeof x !== 'object' || x.ok !== true)
      return null; // un refus (un verbe qui ne connaît pas encore `prefix`) : rien n'est dit
    // BUGS (31 déc. 2026) : `unreadable` porte la RAISON fermée ('pointer', 'link', 'too-big', 'damaged'), jamais `true` ; jamais avec `absent`
    if (x.absent === true || args.prefix && typeof x.unreadable === 'string' && x.unreadable) return {
      [x.absent === true ? 'absent' : 'unreadable']: true,
      rows: []
    };
    return {
      rows: (Array.isArray(x.rows) ? x.rows : []).slice(0, 200).map(regRow).filter(Boolean),
      source: regText(x.source, 80),
      date: /^\d{4}-\d{2}-\d{2}$/.test(String(x.date || '')) ? x.date : '',
      truncated: x.truncated === true
    };
  } catch {
    return null;
  }
}

/** Les types candidats d'une ligne du registre : le code de la base locale dont un mot du modèle (« 172 », « PA-28 ») est EXACTEMENT un
 *  mot du libellé du registre, et dont le nom porte le constructeur du registre ; triés par code. La Flotte n'en prend un que s'il est
 *  seul (« SR22 » ne devient pas « SR22T ») ; le champ commun en propose chacun. */
export async function typeCandidates(ctx, row) {
  const A = await Promise.resolve().then(() => ctx.aerodb?.aircraft?.()).catch(() => null);
  if (typeof A?.searchTypes !== 'function') return [];
  const fold = v => String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, ''),
    // les mots d'un libellé : chacun, et ses morceaux joints par leurs tirets (« PA-28-181 » → PA, PA28, PA28181)
    words = text => new Set(String(text || '').split(/[\s/]+/).flatMap(w => {
      const parts = w.split('-').filter(Boolean);
      return parts.map((_, i) => fold(parts.slice(0, i + 1).join('')));
    }).filter(w => /\d/.test(w) && w.length >= 2)),
    mine = words(row.model),
    maker = fold(String(row.maker || '').split(/\s+/)[0]), // un filtre seulement : le type se lit toujours dans le MODÈLE
    asks = [...new Set(String(row.model || '').split(/[\s/-]+/).map(fold).filter(w => /\d/.test(w) && w.length >= 2))],
    found = new Map();
  for (const q of asks) {
    const hits = await Promise.resolve().then(() => A.searchTypes(q, 20)).catch(() => []) || [];
    for (const h of Array.isArray(hits) ? hits : []) {
      const code = String(h?.code || '').toUpperCase(),
        label = regText(String(h?.label || '').replace(/\s*\([A-Z0-9]{2,4}\)\s*$/, ''), 60);
      if (/^[A-Z][A-Z0-9]{1,3}$/.test(code) && [...words(label)].some(w => mine.has(w)) && (!maker || maker.length < 3 || fold(label)
          .includes(maker))) found.set(code, label);
    }
  }
  return [...found].sort((a, b) => a[0].localeCompare(b[0])).map(([code, label]) => ({
    code,
    label
  }));
}

/** « CESSNA 172 S », le libellé du registre tel quel ; sans constructeur (vidé sous dix aéronefs : un constructeur amateur est une
 *  personne), « RV-7 · constructeur non précisé ». `tt(row, params)` : le traducteur de l'écran. */
export const regLabel = (tt, row) => row.maker ? `${row.maker} ${row.model}`.trim() : tt(REG_TX.regNoMaker, {
  model: row.model || '?'
});
/** La date du registre dite à la façon de la langue (« 01/10/2026 »), « ? » sans date. */
export function regDate(lang, d) {
  if (!d) return '?';
  try {
    return new Date(`${d}T00:00:00Z`).toLocaleDateString(lang || 'fr', {
      timeZone: 'UTC'
    });
  } catch {
    return d;
  }
}
/** « F-BHHH : CESSNA 172 S (registre français, données du 01/10/2026) ». */
export const regSays = (tt, lang, row, date) => tt(REG_TX.regLine, {
  reg: regOfQuery(row.reg) || row.reg,
  type: regLabel(tt, row),
  date: regDate(lang, date)
});

/** Le fichier de la flotte « Personnel » du pilote courant ; '' sans trigramme (rien n'est alors écrit, Sécurisation, 31 déc. 2026). */
export const personalFleetPath = ctx => {
  const t = String(ctx.identity?.trigram || '');
  return /^[A-Z0-9]{2,5}$/.test(t) && t !== 'ANON' ? `pilot/${t}/airline/perso/fleet.json` : '';
};
/** Garde l'aéronef choisi dans la flotte « Personnel » : le fichier relu juste avant ; absent, il est créé ; illisible ou d'une autre
 *  forme, il n'est JAMAIS réécrit ; l'immatriculation déjà là : rien n'est écrit. Vrai si l'aéronef y est (écrit ou déjà là). */
export async function keepPersonal(ctx, {
  registration,
  type
}) {
  const path = personalFleetPath(ctx),
    reg = frenchReg(registration),
    code = String(type || '').toUpperCase();
  if (!path || !reg || !/^[A-Z][A-Z0-9]{1,3}$/.test(code)) return false;
  let r;
  try {
    // attendue jusqu'au dépôt, et dite : « absent » (null) n'est pas « pas pu lire » ({ unreadable })
    r = await ctx.data.read(path, {
      wait: true,
      detail: true
    });
  } catch {
    return 'unread'; // pas lu : jamais réécrit
  }
  if (ctx.signal?.aborted) return false;
  if (r?.unreadable || (r && (r.value === null || r.value === undefined))) return 'unread';
  const file = r ? r.value : null;
  if (file !== null && file !== undefined && (typeof file !== 'object' || Array.isArray(file) || (Object.hasOwn(file, 'aircraft') && !
      Array.isArray(file.aircraft)))) return false;
  if ((file?.aircraft || []).some(a => RR.normReg(a?.registration) === RR.normReg(reg))) return true;
  await ctx.data.put(path, FL.upsert(file || null, {
    registration: reg,
    type: code
  }, {
    by: ctx.identity.trigram
  }));
  return true;
}
/** La flotte « Personnel » du pilote, lue (une vue : registry_read.fleetRead) : [{ registration, type, callsign }], [] sans elle. */
export async function personalFleet(ctx) {
  const path = personalFleetPath(ctx);
  if (!path) return [];
  const file = RR.fleetRead(await Promise.resolve().then(() => ctx.data.get(path)).catch(() => null));
  return (Array.isArray(file?.aircraft) ? file.aircraft : []).filter(a => a.state !== 'retired').slice(0, 200).map(a => ({
    registration: regText(a.registration, 12).toUpperCase(),
    type: /^[A-Z][A-Z0-9]{1,3}$/.test(String(a.type || '').toUpperCase()) ? String(a.type).toUpperCase() : '',
    callsign: Array.isArray(a.callsigns) && /^[A-Z0-9 -]{1,12}$/.test(String(a.callsigns[0] || '').toUpperCase()) ? String(a
        .callsigns[0])
      .toUpperCase() : ''
  })).filter(a => /^[A-Z0-9-]{2,12}$/.test(a.registration));
}

/** Une ligne du registre que la base sait rattacher à un ou plusieurs types : `hits` (une proposition par type candidat) et `line` (la
 *  phrase sous le champ, avec « Prendre » pour un seul) ; null quand aucun type n'est reconnu. La sortie du champ et la complétion
 *  (createRegistryRowsHook) en font les mêmes propositions. */
async function rowAnswer(ctx, tt, row) {
  const codes = await typeCandidates(ctx, row),
    name = regLabel(tt, row);
  if (codes.length) return {
    // la ligne sous le champ quand le pilote l'a quitté (l'ergonome, 31 déc. 2026)
    line: codes.length === 1 ? {
      says: tt(REG_TX.regOne, {
        reg: row.reg,
        type: codes[0].code,
        label: name
      }),
      take: tt(REG_TX.regTake, {
        reg: row.reg
      })
    } : {
      says: tt(REG_TX.regWhich, {
        reg: row.reg,
        label: name
      })
    },
    hits: codes.map(c => ({
      kind: 'aircraft',
      source: 'registry',
      key: `regfr:${row.reg}:${c.code}`,
      registration: row.reg,
      type: c.code,
      // un seul candidat : le libellé du registre ; plusieurs : celui de la base, pour que le choix soit éclairé (l'ergonome)
      label: codes.length === 1 ? name : c.label || name,
      name: c.label || name
    }))
  };
  return null;
}
/** Le crochet host.registry(reg) du champ commun : une question par immatriculation et par montage, posée à la SORTIE du champ (le
 *  champ l'appelle). Rend { hits, says, create, absent } : `hits`, une ligne choisissable par type candidat (source 'registry') ;
 *  `says`, la ligne du registre quand aucun type n'est reconnu, avec `create` (« Créer F-BHHH — Compagnie › Flotte ») ; `absent`, la
 *  phrase et le lien « Données » d'un registre non déposé. Absente du registre : `says` (regNotIn) et `create` ; pas pu être lu : `says`
 *  (regUnread) et `retry` quand une nouvelle question peut aboutir (le champ la repose). Jamais muet (l'ergonome, 31 déc. 2026). */
export function createRegistryHook(ctx, {
  tt
}) {
  const asked = new Map(),
    hook = reg => {
      const r = frenchReg(reg);
      if (!r) return Promise.resolve(null);
      if (!asked.has(r)) asked.set(r, (async () => {
        const v = await askRegistry(ctx, {
          reg: r
        });
        if (!v) {
          asked.delete(r); // la question pourra être reposée
          // jamais muet (l'ergonome, 31 déc. 2026) : « pas pu être lu » ; `retry` (le mot du champ) seulement là où une nouvelle question peut aboutir : un
          // lanceur sur ce poste (sans lui, le registre publié manque sur cet appareil, la reposer ne change rien)
          return {
            says: tt(REG_TX.regUnread),
            ...(typeof ctx.launcher?.job === 'function' ? {
              retry: true
            } : {})
          };
        }
        if (v.absent) return {
          absent: {
            text: tt(REG_TX.regAbsent),
            link: tt(REG_TX.regDataLink),
            href: REG_DATA_HREF
          }
        };
        const row = v.rows.find(x => RR.normReg(x.reg) === RR.normReg(r)),
          create = {
            text: tt(REG_TX.createReg, {
              reg: r
            }),
            where: tt(REG_TX.fleetWhere),
            href: fleetRegHref(r)
          };
        // absente du registre : dit, avec la date des données, et « Créer {reg} — Compagnie › Flotte » (l'ergonome, 31 déc. 2026)
        if (!row) return {
          says: tt(REG_TX.regNotIn, {
            reg: r,
            date: regDate(ctx.lang?.() || 'fr', v.date)
          }),
          create
        };
        return (await rowAnswer(ctx, tt, row)) || {
          says: regSays(tt, ctx.lang?.() || 'fr', row, v.date),
          create
        };
      })());
      return asked.get(r);
    };
  /** « Recherche dans le registre français… », dit là où la réponse viendra. */
  hook.waitText = () => tt(REG_TX.regWait);
  return hook;
}

/** host.registryRows(text) du champ commun : le registre français EN COMPLÉTION (l'utilisateur, 31 déc. 2026 : « il faut le faire en
 *  complétion, pas en appuyant sur entrée. Si le registre manque […], on affiche rapidement le lien pour aller le chercher »). « F » et
 *  deux à quatre lettres (tiret ou non) : les immatriculations qui commencent ainsi, 5 au plus, rendues comme celles de la sortie du
 *  champ (`hits`, et `line` pour l'immatriculation complète) ; `absent` (« non déposé » et le lien « Données ») ; « pas pu être lu »
 *  (`says`, et `retry` avec un lanceur) ; {} pour tout autre texte ou un refus du lanceur (rien n'est dit en frappe). Une réponse
 *  gardée par préfixe ; une réponse qui n'a pas abouti sera redemandée. Le champ pose une question à la fois, la dernière gagne. */
export function createRegistryRowsHook(ctx, {
  tt,
  exit = null
}) {
  const kept = new Map();
  return text => {
    const m = /^F-?([A-Z]{2,4})$/.exec(String(text || '').trim().toUpperCase());
    if (!m) return Promise.resolve({});
    const p = `F-${m[1]}`;
    // l'immatriculation complète : la question de la sortie du champ, posée une fois pour les deux (sa mémoire) ; rien d'autre n'est demandé (le relais, 31 déc. 2026 :
    // une question par préfixe sur un numéro complet ne servait à rien)
    if (m[1].length === 4 && exit) return Promise.resolve(exit(p)).then(v => v || {}, () => ({}));
    if (!kept.has(p)) kept.set(p, (async () => {
      const v = await askRegistry(ctx, {
        reg: p,
        prefix: true
      }).catch(() => null);
      if (!v || v.unreadable) kept.delete(p); // redemandée à la frappe suivante (ou par « Réessayer »)
      if (!v) return {};
      if (v.absent) return {
        absent: {
          text: tt(REG_TX.regAbsent),
          link: tt(REG_TX.regDataLink),
          href: REG_DATA_HREF
        }
      };
      if (v.unreadable) return {
        says: tt(REG_TX.regUnread),
        ...(typeof ctx.launcher?.job === 'function' ? {
          retry: true
        } : {})
      };
      const out = {
        hits: []
      };
      for (const row of v.rows.slice(0, 5)) {
        const a = await rowAnswer(ctx, tt, row);
        if (!a) continue;
        out.hits.push(...a.hits);
        if (m[1].length === 4 && RR.normReg(row.reg) === RR.normReg(p)) out.line = a
          .line; // le texte complet : la sortie ne redemande rien
      }
      return out;
    })());
    return kept.get(p);
  };
}
