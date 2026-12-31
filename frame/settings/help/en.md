# Settings

The settings of this device (⚙ at the top of the screen): your identity, what the app shows you, how data are
exchanged, and what the device keeps offline. They stay on the device, never synchronised.

## How to use

**The status.** The screen opens on the “Status” block, with the same dot as the ⚙ button of the header (green: something
new; amber: attention). One line per thing, touch it to act: the flight in progress (to the Map), the reports to write (to the
pre-filled report), the missing trigram (to “Identity”), the aeronautical database while it is not ready (to “Data
access”), the state of the data and the exchange in use (to “Synchronisation”, or the conflicts), the launcher, “Offline” and,
on a phone, the position during a flight.

**A dot always has its sentence.** When a fold of the Settings carries a dot (yellow: attention; red: urgent), its summary says what is wrong in place of its frequency (“Data access: the token expires in 4 days”) and the card at fault carries the same dot before its title; the ⚙ of the header says the same in its title. A token does not warn before 5 days of its expiry: yellow from 5 to 2 days, red the day before; once expired, the sentence is red at the top of the Settings and under the header, until it is renewed.

**The groups.** At the Discovery level, the screen shows seven cards at most, one under the other: Identity, Data
access, Synchronisation (when it is used), Usages, the Offline data, the Backup (when no exchange is ticked: the device then holds the only copy), Level, Design and About. The weather key, the Little Navmap sheets and the computer access come at the Everyday level. At the Everyday and Full levels the screen is ranged **by frequency of use**: always visible, the “Status” block, the display (usage level, design) and the device’s airline; what is used now and then is folded, with its frequency on the right: Data (once a month), Synchronisation (when something is wrong), Device; Administration is a “›” row that opens its own page (with “← Settings” to come back); what is used only once is at the very bottom, folded, under “Getting started” (identity, access, create or join an airline); “About” closes the screen. Touch a folded title to open it. A group that needs attention (a warning,
an error, or the card an amber status line leads to) opens by itself, with an amber dot; a line of the “Status” block
opens the group of its card. A group opened by hand stays open while the page is open. The cards of circumstance (V2
settings found, configuration received, joining resume) come first, at every level, and go once dealt with. A card
opened by its address (the “Offline data” button of the “Join the airline” assistant, for instance) is shown alone,
whatever the level; “← Settings” goes back to the list.

**Your identity.** In “Identity”, type your trigram and your IVAO VID, VATSIM CID and SimBrief IDs, then “Save”. The
tools use them to prefill; with several users, the trigram is needed. The “Home airfield” (the one you fly from most often) stays on this device, never synchronised: pick it from the list, only a known airfield is kept; its single effect is to prepare the data of its country in the background (no account needed); emptying it removes no data. The list of proposed airfields is that of OurAirports (public domain), shipped with the suite; a code that is neither in this list nor in your base is not kept; the country is never guessed from the first letters of the code.

**The level.** “Level” chooses what the menu shows: Discovery, Everyday or Full. Three lines: the chosen level is open with its sentence, the two others are folded with theirs (touch beside the name to read one without choosing); the round box chooses. On the sentence of the chosen level, the “Menu:” tooltip says which tools it shows; a hidden tool stays reachable by its address.

**The language.** “Language” chooses the language of the whole suite: Automatic (the browser’s), Français, English, Deutsch or Español. The choice applies to every screen and the screen reloads at once. It belongs to THIS address of the browser: localhost and 127.0.0.1 are two separate spaces, each keeping its own language.

**The design.** “Design” shows one thumbnail per look — Standard, Cabinet, Rugged — and the tone: Automatic (as the
system), Day or Night. One tap applies it at once, on this device only. A design reserved for the computer does not
apply on a phone: the card says which one is shown instead, and its thumbnail is marked; touching a thumbnail replaces
that choice.

**The spacing.** “Spacing” sets the density: Comfortable (the finger target, 44 px) or Compact (28 px, more lines on screen; the text keeps its size). It is a choice of the device, never a detection: it applies at once, only on a screen 760 px wide or more; below that the line is not drawn and nothing changes. The welcome card offers it once, after its note.

**The usages.** The sentence at the top of “Usages” says how data are exchanged. With no box ticked you are “Alone on
this device”: nothing goes elsewhere. Tick “Alone, on several devices” or “Several users (git data repository)” to
exchange. On a workstation served by the launcher, the app already reads and writes the launcher’s `data/` folder, even
with no box ticked; an exchange usage also shares it through git.

**Data access.** On a phone or on the website, set in “Data access” the repository (account/repository), the branch and
your personal token, then “Test” and “Save”. On a workstation served by the launcher there is no token; while `data/` is
not a git repository, the card opens the door to fetch or take it over; its remote repository is set in the
“Administration” card (see “A git repository for data/”). On the launcher’s computer, the “Data access” card starts with a “Data repository:” line giving the address and branch of the remote repository: the screen does not wait for it (the launcher may take several seconds to read it), the line shows “…” then its value, without moving; what depends on the repository (the “Remote repository” panel of Administration, for example) appears when it arrives. A request limit that lasts may come from the token: the repository counts requests per user of the token, and a project token often serves several devices. One token per device, or a renewed token, lifts it.

