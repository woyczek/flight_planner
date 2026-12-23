// V3 cpco — « libre » un jour donné (SOG-0826, lots L3 et L4) : la règle, UNE fois, pour la « Semaine » de Coordination (week.js) et pour
// « Affecter cette mission » de Missions (modules/missions/assign_view.js, qui n'importe QUE ce fichier). Pur : ni page, ni ctx, ni
// lecture de fichier, ni réseau ; l'appelant lit les fichiers et donne ici ce qu'il a lu. N'importe que dispos.js (aucun cycle : ni
// week.js, ni rien de modules/missions/).
//
// ------------------------------------------------------------------------------------------------------------------------------ CONTRAT
// Ce qui suit est un contrat avec Missions : une signature ou une forme changée fait rejouer les cas d'« Affecter » (et N320).
//
//   Les fichiers à lire : disponibilites/<TRI>/<AAAA>-Wnn.json, un par pilote et par semaine ISO (la semaine du jour : isoWeek(dayMs)).
//
//   weekFilesFor(paths, week) → [{ tri, path }]
//       Les fichiers de la semaine `week` (« 2026-W52 ») parmi des chemins listés (ctx.data.list('disponibilites/')) : un par trigramme
//       valide (trois capitales), par trigramme, MAX_PILOTS au plus. Le chemin rendu est REFAIT du trigramme et de la semaine : un
//       « ../x », un trigramme en minuscules, une autre semaine n'y entrent pas. [] pour une semaine invalide ou une liste qui n'en est pas une.
//
//   freeOn(weeks, dayMs, { occupied, lang, config, at }) → [{ pilot, covers, pieces: [{ cat, short, label, hours, whole, color }] }]
//       Les pilotes LIBRES le jour UTC qui commence à dayMs (minuit UTC ; un instant du jour est ramené à son minuit).
//       · weeks : { TRI: document } — les documents TELS QUE LUS (data.get) des fichiers de weekFilesFor ; chacun est relu ici par
//         dispos.js readWeek (non fiable : clés propres, 200 plages au plus, dates bornées à la semaine, le pilote et la semaine du
//         document vérifiés) ; un document illisible ne compte pas ;
//       · occupied : { TRI: [{ from, to, … }] } — les OCCUPATIONS de chaque pilote en intervalles [from, to[, from et to en ms (des
//         nombres finis, from < to), d'autres clés permises et ignorées ici (kind, mission, label). Pour Missions comme pour la Semaine :
//         ce que rend occupationsOf(index des affectations, { from: jour, to: jour + 24 h }) de modules/missions/assigned.js — une
//         mission du décollage à deux heures après, une astreinte de l'heure où elle est prête à sa fin, un convoyage de son décollage
//         au décollage de la mission —, pour TOUTES les missions, pas seulement celle affichée. Non fiable : seules les clés PROPRES d'un
//         objet comptent (« __proto__ », une borne héritée ne sont rien) ; un trigramme absent, une liste qui n'en est pas une, un
//         intervalle illisible (from ≥ to, NaN, Infinity, un texte) ne comptent pas ; OCC_MAX intervalles lus au plus par pilote, dans
//         l'ordre donné ; leur ordre est libre (ils sont triés ici) ;
//       · lang : 'fr' | 'en' | 'de' | 'es' ou 0..3 — la langue des mots (short, label, hours d'une journée entière) ;
//       · config : le document config/disponibilites.json tel que lu (facultatif : les catégories de la compagnie, sinon celles de la V2) ;
//       · at : l'instant du décollage, en ms (facultatif) ; un nombre qui n'est pas fini (NaN, un texte, absent) vaut « pas d'heure ».
//       Libre (décision de l'ergonome du 23/12, avec sa MESURE) = il reste un morceau DÉCOUVERT d'au moins OCCUPY_MS (deux heures) des
//       plages d'une catégorie qui ouvre un thème de mission (dispos.js opensMission), et un décollage de deux heures peut y commencer
//       ce jour-là. Les plages qui ouvrent un thème bout à bout s'additionnent (18–19Z « Pour tout » + 19–20Z « Vol exercice » : deux
//       heures) ; les occupations aussi ; une plage qui passe minuit compte entière (22:00Z → 01:30Z : libre le jour de 22:00Z, pas le
//       lendemain, où aucun décollage de deux heures ne commence). Exemples : 18–22Z sans occupation, libre ; 18–20Z, libre (deux heures
//       pile) ; 18–23Z avec une astreinte 19–23Z, PAS libre (une heure découverte).
//       pieces : TOUTES les plages du jour du pilote, coupées aux bornes UTC du jour (une plage qui passe minuit compte dans les deux
//       jours), dans l'ordre des heures — cat : l'identifiant de la catégorie ; short : son mot court (14 signes au plus) ; label : son
//       libellé entier ; hours : « 18–22Z », « 18:30–22Z », « 0–1:30Z », « 22–24Z », ou le mot de la journée entière (« journée »,
//       « all day », « ganztägig », « todo el día ») ; whole : vrai pour une journée entière ; color : le jeton de couleur du groupe
//       (« var(--sog-ok) »…), jamais une couleur d'un fichier.
//       covers : vrai quand [at, at + OCCUPY_MS[ est ENTIER dans les plages qui ouvrent un thème et n'est touché par aucune
//       occupation — le morceau découvert qui contient `at` commence au plus tard à `at` et va jusqu'à `at` + deux heures au moins. Bornes
//       [début, fin[ partout (une plage 18–22Z rend disponible à 20:00Z, deux heures pile, pas à 20:30Z ; une occupation qui finit à
//       18:00Z ne touche pas 18:00Z) ; une plage qui passe minuit compte entière (22:00Z → 02:00Z : disponible à 23:00Z). Sans `at`, ou
//       `at` hors du jour : false pour tous. Exemple : plage 18–22Z sans occupation : disponible à 19:00Z, pas à 21:00Z.
//   OCCUPY_MS : deux heures (2 × 3 600 000 ms), exporté ici — la durée d'une mission et la mesure de « libre ».
//       Ordre : ceux qui couvrent `at` d'abord, puis les autres libres du jour ; dans chaque groupe, par l'heure de la première plage du
//       jour, puis par trigramme. MAX_PILOTS pilotes au plus, lus et rendus.
//
//   Pas de `busy` : il est remplacé par `occupied` (L4 ; α, pas de compatibilité ascendante).
// ------------------------------------------------------------------------------------------------------------------------------
//
// Le reste est partagé avec week.js (une seule définition de la règle) : piecesOfDay, spansOf, gapsOf, isFreeDay, hoursOf.
import * as D from './dispos.js'; // la relecture bornée d'une semaine, les catégories, « ouvre un thème » (opensMission), les semaines ISO

