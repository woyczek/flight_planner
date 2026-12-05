"""The capture of the documents of a profile through the EAD library, by the GESTURE of the user (SOG-0745, lot D: Lithuania — the site of the publisher answers 403 and is NOT worked around; the documents are taken from the EAD, with the access that the user already has).

Decision of the ergonomist (1 Dec 2026): ONE function reads the secret, the one of today (`regen_jobs._ead_credentials`): this module reads no folder of secrets of its own, adds no field, and the secret passes through no journal, no argument, no address and no message of error (everything that is said goes through `proc_ead.sanitize`, which knows the secret). No new host: the library is the one of `proc_ead` (a redirect leaves it → refused). The number of documents is bounded and KNOWN before the gesture (`plan`: the documents that the profile names, nothing is asked of the EAD to say it); the originals are kept (content-addressed, under `local/upload/`, for the replay) and the set is written like every set of a profile.

SOG-0825: `EadSession` is THE ONE DOOR to the EAD, for every gesture (the card, the update of the sources, the procedures of an aerodrome: `read_aerodrome`).

`take(profile, data, secrets, library_factory, today)` opens the library (ONE session, requests spaced by the library), chooses the authority named by the documents of the profile (`EY_ENR_3_1_en.pdf`: `EY`), looks for each document BY ITS NAME (exactly one row each, or the capture stops: `missing-or-ambiguous`), takes it (a PDF, 32 MB at most), reads the text of its pages by the bounded child of `pdf_guard`, and gives the four documents to the reader of the family (`common.convert_package`). Nothing is read from the EAD but the listing and the documents of the profile.
"""
import datetime
import hashlib
import os
import re
import secrets as token
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aip import common, readers, sets  # noqa: E402

MAX_DOCUMENTS = 12
MAX_BYTES = 32 * 1024 * 1024
MAX_PAGES = 40


class EadError(Exception):
    """A capture that stops, and why: `state` is `no-credentials`, `connection-refused-recently` (with `until`, the end of the suspension in seconds since 1970, UTC), `credentials-refused`, `library-unavailable`, `host-refused`, `outside-ead`, `cancelled`, `deadline`, `budget`, `country-or-section-unavailable`, `missing-or-ambiguous-documents`, `document-unavailable-or-invalid`, `failed`; `message` is said to the user (never a secret)."""

    def __init__(self, state, message, stop=False, until=None):
        super().__init__(message)
        self.state, self.message, self.stop, self.until = state, message, stop, until      # `stop`: the whole sub-phase of an update stops (a refusal of the host, SystemExit, a bound)


def _names(profile):
    """The documents of the profile as `[(role, name)]`, at most MAX_DOCUMENTS; EadError when the profile names none or two authorities."""
    members = profile.get('members') or {}
    items = [(role, name) for role, name in members.items() if isinstance(name, str)]
    prefixes = {name[:2] for _, name in items}
    if not 1 <= len(items) <= MAX_DOCUMENTS or len(prefixes) != 1 or not all(re.fullmatch(r'[A-Z]{2}_[A-Za-z0-9_]+\.pdf', name) for _, name in items):
        raise EadError('failed', 'the documents of the profile are not those of one authority of the EAD')
    return items


def plan(profile):
    """How many documents the gesture will read, and which: `{ n, documents }`, known BEFORE the gesture (nothing is asked of the EAD)."""
    items = _names(profile)
    return {'n': len(items), 'documents': [name for _, name in items]}


BUDGET = 60      # SOG-0772 (Sécurisation): the HARD bound of requests of ONE session, counted by the code (`proc_ead.Session`): an update, the gesture of a card
AERODROME_BUDGET = 100      # SOG-0825: the bound of requests of the reading of ONE aerodrome, whose cap is 60 documents (`proc_ead.MAX_DOCS`): the opening, the authority, four searches and their pages come on top
SESSION_DOCUMENTS = 16      # SOG-0825: the documents of one session of an update or of a card (`ead_run.MAX_DOCUMENTS`)
MAX_SECONDS = 300      # SOG-0825: after 5 minutes a session asks nothing more
STOPS = {'cancelled': 'stopped by the user: nothing more is asked of the EAD, nothing is installed', 'deadline': 'the 5 minutes of a session are over: nothing more is asked of the EAD'}