**The GitHub token expiry.** GitHub does not give a page the expiry date: a line of the “Status” block asks you for it, and the optional field “This token expires on” of the “Access” card keeps it. It stays on this device (never in the repository) and you are warned 5 days before, as with GitLab, the date being said “declared”. A token without expiry is told with the box “This token does not expire”: the line goes away. “Cut access” forgets the date.

**No access and no launcher, no bases.** A device with no access set and no launcher — the website opened on a phone
for the first time, for instance — has neither the aeronautical base (airspaces, airfields, beacons) nor the aircraft
base: “Offline data” says so. Two ways in: set the access to the data repository, even without ticking an exchange (it
then only reads the bases); or, on a workstation with the launcher, give your home airfield (Settings › Identity › “Home airfield”): the country of that airfield is built alone, without a button; another country is built when a flight asks for it (the “Add” button, followed by the country), and Maintenance › Data stays the full control (the other devices then receive the bases through synchronisation). Three distinct states when the base is missing: the status block says “Aeronautical database loading…” (the read is not over: wait) and “Aeronautical database not published” (the access works, nothing is published in the repository); with no access set it says nothing (a device never set up is not in error): the screen that needs the base, Fuel for example, says it is missing (set the access above; an app added to the home screen has its own storage, nothing you set in Safari is there).

**Synchronisation.** The “Synchronisation” card is the summary of what has not left yet: at the top, one count per kind (aircraft sheets, missions, flights, fleet; “Other” only when there is
something), then the last success, the network and the last error. A folded list per kind gives what is waiting: the readable title (for example “Sheet A320 Navy”, “Flight LFPO → LFBO of 3/11”), the date,
✕ for a deletion and, if there is one, the error that holds the queue; seven items visible at most, “… and n more” for the rest. With the workstation’s launcher, “changed here” (not yet saved in the
data) and “to send” (saved, not yet sent) are added. “Send everything” sends and receives at once; otherwise synchronisation runs by itself at start, every 10 minutes online and when the network comes
back. The card appears as soon as an exchange is ticked or something is waiting. Below it, one line says what has just left (“Sent at 18:04: Aircraft sheets: 2 · Missions: 1”, with “of which 1 refused” if any); unfolded, it gives the files one by one by their readable title, the refusals first with the reason the transport gave, seven at most. It is the last synchronisation that sent something: a pass with nothing to send leaves it as it was, and nothing is said before the first send. On a workstation with a launcher, two lines say **how long the synchronisation took**: the last one and **the longest of today** (kept on this device), in seconds, step by step (settle, commit, receive, push…), with the number of git commands and what was sent (“8 s — commit 1 s · receive 2 s · push 4 s · 12 git commands (1 s) · 38 Ko sent”); a shorter pass does not replace the longest, another day clears it.

**Stopped sending.** When personal-use data (a base whose licence forbids it) is among the pending changes, the publication guard of the launcher stops the sending of this computer: nothing has left, flights and sheets included. The “Synchronisation” card says so (“Sending stopped: personal-use data are among the pending changes. Nothing was sent.”), with a note, and, on this computer only, offers “Remove the base from the pending changes”. The button does nothing by itself: it reads the plan, opens a question that names the zones concerned and says that the files stay on this computer, nothing is deleted, and that the previous state is kept on this computer and never sent; only on your agreement does it remove the base from the sending, and this gesture sends nothing: sending follows as usual, automatically if the exchange is ticked, or with “Send everything”. If the list changed in the meantime it reads it again and asks again; if a synchronisation is running it says to try again. A paired device has no such button: the gesture is made on the launcher’s computer.

**The backup.** Alone on this device, “Back up” puts in a file your data, your missions and your drafts, never a token nor a path of the workstation: it is the only copy. The card says the last backup (the date, and what V3 wrote: the missions, the reports and the drafts; what comes from the old pages is said “From the old pages”) and what changed since. The missions of the index database (even over 2 MiB) are in the file, without the reason of an unavailability; restoring only ADDS what is missing, never overwrites or deletes, and does not create a missions database that does not exist yet on the device. The reports of the old pages (V2) are in the file too; restoring does not put them back (they stay in it: keep the file). The reports of V3 are documents, restored with the others. If the missions database does not exist on the device, the question says so: those missions are not restored, they stay in the file. It is offered at every level when no exchange is ticked, and at the Full level only when one is (the data are then also in the repository). At the Discovery level it has only “Back up” and “Restore a backup…” (enough to take a new device up again); “Replace from a file…”, the only one that overwrites, comes from the Everyday level. Under the buttons, the archives from before a replacement (the last 3) are listed, one row each: date and hour, number of files, and on the right the export symbol (its name says which archive it is) — so that none is lost with the note that followed the replacement. “Restore a backup…” adds what is missing here and overwrites nothing; “Replace from a file…” first erases what is on the device, except what the backup does not contain: without identity, the device’s trigram and access stay; with another trigram, it replaces this one and the question says so.

**Empty the repository copies.** When something looks odd, “Empty the repository copies” (the “Device” group, and a line of the “Status” block leads to it) empties the copies of the repository files that the device can read again, then reads them again. It says the figures first, asks one question, and sends what waits first. Never your waiting sends, your profile (trigram, access), your settings, your drafts or your documents. With no network, or if the repository does not answer, nothing is emptied: the device would keep no bases until the network came back.