const DAY = 864e5;

/** Les pilotes lus et rendus au plus, et les fichiers de disponibilités lus au plus pour une semaine (un par pilote) : deux cents. */
export const MAX_PILOTS = 200;

/** Les intervalles d'occupation lus au plus pour UN pilote : cinq mille (occupationsOf en rend quelques-uns par jour). */
export const OCC_MAX = 5000;

// OCCUPY_MS de missions/assigned.js (Création, 951519c6be, pas encore sur cette base) : import à poser dès l'accord de Création
/** Deux heures : ce qu'occupe une mission, et la mesure de « libre » (un morceau découvert d'au moins cette durée). */
export const OCCUPY_MS = 2 * 3600e3;

/** Les mots de l'écran que porte ce contrat, [fr, en, de, es] : la journée entière (celui de « Mes disponibilités »). */
export const TX = {
  whole: ['journée', 'all day', 'ganztägig', 'todo el día']
};

/** Le chemin d'un fichier de disponibilités : son trigramme (lu large, vérifié après), sa semaine. */
const FILE = /^disponibilites\/([^/]{1,8})\/(\d{4}-W\d{2})\.json$/,
  TRI = /^[A-Z]{3}$/;

/** L'index d'une langue : 'fr' | 'en' | 'de' | 'es' ou 0..3 ; le français sinon. */
const langIndex = lang => typeof lang === 'number' && lang >= 0 && lang <= 3 ? Math.floor(lang) : Math.max(0, ['fr', 'en', 'de', 'es']
  .indexOf(lang));

