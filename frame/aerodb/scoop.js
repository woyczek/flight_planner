// aerodb — les zones d'écopage de l'ordre d'opérations national feux de forêt (SOG-0849, lot 1) : le nettoyage de data/local/scoop/ono.json, compilé AU POSTE par le travail
// scoop/import du lanceur (tools/regen/scoop.py) depuis le PDF que le pilote a déposé, jamais publié. aerodb.js charge ce script à la première demande de scoopZones(). Le fichier est une
// entrée non fiable (le lanceur le relit tel quel, scoop/zones, sans le juger) : au plus 400 sites, champs CONNUS seulement (jamais une clé que le fichier ajoute), la zone dans une
// liste fermée, nombres finis et bornés, textes sans caractères de commande ni < >. Aucun axe : l'ordre n'en donne pas (les deux arrêtés de préfecture maritime, plus tard, en images).
(function() {
  'use strict';
  if (window.AeroDBScoop) return;
  const SCOOP = Object.freeze({
    MAX_SITES: 400,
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
    const year = ownKey(doc, 'edition'),
      day = ownKey(doc, 'readAt'),
      keys = ['read', 'unavailable', 'other', 'unreadable', 'invalid', 'unsplit', 'duplicate', 'conflict'];
    return Object.freeze({
      ok: true,
      edition: Number.isInteger(year) && year >= 2000 && year <= 2099 ? year : null,
      readAt: typeof day === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(day) ? day : null,
      counts: Object.freeze(Object.fromEntries(keys.map(k => [k, count(ownKey(doc, k))]))),
      rejected: rejected + Math.max(0, doc.sites.length - SCOOP.MAX_SITES),
      source: SCOOP.SOURCE, // fixé ici, jamais le texte du fichier
      sites: Object.freeze(sites)
    });
  }
  const kept = new WeakMap(); // lanceur → la dernière lecture, gardée tant que la page ne demande pas une lecture neuve
  /** Les zones d'écopage lues au poste : `{ ok: true, … }` (voir clean) ou `{ ok: false, reason: 'no-launcher' | 'absent' | 'too-large' | 'invalid' }`. Lu par le travail scoop/zones du
   *  lanceur (lecture seule) : sans lanceur, rien n'est dit de plus. `o.fresh` relit (après un import). */
  async function zones(launcher, o) {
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
  window.AeroDBScoop = {
    clean,
    zones,
    ZONES: SCOOP.ZONES
  };
})();
