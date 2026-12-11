// V3 missions — le suivi d'une mission (SOG-0897, maquette modules/missions/maquette/suivi.md, validée le 11 déc. 2026) : le calcul pur.
// Ni page, ni stockage, ni réseau. Trois sources, toutes NON FIABLES (écrites par n'importe quel pilote ou appareil) :
//   · les comptes rendus publiés (cr/reports/) : leur mission, leur date, leur auteur — ceux de TOUS les pilotes sont montrés dans le suivi ;
//     seuls les miens (ou sans auteur) font « Volée le » ;
//   · MON suivi, dans mon espace personnel : pilot/<TRI>/suivi/<ID>.json { schema, mission, notes, abandonedAt, updated_at } — mes notes
//     et mon abandon, jamais dans un fichier des missions que les autres lisent ;
//   · le suivi du Centre de la V2 (missions/<dossier>/suivi.yaml, ou sa copie dans la ligne du registre) : LU, jamais réécrit ni purgé ;
//     point de départ seulement (Q2 de l'ergonome, 11 déc.).
//
//   crMission(report) → l'identifiant de mission d'un CR ('' sinon) : la partie mission de son numéro (« CRX-003B-1 »), sinon missionNumber.
//   crLine(report, path) → { mission, crId, date, by, authored, path } | null : une ligne du suivi, bornée.
//   linesByMission(lines) → Map id → lignes, la plus récente d'abord.
//   flownMine(lines, me) → Map id → { date, n } : MES vols (ou sans auteur) d'une mission ; la date du dernier.
//   minePath(tri, id) → 'pilot/<TRI>/suivi/<ID>.json' | null.
//   readMine(doc, id) → { notes, abandonedAt, set } : mon suivi lu (set : le fichier existe et nomme cette mission).
//   mineDoc(id, mine, now) → le document à écrire (rien d'autre que ses champs).
//   readV2(src) → { status, flownAt, notes } | null : le suivi de la V2 lu (statut dans une liste fermée, date au format, notes bornées).
//   stateOf({ id, mine, v2, flown }) → { abandoned, abandonedAt, fromV2, v2Status, v2FlownAt } : ce que l'écran dit.
import {
  missionIdOf,
  parseCrId
} from '../report/vocab.js';
import {
  own,
  plain,
  clean
} from '../../frame/lib/untrusted.js';

export const SCHEMA = 1;
export const NOTES_MAX = 500; // signes de « Mes notes » (une ligne, comme la V2)
export const V2_STATUS = ['ordered', 'generated', 'planned', 'flown', 'reported', 'cancelled']; // STATUS de shared/mission_registry.js
const TRI = /^[A-Z]{3}$/,
  MID = /^[A-Z]-\d{3}[A-Z]?$/,
  DAY = /^\d{4}-\d{2}-\d{2}$/,
  CRID = /^CR[A-Z]-[A-Z0-9]{2,5}-\d{1,4}$/;
/** Un texte d'un fichier : visible, replié, coupé. */
const cut = (v, n) => typeof v === 'string' || typeof v === 'number' ? clean(v).slice(0, n) : '';
/** Une date AAAA-MM-JJ (les dix premiers signes d'un texte), '' sinon. */
const dayOf = v => {
  const d = cut(v, 40).slice(0, 10);
  return DAY.test(d) ? d : '';
};

/** L'identifiant de mission d'un CR (voir l'en-tête) ; un ancien enregistrement qui portait la mission elle-même est encore lu. */
export function crMission(m) {
  const md = plain(own(m, 'metadata')) || {},
    id = cut(own(md, 'missionId'), 40),
    out = parseCrId(id)?.mission || missionIdOf(cut(own(md, 'missionNumber'), 40)) || missionIdOf(id) || missionIdOf(cut(own(m, 'mission'), 40));
  return MID.test(out) ? out : '';
}

/** Une ligne du suivi (voir l'en-tête) : le numéro du CR s'il a sa forme, la date si elle en est une, le trigramme s'il en est un ;
 *  rien d'inventé (un CR sans trigramme garde sa ligne, sans nom). null pour un CR sans mission. */
export function crLine(m, path = '') {
  const mission = crMission(m);
  if (!mission) return null;
  const md = plain(own(m, 'metadata')) || {},
    crId = cut(own(md, 'missionId'), 40).toUpperCase(),
    by = cut(own(m, 'by') || own(md, 'reportedBy'), 8).toUpperCase();
  return {
    mission,
    crId: CRID.test(crId) ? crId : '',
    date: dayOf(own(md, 'date')),
    by: TRI.test(by) ? by : '',
    authored: !!by, // un auteur écrit, même hors forme : le CR n'est pas « sans auteur »
    path: typeof path === 'string' ? path.slice(0, 200) : ''
  };
}

