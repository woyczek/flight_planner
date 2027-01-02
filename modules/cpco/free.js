// V3 cpco — « libre » un jour donné (SOG-0826, lots L3 et L4) : la règle, UNE fois, pour la « Semaine » de Coordination (week.js) et pour
// « Affecter cette mission » de Missions (modules/missions/assign_view.js, qui n'importe QUE ce fichier). Pur : ni page, ni ctx, ni
// lecture de fichier, ni réseau ; l'appelant lit les fichiers et donne ici ce qu'il a lu. N'importe que dispos.js et OCCUPY_MS de
// modules/missions/assigned.js (aucun cycle : assigned.js n'importe rien de Coordination ; ni week.js).
//
// ------------------------------------------------------------------------------------------------------------------------------ CONTRAT
// Ce qui suit est un contrat avec Missions : une signature ou une forme changée fait rejouer les cas d'« Affecter » (et N320).
//
//   Les fichiers à lire : disponibilites/<TRI>/<AAAA>-Wnn.json, un par pilote et par semaine ISO : ceux de la semaine du jour, et pour
//   la lecture À L'HEURE ceux de la semaine d'avant (weeksToRead).
//
//   weeksToRead(dayMs) → [semaine du jour, semaine d'avant] (« AAAA-Wnn »), [] pour un jour illisible. Pur. Le passage d'année suit les
//       semaines ISO : un lundi 4 janvier 2027 → ['2027-W01', '2026-W53']. Chacune se lit par weekFilesFor ; la première donne `weeks`
//       à freeOn, la seconde `prev`.
//
//   weekFilesFor(paths, week) → [{ tri, path }]
//       Les fichiers de la semaine `week` (« 2026-W52 ») parmi des chemins listés (ctx.data.list('disponibilites/')) : un par trigramme
//       valide (trois capitales), par trigramme, MAX_PILOTS au plus. Le chemin rendu est REFAIT du trigramme et de la semaine : un
//       « ../x », un trigramme en minuscules, une autre semaine n'y entrent pas. [] pour une semaine invalide ou une liste qui n'en est pas une.
//
//   freeOn(weeks, dayMs, { occupied, lang, config, at, prev }) → [{ pilot, covers, pieces: [{ cat, short, label, hours, whole, color }] }]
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
//       · at : l'instant du décollage, en ms (facultatif) ; un nombre qui n'est pas fini (NaN, un texte, absent) vaut « pas d'heure » ;
//       · prev : { TRI: document } de la semaine ISO d'AVANT (facultatif), tel que lu, relu comme weeks (readWeek, non fiable, borné) ;
//         seul le pilote qui a une clé dans weeks y est cherché. Il ne sert qu'à l'HEURE (covers, et la plage qui couvre `at`) : une
//         plage du dimanche 22:00Z au lundi 03:00Z s'écrit en deux fichiers (dispos.js spillOf, comme la V2 : dimanche 22–24Z, lundi
//         0–3Z) ; avec prev, un décollage lundi 00:30Z la voit entière, montrée « 22–03Z ». prev ne rend jamais un pilote libre au jour
//         et n'ajoute rien aux plages du jour, sauf la plage qui couvre `at`, montrée entière à la place de son morceau du jour.
//       Les plages d'un jour (ergonome, 23/12) : une plage qui passe minuit est UNE plage du jour où elle commence, entière (« Pour tout
//       22–01Z » le mardi, rien d'elle le mercredi) ; deux plages DÉCLARÉES de même catégorie bout à bout à minuit n'en font qu'une. Une
//       plage de plus de 24 heures (des congés sur trois jours) reste coupée par jour, comme en L2.
//       Libre (ergonome, 23/12, avec sa MESURE) = il reste, dans les plages du jour qui ouvrent un thème de mission (dispos.js
//       opensMission), un morceau DÉCOUVERT d'au moins OCCUPY_MS (deux heures). Des plages bout à bout ne s'additionnent que si elles
//       ouvrent au moins UN thème commun (sharesTheme : 18–19Z « Pour tout » + 19–20Z « Vol exercice » font deux heures ; « Vol exercice »
//       + « Ctrl exercice » non) ; les occupations bout à bout s'additionnent. Exemples : 18–22Z sans occupation, libre ; 18–20Z, libre
//       (deux heures pile) ; 18–23Z avec une astreinte 19–23Z, PAS libre (une heure découverte).
//       pieces : TOUTES les plages du jour du pilote (voir plus haut), dans l'ordre des heures ; quand covers, la plage qui couvre `at`
//       vient en tête si elle n'est pas une plage du jour telle quelle (une plage d'un autre jour, ou de la veille avec sa suite du
//       jour : elle remplace alors ce morceau) — cat : l'identifiant de la catégorie ; short : son mot court (14 signes au plus) ; label : son libellé entier ;
//       hours : « 18–22Z », « 18:30–22Z », « 22–24Z », « 22–01Z » (le lendemain sur deux chiffres), « 22–01:30Z », ou le mot de la
//       journée entière (« journée », « all day », « ganztägig », « todo el día ») ; whole : vrai pour une journée entière ; color : le
//       jeton de couleur du groupe (« var(--sog-ok) »…), jamais une couleur d'un fichier.
//       covers : vrai quand [at, at + OCCUPY_MS[ est ENTIER dans les plages qui ouvrent un thème commun et n'est touché par aucune
//       occupation — en temps RÉEL : un décollage mercredi 00:30Z est couvert par la plage de mardi 22–03Z (ce pilote est alors rendu,
//       avec cette plage, même s'il n'est pas libre le mercredi). Bornes [début, fin[ partout (une plage 18–22Z rend disponible à 20:00Z,
//       deux heures pile, pas à 20:30Z ; une occupation qui finit à 18:00Z ne touche pas 18:00Z). Les plages de prev y comptent (un
//       dimanche 22–24Z et sa suite lundi 0–3Z couvrent lundi 00:30Z ; 22–24Z et 0–1:30Z non, il reste une heure). Sans `at`, ou `at`
//       hors du jour : false pour tous. Exemple : plage 18–22Z sans occupation : disponible à 19:00Z, pas à 21:00Z.
//       Ordre : ceux qui couvrent `at` d'abord, puis les autres libres du jour ; dans chaque groupe, par l'heure de la première plage du
//       jour, puis par trigramme. MAX_PILOTS pilotes au plus, lus et rendus.
//
//   declaredOn(weeks, dayMs, tri, { lang, config, prev, at }) → [{ cat, short, hours, whole }] (L4b point 3 ; le lecteur : pilotStateOn
//       de modules/missions/pilot_state.js, Création) : ce que le pilote tri a DÉCLARÉ d'occupé ou d'indisponible le jour UTC de dayMs —
//       les plages des catégories des groupes « occupe » et « indispo » (dispos.js GROUPS), jamais « dispo » ni « exercice ».
//       · weeks, prev, lang, config : comme freeOn, la MÊME lecture non fiable (readWeek, bornes, clés propres) ; tri : un trigramme
//         (/^[A-Z]{3}$/), une clé PROPRE de weeks ; sinon [] ;
//       · at (facultatif) : un instant en ms DANS le jour — seules les plages qui RECOUVRENT at ([début, fin[ ; une journée entière
//         recouvre tout le jour), une plage commencée la veille comprise (prev pour la veille dans la semaine d'avant, comme freeOn :
//         dimanche 22–24Z + lundi 0–3Z, à lundi 00:30Z, « 22–03Z ») ; sans at, at illisible ou hors du jour : toutes les plages du jour
//         de ces groupes (une plage qui passe minuit est du jour où elle commence ; prev n'y ajoute rien).
//       cat : l'identifiant de la catégorie ; short : son mot court (la liste fermée, dans la langue) ; hours : « 8–12Z », « 18:30–22Z »,
//       « 22–01Z », ou le mot de la journée entière de Coordination (TX.whole : « journée », « all day », « ganztägig », « todo el día ») ;
//       whole : vrai pour une journée entière. Dans l'ordre des heures, DECLARED_MAX (12) au plus ; une entrée hostile rend [], sans
//       jamais lever. Exemple : JKL congés lundi → [{ cat: 'conges', short: 'Congés', hours: 'journée', whole: true }] ; DEF « Vol hors
//       cie » 19–23Z, à 10:00Z → [], à 20:00Z → [{ cat: 'vol_hors', short: 'Vol hors cie', hours: '19–23Z', whole: false }].
//
//   sharesTheme(catA, catB, domains) → deux catégories (dispos.js catById) ouvrent-elles au moins UN thème commun ? D'après leur champ
//       `open` : « all » recoupe tout ce qui ouvre quelque chose ; « domain:d » et « prefs:d » recoupent le domaine d et ses thèmes ; une
//       liste de thèmes recoupe ses thèmes ; « none » (ou illisible) ne recoupe rien. domains : { d: [thèmes] }, DOMAINS de la V2 sinon.
//   themeOfFamily(family) → le thème d'une famille de mission (SOG-1025) : elle-même quand un domaine l'a ; celui des alias de la V2 (SOF et SURVEY
//       → SPECIAL, MEDEVAC → HEMS…) ; '*' pour TRAINING, que toute catégorie de vol ouvre ; '' pour une famille que la V2 ne rattachait à rien
//       (COMMERCIAL) : seul « Pour tout » l'accepte. Lue d'un fichier écrit par n'importe quel pilote : seules ses lettres comptent.
//   opensFamily(cat, family, domains) → un pilote qui a déclaré cette catégorie accepte-t-il cette famille ? La règle de sharesTheme, sur son
//       thème. Une mission sans famille : toute catégorie de vol qui ouvre un thème.
//   OCCUPY_MS : deux heures (2 × 3 600 000 ms), celui de modules/missions/assigned.js (LE nombre de la suite), ré-exporté ici — la
//       durée d'une mission et la mesure de « libre ».
//
//   Pas de `busy` : il est remplacé par `occupied` (L4 ; α, pas de compatibilité ascendante).
// ------------------------------------------------------------------------------------------------------------------------------
//
// Le reste est partagé avec week.js (une seule définition de la règle) : piecesOfDay, spansOf, gapsOf, freePiecesOn, isFreeDay,
// firstFreeAt, hoursOf, sharesTheme. freePiecesOn(pieces, spans, cats) → les morceaux libres du jour [{ a, b, at }], que « Affecter à une
// mission… » de la Semaine offre au choix quand il y en a plusieurs ; isFreeDay : au moins un ; firstFreeAt : le at du premier (L4b).
import * as D from './dispos.js'; // la relecture bornée d'une semaine, les catégories, « ouvre un thème » (opensMission), les semaines ISO
import {
  OCCUPY_MS
} from '../missions/assigned.js'; // deux heures : ce qu'occupe une mission (Création), et la mesure de « libre »

