// aerodb — pélicandromes (SOG-0521) : le nettoyage et le choix des sites de data/pelicandromes/<pays>.json, publié par le travail
// pelican/import (SOG-0083). aerodb.js lit le fichier (lui seul) et charge ce script au premier fichier à nettoyer. Le fichier est une
// entrée non fiable (comme tout data/) : taille bornée par aerodb.js avant d'arriver ici, au plus 500 sites, champs CONNUS seulement
// (jamais une clé que le fichier ajoute), nombres finis et bornés, textes sans caractères de commande ni < >, 200 signes.
(function() {
  'use strict';
  if (window.AeroDBPelican) return;
  const PELICAN = Object.freeze({
    MAX_SITES: 500,
    TEXT: 200,
    NEAR_NM: 100,
    NEAR_MAX_NM: 5000,
    LIMIT: 100
  });
  const ownKey = (o, k) => o !== null && typeof o === 'object' && !Array.isArray(o) && Object.prototype.hasOwnProperty.call(o, k) ? o[k] :
    undefined;
  const boundedNum = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi ? v : null;
  const pelicanText = (v, n = PELICAN.TEXT) => typeof v === 'string' ?
    v.replace(/[؜​‎‏‪-‮⁠-⁤⁦-⁯￹-￻﻿]/g, '').replace(/[\u0000-\u001f\u007f-\u009f<>]/g, ' ').replace(/\s+/g, ' ')
    .trim().slice(0, n) : '';
  /** Le fichier compilé nettoyé : { ok: true, country, datum, note, total, sites: [{ name, icao, category, lat, lon, cap, status, country }] } ou
   *  { ok: false, reason: 'invalid' }. Un site dont le nom manque, ou dont la position manque ou sort des bornes, est écarté et compté (`rejected`). */
  function clean(doc, country) {
    if (ownKey(doc, 'schema') !== 'pelicandromes' || ownKey(doc, 'version') !== 1 || !Array.isArray(ownKey(doc, 'sites'))) return {
      ok: false,
      reason: 'invalid'
    };
    const file = pelicanText(ownKey(doc, 'country'), 2).toLowerCase();
    if (file && file !== country) return {
      ok: false,
      reason: 'invalid'
    };
    const sites = [];
    let rejected = 0;
    for (const s of doc.sites.slice(0, PELICAN.MAX_SITES)) {
      const name = pelicanText(ownKey(s, 'name')),
        lat = boundedNum(ownKey(s, 'lat'), -90, 90),
        lon = boundedNum(ownKey(s, 'lon'), -180, 180),
        icao = pelicanText(ownKey(s, 'icao'), 16).toUpperCase();
      if (!name || lat === null || lon === null) {
        rejected++;
        continue;
      }
      sites.push(Object.freeze({
        name,
        icao: /^[A-Z0-9]{2,4}$/.test(icao) ? icao : '',
        category: pelicanText(ownKey(s, 'category'), 60),
        lat: Math.round(lat * 1e7) / 1e7,
        lon: Math.round(lon * 1e7) / 1e7,
        cap: Number.isInteger(ownKey(s, 'cap')) && ownKey(s, 'cap') >= 0 && ownKey(s, 'cap') <= 359 ? ownKey(s, 'cap') : null,
        status: pelicanText(ownKey(s, 'status'), 60),
        country
      }));
    }
    sites.sort((a, b) => a.name < b.name ? -1 : a.name > b.name ? 1 : a.icao < b.icao ? -1 : a.icao > b.icao ? 1 : 0);
    return Object.freeze({
      ok: true,
      country,
      datum: 'WGS84',
      note: pelicanText(ownKey(doc, 'note'), 400),
      total: sites.length,
      rejected: rejected + Math.max(0, doc.sites.length - PELICAN.MAX_SITES),
      sites: Object.freeze(sites)
    });
  }
  /** Les sites d'un fichier nettoyé, filtrés autour d'une position : { lat, lon, radius_nm?, limit? } — les plus proches d'abord, `distanceNm` posé ;
   *  sans `near`, tous (au plus `limit`) par ordre de nom. Rend { ok: false, reason: 'near' } si la position n'est pas un couple de nombres bornés. */
  function select(clean, near, limit, distNm) {
    const cap = Number.isInteger(limit) && limit >= 1 ? Math.min(limit, PELICAN.MAX_SITES) : PELICAN.LIMIT;
    const out = (list, extra = {}) => Object.freeze({
      ok: true,
      country: clean.country,
      datum: clean.datum,
      note: clean.note,
      total: clean.total,
      rejected: clean.rejected,
      count: list.length,
      ...extra,
      sites: Object.freeze(list)
    });
    if (near === undefined || near === null) return out(clean.sites.slice(0, cap));
    const lat = boundedNum(ownKey(near, 'lat'), -90, 90),
      lon = boundedNum(ownKey(near, 'lon'), -180, 180),
      r = ownKey(near, 'radius_nm') === undefined ? PELICAN.NEAR_NM : boundedNum(ownKey(near, 'radius_nm'), 0, PELICAN.NEAR_MAX_NM);
    if (lat === null || lon === null || r === null) return {
      ok: false,
      reason: 'near'
    };
    const dist = s => distNm([lat, lon], [s.lat, s.lon]); // la distance de la page, écrite UNE fois (K375)
    const list = clean.sites.map(s => Object.freeze({
        ...s,
        distanceNm: Math.round(dist(s) * 10) / 10
      })).filter(s => s.distanceNm <= r)
      .sort((a, b) => a.distanceNm - b.distanceNm || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    return out(list.slice(0, cap), {
      radiusNm: r
    });
  }

  const MAX_BYTES = 262144; // le fichier plus gros n'est pas lu
  const kept = new WeakMap(); // lecteur → { pays → { rev, clean } } : le fichier nettoyé, tant que la révision lue est la même
  const shipped = new Map(); // adresse du fichier livré → le fichier nettoyé (jamais un échec : la question suivante relit)
  /** Le fichier LIVRÉ avec l'application (`pelicandromes_<pays>.json` à côté d'aerodb.js : une source de l'auteur, en lecture seule, aucun hôte, aucune adresse d'ailleurs), lu par la page comme packs.json, avec les MÊMES bornes que le
   *  fichier publié ; null quand il n'y est pas, est trop gros ou invalide. `ctx.base` : l'adresse du module d'aerodb. */
  async function delivered(ctx, country) {
    if (typeof ctx.base !== 'string' || typeof fetch !== 'function') return null;
    const url = new URL(`pelicandromes_${country}.json`, ctx.base).href;
    if (shipped.has(url)) return shipped.get(url);
    const text = await Promise.resolve().then(() => fetch(url, {
      cache: 'no-cache'
    })).then(r => r.ok ? r.text() : null).catch(() => null);
    if (typeof text !== 'string' || new TextEncoder().encode(text).length > MAX_BYTES) return null;
    let doc;
    try {
      doc = JSON.parse(text);
    } catch {
      return null;
    }
    const c = clean(doc, country);
    if (!c.ok) return null;
    shipped.set(url, c);
    return c;
  }
  /** La réponse de aerodb.pelicandromes(q) (SPEC et INTEGRATION d'aerodb) ; `ctx` : { read, sizeOf, valueOf, distNm, base } de l'instance d'aerodb. UNE règle (l'ergonome, 24 déc. 2026) : le fichier PUBLIÉ du pays (le lecteur du cadre,
   *  le dépôt des données) quand il est valide répond SEUL, en entier (`source: 'published'`) ; sinon (absent, trop gros, invalide) le fichier LIVRÉ avec l'application répond (`source: 'delivered'`) ; jamais de fusion site par site ;
   *  ni l'un ni l'autre : la raison du fichier publié (`too-large`, `invalid`) ou `absent`. */
  async function answer(ctx, q) {
    const country = typeof ownKey(q, 'country') === 'string' ? ownKey(q, 'country') : ownKey(q, 'country') === undefined ? 'fr' : '';
    if (!/^[a-z]{2}$/.test(country)) return {
      ok: false,
      reason: 'country'
    };
    const r = await ctx.read(`pelicandromes/${country}.json`, true);
    let file = null,
      why = 'absent';
    if (r && ctx.sizeOf(r) > MAX_BYTES) why = 'too-large';
    else if (r) {
      const mine = kept.get(ctx.read) || kept.set(ctx.read, new Map()).get(ctx.read),
        key = r.rev || '';
      let hit = mine.get(country);
      if (!hit || hit.rev !== key || !key) {
        hit = {
          rev: key,
          clean: clean(ctx.valueOf(r), country)
        };
        mine.set(country, hit);
      }
      if (hit.clean.ok) file = hit.clean;
      else why = hit.clean.reason;
    }
    const source = file ? 'published' : 'delivered';
    file ||= await delivered(ctx, country);
    if (!file) return {
      ok: false,
      reason: why
    };
    const out = select(file, ownKey(q, 'near'), ownKey(q, 'limit'), ctx.distNm);
    return out.ok ? Object.freeze({
      ...out,
      source
    }) : out;
  }
  window.AeroDBPelican = {
    clean,
    select,
    answer
  };
})();
