"""The child process that reads ONE EUROCONTROL workbook (a RAD or FRA points .xlsx) for the launcher (third security audit, 23 Dec 2026, n° 4): started `python -I` by
pdf_guard._run_child through import_books.read_book_bounded (an empty temporary working folder, a cleaned environment, memory and time bounded by its parent, the whole tree stopped).

Arguments: the path of the workbook, the path of the output file.
Output (an UNTRUSTED input for the parent, which checks its shape field by field):
  · { kind: 'rad' | 'fra', entry }   the entry import_books.read_book gives (rad_book / fra_book);
  · { error: code }                  a closed code of xlsx.CODES: too-large (the budgets of the workbook, memory), refused (DOCTYPE), encoding (not UTF-8 text), invalid (anything else: not a workbook, neither
                                     a RAD nor FRA points, a part that cannot be read).
It opens no network and writes no other file; the workbook is only read. Its errors are never told in words: the parent sees a code, or an exit code."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # tools/ (python -I puts neither the folder of the script nor the working folder on the path)

from route_engine import import_books, xlsx  # noqa: E402  (after the path above)


def main(argv):
    if len(argv) != 3:
        return 2
    try:
        kind, entry = import_books.read_book(argv[1])
        res = {'kind': kind, 'entry': entry}
    except xlsx.XlsxError as e:
        res = {'error': e.code}
    except MemoryError:
        res = {'error': 'too-large'}
    except Exception:  # noqa: BLE001 — any other failure of the reading is « invalid », never its text
        res = {'error': 'invalid'}
    with open(argv[2], 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
