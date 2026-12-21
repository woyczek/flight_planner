"""The PACKAGE family, the common part (SOG-0741, contract `v1-package`): a national AIP package (an archive of the pages of an eAIP) read through a PROFILE, bounded, WITHOUT extracting anything.

`read_members(path, profile)` opens the archive (`Package`), finds the one root folder where every member that `profile['members']` names exists, reads ONLY those members (each at most MAX_MEMBER bytes, all together at most MAX_TOTAL, UTF-8, never encrypted) and returns `{ role: text | [text, …] }` for the reader of the family (`aip.common.convert_package`). The names of the archive never become a path of the disk: nothing is extracted, a member that the profile does not name is never read, a member name never leaves this module. The reader of the family is given texts, as a reader of pages is.

`text_of(html)` (the visible text, a line at each tag) and `rows_of(html)` are the two page readers of the family: the rows of the tables of a page as lists of cell texts (script, style and comments dropped; at most MAX_ROWS rows, MAX_CELLS cells a row, MAX_CELL signs a cell), by the standard parser, never a pattern on the page.
"""
import os
import hashlib
import re
import sys
import zipfile
import html.parser as htmlparser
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
MAX_TAG = 4096      # signs of a start tag or of an end tag that the parser may still hold unfinished after a block (SOG-0831); more is refused
BLOCK = 8192      # signs given to the parser at a time; the end of a block is moved after the last `>` of its second half, so that a tag is rarely cut
MAX_BLOCK = 65536      # the largest block, whatever the parser keeps: a long comment must not let the next block, which may be an endless tag, be as long
_OPEN_TAG = re.compile(r'</?[A-Za-z]')
_NOT_A_TAG = re.compile(r'<(?:[!?]|/?[^A-Za-z/!?])', re.S)      # what the parser keeps, `<` and the sign that follows it (after `</`, the sign after the slash) known, and no name of a tag can start with it: `<!`, `<?`, `<<`, `</<`; a `<` or a `</` alone may still become a tag when the next block comes
_COMMENT_CLOSE = getattr(htmlparser, 'commentclose', None) or re.compile(r'--!?>')      # the expressions with which the parser itself finds the end of a comment (SOG-0831)
_COMMENT_ABRUPT = getattr(htmlparser, 'commentabruptclose', None)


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

    def body(self, name, limit=None):
        member = self.zip.getinfo(name)
        if member.file_size > (limit or MAX_MEMBER) or member.flag_bits & 1:
            raise Refusal('too-many-pages', 'a member of the package is too large or encrypted')
        try:
            return self.zip.read(member)      # the CRC is checked by zipfile; the name of the member is never an output
        except (UnicodeDecodeError, zipfile.BadZipFile, RuntimeError):
            raise Refusal('bad-values', 'a member of the package is not readable text') from None

    def text(self,name,limit=None):
        try:return self.body(name,limit).decode('utf-8','strict')
        except UnicodeDecodeError:raise Refusal('bad-values','a member of the package is not readable text') from None


class MemberTexts(dict):
    """Role texts plus private byte provenance; no extra role or filesystem path."""
    def __init__(self):
        super().__init__()
        self.origins={}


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
        root, total, out = roots[0], 0, MemberTexts()
        for role, value in spec.items():
            texts = [];origins=[]
            for name in ([value] if isinstance(value, str) else value):
                body=pkg.body(root+name)
                try:text=body.decode('utf-8','strict')
                except UnicodeDecodeError:raise Refusal('bad-values','a member of the package is not readable text') from None
                total += len(body)
                origins.append({'sha256':hashlib.sha256(body).hexdigest(),'bytes':len(body)})
                if total > MAX_TOTAL:
                    raise Refusal('too-many-pages', 'the members read are too large together')
                texts.append(text)
            out[role] = texts[0] if isinstance(value, str) else texts
            out.origins[role]=origins[0] if isinstance(value,str) else origins
        return out


