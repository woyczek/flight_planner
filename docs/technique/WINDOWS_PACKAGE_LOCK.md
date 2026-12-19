# The lock of the all-in-one Windows package (data.11)

Status: **lots 1 and 2 of 5, not wired.** Nothing at start-up reads this module, no real lock exists yet, no archive is built or published.
The lock is made at a release by its maker (with his own yes, lot 3); the package is delivered only at lot 5.

## What the lock is

One text file, `tools/python_package.lock` (absent until the first release), read by ONE strict analyser, `tools/pkg_lock.py`
(standard library only: no network, no process, no archive, none of the libraries it describes).
The file is **its own canonical form**: the analyser refuses any file that is not, byte for byte (CRLF of a Windows checkout aside),
what `canonical()` renders from what it read. So: no note, no blank line, no extra space, no free order.
The **fingerprint** is the sha256 of the canonical text; it is what the consent (lot 2) and the package marker (lot 4) keep.

```
meta format=1 date=YYYY-MM-DD python=3.12.N
python version=3.12.N url=https://www.python.org/ftp/python/3.12.N/python-3.12.N-embed-amd64.zip size=… sha256=… licence=…
pkg name=… version=… url=https://files.pythonhosted.org/packages/xx/yy/<60 hex>/<wheel>.whl size=… sha256=… licence=… embeds=… requires=…
floor name=… min=…
```

`pkg` lines are sorted by name, one `floor` line per package, also sorted.

## What it refuses (the whole file, at the first deviation)

Every refusal is a **closed code** (`pkg_lock.REASONS`) and a line number; nothing of the file is ever said.

| Code | Refused |
|---|---|
| `size`, `encoding`, `format`, `lines` | a file over 32 KiB or not a regular file (a link, a folder), non-ASCII, a tab, a lone CR, a blank line, a note, an extra space, a missing or doubled final newline |
| `kind`, `keys` | a line of an unknown kind or out of place (`-e …`), keys missing, extra (`--index-url=…`) or in another order |
| `meta`, `python` | a format other than 1, a bad or pre-2026 date, a Python other than 3.12.N, a Python URL that is not the embeddable zip of www.python.org for that exact version |
| `name`, `version` | a name outside the closed list, a duplicate, an unsorted line, a version that is not exact digits and dots (`>=`, `*`, `rc1`) |
| `url`, `tag` | any host but files.pythonhosted.org, http, a port, a source distribution, a wheel whose name or version differs from its line, a build tag, a tag outside `py3-none-any`, `cp312-cp312-win_amd64`, `py3-none-win_amd64`, `cp3N-abi3-win_amd64` (N ≤ 12) |
| `sha256`, `bytes`, `total` | a hash that is not 64 lower-case hex digits, a size outside the bounds (wheel ≤ 120 MiB, Python ≤ 40 MiB), a sum over 200 MiB (the ceiling is **measured by the lock**, not assumed) |
| `licence` | a licence token outside the closed list (no GPL, AGPL or non-commercial clause), also in `embeds` (OpenSSL, PDFium, libjpeg, FreeType… inside a wheel) |
| `requires`, `closure`, `roots` | a dependency badly written, absent from the lock (the lock must be **closed**: every `Requires-Dist` evaluated for cp312 / win_amd64 is a line), one of the five libraries the user reads missing |
| `floor` | a floor missing, extra or badly written, or a package under its own floor |

## Judging a package against the repository lock

* `below_floor(copy, repo)`: the packages of the **copy** (the lock the package was made with) under the floor of the **repository** lock.
  A floor refuses the *reading* of PDFs at one door; it never blocks the launcher (V5).
* `newer(copy, repo)`: the repository lock is later than the copy, strictly by date. An older, equal or unreadable lock says nothing (V3, V4).
  Telling the pilot that a newer package exists needs a second fact, learnt by a gesture of his (lot 5).
* `folder_name(lock)`: `python-YYYY-MM-DD-<8 hex of the fingerprint>`, **built** from the lock, never copied from a text (W1).

## Cases

`K1981` (the format and its refusals, every value invented), `K1982` (bounded reading, floor, newer, imports, delivery list).

## Lot 2: the plan and the consent (`tools/pkg_plan.py`)

Standard library only, no network, no process. It reads a lock, says what the build WOULD download, and asks one question.

* **The plan is the lock**: every exact address with its file name, size, sha256 and licences (and what a wheel embeds), the total, the date of the lock,
  the two hosts (`www.python.org`, `files.pythonhosted.org`) and that the package is **frozen** (library fixes only arrive with the next version of the suite).
  Four languages (fr, en, de, es). The screen says "agreement" only after a yes, or a yes kept for the same fingerprint.
* **The question is o/N, NO by default**: Enter, any other word, an end of input and Ctrl-C refuse. A **non-interactive input is a refusal**: the question is not even asked.
  No option and no environment variable skips it (the parser knows `--lock` and `--lang` only); a test goes through the parameters of `decide()`, never the environment.
* **The yes is the fingerprint of the lock** (sha256 of the canonical form), one line of 64 hex digits in `<suite>/.launcher/package_consent` (ignored by git, no name, no path).
  A lock changed by one byte has another fingerprint and the question is asked again: the yes lets the same package be made again, never another.
* Exit codes of `python tools/pkg_plan.py`: 0 yes, 3 no or non-interactive, 1 lock refused.

Case `K1983`.

