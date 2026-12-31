"""The verbs of the per-page chart file of the Map (lot 2, `tools/aero_charts.py`, SPEC § 5 septies): the launcher is the only place that builds or reads `data/local/charts/pages.json`.

  · `base/charts-build` {} — a WORK verb (neither READ_ONLY nor PARALLEL: it writes `data/local/charts/` and replaces the last job that wrote). Refused with `reason: 'merge-pending'` while a merge waits in data/ (nothing
    writes there before it is settled). It stops between two sources at the request of the page (`job.cancelled`). Result: { ok, built, entries, stale, genres, georef, refused, failed, previous } (`failed`: the charts that a reader tried and could not read, an integer) or { ok: False, reason } or
    { ok: False, cancelled: True, kept, failed } (a stop between two PDFs keeps what was read in the file of local sources: the next pass reads only the others). Its steps name the phase only
    (« copie du paquet eAIP », « lecture des cartes », « lecture des cartes VAC »): the count is on the progress line (done, total, unit `charts` or `aerodromes`); each step carries its CODE (`step_code`, closed list `jobs_view.STEP`: package, pages, eaip, vac, procedures) beside the text, the screen says it in its language. The native calage of the originals is read through `pdf_guard` (`tools/aero_chart_native.py`: a hashed, owned copy, one bounded child per PDF; without the PDF libraries the build goes on
    without it and counts `native-unavailable`). The charts the readers of the eAIP put in data/local/ are a source (`tools/aero_chart_local.py`, zero network), a VAC calibrated by the author's `vac_auto` in a
    bounded child (`tools/pdf_vac_child.py`; without the `vectors` libraries: `auto-unavailable`, the VAC listed without calage). Before that, the charts of the SIA eAIP package left in a folder the
    launcher knows (ctx['downloads'], never a path from the page) are copied into those folders (`eaip_fr_package.take_charts`: the AD 2 charts and the VAC of the atlas, zero network, nothing copied
    twice; a package that cannot be read is said in the journal and the build goes on). « Construire » the procedures (proc/build) ends with this verb.
  · `base/charts` { action: 'status' } or { action: 'page', icao } — READ ONLY and PARALLEL (it writes nothing, creates nothing, one analysis at a time inside the module): `status` gives the counts, the inputs and
    `outdated`; `page` gives the entries of ONE aerodrome (at most 500), re-validated on every read. Without the file the answer is `present: false`, never an error.

No path, no URL and no corner in any answer. Standard library only."""
import os
import re
import subprocess
import sys

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

ICAO = re.compile(r'^[A-Z0-9]{4,5}$')
SHA = re.compile(r'^[0-9a-f]{64}$')


def check_build(a):
    """Argument check (→ 400 if None): none, or { kept: true } (SOG-0903 lot 2: the build queued after a chart was kept, which reads no chart of a package), with `again: true` (read the charts opened again, their
    failures forgotten) or `again: <sha256>` (read THIS chart again, wherever it was opened from): the gestures of the page « Planches » and of its « Réessayer » (the ergonomist, 19 Dec 2026). `auto: true` (the sheet of an aerodrome opened, 20 Dec 2026) only WITH `again: <sha256>`: the read of THIS chart lowered behind every gesture
    (tools/regen_fast.py) and failures not forgotten; the key is never `false`, never alone, never beside `again: true`."""
    if a == {} or a is None:
        return {}
    if not isinstance(a, dict) or a.get('kept') is not True or set(a) - {'kept', 'again', 'auto'}:
        return None
    if 'again' not in a:
        return None if 'auto' in a else {'kept': True}
    again = a['again']
    sha = isinstance(again, str) and re.fullmatch(r'[0-9a-f]{64}', again) is not None
    if 'auto' in a:
        return {'kept': True, 'again': again, 'auto': True} if a['auto'] is True and sha else None
    return {'kept': True, 'again': again} if again is True or sha else None


def check_read(a):
    """{ action: 'status' }, { action: 'local' }, { action: 'published' }, { action: 'review' }, { action: 'queue' }, { action: 'delivery' }, { action: 'page', icao }, { action: 'circuits', icao }, { action: 'traces', icao } or { action: 'circuit-text', icao } (SOG-0917) and nothing else."""
    if not isinstance(a, dict):
        return None
    if a.get('action') in ('status', 'local', 'published', 'review', 'queue', 'delivery', 'package') and set(a) == {'action'}:
        return {'action': a['action']}
    if a.get('action') == 'candidates' and set(a) == {'action', 'sha256', 'page'} and isinstance(a['sha256'], str) and SHA.fullmatch(a['sha256']) and type(a['page']) is int and 1 <= a['page'] <= 2000:
        return {'action': 'candidates', 'sha256': a['sha256'], 'page': a['page']}
    icao = a.get('icao')
    if a.get('action') in ('page', 'circuits', 'traces', 'circuit-text') and set(a) == {'action', 'icao'} and isinstance(icao, str) and ICAO.fullmatch(icao):
        return {'action': a['action'], 'icao': icao}
    return None


