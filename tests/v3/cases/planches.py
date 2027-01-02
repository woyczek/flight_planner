"""Area L - Maintenance › Cartes, the « Planches » page (#data?view=planches): the queue of published charts to check, the chart laid on the
map, the verdicts, and « Ajuster la planche » (mock-up modules/data/maquette/cartes_v2_*, validated on 14 Dec 2026).

The launcher side is not delivered yet (AeroDB, lots A and B1): every answer here is a STUB of the data contract (modules/data/SPEC.md,
« Planches »), with invented data only (LFXA to LFXD) and a PDF made by the case.

Rules covered
  * L1400 the queue: five chips with their counts, the type, the search, the airfields of the current flight first, one line per chart,
    the folded « n pages sans grille », « Suivante à vérifier » under « À vérifier » only; two panes at 1280, the queue then the chart in a
    narrow window.
  * L1401 the verdicts: « Calage bon » writes the key of the chart and moves to the next one, the note « Annuler » takes it back; a page
    without calibration is calibrated by hand or set aside; a gesture that judges is off, its cause written, while the chart is not shown;
    a reissued chart shows its new page, the page before on demand.
  * L1402 « Ajuster la planche »: the chart moves and the map stays (mouse drag, wheel, round handle, fine steps of 0.1°), « Enregistrer ce
    calage » sends the four corners, « Annuler » puts the chart back.
  * L1403 never a mute state: no reader on this computer, no chart read, an unreadable chart, a verdict refused; today's launcher, which
    serves neither the queue (said) nor the verdicts (the gestures off, their cause written).
  * L1404 the tracks: nothing is drawn without the common painter and it is said; with it, the reviewed ones and the reader's candidates follow
    the chart; « Refuser ce tracé » and its « Annuler ».
"""
import base64
import json
import math
import os
import re
import urllib.parse

from lib import SHOTS, STUB_STYLE, case

SHA = {k: (ch * 64) for k, ch in (('vac', 'a'), ('rnav', 'b'), ('ils', 'c'), ('vacb', 'd'), ('sid', 'e'), ('star', 'f'), ('park', '1'), ('old', '2'), ('reis', '3'))}
SHA['aside'] = '3' * 64  # a page set aside, delivered (cases L1406 to L1409)
SHA['print'] = '4' * 64  # a chart whose delivered verdict is not applied: the automatic calibration of the tester differs
BOX = [20, 40, 400, 560]
AIRFIELDS = [{'icao': 'LFXA', 'name': 'Les Aubes-sur-Mer', 'lat': 48.00, 'lon': -3.00}, {'icao': 'LFXB', 'name': 'Val-Brumeux', 'lat': 47.40, 'lon': -1.20},
             {'icao': 'LFXC', 'name': 'Mont-Pelé', 'lat': 45.90, 'lon': 2.10}, {'icao': 'LFXD', 'name': 'Saint-Ambre', 'lat': 44.60, 'lon': 4.40}]
FLIGHT = {'schema': 1, 'by': 'fuel', 'route': {'dep': 'LFXB', 'arr': 'LFXA', 'points': []}}


def _wrap(stream):
    """A one-page PDF (420 x 595 points) around a drawing stream, in base 64."""
    objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 420 595] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
            f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    out, offsets = '%PDF-1.4\n', []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f'{i} 0 obj\n{body}\nendobj\n'
    xref = len(out)
    out += f'xref\n0 {len(objs) + 1}\n0000000000 65535 f \n' + ''.join(f'{o:010d} 00000 n \n' for o in offsets)
    out += f'trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'
    return base64.b64encode(out.encode('latin-1')).decode()


def pdf(title, extra=''):
    """A one-page PDF (420 x 595 points) drawn like a chart: a frame, a runway, a circuit and a title."""
    return _wrap(f'1 1 0.97 rg 0 0 420 595 re f 0 0 0 RG 1.5 w {BOX[0]} {BOX[1]} {BOX[2] - BOX[0]} {BOX[3] - BOX[1]} re S '
                 f'6 w 130 290 m 290 320 l S 1 w [6 4] 0 d 130 290 m 90 250 110 210 160 220 c 300 245 l 340 260 340 310 290 320 c S [] 0 d '
                 f'0 0 0 rg BT /F1 16 Tf 34 534 Td ({title}) Tj /F1 10 Tf 0 -16 Td (CARTE INVENTEE {extra}) Tj ET')


def corners(icao, turn=0.0, scale=250000):
    """The four corners of the box laid at the airfield, north up (turned by `turn` degrees), in the order (x0,y0) (x1,y0) (x1,y1) (x0,y1)."""
    a = next(x for x in AIRFIELDS if x['icao'] == icao)
    w = (BOX[2] - BOX[0]) * scale * .0254 / 72 / 2
    h = (BOX[3] - BOX[1]) * scale * .0254 / 72 / 2
    out = []
    for x, y in ((-w, -h), (w, -h), (w, h), (-w, h)):
        t = math.radians(turn)
        e, n = x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t)
        out.append([a['lon'] + e / (111320 * math.cos(math.radians(a['lat']))), a['lat'] + n / 111320])
    return out


def card(sha, icao, kind, status, method=None, name=None, runway=None, **more):
    c = {'sha256': SHA[sha], 'page': 1, 'icao': icao, 'kind': kind, 'status': status, 'method': method, 'box': BOX, 'bytes': 2000,
         'georef': None if status in ('uncalibrated', 'nogrid') else {'frame': 'bl', 'box': BOX, 'corners': corners(icao)}}
    if name:
        c['name'] = name
    if runway:
        c['runway'] = runway
    c.update(more)
    return c


def cards():
    out = [card('vac', 'LFXA', 'VAC', 'pending', 'grid', controlled=True, residualPt=1.3, dated='2026-07-09'),
           card('rnav', 'LFXA', 'IAC', 'pending', 'grid', name='Approche RNAV RWY 09', runway='09', controlled=False),
           card('ils', 'LFXB', 'IAC', 'pending', 'publisher', name='Approche ILS RWY 27', runway='27'),
           card('vacb', 'LFXB', 'VAC', 'pending', 'grid', controlled=True, residualPt=0.8),
           card('sid', 'LFXC', 'SID', 'pending', 'publisher', name='Départ PELE 2B · RWY 14', runway='14'),
           card('star', 'LFXD', 'STAR', 'uncalibrated', name='Arrivée MOUET 3C', cause='no-auto'),
           card('reis', 'LFXA', 'SID', 'reissued', 'grid', name='Départ AUBE 5A · RWY 09', runway='09', previous={'sha256': SHA['old'], 'page': 1, 'bytes': 2000, 'georef': {'frame': 'bl', 'box': BOX, 'corners': corners('LFXA')}}),
           card('old', 'LFXD', 'VAC', 'verified', 'manual', verdictAt='2026-12-14T09:00:00Z')]
    for n in (2, 3):
        c = card('park', 'LFXC', 'VAC', 'nogrid')
        c['page'] = n
        out.append(c)
    return out


def _stub(cfg):
    """Init script: gives the aerodb service the four calls of the contract (chartQueue, chartOriginal, chartVerdict, chartVerdictUndo) and the runway and VFR
    points of the base, before any module mounts; window.__pl keeps the writes and can be changed by a case."""
    return """(() => { const cfg = %s; window.__pl = cfg; cfg.writes = []; cfg.undos = []; cfg.hist = {}; let ab;
  const bytes = b => Uint8Array.from(atob(b), c => c.charCodeAt(0)).buffer;
  const key = c => c.sha256 + ':' + c.page + ':' + c.icao + (c.drawing ? ':' + c.drawing : '');
  const patch = A => {
    const today = sessionStorage.getItem('pl-today');
    if (cfg.noReader || today === 'queue') { A.chartQueue = undefined; return A }
    A.chartsLocal = async () => cfg.local || { state: 'ok', reading: false, aerodromes: {} };
    // the gesture that starts the reads of the kept charts again, and the cause of the PDF reading (a case gives `retry` and `pdfReady`)
    A.chartsRetry = async o => { (cfg.retried = cfg.retried || []).push(o && o.sha256 ? o.sha256 : 'all'); (cfg.retriedOpts = cfg.retriedOpts || []).push({ keys: Object.keys(o || {}).sort(), auto: o && o.auto });
      if (o && o.auto === true && cfg.autoBusy) return { state: 'busy' };
      if (cfg.retryDelay || (cfg.manualDelay && !(o && o.auto))) await new Promise(r => setTimeout(r, cfg.retryDelay || cfg.manualDelay));
      if (o && o.signal && o.signal.aborted) return { state: 'aborted' };
      if (o && o.sha256 && cfg.boxAfter && cfg.boxAfter[o.sha256]) for (const x of cfg.cards) if (x.sha256 === o.sha256) x.box = cfg.boxAfter[o.sha256];
      return cfg.retry || { state: 'ok', added: 1, failed: 0 } };
    A.pdfReady = async () => cfg.pdfReady || { state: 'ok', ready: true, cause: null };
    // `links` (SOG-0954): the procedures the index ties to a page, for the airfields ASKED; without a table in the case, every procedure of the aid of its kind is tied
    const tied = c => cfg.links ? (cfg.links[key(c)] || []) : (((cfg.aids || {}).procs || {})[({ SID: 'SID', STAR: 'STAR', IAC: 'APP' })[c.kind]] || []).map(p => ({ id: p.id, by: ['name'] }));
    A.chartQueue = async o => { window.__pl = window.__pl || {}; (window.__pl.queueAsked = window.__pl.queueAsked || []).push(JSON.stringify(o || {}));
      // a case may give the answers one after the other (`queueSeq`: { cards?, pending?, hold? } ; the last one repeats): `pending` is `tracksPending`, `hold` keeps that answer until the case puts `release` up to its rank
      if (cfg.queueSeq && !(o && o.links)) { const i = Math.min(cfg.qi = (cfg.qi || 0) + 1, cfg.queueSeq.length) - 1, s = cfg.queueSeq[i];
        if (s.hold) while ((cfg.release || 0) < i) await new Promise(r => setTimeout(r, 30));
        return { state: 'ok', built: '2026-12-14T08:00:00Z', airfields: cfg.airfields, cardsDropped: 0, ...(s.pending ? { tracksPending: s.pending } : {}), cards: structuredClone(s.cards || cfg.cards) } }
      return cfg.queue ? cfg.queue : { state: 'ok', built: '2026-12-14T08:00:00Z', airfields: cfg.airfields, cardsDropped: cfg.dropped || 0,
        cards: structuredClone(cfg.cards).map(c => ((o || {}).links || []).includes(c.icao) ? { ...c, links: tied(c) } : c) } };
    cfg.reads = [];
    A.chartOriginal = async sha => cfg.reads.push(sha) && cfg.broken === sha ? { ok: false, error: 'not-on-disk' } : { ok: true, bytes: bytes(cfg.pdf) };
    A.runways = async icao => { const a = cfg.airfields.find(x => x.icao === icao); return a ? [{ id: '09', lat: a.lat - .004, lon: a.lon - .03 }, { id: '27', lat: a.lat + .004, lon: a.lon + .03 }] : [] };
    // the reads of the base for the calibration aid (AeroDB: aerodromes, navaids, points, procedures); what was asked is kept for the case
    if (cfg.aids) { window.__pl = window.__pl || {}; window.__pl.aidQueries = [];
      A.aerodromes = async q => cfg.airfields.filter(a => a.icao === q.icao && !(cfg.aids.missing || []).includes(a.icao));
      A.airspaces = async q => { window.__pl.aidQueries.push({ what: 'airspaces', bbox: q.bbox }); return structuredClone(cfg.aids.airspaces || []) };
      A.airways = async q => { window.__pl.aidQueries.push({ what: 'airways', bbox: q.bbox }); return structuredClone(cfg.aids.airways || []) };
      A.runways = async icao => { (window.__pl.runwayQueries = window.__pl.runwayQueries || []).push(icao); return structuredClone((cfg.aids.runwaysBy || {})[icao] || cfg.aids.runways || []) };
      A.navaids = async q => { window.__pl.aidQueries.push({ what: 'navaids', bbox: q.bbox }); return structuredClone(cfg.aids.navaids || []) };
      A.points = async q => { window.__pl.aidQueries.push({ what: 'points', bbox: q.bbox }); return structuredClone(cfg.aids.points || []) };
      A.ground = async icao => structuredClone((cfg.aids.ground || {})[icao] || null);
      A.procedures = async (icao, q) => { window.__pl.aidQueries.push({ what: 'procedures', icao, kind: q.kind, runway: q.runway || '' }); return structuredClone((cfg.aids.procs || {})[q.kind] || []) } }
    A.vfrRoutes = async icao => { const a = cfg.airfields.find(x => x.icao === icao); return a ? { ad: icao, points: [{ code: 'E', lat: a.lat + .03, lon: a.lon + .08, origin: 'published' }, { code: 'W', lat: a.lat - .02, lon: a.lon - .08, origin: 'published' },
      ...(cfg.placed || []).map(p => ({ code: p.code, lat: a.lat + p.dy, lon: a.lon + p.dx, origin: 'manual' }))] } : null };
    // the circuits read on the VAC of this workstation (aerodb.vacCircuits), by airfield: the hands of the circuit (SOG-0958)
    if (cfg.vac) A.vacCircuits = async icao => structuredClone((cfg.vac || {})[icao] ?? null);
    // what AeroDB hands back for a verdict that was not written: the ANSWER of the launcher (`answer`), the frame says the cause (ctx.launcher.state)
    const BUSY = { ok: false, status: 409, reason: 'busy', running: { id: 'job-1', set: 'base', verb: 'charts-build', started: Date.now() / 1000 } };
    A.chartVerdict = async v => { if (cfg.verdictBusy > 0) { cfg.verdictBusy--; cfg.busyAsked = (cfg.busyAsked || 0) + 1; return { state: 'unavailable', answer: BUSY } }
      if (cfg.verdictDown) return { state: 'unavailable', answer: { ok: false, offline: true } };
      if (cfg.verdictNoAnswer) return { state: 'unavailable' };
      if (cfg.refuse) return { state: 'refused', reason: cfg.refuse }; cfg.writes.push(structuredClone(v));
      const i = cfg.cards.findIndex(c => key(c) === key(v)), c = cfg.cards[i], token = 't' + cfg.writes.length; cfg.hist[token] = structuredClone(c);
      const next = { ...c, status: { good: 'verified', bad: 'refused', 'not-a-map': 'not-a-map', manual: 'verified' }[v.verdict], verdictAt: '2026-12-14T16:00:00Z' };
      if (v.verdict === 'manual') { next.method = 'manual'; next.georef = v.georef }
      cfg.cards[i] = next; return { state: 'ok', token, card: structuredClone(next) } };
    // a case sets window.__pl.reviewFail to the state AeroDB hands when the reviewed tracks do not come
    A.vacTraces = async icao => window.__pl.reviewFail ? structuredClone(window.__pl.reviewFail) : cfg.reviewed && icao === 'LFXA' ? { state: 'ok', traces: structuredClone(cfg.reviewed) } : { state: 'none' };
    // the answers of AeroDB.chartTraces; « busy » and « down » as AeroDB should hand them: a state that is not read keeps the answer of the launcher
    A.chartTraces = async sha => { const list = cfg.candidates || []; const state = (cfg.reader || {})[sha] || (list.length ? 'ok' : 'none');
      if (state === 'down') return { state: 'unavailable', answer: { ok: false, offline: true } };
      if ((cfg.foundBusy || {})[sha] > 0) { cfg.foundBusy[sha]--; return { state: 'unavailable', answer: BUSY } }
      return { state, traces: state === 'ok' ? structuredClone(list) : [] } };
    // the verdict on the found tracks of a page (SOG-0960): the card then says `tracks`, apart from its calibration; `tracksRefuse` makes the write refuse with that reason
    A.chartTracks = async v => { (cfg.trackWrites = cfg.trackWrites || []).push(structuredClone(v)); if (cfg.tracksRefuse) return { state: 'refused', reason: cfg.tracksRefuse };
      const i = cfg.cards.findIndex(x => key(x) === key(v)); if (i < 0) return { state: 'ok', card: null }; cfg.cards[i].tracks = v.verdict; delete cfg.cards[i].tracksWas; delete cfg.cards[i].tracksWhy; return { state: 'ok', card: structuredClone(cfg.cards[i]) } };
    A.chartTracksWithdraw = async v => { (cfg.trackWrites = cfg.trackWrites || []).push({ ...structuredClone(v), withdraw: true }); if (cfg.tracksRefuse) return { state: 'refused', reason: cfg.tracksRefuse };
      const i = cfg.cards.findIndex(x => key(x) === key(v)); if (i < 0) return { state: 'ok', card: null }; delete cfg.cards[i].tracks; return { state: 'ok', card: structuredClone(cfg.cards[i]) } };
    A.chartVerdictUndo = async token => { cfg.undos.push(token);
      const c = cfg.hist[token], i = cfg.cards.findIndex(x => key(x) === key(c)); cfg.cards[i] = c; return { state: 'ok', card: structuredClone(c) } };
    // a case without delivery is a workstation that does not deliver: the real plan was read with a stubbed queue, and said « a defect of the page »
    if (!cfg.ship) A.chartDeliveryPlan = async () => ({ state: 'no-repo' });
    if (cfg.ship && today !== 'nodeliver') {
      const todo = () => cfg.cards.filter(c => c.delivery === 'todo'), st = () => sessionStorage.getItem('pl-ship') || 'ok';
      // what AeroDB hands back: a plan that does not read keeps the ANSWER of the launcher (`answer`), the frame says the cause (ctx.launcher.state)
      const ANSWERS = { busy: { ok: false, status: 409, reason: 'busy', running: { id: 'job-1', set: 'base', verb: 'charts', started: Date.now() / 1000 } }, down: { ok: false, offline: true },
        refused: { ok: false, reason: 'unavailable', busy: false }, noverb: { ok: false, status: 400, reason: 'invalid' }, causes: { ok: false, reason: 'unavailable', busy: false } };
      A.chartDeliveryPlan = async () => ANSWERS[st()] ? { state: 'unavailable', answer: ANSWERS[st()], ...(st() === 'causes' ? { causes: cfg.planCauses } : {}), ...(st() === 'refused' && cfg.planCause ? { cause: cfg.planCause } : {}) } : st() === 'nodata' ? { state: 'unavailable' } : st() !== 'ok' ? { state: st() } : { state: 'ok',
        repo: true, ...('planAbsent' in cfg ? { deliveredAbsent: cfg.planAbsent } : {}), exported: cfg.cards.filter(c => c.delivery === 'exported' || c.withdrawal === 'exported').length + (cfg.shipDone || 0),
        entries: todo().map(c => ({ sha256: c.sha256, page: c.page, icao: c.icao, drawing: c.drawing, kind: c.kind, name: c.name, runway: c.runway, part: c.part, verdict: c.verdict }))
          .concat(cfg.cards.filter(c => c.withdrawal === 'todo' || c.withdrawal === 'exported').map(c => ({ sha256: c.sha256, page: c.page, icao: c.icao, drawing: c.drawing, kind: c.kind, name: c.name, verdict: 'withdrawn', was: cfg.before[key(c)].verdict })))
          .concat(cfg.cards.filter(c => c.keptWithdrawn).map(c => ({ sha256: c.sha256, page: c.page, icao: c.icao, drawing: c.drawing, kind: c.kind, name: c.name, verdict: 'withdrawn', was: 'good' })))
          .concat(structuredClone(cfg.shipExtra || [])) };
      // the real plan (tools/charts_delivery.py): `entries` holds what the export will hold, `toExport` counts only what is NOT in it yet
      const plain = A.chartDeliveryPlan;
      const tr = () => ({ toExport: cfg.cards.filter(c => c.tracks && !c.tracksOut).length, exported: cfg.cards.filter(c => c.tracks && c.tracksOut).length, delivered: 0 });
      A.chartDeliveryPlan = async () => { const p = await plain(); const t = tr(); return p.state === 'ok' ? { ...p, ...(t.toExport || t.exported ? { tracks: t } : {}), toExport: cfg.shipToExport ?? p.entries.length - cfg.cards.filter(c => c.withdrawal === 'exported' || c.keptWithdrawn).length } : p };
      const mine = k => cfg.cards.find(c => key(c) === key(k));
      // the real forms: a card whose delivered verdict is withdrawn carries no verdict, source or delivery any more (it goes back to its automatic calage) but `withdrawal`
      cfg.before = {};
      A.chartWithdraw = async k => { (cfg.withdraws = cfg.withdraws || []).push(k); const i = cfg.cards.findIndex(c => key(c) === key(k)), c = cfg.cards[i];
        if (c.withdrawTo) { const b = c.withdrawTo, token = 'w' + i; cfg.hist[token] = structuredClone(c); delete c.withdrawTo; delete c.deliveredBehind;
          Object.assign(c, { verdict: b.v, source: b.from === 'export' ? 'local' : 'delivered', delivery: b.from === 'export' ? 'exported' : 'delivered', status: b.v === 'bad' ? 'refused' : 'verified' }); return { state: 'ok', card: structuredClone(c), token, withdrawTo: b } }
        if (c.source === 'local' && c.delivery === 'todo' && !c.deliveredBehind) { const token = 'w' + i; cfg.hist[token] = structuredClone(c); for (const f of ['verdict', 'source', 'delivery']) delete c[f]; Object.assign(c, { status: 'pending', method: 'grid' }); return { state: 'ok', card: structuredClone(c), token } }
        if (c.source !== 'delivered' && !(c.source === 'local' && c.delivery === 'exported' && !c.deliveredBehind)) return { state: 'refused', reason: c.verdict ? 'local-verdict' : 'no-delivered' };
        cfg.before[key(c)] = structuredClone(c); for (const f of ['verdict', 'source', 'delivery']) delete c[f];
        Object.assign(c, { status: 'pending', method: 'grid', withdrawal: 'todo' }); return { state: 'ok', card: structuredClone(c) } };
      A.chartWithdrawUndo = async k => { (cfg.withdrawUndos = cfg.withdrawUndos || []).push(k); const i = cfg.cards.findIndex(c => key(c) === key(k));
        if (cfg.cards[i].withdrawal !== 'todo') return { state: 'refused', reason: 'exported' };
        cfg.cards[i] = structuredClone(cfg.before[key(k)]); return { state: 'ok', card: structuredClone(cfg.cards[i]) } };
      A.chartDeliver = async () => { if (cfg.shipRefuse) return { ok: false, reason: cfg.shipRefuse };
        const refusal = (cfg.shipCauses || []).shift(); if (refusal) { window.__pl.refused = (window.__pl.refused || 0) + 1; return { ok: false, reason: 'invalid', causes: structuredClone(refusal) } }
        const n = todo().length + cfg.cards.filter(c => c.withdrawal === 'todo').length + (cfg.shipExtra || []).length; cfg.delivered = (cfg.delivered || 0) + 1;
        cfg.cards.forEach(c => { if (c.delivery === 'todo') c.delivery = 'exported'; if (c.withdrawal === 'todo') c.withdrawal = 'exported' });
        cfg.shipDone = (cfg.shipDone || 0) + (cfg.shipExtra || []).length; cfg.shipExtra = []; const q = tr().toExport; cfg.cards.forEach(c => { if (c.tracks) c.tracksOut = true });
        return { ok: true, written: n, ...(q ? { tracks: q } : {}) } };
      const v0 = A.chartVerdict;
      if (v0) A.chartVerdict = async v => { const r = await v0(v); if (r.state === 'ok') { const i = cfg.cards.findIndex(c => key(c) === key(v));
        Object.assign(cfg.cards[i], { delivery: 'todo', verdict: v.verdict, source: 'local' }); r.card = structuredClone(cfg.cards[i]) } return r };
    }
    if (today === 'verdict') A.chartVerdict = undefined;
    // a suite that does not serve the delivery: none of its verbs (the real service of the frame would answer, the stub must not let it)
    if (today === 'nodeliver') for (const k of ['chartDeliveryPlan', 'chartDeliver', 'chartWithdraw', 'chartWithdrawUndo']) A[k] = undefined;
    return A };
  Object.defineProperty(window, 'AeroDB', { configurable: true, get() { return ab },
    set(v) { ab = v; if (v && v.create && !v.__planches) { const o = v.create; v.__planches = 1; v.create = function (...a) { return patch(o.apply(this, a)) } } } }) })()""" % json.dumps(cfg)


def _launcher(c):
    """The launcher of the computer answers its status (as in A607): the rail of Maintenance has its entry « Cartes »."""
    def answer(route):
        here = urllib.parse.urlparse(route.request.url).path.endswith('/__setup/status')
        body = {'server': True, 'data': False, 'dataGit': False, 'host': 'TEST', 'lan': False, 'lnm': []} if here else {}
        route.fulfill(status=200, content_type='application/json', body=json.dumps(body))
    c.context.unroute(re.compile(r'/__setup/'))
    c.context.route(re.compile(r'/__setup/'), answer)


def _open(c, ready=True, launcher=True, path='data?view=planches', **over):
    cfg = {'airfields': AIRFIELDS, 'cards': cards(), 'pdf': pdf('LFXA APPROCHE A VUE')}
    cfg.update(over)
    if launcher:
        _launcher(c)
    c.page.add_init_script(_stub(cfg))
    c.open(path, app='maintenance', wait=False,
           docs=[['device/level.json', {'level': 3}, 'cache'], ['pilot/ABC/current_flight.json', FLIGHT, 'cache']])
    if ready:
        c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='the queue is drawn')
        c.settle()


def _plate_shown(c):
    c.until("!!document.querySelector('[data-planches] [data-gesture=pass]') && !document.querySelector('[data-planches] [data-why]')", timeout=25000, what='the chart is shown, the gestures are on')
    c.settle()


def _shot(c, name):
    SHOTS.mkdir(exist_ok=True)
    c.page.screenshot(path=str(SHOTS / f'{name}_{c.width}_{c.lang}{"_night" if c.tone == "night" else ""}.png'))


_LIST = """() => { const r = document.querySelector('[data-planches]');
  return { chips: [...r.querySelectorAll('[data-chips] [data-chip]')].map(b => b.dataset.chip + ':' + b.querySelector('small').textContent + (b.getAttribute('aria-pressed') === 'true' ? '*' : '')),
    ads: [...r.querySelectorAll('.pl-ad')].map(h => h.textContent.trim().replace(/\\s+/g, ' ')),
    rows: [...r.querySelectorAll('[data-key] .pl-t')].map(e => e.textContent), words: [...r.querySelectorAll('[data-key] .pl-w')].map(e => e.textContent),
    folds: [...r.querySelectorAll('[data-nogrid]')].map(b => b.textContent.trim().replace(/^[▸▾]\\s*/, '')),
    next: !!r.querySelector('[data-next]').offsetParent, over: document.documentElement.scrollWidth - window.innerWidth,
    listShown: !!r.querySelector('.pl-list').offsetParent, paneShown: !!r.querySelector('.pl-detail').offsetParent,
    low: [...r.querySelectorAll('button, select, input[type=search]')].filter(e => e.offsetParent && e.getBoundingClientRect().height < 43.5).map(e => e.textContent.trim().slice(0, 20)) } }"""


@case('L1400', 'Cartes: the queue of the charts to check — chips and counts, type, search, the current flight first, one line per chart, the folded pages without a grid; two panes at 1280, the queue then the chart when narrow',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='mock-up cartes_v2_volets and cartes_v2_file_etroite (14 Dec 2026)')
def l1400(c):
    _open(c)
    wide = c.width > 760
    got = c.js(_LIST)
    c.eq(got['chips'], ['pending:5*', 'uncalibrated:1', 'verified:1', 'refused:0', 'reissued:1'], 'the five chips with their counts (the pages without a grid are not « to check »)')
    c.eq([a[:4] for a in got['ads']], ['LFXB', 'LFXA', 'LFXC'], 'the departure of the current flight first, then its arrival, then by ICAO code')
    c.ok(got['next'], str(got['next']), '« Suivante à vérifier » under « À vérifier »')
    c.eq(got['over'] <= 0, True, f'no horizontal scroll ({got["over"]})')
    c.eq(got['paneShown'], wide, 'the chart pane beside the queue at 1280 only')
    c.ok(got['listShown'], str(got), 'the queue is on the screen')
    if not wide:
        c.eq(got['low'], [], 'targets of 44 px in a narrow window')
    if c.lang == 'fr':
        c.eq(got['rows'], ['Approche ILS RWY 27', 'Carte à vue (VAC)', 'Carte à vue (VAC)', 'Approche RNAV RWY 09', 'Départ PELE 2B · RWY 14'], 'one line per chart, its title')
        c.eq(got['words'], ['éditeur', 'grille', 'grille', 'grille', 'éditeur'], 'the short word of the method')
        c.eq(got['folds'], ['2 pages sans grille'], 'one folded line for the pages without a grid')
    c.eq(c.js("() => { const [a, b] = [...document.querySelector('[data-planches] [data-nogrid]').children].map(e => e.getBoundingClientRect()); return b.top < a.bottom && a.top < b.bottom }"), True,
         'the triangle of the fold and its words stand on one line, never the triangle alone above them')
    _shot(c, 'L1400_queue')
    c.tap('[data-nogrid]')
    c.eq(c.count('[data-planches] .pl-nogrid'), 2, 'the fold opens one line per page')
    c.tap('[data-nogrid]')
    c.tap('[data-chip=uncalibrated]')
    got = c.js(_LIST)
    c.eq(len(got['rows']), 1, 'one chart not calibrated')
    c.ok(not got['next'], str(got['next']), 'no « Suivante à vérifier » outside « À vérifier »')
    if c.lang == 'fr':
        c.eq(got['words'], ['pas de calage automatique · '], 'its cause in a short word, the link of the gesture follows in its own column (K2380)')
    c.tap('[data-chip=pending]')
    c.page.select_option('[data-planches] [data-type]', 'vac')
    c.eq(len(c.js(_LIST)['rows']), 2, 'the type keeps the visual approaches')
    c.page.select_option('[data-planches] [data-type]', 'all')
    c.page.fill('[data-planches] [data-q]', 'mont')
    c.wait(200)
    c.eq([a[:4] for a in c.js(_LIST)['ads']], ['LFXC'], 'the search by the name of the airfield, accents aside')
    c.page.fill('[data-planches] [data-q]', 'zzz')
    c.wait(200)
    c.eq(c.js(_LIST)['rows'], [], 'nothing under this choice')
    c.ok(c.text('[data-planches] [data-groups]').strip() != '', c.text('[data-planches] [data-groups]'), 'and it is said')
    c.page.fill('[data-planches] [data-q]', '')
    c.wait(200)
    if not wide:
        c.tap('[data-planches] [data-key]')
        got = c.js(_LIST)
        c.eq((got['listShown'], got['paneShown']), (False, True), 'a line opens the chart, the queue leaves the screen')
        _plate_shown(c)
        _shot(c, 'L1400_chart')
        c.tap('[data-planches] [data-back]')
        c.eq(c.js(_LIST)['listShown'], True, '« ‹ Cartes » comes back to the queue')


@case('L1401', 'Cartes: « Calage bon » writes the key of the chart, moves to the next one and can be taken back; a page without calibration is set aside; a gesture that judges is off while the chart is not shown; a reissued chart shows its page before on demand',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='mock-up cartes_v2_volets, cartes_v2_note, cartes_v2_non_calee, cartes_v2_reeditee_* (14 Dec 2026)')
def l1401(c):
    _open(c)
    if c.width <= 760:
        c.tap('[data-planches] [data-key]')
    else:
        c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    first = c.attr('[data-planches] [data-key][aria-current=true]', 'data-key')
    head = c.text('[data-planches] [data-head] h2')
    c.ok(c.count('[data-planches] .pl-legend li') >= 2, str(c.count('[data-planches] .pl-legend li')), 'the legend says what is drawn: the runway of the base and the chart')
    _shot(c, 'L1401_volets')
    c.tap('[data-planches] [data-gesture=good]')
    c.until("window.__pl.writes.length === 1", what='the verdict is written')
    w = c.js('window.__pl.writes[0]')
    c.eq((w['verdict'], f"{w['sha256']}:{w['page']}:{w['icao']}", 'georef' in w), ('good', first, False), 'the verdict carries the key of the chart, nothing else')
    c.until("window.FrameEsc && !!document.querySelector('[data-planches] [data-key][aria-current=true]')", what='the next chart')
    nxt = c.attr('[data-planches] [data-key][aria-current=true]', 'data-key')
    c.ok(nxt and nxt != first, str(nxt), 'the next chart is chosen')
    c.until("/vérifiée/.test(document.body.textContent) && [...document.querySelectorAll('button, a')].some(b => b.textContent.trim() === 'Annuler')", what='the note with « Annuler »')
    _plate_shown(c)
    _shot(c, 'L1401_note')
    c.page.get_by_role('button', name='Annuler').first.click()
    c.until("window.__pl.undos.length === 1", what='the undo is asked')
    c.until(f"document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key === {json.dumps(first)}", what='the chart comes back, chosen')
    c.eq(c.text('[data-planches] [data-head] h2'), head, 'the same chart')
    # a page without calibration: by hand or set aside
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap('[data-planches] [data-key]')
    _plate_shown(c)
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"), ['byHand', 'notAMap', 'pass'], 'no « Calage bon » without a calibration')
    c.ok('Non calée' in c.text('[data-planches] .pl-fact'), c.text('[data-planches] .pl-fact'), 'the cause in a sentence')
    c.ok(c.shown('[data-planches] [data-page] canvas'), 'canvas', 'the page alone on a grey ground')
    _shot(c, 'L1401_noncalee')
    c.tap('[data-planches] [data-gesture=notAMap]')
    c.until("window.__pl.writes.length === 2", what='set aside')
    c.eq(c.js('window.__pl.writes[1].verdict'), 'not-a-map', '« Ce n’est pas un plan » writes it')
    # a reissued chart: its new page, and the page before on demand (no chart left under « Non calées »: a narrow window is back on the queue)
    c.tap('[data-planches] [data-chip=reissued]')
    c.tap('[data-planches] [data-key]')
    _plate_shown(c)
    which = "[...document.querySelectorAll('[data-planches] .pl-pages:not([hidden]) [data-which]')].map(b => b.dataset.which + (b.getAttribute('aria-pressed') === 'true' ? '*' : ''))"
    c.eq(c.js(which), ['old', 'new*'], '« Ancienne page / Nouvelle page », on the new one')
    c.ok('rééditée' in c.text('[data-planches] .pl-fact'), c.text('[data-planches] .pl-fact'), 'the fact line says the chart was reissued')
    c.tap('[data-planches] [data-which=old]')
    c.until(f"window.__pl.reads.includes('{SHA['old']}')", what='the page before is read')
    _plate_shown(c)
    c.eq(c.js(which), ['old*', 'new'], 'the page before is chosen')
    _shot(c, 'L1401_reeditee')


@case('L1405', 'Cartes: a chart chosen while the base map is still coming is the one the view shows', 'L', screens=False, night=False,
      tags=('data',), rule='14 Dec 2026: seen with the real base map — the view stayed on the chart opened before.')
def l1405(c):
    held = []
    styles = re.compile(r'^https://tiles\.openfreemap\.org/styles/')
    c.context.route(styles, lambda route: held.append(route))
    _open(c)
    c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='a queue')
    if c.width < 600:
        c.tap(f'[data-planches] [data-key="{SHA["ils"]}:1:LFXB"]')
    c.until("!!document.querySelector('[data-planches] [data-mapbox] [data-gl]')", timeout=10000, what='the pane of the map')
    for _ in range(100):
        if held:
            break
        c.wait(100)
    c.ok(held, 'no style asked', 'the base map of the first chart is being fetched')
    if c.width < 600:
        c.tap('[data-planches] [data-back]')
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    c.wait(1500)
    for route in held:
        route.fulfill(status=200, content_type='application/json', body=STUB_STYLE)
    inside = ("""(() => { const box = document.querySelector('[data-planches] [data-mapbox]').getBoundingClientRect();
      const marks = [...document.querySelectorAll('[data-planches] .pl-vfr')];
      return marks.length === 2 && marks.every(m => { const r = m.getBoundingClientRect(); return r.left >= box.left && r.right <= box.right && r.top >= box.top && r.bottom <= box.bottom }) })()""")
    c.until(inside, timeout=25000, what='the points of the chosen chart are in the view')
    c.eq(c.js("document.querySelector('[data-planches] .maplibregl-ctrl-attrib-button')?.getAttribute('aria-label')"), 'Mentions du fond de carte', 'the « i » of the map has a name in French')
    c.check_errors()


@case('L1402', 'Cartes: « Ajuster la planche » — the chart moves and the map stays; drag, wheel (2 % a notch), fine steps of 0.1°; « Enregistrer ce calage » sends the four corners, « Annuler » puts the chart back',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='mock-up cartes_v2_ajuster_1280, cartes_v2_ajuster_390, cartes_v2_ajuste_fin, cartes_v2_calee_a_la_main (14 Dec 2026)')
def l1402(c):
    _open(c)
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel')
    c.settle()
    scale = lambda: c.text('[data-planches] [data-scale]')
    poly = lambda: c.js("document.querySelector('[data-planches] .pa-layer polygon').getAttribute('points').split(' ').map(p => p.split(',').map(Number))")
    start_text, start = scale(), poly()
    if c.width > 760:
        top = c.js("(() => { const k = document.querySelector('[data-planches] .pa-layer [data-pa=turn]').getBoundingClientRect(); return document.elementFromPoint(k.x + k.width / 2, k.y + k.height / 2)?.dataset.pa || '' })()")
        c.eq(top, 'turn', 'the round handle is on the screen, clear of the banner')
    c.ok(c.shown('[data-planches] [data-keys]'), 'keys', 'the buttons of the fine steps are in the right column')
    c.ok(c.js("[...document.querySelectorAll('[data-planches] [data-step]')].every(b => /la planche/.test(b.getAttribute('aria-label')))"), 'names', 'each fine step says what it does to the chart')
    _shot(c, 'L1402_ajuster')
    c.tap('[data-planches] [data-step=cw]')
    c.ok('0,1°' in scale(), scale(), 'one step turns by 0.1°')
    c.tap('[data-planches] [data-step=right]')
    moved = poly()
    c.ok(abs((sum(p[0] for p in moved) - sum(p[0] for p in start)) / 4 - 1) < .3, str((start[0], moved[0])), 'one step moves the chart by one pixel')
    c.tap('[data-planches] [data-step=bigger]')
    if c.width > 760:
        box = c.box('[data-planches] [data-mapbox]')
        cx, cy = box['x'] + box['w'] / 2, box['y'] + box['h'] / 2
        before = poly()
        runway = lambda: c.js("(() => { const p = [...document.querySelectorAll('[data-planches] .pl-vfr')].map(e => e.getBoundingClientRect()); return [Math.round(p[0].x), Math.round(p[0].y)] })()")
        mark = runway()
        c.page.mouse.move(cx, cy)
        c.page.mouse.down()
        c.page.mouse.move(cx + 40, cy + 25, steps=5)
        c.page.mouse.up()
        c.wait(200)
        after = poly()
        c.ok(abs(after[0][0] - before[0][0] - 40) < 1.5 and abs(after[0][1] - before[0][1] - 25) < 1.5, str((before[0], after[0])), 'a drag moves the chart with the pointer')
        c.eq(runway(), mark, 'the map stays: a point of the base did not move')
        width = lambda q: math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1])
        c.page.mouse.wheel(0, -100)
        c.wait(250)
        c.ok(1.015 < width(poly()) / width(after) < 1.025, str((width(after), width(poly()))), 'a notch of the wheel scales the chart by 2 %')
        c.eq(runway(), mark, 'and the map did not zoom')
        c.page.mouse.wheel(0, 100)
        c.wait(250)
        knob = c.box('[data-planches] .pa-layer [data-pa=turn]')
        kx, ky = knob['x'] + knob['w'] / 2, knob['y'] + knob['h'] / 2
        c.page.mouse.move(kx, ky)
        c.page.mouse.down()
        c.page.mouse.move(kx + 60, ky + 10, steps=6)
        c.page.mouse.up()
        c.wait(200)
        c.ok(scale() != start_text and '0,1°' not in scale(), scale(), 'the round handle turns it')
    _shot(c, 'L1402_bouge')
    c.tap('[data-planches] [data-cancel]')
    c.until("!document.querySelector('[data-planches] [data-save]') && !document.querySelector('[data-planches] .pa-layer')", what='the adjustment is left')
    c.eq(c.js('window.__pl.writes.length'), 0, '« Annuler » writes nothing')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment again')
    c.settle()
    c.eq(scale(), start_text, 'from the same calibration: « Annuler » had put the chart back')
    c.tap('[data-planches] [data-step=cw]')
    mine = c.js("document.querySelector('[data-planches] [data-key][aria-current=true]').dataset.key")
    c.tap('[data-planches] [data-save]')
    c.until("window.__pl.writes.length === 1", what='the calibration is written')
    w = c.js('window.__pl.writes[0]')
    c.eq((w['verdict'], w['georef']['frame'], w['georef']['box'], len(w['georef']['corners'])), ('manual', 'bl', BOX, 4), 'the frame and its four corners')
    c.ok(w['georef']['corners'][0] != corners('LFXA')[0], str(w['georef']['corners'][0]), 'the corners have moved')
    c.until("window.__notes.length > 0", what='the note says the calibration is saved')
    c.until(f"!!document.querySelector('[data-planches] [data-key][aria-current=true]') && document.querySelector('[data-planches] [data-key][aria-current=true]').dataset.key !== '{mine}'", timeout=20000,
            what='the page moves on as after « Calage bon »: the next chart of the chip is open')
    c.eq(c.count(f'[data-planches] [data-key="{mine}"]'), 0, 'the chart has left the chip')
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-chip=verified]')
    c.tap(f'[data-planches] [data-key="{mine}"]')
    c.until("/Calée à la main le 14\\/12/.test(document.querySelector('[data-planches] .pl-fact')?.textContent || '')||document.documentElement.lang !== 'fr'", timeout=20000, what='reopened, it says calibrated by hand')
    c.until("!!document.querySelector('[data-planches] [data-gesture=pass]')", what='its gestures')
    c.eq(c.count('[data-planches] [data-gesture].primary'), 0, 'on a chart calibrated by hand, reopened, « Passer » is an ordinary button and none is the main one')
    _shot(c, 'L1402_calee')
    # a page without calibration starts at the centre of the airfield
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap('[data-planches] [data-key]')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment of a page without calibration')
    c.ok('1/250' in scale(), scale(), 'laid at the centre of the airfield, at 1/250 000')


@case('L1403', 'Cartes: never a mute state — no reader on this computer, no chart read, an unreadable chart, a verdict refused',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='house rule: a button off says why, nothing is refused in silence')
def l1403(c):
    _open(c, broken=SHA['ils'])
    c.tap(f'[data-planches] [data-key="{SHA["ils"]}:1:LFXB"]')
    c.until("!!document.querySelector('[data-planches] [data-msg]:not([hidden])') && /illisible/.test(document.querySelector('[data-planches] [data-msg]').textContent)", timeout=25000, what='the chart that cannot be read is said')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture + (b.disabled ? ':off' : ''))"), ['good:off', 'bad:off', 'byHand:off', 'pass'], 'the gestures that judge are off')
    c.ok('illisible' in c.text('[data-planches] [data-why]'), c.text('[data-planches] [data-why]'), 'and their cause is written')
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    c.js("window.__pl.refuse = 'busy'")
    c.tap('[data-planches] [data-gesture=good]')
    # a launcher that is busy does not refuse for good: the verdict is HELD and sent again when it is free, said « En attente : … » (never « n’a pas été enregistré », which would be false)
    c.until("/En attente\\s*:\\s*LFXA/.test(document.body.textContent) && !/n’a pas été enregistré/.test(document.body.textContent)", what='the held verdict is said, not refused')
    c.eq(c.attr('[data-planches] [data-key][aria-current=true]', 'data-key'), f'{SHA["vac"]}:1:LFXA', 'the chart stays')
    c.page.add_init_script("window.__plState = 1")
    c.js("window.__pl.queue = { state: 'absent' }; window.__pl.refuse = 'changed'")
    c.tap('[data-planches] [data-gesture=good]')
    c.until("/Aucune carte sur ce poste/.test(document.querySelector('[data-planches]').textContent)", what='a chart that changed: the list is read again, and there is none')
    _shot(c, 'L1403_vide')
    # today's computer: a launcher that serves no queue yet, then a queue without the verb of the verdicts
    c.js("sessionStorage.setItem('pl-today', 'queue')")
    c.page.reload()
    c.until("/Cette page est plus récente que le reste de l’application/.test(document.querySelector('[data-planches]')?.textContent || '')", timeout=20000, what='no queue in the loaded API: versions mixed, said')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] button')].map(b => b.textContent)"), ['Recharger'], 'one gesture: reload the application')
    c.ok('Si ce message reste après le rechargement, signalez-le.' in c.text('[data-planches]'), c.text('[data-planches]'), 'and what to do if it stays')
    c.until("[...document.querySelectorAll('[data-help]')].some(e => e.offsetParent)", what='the help fold stays')
    _shot(c, 'L1403_versions_melees')
    c.js("sessionStorage.setItem('pl-today', 'verdict')")
    c.page.reload()
    c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='a queue')
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    c.until("/La suite n’enregistre pas encore les verdicts/.test(document.querySelector('[data-planches] [data-why]')?.textContent || '')", timeout=25000, what='no verb for the verdicts: said under the gestures')
    c.wait(1500)
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture + (b.disabled ? ':off' : ''))"), ['good:off', 'bad:off', 'byHand:off', 'pass'], 'the gestures that write are off')
    _shot(c, 'L1403_sans_verdict')


# a painter of the case in the place of the common one (modules/maps/lib/trace_paint.js, Features): it keeps what it is given and draws it
_PAINTER = """async () => { const url = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('/planches_traces.js'));
  const m = await import(url); window.__pl.painted = [];
  const P = await import(new URL('../maps/lib/trace_paint.js?v=0', url).href);      // the REAL painter draws; the case only notes what it is given
  m.usePainter((ctx, toC, t, o) => { window.__pl.painted.push({ id: t.id, state: o.state, look: o.look || null, first: t.segments[0][0], az: t.arrows[0] ? t.arrows[0].az : null });
    return P.paint(ctx, toC, t, o) }) }"""


@case('L1404', 'Cartes: the tracks on the chart — without the common painter nothing is drawn and it is said; the reviewed ones and the candidates of the reader, which follow the chart; each layer with its box; what is not received is said, and asked again when the launcher is busy',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='brief of 14 Dec 2026 and the ergonomist, 16 Dec 2026: candidates in page coordinates, two looks, no verdict on them, never « reopen the chart »')
def l1404(c):
    traced = cards()
    for one in ('rnav', 'ils'):      # three charts of the VAC kind: the reader is asked for those only
        next(x for x in traced if x['sha256'] == SHA[one])['kind'] = 'VAC'
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2    # the centre of the frame is the airfield
    hostile = 'cand-<img src=x onerror=window.__pl.broke=1>'      # the id comes from the reader: it must never become markup
    candidates = [{'id': hostile, 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x, y], [x + 120, y + 30], [x + 130, y - 90], [x - 60, y - 110]]], 'arrows': []}]
    reviewed = [{'id': 'read-1', 'kind': 'report_route', 'aircraft': 'fixed', 'chart': 'VAC', 'page': 1,
                 'segments': [[[-3.00, 48.00], [-2.95, 48.03]]], 'arrows': []}]
    _open(c, cards=traced, candidates=candidates, reviewed=reviewed, reader={SHA['rnav']: 'none', SHA['ils']: 'not-computed'})
    key = lambda one, ad: f'[data-planches] [data-key="{SHA[one]}:1:{ad}"]'

    def pick(one, ad):
        if c.width <= 760 and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')
        c.tap(key(one, ad))
        _plate_shown(c)

    said = lambda: c.text('[data-planches] [data-traces-note]') if c.count('[data-planches] [data-traces-note]') else ''
    pick('vac', 'LFXA')
    c.until("!!document.querySelector('[data-planches] [data-layer=traces]:checked')", what='the common painter of the tracks loads by itself: the layer, lit')
    c.eq(said(), '', 'nothing to excuse')
    c.js(_PAINTER)
    empty = "(document.querySelector('[data-planches] [data-empty=unreviewed]')?.textContent || '').trim()"
    boxed = "[...document.querySelectorAll('[data-planches] .pl-legend [data-layer=unreviewed]')].map(b => [b.checked, b.disabled])"
    for one, ad, sentence in (('rnav', 'LFXA', 'Tracés trouvés par le lecteur\u202f: aucun.'), ('ils', 'LFXB', 'Tracés trouvés par le lecteur\u202f: pas gardés pour cette carte.')):
        pick(one, ad)
        c.until("!!document.querySelector('[data-planches] [data-empty=unreviewed]')", what=f'the row of the reader, empty ({one})')
        c.eq(c.js(f'() => {boxed}'), [[False, True]], f'off, and it cannot be lit ({one})')
        if c.lang == 'fr':
            c.eq(c.js(f'() => {empty}'), sentence, f'with its cause ({one})')
    c.js('window.__pl.painted = []')
    pick('vac', 'LFXA')
    c.until("!!document.querySelector('[data-planches] [data-layer=unreviewed]:checked')", what='the layer of the tracks of the reader, lit')
    c.settle()
    painted = c.js('window.__pl.painted')
    c.eq(sorted({(p['id'], p['state'], p['look']) for p in painted}), [(hostile, 'unreviewed', 'candidate'), ('read-1', 'reviewed', 'check')], 'both are given to the painter: state, and the NAME of a look')
    last = lambda: c.js("window.__pl.painted.filter(p => p.id.startsWith('cand-')).at(-1)")
    got = last()
    c.ok(abs(got['first']['lat'] - 48.0) < 1e-3 and abs(got['first']['lon'] + 3.0) < 1e-3, str(got), 'a page point, laid by the calibration')
    c.eq([c.count('[data-planches] .pl-legend [data-layer=traces]'), c.count('[data-planches] .pl-legend [data-layer=unreviewed]')], [1, 1], 'two layers, two boxes')
    c.eq([c.count('[data-planches] [data-side] img'), c.js('() => window.__pl.broke || 0'), c.js('() => document.querySelector("[data-planches]").innerHTML.includes("onerror")')], [0, 0, False], 'the id of the reader is never written into the page')
    if c.lang == 'fr':
        c.eq(c.js("() => [...document.querySelectorAll('[data-planches] .pl-legend li.pl-sub')].map(l => l.textContent)"), ['Placés avec le calage d’origine de la carte, pas avec le vôtre.',
                                                                                       'Ils suivent la planche\u202f: ils montrent la lecture, pas le calage.'], 'each layer says where it is placed')
    ink = c.js("""() => ['check', 'candidate'].map(look => { const cv = document.querySelector(`[data-planches] .pl-legend canvas[data-swatch=${look}]`);
      if (!cv) return null; const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let n = 0, r = 0, g = 0, b = 0;
      for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200 && Math.min(d[i], d[i + 1], d[i + 2]) < 200) { n++; r += d[i]; g += d[i + 1]; b += d[i + 2] } return n ? g > r + 20 * n && g > b + 20 * n ? 'green' : g - b > 40 * n && r > g ? 'amber' : r > g + 40 * n ? 'red' : 'grey' : 'blank' })""")
    c.eq(ink, ['green', 'amber'], 'each legend swatch is the line of its own look, painted by the common painter: the confidence green of the reviewed tracks, the amber of the ones to judge')
    _shot(c, 'L1404_traces')
    for layer, left in (('traces', [hostile]), ('unreviewed', ['read-1'])):      # each box puts its own layer out
        c.js('window.__pl.painted = []')
        c.tap(f'[data-planches] [data-layer={layer}]')
        c.wait(300)
        c.eq(sorted({p['id'] for p in c.js('window.__pl.painted')}), left, f'the box « {layer} » hides its layer only')
        c.tap(f'[data-planches] [data-layer={layer}]')
        c.wait(300)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment')
    c.settle()
    before = last()['first']
    for _ in range(3):
        c.tap('[data-planches] [data-step=right]')
    c.wait(200)
    c.ok(last()['first']['lon'] > before['lon'], str((before, last()['first'])), 'the candidate moves with the chart')
    c.tap('[data-planches] [data-cancel]')
    c.wait(200)
    c.ok(abs(last()['first']['lon'] - before['lon']) < 1e-9, str((before, last()['first'])), 'and comes back with it')
    # the reader's answer that does not come: said on its own line, with the cause of the frame; never « none »
    line = "(document.querySelector('[data-planches] [data-empty=unreviewed] span')?.textContent || '').trim()"
    _open(c, cards=traced, reader={SHA['vac']: 'down'})
    pick('vac', 'LFXA')
    c.until("!!document.querySelector('[data-planches] [data-empty=unreviewed] [data-cause]')", timeout=25000, what='the line, with its cause')
    if c.lang == 'fr':
        got = c.js(f'() => {line}')
        c.ok(got.startswith('Tracés trouvés par le lecteur\u202f: pas reçus du lanceur.') and 'ne répond pas' in got, got, 'the sentence, then the cause of the frame')
    c.settle()
    _shot(c, 'L1404_pas_recus')
    # a launcher that cannot take the read (six of them running, or suspended): nothing is said, and the page asks again by itself
    _open(c, cards=traced, candidates=candidates, foundBusy={SHA['vac']: 1})      # the reader is busy for this chart only: another one opens first
    pick('vac', 'LFXA')
    c.until("!!document.querySelector('[data-planches] [data-empty=traces]')", timeout=25000, what='the legend is drawn')
    c.eq([c.count('[data-planches] .pl-legend [data-layer=unreviewed]'), said()], [0, ''], 'no line and no sentence while the page waits')
    c.until("!!document.querySelector('[data-planches] [data-layer=unreviewed]:checked')", timeout=25000, what='they come by themselves')
    # the REVIEWED tracks that do not come: their own row, off, never « could not be read »; busy says nothing and the page asks again
    row = "(document.querySelector('[data-planches] [data-empty=traces] span')?.textContent || '').trim()"
    _open(c, cards=traced, reviewed=reviewed)
    for n, state in enumerate(({'state': 'unavailable'}, {'state': 'unavailable', 'answer': {'ok': False, 'offline': True}})):
        pick('ils', 'LFXB')
        c.js(f'() => {{ window.__pl.reviewFail = {json.dumps(state)} }}')
        pick('vac', 'LFXA')
        c.until(f"{row}.length > 0 && {row}.includes('lanceur') || !'{c.lang}'.startsWith('fr') && {row}.length > 0", timeout=25000, what='the row of the reviewed tracks')
        c.eq(c.js("() => [...document.querySelectorAll('[data-planches] .pl-legend [data-layer=traces]')].map(b => [b.checked, b.disabled])"), [[False, True]], 'off, and it cannot be lit')
        c.eq(said(), '', 'no sentence under the legend')
        if c.lang == 'fr':
            got = c.js(f'() => {row}')
            head = 'Tracés relus de cette carte\u202f: pas reçus du lanceur.'
            c.ok(got == head if n == 0 else got.startswith(head) and 'ne répond pas' in got, got, 'the sentence; the cause of the frame when the base keeps the answer')
        c.settle()
        if n == 0:
            _shot(c, 'L1404_relus_pas_recus')
    pick('ils', 'LFXB')
    c.js("() => { window.__pl.reviewFail = { state: 'busy' } }")
    pick('vac', 'LFXA')
    c.until("!!document.querySelector('[data-planches] [data-empty=unreviewed]')", timeout=25000, what='the legend is drawn')
    c.eq([c.count('[data-planches] .pl-legend [data-layer=traces]'), said()], [0, ''], 'no line and no sentence while the page waits')
    c.js('() => { window.__pl.reviewFail = null }')
    c.until("!!document.querySelector('[data-planches] [data-layer=traces]:checked')", timeout=25000, what='the reviewed tracks come by themselves')

def ship_cards():
    """The queue of the delivery cases: a verdict to export (good, a replacement of a delivered « wrong », a page set aside), one already in the
    export, two delivered, one pending chart whose delivered verdict is for another edition."""
    cs = cards()
    by = {c['sha256']: c for c in cs}
    by[SHA['rnav']].update(status='verified', verdict='good', source='local', delivery='todo')
    by[SHA['ils']].update(status='verified', verdict='good', source='local', delivery='todo', deliveredBehind='bad')  # the verdict it replaces (the ergonomist’s line)
    by[SHA['vacb']].update(status='refused', verdict='bad', source='local', delivery='exported')
    by[SHA['sid']].update(status='not-a-map', method=None, verdict='not-a-map', source='local', delivery='todo')
    by[SHA['old']].update(verdict='manual', source='delivered', delivery='delivered')
    by[SHA['vac']].update(notApplied='edition')
    cs.append(card('aside', 'LFXD', 'VAC', 'not-a-map', None, name='Plan d’aire', verdict='not-a-map', source='delivered', delivery='delivered'))
    cs.append(card('print', 'LFXA', 'VAC', 'pending', 'grid', name='Approche à vue, page 2', notApplied='print'))
    return cs


_SHIP = r"""() => { const s = document.querySelector('[data-planches] [data-ship]'), t = e => e ? e.textContent.replace(/[ \t\n\r]+/g, ' ').trim() : '';
  return { hidden: s.hidden, text: t(s), open: !!s.querySelector('[data-ship-open]'), waiting: t(s.querySelector('[data-ship-waiting]')),
    exported: t(s.querySelector('[data-ship-exported]')), done: t(s.querySelector('[data-ship-done]')), write: t(s.querySelector('[data-ship-write]')),
    cancel: !!s.querySelector('[data-ship-cancel]'), rows: [...s.querySelectorAll('[data-ship-list] li')].map(li => [...li.children].map(x => t(x))),
    title: t(s.querySelector('[data-ship-list]')?.previousElementSibling), note: t(s.querySelector('small:last-child')),
    low: [...s.querySelectorAll('button')].filter(b => b.getBoundingClientRect().height < 43.5).length, over: document.documentElement.scrollWidth - window.innerWidth } }"""

_FACT = r"""() => { const f = document.querySelector('[data-planches] [data-side] .pl-fact'), b = document.querySelector('[data-planches] [data-head] .pl-badge'),
  r = document.querySelector('[data-planches] [data-key][aria-current=true]');
  return { text: f.querySelector('strong').textContent, sub: [...f.querySelectorAll('span')].map(x => x.textContent), tone: f.dataset.tone, badge: b.dataset.tone,
    word: r.querySelector('.pl-w')?.textContent || '', dot: r.querySelector('.pl-dot')?.dataset.s || '' } }"""


def _pick(c, sha, icao, chip):
    c.tap(f'[data-planches] [data-chip={chip}]')
    c.tap(f'[data-planches] [data-key="{sha}:1:{icao}"]')
    c.until("!!document.querySelector('[data-planches] [data-side] .pl-fact')", what='the line of fact of the chart')


@case('L1406', 'Cartes: « Livrer mes verdicts » — the live count of the verdicts that wait, what will be written, the cumulative export, the three states of a verdict, a withdrawal and a replacement, a delivered page set aside, another edition',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='mock-up livrer_v2_* (ergonomist’s « bon » of 15 Dec 2026) and the conditions of the Sécurisation session')
def l1406(c):
    extra = [{'sha256': SHA['aside'], 'page': 1, 'icao': 'LFXD', 'kind': 'VAC', 'verdict': 'withdrawn', 'was': 'not-a-map'}]
    _open(c, cards=ship_cards(), ship=True, shipExtra=extra)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line of the verdicts that wait, with its button')
    fr, wide = c.lang == 'fr', c.width > 760
    got = c.js(_SHIP)
    c.ok(not got['hidden'] and '{' not in got['text'], got['text'], 'the block is drawn, no template left in it')
    c.eq(got['over'] <= 0 and got['low'] == 0, True, f'nothing sticks out of the window and the targets are 44 px ({got["over"]}, {got["low"]})')
    c.ok('data/local' not in got['text'] and '/' not in got['text'], got['text'], 'no path on the screen')
    if fr:
        c.eq(got['waiting'], '4 calages relus attendent d’être livrés.', 'the live count: the three verdicts to export and the withdrawal')
        c.eq(got['exported'], '1 calage dans l’export\u202f: il partira avec une prochaine mise à jour, une fois contrôlé et intégré.', 'what is already in the export, not yet in the suite')
        c.eq(c.text('[data-planches] [data-ship-open]'), 'Livrer mes verdicts', 'the button: ONE label, whatever waits')
    _shot(c, 'L1406_attente')
    c.tap('[data-planches] [data-ship-open]')
    got = c.js(_SHIP)
    c.eq(len(got['rows']), 4, 'one line per entry: good, replacement, page set aside, withdrawal')
    if fr:
        c.eq(got['title'], 'Ce qui sera enregistré dans l’export', 'the title of the list')
        c.eq(got['rows'], [['LFXA · Approche RNAV RWY 09', 'calage bon'],
                           ['LFXB · Approche ILS RWY 27', 'calage bon, remplace le verdict livré (calage faux)'],
                           ['LFXC · Départ PELE 2B · RWY 14', 'page écartée'],
                           ['LFXD · Carte à vue (VAC)', 'retrait du verdict (page écartée)']], 'airfield, title and action (no number of page: each document has one page, K2383); a replacement is on ONE line and names the verdict it replaces (the entry is joined to its card by the key, `deliveredBehind`); a withdrawal names the verdict withdrawn')
        c.eq(got['write'], 'Enregistrer l’export (4)', 'the button that writes, with its count')
        c.eq(got['note'], 'L’export est enregistré sur ce poste. Il entre dans la suite après relecture ; rien ne part d’ici.', 'where it is saved, nothing leaves from here')
    c.ok(got['cancel'] and c.js("window.__pl.delivered || 0") == 0, str(got['cancel']), 'nothing is written before the button')
    _shot(c, 'L1406_liste')
    c.tap('[data-planches] [data-ship-cancel]')
    c.ok(c.js(_SHIP)['open'], 'cancel', '« Annuler » puts the line back, nothing written')
    c.tap('[data-planches] [data-ship-open]')
    c.tap('[data-planches] [data-ship-write]')
    c.until("window.__pl.delivered === 1 && window.__notes.some(n => n.startsWith('Export enregistré.') || n.startsWith('Export saved.') || n.startsWith('Export gespeichert.') || n.startsWith('Exportación guardada.'))", what='the export is written and said')
    got = c.js(_SHIP)
    c.ok(not got['open'] and got['waiting'] == '', got['text'], 'after the export nothing waits')
    if fr:
        c.eq(got['done'], '', 'the confirmation is the floating note, without a number: the banner alone counts')
        c.eq(got['exported'], '5 calages dans l’export\u202f: ils partiront avec une prochaine mise à jour, une fois contrôlés et intégrés.', 'cumulative: the count does not go back to « attendent » nor to zero')
    _shot(c, 'L1406_fait')
    if not wide:
        return
    # the three states of a verdict, on the line and on the chart; a card that has a verdict is no longer « à vérifier »
    chips = c.js(_LIST)['chips']
    c.eq(chips[0], 'pending:2*', 'only the chart without verdict is « à vérifier »: the badge and the filter follow the verdict, not the delivery')
    _pick(c, SHA['rnav'], 'LFXA', 'verified')
    got = c.js(_FACT)
    if fr:
        c.eq((got['text'], got['sub'][0], got['word']), ('Dans l’export, pas encore dans la suite', 'Calage bon', 'dans l’export'), 'in the export, not yet in the suite')
    c.eq(got['badge'], 'ok', 'the badge follows the verdict (checked)')
    _pick(c, SHA['old'], 'LFXD', 'verified')
    got = c.js(_FACT)
    if fr:
        c.eq((got['text'], got['word']), ('Calage à la main · verdict livré', 'livré'), 'delivered')
        c.eq(got['sub'], ['Livré avec la suite. Si vous jugez ou calez vous-même, votre verdict passe devant.'], 'and the pilot’s verdict comes first')
    _pick(c, SHA['aside'], 'LFXD', 'verified')
    got = c.js(_FACT)
    if fr:
        c.eq(got['text'], 'Page écartée · verdict livré', 'a page set aside by the delivery says so')
        c.eq(got['sub'], ['Verdict livré avec la suite\u202f: ce n’est pas un plan. Si vous la calez vous-même, votre calage passe devant.'], 'and what the pilot can do')
    c.ok(got['tone'] != 'err' and got['badge'] != 'err' and got['dot'] == 'not-a-map', str(got), 'never red: the point and the badge are grey, red stays for failures')
    # the button of the verdict in force is not drawn (from this computer or from the delivery); « Caler à la main » and « Passer » always stay
    gest = "() => [...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"
    c.eq(c.js(gest), ['byHand', 'pass', 'withdraw'], 'a page set aside (delivered): no « Ce n’est pas un plan », it is the verdict in force (and the withdrawal, at this computer)')
    _pick(c, SHA['vacb'], 'LFXB', 'refused')
    c.eq(c.js(gest), ['good', 'byHand', 'pass', 'withdraw'], 'a « Calage faux » of this computer: no « Calage faux »')
    _pick(c, SHA['rnav'], 'LFXA', 'verified')
    c.eq(c.js(gest), ['bad', 'byHand', 'pass', 'withdraw'], 'a « Calage bon » of this computer: no « Calage bon », and it can be withdrawn')
    _pick(c, SHA['old'], 'LFXD', 'verified')
    c.eq(c.js(gest)[:2], ['byHand', 'pass'], 'a delivered calibration by hand: nothing to judge, « Caler à la main » stays')
    _shot(c, 'L1406_ecartee_livree')
    # a delivered verdict that is not applied because the automatic calibration of the tester differs: one rule for the four causes, the sentence alone
    _pick(c, SHA['print'], 'LFXA', 'pending')
    got = c.js(_FACT)
    if fr:
        c.eq((got['text'], got['sub'], got['tone']), ('Votre calage automatique diffère de celui qui a été jugé\u202f: le verdict livré n’est pas appliqué.',
             [], 'warn'), 'the automatic calibration differs: the sentence of its cause, alone, no title above it')
    # another edition of the chart: the delivered verdict is not applied, and it is said
    c.tap('[data-planches] [data-chip=pending]')
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    got = c.js(_FACT)
    if fr:
        c.eq((got['text'], got['sub'], got['tone']), ('Votre carte n’est pas de la même édition : le calage livré n’est pas appliqué.',
             [], 'warn'), 'another edition: the sentence alone (the old title is gone)')
    _shot(c, 'L1406_autre_edition')
    # a new verdict: its line waits under the button, the export keeps its count
    c.tap('[data-planches] [data-gesture=good]')
    c.until("/attend d’être livré|is waiting|wartet|espera/.test(document.querySelector('[data-planches] [data-ship]').textContent)", what='the new verdict waits')
    got = c.js(_SHIP)
    if fr:
        c.eq((got['waiting'], got['exported'], got['done']), ('1 calage relu attend d’être livré.', '5 calages dans l’export\u202f: ils partiront avec une prochaine mise à jour, une fois contrôlés et intégrés.', ''),
             'one waits, the export keeps its five, the old confirmation is gone')
    _shot(c, 'L1406_cumul')


@case('L1407', 'Cartes: « Livrer mes verdicts » is drawn only on the computer that delivers; a refused writing and an unreadable plan are said',
      'L', tags=('data', 'planches'), designs=('standard',), screens=False, night=False,
      rule='mock-up livrer_v2_* : not drawn elsewhere, not even grey; house rule: nothing is refused in silence')
def l1407(c):
    extra = [{'sha256': SHA['aside'], 'page': 1, 'icao': 'LFXD', 'kind': 'VAC', 'verdict': 'withdrawn', 'was': 'not-a-map'}]
    _open(c, cards=ship_cards(), ship=True, shipExtra=extra)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line, on a computer that delivers')
    c.js("window.__pl.shipRefuse = 'busy'")
    c.tap('[data-planches] [data-ship-open]')
    c.tap('[data-planches] [data-ship-write]')
    c.until("/n’a pas été enregistré/.test(document.body.textContent)", what='a refused writing is said (the launcher does another job)')
    c.eq(c.js("window.__pl.delivered || 0"), 0, 'and nothing was written')
    c.ok(c.js(_SHIP)['write'] != '', 'list', 'the list stays, the pilot can try again')
    # one sentence per reason of the closed list
    for reason, said in (('no-repo', 'n’a pas le dépôt'), ('too-large', 'taille permise'), ('bad-file', 'est invalide'), ('unwritable', 'ne peut pas être enregistré'), ('nothing', 'Rien à enregistrer')):
        c.js(f"window.__pl.shipRefuse = '{reason}'")
        if not c.count('[data-planches] [data-ship-write]'):
            c.tap('[data-planches] [data-ship-open]')
        c.tap('[data-planches] [data-ship-write]')
        c.until(f"document.body.textContent.includes('{said}')", what=f'the reason « {reason} » is said')
        c.eq(c.js("window.__pl.delivered || 0"), 0, f'{reason}: nothing was written')
    for state in ('no-repo', 'paired', 'no-launcher'):
        c.js(f"sessionStorage.setItem('pl-ship', '{state}')")
        c.page.reload()
        c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='the queue is drawn')
        c.settle()
        got = c.js(_SHIP)
        c.ok(got['hidden'] and got['text'] == '', f"{state}: {got['text']}", 'no repository here: nothing is drawn, not even a grey button')
    c.js("sessionStorage.removeItem('pl-ship'); sessionStorage.setItem('pl-today', 'nodeliver')")
    c.page.reload()
    c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='the queue is drawn')
    c.settle()
    c.ok(c.js(_SHIP)['hidden'], 'nodeliver', 'a suite that does not serve the delivery: nothing is drawn')


@case('L1408', 'Cartes: the address names a chart (&icao=&sha=&page=, the link of the Map): its airfield is filtered and the chart is chosen; a chart that is no longer in the queue leaves the page on the airfield, without an error; a value of the wrong form is ignored',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s request of 15 Dec 2026: the link of the Map opens the page on the chart the pilot comes from')
def l1408(c):
    here = f'data?view=planches&icao=LFXC&sha={SHA["sid"]}&page=1'
    _open(c, path=here)
    got = c.js("""() => ({ q: document.querySelector('[data-planches] [data-q]').value, key: document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key,
      ads: [...document.querySelectorAll('[data-planches] .pl-ad b')].map(b => b.textContent), detail: !!document.querySelector('.pl-root[data-detail]'),
      chip: document.querySelector('[data-planches] [data-chip][aria-pressed=true]')?.dataset.chip })""")
    c.eq((got['q'], got['key'], got['ads']), ('LFXC', f'{SHA["sid"]}:1:LFXC', ['LFXC']), 'the airfield is filtered and the chart is chosen')
    c.eq(got['detail'], True, 'the chart is opened (in a narrow window it replaces the queue, beside it it is already there)')
    c.eq(got['chip'], 'pending', 'under the chip of the chart')
    # a chart under another chip: the page opens on THAT chip
    _open(c, path=f'data?view=planches&icao=LFXD&sha={SHA["old"]}&page=1')
    got = c.js("""() => ({ key: document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key, chip: document.querySelector('[data-planches] [data-chip][aria-pressed=true]')?.dataset.chip })""")
    c.eq((got['chip'], got['key']), ('verified', f'{SHA["old"]}:1:LFXD'), 'a chart under « Vérifiées »: its chip, its airfield, the chart')
    # a chart that is no longer in the queue: the page stays on the airfield, no error
    _open(c, path=f'data?view=planches&icao=LFXA&sha={"e" * 63}7&page=3')
    got = c.js("""() => ({ q: document.querySelector('[data-planches] [data-q]').value, ads: [...document.querySelectorAll('[data-planches] .pl-ad b')].map(b => b.textContent),
      state: !!document.querySelector('[data-planches] .pl-state'), body: document.querySelector('[data-planches]').textContent })""")
    c.eq((got['q'], sorted(set(got['ads'])), got['state']), ('LFXA', ['LFXA'], False), 'the airfield only, and no error')
    if c.lang == 'fr':
        c.until("/La carte demandée n’est pas dans la file de ce poste\u202f: voici les cartes de LFXA\\./.test(document.body.textContent)", what='ONE floating note says that the chart is not in the queue')
    # an airfield whose first non-empty chip is not « À vérifier », and an airfield without any chart: never an empty list without a sentence
    _open(c, path=f'data?view=planches&icao=LFXD&sha={"e" * 63}7&page=3')
    c.eq(c.js("document.querySelector('[data-planches] [data-chip][aria-pressed=true]')?.dataset.chip"), 'uncalibrated', 'the first chip of the airfield that is not empty')
    _open(c, ready=False, path=f'data?view=planches&icao=LFXZ&sha={"e" * 63}7&page=3')
    c.until("!!document.querySelector('[data-planches] [data-chips] button')", timeout=20000, what='the queue is drawn')
    c.settle()
    c.ok(c.text('[data-planches] [data-groups]').strip() != '', c.text('[data-planches] [data-groups]'), 'an airfield without a chart: the list says so')
    if c.lang == 'fr':
        c.until("/ni aucune autre carte de LFXZ/.test(document.body.textContent)", what='and the note says it')
    # `&hand=1` with a chart: it opens in the hand calibration (once); without the flag, or without a chart, nothing is opened by hand
    plain = [card('vac', 'LFXC', 'ADC', 'uncalibrated', cause='no-auto', name='Plan de sol inventé')]
    for suffix, opened in (('&hand=1', True), ('', False), ('&hand=2', False)):
        _open(c, cards=plain, path=f'data?view=planches&icao=LFXC&sha={SHA["vac"]}&page=1{suffix}')
        c.settle()
        c.eq(c.js("!!document.querySelector('[data-planches] [data-scale]')"), opened, f'the address {suffix or "without hand"}: the hand calibration is {"open" if opened else "not open"}')
        if opened:
            _shot(c, 'L1408_calage_a_la_main')
    _open(c, cards=plain, path='data?view=planches&icao=LFXC&hand=1')
    c.settle()
    c.eq(c.js("!!document.querySelector('[data-planches] [data-scale]')"), False, 'an airfield alone never opens a calibration by hand')
    # a value of the wrong form is ignored
    _open(c, path='data?view=planches&icao=%3Cb%3E&sha=zz&page=-1')
    got = c.js("""() => ({ q: document.querySelector('[data-planches] [data-q]').value, ads: [...document.querySelectorAll('[data-planches] .pl-ad b')].map(b => b.textContent) })""")
    c.eq(got['q'], '', 'a wrong airfield is ignored')
    c.ok(len(got['ads']) > 1, str(got['ads']), 'and the whole queue is shown')


@case('L1409', 'Cartes: « Retirer ce verdict » — drawn on a delivered verdict at the computer that delivers only; « retrait à exporter » and « Annuler le retrait »; once written, no button',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s decision of 15 Dec 2026: a delivered verdict is withdrawn by an explicit entry, never at a tester’s')
def l1409(c):
    if c.width < 1000:
        return
    gest = "() => [...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"
    _open(c, cards=ship_cards(), ship=True)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line, on the computer that delivers')
    fr = c.lang == 'fr'
    _pick(c, SHA['rnav'], 'LFXA', 'verified')
    c.ok('withdraw' in c.js(gest), str(c.js(gest)), 'a verdict of this computer not yet saved has the same button')
    c.eq(c.count('[data-planches] [data-withdraw-why]'), 0, 'and no grey line: nothing goes to the export')
    _pick(c, SHA['old'], 'LFXD', 'verified')
    c.ok('withdraw' in c.js(gest), str(c.js(gest)), 'a delivered verdict has its button')
    if fr:
        c.eq(c.text('[data-planches] [data-gesture=withdraw]'), 'Retirer ce verdict', 'the button')
        c.eq(c.text('[data-planches] [data-withdraw-why]'), 'Au prochain export : chez les testeurs, la carte reviendra à leur propre calage.', 'and its consequence beside it')
    _shot(c, 'L1409_retirer')
    c.tap('[data-planches] [data-gesture=withdraw]')
    c.until("(window.__pl.withdraws || []).length === 1 && !!document.querySelector('[data-planches] [data-gesture=withdrawUndo]')", what='the withdrawal is asked and the button becomes « Annuler le retrait »')
    got = c.js(_FACT)
    if fr:
        c.eq((got['text'], got['sub'], got['word']), ('Retrait à exporter', ['Verdict retiré : Calage à la main'], 'retrait à exporter'), 'the card says « retrait à exporter »')
        c.eq(c.text('[data-planches] [data-gesture=withdrawUndo]'), 'Annuler le retrait', 'the button')
        c.eq(c.js(_SHIP)['waiting'], '3 calages relus et 1 retrait attendent d’être livrés.', 'the withdrawal counts in the line, under its own name')
    c.eq(c.count('[data-planches] [data-withdraw-why]'), 0, 'the consequence is not repeated')
    c.tap('[data-planches] [data-ship-open]')
    if fr:
        c.eq(c.js(_SHIP)['rows'][-1], ['LFXD · Carte à vue (VAC)', 'retrait du verdict (calage à la main)'], 'in the list, the verdict withdrawn is named')
    c.tap('[data-planches] [data-ship-cancel]')
    c.js("() => [...document.querySelectorAll('button')].filter(b => b.textContent.trim() === '✕').forEach(b => b.click())")
    c.settle()
    _shot(c, 'L1409_a_exporter')
    c.tap('[data-planches] [data-gesture=withdrawUndo]')
    c.until("(window.__pl.withdrawUndos || []).length === 1 && !!document.querySelector('[data-planches] [data-gesture=withdraw]')", what='the withdrawal is cancelled')
    if fr:
        c.eq(c.js(_SHIP)['waiting'], '3 calages relus attendent d’être livrés.', 'and the line goes back')
    # written: no button any more, the card says it is in the export
    c.tap('[data-planches] [data-gesture=withdraw]')
    c.until("!!document.querySelector('[data-planches] [data-gesture=withdrawUndo]')", what='withdrawn again')
    c.tap('[data-planches] [data-ship-open]')
    c.tap('[data-planches] [data-ship-write]')
    c.until("window.__pl.delivered === 1 && window.__notes.some(n => n.startsWith('Export enregistré.') || n.startsWith('Export saved.') || n.startsWith('Export gespeichert.') || n.startsWith('Exportación guardada.'))", what='the export is written')
    if fr:
        c.until("/retrait dans l’export/.test(document.querySelector('[data-planches] [data-ship-exported]')?.textContent || '')", what='the line of the export, with the withdrawal')
        c.ok(' et 1 retrait dans l’export\u202f: ils partiront' in c.text('[data-planches] [data-ship-exported]'), c.text('[data-planches] [data-ship-exported]'), 'calibrations and the withdrawal, each under its name')
        c.js("() => [...document.querySelectorAll('button')].filter(b => b.textContent.trim() === '✕').forEach(b => b.click())")
        c.settle()
        _shot(c, 'L1409_dans_l_export_mixte')
    _pick(c, SHA['old'], 'LFXD', 'pending')
    got = c.js(_FACT)
    c.ok(not {'withdraw', 'withdrawUndo'} & set(c.js(gest)), str(c.js(gest)), 'once written there is no button: it is undone by giving a verdict')
    if fr:
        c.eq((got['text'], got['word']), ('Retrait dans l’export, pas encore dans la suite', 'retrait dans l’export'), 'the card says so')
    # never at a tester’s, nor on a computer without the repository
    c.js("sessionStorage.setItem('pl-ship', 'no-repo')")
    c.page.reload()
    c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='the queue is drawn')
    _pick(c, SHA['aside'], 'LFXD', 'verified')
    c.settle()
    c.ok('withdraw' not in c.js(gest), str(c.js(gest)), 'no repository: no button')
    c.js("sessionStorage.removeItem('pl-ship'); sessionStorage.setItem('pl-today', 'nodeliver')")
    c.page.reload()
    c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='the queue is drawn')
    _pick(c, SHA['aside'], 'LFXD', 'verified')
    c.settle()
    c.ok('withdraw' not in c.js(gest), str(c.js(gest)), 'a suite that does not serve the delivery: no button')


@case('L1410', 'Cartes: the verdict named in a withdrawal is the one the card carried (the list and the line of fact say the same verdict) — to be played with the real answer of AeroDB',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s check of 15 Dec 2026: « retrait du verdict (page écartée) » beside « Calage à la main · verdict livré » is a contradiction')
def l1410(c):
    if c.width < 1000:
        return
    _open(c, cards=ship_cards(), ship=True)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line, on the computer that delivers')
    carried, named = {}, {}
    for sha, icao in ((SHA['old'], 'LFXD'), (SHA['aside'], 'LFXD')):
        _pick(c, sha, icao, 'verified')
        # the verdict the card carries (« Calage à la main · verdict livré »), then the one the withdrawal says it withdraws
        carried[sha] = c.js(_FACT)['text'].split('\u202f· ', 1)[0].split(' · ', 1)[0].lower()
        c.tap('[data-planches] [data-gesture=withdraw]')
        c.until("!!document.querySelector('[data-planches] [data-gesture=withdrawUndo]')", what='the withdrawal is asked')
        named[sha] = c.js(_FACT)['sub'][0].split('\u202f: ', 1)[1].lower()
    c.eq(named, carried, 'the line of fact of a withdrawal names the verdict that the card carried')
    c.tap('[data-planches] [data-ship-open]')
    rows = c.js(_SHIP)['rows']
    said = [r[1].split('(', 1)[1].rstrip(')') for r in rows if 'retrait du verdict' in r[1]]
    c.eq(sorted(said), sorted(carried.values()), 'each withdrawal of the list names the verdict that its card carried')


@case('L1411', 'Cartes: a verdict that stays on this computer says so (« ce poste seulement », one sentence per cause, not counted in the line of delivery), and a delivered verdict that is not applied says why (another edition, an airfield missing from the base, a chart too far)',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s words of 15 Dec 2026 (local-only, no-airport, too-far); contract of AeroDB: delivery « local-only » with the closed cause `localOnly`, `notApplied`')
def l1411(c):
    if c.width < 1000:
        return
    cs = cards()
    by = {x['sha256']: x for x in cs}
    by[SHA['rnav']].update(status='verified', verdict='good', source='local', delivery='local-only', localOnly='not-exportable')
    by[SHA['ils']].update(status='verified', method='manual', verdict='manual', source='local', delivery='local-only', localOnly='no-airport')
    by[SHA['vacb']].update(status='verified', verdict='good', source='local', delivery='local-only', localOnly='too-far', deliveredBehind=True)
    by[SHA['vac']].update(notApplied='no-airport')
    cs.append(card('print', 'LFXA', 'VAC', 'pending', 'grid', name='Approche à vue, page 2', notApplied='too-far'))
    _open(c, cards=cs, ship=True)
    c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", what='the queue is drawn')
    c.eq(c.js(_SHIP)['waiting'], '', 'a verdict that stays here is not counted in « n calages relus attendent d’être livrés »')
    want = {
        SHA['rnav']: ('LFXA', 'Calage bon, sur ce poste seulement\u202f: ce calage ne peut pas être livré tel quel. Pour le livrer, calez la carte à la main.'),
        SHA['ils']: ('LFXB', 'Calage à la main, sur ce poste seulement\u202f: ce terrain n’est pas dans la base de ce poste, le calage n’a pas pu être vérifié. Il n’est pas livré.'),
        SHA['vacb']: ('LFXB', 'Calage bon, sur ce poste seulement\u202f: ce calage place la carte trop loin de son terrain. Il n’est pas livré.')}
    for sha, (icao, text) in want.items():
        _pick(c, sha, icao, 'verified')
        got = c.js(_FACT)
        c.eq(got['text'], text, 'the sentence of the cause, with the verdict')
        c.eq(got['word'], 'ce poste seulement', 'the word of the line, in place of « à exporter »')
    c.eq(c.js(_FACT)['sub'], ['Un calage livré existe aussi\u202f: le vôtre passe devant.'], 'a delivered verdict behind the one of this computer is said')
    # a delivered verdict that is not applied: the sentence of its cause
    _pick(c, SHA['vac'], 'LFXA', 'pending')
    got = c.js(_FACT)
    c.eq((got['text'], got['sub']), ('Le calage livré n’a pas pu être vérifié\u202f: ce terrain n’est pas dans la base de ce poste. Il n’est pas appliqué.', []), 'no airport: a single sentence')
    _pick(c, SHA['print'], 'LFXA', 'pending')
    got = c.js(_FACT)
    c.eq((got['text'], got['sub']), ('Le calage livré place la carte trop loin de son terrain\u202f: il n’est pas appliqué.', []), 'too far: a single sentence')


@case('L1412', 'Cartes: « Caler à la main » works on a page that was never calibrated, as the real queue serves it (a SID, a STAR: no calibration, but the box of the page)',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the real queue of AeroDB (9d5b171f7f: `box` on a card without georef); the ergonomist’s question of 15 Dec 2026 on the SID')
def l1412(c):
    if c.width < 1000:
        return
    cs = cards()
    star = next(x for x in cs if x['sha256'] == SHA['star'])
    c.ok(star['georef'] is None and star.get('box'), str(star), 'the STAR has no calibration and carries its box')
    _open(c, cards=cs)
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel: the chart is laid and can be moved')
    c.ok(c.count('[data-planches] .pa-layer polygon') == 1, 'plate', 'the chart is laid at the airfield, its four corners can be moved')
    # the start of the adjustment is not the kind of the chart (a DÉPART is a SID): « Position initiale », never « Départ »
    c.eq(c.js("document.querySelector('[data-planches] [data-side] .pl-fact span').textContent"), 'Position initiale\u202f: la planche au centre du terrain', 'the starting position is named, not « Départ »')


@case('L1413', 'Cartes: a card without `box` is read again when the pilot opens it (AeroDB.chartsRetry({ sha256 }), once, never by a timer): « Lecture des cartes… », then the plate (a read that lasts is still « Lecture des cartes… »: the opening read is automatic and never waits for the launcher, K2064), then the plate with its box and « Caler à la main »; a reading that fails says its cause with « Réessayer » and is NOT read again when the card is opened again; « Cette page n’a pas été mesurée » is said no more',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist of 19 Dec 2026 and Sécurisation: opening a page is reading it again; one chart per click, a failure waits for « Réessayer »')
def l1413(c):
    import time
    reading = {'fr': 'Lecture des cartes…', 'en': 'Reading the charts…', 'de': 'Karten werden gelesen…', 'es': 'Leyendo las cartas…'}[c.lang]
    retry = {'fr': 'Réessayer', 'en': 'Try again', 'de': 'Erneut versuchen', 'es': 'Reintentar'}[c.lang]
    failed = {'fr': 'lecture échouée, raison inconnue.', 'en': 'reading failed, unknown reason.', 'de': 'Lesen fehlgeschlagen, Grund unbekannt.', 'es': 'lectura fallida, motivo desconocido.'}[c.lang]
    cs = cards()
    box = next(x['box'] for x in cs if x.get('box'))
    for x in cs:
        if x['sha256'] == SHA['star']:
            x.pop('box', None)
    star = f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]'
    # the launcher takes a while to read the chart: the sentence of the reading, then the plate; the delay is long against the checks of the case, so that a loaded bench
    # (a screenshot, a slow turn) never lets the read end before the case looks at it
    delay = 9000
    _open(c, cards=cs, boxAfter={SHA['star']: box}, retryDelay=delay, pdf=pdf('LFXD ARRIVEE MOUET 3C'))
    c.tap('[data-planches] [data-chip=uncalibrated]')
    t0 = time.monotonic()
    c.tap(star)
    c.until("!!document.querySelector('[data-planches] [data-msg]:not([hidden])')", what='the sentence of the reading')
    c.eq(c.text('[data-planches] [data-msg]'), reading, 'a page without a box is read again: « Lecture des cartes… », said ONCE, in the drawing zone where the chart will appear (not under the gestures, which are under the screen at 390)')
    # no verdict on a page that is not seen: « Ce n'est pas un plan » is off (like the other gestures that judge), « Passer » stays; the block of state is dimmed while it is read
    c.ok(c.js("document.querySelector('[data-planches] [data-gesture=notAMap]').disabled"), 'disabled', '« Ce n’est pas un plan » is off while the page is read: a verdict asks for the drawing')
    c.ok(c.js("!document.querySelector('[data-planches] [data-gesture=pass]').disabled"), 'enabled', '« Passer » stays lit')
    c.ok(c.js("document.querySelector('[data-planches] .pl-fact').classList.contains('pl-dim')"), 'dim', 'the block of the old state is dimmed while the page is read')
    _shot(c, 'L1413_lecture')
    # a read that lasts is a read, not a wait: the opening read is automatic and never waits for the launcher, so the sentence of the wait is not said here (it belongs to « Réessayer », K2064)
    c.page.wait_for_timeout(max(0, min(4000, delay - 2500 - int((time.monotonic() - t0) * 1000))))   # always well before the read ends, however slow the bench
    c.eq(c.text('[data-planches] [data-msg]'), reading, 'it lasts: still « Lecture des cartes… », never « le lanceur finit un autre travail » (this read does not wait for the launcher)')
    c.until("!document.querySelector('[data-planches] [data-msg]:not([hidden])') && !!document.querySelector('[data-planches] [data-gesture=byHand]')", what='the page is measured: its plate and « Caler à la main »', timeout=20000)
    c.eq(c.js('window.__pl.retried'), [SHA['star']], 'ONE read, of this chart only (its sha256), asked once')
    _shot(c, 'L1413_apres_lecture')
    c.eq(c.js("[...document.body.textContent.matchAll(/pas été mesurée|not been measured/g)].length"), 0, 'the sentence « page not measured » is said no more')
    # a read that fails: its cause, « Réessayer », and the card is not read again when it is opened again
    cs2 = cards()
    for x in cs2:
        if x['sha256'] == SHA['star']:
            x.pop('box', None)
    _open(c, cards=cs2, retry={'state': 'refused', 'reason': 'x'}, pdf=pdf('LFXD ARRIVEE MOUET 3C'))
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(star)
    c.until("!!document.querySelector('[data-planches] [data-again-retry]')", what='the failure is said with « Réessayer »')
    c.ok(c.js("document.querySelector('[data-planches] [data-msg]').firstChild.textContent").endswith(failed), c.text('[data-planches] [data-msg]'), 'the failure and its cause')
    c.eq(c.count('[data-planches] [data-msg] [data-again-retry]'), 1, '« Réessayer » is in the drawing zone, under the sentence: the cause and its exit together, in view at 390')
    c.eq(c.text('[data-planches] [data-again-retry]'), retry, 'the gesture')
    c.ok(c.js("document.querySelector('[data-planches] [data-gesture=notAMap]').disabled && !document.querySelector('[data-planches] [data-gesture=pass]').disabled"), 'off/on', 'after a failure: no verdict on a page that is not seen, « Passer » stays')
    _shot(c, 'L1413_echec')
    c.eq(c.js('window.__pl.retried'), [SHA['star']], 'one read so far')
    if c.width <= 760:      # the list is hidden behind the card at 390
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-chip=pending]')
    c.tap(f'[data-planches] [data-key="{SHA["rnav"]}:1:LFXA"]')
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(star)
    c.until("!!document.querySelector('[data-planches] [data-again-retry]')", what='the failure is still said')
    c.eq(c.js('window.__pl.retried'), [SHA['star']], 'a card whose last read failed is NOT read again when it is opened again')
    c.tap('[data-planches] [data-again-retry]')
    c.until("window.__pl.retried.length === 2", what='« Réessayer » reads it again')
    c.check_errors()


@case('L1414', 'Cartes: charts left out of the queue by the check are said in one line (« n cartes écartées de la file : leur calage est illisible. »), one and several, in four languages',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist’s words and the condition of the Sécurisation session of 15 Dec 2026: the queue is never empty and mute')
def l1414(c):
    _open(c, dropped=2)
    want = {'fr': '2 cartes écartées de la file\u202f: leur calage est illisible.', 'en': '2 charts left out of the queue: their calibration is unreadable.',
            'de': '2 Karten aus der Liste ausgeschlossen: Ihre Kalibrierung ist unlesbar.', 'es': '2 cartas excluidas de la lista: su calibración es ilegible.'}[c.lang]
    c.until(f"document.body.textContent.includes({want!r})", what='the line is said')


@case('L1415', 'Cartes: ONE chart left out of the queue is said in the singular, and nothing is said when none was left out',
      'L', tags=('data', 'planches'), designs=('standard',), screens=False, night=False,
      rule='the ergonomist’s words of 15 Dec 2026')
def l1415(c):
    _open(c, dropped=1)
    c.until("document.body.textContent.includes('1 carte écartée de la file\\u202f: son calage est illisible.')", what='the singular')
    c.ok('cartes écartées' not in c.js("document.body.textContent"), 'plural', 'no plural for one chart')


@case('L1416', 'Cartes: the line of a replacement joins its entry to its card by the key: `true` says « remplace le verdict livré » with no bracket, a verdict named adds « (calage faux) », a card that the page did not receive gives the verdict only',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s words of 15 Dec 2026: never the line reduced to « calage bon »; one text key, the bracket optional')
def l1416(c):
    if c.width < 1000:
        return
    cs = ship_cards()
    for x in cs:
        if x['sha256'] == SHA['rnav']:
            x['deliveredBehind'] = True  # the real form today: a boolean
    extra = [{'sha256': '9' * 64, 'page': 1, 'icao': 'LFXD', 'kind': 'VAC', 'verdict': 'good', 'name': 'Plan non reçu'}]
    _open(c, cards=cs, ship=True, shipExtra=extra)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line, on the computer that delivers')
    c.tap('[data-planches] [data-ship-open]')
    rows = {r[0].split(' · ', 1)[1]: r[1] for r in c.js(_SHIP)['rows']}
    word = {'fr': ('calage bon', 'remplace le verdict livré', 'calage faux'), 'en': ('good calibration', 'replaces the delivered verdict', 'wrong calibration'),
            'de': ('Kalibrierung gut', 'ersetzt das gelieferte Urteil', 'Kalibrierung falsch'), 'es': ('calibración correcta', 'sustituye al veredicto entregado', 'calibración errónea')}[c.lang]
    want = [r for r in rows.values() if word[1] in r]
    c.ok(len(want) == 2, str(rows), 'two replacements: the boolean and the verdict named')
    c.ok(any(r.endswith(word[1]) for r in want), str(want), '`true`: « remplace le verdict livré », no bracket')
    c.ok(any(r.endswith(f'{word[1]} ({word[2]})') for r in want), str(want), 'a verdict named: the bracket is added')
    page = {'fr': 'page', 'en': 'page', 'de': 'Seite', 'es': 'página'}[c.lang]
    absent = f'Plan non reçu · {page} 1'  # its document is not in the queue: the line says its page, whether the PDF has other pages is not known (severalOf, `unknown`)
    c.ok(absent in rows, str(rows), 'a card that was not received is named by its title and its page')
    c.ok(rows[absent].endswith(word[0]) and word[1] not in rows[absent], str(rows), 'a card that was not received: the verdict only')


@case('L1418', 'Cartes: the cause « pas de calage automatique » is ONE sentence of ONE table (frame/lib/kept_charts.js), in the four languages — the page reads it there and the Map reads it there too, neither keeps a text of its own',
      'L', tags=('data', 'planches'), static=True,
      rule='the ergonomist, 22 Dec 2026 (one table): both screens say the same thing because they read the same table; the twin TX.flNoAutoWhy of the Map is gone (Features)')
def l1418(c):
    shared = (c.root / 'frame' / 'lib' / 'kept_charts.js').read_text(encoding='utf-8')
    block = re.search(r"'no-auto': \[(.*?)\]", shared[shared.index('const UNCAL_LONG'):], re.S)
    c.ok(bool(block), 'no `no-auto` in UNCAL_LONG of frame/lib/kept_charts.js', 'the long cause « pas de calage automatique » is in the shared table')
    ours = re.findall(r"'((?:[^'\\]|\\.)*)'", block.group(1))
    c.eq(len(ours), 4, 'the shared table says it in four languages')
    c.ok(all(s.startswith(('pas de calage automatique', 'no automatic georeferencing', 'keine automatische Georeferenzierung', 'sin georreferenciación automática')) for s in ours),
         str(ours), 'and each language says « no automatic georeferencing »')
    c.ok('causes: UNCAL.long' in (c.root / 'modules' / 'data' / 'planches_texts.js').read_text(encoding='utf-8'), 'planches_texts.js does not take its causes from UNCAL.long', 'the page says the causes of the shared table')
    maps = (c.root / 'modules' / 'maps' / 'flight_charts.js').read_text(encoding='utf-8')
    c.ok("uncalCause('no-auto')" in maps, "modules/maps/flight_charts.js does not read uncalCause('no-auto')", 'the Map reads the same sentence in the same table')
    c.ok('flNoAutoWhy' not in (c.root / 'modules' / 'maps' / 'texts.js').read_text(encoding='utf-8'), 'the Map keeps a twin text TX.flNoAutoWhy', 'and keeps no text of its own for it')


@case('L1419', 'Cartes: a chart that is not calibrated and says why — no cause: grey, « cette page n’a pas été lue sur ce poste » / « pas lue »; « contradicted »: red, « les graduations de la grille se contredisent » / « graduations contradictoires »; in four languages',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist’s words of 16 Dec 2026: a normal state is grey, a reading that failed is red')
def l1419(c):
    words = {None: ('mute', {'fr': 'Non calée\u202f: cette page n’a pas été lue sur ce poste.', 'en': 'Not calibrated: this page has not been read on this computer.',
                             'de': 'Nicht kalibriert: diese Seite wurde auf diesem Rechner nicht gelesen.', 'es': 'Sin calibrar: esta página no se ha leído en este equipo.'},
                   {'fr': 'pas lue', 'en': 'not read', 'de': 'nicht gelesen', 'es': 'no leída'}),
             'contradicted': ('err', {'fr': 'Non calée\u202f: les graduations de la grille se contredisent.', 'en': 'Not calibrated: the graduations of the grid contradict each other.',
                                      'de': 'Nicht kalibriert: die Gradmarken des Gitters widersprechen sich.', 'es': 'Sin calibrar: las graduaciones de la cuadrícula se contradicen.'},
                              {'fr': 'graduations contradictoires', 'en': 'contradictory graduations', 'de': 'widersprüchliche Gradmarken', 'es': 'graduaciones contradictorias'})}
    for cause, (tone, long, short) in words.items():
        cs = cards()
        for x in cs:
            if x['sha256'] == SHA['star']:
                x.pop('cause')
                if cause:
                    x['cause'] = cause
        _open(c, cards=cs)
        c.tap('[data-planches] [data-chip=uncalibrated]')
        c.tap(f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]')
        c.until("!!document.querySelector('[data-planches] [data-side] .pl-fact')", what='the line of fact')
        c.eq(c.js("document.querySelector('[data-planches] .pl-fact').dataset.tone"), tone, f'the tone of {cause or "no cause"}')
        c.eq(c.js("document.querySelector('[data-planches] .pl-fact strong').textContent"), long[c.lang], f'the sentence of {cause or "no cause"}')
        c.ok(short[c.lang] in c.text(f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]'), c.text(f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]'),
             f'the short line of the queue says {short[c.lang]!r}')


@case('L1421', 'Cartes: no chart read on this computer says where to open one (a link to the Map); a page with no cause carries NO sentence that sends the pilot to « Lire les cartes » in Données › Procédures (the ergonomist, 20 Dec 2026), in four languages',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist’s words of 16 Dec 2026: the path is a link to the panel, not a parenthesis')
def l1421(c):
    go = {'fr': 'Données › Procédures', 'en': 'Data › Procedures', 'de': 'Daten › Verfahren', 'es': 'Datos › Procedimientos'}[c.lang]
    none = {'fr': 'Aucune carte sur ce poste. Ouvrez-en une depuis la Carte\u202f: elle est gardée et lue tout de suite.', 'en': 'No chart on this computer. Open one from the Map: it is kept and read right away.',
            'de': 'Keine Karte auf diesem Rechner. Öffnen Sie eine in der Karte: Sie wird sofort gespeichert und gelesen.', 'es': 'Ninguna carta en este equipo. Abra una desde el Mapa: se guarda y se lee enseguida.'}[c.lang]
    open_map = {'fr': 'Ouvrir la Carte', 'en': 'Open the Map', 'de': 'Karte öffnen', 'es': 'Abrir el Mapa'}[c.lang]
    _open(c, queue={'state': 'absent'}, ready=False)
    c.until("!!document.querySelector('[data-planches] .pl-state a[data-go-map]')", what='the sentence of a computer with no chart: where to open one')
    c.eq(c.text('[data-planches] .pl-state'), f'{none} {open_map}', 'the sentence, in the language of the screen, then the link')
    c.eq(c.js("document.querySelector('[data-planches] .pl-state a').getAttribute('href')"), '?app=pilot#maps', 'the link opens the Map')
    _shot(c, 'L1421_poste_sans_carte')
    c.eq(c.count('[data-planches] [data-go-charts]'), 0, 'a chart that is opened is read at once: no sentence sends the pilot to « Lire les cartes »')
    # a page with no cause: no sentence sends the pilot to « Lire les cartes » (the ergonomist, 20 Dec 2026: the exit of a page is its own gesture, « Réessayer » after a failure)
    cs = cards()
    for x in cs:
        if x['sha256'] == SHA['star']:
            x.pop('cause')
    _open(c, cards=cs)
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]')
    c.until("!!document.querySelector('[data-planches] .pl-fact')", what='the block of a page with no cause')
    c.eq(c.count('[data-planches] .pl-fact a'), 0, 'the block of a page with no cause carries no link to « Données › Procédures »')
    c.ok(go not in c.text('[data-planches] [data-side]') and 'Lire les cartes' not in c.text('[data-planches] [data-side]'), c.text('[data-planches] [data-side]'), 'and no sentence that sends the pilot there')


def _seen(c, expr, what, timeout=30000):
    """`c.until` for a page served by the REAL launcher: its Content-Security-Policy refuses the evaluation of a text IN the page, which `wait_for_function` does from its second
    try on; the expression is asked from outside, again and again."""
    import time
    end = time.monotonic() + timeout / 1000
    while not c.js(f'() => !!({expr})'):
        if time.monotonic() > end:
            c.ok(False, c.snapshot(), f'{what}: never true within {timeout} ms')
        c.page.wait_for_timeout(100)


def _trial_launcher(data, root=None):
    """The real tools/launch.py of this tree, on a FREE port (never 8000 nor 8001: those are the launchers of the user), with a throw-away data folder and no simulator
    (`--no-sim`): (process, port).  It serves the suite itself, so the page is opened on its origin and asks the real verbs.  The caller stops it by its pid.
    `root`: another copy of the suite to serve (a case that needs its own delivered file never writes into the tree of the repository).
    Its user profile is an EMPTY folder of the trial: the launcher looks for eAIP packages in « Downloads », and a trial never reads the folders of the author."""
    import http.client
    import os
    import socket
    import subprocess
    import sys
    import time
    from pathlib import Path
    from lib import ROOT
    port = 0
    while port in (0, 8000, 8001):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
        s.close()
    log = open(Path(data).parent / 'launcher.log', 'w')
    home = Path(data).parent / 'home'
    (home / 'Downloads').mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen([sys.executable, str(Path(root or ROOT) / 'tools' / 'launch.py'), '--port', str(port), '--no-browser', '--no-sim', '--data', str(data)], stdout=log,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=str(Path(data).parent), env={**os.environ, 'PYTHONUTF8': '1', 'USERPROFILE': str(home), 'HOME': str(home)})
    for _ in range(80):
        try:
            h = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
            h.request('GET', '/__setup/status', headers={'X-SOG-Setup': '1'})
            if h.getresponse().status == 200:
                return p, port
        except (OSError, ValueError):
            time.sleep(0.5)
    p.terminate()
    raise AssertionError('the trial launcher did not start')


@case('L1420', 'Cartes: the page against the REAL launcher (tools/launch.py on a free port, invented data in a throw-away folder, no simulator) — the queue as charts_queue.py serves it, a chart without a cause in grey, « Caler à la main » on a page with its box, a page without box said so, the plan of delivery read and nothing written',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s condition of 16 Dec 2026: the stub hid three defects of the real workstation (frame absent, queue refused as a whole, a cause never served)')
def l1420(c):
    if c.width < 1000:
        return
    import base64
    import hashlib
    import json
    import os
    import sys
    import tempfile
    from pathlib import Path
    from lib import ROOT
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    from cases.chart_pages import Data, document, entry, raw, _mod
    A = _mod()
    import aero_chart_local as L
    ok_pdf = base64.b64decode(pdf('LFXA APPROCHE A VUE'))
    sid_pdf = base64.b64decode(pdf('LFXB DEPART'))
    vac_pdf = base64.b64decode(pdf('LFXA VAC'))
    sha_of = lambda b: hashlib.sha256(b).hexdigest()
    frame = [0, 0, 420, 595]
    georef = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 12.5, 'unit': 'pt', 'frame': 'bl', 'box': frame,
              'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}
    pages = [entry(A, sha256=sha_of(ok_pdf), page=1, aerodrome='LFXA', genres=['IAC'], title='RNAV RWY 09', titleFrom='page', genreFrom='review', georef=georef,
                   confirmed=3, bytes=len(ok_pdf), runway='09'),
             entry(A, sha256=sha_of(sid_pdf), page=1, aerodrome='LFXB', genres=['GMC'], title='PELE 2B', titleFrom='page', genreFrom='review', georef=None, bytes=len(sid_pdf)),
             entry(A, sha256=sha_of(sid_pdf), page=5, aerodrome='LFXB', genres=['GMC'], title='PELE 2C', titleFrom='page', genreFrom='review', georef=None, bytes=len(sid_pdf)),
             entry(A, sha256=sha_of(vac_pdf), page=1, aerodrome='LFXA', genres=['VAC'], title='VAC LFXA', titleFrom='page', genreFrom='review', georef=None, bytes=len(vac_pdf))]
    pages.sort(key=lambda e: (e['aerodrome'], e['sha256'], e['page']))       # the file is refused when its pages are not in this order
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data = Path(td) / 'data'
        data.mkdir()
        d = Data()
        d.root = str(data)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))
        for b in (ok_pdf, sid_pdf, vac_pdf):
            d.write_bytes(A.REVIEW + ('sources', sha_of(b) + '.pdf'), b)
        geom = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        # the manifest holds the geometry of the pages and names NO local file: with a file named, the launcher reads the charts again by itself when it finds the fingerprint of the
        # readers different (base/charts-build), rewrites the folder and answers « busy » to the queue meanwhile — the case was green alone and red in a wide pass. write_manifest
        # drops the reads of a file it does not name, so the names are taken out of the file after it is written
        L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(), 'files': {'eaip/2026-11-26/AD_2_LFXB_SID.pdf': {'sha256': sha_of(sid_pdf), 'size': 1000, 'mtime': 1}},
                                  'read': {sha_of(sid_pdf): {'pages': 5, 'boxes': {'1': geom}, 'native': {}}}})
        manifest = Path(os.path.realpath(d.root)).joinpath(*L.MANIFEST)
        manifest.write_text(json.dumps({**json.loads(manifest.read_text(encoding='utf-8')), 'files': {}}, ensure_ascii=False, separators=(',', ':'), sort_keys=True), encoding='utf-8')
        c.ok(L.read_manifest(d.root)['read'] and not L.read_manifest(d.root)['files'], str(manifest), 'the trial holds reads and no local file')
        # the published base of the trial, as the launcher serves it (data/sia/base/...): the launcher sends Clear-Site-Data on the page, a base seeded in the cache would be wiped
        from lib import aero_docs
        airfields = [{'icao': 'LFXA', 'name': 'Les Aubes-sur-Mer', 'lat': 44.5, 'lon': 1.5, 'elev': 100}, {'icao': 'LFXB', 'name': 'Val-Brumeux', 'lat': 44.4, 'lon': 3.0, 'elev': 100}]
        for path, value, policy in aero_docs(extra={'aerodromes': airfields}):
            if policy == 'reference':
                d.write_json(tuple(path.split('/')), value)
        before = _tree(td)
        proc, port = _trial_launcher(data)
        try:
            c.base = f'http://127.0.0.1:{port}'
            c.open('data?view=planches', app='maintenance', wait=False, docs=[['device/level.json', {'level': 3}, 'cache']])
            c.page.wait_for_timeout(6000)       # the launcher sends Clear-Site-Data on the page: the frame starts again against the real launcher
            _seen(c, "!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=30000, what='the queue served by the real launcher is drawn')
            c.settle()
            c.eq(c.js(_LIST)['chips'], ['pending:1*', 'uncalibrated:3', 'verified:0', 'refused:0', 'reissued:0'], 'the queue of charts_queue.py reaches the page: not refused as a whole')
            _shot(c, 'L1420_file_du_vrai_lanceur')
            c.tap('[data-planches] [data-chip=uncalibrated]')
            c.settle()
            keyof = lambda s_, pg, ad: f'[data-planches] [data-key="{sha_of(s_)}:{pg}:{ad}"]'
            fact = lambda: c.js("(() => { const f = document.querySelector('[data-planches] .pl-fact'); return f ? [f.dataset.tone, f.querySelector('strong').textContent] : null })()")
            # a ground chart (the SID and STAR have an automatic calibration since 16 Dec): the real queue says « no-auto » — the grey block, the short line, and the box of its page opens « Caler à la main »
            c.tap(keyof(sid_pdf, 1, 'LFXB'))
            _seen(c, "!!document.querySelector('[data-planches] [data-gesture=byHand]:not([disabled])')", timeout=30000, what='« Caler à la main » on a page with its box')
            got = fact()
            c.eq(got[0], 'mute', 'the cause served by the launcher (no-auto) gives the grey block')
            c.ok('pas de calage automatique pour ce genre de carte' in got[1], str(got), 'with the words of the Map')
            c.ok('pas de calage automatique' in c.text(keyof(sid_pdf, 1, 'LFXB')), c.text(keyof(sid_pdf, 1, 'LFXB')), 'and the short line of the queue')
            _shot(c, 'L1420_sol_no_auto')
            c.tap('[data-planches] [data-gesture=byHand]')
            _seen(c, "!!document.querySelector('[data-planches] [data-save]')", timeout=30000, what='the chart is laid at its airfield to be moved by hand')
            _shot(c, 'L1420_caler_a_la_main')
            c.tap('[data-planches] [data-cancel]')
            _seen(c, "!!document.querySelector('[data-planches] [data-gesture=byHand]')", what='back to the gestures')
            # a page of the same file with no box (its geometry was not read): said, no « Caler à la main », « Ce n'est pas un plan » active
            c.tap(keyof(sid_pdf, 5, 'LFXB'))
            _seen(c, "!!document.querySelector('[data-planches] [data-msg]:not([hidden])')", timeout=30000, what='the reading of a page with no box')
            c.ok('pas été mesurée' not in c.text('[data-planches] [data-side]'), c.text('[data-planches] [data-side]'), 'a page with no box is read again, it is not said « not measured »')
            c.eq(c.count('[data-planches] [data-gesture=byHand]'), 0, 'and offers no « Caler à la main » while it has no box')
            # a VAC with no cause (not read again yet): grey, « cette page n'a pas été lue sur ce poste »
            c.tap(keyof(vac_pdf, 1, 'LFXA'))
            _seen(c, "!!document.querySelector('[data-planches] [data-side] .pl-fact')", what='the VAC')
            got = fact()
            c.eq(got[0], 'mute', 'a VAC with no cause is grey')
            c.ok('pas été lue sur ce poste' in got[1], str(got), 'and says it was not read on this computer')
            _shot(c, 'L1420_vac_sans_cause')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:
                proc.kill()
        journal = data / 'local' / 'last_results.json'       # a job of the launcher that wrote: its name is in the journal, said with the failure
        # the page of a chart with no box is read again when it is opened (AeroDB.chartsRetry, 19 Dec 2026): the launcher writes the index of the charts and its journal in data/local/ of the trial, as
        # it must; everything else in the folder stays as it was
        local = os.path.join('data', 'local')
        c.eq({k: v for k, v in _tree(td).items() if not k.startswith(local)}, {k: v for k, v in before.items() if not k.startswith(local)},
             'nothing was written in the folder of the trial outside data/local/ (the author’s data is never reached)' +
             (f' — journal: {journal.read_text(encoding="utf-8")[:600]}' if journal.exists() else ''))


def _tree(root):
    """Every file under `root` with the hash of its bytes (what a read must leave alone), but the two the launcher keeps for itself."""
    import hashlib
    import os
    out = {}
    for base, _dirs, files in os.walk(root):
        for n in files:
            # the launcher keeps its own list of the files of the suite, and the mark of the installation it serves (tools/instance_mark.py: written in the served folder, never in the author's;
            # only its NAME is excluded here, its content, whose 2nd line is a real path, is never read nor printed)
            if n not in ('launcher.log', 'frame_tree.json', '.defa_instance'):
                out[os.path.relpath(os.path.join(base, n), root)] = hashlib.sha256(open(os.path.join(base, n), 'rb').read()).hexdigest()
    return out


@case('L1422', 'Cartes: no chart read yet and the reading of this computer is running — « Lecture des cartes de ce poste en cours. » (the signal of the Map: chartsLocal().reading), without the gesture, in four languages',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the relay of 16 Dec 2026: the same signal as the Map for the same sentence')
def l1422(c):
    want = {'fr': 'Lecture des cartes de ce poste en cours.', 'en': 'The charts of this workstation are being read.', 'de': 'Die Karten dieses Rechners werden gelesen.',
            'es': 'Lectura de las cartas de este equipo en curso.'}[c.lang]
    _open(c, queue={'state': 'absent'}, local={'state': 'ok', 'reading': True, 'aerodromes': {}}, ready=False)
    c.until("!!document.querySelector('[data-planches] .pl-state') && !/…/.test(document.querySelector('[data-planches] .pl-state').textContent)", what='the sentence of the reading')
    c.eq(c.text('[data-planches] .pl-state'), want, 'the reading is running: it is said')
    c.eq(c.count('[data-planches] .pl-state a'), 0, 'and no gesture is asked: it will be read by itself')


@case('L1423', 'Cartes: one name for a gesture and one sentence for a reading — « Lire les cartes » is the one of Données (modules/data/texts.js), « Lecture des cartes de ce poste en cours. » the one of the Map (TX.adChReading), in four languages',
      'L', tags=('data', 'planches'), static=True,
      rule='the relay of 16 Dec 2026: a gesture keeps ONE name on the screens of the suite')
def l1423(c):
    data = (c.root / 'modules' / 'data' / 'texts.js').read_text(encoding='utf-8')
    found = re.search(r"go: \['(Lire les cartes)', '([^']*)', '([^']*)', '([^']*)'\]", data)
    c.ok(found is not None, 'go: [...] not found in modules/data/texts.js', 'the gesture of Données, with its four names')
    mine = (c.root / 'modules' / 'data' / 'planches_texts.js').read_text(encoding='utf-8')
    c.ok('readGo' not in mine, 'readGo', 'no screen of Cartes sends the pilot to « Lire les cartes » (a clicked chart is read at the click; the exit of a failure is « Réessayer »)')
    maps = (c.root / 'modules' / 'maps' / 'texts.js').read_text(encoding='utf-8')
    theirs = re.search(r"adChReading: \[(.*?)\]", maps, re.S)
    if not theirs:
        c.ok(False, 'TX.adChReading is missing from modules/maps/texts.js', 'the Map says the reading in four languages (same sentence on both screens)')
    sentences = re.findall(r"'((?:[^'\\]|\\.)*)'", theirs.group(1))
    reading = re.search(r"  absentReading: \[(.*?)\],\n", mine, re.S).group(1)
    ours = re.findall(r"'((?:[^'\\]|\\.)*)'", reading)
    c.eq(ours, sentences, 'the four sentences of the reading are those of the Map')


# a painter of the case in the place of the Carte's (modules/maps/paint_aids.js, Features, contract of 16 Dec 2026): it keeps what it is given; procTraces gives ONE part and skips a point without position, as the Carte does
_AIDS_PAINTER = """async () => { const url = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('/planches_aids.js'));
  const m = await import(url); window.__pl.aidsPainted = []; await m.ensurePainter();  // a load still running would replace the painter of the case
  m.usePainter({ AID_LAYERS: [['aids', true], ['procedures', true], ['airspaces', true], ['airways', false]],
    paintAids(ctx, toC, o) { window.__pl.aidsPainted.push({ navaids: o.navaids.length, points: o.points.length, procs: o.procedures.map(p => p.parts.map(q => q.length)), W: o.W, H: o.H, dark: o.dark, layers: o.layers, bbox: o.bbox });
      ctx.fillStyle = '#0b7285'; for (const p of [...o.navaids, ...o.points]) { const q = toC(p.lat, p.lon); ctx.fillRect(q.x - 4, q.y - 4, 8, 8) }
      ctx.strokeStyle = '#0b7285'; ctx.lineWidth = 2; for (const pr of o.procedures) for (const part of pr.parts) { ctx.beginPath(); part.forEach((p, i) => { const q = toC(p.lat, p.lon); i ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y) }); ctx.stroke() }
      return { navs: o.navaids.length, points: o.points.length } },
    procTraces(rec, legs) { return { parts: [legs.filter(p => Number.isFinite(p.lat) && Number.isFinite(p.lon)).map(p => ({ lat: p.lat, lon: p.lon }))] } } }) }"""


@case('L1417', 'Cartes: the calibration aid — under the chart, the radio aids, the named points and the procedures of the airfield that suit its kind (SID, STAR, approaches), the legend names them, a true sentence when there is nothing to show; a VAC has the aids and the airspaces, no procedure',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s request of 15 Dec 2026: the same mechanism as « Piste (base) », the painters of the Carte, no anchor tool; the proof will be an invented SID')
def l1417(c):
    if c.width < 1000:
        return
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXC')
    near = lambda dx, dy, **k: {'lat': a['lat'] + dy, 'lon': a['lon'] + dx, **k}
    aids = {'navaids': [near(.03, .02, id='MPE', type='VOR'), near(-.04, -.01, id='MP', type='NDB')], 'points': [near(.01, -.03, id='KOLAT')],
            'procs': {'SID': [{'id': 'LFXC.SID.PELE2B.14', 'kind': 'SID', 'name': 'PELE 2B', 'points': [near(0, 0), near(.02, .02), {'id': 'GONE'}, near(.05, .05)]}],
                      'STAR': [{'id': 'LFXD.STAR.MOUET3C', 'kind': 'STAR', 'name': 'MOUET 3C', 'points': [near(0, 0), near(.03, 0)]}],
                      'APP': [{'id': 'LFXB.APP.ILS27', 'kind': 'APP', 'name': 'ILS 27', 'points': [near(0, 0), near(.04, 0)]}]},
            'missing': ['LFXD']}
    # not in the base: no position in the queue either, which reads the same airfields
    _open(c, aids=aids, airfields=[x if x['icao'] != 'LFXD' else {'icao': 'LFXD'} for x in AIRFIELDS])
    key = lambda one, ad: f'[data-planches] [data-key="{SHA[one]}:1:{ad}"]'
    note = lambda: c.text('[data-planches] [data-aids-note]') if c.count('[data-planches] [data-aids-note]') else ''

    def pick(one, ad, chip='pending'):
        c.tap(f'[data-planches] [data-chip={chip}]')
        c.tap(key(one, ad))
        _plate_shown(c)

    asked = lambda: c.js('window.__pl.aidQueries')
    fr = c.lang == 'fr'
    c.js(_AIDS_PAINTER)
    c.tap('[data-planches] [data-chip=pending]')
    c.settle()
    c.wait(600)  # the reads of the chart that was open end before the log is emptied
    c.js('window.__pl.aidQueries.length = 0')  # what the screen read before this chart is not the case's
    pick('vac', 'LFXA')
    c.until("!!document.querySelector('[data-planches] .pl-legend [data-k=aids]')", what='a VAC has its aids')
    c.eq([x['what'] for x in asked()], ['navaids', 'points', 'airspaces'], 'a VAC asks the aids, the points and the airspaces: no procedure, no route')
    c.eq(c.count('[data-planches] .pl-legend [data-k=procedures]'), 0, 'and has no line of procedures')
    c.js('window.__pl.aidQueries.length = 0')
    pick('sid', 'LFXC')
    c.until("!!document.querySelector('[data-planches] .pl-legend [data-k=aids]')", what='the legend names the aid')
    c.settle()
    got = c.js('window.__pl.aidsPainted.at(-1)')
    c.eq((got['navaids'], got['points'], got['procs']), (2, 1, [[3]]), 'the aids and the points are given as they are, the procedure in ONE part: a point without position is skipped, as the Carte does')
    c.ok(len(got['bbox']) == 4 and got['bbox'][0] < got['bbox'][2], str(got['bbox']), 'the view of the map is given')
    c.ok(got['W'] > 100 and got['H'] > 100, str(got), 'the size of the canvas is given')
    q = asked()
    c.eq([x['kind'] for x in q if x['what'] == 'procedures'], ['SID'], 'a SID asks the SID of the airfield')
    c.eq([x['runway'] for x in q if x['what'] == 'procedures'], ['14'], 'for the runway of the chart')
    box = next(x['bbox'] for x in q if x['what'] == 'navaids')
    c.ok(box[0] < a['lon'] < box[2] and box[1] < a['lat'] < box[3], str(box), 'the area asked surrounds the chart, laid at its airfield')
    c.eq(c.count('[data-planches] .pl-legend [data-k=procedures]'), 1, 'the legend names the procedures too')
    if fr:
        c.eq(c.js("[...document.querySelectorAll('[data-planches] .pl-legend li')].map(x => x.textContent.trim())").count('Aides radio et points'), 1, 'the words of the legend')
    _shot(c, 'L1417_aide_de_calage')
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(key('star', 'LFXD'))
    c.until("!!document.querySelector('[data-planches] [data-gesture=byHand]:not([disabled])')", what='the page of the STAR is shown')
    # a page that was never calibrated: the aid comes when the chart is laid at its airfield to be moved by hand
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel')
    c.until("!!document.querySelector('[data-planches] [data-aids-note]')", what='the airfield is not in the base: said')
    if fr:
        c.ok("n’est pas dans la base" in note(), note(), 'a base without this airfield says it')
        c.ok('Ce terrain n’a pas de position dans la base.' in c.text('[data-planches] [data-side]') and 'piste dessinée' not in note(), c.text('[data-planches] [data-side]'), 'the start is the centre of the view, said; no runway, none announced')
    pick('ils', 'LFXB')
    c.until("window.__pl.aidQueries.some(x => x.kind === 'APP')", what='an approach asks the approaches')


# the REAL painters of the Carte (modules/maps/paint_aids.js), each result of paintAids noted; render.js, render_airspace.js and lib/aero_symbols.js are loaded by the aid itself
_REAL_PAINTER = """async () => { const url = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('/planches_aids.js'));
  const m = await import(url); window.__pl.real = [];
  if (!await m.ensurePainter()) throw new Error('the painter of the Carte did not load');
  const P = await import(new URL('../maps/paint_aids.js?v=0', url).href);
  m.usePainter({ ...P, paintAids(ctx, toC, o) { const r = P.paintAids(ctx, toC, o); window.__pl.real.push({ r, names: o.names, layers: o.layers, runways: (o.runways || []).length, procs: (o.procedures || []).map(q => ({ id: q.id, n: q.n, fixes: (q.points || []).map(f => f.id) })) }); return r } }) }"""


@case('L1424', 'Cartes: the calibration aid against the REAL painters of the Carte on an invented approach — four layers with a box each (aids and points, procedures, airspaces, airways off at the start), the runways drawn at once without a box; the choice of the boxes stays from one chart to another',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s request of 16 Dec 2026: four layers painted by paintAids of the Carte (Features), the runways without box, the choice of the layers kept')
def l1424(c):
    if c.width < 1000:
        return
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXB')
    near = lambda dx, dy, **k: {'lat': a['lat'] + dy, 'lon': a['lon'] + dx, **k}
    ring = [[a['lat'] - .05, a['lon'] - .08], [a['lat'] + .05, a['lon'] - .08], [a['lat'] + .05, a['lon'] + .08], [a['lat'] - .05, a['lon'] + .08], [a['lat'] - .05, a['lon'] - .08]]
    aids = {'navaids': [near(.03, .02, id='XVR', kind='VOR', name='INVENTE', freq='113.30')], 'points': [near(.01, -.03, id='XPNTA')],
            'procs': {'APP': [{'id': 'LFXB.APP.RNP27', 'kind': 'APP', 'name': 'RNP 27', 'points': [near(.05, 0, id='XFAF'), {'id': None}, near(0, 0, id='XTHR')]}]},
            'airspaces': [{'type': 'CTR', 'cls': 'D', 'key': 'XCTR', 'name': 'INVENTEE', 'lower': 'SFC', 'upper': '2500 ft AMSL', 'rings': [ring]}],
            'airways': [{'route': 'X25', 'lower': 'FL065', 'upper': 'FL195', 'a': near(.03, .02, id='XVR'), 'b': near(-.06, -.04, id='XPNTA')}],
            'runways': [near(0, 0, id='RW27', true=270), near(-.02, 0, id='RW09', true=90)]}
    _open(c, aids=aids, ship=True)
    rows = lambda: c.js("[...document.querySelectorAll('[data-planches] .pl-legend input[data-layer]')].map(x => [x.dataset.layer, x.checked])")
    last = lambda: c.js('window.__pl.real.at(-1)')
    c.js(_REAL_PAINTER)
    pick = lambda: (c.tap('[data-planches] [data-chip=pending]'), c.tap(f'[data-planches] [data-key="{SHA["ils"]}:1:LFXB"]'), _plate_shown(c))
    pick()
    c.until("document.querySelectorAll('[data-planches] .pl-legend input[data-layer]').length === 4", timeout=25000, what='the four layers have their box')
    c.until("window.__pl.real.length > 0", what='the real painter paints')
    c.eq(rows(), [['aids', True], ['procedures', True], ['airspaces', True], ['airways', False]], 'the first three are on at the start, the airways off, in the order of the Carte')
    if c.lang == 'fr':
        c.eq(c.js("[...document.querySelectorAll('[data-planches] .pl-legend label')].map(x => x.textContent.trim())"),
             ['Aides radio et points', 'Procédures du terrain', 'Espaces aériens', 'Routes'], 'the words of the four layers')
    g = last()['r']
    c.ok(g is not None and g['procedures'] == 1 and g['runways'] == 2 and g['points'] == 1 and g['airways'] == 0, str(g),
         'the procedure (one part), both runways, the named point; no airway at the start')
    c.ok(g['airspaces'] == 1, str(g), 'the airspace is painted (outline, by the painter of the Carte)')
    _shot(c, 'L1424_quatre_calques')
    c.tap('[data-planches] input[data-layer=airways]')
    c.until("window.__pl.real.at(-1).r.airways === 1", what='the airways are painted once their box is ticked')
    c.eq(rows()[3], ['airways', True], 'the box stays ticked')
    c.tap('[data-planches] input[data-layer=airspaces]')
    c.tap('[data-planches] input[data-layer=aids]')
    c.until("window.__pl.real.at(-1).r.airspaces === 0 && window.__pl.real.at(-1).r.points === 0", what='airspaces and aids off')
    g = last()['r']
    c.ok(g['runways'] == 2 and g['procedures'] == 1 and g['airways'] == 1, str(g), 'the runways are always drawn, the procedures and the airways stay on')
    pick()
    c.settle()
    c.eq(rows(), [['aids', False], ['procedures', True], ['airspaces', False], ['airways', True]], 'the choice of the layers stays')


@case('L1453', 'Cartes: the named points of a procedure (RN703…) are drawn and named on the plate with the aid of the Carte, from the whole screen (not only from paintAids), and each procedure has its own hue',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='SOG-0954: « les points nommés des procédures, invisibles sauf dans le tracé des procédures. Or, on en a besoin, a minima sur le calage des dites procédures. »')
def l1453(c):
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXC')
    near = lambda dx, dy, **k: {'lat': a['lat'] + dy, 'lon': a['lon'] + dx, **k}
    aids = {'navaids': [], 'points': [],
            'procs': {'SID': [{'id': 'LFXC.SID.PELE2B.14', 'kind': 'SID', 'name': 'PELE 2B', 'points': [near(0, 0, id='RN703'), near(.02, .02, id='RN705'), {'id': 'GONE'}, near(.05, .05, id='RN709')]},
                              {'id': 'LFXC.SID.PELE3B.14', 'kind': 'SID', 'name': 'PELE 3B', 'points': [near(-.03, .02, id='RN801'), near(-.05, .04, id='RN802')]}]}}
    _open(c, aids=aids)
    c.js(_REAL_PAINTER)
    c.tap('[data-planches] [data-chip=pending]')
    c.tap(f'[data-planches] [data-key="{SHA["sid"]}:1:LFXC"]')
    _plate_shown(c)
    c.until("window.__pl.real.length > 0 && window.__pl.real.at(-1).r && window.__pl.real.at(-1).r.procedures === 2", timeout=25000, what='the real painter paints the two procedures')
    c.settle()
    got = c.js('window.__pl.real.at(-1)')
    c.eq([q['fixes'] for q in got['procs']], [['RN703', 'RN705', 'RN709'], ['RN801', 'RN802']],
         'the named points reach the painter of the Carte, a point without position left out')
    c.eq([q['n'] for q in got['procs']], [1, 2], 'each procedure has the number of its hue, not its name')
    c.eq(got['r']['fixes'], 5, 'five rings are laid')
    c.eq(got['names'], 'always', 'the screen asks the painter of the Carte for every name (SOG-0954)')
    c.eq(got['r']['fixNames'], got['r']['fixes'], 'and every ring has its name written, the ones that find no free corner too (RN705 and RN802 at 390): none is left out')
    _shot(c, 'L1453_points_nommes_des_procedures')


@case('L1454', 'Cartes: under « Procédures du terrain », the choice « De cette carte » | « Toutes » — it starts on the procedures that the index ties to the page, « Toutes » draws the others with their own hue, a page with no procedure tied has no choice, its box off and one grey line; the choice stays from one chart to another',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='SOG-0954: the ergonomist’s decision of 18 Dec 2026 (« deux settings : toutes / en cours »), the links from AeroDB (chartQueue({ links }))')
def l1454(c):
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXC')
    near = lambda dx, dy, **k: {'lat': a['lat'] + dy, 'lon': a['lon'] + dx, **k}
    aids = {'navaids': [], 'points': [],
            'procs': {'SID': [{'id': 'LFXC.SID.PELE2B.14', 'kind': 'SID', 'name': 'PELE 2B', 'points': [near(0, 0, id='RN703'), near(.02, .02, id='RN705'), near(.05, .05, id='RN709')]},
                              {'id': 'LFXC.SID.PELE3B.14', 'kind': 'SID', 'name': 'PELE 3B', 'points': [near(-.03, .02, id='RN801'), near(-.05, .04, id='RN802')]}],
                      'APP': [{'id': 'LFXB.APP.RNP27', 'kind': 'APP', 'name': 'RNP 27', 'points': [near(.05, 0, id='XFAF'), near(0, 0, id='XTHR')]}]}}
    links = {f'{SHA["sid"]}:1:LFXC': [{'id': 'LFXC.SID.PELE2B.14', 'by': ['name']}]}  # the approach chart has none
    _open(c, aids=aids, links=links)
    c.js(_REAL_PAINTER)
    fr = c.lang == 'fr'
    last = lambda: c.js('window.__pl.real.at(-1)')
    modes = lambda: c.js("[...document.querySelectorAll('[data-planches] .pl-legend [data-procmode]')].map(b => [b.dataset.procmode, b.getAttribute('aria-pressed') === 'true'])")
    boxed = lambda: c.js("document.querySelector('[data-planches] .pl-legend input[data-layer=procedures]')?.checked")

    def pick(one, ad):
        if c.width < 1000 and c.count('[data-planches] [data-back]') and c.js("!!document.querySelector('[data-planches] [data-back]').offsetParent"):
            c.tap('[data-planches] [data-back]')  # on a phone the list and the chart are two screens
        c.tap('[data-planches] [data-chip=pending]')
        c.tap(f'[data-planches] [data-key="{SHA[one]}:1:{ad}"]')
        _plate_shown(c)

    pick('sid', 'LFXC')
    c.until("window.__pl.real.length > 0 && window.__pl.real.at(-1).r && window.__pl.real.at(-1).r.procedures === 1", timeout=25000, what='the procedure of the chart is painted alone')
    c.eq(modes(), [['card', True], ['all', False]], 'the choice starts on « De cette carte »')
    c.eq(boxed(), True, 'and the box is ticked')
    g = last()
    c.eq([q['id'] for q in g['procs']], ['LFXC.SID.PELE2B.14'], 'only the procedure that the index ties to the page is given to the painter')
    c.eq([q['fixes'] for q in g['procs']], [['RN703', 'RN705', 'RN709']], 'with all its named points')
    if fr:
        c.eq(c.js("[...document.querySelectorAll('[data-planches] .pl-legend [data-procmode]')].map(b => b.textContent.trim())"), ['De cette carte', 'Toutes'], 'the words of the choice')
    c.eq(c.count('[data-planches] .pl-legend [data-procnone]'), 0, 'no line about a missing link')
    c.js("document.querySelector('[data-planches] .pl-legend').scrollIntoView({ block: 'center' })")  # on a phone the legend is under the chart
    _shot(c, 'L1454_de_cette_carte')
    c.tap('[data-planches] [data-procmode=all]')
    c.until("window.__pl.real.at(-1).r.procedures === 2", what='every procedure of the airfield is painted')
    g = last()
    c.eq([q['id'] for q in g['procs']], ['LFXC.SID.PELE2B.14', 'LFXC.SID.PELE3B.14'], 'both procedures')
    c.ok(len({q['n'] for q in g['procs']}) == 2, str([q['n'] for q in g['procs']]), 'each with its own hue')
    c.eq(modes(), [['card', False], ['all', True]], '« Toutes » is the one pressed')
    c.js("document.querySelector('[data-planches] .pl-legend').scrollIntoView({ block: 'center' })")  # on a phone the legend is under the chart
    _shot(c, 'L1454_toutes')
    pick('ils', 'LFXB')
    c.until("!!document.querySelector('[data-planches] .pl-legend [data-procnone]') || !document.querySelector('[data-planches] .pl-legend [data-procmode]')", what='the chart without a tied procedure')
    c.settle()
    c.eq(modes(), [], 'no tied procedure: no choice')
    c.eq(c.count('[data-planches] .pl-legend [data-procnone]'), 1, 'one grey line says it, once')
    if fr:
        c.eq(c.text('[data-planches] .pl-legend [data-procnone]'), 'Aucune procédure reliée à cette carte\u202f: le calque les montre toutes.', 'the sentence of the ergonomist')
    c.eq(boxed(), False, 'the box starts off')
    c.js("document.querySelector('[data-planches] .pl-legend').scrollIntoView({ block: 'center' })")  # on a phone the legend is under the chart
    _shot(c, 'L1454_sans_procedure_reliee')
    c.tap('[data-planches] input[data-layer=procedures]')
    c.until("window.__pl.real.at(-1).r.procedures === 1", what='ticked by the pilot, the layer shows them all')
    pick('sid', 'LFXC')
    c.until("!!document.querySelector('[data-planches] .pl-legend [data-procmode]')", what='the choice is back on the chart with a tied procedure')
    c.eq(modes(), [['card', False], ['all', True]], 'the choice of the pilot stays from one chart to another')
    asked = [x for x in c.js('window.__pl.queueAsked') if 'LFXC' in x]
    c.eq(len(asked), 1, 'the links of an airfield are read once for the visit')
    c.ok('"links":["LFXC"]' in asked[0], asked[0], 'asked for that airfield')


@case('L1455', 'Cartes: the title of a chart is ONE ladder — the published title, or the kind and the name made from the file, then the runway always (« · RWY 14R ») unless the title says it; a procedure chart with neither says « titre non lu », never « Approche » alone',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='SOG-0954: the ergonomist’s ladder of 18 Dec 2026 (titleFrom page | file, runway served apart)')
def l1455(c):
    mine = [card('ils', 'LFXB', 'IAC', 'pending', 'publisher', name='ILS Z LOC', runway='14R', titleFrom='file'),
            card('rnav', 'LFXA', 'IAC', 'pending', 'grid', name='IAC RNAV Z', runway='09', titleFrom='page'),
            card('vac', 'LFXA', 'IAC', 'pending', 'grid', name='IAC ILS RWY 27', runway='27', titleFrom='page'),
            card('vacb', 'LFXB', 'IAC', 'pending', 'grid', runway='32L', titleFrom='file'),
            card('sid', 'LFXC', 'SID', 'pending', 'publisher', runway='14', titleFrom='file'),
            card('star', 'LFXD', 'STAR', 'pending', 'publisher', titleFrom='file'),
            card('old', 'LFXD', 'IAC', 'pending', 'publisher', titleFrom='file'),
            card('park', 'LFXC', 'VAC', 'pending', 'grid', titleFrom='file')]
    _open(c, cards=mine)
    c.tap('[data-planches] [data-chip=pending]')
    rows = c.js("[...document.querySelectorAll('[data-planches] [data-key] .pl-t')].map(e => e.textContent)")
    kind = {'fr': ('Approche', 'Départ', 'Arrivée', 'Carte à vue (VAC)', 'titre non lu'), 'en': ('Approach', 'Departure', 'Arrival', 'Visual chart (VAC)', 'title not read'),
            'de': ('Anflug', 'Abflug', 'Ankunft', 'Sichtflugkarte (VAC)', 'Titel nicht gelesen'), 'es': ('Aproximación', 'Salida', 'Llegada', 'Carta visual (VAC)', 'título no leído')}[c.lang]
    app, dep, arr, vis, unread = kind
    want = sorted([f'{app} ILS Z LOC · RWY 14R', 'IAC RNAV Z · RWY 09', 'IAC ILS RWY 27', f'{app} · RWY 32L', f'{dep} · RWY 14', f'{arr} · {unread}', f'{app} · {unread}', vis])
    c.eq(sorted(rows), want, 'one ladder: the title of the file made with its kind and the runway apart, a page title with the runway it does not say, no doubled runway, « titre non lu » for a procedure chart with neither, a VAC keeps its kind')
    c.ok(not any(r == app for r in rows), str(rows), 'never the kind alone for a procedure chart')
    c.eq(c.count('[data-planches] [data-key] .pl-t:is(:empty)'), 0, 'no empty title')
    _shot(c, 'L1455_titres_de_la_liste')


@case('L1456', 'Cartes: the verdict on the found tracks — a block « Tracés bons » / « Tracés faux » only when the page has found tracks, its gestures off with their cause when their layer is unticked, apart from the calibration; good tracks pass under « Tracés relus de cette carte » in the style of the reviewed ones, wrong ones stay drawn with their state',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='SOG-0960: the ergonomist’s decision of 18 Dec 2026 (« un jugement tracés bons / tracés faux dans maintenance »), AeroDB chartTracks / chartTracksWithdraw')
def l1456(c):
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    found = [{'id': 'cand-1', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x - 120, y - 60], [x, y], [x + 120, y - 60]]], 'arrows': []}]
    words = {'fr': ('Tracés bons', 'Tracés faux', 'Tracés trouvés par le lecteur'), 'en': ('Tracks good', 'Tracks wrong', 'Tracks found by the reader'),
             'de': ('Verläufe gut', 'Verläufe falsch', 'Vom Leser gefundene Verläufe'), 'es': ('Trazados correctos', 'Trazados erróneos', 'Trazados encontrados por el lector')}[c.lang]
    good, bad, found_label = words
    _open(c, candidates=found)
    key = lambda one, ad: f'[data-planches] [data-key="{SHA[one]}:1:{ad}"]'

    def pick(one, ad):
        if c.width <= 760 and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')
        c.tap(key(one, ad))
        _plate_shown(c)
    pick('vac', 'LFXA')
    c.js(_PAINTER)
    block = '[data-planches] [data-tracks-block]'
    c.until(f"!!document.querySelector('{block} [data-gesture=tracksGood]')", timeout=25000, what='the block of the tracks, the page has found tracks')
    gestures = lambda: c.js(f"[...document.querySelectorAll('{block} [data-gesture]')].map(b => [b.dataset.gesture, b.disabled])")
    writes = lambda: c.js('window.__pl.trackWrites || []')
    seen = lambda: c.js("(() => { const b = document.querySelector('[data-planches] [data-tracks-block]'); b.scrollIntoView({ block: 'center' }); return 1 })()")
    c.eq(gestures(), [['tracksGood', False], ['tracksBad', False]], 'two gestures, on: the layer of the found tracks is ticked')
    c.eq([b for b in c.js(f"[...document.querySelectorAll('{block} [data-gesture]')].map(b => b.textContent.trim())")], [good, bad], 'the words of the two gestures')
    title = lambda: c.text(f'{block} [data-tracks] strong')
    c.eq(title(), found_label, 'the title of the block, stable: it does not say « non relus »')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-gesture]')].filter(b => ['good', 'bad'].includes(b.dataset.gesture)).map(b => b.disabled)"), [False, False], 'the calibration gestures stay as they are')
    seen()
    _shot(c, 'L1456_avant_le_verdict')
    # the layer of the found tracks unticked: both gestures off, the cause said once
    c.tap('[data-planches] input[data-layer=unreviewed]')
    c.until(f"document.querySelector('{block} [data-gesture=tracksGood]').disabled", what='the gestures go off with their layer')
    c.eq(gestures(), [['tracksGood', True], ['tracksBad', True]], 'both off')
    c.eq(c.count(f'{block} [data-tracks-why]'), 1, 'the cause is said once')
    if c.lang == 'fr':
        c.eq(c.text(f'{block} [data-tracks-why]'), 'Cochez \u00ab\u202fTracés trouvés par le lecteur, à juger\u202f\u00bb pour juger les tracés.', 'the sentence of the ergonomist, the layer by its label')
    seen()
    _shot(c, 'L1456_calque_decoche')
    c.tap('[data-planches] input[data-layer=unreviewed]')
    c.until(f"!document.querySelector('{block} [data-gesture=tracksGood]').disabled", what='ticked again, the gestures are on')
    c.eq(c.count(f'{block} [data-tracks-why]'), 0, 'and the cause is gone')
    # wrong: the verdict is written for the page, the tracks stay drawn as found, the state is said, the calibration is untouched
    c.tap(f'{block} [data-gesture=tracksBad]')
    c.until(f"!!document.querySelector('{block} [data-tracks-state=bad]')", what='the state of the verdict')
    c.eq(writes(), [{'sha256': SHA['vac'], 'page': 1, 'icao': 'LFXA', 'verdict': 'bad'}], 'chartTracks gets the page and the verdict, nothing of the calibration')
    c.eq(gestures(), [['tracksWithdraw', False]], 'judged: the existing « Retirer ce verdict » only')
    c.eq(c.text(f'{block} [data-tracks-state]'), bad, 'the state is the verdict')
    c.eq(title(), found_label, 'the title is the same once judged')
    c.eq(c.count('[data-planches] .pl-legend [data-layer=unreviewed]'), 1, 'wrong tracks keep their row, « jugés faux »')
    c.settle()
    last = c.js('window.__pl.painted.at(-1)')
    c.eq((last['state'], last['look']), ('unreviewed', 'wrong'), 'and are still drawn as found, in the red of « wrong » (the state is set on what is judged)')
    c.eq(c.js("window.__pl.writes.length"), 0, 'no verdict of calibration was written')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-gesture]')].filter(b => ['good', 'bad'].includes(b.dataset.gesture)).map(b => b.disabled)"), [False, False], 'the calibration is still to judge')
    seen()
    _shot(c, 'L1456_apres_tracés_faux')
    # withdrawn: the page is not judged any more
    c.tap(f'{block} [data-gesture=tracksWithdraw]')
    c.until(f"!!document.querySelector('{block} [data-gesture=tracksGood]')", what='the verdict is withdrawn')
    c.eq(writes()[-1], {'sha256': SHA['vac'], 'page': 1, 'icao': 'LFXA', 'withdraw': True}, 'chartTracksWithdraw gets the page')
    # a refusal is said and changes nothing
    c.js("() => { window.__pl.tracksRefuse = 'unwritable' }")
    c.tap(f'{block} [data-gesture=tracksGood]')
    c.until("(window.__pl.trackWrites || []).length === 3", what='the write is tried')
    c.settle()
    c.eq(gestures(), [['tracksGood', False], ['tracksBad', False]], 'refused: still not judged, the gestures are back')
    c.js("() => { window.__pl.tracksRefuse = null }")
    # good: they pass under « Tracés relus de cette carte », in the style of the reviewed ones
    c.tap(f'{block} [data-gesture=tracksGood]')
    c.until(f"!!document.querySelector('{block} [data-tracks-state=good]')", what='the state of the verdict')
    c.eq(writes()[-1], {'sha256': SHA['vac'], 'page': 1, 'icao': 'LFXA', 'verdict': 'good'}, 'good, for the page')
    c.eq(c.text(f'{block} [data-tracks-state]'), good, 'the state is the verdict')
    c.eq(title(), found_label, 'and once judged good: it never contradicts « Tracés bons »')
    c.until("window.__pl.painted.at(-1).state === 'reviewed'", what='drawn as the reviewed ones')
    last = c.js('window.__pl.painted.at(-1)')
    c.eq((last['state'], last['look']), ('reviewed', 'check'), 'the style of the reviewed tracks')
    c.eq(c.count('[data-planches] .pl-legend [data-layer=unreviewed]'), 1, 'the found tracks keep their own row, now « jugés bons »: the state is said on its line')
    if c.lang == 'fr':
        c.eq(c.js("() => document.querySelector('[data-planches] .pl-legend [data-layer=unreviewed]').closest('li').textContent.trim()"), 'Tracés trouvés par le lecteur, jugés bons', 'the line says « jugés bons »')
    c.eq(c.count('[data-planches] .pl-legend [data-layer=traces]:checked'), 0, 'and « Tracés relus de cette carte » stays the workshop’s own line: nothing reviewed on this page')
    seen()
    _shot(c, 'L1456_apres_tracés_bons')
    # the note offers « Annuler », as the one of the calibration: AeroDB gives no token for the tracks, the undo writes the state of before (none: the withdrawal)
    undo_word = {'fr': 'Annuler', 'en': 'Undo', 'de': 'Rückgängig', 'es': 'Deshacer'}[c.lang]
    c.page.get_by_role('button', name=undo_word).first.click()
    c.until(f"!!document.querySelector('{block} [data-gesture=tracksGood]')", what='the undo takes the verdict back')
    c.eq(writes()[-1], {'sha256': SHA['vac'], 'page': 1, 'icao': 'LFXA', 'withdraw': True}, 'the undo writes the state of before: no verdict')
    c.eq(c.count('[data-planches] .pl-legend [data-layer=unreviewed]'), 1, 'the found tracks are back under their own row')
    # a page with no found tracks has no block
    pick('ils', 'LFXB')
    c.settle()
    c.eq(c.count('[data-planches] [data-tracks-block] [data-gesture]'), 0, 'an approach chart has no tracks to judge: no block')


@case('L1457', 'Cartes: the verdict on the tracks goes with the export — ONE count « reste à enregistrer » (calages and verdicts on the tracks), ONE label « Livrer mes verdicts », the button counts both and the list says the verdicts on the tracks; `written: 0` with `tracks: 1` is « Export enregistré », not « rien livré »; then the verdict is said in the export, and a calibration alone says calibration',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='SOG-0960 slice B: the ergonomist’s rule of 18 Dec 2026 (one count = toExport + tracks.toExport; written may be 0 when only the tracks are new)')
def l1457(c):
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    found = [{'id': 'cand-1', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x - 120, y - 60], [x, y], [x + 120, y - 60]]], 'arrows': []}]
    _open(c, candidates=found, ship=True)
    c.js(_PAINTER)
    key = lambda one, ad: f'[data-planches] [data-key="{SHA[one]}:1:{ad}"]'

    def back():      # on a phone the queue, with its line of the export, is behind « back »
        if c.width <= 760 and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')
    c.tap(key('vac', 'LFXA'))
    _plate_shown(c)
    block = '[data-planches] [data-tracks-block]'
    waiting, exported = '[data-planches] [data-ship-waiting]', '[data-planches] [data-ship-exported]'
    say = {'fr': ('1 verdict de tracés attend d’être livré.', 'Livrer mes verdicts', 'Enregistrer l’export (1)', 'Export enregistré.', '1 verdict de tracés dans l’export'),
           'en': ('1 track verdict is waiting to be delivered.', 'Deliver my verdicts', 'Save the export (1)', 'Export saved.', '1 track verdict in the export'),
           'de': ('1 Urteil zu Verläufen wartet auf die Lieferung.', 'Meine Urteile liefern', 'Export speichern (1)', 'Export gespeichert.', '1 Urteil zu Verläufen im Export'),
           'es': ('1 veredicto de trazados espera ser entregado.', 'Entregar mis veredictos', 'Guardar la exportación (1)', 'Exportación guardada.', '1 veredicto de trazados en la exportación')}[c.lang]
    c.until(f"!!document.querySelector('{block} [data-gesture=tracksGood]')", timeout=25000, what='the block of the tracks')
    c.eq(c.count(waiting), 0, 'nothing to deliver before the verdict')
    c.tap(f'{block} [data-gesture=tracksGood]')
    c.until('(window.__pl.trackWrites || []).length === 1', what='the verdict is written')
    back()
    c.until(f"!!document.querySelector('{waiting}')", what='the count follows the verdict on the tracks')
    c.eq(c.text(waiting), say[0], 'ONE count: the verdict on the tracks waits to be delivered')
    c.eq(c.text('[data-planches] [data-ship-open]'), say[1], 'the same label as always')
    _shot(c, 'L1457_compte_apres_un_verdict_de_traces_seul')
    c.tap('[data-planches] [data-ship-open]')
    c.until("!!document.querySelector('[data-planches] [data-ship-write]')", what='the list of what will be saved')
    c.eq(c.text('[data-planches] [data-ship-write]'), say[2], 'the button counts the verdict')
    c.eq(c.count('[data-planches] [data-ship-list] [data-ship-tracks]'), 1, 'the list says the verdict on the tracks, once')
    c.js("() => document.querySelector('[data-planches] [data-ship-write]').scrollIntoView({ block: 'center' })")
    _shot(c, 'L1457_verdict_a_enregistrer')
    c.tap('[data-planches] [data-ship-write]')
    c.until(f"!!document.querySelector('{exported}')", timeout=25000, what='the verdict is in the export')
    c.eq(c.count(waiting), 0, 'nothing waits any more')
    c.ok(say[4] in c.text(exported), c.text(exported), say[4], 'the verdict is said in the export')
    c.ok(any(n.startswith(say[3]) for n in c.js('window.__notes')), str(c.js('window.__notes')), say[3], 'saved, not « nothing delivered »')
    c.js("() => document.querySelector('[data-planches] [data-ship-exported]').scrollIntoView({ block: 'center' })")
    _shot(c, 'L1457_verdict_dans_l_export')
    # a calibration alone, after: the count says calibration, the verdict stays in the export
    c.tap(key('vac', 'LFXA'))
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=good]')
    c.until('window.__pl.writes.length === 1', what='the calibration is written')
    back()
    c.until(f"!!document.querySelector('{waiting}')", timeout=25000, what='the calibration waits')
    c.ok('tracés' not in c.text(waiting) and 'track' not in c.text(waiting) and 'Verläufe' not in c.text(waiting) and 'trazados' not in c.text(waiting), c.text(waiting), '', 'only the calibration waits')
    c.ok(say[4] in c.text(exported), c.text(exported), say[4], 'the verdict stays said in the export')


@case('L1458', 'Cartes: a calibration and a verdict on the tracks both new — ONE sentence for the two (« … et … attendent d’être livrés »), the button counts both, and the export writes both (`written: 1`, `tracks: 1`)',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='SOG-0960 slice B: one count; the gesture of the delivery writes both files')
def l1458(c):
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    found = [{'id': 'cand-1', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x - 120, y - 60], [x, y], [x + 120, y - 60]]], 'arrows': []}]
    _open(c, candidates=found, ship=True)
    c.js(_PAINTER)

    def back():      # on a phone the queue, with its line of the export, is behind « back »
        if c.width <= 760 and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    block, waiting, exported = '[data-planches] [data-tracks-block]', '[data-planches] [data-ship-waiting]', '[data-planches] [data-ship-exported]'
    both = {'fr': ('1 calage relu et 1 verdict de tracés attendent d’être livrés.', 'Enregistrer l’export (2)', '1 calage et 1 verdict de tracés dans l’export'),
            'en': ('1 proofread calibration and 1 track verdict are waiting to be delivered.', 'Save the export (2)', '1 calibration and 1 track verdict in the export'),
            'de': ('1 geprüfte Kalibrierung und 1 Urteil zu Verläufen warten auf die Lieferung.', 'Export speichern (2)', '1 Kalibrierung und 1 Urteil zu Verläufen im Export'),
            'es': ('1 calibración revisada y 1 veredicto de trazados esperan ser entregados.', 'Guardar la exportación (2)', '1 calibración y 1 veredicto de trazados en la exportación')}[c.lang]
    c.until(f"!!document.querySelector('{block} [data-gesture=tracksBad]')", timeout=25000, what='the block of the tracks')
    c.tap(f'{block} [data-gesture=tracksBad]')
    c.until('(window.__pl.trackWrites || []).length === 1', what='the verdict on the tracks is written')
    c.tap('[data-planches] [data-gesture=good]')
    c.until('window.__pl.writes.length === 1', what='the calibration is written')
    c.settle()
    back()
    c.eq(c.text(waiting), both[0], 'ONE sentence for the calibration and the verdict on the tracks')
    c.eq(c.count(waiting), 1, 'one line')
    c.tap('[data-planches] [data-ship-open]')
    c.until("!!document.querySelector('[data-planches] [data-ship-write]')", what='the list')
    c.eq(c.text('[data-planches] [data-ship-write]'), both[1], 'the button counts both')
    c.tap('[data-planches] [data-ship-write]')
    c.until(f"!!document.querySelector('{exported}')", timeout=25000, what='both are in the export')
    c.eq(c.count(waiting), 0, 'nothing waits any more')
    c.ok(both[2] in c.text(exported), c.text(exported), both[2], 'both are said in the export')
    c.js("() => document.querySelector('[data-planches] [data-ship-exported]').scrollIntoView({ block: 'center' })")
    _shot(c, 'L1458_les_deux_dans_l_export')


@case('L1459', 'Cartes: after « Annuler » on the note of a verdict on the tracks, the count « reste à enregistrer » is back to its value before the verdict — a return to the start leaves no verdict more to deliver; the same after a withdrawal undone (the previous verdict is back, counted again)',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='SOG-0960: the ergonomist’s bound of 18 Dec 2026 (the undo of a verdict on the tracks gives back the count of before)')
def l1459(c):
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    found = [{'id': 'cand-1', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x - 120, y - 60], [x, y], [x + 120, y - 60]]], 'arrows': []}]
    _open(c, candidates=found, ship=True)
    c.js(_PAINTER)
    key = f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]'
    block, waiting = '[data-planches] [data-tracks-block]', '[data-planches] [data-ship-waiting]'
    undo_word = {'fr': 'Annuler', 'en': 'Undo', 'de': 'Rückgängig', 'es': 'Deshacer'}[c.lang]

    def back():      # on a phone the queue, with its line of the count, is behind « back »
        if c.width <= 760 and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')

    def undo(writes):
        c.page.get_by_role('button', name=undo_word).first.click()
        c.until(f'(window.__pl.trackWrites || []).length === {writes}', what='the undo is written')
        c.settle()
    c.tap(key)
    _plate_shown(c)
    c.until(f"!!document.querySelector('{block} [data-gesture=tracksGood]')", timeout=25000, what='the block of the tracks')
    back()
    c.eq(c.count(waiting), 0, 'nothing waits at the start')
    c.tap(key)
    _plate_shown(c)
    c.tap(f'{block} [data-gesture=tracksGood]')
    c.until('(window.__pl.trackWrites || []).length === 1', what='the verdict is written')
    back()
    c.until(f"!!document.querySelector('{waiting}')", what='one verdict waits to be delivered')
    c.tap(key)
    _plate_shown(c)
    undo(2)
    back()
    c.eq(c.count(waiting), 0, 'after « Annuler »: back to the start, no verdict more to deliver')
    c.eq(c.count('[data-planches] [data-ship-open]'), 0, 'and no button to deliver')
    # a verdict, withdrawn by its gesture, then the withdrawal undone: the verdict is back, counted again
    c.tap(key)
    _plate_shown(c)
    c.tap(f'{block} [data-gesture=tracksBad]')
    c.until('(window.__pl.trackWrites || []).length === 3', what='the second verdict is written')
    c.tap(f'{block} [data-gesture=tracksWithdraw]')
    c.until('(window.__pl.trackWrites || []).length === 4', what='the withdrawal is written')
    back()
    c.eq(c.count(waiting), 0, 'withdrawn: nothing waits')
    c.tap(key)
    _plate_shown(c)
    undo(5)
    back()
    c.until(f"!!document.querySelector('{waiting}')", what='the withdrawal undone: the verdict waits again')
    c.eq(c.count(waiting), 1, 'one verdict, counted once')


@case('L1460', 'Cartes: the tracks found on a VAC page are the PAGE\'s — the sheet of the plan of the aerodrome shows none of them and offers no verdict on them, the page shows them with its block',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=False, night=False,
      rule='SOG-0947 and SOG-0960: the tracks are in points of the page, the plan is another sheet of the same page (identity (sha256, page, drawing))')
def l1460(c):
    if c.width < 1000:
        return
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    found = [{'id': 'cand-1', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x - 120, y - 60], [x, y], [x + 120, y - 60]]], 'arrows': []}]
    _open(c, cards=plan_cards(), pdf=plan_pdf(), candidates=found)
    c.tap('[data-planches] [data-chip=pending]')
    block = '[data-planches] [data-tracks-block] [data-gesture]'
    _pick_key(c, f'{SHA["vac"]}:1:LFXA', 'pending')
    _plate_shown(c)
    c.until(f"!!document.querySelector('{block}')", timeout=25000, what='the page has its block of the tracks')
    c.eq(c.count('[data-planches] .pl-legend [data-layer=unreviewed]'), 1, 'and its row of found tracks')
    _pick_key(c, f'{SHA["vac"]}:1:LFXA:plan', 'pending')
    _plate_shown(c)
    c.settle()
    c.eq(c.count(block), 0, 'the plan has no verdict on the tracks')
    c.eq(c.count('[data-planches] .pl-legend [data-layer=unreviewed]'), 0, 'and no row of found tracks')


@case('L1461', 'Cartes: on a phone the long title of the calibration of the plan (« écart au contrôle (seconde piste ou échelle graphique) ») wraps inside the panel and leaves the gestures of the verdict in the screen',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, phone=True, night=False,
      rule='the ergonomist, 18 December 2026 (SOG-0947): the title says where the gap is measured; at 390 it must not push the gestures out of the screen')
def l1461(c):
    if c.width > 500:
        return
    _open(c, cards=plan_cards(), ship=True, aids={'ground': {}, 'runwayBy': {}, 'runwaysBy': {'LFXA': plan_runway('LFXA')}}, pdf=plan_pdf())
    c.tap('[data-planches] [data-chip=pending]')
    _pick_key(c, f'{SHA["vac"]}:1:LFXA:plan', 'pending')
    _plate_shown(c)
    c.settle()
    # the page scrolls on a phone: every gesture can be brought into the screen and is then the element under its own centre (nothing covers it, the bottom bar included)
    got = c.js("""() => { const f = document.querySelector('[data-planches] .pl-fact strong'), r = f.getBoundingClientRect(),
      g = [...document.querySelectorAll('[data-planches] [data-gesture]')].map(x => { x.scrollIntoView({ block: 'center' }); const b = x.getBoundingClientRect(), t = document.elementFromPoint((b.left + b.right) / 2, (b.top + b.bottom) / 2);
        return { name: x.dataset.gesture, reachable: b.top >= 0 && b.bottom <= innerHeight && (t === x || x.contains(t)) } });
      return { fact: f.textContent, lines: Math.round(r.height / parseFloat(getComputedStyle(f).lineHeight)), left: Math.round(r.left), right: Math.round(r.right), w: innerWidth, gestures: g } }""")
    c.ok(got['left'] >= 0 and got['right'] <= got['w'], str(got), 'the title stays inside the width of the screen')
    c.ok(len(got['gestures']) >= 3 and all(x['reachable'] for x in got['gestures']), str(got), 'every gesture can be brought into the screen and nothing covers it')
    _shot(c, 'L1461_plan_titre')


@case('L1462', 'Cartes: the symbols that the calibration on named points left out are said under the state with the reason of each in brackets, grouped by reason, the scale break first — « Points écartés : ANG, LUGEN (au-delà d’une rupture d’échelle) ; RZ802 (en désaccord avec les autres) » (one point in all: « Point écarté »; a reason the screen does not know: the names without brackets, never a code), nothing for another method or when none was left out',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=True, night=False,
      rule='the ergonomist, 18 December 2026 (SOG-0963): the points left out are seen in Maintenance › Cartes with their reason; AeroDB `facts.dropped` (1 to 8 names) and `facts.droppedWhy` { name: scale-break | contradicts }')
def l1462(c):
    one, many = {'fr': ('Point écarté\u202f: ', 'Points écartés\u202f: '), 'en': ('Point left out: ', 'Points left out: '), 'de': ('Ausgelassener Punkt: ', 'Ausgelassene Punkte: '),
                 'es': ('Punto descartado: ', 'Puntos descartados: ')}[c.lang]
    scale, odd = {'fr': ('au-delà d’une rupture d’échelle', 'en désaccord avec les autres'), 'en': ('beyond a scale break', 'at odds with the others'),
                  'de': ('hinter einer Maßstabsunterbrechung', 'im Widerspruch zu den anderen'), 'es': ('más allá de una ruptura de escala', 'en desacuerdo con los demás')}[c.lang]
    sep = '\u202f; ' if c.lang == 'fr' else '; '
    facts = lambda **k: {'turn': 0.3, 'bias': [0.1, 0.2], 'metres': 30, 'miss': 1.2, **k}
    cs = cards()
    # AeroDB gives the names on the card itself, for every status (`dropped` and `droppedWhy`, always together); a calibration on points copies them into `facts`
    # the order of the names is that of the contract; the reasons are grouped, the scale break first, whatever the order of the names
    why0 = {'RZ802': 'contradicts', 'ANG': 'scale-break', 'LUGEN': 'scale-break'}
    cs[0].update(method='points', controlled=True, residualPt=1.3, points=5, dropped=['RZ802', 'ANG', 'LUGEN'], droppedWhy=why0,
                 facts=facts(dropped=['RZ802', 'ANG', 'LUGEN'], droppedWhy=why0))            # the copy in `facts` is not said a second time
    cs[1].update(method='points', controlled=True, residualPt=0.9, points=4, dropped=['ANG'], droppedWhy={'ANG': 'contradicts'}, facts=facts())
    # AeroDB refuses a card whose names are not codes of 2 to 8 letters or figures; the eight names of the contract are all said
    cs[3].update(method='points', controlled=True, residualPt=0.8, points=4, dropped=['AB', 'CD', 'EF', 'GH', 'IJ', 'KL', 'MN', 'OP'],
                 droppedWhy=dict.fromkeys(['AB', 'CD', 'EF', 'GH', 'IJ', 'KL', 'MN', 'OP'], 'scale-break'), facts=facts())
    # a page that is NOT calibrated: too few points remain once those beyond a scale break are left out; the names of the ones left out are said under its cause
    cs[5].update(status='uncalibrated', cause='scale-break', dropped=['ANG', 'LUGEN'], droppedWhy={'ANG': 'scale-break', 'LUGEN': 'scale-break'})
    cs[4].update(method='points', controlled=True, residualPt=0.7, points=4, facts=facts())
    _open(c, cards=cs)
    lines = lambda: [x for x in c.js("[...document.querySelectorAll('[data-planches] .pl-fact span')].map(s => s.textContent)") if x.startswith((one, many))]
    pick = lambda key, chip='pending': (c.tap('[data-planches] [data-back]') if c.width <= 760 and c.shown('[data-planches] [data-back]') else None, _pick_key(c, key, chip))
    pick(f'{SHA["vac"]}:1:LFXA')
    c.eq(lines(), [many + f'ANG, LUGEN ({scale}){sep}RZ802 ({odd})'], 'two reasons: the names grouped by reason, the scale break first, the reason in brackets, a semicolon between the groups')
    _shot(c, 'L1462_points_ecartes')
    pick(f'{SHA["rnav"]}:1:LFXA')
    c.eq(lines(), [one + f'ANG ({odd})'], 'one point in all: the singular, and its reason')
    pick(f'{SHA["vacb"]}:1:LFXB')
    c.eq(lines(), [many + f'AB, CD, EF, GH, IJ, KL, MN, OP ({scale})'], 'the eight names of the contract, all said, one reason said once')
    pick(f'{SHA["sid"]}:1:LFXC')
    c.eq(lines(), [], 'a calibration on named points that left none out says nothing')
    pick(f'{SHA["ils"]}:1:LFXB')
    c.eq(lines(), [], 'another method says nothing of the points')
    pick(f'{SHA["star"]}:1:LFXD', 'uncalibrated')
    c.eq(lines(), [many + f'ANG, LUGEN ({scale})'], 'a page not calibrated says the names left out too, with their reason')
    # a reason that the screen does not know (AeroDB refuses it today, so it is given to the model itself): the names without brackets, never a code
    said = c.js("""async lang => { const at = n => performance.getEntriesByType('resource').map(e => e.name).find(u => u.includes(n));
      const [M, X] = await Promise.all([import(at('/planches_model.js')), import(at('/planches_texts.js'))]);
      const i = ['fr', 'en', 'de', 'es'].indexOf(lang), t = row => row[i];
      const line = extra => M.factOf({ status: 'pending', method: 'points', controlled: true, residualPt: 1, points: 4, facts: { turn: 0, bias: [0, 0], metres: 30, miss: 1 }, ...extra }, t, X.TXP, lang)
        .sub.filter(s => /ANG/.test(s));
      return { unknown: line({ dropped: ['ANG', 'LUGEN'], droppedWhy: { ANG: 'scale-break', LUGEN: 'new-reason' } }), only: line({ dropped: ['ANG'], droppedWhy: { ANG: 'new-reason' } }),
        none: line({ dropped: ['ANG', 'LUGEN'] }) } }""", c.lang)
    c.eq(said['unknown'], [many + f'ANG ({scale}){sep}LUGEN'], 'a known reason in brackets, the unknown one without brackets and without its code')
    c.eq(said['only'], [one + 'ANG'], 'an unknown reason alone: the name, no brackets, no code')
    c.eq(said['none'], [many + 'ANG, LUGEN'], 'a card without `droppedWhy`: the names, no brackets')


@case('L1463', 'Cartes: the address names the sheet of the plan (&drawing=plan, the link of the Map): the plan of the page is chosen, not the page; without it the page; a value other than « plan » is the page; a plan that is not in the queue says so and leaves the airfield',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='SOG-0961 with Features, 18 December 2026: `&icao=&sha=&page=&drawing=plan`; one address form for the page and for its plan')
def l1463(c):
    vac, vacb = SHA['vac'], SHA['vacb']
    cur = lambda: c.js("""() => ({ key: document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key, q: document.querySelector('[data-planches] [data-q]').value,
      chip: document.querySelector('[data-planches] [data-chip][aria-pressed=true]')?.dataset.chip })""")
    _open(c, cards=plan_cards(), pdf=plan_pdf(), path=f'data?view=planches&icao=LFXA&sha={vac}&page=1&drawing=plan')
    got = cur()
    c.eq((got['q'], got['key']), ('LFXA', f'{vac}:1:LFXA:plan'), 'the plan of the page is chosen, with its airfield')
    _open(c, cards=plan_cards(), pdf=plan_pdf(), path=f'data?view=planches&icao=LFXA&sha={vac}&page=1')
    c.eq(cur()['key'], f'{vac}:1:LFXA', 'without `drawing`: the page')
    _open(c, cards=plan_cards(), pdf=plan_pdf(), path=f'data?view=planches&icao=LFXA&sha={vac}&page=1&drawing=map')
    c.eq(cur()['key'], f'{vac}:1:LFXA', 'a value other than « plan » is the page, not an error')
    # a plan with no calibration is under its own chip, chosen as it is
    _open(c, cards=plan_cards(), pdf=plan_pdf(), path=f'data?view=planches&icao=LFXB&sha={vacb}&page=1&drawing=plan')
    got = cur()
    c.eq((got['key'], got['chip']), (f'{vacb}:1:LFXB:plan', 'uncalibrated'), 'a plan not calibrated: its chip, its sheet')
    # a plan that is not in the queue (the page has none): the airfield, and the note that says it
    _open(c, cards=[x for x in plan_cards() if not x.get('drawing')], pdf=plan_pdf(), path=f'data?view=planches&icao=LFXA&sha={vac}&page=1&drawing=plan')
    got = cur()
    c.eq(got['q'], 'LFXA', 'the airfield stays')
    c.ok(got['key'] != f'{vac}:1:LFXA:plan', str(got), 'no plan is chosen where the queue has none')
    if c.lang == 'fr':
        c.until("/La carte demandée n’est pas dans la file de ce poste\u202f: voici les cartes de LFXA\\./.test(document.body.textContent)", what='the note says that the chart is not in the queue')


@case('L1466', 'Cartes: a page not calibrated because too few named points remain once those beyond a scale break are left out says it in the words of the ergonomist — « Non calée : trop peu de points nommés restent, une fois écartés ceux qui sont au-delà d’une rupture d’échelle. » — not the sentence of « points-disagree », which would be false here: the ones that remain agree',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 18 December 2026 (SOG-0963 and the scale break): cause `scale-break`, AeroDB raises it after leaving out the points beyond a zigzag')
def l1466(c):
    if c.width < 1000:
        return
    short = {'fr': 'trop peu de points', 'en': 'too few points', 'de': 'zu wenige Punkte', 'es': 'muy pocos puntos'}[c.lang]
    long = {'fr': 'Non calée\u202f: trop peu de points nommés restent, une fois écartés ceux qui sont au-delà d’une rupture d’échelle.',
            'en': 'Not calibrated: too few named points remain once those beyond a scale break are left out.',
            'de': 'Nicht kalibriert: zu wenige benannte Punkte bleiben, wenn die Punkte hinter einer Maßstabsunterbrechung ausgelassen sind.',
            'es': 'Sin calibrar: quedan muy pocos puntos nombrados una vez descartados los que están más allá de una ruptura de escala.'}[c.lang]
    cs = cards()
    cs[0] = card('vac', 'LFXA', 'VAC', 'uncalibrated', cause='scale-break')
    _open(c, cards=cs)
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.ok(short + ' · ' in c.js(_LIST)['words'], str(c.js(_LIST)['words']), 'the line of the list says it in a few words, then the separator of the link « Caler à la main » that every page without calibration has (K2380)')
    c.tap('[data-planches] [data-key="' + SHA['vac'] + ':1:LFXA"]')
    c.until("!!document.querySelector('[data-planches] [data-side] .pl-fact')", what='the line of fact')
    c.eq(c.text('[data-planches] [data-side] .pl-fact strong'), long, 'the sentence of the cause, not the one of « points-disagree »')


_CURVES = """(() => { window.__curves = 0; window.__arrows = []; const P = CanvasRenderingContext2D.prototype, q = P.quadraticCurveTo, m = P.moveTo, k = P.stroke;
  let from = null, cur = null;                       // the start of the curve being drawn, and the curve waiting for its stroke
  P.moveTo = function (...a) { from = a; return m.apply(this, a) };
  P.quadraticCurveTo = function (...a) { window.__curves++; cur = { s: from, c: a.slice(0, 2), e: a.slice(2) }; return q.apply(this, a) };
  // the stroke of the ink (2.6 px: the canvas keeps a width as a float, so it is compared with a margin), not the one of the edging of the background
  P.stroke = function () { if (cur && Math.abs(this.lineWidth - 2.6) < 0.01) { window.__arrows.push({ ...cur, ink: this.strokeStyle }); cur = null } return k.apply(this, arguments) } })()"""


def _vac_hands(*rows, rotary=()):
    """An answer of vacCircuits: rows (runway, verdict, hands) — what the Map reads on the VAC of the workstation; `rotary`: [(runway, hand)] read on a line of helicopters."""
    out = {'state': 'ok', 'cycle': '2026-11-26', 'outdated': False, 'pages': 2, 'read': 2, 'unread': [],
           'runways': [{'runway': r[0], 'verdict': r[1], 'hands': r[2], 'proof': None, 'why': [], 'check': 'recoupee'} for r in rows]}
    if rotary:
        out['rows'] = [{'runway': r, 'hand': h, 'family': 'rotary'} for r, h in rotary]
    return out


@case('L1464', 'Cartes: under a VAC, the layer « Main du tour de piste » — the arrow of the hand read on the VAC, drawn by the painter of the Map beside the runway that THIS screen draws, never without that runway; a box to tick, nothing under another kind of chart or with no hand read',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 18 December 2026 (SOG-0958): the hands of the circuit in Maintenance › Cartes with the one painter of the Map (drawHandArrows, SOG-0958 bis, no state of the Map); the user, 14 December 2026: never an arrow where the runway is not drawn')
def l1464(c):
    if c.width < 1000:
        return
    words = {'fr': 'Main du tour de piste', 'en': 'Circuit hand', 'de': 'Platzrundenrichtung', 'es': 'Mano del circuito'}[c.lang]
    vac = _vac_hands(('09', 'md', ['MD']), ('27', 'mg', ['MG']))     # the circuit of the invented plate is to the south: 09 right hand, 27 left hand
    both = {'runwaysBy': {'LFXA': plan_runway('LFXA'), 'LFXB': plan_runway('LFXB')}}
    c.page.add_init_script(_CURVES)
    _open(c, cards=plan_cards(), pdf=plan_pdf(), aids=both, vac={'LFXA': vac, 'LFXB': _vac_hands(('09', 'unread', []))})
    box = '[data-planches] .pl-legend [data-layer=hands]'
    curves = lambda: c.js('window.__curves')
    # the page of the VAC: the hand read, its row in the legend, its arrow on the sheet
    _pick_key(c, f'{SHA["vac"]}:1:LFXA', 'pending')
    _plate_shown(c)
    c.until(f"!!document.querySelector('{box}')", timeout=25000, what='the row of the hands in the legend')
    c.eq(c.js(f"document.querySelector('{box}').closest('label').textContent.trim()"), words, 'the words of the Map: the hand of the circuit')
    c.eq(c.js(f"document.querySelector('{box}').checked"), True, 'lit at the start: it helps to see the page against the circuit')
    c.until('window.__curves > 0', timeout=15000, what='the painter draws the arrow')
    # the box puts it out and back
    c.tap(box)
    c.settle()
    c.js('window.__curves = 0')
    c.tap('[data-planches] [data-layer=vfr]')       # any repaint of the sheet
    c.tap('[data-planches] [data-layer=vfr]')
    c.settle()
    c.eq(curves(), 0, 'the box off: no arrow is drawn')
    c.tap(box)
    c.until('window.__curves > 0', timeout=15000, what='the box on: the arrow is back')
    _shot(c, 'L1464_main')
    # a hand not read (a runway « non lue »): no layer, no empty box
    _pick_key(c, f'{SHA["vacb"]}:1:LFXB', 'pending')
    _plate_shown(c)
    c.eq(c.count(box), 0, 'a VAC whose hand is not read has no layer')
    # the plan of the aerodrome is another sheet: a ground chart, no hands
    _pick_key(c, f'{SHA["vac"]}:1:LFXA:plan', 'pending')
    _plate_shown(c)
    c.eq(c.count(box), 0, 'the plan of the aerodrome has no hands')


@case('L1467', 'Cartes: the arrow of the hand is on the side of its hand ON THE SCREEN OF THE SHEET (not mirrored, not turned): 09 right hand and 27 left hand are both to the south of an east-north-east runway, each arrow comes in at the threshold of its runway; one runway read, one arrow; the sample of the legend has the ink of the family — black for an aeroplane, green for a helicopter line (VACH)',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 18 December 2026 (SOG-0958): the painter serves here in another frame than the Map\'s — the arrow keeps the side of the hand, one arrow per runway read, and the sample follows traceColor')
def l1467(c):
    if c.width < 1000:
        return
    both = {'runwaysBy': {'LFXA': plan_runway('LFXA')}}
    BACK = 28                                        # the place of the tip behind the threshold (circuits.js): the threshold is found again from the arrow

    def arrows():
        """The arrows of the sheet, each once (a repaint draws them again): the threshold it comes in at, found from its tip and its direction, and where it starts."""
        out = {}
        for x in c.js('window.__arrows'):
            (ex, ey), (cx, cy), (sx, sy) = x['e'], x['c'], x['s']
            d = ((ex - cx) ** 2 + (ey - cy) ** 2) ** .5
            p = (round(ex + (ex - cx) / d * BACK), round(ey + (ey - cy) / d * BACK))
            out[(p, round(sx), round(sy))] = x['ink']
        return sorted((p, (sx, sy), ink) for (p, sx, sy), ink in out.items())
    # an aeroplane: 09 right hand, 27 left hand — both to the south of the runway, which rises to the east
    c.page.add_init_script(_CURVES)
    _open(c, cards=plan_cards(), pdf=plan_pdf(), aids=both, vac={'LFXA': _vac_hands(('09', 'md', ['MD']), ('27', 'mg', ['MG']))})
    _pick_key(c, f'{SHA["vac"]}:1:LFXA', 'pending')
    _plate_shown(c)
    c.until('window.__arrows.length >= 2', timeout=25000, what='the two arrows of the sheet')
    c.js('window.__arrows = []')
    c.tap('[data-planches] [data-layer=vfr]')       # a repaint of the sheet gives every line again
    c.tap('[data-planches] [data-layer=vfr]')
    c.until('window.__arrows.length >= 2', timeout=15000, what='the arrows again')
    got = arrows()
    c.eq(len(got), 2, 'one arrow per runway read: the two thresholds, one arrow each')
    (west, _, _), (east, _, _) = got
    # the map of the sheet is north up: the 09 threshold (south-west of the base) is the lower left one, the 27 threshold the upper right one
    c.ok(west[0] < east[0] and west[1] > east[1], str((west, east)), 'the sheet is north up: the 09 end is left and below the 27 end (the y of the screen grows downwards)')
    for p, (sx, sy), _ in got:
        line_y = west[1] + (east[1] - west[1]) * (sx - west[0]) / (east[0] - west[0])
        c.ok(sy > line_y, str((p, (sx, sy), line_y)), 'the circuit is to the south: the arrow starts below the line of the runway on the screen, at 09 (right hand) as at 27 (left hand)')
    c.eq(c.js("getComputedStyle(document.querySelector('[data-planches] .pl-legend i[data-k=hands]')).backgroundColor"), 'rgb(17, 17, 17)', 'the sample of the legend: the ink of an aeroplane')
    # a line of helicopters (the VACH): the arrow and its sample are green
    c.page.add_init_script(_CURVES)
    _open(c, cards=plan_cards(), pdf=plan_pdf(), aids=both, vac={'LFXA': _vac_hands(('09', 'md', ['MD']), rotary=[('09', 'MD')])})
    _pick_key(c, f'{SHA["vac"]}:1:LFXA', 'pending')
    _plate_shown(c)
    c.until('window.__arrows.length >= 1', timeout=25000, what='the arrow of the helicopter line')
    c.eq({ink for _, _, ink in arrows()}, {'#2e7d32'}, 'the ink of the arrow: the green of the helicopters, the table of the tracks')
    c.eq(c.js("getComputedStyle(document.querySelector('[data-planches] .pl-legend i[data-k=hands]')).backgroundColor"), 'rgb(46, 125, 50)', 'the sample of the legend follows the family: green')
    c.eq(len(arrows()), 1, 'only 09 is read: one arrow, none at the 27 threshold')
    _shot(c, 'L1467_mains_vach')


@case('L1465', 'Cartes: never an arrow of hand where the runway is not drawn — a VAC whose runway has one threshold only in the base draws no arrow and offers no box',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=False, night=False,
      rule='the user, 14 December 2026: « jamais de flèche quand la piste n\'est pas dessinée »; the painter has no arrow without the two thresholds of a runway it is given')
def l1465(c):
    if c.width < 1000:
        return
    one = plan_runway('LFXA')[:1]
    c.page.add_init_script(_CURVES)
    _open(c, cards=plan_cards(), pdf=plan_pdf(), aids={'runwaysBy': {'LFXA': one}}, vac={'LFXA': _vac_hands(('09', 'mg', ['MG']))})
    _pick_key(c, f'{SHA["vac"]}:1:LFXA', 'pending')
    _plate_shown(c)
    c.page.wait_for_timeout(1500)
    c.eq(c.count('[data-planches] .pl-legend [data-layer=hands]'), 0, 'a runway with one threshold: no layer')
    c.eq(c.js('window.__curves'), 0, 'and no arrow')


@case('L1468', 'VAC workbench (tools/report-vfr): the two places that open a PDF with pypdfium2 — the preview of the workbench server and the previews of the assembler — check the version of the library against its security floor BEFORE the first import, and leave by the fixed sentence when it is under, over or absent; nothing is imported then',
      'L', tags=('tools', 'security'), static=True,
      rule='Q-0388 (Sécurisation, SOG-0754): « branche ces fichiers sur pdf_guard.check_library avant leur premier import de pypdfium2 »')
def l1468(c):
    import subprocess
    import sys
    from lib import ROOT
    tools = ROOT / 'tools'
    # the two entries, run in a process of their own with the version of the library faked (importlib.metadata), as the other tools of the family are judged
    code = r'''
import importlib.metadata as M, json, sys, tempfile
sys.path[:0] = [sys.argv[1], sys.argv[1] + "/report-vfr"]
have = sys.argv[2]
def fake(name):
    if have == "absent":
        raise M.PackageNotFoundError(name)
    return have
M.version = fake
which = sys.argv[3]
out = {}
try:
    if which == "server":
        import vac_server
        vac_server._render_preview(sys.argv[4], 1)
    else:
        import vac_parser
        vac_parser.render_previews({"sources": {"VAC": {"file": sys.argv[4]}}}, {"vac": {"charts": {"VAC": {"pages": [{"image": "a.png", "pdfPage": 1}]}}}}, tempfile.gettempdir())
except SystemExit as e:
    out["exit"] = e.code
except BaseException as e:
    out["error"] = type(e).__name__
out["imported"] = "pypdfium2" in sys.modules
print(json.dumps(out))
'''
    sys.path.insert(0, str(tools))
    import pdf_guard as G
    sentence = lambda state: G.library_sentence('pypdfium2', state)

    def play(have, which):
        r = subprocess.run([sys.executable, '-I', '-c', code, str(tools), have, which, str(ROOT / 'nothing.pdf')], capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {'stderr': r.stderr[-300:]}
    for which in ('server', 'parser'):
        for have, state in (('5.14.0', 'old'), ('6.0.0', 'new'), ('absent', 'missing')):
            got = play(have, which)
            c.eq(got, {'exit': sentence(state), 'imported': False}, f'{which} with pypdfium2 {have}: the fixed sentence, nothing imported', what=f'{which} {have}')
    # and in the text: the check comes before the first import of the library, in each of the two files
    for rel in ('tools/report-vfr/vac_server.py', 'tools/report-vfr/vac_parser.py'):
        text = (ROOT / rel).read_text(encoding='utf-8')
        check, first = text.find("check_library('pypdfium2'"), text.find('import pypdfium2')
        c.ok(0 <= check < first, f'{rel}: check at {check}, first import at {first}', f'{rel} checks pypdfium2 before importing it', what=rel)


@case('L1425', 'Cartes: the opacity slider is the COMMON component of the frame (frame/lib/opacity_slider.js): « Planche » 55 % at the start, 10 % to 100 % by 5 %, a name for the screen reader; without label when none is given; the value written in the language of the screen',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=False, night=False,
      rule='the relay of 16 Dec 2026 (the ergonomist, on a word of the user): the slider of the plate becomes a common component that the Carte calls too')
def l1425(c):
    if c.width < 1000:
        return
    _open(c)
    c.tap('[data-planches] [data-chip=pending]')
    c.tap(f'[data-planches] [data-key="{SHA["ils"]}:1:LFXB"]')
    _plate_shown(c)
    c.until("!!document.querySelector('[data-planches] .sog-opacity:not([hidden])')", what='the slider of the plate')
    got = c.js("""(() => { const e = document.querySelector('[data-planches] .sog-opacity'), r = e.querySelector('input');
      return { label: e.querySelector('span')?.textContent || '', out: e.querySelector('output').textContent, min: r.min, max: r.max, step: r.step, name: r.getAttribute('aria-label'), value: r.value, place: e.classList.contains('pl-opacity') } })()""")
    c.eq((got['min'], got['max'], got['step'], got['value'], got['place']), ('10', '100', '5', '55', True), 'range 10 to 100 by 5, 55 at the start, the place is the caller\'s')
    c.ok(re.fullmatch(r'55[\u202f\u00a0]?%', got['out']) is not None, got['out'], 'the value is written as the language writes a percentage (a no-break space in fr, de and es, none in en)')
    c.ok(bool(got['name']) and bool(got['label']), str(got), 'a label and a name for the screen reader')
    solo = c.js("""(async () => { const m = await import(new URL('/frame/lib/opacity_slider.js', location.href).href), h = document.createElement('div'); document.body.append(h);
      const seen = []; const o = m.opacitySlider(h, { name: 'Test', lang: 'fr', onChange: v => seen.push(v) }); const r = h.querySelector('input');
      const before = { spans: h.querySelectorAll('span').length, start: m.START_OPACITY, value: o.value() };
      o.set(.02); const low = o.value(); r.value = '80'; r.dispatchEvent(new Event('input')); const after = [o.value(), seen]; h.remove(); return { before, low, after } })()""")
    c.eq((solo['before']['spans'], solo['before']['start'], solo['before']['value']), (0, .55, .55), 'without label: no word; the start value is the exported constant')
    c.eq(solo['low'], .1, 'never under 10 %')
    c.eq(solo['after'], [.8, [.8]], 'onChange tells the value at each gesture, never at the mount')


@case('L1426', 'Cartes: « Ajuster la planche » — the gestures and the keys: on the chart the pointer moves it and the wheel scales it (2 %, 0.2 % with Shift), off it they move the view (Space held: the view anywhere), the cursor says it before the click; the arrows move it by 1 px (Shift: 10), + and − scale it; three groups of 44 px buttons with their title, filled triangles in a cross, in the right column, between the scale line and « Enregistrer ce calage »; held, a button repeats',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist’s decisions of 16 Dec 2026 on the words of the user: shortcuts and mouse, buttons off the rectangle, filled triangles')
def l1426(c):
    _open(c, ship=True)  # the plan of delivery is answered: the capture says nothing about a bench that does not answer
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel')
    c.settle()
    fr = c.lang == 'fr'
    poly = lambda: c.js("document.querySelector('[data-planches] .pa-layer polygon').getAttribute('points').split(' ').map(p => p.split(',').map(Number))")
    width = lambda q: math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1])
    runway = lambda: c.js("(() => { const p = [...document.querySelectorAll('[data-planches] .pl-vfr')].map(e => e.getBoundingClientRect()); return [Math.round(p[0].x), Math.round(p[0].y)] })()")
    scale = lambda: c.text('[data-planches] [data-scale]')

    def still():
        # the map glides on after a drag: a wheel sent then is held by MapLibre and never zooms. Three reads alike: the view stands still
        seen = [runway()]
        for _ in range(60):
            c.wait(150)
            seen.append(runway())
            if len(seen) >= 3 and seen[-1] == seen[-2] == seen[-3]:
                return seen[-1]
        c.ok(False, str(seen[-3:]), 'the view comes to rest')
        return seen[-1]

    # the buttons: three groups with their title, 44 px keys, a name and a tooltip (the same), SVG icons, no row of eight under the map
    got = c.js("""(() => { const q = s => [...document.querySelectorAll('[data-planches] ' + s)];
      const side = document.querySelector('[data-planches] [data-side]'), kids = [...side.querySelectorAll('[data-scale], [data-keys], [data-save]')].map(e => e.hasAttribute('data-scale') ? 'scale' : e.hasAttribute('data-keys') ? 'keys' : 'save');
      return { groups: q('[data-keys] .pl-keytitle').map(e => e.textContent), keys: q('[data-keys] [data-step]').map(b => { const r = b.getBoundingClientRect(); return [b.dataset.step, Math.round(r.width), Math.round(r.height), b.getAttribute('aria-label') === b.title && !!b.title, !!b.querySelector('svg'), b.textContent.trim()] }),
        filled: q('[data-keys] .pl-cross svg').map(s => s.getAttribute('fill')), old: q('[data-steps]').length, order: kids, help: (q('.pl-help')[0] || {}).textContent } })()""")
    c.eq(len(got['groups']), 3, 'three groups, each with its small title')
    if fr:
        c.eq(got['groups'], ['Déplacer', 'Échelle', 'Rotation'], 'the titles of the groups')
        c.eq(got['help'], 'Sur la planche\u202f: vos gestes la déplacent. Hors de la planche\u202f: ils déplacent la vue.', 'the line of help')
    c.eq(sorted(k[0] for k in got['keys']), sorted(['up', 'down', 'left', 'right', 'smaller', 'bigger', 'ccw', 'cw']), 'eight keys')
    c.ok(all(k[1] >= 44 and k[2] >= 44 and k[3] and k[4] and k[5] == '' for k in got['keys']), str(got['keys']), 'each key is 44 px, has its name = its tooltip and an SVG icon, no character')
    c.eq(got['filled'], ['currentColor'] * 4, 'the four moves are FILLED triangles')
    c.eq((got['old'], got['order']), (0, ['scale', 'keys', 'save']), 'the old row of eight is gone; the keys sit between the scale line and « Enregistrer ce calage »')
    # the legend stays in the column while the chart is adjusted (under « Annuler »), with the boxes
    c.ok(c.count('[data-planches] [data-side] .pl-legend li') >= 2, str(c.count('[data-planches] [data-side] .pl-legend li')), 'the legend stays under « Annuler » while the chart is adjusted')
    c.ok(c.shown('[data-planches] [data-side] .pl-help'), 'help', 'the line of help is shown, on a phone too (the new sentence is as true for a finger as for a wheel)')
    _shot(c, 'L1426_boutons')
    if c.width < 1000:
        return
    box = c.box('[data-planches] [data-mapbox]')
    cx, cy = box['x'] + box['w'] / 2, box['y'] + box['h'] / 2
    ox, oy = box['x'] + 10, box['y'] + box['h'] / 2
    cursor = lambda: c.js("getComputedStyle(document.querySelector('[data-planches] [data-mapbox] canvas')).cursor")
    hot = lambda: c.js("getComputedStyle(document.querySelector('[data-planches] .pa-layer polygon')).strokeWidth")
    # the cursor says it before the click
    c.page.mouse.move(cx, cy)
    c.wait(100)
    c.eq((cursor(), hot()), ('move', '4px'), 'on the chart: « move » and the frame thickens')
    c.page.mouse.move(ox, oy)
    c.wait(100)
    c.eq((cursor(), hot()), ('grab', '2px'), 'off the chart: the hand, the frame thin')
    # off the chart: the drag moves the view (the chart goes with the map: a point of the base moves, the scale does not change)
    s0, p0, m0 = scale(), poly(), runway()
    c.page.mouse.move(ox, oy)
    c.page.mouse.down()
    c.page.mouse.move(ox + 30, oy + 20, steps=5)
    c.page.mouse.up()
    m1 = still()
    p1 = poly()
    # the map keeps a little inertia after the release: the distance is « at least the drag », and the chart and the base move TOGETHER
    dx, dy = p1[0][0] - p0[0][0], p1[0][1] - p0[0][1]
    c.ok(dx >= 25 and dy >= 15, str((p0[0], p1[0])), 'off the chart a drag moves the whole view')
    c.ok(abs((m1[0] - m0[0]) - dx) < 3 and abs((m1[1] - m0[1]) - dy) < 3, str((m0, m1, dx, dy)), 'a point of the base moved with the chart: the map moved, the chart is still on it')
    c.eq(scale(), s0, 'the chart itself did not change')
    # the wheel off the chart zooms the view (map and chart together)
    w0 = width(poly())
    c.page.mouse.move(ox + 40, oy)
    c.page.mouse.wheel(0, -200)
    c.until("""w => { const q = document.querySelector('[data-planches] .pa-layer polygon').getAttribute('points').split(' ').map(p => p.split(',').map(Number));
      return Math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1]) > w }""", arg=w0 * 1.05, timeout=6000, what='off the chart the wheel zooms the view')
    c.eq(scale(), s0, 'the scale of the chart is the same')
    # Space held: the view, wherever the cursor is (the zoom has ended)
    m2 = still()
    c.page.mouse.move(cx, cy)
    c.page.keyboard.down(' ')
    c.page.mouse.down()
    c.page.mouse.move(cx + 25, cy + 10, steps=5)
    c.page.mouse.up()
    c.page.keyboard.up(' ')
    m3 = still()
    c.ok(m3[0] - m2[0] >= 20, str((m2, m3)), 'Space held: the drag on the chart moves the view')
    # on the chart: the wheel scales it (2 % a notch, 0.2 % with Shift), the map does not move: measured at ZERO, once the easing of the drag before has ended
    mark = m3
    c.page.mouse.move(cx, cy)
    a = width(poly())
    c.page.mouse.wheel(0, -100)
    c.wait(250)
    b = width(poly())
    c.ok(1.015 < b / a < 1.025, str((a, b)), 'on the chart a notch scales it by 2 %')
    c.page.keyboard.down('Shift')
    c.page.mouse.wheel(0, -100)
    c.page.keyboard.up('Shift')
    c.wait(250)
    d = width(poly())
    c.ok(1.001 < d / b < 1.004, str((b, d)), 'with Shift, by 0.2 %')
    c.eq(runway(), mark, 'the map did not move')
    # the keys: arrows move by one pixel, ten with Shift ; + and − scale it ; nothing for the rotation, nothing for Enter and Escape
    q0 = poly()
    c.page.keyboard.press('ArrowRight')
    c.wait(100)
    q1 = poly()
    c.ok(abs(q1[0][0] - q0[0][0] - 1) < .3, str((q0[0], q1[0])), 'an arrow moves the chart by one pixel')
    c.page.keyboard.press('Shift+ArrowDown')
    c.wait(100)
    q2 = poly()
    c.ok(abs(q2[0][1] - q1[0][1] - 10) < .5, str((q1[0], q2[0])), 'Shift: ten times more')
    c.page.keyboard.press('+')
    c.wait(100)
    wa = width(poly())
    c.ok(1.0015 < wa / width(q2) < 1.0025, str((width(q2), wa)), '« + » scales by 0.2 %')
    c.page.keyboard.press('-')
    c.wait(100)
    c.ok(abs(width(poly()) - width(q2)) < .05, '', '« − » takes it back')
    # the top row keeps the fine step, with Shift too (« + » needs Shift on many keyboards, Shift + « − » types a « 6 » on a French one); ×10 goes through Shift + numeric keypad
    w1 = width(poly())
    c.page.keyboard.press('Shift+Equal')
    c.wait(100)
    c.ok(1.0015 < width(poly()) / w1 < 1.0025, str((w1, width(poly()))), 'Shift + « + » of the top row is still the fine step')
    c.page.keyboard.press('-')
    c.wait(100)
    w2 = width(poly())
    c.page.keyboard.press('Shift+NumpadAdd')
    c.wait(100)
    c.ok(1.018 < width(poly()) / w2 < 1.022, str((w2, width(poly()))), 'Shift + « + » of the numeric keypad is ten times more')
    c.page.keyboard.press('Shift+NumpadSubtract')
    c.wait(100)
    c.ok(abs(width(poly()) - w2) < .1, '', 'and Shift + « − » of the keypad takes it back')
    s_before = scale()
    for k in ('r', 'e', 'Enter', 'Escape'):
        c.page.keyboard.press(k)
    c.wait(150)
    c.eq((scale(), c.count('[data-planches] [data-save]')), (s_before, 1), 'no key of rotation, and neither Enter nor Escape leaves or confirms')
    # in a field of the page the keys are the field\'s
    c.page.focus('[data-planches] [data-q]')
    z0 = poly()
    c.page.keyboard.press('ArrowRight')
    c.wait(100)
    c.eq(poly(), z0, 'in a search field the arrows are the field\'s')
    c.page.evaluate("document.activeElement.blur()")
    # a button is its key, and held it repeats
    r0 = poly()
    c.page.click('[data-planches] [data-step=right]', modifiers=['Shift'])
    c.wait(100)
    r1 = poly()
    c.ok(abs(r1[0][0] - r0[0][0] - 10) < .5, str((r0[0], r1[0])), 'a click with Shift = Shift + the key: ten pixels')
    kb = c.box('[data-planches] [data-step=left]')
    c.page.mouse.move(kb['x'] + kb['w'] / 2, kb['y'] + kb['h'] / 2)
    c.page.mouse.down()
    c.wait(900)
    c.page.mouse.up()
    r2 = poly()
    c.ok(r1[0][0] - r2[0][0] > 4, str((r1[0], r2[0])), 'held, a button repeats')
    c.wait(300)
    c.eq(poly(), r2, 'released, it stops')


@case('L1427', 'Cartes: an error of the Carte\'s painter never breaks the screen — the aid withdraws and the sentence « ne peuvent pas encore être dessinés » takes its place; the chart, the gestures and the module stay',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=False, night=False,
      rule='the relay of 16 Dec 2026 (the user blocked on a missing render_route.js: « Cannot read properties of undefined (reading routeLabels) »): a painter error falls on the sentence, never on the module')
def l1427(c):
    if c.width < 1000:
        return
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXC')
    near = lambda dx, dy, **k: {'lat': a['lat'] + dy, 'lon': a['lon'] + dx, **k}
    aids = {'navaids': [near(.03, .02, id='MPE', type='VOR')], 'points': [near(.01, -.03, id='KOLAT')],
            'procs': {'SID': [{'id': 'LFXC.SID.PELE2B.14', 'kind': 'SID', 'name': 'PELE 2B', 'points': [near(0, 0), near(.02, .02)]}]}}
    _open(c, aids=aids)
    c.js(_AIDS_PAINTER.replace("paintAids(ctx, toC, o) {", "paintAids(ctx, toC, o) { throw new Error('boom');", 1))
    c.tap('[data-planches] [data-chip=pending]')
    c.tap(f'[data-planches] [data-key="{SHA["sid"]}:1:LFXC"]')
    _plate_shown(c)
    c.until("!!document.querySelector('[data-planches] [data-aids-note]')", what='the sentence replaces the aid')
    want = {'fr': 'ne peuvent pas encore être dessinés', 'en': 'cannot yet be drawn', 'de': 'gezeichnet', 'es': 'dibujar'}[c.lang]
    c.ok(want in c.text('[data-planches] [data-aids-note]'), c.text('[data-planches] [data-aids-note]'), 'a painter error falls on the true sentence')
    c.eq(c.count('[data-planches] .pl-legend input[data-layer]'), 0, 'and no box of a layer is offered')
    c.eq(c.count('[data-planches] [data-gesture=byHand]') + c.count('[data-planches] [data-gesture=good]') > 0, True, 'the screen is alive: the gestures are there')
    c.ok('impossible à charger' not in c.text('[data-planches]') and 'cannot be loaded' not in c.text('[data-planches]').lower(), '', 'the module is not broken')
    c.check_errors()


def _ship_state(c, state):
    """Reload the page with the plan of delivery in `state` (the answer the launcher gave, kept by AeroDB) and read the line of the block."""
    c.js(f"sessionStorage.setItem('pl-ship', '{state}')")
    c.page.reload()
    c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='the queue is drawn')
    c.until("!!document.querySelector('[data-planches] [data-ship] [data-ship-state]')", timeout=20000, what='the cause of a plan that does not read is said')
    return c.js("(() => { const p = document.querySelector('[data-planches] [data-ship] [data-ship-state]'); return { kind: p.dataset.shipState, text: p.textContent.trim(), tone: p.closest('[data-ship]').dataset.tone }; })()")


@case('L1428', 'Cartes: a plan of delivery that does not read says its cause BY THE FRAME (ctx.launcher.state) — « ne répond pas » of the unreachable launcher only; with no answer of the launcher to read it is a defect of the page, never « ne répond pas »',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 15 December 2026 (K1751): the cause is the frame\'s, said once; the screen never writes by hand that the launcher does not answer')
def l1428(c):
    if c.width < 1000:
        return
    _open(c, cards=ship_cards(), ship=True)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the plan reads')
    got = _ship_state(c, 'down')
    c.eq([got['kind'], got['tone']], ['unreachable', 'warn'], 'the launcher gave no answer: the frame says unreachable, in orange', what='unreachable')
    c.ok('ne répond pas' in got['text'], got['text'], 'and its sentence is the frame\'s: the launcher does not answer')
    head = 'Les calages à livrer n’ont pas pu être lus. Vos calages restent sur ce poste. Signalez-le.'
    c.ok(got['text'].startswith(head), got['text'], 'in the block of the calibrations that stay, head first')
    got = _ship_state(c, 'refused')
    c.eq(got['text'], head, 'a plan the launcher refuses to compute: the head alone, never « n’accepte pas cette opération »')
    c.settle()
    _shot(c, 'L1428_plan_non_lu')
    _open(c, cards=ship_cards(), ship=True, planCause=[{'file': 'verdicts', 'why': 'unreadable'}, {'file': 'delivered', 'why': 'bad-file'}, {'file': 'export', 'why': 'busy'}, {'file': '../x', 'why': 'absent'}])
    got = _ship_state(c, 'refused')
    c.eq(got['text'], head + 'Dans vos verdicts\u202f: fichier illisible.' + 'Dans les calages livrés avec la suite\u202f: ce n’est pas un fichier ordinaire\u00a0— défaut de la suite.',
         'one line per file the base could not read ; a busy one and an unknown one are not written')
    _open(c, cards=ship_cards(), ship=True)
    got = _ship_state(c, 'noverb')
    c.eq(got['text'], head + 'Le lanceur n’accepte pas cette opération.', 'a launcher that has not the verb: the cause of the frame, once')
    _open(c, cards=ship_cards(), ship=True, planCauses=[{'file': 'export', 'count': 1, 'cards': [{'icao': 'LFXB', 'page': 2, 'kind': 'VAC', 'name': 'Approche à vue inventée'}], 'more': 0}])
    got = _ship_state(c, 'causes')
    c.eq(got['text'], head + 'Dans l’export précédent\u202f: 1 entrée illisible ou en double.' + 'LFXB · Approche à vue inventée · page 2', 'the lines and the lists of the export block, and no cause of the frame')
    got = _ship_state(c, 'nodata')
    c.eq(got['kind'], 'bug', 'a plan that failed with NO answer of the launcher is not the launcher: a defect of the page')
    c.ok('défaut de la page' in got['text'] and 'ne répond pas' not in got['text'], got['text'], 'said as a defect of the page, never « ne répond pas »')
    c.check_errors()


@case('L1429', 'Cartes: a plan of delivery refused because the launcher works says it BY THE FRAME — grey, « Reporté : le lanceur travaille », never « ne répond pas »',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 15 December 2026 (K1751): a busy launcher is not an unreachable one; the link of the jobs comes from the frame (busy.link)')
def l1429(c):
    if c.width < 1000:
        return
    _open(c, cards=ship_cards(), ship=True)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the plan reads')
    got = _ship_state(c, 'busy')
    c.eq([got['kind'], got['tone']], ['busy', 'info'], 'the launcher refuses (409): the frame says busy, in grey')
    c.ok('le lanceur travaille' in got['text'] and 'ne répond pas' not in got['text'], got['text'], 'the sentence is the frame\'s: the launcher works, it is not unreachable')
    c.check_errors()


@case('L1430', 'Cartes: « Caler à la main » on a chart of an airfield with no position in the base (a heliport coded LFnnn): from the CENTRE OF THE OPEN VIEW; with no view open there is NO adjustment — the true cause, « Ce n’est pas un plan » and « Passer » remain; never a place written in the code',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 Dec 2026: position of the airfield, else the centre of the open view, else no adjustment with its true cause; « Planche illisible » is a false sentence')
def l1430(c):
    heli = card('rnav', 'LF354', 'VACH', 'uncalibrated', name='Hélistation inventée')
    named = card('vac', 'LFXA', 'VAC', 'pending', 'grid', name='Approche à vue inventée')
    fields = AIRFIELDS + [{'icao': 'LF354', 'name': 'Hélistation inventée'}]
    _open(c, cards=[heli], airfields=fields, ship=True)
    _plate_shown(c)
    gest = "[...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"
    c.eq(c.js(gest), ['notAMap', 'pass'], 'no view open and no position: « Caler à la main » is not drawn, the two other gestures remain')
    c.ok('Position du terrain inconnue de la base' in c.text('[data-planches] [data-noplace]'), c.text('[data-planches] [data-noplace]'), 'the true cause is said')
    c.ok('illisible' not in c.text('[data-planches] [data-side]'), '', 'never « Planche illisible »')
    # a view is open (a chart of a known airfield was shown): the chart of the heliport is placed at its centre, and it says so
    _open(c, cards=[named, heli], airfields=fields, ship=True)
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(f'[data-planches] [data-key="{SHA["rnav"]}:1:LF354"]')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel opens from the view')
    c.settle()
    c.ok('pas de position dans la base' in c.text('[data-planches] [data-side] .pl-fact'), c.text('[data-planches] [data-side] .pl-fact'), 'the starting line says the airfield has no position in the base')
    c.check_errors()


@case('L1431', 'Cartes: the counts of the chips follow the filters (airfield, type); an empty list under a chip says where the charts are (the name of the chip leads there); the page opens on the first chip that is not empty — « À vérifier », then « Non calées » — and never jumps by itself',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 Dec 2026 (LF354): « À vérifier 0 · Non calées 1 »; « Aucune carte de LF354 sous « À vérifier ». 1 sous « Non calées ». »; never a mute empty list')
def l1431(c):
    if c.width < 1000:
        return
    chips = "Object.fromEntries([...document.querySelectorAll('[data-planches] [data-chips] [data-chip]')].map(b => [b.dataset.chip, b.querySelector('small').textContent.trim() + (b.getAttribute('aria-pressed') === 'true' ? '*' : '')]))"
    heli = card('rnav', 'LF354', 'VACH', 'uncalibrated', name='Hélistation inventée')
    _open(c, cards=cards() + [heli], airfields=AIRFIELDS + [{'icao': 'LF354', 'name': 'Hélistation inventée'}], ship=True)
    got = c.js(chips)
    c.ok(got['pending'].endswith('*'), str(got), 'the queue has charts to check: the page opens on « À vérifier »')
    c.page.fill('[data-planches] [data-q]', 'LF354')
    c.wait(250)
    got = c.js(chips)
    c.eq([got['pending'], got['uncalibrated'].rstrip('*')], ['0*', '1'], 'the counts follow the airfield typed: À vérifier 0 · Non calées 1')
    said = c.text('[data-planches] [data-groups]')
    c.ok('Aucune carte de LF354 sous' in said and '1 sous' in said, said, 'the empty list says where the chart is')
    c.ok('«' not in said, said, 'the name of a chip is a link in the sentence, no quotation marks')
    links = "[...document.querySelectorAll('[data-planches] [data-groups] .pl-chiplink')].map(b => { const s = getComputedStyle(b); return [s.display, s.borderTopStyle, s.textDecorationLine] })"
    c.eq(c.js(links), [['inline-block', 'none', 'underline']] * 2, 'the two names look like links, not like buttons')
    _shot(c, 'L1431_filtre_helistation')
    c.tap('[data-planches] [data-groups] [data-chip=uncalibrated]')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-groups] [data-key]')].map(b => b.dataset.key)"), [f'{SHA["rnav"]}:1:LF354'], 'the name of the chip leads there: the chart is listed')
    c.page.fill('[data-planches] [data-q]', 'ZZ999')
    c.wait(250)
    c.ok('ni aucune autre carte de ZZ999' in c.text('[data-planches] [data-groups]'), c.text('[data-planches] [data-groups]'), 'an airfield with no chart anywhere: the sentence of a chart absent from the queue')
    c.page.fill('[data-planches] [data-q]', '')
    c.wait(250)
    # a queue with nothing to check opens on « Non calées » (the first chip that is not empty), and keeps it
    _open(c, cards=[heli], airfields=[{'icao': 'LF354', 'name': 'Hélistation inventée'}], ship=True)
    got = c.js(chips)
    c.ok(got['uncalibrated'].endswith('*') and not got['pending'].endswith('*'), str(got), 'nothing to check: the page opens on « Non calées »')
    c.check_errors()


@case('L1432', 'Cartes: a verdict refused because the launcher works is KEPT and sent again by itself when the computer is free (ctx.launcher.busy.later), with the cause said by the frame — never lost, never refused for good',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the user, 16 Dec 2026: « il ne peut JAMAIS refuser une action individuelle » (« Le verdict n\'a pas été enregistré » on a chart judged while the launcher read the SID and STAR in the background)')
def l1432(c):
    _open(c, ship=True, verdictBusy=1)
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=good]')
    c.until("/le lanceur travaille/.test(document.body.textContent)", what='the cause is said by the frame: the launcher works')
    got = c.js("document.body.textContent")
    c.ok('n’a pas été enregistré' not in got and 'ne répond pas' not in got, '', 'neither « pas enregistré » (it is kept) nor « ne répond pas » (it is not unreachable)')
    c.ok(c.js("window.__pl.busyAsked") == 1 and c.js("window.__pl.writes.length") == 0, str(c.js("window.__pl.busyAsked")), 'the launcher refused once, nothing was written yet')
    c.ok(c.js("!!document.body.textContent.match(/En attente/)"), '', 'the frame says the request waits (« En attente »), with its cancel')
    c.until("window.__pl.writes.length === 1", timeout=40000, what='the verdict is sent again by itself and written')
    c.eq(c.js("window.__pl.writes[0].verdict"), 'good', 'the very verdict of the gesture')
    c.until("/vérifiée/.test(document.body.textContent)", timeout=15000, what='and said as done')
    c.check_errors()


@case('L1433', 'Cartes: a verdict that cannot be written says its cause by the frame — the launcher does not answer (the unreachable one only), or, with no answer of the launcher to read, a defect of the page — and a GMC calibrated by hand is recorded',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the user, 16 Dec 2026; the relay: the same rule as the calibrations to deliver (ctx.launcher.state once; no answer = a defect of the page, never « ne répond pas »)')
def l1433(c):
    gmc = card('rnav', 'LFXA', 'GMC', 'uncalibrated', name='Circulation au sol inventée')
    _open(c, cards=[gmc], ship=True, verdictDown=True)
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(f'[data-planches] [data-key="{SHA["rnav"]}:1:LFXA"]')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel')
    c.tap('[data-planches] [data-save]')
    c.until("/ne répond pas/.test(document.body.textContent)", what='the launcher is unreachable: the frame says so')
    c.ok('n’a pas été enregistré' in c.js("document.body.textContent"), '', 'and says the verdict was not saved')
    c.eq(c.js("window.__pl.writes.length"), 0, 'nothing was written')
    c.js("window.__pl.verdictDown = false; window.__pl.verdictNoAnswer = true")
    c.tap('[data-planches] [data-save]')
    c.until("/défaut de la page/.test(document.body.textContent)", what='with no answer of the launcher to read: a defect of the page')
    c.js("window.__pl.verdictNoAnswer = false")
    c.tap('[data-planches] [data-save]')
    c.until("window.__pl.writes.length === 1", what='a GMC calibrated by hand is recorded')
    c.eq(c.js("window.__pl.writes[0].verdict"), 'manual', 'the verdict is the calibration by hand')
    c.check_errors()


@case('L1434', 'Cartes: the cause « no-position » (the position of the airfield is unknown to the base) is said in a short word on the line and in a full sentence on the card — and the chart can still be calibrated by hand from a view that is open',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='AeroDB, 16 Dec 2026: the cause replaces « graduations insuffisantes » when it is the airfield that is missing')
def l1434(c):
    heli = card('rnav', 'LF354', 'VACH', 'uncalibrated', name='Hélistation inventée', cause='no-position')
    fields = AIRFIELDS + [{'icao': 'LF354', 'name': 'Hélistation inventée'}]
    _open(c, cards=[heli], airfields=fields, ship=True)
    c.ok('position du terrain inconnue de la base' in c.text('[data-planches] [data-groups]'), c.text('[data-planches] [data-groups]'), 'the short word, on the line of the queue')
    c.tap(f'[data-planches] [data-key="{SHA["rnav"]}:1:LF354"]')
    _plate_shown(c)
    c.ok('longitude écrite sans E ni W' in c.text('[data-planches] [data-side] .pl-fact'), c.text('[data-planches] [data-side] .pl-fact'), 'the full sentence, on the card')
    c.eq(c.count('[data-planches] [data-gesture=byHand]'), 0, 'no view open and no position: « Caler à la main » is not drawn')
    c.eq(c.count('[data-planches] [data-noplace]'), 0, 'the cause is already said by the sentence of the card: it is not said twice')
    # a view is open (a chart of a known airfield was shown): the chart of the heliport can be calibrated by hand
    named = card('vac', 'LFXA', 'VAC', 'pending', 'grid', name='Approche à vue inventée')
    _open(c, cards=[named, heli], airfields=fields, ship=True)
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    _plate_shown(c)
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(f'[data-planches] [data-key="{SHA["rnav"]}:1:LF354"]')
    _plate_shown(c)
    c.eq(c.count('[data-planches] [data-gesture=byHand]'), 1, '« Caler à la main » is offered from the view')
    c.check_errors()


@case('L1435', 'Cartes: « Caler à la main » starts at the PRINTED scale of the page (printedScale), else at the typical scale of the chart kind (VACH 1/25 000, « ATT » 1/7 500, ground chart 1/10 000), framed on the chart',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the user, 16 Dec 2026 (« le niveau de zoom n\'est pas correct, c\'est assez pénible et long »): the printed scale, else the typical one; the whole chart on the screen with a margin')
def l1435(c):
    fields = [{'icao': 'LF354', 'name': 'Hélistation inventée', 'lat': 48.1, 'lon': -1.7}]
    for sha, name, printed, want in (('rnav', 'APP 01', 50000, 50000), ('vac', 'ATT 01', None, 7500), ('ils', 'APP 02', None, 25000)):
        extra = {'printedScale': printed} if printed else {}
        heli = card(sha, 'LF354', 'VACH', 'uncalibrated', name=name, **extra)
        _open(c, cards=[heli], airfields=fields, ship=True)
        _plate_shown(c)
        c.tap('[data-planches] [data-gesture=byHand]')
        c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what=f'{name}: the adjustment panel')
        c.settle()
        said = c.text('[data-planches] [data-scale]')
        got = int(''.join(ch for ch in said.split('1/')[1].split(',')[0] if ch.isdigit()))
        c.ok(abs(got - want) <= want * .05, f'{name}: {said}', f'the chart starts at 1/{want} within 5 %', what=f'scale {name}')
        inside = c.js("""(() => { const m = document.querySelector('[data-planches] [data-mapbox]').getBoundingClientRect();
          return document.querySelector('[data-planches] .pa-layer polygon').getAttribute('points').split(' ').map(q => q.split(',').map(Number))
            .every(q => q[0] >= 0 && q[0] <= m.width && q[1] >= 0 && q[1] <= m.height) })()""")
        c.ok(inside, f'{name}', 'the whole chart is on the screen', what=f'framed {name}')
    c.check_errors()


@case('L1436', 'Cartes: « Livrer mes verdicts » — calibrations already in the export do not « wait to be delivered »: no line, no button, only « in the export, not yet in the suite »',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the user, 16 Dec 2026 (a capture: the banner said the same calibrations wait to be delivered and are in the export, and « Livrer » answered « rien à écrire »)')
def l1436(c):
    cards = ship_cards()
    for x in cards:
        if x.get('delivery') == 'todo':
            x['delivery'] = 'exported'
        if x.get('withdrawal') == 'todo':
            x['withdrawal'] = 'exported'
    n = sum(1 for x in cards if x.get('delivery') == 'exported' or x.get('withdrawal') == 'exported')
    # as the launcher serves it: the calibrations of the export are still listed, nothing is left to export
    listed = [{'sha256': SHA['rnav'], 'page': 1, 'icao': 'LFXA', 'kind': 'IAC', 'verdict': 'good'}]
    _open(c, cards=cards, ship=True, shipExtra=listed, shipToExport=0)
    c.until("!!document.querySelector('[data-planches] [data-ship-exported]')", what='the line of the export')
    got = c.js(_SHIP)
    c.eq((got['waiting'], c.count('[data-planches] [data-ship-open]')), ('', 0), 'nothing waits: no line, no button')
    c.ok(f'{n} calage' in got['exported'] and 'dans l’export' in got['exported'], got['exported'], 'only the line of the export, with its count')
    c.check_errors()


@case('L1437', 'Cartes: « Calage bon » and « Calage faux » are drawn only on a calibration the launcher judges — none on a chart without calibration (« Caler à la main » is the main button only when no automatic calibration is to be expected) nor on one calibrated by hand; a verdict refused « no-calage » reloads the chart, said once',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 Dec 2026 (the user: « c’est quoi la manip suivante ? »): the gestures come from the state of the card, never from a refusal after the tap; no greyed button afterwards')
def l1437(c):
    bare = card('rnav', 'LFXA', 'SID', 'uncalibrated', name='Départ inventé')
    never = card('vacb', 'LFXB', 'GMC', 'uncalibrated', name='Sol inventé', cause='no-auto')
    hand = card('ils', 'LFXB', 'VAC', 'verified', 'manual', name='Vue inventée', verdict='manual', source='local', delivery='todo', verdictAt='2026-12-16T09:00:00Z')
    judged = card('vac', 'LFXA', 'VAC', 'pending', 'grid', name='Approche à vue inventée')
    gest = "[...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"
    main = "[...document.querySelectorAll('[data-planches] .pl-gestures .primary')].map(b => b.dataset.gesture)"
    _open(c, cards=[judged, bare, never, hand], ship=True)
    _pick(c, SHA['rnav'], 'LFXA', 'uncalibrated')
    c.eq(c.js(gest), ['byHand', 'notAMap', 'pass'], 'no calibration: nothing to judge')
    c.eq(c.js(main), [], 'a page not read yet: the next step is the link of its sentence, no button is pushed forward')
    c.eq(c.js("""async () => { const url = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('/planches_model.js'));
      const M = await import(url); return ['few-graduations', 'no-frame', 'no-position', 'base-unreadable', 'skewed-graduations', 'unread', ''].map(cause => M.byHandFirst({ status: 'uncalibrated', cause })) }"""),
         [True, True, True, True, True, False, False], 'every cause makes « Caler à la main » the main gesture, but a page not read')
    _shot(c, 'L1437_pas_lue')
    _pick(c, SHA['vacb'], 'LFXB', 'uncalibrated')
    c.eq(c.js(main), ['byHand'], 'no automatic calibration to expect: « Caler à la main » is the main button')
    _shot(c, 'L1437_non_calee')
    _pick(c, SHA['ils'], 'LFXB', 'verified')
    c.eq(c.js(gest), ['byHand', 'pass'], 'calibrated by hand and only on this computer: nothing to judge, and no withdrawal that would lose the calibration')
    c.eq(c.js(main), [], 'and nothing is pushed forward: the chart has its calibration')
    _shot(c, 'L1437_calee_a_la_main')
    # the same calibration once the export refuses it (« local-only »): still nothing; saved in the export: the button is there
    for state, want in (('local-only', ['byHand', 'pass']), ('exported', ['byHand', 'pass', 'withdraw'])):
        _open(c, cards=[judged, dict(hand, delivery=state)], ship=True)
        _pick(c, SHA['ils'], 'LFXB', 'verified')
        c.until("!!document.querySelector('[data-planches] [data-gesture=pass]')", what='the gestures of the card')
        c.settle()
        c.eq(c.js(gest), want, 'calibrated by hand, ' + state)
    # the chart was read again meanwhile and lost its calibration: the refusal reloads it, once, and no button stays greyed
    _open(c, cards=[judged], refuse='no-calage', ship=True)
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=good]')
    c.until("/La carte a changé/.test(document.body.textContent)", what='the refusal is said')
    c.settle()
    said = c.js("document.body.textContent")
    c.eq((said.count('La carte a changé depuis sa lecture'), 'n’ont pas de sens' in said), (1, False), 'said once, by the common notification; the old sentence is gone')
    c.eq(c.count('[data-planches] [data-gesture]:disabled'), 0, 'no button stays greyed')
    c.check_errors()


@case('L1438', 'Cartes: a VAC has its aids too, in the adjustment as before it — « Repères VFR », « Aides radio et points », « Espaces aériens » with a box each, the runway without one; no « Procédures », no « Routes »; a heliport with no position: no FATO, said',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the user, 16 Dec 2026 (« quand je cale à la main, je n’ai pas les couches. Je ne peux donc pas caler. »); the ergonomist: one table by kind of chart')
def l1438(c):
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXA')
    near = lambda dx, dy, **k: {'lat': a['lat'] + dy, 'lon': a['lon'] + dx, **k}
    ring = [[a['lat'] - .05, a['lon'] - .08], [a['lat'] + .05, a['lon'] - .08], [a['lat'] + .05, a['lon'] + .08], [a['lat'] - .05, a['lon'] - .08]]
    aids = {'navaids': [near(.03, .02, id='XVR', kind='VOR', name='INVENTE', freq='113.30')], 'points': [near(.01, -.03, id='XPNTA')],
            'airspaces': [{'type': 'CTR', 'cls': 'D', 'key': 'XCTR', 'name': 'INVENTEE', 'lower': 'SFC', 'upper': '2500 ft AMSL', 'rings': [ring]}],
            'airways': [{'route': 'X25', 'lower': 'FL065', 'upper': 'FL195', 'a': near(.03, .02, id='XVR'), 'b': near(-.06, -.04, id='XPNTA')}],
            'runways': [near(0, 0, id='09', true=90), near(.02, 0, id='27', true=270)]}
    vac = card('vac', 'LFXA', 'VAC', 'uncalibrated', name='Approche à vue inventée')
    _open(c, cards=[vac], aids=aids, ship=True)
    rows = "[...document.querySelectorAll('[data-planches] .pl-legend input[data-layer]:not([disabled])')].map(x => [x.dataset.layer, x.checked])"
    words = "[...document.querySelectorAll('[data-planches] .pl-legend li')].map(x => x.textContent.trim())"
    c.js(_REAL_PAINTER)
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment of the VAC')
    c.until("document.querySelectorAll('[data-planches] .pl-legend input[data-layer]:not([disabled])').length === 3", timeout=25000, what='the three layers of a VAC')
    c.eq(c.js(rows), [['vfr', True], ['aids', True], ['airspaces', True]], 'the three layers of a visual chart, on at the start')
    c.eq(c.js(words), ['Piste', 'Repères VFR', 'Aides radio et points', 'Espaces aériens', 'Tracés relus de cette carte\u202f: aucun.', 'Tracés trouvés par le lecteur\u202f: aucun.',
                            'La planche, en transparence'],
         'the legend, without « (base) », procedures nor routes; no track read is written')
    c.until("window.__pl.real.length > 0", what='the painter of the Carte paints under the plate')
    g = c.js('window.__pl.real.at(-1).r')
    c.ok(g and g['airspaces'] == 1 and g['navs'] == 1 and g['runways'] == 2 and g['airways'] == 0 and g['procedures'] == 0, str(g), 'airspace, radio aid and runway under the plate, no route')
    vfr = "[...document.querySelectorAll('[data-planches] .pl-vfr')].filter(e => e.style.display !== 'none').length"
    c.eq(c.js(vfr), 2, 'the VFR points are shown')
    c.eq(c.count('[data-planches] [data-aids-position]'), 0, 'the runway is drawn: nothing is said about a position')
    _shot(c, 'L1438_vac_en_ajustement')
    c.tap('[data-planches] input[data-layer=vfr]')
    c.eq(c.js(vfr), 0, 'their box hides them')
    c.tap('[data-planches] input[data-layer=vfr]')
    # a heliport whose position the base does not have: no FATO, said; the other layers stay
    heli = {**card('rnav', 'LFXA', 'VACH', 'pending', 'grid', name='Hélistation inventée'), 'icao': 'LF354'}
    _open(c, cards=[heli], airfields=[{'icao': 'LF354', 'name': 'Hélistation inventée'}], aids={**aids, 'runways': []}, ship=True)
    c.js(_REAL_PAINTER)
    _plate_shown(c)
    c.until("!!document.querySelector('[data-planches] [data-aids-position]')", timeout=25000, what='the missing position is said')
    c.ok('Position du terrain inconnue de la base' in c.text('[data-planches] [data-aids-position]'), c.text('[data-planches] [data-aids-position]'), 'with the cause that exists')
    c.eq([r[0] for r in c.js(rows)], ['aids', 'airspaces'], 'the aids and the airspaces of the view stay')
    c.eq(c.count('[data-planches] .pl-fato'), 0, 'and no FATO is drawn')
    # the same heliport with its position in the base: the FATO is drawn there, named in the legend, nothing is said missing
    _open(c, cards=[{**heli, 'icao': 'LFXA'}], aids={**aids, 'runways': []}, ship=True)
    _plate_shown(c)
    c.until("!!document.querySelector('[data-planches] .pl-fato')", timeout=25000, what='the FATO of the heliport')
    c.until("[...document.querySelectorAll('[data-planches] .pl-legend li')].some(x => x.textContent.trim() === 'Hélistation')", what='the legend names it')
    c.eq(c.count('[data-planches] [data-aids-position]'), 0, 'nothing is said about a position')
    _shot(c, 'L1438_helistation')
    c.check_errors()


@case('L1439', 'Cartes: a long queue and a long delivery list — the head of the pane (delivery, filters, « Suivante ») stays while the cards scroll, « Enregistrer l’export » and « Annuler » stand above the list, which scrolls by itself',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the user, 16 Dec 2026 (in the AeroDB session), validated by the ergonomist: head in place, lists that scroll by themselves, read at 1280 and at 390')
def l1439(c):
    rows = [{**card('rnav', 'LFXA', 'IAC', 'verified', 'grid', name=f'Approche inventée {n:02d}', verdict='good', source='local', delivery='todo'), 'page': n} for n in range(1, 31)]
    waiting = [{**card('vac', 'LFXB', 'VAC', 'pending', 'grid', name=f'Approche à vue inventée {n:02d}'), 'page': n} for n in range(1, 31)]
    _open(c, cards=rows + waiting, ship=True)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", timeout=20000, what='the line of the verdicts that wait')
    top = lambda sel: c.js(f"Math.round(document.querySelector('[data-planches] {sel}').getBoundingClientRect().top)")
    wide = c.width > 760
    if wide:
        before = top('[data-chip]'), top('[data-ship-open]')
        c.js("(() => { const g = document.querySelector('[data-planches] [data-groups]'); g.scrollTop = g.scrollHeight })()")
        c.ok(c.js("document.querySelector('[data-planches] [data-groups]').scrollTop") > 100, '', 'the cards scroll')
        c.eq((top('[data-chip]'), top('[data-ship-open]')), before, 'the head of the pane has not moved')
    c.tap('[data-planches] [data-ship-open]')
    c.until("!!document.querySelector('[data-planches] [data-ship-list]')", what='the list of what will be saved')
    got = c.js("""(() => { const r = document.querySelector('[data-planches]'), u = r.querySelector('[data-ship-list]'), b = r.querySelector('[data-ship-write]').getBoundingClientRect(),
      x = r.querySelector('[data-ship-cancel]').getBoundingClientRect();
      return { above: b.bottom <= u.getBoundingClientRect().top, seen: b.top >= 0 && b.bottom <= innerHeight, scrolls: u.scrollHeight > u.clientHeight + 100, line: Math.abs(b.top - x.top) < 1,
        over: document.documentElement.scrollWidth - innerWidth, word: r.querySelector('[data-ship-write]').textContent.trim() } })()""")
    c.eq((got['above'], got['seen'], got['scrolls'], got['line'], got['over'] <= 0), (True, True, True, True, True),
         f'the two buttons on ONE line above the list, on screen; the list scrolls by itself; nothing sticks out ({got})')
    if c.lang == 'fr':
        c.eq(got['word'], 'Enregistrer l’export (30)', 'the verb of the page')
    _shot(c, 'L1439_liste_longue')
    c.check_errors()


@case('L1440', 'Cartes: without the launcher of the computer (a phone paired or with no launcher), the page says where the charts are checked',
      'L', tags=('data', 'planches'), designs=('standard',), screens=False, night=False,
      rule='the ergonomist, 16 Dec 2026: the sentence a real telephone shows on this page, read at 390')
def l1440(c):
    for state in ('paired', 'no-launcher'):
        _open(c, ready=False, launcher=False, queue={'state': state})
        c.until("!!document.querySelector('[data-planches] .pl-state')", timeout=20000, what='the sentence of the page')
        c.until("!/…$/.test(document.querySelector('[data-planches] .pl-state').textContent.trim())", what='the reading is over')
        said = c.text('[data-planches] .pl-state')
        if c.lang == 'fr':
            c.ok(said.startswith('Les cartes se vérifient sur le poste du lanceur.'), said, f'{state}: where the charts are checked')
        c.eq(c.count('[data-planches] [data-retry]'), 0, f'{state}: nothing to try again from here')
        _shot(c, f'L1440_{state}')
    c.check_errors()


def _suite_copy(root):
    """A throw-away copy of the suite at `root`: the tracked files (no case, no document, no decoration), an empty `.git` folder (the workstation that delivers) and NO delivered file."""
    import shutil
    import subprocess
    from lib import ROOT
    names = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8').split('\0')
    for name in names:
        if name and not name.startswith(('tests/', 'docs/', 'shared/deco/')) and name != 'frame/aerodb/chart_verdicts.json' and (ROOT / name).is_file():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, root / name)
    (root / '.git').mkdir()


@case('L1441', 'Cartes: against the REAL launcher on a throw-away copy of the suite — three verdicts, « Enregistrer l’export » says it in a note, then one of them arrives in the delivered file: the banner counts the two that are not in the suite yet, and the delivered chart says « livré »',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the user and the ergonomist, 16 Dec 2026: no confirmation was seen on the real workstation; once the delivered file is there, only what is not in the suite is counted')
def l1441(c):
    import base64
    import hashlib
    import json
    import sys
    import tempfile
    from pathlib import Path
    from lib import ROOT, aero_docs
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    from cases.chart_pages import Data, document, entry, raw, _mod
    A = _mod()
    import aero_chart_local as L
    pdfs = [base64.b64decode(pdf(n)) for n in ('LFXA APPROCHE A VUE', 'LFXB DEPART', 'LFXA VAC')]
    sha_of = lambda b: hashlib.sha256(b).hexdigest()
    pages = [entry(A, sha256=sha_of(b), page=1, aerodrome='LFXA', genres=['VAC'], title=f'VAC inventée {i}', titleFrom='page', genreFrom='review', georef=None, bytes=len(b))
             for i, b in enumerate(pdfs)]
    pages.sort(key=lambda e: (e['aerodrome'], e['sha256'], e['page']))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, suite = Path(td) / 'data', Path(td) / 'suite'
        data.mkdir()
        _suite_copy(suite)
        d = Data()
        d.root = str(data)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))
        for b in pdfs:
            d.write_bytes(A.REVIEW + ('sources', sha_of(b) + '.pdf'), b)
        # a manifest of the current readers: the launcher has nothing to read again when the page opens (no job of its own runs during the case)
        # the three charts are READ (a box each): a page without a box is read again when it opens and offers no verdict while it is not seen (cards kept on this computer, 19 Dec 2026)
        geom = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(),
                                  'files': {f'eaip/2026-11-26/AD_2_LFXA_{i}.pdf': {'sha256': sha_of(b), 'size': 1000, 'mtime': 1} for i, b in enumerate(pdfs)},
                                  'read': {sha_of(b): {'pages': 1, 'boxes': {'1': geom}, 'native': {}} for b in pdfs}})
        for path, value, policy in aero_docs(extra={'aerodromes': [{'icao': 'LFXA', 'name': 'Les Aubes-sur-Mer', 'lat': 44.5, 'lon': 1.5, 'elev': 100}]}):
            if policy == 'reference':
                d.write_json(tuple(path.split('/')), value)
        proc, port = _trial_launcher(data, root=suite)
        try:
            c.base = f'http://127.0.0.1:{port}'
            c.open('data?view=planches', app='maintenance', wait=False, docs=[['device/level.json', {'level': 3}, 'cache']])
            c.page.wait_for_timeout(6000)       # the launcher sends Clear-Site-Data on the page: the frame starts again against the real launcher
            queue = lambda: _seen(c, "!!document.querySelector('[data-planches] [data-chip]')", timeout=30000, what='the queue served by the real launcher is drawn')
            chip = lambda k: c.js(f"+document.querySelector('[data-planches] [data-chip={k}] small').textContent")
            queue()
            c.tap('[data-planches] [data-chip=uncalibrated]')
            for left in (2, 1, 0):
                _seen(c, "!!document.querySelector('[data-planches] [data-gesture=notAMap]:not([disabled])')", timeout=30000, what='the page is shown')
                c.tap('[data-planches] [data-gesture=notAMap]')
                _seen(c, f"+document.querySelector('[data-planches] [data-chip=uncalibrated] small').textContent === {left}", timeout=30000, what='the verdict is written')
            c.tap('[data-planches] [data-ship-open]')
            c.tap('[data-planches] [data-ship-write]')
            _seen(c, "window.__notes.some(n => n.startsWith('Export enregistré.'))", timeout=30000, what='« Export enregistré. » is said, on the real launcher')
            banner = lambda: c.text('[data-planches] [data-ship-exported]')
            _seen(c, "!!document.querySelector('[data-planches] [data-ship-exported]')", timeout=30000, what='the banner of what is in the export')
            c.ok(banner().startswith('3 calages dans l’export'), banner(), 'three in the export')
            _shot(c, 'L1441_exporte')
            # the file arrives with the suite holding ONE of the three verdicts (what the author's session copies under frame/aerodb/)
            [export] = list(data.rglob('chart_verdicts.json'))
            doc = json.loads(export.read_text(encoding='utf-8'))
            mine = doc['entries'][0]
            (suite / 'frame' / 'aerodb' / 'chart_verdicts.json').write_bytes(
                json.dumps({**doc, 'entries': [mine]}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8'))
            c.page.reload()
            _seen(c, "!!document.querySelector('[data-planches] [data-ship-exported]')", timeout=30000, what='the banner, after the delivery')
            c.ok(banner().startswith('2 calages dans l’export'), banner(), 'only what is not in the suite is counted')
            c.eq(c.count('[data-planches] [data-ship-open]'), 0, 'and nothing waits to be delivered')
            c.tap('[data-planches] [data-chip=verified]')
            words = c.js("[...document.querySelectorAll('[data-planches] [data-key] .pl-w')].map(e => e.textContent).sort()")
            c.eq(words, ['dans l’export', 'dans l’export', 'livré'], 'the delivered chart says so, the two others are in the export')
            c.tap('[data-planches] [data-groups] [data-key]:has-text("livré")')
            _seen(c, "document.querySelector('[data-planches] [data-side] .pl-fact span')", what='the block of the delivered chart')
            c.eq([c.js("() => !!document.querySelector('[data-planches] [data-gesture=byHand]')"), c.js("() => [...document.querySelectorAll('[data-planches] [data-side] .pl-fact span')].map(x => x.textContent)")],
                 [True, ['Verdict livré avec la suite\u202f: ce n’est pas un plan. Si vous la calez vous-même, votre calage passe devant.']],
                 'the page set aside has its frame (AeroDB serves it whatever the verdict, 20 Dec 2026): it is drawn as before, « Caler à la main » is offered and the block says it')
            _shot(c, 'L1441_livre')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:
                proc.kill()


@case('L1442', 'Cartes: « Tracés relus de cette carte » is a layer of its own, lit, apart from the procedures of the base; an empty layer the pilot can fill stays written, off, with its cause and where to fill it',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 Dec 2026 (the user: « à aucun moment je vois les approches calculées, ou les tours de piste »): a layer is never silently absent when the pilot can fill it')
def l1442(c):
    circuit = [{'id': 'read-1', 'kind': 'circuit', 'aircraft': 'fixed', 'chart': 'VAC', 'page': 1,
                'segments': [[[-3.02, 48.00], [-2.98, 48.012], [-2.97, 47.99], [-3.01, 47.978], [-3.02, 48.00]]], 'arrows': []}]
    one = [card('vac', 'LFXA', 'VAC', 'pending', 'grid', name='Approche à vue inventée')]
    two = [card('ils', 'LFXB', 'IAC', 'pending', 'grid', name='Approche aux instruments inventée')]
    row = "(document.querySelector('[data-planches] .pl-legend [data-layer=%s]')?.closest('li')?.textContent || '').trim()"
    state = "[...document.querySelectorAll('[data-planches] .pl-legend [data-layer=%s]')].map(b => [b.checked, b.disabled])"
    fr = c.lang == 'fr'
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    found = [{'id': 'cand-1', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x - 130, y + 40], [x - 20, y + 130], [x + 120, y + 90], [x + 140, y - 40]]], 'arrows': []}]
    _open(c, cards=one, reviewed=circuit, candidates=found, placed=[{'code': 'NE', 'dx': .045, 'dy': -.022}], ship=True)
    c.until("!!document.querySelector('[data-planches] [data-layer=traces]')", timeout=25000, what='the layer of the tracks read from the chart')
    c.eq(c.js(f'() => {state % "traces"}'), [[True, False]], 'lit, with its box')
    if fr:
        c.eq(c.js(f'() => {row % "traces"}'), 'Tracés relus de cette carte', 'its name')
        c.eq(c.text('[data-planches] .pl-legend li.pl-sub'), 'Placés avec le calage d’origine de la carte, pas avec le vôtre.', 'where they were placed')
    seen = "[...document.querySelectorAll('[data-planches] .%s')].filter(e => e.style.display !== 'none').length"
    c.until(f"{seen % 'pl-drawn'} === 1", what='the vertex placed by hand goes with the tracks')
    dot = "(() => { const d = document.querySelector('[data-planches] .pl-drawn'); return d && [getComputedStyle(d).borderTopColor, getComputedStyle(d.querySelector('span')).color] })()"
    c.until(f"{dot}?.[0] === 'rgb(30, 125, 50)'", what='the vertex takes the look of the reviewed tracks (the green of what is judged good, since the colours of 21 Dec 2026; it was magenta)')
    c.eq(c.js(f'() => {dot}'), ['rgb(30, 125, 50)', 'rgb(30, 125, 50)'], 'its ring and its name, in the ink of the painter')
    c.eq(c.js(f"() => {seen % 'pl-vfr'}"), 2, '« Repères VFR » keeps the published points only')
    c.tap('[data-planches] [data-layer=traces]')
    c.eq([c.js(f"() => {seen % 'pl-drawn'}"), c.js(f"() => {seen % 'pl-vfr'}")], [0, 2], 'the box of the tracks hides the vertex, not the published points')
    c.tap('[data-planches] [data-layer=traces]')
    c.eq(c.js(f'() => {state % "unreviewed"}'), [[True, False]], 'the tracks of the reader, lit, their own box')
    c.eq(c.count('[data-planches] [data-candidates]'), 0, 'no verdict on them: nothing is listed')
    c.settle()
    sizes = c.js("() => [...document.querySelectorAll('[data-planches] .pl-legend input')].map(b => Math.round(b.getBoundingClientRect().width))")
    c.ok(len(sizes) >= 3 and len(set(sizes)) == 1, str(sizes), 'one box for the whole legend')
    c.page.mouse.move(0, 0)      # no hover colour on the capture
    c.js('() => document.activeElement?.blur()')
    c.wait(200)
    _shot(c, 'L1442_calque_allume')
    _open(c, cards=one, reviewed=[], ship=True)
    c.until("!!document.querySelector('[data-planches] [data-empty=traces]')", timeout=25000, what='no track: the layer stays written')
    c.eq(c.js(f'() => {state % "traces"}'), [[False, True]], 'off, and it cannot be lit')
    if fr:
        c.eq(c.js(f'() => {row % "traces"}'), 'Tracés relus de cette carte\u202f: aucun.', 'with its cause')
    c.eq(c.js(f'() => {state % "unreviewed"}'), [[False, True]], 'the reader found none: its row is written too, off')
    c.settle()
    _shot(c, 'L1442_calque_vide')
    # an approach whose airfield has no procedure read: the layer of the procedures is written, off, with the gesture that fills it
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXB')
    _open(c, cards=two, aids={'navaids': [{'lat': a['lat'] + .02, 'lon': a['lon'] + .02, 'id': 'XVR', 'kind': 'VOR', 'name': 'INVENTE'}],
                             'runways': [{'id': '09', 'lat': a['lat'] - .004, 'lon': a['lon'] - .03}, {'id': '27', 'lat': a['lat'] + .004, 'lon': a['lon'] + .03}]}, ship=True)
    c.js(_REAL_PAINTER)
    c.until("!!document.querySelector('[data-planches] [data-empty=procedures]')", timeout=25000, what='no procedure read: the layer stays written')
    c.eq(c.js(f'() => {state % "procedures"}'), [[False, True]], 'off')
    if fr:
        said = c.js(f'() => {row % "procedures"}')
        # the ergonomist, 20 Dec 2026: no sentence sends the pilot to « Lire les cartes » (a chart opened is read at the click); the row says the cause only
        c.ok(said.startswith('Procédures du terrain\u202f: aucune lue pour ce terrain.') and 'Lire les cartes' not in said, said, 'its cause, and no sentence that sends to « Lire les cartes »')
    c.eq(c.count('[data-planches] [data-empty=procedures] a[data-go-charts]'), 0, 'no link to « Lire les cartes »: the row says the cause only (the ergonomist, 20 Dec 2026)')
    c.eq(c.count('[data-planches] [data-layer=traces]'), 0, 'nothing is read from the drawing of an approach today: no line of tracks')
    c.settle()
    _shot(c, 'L1442_procedures_aucune')
    # the runway of the base is drawn under EVERY kind of chart, without a box: it is the surest aid
    c.eq(c.count('[data-planches] .pl-legend i[data-k=runway]'), 1, 'the runway of the approach')
    kinds = [('vac', 'VAC'), ('ils', 'IAC'), ('sid', 'SID'), ('star', 'STAR'), ('rnav', 'ADC')]
    every = [card(key, 'LFXB', kind, 'pending', 'grid', name=f'Carte {kind} inventée') for key, kind in kinds]
    _open(c, cards=every, ship=True)
    for key, kind in kinds:
        _pick(c, SHA[key], 'LFXB', 'pending')
        c.until("!!document.querySelector('[data-planches] .pl-legend i[data-k=runway]')", timeout=25000, what=f'the runway under a {kind}')


@case('L1443', 'Cartes: under a ground chart the layer « Sol » of the Map, lit, with its box and the OpenStreetMap attribution; without the ground of the airfield the row stays written, off, with its cause',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 Dec 2026: « paintAids reçoit un calque sol pour les cartes de sol (GMC, ADC, APDC) », key `ground`, on at first, the words of the Map')
def l1443(c):
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXA')
    lat, lon = a['lat'], a['lon']
    ground = {'source': 'osm', 'attribution': 'OSM', 'items': [
        {'id': 'w1', 'kind': 'twy', 'name': 'A', 'line': [[lon - .006, lat + .002], [lon, lat + .003], [lon + .006, lat + .002]]},
        {'id': 'w2', 'kind': 'apron', 'name': 'P1', 'point': [lon, lat + .005]},
        {'id': 'n1', 'kind': 'hold', 'name': 'A1', 'point': [lon - .003, lat + .0025]}]}
    near = {'frame': 'bl', 'box': BOX, 'corners': corners('LFXA', scale=12000)}
    two = [card('vac', 'LFXA', 'ADC', 'pending', 'grid', name='Carte d’aérodrome inventée', georef=near),
           card('ils', 'LFXB', 'GMC', 'pending', 'grid', name='Carte de sol inventée',
                georef={'frame': 'bl', 'box': BOX, 'corners': corners('LFXB', scale=12000)})]
    b = next(x for x in AIRFIELDS if x['icao'] == 'LFXB')
    runway = lambda f: [{'id': '09', 'lat': f['lat'] - .001, 'lon': f['lon'] - .006}, {'id': '27', 'lat': f['lat'] + .001, 'lon': f['lon'] + .006}]
    aids = {'ground': {'LFXA': ground}, 'runwaysBy': {'LFXA': runway(a), 'LFXB': runway(b)}}
    state = "[...document.querySelectorAll('[data-planches] .pl-legend [data-layer=ground]')].map(b => [b.checked, b.disabled])"
    row = "(document.querySelector('[data-planches] .pl-legend [data-layer=ground]')?.closest('li')?.textContent || '').trim()"
    note = "(document.querySelector('[data-planches] [data-attrib]:not([hidden])')?.textContent || '')"
    _open(c, cards=two, aids=aids, ship=True)
    _pick(c, SHA['vac'], 'LFXA', 'pending')
    c.js(_REAL_PAINTER)
    c.until("!!document.querySelector('[data-planches] [data-layer=ground]:checked')", timeout=25000, what='the layer of the ground, lit')
    c.eq(c.js(f'() => {state}'), [[True, False]], 'with its box')
    for _ in range(2):      # off and on again: the noting painter was put in after the first drawing
        c.tap('[data-planches] [data-layer=ground]')
    c.until("(window.__pl.real || []).some(p => p.r && p.r.ground > 0)", timeout=25000, what='the painter of the Map draws the taxiway, the apron, the holding point')
    c.eq(c.js(f'() => {note}'), '© OpenStreetMap contributors, ODbL', 'the attribution in the corner')
    # the runway of the base, in its colour, on the canvas that carries the ground: drawn after it, never covered
    purple = """() => { const cv = document.querySelector('[data-planches] [data-traces]'), d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data;
      let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200 && Math.abs(d[i] - 123) < 20 && Math.abs(d[i + 1] - 31) < 20 && Math.abs(d[i + 2] - 162) < 20) n++; return n }"""
    c.ok(c.js(purple) > 100, str(c.js(purple)), 'the runway of the base is drawn above the ground')
    if c.lang == 'fr':
        c.eq([c.js(f'() => {row}'), c.text('[data-planches] [data-aids-note]') if c.count('[data-planches] [data-aids-note]') else ''], ['Sol', ''], 'the word of the Map, nothing about the points of the base')
    c.settle()
    _shot(c, 'L1443_sol')
    c.tap('[data-planches] [data-layer=ground]')
    c.wait(300)
    c.eq(c.js(f'() => {note}'), '', 'the box puts the ground out, and its attribution')
    c.tap('[data-planches] [data-layer=ground]')
    _pick(c, SHA['ils'], 'LFXB', 'pending')
    c.until("!!document.querySelector('[data-planches] [data-empty=ground]')", timeout=25000, what='no ground on this computer: the row stays written')
    c.eq(c.js(f'() => {state}'), [[False, True]], 'off, and it cannot be lit')
    if c.lang == 'fr':
        c.eq(c.js(f'() => {row}'), 'Sol\u202f: pas lu pour ce terrain. Sur la Carte, ouvrez la fiche du terrain, puis «\u202fSol\u202f».', 'with its cause')
    c.settle()
    _shot(c, 'L1443_sol_absent')
    href = c.js("() => document.querySelector('[data-planches] [data-go-map]')?.getAttribute('href') || ''")
    head, _, view = href.partition('view=')
    west, south, east, north = [float(v) for v in view.split(',')] if view else [0, 0, 0, 0]
    c.ok(head == '?app=pilot#maps?' and west < b['lon'] < east and south < b['lat'] < north, href, 'the word « Carte » is a link to the Map on this airfield')
    c.tap('[data-planches] [data-go-map]')
    c.until("location.search.includes('app=pilot') && !!document.querySelector('.mp-box canvas.mp-over')", timeout=25000, what='the Map opens')


@case('L1444', 'Cartes: an export refused for unreadable or duplicate entries leaves a block that stays: one sentence and one list per file at fault, seven cards '
      'then « et n autres »; a chart name is text only; the button still tries again, and an export that is written removes the block', 'L', tags=('data', 'planches'),
      designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 December 2026 (his sentence and « un BLOC qui reste tant que l’export est bloqué ») ; Sécurisation: « name » is a title read in a PDF, text only')
def l1444(c):
    if c.width < 1000:
        return
    hostile = '<img src=x onerror="window.__pwn=1">'
    nine = [{'icao': 'LFXA', 'page': i + 1, 'kind': 'IAC', 'name': 'Approche inventée %d' % (i + 1)} for i in range(7)]
    causes = [{'file': 'delivered', 'count': 1, 'cards': [{'icao': 'LFXC', 'kind': 'SID', 'runway': '14'}], 'more': 0},
              {'file': 'verdicts', 'count': 9, 'cards': nine, 'more': 2},
              {'file': 'export', 'count': 2, 'cards': [{'icao': 'LFXB', 'page': 2, 'kind': 'VAC', 'name': 'Approche à vue inventée'}], 'more': 1},
              {'file': 'ailleurs', 'count': 3, 'cards': [], 'more': 0}]
    trap = [{'file': 'export', 'count': 1, 'cards': [{'icao': 'LFXB', 'page': 2, 'kind': 'VAC', 'name': hostile}], 'more': 0}]
    said = ("() => [...document.querySelectorAll('[data-planches] [data-ship-blocked] [data-ship-cause]')].map(p => [p.dataset.shipCause, p.textContent, "
            "p.nextElementSibling?.tagName === 'UL' ? [...p.nextElementSibling.children].map(li => li.textContent) : []])")
    _open(c, cards=ship_cards(), ship=True, shipCauses=[causes, trap])
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the plan reads')
    c.tap('[data-planches] [data-ship-open]')
    c.tap('[data-planches] [data-ship-write]')
    c.until("!!document.querySelector('[data-planches] [data-ship-blocked]')", what='the block of a refused export')
    got = c.js(said)
    c.eq([g[0] for g in got], ['verdicts', 'export', 'delivered'], 'one group per file of the closed list, in a fixed order; an unknown file says nothing')
    c.eq([len(got[0][2]), got[0][2][-1][:4] in ('et 2', 'and ', 'und ', 'y 2 ')], [8, True], 'seven cards then the rest')
    ends = c.js("() => [...document.querySelectorAll('[data-planches] [data-ship-head], [data-planches] [data-ship-foot]')].map(p => p.textContent)")
    if c.lang == 'fr':
        c.eq(ends, ['L’export n’a pas été enregistré. Vos calages restent sur ce poste. Signalez-le.'], 'the head once, with the gesture, and no foot under the scroll')
        c.eq([g[1] for g in got], ['Dans vos verdicts : 9 entrées illisibles ou en double.', 'Dans l’export précédent : 2 entrées illisibles ou en double.',
                                   'Dans les calages livrés avec la suite : 1 entrée illisible ou en double — défaut de la suite.'],
             'one short line per file')
        c.eq([got[0][2][0], got[0][2][-1], got[1][2][1]], ['LFXA · Approche inventée 1 · page 1', 'et 2 autres', 'et 1 autre'], 'the lines of the cards')
    c.ok(not c.js("() => window.__notes.some(n => /export/i.test(n))"), str(c.js("() => window.__notes")), 'no note that would fade: the block says it')
    c.settle()
    seen = c.js("""() => { const r = document.querySelector('[data-planches]'), box = s => r.querySelector(s).getBoundingClientRect(), z = r.querySelector('[data-ship-zone]');
      return { zone: z.clientHeight, more: z.scrollHeight - z.clientHeight, under: box('[data-ship-write]').bottom <= box('[data-ship-zone]').top + 1,
        chips: box('.pl-chips').bottom, row: box('[data-groups] [data-key]').bottom, height: innerHeight } }""")
    c.ok(seen['zone'] <= min(.26 * seen['height'], 260) + 1 and seen['more'] > 0 and seen['under'], str(seen), 'the block and the list share one bounded zone that scrolls, under the buttons')
    c.ok(seen['chips'] < seen['height'] and seen['row'] < seen['height'] - 40, str(seen), 'the chips and the first chart of the queue stay on the screen')
    _shot(c, 'L1444_export_bloque')
    c.eq(c.js("() => document.querySelector('[data-planches] [data-ship-write]').disabled"), False, 'the button stays active')
    c.tap('[data-planches] [data-ship-write]')
    c.until('window.__pl.refused === 2', what='tried again, refused again')
    c.until("!!document.querySelector('[data-planches] [data-ship-blocked]') && !document.querySelector('[data-planches] [data-ship-write]')?.disabled", what='the block stays')
    named = c.js(said)
    c.ok(len(named) == 1 and hostile in named[0][2][0] and c.js("() => !window.__pwn && !document.querySelector('[data-planches] [data-ship] img')"), str(named), 'the block says the last refusal ; the name read in the PDF is text, never markup')
    c.tap('[data-planches] [data-ship-write]')
    c.until("window.__pl.delivered === 1 && !document.querySelector('[data-planches] [data-ship-blocked]')", what='written: the block goes')
    c.check_errors()


@case('L1445', 'Cartes: a base with no runway threshold for the airfield draws neither the line nor the numbers, and the legend says it on a row that is off, with no gesture', 'L',
      tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 December 2026, after the user\u2019s capture of a visual approach chart with no « Piste » row: « Piste : aucun seuil dans la base pour ce terrain. »')
def l1445(c):
    two = cards()
    next(x for x in two if x['sha256'] == SHA['ils'])['kind'] = 'VAC'
    b = next(x for x in AIRFIELDS if x['icao'] == 'LFXB')
    one = [{'id': '09', 'lat': b['lat'], 'lon': b['lon']}]      # one threshold only: thresholds there ARE, no line can be drawn, and nothing is claimed
    aids = {'runwaysBy': {'LFXA': [], 'LFXB': one}}
    _open(c, cards=two, aids=aids, ship=True)
    _pick(c, SHA['vac'], 'LFXA', 'pending')
    c.until("!!document.querySelector('[data-planches] [data-layer=vfr]')", timeout=25000, what='the legend of a visual approach chart')
    c.js(_REAL_PAINTER)
    for _ in range(2):      # off and on again: the noting painter was put in after the first drawing
        c.tap('[data-planches] [data-layer=vfr]')
    c.until('(window.__pl.real || []).some(p => p.r)', timeout=25000, what='the painter of the Map draws the aids')
    c.eq(c.js('() => Math.max(...window.__pl.real.filter(p => p.r).map(p => p.r.runways))'), 0, 'no threshold: the painter draws no runway number either, as on the capture')
    c.eq(c.count('[data-planches] .pl-legend li:not([data-empty]) i[data-k=runway]'), 0, 'and no line of runway in the legend')
    row = "(document.querySelector('[data-planches] .pl-legend [data-empty=runway]')?.textContent || '').trim()"
    c.until("!!document.querySelector('[data-planches] .pl-legend [data-empty=runway]')", timeout=8000, what='the row that says why')
    c.eq(c.count('[data-planches] .pl-legend [data-empty=runway] input, [data-planches] .pl-legend [data-empty=runway] a, [data-planches] .pl-legend [data-empty=runway] button'), 0, 'off, with no gesture')
    if c.lang == 'fr':
        c.eq(c.js(f'() => {row}'), 'Piste\u202f: aucun seuil dans la base pour ce terrain.', 'the sentence')
    c.settle()
    _shot(c, 'L1445_sans_seuil')
    _pick(c, SHA['ils'], 'LFXB', 'pending')
    c.until("!!document.querySelector('[data-planches] [data-layer=vfr]')", timeout=25000, what='the legend of the other chart')
    c.settle()
    c.eq(c.count('[data-planches] .pl-legend [data-empty=runway]'), 0, 'thresholds there are: the row never says there is none')


@case('L1446', 'Cartes: when the launcher finds no delivered file in its folder the banner adds one grey line, with no figure; a launcher that does not say it adds nothing', 'L',
      tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 December 2026: « Les calages livrés avec la suite ne sont pas lus sur ce poste. », nothing else; an older launcher: unknown, nothing is said')
def l1446(c):
    line = '[data-planches] [data-ship-absent]'
    # without the delivered file the launcher knows nothing of it (tools/charts_delivery.py): no card delivered, none « another edition », none that replaces a delivered verdict
    bare = [{k: v for k, v in x.items() if k not in ('notApplied', 'deliveredBehind', 'withdrawal')} for x in ship_cards() if x.get('source') != 'delivered']
    _open(c, cards=bare, ship=True, planAbsent=True)
    c.until(f"!!document.querySelector('{line}')", timeout=25000, what='the grey line of the banner')
    _plate_shown(c)
    if c.lang == 'fr':
        rest = c.js("() => { const all = document.querySelector('[data-planches]').cloneNode(true); all.querySelector('[data-ship-absent]').remove(); return all.textContent }")
        c.eq([w for w in ('calage livré', 'même édition', 'verdict livré') if w in rest], [], 'nothing else on the screen speaks of a delivered calibration')
    if c.lang == 'fr':
        c.eq(c.text(line).strip(), 'Les calages livrés avec la suite ne sont pas lus sur ce poste.', 'the sentence, alone')
    c.eq(c.count(line), 1, 'once')
    c.ok(c.js(f"() => getComputedStyle(document.querySelector('{line}')).color !== getComputedStyle(document.querySelector('[data-planches] [data-ship-waiting]')).color"),
         'grey', 'in the muted colour, apart from the count')
    c.settle()
    _shot(c, 'L1446_livres_non_lus')
    for over, what in (({'planAbsent': False}, 'the delivered file is read'), ({}, 'an older launcher: the field is absent')):
        _open(c, cards=ship_cards(), ship=True, **over)
        c.until("!!document.querySelector('[data-planches] [data-ship-waiting]')", timeout=25000, what='the banner')
        c.eq(c.count(line), 0, what + ': no line')


@case('L1447', 'Cartes: a verdict saved in the export and not delivered is withdrawn by the same gesture, « Retirer ce verdict », with the grey line of its case; above a delivered verdict no grey line, and the refusal says why', 'L',
      tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='SOG-0938 (part 2) and the words of the ergonomist, 16 December 2026: one gesture, one name')
def l1447(c):
    gest = "() => [...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"
    cs = ship_cards()
    next(x for x in cs if x['sha256'] == SHA['ils'])['delivery'] = 'exported'      # saved too, but above a delivered verdict
    _open(c, cards=cs, ship=True)
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line, on the computer that delivers')
    fr = c.lang == 'fr'
    _pick(c, SHA['ils'], 'LFXB', 'verified')
    c.ok('withdraw' in c.js(gest) and not c.count('[data-planches] [data-withdraw-why]'), str(c.js(gest)), 'above a delivered verdict: the button, no grey line')
    c.tap('[data-planches] [data-gesture=withdraw]')
    c.until("(window.__pl.withdraws || []).length === 1 && window.__notes.length > 0", what='the launcher refuses, and the page says it')
    if fr:
        c.ok(c.js("() => window.__notes.some(n => n.startsWith('Ce verdict remplace un verdict livré\u202f: pour en changer, donnez un autre verdict.'))"), str(c.js('() => window.__notes')), 'why, and what to do')
    _pick(c, SHA['rnav'], 'LFXA', 'verified')      # never saved: no grey line, and « Annuler » of the note gives it back
    c.tap('[data-planches] [data-gesture=withdraw]')
    c.until("(window.__pl.withdraws || []).length === 2 && [...document.querySelectorAll('button, a')].some(b => b.textContent.trim() === 'Annuler')", what='the note of the withdrawal, with « Annuler »')
    if fr:
        c.ok(c.js("() => window.__notes.some(n => n.startsWith('LFXA · Approche RNAV RWY 09\u202f: verdict retiré'))"), str(c.js('() => window.__notes')), 'what the note says')
    c.eq(c.count('[data-planches] [data-gesture=withdrawUndo]'), 0, 'nothing to cancel in the export: no « Annuler le retrait »')
    c.page.get_by_role('button', name='Annuler').first.click()
    c.until("window.__pl.undos.length === 1 && !!document.querySelector('[data-planches] [data-gesture=withdraw]')", what='« Annuler » gives the verdict back')
    _pick(c, SHA['vacb'], 'LFXB', 'refused')
    c.ok('withdraw' in c.js(gest), str(c.js(gest)), 'a verdict saved in the export has its button')
    if fr:
        c.eq(c.text('[data-planches] [data-gesture=withdraw]'), 'Retirer ce verdict', 'one gesture, one name')
        c.eq(c.text('[data-planches] [data-withdraw-why]'), 'Retiré, il n’entrera pas dans la suite.', 'the grey line says the case')


@case('L1448', 'Cartes: against the REAL launcher on a throw-away copy of the suite — a « Calage faux » saved in the export and not delivered is withdrawn; where the card goes, what the banner says, then the export saved again', 'L',
      tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='SOG-0938 (part 2), 16 December 2026: the ergonomist’s two facts (where the card goes; must the export be saved again, and does the banner say it)')
def l1448(c):
    import base64
    import hashlib
    import sys
    import tempfile
    from pathlib import Path
    from lib import ROOT, AERO_CYCLE, aero_docs
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    from cases.chart_pages import Data, document, entry, raw, _mod
    A = _mod()
    import aero_chart_local as L
    import charts_delivery as D
    pdfs = [base64.b64decode(pdf(n)) for n in ('LFXA APPROCHE A VUE', 'LFXB DEPART')]
    sha_of = lambda b: hashlib.sha256(b).hexdigest()
    georef = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'frame': 'bl', 'box': [10.0, 20.0, 410.0, 575.0],
              'corners': [[1.45, 44.45], [1.55, 44.45], [1.55, 44.55], [1.45, 44.55]]}
    pages = [entry(A, sha256=sha_of(b), page=1, aerodrome='LFXA', genres=['VAC'], title=title, titleFrom='page', genreFrom='review', georef=g, bytes=len(b), cycle=AERO_CYCLE)
             for b, title, g in zip(pdfs, ('VAC calée inventée', 'VAC sans calage inventée'), (georef, None))]
    pages.sort(key=lambda e: (e['aerodrome'], e['sha256'], e['page']))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        data, suite = Path(td) / 'data', Path(td) / 'suite'
        data.mkdir()
        _suite_copy(suite)
        (suite / 'frame' / 'aerodb' / 'chart_verdicts.json').write_bytes(D.body_of({}))      # the suite carries a delivered file, empty
        d = Data()
        d.root = str(data)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(raw(A, document(A, pages)))
        for b in pdfs:
            d.write_bytes(A.REVIEW + ('sources', sha_of(b) + '.pdf'), b)
        geom = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
        L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(), 'files': {'eaip/2026-11-26/AD_2_LFXA_VAC.pdf': {'sha256': sha_of(pdfs[0]), 'size': 1000, 'mtime': 1}},
                                  'read': {sha_of(pdfs[0]): {'pages': 1, 'boxes': {'1': geom}, 'native': {}}}})
        for path, value, policy in aero_docs(extra={'aerodromes': [{'icao': 'LFXA', 'name': 'Les Aubes-sur-Mer', 'lat': 44.5, 'lon': 1.5, 'elev': 100}]}):
            if policy == 'reference':
                d.write_json(tuple(path.split('/')), value)
        proc, port = _trial_launcher(data, root=suite)
        try:
            c.base = f'http://127.0.0.1:{port}'
            c.open('data?view=planches', app='maintenance', wait=False, docs=[['device/level.json', {'level': 3}, 'cache']])
            c.page.wait_for_timeout(6000)       # the launcher sends Clear-Site-Data on the page: the frame starts again against the real launcher
            chip = lambda k: c.js(f"+document.querySelector('[data-planches] [data-chip={k}] small').textContent")
            chips = lambda: {k: chip(k) for k in ('pending', 'uncalibrated', 'verified', 'refused')}
            block = lambda: c.js("(document.querySelector('[data-planches] [data-ship]')?.innerText || '').split('\\n').map(x => x.trim()).filter(Boolean)")
            _seen(c, "!!document.querySelector('[data-planches] [data-gesture=bad]:not([disabled])')", timeout=30000, what='the calibrated chart is shown')
            start = chips()
            c.tap('[data-planches] [data-gesture=bad]')
            _seen(c, "+document.querySelector('[data-planches] [data-chip=refused] small').textContent === 1", timeout=30000, what='« Calage faux » is written')
            c.tap('[data-planches] [data-ship-open]')
            c.tap('[data-planches] [data-ship-write]')
            _seen(c, "!!document.querySelector('[data-planches] [data-ship-exported]')", timeout=30000, what='saved in the export')
            saved = block()
            c.tap('[data-planches] [data-chip=refused]')
            c.tap('[data-planches] [data-groups] [data-key]')
            _seen(c, "!!document.querySelector('[data-planches] [data-gesture=withdraw]:not([disabled])')", timeout=30000, what='« Retirer ce verdict » on the saved verdict')
            c.eq(c.text('[data-planches] [data-gesture=withdraw]'), 'Retirer ce verdict', 'the button')
            c.js("() => [...document.querySelectorAll('button')].filter(b => b.textContent.trim() === '✕').forEach(b => b.click())")      # the notes hide the column that is shot
            c.settle()
            _shot(c, 'L1448_dans_l_export')
            c.tap('[data-planches] [data-gesture=withdraw]')
            _seen(c, "!!document.querySelector('[data-planches] [data-gesture=withdrawUndo]')", timeout=30000, what='the withdrawal is written on this computer')
            _seen(c, "!!document.querySelector('[data-planches] [data-ship-waiting]')", timeout=30000, what='the banner says that something waits')
            after, waiting = chips(), block()
            word = c.js("[...document.querySelectorAll('[data-planches] [data-key] .pl-w')].map(e => e.textContent)")
            c.js("() => [...document.querySelectorAll('button')].filter(b => b.textContent.trim() === '✕').forEach(b => b.click())")      # the notes hide the column that is shot
            c.settle()
            _shot(c, 'L1448_retrait_a_exporter')
            lit = c.js("document.querySelector('[data-planches] [data-chip][aria-pressed=true], [data-planches] [data-chip][aria-selected=true], [data-planches] [data-chip].on, [data-planches] [data-chip].active')?.dataset.chip")
            listed = c.count('[data-planches] [data-groups] [data-key]')
            c.tap('[data-planches] [data-ship-open]')
            rows = c.js("[...document.querySelectorAll('[data-planches] [data-ship-list] li')].map(e => e.innerText.replace(/\\n/g, ' | '))")
            c.tap('[data-planches] [data-ship-write]')
            _seen(c, "!document.querySelector('[data-planches] [data-ship-waiting]') && !document.querySelector('[data-planches] [data-ship-write]')", timeout=30000, what='saved again')
            # read again by the page from nothing: several reads of the launcher in a row, each still there when the page comes for it (tools/regen_jobs.py, 66941c2a21)
            c.page.reload()
            _seen(c, "!!document.querySelector('[data-planches] [data-ship-exported], [data-planches] [data-ship-blocked]')", timeout=30000, what='the banner, after a reload')
            c.eq(block(), ['1 retrait dans l’export\u202f: il partira avec une prochaine mise à jour, une fois contrôlé et intégré.'], 'saved again: the withdrawal is in the export, nothing waits, and it is named')
            _seen(c, "!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=30000, what='the list, after the reload')
            c.tap('[data-planches] [data-groups] [data-key]:has-text("retrait")')
            _seen(c, "document.querySelector('[data-planches] [data-side] .pl-fact strong')?.textContent === 'Retrait dans l’export, pas encore dans la suite'", timeout=30000, what='the card says the withdrawal is in the export')
            c.js("() => [...document.querySelectorAll('button')].filter(b => b.textContent.trim() === '✕').forEach(b => b.click())")
            c.settle()
            _shot(c, 'L1448_retrait_dans_l_export')
            # and the other branch, with the REAL answer: a « wrong » given over a saved « good » comes back to it, with no mark of a withdrawal
            close = "() => [...document.querySelectorAll('button')].filter(b => b.textContent.trim() === '✕').forEach(b => b.click())"
            def card_of(k, gesture):
                c.tap(f'[data-planches] [data-chip={k}]')
                c.tap('[data-planches] [data-groups] [data-key]')
                _seen(c, f"!!document.querySelector('[data-planches] [data-gesture={gesture}]:not([disabled])')", timeout=30000, what=f'the card, with « {gesture} »')
            c.tap('[data-planches] [data-gesture=good]')
            _seen(c, "+document.querySelector('[data-planches] [data-chip=verified] small').textContent === 1", timeout=30000, what='« Calage bon » over the withdrawal')
            c.tap('[data-planches] [data-ship-open]')
            c.tap('[data-planches] [data-ship-write]')
            _seen(c, "!document.querySelector('[data-planches] [data-ship-waiting]') && !document.querySelector('[data-planches] [data-ship-write]')", timeout=30000, what='the « good » is saved')
            c.js(close)
            card_of('verified', 'bad')
            c.tap('[data-planches] [data-gesture=bad]')
            _seen(c, "+document.querySelector('[data-planches] [data-chip=refused] small').textContent === 1", timeout=30000, what='« Calage faux » over the saved « good »')
            c.js(close)
            card_of('refused', 'withdraw')
            _seen(c, "!!document.querySelector('[data-planches] [data-withdraw-why]')", timeout=30000, what='the grey line')
            c.eq(c.text('[data-planches] [data-withdraw-why]'), 'Revient au verdict déjà dans l’export\u202f: calage bon.', 'what the real launcher says comes back')
            c.js(close)
            c.tap('[data-planches] [data-gesture=withdraw]')
            _seen(c, "[...document.querySelectorAll('button, a')].some(b => b.textContent.trim() === 'Annuler')", timeout=30000, what='the note, with « Annuler »')
            c.ok(c.js("() => document.body.innerText.includes('revenu au verdict déjà dans l’export, calage bon.')"), 'note', 'what the note says')
            c.eq((chip('verified'), chip('refused'), c.text('[data-planches] [data-side] .pl-fact strong'), c.count('[data-planches] [data-gesture=withdrawUndo]')),
                 (1, 0, 'Dans l’export, pas encore dans la suite', 0), 'the saved verdict is back, and nothing says « retiré »')
            c.tap('button:has-text("Annuler"), a:has-text("Annuler")')
            _seen(c, "+document.querySelector('[data-planches] [data-chip=refused] small').textContent === 1", timeout=30000, what='« Annuler » gives the « wrong » back')
            c.eq((start['pending'], after['pending'], after['refused']), (1, 1, 0), 'the card goes back under « À vérifier »')
            c.ok('retrait à exporter' in word, str(word), 'with « retrait à exporter » on its line')
            c.ok(any('Livrer mes verdicts' in x for x in waiting), str(waiting), 'the banner is not mute: the export has to be saved again')
            c.eq(waiting[0], '1 retrait attend d’être livré.', 'and names what waits')
            c.eq((lit, listed), ('pending', 1), 'the chip follows the card: its count and the list say the same thing')
            c.eq(rows, ['LFXA · VAC calée inventée | retrait du verdict (calage faux)'], 'what the export writes')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:
                proc.kill()


@case('L1449', 'Cartes: a verdict newer than what is under it — the grey line « Revient au verdict … » before the gesture, « revenu au verdict … » with « Annuler » after it, and no mark of a withdrawal; on a computer that does not deliver too', 'L',
      tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='SOG-0938 and the words of the ergonomist, 16 December 2026: nothing says « retiré » when an older verdict comes back')
def l1449(c):
    gest = "() => [...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"
    close = "() => [...document.querySelectorAll('button')].filter(b => b.textContent.trim() === '✕').forEach(b => b.click())"
    marks = "() => /retrait|retiré|withdraw/i.test(document.querySelector('[data-planches] [data-side] .pl-fact')?.textContent + [...document.querySelectorAll('[data-planches] [data-key] .pl-w')].map(e => e.textContent).join(' '))"
    cs = ship_cards()
    by = {x['sha256']: x for x in cs}
    by[SHA['rnav']].update(status='refused', verdict='bad', withdrawTo={'from': 'export', 'v': 'good'})          # a « wrong » over a saved « good »
    by[SHA['ils']]['withdrawTo'] = {'from': 'delivered', 'v': 'bad'}                                             # a « good » over a delivered « wrong »
    by[SHA['vac']].update(keptWithdrawn=True, status='verified', verdict='good', source='local', delivery='local-only', localOnly='no-airport')      # a newer « good » that cannot leave: the export keeps the withdrawal
    _open(c, cards=cs, ship=True, aids={})      # the airfields are in the base: the runway and the points come from the same computer
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line, on the computer that delivers')
    fr = c.lang == 'fr'
    if fr:
        c.until("/retrait dans l’export/.test(document.querySelector('[data-planches] [data-ship-exported]')?.textContent || '')", what='a withdrawal the export keeps is named a withdrawal')
        c.ok(c.text('[data-planches] [data-ship-exported]').startswith('1 retrait dans l’export'), c.text('[data-planches] [data-ship-exported]'), 'never counted as a calibration')
    for n, (sha, icao, chip, line, word, name) in enumerate((
            ('rnav', 'LFXA', 'refused', 'Revient au verdict déjà dans l’export\u202f: calage bon.', 'revenu au verdict déjà dans l’export, calage bon.', 'export'),
            ('ils', 'LFXB', 'verified', 'Revient au verdict livré avec la suite\u202f: calage faux.', 'revenu au verdict livré avec la suite, calage faux.', 'livre')), 1):
        _pick(c, SHA[sha], icao, chip)
        if fr:
            c.eq(c.text('[data-planches] [data-withdraw-why]'), line, 'what comes back, said before the gesture')
        c.js(close)
        c.settle()
        _shot(c, f'L1449_revient_{name}_avant')
        c.tap('[data-planches] [data-gesture=withdraw]')
        c.until(f"(window.__pl.withdraws || []).length === {n} && [...document.querySelectorAll('button, a')].some(b => b.textContent.trim() === 'Annuler')", what='the note, with « Annuler »')
        if fr:
            c.ok(c.js(f"() => window.__notes.some(n => n.includes('{word}'))"), str(c.js('() => window.__notes')), 'what the note says')
        c.ok(not c.js(marks), c.text('[data-planches] [data-side] .pl-fact'), 'no mark of a withdrawal on the card or its line')
        c.eq(c.count('[data-planches] [data-gesture=withdrawUndo]'), 0, 'no « Annuler le retrait »')
        _shot(c, f'L1449_revient_{name}_apres')
        c.tap('button:has-text("Annuler"), a:has-text("Annuler")')
        c.until(f"(window.__pl.undos || []).length === {n}", what='undone by the token')
        c.js(close)
    # nothing is written for the export: the same gesture on a computer that does not deliver
    c.js("sessionStorage.setItem('pl-ship', 'no-repo')")
    c.page.reload()
    c.until("!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=20000, what='the queue is drawn')
    _pick(c, SHA['rnav'], 'LFXA', 'refused')
    c.settle()
    c.ok('withdraw' in c.js(gest), str(c.js(gest)), 'what only comes back needs no repository')

@case('L1450', 'Cartes: an approach whose airfield is not in the base while the procedures of the airfield give its runway — the runway is SEEN on the map and the line under it says where it comes from', 'L',
      tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 December 2026: a legend that announces a drawing which is not seen is refused; runway and points are two reads')
def l1450(c):
    if c.width < 1000:
        return
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXB')
    runway = [{'id': '09', 'lat': a['lat'] - .025, 'lon': a['lon'] - .03}, {'id': '27', 'lat': a['lat'] - .015, 'lon': a['lon'] + .03}]
    _open(c, aids={'missing': ['LFXB'], 'runwaysBy': {'LFXB': runway}}, airfields=[x if x['icao'] != 'LFXB' else {'icao': 'LFXB'} for x in AIRFIELDS])
    c.js(_AIDS_PAINTER)
    c.tap('[data-planches] [data-chip=pending]')
    c.tap(f'[data-planches] [data-key="{SHA["ils"]}:1:LFXB"]')
    _plate_shown(c)
    c.until("!!document.querySelector('[data-planches] [data-aids-note]')", what='the airfield is not in the base: said')
    if c.lang == 'fr':
        c.eq(c.text('[data-planches] [data-aids-note]'), 'Ce terrain n’est pas dans la base de ce poste\u202f: pas de points de la base pour aider à caler. La piste dessinée vient des procédures du terrain.', 'the two reads, each said')
    c.eq(c.count('[data-planches] .pl-legend [data-k=runway]'), 1, 'the legend names the runway')
    c.page.wait_for_timeout(1500)      # the map paints after its layer is added
    _shot(c, 'L1450_terrain_absent_piste_des_procedures')
    from PIL import Image
    shot = Image.open(SHOTS / f'L1450_terrain_absent_piste_des_procedures_{c.width}_{c.lang}.png').convert('RGB')
    purple = sum(1 for r, g, b in shot.crop((545, 105, 980, 750)).getdata() if abs(r - 0x7b) < 30 and abs(g - 0x1f) < 40 and abs(b - 0xa2) < 30)
    c.ok(purple > 100, f'{purple} pixels of the colour of the runway on the map', 'the runway the legend announces is seen')
    # and while the chart is moved by hand, where the runway is needed most
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel')
    c.page.wait_for_timeout(1500)
    _shot(c, 'L1450_en_ajustement')
    shot = Image.open(SHOTS / f'L1450_en_ajustement_{c.width}_{c.lang}.png').convert('RGB')
    purple = sum(1 for r, g, b in shot.crop((545, 105, 980, 750)).getdata() if abs(r - 0x7b) < 30 and abs(g - 0x1f) < 40 and abs(b - 0xa2) < 30)
    c.ok(purple > 60, f'{purple} pixels of the colour of the runway on the map, in adjustment', 'the runway is still seen')

@case('L1451', 'Cartes: the ladder of the starting position — a page never calibrated, an airfield that is not in the base but whose procedures give its runway: « Caler à la main » lays the chart on that runway, which is seen', 'L',
      tags=('data', 'planches'), designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 16 December 2026: airfield of the base, else runway of the procedures, else centre of the view; one function')
def l1451(c):
    if c.width < 1000:
        return
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXD')
    runway = [{'id': '14', 'lat': a['lat'] + .01, 'lon': a['lon'] - .02}, {'id': '32', 'lat': a['lat'] - .01, 'lon': a['lon'] + .02}]
    _open(c, aids={'missing': ['LFXD'], 'runwaysBy': {'LFXD': runway}}, airfields=[x if x['icao'] != 'LFXD' else {'icao': 'LFXD'} for x in AIRFIELDS])
    c.js(_AIDS_PAINTER)
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]')
    c.until("!!document.querySelector('[data-planches] [data-gesture=byHand]:not([disabled])')", timeout=25000, what='« Caler à la main » is offered: the runway gives a place')
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel')
    if c.lang == 'fr':
        c.ok('Position initiale\u202f: la planche sur la piste du terrain' in c.text('[data-planches] [data-side]'), c.text('[data-planches] [data-side]'), 'where the chart starts')
    c.page.wait_for_timeout(1500)      # the map paints after its layer is added
    _shot(c, 'L1451_depart_sur_la_piste')
    from PIL import Image
    shot = Image.open(SHOTS / f'L1451_depart_sur_la_piste_{c.width}_{c.lang}.png').convert('RGB')
    purple = sum(1 for r, g, b in shot.crop((545, 105, 980, 750)).getdata() if abs(r - 0x7b) < 30 and abs(g - 0x1f) < 40 and abs(b - 0xa2) < 30)
    c.ok(purple > 60, f'{purple} pixels of the colour of the runway on the map', 'the runway is in the picture')


PLAN_BOX = [20, 40, 400, 300]  # the frame of the plan under the map, in the frame of the page (bottom left)
PLAN_SCALE = 12000
PLAN_WORD = {'fr': 'plan du terrain', 'en': 'aerodrome plan', 'de': 'Flugplatzplan', 'es': 'plano del aeródromo'}
# the thresholds of the runway in the base, round the airfield (1.2 km, slightly turned), and what the printed plan must draw to match them
RWY_DLON, RWY_DLAT = .00806, .0006
PAGE_RWY = ((130, 400), (290, 430))  # the ends of the runway that the map draws on the page of `plan_pdf`


def plan_runway(icao):
    """The two thresholds of the base for an airfield of the plan cases, as the stub of the aids gives them."""
    a = next(x for x in AIRFIELDS if x['icao'] == icao)
    return [{'id': '09', 'lat': a['lat'] - RWY_DLAT, 'lon': a['lon'] - RWY_DLON}, {'id': '27', 'lat': a['lat'] + RWY_DLAT, 'lon': a['lon'] + RWY_DLON}]


def plan_corners(icao):
    """The four corners of the frame of the plan laid at the airfield, north up, at the scale of the plan (the order of `corners`)."""
    a = next(x for x in AIRFIELDS if x['icao'] == icao)
    mpp = PLAN_SCALE * .0254 / 72
    w, h = (PLAN_BOX[2] - PLAN_BOX[0]) * mpp / 2, (PLAN_BOX[3] - PLAN_BOX[1]) * mpp / 2
    return [[a['lon'] + x / (111320 * math.cos(math.radians(a['lat']))), a['lat'] + y / 111320] for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]


def plan_ends(icao):
    """Where the plan draws the runway, in points of the page: the thresholds of the base, seen through the calibration the plan must have."""
    a = next(x for x in AIRFIELDS if x['icao'] == icao)
    mpp = PLAN_SCALE * .0254 / 72
    cx, cy = (PLAN_BOX[0] + PLAN_BOX[2]) / 2, (PLAN_BOX[1] + PLAN_BOX[3]) / 2
    return [(cx + sign * RWY_DLON * 111320 * math.cos(math.radians(a['lat'])) / mpp, cy + sign * RWY_DLAT * 111320 / mpp) for sign in (-1, 1)]


def page_corners(icao):
    """The four corners of the whole page (BOX) such that the runway the map draws on the page of `plan_pdf` is the runway of the base: the similarity (scale, turn, shift)
    that takes the two drawn ends to the two thresholds, applied to the corners of the frame."""
    a = next(x for x in AIRFIELDS if x['icao'] == icao)
    kx, ky = 111320 * math.cos(math.radians(a['lat'])), 111320
    metres = lambda r: complex((r['lon'] - a['lon']) * kx, (r['lat'] - a['lat']) * ky)
    wa, wb = (metres(r) for r in plan_runway(icao))
    za, zb = complex(*PAGE_RWY[0]), complex(*PAGE_RWY[1])
    s = (wb - wa) / (zb - za)
    out = []
    for x, y in ((BOX[0], BOX[1]), (BOX[2], BOX[1]), (BOX[2], BOX[3]), (BOX[0], BOX[3])):
        w = wa + s * (complex(x, y) - za)
        out.append([a['lon'] + w.real / kx, a['lat'] + w.imag / ky])
    return out


def plan_pdf():
    """A page with a map above and, under it, a real plan of the aerodrome: its own frame, the whole runway, a taxiway and an apron, a north arrow and a scale bar."""
    (x1, y1), (x2, y2) = plan_ends('LFXA')
    mpp = PLAN_SCALE * .0254 / 72
    bar = 200 / mpp
    return _wrap(f'1 1 0.97 rg 0 0 420 595 re f 0 0 0 RG 1.5 w 20 320 380 240 re S 6 w {PAGE_RWY[0][0]} {PAGE_RWY[0][1]} m {PAGE_RWY[1][0]} {PAGE_RWY[1][1]} l S 1 w [6 4] 0 d 130 400 m 90 360 110 340 160 350 c 300 375 l S [] 0 d '
                 f'0 0 0 rg BT /F1 16 Tf 34 534 Td (LFXA APPROCHE A VUE) Tj /F1 10 Tf 0 -16 Td (CARTE INVENTEE) Tj ET '
                 f'1.5 w 20 40 380 260 re S 7 w {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S 2.5 w 210 170 m 210 100 l S 150 100 m 270 100 l S 1.5 w 372 250 m 372 280 l S '
                 f'372 288 m 366 276 l 378 276 l f 3 w 40 62 m {40 + bar:.1f} 62 l S 1 w 40 58 m 40 66 l S {40 + bar:.1f} 58 m {40 + bar:.1f} 66 l S '
                 f'BT /F1 9 Tf 34 282 Td (PLAN DU TERRAIN INVENTE) Tj ET BT /F1 9 Tf 368 291 Td (N) Tj ET BT /F1 7 Tf 40 70 Td (0 200 m) Tj ET')


def plan_cards():
    """Two VAC pages with an aerodrome plan under the map. LFXA: the plan is calibrated by the thresholds of its runway (its chart has ONE page: the page and its plan are two sheets of one page, the plan says it is the plan and no number of page, K2383). LFXB: no
    threshold, no calibration. LFXC: the controls refused the fit."""
    page = card('vac', 'LFXA', 'VAC', 'pending', 'grid', name='Approche à vue inventée', controlled=True, residualPt=1.3,
                georef={'frame': 'bl', 'box': BOX, 'corners': page_corners('LFXA')})
    plan = card('vac', 'LFXA', 'VAC', 'pending', 'runway', name='Approche à vue inventée', controlled=True, residualPt=2.4, drawing='plan', box=PLAN_BOX,
                georef={'frame': 'bl', 'box': PLAN_BOX, 'corners': plan_corners('LFXA')})
    return [page, plan,
            card('vacb', 'LFXB', 'VAC', 'pending', 'grid', name='Vue du terrain', controlled=True, residualPt=.8, georef={'frame': 'bl', 'box': BOX, 'corners': page_corners('LFXB')}),
            card('vacb', 'LFXB', 'VAC', 'uncalibrated', name='Vue du terrain', cause='no-thresholds', drawing='plan', box=PLAN_BOX),
            card('park', 'LFXC', 'VAC', 'uncalibrated', name='Vue refusée', cause='contradicted', drawing='plan', box=PLAN_BOX)]


def _pick_key(c, key, chip):
    c.tap(f'[data-planches] [data-chip={chip}]')
    c.tap(f'[data-planches] [data-key="{key}"]')
    c.until("!!document.querySelector('[data-planches] [data-side] .pl-fact')", what='the line of fact of the chart')


@case('L1452', 'Cartes: the aerodrome plan under a VAC is a sheet of its own — its card, its title, the same gestures, the legend of a ground chart, a verdict on it never judges the page (nor the reverse), the export and the withdrawal name it, a hand calibration of a plan with no threshold starts at the scale of an aerodrome', 'L',
      tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=False, night=False,
      rule='the ergonomist, 18 December 2026 (SOG-0947): one card per sheet, one contract; AeroDB SPEC § 5 octies: `drawing: plan`, identity (sha256, page, drawing)')
def l1452(c):
    if c.width < 1000:
        return
    fr, word = c.lang == 'fr', PLAN_WORD[c.lang]
    vac, vacb = SHA['vac'], SHA['vacb']
    a = next(x for x in AIRFIELDS if x['icao'] == 'LFXA')
    ground = {'source': 'osm', 'attribution': 'OSM', 'items': [
        {'id': 'w1', 'kind': 'twy', 'name': 'A', 'line': [[a['lon'], a['lat']], [a['lon'], a['lat'] - .0009]]}, {'id': 'w2', 'kind': 'apron', 'name': 'P1', 'point': [a['lon'], a['lat'] - .0009]}]}
    aids = {'ground': {'LFXA': ground}, 'runwaysBy': {'LFXA': plan_runway('LFXA'), 'LFXB': plan_runway('LFXB'), 'LFXC': plan_runway('LFXC')}}
    # the bench is consistent: the runway the plan draws, put through the calibration of the plan, is the runway of the base
    (x1, y1), (x2, y2) = plan_ends('LFXA')
    cs = plan_corners('LFXA')
    lon = lambda x: cs[0][0] + (x - PLAN_BOX[0]) / (PLAN_BOX[2] - PLAN_BOX[0]) * (cs[1][0] - cs[0][0])
    lat = lambda y: cs[0][1] + (y - PLAN_BOX[1]) / (PLAN_BOX[3] - PLAN_BOX[1]) * (cs[3][1] - cs[0][1])
    c.ok(all(abs(lon(x) - r['lon']) < 1e-6 and abs(lat(y) - r['lat']) < 1e-6 for (x, y), r in zip(((x1, y1), (x2, y2)), plan_runway('LFXA'))), str((x1, y1, x2, y2)), 'the drawn runway is on the thresholds of the base')
    _open(c, cards=plan_cards(), ship=True, aids=aids, pdf=plan_pdf())
    c.tap('[data-planches] [data-chip=pending]')
    c.eq(sorted(c.js(_LIST)['rows']), sorted(['Approche à vue inventée', f'Approche à vue inventée · {word}', 'Vue du terrain']),
         'one line for the page, one for its plan, the sheet named after the title; no letter, no number of page (the document has one page, K2383)')
    # the dot stays on the first line of the title, long or short
    c.eq(c.js("""() => [...document.querySelectorAll('[data-planches] .pl-row[data-key]')].map(r => { const d = r.querySelector('.pl-dot').getBoundingClientRect(), t = r.querySelector('.pl-t'),
      l = (() => { const g = document.createRange(); g.selectNodeContents(t); return g.getClientRects()[0] })(), m = (d.top + d.bottom) / 2; return d.right <= t.getBoundingClientRect().left + 1 && m >= l.top && m <= l.bottom })"""),
         [True, True, True], 'the dot of a row is on the first line of its title')
    # the plan: its title, its method, the gestures of any calibrated chart, the legend of a ground chart
    _pick_key(c, f'{vac}:1:LFXA:plan', 'pending')
    _plate_shown(c)
    c.until("!!document.querySelector('[data-planches] [data-layer=ground]:checked')", timeout=25000, what='the layer of the ground, lit')
    c.eq(c.text('[data-planches] [data-head] h2'), f'LFXA · Approche à vue inventée · {word}', 'the title of the plan')
    if fr:
        c.eq(c.text('[data-planches] .pl-fact strong'), 'Calage automatique sur les extrémités de piste, écart de 2,4 pt au contrôle (seconde piste ou échelle graphique)', 'the method says the ends of the runway and where the gap is measured')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"), ['good', 'bad', 'byHand', 'pass'], 'the same gestures as a page')
    c.eq((c.count('[data-planches] .pl-legend [data-layer=vfr]'), c.count('[data-planches] .pl-legend [data-layer=ground]')), (0, 1), 'the legend of a ground chart: « Sol », no VFR point')
    c.page.wait_for_timeout(1500)      # the map paints after its layers are added
    _shot(c, 'L1452_plan_cale')
    from PIL import Image
    shot = Image.open(SHOTS / f'L1452_plan_cale_{c.width}_{c.lang}.png').convert('RGB')
    purple = [(x, y) for y in range(105, 760, 2) for x in range(545, 985, 2) if (lambda p: abs(p[0] - 0x7b) < 30 and abs(p[1] - 0x1f) < 40 and abs(p[2] - 0xa2) < 30)(shot.getpixel((x, y)))]
    c.ok(len(purple) > 60, f'{len(purple)} points of the colour of the runway', 'the runway of the base is on the map')
    c.tap('[data-planches] [data-gesture=good]')
    c.until("window.__pl.writes.length === 1", what='the verdict on the plan is written')
    c.eq(c.js('window.__pl.writes[0]'), {'sha256': vac, 'page': 1, 'icao': 'LFXA', 'drawing': 'plan', 'verdict': 'good'}, 'the verdict names the sheet')
    c.eq(c.js("window.__pl.cards.map(x => x.status + (x.drawing ? '/' + x.drawing : ''))"), ['pending', 'verified/plan', 'pending', 'uncalibrated/plan', 'uncalibrated/plan'], 'the page is not judged by the verdict of its plan')
    # the page: a verdict with no `drawing`, the legend of a VFR chart, and the plan keeps its own verdict
    _pick_key(c, f'{vac}:1:LFXA', 'pending')
    _plate_shown(c)
    c.until("!!document.querySelector('[data-planches] [data-layer=vfr]')", timeout=25000, what='the VFR points of the page')
    c.eq(c.count('[data-planches] .pl-legend [data-layer=ground]'), 0, 'the legend of a page keeps its VFR points and has no ground')
    c.eq(c.text('[data-planches] [data-head] h2'), 'LFXA · Approche à vue inventée', 'the title of the page, no sheet in it')
    c.tap('[data-planches] [data-gesture=bad]')
    c.until("window.__pl.writes.length === 2", what='the verdict on the page is written')
    c.eq(c.js('window.__pl.writes[1]'), {'sha256': vac, 'page': 1, 'icao': 'LFXA', 'verdict': 'bad'}, 'the page has no `drawing`: the plan is not touched')
    c.eq(c.js("window.__pl.cards.map(x => x.status + (x.drawing ? '/' + x.drawing : ''))"), ['refused', 'verified/plan', 'pending', 'uncalibrated/plan', 'uncalibrated/plan'], 'each sheet has its verdict')
    # the export names both sheets by the title (the same function as the list, K2383), the line under it says the action
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line of the verdicts that wait')
    c.tap('[data-planches] [data-ship-open]')
    got = c.js(_SHIP)
    if fr:
        c.eq(got['rows'], [['LFXA · Approche à vue inventée', 'calage faux'], ['LFXA · Approche à vue inventée · plan du terrain', 'calage bon']],
             'the list of the export tells the plan from its page by the title, as the list does')
    c.eq(len(got['rows']), 2, 'two entries, one per sheet')
    _shot(c, 'L1452_export')
    c.tap('[data-planches] [data-ship-cancel]')
    _pick_key(c, f'{vac}:1:LFXA:plan', 'verified')
    c.until("!!document.querySelector('[data-planches] [data-gesture=withdraw]')", what='« Retirer ce verdict » on the plan')
    c.tap('[data-planches] [data-gesture=withdraw]')
    c.until("(window.__pl.withdraws || []).length === 1", what='the withdrawal is asked')
    c.eq(c.js('window.__pl.withdraws[0]'), {'sha256': vac, 'page': 1, 'icao': 'LFXA', 'drawing': 'plan'}, 'the withdrawal names the sheet')
    c.eq(c.js("window.__pl.cards.map(x => x.status + (x.drawing ? '/' + x.drawing : ''))"), ['refused', 'pending/plan', 'pending', 'uncalibrated/plan', 'uncalibrated/plan'], 'the verdict of the page stays')
    # a plan with no threshold: the sentence of the ergonomist, the gestures of a page without calibration, and a hand calibration that starts at the scale of an aerodrome
    _pick_key(c, f'{vacb}:1:LFXB:plan', 'uncalibrated')
    _plate_shown(c)
    if fr:
        c.ok('Non calée\u202f: les deux extrémités de piste n’ont pas été trouvées, sur le plan ou dans la base.' in c.text('[data-planches] .pl-fact'), c.text('[data-planches] .pl-fact'), 'the cause is said in the words of the ergonomist')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-gesture]')].map(b => b.dataset.gesture)"), ['byHand', 'notAMap', 'pass'], 'where an uncalibrated page is today: by hand, set aside, pass')
    _shot(c, 'L1452_plan_non_cale')
    # the checks refused the fit: the sentence is the plan\'s, not the grid\'s
    c.tap('[data-planches] [data-key="' + SHA['park'] + ':1:LFXC:plan"]')
    c.until(f"document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key === '{SHA['park']}:1:LFXC:plan'", what='the plan refused by the checks is chosen')
    if fr:
        c.ok('le calage sur les extrémités de piste ne concorde pas avec la barre d’échelle ou la seconde piste du plan' in c.text('[data-planches] .pl-fact') and 'graduations' not in c.text('[data-planches] .pl-fact'), c.text('[data-planches] .pl-fact'), 'no grid in the sentence of a plan')
    c.tap(f'[data-planches] [data-key="{vacb}:1:LFXB:plan"]')
    c.until(f"document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key === '{vacb}:1:LFXB:plan'", what='the plan with no threshold is chosen again')
    _plate_shown(c)
    c.tap('[data-planches] [data-gesture=byHand]')
    c.until("!!document.querySelector('[data-planches] [data-save]')", timeout=25000, what='the adjustment panel')
    scale = c.js("document.querySelector('[data-planches] [data-scale]').textContent")
    c.ok(re.search(r'10[\u202f\u00a0 .,]?000', scale) is not None, scale, 'the chart starts at the scale of a ground chart (1:10 000), not at 1:250 000')
    c.tap('[data-planches] [data-save]')
    c.until("window.__pl.writes.length === 3", what='the hand calibration is written')
    w = c.js('window.__pl.writes[2]')
    c.eq((w['sha256'], w['page'], w['icao'], w['drawing'], w['verdict'], w['georef']['box']), (vacb, 1, 'LFXB', 'plan', 'manual', PLAN_BOX), 'the hand calibration of the plan names the sheet and keeps its frame')
    c.check_errors()


def _kept_local(**over):
    """chartsLocal() of a computer whose queue is absent: charts on the disk that no reader has read, with the closed cause of each (AeroDB, chart_unread.js)."""
    local = {'state': 'ok', 'reading': False, 'onDisk': 4, 'read': 0, 'calibrated': 0, 'stale': 0, 'aerodromes': {}, 'unreadCut': 0,
             'unread': [{'icao': 'LFMI', 'kind': 'VAC', 'cycle': '2026-12-17', 'why': 'unread'}, {'icao': 'LFLX', 'kind': 'IAC', 'cycle': '2026-12-17', 'why': 'failed'},
                        {'icao': 'LFXA', 'kind': 'SID', 'cycle': '2026-12-17', 'why': 'no-library'}, {'icao': 'LFXB', 'kind': 'VAC', 'cycle': '2026-12-17', 'why': 'reading'}]}
    local.update(over)
    return local


_KEPT_WORDS = {
    'head': {'fr': '4 cartes sur ce poste\u202f; aucune n’est encore lue.', 'en': '4 charts on this computer; none has been read yet.', 'de': '4 Karten auf diesem Rechner; keine wurde bisher gelesen.',
             'es': '4 cartas en este equipo; ninguna se ha leído aún.'},
    'more': {'fr': '4 autres cartes du poste pas encore lues.', 'en': '4 other charts of this computer not read yet.', 'de': '4 weitere Karten dieses Rechners noch nicht gelesen.',
             'es': '4 otras cartas de este equipo aún sin leer.'},
    'retry': {'fr': 'Réessayer', 'en': 'Try again', 'de': 'Erneut versuchen', 'es': 'Reintentar'},
    'many': {'fr': 'Lire ces cartes', 'en': 'Read these charts', 'de': 'Diese Karten lesen', 'es': 'Leer estas cartas'},
    'read': {'fr': 'Lire cette carte', 'en': 'Read this chart', 'de': 'Diese Karte lesen', 'es': 'Leer esta carta'},
    'pdf': {'fr': 'La lecture des PDF de ce lanceur est trop ancienne.', 'en': 'The PDF reading of this launcher is too old.', 'de': 'Das PDF-Lesen dieses Starters ist zu alt.',
            'es': 'La lectura de PDF de este lanzador es demasiado antigua.'},
    'reading': {'fr': 'Lecture des cartes de ce poste en cours.', 'en': 'The charts of this workstation are being read.', 'de': 'Die Karten dieses Rechners werden gelesen.',
                'es': 'Lectura de las cartas de este equipo en curso.'}}
_KEPT_LINES = """() => [...document.querySelectorAll('[data-planches] [data-kept-line]')].map(l => ({ why: l.dataset.why, icao: l.dataset.icao, text: l.querySelector('[data-kept-text]').textContent.trim().replace(/[ \\n\\t]+/g, ' '), gesture: (l.querySelector('[data-kept-do]') || {}).textContent || '' }))"""


@case('K2060', 'Cartes: the queue is absent but charts are kept on this computer — the page says THEIR count, one line per chart with its closed cause (not read yet, reading failed, PDF reading missing with the sentence of pdf_cause.js, reading in progress), never « no chart read », and its gesture is « Try again » (a chart never tried: « Read this chart »), never « Lire les cartes », in four languages',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist of 19 Dec 2026: a chart opened from the Map is read at once; what remains is a defect said with its cause; one truth for « charts read » (chartsLocal().unread)')
def l1469(c):
    w = _KEPT_WORDS
    _open(c, queue={'state': 'absent'}, local=_kept_local(), pdfReady={'state': 'ok', 'ready': False, 'cause': 'old'}, ready=False)
    c.until("!!document.querySelector('[data-planches] [data-kept-line]')", what='the kept charts are listed')
    c.eq(c.text('[data-planches] [data-kept-head]'), w['head'][c.lang], 'the count of the charts kept on this computer, none read')
    got = c.js(_KEPT_LINES)
    c.eq([(x['why'], x['icao']) for x in got], [('unread', 'LFMI'), ('failed', 'LFLX'), ('no-library', 'LFXA'), ('reading', 'LFXB')], 'one line per chart, in the order of the answer, with its closed cause')
    c.eq([x['gesture'] for x in got], ['', '', '', ''], 'no line carries a button: a gesture on ONE line that relaunches ALL the charts would promise something else')
    c.eq(c.count('[data-planches] [data-kept-do]'), 1, 'ONE gesture, at the head of the list')
    c.eq(c.text('[data-planches] [data-kept-do]'), w['many'][c.lang], 'it says what it does: two charts can be read (not read yet, failed): « Lire ces cartes »')
    c.ok(c.js("!document.querySelector('[data-planches] [data-kept-do]').disabled && document.querySelector('[data-planches] [data-kept-do]').compareDocumentPosition(document.querySelector('[data-planches] [data-kept-line]')) & Node.DOCUMENT_POSITION_FOLLOWING"), 'ok', 'lit, and above the list (in view at 390)')
    words = {'fr': ['pas encore lue', 'lecture échouée, raison inconnue', 'pas encore lue', 'lecture en cours'], 'en': ['not read yet', 'reading failed, unknown reason', 'not read yet', 'being read'],
             'de': ['noch nicht gelesen', 'Lesen fehlgeschlagen, Grund unbekannt', 'noch nicht gelesen', 'wird gelesen'], 'es': ['aún sin leer', 'lectura fallida, motivo desconocido', 'aún sin leer', 'se está leyendo']}[c.lang]
    c.ok(all(wd in x['text'] for x, wd in zip(got, words)), str([x['text'] for x in got]), 'every line says its state, the one that is being read too')
    if c.lang == 'fr':
        c.eq([x['text'] for x in got], ['LFMI · Carte à vue (VAC)\u202f: pas encore lue.', 'LFLX · Approche\u202f: lecture échouée, raison inconnue.', 'LFXA · Départ\u202f: pas encore lue.', 'LFXB · Carte à vue (VAC)\u202f: lecture en cours.'],
             'the words of the four states, with the thin space before the colon')
    c.eq(c.count('[data-planches] [data-kept-lib]'), 1, 'the state of the launcher (the PDF reading) is said ONCE above the list, not on every line')
    c.ok(w['pdf'][c.lang] in c.text('[data-planches] [data-kept-lib]'), c.text('[data-planches] [data-kept-lib]'), 'with the sentence of pdf_cause.js (the cause that pdfReady gives)')
    c.eq(c.count('[data-planches] [data-kept-line] [data-cause]'), 0, 'no line repeats it')
    c.eq(any('pdfium' in x['text'].lower() for x in got), False, 'the name of a library is never said')
    c.eq(c.count('[data-planches] [data-kept-reading]'), 0, 'the general sentence of a reading in progress leaves: one state, one place (the line of the chart says it)')
    c.eq(c.count('[data-planches] [data-go-charts]'), 0, 'no sentence sends a chart that was opened to « Lire les cartes »')
    c.eq(c.js("/Aucune carte lue|No chart read/.test(document.querySelector('[data-planches]').textContent)"), False, 'never « no chart read » when four are kept')
    _shot(c, 'K2060_poste_sans_file')
    # nothing failed: the gesture is « Read this chart », not « Try again » (a chart never tried)
    c.js("window.__pl.local = { ...window.__pl.local, unread: window.__pl.local.unread.filter(x => x.why === 'unread') }; window.__pl.retried = []")
    c.tap('[data-planches] [data-kept-do]')
    c.until("window.__pl.retried.length === 1", what='the gesture asks AeroDB to read again')
    c.until("!document.querySelector('[data-planches] [data-kept-line][data-why=failed]')", what='the page is read again after the gesture')
    c.eq(c.text('[data-planches] [data-kept-do]'), w['read'][c.lang], 'a single chart to read: « Lire cette carte »')
    _shot(c, 'K2060_jamais_tentee')
    # nothing left to relaunch (one is being read, one is held by the PDF reading): the gesture is off and the reason is beside it
    c.js("window.__pl.local = { ...window.__pl.local, unread: [{ icao: 'LFXA', kind: 'SID', cycle: '2026-12-17', why: 'no-library' }, { icao: 'LFXB', kind: 'VAC', cycle: '2026-12-17', why: 'reading' }] }; window.__pl.retried = []")
    c.tap('[data-planches] [data-kept-do]')
    c.until("!!document.querySelector('[data-planches] [data-kept-do][disabled]')", what='nothing to relaunch: the gesture is off')
    c.ok(w['pdf'][c.lang] in c.text('[data-planches] [data-kept-lib]'), c.text('[data-planches] [data-kept-lib]'), 'and its reason is beside it: the sentence of the PDF reading, said once')
    c.check_errors()


@case('K2061', 'Cartes: the queue exists and charts of this computer are still unread — a grey line under the list says how many (« autres cartes »), the same lines and gesture, a refused gesture is said (the launcher is busy), in four languages',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist of 19 Dec 2026: the list of Maintenance never contradicts the line of « Cartes du poste » and the card of the Map: one count, one state per chart')
def l1470(c):
    w = _KEPT_WORDS
    _open(c, local=_kept_local(), retry={'state': 'busy'})
    c.until("!!document.querySelector('[data-planches] [data-kept-head]')", what='the grey line under the list')
    c.eq(c.text('[data-planches] [data-kept-head]'), w['more'][c.lang], 'the count of the other charts of the computer, not read')
    c.eq(c.count('[data-planches] [data-groups] [data-key]') > 0, True, 'the list of the charts that are read is still there')
    c.eq(c.count('[data-planches] [data-kept-line]'), 4, 'one line per unread chart')
    c.tap('[data-planches] [data-kept-do]')
    busy = {'fr': 'Le lanceur fait un autre travail', 'en': 'The launcher is doing another job', 'de': 'Der Launcher erledigt gerade eine andere Aufgabe', 'es': 'El lanzador está haciendo otro trabajo'}[c.lang]
    c.until(f"document.body.textContent.includes({busy!r})", what='a busy launcher is said, never silent')
    c.eq(c.count('[data-planches] [data-kept-line]'), 4, 'the lines stay: nothing was read')
    # the launcher takes the gesture, every chart is then read: no line at all
    c.js("window.__pl.retry = { state: 'ok' }; window.__pl.local = { state: 'ok', reading: false, onDisk: 0, aerodromes: {}, unread: [], unreadCut: 0 }")
    c.tap('[data-planches] [data-kept-do]')
    c.until("!document.querySelector('[data-planches] [data-kept]')", what='every chart read: nothing under the list')
    c.check_errors()


@case('K2062', 'The state, the cause and the gesture of a chart kept on this computer, ONE function in four languages (frame/lib/kept_charts.js): the four closed causes, a code outside the list is null, a malformed entry or answer gives nothing and never an exception, the PDF reading says the sentence of pdf_cause.js and never a library name, the count is the same on every screen',
      'K', tags=('data', 'planches'), static=True,
      rule='the ergonomist of 19 Dec 2026 and Frame: one file in frame/lib, codes closed, pure, nothing copied from the launcher')
def l1471(c):
    import shutil
    import subprocess
    import tempfile
    from pathlib import Path
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    mod = (c.root / 'frame' / 'lib' / 'kept_charts.js').as_uri()
    script = """import(process.argv[2]).then(m => {
  const e = (why, extra = {}) => ({ why, icao: 'LFMI', kind: 'VAC', ...extra }), o = {};
  o.states = Object.fromEntries(['reading', 'no-library', 'failed', 'unread'].map(w => [w, m.keptState(e(w), { pdf: 'old' })]));
  o.reason = m.keptState(e('failed', { reason: 'timeout' }));
  o.badReason = m.keptState(e('failed', { reason: 'rm -rf' }));
  o.lib = ['absent', 'old', 'new', 'zzz', null].map(p => m.keptState(e('no-library'), { pdf: p }).cause);
  o.bad = [null, 7, 'x', [], {}, e('later'), e('unread', { icao: 'lfmi' }), e('unread', { kind: 'vac' }), { uncal: 'nope' }, { uncal: '__proto__' }, { uncal: 'constructor' }].map(x => m.keptState(x));
  o.uncal = m.keptState({ uncal: 'few-graduations' });
  o.why = [m.uncalWhy('few-graduations', 'de'), m.uncalWhy('nope', 'fr'), m.uncalWhy('few-graduations')];
  o.cause = [m.uncalCause('few-graduations', 'fr'), m.uncalCause('constructor', 'fr')];
  const L = { unread: [e('unread'), e('failed'), { why: 'unread' }, null], unreadCut: 5 };
  o.count = [m.keptCount(L), m.keptCount(null), m.keptCount({ unread: 'x' }), m.keptCount({ unread: [e('unread')], unreadCut: -1 }), m.keptList(undefined).items.length];
  o.list = m.keptList(L).items.map(i => i.why);
  o.readGesture = [['fr', 1, 0], ['fr', 2, 0], ['de', 3, 2], ['es', 2, 3]].map(([l, n, i]) => m.keptReadGesture(n, l)[i]);
  o.cycle = m.keptList({ unread: [e('unread', { cycle: 'x'.repeat(10000) }), e('unread', { cycle: '2026-12' }), e('unread', { cycle: 'a b' }), e('unread', { cycle: '<b>' }), e('unread', { cycle: 12 })] }).items.map(i => i.cycle);
  const four = r => Array.isArray(r) && r.length === 4 && r.every(w => typeof w === 'string' && w.trim().length > 0);
  o.plan = [Object.isFrozen(m.PLAN_WORD), [...m.PLAN_WORD], four(m.PLAN_WORD)];
  o.frozen = [Object.isFrozen(m.UNCAL), Object.isFrozen(m.UNCAL.short), Object.isFrozen(m.UNCAL.long), Object.values(m.UNCAL.short).every(Object.isFrozen), Object.values(m.UNCAL.long).every(Object.isFrozen)];
  o.tables = { shortCodes: Object.keys(m.UNCAL.short).length, longCodes: Object.keys(m.UNCAL.long).length, sameCodes: Object.keys(m.UNCAL.short).every(k => k in m.UNCAL.long),
    shortFour: Object.values(m.UNCAL.short).every(four), longFour: Object.values(m.UNCAL.long).every(four),
    shortData: Object.values(m.UNCAL.short).some(r => r.some(w => w.includes('{data}'))), longData: Object.values(m.UNCAL.long).some(r => r.some(w => w.includes('{data}'))) };
  const rows = [...Object.values(o.states).map(s => s.line), o.reason.line, o.uncal.line, ...[m.keptState(e('unread')), m.keptState(e('failed')), o.uncal].map(s => s.gesture.label)];
  o.rows = { count: rows.length, four: rows.every(four), data: rows.some(r => r.some(w => w.includes('{data}'))), reason: rows.some(r => r.some(w => w.includes('{r}'))) };
  process.stdout.write(JSON.stringify(o));
}).catch(err => { console.error(String(err && err.stack || err)); process.exit(3) })"""
    with tempfile.TemporaryDirectory() as td:
        js = Path(td) / 'run.mjs'
        js.write_text(script, encoding='utf-8')
        out = subprocess.run([node, str(js), mod], capture_output=True, encoding='utf-8', timeout=60)
    c.ok(out.returncode == 0, out.stderr[-400:], 'the module runs in node', what='node')
    got = json.loads(out.stdout)
    st = got['states']
    c.eq({k: (v['state'], (v['gesture'] or {}).get('code')) for k, v in st.items()},
         {'reading': ('reading', None), 'no-library': ('no-library', None), 'failed': ('failed', 'retry'), 'unread': ('unread', 'read')},
         'the four causes and their gesture: a reading in progress and a missing library have none (the sentence of the library gives its own)', what='states')
    c.eq(st['unread']['line'], ['{s}\u202f: pas encore lue.', '{s}: not read yet.', '{s}: noch nicht gelesen.', '{s}: aún sin leer.'], 'unread: four languages, the thin space in French', what='unread')
    c.eq(st['failed']['line'][0], '{s}\u202f: lecture échouée, raison inconnue.', 'failed, no reason given by the launcher: « raison inconnue »', what='failed')
    c.eq(got['reason']['line'][0], '{s}\u202f: lecture échouée, lecture trop longue.', 'failed with a closed reason of pdf_cause.js', what='reason')
    c.eq(got['badReason']['line'], st['failed']['line'], 'a reason outside the list is « raison inconnue », never the text copied', what='bad reason')
    c.eq([x[0].split('.')[0] for x in got['lib']], ['La lecture des PDF n’est pas installée sur ce lanceur', 'La lecture des PDF de ce lanceur est trop ancienne',
                                                    'La lecture des PDF de ce lanceur est trop récente pour la suite : mettez la suite à jour',
                                                    'La lecture des PDF n’est pas installée sur ce lanceur', 'La lecture des PDF n’est pas installée sur ce lanceur'],
         'the cause of the library: the one pdfReady gives (absent, old, new), a code outside the list is the missing library', what='library')
    c.eq(any('pdfium' in w.lower() for r in (st['no-library']['cause'], *[x for x in got['lib'] if x]) for w in r), False, 'the name of a library is never said', what='no library name')
    c.eq(got['bad'], [None] * 11, 'a malformed entry, a code outside the list, a word of the prototype: nothing, never an exception', what='bad')
    c.eq((got['uncal']['state'], got['uncal']['gesture']['code'], got['uncal']['line'][1]), ('uncalibrated', 'calibrate', 'not enough graduations'), 'a chart read with no calage: its cause and « Caler à la main »', what='uncal')
    c.eq(got['why'], ['zu wenige Gradmarken', None, ['graduations insuffisantes', 'not enough graduations', 'zu wenige Gradmarken', 'graduaciones insuficientes']],
         'the fragment of the Map: a text for a language, the row without one, null outside the list', what='why')
    c.eq(got['cause'], ['la grille n’a pas assez de graduations lisibles', None], 'the cause in a clause', what='cause')
    c.eq(got['count'], [7, 0, 0, 1, 0], 'one count for every screen: the lines that are well formed plus those the answer cut; an absent or malformed answer is empty', what='count')
    c.eq(got['list'], ['unread', 'failed'], 'a line that is not well formed is left out', what='list')
    c.eq(got['readGesture'], ['Lire cette carte', 'Lire ces cartes', 'Diese Karten lesen', 'Leer estas cartas'], 'the gesture of the list says what it does, by the plural of the frame: one chart, several', what='read gesture')
    c.eq(got['cycle'], ['', '2026-12', '', '', ''], 'the cycle is bounded ([0-9A-Za-z._-], 12 characters at most): 10 000 characters, a space, a tag, a number give nothing', what='cycle')
    c.eq(got['frozen'], [True] * 5, 'every table of texts is frozen, each row too: no screen can change what the others read', what='frozen')
    c.eq(got['plan'], [True, ['plan du terrain', 'aerodrome plan', 'Flugplatzplan', 'plano del aeródromo'], True],
         'the word of the plan of a page (PLAN_WORD, read by Cartes and by the Map, 19 Dec 2026): one frozen row in four languages, the words of Cartes', what='plan word')
    tb = got['tables']
    c.ok(tb['shortFour'] and tb['longFour'] and tb['sameCodes'] and tb['shortCodes'] == tb['longCodes'], str(tb), 'every cause has a short and a long text of four non-empty strings', what='uncal four')
    c.eq((tb['shortData'], tb['longData']), (False, True), '{data} is only where the caller fills it (the long clauses), never in the short fragments', what='data')
    c.ok(got['rows']['four'] and got['rows']['count'] >= 8, str(got['rows']), 'every line and every gesture has four non-empty strings', what='rows four')
    c.eq((got['rows']['data'], got['rows']['reason']), (False, False), 'no {data} in a line or a gesture, and {r} is always filled', what='rows data')


@case('K3662', 'Cartes: the second sheet of a heliport or an inset (nature VACH, or a name that starts with AD-3) says « encart », never « plan du terrain », and its unplaced cause says there is no runway to calibrate it on (not « the two runway ends were not found »); every other sheet keeps its words (SOG-1000)',
      'K', static=True,
      rule='SOG-1000, the ergonomist 31 Dec 2026: one function in frame/lib/kept_charts.js (isInsetSheet, planWordOf) read by Cartes, the Map and the sheet of the field; the cause `no-thresholds-inset` in the two tables of the frame; the criterion VACH or AD-3 (with or without hyphen or space)')
def k3662(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.ok(True, 'skipped', 'SKIPPED: Node is not here: the words were not run')
        return
    script = r"""
const base = process.argv[1];
const [K, M, X] = await Promise.all(['frame/lib/kept_charts.js', 'modules/data/planches_model.js', 'modules/data/planches_texts.js'].map(f => import(new URL(f, base).href)));
const plan = o => ({ drawing: 'plan', ...o });
const sheets = { vach: plan({ kind: 'VACH' }), ad3: plan({ kind: 'VAC', name: 'AD-3 LFXH HELISTATION' }), ad3space: plan({ kind: 'VAC', name: ' ad 3 LFXH' }), ad3bare: plan({ kind: 'VAC', name: 'AD3 LFXH' }),
  ad30: plan({ kind: 'VAC', name: 'AD-30 LFXH' }), ad2: plan({ kind: 'VAC', name: 'AD-2 LFXA Vue du terrain' }), vac: plan({ kind: 'VAC', name: 'Vue du terrain' }),
  pageVach: { kind: 'VACH', name: 'AD-3 LFXH' }, none: null };
const out = { inset: {}, word: {}, frozen: [Object.isFrozen(K.INSET_WORD), Object.isFrozen(K.PLAN_WORD)] };
for (const [k, c] of Object.entries(sheets)) { out.inset[k] = K.isInsetSheet(c); out.word[k] = K.planWordOf(c)[0]; }
out.four = [K.INSET_WORD.length, K.INSET_WORD.every(s => typeof s === 'string' && s.length > 0)];
out.insetWords = [...K.INSET_WORD];
out.longs = {}; out.shorts = {};
const rowT = lang => { const i = ['fr', 'en', 'de', 'es'].indexOf(lang); return row => row[i] };
for (const lang of ['fr', 'en', 'de', 'es']) {
  const t = rowT(lang), T = X.TXP;
  const card = (o) => ({ status: 'uncalibrated', cause: 'no-thresholds', icao: 'LFXH', sha256: 'a', page: 1, kind: 'VACH', name: 'Heliport', ...o });
  const heli = card({ drawing: 'plan' }), runway = card({ drawing: 'plan', kind: 'VAC', name: 'Vue du terrain' }), page = card({});
  out.longs[lang] = [heli, runway, page].map(c => M.factOf(c, t, T, lang).text);
  out.shorts[lang] = [heli, runway, page].map(c => M.wordOf(c, t, T));
  out['title_' + lang] = [M.titleOf(heli, t, T), M.titleOf(card({ drawing: 'plan', name: '' }), t, T), M.titleOf(runway, t, T)];
}
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script, c.root.as_uri() + '/'], capture_output=True, text=True, encoding='utf-8', timeout=60, cwd=str(c.root))
    c.ok(r.returncode == 0, r.stderr[-600:], 'the modules load under node', what='node')
    got = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq(got['inset'], {'vach': True, 'ad3': True, 'ad3space': True, 'ad3bare': True, 'ad30': False, 'ad2': False, 'vac': False, 'pageVach': False, 'none': False},
         'the sheet of a heliport or an inset: nature VACH or a name that starts with AD-3 (hyphen, space or none), only for the second sheet (`drawing: plan`); AD-30 and AD-2 are not', what='criterion')
    c.eq(got['word'], {'vach': 'encart', 'ad3': 'encart', 'ad3space': 'encart', 'ad3bare': 'encart', 'ad30': 'plan du terrain', 'ad2': 'plan du terrain', 'vac': 'plan du terrain', 'pageVach': 'plan du terrain', 'none': 'plan du terrain'},
         'the word of the sheet: « encart » for those, « plan du terrain » for the others', what='word')
    c.eq((got['frozen'], got['four'], got['insetWords']), ([True, True], [4, True], ['encart', 'inset', 'Nebenkarte', 'recuadro']), 'one frozen row of four words', what='inset word')
    LANGS = ['fr', 'en', 'de', 'es']
    said = {'fr': ['cette carte n’a pas de piste sur laquelle la caler d’office', 'les deux extrémités de piste n’ont pas été trouvées, sur le plan ou dans la base'],
            'en': ['this chart has no runway to calibrate it on automatically', 'the two runway ends were not found, on the plan or in the base'],
            'de': ['diese Karte hat keine Piste, an der sie automatisch kalibriert werden könnte', 'die beiden Pistenenden wurden im Plan oder in der Datenbasis nicht gefunden'],
            'es': ['esta carta no tiene pista con la que calibrarla automáticamente', 'no se han encontrado los dos extremos de pista, ni en el plano ni en la base']}
    short = {'fr': ['pas de piste pour la caler', 'extrémités de piste introuvables'], 'en': ['no runway to calibrate it on', 'runway ends not found'], 'de': ['keine Piste zum Kalibrieren', 'Pistenenden nicht gefunden'],
             'es': ['sin pista para calibrarla', 'extremos de pista no encontrados']}
    plan_words = {'fr': 'plan du terrain', 'en': 'aerodrome plan', 'de': 'Flugplatzplan', 'es': 'plano del aeródromo'}
    natures = {'fr': 'Carte à vue hélicoptères (VACH)', 'en': 'Helicopter visual chart (VACH)', 'de': 'Sichtflugkarte Hubschrauber (VACH)', 'es': 'Carta visual helicópteros (VACH)'}
    for i, lang in enumerate(LANGS):
        heli, runway, page = got['longs'][lang]
        c.eq((said[lang][0] in heli, said[lang][1] in heli, said[lang][1] in runway, said[lang][0] in runway, said[lang][1] in page), (True, False, True, False, True),
             f'{lang}: the sentence of the heliport sheet says there is no runway; the sheet of an aerodrome and the page keep « not found »', what=f'long {lang}')
        c.eq(got['shorts'][lang], [short[lang][0], short[lang][1], short[lang][1]], f'{lang}: the short word: the new one for the heliport sheet, the old one for the others', what=f'short {lang}')
        word = got['insetWords'][i]
        c.eq(got['title_' + lang], [f'Heliport · {word}', f'{natures[lang]} · {word}', f'Vue du terrain · {plan_words[lang]}'],
             f'{lang}: the title: « <name> · encart », the point of the Map (23 Dec 2026), without a name the nature first; the sheet of an aerodrome keeps its plan word', what=f'title {lang}')


@case('K3671', 'Cartes: the line of a heliport sheet that no runway calibrates — « <name> · encart » with the word « pas de piste pour la caler », and its detail says there is no runway to calibrate it on; the sheet of an aerodrome beside it keeps « plan du terrain » and « extrémités de piste introuvables » (SOG-1000, the picture for the ergonomist)',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=True, night=False,
      rule='SOG-1000, the ergonomist 31 Dec 2026: the second sheet of a heliport is an « encart »; without runway ends it says so; K3662 holds the words, this case shows them on the screen at 390')
def k3671(c):
    i = ['fr', 'en', 'de', 'es'].index(c.lang)
    inset = ['encart', 'inset', 'Nebenkarte', 'recuadro'][i]
    plan_word = PLAN_WORD[c.lang]
    short = {'fr': ['pas de piste pour la caler', 'extrémités de piste introuvables'], 'en': ['no runway to calibrate it on', 'runway ends not found'], 'de': ['keine Piste zum Kalibrieren', 'Pistenenden nicht gefunden'],
             'es': ['sin pista para calibrarla', 'extremos de pista no encontrados']}[c.lang]
    long_ = {'fr': ['cette carte n’a pas de piste sur laquelle la caler d’office', 'les deux extrémités de piste n’ont pas été trouvées'],
             'en': ['this chart has no runway to calibrate it on automatically', 'the two runway ends were not found'],
             'de': ['diese Karte hat keine Piste, an der sie automatisch kalibriert werden könnte', 'die beiden Pistenenden wurden im Plan oder in der Datenbasis nicht gefunden'],
             'es': ['esta carta no tiene pista con la que calibrarla automáticamente', 'no se han encontrado los dos extremos de pista']}[c.lang]
    heli = card('vac', 'LFXC', 'VACH', 'uncalibrated', name='Hélistation inventée', cause='no-thresholds', drawing='plan', box=PLAN_BOX)
    aero = card('vacb', 'LFXB', 'VAC', 'uncalibrated', name='Vue du terrain', cause='no-thresholds', drawing='plan', box=PLAN_BOX)
    _open(c, cards=[heli, aero], pdf=plan_pdf())

    def back():      # at 390 the screen shows ONE pane: the detail of the first sheet opens by itself; the chips and the list are behind « ‹ Cartes »
        if c.width <= 760 and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')
    back()
    c.tap('[data-planches] [data-chip=uncalibrated]')
    got = c.js(_LIST)
    c.eq(sorted(got['rows']), sorted([f'Hélistation inventée · {inset}', f'Vue du terrain · {plan_word}']), 'the heliport sheet is named « encart », the aerodrome sheet keeps its plan word, each after the point of the Map', what='titles')
    c.eq(sorted(got['words']), sorted(w + ' · ' for w in short), 'the short word of each line: no runway for the heliport, runway ends not found for the aerodrome; then the separator of the link '
         '« Caler à la main » that every page with no calibration has (K2380)', what='words')
    c.eq(got['over'] <= 0, True, 'nothing pushes the screen wider than itself', what='width')
    _shot(c, 'K3671_liste')
    back()
    _pick_key(c, f'{SHA["vac"]}:1:LFXC:plan', 'uncalibrated')
    c.settle()
    fact = c.js("() => document.querySelector('[data-planches] [data-side] .pl-fact, [data-planches] .pl-fact')?.textContent || ''")
    c.ok(long_[0] in fact and long_[1] not in fact, fact, 'the detail of the heliport sheet says there is no runway to calibrate it on, not « the two runway ends were not found »', what='detail heliport')
    _shot(c, 'K3671_encart')
    back()
    _pick_key(c, f'{SHA["vacb"]}:1:LFXB:plan', 'uncalibrated')
    c.settle()
    fact = c.js("() => document.querySelector('[data-planches] [data-side] .pl-fact, [data-planches] .pl-fact')?.textContent || ''")
    c.ok(long_[1] in fact and long_[0] not in fact, fact, 'the detail of the aerodrome sheet keeps its sentence', what='detail aerodrome')
    _shot(c, 'K3671_plan_terrain')


def _publisher_gap(c, extra, said, name):
    """SOG-1039: a publisher chart not judged whose calibration of ours differs (`extra`: `gapPt` or `apart`) says `said` (four languages) on its line of fact, stays « to
    check », laid and judgeable; a judged one and one with no difference keep the plain sentence. Captures at 390 and 1440."""
    i = ['fr', 'en', 'de', 'es'].index(c.lang)
    plain = ['Calage de l’éditeur, lu dans le PDF', 'Publisher’s calibration, read in the PDF', 'Kalibrierung des Herausgebers, aus dem PDF gelesen', 'Calibración del editor, leída en el PDF'][i]
    wide = c.width > 760
    if wide:
        c.page.set_viewport_size({'width': 1440, 'height': 900})
    gap = card('vac', 'LFXC', 'VAC', 'pending', 'publisher', name='Approche à vue inventée', **extra)
    same = card('ils', 'LFXC', 'IAC', 'pending', 'publisher', name='Approche inventée RWY 27', runway='27')
    judged = card('vacb', 'LFXD', 'VAC', 'verified', 'publisher', name='Vue du terrain', verdictAt='2026-12-14T09:00:00Z', **extra)
    _open(c, cards=[gap, same, judged], pdf=pdf('LFXC APPROCHE A VUE'))
    fact = "document.querySelector('[data-planches] [data-side] .pl-fact strong').textContent"

    def open_(sha, icao, chip):
        if not wide and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')
        c.tap(f'[data-planches] [data-chip={chip}]')
        c.tap(f'[data-planches] [data-key="{SHA[sha]}:1:{icao}"]')
        c.until("!!document.querySelector('[data-planches] [data-side] .pl-fact strong')", timeout=20000, what='the line of fact')
        c.settle()

    open_('vac', 'LFXC', 'pending')
    _plate_shown(c)
    c.eq(c.js(fact), said[i], 'the line of the publisher calibration, extended with what ours says', what='gap')
    c.ok(c.js("!document.querySelector('[data-planches] [data-gesture=good]').disabled"), 'enabled', 'the chart is judged as today', what='judgeable')
    c.shot(f'{name}_{1440 if wide else 390}_{c.lang}.png')
    open_('ils', 'LFXC', 'pending')
    c.eq(c.js(fact), plain, 'no difference served: the sentence of today', what='plain')
    open_('vacb', 'LFXD', 'verified')
    c.eq(c.js(fact), plain, 'a judged chart never says the difference', what='judged')
    c.check_errors()


@case('K2390', 'Cartes: a publisher chart not judged whose calibration of ours is `gapPt` points of the page away says so on its line of fact (« … ; le calage automatique s’en écarte de 7,4 pt »), in four languages; '
      'judged or without a difference, the sentence of today (SOG-1039)', 'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=True, night=False,
      rule='the ergonomist, 1 Jan 2027 (SOG-1039): the publisher’s calibration is kept and the chart says how far ours is from it')
def k2390(c):
    n = {'en': '7.4'}.get(c.lang, '7,4')
    _publisher_gap(c, {'gapPt': 7.4}, [f'Calage de l’éditeur, lu dans le PDF\u202f; le calage automatique s’en écarte de {n} pt',
                                       f'Publisher’s calibration, read in the PDF; the automatic calibration is {n} pt away from it',
                                       f'Kalibrierung des Herausgebers, aus dem PDF gelesen; die automatische Kalibrierung weicht um {n} pt davon ab',
                                       f'Calibración del editor, leída en el PDF; la calibración automática se desvía {n} pt de ella'], 'K2390')


@case('K2391', 'Cartes: a publisher chart not judged whose two frames do not overlap (`apart`) says « … ; le calage automatique place la carte ailleurs », in four languages; judged or without a difference, the sentence '
      'of today (SOG-1039)', 'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, phone=True, night=False,
      rule='the ergonomist, 1 Jan 2027 (SOG-1039): two calibrations that do not overlap are said, not measured')
def k2391(c):
    _publisher_gap(c, {'apart': True}, ['Calage de l’éditeur, lu dans le PDF\u202f; le calage automatique place la carte ailleurs',
                                        'Publisher’s calibration, read in the PDF; the automatic calibration places the chart elsewhere',
                                        'Kalibrierung des Herausgebers, aus dem PDF gelesen; die automatische Kalibrierung legt die Karte an eine andere Stelle',
                                        'Calibración del editor, leída en el PDF; la calibración automática sitúa la carta en otro lugar'], 'K2391')


@case('K3786', 'Cartes: the thin lines of the queue, the chart, its opacity box and the delivery list follow the tone — by night they have the colour of the borders of the frame (--sog-border), not a grey made for the '
      'day; no file of « Cartes » reads --sog-line, a token no design defines', 'K', tags=('data', 'planches'), langs4=False, designs=('standard',), screens=True, night=False, tone='night',
      rule='the ergonomist, 1 Jan 2027 (SOG-1041): `var(--sog-line,#d8dde3)` drew its fallback in every design; the same defect as N461')
def k3786(c):
    from lib import ROOT
    cs = ship_cards()
    next(x for x in cs if x['sha256'] == SHA['reis']).update(status='uncalibrated', georef=None, cause='no-points')  # two lines without calibration: at least one is not the open one
    next(x for x in cs if x['sha256'] == SHA['vac']).update(sight='approach')  # the invented page reads « APPROCHE A VUE »: the open chart is named so
    _open(c, cards=cs, ship=True)
    c.eq(c.js("document.documentElement.dataset.tone || ''"), 'night', 'the page is in the night tone', what='tone')
    seen, wide = {}, c.width > 760

    def back():      # at 390 the screen shows ONE pane: the list is behind « ‹ Cartes »
        if not wide and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')
            c.settle()

    def lines():     # the colour of each kind of line now in the page (a selected line wears the accent: left out)
        got = c.js("""() => {
          const p = document.createElement('i'); p.style.cssText = 'border-top:1px solid var(--sog-border)'; document.querySelector('[data-planches]').append(p);
          const want = getComputedStyle(p).borderTopColor; p.remove();
          const of = (sel, side) => [...document.querySelectorAll('[data-planches] ' + sel)].filter(x => parseFloat(getComputedStyle(x)['border' + side + 'Width'])).map(x => getComputedStyle(x)['border' + side + 'Color']);
          return { want, list: of('.pl-list', 'Right'), fold: of('.pl-fold', 'Top'), row: of('.pl-rowwrap:not(:has([aria-current=true]))', 'Top'), map: of('.pl-map', 'Top'), opacity: of('.pl-opacity', 'Top'),
            ship: of('.pl-ship li', 'Top') } }""")
        for k, v in got.items():
            seen.setdefault(k, set()).update([v] if k == 'want' else v)

    _plate_shown(c) if wide else back()
    c.shot(f'K3786_{c.width}.png')
    lines()
    back()
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.settle()
    lines()
    back()
    c.tap('[data-planches] [data-ship-open]')
    c.until("!!document.querySelector('[data-planches] .pl-ship li')", timeout=20000, what='the list of what will be delivered')
    lines()
    want = sorted(seen.pop('want'))
    c.ok(want != ['rgb(216, 221, 227)'], str(want), 'the border of the night is not the grey of the day', what='want')
    if not wide:
        seen.pop('list')      # one column at 390: the list has no side line
    c.eq({k: sorted(v) for k, v in seen.items()}, {k: want for k in seen}, 'every thin line has the border of the night', what='lines')
    left = sorted(f.name for f in (ROOT / 'modules/data').glob('*.js') if (f.name.startswith('planches') or f.name == 'plate_adjust.js') and '--sog-line' in f.read_text(encoding='utf-8'))
    c.eq(left, [], 'no file of « Cartes » reads --sog-line', what='--sog-line readers')
    c.check_errors()


@case('K2063', 'Cartes: a page that the grid does not calibrate says what the named points gave — ONE sentence for both tries (« …, et 2 points nommés reconnus sur la carte (il en faut 3). », the singular, « trop rapprochés »), the cause `no-points` with its way out (« Importez la zone du pays dans Données »), a malformed `tried` ignored; a calibration on points that left some out says nothing more than its head and the names left out',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist of 19 Dec 2026 (LFLX): the points were tried beside the grid, the count is said; a base with no point of the aerodrome is its own cause with its own exit; AeroDB `card.tried` { n, need, close } and the cause `no-points`')
def l1472(c):
    i = ['fr', 'en', 'de', 'es'].index(c.lang)
    cs = cards()
    for k in (2, 3, 4, 5):
        cs[k].update(status='uncalibrated', method=None, georef=None, controlled=None)
        cs[k].pop('cause', None)
    cs[5].update(cause='few-graduations', tried={'n': 2, 'need': 3, 'close': False})
    cs[2].update(cause='few-graduations', tried={'n': 1, 'need': 3, 'close': False})
    cs[3].update(cause='few-graduations', tried={'n': 4, 'need': 3, 'close': True})
    cs[4].update(cause='no-points', tried={'n': 2, 'need': 3, 'close': False})      # a producer that said both: `no-points` says nothing was tried
    cs.append(card('park', 'LFXE', 'IAC', 'uncalibrated', name='Approche NDB RWY 08', cause='few-graduations', tried={'n': -1, 'need': 3, 'close': False}))
    cs[-1]['page'] = 4
    cs.append(card('old', 'LFXE', 'IAC', 'uncalibrated', name='Approche VOR RWY 26', cause='few-graduations', tried={'n': 2, 'need': 3, 'close': False, 'extra': 1}))
    cs[-1]['page'] = 5
    # a calibration on points that left some out
    cs[0].update(method='points', controlled=True, residualPt=1.3, points=5, dropped=['RZ802', 'ANG', 'LUGEN'], droppedWhy={'RZ802': 'contradicts', 'ANG': 'scale-break', 'LUGEN': 'scale-break'})
    cs[1].update(method='points', controlled=True, residualPt=0.9, points=4, dropped=['ANG'], droppedWhy={'ANG': 'contradicts'})
    cs[7].update(method='points', controlled=True, residualPt=0.7, points=4)
    _open(c, cards=cs, pdf=pdf('CARTE SANS NOM'))      # the drawing carries no name that contradicts the title of the card
    cause = c.js("""async () => { const at = n => performance.getEntriesByType('resource').map(e => e.name).find(u => u.includes(n));
      const X = await import(at('/planches_texts.js')); const i = %d; return { few: X.TXP.causes['few-graduations'][i], pts: X.TXP.causes['no-points'][i] } }""" % i)
    fact = lambda key, chip='uncalibrated': (c.tap('[data-planches] [data-back]') if c.width <= 760 and c.shown('[data-planches] [data-back]') else None, _pick_key(c, key, chip),
                                             c.until("!!document.querySelector('[data-planches] .pl-fact strong')", what='the line of fact'), c.text('[data-planches] .pl-fact strong'))[-1]
    pre = {'fr': 'Non calée\u202f: ', 'en': 'Not calibrated: ', 'de': 'Nicht kalibriert: ', 'es': 'Sin calibrar: '}[c.lang]
    two = {'fr': ', et 2 points nommés reconnus sur la carte (il en faut 3).', 'en': ', and 2 named points recognised on the chart (3 are needed).',
           'de': ', und 2 benannte Punkte auf der Karte erkannt (3 nötig).', 'es': ', y 2 puntos nombrados reconocidos en la carta (se necesitan 3).'}[c.lang]
    one = {'fr': ', et 1 point nommé reconnu sur la carte (il en faut 3).', 'en': ', and 1 named point recognised on the chart (3 are needed).',
           'de': ', und 1 benannter Punkt auf der Karte erkannt (3 nötig).', 'es': ', y 1 punto nombrado reconocido en la carta (se necesitan 3).'}[c.lang]
    close = {'fr': ', et les 4 points nommés reconnus sont trop rapprochés.', 'en': ', and the 4 named points recognised are too close together.',
             'de': ', und die 4 erkannten benannten Punkte liegen zu dicht beieinander.', 'es': ', y los 4 puntos nombrados reconocidos están demasiado juntos.'}[c.lang]
    c.eq(fact(f'{SHA["star"]}:1:LFXD'), pre + cause['few'] + two, 'the grid and the named points: ONE sentence for both tries, the number recognised and the number needed')
    _shot(c, 'K2063_deux_points')
    c.eq(fact(f'{SHA["ils"]}:1:LFXB'), pre + cause['few'] + one, 'one point recognised: the singular')
    c.eq(fact(f'{SHA["vacb"]}:1:LFXB'), pre + cause['few'] + close, 'enough points but too close together: said as such, never « too few »')
    got = fact(f'{SHA["sid"]}:1:LFXC')
    c.ok(got.startswith(pre + cause['pts'].split('{data}')[0]) and '{data}' not in got and 'recogn' not in got and 'reconn' not in got, got, 'no point of the aerodrome in the base: its own cause and its exit, nothing said of points tried')
    c.eq(c.count('[data-planches] [data-side] [data-go-data]'), 1, 'the exit is a link to Données')
    _shot(c, 'K2063_aucun_point')
    c.eq(fact(f'{SHA["park"]}:4:LFXE'), pre + cause['few'] + '.', 'a `tried` that is not the contract (a negative number) is ignored: the cause of the grid, alone')
    c.eq(fact(f'{SHA["old"]}:5:LFXE'), pre + cause['few'] + '.', 'a `tried` with a key more is ignored too')
    # a calibration on points that left some out: the head already says « sur 5 points nommés » and the line of SOG-0963 names the ones left out; no count is said a second time
    lines = lambda: c.js("[...document.querySelectorAll('[data-planches] .pl-fact span')].map(s => s.textContent)")
    head = lambda: c.text('[data-planches] .pl-fact strong')
    fact(f'{SHA["vac"]}:1:LFXA', 'pending')
    c.ok(not any(w in ' '.join(lines()) for w in ('retenus', 'kept,', 'behalten', 'retenidos')), str(lines()), 'no « 5 points retenus, 3 écartés »: the head and the names left out say it')
    c.ok(any(x.startswith(('Points écartés', 'Points left out', 'Ausgelassene Punkte', 'Puntos descartados')) for x in lines()), str(lines()), 'the names of the points left out are still said (SOG-0963)')
    c.ok('5' in head(), head(), 'and the head says the 5 named points')
    _shot(c, 'K2063_points_retenus')
    c.check_errors()


@case('K2064', 'Cartes: the read of a page without a box that comes from its OPENING is automatic — AeroDB.chartsRetry({ sha256, signal, auto: true }), the lowest rank, never waiting for the launcher: a busy launcher is said at once (« …cette carte n’a pas été relue. », with « Réessayer ») and NOT remembered (the page is asked again when it is opened again, never by a timer); « Réessayer » and the gesture of the list never send `auto`, and the gesture waits and says so',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the user, 20 Dec 2026 (reactivity is performance, rank 1) and the ergonomist: `auto` is closed (true or absent), it can only LOWER the rank, a gesture never takes it')
def k2064(c):
    busy = {'fr': 'Le lanceur fait un autre travail\u202f: cette carte n’a pas été relue.', 'en': 'The launcher is busy with another job: this chart has not been read again.',
            'de': 'Der Launcher ist mit einer anderen Aufgabe beschäftigt: Diese Karte wurde nicht erneut gelesen.', 'es': 'El lanzador está ocupado con otro trabajo: esta carta no se ha vuelto a leer.'}[c.lang]
    waiting = {'fr': 'Le lanceur finit un autre travail\u202f: cette carte sera lue ensuite.', 'en': 'The launcher is finishing another job: this chart will be read afterwards.',
               'de': 'Der Launcher beendet noch eine andere Aufgabe: Diese Karte wird danach gelesen.', 'es': 'El lanzador está terminando otro trabajo: esta carta se leerá después.'}[c.lang]
    cs = cards()
    for x in cs:
        if x['sha256'] == SHA['star']:
            x.pop('box', None)
    star = f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]'
    opts = lambda: c.js('window.__pl.retriedOpts')
    _open(c, cards=cs, autoBusy=True, manualDelay=4500, pdf=pdf('LFXD ARRIVEE MOUET 3C'))
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(star)
    c.until("!!document.querySelector('[data-planches] [data-again-retry]')", what='the busy launcher is said with « Réessayer » at once, nothing waited')
    c.eq(c.text('[data-planches] [data-msg]').replace(c.text('[data-planches] [data-again-retry]'), ''), busy, 'the words: the launcher is busy, this chart was not read again')
    c.eq(opts(), [{'keys': ['auto', 'sha256', 'signal'], 'auto': True}], 'the opening read is automatic: `auto: true` with the sha256 and the signal, nothing else')
    c.ok(c.js("document.querySelector('[data-planches] [data-gesture=notAMap]').disabled && !document.querySelector('[data-planches] [data-gesture=pass]').disabled"), 'off/on', 'no verdict on a page that is not seen, « Passer » stays')
    c.ok(not c.js("document.querySelector('[data-planches] .pl-fact').classList.contains('pl-dim')"), 'not dim', 'the block is not dimmed: nothing is being read')
    _shot(c, 'K2064_occupe')
    # not remembered: the page is asked again when it is opened again (no timer, no memory of a busy launcher)
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-chip=pending]')
    c.tap(f'[data-planches] [data-key="{SHA["rnav"]}:1:LFXA"]')
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(star)
    c.until("window.__pl.retried.length === 2", what='opened again: asked again')
    c.eq(opts()[1], {'keys': ['auto', 'sha256', 'signal'], 'auto': True}, 'the second ask is automatic too')
    c.until("!!document.querySelector('[data-planches] [data-again-retry]')", what='and said again')
    # « Réessayer » is a gesture: no `auto`, it waits for its turn and says so
    c.tap('[data-planches] [data-again-retry]')
    c.until("window.__pl.retried.length === 3", what='the gesture asks')
    c.eq(opts()[2], {'keys': ['sha256', 'signal'], 'auto': None}, '« Réessayer » never sends the key `auto`')
    c.until("/autre|another|andere|otro/.test(document.querySelector('[data-planches] [data-msg]')?.textContent || '')", what='the gesture waits and says so', timeout=8000)
    c.eq(c.text('[data-planches] [data-msg]'), waiting, 'the wait is the gesture’s: the words of the ergonomist')
    # the code: the gesture of the list sends no option at all, and the screen never builds `auto` itself outside the opening read
    from lib import ROOT
    screen = (ROOT / 'modules' / 'data' / 'planches.js').read_text(encoding='utf-8')
    c.ok('retryKept(me.ctx.aerodb);' in screen and not re.search(r'\bauto\s*:', screen), 'planches.js', 'the gesture of the list sends no option (no `auto:` in the screen)')
    c.check_errors()


@case('K2065', 'Cartes: a page SET ASIDE (« pas un plan ») keeps its frame like any page (AeroDB serves it whatever the verdict): it is shown as before the verdict, with « Retirer ce verdict », and opening it reads NOTHING; a page with no frame and no cause (a PDF the launcher never read) is read once; a page that says `no-frame` is not read again — its zone says the cause, « Passer » is the only gesture, never « raison inconnue »',
      'L', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist, 20 Dec 2026 (three refusals): the verdict of a page never takes its drawing away, a closed cause is said once and everywhere, never « raison inconnue »')
def k2065(c):
    # the words exist already: the cause `no-frame` of the closed list, under the state « Non calée »
    unmeasured = {'fr': 'Non calée\u202f: le cadre de la carte n’a pas été trouvé.', 'en': 'Not calibrated: the chart frame was not found.',
                  'de': 'Nicht kalibriert: der Kartenrahmen wurde nicht gefunden.', 'es': 'Sin calibrar: no se ha encontrado el marco de la carta.'}[c.lang]
    old_words = re.compile({'fr': 'pas lue|pas été lue|Lancez|échouée', 'en': 'not read|not been read|Run “|failed', 'de': 'nicht gelesen|Starten Sie „|fehlgeschlagen', 'es': 'no leída|no se ha leído|Inicie «|fallida'}[c.lang])
    reading = {'fr': 'Lecture des cartes', 'en': 'Reading the charts', 'de': 'Karten werden gelesen', 'es': 'Leyendo las cartas'}[c.lang]
    unknown = re.compile({'fr': 'inconnue', 'en': 'unknown', 'de': 'unbekannt', 'es': 'desconocid'}[c.lang])
    cs = cards()
    # the real shape of a page set aside: no calibration, and its frame (the page of the chart, served for any status)
    cs.append(card('aside', 'LFXD', 'VAC', 'not-a-map', None, name='Plan d’aire', verdict='not-a-map', source='local', delivery='todo', georef=None))
    for x in cs:
        if x['sha256'] == SHA['star']:
            x.pop('box', None)
            x['cause'] = 'no-frame'      # the PDF was read, this page has no frame in it
    zone = '[data-planches] [data-msg]'
    aside_key = f'[data-planches] [data-key="{SHA["aside"]}:1:LFXD"]'
    # 1. the page set aside is DRAWN: the verdict is a state of the page, not the end of its drawing
    _open(c, cards=cs, ship=True, pdf=pdf('LFXD ARRIVEE MOUET 3C'))
    c.until("!!document.querySelector('[data-planches] [data-ship-open]')", what='the line, on the computer that delivers')
    c.tap('[data-planches] [data-chip=verified]')
    c.tap(aside_key)
    c.wait(2500)
    c.eq(c.js('(window.__pl.retried || []).length'), 0, 'opening a page set aside reads NOTHING')
    root = c.text('[data-planches]')
    c.ok(reading not in root and not unknown.search(root), root[:200], 'no « Lecture des cartes… » and no « raison inconnue » anywhere on the page')
    c.ok(not c.js("!!document.querySelector('[data-planches] [data-msg]:not([hidden])')"), 'hidden', 'the zone of the drawing says nothing: the drawing is there')
    c.eq(c.count('[data-planches] [data-again-retry]'), 0, 'no « Réessayer »: nothing failed')
    c.eq(c.count('[data-planches] [data-gesture=withdraw]'), 1, '« Retirer ce verdict » is offered')
    _shot(c, 'K2065_ecartee')
    # 2. a page that says `no-frame` has no frame: the PDF was read (K2064: a page with no cause is read once when opened), nothing to read again
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.tap(f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]')
    c.until(f"document.querySelector('[data-planches] [data-msg]')?.textContent === {json.dumps(unmeasured)}", what='a page read and without a frame says its cause of the closed list: no-frame', timeout=15000)
    c.wait(1500)
    c.eq(c.js('window.__pl.retried || []'), [], 'a page that says its cause is not read again')
    root = c.text('[data-planches]')
    c.ok(not unknown.search(root), root[:200], 'never « raison inconnue »')
    c.eq(c.count('[data-planches] [data-again-retry]'), 0, 'no « Réessayer »: nothing failed')
    c.ok(c.js("(() => { const n = document.querySelector('[data-planches] [data-gesture=notAMap]'); return (!n || n.disabled) && !document.querySelector('[data-planches] [data-gesture=pass]').disabled })()"), 'off/on', 'no verdict on a page that is not seen, « Passer » stays lit')
    c.eq(c.count('[data-planches] [data-gesture=byHand]'), 0, 'no « Caler à la main » without a frame')
    # ONE state, ONE word: the block, the line and the zone say the same cause, and none of the words of the old state survives
    c.eq(c.text('[data-planches] .pl-fact strong'), unmeasured, 'the block of state says the cause of the zone')
    row = c.text(f'[data-planches] [data-key="{SHA["star"]}:1:LFXD"]')
    c.ok(not old_words.search(row) and not old_words.search(c.text('[data-planches] .pl-fact')) and 'Lire les cartes' not in root, row, 'no « pas lue », no « lecture échouée », no « Lancez Lire les cartes » next to it')
    _shot(c, 'K2065_sans_cadre')
    c.check_errors()


def _pdf_pages(n, title):
    """A PDF of `n` pages (420 x 595 points), each drawn like a chart with its page number: the pages of ONE file, one sha256."""
    objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [' + ' '.join(f'{3 + i} 0 R' for i in range(n)) + f'] /Count {n} >>']
    for i in range(n):
        objs.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 420 595] /Contents {3 + n + i} 0 R /Resources << /Font << /F1 {3 + 2 * n} 0 R >> >> >>')
    for i in range(n):
        stream = (f'1 1 0.97 rg 0 0 420 595 re f 0 0 0 RG 1.5 w {BOX[0]} {BOX[1]} {BOX[2] - BOX[0]} {BOX[3] - BOX[1]} re S 6 w 130 290 m 290 320 l S '
                  f'0 0 0 rg BT /F1 16 Tf 34 534 Td ({title} PAGE {i + 1}) Tj ET')
        objs.append(f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream')
    objs.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    out, offsets = '%PDF-1.4\n', []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f'{i} 0 obj\n{body}\nendobj\n'
    xref = len(out)
    out += f'xref\n0 {len(objs) + 1}\n0000000000 65535 f \n' + ''.join(f'{o:010d} 00000 n \n' for o in offsets)
    out += f'trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'
    return out.encode('latin-1')


@case('K2066', 'Cartes: against the REAL launcher, a verdict on ONE page of a file (« pas un plan ») changes no other page of it, and the page itself stays shown: the three pages of one VAC file, whose geometry the launcher knows or not (then opening a page reads the WHOLE file, once), the verdict on the second, then each page is opened — no « lecture échouée », no « raison inconnue » at any step',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 20 Dec 2026: the failure of a page never touches another page; a verdict never prevents a page from being shown, its own included')
def k2066(c):
    # What this bench showed on the tree BEFORE AeroDB served the frame of a page set aside (20 Dec 2026, run on essai bc047576e0): the verdict answers with a card WITHOUT frame and a page set aside never had one in the
    # queue, so the judged page, opened again, asked the read of its file; the launcher read it (`ok`), the page stayed without frame, the second ask of the visit was recorded as « lecture échouée, raison inconnue ».
    # The unit of that read is the FILE, not the page: `charts-build { again: <sha256> }` replaces EVERY page of the PDF in the chart file (chart_keep.add, `again & set(done)`; the pages of the sibling re-derived,
    # their titles changed in the bench) and the failures of the automatic read are counted per PDF (`fails(data)[sha256]`, STRIKES), so a page that cannot have a frame asks, for all the pages of its file, a read
    # that cannot give it. Siblings were not shown failing in the bench (a valid PDF); they are re-derived, and they would carry a failure of the file. With the frame served, nothing asks that read.
    if c.width < 1000:
        return
    import hashlib
    import os
    import sys
    from pathlib import Path
    from lib import ROOT
    import tempfile
    import json
    import time
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    from cases.chart_pages import Data, document, entry, raw, _mod
    A = _mod()
    import aero_chart_local as L
    from lib import aero_docs
    bad = re.compile('échouée|inconnue|Lancez')
    vac = _pdf_pages(3, 'LFXA VAC')
    sha = hashlib.sha256(vac).hexdigest()
    titles = {1: 'Approche à vue', 2: 'Approche à vue (hélistation)', 3: 'Approche à vue, page 3'}
    gone = "!document.querySelector('[data-planches] [data-msg]:not([hidden])')"      # the drawing zone says nothing more: the page is read and drawn

    def waited(expr, least):
        """`least` ms, then as long as the screen is not there yet (30 s at most): a read is slower on a loaded bench than any fixed wait. Never fails: the check that
        follows says what the screen shows."""
        c.page.wait_for_timeout(least)
        end = time.monotonic() + 30
        while not c.js(f'() => !!({expr})') and time.monotonic() < end:
            c.page.wait_for_timeout(100)

    keyof = lambda pg: f'[data-planches] [data-key="{sha}:{pg}:LFXA"]'
    log, wrong = [], []

    def check(ok, what):
        """A step that must hold: said at the end with the whole log, so that one failure does not hide the next ones."""
        if not ok:
            wrong.append(what)

    def snap(tag):
        """What the screen says of the page opened: the zone of the drawing, the block of state, the lines, and whether a forbidden word is anywhere."""
        v = c.js("""(() => { const t = e => e ? e.textContent.replace(/\\s+/g, ' ').trim() : null;
          return { zone: t(document.querySelector('[data-planches] [data-msg]:not([hidden])')), fact: t(document.querySelector('[data-planches] .pl-fact strong')),
                   rows: [...document.querySelectorAll('[data-planches] [data-key]')].map(r => t(r)), root: t(document.querySelector('[data-planches]')) } })()""")
        log.append(f"{tag}: zone={v['zone']!r} fact={v['fact']!r} rows={v['rows']}")
        if bad.search(v['root'] or ''):
            wrong.append(f'{tag}: a forbidden word is on the screen')
        return v

    for known in (True, False):
        pages = [entry(A, sha256=sha, page=n, aerodrome='LFXA', genres=['VAC'], title=titles[n], titleFrom='page', genreFrom='review', georef=None, bytes=len(vac)) for n in (1, 2, 3)]
        pages.sort(key=lambda e: (e['aerodrome'], e['sha256'], e['page']))
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            data = Path(td) / 'data'
            data.mkdir()
            d = Data()
            d.root = str(data)
            with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                f.write(raw(A, document(A, pages)))
            d.write_bytes(A.REVIEW + ('sources', sha + '.pdf'), vac)
            geom = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
            if known:      # the launcher read the file: it knows the geometry of its three pages (the manifest of local sources)
                L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(), 'files': {'eaip/2026-11-26/AD_2_LFXA_VAC.pdf': {'sha256': sha, 'size': 1000, 'mtime': 1}},
                                          'read': {sha: {'pages': 3, 'boxes': {'1': geom, '2': geom, '3': geom}, 'native': {}}}})
                manifest = Path(os.path.realpath(d.root)).joinpath(*L.MANIFEST)
                manifest.write_text(json.dumps({**json.loads(manifest.read_text(encoding='utf-8')), 'files': {}}, ensure_ascii=False, separators=(',', ':'), sort_keys=True), encoding='utf-8')
            else:      # the file is on the disk of the sources, known by the launcher (its hash is in the file of local sources) and never read: no geometry, opening a page asks the read of the WHOLE file
                d.write_bytes(('local', 'eaip', '2026-11-26', 'AD_2_LFXA_VAC.pdf'), vac)
                st = os.stat(Path(os.path.realpath(d.root)).joinpath('local', 'eaip', '2026-11-26', 'AD_2_LFXA_VAC.pdf'))
                L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(), 'read': {},
                                          'files': {'eaip/2026-11-26/AD_2_LFXA_VAC.pdf': {'sha256': sha, 'size': st.st_size, 'mtime': st.st_mtime_ns}}})
            airfields = [{'icao': 'LFXA', 'name': 'Les Aubes-sur-Mer', 'lat': 44.5, 'lon': 1.5, 'elev': 100}]
            for path, value, policy in aero_docs(extra={'aerodromes': airfields}):
                if policy == 'reference':
                    d.write_json(tuple(path.split('/')), value)
            proc, port = _trial_launcher(data)
            tag = 'known' if known else 'unknown'
            try:
                c.base = f'http://127.0.0.1:{port}'
                c.page.on('response', lambda r: log.append(f'  [{tag}] {r.url.split("/", 3)[-1][:40]} -> {r.text()[:420]}') if '__setup/regen/job?id' in r.url and 'charts-build' in r.text() else None)
                c.open('data?view=planches', app='maintenance', wait=False, docs=[['device/level.json', {'level': 3}, 'cache']])
                c.page.wait_for_timeout(6000)
                _seen(c, "!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=30000, what='the queue served by the real launcher is drawn')
                c.settle()
                c.tap('[data-planches] [data-chip=uncalibrated]')
                c.settle()
                for pg in (1, 2, 3):
                    c.tap(keyof(pg))
                    c.page.wait_for_timeout(5000)
                    snap(f'{tag} before:{pg}')
                c.tap(keyof(2))
                waited("document.querySelector('[data-planches] [data-gesture=notAMap]:not([disabled])')", 3000)
                lit = c.js("!!document.querySelector('[data-planches] [data-gesture=notAMap]:not([disabled])')")
                check(lit, f'{tag}: the page is seen, « Ce n’est pas un plan » is lit')
                if not lit:
                    continue      # no verdict can be given on a page that is not seen: the rest of the steps has nothing to say
                c.tap('[data-planches] [data-gesture=notAMap]')
                waited("document.querySelectorAll('[data-planches] [data-key]').length === 2", 5000)
                v = snap(f'{tag} after-verdict')
                check(len(v['rows']) == 2, f'{tag}: the judged page leaves the list, the two others stay')
                for pg in (1, 3):
                    c.tap(keyof(pg))
                    waited(gone, 4000)
                    v = snap(f'{tag} after:{pg}')
                    check(v['zone'] is None, f'{tag}: page {pg} of the same file is still drawn, nothing failed')
                c.tap('[data-planches] [data-chip=verified]')
                c.settle()
                c.tap(keyof(2))
                waited(gone, 4000)
                v = snap(f'{tag} judged')
                check(v['zone'] is None, f'{tag}: the page judged is shown with its drawing, as before its verdict')
                check(c.js("!!document.querySelector('[data-planches] [data-gesture=withdraw]:not([disabled])')"), f'{tag}: « Retirer ce verdict » is offered')
                # the page judged was read again when opened (old code): the pages of its file must still be drawn
                c.tap('[data-planches] [data-chip=uncalibrated]')
                c.settle()
                for pg in (1, 3):
                    c.tap(keyof(pg))
                    waited(gone, 4000)
                    v = snap(f'{tag} after-judged:{pg}')
                    check(v['zone'] is None, f'{tag}: page {pg} of the same file is still drawn after the judged page was opened')
                _shot(c, f'K2066_{tag}')
            finally:
                proc.terminate()
                try:
                    proc.wait(10)
                except Exception:
                    proc.kill()
                log.append(f'  [{tag}] launcher: ' + (Path(td) / 'launcher.log').read_text(encoding='utf-8', errors='replace')[-1200:].replace('\n', ' | '))
    c.ok(not wrong, '\n'.join(log), '; '.join(wrong) or 'never « lecture échouée », « raison inconnue » or « Lancez »')


def _real_tracks_world(td, extra=0, verdicts=False):
    """The world of the cases against the REAL launcher (invented): one calibrated VAC page of LFXA, a one-page PDF, the geometry the reader keeps, and the tracks it found on that page (the
    reader of this workstation); returns (the data folder helper, the sha256 of the PDF). `td`: the folder that holds `data`; `extra`: more invented pages of the same VAC kind, each with a FAT file of tracks (the cold start of a big workstation)."""
    import hashlib
    import json
    import os
    import sys
    from pathlib import Path
    from lib import ROOT, aero_docs
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    from cases.chart_pages import Data, document, entry, raw, _mod, _MAPS16_NONE
    A = _mod()
    import aero_chart_local as L
    vac = _pdf_pages(1, 'LFXA VAC')
    sha = hashlib.sha256(vac).hexdigest()
    frame = [0, 0, 420, 595]
    georef = {'origin': 'automatic', 'method': 'automatic_graticule_fit', 'datum': 'WGS84', 'residual': 12.5, 'unit': 'pt', 'frame': 'bl', 'box': frame,
              'corners': [[1.0, 45.0], [2.0, 45.0], [2.0, 44.0], [1.0, 44.0]]}
    pages = [entry(A, sha256=sha, page=1, aerodrome='LFXA', genres=['VAC'], title='VAC LFXA', titleFrom='page', genreFrom='review', georef=georef, confirmed=3, bytes=len(vac))]
    more = [hashlib.sha256(b'invented page %d' % i).hexdigest() for i in range(extra)]
    pages += [entry(A, sha256=s, page=1, aerodrome='LFXA', genres=['VAC'], title='VAC LFXA', titleFrom='page', genreFrom='review', georef=georef, confirmed=3, bytes=len(vac)) for s in more]
    pages.sort(key=lambda x: (x['aerodrome'], x['sha256'], x['page']))
    data = Path(td) / 'data'
    data.mkdir()
    d = Data()
    d.root = str(data)
    with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
        f.write(raw(A, document(A, pages)))
    d.write_bytes(A.REVIEW + ('sources', sha + '.pdf'), vac)
    geom = {'media': [0.0, 0.0, 420.0, 595.0], 'crop': [0.0, 0.0, 420.0, 595.0], 'rotate': 0}
    L.write_manifest(d.root, {'schema': 1, 'tool': L.tool_print(), 'files': {'eaip/2026-11-26/AD_2_LFXA_VAC.pdf': {'sha256': sha, 'size': 1000, 'mtime': 1}},
                              'read': {sha: {'pages': 1, 'boxes': {'1': geom}, 'native': {}}}})
    manifest = Path(os.path.realpath(d.root)).joinpath(*L.MANIFEST)
    manifest.write_text(json.dumps({**json.loads(manifest.read_text(encoding='utf-8')), 'files': {}}, ensure_ascii=False, separators=(',', ':'), sort_keys=True), encoding='utf-8')
    # the tracks the reader found on the page (kept by the reader of this workstation, read by « candidates »)
    L.write_tracks(d.root, sha, [{'page': 1, 'size': [420.0, 595.0]}], {1: [['LFXA:VAC:auto-p1-C1', [[[100.0, 200.0], [300.0, 320.0]]], dict(_MAPS16_NONE)]]})
    fat = lambda k: [['LFXA:VAC:auto-p1-C%d' % c, [[[float(j) / 2, float((j * 7 + k) % 590)] for j in range(800)]], dict(_MAPS16_NONE)] for c in range(6)]
    for k, s in enumerate(more):
        L.write_tracks(d.root, s, [{'page': 1, 'size': [420.0, 595.0]}], {1: fat(k)})
    if verdicts:      # `verdicts`: as many words as pages, the owner's file in schema 2, each with the print of its page (good, bad, good, bad…): the cold start of a pilot who judged them all
        import charts_tracks as T
        shas = [sha] + more
        rows = [{'sha256': s, 'page': 1, 'icao': 'LFXA', 'verdict': 'good' if i % 2 == 0 else 'bad', 'at': '2026-12-21T09:00:00Z', 'print': T.prints(d.root, s)[1]} for i, s in enumerate(shas)]
        T._PRINTS.clear()      # the memory of THIS process is not the launcher's: the launcher starts cold
        with open(d.path(*A.FOLDER, T.NAME), 'wb') as f:
            f.write(json.dumps({'schema': T.OWN_SCHEMA, 'tracks': sorted(rows, key=lambda r: (r['sha256'], r['page']))}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8'))
    airfields = [{'icao': 'LFXA', 'name': 'Les Aubes-sur-Mer', 'lat': 44.5, 'lon': 1.5, 'elev': 100}]
    for path, value, policy in aero_docs(extra={'aerodromes': airfields}):
        if policy == 'reference':
            d.write_json(tuple(path.split('/')), value)
    d.write_json(A.REVIEW + ('base', 'LFXA.json'), {'vac': {'charts': {}}})
    return d, sha


@case('K2067', 'Cartes: against the REAL launcher, the verdict on the found tracks (« Tracés bons ») while the launcher cannot take it at that instant — the lock of the charts held by a pass, then the chart file replaced by a build: the note says the cause of the launcher, the verdict is kept and sent again when the launcher is free (as the verdict of the calibration), never the bare « Le verdict n’a pas été enregistré. »',
      'L', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 21 Dec 2026 (the user: « Tracé bon/faux : ça semble ne servir à rien, ce n’est pas enregistré ? »): ONE way to refuse for the two verdicts (refusedVerdict); the rule of 16 Dec: a gesture on ONE object is never refused for a job of the background')
def k2067(c):
    # The fact, read on the real launcher (21 Dec 2026, essai dcc8e25fef): the two verdicts reach the SAME channel (tools/atomic_gestures.py, one writer, CV.run / charts_tracks.run, the same lock) and are refused in the
    # same places: `busy` (the section of the charts held by a pass, up to chart_lock.LOCK_WAIT_S) or `unavailable` (the chart file absent or replaced at that instant). The calibration passes both through `refusedVerdict`;
    # the tracks had their own, poorer end of refusal: `busy` was said and lost, `unavailable` (no `reason`) fell on « Le verdict n'a pas été enregistré. » with no cause and nothing kept.
    if c.width < 1000:
        return
    import hashlib
    import os
    import sys
    import threading
    import json
    import tempfile
    from pathlib import Path
    from lib import ROOT
    sys.path.insert(0, str(ROOT / 'tests' / 'v3'))
    from cases.chart_pages import Data, document, entry, raw, _mod, _MAPS16_NONE
    A = _mod()
    import aero_chart_local as L
    import chart_lock
    from lib import aero_docs
    log, wrong = [], []

    def check(ok, what):
        """A step that must hold: said at the end with the whole log, so that one failure does not hide the next ones."""
        if not ok:
            wrong.append(what)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        d, sha = _real_tracks_world(td)
        data = Path(d.root)
        proc, port = _trial_launcher(data)
        try:
            c.base = f'http://127.0.0.1:{port}'
            c.page.on('response', lambda r: log.append(f'  POST charts-verdict -> {r.status} {r.text()[:1800]}') if '__setup/charts-verdict' in r.url else None)
            c.open('data?view=planches', app='maintenance', wait=False, docs=[['device/level.json', {'level': 3}, 'cache']])
            c.page.wait_for_timeout(6000)
            _seen(c, "!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=30000, what='the queue served by the real launcher is drawn')
            c.settle()
            c.tap(f'[data-planches] [data-key="{sha}:1:LFXA"]')
            block = '[data-planches] [data-tracks-block]'
            _seen(c, f"!!document.querySelector('{block} [data-gesture=tracksGood]')", timeout=40000, what='the block of the tracks: the page has found tracks')
            notes = lambda: c.js('window.__notes')
            judged = lambda: c.js(f"!!document.querySelector('{block} [data-tracks-state]')")
            charts = Path(os.path.realpath(d.root)).joinpath(*A.FOLDER, A.NAME)
            bare = {'fr': 'Le verdict n’a pas été enregistré.', 'en': 'The verdict was not saved.', 'de': 'Das Urteil wurde nicht gespeichert.', 'es': 'El veredicto no se ha guardado.'}[c.lang]
            # 1. the lock of the charts held by something else (a pass): the real section, the real lock file; the launcher answers `busy` after its wait
            held, free = threading.Event(), threading.Event()

            def hold():
                with chart_lock.hold(d.root):
                    held.set()
                    free.wait(40)
            threading.Thread(target=hold, daemon=True).start()
            held.wait(10)
            n0 = len(notes())
            c.tap(f'{block} [data-gesture=tracksGood]')
            c.page.wait_for_timeout(13000)
            log.append(f'locked: notes={notes()[n0:]!r} judged={judged()}')
            check(not judged() and any('LFXA' in n for n in notes()[n0:]) and bare not in notes()[n0:], 'busy: kept (« En attente »), never the bare note, nothing judged yet')
            check(not any('n’accepte pas' in n for n in notes()[n0:]), 'busy: the frame adds no sentence that names no work')
            free.set()
            for _ in range(60):      # the frame sends the held verdict again as soon as the launcher is free
                if judged():
                    break
                c.page.wait_for_timeout(500)
            log.append(f'after the lock is free: notes={notes()[n0:]!r} judged={judged()}')
            check(judged(), 'busy: the verdict was kept and sent again by itself: the tracks are judged')
            _shot(c, 'K2067_verrou')
            # 2. the chart file absent at that instant (a build replaces it): the launcher answers `unavailable`
            if judged():
                c.tap(f'{block} [data-gesture=tracksWithdraw]')
                _seen(c, f"!!document.querySelector('{block} [data-gesture=tracksGood]')", timeout=20000, what='the verdict is withdrawn')
            aside = charts.with_name(charts.name + '.aside')
            os.replace(charts, aside)
            n1 = len(notes())
            c.tap(f'{block} [data-gesture=tracksGood]')
            c.page.wait_for_timeout(4000)
            log.append(f'file away: notes={notes()[n1:]!r} judged={judged()}')
            check(not judged() and notes()[n1:] != [] and bare not in notes()[n1:], 'unavailable: a note with a cause (never the bare one), nothing judged')
            os.replace(aside, charts)
            c.page.wait_for_timeout(3000)
            c.tap(f'{block} [data-gesture=tracksGood]')
            for _ in range(40):
                if judged():
                    break
                c.page.wait_for_timeout(500)
            log.append(f'file back, again: notes={notes()[n1:]!r} judged={judged()} buttons={c.js(f"[...document.querySelectorAll(\'{block} [data-gesture]\')].map(b => [b.dataset.gesture, b.disabled])")}')
            check(judged(), 'once the file is back, the gesture is taken')
            _shot(c, 'K2067_fichier')
            # 3. the SAME refusal for the verdict of the calibration (« Calage bon »): kept while the lock is held, sent again by itself, the page is verified
            held2, free2 = threading.Event(), threading.Event()

            def hold2():
                with chart_lock.hold(d.root):
                    held2.set()
                    free2.wait(40)
            threading.Thread(target=hold2, daemon=True).start()
            held2.wait(10)
            n2 = len(notes())
            chip = lambda: c.js("document.querySelector('[data-planches] [data-chip=verified]').textContent.replace(/\\s+/g, ' ').trim()")
            c.tap('[data-planches] [data-gesture=good]')
            c.page.wait_for_timeout(13000)
            log.append(f'calage, locked: notes={notes()[n2:]!r} chip={chip()!r}')
            check(any('LFXA' in n for n in notes()[n2:]) and bare not in notes()[n2:], 'calibration, busy: kept (« En attente »), never the bare note')
            free2.set()
            for _ in range(60):
                if chip().endswith('1'):
                    break
                c.page.wait_for_timeout(500)
            log.append(f'calage, free: notes={notes()[n2:]!r} chip={chip()!r}')
            check(chip().endswith('1'), 'calibration, busy: sent again by itself, the page is verified')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:
                proc.kill()
    c.ok(not wrong, '\n'.join(log), '; '.join(wrong) or 'the verdict on the tracks is never refused without its cause')


@case('K2068', 'AeroDB.chartTracks / chartTracksWithdraw (SOG-0960): the answer of base/charts-verdict for the verdict on the TRACKS carries no token and is accepted — the page asked for a token that the launcher never gives, so every verdict of the tracks written by the launcher was refused « bad-shape » and said « not saved » (the cases of the tracks replace AeroDB by a stub: nothing saw it); a token, an extra key or a bad card still refuse; each gesture is asked once with its own action',
      'L', tags=('data', 'planches'), static=True,
      rule='the ergonomist, 21 Dec 2026 (the user: « Tracé bon/faux : ça semble ne servir à rien »); AeroDB’s written agreement for the line of `withdrawing`')
def k2068(c):
    from cases.chart_pages import _cp_run
    geo = {'frame': 'bl', 'box': [0, 0, 595, 842], 'corners': [[1, 45], [2, 45], [2, 44], [1, 44]]}
    card = {'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'kind': 'VAC', 'print': 'b' * 64, 'status': 'pending', 'method': 'grid', 'georef': geo, 'box': [0, 0, 595, 842], 'tracks': 'good'}
    body = ("const card=" + json.dumps(card) + ";const asked=[];const G=CP.gestures;"
            "const J=res=>async()=>async b=>{asked.push(b);return res;};const v={sha256:'a'.repeat(64),page:1,icao:'LFXA'};"
            "const set=await G.chartTracks(J({ok:true,card}),{...v,verdict:'good',junk:1});const off=await G.chartTracksWithdraw(J({ok:true,card:(({tracks,...rest})=>rest)(card)}),v);"
            "const odd=[await G.chartTracks(J({ok:true,card,token:'0123456789abcdef'}),{...v,verdict:'bad'}),await G.chartTracksWithdraw(J({ok:true,card,x:1}),v),await G.chartTracks(J({ok:true}),{...v,verdict:'bad'})];"
            "const busy=await G.chartTracks(J({ok:false,reason:'busy'}),{...v,verdict:'good'});const gone=await G.chartTracksWithdraw(J({ok:true,card:null}),v);"
            "const away=await G.chartTracks(J({ok:false,reason:'unavailable'}),{...v,verdict:'good'});"
            "return {set:[set.state,set.card.tracks,'token' in set],off:[off.state,'token' in off],odd:odd.map(x=>x.state+(x.reason||'')),busy,gone,away,asked};")
    r = _cp_run(c, body)
    c.eq((r['set'], r['off']), (['ok', 'good', False], ['ok', False]), 'a verdict on the tracks and its withdrawal are accepted with their card and NO token', what='accepted')
    c.eq(r['odd'], ['refusedbad-shape'] * 3, 'a token (never given for the tracks), a key more, no card: refused', what='odd')
    c.eq((r['busy'], r['gone'], r['away']), ({'state': 'busy'}, {'state': 'ok', 'card': None}, {'state': 'unavailable'}), 'busy is busy, a page that is gone has no card, a file that is away is unavailable', what='states')
    c.eq(r['asked'][:2], [{'set': 'base', 'verb': 'charts-verdict', 'args': {'action': 'tracks-set', 'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA', 'verdict': 'good'}},
                          {'set': 'base', 'verb': 'charts-verdict', 'args': {'action': 'tracks-withdraw', 'sha256': 'a' * 64, 'page': 1, 'icao': 'LFXA'}}], 'each gesture is asked once, with its own action and only the known keys', what='request')


_K2069_BOARD = r"""async (o) => { const P = await import('/modules/maps/lib/trace_paint.js'), T = await import('/modules/data/planches_traces.js');
  document.body.innerHTML = ''; document.body.style.margin = '0'; const cv = document.createElement('canvas'); cv.width = 900; cv.height = 480; cv.id = 'board'; document.body.appendChild(cv);
  const ctx = cv.getContext('2d'); ctx.fillStyle = '#e9edf1'; ctx.fillRect(0, 0, 900, 480);
  // an invented chart sheet: light paper, black ink (a runway bar, text, hatching), blue airspace circles
  const sheet = [{ x: 30, y: 30 }, { x: 580, y: 30 }, { x: 580, y: 450 }, { x: 30, y: 450 }];
  ctx.fillStyle = '#f7f5ec'; ctx.fillRect(30, 30, 550, 420);
  ctx.strokeStyle = '#2c4fa3'; ctx.lineWidth = 1.2; [[300, 240, 150], [300, 240, 95]].forEach(([x, y, r]) => { ctx.beginPath(); ctx.arc(x, y, r, 0, 6.3); ctx.stroke() });
  ctx.strokeStyle = '#111'; ctx.lineWidth = 1; for (let i = 0; i < 14; i++) { ctx.beginPath(); ctx.moveTo(60 + i * 6, 410); ctx.lineTo(90 + i * 6, 380); ctx.stroke() }
  ctx.fillStyle = '#111'; ctx.fillRect(210, 232, 180, 16); ctx.fillStyle = '#f7f5ec'; for (let x = 220; x < 385; x += 22) ctx.fillRect(x, 239, 12, 2);
  ctx.fillStyle = '#111'; ctx.font = '700 15px Arial'; ctx.fillText('LFXA  VAC  INVENTEE', 48, 56); ctx.font = '11px Arial'; ctx.fillText('ALT 100 ft   RWY 09/27 1800 m', 48, 72);
  // the red frame of a chart whose calibration is judged WRONG
  T.paintFrame(ctx, sheet, { bg: '#e9edf1' });
  const line = (y, k) => ({ aircraft: 'fixed', kind: 'other', arrows: [], label: null, segments: [[{ lat: y, lon: 70 }, { lat: y, lon: 170 }, { lat: y - 28, lon: 250 }, { lat: y + 22, lon: 340 }, { lat: y, lon: 430 }, { lat: y - 10, lon: 540 }]] });
  const toC = (la, lo) => ({ x: lo, y: la }), theme = { bg: '#f7f5ec', dark: false };
  const rows = [['traces', 'reviewed', 110, 'Tracés relus de cette carte'], ['unreviewed', 'unreviewed', 170, 'Tracés trouvés par le lecteur, à juger'],
    ['good', 'reviewed', 330, 'Tracés trouvés par le lecteur, jugés bons'], ['wrong', 'unreviewed', 400, 'Tracés trouvés par le lecteur, jugés faux']];
  ctx.font = '12px Arial';
  rows.forEach(([key, state, y, label], i) => { P.paint(ctx, toC, line(y), { state, look: T.LOOK[key], theme });
    ctx.fillStyle = '#111'; ctx.fillText(label, 676, 60 + i * 34 + 4); P.traceSwatch(ctx, 596, 48 + i * 34, 70, 16, T.LOOK[key], { state, theme: { bg: '#e9edf1', dark: false } }) });
  ctx.fillStyle = '#111'; ctx.fillText('Cadre de la planche, calage faux', 676, 60 + 4 * 34 + 4); T.paintFrame(ctx, [{ x: 600, y: 190 }, { x: 660, y: 190 }, { x: 660, y: 204 }, { x: 600, y: 204 }], { bg: '#e9edf1' });
  const px = (x, y) => [...ctx.getImageData(x, y, 1, 1).data].slice(0, 3), hex = p => '#' + p.map(v => v.toString(16).padStart(2, '0')).join('');
  const near = (p, q, t = 48) => p.every((v, i) => Math.abs(v - q[i]) <= t);
  const hexRgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  // along each line (a straight stretch, x 70 → 170): how many runs of its ink, and above the line (the ticks of « wrong »): how many columns carry the ink
  const run = (y, ink) => { let runs = 0, prev = false; for (let x = 72; x <= 168; x++) { const on = near(px(x, y), hexRgb(ink), 40); if (on && !prev) runs++; prev = on } return runs };
  const above = (y, ink) => { let n = 0; for (let x = 72; x <= 168; x++) if (near(px(x, y - 4), hexRgb(ink), 40)) n++; return n };
  let magenta = 0; const d = ctx.getImageData(0, 0, 900, 480).data; for (let i = 0; i < d.length; i += 4) if (Math.abs(d[i] - 230) < 30 && d[i + 1] < 60 && Math.abs(d[i + 2] - 126) < 40) magenta++;
  return { runs: { traces: run(110, o.ink.check), unreviewed: run(170, o.ink.candidate), good: run(330, o.ink.check), wrong: run(400, o.ink.wrong) }, ticks: above(400, o.ink.wrong), noTicks: above(110, o.ink.check),
    frame: [hex(px(30, 200)), near(px(31, 240), hexRgb(o.ink.wrong), 60) || near(px(30, 244), hexRgb(o.ink.wrong), 60) || near(px(30, 236), hexRgb(o.ink.wrong), 60)], magenta, looks: [...P.TRACE_LOOKS] } }"""


@case('K2069', 'Cartes: the state colours — the ink says what is judged and red is for « wrong » only: the traces read and the found traces judged good share ONE solid confidence line (the green of the design, no magenta), '
      'the found traces to judge are a round-dotted line in the warning ink of the design (the one of « à vérifier »), the found traces judged wrong are the error red of the design WITH a pattern (a solid line struck across), and the frame of a '
      'chart whose calibration is judged wrong is the same red in dashes; the inks are those of the tokens of the design',
      'K', tags=('data', 'planches', 'maps'), screens=True, designs=('standard',), night=False,
      rule='the ergonomist, 21 Dec 2026 (the user: « calage faux, les tracés s’affichent en rouge. illogique, c’est le cadre qui devrait être rouge. les tracés rouges, si les tracés sont faux, calage != tracé »): '
           'the colour of state on what is judged, red reserved to « faux », never the colour alone, nothing else red or magenta')
def k2069(c):
    import re
    from lib import ROOT
    if c.width < 1000:
        return
    tokens = (ROOT / 'frame' / 'design' / 'tokens.css').read_text(encoding='utf-8')
    token = lambda name: re.search(rf'--{name}:\s*(#[0-9a-fA-F]{{6}})', tokens).group(1).lower()      # the first block: the standard design, by day
    ink = {'check': token('sog-ok'), 'candidate': token('sog-warn'), 'wrong': token('sog-err')}
    c.page.goto(f'{c.base}/modules/maps/lib/test/zones_layer.html', wait_until='load')
    r = c.js(_K2069_BOARD, {'ink': ink})
    c.eq(r['looks'], ['check', 'candidate', 'wrong'], 'the painter names three styles', what='looks')
    c.eq((r['runs']['traces'], r['runs']['good']), (1, 1), 'the traces read and the found traces judged good: ONE solid line, the same confidence ink (the green of the design)', what='confidence')
    c.ok(r['runs']['unreviewed'] >= 5, str(r), 'the found traces to judge: round dots (many separate runs) in the warning ink of the design (the one of « à vérifier »)')
    c.ok(r['runs']['wrong'] >= 1 and r['ticks'] >= 3 and r['noTicks'] == 0, str(r), 'the found traces judged wrong: the error red, a solid line struck across (ticks beside the line); the confidence line has none')
    c.eq(r['magenta'], 0, 'no magenta anywhere', what='magenta')
    c.ok(r['frame'][1], str(r['frame']), 'the frame of the chart: the error red, drawn on the sheet’s edge')
    _shot(c, 'K2069_encres_d_etat')
    c.check_errors()


@case('K2250', 'The card of the queue says that tracks were FOUND on the page (`tracksFound: true`, present only when true, never false), so the page can count the tracks to judge: the producer '
      '(tools/charts_queue.py) sets it for a VAC page whose reader file holds tracks for that page, whatever the verdict on them, and says nothing for a page without tracks, a plan sheet, a chart '
      'that is not a VAC, reading each file once per queue and remembering the answer by the date of the file (no bound cuts the queue: the 305th page counts); the reader of the frame (AeroDB chart_pages.js) keeps `true` and refuses the card for `false`, a word, or a plan',
      'K', tags=('data', 'planches', 'chart-pages'), static=True,
      rule='the ergonomist (21 Dec 2026): « À juger » must not lie by default: a new boolean of the queue; AeroDB’s closed form: absent unless true, never false, independent of `tracks` and `tracksNotApplied`')
def k2250(c):
    import tempfile
    import shutil
    from cases import chart_pages as CP
    import charts_delivery as D
    import charts_queue as Q
    import charts_tracks as T
    L = CP._local()
    A = CP._mod()
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    d = CP.Data()
    made = {n: CP.sha(n) for n in ('v1', 'v2', 'iac', 'plan', 'none')}
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        mk = lambda s, page, **kw: CP.entry(A, **{'sha256': s, 'page': page, 'aerodrome': 'LFXA', 'genres': ['VAC'], 'title': 'VAC LFXA', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(CP._AUTO_GEOREF), 'cycle': '2026-11-26', 'bytes': 100, **kw})
        pages = sorted([mk(made['v1'], 1), mk(made['v1'], 2), mk(made['v2'], 1, aerodrome='LFXB'), mk(made['none'], 1, aerodrome='LFXC'), mk(made['iac'], 1, genres=['IAC']),
                        mk(made['plan'], 1, aerodrome='LFXD', drawing='plan', drawingBox=[0, 0, 595, 421], georef={**CP._AUTO_GEOREF, 'box': [0, 0, 595, 421]})], key=lambda x: (x['aerodrome'], x['sha256'], x['page']))
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(CP.raw(A, CP.document(A, pages)))
        cards = lambda: {(x['icao'], x['sha256'], x['kind'], x['page'], x.get('drawing')): x for x in (Q.queue(d.root).get('cards') or [])}
        c.ok(bool(cards()), str({k: v for k, v in Q.queue(d.root).items() if k != 'cards'}), 'the queue is built', what='queue')
        one = lambda s, p=1, icao='LFXA', kind='VAC', drawing=None: cards()[(icao, s, kind, p, drawing)]
        c.eq(['tracksFound' in x for x in cards().values()], [False] * len(pages), 'no tracks file: no card says anything', what='none')
        track = lambda: [['TDP 1', [[[10.0, 20.0], [30.0, 40.0]]], dict(CP._MAPS16_NONE)]]
        size = [{'page': 1, 'size': [420.0, 595.0]}, {'page': 2, 'size': [420.0, 595.0]}]
        reads = []
        real = Q.L.read_tracks
        Q.L.read_tracks = lambda data, s: (reads.append(s), real(data, s))[1]
        try:
            L.write_tracks(d.root, made['v1'], size, {1: track(), 2: track()})
            L.write_tracks(d.root, made['v2'], size[:1], {1: track()})
            L.write_tracks(d.root, made['iac'], size[:1], {1: track()})
            L.write_tracks(d.root, made['plan'], size[:1], {1: track()})
            reads.clear()
            cs = cards()
            c.eq(reads.count(made['v1']), 1, 'the file of a PDF is read ONCE per queue, whatever its pages (two pages here)', what='read once')
            c.eq((one(made['v1'])['tracksFound'], one(made['v1'], 2)['tracksFound'], one(made['v2'], icao='LFXB')['tracksFound']), (True, True, True), 'a VAC page whose file holds tracks for it: `tracksFound`, true', what='found')
            c.eq(['tracksFound' in cs[('LFXC', made['none'], 'VAC', 1, None)], 'tracksFound' in cs[('LFXA', made['iac'], 'IAC', 1, None)], 'tracksFound' in cs[('LFXD', made['plan'], 'VAC', 1, 'plan')]],
                 [False, False, False], 'a page without tracks, a chart that is not a VAC and a plan sheet say nothing, never `false`', what='absent')
            c.eq(all(x.get('tracksFound') is True for x in cs.values() if 'tracksFound' in x), True, 'the field is true when it is there', what='never false')
            with open(T.suite_path(), 'wb') as f:
                f.write(T.body_of({(made['v1'], 1): {'icao': 'LFXA', 'verdict': 'bad', 'print': T.prints(d.root, made['v1'])[1]}}))      # a verdict applies to the tracks it judged: the print of the page now
            judged = one(made['v1'])
            c.eq((judged.get('tracks'), judged.get('tracksFound')), ('bad', True), 'the verdict does not take the field away: both are there', what='independent')
            # the launcher remembers the answer by the DATE of the file: a second build reads nothing, a file that changed is read again, a file that became a link says nothing
            reads.clear()
            cards()
            c.eq(reads, [], 'a second build of the queue reads no file of tracks again (the memory of the launcher, by date and size)', what='memory')
            L.write_tracks(d.root, made['v2'], size[:1], {1: track() + track()})
            reads.clear()
            c.eq(([x['tracksFound'] for x in cards().values() if x['sha256'] == made['v2']], reads), ([True], [made['v2']]), 'a file that changed is read again, and only that one', what='changed')
            L.write_tracks(d.root, made['v2'], size[:1], {})
            c.eq([x.get('tracksFound') for x in cards().values() if x['sha256'] == made['v2']], [None], 'a file now without tracks for the page: the card stops saying it', what='emptied')
            link = os.path.join(os.path.realpath(d.root), *A.FOLDER, *L.TRACKS, made['v1'] + '.json')
            moved = link + '.moved'
            os.replace(link, moved)
            try:
                os.symlink(moved, link)
            except (OSError, NotImplementedError):      # no right to make a link on this machine: the guard is the one of read_tracks, proved by its own cases
                os.replace(moved, link)
            else:
                c.eq([x.get('tracksFound') for x in cards().values() if x['sha256'] == made['v1']], [None, None], 'a file replaced by a link says nothing, even when the memory has its answer', what='link')
                os.remove(link)
                os.replace(moved, link)
            # the memory is the one of this PROCESS, by root and sha, by the signature of the file (size, date, inode), and it forgets what is gone
            memo = lambda: {k for k in Q._FOUND if k[0] == os.path.realpath(d.root)}
            cards()
            c.eq((os.path.realpath(d.root), made['v1']) in Q._FOUND, True, 'the launcher remembers the PDF it read, under its own root', what='kept')
            f2 = os.path.join(os.path.realpath(d.root), *A.FOLDER, *L.TRACKS, made['v2'] + '.json')
            L.write_tracks(d.root, made['v2'], size[:1], {1: track()})
            cards()
            old = os.stat(f2)
            twin = f2 + '.twin'
            with open(f2, 'rb') as src, open(twin, 'wb') as dst:
                dst.write(src.read())
            os.utime(twin, ns=(old.st_atime_ns, old.st_mtime_ns))
            os.replace(twin, f2)      # the same bytes, the same size, the same date: only the inode (the atomic replacement) tells
            reads.clear()
            cards()
            c.eq(reads.count(made['v2']) if os.stat(f2).st_ino != old.st_ino else 1, 1, 'a file replaced atomically (same size, same date, another inode) is read again', what='inode')
            os.remove(f2)
            cards()
            c.eq((os.path.realpath(d.root), made['v2']) in Q._FOUND, False, 'a file that is gone takes its answer out of the memory', what='gone')
            # two roots never mix: another data folder holds a file of the SAME sha (other tracks); asking it reads ITS file and leaves the answer of this root where it was
            other = tempfile.mkdtemp()
            try:
                other_d = CP.Data()
                other_d.root = other
                L.write_tracks(other, made['v1'], size[1:], {2: track()})
                c.eq(Q._pages_found(os.path.realpath(other), other, made['v1'], True, True)[0], frozenset({2}), 'another root answers from ITS file', what='roots')
                reads.clear()
                cards()
                c.eq(reads.count(made['v1']), 0, 'and the answer of this root is still in the memory: no file is read again for it', what='roots kept')
            finally:
                shutil.rmtree(other, ignore_errors=True)
                for k in [k for k in Q._FOUND if k[0] != os.path.realpath(d.root)]:
                    del Q._FOUND[k]
            # the signature is the one taken BEFORE the read: a file written during the read is seen again at the next build
            f1 = os.path.join(os.path.realpath(d.root), *A.FOLDER, *L.TRACKS, made['v1'] + '.json')
            Q._FOUND.pop((os.path.realpath(d.root), made['v1']), None)
            held = Q.L.read_tracks

            def racing(data, s):
                got = held(data, s)
                if s == made['v1']:
                    L.write_tracks(d.root, made['v1'], size, {1: track() + track(), 2: track()})      # written while the reader was reading
                return got
            Q.L.read_tracks = racing
            try:
                cards()
            finally:
                Q.L.read_tracks = held
            reads.clear()
            cards()
            c.eq(reads.count(made['v1']), 1, 'a file written during the read is read again by the next build (the signature kept is the one of BEFORE the read)', what='race')
            real_max = Q.L.MAX_TRACK_FILE
            Q.L.MAX_TRACK_FILE = 10
            try:
                c.eq([x.get('tracksFound') for x in cards().values() if x['sha256'] == made['v1']], [None, None], 'a file over the size limit says nothing, even when the memory has its answer', what='big')
            finally:
                Q.L.MAX_TRACK_FILE = real_max
            doc, _st = Q.AC._load(d.root)
            Q._FOUND.clear()
            reads.clear()
            Q.CV._card(d.root, doc, Q.AC.key_of(next(x for x in doc['pages'] if x['sha256'] == made['v1'] and x['page'] == 1)))
            c.eq(reads, [made['v1']], 'the card that answers a verdict reads the ONE file of its page (no queue behind a verdict)', what='verdict card')
            L.write_tracks(d.root, made['v2'], size[:1], {1: track()})
            cards()
            pruned = [k for k in memo() if k[1] == made['v2']]
            with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                f.write(CP.raw(A, CP.document(A, [x for x in pages if x['sha256'] != made['v2']])))
            Q.queue(d.root)
            c.eq((len(pruned), [k for k in memo() if k[1] == made['v2']]), (1, []), 'a complete build forgets the PDFs that left the index', what='prune')
            with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                f.write(CP.raw(A, CP.document(A, pages)))
            # EVERY VAC of the workstation counts: the old bound (300 files per queue) silently left the pages past it out of « À juger »
            many = [mk(CP.sha('many%d' % i), 1, aerodrome='LFXE') for i in range(305)]
            with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
                f.write(CP.raw(A, CP.document(A, sorted(pages + many, key=lambda x: (x['aerodrome'], x['sha256'], x['page'])))))
            for x in many:
                L.write_tracks(d.root, x['sha256'], size[:1], {1: track()})
            for _ in range(400):      # the builds that follow each other (the budget of time splits the reading): the loop ends, because every build reads at least one file
                if 'tracksPending' not in Q.queue(d.root):
                    break
            got = [x for x in cards().values() if x['icao'] == 'LFXE']
            c.eq((len(got), sum(1 for x in got if x.get('tracksFound') is True)), (305, 305), 'the 305 pages of VAC with tracks all say it: nothing is cut past 300 files', what='no bound')
            # the FIRST build after the launcher starts (the memory of the root is empty) has no budget: ONE file is read and the list comes at once; the next build has its budget and reads the rest
            Q._FOUND.clear()
            real_clock = Q._clock
            Q._clock = lambda: 100.0
            try:
                first, second = Q.queue(d.root), Q.queue(d.root)
            finally:
                Q._clock = real_clock
            c.eq((first.get('tracksPending'), 'tracksPending' in second), (306, False), 'the first (cold) build reads ONE file and says the rest is pending; the next one reads the rest within its budget', what='cold')
            # the time budget (a clock of the case, no sleep): the PDFs the memory does not know are read until the budget is spent, ALWAYS at least ONE per build, in the order of the index, and the rest is SAID
            # (`tracksPending`, the PDFs whose file exists and is not read yet): no card claims anything for a PDF not read, and every build moves the memory forward by one at least
            Q._FOUND.clear()
            real_clock, real_budget = Q._clock, Q.TRACK_BUDGET_S
            Q._clock = lambda: 100.0
            Q.TRACK_BUDGET_S = -1
            try:
                steps = [Q.queue(d.root) for _ in range(3)]
            finally:
                Q._clock, Q.TRACK_BUDGET_S = real_clock, real_budget
            c.eq([s.get('tracksPending') for s in steps], [306, 305, 304], 'with no time left, a build reads ONE file and says how many are left: 306, 305, 304 (the memory moves forward)', what='pending')
            c.eq([sum(1 for x in s['cards'] if x.get('tracksFound')) for s in steps], [2, 3, 4], 'no card claims anything for a PDF not read yet: the pages found are the ones read (the two pages of the first PDF, then one more per build)', what='claims')
            full = Q.queue(d.root)
            c.eq(('tracksPending' in full, sum(1 for x in full['cards'] if x.get('tracksFound'))), (False, 308), 'the build that has its time reads the rest: nothing pending, every page found is there', what='settled')
        finally:
            Q.L.read_tracks = real
    finally:
        D.ROOT = saved
        d.close()
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    base = {'sha256': made['v1'], 'page': 1, 'icao': 'LFXA', 'kind': 'VAC', 'status': 'uncalibrated', 'georef': None, 'print': 'a' * 64}
    cases = {'true': {**base, 'tracksFound': True}, 'true with a verdict': {**base, 'tracksFound': True, 'tracks': 'good'}, 'false': {**base, 'tracksFound': False}, 'a word': {**base, 'tracksFound': 'yes'},
             'a number': {**base, 'tracksFound': 1}, 'on a plan': {**base, 'tracksFound': True, 'drawing': 'plan'}, 'none': base}
    answer = {'ok': True, 'present': True, 'built': '2026-12-18T08:48:40Z', 'cards': [base], 'stale': 0, 'truncated': 0, 'verdictsDropped': 0, 'delivered': {'entries': 0, 'dropped': 0, 'far': 0, 'refused': None}}
    out = CP._cp_run(c, "const a=" + json.dumps(answer) + ",cs=" + json.dumps(cases) + ";return Object.fromEntries(Object.entries(cs).map(([k,x])=>{const r=CP.acceptQueue({...a,cards:[x]});"
                        "return [k,[r.cards&&r.cards.length,r.cards&&r.cards[0]?r.cards[0].tracksFound:null]];}));")
    c.eq(out, {'true': [1, True], 'true with a verdict': [1, True], 'false': [0, None], 'a word': [0, None], 'a number': [0, None], 'on a plan': [0, None], 'none': [1, None]},
         'the reader of the frame keeps `tracksFound: true` (with or without a verdict), and drops the card for false, a word, a number or a plan sheet', what='frame')
    # the answer of the queue: `tracksPending` is an OPTIONAL key (an older launcher has none: 8 keys, 9 with), an integer >= 1; any other value refuses the answer as the other shapes
    words = {'without': {}, 'valid': {'tracksPending': 7}, 'one': {'tracksPending': 1}, 'zero': {'tracksPending': 0}, 'minus': {'tracksPending': -1}, 'word': {'tracksPending': 'x'}, 'fraction': {'tracksPending': 1.5},
             'false': {'tracksPending': False}}
    got = CP._cp_run(c, "const a=" + json.dumps(answer) + ",ws=" + json.dumps(words) + ";return Object.fromEntries(Object.entries(ws).map(([k,x])=>{const r=CP.acceptQueue({...a,...x});return [k,[r.state,r.tracksPending===undefined?null:r.tracksPending]];}));")
    c.eq(got, {'without': ['ok', None], 'valid': ['ok', 7], 'one': ['ok', 1], 'zero': ['refused', None], 'minus': ['refused', None], 'word': ['refused', None], 'fraction': ['refused', None], 'false': ['refused', None]},
         'the reader of the frame takes the answer without `tracksPending` and with an integer from 1, and refuses 0, a negative, a word, a fraction and false', what='pending')


@case('K2251', 'Cartes: the TOUR of the found tracks — a second group of chips « État des tracés » (À juger, Bons, Faux, counted from `tracksFound` and `tracks`, a page with no found tracks in none), apart from the '
      'calibration chips (one pressed chip at a time), entering it ticks the layer of the found tracks and keeps it ticked, « Suivante à juger » only under « À juger », the block of the tracks BEFORE the '
      'calibration block in the tour, a verdict on the tracks that takes the page out of its chip opens the next one (the rule of the calibration tour) and nothing advances outside the tour, '
      'a verdict on the calibration does not move the page in the tour',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 21 Dec 2026 (the user: « comment refaire le tour sur les tracés, pour les vérifier ? calage != tracé »): the second group, one tour at a time, the advance as the calibration’s, '
           'the layer ticked by the gesture, the tracks block first in the tour; never « relu » in this tour')
def k2251(c):
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    found = [{'id': 'cand-1', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x - 120, y - 60], [x, y], [x + 120, y - 60]]], 'arrows': []}]
    cs = cards()
    for one in cs:      # the VACs of the fixture: two with found tracks to judge, one judged good; the others (IAC, SID...) have none
        if one['sha256'] in (SHA['vac'], SHA['vacb']):
            one['tracksFound'] = True
        if one['sha256'] == SHA['old']:
            one['tracksFound'] = True
            one['tracks'] = 'good'
    _open(c, cards=cs, candidates=found)
    chips = lambda g: c.js(f"[...document.querySelectorAll('[data-planches] [data-{g}] [data-chip]')].map(b => [b.dataset.chip, b.querySelector('small').textContent.trim(), b.getAttribute('aria-pressed')])")
    words = {'fr': ['À juger', 'Bons', 'Faux', 'État des tracés', 'Suivante à juger'], 'en': ['To judge', 'Good', 'Wrong', 'Tracks status', 'Next to judge'],
             'de': ['Zu beurteilen', 'Gut', 'Falsch', 'Status der Verläufe', 'Nächste zu beurteilen'], 'es': ['Por juzgar', 'Correctos', 'Erróneos', 'Estado de los trazados', 'Siguiente por juzgar']}[c.lang]
    row = lambda one, ad: f'[data-planches] [data-key="{SHA[one]}:1:{ad}"]'
    cur = lambda: c.js("document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key || ''")
    rows = lambda: c.js("[...document.querySelectorAll('[data-planches] [data-groups] [data-key]')].map(b => b.dataset.key)")
    c.eq(chips('tchips'), [['tracks-todo', '2', 'false'], ['tracks-good', '1', 'false'], ['tracks-bad', '0', 'false']], 'the tracks chips are counted from `tracksFound` and `tracks`: a page with no found tracks is in none', what='counts')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-tchips] [data-chip] span')].map(s => s.textContent)"), words[:3], 'the words of the three chips', what='words')
    c.eq(c.js("document.querySelector('[data-planches] [data-tchips]').getAttribute('aria-label')"), words[3], 'the group is named « État des tracés » for the screen reader', what='group')
    c.eq(c.js("(() => { const r = [...document.querySelectorAll('[data-planches] [data-tchips] [data-chip]')].map(e => Math.round(e.getBoundingClientRect().top)); return new Set(r).size })()"), 1, 'the tracks chips and their word stand on ONE line (the narrow list keeps its chips and its first chart on the screen)', what='one line')
    c.eq(c.js("document.querySelector('[data-planches] [data-next]').hidden"), False, 'under « À vérifier » the next one is the calibration’s', what='next before')
    # a page is open; the layer of the found tracks is put out: the gesture of the tour puts it back
    c.tap(row('vac', 'LFXA'))
    _plate_shown(c)
    c.js(_PAINTER)
    c.until("!!document.querySelector('[data-planches] [data-layer=unreviewed]:checked')", timeout=25000, what='the found tracks, ticked')
    c.tap('[data-planches] input[data-layer=unreviewed]')
    c.until("!document.querySelector('[data-planches] [data-layer=unreviewed]:checked')", what='unticked')
    if c.width <= 760 and c.shown('[data-planches] [data-back]'):      # a phone: the chips are on the list
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-tchips] [data-chip=tracks-todo]')
    c.until("!!document.querySelector('[data-planches] [data-layer=unreviewed]:checked')", what='the tour ticks the layer')
    c.eq([chips('tchips')[0][2], [p for _, _, p in chips('chips')]], ['true', ['false'] * 5], 'one chip pressed at a time: the tour of the tracks turns the calibration chips off', what='exclusive')
    c.eq(rows(), [f'{SHA["vacb"]}:1:LFXB', f'{SHA["vac"]}:1:LFXA'], 'the list is the pages with tracks to judge, by aerodrome (the departure of the flight first)', what='list')
    c.eq(c.js("(() => { const n = document.querySelector('[data-planches] [data-next]'); return [n.hidden, n.textContent.trim()] })()"), [False, words[4]], 'the next one says « à juger »', what='next')
    c.eq(c.js("(() => { const t = document.querySelector('[data-planches] [data-tracks-block]'), v = document.querySelector('[data-planches] [data-gesture=good]');"
              " return !!(t && v && (t.compareDocumentPosition(v) & Node.DOCUMENT_POSITION_FOLLOWING)) })()"), True, 'in the tour the block of the tracks comes BEFORE the calibration block', what='order')
    _shot(c, 'K2251_le_tour')
    # a verdict on the calibration does not move the page: it stays where it is in the tour
    c.tap(row('vac', 'LFXA'))
    _plate_shown(c)
    here = cur()
    c.tap('[data-planches] [data-gesture=good]')
    c.until("!!document.querySelector('[data-planches] [data-note], [data-sog-note]') || true", what='written')
    c.settle()
    c.eq([cur(), rows()], [here, [f'{SHA["vacb"]}:1:LFXB', f'{SHA["vac"]}:1:LFXA']], 'a calibration verdict in the tour of the tracks: the page stays open and in its chip', what='calage stays')
    # the verdict on the tracks: the page leaves « À juger », the next one opens, the counts follow
    c.until("!!document.querySelector('[data-planches] [data-tracks-block] [data-gesture=tracksGood]:not([disabled])')", timeout=25000, what='the block of the tracks')
    c.tap('[data-planches] [data-tracks-block] [data-gesture=tracksGood]')
    c.until("(window.__pl.trackWrites || []).length === 1", what='the write')
    c.settle()
    c.eq([cur(), rows(), [p[1] for p in chips('tchips')]], [f'{SHA["vacb"]}:1:LFXB', [f'{SHA["vacb"]}:1:LFXB'], ['1', '2', '0']], 'judged good: the page leaves « À juger », the next one opens, the counts follow', what='advance')
    c.eq(c.js("document.querySelector('[data-planches] [data-tracks-block] [data-gesture=tracksBad]') !== null"), True, 'the block of the new page offers its two gestures', what='gestures')
    c.tap('[data-planches] [data-tracks-block] [data-gesture=tracksBad]')
    c.until("(window.__pl.trackWrites || []).length === 2", what='the second write')
    c.settle()
    c.eq([rows(), [p[1] for p in chips('tchips')]], [[], ['0', '2', '1']], 'the last page judged: nothing left to judge, the list is empty and says so, the counts are right', what='last')
    c.eq(c.count('[data-planches] [data-empty-list]'), 1, 'an empty list says where the pages are (never mute)', what='empty')
    # « Faux » and « Bons »: the pages, and outside the tour nothing advances
    c.tap('[data-planches] [data-tchips] [data-chip=tracks-bad]')
    c.until(f"!!document.querySelector('{row('vacb', 'LFXB')}')", what='the page judged wrong is under « Faux »')
    c.tap('[data-planches] [data-chips] [data-chip=verified]')      # the calibration verdict of the tour made this page « Vérifiées »
    c.eq([c.js("document.querySelector('[data-planches] [data-next]').hidden"), [p for _, _, p in chips('tchips')]], [True, ['false'] * 3], 'a calibration chip turns the tracks chips off (« Suivante » is « à vérifier » only)', what='back')
    c.tap(row('vac', 'LFXA'))
    _plate_shown(c)
    c.until("!!document.querySelector('[data-planches] [data-tracks-block] [data-gesture=tracksWithdraw]')", timeout=25000, what='the page judged good')
    here, before = cur(), rows()
    c.tap('[data-planches] [data-tracks-block] [data-gesture=tracksWithdraw]')
    c.until("(window.__pl.trackWrites || []).length === 3", what='the withdrawal')
    c.settle()
    c.eq([cur(), rows()], [here, before], 'outside the tour of the tracks a verdict on the tracks advances nothing', what='no advance')
    c.eq([p[1] for p in chips('tchips')], ['1', '1', '1'], 'and the counts follow: withdrawn, the page is back under « À juger »', what='withdrawn')
    c.check_errors()


@case('K2252', 'Cartes: against the REAL launcher, the tour of the found tracks — the queue served by the launcher says `tracksFound` for the page whose reader file holds tracks, the chip « À juger » counts it, '
      'entering the tour opens it with the block of the tracks, and « Tracés bons » written by the real launcher takes the page to « Bons » (no stub of AeroDB)',
      'K', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 21 Dec 2026: the counts of the tour rest on the new field of the queue; the real path is proved without a stub, as for the verdict of the tracks (K2067)')
def k2252(c):
    if c.width < 1000:
        return
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        d, sha = _real_tracks_world(td)
        proc, port = _trial_launcher(Path(d.root))
        try:
            c.base = f'http://127.0.0.1:{port}'
            c.open('data?view=planches', app='maintenance', wait=False, docs=[['device/level.json', {'level': 3}, 'cache']])
            c.page.wait_for_timeout(6000)
            _seen(c, "!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=30000, what='the queue served by the real launcher is drawn')
            counts = "[...document.querySelectorAll('[data-planches] [data-tchips] [data-chip] small')].map(s => s.textContent.trim()).join()"
            _seen(c, f"{counts} === '1,0,0'", timeout=30000, what='the launcher says the page has found tracks: « À juger » counts it')
            c.tap('[data-planches] [data-tchips] [data-chip=tracks-todo]')
            c.tap(f'[data-planches] [data-key="{sha}:1:LFXA"]')
            _seen(c, "document.querySelector('[data-planches] [data-tracks-block] [data-gesture=tracksGood]:not([disabled])')", timeout=40000, what='the block of the tracks, its gestures on')
            c.eq(c.js("(() => { const t = document.querySelector('[data-planches] [data-tracks-block]'), v = document.querySelector('[data-planches] [data-gesture=good]');"
                      " return !!(t && v && (t.compareDocumentPosition(v) & Node.DOCUMENT_POSITION_FOLLOWING)) })()"), True, 'in the tour the block of the tracks comes before the calibration block', what='order')
            c.tap('[data-planches] [data-tracks-block] [data-gesture=tracksGood]')
            _seen(c, f"{counts} === '0,1,0'", timeout=40000, what='the real launcher wrote the verdict: the page is under « Bons »')
            c.eq(c.js("document.querySelectorAll('[data-planches] [data-groups] [data-key]').length"), 0, 'nothing is left to judge: the list of the tour is empty', what='empty')
            _shot(c, 'K2252_le_tour_reel')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:      # noqa: BLE001
                proc.kill()
    c.check_errors()

@case('K2253', 'Cartes: while the launcher is still reading the found tracks (`tracksPending` on the answer of the queue) the three chips of the tracks are OFF and show NO count (never a zero, never a partial count), '
      'one line under them says why and how many charts are left (« Lecture des tracés : encore 5 cartes. », « … 1 carte. »), the list, the open chart and the other chips are not redrawn by the repeated asks, '
      'the three counts come together when all is read; two answers in a row that do not go down stop the asks and say it (« La lecture des tracés n’avance plus … » + « Réessayer », no ask is sent) and « Réessayer » asks again',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 21 Dec 2026: the cold first build of the queue must not make the tour of the calibration wait; chips off, no count, the cause said once, never « absent », never a zero while waiting')
def k2253(c):
    if c.width < 1000 and c.lang != 'fr':
        return
    NB = '\u202f'
    words = {'fr': (f'Lecture des tracés{NB}: encore %d cartes.', f'Lecture des tracés{NB}: encore 1 carte.', f'La lecture des tracés n’avance plus{NB}: encore %d cartes.'),
             'en': ('Reading the tracks: %d charts to go.', 'Reading the tracks: 1 chart to go.', 'Reading the tracks is no longer moving: %d charts to go.'),
             'de': ('Verläufe werden gelesen: noch %d Karten.', 'Verläufe werden gelesen: noch 1 Karte.', 'Das Lesen der Verläufe kommt nicht mehr voran: noch %d Karten.'),
             'es': ('Leyendo los trazados: aún %d cartas.', 'Leyendo los trazados: aún 1 carta.', 'La lectura de los trazados ya no avanza: aún %d cartas.')}[c.lang]
    retry = {'fr': 'Réessayer', 'en': 'Try again', 'de': 'Erneut versuchen', 'es': 'Reintentar'}[c.lang]
    partial, settled = cards(), cards()
    for one in settled:
        if one['sha256'] in (SHA['vac'], SHA['vacb']):
            one['tracksFound'] = True
        if one['sha256'] == SHA['old']:
            one['tracksFound'] = True
            one['tracks'] = 'good'
    for one in partial:      # what the launcher said the first time: one PDF read and found, the others not read yet; a verdict on tracks is there whatever is read (the page is judged good already)
        if one['sha256'] == SHA['vac']:
            one['tracksFound'] = True
        if one['sha256'] == SHA['old']:
            one['tracks'] = 'good'
    _open(c, cards=partial, queueSeq=[{'cards': partial, 'pending': 5}, {'cards': partial, 'pending': 1}, {'cards': settled, 'hold': True}])
    tch = "[...document.querySelectorAll('[data-planches] [data-tchips] [data-chip]')]"
    line = lambda: c.js("(document.querySelector('[data-planches] [data-tpending]') || {}).textContent || ''")
    shown = lambda: c.js("!document.querySelector('[data-planches] [data-tpending]').hidden")
    asked = lambda: c.js('(window.__pl.qi || 0)')
    c.until("(document.querySelector('[data-planches] [data-tpending]') || {}).textContent === ''  || (document.querySelector('[data-planches] [data-tpending]') || {}).textContent.length > 0", what='the line exists')
    c.until(f"(window.__pl.qi || 0) >= 2 && document.querySelector('[data-planches] [data-tpending]').textContent.includes('1')", timeout=20000, what='the second answer is drawn (one chart left)')
    c.eq(line(), words[1], 'one chart left: the singular, and the number is the one of the last answer', what='singular')
    c.eq(c.js(f"{tch}.map(b => [b.dataset.chip, b.disabled, b.querySelector('small') === null, b.textContent.trim()])"),
         [['tracks-todo', True, True, {'fr': 'À juger', 'en': 'To judge', 'de': 'Zu beurteilen', 'es': 'Por juzgar'}[c.lang]], ['tracks-good', True, True, {'fr': 'Bons', 'en': 'Good', 'de': 'Gut', 'es': 'Correctos'}[c.lang]],
          ['tracks-bad', True, True, {'fr': 'Faux', 'en': 'Wrong', 'de': 'Falsch', 'es': 'Erróneos'}[c.lang]]],
         'while the launcher reads: the three chips of the tracks are off and carry NO count (not even a zero)', what='off')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-chips] [data-chip]')].map(b => b.disabled)"), [False] * 5, 'the chips of the calibration stay on: the tour of the calibration does not wait', what='calage')
    c.eq(c.js("document.querySelector('[data-planches] [data-tchips] [data-chip]').getAttribute('aria-describedby')"), 'pl-tpending', 'the line is the cause of the off chips (described by)', what='described')
    c.js("window.__mark = document.querySelector('[data-planches] [data-groups]').firstElementChild; window.__marked = document.querySelector('[data-planches] [data-groups]').innerHTML")
    c.eq(c.js("document.querySelector('[data-planches] [data-tpending]').offsetHeight > 0"), True, 'the line is there and has its height', what='height')
    _shot(c, 'K2253_en_lecture')
    asks = asked()
    top = lambda: c.js("Math.round(document.querySelector('[data-planches] [data-groups]').getBoundingClientRect().top)")
    before_top = top()
    c.page.evaluate("window.__pl.release = 2")      # the last answer goes out: everything is read
    c.until(f"{tch}.every(b => !b.disabled) && document.querySelector('[data-planches] [data-tpending]').textContent === ''", timeout=20000, what='all read: the chips are on and the line is empty')
    c.eq((top(), c.js("document.querySelector('[data-planches] [data-tpending]').offsetHeight >= 40")), (before_top, True),
         'the zone of the line keeps its height when the reading ends: nothing moves under the finger that aims at a chart', what='zone kept')
    c.eq(c.js(f"{tch}.map(b => b.querySelector('small').textContent.trim())"), ['2', '1', '0'], 'the three counts arrive together, and are right', what='counts')
    c.eq(c.js("window.__mark === document.querySelector('[data-planches] [data-groups]').firstElementChild && window.__marked === document.querySelector('[data-planches] [data-groups]').innerHTML"), True,
         'the repeated asks did not redraw the list', what='list')
    c.page.wait_for_timeout(900)
    c.eq(asked(), 3, 'when all is read, no ask is sent any more', what='stopped')
    c.tap('[data-planches] [data-chips] [data-chip=verified]')      # the first gesture of the pilot that redraws the list closes the empty zone
    c.eq(c.js("document.querySelector('[data-planches] [data-tpending]').hidden"), True, 'the first gesture of the pilot closes the empty zone (no permanent gap on a phone)', what='zone closed')
    _shot(c, 'K2253_tracés_en_lecture')
    c.check_errors()

@case('K2254', 'Cartes: the count of the tracks still to read does not go down twice in a row — the asks stop (none is sent any more), the chips stay off, and the line says « La lecture des tracés n’avance plus : encore n cartes. » '
      'with « Réessayer »; « Réessayer » asks again and, when the launcher has read all, the three counts come',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 21 Dec 2026: never an endless loop, never a silent wait; one cause, one way out')
def k2254(c):
    if c.width < 1000 and c.lang != 'fr':
        return
    NB = '\u202f'
    stuck = {'fr': f'La lecture des tracés n’avance plus{NB}: encore 5 cartes.', 'en': 'Reading the tracks is no longer moving: 5 charts to go.',
             'de': 'Das Lesen der Verläufe kommt nicht mehr voran: noch 5 Karten.', 'es': 'La lectura de los trazados ya no avanza: aún 5 cartas.'}[c.lang]
    retry = {'fr': 'Réessayer', 'en': 'Try again', 'de': 'Erneut versuchen', 'es': 'Reintentar'}[c.lang]
    cs = cards()
    for one in cs:
        if one['sha256'] in (SHA['vac'], SHA['vacb']):
            one['tracksFound'] = True
    _open(c, cards=cs, queueSeq=[{'cards': cs, 'pending': 5}])
    tch = "[...document.querySelectorAll('[data-planches] [data-tchips] [data-chip]')]"
    line = lambda: c.js("(document.querySelector('[data-planches] [data-tpending]') || {}).textContent || ''")
    asked = lambda: c.js('(window.__pl.qi || 0)')
    c.until("!!document.querySelector('[data-planches] [data-tpending] [data-tretry]')", timeout=20000, what='the loop stops and offers « Réessayer »')
    c.eq(line().replace(retry, ''), stuck, 'the loop says it no longer moves, with the number left', what='stuck')
    c.eq(c.js("getComputedStyle(document.querySelector('[data-planches] [data-tpending] [data-stuck]')).color"), c.js("(() => { const p = document.createElement('i'); p.style.color = 'var(--sog-warn)'; document.body.append(p); const v = getComputedStyle(p).color; p.remove(); return v })()"),
         'the sentence is in the warning tint', what='tint')
    _shot(c, 'K2254_arretee')
    stopped = asked()
    c.page.wait_for_timeout(1200)
    c.eq((asked(), c.js(f"{tch}.every(b => b.disabled)")), (stopped, True), 'once stopped, no ask is sent and the chips stay off', what='no more asks')
    c.page.evaluate("(() => { const s = window.__pl; s.qi = 0; s.queueSeq = [{ cards: s.cards }]; })()")
    c.tap('[data-planches] [data-tpending] [data-tretry]')
    c.until(f"{tch}.every(b => !b.disabled) && document.querySelector('[data-planches] [data-tpending]').textContent === ''", timeout=20000, what='« Réessayer » asks again: all read, the chips are on')
    c.eq(c.js(f"{tch}.map(b => b.querySelector('small').textContent.trim())"), ['2', '0', '0'], 'the three counts arrive together', what='counts')
    _shot(c, 'K2254_lecture_arretee')
    c.check_errors()

@case('K2380', 'Cartes: a LINE of the list of a page with NO calibration, whatever the cause (no automatic calibration, no frame, no points, graduations too few on a SID), carries the LINK « Caler à la main » after its sentence INSIDE the line — '
      'the link adds no height to its line, two targets that do not overlap (the link opens the hand calibration of THAT chart, the rest of the line opens the chart), the gesture wins on a narrow window (the cause word leaves the line, never a wrap); a calibrated page has no link',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 22 and 23 Dec 2026 (α7): ONE rule, a page with no calibration offers the gesture « Caler à la main » in its line whatever the cause (a SID or a STAR whose automatic calibration failed too); in the list, in the line, same height, a link not a button')
def k2380(c):
    go = {'fr': 'Caler à la main', 'en': 'Calibrate by hand', 'de': 'Von Hand kalibrieren', 'es': 'Calibrar a mano'}[c.lang]
    cs = [card('vac', 'LFXC', 'ADC', 'uncalibrated', cause='no-auto', name='Plan de sol inventé'),
          card('ils', 'LFXC', 'GMC', 'uncalibrated', cause='no-frame', name='Plan de mouvement inventé'),
          card('rnav', 'LFXC', 'APDC', 'uncalibrated', cause='no-points', name='Plan de parking inventé'),
          card('sid', 'LFXC', 'SID', 'uncalibrated', cause='few-graduations', name='Départ inventé 2B · RWY 14'),
          card('vacb', 'LFXC', 'VAC', 'pending', 'grid', name='Atterrissage à vue inventé')]
    _open(c, cards=cs)
    c.tap('[data-planches] [data-chip=pending]')
    c.eq([c.count('[data-planches] [data-groups] [data-key]'), c.count('[data-planches] [data-groups] [data-hand]')], [1, 0], 'a calibrated page has its line and no link')
    c.tap('[data-planches] [data-chip=uncalibrated]')
    row = lambda sha: f'[data-planches] [data-groups] [data-key="{SHA[sha]}:1:LFXC"]'
    got = c.js("""() => [...document.querySelectorAll('[data-planches] [data-groups] [data-hand]')].map(b => [b.dataset.hand, b.textContent.trim()])""")
    c.eq(sorted(got), sorted([[f'{SHA[k]}:1:LFXC', go] for k in ('vac', 'ils', 'rnav', 'sid')]), 'EVERY line of a page with no calibration carries the link, whatever its cause (no-auto, no-frame, no-points, few-graduations of a SID), with the word of the gesture')
    # the link has its COLUMN, at the right, over the WHOLE height of the line: two targets side by side, no overlap, and the line is not higher than a neighbour (the ergonomist, 22 Dec 2026)
    zone = c.js("""() => { const h = document.querySelector('[data-planches] [data-groups] [data-hand]'), r = h.getBoundingClientRect(), w = h.parentElement.getBoundingClientRect(), b = h.parentElement.querySelector('.pl-row').getBoundingClientRect(),
      t = h.parentElement.querySelector('.pl-t').getBoundingClientRect(), cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2, on = (x, y) => document.elementFromPoint(x, y) === h; let up = cy, down = cy, left = cx, right = cx;
      while (on(cx, up - 1)) up--; while (on(cx, down + 1)) down++; while (on(left - 1, cy)) left--; while (on(right + 1, cy)) right++;
      const rg = document.createRange(); rg.selectNodeContents(h); const tx = rg.getBoundingClientRect(), cw = h.parentElement.querySelector('.pl-w').getBoundingClientRect();
      return { zone: [Math.round(right - left), Math.round(down - up)], column: [Math.round(r.height), Math.round(w.height)], gap: Math.round(r.left - b.right), titleGap: Math.round(r.left - t.right), textBottom: Math.round(Math.abs(tx.bottom - cw.bottom)) } }""")
    c.ok(zone['zone'][0] >= 44 and zone['zone'][1] >= 44, zone, 'the target of the link measures 44 x 44 at least')
    c.ok(abs(zone['column'][0] - zone['column'][1]) <= 2 and zone['column'][0] >= 44, zone, 'the column of the link is as high as the WHOLE line (it never needs to go beyond)')
    c.ok(zone['gap'] >= -1, zone, 'the two targets do not overlap: the link starts where the button of the line ends')
    c.ok(zone['titleGap'] >= 0, zone, 'the title stops before the column of the link, never under it')
    c.ok(zone['textBottom'] <= 4, zone, 'the link is on the second text line of the line, at the foot of the line like the cause')
    # what a line adds to its title (the second line and the margins): the same whatever the cause; a title that does not fit takes a second line, never « … » (SOG-1043)
    h = lambda sha: c.js(f"(e => Math.round(e.closest('.pl-rowwrap').getBoundingClientRect().height - e.querySelector('.pl-t').getBoundingClientRect().height))(document.querySelector('{row(sha)}'))")
    c.eq([h('ils'), h('rnav'), h('sid')], [h('vac')] * 3, 'the link adds no height to its line, whatever the cause')
    c.eq(c.js("[...document.querySelectorAll('[data-planches] [data-groups] .pl-rowwrap .pl-t')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)"), [], 'no title is cut')
    wrap = c.js(f"(() => {{ const w = document.querySelector('{row('vac')} .pl-w'); return [w.scrollWidth <= w.clientWidth + 1, w.getBoundingClientRect().height < 24, w.dataset.tight || ''] }})()")
    c.ok((wrap[0] or wrap[2] == '1') and wrap[1], wrap, 'the second line is never wrapped: the sentence fits in its place, or leaves it (a hidden word), and the link stays on ONE line')
    if c.width <= 760 and c.lang == 'de':
        c.eq(wrap[2], '1', 'too narrow for both in this language: the gesture wins, the cause word leaves the line (it stays on the open chart)')
    if c.lang == 'fr' and c.width <= 760:
        c.eq(wrap[2], '', 'in French both fit at 390')
    c.js(f"document.querySelector('{row('vac')}').scrollIntoView({{ block: 'center' }})")
    _shot(c, 'K2380_ligne_no_auto')
    # the zone never leaves its line: a finger on the NEXT line (its title, then its top edge at the link's abscissa) opens the chart of that next line, never the hand calibration of the line above
    nxt = c.js(f"""(() => {{ const w = document.querySelector('{row('vac')}').parentElement.nextElementSibling; const b = w && (w.matches('[data-key]') ? w : w.querySelector('[data-key]')); if (!b) return null;
      const t = b.querySelector('.pl-t').getBoundingClientRect(), r = b.getBoundingClientRect(), l = document.querySelector('{row('vac')}').parentElement.querySelector('[data-hand]').getBoundingClientRect();
      return {{ key: b.dataset.key, tx: (t.left + t.right) / 2, ty: (t.top + t.bottom) / 2, top: r.top, lx: (l.left + l.right) / 2, bottom: l.bottom }} }})()""")
    c.ok(nxt and nxt['key'] != f'{SHA["vac"]}:1:LFXC', nxt, 'the line under the link exists (the case would prove nothing otherwise)')
    cur = "document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key"
    for what, x, y in (('the centre of the title of the next line', nxt['tx'], nxt['ty']), ('the top edge of the next line, at the abscissa of the link', nxt['lx'], nxt['top'] + 1)):
        if c.js(cur) is not None:
            c.tap(f'{row("vac")} .pl-t')       # the chart of the line above is the open one, so that the next touch proves itself
            if c.width <= 760:
                c.tap('[data-planches] [data-back]')
            c.js(f"document.querySelector('{row('vac')}').scrollIntoView({{ block: 'center' }})")
            nxt = c.js(f"""(() => {{ const b = document.querySelector('{row('vac')}').parentElement.nextElementSibling.querySelector('[data-key]') || document.querySelector('{row('vac')}').parentElement.nextElementSibling; const t = b.querySelector('.pl-t').getBoundingClientRect(), r = b.getBoundingClientRect(), l = document.querySelector('{row('vac')}').parentElement.querySelector('[data-hand]').getBoundingClientRect();
              return {{ key: b.dataset.key, tx: (t.left + t.right) / 2, ty: (t.top + t.bottom) / 2, top: r.top, lx: (l.left + l.right) / 2 }} }})()""")
            x, y = (nxt['tx'], nxt['ty']) if 'title' in what else (nxt['lx'], nxt['top'] + 1)
        c.page.mouse.click(x, y)
        c.until(f"{cur} === '{nxt['key']}'", timeout=5000, what=f'a touch on {what} opens the chart of the NEXT line')
        c.eq(c.js("!!document.querySelector('[data-planches] [data-scale]')"), False, f'a touch on {what} does not open the hand calibration of the line above')
        if c.width <= 760:
            c.tap('[data-planches] [data-back]')
    c.js(f"document.querySelector('{row('vac')}').scrollIntoView({{ block: 'center' }})")
    # two targets: the title opens the chart, the link opens the hand calibration of THAT chart
    c.tap(f'{row("vac")} .pl-t')
    c.eq(c.js("document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key"), f'{SHA["vac"]}:1:LFXC', 'a touch on the title opens the chart')
    c.eq(c.js("!!document.querySelector('[data-planches] [data-scale]')"), False, 'and not its hand calibration')
    if c.width <= 760:
        c.tap('[data-planches] [data-back]')
    c.tap('[data-planches] [data-groups] [data-hand]')
    c.until("!!document.querySelector('[data-planches] [data-scale]')", timeout=20000, what='that chart is opened in the hand calibration')
    c.eq(c.js("document.querySelector('[data-planches] [data-key][aria-current=true]')?.dataset.key"), f'{SHA["vac"]}:1:LFXC', 'a touch on the link opens the hand calibration of the chart of the line')
    c.check_errors()


@case('K2256', 'Cartes: a verdict of the tracks that no longer applies (`tracksWas` + `tracksWhy`: the tracks changed, or a word from before the print) is SAID on the page in the words of the ergonomist, its two gestures are '
      'offered as for a page to judge, the page counts under « À juger » and not under « Bons » / « Faux », the gesture sends the `tracksPrint` of the card shown, and the `changed` refusal says the existing sentence and reads the list again',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 21 Dec 2026: « un verdict ne vaut que pour les tracés qu\'il a jugés »; AeroDB card fields tracksPrint / tracksWas / tracksWhy')
def k2256(c):
    if c.width < 1000 and c.lang != 'fr':
        return
    NB = '\u202f'
    PRINT = '0123456789abcdef'
    changed = {'fr': f'Les tracés ont changé depuis votre verdict (tracés bons){NB}: jugez de nouveau.', 'en': 'The tracks have changed since your verdict (tracks good): judge again.',
               'de': 'Die Verläufe haben sich seit Ihrem Urteil geändert (Verläufe gut): Urteilen Sie erneut.', 'es': 'Los trazados han cambiado desde su veredicto (trazados correctos): juzgue de nuevo.'}[c.lang]
    old = {'fr': f'Verdict ancien (tracés faux){NB}: jugez de nouveau.', 'en': 'Old verdict (tracks wrong): judge again.',
           'de': 'Altes Urteil (Verläufe falsch): Urteilen Sie erneut.', 'es': 'Veredicto antiguo (trazados erróneos): juzgue de nuevo.'}[c.lang]
    gone = {'fr': 'La carte a changé depuis sa lecture', 'en': 'The chart has changed since it was read', 'de': 'Die Karte hat sich seit dem Lesen geändert',
            'es': 'La carta ha cambiado desde que se leyó'}[c.lang]
    cs = cards()
    for one in cs:
        if one['sha256'] in (SHA['vac'], SHA['vacb'], SHA['old']):
            one['tracksFound'] = True
            one['tracksPrint'] = PRINT
    next(x for x in cs if x['sha256'] == SHA['vac']).update(tracksWas='good', tracksWhy='changed')
    next(x for x in cs if x['sha256'] == SHA['vacb']).update(tracksWas='bad', tracksWhy='old')
    next(x for x in cs if x['sha256'] == SHA['old']).update(tracks='good')
    x, y = (BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2
    found = [{'id': 'cand-1', 'state': 'unreviewed', 'kind': 'other', 'segments': [[[x - 120, y - 60], [x, y], [x + 120, y - 60]]], 'arrows': []}]
    _open(c, cards=cs, candidates=found)
    block = '[data-planches] [data-tracks-block]'
    counts = lambda: c.js("[...document.querySelectorAll('[data-planches] [data-tchips] [data-chip]')].map(b => b.querySelector('small').textContent.trim())")
    c.eq(counts(), ['2', '1', '0'], 'the two pages whose word does not apply are « À juger »; « Bons » counts the one verdict that applies; « Faux » none', what='counts')

    def pick(one, ad):
        if c.width <= 760 and c.shown('[data-planches] [data-back]'):
            c.tap('[data-planches] [data-back]')
        c.tap(f'[data-planches] [data-key="{SHA[one]}:1:{ad}"]')
        _plate_shown(c)
        c.js(_PAINTER)
        c.until(f"!!document.querySelector('{block} [data-gesture=tracksGood]')", timeout=25000, what='the block of the tracks')
    gestures = lambda: c.js(f"[...document.querySelectorAll('{block} [data-gesture]')].map(b => [b.dataset.gesture, b.disabled])")
    line = lambda: c.js(f"(document.querySelector('{block} [data-tracks-stale]') || {{ textContent: '' }}).textContent.trim()")
    pick('vac', 'LFXA')
    c.eq(line(), changed, 'the tracks changed since the verdict: the page says it, with what the verdict said', what='changed')
    c.eq(gestures(), [['tracksGood', False], ['tracksBad', False]], 'the two gestures of a page to judge, on; no « Retirer » (nothing applies)', what='gestures')
    c.eq(c.js(f"document.querySelector('{block} [data-tracks-state]')"), None, 'no state « Tracés bons » is claimed', what='no state')
    _shot(c, 'K2256_ont_change')
    c.tap(f'{block} [data-gesture=tracksBad]')
    c.until(f"!!document.querySelector('{block} [data-tracks-state=bad]')", what='the new verdict is written and shown')
    c.eq(c.js('window.__pl.trackWrites'), [{'sha256': SHA['vac'], 'page': 1, 'icao': 'LFXA', 'verdict': 'bad', 'print': PRINT}], 'the gesture sends the print of the tracks the page showed')
    c.eq((line(), counts()), ('', ['1', '1', '1']), 'judged on today\'s tracks: the sentence is gone, the page passes under « Faux »', what='judged')
    # a word from before the print
    pick('vacb', 'LFXB')
    c.eq(line(), old, 'a verdict from before the print: « Verdict ancien », what it said', what='old')
    _shot(c, 'K2256_verdict_ancien')
    # the tracks changed between the screen and the click: the launcher refuses `changed`; the sentence of the chart that changed, once, and the list is read again
    asked = c.js('window.__pl.queueAsked.length')
    c.js("() => { window.__pl.tracksRefuse = 'changed' }")
    c.tap(f'{block} [data-gesture=tracksGood]')
    c.until(f"document.body.textContent.includes({gone!r})", what='the refusal is said')
    c.settle()
    c.eq(c.js('document.body.textContent').count(gone), 1, 'said once, in the existing words')
    c.eq(c.js('window.__pl.queueAsked.length') > asked, True, 'the list is read again', what='reload')
    c.eq(c.js('window.__pl.trackWrites.at(-1)'), {'sha256': SHA['vacb'], 'page': 1, 'icao': 'LFXB', 'verdict': 'good', 'print': PRINT}, 'the refused gesture carried the print too')
    # a page that keeps no tracks any more (`changed`, no `tracksFound`, no print): nothing to judge, the word is said and no gesture is offered
    gone_cs = cards()
    next(x for x in gone_cs if x['sha256'] == SHA['vac']).update(tracksWas='good', tracksWhy='changed')
    _open(c, cards=gone_cs, candidates=[])
    c.eq(counts(), ['0', '0', '0'], 'a page without tracks is not « À juger »', what='no count')
    if c.width <= 760 and c.shown('[data-planches] [data-back]'):
        c.tap('[data-planches] [data-back]')
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:1:LFXA"]')
    c.until(f"!!document.querySelector('{block} [data-tracks-stale]')", what='the word is said without a block of gestures')
    c.eq((line(), gestures()), (changed, []), 'the sentence alone: nothing to judge, no gesture of the tracks', what='no tracks')
    _shot(c, 'K2256_plus_de_tracés')
    c.check_errors()


@case('K2255', 'Cartes: against the REAL launcher, the COLD start of a big workstation (the launcher has just started, 360 invented VACs each with a fat file of tracks, the memory empty) — the list and the chips of the '
      'calibration come at once, the three chips of the tracks wait (off, no count) while the launcher reads by turns, and when all is read the three counts are right: ALL the pages count, the 305th and the 360th too; '
      'the times to the list and to the three counts are measured',
      'K', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 21 Dec 2026: the tour of the calibration never waits for the tracks; no bound that cuts without a word; red before on the code that read 300 files and stopped')
def k2255(c):
    _cold_start(c, False)


def _cold_start(c, verdicts):
    """The cold start against the real launcher (K2255, K2257): `verdicts` = a word of the tracks for every page, in schema 2."""
    if c.width < 1000 or c.lang != 'fr':
        return
    import tempfile
    import time
    from pathlib import Path
    total = 361
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        d, sha = _real_tracks_world(td, extra=total - 1, verdicts=verdicts)
        proc, port = _trial_launcher(Path(d.root))
        try:
            c.base = f'http://127.0.0.1:{port}'
            t0 = time.monotonic()
            c.open('data?view=planches', app='maintenance', wait=False, docs=[['device/level.json', {'level': 3}, 'cache']])
            tch = "[...document.querySelectorAll('[data-planches] [data-tchips] [data-chip]')]"
            _seen(c, "!!document.querySelector('[data-planches] [data-groups] [data-key]')", timeout=60000, what='the list served by the real launcher is drawn')
            listed = time.monotonic() - t0
            print(f'{"K2257" if verdicts else "K2255"} the list is drawn after {listed:.2f} s')
            seen = c.js(f"({{ off: {tch}.map(b => b.disabled), counts: {tch}.map(b => b.querySelector('small') !== null), line: (document.querySelector('[data-planches] [data-tpending]') || {{}}).textContent || '' }})")
            _seen(c, f"{tch}.length === 3 && {tch}.every(b => !b.disabled) && document.querySelector('[data-planches] [data-tpending]').textContent === ''", timeout=180000, what='all the tracks are read: the chips are on')
            counted = time.monotonic() - t0
            c.eq(seen['line'].startswith('Lecture des tracés'), True, f'at the cold start the list comes first and the line says the tracks are being read (the launcher had not read them all in its first answer): {seen}', what='cold')
            c.eq((seen['off'], seen['counts']), ([True, True, True], [False, False, False]), 'while it reads, the three chips are off and carry no count', what='waiting')
            c.eq(c.js(f"{tch}.map(b => b.querySelector('small').textContent.trim())"), [str(total), '0', '0'] if not verdicts else ['0', str(-(-total // 2)), str(total // 2)], 'every page of VAC counts, under « À juger » or under its word (none is left out past 300 files)', what='all')
            c.ok(listed < 8, f'cold start, {total} VACs: list after {listed:.1f} s, the three counts after {counted:.1f} s', 'the list of the calibration comes without waiting for the tracks')
            print(f'{"K2257" if verdicts else "K2255"} cold start, {total} VACs: list after {listed:.1f} s, the three counts after {counted:.1f} s')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except Exception:      # noqa: BLE001
                proc.kill()


@case('K2257', 'Cartes: the same COLD start against the REAL launcher (361 invented VACs with fat files) when the pilot has judged ALL the pages (one word of the tracks per page, schema 2, each with the print of its page): '
      'the list comes at once, the chips of the tracks wait, and at the end every word applies — « Bons » and « Faux » count them, « À juger » is empty; the times are measured',
      'K', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 21 Dec 2026, condition (c) of the verdict print: the cold measure with as many words as pages')
def k2257(c):
    _cold_start(c, True)


@case('K2388', 'A word of the tracks that no longer applies is said on the card ONLY with tracks to judge: when the reader finds none any more on the page, the card says neither `tracksWas` nor `tracksPrint` and the page takes it '
      '(never a card dropped with its calage); the word stays in its file and is said again when tracks come back changed', 'K', tags=('data', 'planches'), static=True,
      rule='AeroDB, 30 Dec 2026: chart_pages.js drops a card that says `tracksWas` without `tracksPrint`, and with it the whole page')
def k2388(c):
    import json
    import tempfile
    import shutil
    import subprocess
    from cases import chart_pages as CP
    import charts_delivery as D
    import charts_queue as Q
    import charts_tracks as T
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    L = CP._local()
    A = CP._mod()
    root = tempfile.mkdtemp()
    saved, D.ROOT = D.ROOT, root
    d = CP.Data()
    s = CP.sha('gone')
    try:
        os.makedirs(os.path.join(root, '.git'))
        os.makedirs(os.path.dirname(D.suite_path()))
        page = CP.entry(A, **{'sha256': s, 'page': 1, 'aerodrome': 'LFXC', 'genres': ['VAC'], 'title': 'VAC LFXC', 'titleFrom': 'page', 'genreFrom': 'review', 'georef': dict(CP._AUTO_GEOREF), 'cycle': '2026-11-26', 'bytes': 100})
        os.makedirs(d.path(*A.FOLDER), exist_ok=True)
        with open(d.path(*A.FOLDER, A.NAME), 'wb') as f:
            f.write(CP.raw(A, CP.document(A, [page])))
        keep = lambda shift=0.0: L.write_tracks(d.root, s, [{'page': 1, 'size': [420.0, 595.0]}], {1: [['TDP 1', [[[10.0 + shift, 20.0], [30.0 + shift, 40.0]]], dict(CP._MAPS16_NONE)]]})
        keep()
        with open(T.suite_path(), 'wb') as f:
            f.write(T.body_of({(s, 1): {'icao': 'LFXC', 'verdict': 'good', 'print': T.prints(d.root, s)[1]}}))
        word = open(T.suite_path(), 'rb').read()
        script = ("global.window={};require(process.argv[1]);const P=window.AeroDBChartPages;let t='';process.stdin.on('data',x=>t+=x).on('end',async()=>{"
                  "const res=JSON.parse(t);const g=await P.queue(async()=>res,{});process.stdout.write(JSON.stringify([g.state,g.cardsDropped,(g.cards||[]).map(x=>[x.tracksFound===true,'tracksPrint' in x,x.tracksWas||null,x.tracksWhy||null])]));});")

        def read():
            res = dict(Q.queue(d.root), ok=True)
            run = subprocess.run([node, '-e', script, str((c.root / 'frame' / 'aerodb' / 'chart_pages.js').resolve())], input=json.dumps(res), capture_output=True, text=True, encoding='utf-8', timeout=60)
            c.ok(run.returncode == 0, run.stderr[-600:], 'the page reads the queue', what='node')
            return json.loads(run.stdout)

        c.eq(read(), ['ok', 0, [[True, True, None, None]]], 'the word applies: the card has its tracks and says no word', what='applies')
        keep(3.0)
        c.eq(read(), ['ok', 0, [[True, True, 'good', 'changed']]], 'other tracks: the card says the word, with the print of the tracks shown', what='changed')
        os.remove(os.path.join(d.root, *A.FOLDER, 'tracks', s + '.json'))
        c.eq(read(), ['ok', 0, [[False, False, None, None]]], 'no tracks any more: the card says nothing of the word and the page keeps it (it is not dropped)', what='gone')
        c.eq(open(T.suite_path(), 'rb').read(), word, 'the word stays in its file, the same bytes', what='kept')
        keep(3.0)
        c.eq(read(), ['ok', 0, [[True, True, 'good', 'changed']]], 'tracks back, other than judged: the word is said again', what='back')
    finally:
        D.ROOT = saved
        d.close()



@case('K2381', 'Cartes: a page WITHOUT a frame (`nogrid`), folded under its airfield, is reached by the fold, opened, and OFFERS « Caler à la main » like any open chart — the way out of a folded line, which has no link of its own (K2380)', 'K',
      tags=('data', 'planches'), designs=('standard',), screens=False, night=False,
      rule='the ergonomist, 23 Dec 2026 (α7): the fold keeps out what the pilot does not need; the way out is the opened page, it may not fall without a noise')
def k2381(c):
    if c.width > 760 or c.lang != 'fr':
        return
    cs = [card('vac', 'LFXC', 'VAC', 'pending', 'grid'), card('park', 'LFXC', 'VAC', 'nogrid', part=2, name='Plan de terrain inventé')]
    cs[1]['page'] = 2
    _open(c, cards=cs)
    c.eq(c.count('[data-planches] [data-groups] [data-hand]'), 0, 'the folded line has no link of its own')
    c.tap('[data-nogrid]')
    c.tap('[data-planches] .pl-nogrid')
    c.until("!!document.querySelector('[data-planches] [data-gesture=byHand]')", timeout=15000, what='the opened page without a frame offers « Caler à la main »')
    c.eq(c.js("document.querySelector('[data-planches] [data-gesture=byHand]').textContent.trim()"), 'Caler à la main', 'the gesture is the one of the hand calibration')
    c.check_errors()


@case('K2382', 'Cartes: « À vérifier » vide (tout est jugé) mais un pli de pages sans grille reste — la liste dit où sont les cartes (phrase de la liste vide) et « Suivante à vérifier » n\u2019est pas dessiné : rien à atteindre, jamais un bouton sans effet',
      'K', tags=('data', 'planches'), designs=('standard',), screens=True, night=False,
      rule='the ergonomist, 23 Dec 2026 (K2, a read of the screen at 390 and 1280): the last chart judged left an empty list, mute, and a « Suivante » that went nowhere; SOG-0568, nothing to do is not drawn and the state says it')
def k2382(c):
    if c.lang != 'fr':
        return
    cs = [card('old', 'LFXD', 'VAC', 'verified', 'manual', verdictAt='2026-12-14T09:00:00Z'), card('park', 'LFXC', 'VAC', 'nogrid', part=2, name='Plan de terrain inventé')]
    cs[1]['page'] = 2
    _open(c, cards=cs, ready=False)
    c.until("!!document.querySelector('[data-planches] [data-nogrid]')", timeout=20000, what='the fold of the page without a grid is drawn')
    c.settle()
    got = c.js(_LIST)
    c.eq(got['chips'][0], 'pending:0*', 'nothing to check: the chip « À vérifier » is on and counts 0')
    c.eq(got['rows'], [], 'no chart line under it')
    c.eq(got['folds'], ['1 page sans grille'], 'the fold of the page without a grid is still there')
    c.eq(c.count('[data-planches] [data-empty-list]'), 1, 'the list says where the charts are, the fold or not')
    c.ok('Vérifiées' in c.text('[data-planches] [data-empty-list]'), c.text('[data-planches] [data-empty-list]'), 'the sentence names the chip that holds the verified chart')
    c.eq(got['next'], False, '« Suivante à vérifier » is not drawn: it has nowhere to go')
    _shot(c, 'K2382_vide')
    c.tap('[data-planches] [data-empty-list] [data-chip=verified]')
    c.eq(len(c.js(_LIST)['rows']), 1, 'the name of the chip in the sentence leads to it')
    c.check_errors()


@case('K2389', 'The Map writes the SAME name of a sheet as before (`sheetParts` / `sheetTitle`, modules/maps/chart_overlay.js) now that it takes « page n » and the word of the drawing from the function Cartes uses '
      '(`sheetPieces`, frame/lib/kept_charts.js): the four languages, numbered or not, the plan and the inset; and it keeps no word of its own for the page',
      'K', tags=('data', 'planches', 'maps'), static=True,
      rule='the ergonomist, 1 Jan 2027: the name is made by THE function the Map uses, never a twin in Cartes; when to number does not change')
def k2389(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = r"""
const base = process.argv[1], at = f => new URL(f, base).href;
const [S, M, X] = await Promise.all(['modules/maps/state.js', 'modules/maps/chart_overlay.js', 'modules/maps/texts.js'].map(f => import(at(f))));
const sheet = o => ({ page: 2, sheets: 2, name: '', drawing: '', file: 'AD-2 LFXA', kind: 'VAC', sight: '', ...o });
const rows = [[sheet({}), false, 'VAC'], [sheet({ name: 'Titre lu' }), false, 'VAC'], [sheet({}), true, 'VAC'], [sheet({ kind: 'ADC' }), true, 'ADC'], [sheet({ sheets: 1 }), true, 'VAC'],
  [sheet({ page: 1, drawing: 'plan' }), true, 'VAC'], [sheet({ drawing: 'plan', sheets: 1, file: 'AD-3 LFXH' }), true, 'VAC']];
const out = { names: [], twin: 'flSheet' in X.TX };
for (let i = 0; i < 4; i++) {
  S.setS({ ctx: { t: (row, v) => v ? row[i].replace('{n}', v.n) : row[i] } });
  out.names.push(rows.map(([l, alone, kind]) => M.sheetTitle('Carte', l, alone, kind)));
}
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script, c.root.as_uri() + '/'], capture_output=True, text=True, encoding='utf-8', timeout=60, cwd=str(c.root))
    c.ok(r.returncode == 0, r.stderr[-600:], 'the Map modules load under node', what='node')
    got = json.loads(r.stdout.strip().splitlines()[-1])
    said = [('page 2', 'page 1', 'plan du terrain', 'encart'), ('page 2', 'page 1', 'aerodrome plan', 'inset'), ('Seite 2', 'Seite 1', 'Flugplatzplan', 'Nebenkarte'), ('página 2', 'página 1', 'plano del aeródromo', 'recuadro')]
    for i, (two, one, plan, inset) in enumerate(said):
        c.eq(got['names'][i], [f'Carte · {two}', 'Titre lu', f'Carte · {two}', 'Carte', 'Carte', f'Carte · {one} · {plan}', f'Carte · {inset}'],
             'listed without a title: its page; with a title: the title; alone, a VAC of several sheets says its page, another kind or one sheet not; then the drawing', what=f'names {i}')
    c.eq(got['twin'], False, 'the Map has no word of its own for « page n »', what='twin')


@case('K2383', 'A SHEET of a document of several PAGES says its page — « Approche à vue · page 2 », « … · page 1 · plan du terrain » — by the words the Map uses (frame/lib/kept_charts.js `sheetPieces`); a document of one '
      'page says no number; Cartes counts the pages on the WHOLE queue (provisional until AeroDB serves `pages`)',
      'K', tags=('data', 'planches'), static=True,
      rule='the ergonomist, 23 Dec 2026 and 1 Jan 2027: two things with the same name, no; the page is the PDF page; one function for Cartes and the Map')
def k2383(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = r"""
const base = process.argv[1];
const [K, M, X] = await Promise.all(['frame/lib/kept_charts.js', 'modules/data/planches_model.js', 'modules/data/planches_texts.js'].map(f => import(new URL(f, base).href)));
const o = {}, A = 'a'.repeat(64), B = 'b'.repeat(64), C = 'c'.repeat(64), T = X.TXP, row = i => r => r[i], fr = row(0), pieces = K.sheetPieces || (() => null);
o.shared = [typeof K.sheetPieces, Object.isFrozen(K.PAGE_WORD), K.PAGE_WORD?.length];
o.page = [0, 1, 2, 3].map(i => pieces({ page: 2 }, true, row(i)));
o.plan = [pieces({ page: 1, drawing: 'plan' }, true, fr), pieces({ page: 1, drawing: 'plan' }, false, fr), pieces({ page: 2, drawing: 'plan', kind: 'VACH' }, true, fr)];
o.none = [pieces({ page: 2 }, false, fr), pieces({ page: 0 }, true, fr), pieces({ page: 1.5 }, true, fr), pieces({ page: '2' }, true, fr), pieces({}, true, fr), pieces(null, true, fr)];
const queue = [{ sha256: A, page: 1 }, { sha256: A, page: 2 }, { sha256: C, page: 1 }, { sha256: C, page: 1, drawing: 'plan' }, { sha256: B, page: 1 }, null, { sha256: 7 }];
const several = M.severalOf || (() => null);
o.several = [several(queue, A), several(queue, B), several(queue, C), several(queue, 'd'), several(queue, 'd', true), several(null, A), several(null, A, true)];
const card = (page, extra = {}) => ({ kind: 'VAC', icao: 'LFXC', sha256: A, page, name: 'Approche à vue inventée', ...extra });
o.title = [M.titleOf(card(1), fr, T, true), M.titleOf(card(2), fr, T, true), M.titleOf(card(1, { drawing: 'plan' }), fr, T, true), M.titleOf(card(1), fr, T, false), M.titleOf(card(1, { part: 2 }), fr, T), M.titleOf(card(2), fr, T)];
o.twins = ['part' in T, 'planWord' in T, 'planWordOf' in T];
console.log(JSON.stringify(o));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script, c.root.as_uri() + '/'], capture_output=True, text=True, encoding='utf-8', timeout=60, cwd=str(c.root))
    c.ok(r.returncode == 0, r.stderr[-600:], 'the modules load under node', what='node')
    got = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq(got['shared'], ['function', True, 4], 'the shared file gives the pieces, and the word of the page as a frozen row of four languages', what='shared')
    c.eq(got['page'], [['page 2'], ['page 2'], ['Seite 2'], ['página 2']], 'the page of the PDF, in four languages', what='page')
    c.eq(got['plan'], [['page 1', 'plan du terrain'], ['plan du terrain'], ['page 2', 'encart']], 'the page, then the drawing; not numbered, the drawing alone; an inset says « encart »', what='plan')
    c.eq(got['none'], [[]] * 6, 'not numbered, page 0, a page that is not a whole number, no page, no sheet: nothing, never « page undefined »', what='none')
    c.eq(got['several'], [True, False, False, False, True, False, True], 'distinct pages of one document in the queue; the plan of a page is not another page; a document the queue does not show: what the caller asks', what='several')
    name = 'Approche à vue inventée'
    c.eq(got['title'], [f'{name} · page 1', f'{name} · page 2', f'{name} · page 1 · plan du terrain', name, name, name],
         'two sheets of one document never carry the same name; one sheet alone says no number; the `part` of a card is no longer read (AeroDB refuses it in the queue)', what='titles')
    c.eq(got['twins'], [False, False, False], 'Cartes has no words of its own for the page or the drawing', what='twins')


@case('K2384', 'Cartes: the two pages of one VAC carry two titles in the list and on the open chart (« Approche à vue inventée · page 1 », « … · page 2 », and the plan printed on page 2 « … · page 2 · plan du terrain »), a VAC of one page says no number — the rule of the sheet names on the screen, in four languages',
      'K', tags=('data', 'planches'), langs4=True, designs=('standard',), screens=False, night=False,
      rule='the ergonomist, 23 Dec 2026: two things with the same name, no; the page is the page of the PDF')
def k2384(c):
    page = {'fr': 'page', 'en': 'page', 'de': 'Seite', 'es': 'página'}[c.lang]
    two = card('vac', 'LFXC', 'VAC', 'pending', 'grid', name='Approche à vue inventée', controlled=True, residualPt=1.3)
    second = {**two, 'page': 2}
    one = card('vacb', 'LFXD', 'VAC', 'pending', 'grid', name='Vue du terrain', controlled=True, residualPt=.8)
    plan = {**second, 'method': 'runway', 'drawing': 'plan', 'box': PLAN_BOX}
    _open(c, cards=[two, second, plan, one])
    c.eq(c.js(_LIST)['rows'], [f'Approche à vue inventée · {page} 1', f'Approche à vue inventée · {page} 2', f'Approche à vue inventée · {page} 2 · {PLAN_WORD[c.lang]}', 'Vue du terrain'],
         'the two pages of one document say their page, the plan of page 2 says its page then its drawing, the document of one page says nothing more')
    c.eq(len(set(c.js(_LIST)['rows'])), 4, 'no two lines carry the same name')
    c.js("document.querySelector('[data-planches] [data-groups]').scrollIntoView({ block: 'center' })")  # on a phone the list may start under the fold
    c.shot(f'K2384_queue_390_{c.lang}.png')  # the capture the ergonomist looks at: the names of two sheets of one document, at 390
    c.page.locator('[data-planches] [data-groups] [data-key]').nth(1).click()
    c.until("!!document.querySelector('[data-planches] [data-head] h2')", timeout=15000, what='the open chart has its title')
    c.eq(c.text('[data-planches] [data-head] h2'), f'LFXC · Approche à vue inventée · {page} 2', 'the open chart carries the same name as its line')
    c.check_errors()


@case('K3793', 'A visual chart (VAC, VACH) with no title of its own carries the SAME name on the Map and in Maintenance › Cartes, from one table of words: « Carte à vue » when its page says nothing, « Approche à vue » or '
      '« Atterrissage à vue » when the page says it (`sight`), four languages', 'K', tags=('data', 'planches', 'maps'), static=True,
      rule='SOG-1043, the ergonomist, 2 Jan 2027: ONE rule read at the same place by the two screens, not two lists')
def k3793(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = r"""
const base = process.argv[1], at = f => new URL(f, base).href;
const [S, M, X, P, D] = await Promise.all(['modules/maps/state.js', 'modules/maps/chart_overlay.js', 'modules/maps/texts.js', 'modules/data/planches_model.js', 'modules/data/planches_texts.js']
  .map(f => import(at(f))));
const cases = ['VAC', 'VACH'].flatMap(kind => ['', 'approach', 'landing', 'constructor'].map(sight => [kind, sight]));
const out = { maintenance: [], map: [], filter: [], kept: [], one: ['VAC', 'VACH'].map(k => D.TXP.kinds[k] === X.TX.flChartKind[k]) };
for (let i = 0; i < 4; i++) {
  const t = (row, v) => v ? row[i].replace('{n}', v.n) : row[i];
  S.setS({ ctx: { t } });
  out.maintenance.push(cases.map(([kind, sight]) => P.titleOf({ kind, sight, page: 1 }, t, D.TXP)));
  out.map.push(cases.map(([kind, sight]) => M.sheetTitle(t(X.TX.flChartKind[kind]), { page: 1, sheets: 1, name: '', drawing: '', file: '', kind, sight }, true, kind)));
  out.filter.push(t(D.TXP.types.vac));
  out.kept.push(['VAC', 'VACH'].map(k => t(D.TXP.kinds[k])));
}
console.log(JSON.stringify(out));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script, c.root.as_uri() + '/'], capture_output=True, text=True, encoding='utf-8', timeout=60, cwd=str(c.root))
    c.ok(r.returncode == 0, r.stderr[-600:], 'the modules of the two screens load under node', what='node')
    got = json.loads(r.stdout.strip().splitlines()[-1])
    # for each language: nothing said, « approche à vue », « atterrissage à vue » — the VAC then the VACH
    words = [(('Carte à vue (VAC)', 'Approche à vue (VAC)', 'Atterrissage à vue (VAC)'), ('Carte à vue hélicoptères (VACH)', 'Approche à vue hélicoptères (VACH)', 'Atterrissage à vue hélicoptères (VACH)')),
             (('Visual chart (VAC)', 'Visual approach (VAC)', 'Visual landing (VAC)'), ('Helicopter visual chart (VACH)', 'Helicopter visual approach (VACH)', 'Helicopter visual landing (VACH)')),
             (('Sichtflugkarte (VAC)', 'Sichtanflug (VAC)', 'Sichtlandung (VAC)'), ('Sichtflugkarte Hubschrauber (VACH)', 'Sichtanflug Hubschrauber (VACH)', 'Sichtlandung Hubschrauber (VACH)')),
             (('Carta visual (VAC)', 'Aproximación visual (VAC)', 'Aterrizaje visual (VAC)'), ('Carta visual helicópteros (VACH)', 'Aproximación visual helicópteros (VACH)', 'Aterrizaje visual helicópteros (VACH)'))]
    LANGS = ["fr", "en", "de", "es"]
    for i, (vac, vach) in enumerate(words):
        want = [x for nothing, approach, landing in (vac, vach) for x in (nothing, approach, landing, nothing)]
        c.eq(got['maintenance'][i], want, f'{LANGS[i]}: Maintenance: the words of what the page says, the default for nothing or an unknown value', what=f'maintenance {i}')
        c.eq(got['map'][i], want, f'{LANGS[i]}: the Map writes the same names', what=f'map {i}')
        c.eq(got['kept'][i], [vac[0], vach[0]], f'{LANGS[i]}: a chart kept and not read yet has the default name', what=f'kept {i}')
    c.eq(got['filter'], ['Cartes à vue', 'Visual charts', 'Sichtflugkarten', 'Cartas visuales'], 'the type filter says the same words', what='filter')
    c.eq(got['one'], [True, True], 'one table: the two screens read the very same rows', what='one')


@case('K2392', 'Cartes at 390, filter « Cartes à vue »: in one list the visual charts with no title of their own — « Carte à vue (VAC) », « Carte à vue hélicoptères (VACH) », « Approche à vue (VAC) », « Atterrissage à vue (VAC) » '
      'and « Atterrissage à vue hélicoptères (VACH) », the longest — each with its link « Caler à la main »; a title that does not fit goes on two lines, never « … »',
      'K', tags=('data', 'planches'), designs=('standard',), screens=False, night=False,
      rule='SOG-1043, the ergonomist, 2 Jan 2027: the new names seen on the screen before v3, the longest one included')
def k2392(c):
    rows = [('vac', 'LFXC', 'VAC', {}), ('vacb', 'LFXC', 'VACH', {}), ('rnav', 'LFXD', 'VAC', {'sight': 'approach'}), ('ils', 'LFXD', 'VAC', {'sight': 'landing'}),
            ('sid', 'LFXD', 'VACH', {'sight': 'landing'})]
    _open(c, cards=[card(sha, icao, kind, 'uncalibrated', cause='few-graduations', **more) for sha, icao, kind, more in rows])
    c.tap('[data-planches] [data-chip=uncalibrated]')
    c.page.locator('[data-planches] [data-type]').select_option('vac')
    c.until("document.querySelectorAll('[data-planches] [data-groups] [data-key]').length === 5", what='the five visual charts under the filter')
    c.settle()
    c.eq(c.js("() => document.querySelector('[data-planches] [data-type]').selectedOptions[0].textContent"), 'Cartes à vue', 'the filter says the same words')
    c.eq(sorted(c.js(_LIST)['rows']), sorted(['Carte à vue (VAC)', 'Carte à vue hélicoptères (VACH)', 'Approche à vue (VAC)', 'Atterrissage à vue (VAC)',
                                              'Atterrissage à vue hélicoptères (VACH)']), 'one name per chart: what its page says, « Carte à vue » when it says nothing')
    c.page.locator('[data-planches] [data-groups]').scroll_into_view_if_needed()
    c.shot(f'K2392_noms_390_{c.lang}.png')  # the capture the ergonomist looks at
    # the title whole: on two lines at most, never « … »; the dot on its first line; the line under it unmoved (the cause and the link on one foot); no horizontal scroll
    measure = """() => { const lines = e => { const g = document.createRange(); g.selectNodeContents(e); return new Set([...g.getClientRects()].map(r => Math.round(r.top))).size; };
      const rows = [...document.querySelectorAll('[data-planches] [data-groups] .pl-rowwrap')];
      return { over: document.documentElement.scrollWidth - window.innerWidth,
        cut: rows.map(w => w.querySelector('.pl-t')).filter(e => e.scrollWidth > e.clientWidth + 1 || getComputedStyle(e).textOverflow === 'ellipsis').map(e => e.textContent),
        lines: rows.map(w => lines(w.querySelector('.pl-t'))),
        dots: rows.every(w => { const d = w.querySelector('.pl-dot').getBoundingClientRect(), g = document.createRange(); g.selectNodeContents(w.querySelector('.pl-t'));
          const l = g.getClientRects()[0], m = (d.top + d.bottom) / 2; return m >= l.top && m <= l.bottom; }),
        foot: rows.map(w => { const g = document.createRange(); g.selectNodeContents(w.querySelector('.pl-handlink'));
          return Math.round(Math.abs(g.getBoundingClientRect().bottom - w.querySelector('.pl-w').getBoundingClientRect().bottom)); }),
        links: rows.map(w => w.querySelector('.pl-handlink')).filter(a => { const b = a.getBoundingClientRect(); return a.textContent.trim() === 'Caler à la main' && b.width > 0 && b.left >= 0 && b.right <= window.innerWidth; }).length }; }"""
    got = c.js(measure)
    c.eq((got['over'] <= 0, got['cut'], got['links'], got['dots']), (True, [], 5, True), 'no horizontal scroll, no title cut, five links on the screen, the dots on the first line', what='fit')
    c.ok(max(got['lines']) <= 2 and min(got['lines']) == 1, got, 'two lines at most, and a name that fits stays on one', what='lines')
    c.ok(max(got['foot']) <= 4, got, 'the cause and the link stay on the same foot', what='foot')
    # the longest name the suite can make for a heliport sheet, with its page and its inset: still two lines (the layout alone is measured here)
    c.js("() => { [...document.querySelectorAll('[data-planches] [data-groups] .pl-rowwrap .pl-t')].at(-1).textContent = 'Atterrissage à vue hélicoptères (VACH) · page 12 · encart'; }")
    got = c.js(measure)
    c.ok(max(got['lines']) <= 2 and not got['cut'], got, 'with its page and « encart » the longest name still fits in two lines', what='longest')
    c.check_errors()


def _k3848_cards():
    """Invented pages of one invented airfield: one per branch of the fold (SOG-1051)."""
    def page(n, status, kind='VAC', **more):
        c = card('vac', 'LFXC', kind, status, **more)
        c['page'] = n
        return c
    return {'namedNoGrid': page(1, 'nogrid', sight='landing', sightRead=True), 'text': page(2, 'uncalibrated', sightRead=True),
            'unread': page(3, 'uncalibrated'), 'named': page(4, 'uncalibrated', sight='approach', sightRead=True),
            'caused': page(5, 'uncalibrated', sightRead=True, cause='few-graduations'), 'sid': page(6, 'uncalibrated', 'SID', sightRead=True),
            'bare': page(7, 'nogrid'), 'traced': page(8, 'uncalibrated', 'VACH', sightRead=True, tracksFound=True)}


@case('K3848', 'Cartes: a VAC or VACH page that the reader of today has read and where it found no chart title leaves the counts for the fold, never said « sans grille »; a chart '
      'that the base names is counted under « Non calées », with or without a grid; a page not read yet stays as it is', 'K', tags=('data', 'planches'), static=True,
      rule='SOG-1051, the ergonomist, 2 Jan 2027: never sorted by page number; no reading, no removal from the count')
def k3848(c):
    import json
    import shutil
    import subprocess
    node = shutil.which('node')
    if not node:
        c.skip('node is not here')
    script = r"""
const [base, cards] = [process.argv[1], JSON.parse(process.argv[2])], at = f => new URL(f, base).href;
const [P, D] = await Promise.all(['modules/data/planches_model.js', 'modules/data/planches_texts.js'].map(f => import(at(f))));
const t = row => row[0], all = Object.values(cards), name = x => Object.keys(cards).find(k => cards[k] === x);
const of = chip => P.groups(all, { chip }).map(g => ({ lines: g.cards.map(name), fold: g.noGrid.map(name) }))[0] || { lines: [], fold: [] };
console.log(JSON.stringify({ counts: P.counts(all), pending: of('pending'), uncalibrated: of('uncalibrated'), traces: of('tracks-todo'),
  words: Object.fromEntries(Object.entries(cards).map(([k, x]) => [k, P.wordOf(x, t, D.TXP)])),
  says: Object.fromEntries(Object.entries(cards).map(([k, x]) => [k, P.factOf(x, t, D.TXP, 'fr').text])) }));
"""
    r = subprocess.run([node, '--input-type=module', '-e', script, c.root.as_uri() + '/', json.dumps(_k3848_cards())], capture_output=True, text=True, encoding='utf-8', timeout=60,
                       cwd=str(c.root))
    c.ok(r.returncode == 0, r.stderr[-600:], 'the model loads under node', what='node')
    got = json.loads(r.stdout.strip().splitlines()[-1])
    c.eq(got['uncalibrated'], {'lines': ['namedNoGrid', 'unread', 'named', 'caused', 'sid'], 'fold': []}, '« Non calées »: the named chart without a grid is a line of it', what='lines')
    c.eq(got['pending'], {'lines': [], 'fold': ['text', 'bare', 'traced']}, 'the untitled pages and the page without a grid are folded', what='fold')
    c.eq((got['counts']['pending'], got['counts']['uncalibrated']), (0, 5), 'the count says the lines, nothing of the fold', what='counts')
    c.eq(got['traces']['lines'], ['traced'], 'under « À juger » a page with tracks is a line, not a fold', what='traces')
    c.eq(got['says']['text'], 'Titre de carte non reconnu\u202f: à caler à la main si c’est un plan.', 'the untitled page says what was read', what='text')
    c.eq(got['says']['namedNoGrid'], 'Sans grille.', 'a named chart without a grid: no « si c’est un plan »', what='named')
    c.eq((got['words']['namedNoGrid'], got['words']['text'], got['words']['unread']), ('sans grille', '', 'pas lue'), 'the short words of the lines', what='words')


@case('K3845', 'Cartes at 390: a landing chart without a grid is a counted line of « Non calées » with « Caler à la main »; two untitled pages are folded, outside the count, and the '
      'fold says only what was read', 'K', tags=('data', 'planches'), designs=('standard',), screens=False, night=False,
      rule='SOG-1051, the ergonomist, 2 Jan 2027: capture shown to them before the title of the fold is fixed')
def k3845(c):
    if c.width > 760 or c.lang != 'fr':
        return
    chart = card('vac', 'LFXC', 'VAC', 'nogrid', sight='landing', sightRead=True)
    texts = [card('vac', 'LFXC', 'VAC', 'uncalibrated', sightRead=True) for _ in (2, 3)]      # pages 2 and 3 of the SAME file as the chart
    for n, x in zip((2, 3), texts):
        x['page'] = n
    doc = base64.b64encode(_pdf_pages(4, 'LFXC INVENTE')).decode()
    _open(c, cards=[chart] + texts, pdf=doc)
    got = c.js(_LIST)
    c.eq(got['chips'][:2], ['pending:0', 'uncalibrated:1*'], 'the chart is the one counted; the screen opens on it', what='chips')
    c.eq(got['rows'], ['Atterrissage à vue (VAC) · page 1'], 'one line, its name', what='row')
    c.ok(got['words'][0].startswith('sans grille'), got['words'], 'its cause in the word already used', what='word')
    c.eq(c.count('[data-planches] [data-groups] [data-hand]'), 1, '« Caler à la main » is on the line')
    _shot(c, 'K3845_non_calees')
    c.tap('[data-planches] [data-chip=pending]')
    c.eq(c.js(_LIST)['folds'], ['2 pages sans titre de carte'], 'the fold says only what was read', what='fold')
    c.tap('[data-planches] [data-nogrid]')
    _shot(c, 'K3845_pli')
    c.tap(f'[data-planches] [data-key="{SHA["vac"]}:2:LFXC"]')
    _plate_shown(c)
    c.until("/Titre de carte non reconnu/.test(document.querySelector('[data-planches]').textContent)", timeout=20000, what='the opened page says its title is not recognised')
    c.ok('Sans grille' not in c.text('[data-planches] .pl-detail'), c.text('[data-planches] .pl-detail')[:300], 'never « Sans grille » for a page that nobody read so', what='never')
    c.settle()
    _shot(c, 'K3845_page')
    c.eq(c.count('[data-planches] [data-gesture=byHand]:not([disabled])'), 1, '« Caler à la main » stays offered on a folded page')
    bare = card('vac', 'LFXC', 'VAC', 'nogrid')
    bare['page'] = 4
    _open(c, cards=[chart, bare] + texts, pdf=doc, launcher=False)
    c.tap('[data-planches] [data-chip=pending]')
    c.eq(c.js(_LIST)['folds'], ['1 page sans grille · 2 sans titre de carte'], 'two numbers when both are in the fold', what='mixed')
    _shot(c, 'K3845_pli_deux_nombres')
    c.check_errors()
