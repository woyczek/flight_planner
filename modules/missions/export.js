// V3 missions — « Exporter » une mission (couloir C du 23/12) : le calcul PUR des fichiers que la fiche télécharge. Ni page, ni stockage, ni
// réseau, ni DOM : l'écran (export_view.js) pose le bouton et fait le téléchargement par un Blob.
//
// La règle de l'ergonome (23/12) : un fichier RELU par l'atelier exporte le FICHIER, complet (auteur, date, méta, paramètres du générateur :
// des champs techniques, pas des secrets) — un YAML amputé qui a l'air d'une mission serait un piège à la réimportation ; ce que personne
// ne relit (le PDF, export_pdf.js) exporte LA VUE de la fiche. La garde : ce que le pilote ne doit découvrir QU'EN VOL — la liste FERMÉE
// IN_FLIGHT ; une mission qui en porte un seul champ n'est exportée en fichier nulle part hors de l'atelier (export_view.js le dit) ;
// sa fiche en PDF, bâtie depuis la vue, reste offerte.
//
// Deux fichiers relus, un même nom de base :
//   · le YAML de la mission, complet (la V2 : mission_editor.html, « Exporter la mission (YAML) ») ; les commentaires du fichier ne
//     survivent pas à la lecture ;
//   · le Markdown : les textes de la mission (introduction, résumé, description, équipes, objectifs, points, rendez-vous, risques, notes)
//     PUIS le YAML en bloc « ```yaml ». Le Markdown est une lecture pour l'humain, le bloc est la SOURCE : « Ajouter des missions »
//     (paste.js blocksOf, puis add.read) relit ce fichier tel quel et retrouve exactement le YAML — c'est le contrôle d'aller-retour du banc :
//     un fichier relu, il suit donc le YAML ;
//   · le nom de base « ID_type_titre », sans accents ni signes (la V2 safeStem).
//
// API :
//   IN_FLIGHT : la liste fermée des champs que le pilote découvre en vol (les tiroirs, `phases`, SOG-0440) ; la tenir = un cas témoin par
//     champ (tests/v3/cases/missions.py _IN_FLIGHT_WITNESS, contrôlé par N384).
//   inFlightOf(doc) → les champs de IN_FLIGHT que porte le document (échec fermé : un document illisible rend ['?']).
//   stemOf(doc) → le nom de base sûr (jamais vide : « mission »), 90 signes au plus.
//   yamlOf(doc, Y) → le texte YAML (Y : js-yaml, passé par l'appelant).
//   markdownOf(doc, Y, tt) → le Markdown (tt : (rangée de quatre mots) → le mot de la langue de l'écran, ctx.t).
//   filesOf(doc, Y, tt) → { yaml: { name, text, type }, md: { name, text, type } } ; null quand fileRefused(doc) : le refus
//     est ici, pas dans l'écran seul (Sécurisation, 29/12) — un appelant futur n'exporte pas une mission à tiroirs par oubli.
//   TX : les mots de l'écran et les titres de section, quatre langues (fr, en, de, es).

import {
  MISSION_ID
} from './add.js';
import {
  plain
} from '../../frame/lib/untrusted.js';
import {
  drawerSlots
} from '../../frame/lib/mission.js';

