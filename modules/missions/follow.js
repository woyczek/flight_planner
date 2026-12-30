// V3 missions — le suivi d'une mission (SOG-0897, maquette modules/missions/maquette/suivi.md, validée le 11 déc. 2026) : le calcul pur.
// Ni page, ni stockage, ni réseau. Trois sources, toutes NON FIABLES (écrites par n'importe quel pilote ou appareil) :
//   · les comptes rendus publiés (cr/reports/) : leur mission, leur date, leur auteur — ceux de TOUS les pilotes sont montrés dans le suivi ;
//     seuls les miens font « Volée le » (un CR sans trigramme valide ne compte pour personne, Sécurisation, 11 déc.) ;
//   · MON suivi, dans mon espace personnel : pilot/<TRI>/suivi/<ID>.json { schema, mission, notes, abandonedAt, updated_at } — mes notes
//     et mon abandon, jamais dans un fichier des missions que les autres lisent ;
//   · le suivi du Centre de la V2 (missions/<dossier>/suivi.yaml, ou sa copie dans la ligne du registre) : LU, jamais réécrit ni purgé ;
//     point de départ seulement (Q2 de l'ergonome, 11 déc.).
//
//   crMission(report) → l'identifiant de mission d'un CR ('' sinon) : la partie mission de son numéro (« CRX-003B-1 »), sinon missionNumber.
//   crLine(report, path) → { mission, crId, date, by, authored, path, debrief } | null : une ligne du suivi, bornée.
//   debriefOf(report) → { key, by } | null : le vol mesuré qu'un CR a gardé, tel que Mes vols le nomme (SOG-0921) ; key prête pour l'adresse.
//   linesByMission(lines) → Map id → lignes, la plus récente d'abord.
//   flownMine(lines, me) → Map id → { date, n } : MES vols d'une mission ; la date du dernier.
//   minePath(tri, id) → 'pilot/<TRI>/suivi/<ID>.json' | null.
//   readMine(doc, id) → { notes, abandonedAt, status, flownAt, set } : mon suivi lu (set : le fichier existe et nomme cette mission).
//   mineDoc(id, mine, now) → le document à écrire (rien d'autre que ses champs).
//   notesPath(tri, id) → 'cache/missions/notes_<TRI>_<ID>.json' | null : le BROUILLON de « Mes notes », sur cet appareil seul (politique
//     `cache` du cadre, jamais synchronisé) — écrit une seconde après la dernière touche, effacé quand mon suivi est écrit à la sortie du
//     champ (la règle de l'utilisateur du 24 déc. : jamais rien pendant la frappe ; le brouillon d'un texte long, seule exception).
//   notesDoc(id, notes, now) / readNotes(doc, id) → le brouillon écrit / relu (borné ; un fichier qui nomme une autre mission : null).
//   readV2(src) → { status, flownAt, notes } | null : le suivi de la V2 lu (statut dans une liste fermée, date au format, notes bornées).
//   stateOf({ id, mine, v2, flown }) → { abandoned, abandonedAt, fromV2, v2Status, v2FlownAt, ownFlownAt } : ce que l'écran dit.
// Puis, sortis de module.js (I65, plafond de 3 000 lignes) : mineOf(s) lit MON suivi par s.ctx.data, saveMine(…) l'écrit (relu d'abord) ; v2Of(doc, readRegistry) ; followOf(s, r) ;
// suiviHtml(s, r, h) et regFollowHtml(s, row, h, wide), h = { TX, esc, day } du module (les textes restent dans son bloc TX).
import {
  missionIdOf,
  parseCrId
} from '../report/vocab.js';
import {
  own,
  plain,
  clean
} from '../../frame/lib/untrusted.js';
import {
  TRI,
  MISSION_ID as MID
} from '../../frame/lib/mission.js'; // LA forme du trigramme et de l'identifiant de mission, écrite une fois (SOG-0468, N253)
// SOG-0921 : le lien « Débriefing du vol » — la clé (fromReport, keyOf), la règle d'auteur (byMe) et les mots de Mes vols, jamais recopiés
import * as MF from '../flightlog/model.js';
import {
  byMe
} from '../flightlog/reports.js';
import {
  DX
} from '../flightlog/debrief.js';
import {
  jsonFile,
  TX as READ_TX
} from './sure_read.js'; // mon suivi relu avant d'être réécrit

