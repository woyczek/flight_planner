# The lock of the all-in-one Windows package (data.11)

Status: **lots 1 to 4 and 3b of 5, not wired.** Nothing at start-up reads this module, no real lock exists yet, no archive is built or published.
The lock is made at a release by its maker (with his own yes, lot 3); the package is delivered only at lot 5.

## What the lock is

One text file, `tools/python_package.lock` (absent until the first release), read by ONE strict analyser, `tools/pkg_lock.py`
(standard library only: no network, no process, no archive, none of the libraries it describes).
The file is **its own canonical form**: the analyser refuses any file that is not, byte for byte (CRLF of a Windows checkout aside),
what `canonical()` renders from what it read. So: no note, no blank line, no extra space, no free order.
The **fingerprint** is the sha256 of the canonical text; it is what the consent (lot 2) and the package marker (lot 4) keep.

```
meta format=1 date=YYYY-MM-DD python=3.X.N
python version=3.X.N url=https://www.python.org/ftp/python/3.X.N/python-3.X.N-embed-amd64.zip size=… sha256=… licence=…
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
| `meta`, `python` | a format other than 1, a bad or pre-2026 date, a Python that is not `3.X.N` with X at least the floor of `tools/python_floor.py` (`MIN_PYTHON`, read at each analysis), a Python URL that is not the embeddable zip of www.python.org for that exact version |
| `name`, `version` | a name outside the closed list, a duplicate, an unsorted line, a version that is not exact digits and dots (`>=`, `*`, `rc1`) |
| `url`, `tag` | any host but files.pythonhosted.org, http, a port, a source distribution, a wheel whose name or version differs from its line, a build tag, a tag outside `py3-none-any`, `cp3X-cp3X-win_amd64` (the branch of the lock, X being its own), `abi3` up to X, `py3-none-win_amd64`, `cp3N-abi3-win_amd64` (N ≤ 12) |
| `sha256`, `bytes`, `total` | a hash that is not 64 lower-case hex digits, a size outside the bounds (wheel ≤ 120 MiB, Python ≤ 40 MiB), a sum over 200 MiB (the ceiling is **measured by the lock**, not assumed) |
| `licence` | a licence token outside the closed list (no GPL, AGPL or non-commercial clause), also in `embeds` (OpenSSL, PDFium, libjpeg, FreeType… inside a wheel) |
| `requires`, `closure`, `roots` | a dependency badly written, absent from the lock (the lock must be **closed**: every `Requires-Dist` evaluated for the Python of the lock / win_amd64 is a line), one of the five libraries the user reads missing |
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

## Lot 3: the bounded download and the judgement of a wheel (`tools/pkg_fetch.py`, `tools/pkg_wheel.py`)

Neither is called by anything at start-up, and **no case touches the network**: the opener is a parameter, the cases give it invented bytes and make `socket` impossible.

**`pkg_fetch.fetch_all(lock, workdir, consent_dir)`** (the only module of the chain that opens the network):

* it **re-reads the kept yes** (`pkg_plan.kept`) and refuses unless it is the fingerprint of THIS lock: the caller cannot pass a boolean;
* https only, to the exact host of the address of the lock, **never a redirect** (not even to the same host), **no proxy read from the environment** (an empty proxy table);
  a pilot behind a mandatory proxy cannot build the package and is told so by the refusal;
* a total delay (30 minutes) and a delay per read; the size read never exceeds the lock's, and the read **stops as soon as it is exceeded**;
  a `Content-Length` that says otherwise stops it before the first byte of the body; the sha256 is computed while reading and checked **before** a file is put in place;
* files first go to a temporary folder made for the occasion (`mkdtemp`), emptied even on error, and are moved to `files/` only when ALL are verified;
  the free disk space is checked first (twice the total of the lock, plus a margin);
* every refusal is a closed code (`consent`, `url`, `disk`, `status`, `redirect`, `size`, `sha256`, `timeout`, `io`).

**`pkg_wheel.inspect(path, name, entry)`** judges a wheel as a file, **without extracting anything**:

* entries: bounded count and sizes (a bomb is refused), no absolute name, drive letter, backslash (read from the name as the archive carries it, even on Windows), `..`, empty segment,
  control character, duplicate, link, encryption or unusual compression; no `.pth`, `sitecustomize`, `usercustomize` or `*.data` folder;
* `METADATA` and `WHEEL` say what the lock says (name, version, tag, `Root-Is-Purelib`);
* **the dependencies are recomputed**: every `Requires-Dist` is evaluated for the Python of the lock / win_amd64 (extras left out; an unreadable marker or bound refuses the wheel, it is never taken as true) and must equal `requires` of the lock;
  `check_closure` then checks that every wheel was judged and that each dependency's version in the lock satisfies the bound of the wheel that asks for it;
* **the licences are cross-checked**: the tokens of the lock must equal what the wheel declares (`License-Expression`, else `License`, else unambiguous classifiers), the text of the licence must travel in the
  dist-info (and a wheel that embeds libraries must carry a second text).

Known limits, to settle when the first real lock is made (it needs the network and the maker's own yes): the rules above are fixed by the closed list of licences and by the format of recent wheels;
a wheel whose metadata does not say its licence in one of these ways is refused and the maker decides what to do with it.

Cases `K1984` (wheels), `K1985` (download).

## Lot 4: the assembly (`tools/pkg_build.py`)

No network, no process: the module starts neither pip nor the Python it makes. Not called by anything at start-up.

**`assemble(lock, files, parent)`** takes what `pkg_fetch.fetch_all` verified, **re-verifies** every file (size and sha256 of the lock), has every wheel judged by `pkg_wheel.inspect` and the lock closed by `check_closure`,
then builds in a folder **next to** the final one (`<name>.building`):

* the embeddable Python, extracted with the same bounds as a wheel; `python3XY._pth` (XY: the branch of the lock) is **exactly the original plus ONE relative line** `Lib\site-packages` (same line endings; an original that is not the
  known form is refused; `#import site` must be there and stay commented, so no `.pth`, `sitecustomize` or `usercustomize` is ever processed);
