# Installation

*[Sommaire de la documentation](README.md) · [Tutoriel d'installation](tutorial/installation.fr.md) · [Manuel d'exploitation](MANUEL_EXPLOITATION.md)*

> **Première installation : ce document est remplacé par le [tutoriel d'installation](tutorial/installation.fr.md)**
> ([HTML](tutorial/installation.fr.html) · [English](tutorial/installation.en.md)). Ce qui suit reste la référence du
> fonctionnement et des cas avancés.

La suite est un ensemble de fichiers statiques (HTML, JavaScript, CSS, données YAML / JS) servis par un petit serveur
local. Rien à compiler.

**Première installation : suivre le [tutoriel d'installation](tutorial/installation.fr.md)** (captures d'écran, schémas
des échanges et des identifiants, prérequis ; [version HTML](tutorial/installation.fr.html),
[English](tutorial/installation.en.md)). Ce document-ci détaille le fonctionnement et les cas avancés.

## 1. Installation in one launch

1. Get the application folder: the release file `xplane-web-suite-<version>.zip`, unzipped wherever you like (**not** the
   "Source code" archives of the release), or `git clone https://framagit.org/asr/flight_planner.git`.
2. Start it from that folder:
   - **Windows**: double-click `lancer.cmd`;
   - **macOS**: double-click `lancer.command` (the Terminal opens). The first time, macOS may refuse it ("cannot be opened,
     because Apple cannot check it for malicious software"): a file that came from the Internet is held back. Open
     **System Settings › Privacy & Security**, scroll down to the message about `lancer.command`, click **Open Anyway** and
     confirm (an older macOS: right-click the file, **Open**, then **Open** again). Do it only if you took the archive from
     the official link, and only for this file; it is asked once. If the file still does not open, tell us
     what you see;
   - **Linux**: `sh lancer.sh` in a terminal (or `./lancer.sh`).
3. The browser opens on the suite (`frame/`, Pilot › Fuel). A welcome card asks for a language, a trigram and a home
   airfield, all optional. Nothing has to be built first: the airfields of the world, a list of aircraft and example
   sheets ship with the suite, and Fuel plans the first flight at once, on the straight line. The aeronautical base of a
   country (airspaces, airways, beacons) fills in as the suite is used, from public sources, without an account; a
   home airfield given on the welcome card starts the preparation of its country by itself, in the background.

The first installation, one gesture per step, is the [installation tutorial](tutorial/installation.en.md) (Windows;
[Mac and Linux](tutorial/installation.mac-linux.en.md), not yet confirmed by a tester). The assistant "Premier lancement"
of the version 2 (`apps/settings/premier_lancement.html`, six steps) is no longer the way in: it stays reachable
(`premier_lancement.html?force`) for the old pages.

Ce que fait le lanceur (`lancer.cmd` / `lancer.sh` → `tools/launch.py`) :

| Étape | Détail |
|---|---|
| Python | cherché (`py`, `python`, `python3` ; sous macOS / Linux `python3.14` à `python3.11` d'abord, puis `python3` et `python` ; versions 3.11 à 3.14, une 3.15 démarre avec un avertissement, sans OCR) ; absent ou trop ancien : installé — `winget` sous Windows, Homebrew (`brew install python@3.14`) sous macOS, gestionnaire de paquets sous Linux (après accord) ; à défaut, la page de téléchargement de python.org s'ouvre |
| Données `data/` | présentes : mises à jour depuis le dépôt si c'est un clone (fiches du poste commitées d'abord, rien d'envoyé) ; sinon une archive `.zip` déposée à côté du lanceur est extraite dans `data/` ; sinon clone du dépôt privé si Git connaît déjà les identifiants — à défaut, la page de premier lancement les demande |
| Serveur | serveur web local de Python sur `http://127.0.0.1`, premier port libre à partir de 8000, avec l'interface de la page de premier lancement (`/__setup/…`, réservée aux pages servies par ce serveur) ; déjà lancé : le navigateur est seulement rouvert |
| Navigateur | ouvert sur la suite (`frame/`) ; l'adresse (le port retenu) est écrite dans la fenêtre du lanceur |

Laisser la fenêtre du lanceur ouverte pendant l'utilisation ; la fermer (ou Ctrl+C) arrête la suite. Options :
`--port 8010`, `--no-browser`, `--no-data`, `--page apps/cr/mission_cr.html`.

## 2. Les données

Depuis la version 3, **l'application et les données sont séparées** :

| Dépôt | Contenu | Où |
|---|---|---|
| Application (public) — <https://framagit.org/asr/flight_planner> | pages, framework, bases OACI / APD générées, outils, docs, exemples | dossier de votre choix |
| Données (privé, propre à chaque compagnie ; adresse donnée par la compagnie) | flotte et référence, indicatifs, registres et CR, missions générées, affectations, MORA, axes ENR 5.7, base de performances | `data/` **dans** le dossier de l'application (ignoré par git) |

Le dépôt des données est **privé** et propre à chaque compagnie : aucune adresse n'est fournie avec la suite. Tant qu'il
n'y a pas de données, la suite démarre sur les exemples d'`examples/`. Trois façons d'avoir les données, proposées par
la page de premier lancement :

- le **jeu d'essai** livré avec la suite (données fictives, pour la découvrir ; `tools/jeu_essai.py`) ;
- l'**adresse du dépôt de données** de votre compagnie (`https://…` ou `git@…`), avec au besoin vos identifiants :
  le lanceur clone `data/` ;
- demander **un jeu de données par mail** : déposer l'archive `.zip` reçue dans le dossier de l'application (à côté de
  `lancer.cmd`), relancer — elle est extraite dans `data/` (archive reconnue à son fichier `data_tree.js`).

Conseil : un dossier synchronisé (Synology Drive, OneDrive…) convient, **en excluant les dossiers `.git`** de la
synchronisation (la synchronisation de `.git` corrompt les dépôts, voir [AUDIT_2026-09-28.md](technique/AUDIT_2026-09-28.md)).

## 3. Navigateur

| Navigateur | État |
|---|---|
| **Chrome, Edge** (récents) | complet, sans réglage |
| **Brave** | complet avec un réglage (ci-dessous) |
| Firefox, Safari | pages utilisables ; pas d'écriture directe dans un dossier (enregistrement par téléchargement) |

### Brave

Uniquement en mode serveur local (lanceur, ou serveur lancé **à la racine du dossier**, pages ouvertes par
`http://127.0.0.1:8000/…`), jamais en `file://`. Activer en plus l'accès aux dossiers, que Brave coupe par défaut :
ouvrir `brave://flags/#file-system-access-api`, passer **File System Access API** à **Enabled**, relancer Brave. Sans ce
réglage, le choix des dossiers (Paramètres › Sources et dossiers) est impossible.

### Pourquoi un serveur local

Ouvertes directement depuis le disque (`file://`), les pages s'affichent, mais le navigateur interdit la lecture des
fichiers voisins (registres YAML, données, fichiers servis) ; seules les copies du navigateur et les dossiers autorisés
restent lisibles. Le lanceur sert la suite pour éviter ce cas.

### Tablet or phone on the local network (`--lan`)

To use the Pilot application on a tablet or a phone while flying on the computer, start the launcher with
`lancer.cmd --lan` (`./lancer.sh --lan`), or open the access from the computer's Settings. The console shows the
address to open on the device (`http://<computer's address>:<port>/frame/`) and a 6-digit pairing code. The device
asks for that code once, and then sees the computer's data and the simulator's position. A code works once and lasts
10 minutes; the computer's Settings give a new one.

- Windows asks to allow Python on the network: allow it for **private networks only**.
- The device must be on the same local network. Over plain http, use it only on a trusted network (at home), never
  on public or hotel wifi.
- The access closes with the launcher. On the device the application does not work offline (no https).

## 4. Installation manuelle (avancé)

```bash
git clone https://framagit.org/asr/flight_planner.git
cd flight_planner
git clone <adresse du dépôt de données de votre compagnie> data
python -m http.server 8000 --bind 127.0.0.1
```

puis ouvrir <http://127.0.0.1:8000/apps/settings/parametrage.html?m=sources&setup=1>.

**Git LFS** : les binaires (images, PDF, archives, polices…) sont stockés par Git LFS dans les deux dépôts
(`.gitattributes`). Installer [Git LFS](https://git-lfs.com) (inclus dans Git for Windows et GitKraken), lancer une
fois `git lfs install`, puis dans chaque dépôt `python tools/check_binaries.py --install` (depuis `data/` :
`python ../tools/check_binaries.py --install`) : un commit qui ajouterait un binaire hors LFS est refusé.
`python tools/update_suite.py doctor` le vérifie.

### Hébergement web

Copier le dossier sur un hébergement statique (Apache, nginx, framagit Pages…). Seule contrainte : servir le fichier sans
extension **`config/repository_tree`** avec le type `text/javascript` :

- Apache (`config/.htaccess`) :
  ```apache
  <Files "repository_tree">
    ForceType text/javascript
  </Files>
  ```
- nginx :
  ```nginx
  location = /config/repository_tree { default_type text/javascript; }
  ```

Sur un hébergement, chaque visiteur a ses propres données (navigateur, dossiers locaux) ; les registres présents dans le
dossier sont lus en lecture seule.

## 5. Réglages suivants (5 minutes)

1. **Profil pilote** — ☰ › Profil pilote : trigramme (page « Mes missions »), ID IVAO (VID), ID VATSIM (CID),
   identifiant SimBrief. Repris par toutes les pages.
2. **Langue** — drapeau du bandeau : automatique, FR, EN, DE, ES.
3. **Dossier X-Plane** (journaux d'atterrissage) — Paramètres › Sources et dossiers, si vous utilisez le Landing
   Dashboard ; c'est le seul dossier qui ne se déduit pas du dossier de l'application.
4. **Apparence** — ☰ › Paramètres › Apparence : design, jeu d'icônes, ton.

Chrome / Edge redemandent parfois l'autorisation d'un dossier après redémarrage : un clic sur « Autoriser » suffit.

## 6. Scripts Python (facultatif)

Bibliothèque standard uniquement :

| Script | Rôle |
|---|---|
| `tools/launch.py` | lanceur (données, serveur, navigateur) — appelé par `lancer.cmd` / `lancer.sh` |
| `tools/update_suite.py update` / `doctor` | mise à jour de la suite / diagnostic de l'installation |
| `AircraftDB/update_fleet.py Flotte.html` | met à jour la flotte depuis la page « Flotte virtuelle » enregistrée |
| `AircraftDB/update_aircraft_db.py` (depuis `AircraftDB/`) | complète la base des types OACI (Doc 8643, EUROCONTROL, Wikidata), non publiée : type par type (`--only`, `--apd`), aussi depuis Paramètres › Maintenance |
| `tools/bump_versions.py` | `--neutral` : références à `?v=0` (état du dépôt ; le lanceur pose les empreintes réelles en servant) ; sans option : empreintes réelles pour un usage sans lanceur |
| `tools/new_family_pages.py famille.json` | crée les pages d'une nouvelle famille de missions |

### Optional Python libraries (PDF reading, OCR)

Some optional readings (UK procedure charts, VAC charts, the workstation builders) need Python libraries that the launcher never imports and never installs. They are installed by a script run by you, nothing else:

- Windows: double-click `installer_bibliotheques.cmd`; macOS: double-click `installer_bibliotheques.command` (same opening rules as `lancer.command`); Linux: `sh installer_bibliotheques.sh` — in the folder of the suite. The double-click only opens the window: the questions are still yours to answer. Python is looked for as `lancer.cmd` / `lancer.sh` do (and is not installed by this script: run the launcher first).
- **First start of the launcher (`lancer.cmd`, `lancer.sh`, `lancer.command`, opened by hand)**: when the PDF reading libraries are missing, and only then, the launcher window makes ONE offer before it starts, in that same window and only when it is a real terminal (never through a pipe, a sub-process or a device). It says in ONE sentence what is missing, then asks the question ALONE on its line, with « Y » as the default: « Install them now? [Y/n]   (d: details) ». The key `d` lists the interpreter (path and version), each package with its bound and its state, where it would be put (your account, or the folder of the suite for a Python managed by another tool), and the TWO origins it would download from, `pypi.org` and `files.pythonhosted.org`, prebuilt wheels only (no build code is run), then asks the question again; the same list is written again when the installation starts. **Only you answer**: a real Enter, `y` or `yes` install; `n` or any other word refuses (one line says that nothing is installed and how to do it later: `installer_bibliotheques`); an end of input, a window that is not a terminal or 120 seconds without an answer install nothing (« No answer: nothing is installed. »): an empty line that comes from a pipe is never an Enter. The launcher starts anyway and the offer is not made again (the refusal is a presence-only file, `.launcher/libs_declined`, outside `data/`, ignored by git, never served; delete it to be asked again). The offer never concerns OCR, never passes an argument from the launcher to the installer, and says « ready » only after it has read the versions again. If you say yes and the installation fails, nothing is written: the offer comes back at the next start until it works or you refuse. Before this, when no Python is found (and only then), `lancer.cmd` asks, in four languages and before any request, whether to install it now with `winget`, the Windows tool (source: Microsoft); `lancer.sh` asks the same before Homebrew (macOS) or the system package manager (Linux, administrator password). The question has the same form (one sentence, then the question alone, « Install it now with {winget (Microsoft), Homebrew, the package manager of the system}? [Y/n]   (d: details) »; `d` gives the exact command and where the package comes from, then asks again, and the same lines are written again when the installation starts): a real Enter, the letter of the yes (`o`, `y`, `j`, `s`) or the whole word accepts; `n`, any other word, the end of input, no terminal or 120 seconds (Windows) without a key is a refusal: nothing is installed, a sentence says where to take Python by hand (python.org), and the script stops. The PDF-reading group of `installer_bibliotheques` has the same short form (the sentence, then « Install them now? [Y/n]   (d: details) », a real Enter = yes in a terminal): you started that tool on purpose, to install. The optical-reading group keeps « [o/N] » (Enter skips it).
- The script says the interpreter it uses, what it will install and from where (PyPI, prebuilt versions only), asks `Y/n` (yes by default) for PDF reading (pypdf, pdfplumber, Pillow, pypdfium2) and `o/N` (no by default) for OCR (heavy; Python 3.11 or 3.12 only for now, as long as it needs `rapidocr-onnxruntime`: under another version this is said and the group is not offered), installs for your account only (`--user`; it refuses to run as an administrator), never lowers a version, reads the versions again at the end, and says in a framed banner (before the question and again at the very end) a library under its bound and the PDF group when it is not ready: never « nothing to do » or « ready » for them; it leaves with the code 1 when the PDF group, or a group asked for, is not ready at the end. The OCR is optional: its question says it is not needed to see the charts (Enter skips it), and an OCR left out, or not offered on this Python, is one neutral line (« not installed, at your request »), no banner, code 0. `--dry-run` shows the command and runs nothing. Then restart the launcher.
- pip also pulls INDIRECT dependencies that the file does not list (for PDF reading: `charset-normalizer`, `cryptography`…; for OCR: `numpy`, `opencv`, `onnxruntime`…), as prebuilt wheels only, from PyPI only; the script shows the command, not the resolved list. The bounds of the OCR group are versions proved on the workstation, not security minima. The bound of pypdfium2 (PDF group, `>=5.15.2`) IS a security minimum: below it the PDFium library it carries has published fixes missing (PDF files that crash or run code), and the launcher says so (the « Lecture des PDF » line of the Data screen, the script to run) instead of reading with it.
- **Python managed by another tool (Homebrew on macOS, for example)**: pip refuses to install into it, even for your account ("externally-managed-environment", PEP 668). The script recognises it, says so, and puts the libraries in a folder of the suite, `<suite>/.launcher/pylibs/py<version>` (`.launcher/`: the launcher's own data on this workstation, outside `data/`, ignored by git, never published nor served), which the launcher reads like the user's site; it never forces the refusal (never `--break-system-packages`). Python is looked for in the order `python3.12`, `python3.11`, `python3.14`, `python3.13`, then `python3` and `python`, **the same for `lancer.sh` and for the script**: a 3.12 or 3.11 that is present is preferred (the only Pythons where the OCR installs), and the libraries go into the Python the launcher uses.
- The names and bounds are in `tools/requirements-optional.txt`, the single file read by the script and by the launcher (`pypdf>=6.21.4,<7`, …). The Data screen says the state in one line; the failures say the name of the script, never a pip command.

### Données SIA (Missions SIA)

Le studio cartographique utilise les données AIRAC du SIA, **hors dépôt** (≈ 80 Mo par cycle) : Paramètres ›
Maintenance › Données aéronautiques, source SIA de la zone France. Le ZIP s'obtient sur la boutique du SIA, page du cycle : compte SIA
(gratuit), « Ajouter au panier » (0 €), « Passer commande » en acceptant la licence, téléchargement depuis la
confirmation ou « Mes commandes ». Puis **Récupérer le ZIP téléchargé** : le serveur du lanceur prend le dernier
`export_xml_bd_SIA_*.zip` du dossier Téléchargements et la page l'extrait dans `data/sia/`. Détail : [manuel administrateur](MANUEL_ADMINISTRATEUR.md), « Données aéronautiques ».

### Clé d'API IVAO (ordres de vols)

« Importer d'IVAO » (activations de zones des ordres de vols : horaires publiés des zones de France, dont le RTBA, et
NOTAM de la division) passe par le lanceur, qui lit la clé d'API IVAO dans la variable d'environnement `IVAO_API_KEY`,
sinon dans `secrets/ivao.json` à la racine de la suite, écrit par Paramètres › Installation › Sources et dossiers › « Clés d'API » (ou à la main : `{ "apiKey": "…" }`). Le dossier `secrets/` est exclu de git ;
la clé n'est jamais envoyée à la page ni écrite dans les données. Sans clé, les activations se saisissent à la main.

## 7. Mise à jour

**Installed from a zip archive** (the usual case): follow the step-by-step page, in four languages —
[English](tutorial/update.en.md) · [Français](tutorial/update.fr.md) · [Deutsch](tutorial/update.de.md) ·
[Español](tutorial/update.es.md). In short: close the launcher's window, unzip the new archive, copy **what is inside**
its folder (named after the new version) over the folder you already use, replace the files when asked, start the
launcher again **from your own folder**. Never start from a new folder: the pilot's state (keys, paired devices,
identity, settings) is kept in that folder, not only in `data/`, and a new folder starts like a first installation. The
copy must go to the end; if it is interrupted, do it again in the same folder. Files that a version removed are not
removed from your folder.

**A Git folder:** Settings › Administration › **Update the suite**, or `python tools/update_suite.py update` (or
`git pull --ff-only`). The **channel** is chosen in Settings › Administration: `master` (stable) or `develop` (early
bird); `python tools/update_suite.py channel develop` applies it to the repository. What to do after each version:
[VERSION.md](VERSION.md).

Then reload the pages (Ctrl+F5 if an old version stays on screen). Your data (registers, local backup, browser) is not
touched by a code update.

## 8. Désinstallation

Supprimer le dossier de l'application. Les données gardées par le navigateur s'effacent avec les données du site
(paramètres du navigateur › Confidentialité › Données des sites) — pensez à une dernière sauvegarde (☰ › Données
locales).

## Annexe — depuis une version 2

Passer sur la version 3 (`python tools/update_suite.py update`), puis
`python tools/migrate_v3.py --data-url <adresse du dépôt de données>` : `data/` est créé (clone,
ou dépôt local à relier), les données y sont rangées, puis Paramètres › Sources et dossiers › **Dossier du dépôt**.
Anciennes adresses : `CR DEFA/…` → `apps/cr/…`, `SIA XML/…` → `apps/cpco/…`, Paramétrage / Apparence / Maintenance →
`apps/settings/…`, planificateur → `apps/planner/…`, Landing → `apps/landing/…` ; page d'accueil : `index.html`.