# The KINDS of chart the build reads, a closed list in the order they are read (SOG-0903 lot 4): the rank of a kind and the number of kinds are published with every step, read from this list and never
# written anywhere else (the departures and arrivals will join it: « 2 of 3 » becomes « 2 of 5 » by itself). A kind with nothing to read is skipped and the following ones keep their rank.
READ_KINDS = ('eaip', 'vac', 'procedures')
READ_LABELS = {'eaip': 'lecture des cartes', 'vac': 'lecture des cartes VAC', 'procedures': 'lecture des cartes'}


def _reading(job, kind, k):
    """The `progress` of a reading of `kind`, the `k` charts already read counted: the count only goes up, no current item is ever given (several charts are read at once)."""
    def progress(done, total):
        job.step(READ_LABELS[kind], done + k, total + k, 'charts', rank=READ_KINDS.index(kind) + 1, ranks=len(READ_KINDS), code=kind)
    return progress


def _shield(job):
    """The shield of the job (tools/regen_jobs.py `shielded`) as the builder asks for it: a place already asked for by a gesture is `Cancelled` of the builder (SOG-0929 lot 4: the writes of the end of the pass are not cut,
    and nothing is written when the place is already taken back)."""
    import contextlib
    import aero_charts
    import regen_jobs

    @contextlib.contextmanager
    def shield():
        with contextlib.ExitStack() as stack:
            try:
                stack.enter_context(regen_jobs.shielded(job))
            except regen_jobs.Cancelled:
                raise aero_charts.Cancelled() from None
            yield
    return shield


def _read_failed(job, e):
    """A reading that broke is SAID: the class and a short message, without any path, in the journal of the job and in the window of the launcher ONLY; the answer carries a closed cause (CAUSES)."""
    import regen_jobs
    words = ((e.strerror or '') if isinstance(e, OSError) else str(e)).split()      # never str(OSError): it quotes the file
    cut = next((i for i, w in enumerate(words) if '/' in w or '\\' in w), len(words))      # from a path on, nothing: a name with spaces leaves pieces
    text = ' '.join(words[:cut] + ['…'] * (cut < len(words)))[:160]
    said = regen_jobs.clean_error(f'lecture des cartes : échec ({type(e).__name__} : {text})')
    job.log(said)
    print(said, file=sys.stderr, flush=True)
    cause = 'reader-not-started' if isinstance(e, subprocess.SubprocessError) else 'disk' if isinstance(e, OSError) else 'internal'
    return {'ok': False, 'reason': 'read-failed', 'cause': cause}


