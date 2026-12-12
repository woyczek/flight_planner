// V3 data — le pli « Corrections (n) » du jeu Aéronefs (SOG-0882) : les corrections manuelles de la base des types (references/aircraft_overrides.json), lues et écrites par `aerodb.overrides()`
// (frame/aerodb/overrides.js ; INTEGRATION « The manual corrections of the aircraft-type base »). D'après la maquette modules/aircraft/maquette/corrections_pli.html (2e version, retouches de
// l'ergonome du 09/12) : une ligne par élément, le titre est le lien, « × » retire, l'ajout d'un nom d'usage tient sur une ligne, la base est le texte d'attente d'un champ vide et « Base : … »
// ne s'écrit que sous un champ rempli, « — (base : …) » est le premier choix d'une liste, le refus se dit deux fois (sous le champ, puis la cause du bouton gris), l'état d'une ligne ne
// s'écrit que pour l'exception (« en attente »), la saisie est gardée après « Relire et reprendre ». Rien n'est écrit sans le geste ; la mise à jour de la base n'est jamais lancée d'ici
// (la notification propose le geste existant du jeu Aéronefs). L'état du pli (la vue lue, ce qui est tapé) est celui de l'écran monté : il suit `S`, donc un nouveau montage repart de zéro.
import {
  fold
} from '../../frame/lib/fold.js';
import {
  keepScroll
} from '../../frame/lib/dom.js';
import * as M from './model.js';
import {
  esc,
  lang,
  S,
  tt
} from './state.js';

