// V3 fuel — SOG-0858 (2)+(b) : « Proposer un dégagement » sans longueur de piste mini dans la fiche (l'ergonome, 09/12). La longueur de
// piste est un critère d'AVION : pour un avion, les dégagements sont proposés quand même (chacun « piste non vérifiée », SOG-0494) sous une
// ligne de tête en couleur d'avertissement, avec « Compléter la fiche » ; pour un hélicoptère, rien n'est dit ni vérifié. Les mots sont dans
// le bloc TX de module.js (altnNoLen, altnFillSheet) ; ce fichier dessine et mène, sans état.
//
// API :
//   isHeliOf(A, sheet) → vrai quand la fiche est celle d'un hélicoptère (A : le catalogue d'aerodb, A.classify(code).category === 'helico').
//   noLenLine(sheet, A, h) → la ligne de tête (HTML) : la cause, puis EN LIGNE à sa suite un lien qui mène TOUJOURS à la fiche du type, sur
//     le champ « longueur de piste minimale » (SOG-0872, l'ergonome 09/12 ; jamais une liste où chercher) : « Compléter la fiche » →
//     l'éditeur de la fiche dans Maintenance (h.link(id) + field=) ; pour un type seul (fiche TYPE_…), « Créer la fiche » → la création
//     préremplie du type (#aircraft?new=<type>&field=), le même champ en vue. h : { esc, tt, TX, link }.
//   sheetOfType(sheets, type, A) → SOG-0873 : la fiche enregistrée du type (la plus récente d'abord), ou null — un vol choisi avant que sa
//     fiche existe garde sheetId '' : la fiche créée ensuite est la sienne.
//   withRunway(A, type, sheet) → SOG-0873 (l'ergonome, 09/12) : la fiche, sa longueur de piste mini et son origine prises d'aerodb
//     (A.minRunway(type, sheet) : saisie > atterrissage du catalogue > décollage en repli), dès qu'il en rend une ; inchangée sinon.
//   withOrigin(c, sheet, tt, row, v) → la phrase du critère de piste dite avec l'origine de la longueur (rwyOk, rwyShort ; la fiche, la
//     distance d'atterrissage du catalogue, celle de décollage en repli) ; les autres phrases telles quelles. Quatre langues (l'écran est
//     traduit) ; l'unité est le pied, celle du champ de la fiche (« Longueur de piste mini (ft) »).

/** SOG-0873 : la phrase du critère de piste avec l'origine de la longueur mini ({o}) ; les origines mot pour mot de l'ergonome (09/12). */
export const TX = {
  // un type sans fiche enregistrée (l'ergonome, 09/12 : « absente de la fiche » disait une fiche qui n'existe pas) ; français seul comme la phrase
  // voisine (altnNoLen), dette de traduction
  noSheet: ['Pas de fiche pour {type} : dégagements proposés sans vérifier la piste.',
    'No sheet for {type}: alternates suggested without checking the runway.',
    'Kein Datenblatt für {type}: Ausweichflugplätze ohne Pistenprüfung vorgeschlagen.',
    'Sin ficha para {type}: alternativos propuestos sin comprobar la pista.'
  ],
  // sans nom à dire (aucun aéronef, ou un type sans code) : la phrase sans son trou (l'ergonome, 21 déc. 2026 : « une phrase à trou ne
  // s'affiche jamais »)
  noSheetBare: ['Pas de fiche : dégagements proposés sans vérifier la piste.',
    'No sheet: alternates proposed without checking the runway.',
    'Kein Datenblatt: Ausweichflugplätze ohne Pistenprüfung vorgeschlagen.',
    'Sin ficha: alternativos propuestos sin verificar la pista.'
  ],
  noLenBare: ['Longueur de piste minimale absente de la fiche : dégagements proposés sans vérifier la piste.',
    'No minimum runway length in the sheet: alternates proposed without checking the runway.',
    'Keine Mindestpistenlänge im Datenblatt: Ausweichflugplätze ohne Pistenprüfung vorgeschlagen.',
    'Sin longitud mínima de pista en la ficha: alternativos propuestos sin verificar la pista.'
  ],
  // SOG-0872 : le lien d'un type sans fiche (les mots de Maintenance, « Créer la fiche » de sa liste des fiches)
  createSheet: ['Créer la fiche', 'Create the sheet', 'Datenblatt anlegen', 'Crear la ficha'],
  rwyOk: ['Piste : la plus longue piste {s} fait {l} ft ; il en faut {m} ft, {o}.',
    'Runway: the longest {s} runway is {l} ft; {m} ft are needed, {o}.',
    'Piste: die längste {s} Piste misst {l} ft; nötig sind {m} ft, {o}.',
    'Pista: la pista {s} más larga mide {l} ft; se necesitan {m} ft, {o}.'
  ],
  rwyShort: ['Piste : la plus longue piste {s} fait {l} ft, sous les {m} ft nécessaires, {o}.',
    'Runway: the longest {s} runway is {l} ft, below the {m} ft needed, {o}.',
    'Piste: die längste {s} Piste misst {l} ft, unter den nötigen {m} ft, {o}.',
    'Pista: la pista {s} más larga mide {l} ft, por debajo de los {m} ft necesarios, {o}.'
  ],
  pilot: ['d’après votre fiche', 'according to your sheet', 'laut Ihrem Blatt', 'según su ficha'],
  landing: ['d’après la distance d’atterrissage du catalogue', 'according to the catalogue’s landing distance',
    'laut der Landestrecke des Katalogs',
    'según la distancia de aterrizaje del catálogo'
  ],
  takeoff: ['d’après la distance de décollage du catalogue, faute de distance d’atterrissage',
    'according to the catalogue’s take-off distance, for want of a landing distance',
    'laut der Startstrecke des Katalogs, mangels Landestrecke',
    'según la distancia de despegue del catálogo, a falta de distancia de aterrizaje'
  ]
};