def build(job, args, ctx):
    """`base/charts-build`: derive, retain, validate, replace. Never an exception towards the launcher."""
    import aero_charts
    import regen_jobs
    if regen_jobs.merge_pending(ctx):
        return {'ok': False, 'reason': 'merge-pending'}
    import aero_chart_local
    import aero_chart_native

    done_before = {'charts': 0, 'vacs': 0, 'iacs': 0}      # the charts read by an earlier pass (a resume after a stop): counted, so that the page says the whole (« 6 cartes sur 10 »)

    def already(phase, n):
        done_before[phase] = n

    def reader(originals, cancelled, save=None):
        k = done_before['charts']
        got = aero_chart_native.read(ctx['data'], originals, cancelled, progress=_reading(job, 'eaip', k), checkpoint=save)
        import chart_keep
        chart_keep.note(ctx['data'], originals, got, lambda witness: aero_chart_native.read(ctx['data'], witness, cancelled))
        return got

    def auto(originals, cancelled, save=None):
        k = done_before['vacs']
        return aero_chart_local.auto_read(ctx['data'], originals, cancelled, progress=_reading(job, 'vac', k), checkpoint=save)

    def iac(todo, cancelled, save=None):
        k = done_before['iacs']
        return aero_chart_local.iac_read(ctx['data'], todo, cancelled, progress=_reading(job, 'procedures', k), checkpoint=save)
    if args.get('kept'):      # the charts opened in the Map: read and ADDED to the chart file, nothing else derived again (tools/chart_keep.py)
        import chart_keep
        try:
            r = chart_keep.add(ctx['data'], reader, auto, cancelled=job.cancelled, iac=iac, again=args.get('again'), **({'forgive': False} if args.get('auto') else {}))
            if r.get('ok') and r.get('added'):      # ONE reading, two doors (the ergonomist, 19 Dec 2026): what the full build derives after the chart file, the reviewed traces of the author's batch, is derived here too, for the pages just added
                r['traces'] = _traces(job, ctx)
            if r.get('cause') == 'no-library':
                import pdf_guard
                job.log(f'lecture de PDF impossible sur ce poste : une bibliothèque manque ou ne convient pas. {pdf_guard.HOW_TO}')
            return r
        except Exception as e:  # noqa: BLE001
            return _read_failed(job, e)
    _take_package(job, ctx)
    import eaip_fr_package
    crowded = eaip_fr_package.crowded()      # SOG-0895: a folder of the launcher cut at the bound is said in the result (the screen writes the sentence)
    if job.cancelled():
        return {'ok': False, 'cancelled': True}
    job.step('chart pages', 0, 1, 'steps', code='pages')
    try:
        result = aero_charts.build(ctx['data'], cancelled=job.cancelled, reader=reader, auto=auto, already=already, iac=iac, shield=_shield(job), checkpoint=True)
    except Exception as e:  # noqa: BLE001  (a source, a PDF library or a disk failure is a closed reason, not a traceback)
        return _read_failed(job, e)
    job.step('chart pages', 1, 1, 'steps', code='pages')
    if isinstance(result, dict) and result.get('ok'):
        result['traces'] = _traces(job, ctx)
    return {**result, 'crowded': crowded} if crowded and isinstance(result, dict) else result


def _traces(job, ctx):
    """The reviewed traces of the author's batch, in their side file (tools/aero_traces.py): { ok, present, aerodromes, traces } and never an exception; a failure is said in the journal and does not fail the build."""
    import aero_traces
    try:
        r = aero_traces.build(ctx['data'], cancelled=job.cancelled)
    except Exception:  # noqa: BLE001
        job.log('traces relus : fichier non écrit (échec)')
        return {'ok': False, 'reason': 'failed'}
    if not r.get('ok') and not r.get('cancelled'):
        job.log(f"traces relus : fichier non écrit ({str(r.get('reason'))[:40]})")
    hands = r.get('hands') or {}
    for icao in sorted(hands)[:20]:      # the finding of the journal: once per aerodrome and per reading, bounded
        job.log(f"main du fichier d'extraction ≠ tracé relu : {icao}, piste {', '.join(hands[icao])}")
    if len(hands) > 20:
        job.log(f"main du fichier d'extraction ≠ tracé relu : {len(hands) - 20} autre(s) terrain(s)")
    return {**{k: r[k] for k in ('ok', 'present', 'aerodromes', 'traces', 'reason') if k in r}, **({'handFindings': len(hands)} if hands else {})}