const CT = {
  title: ['Corrections ({n})', 'Corrections ({n})', 'Korrekturen ({n})', 'Correcciones ({n})'],
  titleNone: ['Corrections', 'Corrections', 'Korrekturen', 'Correcciones'],
  waiting: ['{k} en attente de la mise à jour de la base', '{k} waiting for the next update of the base',
    '{k} warten auf die nächste Aktualisierung der Basis', '{k} a la espera de la próxima actualización de la base'
  ],
  loading: ['Lecture des corrections…', 'Reading the corrections…', 'Korrekturen werden gelesen…', 'Leyendo las correcciones…'],
  unreadable: ['Le fichier des corrections est illisible : rien n’est écrit tant qu’il l’est.',
    'The corrections file is unreadable: nothing is written while it is.',
    'Die Korrekturdatei ist unlesbar: solange das so ist, wird nichts geschrieben.',
    'El archivo de correcciones es ilegible: no se escribe nada mientras lo sea.'
  ],
  readOnly: [
    'Lecture seule : les corrections s’écrivent depuis un poste dont l’accès au dépôt des données permet l’écriture (Paramètres › Données).',
    'Read only: corrections are written from a device whose access to the data repository allows writing (Settings › Data).',
    'Nur Lesen: Korrekturen werden von einem Gerät geschrieben, dessen Zugriff auf das Datenarchiv das Schreiben erlaubt (Einstellungen › Daten).',
    'Solo lectura: las correcciones se escriben desde un equipo cuyo acceso al repositorio de datos permite escribir (Ajustes › Datos).'
  ],
  changed: ['Le fichier a changé depuis votre lecture. Rien n’a été écrit, et ce que vous avez tapé est gardé.',
    'The file has changed since you read it. Nothing was written, and what you typed is kept.',
    'Die Datei hat sich seit Ihrer Lesung geändert. Es wurde nichts geschrieben, und Ihre Eingabe bleibt erhalten.',
    'El archivo ha cambiado desde su lectura. No se ha escrito nada, y lo que escribió se conserva.'
  ],
  resume: ['Relire et reprendre', 'Read again and resume', 'Neu lesen und fortfahren', 'Releer y reanudar'],
  aliases: ['Noms d’usage', 'Names in use', 'Gebräuchliche Namen', 'Nombres de uso'],
  records: ['Types corrigés', 'Corrected types', 'Korrigierte Muster', 'Tipos corregidos'],
  aliasName: ['Nom d’usage', 'Name in use', 'Gebräuchlicher Name', 'Nombre de uso'],
  aliasCode: ['Code OACI', 'ICAO code', 'ICAO-Code', 'Código OACI'],
  typeCode: ['Code OACI du type à corriger', 'ICAO code of the type to correct', 'ICAO-Code des zu korrigierenden Musters',
    'Código OACI del tipo por corregir'
  ],
  add: ['Ajouter', 'Add', 'Hinzufügen', 'Añadir'],
  correct: ['Corriger ce type', 'Correct this type', 'Dieses Muster korrigieren', 'Corregir este tipo'],
  remove: ['Retirer', 'Remove', 'Entfernen', 'Quitar'],
  pending: ['en attente', 'waiting', 'wartet', 'en espera'],
  pendingTip: ['En attente de la mise à jour de la base', 'Waiting for the next update of the base',
    'Wartet auf die nächste Aktualisierung der Basis',
    'A la espera de la próxima actualización de la base'
  ],
  inBase: ['Dans la base : {m} ({c})', 'In the base: {m} ({c})', 'In der Basis: {m} ({c})', 'En la base: {m} ({c})'],
  notInBase: ['Ce code n’est pas dans la base.', 'This code is not in the base.', 'Dieser Code ist nicht in der Basis.',
    'Este código no está en la base.'
  ],
  corrected: ['Corrigé : {f}', 'Corrected: {f}', 'Korrigiert: {f}', 'Corregido: {f}'],
  fModel: ['Nom', 'Name', 'Name', 'Nombre'],
  fDescription: ['Classe OACI', 'ICAO class', 'ICAO-Klasse', 'Clase OACI'],
  fWtc: ['Turbulence de sillage', 'Wake turbulence', 'Wirbelschleppen-Kategorie', 'Estela turbulenta'],
  fWing: ['Voilure', 'Wing', 'Tragfläche', 'Ala'],
  base: ['Base : {v}', 'Base: {v}', 'Basis: {v}', 'Base: {v}'],
  baseFirst: ['— (base : {v})', '— (base: {v})', '— (Basis: {v})', '— (base: {v})'],
  noBase: ['—', '—', '—', '—'],
  wtc: {
    L: ['L · légère', 'L · Light', 'L · leicht', 'L · ligera'],
    M: ['M · moyenne', 'M · Medium', 'M · mittel', 'M · media'],
    H: ['H · lourde', 'H · Heavy', 'H · schwer', 'H · pesada'],
    J: ['J · très lourde', 'J · Super', 'J · Super', 'J · superpesada']
  },
  wing: {
    low: ['Basse', 'Low', 'Tiefdecker', 'Baja'],
    mid: ['Moyenne', 'Mid', 'Mitteldecker', 'Media'],
    high: ['Haute', 'High', 'Hochdecker', 'Alta'],
    rotor: ['Rotor', 'Rotor', 'Rotor', 'Rotor'],
    none: ['Aucune', 'None', 'Keine', 'Ninguna']
  },
  save: ['Enregistrer', 'Save', 'Speichern', 'Guardar'],
  cancel: ['Annuler', 'Cancel', 'Abbrechen', 'Cancelar'],
  removeRec: ['Retirer la correction', 'Remove the correction', 'Korrektur entfernen', 'Quitar la corrección'],
  fix: ['Corrigez d’abord la valeur refusée.', 'Correct the refused value first.', 'Korrigieren Sie zuerst den abgelehnten Wert.',
    'Corrija primero el valor rechazado.'
  ],
  rText: ['Refusé : 1 à 80 signes, sans < ni >.', 'Refused: 1 to 80 signs, without < or >.', 'Abgelehnt: 1 bis 80 Zeichen, ohne < und >.',
    'Rechazado: de 1 a 80 signos, sin < ni >.'
  ],
  rFormat: ['Refusé : 3 lettres ou chiffres, par exemple L1P.', 'Refused: 3 letters or digits, for example L1P.',
    'Abgelehnt: 3 Buchstaben oder Ziffern, zum Beispiel L1P.', 'Rechazado: 3 letras o cifras, por ejemplo L1P.'
  ],
  rChoice: ['Refusé : une valeur de la liste seulement.', 'Refused: a value of the list only.', 'Abgelehnt: nur ein Wert der Liste.',
    'Rechazado: solo un valor de la lista.'
  ],
  rName: ['Refusé : 2 à 24 lettres ou chiffres.', 'Refused: 2 to 24 letters or digits.', 'Abgelehnt: 2 bis 24 Buchstaben oder Ziffern.',
    'Rechazado: de 2 a 24 letras o cifras.'
  ],
  rCode: ['Refusé : 2 à 8 lettres ou chiffres.', 'Refused: 2 to 8 letters or digits.', 'Abgelehnt: 2 bis 8 Buchstaben oder Ziffern.',
    'Rechazado: de 2 a 8 letras o cifras.'
  ],
  rSame: ['Refusé : le nom d’usage est déjà le code.', 'Refused: the name in use is already the code.',
    'Abgelehnt: der gebräuchliche Name ist bereits der Code.', 'Rechazado: el nombre de uso ya es el código.'
  ],
  rEmpty: ['Rien à corriger : remplissez un champ, ou retirez la correction.',
    'Nothing to correct: fill in a field, or remove the correction.',
    'Nichts zu korrigieren: Füllen Sie ein Feld aus oder entfernen Sie die Korrektur.',
    'Nada que corregir: rellene un campo o quite la corrección.'
  ],
  saved: ['Correction enregistrée : appliquée à la prochaine mise à jour de la base.',
    'Correction saved: applied at the next update of the base.',
    'Korrektur gespeichert: wird bei der nächsten Aktualisierung der Basis angewendet.',
    'Corrección guardada: se aplicará en la próxima actualización de la base.'
  ],
  updateBase: ['Mettre à jour la base des aéronefs', 'Update the aircraft base', 'Luftfahrzeug-Basis aktualisieren',
    'Actualizar la base de aeronaves'
  ],
  removed: ['Correction retirée : la base la perd à sa prochaine mise à jour.',
    'Correction removed: the base loses it at its next update.',
    'Korrektur entfernt: die Basis verliert sie bei der nächsten Aktualisierung.',
    'Corrección quitada: la base la pierde en su próxima actualización.'
  ],
  tooMany: ['Trop de corrections : 200 noms d’usage et 200 types au plus.',
    'Too many corrections: 200 names in use and 200 types at most.',
    'Zu viele Korrekturen: höchstens 200 Namen und 200 Muster.', 'Demasiadas correcciones: 200 nombres de uso y 200 tipos como máximo.'
  ],
  failed: ['Correction non enregistrée : le fichier n’a pas pu être écrit.', 'Correction not saved: the file could not be written.',
    'Korrektur nicht gespeichert: die Datei konnte nicht geschrieben werden.', 'Corrección no guardada: no se pudo escribir el archivo.'
  ]
};
export {
  CT as CORR_TEXTS
};
const WTC = ['L', 'M', 'H', 'J'],
  WING = ['low', 'mid', 'high', 'rotor', 'none'],
  FIELDS = ['model', 'description', 'wtc', 'wing_position'],
  LABEL = {
    model: CT.fModel,
    description: CT.fDescription,
    wtc: CT.fWtc,
    wing_position: CT.fWing
  },
  REASON = {
    text: CT.rText,
    format: CT.rFormat,
    choice: CT.rChoice,
    name: CT.rName,
    code: CT.rCode,
    same: CT.rSame,
    empty: CT.rEmpty
  };