export const SCHEMA = 1;
export const NOTES_MAX = 500; // signes de « Mes notes » (une ligne, comme la V2)
export const V2_STATUS = ['ordered', 'generated', 'planned', 'flown', 'reported', 'cancelled']; // STATUS de shared/mission_registry.js
const DAY = /^\d{4}-\d{2}-\d{2}$/,
  CRID = /^CR[A-Z]-[A-Z0-9]{2,5}-\d{1,4}$/;
/** Un texte d'un fichier : visible, replié, coupé. */
const cut = (v, n) => typeof v === 'string' || typeof v === 'number' ? clean(v).slice(0, n) : '';
/** Un texte saisi (des notes) : une chaîne seulement — un nombre n'est pas une note (« Infinity », Sécurisation, 11 déc.). */
const text = (v, n) => typeof v === 'string' ? clean(v).slice(0, n) : '';
/** Une date AAAA-MM-JJ (les dix premiers signes d'un texte) qui est un jour du calendrier (ni « 2026-13-45 » ni un 30 février),
 *  '' sinon. */
const dayOf = v => {
  const d = cut(v, 40).slice(0, 10);
  if (!DAY.test(d)) return '';
  const t = new Date(`${d}T00:00:00Z`);
  return !Number.isNaN(t.getTime()) && t.toISOString().slice(0, 10) === d ? d : '';
};

/** L'identifiant de mission d'un CR (voir l'en-tête) ; un ancien enregistrement qui portait la mission elle-même est encore lu. */
export function crMission(m) {
  const md = plain(own(m, 'metadata')) || {},
    id = cut(own(md, 'missionId'), 40),
    out = parseCrId(id)?.mission || missionIdOf(cut(own(md, 'missionNumber'), 40)) || missionIdOf(id) || missionIdOf(cut(own(m, 'mission'),
      40));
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
    path: typeof path === 'string' ? path.slice(0, 200) : '',
    debrief: debriefOf(m)
  };
}

const KEY_MAX = 120; // la clé que Mes vols lit dans son adresse (?debrief=) ; plus longue, elle y serait coupée et n'ouvrirait rien

/** SOG-0921 : le vol mesuré qu'un compte rendu a gardé (« Garder ce vol »), tel que Mes vols le nomme : { key (encodée pour l'adresse), by }, ou
 *  null sans mesure lisible. Un compte rendu qui ne se lit pas comme un vol (un objet à la place d'un texte, un demi-caractère que
 *  l'adresse refuse) garde sa ligne, sans ce lien : rien ne lève pendant le dessin. */
export function debriefOf(m) {
  try {
    const f = MF.fromReport(m),
      key = f.measured ? MF.keyOf(f) : '';
    return key && key.length <= KEY_MAX ? {
      key: encodeURIComponent(key),
      by: f.by
    } : null;
  } catch {
    return null;
  }
}

/** SOG-0921 : le chemin d'un compte rendu publié qu'une ligne peut ouvrir (cr/reports/…/<nom>.json, sans « .. »), '' sinon. */
export function crPath(p) {
  return typeof p === 'string' && p.length <= 200 && /^cr\/reports\/(?:[\w-]+\/)*[\w.-]+\.json$/.test(p) && !p.includes('..') ? p : '';
}

const HANDOFF = 'pilot/handoff.json'; // la passation vers Compte rendu, sur cet appareil seul (SOG-0921)

// La tête de la note quand l'appareil refuse d'écrire la passation (la cause est celle du cadre, ctx.writeFailText, SOG-0606)
const OPEN_CR_HEAD = ['L’ouverture du compte rendu', 'Opening the report', 'Das Öffnen des Berichts', 'La apertura del informe'];

/**
 * SOG-0921 : ouvre CE compte rendu dans Compte rendu (application Pilote) par la passation de Mes vols : pilot/handoff.json
 * { to: 'report', from: 'missions', open } sur cet appareil seul (report takeHandoff la reprend puis l'efface). Un chemin hors
 * forme n'ouvre rien ; alive() dit si l'écran est encore monté pour dire l'erreur.
 */
