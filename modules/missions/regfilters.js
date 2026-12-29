// V3 missions — les filtres de la liste, repris du registre de la V2 (shared/mission_registry.js : statut, théâtre, rendez-vous, équipes,
// ravitaillement en vol), l'export CSV des missions retenues et les pastilles (statut, nombre de CR). Le calcul pur, plus le dessin
// de la barre de filtres ; aucune lecture ni écriture ici : le module garde les filtres d'une visite à l'autre (cache/missions/filters.json,
// politique « cache », sur l'appareil seul) et lit les faits d'une ligne dans le registre (factsOf) — des champs de la V2 (rdv, aar,
// teamCount, theatre, status…), NON FIABLES comme tout fichier de data/ : listes fermées, nombres bornés, textes coupés.
//
//   FILTERS_PATH : le fichier de cache des filtres gardés.
//   EMPTY : l'état sans filtre ; clean(doc) → l'état lu d'un fichier non fiable (clés connues seulement) ; active(f) → vrai si un filtre agit.
//   factsOf(doc, readRegistry) → Map id → { series, rdv, aar, teams, teamTypes, theatre, status, flownAt, notes } (null : champ absent de la ligne).
//   statusOf(fo, facts) → la clé du statut de cycle de vie d'une ligne (V2_STATUS), dite à l'œil par statusWord.
//   matches(f, row, facts, status) → la ligne est retenue par les filtres (un champ inconnu ne passe jamais un filtre qui le demande).
//   csv(list) → le texte CSV (« ; », BOM, CRLF) ; list = [{ row, facts, status, fo }].
//   barHtml(s, h, { fam, cat, words, wide }) → LE repli « Filtres » du cadre (frame/lib/fold.js ; l'ergonome, 23/12 : un seul niveau, fermé au
//     téléphone, ouvert en large ; fermé, sa ligne DIT ce qui filtre : « Filtres · Corse ») — famille et sous-type (fam), catégorie (cat),
//     statut, théâtre, rendez-vous, ravitaillement, équipes, puis « Exporter la liste » au niveau 3 (le tableau du registre, rien d'autre).
//     words : les mots des filtres du module (famille, sous-type, catégorie) ; ceux d'ici s'y ajoutent (wordsOf).
//   sumText(s, words) → la ligne du repli ; wire(el, s) → off : retient l'ouverture du repli (s.rfOpen).
//   pillsHtml(s, row, h) → la pastille de statut (jamais celle de l'état par défaut, « générée ») et le nombre de CR d'une ligne (« CR fait »
//     et « 2 CR » disaient deux fois la même chose : « 2 CR » seul).
//   TX : les mots de ces écrans, quatre langues.
import {
  own,
  plain,
  clean as cleanText
} from '../../frame/lib/untrusted.js';
import {
  fold,
  wireFolds
} from '../../frame/lib/fold.js'; // le pli commun de la suite (SOG-0468) : le repli « Filtres »
import {
  V2_STATUS,
  V2_STATUS_TX,
  followOf,
  minePath
} from './follow.js';

export const FILTERS_PATH = 'cache/missions/filters.json';
const TEXT_MAX = 40,
  TEAMS_MAX = 99,
  THEATRE_MAX = 40,
  RDV = ['with', 'without'],
  AAR = ['yes', 'no'];

export const EMPTY = Object.freeze({
  status: '',
  theatre: '',
  rdv: '',
  aar: '',
  teamsMin: '',
  teamsMax: '',
  teamType: ''
});

