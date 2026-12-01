"""The capture of the documents of a profile through the EAD library, by the GESTURE of the user (SOG-0745, lot D: Lithuania — the site of the publisher answers 403 and is NOT worked around; the documents are taken from the EAD, with the access that the user already has).

Decision of the ergonomist (1 Dec 2026): ONE function reads the secret, the one of today (`regen_jobs._ead_credentials`): this module reads no folder of secrets of its own, adds no field, and the secret passes through no journal, no argument, no address and no message of error (everything that is said goes through `proc_ead.sanitize`, which knows the secret). No new host: the library is the one of `proc_ead` (a redirect leaves it → refused). The number of documents is bounded and KNOWN before the gesture (`plan`: the documents that the profile names, nothing is asked of the EAD to say it); the originals are kept (content-addressed, under `local/upload/`, for the replay) and the set is written like every set of a profile.

`take(profile, data, secrets, library_factory, today)` opens the library (ONE session, requests spaced by the library), chooses the authority named by the documents of the profile (`EY_ENR_3_1_en.pdf`: `EY`), looks for each document BY ITS NAME (exactly one row each, or the capture stops: `missing-or-ambiguous`), takes it (a PDF, 32 MB at most), reads the text of its pages by the bounded child of `pdf_guard`, and gives the four documents to the reader of the family (`common.convert_package`). Nothing is read from the EAD but the listing and the documents of the profile.
"""
import datetime
import hashlib
import os
import re
import secrets as token
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from aip import common, readers, sets  # noqa: E402

MAX_DOCUMENTS = 12
MAX_BYTES = 32 * 1024 * 1024
MAX_PAGES = 40


class EadError(Exception):
    """A capture that stops, and why: `state` is `no-credentials`, `library-unavailable`, `country-or-section-unavailable`, `missing-or-ambiguous-documents`, `document-unavailable-or-invalid`, `failed`; `message` is said to the user (never a secret)."""

    def __init__(self, state, message, stop=False):
        super().__init__(message)
        self.state, self.message, self.stop = state, message, stop      # `stop`: the whole sub-phase of an update stops (a refusal of the host, SystemExit, the bound)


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


BUDGET = 60      # SOG-0772 (Sécurisation): the HARD bound of requests of ONE session of an update, counted by the code (`proc_ead.Session`); 36 are expected for the eight countries


class EadSession:
    """SOG-0772: ONE session of the EAD library, created and CLOSED by the job that uses it (`with EadSession(...) as session:`), never global; the secret is read ONCE by THE function (`regen_jobs._ead_credentials`) and lives only as long as the session; one request at a time (MIN_DELAY of the library); `budget` is the hard bound of requests (`proc_ead.Session.limit`); whatever the library or the network says leaves cleaned of the secret (`clean`). `fetch(name)` gives the bytes of ONE document searched BY ITS EXACT NAME; the authority is changed only when the prefix of the document changes. EadError stops the capture (`stop`: the whole sub-phase of an update stops: a refusal of the HOST, a SystemExit of `proc_ead`, the bound reached)."""

    def __init__(self, secrets_folder, library_factory=None, say=None, budget=BUDGET):
        import regen_jobs
        self.user, self.password = regen_jobs._ead_credentials(str(secrets_folder))      # THE function that reads the secret: no other here
        self.factory, self.budget, self.lib, self.prefix = library_factory, budget, None, None
        said = say or (lambda text: None)
        self._said = said
        self.requests = 0

    def clean(self, text):
        import proc_ead as ead
        return ead.sanitize(str(text), [self.user, self.password])[:300]

    def _say(self, *parts):
        self._said(self.clean(' '.join(map(str, parts))))

    def __enter__(self):
        import proc_ead as ead
        if not self.user or not self.password:
            raise EadError('no-credentials', 'no access to the EAD is declared')
        try:
            self.lib = (self.factory or ead.EadLibrary)(self.user, self.password, say=self._say)
            if getattr(self.lib, 's', None) is not None and hasattr(self.lib.s, 'limit'):
                self.lib.s.limit = self.budget
            if not self.lib.open():
                raise EadError('host-refused' if self._blocked() else 'library-unavailable', 'the EAD library does not open', stop=True)
        except EadError:
            self._close()
            raise
        except ead.RequestBudget:
            self._close()
            raise EadError('budget', 'the bound of requests is reached', stop=True) from None
        except SystemExit as e:      # an address or a redirect outside the EAD: the connection is refused for 24 hours as a refusal of the host is (ead_run.BLOCK_CODES)
            self._close()
            raise EadError('outside-ead', self.clean(e), stop=True) from None
        except Exception as e:
            self._close()
            raise EadError('failed', self.clean(e), stop=True) from None
        return self

    def __exit__(self, *exc):
        self._close()
        return False

    def _close(self):
        """The session is closed (the cookies, the secret and the library are dropped) whatever happens."""
        lib, self.lib = self.lib, None
        try:
            s = getattr(lib, 's', None)
            self.requests = getattr(s, 'n', self.requests)
            if s is not None and hasattr(s, 'jar'):
                s.jar.clear()
        except Exception:
            pass
        self.user = self.password = ''

    def _blocked(self):
        return str(getattr(getattr(self.lib, 's', None), 'blocked', '') or '')

    def fetch(self, name, all_pages=True):
        """The bytes of the document `name` (`XX_….pdf`)."""
        return self.fetch_all([('doc', name)], all_pages)['doc']

    def fetch_all(self, items, all_pages=True):
        """`{role: bytes}` for the documents `items` (`[(role, name)]`): the rows of ALL of them are searched first (ONE authority, the type AIP and the part ENR, ONE row of exactly that name each), then each is fetched (a PDF within the bound); EadError stops the capture."""
        import proc_ead as ead
        if self.lib is None:
            raise EadError('failed', 'the session is closed', stop=True)
        lib = self.lib
        try:
            rows = {}
            for role, name in items:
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
                body = lib.fetch(rows[role])
                if not isinstance(body, bytes) or not body.startswith(b'%PDF-') or len(body) > MAX_BYTES:
                    raise EadError('document-unavailable-or-invalid', f'{name}: the EAD does not give a PDF within the bound')
                bodies[role] = body
            return bodies
        except EadError:
            if self._blocked():
                raise EadError('host-refused', f'the EAD refused the request ({self._blocked()})', stop=True) from None
            raise
        except ead.RequestBudget:
            raise EadError('budget', 'the bound of requests is reached', stop=True) from None
        except SystemExit as e:      # `proc_ead` stops with SystemExit on an address or a redirect outside the EAD: the WHOLE sub-phase stops and no new connection for 24 hours (`outside-ead`)
            raise EadError('outside-ead', self.clean(e), stop=True) from None
        except Exception as e:
            if self._blocked():
                raise EadError('host-refused', f'the EAD refused the request ({self._blocked()})', stop=True) from None
            raise EadError('failed', self.clean(e)) from None


