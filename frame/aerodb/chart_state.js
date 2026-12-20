/* aerodb — l'état des cartes d'un terrain (SOG-0855, les mots de l'utilisateur du 9 déc. 2026) et le résumé de ses approches publiées. aerodb.js le charge à la première demande et lui donne ses
   propres appels (`api`), le travail du lanceur de CE poste (`job`, voir chart_pages.js). Définit window.AeroDBChartState. Rien n'est écrit ; la réponse vit le temps de l'appel.

   `chartState(api, job, icao)` : { verdict: 'none' | 'some' | 'unknown', why: [motif fermé] }.
     * `some` : au moins une carte du terrain est connue de CE poste (une carte sur le disque, une page lue, une VAC) : carte IFR comprise, sans VAC.
     * `none` : le terrain n'a AUCUNE carte, et SEULEMENT si les quatre conditions sont réunies (sinon `unknown`, jamais un « aucune carte » deviné) :
         1. la zone est la France (LF…) : le Royaume-Uni (EG…) reste `unknown` tant qu'aucun signal de l'AIP de NATS ne dit que sa liste est complète ;
         2. la liste publiée de l'eAIP est lue COMPLÈTE sur ce poste (base/charts { action: 'published' } : le menu, la page AD 2 de chaque terrain, les PDF demandés ; cycle non périmé)
            et le terrain n'y est pas (une altisurface, un LF12345) ;
         3. l'atlas VAC est présent sur ce poste (`vac` > 0), lu en entier (`complete`), cycle non périmé ;
         4. le terrain n'a rien : pas de carte sur le disque, aucune page lue, pas de VAC.
     Un menu incomplet ne donne JAMAIS `none`. Les motifs de `unknown` : 'zone', 'launcher' (pas de lanceur, appairé, occupé, réponse refusée), 'menu' (liste publiée absente, incomplète ou périmée),
     'listed' (le terrain est dans la liste publiée mais n'a rien sur ce poste), 'atlas' (atlas absent, incomplet ou périmé). */
