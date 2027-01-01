// V3 missions — « Mes missions affectées » (SOG-0114 (A), décision de l'ergonome du 13/11 à 16 h 05 ; SOG-0442, contrat du § 6 bis de la
// SPEC) : le calcul pur. L'index des affectations de la V2 (missions/affectations.json, écrit par le CPCO, une ligne par participant :
// docs/technique/AFFECTATION_MISSIONS.md) est lu tel quel (SPEC § 6) ; il est écrit par n'importe quel pilote de la compagnie : une entrée
// non fiable (audit 157). Chaque clé est lue par own() (une clé héritée, une ligne « __proto__ » ne sont rien), chaque champ borné. Ni page,
// ni stockage, ni réseau. Rien n'est jamais écrit dans l'affectation.
//
//   lineOf(a, me, now) → la ligne lue, ou null : le SEUL lecteur d'une ligne, celui de mine() et de lineFor() (décision de l'ergonome du
//     04/12 : jamais deux copies des bornes). null pour une ligne qui n'est pas de ce trigramme, « annulée », sans identifiant de mission,
//     ou passée de plus de 12 h (son décollage, sinon l'heure où l'astreinte est prête). La ligne : { mission, title, role ('mission' |
//     'convoyage'), ferry (vrai pour une ligne de convoyage), callsign, registration (2 à 10 signes), type, departure, destination (ligne
//     de convoyage), forPilot (le pilote pour qui je convoie), takeoff (ISO UTC ou null), standby ({ readyAt, endAt, noticeMin } ou null :
//     l'astreinte `alert`), ferryLeg ({ from, to, takeoff } ou null : le convoyage que JE vole avant ma mission, `ferry.pilot` = moi),
//     ferryOpen (true, seulement quand le convoyage d'avant n'a pas de convoyeur : ferryOpenIn), rdv,
//     meet, updatedAt (ISO UTC ou null) }. rdv : l'heure du rendez-vous (`rendezvous_at`, ISO UTC ou « H±n ») ; meet : les canaux de
//     l'équipage (`meet[]` : { kind, label, url? (https seulement), value? }, six au plus).
//   mine(doc, trigram, now) → [ligne] : les affectations à venir de ce trigramme, par décollage, sinon par l'heure où l'astreinte est prête,
//     le reste en dernier ; [] sans trigramme ou sans index ; 5 000 lignes lues au plus.
//   flightsOf(lines, missionId) → les vols à préparer de cette mission, dans l'ordre fermé de KINDS : 'mission', 'convoyage', 'ferry'.
//   prepareHref(lines, missionId, kind) → « #fuel?mission=<id> », plus « &as=<kind> » seulement quand la mission a plusieurs vols à préparer.
//   lineFor(doc, trigram, missionId, kind, now) → { kind, role, mission, registration, type, departure, destination, takeoff } | null : le vol
//     que Carburant pré-remplit (§ 6 bis) ; un `kind` hors liste, ou sans ligne qui lui réponde, donne null (Carburant s'ouvre comme avant).
//     Pour 'ferry' : départ, destination et décollage du convoyage ; une astreinte sans décollage : takeoff null (jamais l'heure « prête »).
//   matesOf(doc, missionId, me, max = 8) → { list: [{ pilot, callsign }], more } : mes équipiers (les autres lignes « mission » non
//     annulées de la mission, un par pilote), huit au plus ; `more` : ceux qui ne sont pas dits (« et {n} autres », jamais une coupe muette).
//   orderState(line, readAt, now) → 'unread' | 'changed' | '' : « ordre non lu » sans lecture ; « ordre modifié » quand `updated_at` de la
//     ligne est après ma lecture — une date future ou illisible n'est pas une modification (décision de l'ergonome du 04/12).
//   occupationsOf(doc | lines, { from, to }) → { TRI: [{ from, to, kind, mission, takeoff, ferryAt?, readyAt?, endAt?, route?, label }] } :
//     ce qui occupe chaque pilote, en intervalles [from, to[ (millisecondes), par début, ceux qui touchent la fenêtre [from, to[
//     seulement. UNE fonction, lue par « Affecter » et par la Semaine de Coordination, jamais deux calculs ; UNE pastille par (pilote,
//     mission) : les intervalles d'une même mission portent les mêmes champs, l'écran les regroupe par `mission` (la règle de
//     l'ergonome du 23/12, corrigée le même jour) :
//       · kind 'mission' : du décollage à OCCUPY_MS après ; 'standby' (l'astreinte) : de « prêt » (readyAt) à sa fin (endAt ;
//         OCCUPY_MS sans fin lisible) ;
//       · un convoyage occupe OCCUPY_MS à partir de SON décollage (ferryAt), borné au début de la mission qu'il sert (« la veille » à
//         21:00 n'occupe pas le convoyeur 23 heures) ; route : « LFXC → XTST » ;
//       · le pilote qui convoie pour SA mission : ferryAt et route sur sa pastille, ses deux intervalles soudés s'ils se touchent ;
//       · un convoyeur qui n'est pas le pilote : kind 'ferry', takeoff = le début de la mission servie ;
//       · un convoyage est lu dans `ferry` de la ligne de mission ET dans une ligne `role: 'convoyage'` (V2, ou écrite pour un autre
//         convoyeur) : dit une fois.
//     takeoff, ferryAt, readyAt, endAt : des millisecondes ; label : l'indicatif de la mission, route : du texte brut que l'écran ne
//     traduit pas ; un champ sans objet n'est pas posé. Les lignes annulées n'occupent personne ; une ligne illisible est écartée ;
//     rien ne lève ; OCCUPY_MAX intervalles par pilote. OCCUPY_MS est LE nombre de la suite pour « une mission occupe » : la règle de
//     « libre » (modules/cpco/free.js) l'importe d'ici.