def unstopped(cancelled):
    """SOG-0825: after a « Stop » nothing is installed: EadError `cancelled`."""
    if cancelled and cancelled():
        raise EadError('cancelled', STOPS['cancelled'], stop=True)


class EadSession:
    """SOG-0772, SOG-0825: THE ONE DOOR to the EAD. ONE session of the library, created and CLOSED by the job that uses it (`with EadSession(..., data=…) as session:`), never global. Whatever the gesture:
    the suspension of 24 hours (`ead_run.read_block`) is read BEFORE the secret, and a session is refused during it (`connection-refused-recently`, `until`); a stop of `ead_run.BLOCK_CODES` writes it; after the first refusal of the host nothing more is asked (`proc_ead.Session`, and before each document here); a « Stop » of the user (`cancelled()`) and the deadline are looked at before each document and, in the library, before each request; the requests (`budget`) and the documents (`documents`, None: the reader has its own cap) are bounded; one request at a time, spaced by the library; `attempt` = (source, day) notes the attempt of the cycle of that source when the session closes, as soon as a session has been tried.
    The secret is read ONCE by THE function (`regen_jobs._ead_credentials`) and lives only as long as the session; whatever the library or the network says leaves cleaned of it. `fetch(name)` gives the bytes of ONE document searched BY ITS EXACT NAME; `use(work)` runs `work(library)` under the same rules. EadError stops the capture."""

    def __init__(self, secrets_folder, library_factory=None, say=None, budget=BUDGET, *, data, cancelled=None, documents=SESSION_DOCUMENTS, seconds=MAX_SECONDS, now=None, clock=time.monotonic, attempt=None):
        self.secrets_folder, self.data = secrets_folder, str(data) if data else ''
        self.factory, self.budget, self.documents, self.seconds = library_factory, budget, documents, seconds
        self.cancelled, self.now, self.clock, self.attempt = cancelled, now, clock, attempt
        self.lib, self.prefix, self.started, self.tried = None, None, None, False
        self.user = self.password = ''
        self._said = say or (lambda text: None)
        self.requests = self.taken = 0
        self.failed = ''      # SOG-0824: the state that stopped the session, kept with the attempt of the cycle

    def cleaner(self):
        """A function that removes the secret from a text, still good once the session is closed."""
        import proc_ead as ead
        secrets = [self.user, self.password]
        return lambda text, n=300: ead.sanitize(str(text), secrets)[:n]

    def clean(self, text):
        return self.cleaner()(text)

    def _say(self, *parts):
        self._said(self.cleaner()(' '.join(map(str, parts)), 10000))

    def _epoch(self):
        return int(time.time() if self.now is None else self.now)

    def error(self, state, message, stop=True):
        """An EadError of the door; a state of `ead_run.BLOCK_CODES` writes the suspension, whatever the gesture."""
        from aip import ead_run
        if state in ead_run.BLOCK_CODES:
            ead_run.write_block(self.data, state, self._epoch())
        return EadError(state, message, stop=stop)

    def _blocked(self):
        return str(getattr(getattr(self.lib, 's', None), 'blocked', '') or '')

    def _refused(self):
        if self._blocked():
            raise self.error('host-refused', f'the EAD refused the request ({self._blocked()})') from None

    def _why_stop(self):
        if self.cancelled and self.cancelled():
            return 'cancelled'
        return 'deadline' if self.started is not None and self.clock() - self.started > self.seconds else ''

    def check(self):
        """Before the session and before each document: nothing more after a refusal of the host, a « Stop » or the deadline."""
        self._refused()
        why = self._why_stop()
        if why:
            raise self.error(why, STOPS[why])

    def __enter__(self):
        import proc_ead as ead
        from aip import ead_run
        if not self.data:
            raise EadError('failed', 'no data folder: the EAD is not opened', stop=True)
        at = self._epoch()
        left = ead_run.read_block(self.data, at)
        if left:      # BEFORE the secret is read
            raise EadError('connection-refused-recently', 'the EAD refused a connection less than 24 hours ago: nothing is asked of it', stop=True, until=at + left)
        self.check()
        import regen_jobs
        self.user, self.password = regen_jobs._ead_credentials(str(self.secrets_folder))      # THE function that reads the secret: no other here
        if not self.user or not self.password:
            raise EadError('no-credentials', 'no access to the EAD is declared')
        try:
            self.tried, self.started = True, self.clock()
            try:
                self.lib = (self.factory or ead.EadLibrary)(self.user, self.password, say=self._say)
            except (Exception, SystemExit) as e:
                raise self.error('failed', self.clean(e)) from None
            s = getattr(self.lib, 's', None)      # the bounds are given to the session of the library, which counts and refuses at each request
            if s is not None:
                if hasattr(s, 'limit'):
                    s.limit = self.budget
                s.guard, s.deadline = self._why_stop, time.monotonic() + self.seconds
            if not self.use(lambda lib: lib.open()):
                if getattr(self.lib, 'credentials_refused', False):
                    raise self.error('credentials-refused', 'the EAD did not accept these credentials')
                raise self.error('library-unavailable', 'the EAD library does not open')
        except EadError as e:
            e.stop = True
            self.failed = e.state
            self._close()
            raise
        except BaseException:      # a « Stop » raised by the job while the library speaks
            self._close()
            raise
        return self

    def __exit__(self, *exc):
        if isinstance(exc[1] if len(exc) > 1 else None, EadError):
            self.failed = exc[1].state
        self._close()
        return False

    def _close(self):
        """The session is closed (the cookies, the secret and the library are dropped) whatever happens; a refusal of the host is kept even when the way out is not an EadError; the attempt of the cycle is noted."""
        from aip import ead_run
        if self.lib is not None:
            if self._blocked():
                ead_run.write_block(self.data, 'host-refused', self._epoch())
            try:
                s = getattr(self.lib, 's', None)
                self.requests = getattr(s, 'n', self.requests)
                if s is not None and hasattr(s, 'jar'):
                    s.jar.clear()
            except Exception:
                pass
            self.lib = None
        attempt, self.attempt = self.attempt, None
        if attempt and self.tried:
            import aero_cycles
            source, day = attempt
            ead_run.write_stamp(self.data, source, aero_cycles.airac_start(day), day.isoformat(), self.failed or ead_run.PENDING)      # the end is said by the writer (`ead_run.note_end`)
        self.user = self.password = ''

    def use(self, work):
        """`work(library)` under the rules of the door: whatever stops it leaves as an EadError (cleaned of the secret), and a refusal of the host met on the way, even by a call whose answer the library swallowed, stops the whole."""
        import proc_ead as ead
        if self.lib is None:
            raise EadError('failed', 'the session is closed', stop=True)
        try:
            out = work(self.lib)
        except EadError:
            self._refused()
            raise
        except ead.HostRefused as e:
            self._refused()
            raise self.error('host-refused', self.clean(e)) from None
        except ead.RequestBudget:
            self._refused()
            raise self.error('budget', 'the bound of requests is reached') from None
        except ead.Stopped as e:
            raise self.error(e.why, STOPS[e.why]) from None
        except SystemExit as e:      # `proc_ead` stops with SystemExit on an address or a redirect outside the EAD: the whole stops and no new connection for 24 hours (`outside-ead`)
            raise self.error('outside-ead', self.clean(e)) from None
        except Exception as e:
            self._refused()
            raise self.error('failed', self.clean(e), stop=False) from None
        self._refused()
        return out

    def fetch(self, name):
        """The bytes of the document `name` (`XX_….pdf`)."""
        return self.fetch_all([('doc', name)])['doc']

    def fetch_all(self, items, all_pages=False):
        """`{role: bytes}` for the documents `items` (`[(role, name)]`): the rows of ALL of them are searched first (ONE authority, the type AIP and the part ENR, ONE page of results, ONE row of exactly that name each), then each is fetched (a PDF within the bound); EadError stops the capture."""
        import proc_ead as ead

        def work(lib):
            if self.documents is not None and self.taken + len(items) > self.documents:
                raise self.error('budget', 'the bound of documents of a session is reached')
            rows = {}
            for role, name in items:
                self.check()
                prefix = name[:2]
                if prefix != self.prefix:
                    if not lib.authority(prefix) or lib.choose('type', 'AIP') is None or lib.choose('part', 'ENR') is None:
                        raise EadError('country-or-section-unavailable', 'the authority or the section is not offered by the EAD')
                    self.prefix = prefix
                result = lib.search(name=name[:-4], all_pages=all_pages)
                if result.get('warning') or len(result['rows']) != result.get('count'):
                    raise EadError('missing-or-ambiguous-documents', 'the list of documents of the EAD is incomplete')
                found = [row for row in result['rows'] if ead.row_summary(row)[0].lower().removesuffix('.pdf') == name[:-4].lower()]
                if len(found) != 1:
                    raise EadError('missing-or-ambiguous-documents', f'{name}: exactly one document is expected in the EAD')
                rows[role] = found[0]
            bodies = {}
            for role, name in items:
                self.check()
                self.taken += 1
                body = lib.fetch(rows[role])
                if not isinstance(body, bytes) or not body.startswith(b'%PDF-') or len(body) > MAX_BYTES:
                    raise EadError('document-unavailable-or-invalid', f'{name}: the EAD does not give a PDF within the bound')
                bodies[role] = body
            self.check()
            return bodies
        return self.use(work)