**Reset everything on this device.** To go back to the first start: “Reset everything” (the “Device” group, under “Empty the repository copies”) erases the profile, the settings, the documents and the copies kept on this device, then restarts the page on the tutorial. The window says what leaves and what stays (the data of the workstation), opens on “Cancel”, and its red button only acts on a finger or a mouse of the person. Offline, or with sends waiting, nothing is erased. On a paired device the workstation is asked to forget it; if it does not answer, the window says so and you remove the device in Maintenance › Connected devices. On an address shared with other sites (github.io), only what the suite wrote there is erased.

**Offline data.** Each published zone has its row: its state on this device, its cycle and its size. “Keep offline”
downloads it whole (preferably on Wi-Fi); “Free” gives the space back. With the launcher, a line “On this workstation (launcher)” says what the local data of the workstation weigh, the charts the launcher keeps included; it is read-only, and absent without a launcher. Sizes are written everywhere in the same units (KiB, MiB, GiB).

**Keep my base up to date automatically.** A box of the “Offline data” card, ticked at first and kept per device (never synchronised). Unticked: your base is updated only at your request, and a newer cycle is no longer flagged. The data you keep stays usable. The day’s weather and NAT tracks do not depend on this box.

**The launcher’s jobs.** On the workstation that has a launcher, a card (in « Device ») says what the launcher is doing now: each job on two lines — what and for how long (« Base · Update (fr) — 2 min »), then who asked, from which screen and why (« You (ABC), Fuel · for the Auto level »). A third line only appears for an anomaly (stop requested, no answer; orange) or an explanation (« cannot be cut: … », « Set aside: … »; grey). The cross of a clean job opens a question that says what the stop leaves behind; the one of a job that can only stop between two steps asks for the stop at once; a job that cannot be cut has none. « Cancel all » appears from two jobs and says what stays. The « Launcher jobs » line of the « State » card gives the count (« 4 running · 2 waiting »). The card exists on the workstation only, never from a paired device. While a job runs, the pill of the header says it in one line with its count and a thin progress line (“Procedures · Build — 117 of 141”); on a phone it is the band under the header, which gives way to any warning already there. Touching it opens the “State” card of Settings, which draws the jobs with “Stop”; “resumed” shows when a job restarts after a launcher restart or a gesture, until its count moves. A job that fails keeps the pill orange until the detail has been opened; the end of a job is noted once, with the count found (“Charts · Read: finished — 2,062 charts read.”; “unread” is added only when the job itself publishes a count of failed reads).

## The weather key

METAR works without a key. TAF, on a device without a launcher (phone, website), needs a personal and free avwx.rest
key: “Create a key on avwx.rest ↗” opens the provider’s page. Paste it in “Weather key (TAF, avwx.rest)”, then “Save”;
“Test” asks for the TAF of an airfield, “Erase” removes it. The key stays on this device only (kept with your identity: it survives closing the browser), never in the repository
nor in a backup, and is never shown again. On a workstation served by the launcher it is not needed: the launcher
provides the TAF.

## Little Navmap sheets

On a workstation served by the launcher, the "Little Navmap sheets (.lnmperf)" card exports your performance sheets
to the .lnmperf files of a folder. The JSON sheet is the only source: choose the folder (Little Navmap’s is offered
when found), "Save", then "Export the sheets" whenever you want; nothing happens in the background. A sheet without a
file gets one, a changed sheet rewrites its own; a file changed in Little Navmap, or coming from Little Navmap alone,
is never taken silently nor overwritten: the card lists it, and it is imported through Aircraft › "Import a file",
which shows the sheet before writing it. A file is never deleted: the file of a removed sheet goes to the `_removed`
subfolder. "Stop" cuts the link. Sheets missing a value that Little Navmap requires are listed and not written. On a
phone, Fuel downloads the sheet as a .lnmperf file.

## The airline’s API keys

On a workstation served by the launcher, at the Full level, the “Airline API keys (IVAO, EAD Basic)” button of the “Administration”
card unfolds the setting of the IVAO API key: it stays in the launcher’s `secrets/` folder, never in the browser nor in
the data. “Test” checks that IVAO answers; “Erase” removes it.

Under the IVAO key, the “EAD Basic (EUROCONTROL)” block takes the user name and password of your EAD Basic account: you give them once to this computer’s launcher (`secrets/` folder), which keeps them; the page never shows them again, it only says whether they are saved and when. It is a personal account, to be created by you on the EUROCONTROL website, not a company key. They are used by “Read the procedures of …” (one aerodrome per gesture) and, in Data, by “Update” and “Read with the EAD”. EAD Basic is a demonstration tool with non-operational data, to be used for simulation only (the warning stays displayed). “Erase” removes them from the launcher. A refused login or password suspends the EAD access for 24 h: check them before saving.

<a id="settings-ivao-app"></a>Under the EAD Basic block, a link leads to the “IVAO application (pilots’ sign-in)” assistant (the card of the same name, “Administration” group, or `#settings?card=ivaoapp`). It lets pilots sign in to IVAO through the airline’s relay or this workstation; its secret stays in the launcher (`secrets/` folder), never in the page or in the data.

1. Open the IVAO page that the assistant shows (`https://developers.ivao.aero/create`; an IVAO account is required).
2. Fill in the form: Name = the airline’s name; App Type = Third Party; Active = Enabled.
3. Click “+ Add Redirect URL” once for each return address the assistant lists, and paste it without changing it (“Copy” gives it exactly).
4. Click Submit, then copy the Client ID and the Client Secret that IVAO shows into the assistant.

