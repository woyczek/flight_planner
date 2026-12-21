# Install the suite on Windows, step by step

*[Version française](installation.fr.md) · [Mac and Linux](installation.mac-linux.en.md)*

This page takes you from nothing to your first flight drawn on the map. You need **no account**, **no password**, and
you **type no command**. Each step is one thing to do. After it, the page tells you what you should see, and what to do
if you do not see it.

Some steps make you wait. The page says what you will see while you wait. It gives no duration: the time depends on your
computer and on your Internet connection, and nobody has measured it yet.

## What you need

- A computer with **Windows 10 or Windows 11**. (On Mac or Linux, read [this page](installation.mac-linux.en.md)
  instead.)
- A **browser**. A browser is the program you use to visit websites: Chrome, Edge, Firefox… The suite opens in it.
  Tested with Chrome and Edge.
- An **Internet connection**.
- You may stop after any step and come back later, except in the middle of a wait.

## Step 1. Download the file

Open the download page of the project, the one you were given. Find the file whose name starts with
`xplane-web-suite-` and ends with `.zip`, for example `xplane-web-suite-6.0.0-alpha.7.zip`. Click it. Your browser
saves it, most often in the **Downloads** folder (a folder is a place where files are kept together).

A `.zip` file is a folder squeezed into one single file, like clothes pressed into a bag.

**Take this file, not the two called "Source code".** The page also lists "Source code (zip)" and "Source code
(tar.gz)": they are not the suite and will not start.

**You should see** the file in your browser’s list of downloads. If your browser asks whether to keep the file, keep
it. If you cannot find it: open **File Explorer** (the folder icon in the bar at the bottom of your screen), then
**Downloads** in the left column.

## Step 2. Unzip the file

"Unzip" means taking the folder out of its bag. In **Downloads**, **right-click** the zip file (click with the right
button of your mouse), choose **Extract All…**, then click **Extract**.

**You should see** a new folder named `xplane-web-suite-6.0.0-alpha.7` open by itself, with files and folders inside.

If you see only the zip file and a window that looks like a folder but is still called "Compressed (zipped) folder",
you opened the bag but did not take anything out: go back and choose **Extract All…**. Do not start anything from
inside the bag: the launcher of the next step would not find its other files.

## Step 3. Start the launcher

The **launcher** is the small program that starts the suite for you. In the folder you just opened, find the file called
`lancer` (Windows may hide its ending `.cmd`; its type says "Windows Command Script"). **Double-click** it (two quick
clicks with the left button).

**You should see** either a black window with white text (go to step 5), or a window from Windows asking a question
(go to step 4).

If nothing happens within a few seconds, double-click again, but only once more: two black windows would fight each
other.

## Step 4. Answer Windows, if it asks

Your file came from the Internet, so Windows may ask whether you trust it. That is Windows looking after you. The file
is the one you downloaded in step 1.

- If a window says that Windows **protected your PC**: click **More info**, then **Run anyway**.
- If a window asks whether you want to open or run this file: click **Open** or **Run**.
- If no window asks anything, go to step 5.

We have not recorded the exact words on every version of Windows. If your window says something else, tell us what
it says.

## Step 5. Wait, and leave the black window open

A black window shows lines of white text. This is the launcher at work: its lines are written in French, and the page
you are going to use follows the language of your browser. Do nothing. Let the lines go by.

**Closing this black window stops the suite.** You may click on another window, or minimise this one (the "–" button at
its top right), but do not close it while you use the suite.

**If your computer has no Python.** The suite needs a program called Python (it is the language the suite is written
in). If it is missing, the first line says "Python est introuvable : installation…" and the launcher installs it by
itself. Many lines scroll for a while: that is normal. It asks for no password.

**If the launcher could not install Python.** It then writes "Python n’a pas pu etre installe automatiquement" and a web
page opens: python.org. On that page, click **Download Python** and open the file that is downloaded. In the first
window of its installer, **tick the box "Add python.exe to PATH"** at the bottom, then click **Install Now**. When it
says it is finished, close the black window, and start again at step 3.

