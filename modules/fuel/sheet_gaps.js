// V3 fuel — « ce qui manque à la fiche pour ce calcul » (l'ergonome, 14/12 : un défaut vu par l'utilisateur, « Auto » éteint sur une fiche
// incomplète sans nommer le champ). UNE fonction lue par le niveau « Auto » et par le devis ; deux cas, deux phrases :
//   - pas de fiche à soi (aucune, ou l'estimation du type, fiche TYPE_…) : la phrase d'aujourd'hui, avec le lien « Créer la fiche » ;
//   - fiche incomplète : « Niveau automatique indisponible : la fiche « <nom> » n'a pas de <champ>. » (le devis : « Pas de devis : … »), puis
//     « Compléter la fiche », qui ouvre l'éditeur de CETTE fiche sur le premier champ manquant. Le champ est nommé par son libellé de
//     l'écran des fiches, mot pour mot (PROFILE_FIELDS d'aerodb traduit par FIELD_TX de modules/aircraft) ; au-delà de trois : « et n autres ».
// La base aéronautique absente est la PREMIÈRE cause (l'ergonome, 15/12, lot B) : tant qu'elle manque, la carte du haut le dit (AeroDB.baseAbsent,
// no_base.js) et rien d'autre ne parle ici — ni « Aucune fiche », ni la barre du résultat ; la fiche redevient la cause dès que la base existe.
// Les mots sont ici ; ce fichier ne garde aucun état.
//
// API :
//   missing(C, calc, S) → { kind: 'base' | 'none' | 'type' | 'gaps', fields } : 'base' quand la base manque (S.noBase, posé par la carte du haut) ; calc 'level' (le modèle de performances, FuelModel.perfGaps), 'quote'
//     (la vitesse vraie et le débit de croisière) ou 'time' (la vitesse vraie : les temps du plan de navigation, l'ETA de la Carte) ; C : le calcul courant ({ sheet, source, perf, q, qIn }) ; 'none' quand rien ne manque (ou qu'on ne sait pas quoi).
//   say(C, calc, tt, S, link, fallback) → null quand rien ne manque ou que la base manque (la carte du haut parle), sinon { main, link: { href, label, attr } | null } ; S : l'état de Carburant
//     (S.A : aerodb, label, lib ; S.flight.aircraft.type : le type du vol, sans fiche du tout celui de « Créer la fiche ») ; link(id) :
//     l'adresse de l'éditeur de la fiche id, '' pour la création ; fallback : la phrase d'aujourd'hui du cas « pas de fiche ».
//   html(said, esc) → la phrase et son lien, en HTML (le devis) ; '' sans phrase.
//   carry(C, calc, S) → ce que la Carte garde dans le vol pour dire la phrase sans la fiche (quote.nav.missing) : { fields, labels, sheet: { id,
//     name } } ou null ; sayRaw(calc, k, tt, link) → { main, link } depuis lui (calc 'time' : « Temps indisponibles : … »), null sans manque.
//   editLink(id) → l'adresse de l'éditeur de la fiche id (la Carte) ; '' : la liste des appareils.
//   gapHtml(C, calc, tt, S, link, esc, bare) → la phrase d'une fiche à soi incomplète pour ce calcul, en HTML ; '' sinon (pas de fiche, rien ne manque) ; bare : sans le lien.
//   noSheetHtml(C, tt, S, esc) → « Pas de devis : pas de fiche pour {type}. » (le devis d'un type sans fiche ni estimation), '' sinon.
//   gestureHtml(C, S, tt, link, esc, o) → LE geste de la ligne d'aéronef du bloc Vol, un seul à la fois (l'ergonome, 22 déc. 2026) : pas de fiche →
//     « Créer la fiche {TYPE} — Maintenance › Fiches » (la création, le type rempli) ; fiche incomplète → « Compléter la fiche {nom} — Maintenance › Fiches »
//     (CETTE fiche, sur son premier champ manquant) ; sous le niveau Courant : éteint, « — Au niveau Courant (Réglages) » (o : { level, need, reason, where,
//     create } — le niveau de l'écran, celui du geste, la raison, « Maintenance › Fiches » et « Créer la fiche {code} » du champ d'aéronef commun) ; '' sinon.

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
  // le plan de navigation et l'ETA de la Carte (l'ergonome, 14/12 : les tronçons restent, les temps « — »)
  time: ['Temps indisponibles\u202f: la fiche {name} n’a pas de {fields}.', 'Times unavailable: the sheet {name} has no {fields}.',
    'Zeiten nicht verfügbar: dem Datenblatt {name} fehlt {fields}.', 'Tiempos no disponibles: la ficha {name} no tiene {fields}.'
  ],
  // la météo du dégagement, jugée à l'heure d'arrivée, qui vient du temps de vol (l'ergonome, 14/12 : le dégagement dit la phrase commune)
  wx: ['Météo\u202f: non vérifiée — la fiche {name} n’a pas de {fields}.', 'Weather: not checked — the sheet {name} has no {fields}.',
    'Wetter: nicht geprüft — dem Datenblatt {name} fehlt {fields}.', 'Meteorología: no comprobada — la ficha {name} no tiene {fields}.'
  ],
  quote: ['Pas de devis\u202f: la fiche {name} n’a pas de {fields}.', 'No quote: the sheet {name} has no {fields}.',
    'Keine Berechnung: dem Datenblatt {name} fehlt {fields}.', 'Sin cálculo: la ficha {name} no tiene {fields}.'
  ],
  // le devis d'un type sans fiche ni estimation (l'ergonome, 22 déc. 2026) : une ligne, sans bouton — le geste est sur la ligne de l'aéronef
  quoteNoSheet: ['Pas de devis\u202f: pas de fiche pour {type}.', 'No quote: no sheet for {type}.',
    'Keine Berechnung: kein Datenblatt für {type}.',
    'Sin cálculo: ninguna ficha para {type}.'
  ],
  // la barre du résultat sans distance : les mots de noDistance (module.js), précédés de « Pas de devis : »
  quoteNoDistance: ['Pas de devis\u202f: distance inconnue, renseignez la route ou la distance.',
    'No quote: unknown distance, fill in the route or the distance.',
    'Keine Berechnung: Entfernung unbekannt, Route oder Entfernung angeben.',
    'Sin cálculo: distancia desconocida, indique la ruta o la distancia.'
  ],
  // le geste de la ligne de l'aéronef : une fiche incomplète (la création reprend « Créer la fiche {code} » du champ d'aéronef commun)
  fillSheet: ['Compléter la fiche {name}', 'Complete the sheet {name}', 'Datenblatt {name} ergänzen', 'Completar la ficha {name}'],
  and: [' et ', ' and ', ' und ', ' y '],
  others: [' et {n} autres', ' and {n} others', ' und {n} weitere', ' y {n} más'],
  fill: ['Compléter la fiche', 'Complete the sheet', 'Datenblatt ergänzen', 'Completar la ficha'],
  // les guillemets de chaque langue autour d'un libellé (U+202F à l'intérieur des guillemets français)
  open: ['«\u202f', '“', '„', '«'],
  close: ['\u202f»', '”', '“', '»']
};

