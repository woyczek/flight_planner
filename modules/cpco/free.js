// V3 cpco — « libre » un jour donné (SOG-0826, lot L3) : la règle, UNE fois, pour la « Semaine » de Coordination (week.js) et pour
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
//   freeOn(weeks, dayMs, { busy, lang, config, at }) → [{ pilot, covers, pieces: [{ cat, short, label, hours, whole, color }] }]
//       Les pilotes LIBRES le jour UTC qui commence à dayMs (minuit UTC ; un instant du jour est ramené à son minuit).
//       · weeks : { TRI: document } — les documents TELS QUE LUS (data.get) des fichiers de weekFilesFor ; chacun est relu ici par
//         dispos.js readWeek (non fiable : clés propres, 200 plages au plus, dates bornées à la semaine, le pilote et la semaine du
//         document vérifiés) ; un document illisible ne compte pas ;
//       · busy : les trigrammes qui ont DÉJÀ une mission ce jour-là (un Set ou une liste) ; un pilote occupé n'est jamais libre. Pour
//         Missions : les pilotes affectés à N'IMPORTE QUELLE mission ce jour-là (lus de missions/affectations.json, lignes non annulées),
//         pas seulement ceux de la mission affichée ; la Semaine donne les siennes ;
//       · lang : 'fr' | 'en' | 'de' | 'es' ou 0..3 — la langue des mots (short, label, hours d'une journée entière) ;
//       · config : le document config/disponibilites.json tel que lu (facultatif : les catégories de la compagnie, sinon celles de la V2) ;
//       · at : l'instant du décollage, en ms (facultatif) ; un nombre qui n'est pas fini (NaN, un texte, absent) vaut « pas d'heure ».
//       Libre = au moins une plage du jour d'une catégorie qui ouvre un thème de mission (dispos.js opensMission) et pas dans busy.
//       pieces : TOUTES les plages du jour du pilote, coupées aux bornes UTC du jour (une plage qui passe minuit compte dans les deux
//       jours), dans l'ordre des heures — cat : l'identifiant de la catégorie ; short : son mot court (14 signes au plus) ; label : son
//       libellé entier ; hours : « 18–22Z », « 18:30–22Z », « 0–1:30Z », « 22–24Z », ou le mot de la journée entière (« journée »,
//       « all day », « ganztägig », « todo el día ») ; whole : vrai pour une journée entière ; color : le jeton de couleur du groupe
//       (« var(--sog-ok) »…), jamais une couleur d'un fichier.
//       covers : vrai quand une plage du pilote d'une catégorie qui ouvre un thème de mission couvre `at` — bornes [début, fin[ : la fin
//       est exclue (une plage 18–19Z ne couvre pas 19:00Z) ; une plage qui passe minuit couvre aussi le début du jour suivant. Sans `at`,
//       ou `at` hors du jour : false pour tous.
//       Ordre : ceux qui couvrent `at` d'abord, puis les autres libres du jour ; dans chaque groupe, par l'heure de la première plage du
//       jour, puis par trigramme. MAX_PILOTS pilotes au plus, lus et rendus.
// ------------------------------------------------------------------------------------------------------------------------------
//
// Le reste est partagé avec week.js (une seule définition de la règle) : piecesOfDay, isFreeDay, hoursOf.
import * as D from './dispos.js'; // la relecture bornée d'une semaine, les catégories, « ouvre un thème » (opensMission), les semaines ISO

const DAY = 864e5;

/** Les pilotes lus et rendus au plus, et les fichiers de disponibilités lus au plus pour une semaine (un par pilote) : deux cents. */
export const MAX_PILOTS = 200;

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

/** LA règle : libre = au moins une plage d'une catégorie qui ouvre un thème de mission, et aucune mission ce jour-là. */
export function isFreeDay(pieces, hasMission, cats) {
  return !hasMission && (pieces || []).some(x => D.opensMission(D.catById(cats, x.cat)));
}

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
  busy,
  lang,
  config,
  at
} = {}) {
  if (!Number.isFinite(dayMs) || weeks === null || typeof weeks !== 'object' || Array.isArray(weeks)) return [];
  const day = Math.floor(dayMs / DAY) * DAY,
    week = D.isoWeek(day),
    li = langIndex(lang),
    cats = D.categoriesOf(config),
    when = typeof at === 'number' && Number.isFinite(at) ? at : NaN, // « pas d'heure » : jamais vrai dans une comparaison
    taken = new Set([...(busy instanceof Set || Array.isArray(busy) ? busy : [])].slice(0, 5000).filter(t => typeof t === 'string').map(t =>
      t
      .trim().toUpperCase()));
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
    const pieces = piecesOfDay(model, day);
    if (!isFreeDay(pieces, taken.has(tri), cats)) continue;
    out.push({
      pilot: tri,
      covers: pieces.some(x => x.a <= when && when < x.b && D.opensMission(D.catById(cats, x.cat))),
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