export const CORR_STYLE = `
[data-module="data"] [data-corrections]{padding:0}
[data-module="data"] details.d-corr>summary{min-height:var(--sog-touch);display:flex;align-items:center;gap:0 6px;cursor:pointer;font-weight:600;padding:0 var(--sog-gap-s,8px)}
[data-module="data"] details.d-corr>summary>.d-corr-head{flex:1 1 0;min-width:0}
[data-module="data"] details.d-corr>.d-corr-body{grid-template-columns:minmax(0,1fr);padding:0 var(--sog-gap-s,8px) var(--sog-gap-s,8px);display:grid;gap:4px}
[data-module="data"] .d-corr h4{margin:8px 0 2px;font-size:.9rem;font-weight:600;color:var(--sog-muted)}
[data-module="data"] .d-corr-add{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr) auto;gap:6px;align-items:center}
[data-module="data"] .d-corr-add.d-corr-one{grid-template-columns:minmax(0,1fr) auto}
[data-module="data"] .d-corr input,[data-module="data"] .d-corr select{min-height:var(--sog-touch);min-width:0;width:100%;box-sizing:border-box}
[data-module="data"] .d-corr-add [data-corr-f="alias-code"]:not(:placeholder-shown),[data-module="data"] .d-corr-add [data-corr-f="open-code"]:not(:placeholder-shown),[data-module="data"] .d-corr-field [data-corr-f="description"]:not(:placeholder-shown){text-transform:uppercase}
[data-module="data"] [data-corrections],[data-module="data"] [data-corr-sheet],[data-module="data"] [data-corr-changed]{scroll-margin-top:68px}
[data-module="data"] .d-corr button{min-height:var(--sog-touch)}
[data-module="data"] .d-corr .d-corr-sym{min-width:var(--sog-touch);padding:0;font-size:1.25rem;line-height:1}
[data-module="data"] .d-corr-list{list-style:none;margin:0;padding:0}
[data-module="data"] .d-corr-line{display:flex;align-items:center;gap:8px;min-height:48px;border-top:1px solid var(--sog-border)}
[data-module="data"] .d-corr-line:first-child{border-top:0}
[data-module="data"] .d-corr-main{flex:1;min-width:0;overflow-wrap:anywhere}
[data-module="data"] .d-corr .d-corr-x{border:0;background:transparent;box-shadow:none;min-height:var(--sog-touch, 44px);min-width:var(--sog-touch, 44px)}
[data-module="data"] .d-corr .d-corr-x:hover:not(:disabled){background:var(--sog-hover,rgba(127,127,127,.15))}
[data-module="data"] .d-corr-alias-main{display:flex;flex-wrap:nowrap;align-items:center;gap:0 6px}
[data-module="data"] .d-corr-alias-pair{flex:0 1 auto;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
[data-module="data"] .d-corr-alias-main>.f-badge{flex:none}
[data-module="data"] .d-corr-alias-main>[data-corr-who]{flex:1 1 0;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
[data-module="data"] .d-corr-title{background:none;border:0;padding:0;font:inherit;font-weight:600;color:var(--sog-accent,currentColor);text-align:left;text-decoration:none;cursor:pointer}
[data-module="data"] .d-corr-title:hover{text-decoration:underline}
[data-module="data"] .d-corr-sheet{border:2px solid var(--sog-accent,currentColor);padding:8px 10px;margin:6px 0;display:grid;gap:4px}
[data-module="data"] .d-corr-sheet h3{margin:0;font-size:1rem;overflow-wrap:anywhere}
[data-module="data"] .d-corr-field{display:grid;gap:2px;margin:4px 0}
[data-module="data"] .d-corr-field label{font-size:.875rem;font-weight:600}
[data-module="data"] .d-corr-fields{display:grid;gap:0 12px}
@media (min-width:700px){[data-module="data"] .d-corr-fields{grid-template-columns:1fr 1fr}}
[data-module="data"] .d-corr-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}
[data-module="data"] .d-corr p{margin:2px 0;overflow-wrap:anywhere}
`;