def read_aerodrome(data, secrets_folder, icao, out, say=None, step=None, cancelled=None, library_factory=None, now=None):
    """SOG-0825: the procedure documents of ONE aerodrome (`proc_ead.fetch_ad`, its cache in `out`) through THE door: the same suspension, the same stop at the first refusal, the « Stop » before each request, 5 minutes, AERODROME_BUDGET requests (and the cap of documents of `fetch_ad`). Gives `(document, clean)`, `clean(text)` removing the secret from what the job says next. EadError stops it; whatever `say` or `step` raise passes."""
    import proc_ead as ead
    with EadSession(secrets_folder, library_factory, say, AERODROME_BUDGET, data=data, cancelled=cancelled, documents=None, now=now) as session:
        def told(text, *numbers):
            if step:
                step(session.cleaner()(text, 10000), *numbers)

        def work(lib):
            try:
                return ead.fetch_ad(lib, icao, out, session._say, step=told)
            except ead.Outside:
                raise
            except SystemExit as e:      # an aerodrome that the library does not offer, more documents than the cap: not an address outside the EAD, no suspension
                raise EadError('failed', session.clean(e)) from None
        doc = session.use(work)
        unstopped(cancelled)      # a « Stop » during the last document or while the pages are read: nothing is installed
        return doc, session.cleaner()


