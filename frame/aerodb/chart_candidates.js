// AeroDB — les tracés que le lecteur a trouvés sur UNE page de VAC et que personne n'a relus, pour la page « Planches » de CE poste seulement (base/charts { action: 'candidates' },
// tools/aero_traces.py). Ni la Carte ni un autre module ne les demande : un tracé relu, lui, passe par vacTraces().
(() => {
  const SHA = /^[0-9a-f]{64}$/,
    MAX_TRACES = 256,
    MAX_SEGMENTS = 512,
    MAX_VERTICES = 20000,
    FAR = 1e5,
    plain = v => !!v && typeof v === 'object' && !Array.isArray(v),
    keys = (v, names) => plain(v) && Object.keys(v).length === names.length && names.every(k => Object.prototype.hasOwnProperty.call(v,
      k)),
    point = p => Array.isArray(p) && p.length === 2 && p.every(n => Number.isFinite(n) && Math.abs(n) <= FAR);

  /** La réponse du lanceur revalidée : { state: 'ok', traces: [{ id, state: 'unreviewed', kind: 'other', segments, arrows: [] }] } (points de la page, en points PDF) | { state: 'none' }
   *  (gardés, aucun) | { state: 'not-computed' } (pas gardés pour cette carte) | { state: 'busy' | 'unavailable' | 'refused' }. */
  function accept(res) {
    const bad = {
      state: 'refused',
      reason: 'bad-shape'
    };
    if (!plain(res)) return {
      state: 'unavailable'
    };
    if (res.ok === false) return {
      state: res.reason === 'busy' || res.busy === true ? 'busy' : 'unavailable'
    };
    if (!keys(res, ['ok', 'state', 'traces']) || res.ok !== true || !['ok', 'none', 'not-computed'].includes(res.state) || !Array.isArray(
        res.traces) || res.traces.length > MAX_TRACES || (res
        .state === 'ok') !== res.traces.length > 0) return bad;
    let n = 0;
    for (const t of res.traces) {
      if (!keys(t, ['id', 'segments']) || typeof t.id !== 'string' || !t.id || t.id.length > 96 || !Array.isArray(t.segments) || !t
        .segments.length || t.segments.length > MAX_SEGMENTS) return bad;
      for (const s of t.segments)
        if (!Array.isArray(s) || s.length < 2 || (n += s.length) > MAX_VERTICES || !s.every(point)) return bad;
    }
    return res.state === 'ok' ? {
      state: 'ok',
      traces: res.traces.map(t => ({
        id: t.id,
        state: 'unreviewed',
        kind: 'other',
        segments: t.segments,
        arrows: []
      }))
    } : {
      state: res.state
    };
  }

  /** `job` : le travail base/charts de ce poste (ou 'no-launcher', 'paired'). Rien n'est gardé. Tout état NON LU porte la réponse du lanceur (`answer`, job.answer) : le cadre en dit la cause (ctx.launcher.state). */
  async function read(job, sha256, page) {
    if (typeof job === 'string') return {
      state: job
    };
    if (typeof sha256 !== 'string' || !SHA.test(sha256) || !Number.isInteger(page) || page < 1 || page > 2000) return {
      state: 'refused',
      reason: 'bad-args'
    };
    try {
      const res = accept(await job({
        set: 'base',
        verb: 'charts',
        args: {
          action: 'candidates',
          sha256,
          page
        }
      }));
      return ['ok', 'none', 'not-computed'].includes(res.state) || job.answer === undefined ? res : {
        ...res,
        answer: job.answer
      };
    } catch {
      return {
        state: 'unavailable'
      };
    }
  }

  window.AeroDBChartCandidates = {
    read
  };
})();