const C = {
  owner: null
};
/** L'état du pli pour l'écran monté (il suit `S`) : la vue lue (`view`), l'état de la lecture, ce qui est tapé, la fiche ouverte. */
function st() {
  if (C.owner !== S) Object.assign(C, {
    owner: S,
    view: null,
    state: 'idle', // idle | loading | ready | failed
    open: false,
    sheet: null, // { code, base: { model, description, wtc, wing_position } | null, vals, existing: boolean }
    alias: {
      name: '',
      code: ''
    },
    aliasErr: '',
    openCode: '',
    openErr: '',
    live: '',
    oh: null, // la poignée d'aerodb.overrides()
    names: {}, // le nom de la base sous le code de chaque type corrigé (le titre de sa ligne quand le nom n'est pas corrigé)
    ro: false,
    changed: false,
    focus: ''
  });
  return C;
}
const has = () => typeof S?.ctx?.aerodb?.overrides === 'function';
const word = (row, v) => tt(row, v);
const dayText = at => at ? M.dateText(at, lang()) : '';
const who = x => [x.by, dayText(x.at)].filter(Boolean).join(', ');
/** « TRI, 28/11 » : the author and the short day (jj/mm; jj.mm. in German) of an alias, from the ISO day of the file. */
const shortWho = x => {
  const [, m, d] = /^\d{4}-(\d\d)-(\d\d)/.exec(String(x.at ?? '')) || [];
  return [x.by, m ? (lang() === 'de' ? `${d}.${m}.` : `${d}/${m}`) : ''].filter(Boolean).join(', ');
};
const fieldName = f => word(LABEL[f]);
const wingText = v => CT.wing[v] ? word(CT.wing[v]) : String(v ?? '');
const wtcText = v => CT.wtc[v] ? word(CT.wtc[v]) : String(v ?? '');
const valueText = (f, v) => f === 'wing_position' ? wingText(v) : f === 'wtc' ? wtcText(v) : String(v ?? '');
const emptyVals = () => ({
  model: '',
  description: '',
  wtc: '',
  wing_position: ''
});
/** Les quatre champs de la fiche ouverte, tels que `check` et `setRecord` les lisent ('' : laissé à la base). */
const fieldsOf = vals => Object.fromEntries(FIELDS.map(f => [f, String(vals[f] ?? '').trim()]));
/** Ce que la base porte sous ce code : { model, description, wtc, wing_position } ou null (sans base lue ou code absent). */
async function baseOf(code) {
  try {
    const A = await S.ctx.aerodb.aircraft();
    const rec = A?.record?.(A.canonical?.(code) || code);
    return rec ? Object.fromEntries(FIELDS.map(f => [f, typeof rec[f] === 'string' ? rec[f] : ''])) : null;
  } catch {
    return null;
  }
}
/** Le nom de la base sous le code de chaque type corrigé : { CODE: nom } ('' : absent de la base). */
async function namesOf(records) {
  const out = {};
  try {
    const A = await S.ctx.aerodb.aircraft();
    for (const r of records) out[r.code] = String(A?.record?.(A.canonical?.(r.code) || r.code)?.model || '');
  } catch {
    return {};
  }
  return out;
}
async function handle() {
  const c = st();
  c.oh ||= await S.ctx.aerodb.overrides();
  return c.oh;
}
/** Lit le fichier (une lecture par montage, refaite à l'ouverture du pli et quand aerodb annonce un changement) ; redessine seulement si la vue a changé. */
export async function corrLoad(force = false) {
  if (!has()) return;
  const c = st(),
    me = S;
  if (c.state === 'loading' || (c.view && !force)) return;
  c.state = 'loading';
  let v = null;
  try {
    v = await (await handle()).read();
  } catch {
    v = null;
  }
  if (S !== me) return;
  c.names = v && v.ok ? await namesOf(v.records) : {};
  if (S !== me) return;
  const prev = JSON.stringify(c.view);
  c.view = v && v.ok ? v : null;
  c.state = c.view ? 'ready' : 'failed';
  if (c.state === 'failed' || JSON.stringify(c.view) !== prev) redraw();
}
/** Aerodb annonce un changement : la vue lue est périmée (jamais gardée au-delà d'un `change`) ; relue si le pli est ouvert, sinon à sa prochaine ouverture. */
export function corrChanged() {
  if (!S || !has()) return;
  const c = st();
  if (!c.view) return;
  if (c.open) corrLoad(true);
  else c.view = null, c.state = 'idle';
}
/** Après un dessin de l'écran : le nombre du résumé vient d'être demandé (une fois). */
export function corrAfterDraw() {
  if (has() && st().state === 'idle') corrLoad();
}
export function corrToggle(open) {
  const c = st();
  c.open = open;
  if (open) corrLoad(true);
}
const stateTag = x => x.state === 'pending' ? ` <span class="f-badge" data-kind="warn" data-corr-state="pending" title="${esc(word(CT.pendingTip))}">${esc(word(CT.pending))}</span>` : '';
const aliasLine = a => `<li class="d-corr-line" data-corr-alias="${esc(a.name)}"><span class="d-corr-main d-corr-alias-main" title="${esc(who(a))}"><span class="d-corr-alias-pair"><b>${esc(a.name)}</b> → <b>${esc(a.code)}</b></span>${stateTag(a)}${shortWho(a) ? `<span class="f-muted" data-corr-who>· ${esc(shortWho(a))}</span>` : ''}</span><button type="button" class="d-corr-sym d-corr-x" data-act="corr-alias-del" data-name="${esc(a.name)}" aria-label="${esc(word(CT.remove))}" title="${esc(word(CT.remove))}"${st().ro ? ' disabled' : ''}>×</button></li>`;
const recLine = r => `<li class="d-corr-line" data-corr-rec="${esc(r.code)}"><span class="d-corr-main" title="${esc(who(r))}"><button type="button" class="d-corr-title" data-act="corr-open" data-code="${esc(r.code)}">${esc(r.code)}${r.fields.model || st().names[r.code] ? ` · ${esc(r.fields.model || st().names[r.code])}` : ''}</button>${stateTag(r)}</span></li>`;

