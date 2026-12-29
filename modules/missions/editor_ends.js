// V3 missions — les bouts de l'itinéraire de l'atelier : la position qu'un lieu porte, et ce que disent les lignes du Départ et de l'Arrivée.
// Sorti de editor_view.js le 29/12 (cas I65 : son plafond ne monte jamais), déplacement seul. Calcul pur, rien n'est écrit.

/** Une position valide d'un lieu des Lieux (champs en texte : un champ vide n'est pas 0) : { lat, lon } ou null. */
export function edPos(r) {
  const ok = v => v !== '' && v !== null && v !== undefined && Number.isFinite(+v),
    lat = +r?.lat,
    lon = +r?.lon;
  return r && ok(r.lat) && ok(r.lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? {
    lat,
    lon
  } : null;
}