/** Les lignes par mission, la plus récente d'abord (date, puis numéro de vol), une ligne par chemin. */
export function linesByMission(lines) {
  const out = new Map(),
    seen = new Set();
  for (const l of Array.isArray(lines) ? lines : []) {
    if (!l?.mission || l.path && seen.has(l.path)) continue;
    if (l.path) seen.add(l.path);
    if (!out.has(l.mission)) out.set(l.mission, []);
    out.get(l.mission).push(l);
  }
  const n = l => +(/-(\d+)$/.exec(l.crId)?.[1] || 0);
  for (const a of out.values()) a.sort((x, y) => y.date.localeCompare(x.date) || n(y) - n(x));
  return out;
}

/** MES vols d'une mission (les miens, ou sans auteur, quand je n'ai pas de trigramme : tous) : { date du dernier, nombre }. Une date
 *  vide ne remplace jamais une date connue ; le CR d'un autre pilote ne compte pas (décision de l'ergonome, 11 déc. 2026). */
export function flownMine(lines, me = '') {
  const out = new Map(),
    t = String(me || '').toUpperCase();
  for (const l of Array.isArray(lines) ? lines : []) {
    if (!l?.mission || t && l.authored && l.by !== t) continue;
    const was = out.get(l.mission);
    out.set(l.mission, {
      date: was && was.date > l.date ? was.date : l.date,
      n: (was?.n || 0) + 1
    });
  }
  return out;
}

/** Le chemin de MON suivi d'une mission, ou null (jamais un chemin pris tel quel). */
export function minePath(tri, id) {
  const t = String(tri || '').toUpperCase(),
    m = String(id || '').toUpperCase();
  return TRI.test(t) && MID.test(m) ? `pilot/${t}/suivi/${m}.json` : null;
}

/** Mon suivi lu (voir l'en-tête) : un fichier qui nomme une autre mission, ou n'est pas un objet, ne compte pas. */
export function readMine(doc, id) {
  const d = plain(doc);
  if (!d || cut(own(d, 'mission'), 40).toUpperCase() !== String(id || '').toUpperCase()) return {
    notes: '',
    abandonedAt: '',
    set: false
  };
  return {
    notes: cut(own(d, 'notes'), NOTES_MAX),
    abandonedAt: dayOf(own(d, 'abandonedAt')),
    set: true
  };
}

/** Le document de mon suivi, à écrire : ses champs seulement, bornés. */
export function mineDoc(id, mine, now = new Date().toISOString()) {
  return {
    schema: SCHEMA,
    mission: String(id || ''),
    notes: cut(mine?.notes, NOTES_MAX),
    abandonedAt: dayOf(mine?.abandonedAt),
    updated_at: String(now)
  };
}

/** Le suivi de la V2 (suivi.yaml lu, ou la ligne du registre qui en garde la copie) : statut dans la liste fermée, « Volée le » au
 *  format, notes bornées ; null quand rien n'est dit. */
export function readV2(src) {
  const d = plain(src);
  if (!d) return null;
  const st = cut(own(d, 'status'), 20),
    out = {
      status: V2_STATUS.includes(st) ? st : '',
      flownAt: dayOf(own(d, 'flownAt')),
      notes: cut(own(d, 'notes'), NOTES_MAX)
    };
  return out.status || out.flownAt || out.notes ? out : null;
}

/** Ce que l'écran dit d'une mission (voir l'en-tête). Mon suivi, s'il existe, l'emporte sur la V2 : « Reprendre » efface l'abandon venu
 *  de la V2 pour moi, sans toucher la V2. Une mission volée n'est jamais dite abandonnée. */
export function stateOf({
  mine = null,
  v2 = null,
  flown = null
} = {}) {
  const v2Ab = v2?.status === 'cancelled',
    set = !!mine?.set,
    abandonedAt = set ? mine.abandonedAt : '',
    flownAny = !!flown || !!v2?.flownAt,
    abandoned = !flownAny && (set ? !!abandonedAt : v2Ab);
  return {
    abandoned,
    abandonedAt: abandoned ? abandonedAt : '',
    fromV2: abandoned && !set,
    v2Status: v2?.status || '',
    v2FlownAt: !flown && v2?.flownAt ? v2.flownAt : ''
  };
}
