// V3 fuel — le motif de traitement spécial du plan de vol OACI : STS/ en case 18 (Doc 4444, appendice 2). Une donnée du VOL, gardée
// avec lui (`flight.fpl.sts`, un code de la liste fermée) ; un seul lecteur de ce code pour le message : stsOf (fpl.js le lit, STS/
// avant PBN/, et le lien d'IVAO le reçoit par item18). Un seul motif à la fois : le Doc 4444 en admet plusieurs, la saisie multiple
// reste fermée tant qu'aucun besoin ne l'ouvre. Rien n'est prérempli (ni depuis la mission, ni depuis sa famille) : le champ reste vide
// tant que le pilote ne choisit pas.
//
// API :
//   CODES : la liste fermée des motifs (Doc 4444).
//   TX : label, none, codes { CODE: [fr, en, de, es] } — le sens COURT du code (25 signes au plus), full — son sens en une phrase.
//   meaning(flight, tt) : la phrase du motif choisi ('' sans motif), dite sous le champ.
//   stsOf(flight) → code : le motif du vol ('' sans motif ou hors liste).
//   set(flight, v, el, tt) : écrit (ou retire) le motif dans le vol ; `flight.fpl` devient null quand il ne reste rien ; avec le select `el`,
//     redessine la ligne de sens.
//   fieldHtml(flight, tt, esc) : le champ de l'étape (un select, « Aucun » d'abord), son geste est data-k="sts".

export const CODES = ['ALTRV', 'ATFMX', 'FFR', 'FLTCK', 'HAZMAT', 'HEAD', 'HOSP', 'HUM', 'MARSA', 'MEDEVAC', 'NONRVSM', 'SAR', 'STATE'];

export const TX = {
  label: ['Traitement spécial (STS/)', 'Special handling (STS/)', 'Sonderbehandlung (STS/)', 'Tratamiento especial (STS/)'],
  none: ['Aucun', 'None', 'Keiner', 'Ninguno'],
  // le sens COURT de chaque code (25 signes au plus, dans les quatre langues : l'option tient dans le select fermé à 390)
  codes: {
    ALTRV: ['réservation d’altitude', 'altitude reservation', 'Höhenreservierung', 'reserva de altitud'],
    ATFMX: ['exempté des mesures ATFM', 'ATFM exemption', 'ATFM-Ausnahme', 'exento de ATFM'],
    FFR: ['lutte contre l’incendie', 'fire-fighting', 'Brandbekämpfung', 'lucha contra incendios'],
    FLTCK: ['contrôle des aides radio', 'navaid flight check', 'Navhilfen-Flugprüfung', 'prueba de radioayudas'],
    HAZMAT: ['matières dangereuses', 'hazardous material', 'Gefahrgut', 'material peligroso'],
    HEAD: ['chef d’État', 'Head of State', 'Staatsoberhaupt', 'jefe de Estado'],
    HOSP: ['vol sanitaire', 'medical flight', 'Sanitätsflug', 'vuelo sanitario'],
    HUM: ['mission humanitaire', 'humanitarian mission', 'humanitärer Einsatz', 'misión humanitaria'],
    MARSA: ['séparation militaire', 'military separation', 'Staffelung: Militär', 'separación militar'],
    MEDEVAC: ['évacuation sanitaire', 'medical evacuation', 'Medizin. Evakuierung', 'evacuación médica'],
    NONRVSM: ['aéronef non agréé RVSM', 'not RVSM approved', 'ohne RVSM-Zulassung', 'aeronave sin RVSM'],
    SAR: ['recherche et sauvetage', 'search and rescue', 'Suche und Rettung', 'búsqueda y salvamento'],
    STATE: ['vol d’État', 'state flight', 'Staatsflug', 'vuelo de Estado']
  },
  // son sens complet, une phrase, dite sous le champ quand le motif est choisi
  full: {
    ALTRV: ['Vol effectué selon une réservation d’altitude.', 'Flight operated under an altitude reservation.',
      'Flug nach einer Höhenreservierung.', 'Vuelo realizado con una reserva de altitud.'
    ],
    ATFMX: ['Vol exempté des mesures ATFM par l’autorité ATS.', 'Flight exempted from ATFM measures by the ATS authority.',
      'Flug, von der ATS-Behörde von ATFM-Maßnahmen befreit.', 'Vuelo exento de las medidas ATFM por la autoridad ATS.'
    ],
    FFR: ['Vol de lutte contre l’incendie.', 'Fire-fighting flight.', 'Flug zur Brandbekämpfung.', 'Vuelo de lucha contra incendios.'],
    FLTCK: ['Vol de contrôle des aides à la navigation.', 'Flight check of navigation aids.', 'Flug zur Prüfung von Navigationshilfen.',
      'Vuelo de comprobación de ayudas a la navegación.'
    ],
    HAZMAT: ['Vol transportant des matières dangereuses.', 'Flight carrying hazardous material.', 'Flug mit Gefahrgut an Bord.',
      'Vuelo con material peligroso a bordo.'
    ],
    HEAD: ['Vol d’un chef d’État.', 'Flight of a Head of State.', 'Flug eines Staatsoberhaupts.', 'Vuelo de un jefe de Estado.'],
    HOSP: ['Vol sanitaire déclaré par les autorités médicales.', 'Medical flight declared by the medical authorities.',
      'Sanitätsflug, von der Gesundheitsbehörde erklärt.', 'Vuelo sanitario declarado por las autoridades médicas.'
    ],
    HUM: ['Vol d’une mission humanitaire.', 'Flight on a humanitarian mission.', 'Flug eines humanitären Einsatzes.',
      'Vuelo de una misión humanitaria.'
    ],
    MARSA: ['Séparation assurée par le militaire (MARSA), exemption de la séparation IFR.',
      'Military assumes responsibility for separation (MARSA).', 'Staffelung durch das Militär (MARSA).',
      'Separación a cargo del militar (MARSA).'
    ],
    MEDEVAC: ['Évacuation sanitaire d’urgence vitale.', 'Life-critical medical evacuation.', 'Lebensrettende medizinische Evakuierung.',
      'Evacuación médica de urgencia vital.'
    ],
    NONRVSM: ['Aéronef non agréé RVSM qui demande à voler en espace RVSM.', 'Aircraft not RVSM approved, asking to fly in RVSM airspace.',
      'Luftfahrzeug ohne RVSM-Zulassung, das im RVSM-Luftraum fliegen will.', 'Aeronave sin RVSM que solicita volar en espacio RVSM.'
    ],
    SAR: ['Vol de recherche et sauvetage.', 'Search and rescue flight.', 'Flug zur Suche und Rettung.',
      'Vuelo de búsqueda y salvamento.'
    ],
    STATE: ['Vol d’État : militaire, douane ou police.', 'State flight: military, customs or police.',
      'Staatsflug: Militär, Zoll oder Polizei.', 'Vuelo de Estado: militar, aduanas o policía.'
    ]
  }
};