import * as MS from '../../frame/lib/mission.js'; // le trigramme : la règle du lecteur
import {
  own
} from '../../frame/lib/untrusted.js'; // la valeur d'une clé PROPRE d'un objet (SOG-0468 c)

const MEET_KINDS = ['discord', 'srs', 'joinfs', 'teamspeak', 'other'];
/** Les vols qu'une mission peut faire préparer, la liste fermée de l'adresse (§ 6 bis) : ma ligne, ma ligne de convoyage, mon convoyage d'avant. */
export const KINDS = Object.freeze(['mission', 'convoyage', 'ferry']);
/** Une mission occupe son pilote de son décollage à deux heures après : le seuil de l'ancien avertissement d'« Affecter »
 *  (CONFLICT_MS, retiré par B1 le 23/12), repris tel quel par la décision de l'ergonome (L4, point 5) — pas un nombre neuf. */
export const OCCUPY_MS = 2 * 3600e3,
  OCCUPY_MAX = 60; // intervalles gardés par pilote
/** Les lignes lues au plus, les équipiers dits au plus. */
export const LINES_MAX = 5000,
  MATES_MAX = 8;
/** Un texte nettoyé (sans caractère de contrôle) et borné ; '' pour ce qui n'est pas un texte. */
export const cut = (v, n) => typeof v === 'string' ? v.replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n) : '';
/** Le mot d'un champ : un texte ou un nombre ; '' pour tout le reste. String() lève sur un objet du fichier ({"toString":1}) : une seule
 *  ligne écrite ainsi cachait toutes les autres (1er janv. 2027, N441). */
export const word = v => typeof v === 'string' || typeof v === 'number' ? String(v) : '';
/** Les règles de lecture d'une ligne, exportées pour qu'assign.js (l'écriture) les réutilise au lieu de les recopier. */
export const TRI = MS.TRI, // le pilote (la règle du lecteur, frame/lib/mission.js)
  CALLSIGN = /^[A-Z0-9-]{2,12}$/i, // l'indicatif
  TYPE = /^[A-Z0-9]{2,8}$/i, // le type de l'aéronef
  ICAO = /^[A-Z0-9]{4}$/, // un terrain
  REG = /^[A-Z0-9-]{2,10}$/i; // l'immatriculation : de 2 à 10 signes (décision de l'ergonome du 04/12)