function fieldHtml(f, sheet) {
  const v = sheet.vals[f],
    base = sheet.base?.[f] || '',
    id = `d-corr-${f}`,
    ph = f === 'model' || f === 'description' ? base : '',
    input = f === 'model' || f === 'description' ?
    `<input type="text" id="${id}" data-corr-f="${f}" value="${esc(v)}" placeholder="${esc(ph)}" maxlength="${f === 'model' ? 80 : 3}" autocomplete="off" spellcheck="false"${f === 'description' ? ' autocapitalize="characters"' : ''}>` :
    `<select id="${id}" data-corr-f="${f}"><option value=""${v ? '' : ' selected'}>${esc(base ? word(CT.baseFirst, { v: valueText(f, base) }) : word(CT.noBase))}</option>${(f === 'wtc' ? WTC : WING).map(o => `<option value="${o}"${v === o ? ' selected' : ''}>${esc(valueText(f, o))}</option>`).join('')}</select>`;
  return `<div class="d-corr-field"><label for="${id}">${esc(fieldName(f))}</label>${input}<p class="f-muted" data-corr-base="${f}"${v && base ? '' : ' hidden'}>${esc(word(CT.base, { v: valueText(f, base) }))}</p><p class="f-warn" data-corr-err="${f}" hidden></p></div>`;
}

function sheetHtml() {
  const c = st(),
    sh = c.sheet;
  if (!sh) return '';
  const rec = c.view?.records.find(r => r.code === sh.code),
    title = sh.vals.model.trim() || sh.base?.model || '',
    done = rec ? FIELDS.filter(f => rec.fields[f]).map(fieldName).join(', ') : '',
    meta = rec ? [done ? word(CT.corrected, {
      f: done
    }) : '', who(rec)].filter(Boolean).join(' · ') : '';
  return `<div class="d-corr-sheet" data-corr-sheet data-code="${esc(sh.code)}"><h3>${esc(sh.code)}${title ? ` · ${esc(title)}` : ''}</h3>
    ${meta ? `<p class="f-muted" data-corr-meta>${esc(meta)}</p>` : ''}${sh.base ? '' : `<p class="f-muted" data-corr-nobase>${esc(word(CT.notInBase))}</p>`}
    <div class="d-corr-fields">${FIELDS.map(f => fieldHtml(f, sh)).join('')}</div>
    <div class="d-corr-actions"><button type="button" class="primary" data-act="corr-save"${c.ro ? ' disabled' : ''}>${esc(word(CT.save))}</button><button type="button" data-act="corr-cancel">${esc(word(CT.cancel))}</button></div>
    <p class="f-muted" data-corr-cause hidden></p>${rec ? `<div class="d-corr-actions"><button type="button" data-act="corr-remove"${c.ro ? ' disabled' : ''}>${esc(word(CT.removeRec))}</button></div>` : ''}</div>`;
}

