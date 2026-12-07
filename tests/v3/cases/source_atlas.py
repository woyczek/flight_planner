"""K880-K888 and K790: invented originals, precise visual/data links and local refusals."""
import copy
import base64
import hashlib
import http.client
import json
from pathlib import Path
import sys
import tempfile
import threading
from unittest.mock import patch
from lib import ROOT, case


def module():
    """Load the local inventory tool without a launcher or PDF dependency."""
    path = str(ROOT / 'tools')
    if path not in sys.path:
        sys.path.insert(0, path)
    import source_atlas
    return source_atlas


def metadata():
    """Provide a fictional State instead of any deposited country's metadata."""
    return ({'XZ': {'zone': 'xx', 'names': ['Pays modèle', 'Model State', 'Modellstaat', 'Estado modelo']}},
            {'xx': ['Pays modèle', 'Model State', 'Modellstaat', 'Estado modelo']}, {})


def fixture(folder, html=False):
    """Write invented raw bytes and one point-to-point derived numeric record."""
    root = Path(folder); name = 'XZ_ENR_3_2_en.' + ('html' if html else 'pdf')
    body = b'<script>window.injected=true</script><p>Invented source</p>' if html else b'%PDF-1.7\nInvented chart bytes, no deposited source\n'
    original = root / name; original.write_bytes(body); digest = hashlib.sha256(body).hexdigest()
    value = {'type': 'FeatureCollection', 'name': 'model_xx_enr', 'pdfSha256': digest, 'features': [
        {'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [[10.0, 45.0], [10.0, 45.1]]},
         'properties': {'sog': 'airway', 'route': 'Z880', 'lower': 3000, 'upper': 18000, 'page': 3, 'dir': 'F'}}]}
    (root / 'model.geojson').write_text(json.dumps(value), encoding='utf-8')
    (root / 'manifest.json').write_text(json.dumps({'files': [{'file': name, 'sha256': digest}]}), encoding='utf-8')
    return original, value, digest


def build(folder):
    """Build solely from the fictional root and mocked country-name registry."""
    tool = module()
    with patch.object(tool, 'countries', return_value=metadata()):
        return tool.Atlas({'model': folder}).build()


@case('K880', 'Source atlas: original hash, numeric facts and exact-page visual links', 'K', static=True, tags=('source-atlas',))
def k880(c):
    """Expect one country/original/result and an absolute PDF link to page three."""
    with tempfile.TemporaryDirectory() as folder:
        original, value, digest = fixture(folder); atlas = build(folder); public = atlas.public()
        c.eq((len(public['countries']), len(public['originals']), len(public['data'])), (1, 1, 1), what='inventory')
        got = atlas.enriched(public['data'][0]['id'], 'http://127.0.0.1:8800')
        c.eq(got['chartLinks']['items'][0]['sha256'], digest, what='same original')
        c.eq(got['features'][0]['properties']['chartUrl'], 'http://127.0.0.1:8800/original/' + digest + '#page=3', what='page link')
        props = got['features'][0]['properties']; props.pop('chartUrl')
        c.eq(props.pop('source'), {'sha256': digest, 'page': 3}, what='explicit raw-byte source and physical page')
        c.eq(got['features'], value['features'], what='numeric facts unchanged')
        c.eq(json.loads((Path(folder) / 'model.geojson').read_text()), value, what='source JSON untouched')
        c.eq(atlas.export(Path(folder) / 'export', 'http://127.0.0.1:8800'), 1, what='enriched copy retained')
        exported = json.loads(next((Path(folder) / 'export/linked-json').glob('*.json')).read_text())
        c.eq(exported['chartLinks']['items'][0]['url'], 'http://127.0.0.1:8800/original/' + digest, what='persistent visual reference')


