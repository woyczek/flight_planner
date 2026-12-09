/* aerodb — l'original d'une page à superposer (SOG-0843 lot 4, SPEC § 5 septies) : les octets du PDF servis par la route
   /__setup/chart-original du lanceur de CE poste, pour pdf.js (getDocument({ data })). aerodb.js le charge à la première demande
   et lui donne le lanceur (présent, appairé), la borne de l'index des `overlay` de chartPages (chart_pages.js) et sa lecture
   réseau. Les octets ne vivent qu'en mémoire, le temps de l'appel : ni cache du service worker, ni IndexedDB. Définit
   window.AeroDBChartOriginal. */
(() => {
  'use strict';
  if (window.AeroDBChartOriginal) return;
  const SHA = /^[0-9a-f]{64}$/,
    // les codes fermés de la route (tools/aero_charts.py ORIGINAL_CODES) ; « refusé » (403, les gardes) devient « refused »
    ROUTE = ['bad-sha', 'bad-page', 'unknown', 'not-calibrated', 'not-on-disk', 'linked', 'too-large', 'not-pdf', 'hash-mismatch',
      'busy'
    ],
    MAX_PAGE = 2000,
    MAX_ERROR = 4096,
    no = error => ({
      ok: false,
      error
    }),
    hex = buf => Array.from(new Uint8Array(buf), b => b.toString(16).padStart(2, '0')).join('');

  /** Le refus de la route lu borné (un petit JSON { error }) : un code de la liste fermée, sinon « refused » (403) ou
   *  « unavailable ». Le corps est lu par morceaux et la lecture s'arrête à MAX_ERROR octets : un corps plus long est refusé
   *  sans être lu en entier. */
  async function refusal(res) {
    let code = '';
    try {
      const reader = res.body.getReader(),
        out = new Uint8Array(MAX_ERROR);
      let n = 0;
      for (;;) {
        const {
          done,
          value
        } = await reader.read();
        if (done) break;
        if (n + value.length > MAX_ERROR) {
          reader.cancel().catch(() => {});
          throw new Error('too long');
        }
        out.set(value, n);
        n += value.length;
      }
      const body = JSON.parse(new TextDecoder().decode(out.subarray(0, n)));
      code = body && typeof body.error === 'string' ? body.error : '';
    } catch {
      code = '';
    }
    return no(ROUTE.includes(code) ? code : res.status === 403 ? 'refused' : 'unavailable');
  }

  /** Les octets de l'original de la page (sha256, page) : { ok: true, bytes: ArrayBuffer } | { ok: false, error }.
   *  `env` = { here (un lanceur sur ce poste), lan (appairé), bound(sha256, page) → la taille de l'original dans l'index, 0 hors
   *  de l'index, get(adresse, options) → Response }. Hors de l'index : refusé SANS requête. Plus d'octets que la borne : la
   *  lecture s'arrête là (too-large). Les octets reçus sont hachés (SHA-256) et comparés à la clé : le tampon haché est le
   *  tampon rendu. `o.signal` arrête la requête et la lecture (aborted). */
  async function get(sha256, page, o, env) {
    if (typeof sha256 !== 'string' || !SHA.test(sha256)) return no('bad-sha');
    if (!Number.isInteger(page) || page < 1 || page > MAX_PAGE) return no('bad-page');
    if (!env?.here) return no('no-launcher');
    if (env.lan) return no('paired');
    const max = env.bound(sha256, page),
      signal = o?.signal;
    if (!Number.isInteger(max) || max < 1) return no('unknown');
    if (signal?.aborted) return no('aborted');
    let res;
    try {
      res = await env.get(`__setup/chart-original?sha256=${sha256}&page=${page}`, {
        method: 'GET',
        cache: 'no-store',
        credentials: 'same-origin',
        signal,
        headers: {
          'X-SOG-Setup': '1'
        }
      });
    } catch {
      return no(signal?.aborted ? 'aborted' : 'unavailable');
    }
    if (res.status !== 200) return refusal(res);
    const said = Number(res.headers.get('Content-Length'));
    if (Number.isFinite(said) && said > max || !res.body) {
      res.body?.cancel().catch(() => {});
      return no(res.body ? 'too-large' : 'unavailable');
    }
    const out = new Uint8Array(max);
    let n = 0;
    try {
      const reader = res.body.getReader();
      for (;;) {
        const {
          done,
          value
        } = await reader.read();
        if (done) break;
        if (n + value.length > max) {
          reader.cancel().catch(() => {});
          return no('too-large');
        }
        out.set(value, n);
        n += value.length;
      }
    } catch {
      return no(signal?.aborted ? 'aborted' : 'unavailable');
    }
    const bytes = out.buffer.slice(0, n);
    if (hex(await crypto.subtle.digest('SHA-256', bytes)) !== sha256) return no('hash-mismatch');
    return {
      ok: true,
      bytes
    };
  }

  window.AeroDBChartOriginal = {
    ROUTE,
    get
  };
})();