/** Une heure ISO UTC lisible, sinon null. */
const isoOf = v => {
  const t = Date.parse(typeof v === 'string' ? v : '');
  return Number.isFinite(t) ? new Date(t).toISOString() : null;
};
/** Un objet propre lu sous une clé, sinon {}. */
const sub = (o, k) => {
  const v = own(o, k);
  return v && typeof v === 'object' && !Array.isArray(v) ? v : {};
};
/** Un terrain (quatre signes) lu sous une clé, sinon ''. */
const adOf = (o, k) => {
  const v = cut(own(o, k), 4).toUpperCase();
  return ICAO.test(v) ? v : '';
};
/** Une adresse https bornée, sinon '' (jamais javascript:, data:, ni une adresse sans hôte). */
const httpsOf = v => {
  const s = cut(v, 300);
  try {
    const u = new URL(s);
    return u.protocol === 'https:' && u.hostname ? u.href : '';
  } catch {
    return '';
  }
};

/** Un canal de l'équipage, borné (voir l'en-tête) ; null sans libellé, ou sans adresse https ni valeur. */
function meetOf(m) {
  if (!m || typeof m !== 'object') return null;
  const label = cut(own(m, 'label'), 80);
  if (!label) return null;
  const url = httpsOf(own(m, 'url')),
    value = cut(own(m, 'value'), 80),
    kind = own(m, 'kind');
  if (!url && !value) return null; // ni adresse https ni valeur à copier : rien d'utilisable (une adresse refusée n'est pas dite)
  return {
    kind: MEET_KINDS.includes(kind) ? kind : 'other',
    label,
    ...(url ? {
      url
    } : {}),
    ...(value ? {
      value
    } : {})
  };
}

/** L'astreinte d'une ligne (`alert` : ready_at_utc, window_end_utc, notice_min de 0 à 240), ou null sans heure où elle est prête. */
function standbyOf(a) {
  const al = sub(a, 'alert'),
    readyAt = isoOf(own(al, 'ready_at_utc'));
  if (!readyAt) return null;
  const n = own(al, 'notice_min'),
    endAt = isoOf(own(al, 'window_end_utc'));
  return {
    readyAt,
    endAt: endAt && endAt > readyAt ? endAt : null,
    noticeMin: Number.isInteger(n) && n >= 0 && n <= 240 ? n : null
  };
}

/** Le convoyage que je vole AVANT ma mission (`ferry` d'une ligne « mission », `ferry.pilot` = moi), ou null. */
function ferryLegOf(a, me) {
  const f = sub(a, 'ferry');
  if (word(own(f, 'pilot')).toUpperCase() !== me) return null;
  const from = adOf(f, 'from'),
    to = adOf(f, 'to');
  return from && to ? {
    from,
    to,
    takeoff: isoOf(own(f, 'takeoff'))
  } : null;
}

/** SOG-1020 : le convoyage d'une ligne de mission que personne ne vole — un trajet ou une heure, et `ferry.pilot` absent ou vide : la forme
 *  de la V2 (« convoyage à affecter », pilot '' et open) et celle que laisse « Retirer » le convoyeur. Personne n'est pris pour lui. */
export function ferryOpenIn(a) {
  const f = sub(a, 'ferry'),
    p = own(f, 'pilot'),
    none = p === undefined || p === null || (typeof p === 'string' && !p.trim());
  return own(a, 'role') !== 'convoyage' && none && !!(adOf(f, 'from') || adOf(f, 'to') || isoOf(own(f, 'takeoff')));
}

/** La même immatriculation, tirets et espaces à part (« FXQ12 », « F-XQ12 »). */
const bareReg = v => word(v).toUpperCase().replace(/[^A-Z0-9]/g, '');
export const sameReg = (a, b) => !!bareReg(a) && bareReg(a) === bareReg(b);

