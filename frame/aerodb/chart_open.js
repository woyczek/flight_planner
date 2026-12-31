/* aerodb — ouvrir une carte par le lanceur de CE poste (SOG-0903, côté page de la route POST /__setup/chart-cache/prepare de tools/chart_cache.py). AeroDB.openChart (aerodb.js) y mène ; ce
   fichier est chargé AVEC la lecture des cartes (chartsJob), pour que l'onglet soit ouvert DANS LE CLIC (sinon le navigateur le refuse) : `start` le décide tout de suite (un lanceur ici, non appairé,
   une adresse https, une fenêtre accordée ; sinon null et le lien d'origine fait son travail) puis `open` mène l'onglet. Ici : l'onglet n'est jamais vide
   (la phrase d'attente et le titre sont ceux de l'appelant, `o.wait`, `o.title`), puis il mène à la COPIE que le lanceur garde (le lien local qu'il rend, relu ici : /__cache/<hôte>/<chemin>.pdf)
   ou, sur n'importe quel refus, une erreur ou 12 s sans réponse, à l'adresse d'origine — sans un mot : la page garde le lien qu'elle connaissait. Le lanceur, lui, continue de chercher la carte
   quand la page a cessé d'attendre : le prochain clic la trouve gardée. Définit window.AeroDBChartOpen. */