export const TX = {
  filters: ['Filtres', 'Filters', 'Filter', 'Filtros'],
  status: ['Statut', 'Status', 'Status', 'Estado'],
  allStatus: ['Tous les statuts', 'All statuses', 'Alle Status', 'Todos los estados'],
  allTheatres: ['Tous les théâtres', 'All theatres', 'Alle Schauplätze', 'Todos los teatros'],
  theatre: ['Théâtre', 'Theatre', 'Schauplatz', 'Teatro'],
  rdv: ['Rendez-vous', 'Rendezvous', 'Treffpunkt', 'Encuentro'],
  rdvAny: ['Rendez-vous : indifférent', 'Rendezvous: any', 'Treffpunkt: egal', 'Encuentro: indiferente'],
  rdvWith: ['Avec rendez-vous', 'With rendezvous', 'Mit Treffpunkt', 'Con encuentro'],
  rdvWithout: ['Sans rendez-vous', 'Without rendezvous', 'Ohne Treffpunkt', 'Sin encuentro'],
  aar: ['Ravitaillement en vol', 'Air refuelling', 'Luftbetankung', 'Reabastecimiento'],
  aarAny: ['Ravitaillement : indifférent', 'Refuelling: any', 'Betankung: egal', 'Reabastecimiento: indiferente'],
  aarYes: ['Avec ravitaillement en vol', 'With air refuelling', 'Mit Luftbetankung', 'Con reabastecimiento'],
  aarNo: ['Sans ravitaillement en vol', 'Without air refuelling', 'Ohne Luftbetankung', 'Sin reabastecimiento'],
  teams: ['Équipes engagées', 'Teams engaged', 'Beteiligte Teams', 'Equipos'],
  teamsMin: ['Équipes : au moins', 'Teams: at least', 'Teams: mindestens', 'Equipos: al menos'],
  teamsMax: ['Équipes : au plus', 'Teams: at most', 'Teams: höchstens', 'Equipos: como máximo'],
  teamType: ['Type d’équipe ou d’aéronef', 'Team or aircraft type', 'Team- oder Luftfahrzeugtyp', 'Tipo de equipo o de aeronave'],
  clear: ['Effacer les filtres', 'Clear filters', 'Filter löschen', 'Borrar filtros'],
  csv: ['Exporter la liste', 'Export the list', 'Liste exportieren', 'Exportar la lista'],
  csvNone: ['Aucune mission à exporter.', 'No mission to export.', 'Keine Mission zu exportieren.', 'Ninguna misión que exportar.'],
  csvDone: ['{n} mission(s) exportée(s) : registre_missions.csv', '{n} mission(s) exported: registre_missions.csv',
    '{n} Mission(en) exportiert: registre_missions.csv', '{n} misión(es) exportada(s): registre_missions.csv'
  ],
  // la ligne du repli fermé : les équipes dites avec leur borne
  teamsAtLeast: ['au moins {n} équipes', 'at least {n} teams', 'mindestens {n} Teams', 'al menos {n} equipos'],
  teamsAtMost: ['au plus {n} équipes', 'at most {n} teams', 'höchstens {n} Teams', 'como máximo {n} equipos'],
  crCount: ['{n} CR', '{n} report(s)', '{n} Bericht(e)', '{n} informe(s)'],
  stFlownOn: ['Volée le', 'Flown on', 'Geflogen am', 'Volada el'],
  stChosen: ['Statut de la mission', 'Mission status', 'Missionsstatus', 'Estado de la misión']
};

/** Un texte d'un fichier : visible, replié, coupé. */
const cut = (v, n = TEXT_MAX) => typeof v === 'string' || typeof v === 'number' ? cleanText(v).slice(0, n) : '';
/** Un nombre entier borné de 0 à TEAMS_MAX, null sinon (une chaîne vide, un texte, un nombre décimal ne sont pas un nombre d'équipes). */
const count = v => {
  const n = typeof v === 'number' ? v : typeof v === 'string' && /^\d{1,3}$/.test(v.trim()) ? +v : NaN;
  return Number.isInteger(n) && n >= 0 && n <= TEAMS_MAX ? n : null;
};

/** L'état des filtres lu d'un fichier non fiable (voir l'en-tête) : clés connues seulement, listes fermées, textes coupés. */
export function clean(doc) {
  const d = plain(doc) || {},
    st = cut(own(d, 'status'), 20),
    n = k => count(own(d, k));
  return {
    status: V2_STATUS.includes(st) ? st : '',
    theatre: cut(own(d, 'theatre'), THEATRE_MAX),
    rdv: RDV.includes(own(d, 'rdv')) ? own(d, 'rdv') : '',
    aar: AAR.includes(own(d, 'aar')) ? own(d, 'aar') : '',
    teamsMin: n('teamsMin') === null ? '' : n('teamsMin'),
    teamsMax: n('teamsMax') === null ? '' : n('teamsMax'),
    teamType: cut(own(d, 'teamType'), 40)
  };
}