export const TX = {
  head: ['Exporter', 'Export', 'Exportieren', 'Exportar'],
  // au niveau 3, le nom du format peut paraître (l'ergonome, 23/12) : deux fichiers relus, deux libellés parallèles, seul le format change
  yaml: ['Exporter le fichier de mission (YAML)', 'Export the mission file (YAML)', 'Missionsdatei exportieren (YAML)',
    'Exportar el archivo de misión (YAML)'
  ],
  md: ['Exporter le fichier de mission (Markdown)', 'Export the mission file (Markdown)', 'Missionsdatei exportieren (Markdown)',
    'Exportar el archivo de misión (Markdown)'
  ],
  // la fiche en PDF reste offerte (la vue) : seul le FICHIER de mission est refusé, la phrase le dit
  filesRefused: ['Le fichier de cette mission à tiroirs n’est pas exporté : son contenu se découvre en vol.',
    'The file of this mission with drawers is not exported: its content is discovered in flight.',
    'Die Datei dieser Mission mit Schubladen wird nicht exportiert: ihr Inhalt wird im Flug entdeckt.',
    'El archivo de esta misión con cajones no se exporta: su contenido se descubre en vuelo.'
  ],
  yamlDone: ['YAML exporté.', 'YAML exported.', 'YAML exportiert.', 'YAML exportado.'],
  mdDone: ['Markdown exporté.', 'Markdown exported.', 'Markdown exportiert.', 'Markdown exportado.'],
  fail: ['Export impossible : le fichier n’a pas pu être construit.', 'Export failed: the file could not be built.',
    'Export nicht möglich: die Datei konnte nicht erstellt werden.', 'No se pudo exportar: no se pudo crear el archivo.'
  ],
  // les titres de section : ceux de la V2 (BRIEF_TITLES de apps/cpco/mission_store.js), qu'un lecteur de brief reconnaît dans les 4 langues
  secIntro: ['Introduction', 'Introduction', 'Einleitung', 'Introducción'],
  secSummary: ['Résumé', 'Summary', 'Zusammenfassung', 'Resumen'],
  secDetail: ['Description détaillée', 'Detailed description', 'Ausführliche Beschreibung', 'Descripción detallada'],
  secTeams: ['Équipes engagées', 'Teams involved', 'Beteiligte Teams', 'Equipos implicados'],
  secMain: ['Objectif principal', 'Primary objective', 'Hauptziel', 'Objetivo principal'],
  secSecond: ['Objectifs secondaires', 'Secondary objectives', 'Nebenziele', 'Objetivos secundarios'],
  secPoints: ['Points tournants', 'Turning points', 'Wendepunkte', 'Puntos de viraje'],
  secRdv: ['Rendez-vous', 'Rendezvous', 'Treffpunkte', 'Encuentros'],
  secRisks: ['Risques à prendre en compte', 'Risks to consider', 'Zu berücksichtigende Risiken', 'Riesgos a tener en cuenta'],
  secNotes: ['Notes', 'Notes', 'Notizen', 'Notas'],
  secYaml: ['Source YAML', 'YAML source', 'YAML-Quelle', 'Fuente YAML'],
  lType: ['Type', 'Type', 'Typ', 'Tipo'],
  lSub: ['Sous-type', 'Subtype', 'Untertyp', 'Subtipo'],
  lAircraft: ['Aéronef', 'Aircraft', 'Luftfahrzeug', 'Aeronave'],
  lCallsign: ['Indicatif', 'Callsign', 'Rufzeichen', 'Indicativo'],
  lFrom: ['Départ', 'Departure', 'Abflug', 'Salida'],
  lTo: ['Destination', 'Destination', 'Ziel', 'Destino'],
  colName: ['Nom', 'Name', 'Name', 'Nombre'],
  colRole: ['Rôle', 'Role', 'Rolle', 'Papel'],
  colService: ['Service', 'Service', 'Dienst', 'Servicio'],
  colLat: ['Latitude', 'Latitude', 'Breite', 'Latitud'],
  colLon: ['Longitude', 'Longitude', 'Länge', 'Longitud'],
  hazard: ['niveau', 'level', 'Stufe', 'nivel'],
  mitigation: ['mesure', 'measure', 'Maßnahme', 'medida']
};

/** Les champs découverts en vol (voir l'en-tête) : une liste FERMÉE, tenue par Création ; un champ ajouté = son cas témoin. */
export const IN_FLIGHT = Object.freeze(['phases']);