/** L'éditeur de la fiche id dans Maintenance › Appareils (le lien que Carburant donne aussi : maintenanceLink) ; '' : la liste (création). */
export const editLink = id => `?app=maintenance#aircraft${id ? `?sheet=${encodeURIComponent(id)}` : ''}`;
/** La fiche est-elle l'estimation d'un type (TYPE_…), ou absente ? */
const typeOnly = sheet => !sheet || String(sheet.id || '').startsWith('TYPE_');
/** Le code du type d'une fiche. */
const codeOf = sheet => String(sheet?.icao || sheet?.type || String(sheet?.id || '').replace(/^TYPE_/, '') || '');

/** Ce qui manque à la fiche pour ce calcul (voir l'en-tête). */
export function missing(C, calc, S) {
  const sheet = C?.sheet;
  if (S?.noBase) return {
    kind: 'base',
    fields: []
  };
  if (typeOnly(sheet)) return {
    kind: 'type',
    fields: []
  };
  // l'ergonome, 14/12 : la vitesse vraie est listée pour chaque calcul qui la lit — aucun ne retombe sur une vitesse inventée
  const noTas = !(+C.source?.tas > 0),
    fields = calc === 'quote' ? [noTas && 'cruise.tasKt', !(+C.source?.ff > 0) && 'cruise.fuelFlowPerHour'].filter(Boolean) : calc ===
    'time' || calc === 'wx' ? (noTas ? ['cruise.tasKt'] : []) : C.perf ? [] : window.FuelModel?.perfGaps?.(sheet, C.source, {
      apd: C.qIn?.apd || null
    }) || [];
  return {
    kind: fields.length ? 'gaps' : 'none',
    fields
  };
}