/** Le code du type d'une fiche (celui d'une fiche TYPE_<type> compris). */
const codeOf = sheet => String(sheet?.icao || sheet?.type || String(sheet?.id || '').replace(/^TYPE_/, '') || '');

/** La fiche est-elle celle d'un hélicoptère (voir l'en-tête) ? */
export const isHeliOf = (A, sheet) => !!sheet && A?.classify?.(codeOf(sheet))?.category === 'helico';

/** La ligne de tête d'une proposition faite sans longueur de piste mini (voir l'en-tête). */
export function noLenLine(sheet, A, h) {
  const id = String(sheet?.id || ''),
    real = !!id && !id.startsWith('TYPE_'),
    type = codeOf(sheet),
    // un type sans fiche : son CODE (« Pas de fiche pour C30J », l'ergonome, 9 déc. 2026, F414), jamais le nom long que le champ d'aéronef commun sait donner
    // depuis la liste livrée des types (AeroDB 694b676195, 21 déc.) ; une fiche enregistrée : son nom
    name = real && sheet?.name ? String(sheet.name) : type,
    // SOG-0872 : le champ visé par l'éditeur de Maintenance (data-path de son champ « Longueur de piste mini (ft) »)
    field = 'field=minRunwayLengthFt',
    act = real ? `<a class="fu-linkbtn" data-fillsheet href="${h.esc(`${h.link(id)}&${field}`)}">${h.esc(h.tt(h.TX.altnFillSheet))}</a>` : type ?
    `<a class="fu-linkbtn" data-fillsheet data-newsheet="${h.esc(type)}" href="${h.esc(`${h.link('')}?new=${encodeURIComponent(type)}&${field}`)}">${h.esc(h.tt(TX.createSheet))}</a>` :
    '';
  if (!name.trim()) return `<p class="fu-altnprop f-warn" data-altnnolen><span>${h.esc(h.tt(real ? TX.noLenBare : TX.noSheetBare))}</span> ${act}</p>`;
  // le nom du type d'un seul tenant (« C-130J » jamais coupé à son trait d'union)
  const [before, after = ''] = h.tt(real ? h.TX.altnNoLen : TX.noSheet, {
    type: '\u0000'
  }).split('\u0000');
  return `<p class="fu-altnprop f-warn" data-altnnolen><span>${h.esc(before)}<span class="fu-nowrap">${h.esc(name)}</span>${h.esc(after)}</span> ${act}</p>`;
}

/** SOG-0873 : la fiche enregistrée du type (voir l'en-tête). */
export function sheetOfType(sheets, type, A) {
  const canon = c => String(A?.canonical?.(c) || c || '').toUpperCase(),
    k = canon(type);
  return k && Array.isArray(sheets) ? sheets.find(p => canon(p?.icao || p?.type || p?.id) === k) || null : null;
}

/** SOG-0873 : la longueur de piste mini d'aerodb et son origine posées sur la fiche (voir l'en-tête). */
export function withRunway(A, type, sheet) {
  const r = sheet && typeof A?.minRunway === 'function' ? A.minRunway(type || codeOf(sheet), sheet) : null;
  if (r && Number.isFinite(+r.ft) && +r.ft > 0) {
    sheet.minRunwayLengthFt = +r.ft;
    sheet.minRunwayOrigin = r.origin === 'landing' || r.origin === 'takeoff' ? r.origin : 'pilot';
  }
  return sheet;
}

/** SOG-0873 : la phrase du critère de piste avec l'origine de la longueur (voir l'en-tête) ; row et v : la phrase et les valeurs de l'écran. */
export function withOrigin(c, sheet, tt, row, v) {
  const o = sheet?.minRunwayOrigin;
  return ['pilot', 'landing', 'takeoff'].includes(o) && c?.k === 'rwy' && TX[c.code] ? tt(TX[c.code], {
    ...v,
    o: tt(TX[o])
  }) : tt(row, v);
}