/** Le motif du vol : un code de la liste, sinon ''. */
export const stsOf = f => {
  const v = String(f?.fpl?.sts || '').toUpperCase();
  return CODES.includes(v) ? v : '';
};

/** Écrit le motif choisi dans le vol ; hors liste ou vide : retiré, et `fpl` avec lui quand il est vide. Avec `el` (le select) et `tt`,
 *  la ligne de sens sous le champ est redessinée (rien pour « Aucun »). */
export function set(f, v, el, tt) {
  const code = String(v || '').toUpperCase(),
    rest = {
      ...(f.fpl && typeof f.fpl === 'object' ? f.fpl : {})
    };
  delete rest.sts;
  if (CODES.includes(code)) rest.sts = code;
  f.fpl = Object.keys(rest).length ? rest : null;
  const line = el?.closest?.('[data-fplstsbox]')?.querySelector('[data-fplstsmean]');
  if (line && tt) {
    line.textContent = meaning(f, tt);
    line.hidden = !stsOf(f);
  }
}

/** Le sens complet du motif choisi, une phrase ('' sans motif). */
export const meaning = (f, tt) => stsOf(f) ? tt(TX.full[stsOf(f)]) : '';

/** Le champ sous l'identifiant : « Aucun », puis chaque code et son sens. */
export function fieldHtml(f, tt, esc) {
  const cur = stsOf(f);
  return `<div data-fplstsbox><label class="f-field">${esc(tt(TX.label))}<select data-k="sts" data-fplsts><option value=""${cur ? '' : ' selected'}>${esc(tt(TX.none))}</option>${CODES.map(c => `<option value="${c}"${c === cur ? ' selected' : ''}>${esc(`${c} — ${tt(TX.codes[c])}`)}</option>`).join('')}</select></label><p data-fplstsmean${cur ? '' : ' hidden'}>${esc(meaning(f, tt))}</p></div>`;
}