**You should see**, at the end of the lines, "Suite servie sur http://127.0.0.1:8000/" then "Laissez cette fenêtre
ouverte pendant l’utilisation". The suite is running.

## Step 6. Find the first page

Your browser opens by itself on a page of your own computer, whose address begins with `http://127.0.0.1:8000/frame/`.
Nothing leaves your computer to show it.

![The first page: no aeronautical base yet](img/install_1_first_screen.en.png)

**You should see** the words "Aeronautical base not built yet on this computer." and a blue button "Build a base".

If no browser opened: take the address written after "Suite servie sur" in the black window, type it in the bar at
the top of your browser and add `frame/` at its end. The number after the colon may not be 8000: if another program
already uses it, the launcher takes the next free number (8001, 8002…) and writes it in the black window.

> **Milestone: the suite is open.** If you stop here, nothing is lost. The map is the button **Map** at the top of the
> page: it opens a panel that says "No planned flight: prepare it in Fuel". The map draws a route only once a flight
> exists: that comes in step 21.
>
> ![The Map panel, before any flight](img/install_0_map.en.png)

## Step 7. Click "Build a base"

An **aeronautical base** is the list of the airfields, airspaces and beacons of a country. The suite needs it to
plan a flight, and it comes empty. Click the blue button **Build a base**.

**You should see** a new page called **Data**, with a menu "Add a country".

![The Data page, with the menu "Add a country"](img/install_2_data.en.png)

## Step 8. Choose your country

Click the menu **Add a country** and click **France (mainland and overseas)**. (Any other country in the list works
the same way.)

**You should see** the card of the country open on the right of the page (below the page on a phone). It lists the
sources of the country, which is what the button will take, and from where.

![The card of France, with the button "Build this country"](img/install_3_card.en.png)

Read it. This is the only step that makes the suite fetch something from the Internet, and the card says what, and from
which sources, before you say yes.

If the card says that a file from the SIA is "to be taken by hand": that is the more detailed source, and it needs an
account. You can leave it for later (see "To go further", at the end). The next step works without it.

## Step 9. Click "Build this country"

Click the blue button **Build this country**.

**You should see** the top of the page say "Building: …" followed by what it is doing now. The suite is reading public
sources on the Internet (among them openAIP, whose data is free for non-commercial use) and writing your base. **Wait
until the page says "Base built."** Do not close the black window, and do not close the page.

If the page tells you that a source did not answer, wait a little and click **Build this country** again.

## Step 10. Open the "Aircraft" part

The fuel plan needs to know your aircraft. Still on the **Data** page, scroll down to the line **Aircraft** and
click it to unfold it.

**You should see** a box "Aircraft: download, build, purge", with a field "ICAO types, separated by commas or
spaces", and three buttons **Download**, **Build** and **Purge**.

![The Aircraft part, unfolded](img/install_4_aircraft.en.png)

## Step 11. Type the code of your aircraft

An **ICAO type** is the short code of an aircraft model, four signs at most: `C172` for a Cessna 172, `A320` for an
Airbus A320. Click in the field and type the code of your aircraft, for example `C172`. For several, separate them with
a space.

## Step 12. Click "Download"

Click **Download**. The suite fetches the description of each type from public lists (no account). The page shows that it is working. **Wait until it has stopped working.**

## Step 13. Click "Build"

Click **Build**. **Wait until it has stopped working.** Click **Build** only after **Download** has ended: "Build" alone gives a base
without types.

If the lists do not answer for your type, you may enter the figures of your aircraft by hand, from its flight manual;
see "To go further".

## Step 14. Click "Plan a flight"

Click **Plan a flight** at the top of the page. You are back on **Pilot › Fuel**.

**You should see** the page "Fuel and level", with a **Flight** step, and no more "No aeronautical base" line.

## Step 15. Choose your aircraft

Under "Flight", click **Change** (with the magnifying glass), type your aircraft (its type, `C172`), and click it in the
list.

