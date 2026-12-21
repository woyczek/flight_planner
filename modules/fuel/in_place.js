// V3 fuel — le bloc d'AeroDB posé SUR PLACE sous une ligne (l'ergonome, 21 déc. 2026, voie 1 : aucun geste qui propose les données d'un pays, ni la mise
// à jour de la base, ne mène à un écran fermé à l'appareil) : UN mécanisme pour Carburant (zone_gap.js, une zone manquante) et la Carte
// (flight_charts.js, « Mettez la base à jour dans Données ») ; le bloc garde son élément d'un dessin à l'autre, donc le travail en cours.
// Aucun import (la Carte le charge sans les lectures de Données) ; aucun texte : AeroDBBaseAbsent.paint écrit le bloc.

/** Les blocs posés sur place, par corps d'écran : Map(clé → { el, anchor }) ; l'élément garde le travail en cours (AeroDB y écrit). */
const placed = new WeakMap();

/** Pose chaque bloc sous sa ligne (une ligne redessinée l'a perdu : il revient), le lien qui l'a ouvert caché. */
function place(body) {
  for (const {
      el,
      anchor
    }
    of placed.get(body)?.values() || []) {
    const g = anchor(body);
    if (!g) continue;
    // le geste séparé (« Ajouter {z} ») cède sa place au bloc ; un lien DANS une phrase (« … dans Données. ») reste : jamais une phrase à trou
    const link = g.querySelector('a[data-zonelink]');
    if (link && link.style.display !== 'none') link.style.display = 'none';
    if (g.nextElementSibling !== el) g.after(el);
  }
}

/** Le bloc d'AeroDB posé sur place sous une ligne et gardé là d'un dessin à l'autre (son travail intact) : `key` le nomme dans ce corps
 *  d'écran, `anchor(body)` rend la ligne (null : pas dessinée, le bloc attend). Rend { el, fresh } : `fresh` faux quand le bloc existait
 *  déjà (rien à redemander). Un seul mécanisme pour Carburant (une zone manquante) et la Carte (la base à mettre à jour). */
export function stayUnder(body, key, anchor) {
  let m = placed.get(body);
  if (!m) {
    placed.set(body, m = new Map());
    // la ligne est redessinée avec son écran : le bloc revient sous elle
    new MutationObserver(() => place(body)).observe(body, {
      childList: true,
      subtree: true
    });
  }
  const had = m.get(key);
  if (had) return place(body), {
    el: had.el,
    fresh: false
  };
  const el = Object.assign(document.createElement('div'), {
    className: 'f-card fu-zoneblock'
  });
  m.set(key, {
    el,
    anchor
  });
  return {
    el,
    fresh: true
  };
}
/** Le bloc de `key` n'a rien à montrer : retiré (un prochain geste le redemande). */
export function dropUnder(body, key) {
  placed.get(body)?.get(key)?.el.remove();
  placed.get(body)?.delete(key);
}
/** Peint la réponse de baseAbsent dans le bloc et le pose (voir stayUnder). */
export function paintUnder(body, el, r, ctx, tt, esc) {
  window.AeroDBBaseAbsent.paint(el, r, {
    tt,
    esc,
    api: ctx.aerodb.api || ctx.aerodb,
    launcher: ctx.launcher
  });
  place(body);
}
