// V3 missions — « Exporter » une mission (couloir C du 23/12) : le calcul PUR des fichiers que la fiche télécharge. Ni page, ni stockage, ni
// réseau, ni DOM : l'écran (export_view.js) pose le bouton et fait le téléchargement par un Blob.
//
// Trois fichiers, un même nom de base :
//   · le YAML de la mission, tel que lu (la V2 : mission_editor.html, « Exporter la mission (YAML) ») ;
//   · le Markdown : les textes de la mission (introduction, résumé, description, équipes, objectifs, points, rendez-vous, risques, notes)
//     PUIS le YAML en bloc « ```yaml ». Le Markdown est une lecture pour l'humain, le bloc est la SOURCE : « Ajouter des missions »
//     (paste.js blocksOf, puis add.read) relit ce fichier tel quel et retrouve exactement le YAML — c'est le contrôle d'aller-retour du banc ;
//   · le nom de base « ID_type_titre », sans accents ni signes (la V2 safeStem).
//
// API :
//   stemOf(doc) → le nom de base sûr (jamais vide : « mission »), 90 signes au plus.
//   yamlOf(doc, Y) → le texte YAML (Y : js-yaml, passé par l'appelant).
//   markdownOf(doc, Y, tt) → le Markdown (tt : (rangée de quatre mots) → le mot de la langue de l'écran, ctx.t).
//   filesOf(doc, Y, tt) → { yaml: { name, text, type }, md: { name, text, type } }.
//   TX : les mots de l'écran et les titres de section, quatre langues (fr, en, de, es).

import {
  MISSION_ID
} from './add.js';

export const TX = {
  head: ['Exporter', 'Export', 'Exportieren', 'Exportar'],
  yaml: ['YAML', 'YAML', 'YAML', 'YAML'],
  md: ['Markdown', 'Markdown', 'Markdown', 'Markdown'],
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

const txt = v => String(v ?? '').trim();
const arr = v => Array.isArray(v) ? v : v ? [v] : [];
const obj = v => v && typeof v === 'object' && !Array.isArray(v) ? v : {};
/** Une cellule de tableau Markdown : ni « | » ni saut de ligne. */
const cell = v => txt(v).replace(/\|/g, '/').replace(/\n+/g, ' ');
/** Les paragraphes du texte, chacun remis sur une ligne. */
const para = v => txt(v).split(/\n\s*\n/).map(s => s.replace(/\s*\n\s*/g, ' ').trim()).filter(Boolean).join('\n\n');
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
    out = [`# ${[txt(m.id), txt(ac.callsign), y.title ? `« ${txt(y.title)} »` : ''].filter(Boolean).join(' — ') || 'Mission'}`],
    sec = (key, body) => {
      if (txt(body)) out.push(`## ${w(key)}\n\n${txt(body)}`);
    },
    at = p => p && Number.isFinite(+p.lat) ? ` — ${num(p.lat)}, ${num(p.lon)}` : '',
    line = (k, v) => txt(v) ? `${w(k)} : ${txt(v)}` : '';
  sec('secIntro', [line('lType', m.type), line('lSub', m.subtype), line('lAircraft', ac.type), line('lCallsign', ac.callsign),
    line('lFrom', txt(obj(y.origin).name) + at(obj(y.origin))), line('lTo', txt(obj(y.destination).name) + at(obj(y.destination)))
  ].filter(Boolean).join('\n'));
  sec('secSummary', para(y.summary));
  sec('secDetail', para(y.detailed_description));
  const teams = arr(y.teams).filter(t => t && typeof t === 'object');
  if (teams.length) sec('secTeams', [`| ${w('colName')} | ${w('colService')} | ${w('colRole')} |`, '|---|---|---|',
    ...teams.map(t => `| ${cell(t.name)} | ${cell(t.service)} | ${cell(t.role)} |`)
  ].join('\n'));
  sec('secMain', txt(obj(y.objectives).primary));
  sec('secSecond', arr(obj(y.objectives).secondary).map(o => `- ${txt(o)}`).join('\n'));
  const pts = arr(y.turning_points).filter(p => p && typeof p === 'object');
  if (pts.length) sec('secPoints', [`| ID | ${w('colName')} | ${w('colLat')} | ${w('colLon')} | ${w('colRole')} |`, '|---|---|---:|---:|---|',
    ...pts.map(p => `| ${cell(p.id)} | ${cell(p.name)} | ${num(p.lat)} | ${num(p.lon)} | ${cell(p.role)} |`)
  ].join('\n'));
  sec('secRdv', arr(y.rendezvous).filter(r => r && typeof r === 'object').map(r => `- **${txt(r.id)} — ${txt(r.name)}** — ${num(r.lat)}, ${num(r.lon)}${r.role ? ` — ${txt(r.role)}` : ''}`).join('\n'));
  sec('secRisks', arr(y.risks).map(r => r && typeof r === 'object' ? `- **${txt(r.hazard)}**${r.level ? ` — ${w('hazard')} : ${txt(r.level)}` : ''}${r.mitigation ? ` — ${w('mitigation')} : ${txt(r.mitigation)}` : ''}` : `- ${txt(r)}`).join('\n'));
  sec('secNotes', arr(y.notes).map(n => `- ${txt(n)}`).join('\n'));
  const yaml = yamlOf(doc, Y),
    runs = yaml.match(/`+/g) || [],
    fence = '`'.repeat(Math.max(3, ...runs.map(r => r.length + 1)));
  out.push(`## ${w('secYaml')}\n\n${fence}yaml\n${yaml.replace(/\n$/, '')}\n${fence}`);
  return out.join('\n\n') + '\n';
}

/** Les deux fichiers à télécharger. */
export function filesOf(doc, Y, tt) {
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