/** Une ligne de l'index lue pour ce pilote (voir l'en-tête) : le seul lecteur de ligne. */
export function lineOf(a, me, now = Date.now()) {
  if (!a || typeof a !== 'object' || Array.isArray(a) || !TRI.test(me || '') || word(own(a, 'pilot')).toUpperCase() !== me ||
    own(a, 'status') === 'annulée') return null;
  const mission = cut(own(a, 'mission'), 12).toUpperCase();
  if (!MS.MISSION_ID.test(mission)) return null;
  const takeoff = isoOf(own(a, 'takeoff')),
    standby = standbyOf(a),
    when = takeoff || standby?.readyAt;
  if (when && Date.parse(when) < now - 12 * 3600e3) return null;
  const ac = sub(a, 'aircraft'),
    role = own(a, 'role') === 'convoyage' ? 'convoyage' : 'mission',
    at = own(a, 'rendezvous_at'),
    rdv = isoOf(at) || (/^H[+-]\d{1,4}$/.test(word(at)) ? word(at) : null),
    callsign = cut(own(a, 'callsign'), 12),
    registration = cut(own(ac, 'registration'), 12).toUpperCase(),
    type = cut(own(ac, 'type'), 8),
    forPilot = word(own(a, 'for_pilot')).toUpperCase(),
    meet = own(a, 'meet');
  return {
    mission,
    title: cut(own(a, 'title'), 120),
    role,
    ferry: role === 'convoyage',
    callsign: CALLSIGN.test(callsign) ? callsign.toUpperCase() : '',
    registration: REG.test(registration) ? registration : '',
    type: TYPE.test(type) ? type.toUpperCase() : '',
    departure: adOf(a, 'departure'),
    destination: role === 'convoyage' ? adOf(a, 'destination') : '',
    forPilot: role === 'convoyage' && TRI.test(forPilot) ? forPilot : '',
    takeoff,
    standby,
    ferryLeg: role === 'mission' ? ferryLegOf(a, me) : null,
    ...(ferryOpenIn(a) ? {
      ferryOpen: true
    } : {}),
    rdv,
    meet: (Array.isArray(meet) ? meet : []).slice(0, 6).map(meetOf).filter(Boolean),
    updatedAt: isoOf(own(a, 'updated_at'))
  };
}

/** Les lignes de l'index, bornées ; [] pour un index illisible. */
const linesIn = doc => {
  const list = own(doc, 'assignments');
  return Array.isArray(list) ? list.slice(0, LINES_MAX) : [];
};

/** Les affectations à venir de ce trigramme (voir l'en-tête). */
export function mine(doc, trigram, now = Date.now()) {
  const me = String(trigram || '').toUpperCase();
  if (!TRI.test(me)) return [];
  const key = l => Date.parse(l.takeoff || l.standby?.readyAt || '') || 9e15;
  return linesIn(doc).map(a => lineOf(a, me, now)).filter(Boolean).sort((x, y) => key(x) - key(y));
}

/** Les vols à préparer d'une mission (voir l'en-tête), dans l'ordre de KINDS. */
export function flightsOf(lines, missionId) {
  const mine = (Array.isArray(lines) ? lines : []).filter(l => l && l.mission === missionId),
    out = [];
  if (mine.some(l => l.role === 'mission')) out.push('mission');
  if (mine.some(l => l.role === 'convoyage')) out.push('convoyage');
  if (mine.some(l => l.role === 'mission' && l.ferryLeg)) out.push('ferry');
  return out;
}

/** L'adresse de « Préparer ce vol » (voir l'en-tête) : la mission, et le vol choisi seulement quand il faut le désigner. */
export function prepareHref(lines, missionId, kind) {
  const base = `#fuel?mission=${encodeURIComponent(missionId)}`;
  return KINDS.includes(kind) && flightsOf(lines, missionId).length > 1 ? `${base}&as=${kind}` : base;
}

