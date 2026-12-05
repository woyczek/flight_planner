// V3 missions — le SQUELETTE de « Créer une mission » (SOG-0664 ; maquette du 04/12, direction validée par l'ergonome le 04/12), le calcul
// pur. Ni page, ni stockage, ni réseau : quatre réglages (la durée estimée, le nombre d'équipes, un rendez-vous, un ravitaillement en vol)
// posés sur les lignes de la SÉANCE d'une mission encore vide — le Cadre (sa durée estimée), les Équipes, les Lieux (« à placer »), la route
// du départ et le déroulé. Rien n'est écrit dans un fichier ici : les écrivains de l'atelier (editor.js withCadre, withTeams, withPlaces,
// withRoute ; editor_flow.js withFlow) font le document, et « Enregistrer » reste le seul geste d'écriture.
//
// Règles (écrites dans DECISIONS.md comme notre choix, valeurs de départ ; tout se retouche ensuite dans l'atelier) :
//   - les durées sont celles de la V2 (le milieu des tailles XS à XL) : DURATIONS ; sans durée, aucune ligne n'a d'heure (« heure à donner »),
//     sauf le contact, qui suit l'entrée du ravitaillement ;
//   - pas de ligne « Arrivée prévue » (elle n'a pas de lieu, le lecteur dit déjà la durée) : la durée seule pose la durée estimée ;
//   - les équipes « Équipe A », « Équipe B »… (une à six) ;
//   - le rendez-vous au quart de la durée (± 5 min), l'entrée du ravitaillement à 0,45 de la durée (± 5 min), le contact dix minutes
//     après l'entrée (± 2 min), arrondis à cinq minutes (RULE) ;
//   - un nom par objet : le lieu et son événement portent le même nom (« Rendez-vous », « Entrée du ravitaillement », « Contact avec le
//     ravitailleur ») ; le rôle du lieu (sa sous-ligne, celle de la V2) le dit en minuscules ;
//   - toutes les équipes à chaque ligne du déroulé, et au rendez-vous.
//
// API :
//   DURATIONS ; TEAMS ([1, 6]) ; RULE ; round5(n) ; durText(min) → « 40 min », « 1 h 10 », « 4 h » ('' sans durée).
//   settingsOf(v) → { dur (minutes, 0 : sans), teams (1 à 6), rdv, aar } : les réglages lus, bornés (une entrée de la page, jamais
//     de confiance).
//   pose({ cadre, places, doc }, v, t) → { cadre, teams, places, route, flow } : les lignes de la séance avec le squelette posé
//     (NOUVEAUX objets ; `places` : les lignes des Lieux de la séance, le départ et l'arrivée de editor.js withEnds ; `doc` : le document
//     vide, pour les identifiants libres ; `t(clé, valeurs)` : les mots de l'atelier, editor_texts.js sk…). `route` : null sans lieu posé.
//   says(doc, t, tf) → [texte] : « Ce qui sera posé », une ligne par chose posée, cinq au plus — les équipes, la durée estimée, chaque ligne
//     du déroulé avec son heure TELLE QUE LE DÉROULÉ L'ÉCRIT (editor_flow.js rows : whenOf) et « lieu à placer » ; `doc` : le document de la
//     séance avec le squelette (le même que l'atelier ouvrira) ; `tf` : les mots du déroulé (editor_flow_texts.js). Ne lève jamais.
import * as ED from './editor.js';
import * as EF from './editor_flow.js';

export const DURATIONS = Object.freeze([40, 70, 135, 240, 390]);
export const TEAMS = Object.freeze([1, 6]);
export const RULE = Object.freeze({
  rdvAt: 0.25,
  aarAt: 0.45,
  contactAfter: 10,
  tol: Object.freeze({
    rdv: 5,
    aar: 5,
    contact: 2
  })
});
const LETTERS = 'ABCDEF';
const NBSP = ' '; // « 1 h 10 » ne se coupe jamais

/** Arrondi à cinq minutes, cinq au moins. */
export const round5 = n => Math.max(5, Math.round(n / 5) * 5);

