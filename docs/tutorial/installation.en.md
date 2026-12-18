# Install the SOG suite (test version)

*[Version française](installation.fr.md)*

**Take the file xplane-web-suite-6.0.0-alpha.6.zip, not the "Source code" archive of the tag.**

## What you need

- A computer running **Windows** 10 or 11, with **Chrome or Edge**: one of the two is required, because the aeronautical
  base is built in it. On **Mac**, the launcher and the libraries are provided, but installation with a Homebrew Python
  is not yet confirmed on a Mac: tell us what you see.
- On **Linux**, the launcher (`lancer.sh`) is provided with **Python 3.11 to 3.14**: if it is missing, it offers to
  install it through your distribution's package manager (apt, dnf, pacman or zypper), with your administrator
  password. The base is built in **Chrome, Chromium or Edge**, found at their usual locations (the distribution's
  package, `/opt`, snap); a Flatpak version is not found. This is **provided, not yet confirmed**: tell us what you
  see.
- An Internet connection to install and to build the base. No duration is promised: it depends on the countries you
  choose and on your connection.
- No account to start with. For detailed France: your SIA account (free).

## Install

1. Unzip the file wherever you like (right-click, "Extract All"). You get the folder
   `xplane-web-suite-6.0.0-alpha.6`.
2. In that folder, double-click `lancer.cmd` (Mac and Linux: in a terminal opened in that folder, `sh lancer.sh`).
   The launcher installs Python if it is missing,
   starts the suite and opens your browser on `http://127.0.0.1:8000/frame/`. Leave its window open: closing it
   stops the suite. If Windows asks for confirmation for a file that came from the Internet, accept.

## The first screen

The suite opens on **Pilot › Fuel**. The archive holds no data: in a new browser, the screen says so ("No aeronautical
base on this computer."). The language follows the browser; to change it: cogwheel (**Settings**) › **Display** ›
**Language**. The "Trigram?" pill can wait.

Have you already run a version of the suite on this computer? Your browser has kept your settings and your data. If the
screen announces an access error: Settings › Where your data lives › “Cut access”. To start again from a fresh
computer, clear the site data for 127.0.0.1:8000 in your browser settings: your settings, your drafts and your waiting
sends on this browser are then lost.

## Build a base

1. On the Fuel screen, tap **"Build a base"**: the **Data** screen opens.
2. In **"Add a country"**, choose for example **France**: its card opens.
3. **Without an account**, tap **"Build this country"**: the base comes from public sources, including openAIP
   (non-commercial licence); it is less detailed than with the official publications.
4. **With your SIA account**, for detailed France: on the card, open the SIA page, add "La base XML du SIA (AIXM 4.5) du
   cycle" to the basket, confirm the basket and download the file `export_xml_bd_SIA_….zip`. Leave it in your
   Downloads folder, then tap "Take the downloaded file": the launcher takes it from that folder. The suite never sees
   your password. If the SIA export is already in your Downloads folder, the suite takes it first.
5. The screen shows **"Base built."** when it is done. Before leaving it, prepare your aircraft.

## An aircraft

The quote needs to know your aircraft. With the network, on the **Data** screen:

1. Scroll down to **Aircraft** and unfold the line.
2. In "ICAO types, separated by commas or spaces", enter the code or codes of your aircraft (for example
   `C172`).
3. Tap **"Download"** and wait until it ends, then **"Build"**. "Build" alone gives a base without types. If the ICAO
   list of types does not answer, the fallback is a PDF, which needs the libraries (see "To read the PDF charts").
4. Tap **"Plan a flight"**, at the top of the screen, and choose your type: Fuel shows it as "published type".

**Or a sheet by hand**, with the values from your flight manual: in Fuel, under the message "No sheet: create one in
Maintenance › Aircraft…", tap **"Create in Maintenance"**, then **"New sheet"**, enter the ICAO code of the type
and "Apply the selection". Open the sheet, fill in at least **Cruise** (TAS and fuel flow) and, in **Fuel and
operation**, the usable fuel, the taxi and the reserve; **"Save"**, then "Apply the selection". If you have a Little
Navmap sheet (`.lnmperf`), "Import a file" takes it in.

## A first flight in five steps

Go back to **Pilot › Fuel**.

1. **Flight**: "Change" to choose your aircraft, then the departure, the arrival (ICAO codes) and the level.
2. **Route**: enter it, or tap "Compute A → B".
3. **Weather**: with the network, the wind is taken for you; otherwise enter it.
4. **Result**: the block fuel, the leg, the time and the start of descent. This is your quote.
5. **Departure**: "Start the flight". The **Map** opens on your route.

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

- "Open a GitHub ticket": the project's issue page (free GitHub account) opens, already filled in; read it again and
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
| www.sia.aviation-civile.gouv.fr | The procedures of the French aerodromes (eAIP), on the "Download" and "Build" buttons and when an aerodrome's procedures are read; in the same jobs, the list of the VAC charts of the cycle, asked once per cycle (never per aerodrome) |
| s3.openaip.net | The aeronautical base, on the "Build" button (openAIP, non-commercial licence) |
| services6.arcgis.com, aip.enaire.es, aip.dfs.de | The base for the United States, Spain or Germany, on the "Build" button |
| www.ead.eurocontrol.int | The publications of a country read through the EAD, on the "Read with the EAD" button, only with your EAD credentials |
| metar.vatsim.net, avwx.rest | Weather without the launcher; avwx.rest only with a key you entered |
| cdn.jsdelivr.net | The worldwide base of aerodromes, when an old page meets an unknown airfield |
| flotte.defa-virtual.fr | A company's website, only if a company is set |
| api.github.com, gitlab.com, framagit.org | A company's data repository or the updates, only if you set them |

The **old pages** contact others, sometimes as soon as they open: the Planner looks on the aircraft sites above for a
type that has no sheet here; other pages use tile.openstreetmap.org, vector.openstreetmap.org,
server.arcgisonline.com, unpkg.com, atc-bookings.vatsim.net and archive-api.open-meteo.com (taken from the code,
without checking when).
The full refresh of the types, in the old Planner, also contacts airframedb.com.

**Turn off the weather at startup**: in PowerShell, opened in the suite folder, type
`$env:SOG_NO_WEATHER_AUTO='1'; .\lancer.cmd` (Mac and Linux: `SOG_NO_WEATHER_AUTO=1 sh lancer.sh`). It stays off as long as the
suite is started this way.