/** Ré-exporté pour le contrat : Missions et le banc le lisent ici comme avant. */
export {
  OCCUPY_MS
};

const DAY = 864e5;

/** Les pilotes lus et rendus au plus, et les fichiers de disponibilités lus au plus pour une semaine (un par pilote) : deux cents. */
export const MAX_PILOTS = 200;

/** Les intervalles d'occupation lus au plus pour UN pilote : cinq mille (occupationsOf en rend quelques-uns par jour). */
export const OCC_MAX = 5000;

/** Les plages déclarées rendues au plus (declaredOn). */
export const DECLARED_MAX = 12;

/** Les groupes de catégories que declaredOn rend : ce qui empêche (occupé, indisponible), jamais dispo ni exercice. */
const DECLARED_GROUPS = ['occupe', 'indispo'];

/** Les morceaux libres d'un jour rendus au plus (freePiecesOn) : douze morceaux de deux heures remplissent un jour. */
export const FREE_PIECES_MAX = 12;

/** Les domaines et leurs thèmes (familles de mission), ceux de la V2 (shared/dispos.js) : ce que « domain:d » et « prefs:d » ouvrent
 *  (sans les préférences d'un pilote, « prefs:d » ouvre tout le domaine, comme la V2 sans préférence). */
export const DOMAINS = Object.freeze({
  secu: Object.freeze(['HEMS', 'SAR', 'FIRE', 'LE', 'HADR']),
  defense: Object.freeze(['COMBAT', 'ISR', 'COMMAND', 'AAR', 'AIRLIFT', 'AIRBORNE', 'MARITIME', 'SPECIAL'])
});

