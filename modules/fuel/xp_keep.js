// V3 fuel — SOG-0375 : une position lue dans X-Plane n'est jamais écrite avec le vol
// Le dossier X-Plane de l'utilisateur peut porter des données Navigraph ou Jeppesen (SOG-0153 : lues sur le poste, en mémoire, jamais
// écrites ni exportées). Le vol écrit dans le dépôt du groupe garde le NOM d'un tel point (`local: 'xplane'`, sans latitude ni longitude) ;
// sa position reste dans la mémoire de cette page. Décision de l'utilisateur (Q-0061, 16/11). Le classeur FRA d'EUROCONTROL n'est pas visé.
// Extrait de module.js (I65, 23 déc. 2026), sans changement ; l'état est celui de la page (deux tables en mémoire), aucune écriture de données.
//
// API : xpNoteProcs(procs), xpBase(base), xpNoteAnswer(res), xpStrip(f), xpRestore(f) — voir chacune.
/** Les positions qu'aerodb a rendues `local: true, source: 'xplane'`, et celles des procédures lues dans X-Plane ou Little Navmap sur ce
 *  poste : clés « ID|lat|lon », en mémoire de la page (20 000 au plus). */
const XP_SEEN = new Set();
/** ID → { lat, lon } : la position d'un point d'X-Plane retirée à l'écriture, remise au vol relu sur ce poste (mémoire de la page). */
const XP_KEPT = new Map();
/** La clé d'une position : identifiant en majuscules, latitude et longitude telles quelles. */
const xpKey = (id, lat, lon) => `${String(id ?? '').trim().toUpperCase()}|${+lat}|${+lon}`;
/** Une réponse d'aerodb lue dans le dossier X-Plane du poste. */
const fromXp = x => !!x && x.local === true && x.source === 'xplane';
/** Note une position venue d'X-Plane (nombres finis seulement). */
function xpNote(id, lat, lon) {
  if (id && Number.isFinite(+lat) && Number.isFinite(+lon) && XP_SEEN.size < 20000) XP_SEEN.add(xpKey(id, lat, lon));
}
/** Les points d'une procédure lue sur ce poste (repli X-Plane, Little Navmap) : leurs positions notées. */
export function xpNoteProcs(procs) {
  for (const rec of Object.values(procs || {}))
    if (rec && typeof rec === 'object' && (rec.local === true || rec.status === 'xplane' || rec.status === 'lnm' || rec.lnm === true))
      for (const q of Array.isArray(rec.points) ? rec.points.slice(0, 400) : []) xpNote(q?.id, q?.lat, q?.lon);
}
/** aerodb tel que Carburant le lit pour placer un point : coords et coordsAll notent ce qui vient d'X-Plane ; le reste est celui d'aerodb. */
const XP_BASES = new WeakMap();

export function xpBase(base) {
  if (!base || typeof base !== 'object') return base;
  if (XP_BASES.has(base)) return XP_BASES.get(base);
  const w = Object.create(base);
  if (typeof base.coords === 'function') w.coords = async (id, o) => {
    const c = await base.coords(id, o);
    for (const x of c ? [c, ...(Array.isArray(c.homonyms) ? c.homonyms : [])] : [])
      if (fromXp(x)) xpNote(id, x.lat, x.lon);
    return c;
  };
  if (typeof base.coordsAll === 'function') w.coordsAll = async (id, o) => {
    const all = await base.coordsAll(id, o);
    for (const x of Array.isArray(all) ? all : [])
      if (fromXp(x)) xpNote(id, x.item?.lat, x.item?.lon);
    return all;
  };
  XP_BASES.set(base, w);
  return w;
}
/** SOG-0397 (Q-0079, repli X-Plane du moteur de route) : la réponse d'un calcul marque `local: 'xplane'` (chaîne, vocabulaire fermé) chaque
 *  point dont la POSITION vient du X-Plane du poste — alternatives[].points, sections.taken.points, primary.legs[].start / .end ; ces
 *  positions sont notées AVANT toute écriture, telles quelles et arrondies comme RE.normalize les garde (cinq décimales), pour que xpStrip
 *  les retire du vol écrit. Une réponse est une entrée non sûre : 600 points au plus par liste, nombres finis seulement (xpNote). */
export function xpNoteAnswer(res) {
  const r5 = v => Math.round(+v * 1e5) / 1e5,
    list = x => Array.isArray(x) ? x.slice(0, 600) : [],
    note = p => {
      if (!p || typeof p !== 'object' || p.local !== 'xplane') return;
      xpNote(p.id, p.lat, p.lon);
      xpNote(p.id, r5(p.lat), r5(p.lon));
    };
  for (const a of list(res?.alternatives).slice(0, 8)) list(a?.points).forEach(note);
  for (const l of list(res?.levels).slice(0, 12)) list(l?.points).forEach(note); // SOG-0545 : les points de route/levels
  list(res?.sections?.taken?.points).forEach(note);
  for (const l of list(res?.primary?.legs)) {
    note(l?.start);
    note(l?.end);
  }
}
/** Un point du vol placé à une position venue d'X-Plane. */
const isXpPoint = p => !!p?.id && Number.isFinite(+p.lat) && Number.isFinite(+p.lon) && XP_SEEN.has(xpKey(p.id, p.lat, p.lon));
/** Le vol tel qu'il s'écrit : chaque point placé d'après X-Plane sans latitude ni longitude, marqué `local: 'xplane'` (sa position gardée
 *  dans XP_KEPT) ; le vol lui-même n'est pas modifié. Sans tel point : le vol tel quel. */
export function xpStrip(f) {
  const pts = f?.route?.points;
  if (!Array.isArray(pts) || !XP_SEEN.size || !pts.some(isXpPoint)) return f;
  return {
    ...f,
    route: {
      ...f.route,
      points: pts.map(p => {
        if (!isXpPoint(p)) return p;
        const {
          lat,
          lon,
          ...rest
        } = p;
        XP_KEPT.set(String(p.id).toUpperCase(), {
          lat: +lat,
          lon: +lon
        });
        return {
          ...rest,
          local: 'xplane'
        };
      })
    }
  };
}
/** Un vol relu (dépôt, autre écrivain) : chaque point `local: 'xplane'` sans position reprend celle gardée sur ce poste ; un nouvel objet
 *  (l'enregistrement lu n'est jamais modifié). Sans position gardée (autre appareil, page rouverte), le point reste un nom : la relecture
 *  de la route le replace (aerodb). */
export function xpRestore(f) {
  const pts = f?.route?.points;
  if (!Array.isArray(pts) || !XP_KEPT.size || !pts.some(p => p?.local === 'xplane' && !Number.isFinite(+p.lat))) return f;
  return {
    ...f,
    route: {
      ...f.route,
      points: pts.map(p => {
        const k = p?.local === 'xplane' && !Number.isFinite(+p.lat) ? XP_KEPT.get(String(p.id ?? '').toUpperCase()) : null;
        return k ? {
          ...p,
          lat: k.lat,
          lon: k.lon
        } : p;
      })
    }
  };
}