* `Lib\site-packages`: the wheels, extracted **by this module** (the security review allowed it: no pip in the package, no pip run at build time). Every byte is hashed while written and compared to the wheel's
  `RECORD`; every file must be in `RECORD` with the right hash and size, nothing may be outside it (but `RECORD`, `INSTALLER`, `REQUESTED`), no name may leave the folder, nothing is a link, no script or launcher is written;
* `licenses/`: the licence of Python and the licence texts of every dist-info;
* `python_package.lock`: the **copy** of the lock, in its canonical form (the same fingerprint as the repository lock; a Windows checkout in CRLF gives the same copy);
* `package.complete`: the marker, **written last**: `package format=1 date=… lock=<fingerprint of the copy> python=3.X.N files=<sha256 of the list of files (relative path, size)>`; then the folder is **renamed** to its final name.

A final folder that already exists is never overwritten (`exists`); any error empties the building folder. The result also gives `longest`, the **measured** length of the deepest relative path (suite folder included),
so that lot 5 can decide, from a measure, whether a short unzip folder is worth a gesture.

**`verify(folder)`** is the check of **every start**: the copy goes through the SAME analyser as the repository lock, the folder name is **built** from its date and fingerprint (never copied from a text), the marker carries
the same fingerprint, date and Python version, and the list of files (relative path and size: a `stat`, **never a hash of 85 MB**) gives the sha256 of the marker; a link or a junction in the tree refuses.
Bytes changed to the same size pass: the copy is not a protection (V6), it detects an incomplete or mixed extraction.

Left to lot 5, said now: the version of the Python of the folder is read by calling it (`-I`); a Python that writes `__pycache__` into `Lib\site-packages` changes the list of files, so the launcher must start it
with `-B` or the list must be taken at a stated moment; the messages of the refusals (four languages) and the `lancer.cmd` that never falls back on the Python of the PATH.

Case `K1986`.

## Follow-up of the security reading of lots 2 to 4

Corrections made after the reading, before anything is wired (cases `K1983` to `K1986` hold each of them; every one was checked red by breaking the code):