@case('K881', 'Source atlas: duplicate names with different contents remain ambiguous', 'K', static=True, tags=('source-atlas',))
def k881(c):
    """Expect no name-based match across two editions, but exact hashes still resolve."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder); (root / 'one').mkdir(); (root / 'two').mkdir()
        one, _, digest = fixture(root / 'one'); fixture(root / 'two')
        other = root / 'two' / one.name; other.write_bytes(b'%PDF-1.7\nAnother invented edition\n')
        (root / 'two/manifest.json').unlink(); (root / 'two/model.geojson').unlink()
        atlas = build(root)
        c.eq(atlas.resolve(one.name, 'xx'), [], what='ambiguous edition')
        c.eq(atlas.resolve('', 'xx', digest), [digest], what='explicit hash')


@case('K882', 'Source atlas: changed originals and escaped derived files refuse', 'K', static=True, tags=('source-atlas',))
def k882(c):
    """Expect an altered original and a data path outside the root to be unreadable."""
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as outside:
        original, _, digest = fixture(folder); atlas = build(folder); original.write_bytes(b'changed source')
        refused = False
        try:
            atlas.file(digest)
        except ValueError:
            refused = True
        c.eq(refused, True, what='modified original refused')
        ident = next(iter(atlas.data)); escaped = Path(outside) / 'other.json'; escaped.write_text('{}')
        atlas.data[ident]['path'] = escaped; refused = False
        try:
            atlas.enriched(ident)
        except ValueError:
            refused = True
        c.eq(refused, True, what='escaped data refused')


@case('K883', 'Source atlas: public inventory has opaque URLs and no absolute local paths', 'K', static=True, tags=('source-atlas',))
def k883(c):
    """Expect relative registered URLs and no host path in public catalogue JSON."""
    with tempfile.TemporaryDirectory() as folder:
        fixture(folder); public = build(folder).public(); text = json.dumps(public)
        c.eq(folder in text, False, what='no absolute local path')
        c.eq(public['originals'][0]['url'].startswith('/original/'), True, what='opaque original')
        c.eq(public['data'][0]['url'].startswith('/data/'), True, what='opaque result')
        tool = module()
        for url in ('javascript:alert(1)', 'https://example.test/chart?token=private', 'https://user:password@example.test/chart', 'https://[broken', 'https://example.test/\nsecret'):
            c.eq(tool.https(url), None, what='unsafe or session URL omitted')
        c.eq(tool.https('https://example.test/chart.pdf'), 'https://example.test/chart.pdf', what='public publisher reference')


@case('K884', 'Source atlas: HTML originals are sandboxed and foreign origins refuse', 'K', static=True, tags=('source-atlas',))
def k884(c):
    """Expect sandbox/default-none CSP, foreign Host refusal and closed object routes."""
    tool = module()
    with tempfile.TemporaryDirectory() as folder:
        _, _, digest = fixture(folder, html=True); atlas = build(folder)
        server = tool.ThreadingHTTPServer(('127.0.0.1', 0), tool.handler(atlas))
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        try:
            client = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            client.request('GET', '/original/' + digest); response = client.getresponse(); response.read()
            c.eq((response.status, 'sandbox' in response.getheader('Content-Security-Policy'), "default-src 'none'" in response.getheader('Content-Security-Policy')), (200, True, True), what='source isolation')
            client.request('GET', '/catalogue.json', headers={'Host': 'example.test'}); response = client.getresponse(); response.read()
            c.eq(response.status, 403, what='foreign Host')
            client.request('GET', '/catalogue.json', headers={'Origin': 'https://example.test'}); response = client.getresponse(); response.read()
            c.eq(response.status, 403, what='foreign Origin')
            client.request('GET', '/original/../../outside'); response = client.getresponse(); response.read()
            c.eq(response.status, 404, what='closed route')
            client.close()
        finally:
            server.shutdown(); server.server_close(); worker.join(timeout=5)


@case('K885', 'Source atlas: multiple originals never invent a per-feature PDF page link', 'K', static=True, tags=('source-atlas',))
def k885(c):
    """Expect collection-level chartLinks with no guessed page-to-document assignment."""
    with tempfile.TemporaryDirectory() as folder:
        _, _, digest = fixture(folder); root = Path(folder)
        second = root / 'XZ_ENR_3_3_en.pdf'; second.write_bytes(b'%PDF-1.7\nInvented second original\n')
        atlas = build(root); ident = next(iter(atlas.data)); keys = list(atlas.originals)
        atlas.data[ident]['originals'] = keys
        got = atlas.enriched(ident)
        c.eq(len(got['chartLinks']['items']), 2, what='two collection originals')
        c.eq('chartUrl' in got['features'][0]['properties'], False, what='no false per-page association')


@case('K886', 'Source atlas: procedure JSON retains charts.base/items and gains direct visual links', 'K', static=True, tags=('source-atlas',))
def k886(c):
    """Expect existing publisher chart paths, a source chartUrl, and unchanged points."""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder); original = root / 'XZ_AD_2_XZAA_IAC.pdf'; original.write_bytes(b'%PDF-1.7\nInvented IAC\n')
        value = {'icao': 'XZAA', 'procedures': [{'source': {'file': original.name}, 'points': [{'id': 'ABCDE', 'lat': 45.0, 'lon': 10.0}]}],
                 'charts': {'base': 'https://example.test/aip/', 'items': [{'path': original.name, 'kind': 'IAC'}]}}
        (root / 'XZAA.json').write_text(json.dumps(value), encoding='utf-8'); atlas = build(root)
        got = atlas.enriched(next(iter(atlas.data)))
        c.eq(got['charts'], value['charts'], what='publisher chart contract retained')
        c.eq(got['procedures'][0]['points'], value['procedures'][0]['points'], what='numeric procedure intact')
        c.eq(got['procedures'][0]['source']['chartUrl'].startswith('/original/'), True, what='direct source link')


@case('K887', 'Source atlas: stored-only documents and malformed report counts are explicit', 'K', static=True, tags=('source-atlas',))
def k887(c):
    """Expect one original, zero derived documents, and no fabricated read-page evidence."""
    with tempfile.TemporaryDirectory() as folder:
        original, _, _ = fixture(folder); root = Path(folder); (root / 'model.geojson').unlink()
        (root / 'counts.json').write_text(json.dumps({'procedures': 100, 'features': 12, 'vac': [], 'source_build': 'not-an-object'}), encoding='utf-8')
        public = build(root).public()
        c.eq((len(public['originals']), len(public['data']), public['originals'][0]['pagesRead']), (1, 0, []), what='stored is not read')


@case('K888', 'Source atlas: bounded raster preview cache and page refusals', 'K', static=True, tags=('source-atlas',))
def k888(c):
    """Expect bounded PNG envelopes, invalid page refusal and one guarded render."""
    tool = module()
    png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jX1cAAAAASUVORK5CYII=')
    value = {'pages': 4, 'png': base64.b64encode(png).decode()}
    c.eq(tool.valid_preview(value, 3), True, what='bounded PNG')
    for bad in ({'pages': 4, 'png': 'not PNG'}, {'pages': True, 'png': value['png']}, {'pages': 4, 'png': 'x' * 2800001}, {'pages': 2, 'png': value['png']}):
        c.eq(tool.valid_preview(bad, 3), False, what='invalid child/cache envelope')
    with tempfile.TemporaryDirectory() as folder:
        _, _, digest = fixture(folder); atlas = build(folder); cache = Path(folder) / 'preview-cache'
        for number in (0, 2001, True):
            refused = False
            try:
                atlas.preview(digest, number, cache)
            except ValueError:
                refused = True
            c.eq(refused, True, what='invalid page')
        import pdf_guard
        with patch.object(pdf_guard, 'require'), patch.object(pdf_guard, '_run_child', return_value=value) as child:
            c.eq(atlas.preview(digest, 3, cache), value, what='guarded output')
            c.eq(atlas.preview(digest, 3, cache), value, what='bounded cache reuse')
            c.eq(child.call_count, 1, what='one child')
            c.eq(Path(child.call_args.kwargs['child']).name, 'pdf_preview_child.py', what='fixed child, not from data')


@case('K790', 'Source atlas: the tool works ALONE, started by hand on invented roots (SOG-0746 inclusion, 1 Dec 2026) — one process, the loopback only, a catalogue and a page that answer, a foreign Host refused, nothing written outside `--out`, the folders of the sources untouched, and nothing in the launcher starts it', 'K', static=True, tags=('source-atlas',))
def k790(c):
    """Expect: python tools/source_atlas.py --config --out starts by itself, serves 127.0.0.1 and stops when asked; no launcher route names it."""
    import os
    import subprocess
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        roots = Path(folder) / 'roots'; roots.mkdir()
        body_pdf = b'%PDF-1.7\nInvented chart bytes for a launch of the tool, no deposited source\n'; digest = hashlib.sha256(body_pdf).hexdigest()
        (roots / 'LI_ENR_3_2_en.pdf').write_bytes(body_pdf)      # a prefix that the registry of the States knows: the tool is started as it is, with no mock
        (roots / 'manifest.json').write_text(json.dumps({'files': [{'file': 'LI_ENR_3_2_en.pdf', 'sha256': digest}]}), encoding='utf-8')
        before = sorted(p.name for p in roots.iterdir())
        cfg = Path(folder) / 'atlas.json'; cfg.write_text(json.dumps({'roots': {'model': str(roots)}}), encoding='utf-8')
        out = Path(folder) / 'out'
        proc = subprocess.Popen([sys.executable, str(ROOT / 'tools' / 'source_atlas.py'), '--config', str(cfg), '--out', str(out), '--port', '0'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', cwd=folder)
        try:
            line = {}
            reader = threading.Thread(target=lambda: line.setdefault('v', proc.stdout.readline()), daemon=True); reader.start(); reader.join(30)
            started = json.loads(line.get('v') or '{}')
            c.ok('url' in started, str(started), 'the standalone process must report its address')
            port = int(started['url'].rsplit(':', 1)[1].strip('/'))
            client = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
            client.request('GET', '/catalogue.json'); response = client.getresponse(); body = json.loads(response.read())
            c.eq((started['url'].startswith('http://127.0.0.1:'), response.status, len(body['originals']) >= 1), (True, 200, True), 'the tool starts alone on the loopback and answers its catalogue', what='autonomous')
            client.request('GET', '/'); page = client.getresponse(); html = page.read().decode('utf-8')
            c.eq((page.status, 'Atlas des sources et des cartes' in html), (200, True), 'its page is served', what='page')
            foreign = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
            foreign.request('GET', '/catalogue.json', headers={'Host': 'evil.example.org'}); refused = foreign.getresponse(); refused.read()
            c.ok(refused.status >= 400, str(refused.status), 'a request with a foreign Host is refused')
            c.eq((json.loads((out / 'server.json').read_text(encoding='utf-8'))['pid'] == proc.pid, sorted(p.name for p in roots.iterdir()) == before, sorted(p.name for p in out.iterdir())), (True, True, ['catalogue.json', 'hash-cache.json', 'server.json']), 'it writes only its catalogue and its address in `--out`, and leaves the folders of the sources as they were', what='writes')
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
    launch = (ROOT / 'tools' / 'launch.py').read_text(encoding='utf-8')
    loader = (ROOT / 'tools' / 'regen_jobs.py').read_text(encoding='utf-8')
    c.eq(any(w in text for text in (launch, loader) for w in ('source_atlas', 'source-atlas', 'pdf_preview_child')), False, 'neither the launcher nor its jobs name the atlas: it is started by hand, never by the launcher, and has no entry of a page', what='no launcher')


@case('K791', 'Source atlas: a request that the browser marks as coming from ANOTHER SITE (`Sec-Fetch-Site: cross-site`) is refused — a third-party page can no longer make the server render a preview with an image tag (remark of Sécurisation, 1 Dec 2026)', 'K', static=True, tags=('source-atlas',))
def k791(c):
    """Expect: Host and Origin as before, and now Sec-Fetch-Site cross-site (or same-site) refused on every route; same-origin, none or absent allowed."""
    tool = module()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        fixture(folder); atlas = build(folder)
        server = tool.ThreadingHTTPServer(('127.0.0.1', 0), tool.handler(atlas))
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        try:
            def status(headers):
                client = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                client.request('GET', '/catalogue.json', headers=headers); response = client.getresponse(); response.read(); client.close()
                return response.status
            got = {w: status({'Sec-Fetch-Site': w} if w else {}) for w in ('cross-site', 'same-site', 'same-origin', 'none', '')}
            c.eq(got, {'cross-site': 403, 'same-site': 403, 'same-origin': 200, 'none': 200, '': 200}, 'cross-site and same-site are refused, same-origin, none (the address typed by the user) and absent (a tool) are served', what='fetch site')
        finally:
            server.shutdown(); server.server_close()


@case('K792', 'Source atlas: a path with a NUL byte in a record cannot stop the whole catalogue — `build()` skips that chart and goes on (remark of Sécurisation, 1 Dec 2026)', 'K', static=True, tags=('source-atlas',))
def k792(c):
    """Expect: a derived JSON whose vac chart source.file holds a NUL byte (or is too long) leaves the other originals and the inventory intact."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        fixture(folder)
        for n, raw in enumerate(('x\x00y.pdf', 'a' * 5000 + '.pdf', '\ud800')):
            record = {'vac': {'charts': {'one': {'source': {'file': raw, 'name': 'Invented chart', 'sha256': 'f' * 64}}}}}
            (Path(folder) / f'vac{n}.json').write_text(json.dumps(record), encoding='utf-8')
        real = Path.resolve

        def resolve(self, *a, **k):
            if '\x00' in str(self):
                raise ValueError('embedded null byte')      # what a POSIX system says for a path that cannot exist (Windows does not): the case holds on both
            return real(self, *a, **k)
        try:
            with patch.object(Path, 'resolve', resolve):
                public = build(folder).public()
            got = (len(public['originals']), len(public['countries']))
        except (ValueError, OSError) as e:
            got = type(e).__name__
        c.eq(got, (1, 1), 'the invented original is still in the inventory when a record names a path that cannot exist', what='nul')