export function openCr(s, path, alive) {
  const p = crPath(path);
  if (!p) return;
  return Promise.resolve(s.ctx.data.put(HANDOFF, {
    to: 'report',
    from: 'missions',
    at: new Date().toISOString(),
    open: p
  }, {
    policy: 'cache'
  })).then(() => {
    location.href = '?app=pilot#report';
  }, e => {
    // le texte de l'exception (celui du navigateur, un chemin de l'appareil) ne va jamais à l'écran : à la console seulement ; la note dit
    // la tête et la cause lue par son code (le cadre garde le texte brut pour le diagnostic)
    console.warn('[missions] openCr :', HANDOFF, e);
    if (!alive()) return;
    const head = s.tt(OPEN_CR_HEAD);
    s.ctx.notify(typeof s.ctx.writeFailText === 'function' ? s.ctx.writeFailText(e, head, HANDOFF) : head, 'err');
  });
}

const CR_MAX = 5000; // comptes rendus lus au plus pour le suivi

/** Les missions que ce pilote a volées : les comptes rendus (cr/reports/) qui nomment une mission, les siens seulement (flownMine : un
 *  CR sans trigramme valide ne compte pour personne) ; la date gardée est celle du DERNIER de ces CR (SOG-0897 : jamais celle du premier
 *  fichier lu, l'ordre de la liste ne dit rien du vol). Chaque CR publié donne aussi une ligne du suivi (tous les pilotes) : s.crBy.
 *  Déplacée de module.js (I65, SOG-0457). */