/** Une durée en minutes dite comme la V2 : « 40 min », « 1 h 10 », « 4 h » ; '' sans durée. */
export function durText(min) {
  const n = Number(min);
  if (!Number.isInteger(n) || n <= 0) return '';
  if (n < 60) return `${n}${NBSP}min`;
  const h = Math.floor(n / 60),
    m = n % 60;
  return m ? `${h}${NBSP}h${NBSP}${String(m).padStart(2, '0')}` : `${h}${NBSP}h`;
}

/** Les réglages de la page, bornés (voir l'en-tête). */
export function settingsOf(v) {
  const d = Number(v?.dur),
    n = Number(v?.teams);
  return {
    dur: DURATIONS.includes(d) ? d : 0,
    teams: Number.isInteger(n) && n >= TEAMS[0] && n <= TEAMS[1] ? n : TEAMS[0],
    rdv: v?.rdv === true,
    aar: v?.aar === true
  };
}

/** Le squelette posé sur les lignes de la séance (voir l'en-tête). */
export function pose({
  cadre,
  places,
  doc
}, v, t) {
  const o = settingsOf(v),
    names = Array.from({
      length: o.teams
    }, (_, i) => t('skTeam', {
      l: LETTERS[i]
    })),
    letters = names.map((_, i) => LETTERS[i]),
    teams = names.map(name => ({
      i: -1,
      name,
      service: '',
      type: '',
      role: ''
    }));
  let rows = (Array.isArray(places) ? places : []).map(p => ({
    ...p
  }));
  // un lieu neuf par editor.js newPlace (son rang parmi les sortes, un identifiant libre, « à placer ») ; son nom et son rôle dans la langue
  const add = (kind, name, role, extra = {}) => {
    const made = ED.newPlace(rows, kind, doc, null);
    if (!made) return '';
    const r = {
      ...made.rows[made.at],
      name,
      role,
      ...extra
    };
    rows = made.rows.map((x, i) => i === made.at ? r : x);
    return r.id;
  };
  const rdv = o.rdv ? add('rdv', t('skRdv'), t('skRdvRole'), {
      participants: names.join(', ')
    }) : '',
    arIn = o.aar ? add('pt', t('skAarIn'), t('skAarInRole')) : '',
    arCt = o.aar ? add('pt', t('skAarContact'), t('skAarContactRole')) : '',
    posed = [rdv, arIn, arCt].filter(Boolean),
    flow = [],
    at = f => o.dur ? round5(o.dur * f) : null,
    ev = (title, place, refKind, refId, offset, tol) => {
      const id = EF.nextEventId(doc, flow);
      if (!id) return '';
      flow.push({
        i: -1,
        id,
        title,
        text: '',
        place: place.toUpperCase(),
        teams: letters,
        refKind,
        refId,
        offset,
        early: tol,
        late: tol,
        imposed: false,
        legacy: false,
        at: ''
      });
      return id;
    };
  if (rdv) ev(t('skRdv'), rdv, 'takeoff', '', at(RULE.rdvAt), RULE.tol.rdv);
  if (arIn) {
    const entry = ev(t('skAarIn'), arIn, 'takeoff', '', at(RULE.aarAt), RULE.tol.aar);
    if (arCt && entry) ev(t('skAarContact'), arCt, 'event', entry, RULE.contactAfter, RULE.tol.contact);
  }
  return {
    cadre: {
      ...cadre,
      duration: o.dur ? String(o.dur) : ''
    },
    teams,
    places: rows,
    route: posed.length ? ['ORIGIN', ...posed, 'DESTINATION'] : null,
    flow
  };
}

/** « Ce qui sera posé » (voir l'en-tête). */
export function says(doc, t, tf) {
  try {
    const out = [],
      teams = ED.teamsOf(doc).map(x => x.name).filter(Boolean),
      dur = durText(ED.cadreOf(doc).duration);
    if (teams.length) out.push(teams.join(', '));
    if (dur) out.push(t('skDurLine', {
      d: dur
    }));
    for (const r of EF.rows(doc, EF.read(doc), [], tf, ED.placesOf(doc)))
      if (r.kind === 'event') out.push(`${r.when} · ${r.title} · ${t('skToPlace')}`);
    return out.slice(0, 5);
  } catch {
    return [];
  }
}
