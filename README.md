# Special Ops Virtual Suite — X-Plane Web Suite

*Published by **ASR — Aeronautics Software Resources**, a French non-profit association (“Aviate, Source, Release”).*

> ### 👉 New here? Start with the installation tutorial
>
> **[Installation tutorial (English)](docs/tutorial/installation.en.md)** · **[Tutoriel d'installation (français)](docs/tutorial/installation.fr.md)**
>
> One gesture per step, with screenshots: from the download to your first flight drawn on the map. No account, no command (Windows).
> For offline reading, the same tutorial in HTML is in the downloaded folder:
> `docs/tutorial/installation.en.html` · `docs/tutorial/installation.fr.html`.

Mission reports, reporting, flight preparation (fuel, SIA charts), Centre missions, and the pilot **“My Missions”** page: web pages that run **on your own computer**, in your browser. No account required, no complicated installation.

## SO Group Virtual — Concise Project Overview

**SO Group Virtual (Virtual Special Operation Group) is an integrated suite for planning, preparing, documenting and analysing virtual flight operations.** It connects pilots and an operations centre through a shared workflow, from the initial mission brief to the final debrief.

The suite supports civil protection, humanitarian, transport and defence scenarios across **16 mission families**, including medical evacuation, firefighting, search and rescue, airlift, air-to-air refuelling and reconnaissance.

Its main capabilities include:

- **Operational planning:** match missions with pilot availability, aircraft capabilities, simulator compatibility and fleet location.
- **Mission preparation:** create detailed briefs, coordinated exercises and tailored maps using French SIA aeronautical data.
- **Flight planning:** prepare routes, inspect terrain and airspace profiles, and estimate fuel requirements.
- **Assisted reporting:** reuse mission information, import flight plans and capture flight milestones through IVAO or VATSIM tracking.
- **Activity analysis:** review mission outcomes, fleet and crew activity, and landing performance.

A shared pilot profile, four interface languages and connected tools reduce repeated data entry. The suite currently runs locally in a browser, with file-based data storage, backups and optional Git synchronisation between users.

**The project gives virtual flying a structured operational purpose: coordinated missions, practical preparation and measurable outcomes.**

## Getting started (one-time setup)

**Follow the [installation tutorial](docs/tutorial/installation.en.md)** ([français](docs/tutorial/installation.fr.md)):
every step is detailed, one at a time, with screenshots. In short:

1. **Download the file**: take the release file `xplane-web-suite-<version>.zip` (not the "Source code" archives), then
   extract it wherever you want (Documents, etc.).
   *(With Git: `git clone https://framagit.org/asr/flight_planner.git`.)*

2. **Launch it**:
   - **Windows**: double-click **`lancer.cmd`**;
   - **macOS**: double-click **`lancer.command`** (Terminal opens);
   - **Linux**: open a terminal in the folder and run **`sh lancer.sh`** (macOS too, if you prefer a terminal).

   The launcher installs Python if required, starts the suite, and opens your browser on it.

   On a Mac, the first double-click may be refused (« cannot be opened because Apple cannot check it for malicious software »): a file that came from the Internet is held back by macOS. Open **System Settings › Privacy & Security**, scroll down to the message about `lancer.command`, click **Open Anyway**, and confirm; on an older macOS, right-click the file, choose **Open**, then **Open** again. Do this only if you took the archive from the company's official link, and only for this file. This is asked once. If the file does not open at all (the archive lost its « executable » mark), use `sh lancer.command` in a terminal.

3. **In the browser**: a welcome card opens over the Fuel screen (language, trigram, home airfield, all optional).
   There is nothing to build or download first: the airfields of the world, a list of aircraft and example sheets come
   with the suite, and the fuel plan works at once; the aeronautical base of a country (airspaces, airways, beacons)
   fills in as the suite is used, from public sources, without an account. The
   [installation tutorial](docs/tutorial/installation.en.md) takes every gesture in turn.

On subsequent launches, simply run `lancer.cmd` / `lancer.sh`, leave its window open while using the suite, and close it when you want to stop it.

## Data

SO group data (fleet, missions, logs, etc.) is stored in a **private repository**, located in the `data/` folder. The launcher retrieves it when its address is configured (details in [INSTALL.md](docs/INSTALL.md)).

Do not have access yet? Request **a data package by email** and place the `.zip` archive next to `lancer.cmd` and relaunch the suite.

Without the data package, the suite starts with a small set of sample data.

## Browser

Use **Chrome** or **Edge**. **Brave** also works with one additional setting (folder access): see  
[docs/INSTALL.md](docs/INSTALL.md#brave).

Firefox and Safari can display the pages, but do not support direct saving to folders.

## Documentation

Everything is available in [docs/](docs/README.md): the [installation tutorial](docs/tutorial/installation.en.md), detailed installation instructions, user and administrator manuals, operations manual, and [release notes](docs/VERSION.md).

## Folder structure

| Folder / file | Contents |
|---|---|
| `lancer.cmd`, `lancer.sh` | launchers (Windows, macOS / Linux) |
| `index.html` | home page |
| `apps/` | application pages |
| `shared/`, `assets/`, `AircraftDB/` | shared code and resources |
| `config/` | suite configuration (pages, themes, sources, version) |
| `data/` | your data (private repository, not included in the download) |
| `docs/` | documentation |
| `examples/` | sample data (used when `data/` is absent) |
| `tools/` | maintenance tools |
| `repository_tree` | compatibility relay for older versions (update checks), temporary — nothing to do here |