/** Tout : ce qu'ouvre « all ». */
const ALL = '*';

/** Les thèmes qu'ouvre une catégorie, en ensemble : { '*' } pour « all » ; le domaine (« @d ») et ses thèmes pour « domain:d » et
 *  « prefs:d » ; ses thèmes pour une liste ; vide pour « none » ou ce qui ne se lit pas. */
function themesOf(cat, domains) {
  const o = cat !== null && typeof cat === 'object' ? ownOf(cat, 'open') : undefined;
  if (o === 'all') return new Set([ALL]);
  if (Array.isArray(o)) return new Set(o.slice(0, 50).filter(x => typeof x === 'string' && x !== ALL));
  const m = typeof o === 'string' ? /^(?:domain|prefs):([a-z][a-z0-9_]{0,31})$/.exec(o) : null;
  if (!m) return new Set();
  const list = ownOf(domains !== null && typeof domains === 'object' ? domains : DOMAINS, m[1]);
  return new Set([`@${m[1]}`, ...(Array.isArray(list) ? list.slice(0, 50).filter(x => typeof x === 'string' && x !== ALL) : [])]);
}

/** Ce que deux ensembles de thèmes ont en commun (« * » : tout ce que l'autre ouvre). */
function common(a, b) {
  if (a.has(ALL)) return new Set(b);
  if (b.has(ALL)) return new Set(a);
  return new Set([...a].filter(x => b.has(x)));
}