* **N1, names that Windows brings back to another name** (`pkg_wheel.check_entries`, so the wheels AND the Python archive): a segment that ends with a dot or a space, a reserved device name (`CON`, `PRN`, `AUX`, `NUL`, `COM1-9`, `LPT1-9`, with or
  without an extension, superscript digits included), a character a Windows name cannot hold (`<>"|?*`), and two entries that differ only by case are refused with the code `entry`, so that the `.pth` / `sitecustomize` / `usercustomize` rule stands on its own.
* **N2, a server that drips**: the download reads with `read1`, which returns after ONE `recv`, so the clock is looked at at each read of the network (`read(n)` loops until `n` bytes and the 30 s delay is per `recv`).
* **N3, what is judged is what is installed**: `assemble` copies EVERY file into a private folder made for the occasion (outside the package, next to the folder being built, removed at the end), hashing while it copies (size and sha256 of the lock),
  then judges, closes the lock and extracts THAT copy only. A file of `files/` changed at any moment changes nothing.
* **(a)** the `.data` rule only concerns the FIRST segment (`name-version.data/`), so a plain file `res/foo.data` of a real wheel is accepted. **(b)** the markers are evaluated with the Python version of the lock (`python_full_version`).
* **(d)** `fetch_all` places the files AT ONCE: a neighbour folder `files.tmp` is renamed to `files`, so a failure half way leaves nothing in `files/`.
* **L2-1** `keep()` writes the consent to a temporary file named with the pid, created with `O_CREAT|O_EXCL`; **L2-2** `pkg_plan.main` reconfigures its output with `errors='replace'`, so a console that cannot encode `«`, `—` or `’` still shows the question.
* **L4-2** the package is refused (`file`) if the archive of Python has no `LICENSE.txt` (its text is required, never forgotten silently).

What the screens must say (lot 5, written here so it is not forgotten):

* `verify()` reads **« the list of files is as expected »**: a file added, removed or of another size is detected; a byte changed at the same size is NOT (the cost chosen against hashing 85 MB at each start). Never « integrity verified ».
* The licence control checks that a `LICENSE` / `COPYING` / `NOTICE` file EXISTS and that the declaration matches the lock; it is never displayed as « licence verified » (the proof is the declaration).
* No proxy is read: behind a network that demands one, the download is refused with the code `status`; the refusal screen says it, so that the pilot does not see a bug.
* **L4-1**: Python writes `__pycache__` next to what it imports, which changes the list of files and would make every following start refuse. Every Python started FROM the package (the launcher, the children of `pdf_guard`, `install_libs`, the tools)
  gets `-B` AND `PYTHONDONTWRITEBYTECODE=1` (the environment of the children is cleaned, so it must be put back explicitly); the list never ignores `__pycache__` (a `.pyc` put there would be executed): a difference is a refusal whose message says what to do.
  A case of lot 5 starts every path that imports `pypdf`, `pdfplumber` or Pillow from the package and checks that `verify()` still passes afterwards.
* **One type of refusal**: `assemble` raises `BuildRefused` only; a wheel refused by `pkg_wheel` comes out as `BuildRefused('archive')` with the closed code of the wheel in `.cause`, so lot 5 catches one type.

## Lot 3b: « Refaire le verrou » (`tools/pkg_relock.py`)

The mode **reserved to whoever prepares the release**. `python tools/pkg_relock.py [--wish FILE] [--lang fr|en|de|es]`. It writes a CANDIDATE lock and a readable diff in `<suite>/.launcher/relock/` (ignored by git);
it touches neither `tools/python_package.lock`, nor git. The maker reads the diff, has the security review read it, then copies the lock himself. Nothing at start-up calls it, and **no agent ever starts it, even to look**:
a non-interactive input is a refusal **before the first request**, no option (`--yes`, `-y`, `--force`…) and no environment variable skips a question. No case touches the network: the opener, the clock and the signature checker are parameters.

**The wanted list** is the maker's own file (`tools/python_package.wish`, strict ASCII, exact versions, never a « latest » resolved by a tool; invented values below):

```
wish format=1
python version=3.12.7 licence=PSF-2.0
pkg name=pillow version=13.0.0
pkg name=pypdf version=6.21.4
embeds name=pillow licence=BSD-3-Clause+FTL+IJG+MIT
```