def _download(items, secrets_folder, library_factory, say, session=None, **door):
    """`({role: bytes}, clean)`: the documents `items` (`[(role, name)]`, one authority) of ONE session of the library — the `session` that the caller gives (an update: ONE session for all the countries), else its own, the gesture of a card, opened and CLOSED here behind the same door (`door`: data, cancelled, now, attempt); each document is searched BY ITS EXACT NAME (exactly one row) and fetched (a PDF within the bound); EadError stops the capture. Shared by `take` (the pages are read in the texts) and `take_pdf` (the bytes of ONE PDF go to the writer of the deposit)."""
    if session is not None:
        return session.fetch_all(items), session.cleaner()
    with EadSession(secrets_folder, library_factory, say, **door) as own:
        return own.fetch_all(items), own.cleaner()


def take_pdf(profile, secrets_folder, library_factory=None, say=None, session=None, *, data=None, today=None, cancelled=None, now=None):
    """SOG-0772: the bytes of the ONE PDF that a profile of a reader of the contract v1 reads (its `members.enr32`, the ENR 3.2): a document that the library does not have is a said refusal (`missing-or-ambiguous-documents`), never guessed, and the deposit by hand stays. The caller (`base_upload.ead_install_pdf`) gives the bytes to the writer of the deposit: the same recognition, the same bounds, the same writer. EadError stops the capture."""
    items = _names(profile)
    if len(items) != 1 or items[0][0] != 'enr32':
        raise EadError('failed', 'the profile does not name ONE document, its ENR 3.2')
    bodies, _clean = _download(items, secrets_folder, library_factory, say, session, data=data, cancelled=cancelled, now=now, attempt=(profile.get('id'), today or datetime.date.today()))
    return bodies['enr32'], items[0][1]


