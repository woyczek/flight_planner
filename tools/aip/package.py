"""The PACKAGE family, the common part (SOG-0741, contract `v1-package`): a national AIP package (an archive of the pages of an eAIP) read through a PROFILE, bounded, WITHOUT extracting anything.

`read_members(path, profile)` opens the archive (`Package`), finds the one root folder where every member that `profile['members']` names exists, reads ONLY those members (each at most MAX_MEMBER bytes, all together at most MAX_TOTAL, UTF-8, never encrypted) and returns `{ role: text | [text, …] }` for the reader of the family (`aip.common.convert_package`). The names of the archive never become a path of the disk: nothing is extracted, a member that the profile does not name is never read, a member name never leaves this module. The reader of the family is given texts, as a reader of pages is.

`text_of(html)` (the visible text, a line at each tag) and `rows_of(html)` are the two page readers of the family: the rows of the tables of a page as lists of cell texts (script, style and comments dropped; at most MAX_ROWS rows, MAX_CELLS cells a row, MAX_CELL signs a cell), by the standard parser, never a pattern on the page.
"""
import os
import sys
import zipfile
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import zip_guard  # noqa: E402
from aip.common import Refusal  # noqa: E402

MAX_BYTES = 1536 * 1024 * 1024      # the archive
MAX_MEMBERS = 200000
MAX_CD = 64 * 1024 * 1024
MAX_MEMBER = 8 * 1024 * 1024      # one member read
MAX_TOTAL = 64 * 1024 * 1024      # the members read, all together
MAX_ROWS = 100000
MAX_CELLS = 64
MAX_CELL = 400


class Package:
    """An archive opened with its limits checked BEFORE it is opened (the directory is read from the end of the file)."""

    def __init__(self, path):
        if os.path.getsize(path) > MAX_BYTES:
            raise Refusal('too-many-pages', 'the package is too large')
        directory = zip_guard.directory(path)
        if not directory or directory[0] > MAX_MEMBERS or directory[1] > MAX_CD:
            raise Refusal('not-enr', 'the directory of the package is outside the bounds')
        try:
            self.zip = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError):
            raise Refusal('not-enr', 'the package is not an archive that can be read') from None
        names = self.zip.namelist()
        if len(names) > MAX_MEMBERS or len(names) != len(set(names)):
            self.zip.close()
            raise Refusal('not-enr', 'too many members, or two members of the same name')
        self.names = set(names)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.zip.close()

    def roots(self, required):
        """The prefixes (folders of the archive, `''` for the top) under which EVERY name of `required` is a member; sorted."""
        anchor = required[0]
        return sorted(n[:-len(anchor)] for n in self.names if n.endswith(anchor) and (n[:-len(anchor)] == '' or n[:-len(anchor)].endswith('/')) and all(n[:-len(anchor)] + r in self.names for r in required))      # a root is the top of the archive or a FOLDER (« evilcover.html » is not under the root « evil »)

    def text(self, name, limit=None):
        member = self.zip.getinfo(name)
        if member.file_size > (limit or MAX_MEMBER) or member.flag_bits & 1:
            raise Refusal('too-many-pages', 'a member of the package is too large or encrypted')
        try:
            return self.zip.read(member).decode('utf-8', 'strict')      # the CRC is checked by zipfile; the name of the member is never an output
        except (UnicodeDecodeError, zipfile.BadZipFile, RuntimeError):
            raise Refusal('bad-values', 'a member of the package is not readable text') from None


def read_members(path, profile):
    """{ role: text | [text, …] } of the members that the profile names, from the archive at `path`; Refusal not-enr (no member of the profile in the package, or two roots), too-many-pages (a member or the total too large), bad-values (not text)."""
    spec = profile.get('members') or {}
    flat = [n for v in spec.values() for n in ([v] if isinstance(v, str) else v)]
    if not flat:
        raise Refusal('not-enr', 'the profile names no member')
    with Package(path) as pkg:
        roots = pkg.roots(flat)
        if len(roots) != 1:
            raise Refusal('not-enr', 'the package does not hold the members of the profile exactly once' if not roots else 'the members of the profile are found under more than one folder')
        root, total, out = roots[0], 0, {}
        for role, value in spec.items():
            texts = []
            for name in ([value] if isinstance(value, str) else value):
                text = pkg.text(root + name)
                total += len(text)
                if total > MAX_TOTAL:
                    raise Refusal('too-many-pages', 'the members read are too large together')
                texts.append(text)
            out[role] = texts[0] if isinstance(value, str) else texts
        return out


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.row, self.cell, self.skip = [], None, None, 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1
        elif tag == 'tr' and len(self.rows) < MAX_ROWS:
            self.row = []
        elif tag in ('td', 'th') and self.row is not None and len(self.row) < MAX_CELLS:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip = max(0, self.skip - 1)
        elif tag in ('td', 'th') and self.cell is not None and self.row is not None:
            self.row.append(' '.join(''.join(self.cell).split())[:MAX_CELL])
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None and not self.skip:
            self.cell.append(data)


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ('script', 'style')
        self.parts.append('\n')

    def handle_endtag(self, tag):
        self.skip = max(0, self.skip - (tag in ('script', 'style')))
        self.parts.append('\n')

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def text_of(html):
    """The visible text of an HTML page, one line at each tag (script, style and comments dropped), by the standard parser: no pattern runs on the page. At most MAX_MEMBER signs are read."""
    parser = _Text()
    parser.feed(str(html)[:MAX_MEMBER])
    parser.close()
    return ''.join(parser.parts)


def rows_of(html):
    """The rows of the tables of an HTML page, each a list of cell texts (white space reduced, cut to MAX_CELL); at most MAX_ROWS rows."""
    parser = _Rows()
    parser.feed(str(html)[:MAX_MEMBER])
    parser.close()
    return parser.rows