/** Deux catégories ouvrent-elles au moins UN thème commun (voir le contrat) ? Pur. */
export function sharesTheme(catA, catB, domains = DOMAINS) {
  return common(themesOf(catA, domains), themesOf(catB, domains)).size > 0;
}

/** Les familles sans thème propre → leur thème : les alias de la V2, tels qu'ils étaient (shared/dispos.js, lignes 100 à 106, lus par themeOfFamily,
 *  ligne 329, et opens, ligne 359). FI, le contrôle en vol, est FLIGHT INSPECTION sous le nom qu'écrit le registre
 *  (shared/mission_core/vocab.js, ligne 268) : le même thème. COMMERCIAL n'y était rangée nulle part : elle ne l'est pas ici non plus. */
const FAMILY_ALIAS = Object.freeze({
  MEDEVAC: 'HEMS',
  SOF: 'SPECIAL',
  FLIGHTINSPECTION: 'SPECIAL',
  FI: 'SPECIAL',
  SURVEY: 'SPECIAL',
  TRAINING: ALL
});

/** Le thème d'une famille de mission (voir le contrat). Pur. */
export function themeOfFamily(family) {
  const f = typeof family === 'string' ? family.slice(0, 40).toUpperCase().replace(/[^A-Z]/g, '') : '';
  return ownOf(FAMILY_ALIAS, f) ?? (Object.values(DOMAINS).some(list => list.includes(f)) ? f : '');
}

/** Cette catégorie accepte-t-elle cette famille (voir le contrat) ? Pur. */
export function opensFamily(cat, family, domains = DOMAINS) {
  const own = themesOf(cat, domains),
    theme = themeOfFamily(family);
  if (own.has(ALL)) return true;
  if (theme === ALL || !family) return [...own].some(x => x !== 'CONTROLE');
  return !!theme && sharesTheme(cat, {
    open: [theme]
  }, domains);
}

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

/** Les plages d'une semaine relue (readWeek) rangées par jour (voir le contrat) : [{ a, b, cat, day, whole }] par heure — une plage
 *  de 24 heures au plus est UNE plage du jour où elle commence, entière ; deux plages de même catégorie bout à bout à minuit n'en font
 *  qu'une ; une plage de plus de 24 heures est coupée par jour ; whole : de minuit à minuit. */