def _comment_end(page, at):
    """The index after the end of the comment that opens at `at`, found as the parser finds it (its own expressions), or None when the page never closes it."""
    if _COMMENT_ABRUPT is not None:
        found = _COMMENT_ABRUPT.match(page, at + 4)
        if found:
            return found.end()
    found = _COMMENT_CLOSE.search(page, at + 4)
    return found.end() if found else None


def feed_bounded(parser, page):
    """Gives `page` (a text) to an `HTMLParser` in blocks, it does not `close()` the parser (the caller does). After each block what the parser keeps (`rawdata`) is the beginning of a tag, a comment or a declaration that is not finished. A tag longer than MAX_TAG is refused (`Refusal` bad-values): the expression of the parser that finds the end of a tag keeps a state for each attribute it crosses (about 300 bytes a sign of the tag) and works on all it holds, so that a page of 8 MB made of one endless opening tag took 2.4 GB of the launcher (SOG-0831); here it never works on more than MAX_TAG and a block. A comment or a declaration costs no more than its length: the next block is as long as what is kept, at most MAX_BLOCK (65 536 signs), so that a long comment is read again about once for each 65 536 signs of it, and an endless tag that follows it never meets a block of more than that. The calls the parser makes are the ones of a single `feed`, but for the text, which may reach `handle_data` cut at the end of a block (the readers join it)."""
    size, start, later = BLOCK, 0, 0
    while start < len(page):
        end = min(len(page), start + size)
        if end < len(page):
            cut = page.rfind('>', start + size // 2, end)
            if cut >= 0:
                end = cut + 1
        parser.rawdata += page[start:end]      # what `feed` does in every version of Python; the version 3.14.7 keeps the data in a list until the buffer doubles, which would parse a long comment and the endless tag that follows it in one block
        parser.goahead(0)
        start = end
        kept = parser.rawdata
        if kept.startswith('<!--') and getattr(parser, 'cdata_elem', None) is None:
            # A comment that is not finished (not in a script or a style, where the content is text up to the end tag and `<!--` is only text): the parser looks for its end again from its beginning at each block, which is quadratic for a long one (8 MB of « - »: 3 s, 20 MB: 19 s). The end is looked for here, once, with the expressions of the parser: none, and the page is refused (a comment never closed is not a page; it was read as empty); else the rest of the comment is given in one block.
            close = _comment_end(page, start - len(kept))
            if close is None:
                raise Refusal('bad-values', 'a comment of the page is never closed')
            if close > start:
                parser.rawdata += page[start:close]
                parser.goahead(0)
                start = close
                kept = parser.rawdata
        if len(kept) > MAX_TAG and _OPEN_TAG.match(kept):
            raise Refusal('bad-values', 'a tag of the page is not finished after %d signs' % MAX_TAG)
        if kept[:1] == '<' and _NOT_A_TAG.match(kept):
            # An end tag, a declaration, an instruction or a `<` that no `>` of the rest of the page can finish: the parser would look at it again at each block, for nothing (a script of `</` repeated: 1 s for 8 MB, 6 s for 20 MB; of `<`: 3 s for 20 MB). What is left is given at once; it ends the page as text, as before. `later` is the next `>` (-1: none).
            if later != -1 and later < start:
                later = page.find('>', start)
            if later == -1:
                parser.rawdata += page[start:]
                parser.goahead(0)
                break
        size = min(max(BLOCK, len(kept)), MAX_BLOCK)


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
    feed_bounded(parser, str(html)[:MAX_MEMBER])
    parser.close()
    return ''.join(parser.parts)


def rows_of(html):
    """The rows of the tables of an HTML page, each a list of cell texts (white space reduced, cut to MAX_CELL); at most MAX_ROWS rows."""
    parser = _Rows()
    feed_bounded(parser, str(html)[:MAX_MEMBER])
    parser.close()
    return parser.rows