/** Le vol que Carburant pré-remplit (voir l'en-tête). */
export function lineFor(doc, trigram, missionId, kind = 'mission', now = Date.now()) {
  const id = cut(missionId, 12).toUpperCase();
  if (!KINDS.includes(kind) || !MS.MISSION_ID.test(id)) return null;
  const lines = mine(doc, trigram, now).filter(l => l.mission === id),
    l = kind === 'ferry' ? lines.find(x => x.role === 'mission' && x.ferryLeg) : lines.find(x => x.role === kind);
  if (!l) return null;
  const leg = kind === 'ferry' ? l.ferryLeg : null;
  return {
    kind,
    role: l.role,
    mission: l.mission,
    registration: l.registration,
    type: l.type,
    departure: leg ? leg.from : l.departure,
    destination: leg ? leg.to : l.destination,
    takeoff: leg ? leg.takeoff : l.takeoff // une astreinte sans décollage : null, jamais l'heure où elle est prête
  };
}

/** Mes équipiers dans cette mission (voir l'en-tête). */
export function matesOf(doc, missionId, me, max = MATES_MAX) {
  const id = cut(missionId, 12).toUpperCase(),
    tri = String(me || '').toUpperCase(),
    seen = new Map();
  for (const a of linesIn(doc)) {
    if (!a || typeof a !== 'object' || Array.isArray(a) || own(a, 'status') === 'annulée' || own(a, 'role') === 'convoyage') continue;
    if (cut(own(a, 'mission'), 12).toUpperCase() !== id) continue;
    const p = word(own(a, 'pilot')).toUpperCase();
    if (!TRI.test(p) || p === tri || seen.has(p)) continue;
    const cs = cut(own(a, 'callsign'), 12);
    seen.set(p, CALLSIGN.test(cs) ? cs.toUpperCase() : '');
  }
  const all = [...seen].map(([pilot, callsign]) => ({
      pilot,
      callsign
    })),
    n = Math.max(0, Math.min(MATES_MAX, Number.isInteger(max) ? max : MATES_MAX));
  return {
    list: all.slice(0, n),
    more: Math.max(0, all.length - n)
  };
}

/** L'état de lecture de l'ordre (voir l'en-tête) : readAt en millisecondes (mon carnet) ou null. */
export function orderState(line, readAt, now = Date.now()) {
  if (!Number.isFinite(readAt)) return 'unread';
  const u = Date.parse(line?.updatedAt || '');
  return Number.isFinite(u) && u <= now && u > readAt ? 'changed' : '';
}

/** Un instant lu (ISO), en millisecondes, sinon null. */
const msAt = v => {
  const iso = isoOf(v);
  return iso ? Date.parse(iso) : null;
};

