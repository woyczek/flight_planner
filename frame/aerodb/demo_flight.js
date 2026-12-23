// V3 aerodb — le vol d'exemple livré avec la suite (demo_flight.json, à côté de demo_sheets.json) : Toulouse-Blagnac → Bordeaux-Mérignac sur la fiche d'exemple du C172, sans immatriculation, sans niveau ni dégagement.
// Lu par `aerodb.demoFlight()` pour le geste « Voir la démo » du premier démarrage (Frame), qui en fait le vol en cours de l'appareil ; Carburant calcule le profil et le devis sur l'appareil.
// Fichier livré, lu comme une entrée non fiable : 4 Ko, schéma fermé, une seule route de 2 à 20 points, une fiche d'exemple que le registre rend. Rien n'est écrit ici.
(() => {
  'use strict';
  if (window.AeroDBDemoFlight) return;
  const HERE = document.currentScript?.src || location.href; // l'adresse de ce fichier : celle du vol d'exemple s'en déduit
  const FILE = 'demo_flight.json',
    MAX = 4096,
    ICAO = /^[A-Z]{4}$/,
    SHEET = /^[A-Z][A-Z0-9]{1,3}-EXEMPLE$/,
    TYPE = /^[A-Z][A-Z0-9]{1,3}$/;
  const keys = (o, list) => !!o && typeof o === 'object' && !Array.isArray(o) && Object.keys(o).length === list.length && list.every(k =>
    Object.hasOwn(o, k));
  const text = (v, max) => typeof v === 'string' && v.length > 0 && v.length <= max && !/[\u0000-\u001f\u007f-\u009f]/.test(v);
  const num = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi;
  /** Le vol d'exemple lu, ramené à sa forme fermée : { aircraft: { sheetId, type }, route: { text, dep, arr, points: [{ id, lat, lon }], distanceNm, trackDeg }, example: true } ; null si une clé manque,
   *  est de trop ou est mal formée. `schema` n'en fait pas partie : le geste qui l'écrit pose le sien. */
  const cleaned = d => {
    if (!keys(d, ['schema', 'example', 'aircraft', 'route']) || d.schema !== 1 || d.example !== true) return null;
    const a = d.aircraft,
      r = d.route;
    if (!keys(a, ['sheetId', 'type']) || !SHEET.test(a.sheetId) || !TYPE.test(a.type)) return null;
    if (!keys(r, ['text', 'dep', 'arr', 'points', 'distanceNm', 'trackDeg']) || !text(r.text, 200) || !ICAO.test(r.dep) || !ICAO.test(r
        .arr) || !Array.isArray(r.points) || r.points.length < 2 || r.points.length > 20) return null;
    if (!r.points.every(p => keys(p, ['id', 'lat', 'lon']) && ICAO.test(p.id) && num(p.lat, -90, 90) && num(p.lon, -180, 180)) || r
      .points[0].id !== r.dep || r.points[r.points.length - 1].id !== r.arr) return null;
    if (!num(r.distanceNm, 1, 20000) || !num(r.trackDeg, 0, 360)) return null;
    return {
      aircraft: {
        sheetId: a.sheetId,
        type: a.type
      },
      route: {
        text: r.text,
        dep: r.dep,
        arr: r.arr,
        points: r.points.map(p => ({
          id: p.id,
          lat: p.lat,
          lon: p.lon
        })),
        distanceNm: r.distanceNm,
        trackDeg: r.trackDeg
      },
      example: true
    };
  };
  window.AeroDBDemoFlight = {
    cleaned,
    /** `{ ok: true, flight }` ou `{ ok: false, reason: 'absent' | 'invalid' | 'no-sheet' }` ; `sheets` : le registre des fiches (`aircraft().sheets`, `get(id, { example: true })` : la fiche d'exemple livrée, même cachée par la fiche du pilote) : la fiche nommée doit y être, marquée exemple, du même type. Jamais d'exception. */
    async read({
      sheets,
      url = new URL(FILE, HERE).href,
      fetcher = fetch
    } = {}) {
      try {
        const r = await fetcher(url),
          t = r?.ok ? await r.text() : '';
        if (!t || t.length > MAX) return {
          ok: false,
          reason: 'absent'
        };
        const flight = cleaned(JSON.parse(t));
        if (!flight) return {
          ok: false,
          reason: 'invalid'
        };
        const s = await sheets?.get?.(flight.aircraft.sheetId, {
          example: true
        });
        return s && s.example === true && s.icao === flight.aircraft.type ? {
          ok: true,
          flight
        } : {
          ok: false,
          reason: 'no-sheet'
        };
      } catch {
        return {
          ok: false,
          reason: 'invalid'
        };
      }
    }
  };
})();