/** Le libellé brut d'un champ (PROFILE_FIELDS d'aerodb, en français : [« Croisière », « TAS (kt) »]), sinon son chemin. */
const rawOf = (path, A) => {
  const f = ((A?.lib || window.AeroDBSheets)?.PROFILE_FIELDS || []).find(x => x[2] === path);
  return f ? [f[0], f[1]] : path;
};
/** Le libellé d'un champ à l'écran des fiches (« Croisière · Débit »), traduit, entre les guillemets de la langue ; raw : rawOf. */
function labelOf(raw, tt) {
  // raw peut venir du vol (la Carte : un fichier de data/, entrée non fiable) : une clé propre de FIELD_TX seulement, un texte borné
  const tr = s => Object.hasOwn(FIELD_TX, s) ? tt(FIELD_TX[s]) : String(s).slice(0, 60);
  return `${tt(TX.open)}${Array.isArray(raw) ? `${tr(raw[0])} · ${String(raw[1]).split(' · ').map(tr).join(' · ')}` : String(raw).slice(0, 60)}${tt(TX.close)}`;
}

/** Les trois premiers champs, puis « et n autres » ; deux ou trois : le dernier après « et ». raws : rawOf de chaque champ. */
function fieldsOf(raws, h) {
  const names = raws.slice(0, 3).map(r => labelOf(r, h.tt)),
    rest = raws.length - names.length;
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
    m = missing(C, calc, S),
    sheet = C?.sheet;
  if (m.kind === 'none' || m.kind === 'base') return null;
  if (m.kind === 'type') {
    const code = codeOf(sheet) || String(type || '').toUpperCase();
    // le devis : la ligne seule (« Pas de devis : pas de fiche pour ZZ01. »), sans modèle de vol ; le geste est sur la ligne de l'aéronef
    if (calc === 'quote' && !C?.perf && code) return {
      main: tt(TX.quoteNoSheet, {
        type: code
      }),
      link: null
    };
    if (calc === 'quote') return {
      main: h.fallback,
      link: null
    };
    return {
      main: h.fallback,
      link: code ? {
        href: `${h.link('')}?new=${encodeURIComponent(code)}`,
        label: h.tt(NLTX.createSheet),
        attr: `data-sheetgap="create" data-newsheet="${code.replace(/[^A-Za-z0-9_-]/g, '')}"`
      } : null
    };
  }
  return sayRaw(calc, carry(C, calc, S), tt, link);
}

/** Ce qu'un autre écran garde pour dire la phrase sans la fiche (la Carte : quote.nav.missing) : { fields, labels (rawOf), sheet: { id, name } },
 *  ou null quand rien ne manque à une fiche à soi. */
export function carry(C, calc, S) {
  const m = missing(C, calc),
    sheet = C?.sheet;
  if (m.kind !== 'gaps') return null;
  const id = String(sheet.id || '');
  return {
    fields: m.fields.slice(0, 8),
    labels: m.fields.slice(0, 8).map(p => rawOf(p, S?.A)),
    sheet: {
      id,
      name: sheet.name ? String(sheet.name) : S?.A?.label?.(codeOf(sheet)) || codeOf(sheet) || id
    }
  };
}

/** La phrase d'une fiche incomplète et son lien, depuis ce que carry a gardé (voir l'en-tête) ; null sans manque. */
export function sayRaw(calc, k, tt, link) {
  if (!k?.fields?.length || !k.sheet) return null;
  const name = `${tt(TX.open)}${String(k.sheet.name || k.sheet.id || '')}${tt(TX.close)}`; // l'ergonome, 14/12 : « la fiche « Inventé ZZX1 » … »
  return {
    main: tt(['quote', 'time', 'wx'].includes(calc) ? TX[calc] : TX.level, {
      name,
      fields: fieldsOf(Array.isArray(k.labels) && k.labels.length === k.fields.length ? k.labels : k.fields, {
        tt
      })
    }),
    link: {
      href: `${link(String(k.sheet.id || ''))}&field=${encodeURIComponent(k.fields[0])}`,
      label: tt(TX.fill),
      attr: 'data-sheetgap="fill"'
    }
  };
}

