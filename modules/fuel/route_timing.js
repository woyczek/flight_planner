// V3 fuel — la durée d'un calcul de route (SOG-0134) : ses textes, ses parts et ses phrases. Sorti de module.js sans changement de
// comportement (I65, train 24) ; module.js garde ce qui touche la page (le document de l'appareil, la ligne, la copie). Fichier PUR :
// aucun import, aucune page, aucun réseau.
//
// API :
//   SLOW_MS : à partir de là (ms), la ligne dit la plus grande part ; en dessous, la durée seule (rTimeShort, l'ergonome, 19 déc. 2026) ;
//     TX : les textes, quatre langues.
//   timingOf(T) → { reach, launcher, draw, map, total } (ms, arrondies, jamais négatives ; null pour un instant manquant), d'après les
//     instants T.t0 (l'appui), t1 (la demande au lanceur), t2 (la réponse), t3 (la liste dessinée), t4 (le dessin de la Carte).
//   slowPart(d) → null sous SLOW_MS (la forme courte) ; sinon [k, rangée] : la plus grande part connue et sa phrase.
//   diagText(T, d) → la ligne de « Copier le diagnostic » (départ → arrivée et les durées, rien d'autre).

export const SLOW_MS = 3000;

export const TX = {
  rTimeLauncher: ['Calculé en {t} s — dont {p} s chez le lanceur.', 'Computed in {t} s — {p} s of it at the launcher.',
    'Berechnet in {t} s — davon {p} s beim Starter.', 'Calculado en {t} s — de ellos {p} s en el lanzador.'
  ],
  rTimeDraw: ['Calculé en {t} s — dont {p} s de dessin.', 'Computed in {t} s — {p} s of it drawing.',
    'Berechnet in {t} s — davon {p} s Zeichnen.',
    'Calculado en {t} s — de ellos {p} s de dibujo.'
  ],
  rTimeMap: ['Calculé en {t} s — dont {p} s de dessin sur la Carte.', 'Computed in {t} s — {p} s of it drawing on the Map.',
    'Berechnet in {t} s — davon {p} s Zeichnen auf der Karte.', 'Calculado en {t} s — de ellos {p} s de dibujo en el Mapa.'
  ],
  rTimeCheck: ['Calculé en {t} s — dont {p} s pour joindre le lanceur.', 'Computed in {t} s — {p} s of it to reach the launcher.',
    'Berechnet in {t} s — davon {p} s, um den Starter zu erreichen.', 'Calculado en {t} s — de ellos {p} s para alcanzar el lanzador.'
  ],
  // sous 3 s, la durée seule (l'ergonome, 19 déc. 2026, lève le silence du 12 nov. : la rangée existe, le pilote compare ses essais)
  rTimeShort: ['Calculé en {t} s.', 'Computed in {t} s.', 'Berechnet in {t} s.', 'Calculado en {t} s.'],
  rTimeCopy: ['Copier le diagnostic', 'Copy the diagnostic', 'Diagnose kopieren', 'Copiar el diagnóstico'],
  rTimeCopied: ['Diagnostic du calcul copié.', 'Diagnostic of the computation copied.', 'Diagnose der Berechnung kopiert.',
    'Diagnóstico del cálculo copiado.'
  ]
};

/** Les durées du dernier calcul (ms) : joindre le lanceur (l'appui → la demande), le lanceur (demande → réponse), le dessin de la liste,
 *  celui de la Carte s'il est arrivé, le total. */
export function timingOf(T) {
  const ms = v => Number.isFinite(v) ? Math.max(0, Math.round(v)) : null;
  return {
    reach: ms(T.t1 - T.t0),
    launcher: ms(T.t2 - T.t1),
    draw: ms(T.t3 - T.t2),
    map: ms(T.t4 - T.t2),
    total: ms(Math.max(T.t3 || 0, T.t4 || 0) - T.t0)
  };
}

/** La plus grande part d'un calcul lent (3 s et plus) et sa phrase ; null sous SLOW_MS. */
export function slowPart(d) {
  if (!(d.total >= SLOW_MS)) return null;
  return [
    ['launcher', TX.rTimeLauncher],
    ['draw', TX.rTimeDraw],
    ['map', TX.rTimeMap],
    ['reach', TX.rTimeCheck]
  ].filter(([k]) => d[k] != null).sort((a, b) => d[b[0]] - d[a[0]])[0];
}

/** La ligne de « Copier le diagnostic ». */
export const diagText = (T, d) =>
  `SOG route ${T.act} ${T.dep} → ${T.arr} · ${T.at} · reach ${d.reach} ms · launcher ${d.launcher} ms · draw ${d.draw} ms · map ${d.map ?? '—'} ms · total ${d.total} ms`;
