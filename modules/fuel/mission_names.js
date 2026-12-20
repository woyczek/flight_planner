// V3 fuel — les noms et les verrous des points imposés par la mission (SOG-0193 L3, SOG-0618), sortis de module.js au plafond de taille
// (I65, la règle du 20/12 : un bloc nommé, déplacé sans changement). Des fonctions pures : la route du vol lue (une entrée non fiable),
// bornée ici ; keepLocks, qui touche le champ du texte, reste dans module.js.
//
// API : placeName, missionNames, namesOf, locksOf, markLocks.

import * as RT from '../../frame/lib/route_text.js';

/** SOG-0618 : le nom d'un lieu de la mission (origine, destination), nettoyé et borné ; '' sans nom. */
export const placeName = p => String(p?.name ?? '').replace(/[\u0000-\u001f\u007f]/g, '').trim().slice(0, 60);
/** SOG-0618 : les noms des lieux de la mission, par mot de coordonnées de la route ({ « 4500N00100E » → « Lac … » }) : les bouts sans
 *  code (ends : [[mot, lieu]]) et les points de la route — déjà réduits par applyMission à ceux que la partie visible cite (MS.pilotView) :
 *  jamais le nom d'un lieu caché ; le premier nom d'un mot gardé, 60 mots au plus. */
export function missionNames(points, ends) {
  const out = {},
    add = (w, name) => {
      if (w && name && !Object.hasOwn(out, w) && Object.keys(out).length < 60) out[w] = name;
    };
  for (const [w, p] of ends) add(w, placeName(p));
  for (const p of points) add(RT.icaoCoord(p.lat, p.lon), placeName(p));
  return out;
}
/** SOG-0618 : les noms du vol, bornés (la route est relue de pilot/, écrite par la Carte aussi : une entrée non fiable) — un mot de
 *  coordonnées à la minute, un nom de 60 signes au plus, sans caractère de contrôle ; 60 au plus. */
export function namesOf(r) {
  const N = r?.names && typeof r.names === 'object' && !Array.isArray(r.names) ? r.names : {};
  return Object.fromEntries(Object.entries(N).slice(0, 60).filter(([w, n]) => /^\d{4}[NS]\d{5}[EW]$/.test(w) && typeof n === 'string')
    .map(([w, n]) => [w, placeName({
      name: n
    })]).filter(([, n]) => n));
}
/** Les verrous du vol, bornés (la route est relue de pilot/, écrite par la Carte aussi). */
export function locksOf(r) {
  return (Array.isArray(r?.locks) ? r.locks : []).slice(0, 60).filter(l => l && /^\d{4}[NS]\d{5}[EW]$/.test(String(l.id || '')));
}
/** route.points avec lock: 'mission' (et l'identifiant de la mission) sur les points imposés, retiré des autres ; et (SOG-0618) le nom
 *  du lieu de la mission (`place`) sur un point dont le mot est dans route.names, retiré des autres. */
export function markLocks(r, points) {
  const by = new Map(locksOf(r).map(l => [l.id, l])),
    names = namesOf(r);
  return (points || []).map(p => {
    if (!p || typeof p !== 'object') return p;
    const k = String(p.id || '').toUpperCase(),
      l = by.get(k),
      {
        lock,
        mission,
        place,
        ...rest
      } = p,
      base = Object.hasOwn(names, k) ? {
        ...rest,
        place: names[k]
      } : rest;
    return l ? {
      ...base,
      lock: 'mission',
      mission: String(l.mid || '').slice(0, 40)
    } : base;
  });
}
