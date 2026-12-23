// V3 fuel — le motif de traitement spécial du plan de vol OACI : STS/ en case 18 (Doc 4444, appendice 2). Une donnée du VOL, gardée
// avec lui (`flight.fpl.sts`, un code de la liste fermée) ; un seul lecteur de ce code pour le message : stsOf (fpl.js le lit, STS/
// avant PBN/, et le lien d'IVAO le reçoit par item18). Un seul motif à la fois : le Doc 4444 en admet plusieurs, la saisie multiple
// reste fermée tant qu'aucun besoin ne l'ouvre. Rien n'est prérempli (ni depuis la mission, ni depuis sa famille) : le champ reste vide
// tant que le pilote ne choisit pas.
//
// API :
//   CODES : la liste fermée des motifs (Doc 4444).
//   TX : label, none, codes { CODE: [fr, en, de, es] } — le sens du code en mots courts (quatre langues).
//   stsOf(flight) → code : le motif du vol ('' sans motif ou hors liste).
//   set(flight, v) : écrit (ou retire) le motif dans le vol ; `flight.fpl` devient null quand il ne reste rien.
//   fieldHtml(flight, tt, esc) : le champ de l'étape (un select, « Aucun » d'abord), son geste est data-k="sts".

export const CODES = ['ALTRV', 'ATFMX', 'FFR', 'FLTCK', 'HAZMAT', 'HEAD', 'HOSP', 'HUM', 'MARSA', 'MEDEVAC', 'NONRVSM', 'SAR', 'STATE'];

export const TX = {
  label: ['Traitement spécial (STS/)', 'Special handling (STS/)', 'Sonderbehandlung (STS/)', 'Tratamiento especial (STS/)'],
  none: ['Aucun', 'None', 'Keiner', 'Ninguno'],
  codes: {
    ALTRV: ['réservation d’altitude', 'altitude reservation', 'Höhenreservierung', 'reserva de altitud'],
    ATFMX: ['exemption ATFM accordée par l’autorité ATS', 'exempted from ATFM measures by the ATS authority',
      'von ATFM-Maßnahmen befreit durch die ATS-Behörde', 'exento de medidas ATFM por la autoridad ATS'
    ],
    FFR: ['lutte contre l’incendie', 'fire-fighting', 'Brandbekämpfung', 'lucha contra incendios'],
    FLTCK: ['vol de contrôle des aides à la navigation', 'flight check of navigation aids', 'Flugvermessung von Navigationshilfen',
      'vuelo de comprobación de ayudas a la navegación'
    ],
    HAZMAT: ['matières dangereuses à bord', 'hazardous material on board', 'Gefahrgut an Bord', 'material peligroso a bordo'],
    HEAD: ['chef d’État à bord', 'Head of State flight', 'Flug mit Staatsoberhaupt', 'vuelo de jefe de Estado'],
    HOSP: ['vol sanitaire déclaré par les autorités médicales', 'medical flight declared by the medical authorities',
      'Sanitätsflug, von der Gesundheitsbehörde erklärt', 'vuelo sanitario declarado por las autoridades médicas'
    ],
    HUM: ['mission humanitaire', 'humanitarian mission', 'humanitärer Einsatz', 'misión humanitaria'],
    MARSA: ['séparation assurée par le militaire (MARSA)', 'military assumes responsibility for separation (MARSA)',
      'Staffelung durch das Militär (MARSA)', 'separación a cargo del militar (MARSA)'
    ],
    MEDEVAC: ['évacuation sanitaire d’urgence vitale', 'life-critical medical evacuation', 'lebensrettende medizinische Evakuierung',
      'evacuación médica de urgencia vital'
    ],
    NONRVSM: ['sans RVSM, en espace RVSM', 'non-RVSM aircraft in RVSM airspace', 'ohne RVSM im RVSM-Luftraum',
      'sin RVSM en espacio RVSM'
    ],
    SAR: ['recherche et sauvetage', 'search and rescue', 'Suche und Rettung', 'búsqueda y salvamento'],
    STATE: ['vol d’État : militaire, douane ou police', 'state flight: military, customs or police',
      'Staatsflug: Militär, Zoll oder Polizei', 'vuelo de Estado: militar, aduanas o policía'
    ]
  }
};

/** Le motif du vol : un code de la liste, sinon ''. */
export const stsOf = f => {
  const v = String(f?.fpl?.sts || '').toUpperCase();
  return CODES.includes(v) ? v : '';
};

/** Écrit le motif choisi dans le vol ; hors liste ou vide : retiré, et `fpl` avec lui quand il est vide. */
export function set(f, v) {
  const code = String(v || '').toUpperCase(),
    rest = {
      ...(f.fpl && typeof f.fpl === 'object' ? f.fpl : {})
    };
  delete rest.sts;
  if (CODES.includes(code)) rest.sts = code;
  f.fpl = Object.keys(rest).length ? rest : null;
}

/** Le champ sous l'identifiant : « Aucun », puis chaque code et son sens. */
export function fieldHtml(f, tt, esc) {
  const cur = stsOf(f);
  return `<label class="f-field">${esc(tt(TX.label))}<select data-k="sts" data-fplsts><option value=""${cur ? '' : ' selected'}>${esc(tt(TX.none))}</option>${CODES.map(c => `<option value="${c}"${c === cur ? ' selected' : ''}>${esc(`${c} — ${tt(TX.codes[c])}`)}</option>`).join('')}</select></label>`;
}