/** Ce qui occupe chaque pilote (voir l'en-tête). `src` : le fichier des affectations, ou ses lignes déjà sorties. */
export function occupationsOf(src, {
  from,
  to
} = {}) {
  const lo = Number.isFinite(from) ? from : -Infinity,
    hi = Number.isFinite(to) ? to : Infinity,
    groups = new Map(); // `${TRI}|${mission}` → { tri, desc, spans: [[a, b]…] } : UNE pastille

  // une pastille ouverte ou complétée : les champs déjà posés gardés, les intervalles ajoutés
  const put = (tri, desc, span) => {
    const key = `${tri}|${desc.mission}`,
      g = groups.get(key);
    if (!g) return void groups.set(key, {
      tri,
      desc,
      spans: [span]
    });
    for (const [k, v] of Object.entries(desc))
      if (g.desc[k] === undefined) g.desc[k] = v;
    g.spans.push(span);
  };

  try {
    const lines = (Array.isArray(src) ? src.slice(0, LINES_MAX) : linesIn(src)).filter(a => a && typeof a === 'object' && !Array
        .isArray(a) && own(a, 'status') !== 'annulée'),
      triIn = (o, k) => {
        const v = word(own(o, k)).toUpperCase();
        return TRI.test(v) ? v : '';
      },
      midIn = a => {
        const v = cut(own(a, 'mission'), 12).toUpperCase();
        return MS.MISSION_ID.test(v) ? v : '';
      },
      route = (a, b) => a && b ? `${a} → ${b}` : undefined,
      // un convoyage : OCCUPY_MS à partir de son décollage, borné au début de la mission servie
      ferrySpan = (ft, start) => [ft, start !== null && start > ft ? Math.min(ft + OCCUPY_MS, start) : ft + OCCUPY_MS],
      served = new Map(); // `${mission}|${pilote}` → { start, label } : ce que lit une ligne de convoyage

    // les lignes de mission : leur pastille, puis le convoyage d'avant qu'elles portent
    for (const a of lines) {
      if (own(a, 'role') === 'convoyage') continue;
      const tri = triIn(a, 'pilot'),
        mission = midIn(a),
        t = msAt(own(a, 'takeoff')),
        sb = standbyOf(a),
        ready = msAt(sb?.readyAt),
        start = ready ?? t;
      if (!tri || !mission || start === null) continue;

      const cs = cut(own(a, 'callsign'), 12).toUpperCase(),
        label = CALLSIGN.test(cs) ? cs : '',
        endAt = ready !== null ? msAt(sb.endAt) ?? ready + OCCUPY_MS : null;
      served.set(`${mission}|${tri}`, {
        start,
        label
      });
      put(tri, {
        kind: ready !== null ? 'standby' : 'mission',
        mission,
        takeoff: t ?? start,
        ...(ready !== null ? {
          readyAt: ready,
          endAt
        } : {}),
        label
      }, [start, endAt ?? start + OCCUPY_MS]);

      const f = sub(a, 'ferry'),
        fp = triIn(f, 'pilot'),
        ft = msAt(own(f, 'takeoff'));
      if (!fp || ft === null || ft >= start) continue; // sans convoyeur (ferryOpenIn) : personne n'est pris, la ligne le dit
      const r = route(adOf(f, 'from'), adOf(f, 'to') || adOf(a, 'departure'));
      put(fp, fp === tri ? {
        mission,
        ferryAt: ft,
        route: r
      } : {
        kind: 'ferry',
        mission,
        takeoff: start,
        ferryAt: ft,
        route: r,
        label
      }, ferrySpan(ft, start));
    }

    // les lignes de convoyage : sur la pastille du convoyeur pour cette mission (la sienne s'il en est le pilote), dites une fois
    for (const a of lines) {
      if (own(a, 'role') !== 'convoyage') continue;
      const tri = triIn(a, 'pilot'),
        mission = midIn(a),
        t = msAt(own(a, 'takeoff')),
        sv = served.get(`${mission}|${triIn(a, 'for_pilot') || tri}`);
      if (!tri || !mission || t === null) continue;
      put(tri, {
        kind: 'ferry',
        mission,
        takeoff: sv?.start ?? t,
        ferryAt: t,
        route: route(adOf(a, 'departure'), adOf(a, 'destination')),
        label: sv?.label ?? ''
      }, ferrySpan(t, sv?.start ?? null));
    }
  } catch {
    return {}; // une ligne qui ne se lit pas (un accesseur qui lève) : personne n'est dit occupé plutôt qu'un calcul à moitié
  }

  // chaque pastille : ses intervalles soudés quand ils se touchent, ceux qui touchent la fenêtre, ses champs sans les absents
  const out = {};
  for (const {
      tri,
      desc,
      spans
    }
    of groups.values()) {
    const fused = [];
    for (const [a, b] of spans.filter(([a, b]) => b > a).sort((x, y) => x[0] - y[0]))
      if (fused.length && a <= fused.at(-1)[1]) fused.at(-1)[1] = Math.max(fused.at(-1)[1], b);
      else fused.push([a, b]);
    const fields = Object.fromEntries(['kind', 'mission', 'takeoff', 'ferryAt', 'readyAt', 'endAt', 'route', 'label'].filter(k => desc[
      k] !== undefined).map(k => [k, desc[k]]));
    for (const [a, b] of fused)
      if (b > lo && a < hi)(out[tri] ||= []).push({
        from: a,
        to: b,
        ...fields
      });
  }
  for (const k of Object.keys(out)) out[k] = out[k].sort((x, y) => x.from - y.from || x.to - y.to).slice(0, OCCUPY_MAX);
  return out;
}