/** Les champs de IN_FLIGHT présents (une valeur non vide) ; un document qui n'est pas un objet : ['?'] (échec fermé). */
export function inFlightOf(doc) {
  if (!doc || typeof doc !== 'object' || Array.isArray(doc)) return ['?'];
  const full = v => v !== null && v !== undefined && v !== '' && !(Array.isArray(v) && !v.length) && !(typeof v === 'object' && !Array
    .isArray(v) && !Object.keys(v).length);
  return IN_FLIGHT.filter(k => Object.prototype.hasOwnProperty.call(doc, k) && full(doc[k]));
}

/** Vrai si le FICHIER de la mission n'est jamais exporté : un champ de IN_FLIGHT, un tiroir que le lecteur accepte, ou un document qui ne se
 *  lit pas (échec fermé). UNE règle, pour filesOf et pour l'écran (export_view.js). */
export function fileRefused(doc) {
  try {
    return inFlightOf(doc).length > 0 || drawerSlots(doc).length > 0;
  } catch {
    return true;
  }
}

const txt = v => String(v ?? '').trim();
const arr = v => Array.isArray(v) ? v : v ? [v] : [];
const obj = v => plain(v) || {};
/** Un texte sur UNE ligne : un saut de ligne dans un titre ou un nom fabriquerait un faux « ## » dans le Markdown (Sécurisation, 29/12). */
const flat = v => txt(v).replace(/\s+/g, ' ');
/** Une cellule de tableau Markdown : ni « | » ni saut de ligne. */
const cell = v => flat(v).replace(/\|/g, '/');
/** Les paragraphes du texte, chacun remis sur une ligne ; un « # » en tête y reste un signe, jamais un titre. */
const para = v => txt(v).split('\n').map(l => l.trim()).join('\n').split(/\n{2,}/).map(s => s.replace(/\n/g, ' ').replace(/^#/, '\\#'))
  .filter(Boolean).join('\n\n');
const num = v => Number.isFinite(+v) && v !== null && v !== '' ? (+v).toFixed(6) : '';
/** Un texte sans accents, tout signe remplacé par « _ » (bords rognés). */
const slug = v => String(v ?? '').replace(/œ/g, 'oe').replace(/Œ/g, 'OE').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(
  /[^a-z0-9]+/gi, '_').replace(/^_+|_+$/g, '');

/** Un nom réservé de Windows (avec ou sans extension) : le fichier ne s'enregistrerait pas, ou écrirait dans un périphérique. */
const RESERVED = /^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$/i;

/** Le nom de base du fichier (voir l'en-tête) : l'identifiant, le type, puis le titre — ou le nom de la cible quand le titre est vide ou
 *  « Mission 12 ». SÉCURITÉ : chaque morceau passe par slug, qui ne laisse que [A-Za-z0-9_-] — donc ni chemin, ni séparateur (/ \), ni
 *  caractère réservé de Windows (< > : " | ? * et les caractères de contrôle), ni point ; un nom réservé (CON, PRN, AUX, NUL, COM1-9,
 *  LPT1-9) est précédé de « _ ». Le texte vient d'un fichier de mission : NON FIABLE. */
export function stemOf(doc) {
  const y = obj(doc),
    m = obj(y.mission),
    id = txt(m.id ?? m.number),
    num_ = MISSION_ID.test(id) ? id : id ? slug('M' + id.padStart(2, '0')) : '',
    title = txt(y.title),
    name = !title || /^mission\s*\d*$/i.test(title) ? txt(obj(y.target).name || obj(y.zone).name) || title : title,
    stem = [num_, slug(m.type), slug(name)].filter(Boolean).join('_').slice(0, 90).replace(/_+$/, '') || 'mission';
  return RESERVED.test(stem) ? '_' + stem : stem;
}

/** Le texte YAML de la mission. */
export function yamlOf(doc, Y) {
  return Y.dump(doc, {
    noRefs: true,
    lineWidth: 120,
    quotingType: "'"
  });
}

/** Le Markdown (voir l'en-tête) : les textes lisibles, puis le YAML dans un bloc dont la clôture est plus longue que toute suite d'accents
 *  graves du YAML (un texte de mission ne peut pas le refermer). */
export function markdownOf(doc, Y, tt) {
  const w = k => tt(TX[k]),
    y = obj(doc),
    m = obj(y.mission),
    ac = obj(arr(y.aircraft)[0]),
    out = [`# ${[flat(m.id), flat(ac.callsign), y.title ? `« ${flat(y.title)} »` : ''].filter(Boolean).join(' — ') || 'Mission'}`],
    sec = (key, body) => {
      if (txt(body)) out.push(`## ${w(key)}\n\n${txt(body)}`);
    },
    at = p => p && Number.isFinite(+p.lat) ? ` — ${num(p.lat)}, ${num(p.lon)}` : '',
    line = (k, v) => txt(v) ? `${w(k)} : ${flat(v)}` : '';
  sec('secIntro', [line('lType', m.type), line('lSub', m.subtype), line('lAircraft', ac.type), line('lCallsign', ac.callsign),
    line('lFrom', txt(obj(y.origin).name) + at(obj(y.origin))), line('lTo', txt(obj(y.destination).name) + at(obj(y.destination)))
  ].filter(Boolean).join('\n'));
  sec('secSummary', para(y.summary));
  sec('secDetail', para(y.detailed_description));
  const teams = arr(y.teams).filter(t => t && typeof t === 'object');
  if (teams.length) sec('secTeams', [`| ${w('colName')} | ${w('colService')} | ${w('colRole')} |`, '|---|---|---|',
    ...teams.map(t => `| ${cell(t.name)} | ${cell(t.service)} | ${cell(t.role)} |`)
  ].join('\n'));
  sec('secMain', para(obj(y.objectives).primary));
  sec('secSecond', arr(obj(y.objectives).secondary).map(o => `- ${flat(o)}`).join('\n'));
  const pts = arr(y.turning_points).filter(p => p && typeof p === 'object');
  if (pts.length) sec('secPoints', [`| ID | ${w('colName')} | ${w('colLat')} | ${w('colLon')} | ${w('colRole')} |`, '|---|---|---:|---:|---|',
    ...pts.map(p => `| ${cell(p.id)} | ${cell(p.name)} | ${num(p.lat)} | ${num(p.lon)} | ${cell(p.role)} |`)
  ].join('\n'));
  sec('secRdv', arr(y.rendezvous).filter(r => r && typeof r === 'object').map(r => `- **${flat(r.id)} — ${flat(r.name)}** — ${num(r.lat)}, ${num(r.lon)}${r.role ? ` — ${flat(r.role)}` : ''}`).join('\n'));
  sec('secRisks', arr(y.risks).map(r => r && typeof r === 'object' ? `- **${flat(r.hazard)}**${r.level ? ` — ${w('hazard')} : ${flat(r.level)}` : ''}${r.mitigation ? ` — ${w('mitigation')} : ${flat(r.mitigation)}` : ''}` : `- ${flat(r)}`).join('\n'));
  sec('secNotes', arr(y.notes).map(n => `- ${flat(n)}`).join('\n'));
  const yaml = yamlOf(doc, Y),
    runs = yaml.match(/`+/g) || [],
    fence = '`'.repeat(Math.max(3, ...runs.map(r => r.length + 1)));
  out.push(`## ${w('secYaml')}\n\n${fence}yaml\n${yaml.replace(/\n$/, '')}\n${fence}`);
  return out.join('\n\n') + '\n';
}

/** Les deux fichiers à télécharger ; null pour une mission qui porte un champ découvert en vol (voir l'en-tête). */
export function filesOf(doc, Y, tt) {
  if (fileRefused(doc)) return null;
  const stem = stemOf(doc);
  return {
    yaml: {
      name: `${stem}.yaml`,
      text: yamlOf(doc, Y),
      type: 'text/yaml;charset=utf-8'
    },
    md: {
      name: `${stem}.md`,
      text: markdownOf(doc, Y, tt),
      type: 'text/markdown;charset=utf-8'
    }
  };
}
