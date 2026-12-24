// V3 fuel — SOG-0721 (l'ergonome, 28/11) : la valeur de la demande de route qui sort de ce que le moteur accepte, dite AVANT l'envoi. Une
// valeur de la fiche (croisière, montée, descente, vitesse terminale) : la page envoie la borne la plus proche (route_engine.js
// perfFields, les bornes de tools/route_engine/plan.py) et le dit, sous « Calculer » dès qu'elle est connue et dans les raisons de la route
// calculée ; un niveau du vol hors de FL010 à FL660 : « Calculer » grisé, sa cause dessous, rien ne part. Ce fichier ne lit ni n'écrit
// rien ; ses textes sont en français seul (dette SOG-0680).
//
// API : boundLines(bound, h) → les phrases, une par valeur, dans l'ordre de la liste fermée (croisière, montée, descente, terminale) ;
//   bound : perfFields(…).bound ([{ k, v, lo, hi, used, fl? }]) ; h = { tt, esc, lang() } ; fl : la valeur est recalculée à ce niveau
//   (la croisière, la montée) : « … au FL{n} d’après la fiche … », sinon « … de la fiche … » (l'ergonome, 28/11) ; la vitesse terminale
//   vient de la fiche EUROCONTROL du type (type) : « Vitesse terminale du type {TYPE} d’après Eurocontrol … », et « Ouvrir la fiche » n'est
//   pas montré quand elle est seule (le pilote n'y peut rien corriger).
//   boxHtml(bound, levelBad, href, h) → le contenu de la ligne sous « Calculer » : la cause d'un niveau hors bornes, sinon les phrases et
//   « Ouvrir la fiche » (href : la fiche dans Maintenance) ; '' sans rien à dire.

export const TX = {
  bound: ['{g} de la fiche ({v} {u}) hors de ce que le calcul de route accepte ({min} à {max} {u}) : il compte {b} {u}.',
    '{g} of the sheet ({v} {u}) outside what the route computation accepts ({min} to {max} {u}): it uses {b} {u}.',
    '{g} des Datenblatts ({v} {u}) außerhalb dessen, was die Routenberechnung akzeptiert ({min} bis {max} {u}): Es wird mit {b} {u} gerechnet.',
    '{g} de la ficha ({v} {u}) fuera de lo que acepta el cálculo de ruta ({min} a {max} {u}): se usa {b} {u}.'
  ],
  boundAt: ['{g} au FL{n} d’après la fiche ({v} {u}) hors de ce que le calcul de route accepte ({min} à {max} {u}) : il compte {b} {u}.',
    '{g} at FL{n} according to the sheet ({v} {u}) outside what the route computation accepts ({min} to {max} {u}): it uses {b} {u}.',
    '{g} auf FL{n} laut Datenblatt ({v} {u}) außerhalb dessen, was die Routenberechnung akzeptiert ({min} bis {max} {u}): Es wird mit {b} {u} gerechnet.',
    '{g} en el FL{n} según la ficha ({v} {u}) fuera de lo que acepta el cálculo de ruta ({min} a {max} {u}): se usa {b} {u}.'
  ],
  boundApd: [
    'Vitesse terminale du type {t} d’après Eurocontrol ({v} {u}) hors de ce que le calcul de route accepte ({min} à {max} {u}) : il compte {b} {u}.',
    'Terminal speed of type {t} according to Eurocontrol ({v} {u}) outside what the route computation accepts ({min} to {max} {u}): it uses {b} {u}.',
    'Endgeschwindigkeit des Musters {t} laut Eurocontrol ({v} {u}) außerhalb dessen, was die Routenberechnung akzeptiert ({min} bis {max} {u}): Es wird mit {b} {u} gerechnet.',
    'Velocidad terminal del tipo {t} según Eurocontrol ({v} {u}) fuera de lo que acepta el cálculo de ruta ({min} a {max} {u}): se usa {b} {u}.'
  ],
  // la liste fermée des grandeurs (l'ergonome)
  names: {
    speed_kt: ['Vitesse de croisière', 'Cruise speed', 'Reisegeschwindigkeit', 'Velocidad de crucero'],
    climb_fpm: ['Taux de montée', 'Climb rate', 'Steigrate', 'Tasa de ascenso'],
    descent_fpm: ['Taux de descente', 'Descent rate', 'Sinkrate', 'Tasa de descenso'],
    terminal_speed_kt: ['Vitesse terminale', 'Terminal speed', 'Endgeschwindigkeit', 'Velocidad terminal']
  },
  openSheet: ['Ouvrir la fiche', 'Open the sheet', 'Datenblatt öffnen', 'Abrir la ficha'],
  levelBad: ['Niveau hors de FL010 à FL660.',
    'Level outside FL010 to FL660.',
    'Flugfläche außerhalb von FL010 bis FL660.',
    'Nivel fuera del FL010 al FL660.'
  ]
};

const ORDER = ['speed_kt', 'climb_fpm', 'descent_fpm', 'terminal_speed_kt'],
  UNIT = {
    speed_kt: 'kt',
    climb_fpm: 'ft/min',
    descent_fpm: 'ft/min',
    terminal_speed_kt: 'kt'
  };

/** Les phrases des valeurs de la fiche bornées (voir l'en-tête), les nombres dans la langue de l'écran ; '' sans valeur bornée. */
export function boundLines(bound, h) {
  const fmt = n => Number(n).toLocaleString(h.lang());
  return (Array.isArray(bound) ? bound : []).filter(x => ORDER.includes(x?.k)).sort((a, b) => ORDER.indexOf(a.k) - ORDER.indexOf(b.k))
    .map(x => `<p class="f-muted" data-rperfbound="${x.k}">${h.esc(h.tt(x.k === 'terminal_speed_kt' ? TX.boundApd : x.fl > 0 ? TX.boundAt :
      TX.bound, {
      g: h.tt(TX.names[x.k]),
      t: x.type || '',
      n: String(x.fl).padStart(3, '0'),
      v: fmt(x.v),
      u: UNIT[x.k],
      min: fmt(x.lo),
      max: fmt(x.hi),
      b: fmt(x.used)
    }))}</p>`).join('');
}

/** La ligne sous « Calculer » (voir l'en-tête) : un niveau hors bornes d'abord (rien ne part : c'est lui qui compte), sinon les valeurs
 *  bornées de la fiche et le lien vers elle. */
export function boxHtml(bound, levelBad, href, h) {
  if (levelBad) return `<p class="f-warn" data-rlevelbad>${h.esc(h.tt(TX.levelBad))}</p>`;
  const lines = boundLines(bound, h),
    // la vitesse terminale seule vient de la fiche EUROCONTROL : rien à corriger dans la fiche de l'avion, pas de lien
    own = (Array.isArray(bound) ? bound : []).some(x => x?.k !== 'terminal_speed_kt');
  return lines ? `${lines}${own ? `<p class="f-muted"><a data-rsheet href="${h.esc(href)}">${h.esc(h.tt(TX.openSheet))}</a></p>` : ''}` : '';
}