def take(profile, data, secrets_folder, library_factory=None, today=None, say=None, session=None, *, cancelled=None, now=None):
    """`(GeoJSON, points, legs, identity, (effective day, deposit day), provenance)`; EadError stops the capture, Refusal is the reader's. `library_factory(user, password, say=...)`: the library of `proc_ead` (the cases give a made-up one); the secret is read by `_download`, the ONE function that opens a session."""
    import pdf_guard
    items = _names(profile)
    day = today or datetime.date.today()
    base = os.path.realpath(str(data))
    folder = os.path.join(base, 'local', 'upload')
    bodies, clean = _download(items, secrets_folder, library_factory, say, session, data=base, cancelled=cancelled, now=now, attempt=(profile.get('id'), day))
    cancelled = session.cancelled if session is not None else cancelled
    try:
        members, files = {}, []
        unstopped(cancelled)
        os.makedirs(folder, exist_ok=True)
        for role, name in items:
            unstopped(cancelled)
            body = bodies[role]
            digest = hashlib.sha256(body).hexdigest()
            path = os.path.join(folder, f'{profile["id"]}-{profile["zone"]}-{digest}.pdf')
            if os.path.islink(path):
                raise EadError('failed', 'the retained original is a link')
            if not os.path.isfile(path) or hashlib.sha256(open(path, 'rb').read(MAX_BYTES + 1)).hexdigest() != digest:      # a file of that name that does not hold the bytes just received (put there by somebody else) is REPLACED by them: the pages read are always those of the document taken
                part = os.path.join(folder, f'.ead-{token.token_hex(6)}.part')
                try:
                    with open(part, 'xb') as out:
                        out.write(body)
                    os.replace(part, path)
                finally:
                    if os.path.exists(part):
                        os.unlink(part)
            result = pdf_guard.read_text(base, path, count=MAX_PAGES)
            if not isinstance(result.get('pages'), int) or result['pages'] > MAX_PAGES or len(result['texts']) != result['pages']:
                raise EadError('document-unavailable-or-invalid', f'{name}: more pages than the bound')
            members[role] = result['texts']
            files.append({'name': name, 'sha256': digest, 'bytes': len(body)})
    except EadError:
        raise
    except pdf_guard.PdfError as e:
        raise EadError('document-unavailable-or-invalid', clean(f'a document is not read: {e.reason}')) from None
    except (Exception, SystemExit) as e:
        raise EadError('failed', clean(e)) from None
    rule, reader = sets.Rule(profile), readers.load(profile['reader'])
    g, n_points, n_legs, info, dates = common.convert_package(reader, profile, rule, members, day)
    signature = hashlib.sha256(''.join(f['name'] + f['sha256'] for f in sorted(files, key=lambda f: f['name'])).encode()).hexdigest()
    g['captureSha256'] = signature
    g['provenance'] = {'via': 'EAD Basic AIP Library', 'fullAip': False, 'files': files}
    g['packageEditionVerified'] = False      # the pages are the ones of the library, whose edition is the one printed on them
    g.setdefault('editionVerified', False)
    return g, n_points, n_legs, info, dates, {'files': files, 'signature': signature}