The launcher writes the Client ID and the Client Secret to `secrets/ivao_oauth.json`: you edit no file, and the page never shows them again (it only says whether the application is saved, and when). “Test” reaches IVAO’s OpenID discovery document; “Erase” removes the application. The application’s API key (`secrets/ivao.json`) is another setting: a new application’s key is carried over into “IVAO key”.

## The tablet next to the simulator

<a id="settings-lan-access"></a>You fly on the computer (X-Plane) and want the map on a tablet or a phone: on the computer served by the launcher,
“Computer access” opens the Pilot application to devices of the same local network (or start `lancer.cmd --lan`).

1. **Open to devices of the local network**: the card shows the address to open on the device, its QR code and a
   8-digit pairing code. Windows may ask to allow Python: accept for private networks only.
2. On the tablet, scan the QR code with the camera (or type the address), then enter the code. It is asked only
   **once per device**.
3. The tablet then sees the computer’s data, the simulator’s position in the flight badge, and “Launcher on
   <computer>” at the top.

- **Trusted network only**: everything goes over http, unencrypted. At home, yes; on public or hotel wifi, never.
- Access closes with the launcher, or with “Close access”. A paired device stays paired; “Forget the devices” asks
  them all for a code again (a lost tablet, for instance).
- On the tablet, the application does not work offline and does not use its GPS: the browser grants them only over
  https. The position comes from the computer’s simulator.
- A code works only once and lasts 10 minutes: “New code” gives another. 5 wrong codes from one device: a
  one-minute wait; 30 in an hour: pairing closes until the next “New code”. “Forget”, next to a device (with its pairing
  date, in UTC), removes that one only.
- Only the computer’s main address is opened; the others (VPN, virtual machines) only through “Open them too”. An
  address that cannot open is named in the card; the launcher’s window says why.

## A git repository for data/

**GitHub or GitLab?** It is not a setting: the provider is read from the remote repository’s address and shown at the top of “Administration › Remote repository of data/”; the “Data access” card leads there.

On a workstation served by the launcher, at the Full level, the “Remote repository of data/” button of the
“Administration” card shows the remote repository of `data/`: its address and its branch. To set or change it, type the address (`git@host:account/repo.git` or `https://…`, with no password or token
in it): “Check” says whether the repository answers, “Save” sets it. Towards another address than the configured one, a Yes / No window opens on the computer, not in the page: the card says so before the click; answer it (it may be behind other windows), then come back. Refused, closed or already open: the card gives the reason and `data/` stays as it is. This is on purpose: a malicious page must not be able to send your data elsewhere. Nothing blocks: a repository that does not answer is
only reported.

- **Access to the repository** is set on the computer: an SSH key for a `git@…` address, credentials stored in Git for
  an `https://…` address.
- **The provider** of a configuration is chosen (github or gitlab), never guessed; the panel only reads the remote repository’s address (GitHub, gitlab.com, framagit.org, or a self-hosted GitLab that the device’s configuration names with the same host; otherwise “Provider not recognised”). At the top of the panel, “Provider: GitLab · project group/project” (the project is a link to its page); for GitLab, the “Pilots’ tokens” link leads to the creation of the welcome tokens; for GitHub, the panel suggests entering the address of a GitLab project, because welcoming by project token needs one. The page only suggests: changing the repository goes, as always, through the launcher’s Yes / No window. The exported configuration always carries the provider (github or gitlab; an unknown repository is refused, never exported as “other”), and the pilot’s side opens on it. An old configuration without a provider is accepted only for github.com. Without a launcher, a GitLab configuration is applied on the device like a GitHub one.
- **Several users through git** need this remote repository: without it, the “Several users” box leads nowhere, and
  the “Usages” card says so.
- **This workstation’s data missing or without git**: the “Data access” card opens a door, at every level. This workstation’s data is not part of the code repository; it becomes its own git repository, linked to the data repository. Type the address of the data
  repository, and if needed a username and a password or token (never kept by the page; “Remember” hands them to Git on
  this computer). Without data on this workstation, “Fetch the data” clones it; with data that is not in a git repository, “Take this workstation’s data into this repository” links it to the repository. The card follows the work and reads the state again at
  the end; a failure is explained, nothing is lost.
- **Rewritten repository history** (for instance to purge big files from it): this computer’s synchronisation then
  refuses any merge and says so; nothing is lost. Here, « Take up the new history » first shows what will leave (your
  commits, the data files carried over), asks, keeps the old state in a local reference, carries your data files onto
  the new history, then synchronises. A file outside the synchronised data is never sent again.

## Creating an account and a token

<a id="settings-github-token"></a>**GitHub account and token (pilot).** No GitHub account yet? Create one, then create your token for the data repository.