export async function flownOf(s) {
  const lines = [];
  for (const p of ((await Promise.resolve(s.ctx.data.list('cr/reports/')).catch(() => null)) || []).filter(x => x.endsWith('.json'))
      .slice(0, CR_MAX)) {
    const l = crLine(await Promise.resolve(s.ctx.data.get(p)).catch(() => null), p);
    if (l) lines.push(l);
  }
  s.crBy = linesByMission(lines);
  s.flownMine = flownMine(lines, s.ctx.identity?.trigram);
  return new Map([...s.flownMine].map(([id, f]) => [id, f.date]));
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

/** MES vols d'une mission : { date du dernier, nombre }. Une date vide ne remplace jamais une date connue ; le CR d'un autre pilote
 *  ne compte pas (décision de l'ergonome, 11 déc. 2026), un CR sans trigramme valide (absent, ou qui n'est pas un texte) non plus :
 *  il ne compte pour personne (Sécurisation, 11 déc.) ; sans trigramme, je n'ai rien volé. */
export function flownMine(lines, me = '') {
  const out = new Map(),
    t = String(me || '').toUpperCase();
  for (const l of Array.isArray(lines) ? lines : []) {
    if (!l?.mission || !t || l.by !== t) continue;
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
    status: '',
    flownAt: '',
    set: false
  };
  const st = cut(own(d, 'status'), 20);
  return {
    notes: text(own(d, 'notes'), NOTES_MAX),
    abandonedAt: dayOf(own(d, 'abandonedAt')),
    status: V2_STATUS.includes(st) ? st : '', // le statut de cycle de vie que le pilote a choisi (liste fermée : celle de la V2)
    flownAt: dayOf(own(d, 'flownAt')), // « Volée le » saisi par le pilote, quand aucun compte rendu n'en donne la date
    set: true
  };
}

/** Le document de mon suivi, à écrire : ses champs seulement, bornés. */
export function mineDoc(id, mine, now = new Date().toISOString()) {
  return {
    schema: SCHEMA,
    mission: String(id || ''),
    notes: text(mine?.notes, NOTES_MAX),
    abandonedAt: dayOf(mine?.abandonedAt),
    status: V2_STATUS.includes(mine?.status) ? mine.status : '',
    flownAt: dayOf(mine?.flownAt),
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
      notes: text(own(d, 'notes'), NOTES_MAX)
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
    ownFlown = set ? mine.flownAt || '' : '',
    flownAny = !!flown || !!v2?.flownAt || !!ownFlown,
    abandoned = !flownAny && (set ? !!abandonedAt : v2Ab);
  return {
    abandoned,
    abandonedAt: abandoned ? abandonedAt : '',
    fromV2: abandoned && !set,
    v2Status: v2?.status || '',
    v2FlownAt: !flown && !ownFlown && v2?.flownAt ? v2.flownAt : '',
    ownFlownAt: !flown ? ownFlown : '' // « Volée le » que j'ai saisi moi-même (suivi.json) : un compte rendu, s'il existe, dit la date
  };
}

const SAVING = new Map(); // chemin → la dernière écriture de mon suivi (deux gestes de suite s'écrivent l'un après l'autre)

/** Écrit mon suivi : le fichier relu d'abord, `patch` posé sur ce qu'il tient. → { mine, joined } ou { err } (la raison, dite par
 *  l'appelant ; rien n'est écrit). Un fichier illisible, ou qui n'a pas pu être lu, n'est jamais réécrit (sure_read.js). `blind` : l'écran
 *  n'avait pas lu ce fichier — des notes qu'il ne montrait pas ne sont pas remplacées par la saisie, elles sont gardées devant elle. */
export function saveMine(s, path, id, patch, blind) {
  const job = (SAVING.get(path) || Promise.resolve()).then(async () => {
    try {
      const got = await jsonFile(s.ctx.data, path),
        held = got.why ? null : readMine(got.doc, id);
      if (got.why && got.why !== 'missing' || held && !held.set) return {
        err: s.tt(got.why === 'unread' ? READ_TX.unread : READ_TX.broken)
      };
      const mine = {
          notes: '',
          abandonedAt: '',
          ...(held || {}),
          ...patch,
          set: true
        },
        joined = !!(blind && held?.notes && patch.notes && patch.notes !== held.notes);
      if (joined) mine.notes = `${held.notes} · ${patch.notes}`.slice(0, NOTES_MAX);
      await s.ctx.data.put(path, mineDoc(id, mine), {
        module: 'missions'
      });
      return {
        mine,
        joined
      };
    } catch (e) {
      return {
        err: String(e?.message || e).slice(0, 120)
      };
    }
  });
  SAVING.set(path, job);
  job.then(() => SAVING.get(path) === job && SAVING.delete(path));
  return job;
}

const MINE_MAX = 2000; // fichiers de mon suivi lus au plus

/** SOG-0897 : mon suivi (pilot/<TRI>/suivi/<ID>.json), lu une fois au montage : Map id → { notes, abandonedAt, set }. Sans trigramme :
 *  rien (rien ne s'écrit non plus). */
export async function mineOf(s) {
  const out = new Map(),
    tri = String(s.ctx.identity?.trigram || '').toUpperCase(),
    dir = minePath(tri, 'X-000')?.replace(/X-000\.json$/, '');
  if (!dir) return out;
  for (const p of ((await Promise.resolve(s.ctx.data.list(dir)).catch(() => null)) || []).filter(x => x.endsWith('.json')).slice(0,
      MINE_MAX)) {
    const id = p.slice(dir.length, -5);
    if (minePath(tri, id) !== p) continue; // un nom de fichier qui n'est pas un identifiant de mission : ignoré
    const m = readMine(await Promise.resolve(s.ctx.data.get(p)).catch(() => null), id);
    if (m.set) out.set(id, m);
  }
  return out;
}

/** Le brouillon de « Mes notes » (voir l'en-tête) : son chemin, ce qui s'écrit, ce qui se relit. */
export function notesPath(tri, id) {
  return minePath(tri, id) ? `cache/missions/notes_${String(tri).toUpperCase()}_${String(id).toUpperCase()}.json` : null;
}

export function notesDoc(id, notes, now = new Date()) {
  return {
    schema: SCHEMA,
    mission: String(id || '').toUpperCase(),
    notes: text(notes, NOTES_MAX),
    updated_at: now.toISOString()
  };
}

export function readNotes(doc, id) {
  const d = plain(doc);
  return d && cut(own(d, 'mission'), 40).toUpperCase() === String(id || '').toUpperCase() && typeof own(d, 'notes') === 'string' ? text(own(
    d,
    'notes'), NOTES_MAX) : null;
}

/** Les brouillons de « Mes notes » de cet appareil, pour MON trigramme : Map id → texte (un fichier hors forme est écarté sans bruit). */
export async function notesOf(s) {
  const out = new Map(),
    tri = String(s.ctx.identity?.trigram || '').toUpperCase(),
    head = notesPath(tri, 'X-000')?.replace(/X-000\.json$/, '');
  if (!head) return out;
  for (const p of ((await Promise.resolve(s.ctx.data.list('cache/missions/')).catch(() => null)) || []).filter(x => x.startsWith(head) &&
      x
      .endsWith('.json')).slice(0, MINE_MAX)) {
    const id = p.slice(head.length, -5);
    if (notesPath(tri, id) !== p) continue;
    const v = readNotes(await Promise.resolve(s.ctx.data.get(p)).catch(() => null), id);
    if (v !== null) out.set(id, v);
  }
  return out;
}

/** SOG-0897 : le suivi de la V2 gardé dans la ligne du registre (shared/mission_registry.js le recopie de suivi.yaml) : Map id → readV2 ;
 *  suivi.yaml lui-même est lu à l'ouverture d'une mission (v2Read). Jamais réécrit. */
export function v2Of(doc, readRegistry) {
  const out = new Map();
  for (const raw of (Array.isArray(doc?.missions) ? doc.missions : []).slice(0, 5000)) {
    const id = readRegistry({
        missions: [raw]
      })[0]?.id,
      v = id && readV2(raw);
    if (v) out.set(id, v);
  }
  return out;
}

/** SOG-0897 : ce que le suivi dit d'une ligne (liste, fiche, registre, tirage) : mes vols, tous les CR, mon suivi, la V2, l'état. */
export function followOf(s, r) {
  const id = r?.id || '',
    flown = s.flownMine?.get(id) || (r?.formerId ? s.flownMine?.get(r.formerId) : null) || null,
    mine = s.mine?.get(id) || null,
    v2 = s.v2?.get(id) || null;
  return {
    lines: [...(s.crBy?.get(id) || []), ...(r?.formerId ? s.crBy?.get(r.formerId) || [] : [])],
    flown,
    mine,
    v2,
    ...stateOf({
      mine,
      v2,
      flown
    })
  };
}

/** SOG-0897 : la section « Suivi » du détail : les CR de la mission (tous les pilotes, en texte : SOG-0921 fera le lien), la V2 lue, mes
 *  notes, l'abandon. Les textes des fichiers passent par esc. */
export function suiviHtml(s, r, h) {
  const {
    TX,
    esc,
    day
  } = h;
  const fo = followOf(s, r),
    canWrite = !!minePath(s.ctx.identity?.trigram, r.id),
    // SOG-0921 : une ligne ouvre CE compte rendu (module.js « svcr » : la passation de Mes vols) ; un chemin hors forme reste du texte
    // et, quand ce CR garde un vol mesuré que MES vols montrent, à son débriefing (la même adresse que le compte rendu enregistré)
    me = String(s.ctx.identity?.trigram || '').toUpperCase(),
    debrief = l => l.debrief && byMe([l.debrief], me).length ?
    ` <a class="f-linkbtn" data-debrieflink href="?app=pilot#flightlog?debrief=${esc(l.debrief.key)}">${esc(s.tt(DX.entry))}</a>` : '',
    line = l => {
      const t = esc([l.crId ? `CR ${l.crId.slice(2)}` : s.tt(TX.svNoNumber), l.date ? day(l.date) : '', l.by].filter(Boolean).join(' · '));
      return `<li data-cr>${crPath(l.path) ? `<button type="button" class="f-linkbtn" data-do="svcr" data-path="${esc(l.path)}">${t}</button>` : t}${debrief(l)}</li>`;
    },
    state = fo.flown ? '' : fo.ownFlownAt ? `<p data-svstate="own">${esc(s.tt(TX.flownOn, { d: day(fo.ownFlownAt) }))}</p>` : fo.v2FlownAt ? `<p data-svstate="v2">${esc(s.tt(TX.flownOn, { d: day(fo.v2FlownAt) }))} <span class="f-muted">· ${esc(s.tt(TX.svByV2NoCr))}</span></p>` :
    `<p data-svstate="none">${esc(s.tt(fo.lines.length ? TX.svNotFlownMe : TX.svNotFlown))}</p>`,
    lines = fo.lines.length ? `<ul class="ms-lines" data-crlines>${fo.lines.slice(0, 60).map(line).join('')}</ul>` : '',
    v2st = fo.v2Status && fo.v2Status !== 'cancelled' ? `<p class="f-muted" data-v2status>${esc(s.tt(TX.svV2Status, { s: s.tt(V2_STATUS_TX[fo.v2Status]) }))}</p>` : '',
    v2n = fo.v2?.notes ? `<div class="f-card ms-v2n" data-v2notes><p class="f-muted">${esc(s.tt(TX.svV2Notes))}</p><p data-v2text>${esc(fo.v2.notes)}</p>${canWrite ? `<button type="button" class="f-linkbtn" data-do="sv2take">${esc(s.tt(TX.svV2Take))}</button>` : ''}</div>` : '',
    notes = canWrite ? `<label class="f-field"><span>${esc(s.tt(TX.svNotes))}</span><input data-k="svnotes" maxlength="${NOTES_MAX}" value="${esc(s.svDraft?.get(r.id) ?? fo.mine?.notes ?? '')}" placeholder="${esc(s.tt(TX.svNotesHint))}"></label><p class="f-muted" data-svwhere>${esc(s.tt(TX.svNotesWhere))}</p><p class="f-muted" data-svsaved>${s.svSaved?.id === r.id ? esc(s.tt(TX.svSaved, { t: s.svSaved.t })) : ''}</p>` :
    `<p class="f-muted" data-svnotri>${esc(s.tt(TX.svNoTri))}</p>`,
    // l'abandon dit EN TÊTE du suivi, à la place de « Pas encore volée. » (la maquette ; l'ergonome, 11 déc.) ; le geste « Abandonner »
    // reste en bas
    ab = fo.flown || fo.v2FlownAt || fo.ownFlownAt || !canWrite ? '' : fo.abandoned ? `<p data-svab>${esc(fo.fromV2 ? s.tt(TX.svAbandonedV2) : s.tt(TX.svAbandonedOn, { d: day(fo.abandonedAt) }))} <button type="button" class="f-linkbtn" data-do="svresume">${esc(s.tt(TX.svResume))}</button></p>` :
    `<p class="f-row"><button type="button" data-do="svabandon">${esc(s.tt(TX.svAbandon))}</button></p>`;
  return fo.abandoned && ab ? `<div data-suivi>${ab}${lines}${v2st}${v2n}${notes}</div>` :
    `<div data-suivi>${state}${lines}${v2st}${v2n}${notes}${ab}</div>`;
}

/** SOG-0897 : les mots des statuts de la V2 (STATUS de shared/mission_registry.js), montrés tels quels, sans correspondance inventée. */
export const V2_STATUS_TX = {
  ordered: ['commandée', 'ordered', 'bestellt', 'encargada'],
  generated: ['générée', 'generated', 'erzeugt', 'generada'],
  planned: ['planifiée', 'planned', 'geplant', 'planificada'],
  flown: ['volée', 'flown', 'geflogen', 'volada'],
  reported: ['CR fait', 'report done', 'Bericht erstellt', 'informe hecho'],
  cancelled: ['abandonnée', 'dropped', 'verworfen', 'abandonada']
};

/** SOG-0897 : le suivi d'une ligne du registre, sans colonne neuve : « Volée le … · n vols » (MES vols), « saisi dans la V2 », ou
 *  « Abandonnée » ; '' sinon. */
export function regFollowHtml(s, row, h, wide = false) {
  const {
    TX,
    esc,
    day
  } = h;
  const fo = followOf(s, row),
    sep = wide ? '<br>' : ' · ',
    txt = fo.flown?.date ? s.tt(TX.flownOn, {
      d: day(fo.flown.date)
    }) + (fo.flown.n > 1 ? ` · ${s.tt(TX.svFlights, { n: fo.flown.n })}` : '') :
    fo.ownFlownAt ? s.tt(TX.flownOn, {
      d: day(fo.ownFlownAt)
    }) :
    fo.v2FlownAt ? `${s.tt(TX.flownOn, { d: day(fo.v2FlownAt) })} · ${s.tt(TX.svByV2)}` : '';
  return (txt ? `${sep}<span class="f-muted" data-rflown>${esc(txt)}</span>` : '') + (fo.abandoned ?
    `${txt ? ' ' : sep}<span class="f-badge" data-kind="warn" data-rabandoned>${esc(s.tt(TX.svAbandoned))}</span>` : '');
}
