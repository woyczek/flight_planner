// aerodb — the files DELIVERED with the application: ONE way to read them (the user's words of 24 Dec 2026: his pelican sites, the BASULM water areas, the compiled list of the scooping zones; the ergonomist, 26 Dec 2026: one mechanism of « delivered », the one of the shipped list of aerodromes).
// A delivered file lives NEXT TO aerodb.js, by a name of this closed form (`<letters, digits, _>.json`, never a path), is read by the page like packs.json, answers only when the data repository has nothing valid (a file taken by the file ways goes first: the caller's rule),
// and is cleaned by the SAME cleaner as the published file: the author's file is data, never trusted by its own word. No host, no address from elsewhere, nothing written, no error text kept. Defines window.AeroDBDelivered = { read(base, name, max) }.
(function() {
  'use strict';
  if (window.AeroDBDelivered) return;
  const NAME = /^[a-z0-9_]{1,48}\.json$/;
  // LA LISTE FERMÉE des fichiers réellement livrés avec la suite (le relais, 29 déc. 2026, I145 : sans elle chaque question refaisait une requête, et le site publié répondait 404 à chaque fois) : vide aujourd'hui ; le jour où un fichier
  // entre à côté d'aerodb.js, sa ligne entre dans le MÊME commit (K3110 le vérifie dans les deux sens) ; un nom hors liste ne fait AUCUNE requête
  const FILES = ['basulm_hydro.json', 'pelicandromes_fr.json', 'scoop_ono.json'];
  /** `read(base, name, max)` : the document of the delivered file `name` (an object or an array), or null when the file is not there, is longer than `max` bytes, is not JSON or is not an object. `base` : the address of the module of aerodb (a text). Never throws, never keeps a failure (the next question reads again). */
  async function read(base, name, max) {
    if (typeof base !== 'string' || typeof name !== 'string' || !NAME.test(name) || !Number.isInteger(max) || max < 1 ||
      typeof fetch !== 'function' || !api.FILES.includes(name)) return null;
    let url;
    try {
      url = new URL(name, base).href;
    } catch {
      return null;
    }
    const text = await Promise.resolve().then(() => fetch(url, {
      cache: 'no-cache'
    })).then(r => r.ok ? r.text() : null).catch(() => null);
    if (typeof text !== 'string' || new TextEncoder().encode(text).length > max) return null;
    try {
      const doc = JSON.parse(text);
      return doc !== null && typeof doc === 'object' ? doc : null;
    } catch {
      return null;
    }
  }
  const api = {
    read,
    FILES
  };
  window.AeroDBDelivered = api;
})();