/** La phrase et son lien, en HTML (le devis). */
export function html(said, esc, bare = false) {
  return !said ? '' : `<span class="f-warn" data-sheetgapline>${esc(said.main)}</span>${said.link && !bare ? ` <a class="fu-linkbtn" href="${esc(said.link.href)}" ${said.link.attr}>${esc(said.link.label)}</a>` : ''}`;
}

/** La phrase d'une fiche à soi incomplète pour ce calcul, en HTML ; '' sinon (voir l'en-tête). */
export function gapHtml(C, calc, tt, S, link, esc, bare = false) {
  return missing(C, calc).kind === 'gaps' ? html(say(C, calc, tt, S, link, ''), esc, bare) : '';
}

/** « Pas de devis : pas de fiche pour {type}. » (un type sans fiche ni estimation), en HTML ; '' sinon (voir l'en-tête). */
export function noSheetHtml(C, tt, S, esc) {
  return missing(C, 'quote', S).kind === 'type' && !C?.perf ? html(say(C, 'quote', tt, S, editLink, ''), esc, true) : '';
}

/** Le geste de la ligne d'aéronef du bloc Vol (voir l'en-tête). */
export function gestureHtml(C, S, tt, link, esc, o) {
  const m = missing(C, 'quote', S);
  let kind = '',
    label = '',
    href = '';
  if (m.kind === 'type') {
    const code = (codeOf(C?.sheet) || String(S?.flight?.aircraft?.type || '')).toUpperCase().replace(/[^A-Z0-9_-]/g, '');
    if (!code) return '';
    kind = 'create';
    label = tt(o.create).replace('{code}', code);
    href = `${link('')}?new=${encodeURIComponent(code)}`;
  } else {
    // la fiche est incomplète pour le devis ou, sinon, pour le niveau (le modèle de performances)
    const calc = m.kind === 'gaps' ? 'quote' : !C?.perf && missing(C, 'level', S).kind === 'gaps' ? 'level' : '',
      said = calc && sayRaw(calc, carry(C, calc, S), tt, link),
      k = calc && carry(C, calc, S);
    if (!said || !k) return '';
    kind = 'fill';
    label = tt(TX.fillSheet).replace('{name}', String(k.sheet.name || k.sheet.id || ''));
    href = said.link.href;
  }
  if ((Number(o.level) || 1) >= o.need) return `<a class="fu-linkbtn" data-acgesture="${kind}" href="${esc(href)}">${esc(`${label} — ${tt(o.where)}`)}</a>`;
  // sous le niveau : éteint, sa raison écrite à la suite (un téléphone n'a pas d'infobulle)
  return `<span class="f-muted" data-acgesture="${kind}" data-locked="level" aria-disabled="true">${esc(label)}</span> <span class="f-muted" data-lockwhy>— ${esc(o.reason)}</span>`;
}

/** Le niveau où l'on crée ou complète une fiche (Maintenance › Fiches : level 2, comme « Créer la fiche » du champ d'aéronef commun). */
const SHEET_LEVEL = 2;
/** Dessine le geste dans [data-acgesture-box] de l'écran (voir gestureHtml) : rien tant que rien n'est choisi, que la base manque ou que rien ne manque à
 *  la fiche ; levelReason : la raison d'un geste éteint du champ d'aéronef commun. */
export function gestureBox(S, tt, link, esc, levelReason) {
  const box = S.body?.querySelector('[data-acgesture-box]');
  if (!box) return;
  const html = S.C?.sheet ? gestureHtml(S.C, S, tt, link, esc, {
    level: S.ctx.level,
    need: SHEET_LEVEL,
    reason: levelReason(SHEET_LEVEL, tt),
    where: S.ACF.texts.where,
    create: S.ACF.texts.createSheet
  }) : '';
  box.hidden = !html;
  box.innerHTML = html;
}