(`pkg` lines sorted by name, names of the closed list, the five roots all present: five names and five exact versions, plus the Python version). Nothing else is asked of the maker, because the tool reads the rest:

* **The floor** of each package is not written: the five packages the user reads take the minimum of `tools/requirements-optional.txt` (the only place where the suite keeps its floors; `pdf_guard` and the installation script read the same file, through `optional_libs`),
  the others (there only by closure) take their wanted version. A missing line, or a bounds file the reader refuses, is a refusal that names the package, before any question and any request (`lock` / `nofloor`, `floorsfile`).
* **What a wheel bundles** (`embeds`) is read in the wheel: each licence text of its dist-info announces its licence itself (a `SPDX-License-Identifier:` line in its first 16 KiB, or a file named by its token, `FTL.txt`, the REUSE convention); a token outside the closed
  list, or an exception (`WITH`), refuses the wheel as for its own licence. What a text announces is the word of the wheel's author, never checked against its content. At most one text may stay silent, and only when no other text already announces the licence of the wheel itself (a silent text next to an identified own text is a bundled component, not the wheel's own); a second text that says nothing is **never** accepted with `embeds=-`: the run is refused « to read by hand » (`wheel` / `embeds-unread`),
  naming the library, the files, the tokens already announced and the exact line to add, `embeds name=… licence=A+B`, once the maker has read them. Such a line is the only way to write a value by hand: it completes what no text says and can never contradict what the wheel announces,
  or declare something where the wheel carries one text only (`wheel` / `embeds-contradicts`, the sentence says both). The same rule judges the wheel at start-up against the line of the lock.