(() => {
  'use strict';
  if (window.AeroDBChartState) return;
  const CYCLE = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/,
    CODE = /^[A-Z0-9]{4,5}$/,
    MAX_PUBLISHED = 5000,
    plain = o => Object.prototype.toString.call(o) === '[object Object]';

  /** La réponse de { action: 'published' } revalidée : { state: 'ok', cycle, outdated, complete, aerodromes: Set } | { state: 'unreadable' | … } ; un champ hors de sa forme refuse la réponse. */
  function acceptPublished(res) {
    const CP = window.AeroDBChartPages;
    if (!plain(res)) return CP.accept(res, '');
    if (res.ok === false) return {
      state: res.reason === 'busy' ? 'busy' : 'unreadable'
    };
    const keys = ['ok', 'cycle', 'outdated', 'complete', 'aerodromes'],
      a = res.aerodromes;
    if (res.ok !== true || Object.keys(res).length !== keys.length || !keys.every(k => Object.prototype.hasOwnProperty.call(res, k)) || !(
        res.cycle === null || typeof res.cycle === 'string' && CYCLE.test(res.cycle)) ||
      typeof res.outdated !== 'boolean' || typeof res.complete !== 'boolean' || !Array.isArray(a) || a.length > MAX_PUBLISHED || a.some(
        x => typeof x !== 'string' || !/^[A-Z]{4}$/.test(x)) ||
      res.complete && (!a.length || res.cycle === null)) return {
      state: 'refused',
      reason: 'bad-shape'
    };
    return {
      state: 'ok',
      cycle: res.cycle,
      outdated: res.outdated,
      complete: res.complete,
      aerodromes: new Set(a)
    };
  }

  /** La liste publiée de l'eAIP lue sur ce poste (base/charts { action: 'published' }, lecture seule, sur le disque) : l'état revalidé ; un lanceur occupé est redemandé comme pour read(). */
  async function published(job, o = {}) {
    if (typeof job === 'string') return {
      state: job
    };
    const tries = Number.isInteger(o.tries) && o.tries >= 1 && o.tries <= 8 ? o.tries : 4,
      wait = typeof o.wait === 'function' ? o.wait : ms => new Promise(r => setTimeout(r, ms));
    for (let i = 0; i < tries; i++) {
      let res;
      try {
        res = await job({
          set: 'base',
          verb: 'charts',
          args: {
            action: 'published'
          }
        });
      } catch {
        return {
          state: 'unavailable'
        };
      }
      const a = acceptPublished(res);
      if (a.state !== 'busy') return a;
      if (i < tries - 1) await wait(250 * 2 ** i);
    }
    return {
      state: 'busy'
    };
  }

  /** Le verdict à partir de ce que le poste sait (pur, sans lecture) : `zone` ('FR' | 'UK' | ''), `pub` (published()), `local` (chartsLocal()), `pages` (chartPages()), `vac` (l'adresse d'une VAC connue ou null). */
  function decide(k, zone, pub, local, pages, vac) {
    const known = (local.state === 'ok' && local.aerodromes[k] !== undefined) || (pages.state === 'ok' && pages.pages.length > 0) || !!
      vac;
    if (known) return {
      verdict: 'some',
      why: []
    };
    const unknown = why => ({
      verdict: 'unknown',
      why
    });
    if (zone !== 'FR') return unknown(['zone']);
    if (local.state !== 'ok' || !['ok', 'absent'].includes(pages.state) || pub.state === 'busy' || ['no-launcher', 'paired',
        'unavailable', 'refused', 'busy'
      ].includes(pub.state)) return unknown(['launcher']);
    if (pub.state !== 'ok' || !pub.complete || pub.outdated) return unknown(['menu']);
    if (pub.aerodromes.has(k)) return unknown(['listed']);
    if (!(local.vac > 0) || !local.complete || local.outdated) return unknown(['atlas']);
    return {
      verdict: 'none',
      why: []
    };
  }

  /** L'état des cartes d'un terrain : voir l'en-tête. `api` : les appels d'aerodb (chartsLocal, chartPages, chartUrl) ; `job` : le travail du lanceur de CE poste (ou 'no-launcher' / 'paired'). Ne lève jamais. */
  async function chartState(api, job, icao) {
    const k = typeof icao === 'string' ? icao.trim().toUpperCase() : '',
      none = {
        verdict: 'unknown',
        why: ['zone']
      };
    if (!CODE.test(k)) return none;
    const zone = /^LF[A-Z0-9]{2,3}$/.test(k) ? 'FR' : /^EG[A-Z]{2}$/.test(k) ? 'UK' : '';
    try {
      const [pub, local, pages, vac] = await Promise.all([zone === 'FR' ? published(job) : {
        state: 'ok',
        cycle: null,
        outdated: true,
        complete: false,
        aerodromes: new Set()
      }, api.chartsLocal(), api.chartPages(k), api.chartUrl({
        icao: k,
        kind: 'VAC'
      }).catch(() => null)]);
      return decide(k, zone, pub, local, pages, vac);
    } catch {
      return {
        verdict: 'unknown',
        why: ['launcher']
      };
    }
  }

  /** Les approches PUBLIÉES d'un terrain, d'un coup (SOG-0248) : `{ coded, chartOnly, published, none, sia }` : `coded` approches lues (par nom et piste, transitions comptées une fois, celles en doute comprises), `chartOnly` cartes sans fiche (chartOnly() ; `o.chartOnly` : la liste déjà lue par l'appelant, sans nouvelle question), `published` : l'AIP en
   *  publie au moins une, `none` : l'AIP n'en publie AUCUNE (jamais vrai hors SIA, dont les cartes ne sont pas listées : `sia` faux). « Aucune approche » ne se dit que quand `none` est vrai ; sinon la liste des approches codées PLUS les lignes « carte seulement dans l'AIP » de chartOnly(). */
  async function approachSummary(api, icao, o = {}) {
    const k = String(icao || '').trim().toUpperCase();
    if (!/^[A-Z0-9]{4}$/.test(k)) return {
      coded: 0,
      chartOnly: 0,
      published: false,
      none: false,
      sia: false
    };
    await api.sources().catch(() => null);
    // `o.chartOnly` : la liste que l'appelant vient de lire (aerodb.chartOnly) : la question des cartes n'est posée qu'UNE fois par affichage ; une valeur qui n'est pas une liste d'objets est ignorée (on redemande)
    const known = Array.isArray(o?.chartOnly) && o.chartOnly.every(x => x && typeof x === 'object') ? o.chartOnly : null,
      sia = !!window.AeroCatalogue?.siaRegionOf?.(k),
      [only, procs] = await Promise.all([known ?? api.chartOnly(k).catch(() => []), api.procedures(k, {
        doubt: true
      }).catch(() => [])]),
      coded = new Set(procs.filter(p => p.kind === 'APP').map(p => `${String(p.name || '').toUpperCase()}|${(p.runways || []).join('/')}`)).size;
    return {
      coded,
      chartOnly: only.length,
      published: coded + only.length > 0,
      none: sia && coded + only.length === 0,
      sia
    };
  }

  window.AeroDBChartState = {
    acceptPublished,
    published,
    decide,
    chartState,
    approachSummary
  };
})();