1. Go to https://github.com/signup, verify the email address, choose a simple username.
2. Give that name to the administrator: they invite you to the data repository.
3. Accept the invitation received by email (https://github.com/<repository>/invitations).

**A user’s repository** (GitHub does not allow a fine-grained token limited to it): a “classic” token.

1. Sign in to GitHub with the account invited to the repository.
2. Open https://github.com/settings/tokens/new?scopes=repo&description=SOG%20Pilote (a “classic” token, already prefilled; or: your avatar › “Settings” › “Developer settings” › “Personal access tokens” › “Tokens (classic)” › “Generate new token (classic)”).
3. “Note”: SOG Pilot.
4. “Expiration”: “Custom”, in one year.
5. “Select scopes”: “repo” only (already ticked).
6. “Generate token”, then copy it at once: GitHub shows it only once.
7. Paste it in “Personal token”. Never send it in a message.

This classic token opens all the repositories of your account: if that account has others, create a GitHub account dedicated to flying instead.

**An organisation’s repository**: a fine-grained token.

1. Sign in to GitHub with the account that has access to the repository.
2. Open https://github.com/settings/personal-access-tokens/new.
3. “Token name”: SOG Pilot.
4. “Expiration”: “Custom”, in one year.
5. “Resource owner”: the organisation.
6. “Repository access”: “Only select repositories”, then the repository.
7. “Permissions” › “Repository permissions” › “Contents”: “Read and write” (“Metadata” in read-only comes by itself).
8. “Generate token”, then copy it at once: GitHub shows it only once.
9. Paste it in “Personal token”. Never send it in a message.

When it expires, create another one the same way. The organisation must accept fine-grained tokens (organisation settings › Personal access tokens).

<a id="settings-gitlab-pilot-token"></a>**A pilot’s token on GitLab, by hand (administrator).** One project token per pilot; with the launcher, “Create their token” (the “Pilots’ tokens” screen) creates it for you.

1. Open the project’s access tokens page (Settings › Access tokens).
2. “Token name”: the pilot’s trigram.
3. “Expiration date”: 90 days advised, 365 at most, never without a date.
4. “Role”: Developer.
5. “Scopes”: api, nothing else.
6. Click “Create project access token”, then copy the token at once: GitLab shows it only once.
7. Check that the data branch lets Developers push (Settings › Repository › Protected branches: “Allowed to push and merge” = “Developers + Maintainers”, force push off), otherwise writes fail with a 403 error.

To withdraw a pilot’s access: Settings › Access tokens › Revoke, on the line of their trigram.

## Configuring a pilot

**Preparing the configuration (administrator).** In the “Administration” card (“Full” level), “Add a pilot” prepares a pilot’s configuration (see “Add a pilot (administrator)” below). It gives **three forms of the same configuration**: the file sog-config-<TRI>.json, the link and its QR code; send whichever you like. The pilot scans the QR code with their phone’s camera: it opens the link, which leads to the assistant. They contain the airline, the data repository, the trigram and the token how-to, never a token or a secret; the repository’s owner (user or organisation) is noted there, it decides which token to create. For a GitHub repository, first invite the pilot’s GitHub name on the repository, with the Write right (the link leads to the repository’s collaborators page).

**Joining the airline (pilot).** The QR code (scanned with the phone’s camera: it opens the link), the link, “Join the airline…” (“Data access” card: the assistant without a configuration asks you to paste the link received, or to choose the file) and the third card of the first-start tutorial open the “Join the airline” assistant, one screen per step: the
configuration received; the account (create it if needed, with the sign-up link) and the username; the invitation to
accept; the token, step by step (classic for a user’s repository, fine-grained for an organisation’s); the token pasted
and tested; the network IDs; and last “Finish and synchronise”, then the offline data. Ticked boxes stay on the device:
a settings card offers to resume where you left off. The “Join the airline” tutorial follows the same steps.

**Joining for a GitLab project (pilot).** When the configuration you received is a GitLab project, you create nothing: no account, no invitation, no token. The assistant has only three screens: the configuration read (airline, project), then “Paste the token” — paste the token the administrator sent you apart (never in the link); your trigram is read from the configuration, you do not type it — then “Finish and synchronise”. Your VID, CID and SimBrief identifiers are filled in later in Settings › Identity. Before accepting the token, the app asks GitLab what kind of token it is. A personal token (it works for all your projects) gives a question: prefer the project token asked from the administrator; if you answer “No”, nothing is saved. A token without an expiry date (or more than a year away), or with more rights than needed, is flagged with a warning line, without blocking you. The “Data access” card says the same of a personal token, without a question: alone with your own repository, a personal token is the right one.

**Nothing more than the file.** Only what the configuration holds is set, and the access is saved only once the token is
tested; “Test” says what is wrong: invitation not accepted yet, token copied wrongly or expired, token without the right
on the contents. A classic token opens all the repositories of the account: for a user’s repository, a GitHub account
dedicated to flying is advised. A file in another format is refused with a message. The airline is written to the
repository only if it has none yet. On a workstation whose data/ already follows this repository, the assistant skips
the account and the token. Without a launcher, the app reaches a GitHub repository or a project on a GitLab instance
(gitlab.com): paste the project’s address (https://gitlab.com/group/project) and the project access token the
administrator gave you; the token is sent to that instance only. When the received configuration or the device’s access is a GitLab project, the “Data access” card expects the project’s address and describes the project token (Developer role, `write_repository`).

## Administration

**The administration pages.** At the “Full” level (“Level” card), the “Administration” card, below “About”, gathers the
administration and test pages, **one button per page**, each with a sentence; at the other levels it does not appear, and
nothing of the administrator’s is on the other cards. In the app: the “Map threshold tuning” button (`#maps?tune=1`, read only on a phone; it opens the tuning page: for each map element and each mode, the zooms where it appears, saved for the airline, `airline/map_profiles.json`; a mode you never saved takes the thresholds of a tuned mode, and the page says so; the map’s “Complexity” slider only shifts the zoom), back by the back arrow; the “Flight zone limit” button, which unfolds a box
“Show the edge line of the flight zone limit” (saved at once for the airline, with the thresholds, in `airline/map_profiles.json`,
key `edge`; the edge line is shown until you set it); the “Runway thresholds on the map” button, which unfolds a list from 8 to 16: the zoom from which the map draws the runway thresholds (saved at once for the airline, same file, key `runwayZoom`; 11 until you set it); the “Costs and maintenance” button, which unfolds the airline’s default values: the interval of the quick inspection and of the major one (in hours), the currency (chosen in a list), the hourly cost, the fuel price (per litre or per kilo) and the density of jet fuel and of avgas; each value is saved when you leave its field, for the whole airline; an empty field has no default value (for a density, the greyed value is the one the suite uses), the aircraft type’s sheet always comes first, and changing the currency converts nothing; the “Add a pilot” button (see below);
on a workstation served by the launcher, the “Remote repository of data/” and “Airline API keys (IVAO, EAD Basic)” buttons, which
unfold their setting (see “A git repository for data/” and “The airline’s API keys”); the roadmap (`#roadmap`, which opens on “Plan”: a total “n capabilities delivered of m”, an orange box that counts the questions to frame (each one written on a line, at touch), six folded blocs (Flight, Base, Missions, Analyses, Team, Frame) with their “n delivered of m”, at most 7 lines per function (in progress, announced, to frame, then delivered); a capability in progress, announced or to frame, and a delivered one that has an open card, carry a temperature, Cold, Warm or Hot: a touch on its line opens it as three 44 px buttons and a comment (“why this temperature”), written by the launcher in `organisation/PRIORITES.json` or, without a launcher, kept on the device (“not sent”); 7 hot capabilities at most, the eighth is off with its cause written under it; “Priorities” shows the hot capabilities first (open), then the six blocs folded in the order of the plan, then the cold ones (folded), the bugs under their capability, an amendment under each card); the acceptance list (`#recette`): one functional test per delivered card, with “Passed”, “Failed” and a comment (required for a failure), written by the launcher in `organisation/RECETTE.json`; a defect already known says “in progress, do not retest”; a second tab “To decide (n)” puts the points to decide as multiple-choice with a free field (answers written by the launcher in `organisation/DECISIONS_REPONSES.json`; without a launcher, on the phone, or on a computer whose launcher has no `organisation/` folder, the answers and the verdicts leave through the data repository, and the computer that has that folder adds them to its files without a gesture, the most recent one winning (“from the phone”), an entry dated more than 5 min ahead being ignored and counted; an answer or a verdict that does not leave says so by a notification, with its reason); a tab “Readers to fix (n)”, there when there are remarks on the readers, lists them one line each (the file, the remark, “Expected: …” and, when it applies, “Blocks: …”) with two gestures, “Taken into account” and “Delivered again”, written like the answer to a point to decide; the line stays until it is resolved (closed by the relay once the delivery has been seen), and the number on the tab counts those not delivered again yet; each section says at its head what it asks: to try, to decide, to fix; and the diagnostics of the “About” card.

**The administrator’s assistant.** The “Administrator’s assistant” button (“Administration” card, or the address `#settings?card=assistant`) takes the administrator by the hand: six steps, in order, each with its state read from the installation (done, to do, optional, unknown), a sentence and a button to the card that sets the step. The first step to do has the coloured button. The data repository (a remote repository for data/ and, for GitLab, your administrator token on this workstation), the airline (its name, in the Website module; your trigram is in Settings › Identity), the aeronautical base (at least one published zone), the first pilot (“Add a pilot”), then, optional, the devices and the keys (IVAO, EAD). The state of the installation, as the frame gives it, is at the bottom. The assistant writes nothing: each button opens the card that already exists.

**Add a pilot (administrator).** At the “Full” level, the “Add a pilot” button of the “Administration” card (where the export is possible) prepares everything for a pilot who has nothing yet. Type their trigram, their name if you want to greet them, the language of the message and the published app’s address, then “Prepare”: you get the file, the link and the QR code (three forms of the same configuration), your steps, and a message ready to copy, in the chosen language. For a GitLab repository, your steps are: create the pilot’s project token (one per pilot, name = their trigram, role Developer, scope `api`, expiry date 90 days advised and 365 at most, never without a date), copy it at once (GitLab shows it only once), check that the data branch lets Developers push, and know how to revoke (Settings › Access tokens › Revoke). With the launcher, “Create their token” opens the “Pilots’ tokens” screen with the trigram already typed: the launcher creates the token with the administrator’s; the steps by hand stay folded below. Without a launcher, they are open. **Send the token apart from the message** (another channel, or paste it in front of the pilot): it is never in the link or in the message. For a GitHub repository, the steps are the export’s.

<a id="settings-sources"></a>**Data sources.** The “Data sources” button (`#sources`, Full level) lists the sources of aeronautical data the suite uses, considers or has set aside: for each, what it gives, its licence, its status and a link that opens in a new tab; for those that change with each AIRAC cycle (SIA, VAC, eAIP, CIFP), the link is the one of the cycle in force, written at the top of the screen. The screen downloads nothing. Under the button of the Administration card, the absolute address of the screen, to open or bookmark (“Copy the link”). It replaces the data laboratory, removed on 28 October 2026.

**The benches, on a workstation.** Served by the launcher, they only open on a workstation with a launcher (elsewhere
they are named without a link); paths relative to the root of the suite: `frame/aerodb/bench.html` and `frame/aerodb/offline_bench.html` (aeronautical base, online and offline),
`frame/store/test/` (data layer, against the fake GitHub) and `modules/maps/test/render.html` (map rendering).

**The V2 pages.** No button in this card any more: every page of the old version (Settings › Maintenance, First launch, map studio…) is kept in the “Old pages (V2)” screen (`#legacy`), the last entry of each application’s navigation column, at the Full level.

## Good to know

- **IVAO account**: the « IVAO account » card links this device to your IVAO account through the airline’s relay (or
  the workstation’s launcher): « Sign in to IVAO » opens IVAO’s page, then comes back here. The relay keeps the airline
  application’s secret; your token stays on this device, renewed by itself, never in a backup. « Unlink » erases it and asks IVAO
  to withdraw the access; if IVAO cannot, the suite tells you to withdraw it in your IVAO account. Without an IVAO
  application set, the button is off and the card says where it is missing: on this workstation, Administration › « IVAO
  application » sets it (it gives the return address to declare at IVAO); on the relay, the administrator sets it.
- **Devices**: one screen, Maintenance › « Devices », for every pilot’s device, whether it comes from the local network
  or the airline’s relay (when the launcher runs as the relay, behind the NAS’s reverse proxy, in https). A pilot pairs
  each device once with an 8-digit code the administrator asks for there for their trigram (once, 10 minutes, on either
  channel); their writes are signed with that trigram. Each row says the device’s channel; a device paired with the
  console’s code says « console code », and « Name » sets a trigram on it. A lost device, or all those of a pilot who
  leaves, are revoked there.
- **Update the suite** (Administration, with the launcher): choose a channel — stable, pre-releases, or development
  follow-up —, “Check” says what would change without touching anything, then “Update” (after a question). Never a step back;
  refused if files of the suite were changed on this computer, and while a job of the Data module or a synchronisation runs
  (try again once it is over). The data are not touched. The version taken is the one the suite’s repository announces: its
  tags are not signed, the trust is the same as an update made by hand with git. It is the one “Check” showed: if the
  channel changed meanwhile, nothing is written and the panel asks to check again.
  Then close the launcher’s window and run
  lancer.cmd again.
- **Folders of this computer** (Administration, with the launcher): where the suite, the data, the downloads, Little
  Navmap’s databases and sheets are on this computer, the path read only and where it comes from; “Open” shows the folder
  in the file explorer. A path is changed where it says, never here; X-Plane is unknown to the launcher.
- **Sites the suite can contact** (Administration, with the launcher): the websites the suite’s pages are allowed to call,
  read only, sorted by origin (the code, the configuration, each module, the tool pages, the ones you added), each in a closed fold that says how many websites it holds (only « Added by you » is open), all over https; a website
  the launcher calls in place of the page is marked "goes through the launcher". A website is removed in Maintenance,
  never here.
  A last fold, “Read by the launcher”, says what the launcher reads by itself, what each website is for and when it is read (automatically, when a flight needs it, when a screen that the line names opens, or at your request).

<!-- generated:launcher-sites:begin (tools/help_sites.py --write ; do not edit by hand) -->
<!-- generated:launcher-sites:end -->
- **Pilots' tokens (GitLab)**: in the Maintenance application, on the launcher’s computer, « Pilots' tokens » creates
  one project access token per pilot (named after the trigram, Developer role, one year at most) and revokes it. After
  « Create the token », the screen shows only that token, at the top: copy it at once (it will not be shown again), with
  what to tell the pilot and the link to their message (« Add a pilot »); the « Existing tokens » list is folded below,
  the new one there « created just now ». The launcher uses the administrator’s token there, which it never shows: a personal access token of your
  GitLab account (Preferences › Access tokens), scope api, with an expiry (one year at most), this account being
  Maintainer or Owner of the project. Paste it in « Administrator’s token », under the list; « Test the administrator’s
  token » says the account, its role, its scopes and its expiry; the block’s title says whether a token is set (its date, the
  instance, the project, the time of the last test), never its value. A refusal of GitLab is said by its cause: token refused
  (missing, expired or without api), account that is not Maintainer, project not found. The data branch must be protected,
  open to the Developer role and without force push (on gitlab.com the default branch is reserved to Maintainers): the screen checks it, and « Open the
  branch to Developers » does it after a question, asked too before the first token. A pilot whose token is refused
  writing reads « the project’s branch main is not open to Developers ».
- **Token expiry (GitLab)**: the « Existing tokens » list says, for each token, « expires on … · in 12 days » (nothing before 5 days, amber from 5 to 2 days, red the day before, « expired on … » once the date is past); the date is read from GitLab each time the screen opens, nothing of it is kept. On the launcher’s computer, the « Status » block of Settings says « 2 pilot tokens expire soon (nearest: …) »: the number and the nearest date, read at most once a day, never a name. For its own token, the device keeps only the expiry date GitLab gives (never the token), reads it again at most once a day, says it in the « Status » block and, under 5 days (red the day before; once expired, the sentence is at the top of Settings and under the header), once a day in a notification. A refused token is said « expired on … » only when that known date is past: GitLab answers an expired, a revoked and an unknown token the same way. With GitHub, no date is read (the browser cannot read the header that carries it).
- **The token**: on github.com, a fine-grained token, on the data repository only, “Contents” read and write, 90 days
  at most; on GitLab, a project access token (one per pilot, named after the trigram), created by the administrator. It
  is never shown again; never paste it in a message.
- **Your settings stay after the browser is closed**: the identity, the token and the weather key are kept in the same place
  on the device, never synchronised nor in a backup. If Safari made you lose them anyway (it clears the storage of a site
  that is little used), add the app to the Home Screen: it is better kept there. The diagnostics (“Copy”) say whether the
  browser promised not to clear (`storage.persisted`).
- **Cut access**: erases the token from this device; your pending writes stay and will leave once access is set again.
  Lost or stolen phone: also delete the token at the host (github.com, gitlab.com…).
- **V2 settings**: if this browser was already used for V2, the “V2 settings found” card offers once to take over your
  identity and your access.
- **About**: links to this help and to the roadmap (what is delivered, in progress, planned), then the
  diagnostics, folded: transport, last sync, errors, repository tree, reference bases and aeronautical base, line by
  line; “Copy” puts it all on the clipboard, to paste in your message to report a problem. The token is
  never in it.

**The airline.** At the “Full” level (or through #settings?card=company), the “Airline” card lists the airlines of data/airline/index.json and “Personal”: the name, the code, the networks (IVAO, VATSIM, off-line) and the number of aircraft in the fleet. The card is titled “This device’s airline”: a list of radio buttons, one line per airline (the name, the code, the kind said in words — “Commercial”, “SO squadron” or “Personal” —, the networks and the fleet). Touching a line makes it the current airline of this device (the choice is per device): only the radio buttons change, the list is not redrawn. While the frame cannot yet save this choice, the buttons are grey and the card says so. Under the list, the sheet of the chosen airline (the others have none), open: the **kind** (two radio buttons, a sentence each) then the **mission families** (one box per family: the acronym and the name), ticked from the kind while nothing has been ticked; ticking or unticking writes themes.json, at least one family stays ticked. **Add a family** (an acronym of 2 to 8 letters or digits, a name of 1 to 40 characters; eight at most; a free **letter** is proposed to number the family’s reports, refused with its reasons when a family of the table, M, D, X or another added family already has it; a family added before the letters gets a free letter proposed, written only when you set it) and **Add a series** (a family of the list, a name; twenty per family): the name typed in the language of the screen is copied into the four languages; the family or series is removed with “Remove”. Three gestures follow, in this order: “Create an airline” opens an **assistant on the same screen**: the **Identity** step (the name; the code, proposed from the name and editable, 2 to 8 lower-case letters or digits, never one already taken; the **kind**, Commercial or SO squadron, Commercial preselected; the networks), then the **Flight families** step (the kind’s own, ticked in advance: untick what you do not fly; nothing is written for the families if you do not touch them), then the **Fleet** step (“Fleet · 2 aircraft”: search a type in the sheets base, type the registration, “Add the aircraft”; “Remove”; “Later” if you prefer to add the aircraft from Aircraft), then the **Summary** in words (“Rennes Motoculture · Commercial · IVAO · 1 family · 2 aircraft”). “Back” keeps everything typed. **Nothing is written before “Create the airline”**: then the settings, the (empty) fleet and, last, the entry in the list (an airline is listed only when complete); an existing file is never overwritten. If the creation is interrupted, the message says what is done and “Resume” finishes without overwriting anything. At the end, “Fly for this airline” chooses it and opens Missions. If the code typed already has its folder but the airline is missing from the list, the assistant says so and offers **“Take this airline back”**: it goes back into the list, nothing else is written. Twenty airlines at most; everything read from data/airline/ is treated as untrusted text. “Join an airline” opens another assistant: paste the “Fleet” page of the airline’s website (or “Read the clipboard”), then “Read the page”; the screen shows **what was read** (“4 aircraft · 3 operators”), the name and code proposed, the kind (“SO squadron” by default), the networks and the address of the site (optional, https) **before anything is written**; “Join” then writes the settings, the fleet read and, last, the entry in the list. The “what was read” step also says **how many missions of the registry are already at this code** (“Registry: 2 missions already at this code”), and follows the code you type. An airline already in the list is not joined again: its fleet is refreshed by the paste of the airline website screen. On the launcher’s computer, while your airline is still at the root of data/airline/, the card offers to **migrate** it: an optional code (proposed from the name), “See what would be done” (the name, the folder data/airline/<code>/, the files and their size, the fleet that will be empty there), then “Migrate to “<code>””. Nothing is deleted or overwritten: the current files stay in place as a copy. In the sheet: with no kind every family is ticked in advance and the sheet asks you to choose the kind; a commercial airline has the Commercial family (cargo, passengers, empty leg, VIP, training, transit, test flights), a squadron the sixteen military families. “Personal” (every family) has nothing to set.

<!-- fr: d1056521b72b -->