/** Les fichiers de la semaine parmi des chemins listés (voir le contrat). */
export function weekFilesFor(paths, week) {
  if (!Array.isArray(paths) || !Number.isFinite(D.weekStart(week))) return [];
  const seen = new Set();
  for (const p of paths.slice(0, 20000)) {
    const m = typeof p === 'string' ? FILE.exec(p) : null;
    if (m && m[2] === week && TRI.test(m[1])) seen.add(m[1]);
  }
  return [...seen].sort().slice(0, MAX_PILOTS).map(tri => ({
    tri,
    path: D.weekPath(tri, week)
  }));
}

/** Les plages d'une semaine relue (readWeek), coupées aux bornes de la journée day (minuit UTC) : [{ a, b, cat, whole }] par heure ;
 *  whole : de minuit à minuit. */
export function piecesOfDay(model, day) {
  const end = day + DAY;
  return (Array.isArray(model?.ranges) ? model.ranges : []).map(r => ({
    a: Math.max(D.minuteOf(r.start), day),
    b: Math.min(D.minuteOf(r.end), end),
    cat: r.cat
  })).filter(x => x.a < x.b).map(x => ({
    ...x,
    whole: x.a === day && x.b === end
  })).sort((x, y) => x.a - y.a);
}

/** La valeur d'une clé PROPRE d'un objet (jamais une clé héritée, jamais « __proto__ » d'un prototype), undefined sinon. */
const ownOf = (o, k) => o !== null && typeof o === 'object' && Object.prototype.hasOwnProperty.call(o, k) ? o[k] : undefined;

/** Un nombre fini, ou NaN. */
const num = v => typeof v === 'number' && Number.isFinite(v) ? v : NaN;

/** Les occupations d'un pilote relues (non fiables, voir le contrat) : [{ from, to }] lisibles (nombres finis, from < to), OCC_MAX lues
 *  au plus dans l'ordre donné, triées par from. occupied : { TRI: [intervalle…] } ; [] pour tout ce qui ne se lit pas. */
export function spansOf(occupied, tri) {
  const list = occupied !== null && typeof occupied === 'object' && !Array.isArray(occupied) ? ownOf(occupied, tri) : undefined;
  if (!Array.isArray(list)) return [];
  const out = [];
  for (const x of list.slice(0, OCC_MAX)) {
    const from = num(ownOf(x, 'from')),
      to = num(ownOf(x, 'to'));
    if (from < to) out.push({ // NaN < … est faux : un intervalle illisible n'entre pas
      from,
      to
    });
  }
  return out.sort((x, y) => x.from - y.from || x.to - y.to);
}

/** Les plages d'une semaine relue (readWeek), entières (jamais coupées à minuit) : [{ a, b, cat }]. */
function rangesOf(model) {
  return (Array.isArray(model?.ranges) ? model.ranges : []).map(r => ({
    a: D.minuteOf(r.start),
    b: D.minuteOf(r.end),
    cat: r.cat
  })).filter(x => x.a < x.b);
}

/** Les morceaux DÉCOUVERTS des plages qui ouvrent un thème : leur union (bout à bout, elles s'additionnent) moins l'union des occupations
 *  (spans, triées par from : spansOf) — [{ a, b }] par heure. ranges : [{ a, b, cat }] (entières, ou coupées au jour : piecesOfDay). */
export function gapsOf(ranges, spans, cats) {
  const open = (ranges || []).filter(x => x.a < x.b && D.opensMission(D.catById(cats, x.cat))).sort((x, y) => x.a - y.a),
    merged = [];
  for (const x of open) {
    const last = merged[merged.length - 1];
    if (last && x.a <= last.b) last.b = Math.max(last.b, x.b); // bout à bout ou chevauchées : une seule plage
    else merged.push({
      a: x.a,
      b: x.b
    });
  }
  const occ = Array.isArray(spans) ? spans : [],
    out = [];
  let k = 0; // les occupations sont triées : celles qui finissent avant une plage ne servent plus aux suivantes
  for (const r of merged) {
    while (k < occ.length && occ[k].to <= r.a) k++;
    let cur = r.a; // découvert à partir d'ici
    for (let i = k; i < occ.length && occ[i].from < r.b; i++) {
      if (occ[i].to <= cur) continue;
      if (occ[i].from > cur) out.push({
        a: cur,
        b: occ[i].from
      });
      cur = Math.max(cur, occ[i].to);
      if (cur >= r.b) break;
    }
    if (cur < r.b) out.push({
      a: cur,
      b: r.b
    });
  }
  return out;
}

