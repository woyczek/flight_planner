"""The child process that reads ONE archive of the RAD of EUROCONTROL (tools/rad_archive.py): started `python -I` by `pdf_guard._run_child` (empty temporary working folder, cleaned environment, low priority,
memory and time bounded by its parent, the whole tree stopped). It is the only code that opens an archive that came from the network, and it opens it IN MEMORY (tools/rad_archive_book.py).

Arguments: the path of the output file, the path of the archive, the expected cycle (AAAA-MM-JJ). It writes ONE JSON file, an UNTRUSTED input for the parent, which checks its shape:
{ book: entry } or { refusal: reason } with a closed reason (rad_archive_book.REASONS). It opens no network and no file other than the archive and its output. Its errors are not told: the parent sees a
code of exit. Standard library only."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rad_archive_book as B  # noqa: E402


def answer(path, cycle):
    """{ book } or { refusal } for the archive at `path`: the size is checked before the bytes are read, and the bytes are read with a bound."""
    try:
        with open(path, 'rb') as f:
            if os.fstat(f.fileno()).st_size > B.MAX_ARCHIVE:
                return {'refusal': 'too-large'}
            data = f.read(B.MAX_ARCHIVE + 1)
        return {'book': B.read_archive(data, cycle)}
    except B.Refused as e:
        return {'refusal': e.reason}
    except MemoryError:
        return {'refusal': 'too-large'}
    except OSError:
        return {'refusal': 'archive'}


def main():
    out, path, cycle = sys.argv[1:4]
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(answer(path, cycle), f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()
