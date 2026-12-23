// V3 fuel — la date du vol : une seule valeur, current_flight.planned_at (ISO UTC, null = maintenant), et son champ datetime-local à l'heure de
// l'appareil. Extrait de module.js (I65, 23 déc. 2026) ; pur : aucune lecture, aucune écriture, aucun accès au DOM.
//
// API : whenToIso(local), isoToWhen(iso), whenField(iso), syncPlanned(f) — voir chacune.

/** Heure de l'appareil du champ datetime-local (« 2026-10-24T14:30 ») → ISO UTC (« 2026-10-24T12:30:00Z ») ; null si
 *  vide ou illisible. */
export const whenToIso = local => {
  const t = Date.parse(local || '');
  return Number.isFinite(t) ? new Date(t).toISOString().slice(0, 19) + 'Z' : null;
};
/** ISO UTC → heure de l'appareil du champ datetime-local ; '' si absent ou illisible. */
export const isoToWhen = iso => {
  const t = Date.parse(iso || '');
  return Number.isFinite(t) ? new Date(t - new Date(t).getTimezoneOffset() * 60000).toISOString().slice(0, 16) : '';
};
/** Valeur du champ de la date du vol : planned_at à l'heure de l'appareil, ou l'heure présente quand le vol part maintenant
 *  (planned_at null) — jamais un champ vide, que le navigateur montre « jj/mm/aaaa » (bouton « Maintenant », 29/10/2026). */
export const whenField = iso => isoToWhen(iso ?? new Date().toISOString());
/** La date du vol n'a qu'une valeur : current_flight.planned_at (ISO UTC, null = maintenant) ; le champ de saisie en
 *  montre l'heure de l'appareil (isoToWhen). Un vol écrit avant planned_at (weather.when seul, l'ancienne copie) en reçoit
 *  un ; la copie est retirée (fuel ne l'écrit plus : une copie périmée tromperait ses lecteurs). */
export function syncPlanned(f) {
  f.planned_at = Number.isFinite(Date.parse(f.planned_at || '')) ? f.planned_at : whenToIso(f.weather?.when);
  if (f.weather && 'when' in f.weather) {
    const {
      when,
      ...rest
    } = f.weather;
    f.weather = rest;
  }
  return f;
}