/** Un morceau découvert rend-il libre le jour day : deux heures au moins, et un décollage de deux heures peut y commencer ce jour-là. */
const freeGap = (g, day) => g.b - g.a >= OCCUPY_MS && g.a < day + DAY && g.b - OCCUPY_MS >= day;

/** LA règle (ergonome, 23/12, avec sa mesure) : libre = un morceau découvert d'au moins OCCUPY_MS des plages qui ouvrent un thème.
 *  spans : les occupations du pilote, triées par from (spansOf). Avec day et model (la semaine relue) : les plages entières, et un
 *  décollage possible ce jour-là ; sans eux, les morceaux du jour (pieces) seuls. */
export function isFreeDay(pieces, spans, cats, day, model) {
  const whole = Number.isFinite(day) && model,
    gaps = gapsOf(whole ? rangesOf(model) : pieces, spans, cats);
  return whole ? gaps.some(g => freeGap(g, day)) : gaps.some(g => g.b - g.a >= OCCUPY_MS);
}

/** Disponible à l'heure at (dans le jour day) : [at, at + OCCUPY_MS[ entier dans un morceau découvert. */
const coversAt = (gaps, at, day) => at >= day && at < day + DAY && gaps.some(g => g.a <= at && at + OCCUPY_MS <= g.b);

/** L'heure courte de la V2 (hShort de shared/dispos_timeline.js) : « 18 », « 8:30 », « 0 » ; minuit du lendemain : « 24 ». */
function hShort(ms, day) {
  if (ms === day + DAY) return '24';
  const d = new Date(ms),
    m = d.getUTCMinutes();
  return m ? `${d.getUTCHours()}:${String(m).padStart(2, '0')}` : String(d.getUTCHours());
}

/** Les heures d'un morceau de plage : « 18–22Z », « 18:30–22Z » ; '' pour une journée entière (l'écran écrit alors son mot). */
export function hoursOf(piece, day) {
  return piece?.whole ? '' : `${hShort(piece.a, day)}–${hShort(piece.b, day)}Z`;
}

/** Les pilotes libres un jour (voir le contrat). */
export function freeOn(weeks, dayMs, {
  occupied,
  lang,
  config,
  at
} = {}) {
  if (!Number.isFinite(dayMs) || weeks === null || typeof weeks !== 'object' || Array.isArray(weeks)) return [];
  const day = Math.floor(dayMs / DAY) * DAY,
    week = D.isoWeek(day),
    li = langIndex(lang),
    cats = D.categoriesOf(config),
    when = typeof at === 'number' && Number.isFinite(at) ? at : NaN; // « pas d'heure » : jamais vrai dans une comparaison
  const out = [];
  for (const tri of Object.keys(weeks).filter(k => TRI.test(k)).sort().slice(0, MAX_PILOTS)) { // des clés PROPRES : jamais « __proto__ »
    let model = null;
    try {
      model = D.readWeek(weeks[tri], {
        tri,
        week,
        cats
      });
    } catch {
      model = null;
    }
    const pieces = piecesOfDay(model, day),
      gaps = gapsOf(rangesOf(model), spansOf(occupied, tri), cats); // les plages entières : une plage qui passe minuit compte d'un trait
    if (!gaps.some(g => freeGap(g, day))) continue;
    out.push({
      pilot: tri,
      // disponible à l'heure : [at, at + deux heures[ entier dans un morceau découvert
      covers: coversAt(gaps, when, day),
      first: pieces[0].a,
      pieces: pieces.map(x => {
        const c = D.catById(cats, x.cat);
        return {
          cat: x.cat,
          short: c ? D.shortLabel(c, li) : String(x.cat),
          label: c ? c.label[li] || c.label[0] : String(x.cat),
          hours: x.whole ? TX.whole[li] : hoursOf(x, day),
          whole: x.whole,
          color: D.groupById(c?.group)?.color || 'var(--sog-muted)'
        };
      })
    });
  }
  return out.sort((x, y) => y.covers - x.covers || x.first - y.first || x.pilot.localeCompare(y.pilot)).map(({
    pilot,
    covers,
    pieces
  }) => ({
    pilot,
    covers,
    pieces
  }));
}
