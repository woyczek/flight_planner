// aerodb — les zones d'écopage de l'ordre d'opérations national feux de forêt (SOG-0849, lot 1) : le nettoyage et la lecture de la liste
// compilée AU POSTE par le travail scoop/import du lanceur (tools/regen/scoop.py) depuis le PDF que le pilote a déposé. La liste est
// PUBLIÉE au dépôt des données, data/scoop/ono.json (Q-0348 : « dans le dépôt de données, source citée : visible aussi au téléphone »),
// sans le nom ni l'empreinte du PDF ; le PDF reste au poste. Lue au dépôt d'abord, sinon le fichier du poste (scoop/zones, qui la relit
// telle quelle). aerodb.js charge ce script à la première demande de scoopZones(). Les deux fichiers sont une entrée non fiable : au plus
// 400 sites, champs CONNUS seulement (jamais une clé que le fichier ajoute), la zone dans une liste fermée, nombres finis et bornés,
// textes sans caractères de commande ni < >. Aucun axe : l'ordre n'en donne pas.
(function() {
  'use strict';
  if (window.AeroDBScoop) return;
  const SCOOP = Object.freeze({
    MAX_SITES: 400,
    MAX_UNREAD: 40,
    MAX_RANK: 10000,
    MAX_PAGE: 12,
    MAX_LINE: 1000,
    TEXT: 60,
    ZONES: Object.freeze(['NORD', 'OUEST', 'PARIS', 'EST', 'SUD-EST', 'SUD-OUEST', 'SUD']),
    SOURCE: Object.freeze({
      name: 'Ordre d’opérations national feux de forêt et d’espaces naturels',
      short: 'ONO FDF'
    })
  });
  const ownKey = (o, k) => o !== null && typeof o === 'object' && !Array.isArray(o) && Object.prototype.hasOwnProperty.call(o, k) ? o[k] :
    undefined;
  const boundedNum = (v, lo, hi) => typeof v === 'number' && Number.isFinite(v) && v >= lo && v <= hi ? v : null;
  const count = v => Number.isInteger(v) && v >= 0 && v <= 1e6 ? v : 0;
  const text = (v, n = SCOOP.TEXT) => typeof v === 'string' ?
    v.replace(/[؜​‎‏‪-‮⁠-⁤⁦-⁯￹-￻﻿]/g, '').replace(/[\u0000-\u001f\u007f-\u009f<>]/g, ' ').replace(/\s+/g, ' ')
    .trim().slice(0, n) : '';
  /** Le fichier compilé, nettoyé : { ok: true, edition, readAt, counts: { read, unavailable, other, unreadable, invalid, unsplit, duplicate, conflict }, rejected, source,
   *  unread: [{ rank, page, line, dept, deptName, why }] (`line` : le rang dans SA page, absent d'un fichier écrit avant : 0) (SOG-1031 : les lignes non lues NOMMÉES PAR LEUR PLACE dans l'annexe, jamais par un mot du PDF ; 40 au plus),
   *  sites: [{ zone, dept, listedDept, deptName, name, lat, lon, toTest }] } ou { ok: false, reason: 'invalid' }. Un site dont le nom, la zone ou la position manque ou sort des bornes est écarté
   *  et compté (`rejected`) ; `sites` ne compte que ce qui est gardé ici, jamais le mot du fichier. Aucun axe : « de préférence face au vent » est le mot de l'écran. */
  function clean(doc) {
    if (ownKey(doc, 'schema') !== 'scoop-ono' || ownKey(doc, 'version') !== 1 || !Array.isArray(ownKey(doc, 'sites'))) return {
      ok: false,
      reason: 'invalid'
    };
    const sites = [];
    let rejected = 0;
    for (const s of doc.sites.slice(0, SCOOP.MAX_SITES)) {
      const name = text(ownKey(s, 'name')),
        zone = ownKey(s, 'zone'),
        dept = text(ownKey(s, 'dept'), 3).toUpperCase(),
        listed = text(ownKey(s, 'listedDept'), 3).toUpperCase(),
        lat = boundedNum(ownKey(s, 'lat'), -25, 52),
        lon = boundedNum(ownKey(s, 'lon'), -65, 60);
      if (!name || !SCOOP.ZONES.includes(zone) || lat === null || lon === null) {
        rejected++;
        continue;
      }
      sites.push(Object.freeze({
        zone,
        dept: /^(\d{2,3}|2[AB])$/.test(dept) ? dept : '',
        listedDept: /^(\d{2,3}|2[AB])$/.test(listed) ? listed :
        '', // le code que la liste a écrit, quand il contredit le nom : un constat, jamais une correction
        deptName: text(ownKey(s, 'deptName'), 40),
        name,
        lat: Math.round(lat * 1e5) / 1e5,
        lon: Math.round(lon * 1e5) / 1e5,
        toTest: ownKey(s, 'toTest') === true
      }));
    }
    const unread = [];
    for (const u of (Array.isArray(ownKey(doc, 'unread')) ? doc.unread : []).slice(0, SCOOP.MAX_UNREAD)) {
      const rank = ownKey(u, 'rank'),
        page = ownKey(u, 'page'),
        line = ownKey(u, 'line'),
        why = ownKey(u, 'why'),
        dept = text(ownKey(u, 'dept'), 3).toUpperCase();
      if (!Number.isInteger(rank) || rank < 1 || rank > SCOOP.MAX_RANK || !Number.isInteger(page) || page < 1 || page > SCOOP.MAX_PAGE ||
        !['unreadable', 'invalid'].includes(why)) continue;
      unread.push(Object.freeze({
        rank,
        page,
        line: Number.isInteger(line) && line >= 1 && line <= SCOOP.MAX_LINE ? line :
        0, // 0 : un fichier écrit avant ce champ, ou une valeur hors bornes : l'écran dit alors la page et le département seulement
        dept: /^(\d{2,3}|2[AB])$/.test(dept) ? dept : '',
        deptName: text(ownKey(u, 'deptName'), 40),
        why
      }));
    }
    const year = ownKey(doc, 'edition'),
      day = ownKey(doc, 'readAt'),
      keys = ['read', 'unavailable', 'other', 'unreadable', 'invalid', 'unsplit', 'duplicate', 'conflict'];
    return Object.freeze({
      ok: true,
      edition: Number.isInteger(year) && year >= 2000 && year <= 2099 ? year : null,
      readAt: typeof day === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(day) ? day : null,
      counts: Object.freeze(Object.fromEntries(keys.map(k => [k, count(ownKey(doc, k))]))),
      rejected: rejected + Math.max(0, doc.sites.length - SCOOP.MAX_SITES),
      unread: Object.freeze(unread),
      source: SCOOP.SOURCE, // fixé ici, jamais le texte du fichier
      sites: Object.freeze(sites)
    });
  }
  const kept = new WeakMap(); // lanceur → la dernière lecture, gardée tant que la page ne demande pas une lecture neuve
  /** Les zones d'écopage lues au poste : `{ ok: true, … }` (voir clean) ou `{ ok: false, reason: 'no-launcher' | 'absent' | 'too-large' | 'invalid' }`. Lu par le travail scoop/zones du
   *  lanceur (lecture seule) : sans lanceur, rien n'est dit de plus. `o.fresh` relit (après un import). */
  async function atWorkstation(launcher, o) {
    if (typeof launcher?.job !== 'function' || !launcher.info?.() || launcher.info().lan) return {
      ok: false,
      reason: 'no-launcher'
    };
    if (kept.has(launcher) && o?.fresh !== true) return kept.get(launcher);
    const res = (await launcher.job('regen/job', {
      set: 'scoop',
      verb: 'zones',
      args: {}
    }).catch(() => null))?.result;
    if (res?.ok !== true) return {
      ok: false,
      reason: 'no-launcher'
    };
    const answer = !res.present ? {
      ok: false,
      reason: 'absent'
    } : res.tooLarge ? {
      ok: false,
      reason: 'too-large'
    } : res.invalid ? {
      ok: false,
      reason: 'invalid'
    } : clean(res.doc);
    if (answer.ok) kept.set(launcher, answer);
    else kept.delete(launcher); // une absence ou un refus se relit à la question suivante
    return answer;
  }
  const MAX_BYTES = 262144; // la même borne que scoop/zones
  /** La copie publiée au dépôt des données (`ctx` : { read, sizeOf, valueOf } d'aerodb), nettoyée comme le fichier du poste. */
  async function published(ctx) {
    const r = ctx ? await ctx.read('scoop/ono.json', true) : null;
    if (!r) return {
      ok: false,
      reason: 'absent'
    };
    return ctx.sizeOf(r) > MAX_BYTES ? {
      ok: false,
      reason: 'too-large'
    } : clean(ctx.valueOf(r));
  }
  const shipped = new Map(); // base du module : le fichier livré → le fichier nettoyé (jamais un échec : la question suivante relit)
  /** La liste LIVRÉE avec l'application (`scoop_ono.json` à côté d'aerodb.js : la liste compilée seule, sans le PDF d'origine ni son nom, ni son empreinte ; l'utilisateur, 24 déc. 2026), lue par la page comme packs.json, avec la MÊME borne et le
   *  MÊME nettoyage que la copie publiée ; null quand elle n'y est pas, est trop grosse ou invalide. `ctx.base` : l'adresse du module d'aerodb. */
  async function delivered(ctx) {
    const key = String(ctx?.base);
    if (shipped.has(key)) return shipped.get(key);
    const doc = await window.AeroDBDelivered?.read(ctx?.base, 'scoop_ono.json', MAX_BYTES),
      c = doc ? clean(doc) : null;
    if (!c?.ok) return null;
    shipped.set(key, c);
    return c;
  }
  const from = (a, origin) => Object.freeze({
    ...a,
    origin
  });
  /** Les zones, d'UNE seule source, jamais mêlées : la liste PUBLIÉE (le dépôt des données) quand elle est valide ; sinon le fichier DU POSTE (l'import du pilote, par le lanceur) ; sinon la liste LIVRÉE avec l'application ; `origin` le dit
   *  ('published' | 'workstation' | 'delivered'). Aucune des trois : la raison du fichier publié s'il est là et refusé, sinon celle du poste ('no-launcher' : rien de publié et aucun lanceur à qui demander). */
  async function zones(launcher, o, ctx) {
    const shared = await published(ctx);
    if (shared.ok) return from(shared, 'published');
    const own = await atWorkstation(launcher, o);
    if (own.ok) return from(own, 'workstation');
    const given = await delivered(ctx);
    if (given) return from(given, 'delivered');
    return shared.reason === 'absent' ? own : shared;
  }
  window.AeroDBScoop = {
    clean,
    zones,
    ZONES: SCOOP.ZONES
  };
})();
