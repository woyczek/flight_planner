// V3 frame/lib (propriétaire : BUGS SOG ; relu par V3 Frame) — SOG-0825 (l'ergonome, 4 décembre 2026) : ce que la page dit quand la porte unique vers l'EAD refuse (tools/aip/ead_take.py : AeroDB), et la fin d'une
// suspension. UN seul écrivain de ces mots et de cette date, lu par Données (modules/data/ead.js) et par Carburant, comme frame/lib/chart_notes.js. La fin d'une suspension s'écrit en UTC avec « Z », le jour et
// l'heure du MÊME instant (frame/lib/time.js : fmtDateZ). Les motifs que chaque module disait déjà restent chez lui. Pur : ni page, ni stockage, ni réseau.
//
//   TX                      les lignes [fr, en, de, es] : `why` (le motif d'un refus, dit dans la phrase du module : « Lecture avec l'EAD refusée : {r}. ») et `until` (« Accès EAD suspendu jusqu'au {d} à {h} après un refus. »)
//   reasonText(code, t)     le motif d'un code de la porte, '' pour un code inconnu d'ici (le module dit alors ce qu'il disait)
//   untilParts(until, lang) { d, h } de la fin (`until` : secondes Unix UTC, telle que le lanceur la rend : lue comme NON FIABLE), null sans un nombre fini et positif qui fait une date
//   suspendedText(until, t, lang)   la phrase datée, '' sans fin lisible
//   t : le traducteur du module (une ligne [fr, en, de, es] et ses valeurs → son texte).

import {
  fmtDateZ,
  fmtZ
} from './time.js';

export const TX = Object.freeze({
  why: Object.freeze({
    'host-refused': ['l’EAD n’accepte pas la connexion', 'the EAD does not accept the connection',
      'das EAD nimmt die Verbindung nicht an', 'el EAD no acepta la conexión'
    ],
    'connection-refused-recently': ['accès suspendu après un refus', 'access suspended after a refusal',
      'Zugang nach einer Ablehnung ausgesetzt', 'acceso suspendido tras un rechazo'
    ],
    'credentials-refused': ['l’EAD n’a pas accepté ces identifiants', 'the EAD did not accept these credentials',
      'das EAD hat diese Zugangsdaten nicht angenommen', 'el EAD no aceptó estas credenciales'
    ]
  }),
  until: ['Accès EAD suspendu jusqu’au {d} à {h} après un refus.', 'EAD access suspended until {d} at {h} after a refusal.',
    'EAD-Zugang ausgesetzt bis {d} um {h} nach einer Ablehnung.',
    'Acceso EAD suspendido hasta el {d} a las {h} tras un rechazo.'
  ]
});

export const reasonText = (code, t) => typeof code === 'string' && Object.hasOwn(TX.why, code) ? t(TX.why[code]) : '';

export function untilParts(until, lang) {
  if (typeof until !== 'number' || !Number.isFinite(until) || until <= 0) return null;
  const ms = until * 1000,
    h = fmtZ(ms);
  return h ? {
    d: fmtDateZ(ms, lang).slice(0, -(h.length + 1)),
    h
  } : null;
}

export function suspendedText(until, t, lang) {
  const p = untilParts(until, lang);
  return p ? t(TX.until, p) : '';
}