export function piecesOfWeek(model) {
  const ranges = (Array.isArray(model?.ranges) ? model.ranges : []).map(r => ({
      a: D.minuteOf(r.start),
      b: D.minuteOf(r.end),
      cat: r.cat
    })).filter(x => x.a < x.b).sort((x, y) => x.a - y.a),
    joined = [];
  for (const x of ranges) {
    const last = joined[joined.length - 1];
    if (last && last.cat === x.cat && last.b === x.a && x.a % DAY === 0) last.b = x.b; // bout à bout à minuit, même catégorie : une plage
    else joined.push({
      ...x
    });
  }
  const out = [];
  for (const x of joined) {
    if (x.b - x.a <= DAY) {
      const day = Math.floor(x.a / DAY) * DAY;
      out.push({
        ...x,
        day,
        whole: x.a === day && x.b === day + DAY
      });
      continue;
    }
    for (let day = Math.floor(x.a / DAY) * DAY; day < x.b; day += DAY) out.push({ // plus de 24 heures : un morceau par jour
      a: Math.max(x.a, day),
      b: Math.min(x.b, day + DAY),
      cat: x.cat,
      day,
      whole: x.a <= day && x.b >= day + DAY
    });
  }
  return out;
}

/** Les plages du jour day (minuit UTC) d'une semaine relue : [{ a, b, cat, day, whole }] par heure (piecesOfWeek). */
export function piecesOfDay(model, day) {
  return piecesOfWeek(model).filter(x => x.day === day);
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

/** Les morceaux DÉCOUVERTS des plages qui ouvrent un thème : leurs suites bout à bout qui ouvrent au moins un thème commun (sharesTheme,
 *  étendu à toute la suite), moins l'union des occupations (spans, triées par from : spansOf) — [{ a, b }]. Chaque plage commence une
 *  suite qui va aussi loin qu'un thème reste commun (« Vol exercice », « Pour tout », « Ctrl exercice » bout à bout : 18–20Z puis
 *  19–21Z) ; les morceaux de suites qui se recoupent peuvent se recouper. ranges : [{ a, b, cat }] ; domains : voir sharesTheme. */
export function gapsOf(ranges, spans, cats, domains = DOMAINS) {
  const open = (ranges || []).filter(x => x.a < x.b && D.opensMission(D.catById(cats, x.cat))).sort((x, y) => x.a - y.a).map(x => ({
      a: x.a,
      b: x.b,
      th: themesOf(D.catById(cats, x.cat), domains)
    })),
    runs = [];
  for (let i = 0; i < open.length; i++) {
    let th = open[i].th,
      b = open[i].b;
    for (let j = i + 1; j < open.length && open[j].a <= b; j++) {
      const both = common(th, open[j].th);
      if (!both.size) break; // plus de thème commun : la suite s'arrête là
      th = both;
      b = Math.max(b, open[j].b);
    }
    if (!runs.some(r => r.a <= open[i].a && b <= r.b)) runs.push({ // une suite déjà contenue dans une autre n'apporte rien
      a: open[i].a,
      b
    });
  }
  const occ = Array.isArray(spans) ? spans : [],
    out = [];
  for (const r of runs) {
    let cur = r.a; // découvert à partir d'ici
    for (const o of occ) {
      if (o.to <= cur) continue;
      if (o.from >= r.b) break;
      if (o.from > cur) out.push({
        a: cur,
        b: o.from
      });
      cur = Math.max(cur, o.to);
      if (cur >= r.b) break;
    }
    if (cur < r.b) out.push({
      a: cur,
      b: r.b
    });
  }
  return out;
}

/** LA règle (ergonome, 23/12, avec sa mesure), en morceaux : les morceaux découverts d'au moins OCCUPY_MS dans les plages du jour
 *  (pieces : piecesOfDay ; spans : les occupations du pilote, triées par from, spansOf ; domains : voir sharesTheme), dans l'ordre des
 *  heures — [{ a, b, at }]. Deux morceaux qui se recoupent (deux suites de thèmes qui se chevauchent, gapsOf) n'en font qu'un : le choix
 *  d'une heure, pas d'un thème. at : le début du morceau, l'heure qu'« Affecter à une mission… » pré-remplit (L4b) ; null quand il
 *  commence au début d'une journée entière (« journée » ne fixe pas d'heure : le jour seul). FREE_PIECES_MAX au plus ; [] pour ce qui ne
 *  se lit pas. Pur. */
export function freePiecesOn(pieces, spans, cats, domains = DOMAINS) {
  const list = Array.isArray(pieces) ? pieces : [],
    gaps = gapsOf(list, Array.isArray(spans) ? spans : [], cats, domains).filter(g => g.b - g.a >= OCCUPY_MS).sort((x, y) => x.a - y.a ||
      x.b - y.b),
    out = [];
  for (const g of gaps) {
    const last = out[out.length - 1];
    if (last && g.a < last.b) last.b = Math.max(last.b, g.b); // recoupe le précédent : le même morceau, allongé
    else out.push({
      a: g.a,
      b: g.b
    });
  }
  return out.slice(0, FREE_PIECES_MAX).map(g => ({
    a: g.a,
    b: g.b,
    at: list.some(x => x.whole && x.a === g.a) ? null : g.a
  }));
}

/** Libre ce jour-là : au moins un morceau libre (freePiecesOn). */
export function isFreeDay(pieces, spans, cats, domains = DOMAINS) {
  return freePiecesOn(pieces, spans, cats, domains).length > 0;
}

/** L'heure qu'une plage FIXE pour affecter (L4b) : le at du premier morceau libre (freePiecesOn) ; null quand le pilote n'est pas libre
 *  ce jour-là, ou quand ce morceau commence au début d'une journée entière (le jour seul). Pur. */
export function firstFreeAt(pieces, spans, cats, domains = DOMAINS) {
  const first = freePiecesOn(pieces, spans, cats, domains)[0];
  return first ? first.at : null;
}

/** Disponible à l'heure at (dans le jour day), en temps réel : [at, at + OCCUPY_MS[ entier dans un morceau découvert. */
const coversAt = (gaps, at, day) => at >= day && at < day + DAY && gaps.some(g => g.a <= at && at + OCCUPY_MS <= g.b);

/** L'heure courte de la V2 (hShort de shared/dispos_timeline.js) : « 18 », « 8:30 », « 0 » ; minuit du lendemain : « 24 » ; une heure
 *  du lendemain sur deux chiffres : « 01 », « 01:30 » (la plage passe minuit). */
function hShort(ms, day) {
  if (ms === day + DAY) return '24';
  const d = new Date(ms),
    m = d.getUTCMinutes(),
    h = ms > day + DAY ? String(d.getUTCHours()).padStart(2, '0') : String(d.getUTCHours());
  return m ? `${h}:${String(m).padStart(2, '0')}` : h;
}

/** Les heures d'une plage du jour : « 18–22Z », « 18:30–22Z », « 22–01Z » ; '' pour une journée entière (l'écran écrit alors son mot).
 *  day : le jour de la plage (piece.day, sinon celui donné). */
export function hoursOf(piece, day) {
  const d = Number.isFinite(piece?.day) ? piece.day : day;
  return piece?.whole ? '' : `${hShort(piece.a, d)}–${hShort(piece.b, d)}Z`;
}

/** Les semaines à lire pour un jour (voir le contrat) : [semaine du jour, semaine d'avant], [] pour un jour illisible. Pur. */
export function weeksToRead(dayMs) {
  if (typeof dayMs !== 'number' || !Number.isFinite(dayMs)) return [];
  const week = D.isoWeek(Math.floor(dayMs / DAY) * DAY),
    before = week ? D.shiftWeek(week, -1) : '';
  return week && before ? [week, before] : [];
}

/** Un document de semaine relu (readWeek, non fiable), null s'il ne se lit pas. */
function readOf(doc, tri, week, cats) {
  try {
    return D.readWeek(doc, {
      tri,
      week,
      cats
    });
  } catch {
    return null;
  }
}

/** Les pilotes libres un jour (voir le contrat). */
export function freeOn(weeks, dayMs, {
  occupied,
  lang,
  config,
  at,
  prev
} = {}) {
  if (!Number.isFinite(dayMs) || weeks === null || typeof weeks !== 'object' || Array.isArray(weeks)) return [];
  const day = Math.floor(dayMs / DAY) * DAY,
    week = D.isoWeek(day),
    before = D.shiftWeek(week, -1),
    earlierOk = prev !== null && typeof prev === 'object' && !Array.isArray(prev),
    li = langIndex(lang),
    cats = D.categoriesOf(config),
    when = typeof at === 'number' && Number.isFinite(at) ? at : NaN; // « pas d'heure » : jamais vrai dans une comparaison
  const out = [];
  for (const tri of Object.keys(weeks).filter(k => TRI.test(k)).sort().slice(0, MAX_PILOTS)) { // des clés PROPRES : jamais « __proto__ »
    const model = readOf(weeks[tri], tri, week, cats),
      earlier = earlierOk ? readOf(ownOf(prev, tri), tri, before, cats) : null,
      all = piecesOfWeek(model),
      // pour l'HEURE seulement : la semaine d'avant devant celle du jour — le dimanche 22–24Z rejoint sa suite du lundi 0–3Z (même
      // catégorie, bout à bout à minuit), ce que spillOf avait coupé en deux fichiers
      around = earlier ? piecesOfWeek({
        ranges: [...earlier.ranges, ...(model ? model.ranges : [])]
      }) : all,
      spans = spansOf(occupied, tri),
      today = all.filter(x => x.day === day), // le jour : sa semaine seule (prev n'y ajoute rien)
      // disponible à l'heure, en temps réel : une plage de la veille qui passe minuit comprise, celle de la semaine d'avant aussi
      covers = coversAt(gapsOf(around, spans, cats), when, day);
    if (!covers && !isFreeDay(today, spans, cats)) continue;
    // la plage qui couvre `at`, quand elle n'est pas une plage du jour telle quelle, est dite en tête, entière, à la place des
    // morceaux du jour qu'elle contient (celle qui le rend disponible)
    const hit = covers ? around.filter(x => x.a <= when && when < x.b && !today.some(t => t.a === x.a && t.b === x.b)) : [],
      pieces = hit.length ? [...hit, ...today.filter(t => !hit.some(h => h.a <= t.a && t.b <= h.b))] : today;
    out.push({
      pilot: tri,
      covers,
      first: pieces[0].a,
      pieces: pieces.map(x => {
        const c = D.catById(cats, x.cat);
        return {
          cat: x.cat,
          short: c ? D.shortLabel(c, li) : String(x.cat),
          label: c ? c.label[li] || c.label[0] : String(x.cat),
          hours: x.whole ? TX.whole[li] : hoursOf(x),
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

/** Ce qu'un pilote a déclaré d'occupé ou d'indisponible un jour, à une heure s'il y en a une (voir le contrat). Pur. */
export function declaredOn(weeks, dayMs, tri, opts) {
  if (!Number.isFinite(dayMs) || weeks === null || typeof weeks !== 'object' || Array.isArray(weeks) || typeof tri !== 'string' || !TRI
    .test(tri)) return [];
  const o = opts !== null && typeof opts === 'object' && !Array.isArray(opts) ? opts : {},
    prev = ownOf(o, 'prev'),
    at = ownOf(o, 'at'),
    day = Math.floor(dayMs / DAY) * DAY,
    week = D.isoWeek(day),
    li = langIndex(ownOf(o, 'lang')),
    cats = D.categoriesOf(ownOf(o, 'config')),
    when = typeof at === 'number' && at >= day && at < day + DAY ? at : NaN, // hors du jour, illisible : « pas d'heure »
    model = readOf(ownOf(weeks, tri), tri, week, cats);
  if (!model) return [];
  const earlier = prev !== null && typeof prev === 'object' && !Array.isArray(prev) && Number.isFinite(when) ? readOf(ownOf(prev, tri),
      tri, D.shiftWeek(week, -1), cats) : null,
    // à l'heure : en temps réel, la veille comprise (sa semaine d'avant aussi, prev) ; au jour : les plages du jour, sa semaine seule
    list = Number.isFinite(when) ? piecesOfWeek(earlier ? {
      ranges: [...earlier.ranges, ...model.ranges]
    } : model).filter(x => x.a <= when && when < x.b) : piecesOfDay(model, day);
  return list.filter(x => DECLARED_GROUPS.includes(D.catById(cats, x.cat)?.group)).sort((x, y) => x.a - y.a || x.b - y.b).slice(0,
    DECLARED_MAX).map(x => ({
    cat: x.cat,
    short: D.shortLabel(D.catById(cats, x.cat), li),
    hours: x.whole ? TX.whole[li] : hoursOf(x),
    whole: x.whole
  }));
}
