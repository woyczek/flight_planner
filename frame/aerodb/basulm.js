// aerodb — the seaplane water areas of BASULM (SOG-0846, lot 1): the cleaning of data/hydro/basulm.json, compiled by the launcher's job
// basulm/import (tools/regen/basulm.py) from the export the pilot downloaded. aerodb.js reads the file (it alone) and loads this script at the
// first file to clean. The file is an untrusted input (as all of data/): size bounded by aerodb.js before it gets here, at most 500 sites,
// KNOWN fields only (never a key the file adds), the status a key of the CLOSED table (any other: the site is dropped), finite and bounded
// numbers, texts without control characters nor < >, 120 signs. The words of a status belong to the screen (the Map's fiche, lot 2): never
// BASULM's label, which the compiled file does not carry.
(function() {
  'use strict';
  if (window.AeroDBBasulm) return;
  const BASULM = Object.freeze({
    MAX_SITES: 500,
    TEXT: 120,
    STATUS: Object.freeze(['HROO', 'HPOO', 'HOOO', 'HAOV', 'HCOF']) // the closed table of the ergonomist (8 Dec 2026)
  });
  const ownKey = (o, k) => o !== null && typeof o === 'object' && !Array.isArray(o) && Object.prototype.hasOwnProperty.call(o, k) ? o[k] :
    undefined;
  const boundedNum = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi ? v : null;
  const count = v => Number.isInteger(v) && v >= 0 && v <= 1e6 ? v : 0;
  const dateOf = v => typeof v === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(v) ? v : null;
  const text = (v, n = BASULM.TEXT) => typeof v === 'string' ?
    v.replace(/[؜​‎‏‪-‮⁠-⁤⁦-⁯￹-￻﻿]/g, '').replace(/[\u0000-\u001f\u007f-\u009f<>]/g, ' ').replace(/\s+/g, ' ')
    .trim().slice(0, n) : '';
  /** The compiled file, cleaned (the mention « © BASULM » and the address are the CATALOGUE's, entry `basulm` of catalogue.js, never the file's: the answer carries neither): { ok: true, readAt, exportDate, count, unknown, rejected, sites: [{ code, name, lat, lon, ele, status }] }
   *  or { ok: false, reason: 'invalid' }. A site whose status is out of the table, or whose name or position is missing or out of bounds, is dropped
   *  and counted (`rejected`). `ele`: metres (an integer) or null. `count` is the number of sites kept here, never the file's word. */
  function clean(doc) {
    if (ownKey(doc, 'schema') !== 'basulm-hydro' || ownKey(doc, 'version') !== 1 || !Array.isArray(ownKey(doc, 'sites'))) return {
      ok: false,
      reason: 'invalid'
    };
    const sites = [];
    let rejected = 0;
    for (const s of doc.sites.slice(0, BASULM.MAX_SITES)) {
      const name = text(ownKey(s, 'name')),
        code = text(ownKey(s, 'code'), 8).toUpperCase(),
        lat = boundedNum(ownKey(s, 'lat'), -90, 90),
        lon = boundedNum(ownKey(s, 'lon'), -180, 180),
        ele = boundedNum(ownKey(s, 'ele'), -500, 9000),
        status = ownKey(s, 'status');
      if (!name || lat === null || lon === null || !BASULM.STATUS.includes(status)) {
        rejected++;
        continue;
      }
      sites.push(Object.freeze({
        code: /^[A-Z0-9]{2,8}$/.test(code) ? code : '',
        name,
        lat: Math.round(lat * 1e7) / 1e7,
        lon: Math.round(lon * 1e7) / 1e7,
        ele: ele === null ? null : Math.round(ele),
        status
      }));
    }
    sites.sort((a, b) => a.name < b.name ? -1 : a.name > b.name ? 1 : a.code < b.code ? -1 : a.code > b.code ? 1 : 0);
    return Object.freeze({
      ok: true,
      readAt: dateOf(ownKey(doc, 'readAt')),
      exportDate: dateOf(ownKey(doc, 'exportDate')),
      count: sites.length,
      unknown: count(ownKey(doc, 'unknown')),
      rejected: rejected + Math.max(0, doc.sites.length - BASULM.MAX_SITES),
      sites: Object.freeze(sites)
    });
  }

  const MAX_BYTES = 262144; // 500 sites au plus en font moins de 100 ko ; au-delà, le fichier n'est pas lu
  const kept = new WeakMap(); // lecteur → { rev, clean } : data/hydro/basulm.json nettoyé, tant que la révision lue est la même
  const shipped = new Map(); // base du module : le fichier livré nettoyé (jamais un échec : la question suivante relit)
  /** Le fichier PUBLIÉ du dépôt des données, nettoyé : `{ ok: true, … }` ou `{ ok: false, reason: 'absent' | 'too-large' | 'invalid' }`. */
  async function published(ctx) {
    const r = await ctx.read('hydro/basulm.json', true);
    if (!r) return {
      ok: false,
      reason: 'absent'
    };
    if (ctx.sizeOf(r) > MAX_BYTES) return {
      ok: false,
      reason: 'too-large'
    };
    const key = r.rev || '';
    let hit = kept.get(ctx.read);
    if (!hit || hit.rev !== key || !key) kept.set(ctx.read, hit = {
      rev: key,
      clean: clean(ctx.valueOf(r))
    });
    return hit.clean;
  }
  /** Le fichier LIVRÉ avec l'application (`basulm_hydro.json` à côté d'aerodb.js, la liste compilée seule : l'utilisateur, 24 déc. 2026), lu par `AeroDBDelivered` et nettoyé comme le fichier publié ; null quand il n'y est pas, est trop gros ou invalide. `ctx.base` : l'adresse du module d'aerodb. */
  async function delivered(ctx) {
    const key = String(ctx?.base);
    if (shipped.has(key)) return shipped.get(key);
    const doc = await window.AeroDBDelivered?.read(ctx?.base, 'basulm_hydro.json', MAX_BYTES),
      c = doc ? clean(doc) : null;
    if (!c?.ok) return null;
    shipped.set(key, c);
    return c;
  }
  /** La réponse de aerodb.hydrosurfaces() (INTEGRATION d'aerodb) ; `ctx` : { read, sizeOf, valueOf, base } de l'instance d'aerodb. UNE règle : le fichier PUBLIÉ valide (ou pris par les voies fichier, publié ensuite) répond SEUL, `source: 'published'` ; sinon le fichier LIVRÉ, `source: 'delivered'` ; jamais de fusion ; ni l'un ni l'autre : la raison du fichier publié. */
  async function answer(ctx) {
    const pub = await published(ctx);
    if (pub.ok) return Object.freeze({
      ...pub,
      source: 'published'
    });
    const given = await delivered(ctx);
    return given ? Object.freeze({
      ...given,
      source: 'delivered'
    }) : pub;
  }
  window.AeroDBBasulm = {
    clean,
    answer,
    STATUS: BASULM.STATUS
  };
})();