(() => {
  'use strict';
  if (window.AeroDBChartOpen) return;
  const HERE = document.currentScript?.src || location.href,
    // What the launcher says of a chart it did not keep: ONE word of a closed list (tools/chart_keep.py KEPT_WORDS), never a text; 'reading' = kept and being read; a word out of the list is nothing
    KEPT = ['reading', 'no-room', 'no-place', 'no-copy', 'no-folder', 'exists', 'no-disk', 'not-pdf', 'too-large', 'list-unreadable',
      'io'
    ],
    WAIT_MS = 12000,
    LOCAL =
    /^\/__cache\/[a-z0-9.-]{1,80}\/[A-Za-z0-9._~%/-]{1,260}\.pdf$/, // la forme du lien local (tools/chart_cache.py link) : rien d'autre n'est suivi
    MAX_ANSWER = 4096;

  /** La phrase d'attente dans l'onglet vide : du TEXTE (jamais du HTML), le titre de l'onglet. Un onglet qu'on ne peut pas écrire (fermé, autre origine) est laissé tel quel. */
  function waiting(w, o) {
    try {
      const wait = typeof o?.wait === 'string' ? o.wait.slice(0, 200) : '',
        title = typeof o?.title === 'string' ? o.title.slice(0, 200) : wait;
      w.opener = null;
      w.document.title = title;
      const p = w.document.createElement('p');
      p.textContent = wait;
      p.style.cssText = 'font:16px system-ui,sans-serif;margin:2em;color:#444';
      w.document.body.append(p);
    } catch {}
  }

  /** Mener l'onglet à une adresse (un onglet fermé par le pilote n'est pas rouvert). La navigation part DE L'ONGLET, par un lien `rel=noreferrer` : un `location.replace` lancé par la page qui
   *  ouvre prend la politique de cette page, et l'éditeur recevrait l'adresse du lanceur (mesuré par Sécurisation, 14 déc. 2026 : un `<meta name=referrer>` dans l'onglet n'y change rien). */
  function go(w, url) {
    try {
      if (w.closed) return;
      const a = w.document.createElement('a');
      a.href = url;
      a.rel = 'noreferrer';
      w.document.body.append(a);
      a.click();
    } catch {}
  }

  /** Demander au lanceur de garder la carte : { link: le lien local, kept: 'reading' (son calage est en cours) | le mot fermé de ce qui l'a empêchée d'être gardée (KEPT) | null }, ou null (refus, erreur,
   *  réponse hors forme, ou plus de WAIT_MS). */
  async function prepare(url, env, ms) {
    const ctl = new AbortController(),
      timer = setTimeout(() => ctl.abort(), ms),
      // The click copies and reads the chart: a question of the charts already in flight (`pages`, `local`) holds the answer from BEFORE it, without the chart, and the page never asks again. It is forgotten when the click is sent
      // and again when the launcher answers (chart_flight.js `flight.note`: a request that is not a read forgets what is in flight).
      forget = () => window.AeroDBChartFlight?.flight.note({
        args: {
          action: 'prepare'
        }
      });
    try {
      forget();
      const res = await env.get('__setup/chart-cache/prepare', {
        method: 'POST',
        cache: 'no-store',
        credentials: 'same-origin',
        signal: ctl.signal,
        headers: {
          'X-SOG-Setup': '1',
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          url
        })
      });
      forget();
      if (res.status !== 200) return null;
      const text = await res.text(),
        a = text.length <= MAX_ANSWER ? JSON.parse(text) : null,
        link = a && a.ok === true && typeof a.link === 'string' ? a.link : '';
      // jamais « .. » ni « // », écrits ou encodés : le lien reste sous /__cache/
      if (!LOCAL.test(link) || /\.\.|\/\/|%2e|%2f|%5c|%25/i.test(link)) return null;
      return {
        link,
        kept: KEPT.includes(a.kept) ? a.kept : null
      };
    } catch {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  /** Ouvrir la carte dans l'onglet `w` (ouvert par l'appelant, dans le clic) : { ok: true, via: 'launcher', kept? } | { ok: true, via: 'remote' } ; `url` : l'adresse d'origine (https).
   *  `env` = { here, lan, root (l'adresse du lanceur), get(adresse, options) → Response } ; `o.ms` : l'attente (12 s par défaut ; les essais la réduisent). */
  async function open(w, url, o, env) {
    waiting(w, o);
    const got = env?.here && !env.lan ? await prepare(url, env, Number.isFinite(o?.ms) && o.ms > 0 ? o.ms : WAIT_MS) : null;
    if (got) {
      go(w, new URL(got.link.slice(1), env.root).href);
      return {
        ok: true,
        via: 'launcher',
        ...(got.kept ? {
          kept: got.kept
        } : {})
      };
    }
    go(w, url);
    return {
      ok: true,
      via: 'remote'
    };
  }

  /** Le lanceur de CE poste, non appairé, et une adresse https : sinon rien n'est fait (le lien d'origine fait son travail). */
  const usable = (url, launcher) => {
    const info = typeof launcher?.job === 'function' ? launcher.info?.() : null;
    return !!info && !info.lan && typeof url === 'string' && /^https:\/\//.test(url);
  };
  /** Ce que `open` et `keep` demandent à la page : le lanceur est ici, l'adresse du lanceur, la requête. */
  const environment = () => {
    const root = new URL('../../', HERE).href;
    return {
      here: true,
      lan: false,
      root,
      get: (u, x) => fetch(new URL(u, root), x)
    };
  };

  /** Dans le clic : { ok, via } (une promesse) ou null (rien fait : pas de lanceur ici, appareil appairé, adresse qui n'est pas https, fenêtre refusée). `launcher` : celui d'AeroDB (job, info). */
  function start(url, o, launcher) {
    if (!usable(url, launcher)) return null;
    const w = window.open('', '_blank');
    return w ? open(w, url, o, environment()) : null;
  }

  /** Garder la carte SANS l'ouvrir (SOG-0999, la reprise d'office d'un original absent : « Superposer ») : le même `prepare` que `open` (mêmes gardes, la réponse relue), aucun onglet, aucune navigation ;
   *  { ok: true, kept? } (KEPT : le mot fermé que le lanceur dit) ou null (rien fait, un refus, une erreur, une réponse hors forme, ou plus de WAIT_MS ; `o.ms` : l'attente). Jamais d'exception. */
  async function keep(url, o, launcher) {
    if (!usable(url, launcher)) return null;
    const got = await prepare(url, environment(), Number.isFinite(o?.ms) && o.ms > 0 ? o.ms : WAIT_MS);
    return got ? {
      ok: true,
      ...(got.kept ? {
        kept: got.kept
      } : {})
    } : null;
  }

  window.AeroDBChartOpen = {
    open,
    start,
    keep
  };
})();