function bodyHtml() {
  const c = st(),
    v = c.view;
  if (c.state === 'failed') return `<p class="f-warn" data-corr-error>${esc(word(CT.unreadable))}</p>`;
  if (!v) return `<p class="f-muted" data-corr-loading>${esc(word(CT.loading))}</p>`;
  const dis = c.ro ? ' disabled' : '';
  return `${c.ro ? `<p class="f-muted" data-corr-ro>${esc(word(CT.readOnly))}</p>` : ''}${c.changed ? `<p class="f-warn" data-corr-changed>${esc(word(CT.changed))} <button type="button" data-act="corr-resume">${esc(word(CT.resume))}</button></p>` : ''}${sheetHtml()}
    <h4>${esc(word(CT.aliases))}</h4>
    <div class="d-corr-add"><input type="text" data-corr-f="alias-name" value="${esc(c.alias.name)}" placeholder="${esc(word(CT.aliasName))}" aria-label="${esc(word(CT.aliasName))}" maxlength="40" autocomplete="off" spellcheck="false"${dis}><span aria-hidden="true">→</span><input type="text" data-corr-f="alias-code" value="${esc(c.alias.code)}" placeholder="${esc(word(CT.aliasCode))}" aria-label="${esc(word(CT.aliasCode))}" maxlength="8" autocomplete="off" autocapitalize="characters" spellcheck="false"${dis}><button type="button" class="d-corr-sym" data-act="corr-alias-add" aria-label="${esc(word(CT.add))}" title="${esc(word(CT.add))}"${dis}>+</button></div>
    <p class="f-muted" data-corr-live${c.live ? '' : ' hidden'}>${esc(c.live)}</p><p class="f-warn" data-corr-alias-err${c.aliasErr ? '' : ' hidden'}>${esc(c.aliasErr)}</p>
    ${v.aliases.length ? `<ul class="d-corr-list" data-corr-aliases>${v.aliases.map(aliasLine).join('')}</ul>` : ''}
    <h4>${esc(word(CT.records))}</h4>
    <div class="d-corr-add d-corr-one"><input type="text" data-corr-f="open-code" value="${esc(c.openCode)}" placeholder="${esc(word(CT.typeCode))}" aria-label="${esc(word(CT.typeCode))}" maxlength="8" autocomplete="off" autocapitalize="characters" spellcheck="false"${dis}><button type="button" class="d-corr-sym" data-act="corr-open-new" aria-label="${esc(word(CT.correct))}" title="${esc(word(CT.correct))}"${dis}>+</button></div>
    <p class="f-warn" data-corr-open-err${c.openErr ? '' : ' hidden'}>${esc(c.openErr)}</p>
    ${v.records.length ? `<ul class="d-corr-list" data-corr-records>${v.records.map(recLine).join('')}</ul>` : ''}`;
}

function inner() {
  const c = st(),
    v = c.view,
    n = v ? v.aliases.length + v.records.length : null,
    head = `<span class="d-corr-head"><span data-corr-title>${esc(n === null ? word(CT.titleNone) : word(CT.title, { n }))}</span>${v?.pending ? ` <span class="f-muted" data-corr-pending>· ${esc(word(CT.waiting, { k: v.pending }))}</span>` : ''}</span>`;
  return fold({
    cls: 'd-corr',
    attrs: {
      'data-corr-fold': true
    },
    key: 'corr',
    open: c.open,
    head,
    body: `<div class="d-corr-body">${bodyHtml()}</div>`
  });
}
/** La carte du pli, au pied du panneau des types du jeu Aéronefs ; rien quand aerodb n'offre pas les corrections. */
export function correctionsHtml() {
  return has() ? `<section class="f-card" data-corrections>${inner()}</section>` : '';
}