def _take_package(job, ctx):
    """The charts of the eAIP package of the cycle in force left in the launcher's folders, copied into data/local/ (eaip_fr_package.take_charts); said in one line, never an exception."""
    import datetime
    import aero_chart_local
    import eaip_fr_package
    eaip_fr_package.forget_cut()
    dirs = list((ctx.get('downloads') or (lambda: []))())
    if not dirs:
        return None
    try:
        r = eaip_fr_package.take_charts(ctx['data'], dirs, aero_chart_local.in_force(datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')), cancelled=job.cancelled,
                                        progress=lambda done, total: job.step('copie du paquet eAIP', done, total, 'aerodromes', code='package'))
    except (OSError, ValueError) as e:
        job.log(f'paquet eAIP : cartes non reprises ({str(e)[:60] if isinstance(e, ValueError) else type(e).__name__})')
        return None
    if r:
        job.log(f"paquet eAIP du cycle {r['cycle']} : {r['copied']} carte(s) copiée(s), {r['unchanged']} déjà là" + (' ; arrêté' if r['stopped'] else ''))
    return r


def read(job, args, ctx):
    """`base/charts`: the state of the file, the state of the charts of this workstation (`local`: read or not, without reading a PDF), the pages of one aerodrome, the circuit rows that the author's tool read on its VAC (`circuits`), the reviewed traces of an aerodrome with their state (`traces`: ok | none | stale, SOG-0889 (a), tools/aero_traces.py), the three counts of the line « Tracés relus » of Données (`review`: reviewed, stale, notYet, SOG-0889 (b)), or the published list of the eAIP read from the cache of the cycle (`published`)."""
    import aero_charts
    try:
        if args['action'] == 'status':
            return aero_charts.status(ctx['data'], cancelled=job.cancelled)
        if args['action'] in ('local', 'circuits', 'published'):
            import datetime
            import aero_chart_local
            today = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
            if args['action'] == 'published':
                return aero_chart_local.published(ctx['data'], today)
            if args['action'] == 'local':
                import chart_keep
                got = chart_keep.state(ctx['data'], today)
                running = ctx['running']() if callable(ctx.get('running')) else None      # the launcher's own question « which work holds the place? » (tools/regen_jobs.py): a reading of the charts is under way
                got['reading'] = bool(isinstance(running, dict) and (running.get('set'), running.get('verb')) == ('base', 'charts-build'))
                failed = ctx['failed_reading']() if callable(ctx.get('failed_reading')) else None      # the launcher's relaunch-less failure: the background reading that broke down and that nothing has read again since (tools/regen_jobs.py _note_reread)
                if failed and not got['reading']:
                    got['failed'] = failed
                return got
            return aero_chart_local.circuits(ctx['data'], args['icao'], today)
        if args['action'] == 'circuit-text':      # SOG-0917: the facts of the traffic circuit written in the AD 4 sheet of Bosnia and Herzegovina (zones/ba/, revalidated, read only)
            import bhansa_facts
            return bhansa_facts.read(ctx['data'], args['icao'])
        if args['action'] == 'traces':
            import aero_traces
            return aero_traces.read(ctx['data'], args['icao'], cancelled=job.cancelled)
        if args['action'] == 'candidates':      # the tracks found by the reader and reviewed by nobody, of ONE page, for the page « Planches » only (tools/aero_traces.py: read only, no PDF opened)
            import aero_traces
            return aero_traces.candidates(ctx['data'], args['sha256'], args['page'], cancelled=job.cancelled)
        if args['action'] == 'package':      # the line « SIA eAIP package » of Data: found / cycle / past / taken (tools/eaip_fr_package.py state: read only, a zip is only listed, no path, no name, nothing copied)
            import datetime
            import aero_chart_local
            import eaip_fr_package
            eaip_fr_package.forget_cut()
            return {'ok': True, **eaip_fr_package.state(ctx['data'], list((ctx.get('downloads') or (lambda: []))()), aero_chart_local.in_force(datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')))}
        if args['action'] == 'queue':      # SOG-0903 lot 2 (lot A): the cards of the page « Planches » (tools/charts_queue.py: read only, closed fields, bounded, no path, no PDF opened)
            import charts_queue
            return charts_queue.queue(ctx['data'], cancelled=job.cancelled)
        if args['action'] == 'delivery':      # SOG-0903 lot 2 (lot B2): what the next export of the owner's verdicts holds, in three counts and one list (tools/charts_delivery.py: read only, no path)
            import charts_delivery
            return charts_delivery.delivery(ctx['data'])
        if args['action'] == 'review':      # SOG-0889 (b): the counts of the line « Tracés relus » of Données (read only, no path, no trace)
            import aero_traces
            return aero_traces.review_state(ctx['data'], cancelled=job.cancelled)
        import charts_verdict      # the owner's verdicts on the pages (a manual calage replaces the page's, a page judged bad or not a map is left out): tools/charts_verdict.py
        return charts_verdict.overlay_pages(aero_charts.pages(ctx['data'], args['icao'], cancelled=job.cancelled), ctx['data'])
    except Exception:  # noqa: BLE001
        return {'ok': False, 'reason': 'unreadable'}


def check_verdict(a):
    """Argument check of `base/charts-verdict` (tools/charts_verdict.py): { action: 'set', sha256, page, icao, print, verdict, georef? } or { action: 'undo', token } or { action: 'withdraw' | 'withdraw-undo', sha256, page, icao } or { action: 'deliver' }."""
    import charts_verdict
    return charts_verdict.check(a)


def verdict(job, args, ctx):
    """`base/charts-verdict`: write (or undo) the owner's verdict on one page; a WORK verb (it writes beside the chart file and waits for a build that holds the place). Never an exception, never a path."""
    try:
        import charts_verdict
        return charts_verdict.run(job, args, ctx)
    except Exception:  # noqa: BLE001
        return {'ok': False, 'reason': 'unwritable'}


VERBS = {('base', 'charts-build'): (build, check_build), ('base', 'charts'): (read, check_read), ('base', 'charts-verdict'): (verdict, check_verdict)}