![The Flight step: aircraft, airfields and level](img/install_6_flight_1.en.png)

## Step 16. Type the two airfields

In **Departure** type the four letters of the airfield you leave, for example `LFPO`. In **Arrival** type the one you go
to, for example `LFRN`.

## Step 17. Type a level, then click "Next · Route"

In **Level (FL)** type a flight level: the height you fly at, in hundreds of feet. For a light aircraft, `060` is a good
first try. Then click **Next · Route**.

If your window is very wide, the five parts of the flight show on one page and there is no **Next** button: fill them
from top to bottom, and skip the "Next" clicks of steps 17 to 20.

**You should see** the **Route** step: a field "Route", and a button **Compute A → B**.

![The Route step](img/install_6_flight_2.en.png)

## Step 18. Click "Compute A → B", then "Next · Weather"

**Compute A → B** writes a straight route between your two airfields. Click it, and then click **Next · Weather**.

**You should see** the route written in the field, and its distance just under it.

## Step 19. Click "Next · Result"

On the **Weather** step, with your Internet connection, the wind is read for you. Click **Next · Result**.

![The Weather step](img/install_6_flight_3.en.png)

## Step 20. Read your result, then click "Next · Departure"

The **Result** step is your fuel plan: the fuel to put on board, the time of the flight, and where to start the descent.
Read it, then click **Next · Departure**.

![The Result step](img/install_6_flight_4.en.png)

## Step 21. Click "Start the flight"

The last step gives a summary in one card. Click **Start the flight**.

![The Departure step, with "Start the flight"](img/install_6_flight_5.en.png)

**You should see the Map open on your route.** That is your first map. You have finished.

## To go further

- **With an account at the SIA** (the French aeronautical information service; the account is free), the base of France is more detailed. On the card of France, open the SIA
  page, add "La base XML du SIA (AIXM 4.5) du cycle" to the basket, confirm the basket (it costs nothing) and download
  the file `export_xml_bd_SIA_….zip`. Leave it in your **Downloads** folder, then click **Take the downloaded file** on
  the card. The suite never sees your password.
- **A sheet by hand for an aircraft**, with the figures from your flight manual: in Fuel, under the message "No sheet:
  create one in Maintenance › Aircraft…", click **Create in Maintenance**, then **New sheet**, enter the ICAO code of
  the type and "Apply the selection". Open the sheet and fill in at least **Cruise** (speed and fuel flow) and, in **Fuel
  and operation**, the usable fuel, the taxi and the reserve; then **Save** and "Apply the selection". If you have a
  Little Navmap sheet (`.lnmperf`), "Import a file" takes it in.
- **The charts in PDF** (VAC and eAIP charts, ground plans, procedures): see "To read the PDF charts" below.
- **Your name and your language**: the cogwheel at the top of the page (**Settings**) holds your trigram (three letters that stand for you), which the
  report uses to recognise you, and the language (the suite follows your browser). The "Trigram?" pill can wait.
- **Joining an airline?** Use the link "Joining an airline? Start here" under the button of the first page.
- **Your next flights**: the "?" button at the top of the page opens the manual and the short tutorials, among them
  "Prepare a flight".
- **Already ran a version of the suite on this computer?** Your browser kept your settings and your data. If the page
  announces an access error: Settings › Where your data lives › "Cut access". To start again from a fresh computer,
  clear the site data for 127.0.0.1:8000 in your browser settings: your settings, your drafts and your waiting sends on
  this browser are then lost.

## To read the PDF charts

The base is built without anything more. For the suite to also read PDFs (VAC and eAIP charts with their calibration,
VFR points of the VAC charts, ground plans, procedures, PDF sheets), double-click once on
`installer_bibliotheques.cmd` (Mac and Linux: `sh installer_bibliotheques.sh`), answer `o` to the PDF reading (OCR is
optional), then restart the suite. Without these libraries, these charts stay unread.

## Attach a repository later

Build the aeronautical base before attaching your repository: an aircraft base built on its own is then set
aside, not erased.