function redraw() {
  const box = S?.body?.querySelector('[data-corrections]');
  if (!box) return;
  const c = st(),
    open = box.querySelector('details.d-corr')?.open;
  if (typeof open === 'boolean') c.open = open;
  keepScroll(S.body, () => {
    box.innerHTML = inner();
  });
  if (c.sheet) sheetLive();
  if (c.focus) {
    S.body.querySelector(c.focus)?.focus();
    c.focus = '';
  }
}
/** Les refus de la fiche ouverte, dits deux fois : sous le champ refusé, puis la cause du bouton « Enregistrer » grisé. */
function sheetLive() {
  const c = st(),
    sh = c.sheet,
    box = S?.body?.querySelector('[data-corr-sheet]');
  if (!sh || !box || !c.oh) return;
  const r = c.oh.check({
    record: {
      code: sh.code,
      fields: fieldsOf(sh.vals)
    }
  });
  for (const f of FIELDS) {
    const b = box.querySelector(`[data-corr-base="${f}"]`),
      shown = !!sh.vals[f] && !!sh.base?.[f];
    if (b && b.hidden === shown) b.hidden = !shown;
    const e = box.querySelector(`[data-corr-err="${f}"]`);
    const text = !r.ok && r.field === f ? word(REASON[r.reason] || CT.rFormat) : '';
    if (e && e.textContent !== text) e.textContent = text;
    if (e && e.hidden === !!text) e.hidden = !text;
  }
  const cause = box.querySelector('[data-corr-cause]'),
    ctext = r.ok ? '' : r.reason === 'empty' ? word(CT.rEmpty) : word(CT.fix);
  if (cause.textContent !== ctext) cause.textContent = ctext;
  if (cause.hidden === !!ctext) cause.hidden = !ctext;
  const save = box.querySelector('[data-act="corr-save"]');
  const off = !r.ok || c.ro;
  if (save.disabled !== off) save.disabled = off;
}
/** Une saisie : retenue, et ses vérifications seules sont refaites (jamais un redessin : le champ garde le focus). */
export function corrInput(e) {
  const t = e.target;
  const f = t?.dataset?.corrF;
  if (!f || !S) return false;
  const c = st();
  if (f === 'alias-name' || f === 'alias-code') {
    c.alias[f === 'alias-name' ? 'name' : 'code'] = t.value;
    if (c.aliasErr) {
      c.aliasErr = '';
      const p = S.body.querySelector('[data-corr-alias-err]');
      if (p) p.hidden = true;
    }
    if (f === 'alias-code') aliasLive();
  } else if (f === 'open-code') {
    c.openCode = t.value;
    if (c.openErr) {
      c.openErr = '';
      const p = S.body.querySelector('[data-corr-open-err]');
      if (p) p.hidden = true;
    }
  } else if (FIELDS.includes(f) && c.sheet) {
    c.sheet.vals[f] = t.value;
    sheetLive();
  }
  return true;
}
/** « Dans la base : … » sous la ligne d'ajout, pendant la frappe du code (une réponse tardive d'un autre code est ignorée). */
async function aliasLive() {
  const c = st(),
    code = c.alias.code;
  let text = '';
  if (code.trim().length >= 2) {
    try {
      const A = await S.ctx.aerodb.aircraft(),
        k = A?.canonical?.(code.trim().toUpperCase()) || code.trim().toUpperCase(),
        rec = A?.record?.(k);
      if (rec) text = word(CT.inBase, {
        m: String(rec.model || ''),
        c: k
      });
    } catch {
      text = '';
    }
  }
  if (!S || st().alias.code !== code) return;
  c.live = text;
  const p = S.body.querySelector('[data-corr-live]');
  if (p) {
    if (p.textContent !== text) p.textContent = text;
    if (p.hidden === !!text) p.hidden = !text;
  }
}
/** Une touche : « Entrée » dans un champ d'ajout fait le geste de sa ligne ; « Échap » ferme la fiche ouverte. */
export function corrKey(e) {
  const f = e.target?.dataset?.corrF;
  if (!f || !S) return false;
  if (e.key === 'Escape' && st().sheet) {
    e.preventDefault();
    cancelSheet();
    return true;
  }
  if (e.key !== 'Enter' || e.isComposing) return false;
  if (f === 'alias-name' || f === 'alias-code') addAlias();
  else if (f === 'open-code') openNew();
  else return false;
  e.preventDefault();
  return true;
}
/** Un geste du pli (bouton à `data-act="corr-…"`) : rend vrai quand il l'a pris. */
export function corrClick(e) {
  const b = e.target?.closest?.('[data-act^="corr-"]');
  if (!b || !S?.body?.contains(b)) return false;
  if (b.disabled) return true;
  const a = b.dataset.act;
  if (a === 'corr-alias-add') addAlias();
  else if (a === 'corr-alias-del') removeAlias(b.dataset.name);
  else if (a === 'corr-open') openRecord(b.dataset.code);
  else if (a === 'corr-open-new') openNew();
  else if (a === 'corr-save') saveSheet();
  else if (a === 'corr-cancel') cancelSheet();
  else if (a === 'corr-remove') removeSheet();
  else if (a === 'corr-resume') {
    st().changed = false;
    redraw();
  } else return false;
  return true;
}

