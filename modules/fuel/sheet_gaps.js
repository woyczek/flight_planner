// V3 fuel — « ce qui manque à la fiche pour ce calcul » (l'ergonome, 14/12 : un défaut vu par l'utilisateur, « Auto » éteint sur une fiche
// incomplète sans nommer le champ). UNE fonction lue par le niveau « Auto » et par le devis ; deux cas, deux phrases :
//   - pas de fiche à soi (aucune, ou l'estimation du type, fiche TYPE_…) : la phrase d'aujourd'hui, avec le lien « Créer la fiche » ;
//   - fiche incomplète : « Niveau automatique indisponible : la fiche « <nom> » n'a pas de <champ>. » (le devis : « Pas de devis : … »), puis
//     « Compléter la fiche », qui ouvre l'éditeur de CETTE fiche sur le premier champ manquant. Le champ est nommé par son libellé de
//     l'écran des fiches, mot pour mot (PROFILE_FIELDS d'aerodb traduit par FIELD_TX de modules/aircraft) ; au-delà de trois : « et n autres ».
// Les mots sont ici ; ce fichier ne garde aucun état.
//
// API :
//   missing(C, calc) → { kind: 'none' | 'type' | 'gaps', fields } : calc 'level' (le modèle de performances, FuelModel.perfGaps) ou 'quote'
//     (un débit de croisière) ; C : le calcul courant ({ sheet, source, perf, q, qIn }) ; 'none' quand rien ne manque (ou qu'on ne sait pas quoi).
//   say(C, calc, tt, S, link, fallback) → null quand rien ne manque, sinon { main, link: { href, label, attr } | null } ; S : l'état de Carburant
//     (S.A : aerodb, label, lib ; S.flight.aircraft.type : le type du vol, sans fiche du tout celui de « Créer la fiche ») ; link(id) :
//     l'adresse de l'éditeur de la fiche id, '' pour la création ; fallback : la phrase d'aujourd'hui du cas « pas de fiche ».
//   html(said, esc) → la phrase et son lien, en HTML (le devis) ; '' sans phrase.

import {
  FIELD_TX
} from '../aircraft/sheets_texts.js';
import {
  TX as NLTX
} from './altn_nolen.js';

export const TX = {
  level: ['Niveau automatique indisponible\u202f: la fiche {name} n’a pas de {fields}.',
    'Automatic level unavailable: the sheet {name} has no {fields}.',
    'Automatische Flugfläche nicht verfügbar: dem Datenblatt {name} fehlt {fields}.',
    'Nivel automático no disponible: la ficha {name} no tiene {fields}.'
  ],
  quote: ['Pas de devis\u202f: la fiche {name} n’a pas de {fields}.', 'No quote: the sheet {name} has no {fields}.',
    'Keine Berechnung: dem Datenblatt {name} fehlt {fields}.', 'Sin cálculo: la ficha {name} no tiene {fields}.'
  ],
  and: [' et ', ' and ', ' und ', ' y '],
  others: [' et {n} autres', ' and {n} others', ' und {n} weitere', ' y {n} más'],
  fill: ['Compléter la fiche', 'Complete the sheet', 'Datenblatt ergänzen', 'Completar la ficha'],
  // les guillemets de chaque langue autour d'un libellé (U+202F à l'intérieur des guillemets français)
  open: ['«\u202f', '“', '„', '«'],
  close: ['\u202f»', '”', '“', '»']
};

/** La fiche est-elle l'estimation d'un type (TYPE_…), ou absente ? */
const typeOnly = sheet => !sheet || String(sheet.id || '').startsWith('TYPE_');
/** Le code du type d'une fiche. */
const codeOf = sheet => String(sheet?.icao || sheet?.type || String(sheet?.id || '').replace(/^TYPE_/, '') || '');

/** Ce qui manque à la fiche pour ce calcul (voir l'en-tête). */
export function missing(C, calc) {
  const sheet = C?.sheet;
  if (typeOnly(sheet)) return {
    kind: 'type',
    fields: []
  };
  const fields = calc === 'quote' ? (+C.source?.ff > 0 ? [] : ['cruise.fuelFlowPerHour']) : C.perf ? [] : window.FuelModel?.perfGaps?.(
    sheet, C.source, {
      apd: C.qIn?.apd || null
    }) || [];
  return {
    kind: fields.length ? 'gaps' : 'none',
    fields
  };
}

/** Le libellé d'un champ à l'écran des fiches (« Croisière · Débit »), entre les guillemets de la langue. */
function labelOf(path, h) {
  const f = ((h.A?.lib || window.AeroDBSheets)?.PROFILE_FIELDS || []).find(x => x[2] === path),
    tr = s => FIELD_TX[s] ? h.tt(FIELD_TX[s]) : s,
    o = h.tt(TX.open),
    c = h.tt(TX.close);
  return `${o}${f ? `${tr(f[0])} · ${f[1].split(' · ').map(tr).join(' · ')}` : path}${c}`;
}

/** Les trois premiers champs, puis « et n autres » ; deux ou trois : le dernier après « et ». */
function fieldsOf(paths, h) {
  const names = paths.slice(0, 3).map(p => labelOf(p, h)),
    rest = paths.length - names.length;
  if (rest > 0) return names.join(', ') + h.tt(TX.others, {
    n: rest
  });
  return names.length > 1 ? `${names.slice(0, -1).join(', ')}${h.tt(TX.and)}${names.at(-1)}` : names[0] || '';
}

/** La phrase et son lien (voir l'en-tête). */
export function say(C, calc, tt, S, link, fallback) {
  const A = S?.A,
    type = S?.flight?.aircraft?.type,
    h = {
      tt,
      A,
      link,
      fallback
    },
    m = missing(C, calc),
    sheet = C?.sheet;
  if (m.kind === 'none') return null;
  if (m.kind === 'type') {
    const code = codeOf(sheet) || String(type || '').toUpperCase();
    return {
      main: h.fallback,
      link: code ? {
        href: `${h.link('')}?new=${encodeURIComponent(code)}`,
        label: h.tt(NLTX.createSheet),
        attr: `data-sheetgap="create" data-newsheet="${code.replace(/[^A-Za-z0-9_-]/g, '')}"`
      } : null
    };
  }
  const id = String(sheet.id || ''),
    name = sheet.name ? String(sheet.name) : h.A?.label?.(codeOf(sheet)) || codeOf(sheet) || id,
    quoted = `${h.tt(TX.open)}${name}${h.tt(TX.close)}`; // l'ergonome, 14/12 : « la fiche « Inventé ZZX1 » n'a pas de … »
  return {
    main: h.tt(calc === 'quote' ? TX.quote : TX.level, {
      name: quoted,
      fields: fieldsOf(m.fields, h)
    }),
    link: {
      href: `${h.link(id)}&field=${encodeURIComponent(m.fields[0])}`,
      label: h.tt(TX.fill),
      attr: 'data-sheetgap="fill"'
    }
  };
}

/** La phrase et son lien, en HTML (le devis). */
export function html(said, esc) {
  return !said ? '' : `<span class="f-warn" data-sheetgapline>${esc(said.main)}</span>${said.link ? ` <a class="fu-linkbtn" href="${esc(said.link.href)}" ${said.link.attr}>${esc(said.link.label)}</a>` : ''}`;
}