def _download(items, secrets_folder, library_factory, say, session=None):
    """`({role: bytes}, clean)`: the documents `items` (`[(role, name)]`, one authority) of ONE session of the library — the `session` that the caller gives (an update: ONE session for all the countries), else its own, opened and CLOSED here; the secret is read by THE function (`regen_jobs._ead_credentials`, in `EadSession`, no other here); each document is searched BY ITS EXACT NAME (exactly one row) and fetched (a PDF within the bound); EadError stops the capture. Shared by `take` (the pages are read in the texts) and `take_pdf` (the bytes of ONE PDF go to the writer of the deposit)."""
    if session is not None:
        return session.fetch_all(items, all_pages=False), session.clean
    with EadSession(secrets_folder, library_factory, say, budget=None) as own:      # the gesture of a card: its own session, no bound of an update
        return own.fetch_all(items), own.clean


def take_pdf(profile, secrets_folder, library_factory=None, say=None, session=None):
    """SOG-0772: the bytes of the ONE PDF that a profile of a reader of the contract v1 reads (its `members.enr32`, the ENR 3.2): a document that the library does not have is a said refusal (`missing-or-ambiguous-documents`), never guessed, and the deposit by hand stays. The caller (`base_upload.ead_install_pdf`) gives the bytes to the writer of the deposit: the same recognition, the same bounds, the same writer. EadError stops the capture."""
    items = _names(profile)
    if len(items) != 1 or items[0][0] != 'enr32':
        raise EadError('failed', 'the profile does not name ONE document, its ENR 3.2')
    bodies, _clean = _download(items, secrets_folder, library_factory, say, session)
    return bodies['enr32'], items[0][1]


def take(profile, data, secrets_folder, library_factory=None, today=None, say=None, session=None):
    """`(GeoJSON, points, legs, identity, (effective day, deposit day), provenance)`; EadError stops the capture, Refusal is the reader's. `library_factory(user, password, say=...)`: the library of `proc_ead` (the cases give a made-up one); the secret is read by `_download`, the ONE function that opens a session."""
    import pdf_guard
    items = _names(profile)
    day = today or datetime.date.today()
    base = os.path.realpath(str(data))
    folder = os.path.join(base, 'local', 'upload')
    bodies, clean = _download(items, secrets_folder, library_factory, say, session)
    try:
        members, files = {}, []
        os.makedirs(folder, exist_ok=True)
        for role, name in items:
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