/** Un filtre agit-il ? */
export const active = f => Object.keys(EMPTY).some(k => f?.[k] !== '' && f?.[k] !== undefined && f?.[k] !== null);

/** Les faits d'une ligne du registre (voir l'en-tête) : le dernier mot est au registre, que le module relit. */
export function factsOf(doc, readRegistry) {
  const out = new Map();
  for (const raw of (Array.isArray(doc?.missions) ? doc.missions : []).slice(0, 5000)) {
    const r = plain(raw),
      id = r && readRegistry({
        missions: [raw]
      })[0]?.id;
    if (!id) continue;
    const list = k => (Array.isArray(own(r, k)) ? own(r, k) : []).slice(0, 20).map(x => cut(x, 40)).filter(Boolean),
      st = cut(own(r, 'status'), 20),
      teams = count(own(r, 'teamCount')) ?? (Array.isArray(own(r, 'teams')) ? Math.min(own(r, 'teams').length, TEAMS_MAX) : null),
      rdv = typeof own(r, 'rdv') === 'number' ? count(own(r, 'rdv')) : null;
    out.set(id, {
      series: /^\d{1,5}$/.test(String(own(r, 'series') ?? '')) ? +own(r, 'series') : null,
      rdv,
      aar: typeof own(r, 'aar') === 'boolean' ? own(r, 'aar') : null,
      teams,
      teamTypes: [...list('teamTypes'), ...list('aircraftTypes')],
      theatre: cut(own(r, 'theatre'), THEATRE_MAX),
      status: V2_STATUS.includes(st) ? st : '',
      callsigns: list('callsigns')
    });
  }
  return out;
}

/** Le statut de cycle de vie d'une ligne : abandonnée (mon suivi, ou la V2 pour qui n'a rien dit), « CR fait » dès qu'un de MES comptes
 *  rendus nomme la mission, puis le statut que j'ai choisi, celui de la V2, celui du registre, sinon « générée » (son fichier existe). */
export function statusOf(fo, facts) {
  if (fo?.abandoned) return 'cancelled';
  if (fo?.flown?.n) return 'reported';
  const pick = [fo?.mine?.status, fo?.v2?.status, facts?.status].find(v => V2_STATUS.includes(v));
  if (pick && pick !== 'cancelled') return pick;
  return fo?.v2FlownAt || fo?.ownFlownAt ? 'flown' : 'generated';
}

/** La ligne est retenue par les filtres (voir l'en-tête). */
export function matches(f, row, facts, status) {
  if (!active(f)) return true;
  const g = facts || {},
    n = g.teams;
  return (!f.status || status === f.status) && (!f.theatre || g.theatre === f.theatre) &&
    (!f.rdv || (f.rdv === 'with' ? g.rdv > 0 : g.rdv === 0)) && (!f.aar || (g.aar !== null && g.aar !== undefined && (f.aar === 'yes') === g
      .aar)) &&
    (f.teamsMin === '' || (n !== null && n !== undefined && n >= f.teamsMin)) && (f.teamsMax === '' || (n !== null && n !== undefined &&
      n <= f.teamsMax)) &&
    (!f.teamType || [...(g.teamTypes || []), ...(row?.types || [])].some(x => String(x).toLowerCase().includes(f.teamType.toLowerCase())));
}

const COLS = ['id', 'family', 'type', 'subtype', 'title', 'teamCount', 'teamTypes', 'aircraftTypes', 'callsigns', 'rdv', 'aar', 'theatre',
  'origin', 'destination', 'status', 'flownAt', 'folder', 'notes'
];

/** Une cellule CSV : listes jointes par « + », entre guillemets si besoin ; une cellule qui commencerait par = + - @ est précédée d'une
 *  apostrophe (le tableur ne la prendrait pas pour une formule : les textes viennent de fichiers non fiables). */