## Report a defect

Tap the bug-shaped button at the top of the screen ("Report a problem or make a request"). Say what you did, what you
saw and what you expected: the first line is used as the summary. Then, on any device:

- "Open a GitHub ticket": the project’s issue page (free GitHub account) opens, already filled in; read it again and
  submit. A text that is too long is copied instead: paste it into the page.
- "Copy the report": the same text, to send it another way; its title also carries `[SOG-VIRTUAL]`, the mark of the suite.

The ticket title starts with the kind you chose in brackets (`[BUG]`, `[REQUEST]`…), then the module and your title. **The ticket is public**: put no password, no token and no personal data in
it. Screenshots are dragged into the GitHub page. The "Send" button appears only when a data repository is attached: it
writes into that repository, not to us.

## The sites contacted

List read from the code, not measured on the network: it is not exhaustive, especially for the old pages.

| Site | What for, and when |
|---|---|
| nomads.ncep.noaa.gov | Worldwide weather, when the launcher starts and then every 6 hours (see below to turn it off) |
| tiles.openfreemap.org | The base map, as soon as a map is displayed |
| s3.amazonaws.com | The terrain, with the base map |
| tiles.versatiles.org, opentopomap.org | Another base map, only if you choose it |
| nms.aim.faa.gov | The Atlantic tracks, when Fuel opens |
| aviationweather.gov | The weather of the airfields of your flight (METAR, TAF) |
| api.open-meteo.com | The winds and temperatures of your flight |
| overpass-api.de | The ground plan of an airfield, after reading its procedures |
| api.ivao.aero | Your last flight, your position, the controllers: only with your IVAO ID |
| api.vatsim.net, data.vatsim.net | The same uses on VATSIM, only with your ID |
| simbrief.com | Your last SimBrief plan, on the button; and the fuel consumptions, on the "Download" button of the aircraft |
| doc8643.icao.int (fallback: cfapps.icao.int) | The ICAO aircraft types, on the "Download" button |
| learningzone.eurocontrol.int | The performance of the types, on the "Download" button |
| www.wikidata.org, en.wikipedia.org | A type whose ICAO sheet is incomplete, on the "Download" button |
| www.aviationfanatic.com | As a last resort for a type, on the "Download" button |
| www.sia.aviation-civile.gouv.fr | The procedures of the French aerodromes (eAIP), on the "Download" and "Build" buttons and when an aerodrome’s procedures are read; in the same jobs, the list of the VAC charts of the cycle, asked once per cycle (never per aerodrome) |
| s3.openaip.net | The aeronautical base, on the "Build" button (openAIP, non-commercial licence) |
| services6.arcgis.com, aip.enaire.es, aip.dfs.de | The base for the United States, Spain or Germany, on the "Build" button |
| www.ead.eurocontrol.int | The publications of a country read through the EAD, on the "Read with the EAD" button, only with your EAD credentials |
| metar.vatsim.net, avwx.rest | Weather without the launcher; avwx.rest only with a key you entered |
| cdn.jsdelivr.net | The worldwide base of aerodromes, when an old page meets an unknown airfield |
| flotte.defa-virtual.fr | A company’s website, only if a company is set |
| api.github.com, gitlab.com, framagit.org | A company’s data repository or the updates, only if you set them |

The **old pages** contact others, sometimes as soon as they open: the Planner looks on the aircraft sites above for a
type that has no sheet here; other pages use tile.openstreetmap.org, vector.openstreetmap.org,
server.arcgisonline.com, unpkg.com, atc-bookings.vatsim.net and archive-api.open-meteo.com (taken from the code,
without checking when).
The full refresh of the types, in the old Planner, also contacts airframedb.com.

**Turn off the weather at startup**: in PowerShell, opened in the suite folder, type
`$env:SOG_NO_WEATHER_AUTO='1'; .\lancer.cmd` (Mac and Linux: `SOG_NO_WEATHER_AUTO=1 sh lancer.sh`). It stays off as long as the
suite is started this way.
