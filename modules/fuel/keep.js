// V3 fuel — la page gardée (SOG-0874, frame/INTEGRATION.md § 6.3 ; l'ergonome, 09/12 : une page suspendue ne fait RIEN, le retour relit
// le vol COURANT et le met en place sans redessiner). module.js garde son état S ; suspendre le met de côté (S = null) : tout ce qui
// attendait (une lecture, un minuteur, un écouteur du cadre) se voit « parti » (gone) et n'écrit rien dans la page cachée ; reprendre le
// remet, puis refait ce que la suspension a coupé et ce qui a changé entre-temps — rien d'autre (un retour sans changement ne touche à rien).
// Ce fichier ne lit que ses arguments ; aucune écriture de données.
//
// API (appelée par module.js) :
//   quiet(s) : arrête ce que la page lance d'elle-même hors du cadre — écouteurs de window (événements de la Carte, du cadre), minuteurs
//     d'attente (route, largeur, météo), intervalle de la recherche de route ; partagé avec unmount().
//   suspend(s, A) → s : ce qui était en cours est noté (s.cut), puis arrêté (quiet, le regroupement d'ouverture, la recherche « Auto ») ;
//   resume(s, ctx, o, A) : une adresse qui porte une demande (#fuel?focus=direct, ?mission=…, ?view=sheets : tout sauf `with`, le volet)
//     démonte et remonte la page dans sa section, comme avant ; sinon les écouteurs remis, puis ce qui a été coupé ou a changé (o.changed :
//     chemins des avis retenus par le cadre, remis AVANT resume — la page dormait encore, ils ont été ignorés) refait, chacun à sa place.
//   A : les fonctions de module.js qu'il appelle, [resolveRoute, wxFetch, refresh, autoStop, sendDraw, unmount, mount] ; s.onFlight et s.onAeroAc : ses
//     écouteurs du vol courant et des aéronefs d'aerodb (rejoués).

/** Les écouteurs de window posés au montage (événement, clé de la fonction dans S). */
const WIN = [
  ['maps-route-alt-show', 'onAltPick'],
  ['maps-altn-pick', 'onAltnPick'],
  ['maps-route-alts-drawn', 'onAltsDrawn'],
  ['frame-airline', 'onCoThemes'],
  ['frame-titled', 'srTitle']
];

/** Arrête ce que la page lance d'elle-même (voir l'en-tête). */
export function quiet(s) {
  for (const [ev, k] of WIN)
    if (s[k]) window.removeEventListener(ev, s[k]);
  clearInterval(s.rbusyTimer);
  for (const k of ['routeTimer', 'roTimer', 'wxTimer', 'wxAutoTimer']) clearTimeout(s[k]);
  s.wxAutoTimer = null;
}

/** La page quittée (voir l'en-tête) : ce qui était en cours noté, puis arrêté. */
export function suspend(s, [, , , autoStop]) {
  s.cut = {
    route: !!s.routeSeq && s.routeDone !== s.routeSeq, // une lecture de la route pas finie (routeReading)
    wx: !!(s.wxBusy || s.wxAutoTimer), // une lecture de la météo en cours ou prévue
    redraw: !!(s.batch?.open || s.autoLv) // le regroupement d'ouverture pas fermé, une recherche « Auto » coupée
  };
  s.aeroMissed = [];
  s.natMissed = false; // les routes NAT relues pendant l'absence (on('nat')) : la ligne redessinée au retour
  s.radMissed = false; // la prise du RAD changée pendant l'absence (on('rad')) : son état relu au retour
  s.liveStop?.(); // l'abonnement aux relevés du simulateur : rendu (une page suspendue ne reçoit rien), repris au retour
  s.liveStop = null;
  quiet(s);
  s.batch?.stop();
  autoStop();
  return s;
}

/** Le retour sur la page (voir l'en-tête). */
export function resume(s, ctx, o, [resolveRoute, wxFetch, refresh, , sendDraw, unmount, mount]) {
  if (Object.keys(o?.query || {}).some(k => k !== 'with')) { // une demande de l'adresse : le montage la lit, comme avant
    const el = s.el;
    unmount();
    return mount(el, ctx);
  }
  for (const [ev, k] of WIN)
    if (s[k]) window.addEventListener(ev, s[k]);
  s.liveStop = ctx.live?.watch?.(s.onFix);
  s.srTitle?.(); // le titre suit l'en-tête du cadre (changé pendant l'absence)
  const cut = s.cut || {},
    missed = s.aeroMissed || [],
    changed = Array.isArray(o?.changed) ? o.changed : [];
  s.cut = null;
  s.aeroMissed = null;
  sendDraw(); // l'état de la couche de données (le vol retenu ou parti), gardé pendant l'absence (s.fdStatus)
  for (const e of missed) s.P?.onChange?.(e); // les cartes et procédures changées dans aerodb pendant l'absence
  if (missed.length) s.onBase?.(); // la base relue pendant l'absence : ce qui n'avait pas pu être vérifié
  if (missed.some(e => e?.aircraft)) s.onAeroAc?.(missed.find(e => e?.aircraft));
  if (s.natMissed) s.onNat?.(); // les routes NAT relues pendant l'absence : la seule ligne NAT
  s.natMissed = false;
  if (s.radMissed) s.onRad?.(); // la prise du RAD changée pendant l'absence : son état relu, la ligne du RAD
  s.radMissed = false;
  // le vol courant écrit ailleurs (la Carte, un autre appareil)
  if (changed.some(p => /^pilot\/[^/]+\/current_flight\.json$/.test(p))) s.onFlight?.();
  if (cut.route) resolveRoute(true, 0);
  else if (cut.wx) wxFetch(false);
  if (cut.redraw) refresh();
}