const cell = v => {
  let t = Array.isArray(v) ? v.join(' + ') : String(v ?? '');
  if (/^[=+\-@\t\r]/.test(t)) t = `'${t}`;
  return /[";\n\r]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
};

/** Le CSV des missions retenues : « ; », BOM UTF-8, lignes en CRLF, les colonnes de la V2 (voir l'en-tête). */
export function csv(list) {
  const lines = (Array.isArray(list) ? list : []).map(({
    row,
    facts,
    status,
    fo
  }) => {
    const g = facts || {},
      v = {
        id: row.id,
        family: row.family,
        type: row.kind,
        subtype: row.subtype,
        title: row.title,
        teamCount: g.teams ?? '',
        teamTypes: g.teamTypes?.length ? (g.teamTypes || []).filter(t => !(row.types || []).includes(t)) : '',
        aircraftTypes: row.types,
        callsigns: row.callsigns,
        rdv: g.rdv ?? '',
        aar: g.aar === null || g.aar === undefined ? '' : g.aar ? 'true' : 'false',
        theatre: g.theatre,
        origin: row.origin,
        destination: row.destination,
        status,
        flownAt: fo?.flown?.date || fo?.v2FlownAt || fo?.ownFlownAt || '',
        folder: row.folder,
        notes: fo?.mine?.notes || fo?.v2?.notes || ''
      };
    return COLS.map(c => cell(v[c])).join(';');
  });
  return `\ufeff${[COLS.join(';'), ...lines].join('\r\n')}`;
}

/** Le mot d'un statut, dans la langue de l'écran. */
export const statusWord = (s, k) => s.tt(V2_STATUS_TX[k] || V2_STATUS_TX.generated);

/** La pastille de statut et le nombre de comptes rendus d'une ligne (tous les pilotes : ce que le suivi liste) ; '' sans ligne. La mission
 *  abandonnée garde sa pastille « abandonnée » propre (follow.js, data-rabandoned) : pas de seconde. */
export function pillsHtml(s, row, h) {
  const {
    esc
  } = h,
  fo = followOf(s, row),
    st = statusOf(fo, s.facts?.get(row.id)),
    n = fo.lines.length;
  // ni l'état par défaut (« générée »), ni « CR fait » quand le nombre de CR le dit déjà
  const pill = st !== 'cancelled' && st !== 'generated' && !(st === 'reported' && n);
  return `${pill ? ` <span class="f-badge" data-kind="${st === 'flown' || st === 'reported' ? 'ok' : 'info'}" data-rstatus="${st}">${esc(statusWord(s, st))}</span>` : ''}${n ? ` <span class="f-muted" data-crn="${n}">${esc(s.tt(TX.crCount, { n }))}</span>` : ''}`;
}

/** Les mots des filtres d'ici qui agissent (la ligne du repli fermé). */
function wordsOf(s) {
  const f = s.rf || EMPTY,
    n = (k, row) => f[k] !== '' ? s.tt(row, {
      n: f[k]
    }) : '';
  return [f.status ? statusWord(s, f.status) : '', f.theatre, f.rdv ? s.tt(f.rdv === 'with' ? TX.rdvWith : TX.rdvWithout) : '',
    f.aar ? s.tt(f.aar === 'yes' ? TX.aarYes : TX.aarNo) : '', n('teamsMin', TX.teamsAtLeast), n('teamsMax', TX.teamsAtMost), f.teamType
  ].filter(Boolean);
}

/** La ligne du repli : « Filtres », puis ce qui filtre (aucun filtre muet). */
export const sumText = (s, words = []) => [s.tt(TX.filters), ...[...words, ...wordsOf(s)].filter(Boolean)].join(' · ');

/** Retient l'ouverture du repli d'un dessin à l'autre (le pli du cadre, un seul écouteur). */
export const wire = (el, s) => wireFolds(el, (k, open) => {
  if (k === 'rf') s.rfOpen = open;
});

/** Le repli « Filtres » (voir l'en-tête). Les champs portent data-k="rf_<clé>" : le module les lit (onInput) et garde l'état. */
export function barHtml(s, h, {
  fam = '',
  cat = '',
  words = [],
  wide = false
} = {}) {
  const {
    esc
  } = h,
  f = s.rf || EMPTY,
    opt = (v, l, cur) => `<option value="${esc(v)}"${String(cur) === String(v) ? ' selected' : ''}>${esc(l)}</option>`,
    sel = (k, label, opts) => `<label class="f-field"><span class="f-sr">${esc(label)}</span><select data-k="rf_${k}" aria-label="${esc(label)}">${opts}</select></label>`,
    num = (k, label) => `<label class="f-field"><span class="f-sr">${esc(label)}</span><input type="number" min="0" max="${TEAMS_MAX}" inputmode="numeric" data-k="rf_${k}" value="${esc(f[k])}" placeholder="${esc(label)}" aria-label="${esc(label)}"></label>`,
    theatres = [...new Set([...(s.facts?.values() || [])].map(x => x.theatre).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'fr')),
    body = `${fam}${cat}<div class="f-row">${sel('status', s.tt(TX.status), opt('', s.tt(TX.allStatus), f.status) + V2_STATUS.map(k => opt(k, statusWord(s, k), f.status)).join(''))}${theatres.length || f.theatre ? sel('theatre', s.tt(TX.theatre), opt('', s.tt(TX.allTheatres), f.theatre) + (f.theatre && !theatres.includes(f.theatre) ? opt(f.theatre, f.theatre, f.theatre) : '') + theatres.map(t => opt(t, t, f.theatre)).join('')) : ''}</div>
    <div class="f-row">${sel('rdv', s.tt(TX.rdv), opt('', s.tt(TX.rdvAny), f.rdv) + opt('with', s.tt(TX.rdvWith), f.rdv) + opt('without', s.tt(TX.rdvWithout), f.rdv))}${sel('aar', s.tt(TX.aar), opt('', s.tt(TX.aarAny), f.aar) + opt('yes', s.tt(TX.aarYes), f.aar) + opt('no', s.tt(TX.aarNo), f.aar))}${num('teamsMin', s.tt(TX.teamsMin))}${num('teamsMax', s.tt(TX.teamsMax))}<label class="f-field"><span class="f-sr">${esc(s.tt(TX.teamType))}</span><input type="search" data-k="rf_teamType" value="${esc(f.teamType)}" placeholder="${esc(s.tt(TX.teamType))}" autocomplete="off" aria-label="${esc(s.tt(TX.teamType))}"></label></div>
    ${Number(s.ctx?.level) >= 3 ? `<div class="f-row"><button type="button" data-do="rfcsv">${esc(s.tt(TX.csv))}</button></div>` : ''}`;
  return fold({
    cls: 'ms-filters',
    attrs: {
      'data-rfilters': true
    },
    key: 'rf',
    open: s.rfOpen ?? wide,
    head: `<span data-rfsum>${esc(sumText(s, words))}</span>`,
    body
  });
}

/** Le statut choisi et « Volée le » sur la fiche, sous « Suivi » : écrits dans MON suivi (follow.js, jamais un second fichier) par le module
 *  (data-k="svstatus" / "svflown"). Un compte rendu publié l'emporte sur ce choix pour « CR fait » ; sans trigramme valide, rien n'est
 *  proposé (rien ne s'écrit non plus). */
export function chosenHtml(s, row, h) {
  const {
    esc
  } = h,
  fo = followOf(s, row);
  if (!minePath(s.ctx.identity?.trigram, row.id)) return '';
  const st = statusOf(fo, s.facts?.get(row.id)),
    date = fo.flown?.date || fo.ownFlownAt || fo.v2FlownAt || '';
  return `<div class="f-row" data-svchosen><label class="f-field"><span>${esc(s.tt(TX.stChosen))}</span><select data-k="svstatus">${V2_STATUS.map(k => `<option value="${k}"${k === st ? ' selected' : ''}>${esc(statusWord(s, k))}</option>`).join('')}</select></label><label class="f-field"><span>${esc(s.tt(TX.stFlownOn))}</span><input type="date" data-k="svflown" value="${esc(date)}"${fo.flown?.date ? ' disabled' : ''}></label></div>`;
}