function notify(text, kind, o) {
  S.ctx.notify(text, kind, o);
}
/** Après un refus ou une réponse : la vue fraîche, le drapeau « lecture seule », le texte d'un échec. */
function failed(res) {
  const c = st();
  if (res.view?.ok) c.view = res.view;
  if (res.reason === 'read-only') {
    c.ro = true;
    redraw();
  } else if (res.reason === 'changed') {
    c.changed = true;
    redraw();
  } else notify(word(res.reason === 'too-many' ? CT.tooMany : CT.failed), 'err');
}
/** « Correction enregistrée : appliquée à la prochaine mise à jour de la base. » avec le geste existant du jeu Aéronefs (son bouton « Construire », s'il est actif à cet instant). */
function savedNote() {
  const sel = '[data-set-panel="aircraft"] [data-verb="build"]',
    btn = S.body.querySelector(sel);
  notify(word(CT.saved), 'ok', btn && !btn.disabled ? {
    action: {
      label: word(CT.updateBase),
      run: () => {
        const b = S?.body?.querySelector(sel);
        if (b && !b.disabled) b.click();
      }
    }
  } : undefined);
}
const trigram = () => S.ctx.identity?.trigram || '';
async function addAlias() {
  const c = st(),
    me = S,
    o = await handle(),
    a = {
      name: c.alias.name,
      code: c.alias.code
    },
    r = o.check({
      alias: a
    });
  if (!r.ok) {
    c.aliasErr = word(REASON[r.reason] || CT.rFormat);
    c.focus = r.field === 'code' ? '[data-corr-f="alias-code"]' : '[data-corr-f="alias-name"]';
    return redraw();
  }
  const res = await o.setAlias({
    ...a,
    by: trigram(),
    expect: c.view?.rev
  });
  if (S !== me) return;
  if (!res.ok) return failed(res);
  c.view = res.view;
  c.alias = {
    name: '',
    code: ''
  };
  c.live = '';
  c.focus = '[data-corr-f="alias-name"]';
  redraw();
  savedNote();
}
async function removeAlias(name) {
  const c = st(),
    me = S,
    res = await (await handle()).removeAlias(name, {
      expect: c.view?.rev
    });
  if (S !== me) return;
  if (!res.ok) return failed(res);
  c.view = res.view;
  redraw();
  notify(word(CT.removed), 'ok');
}
/** Ouvre la fiche d'un code : ses valeurs corrigées (ou vides) et ce que la base porte. */
async function openRecord(code) {
  const c = st(),
    me = S,
    rec = c.view?.records.find(r => r.code === code),
    base = await baseOf(code);
  if (S !== me) return;
  c.sheet = {
    code,
    base,
    vals: {
      ...emptyVals(),
      ...Object.fromEntries(FIELDS.map(f => [f, rec?.fields[f] || '']))
    }
  };
  c.focus = '[data-corr-f="model"]';
  redraw();
}
async function openNew() {
  const c = st(),
    o = await handle(),
    r = o.check({
      record: {
        code: c.openCode,
        fields: {
          model: 'x'
        }
      }
    });
  if (!r.ok && r.field === 'code') {
    c.openErr = word(CT.rCode);
    c.focus = '[data-corr-f="open-code"]';
    return redraw();
  }
  const A = await S.ctx.aerodb.aircraft().catch(() => null),
    code = (A?.canonical?.(c.openCode.trim().toUpperCase()) || c.openCode.trim().toUpperCase()).replace(/[^A-Z0-9]/g, '');
  c.openCode = '';
  c.openErr = '';
  return openRecord(code);
}

function cancelSheet() {
  const c = st();
  c.sheet = null;
  c.changed = false;
  redraw();
}
async function saveSheet() {
  const c = st(),
    me = S,
    sh = c.sheet;
  if (!sh) return;
  const res = await (await handle()).setRecord({
    code: sh.code,
    fields: fieldsOf(sh.vals),
    by: trigram(),
    expect: c.view?.rev
  });
  if (S !== me) return;
  if (!res.ok) return failed(res);
  c.view = res.view;
  c.sheet = null;
  c.changed = false;
  redraw();
  savedNote();
}
async function removeSheet() {
  const c = st(),
    me = S,
    sh = c.sheet;
  if (!sh) return;
  const res = await (await handle()).removeRecord(sh.code, {
    expect: c.view?.rev
  });
  if (S !== me) return;
  if (!res.ok) return failed(res);
  c.view = res.view;
  c.sheet = null;
  c.changed = false;
  redraw();
  notify(word(CT.removed), 'ok');
}