@case('K793', 'Source atlas: the internal functions of pdf_guard that the preview calls keep the shape that it relies on — `require(purpose)`, `safe_pdf(data, path)`, `_run_child(argv_of, timeout, memory, child=…)`, `_dirs()`, `MEMORY_LIMIT` — and, when the PDF library is here, ONE page of an invented PDF is rendered by the bounded child as a PNG (remark of Sécurisation: a change of signature must not break the preview in silence)', 'K', static=True, tags=('source-atlas',))
def k793(c):
    """Expect the signatures, and a real bounded render of an invented one-page PDF when pypdfium2 is available."""
    import inspect
    module()
    import pdf_guard
    shape = lambda f: list(inspect.signature(f).parameters)
    c.eq((shape(pdf_guard.require)[:1], shape(pdf_guard.safe_pdf)[:2], shape(pdf_guard._run_child)[:3], 'child' in shape(pdf_guard._run_child), shape(pdf_guard._dirs), isinstance(pdf_guard.MEMORY_LIMIT, int)),
         (['purpose'], ['data', 'path'], ['argv_of', 'timeout', 'memory'], True, [], True), 'the functions and the constant that the preview of the atlas calls have the parameters that it passes', what='signatures')
    try:
        import pypdfium2  # noqa: F401
    except ImportError:
        from lib import Skip
        raise Skip('pypdfium2 is not here: the signatures were checked, the render was not')
    tool = module()
    pdf = (b'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n'
           b'3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R/Size 4>>\n%%EOF\n')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        root = Path(folder) / 'roots'; root.mkdir()
        (root / 'XZ_ENR_3_2_en.pdf').write_bytes(pdf); digest = hashlib.sha256(pdf).hexdigest()
        (root / 'manifest.json').write_text(json.dumps({'files': [{'file': 'XZ_ENR_3_2_en.pdf', 'sha256': digest}]}), encoding='utf-8')
        atlas = build(root)
        try:
            value = atlas.preview(digest, 1, Path(folder) / 'cache')
        except ValueError as e:
            from lib import Skip
            raise Skip('the isolated PDF library is not usable here (' + str(e) + '): the signatures were checked, the render was not')
        c.eq((isinstance(value, dict), value.get('pages') if isinstance(value, dict) else value, base64.b64decode(value['png'])[:8] if isinstance(value, dict) else None), (True, 1, b'\x89PNG\r\n\x1a\n'), 'the isolated child renders ONE page of an invented PDF as a bounded PNG through the real functions of pdf_guard', what='render')