* Only the licence texts of the dist-info are read: a text kept elsewhere in the wheel (`THIRD_PARTY_LICENSES.txt`, the `LICENSE` of a vendored folder) is not seen, which is why the end screen and the diff say, library by library, how many texts were read and their names (a reader of the diff can notice a missing one).
* The end screen and the diff say, library by library, where each licence comes from: « read from the wheel » or « written by you » (the licence of Python, which the zip does not announce, is the maker's).

**Two questions, NO by default, each BEFORE the network it allows** (P4: also for metadata):

1. before any request: the exact list of the small reads (one JSON read per package on `pypi.org`, the announced size of Python on `www.python.org`), the three hosts (no proxy read, no redirect followed),
   the rules and the reason of the 7-day threshold;
2. after those reads and before any file: the PLAN, each file with its address, version, announced size, publication date and the sha256 announced by PyPI, and the total.

**For each wheel**: it is downloaded (the bounded download of lot 3), its sha256 is computed HERE and compared to the digest of PyPI's JSON (two sources); a withdrawn version (`yanked`) is refused; a version published less than
7 days ago is refused; the wheel is judged as at start-up (`pkg_wheel`); what it DECLARES (dependencies, licence) becomes its line of the lock; the lock is then read back by the strict analyser, and the proof is made again
wheel by wheel against it, then the closure. **For Python**: sha256 computed here (python.org announces none), **Authenticode** of EVERY `.exe`, `.dll` and `.pyd` of the archive (valid, signed by the Python Software Foundation; the Visual C++ runtime DLLs, listed by name in `MICROSOFT`, by Microsoft Corporation;
`python.exe`, `pythonw.exe` and `python3NN.dll` must be there). The subject of the certificate is read with its quotes (a `CN` that contains « , O=Python Software Foundation » is not an organisation). The screen and the report say « N files of M » and name what Authenticode does
NOT cover (the standard library `python312.zip`, the text files). PowerShell is called by its ABSOLUTE path (system folder) with the file name inside the command, between quotes (with `-Command`, what follows is glued to the command, not passed as an argument); it is the only process of the module, Windows only.
The sigstore / GPG signature of python.org is **not verified by this version, and the screen and the report say so**: **before the FIRST real lock is committed, the maker checks it by hand, outside the tool, for that exact archive, and writes it in the commit message.**

**The threshold of 7 days comes with its reason, copied as is** (the text of the security review, one constant, `SEVEN_DAYS`, in code, on the screen in every language, and here):

> 7 jours : convention de la relecture de sécurité du projet, pas une mesure — une version piégée d’un paquet de PyPI est en règle générale repérée et retirée en quelques heures à quelques jours, donc attendre 7 jours avant de figer une version laisse une marge large sans retarder un correctif de plus d’une semaine ; cela ne couvre pas un piège resté inaperçu plus longtemps, et ne remplace ni le refus d’une version retirée (« yanked ») ni la double source de sha256.

**Every refusal says its cause AND what the maker can do** (four languages, closed codes): `yanked` (choose another version), `fresh` (wait, or the previous version), `tag` (another version, or have a tag reviewed),
`digest` (do not use the file, try from another network), `size`, `wheel` (another version, or have the rule reviewed), `lock` (a dependency missing from the wanted list, a licence outside the closed list, a floor above the version),
`signature` (do not publish, check the download on a Windows machine), `status` (a network with a mandatory proxy: none is read), `json`, `fetch`, `wish`, `io`.

The first lock cannot be made here: no real version is known to this repository, and no agent asks the network. It is made by the maker, at his gesture; the diff is then read by the security review before any commit.
Also then: a case « the lock of the repository passes `parse()` » is added, and the rules of the licence texts and of the `RECORD` are confirmed on real wheels.

Case `K1987`.

## Which Python the package carries

**One rule, the same for the lock, the screens and the release** (the ergonomist, 19 Dec 2026): the Python of the package is the most recent version that meets three conditions.
(a) its branch still receives Windows binaries from python.org; (b) each library of the wanted list has an allowed wheel for it; (c) the cases of the suite have run green under that branch, wide pass included.

Nothing in the code freezes a branch. The lock says `python=3.X.N` and the analyser accepts any X at least the floor of `tools/python_floor.py` (`MIN_PYTHON`, read at each analysis, copied nowhere); the wheel tags admitted are those of that branch
(`cp3X-cp3X-win_amd64`, `abi3` up to X, `py3-none-win_amd64`, `py3-none-any`), the dependency markers are evaluated for it, and the names of the files of the embeddable Python (`python3XY.dll`, `.zip`, `._pth`) follow it. A wheel of another branch is
refused, never taken. An optical-reading library (the OCR group) is **not** in the package: its own bound (`OCR_PYTHON`, 3.11 and 3.12) weighs on no wheel of the PDF group, and in a package of 3.13 or later there is simply no OCR.

What needs the network is established only at the maker's gesture, in « Refaire le verrou », never before and by no agent. That run **checks two things**: that the wanted version has a Windows zip on python.org (the size of the zip is read; a refusal says so),
and that each library has an allowed wheel for it (a refusal names the library). It does **not** check that no more recent version exists, nor (c): the maker establishes both before accepting the lock. Screen 1 of « Refaire le verrou » says the rule in the four languages. On the workstation of this project the cases run under Python 3.14.7.

Words of the screens (the ergonomist's reading): the first screen says which sites serve THIS step (`pypi.org`, `www.python.org` for the size only) and which the next (`files.pythonhosted.org`, `www.python.org`); the line of the Python zip says « its size only, the file is not taken »;
no capital letters for emphasis; a no says « Stopped at your request »; paths are given relative to the suite (`.launcher\relock\…`); the plan writes « published 2026-11-01 (48 days ago) » and calls the files « wheels (.whl files) » at their first mention.
Three refusals say their TRUE cause in the sentence, each sub-code with its own sentence and its own way out (the closed code stays in parentheses for the report): `wish` (file, format, python, licence, name, version, roots, with the line number), `lock` (licence, closure, requires, floor, total, bytes),
`wheel` (forbidden, entry, bounds, file, metadata, tag, requires, licence). `fresh` says from when the version is acceptable (« acceptable from … »); `digest` adds « and report it to the security review ». The name of a working session appears nowhere in a screen or in this document: it is not a word of the product.

Not delivered: `pkg_relock.py` is NOT in the white list of `tools/publish_dist.py` (a tool that starts PowerShell has nothing to do on the pilots' machines; the maker runs it from his checkout). The delay of 30 minutes restarts AFTER the second yes
(reading the plan does not lose the download), and the free disk space (twice the total plus a margin, in the temporary folder) is checked before the first file.
