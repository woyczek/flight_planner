# My flights

All your past flights in one place, one line per flight, from the most recent to the oldest: your reports, the
airline website’s log and your IVAO or VATSIM connections, with no duplicates.

## How to use

<a id="flightlog-totals"></a>**The totals.** At the top, three boxes: the number of flights, the block hours and the flights that do not have a
report yet, for the chosen period. Just below, « Activity » sums up the same period: folded, the aircraft flown the most, your exercises and their touches, this month and last month; opened, the hours by month (a sentence, then twelve bars at most, the current month hatched), then your flights by month, by aircraft and by type (the hours and the touches of each). Tap one of these lines to limit the list of flights. The touches come from the landing files of the workstation or from the one chosen in « More »; the full stop that ends an exercise is never counted as a touch. Each exercise leads to the debriefing of its flight (›). Without a landing file, no touches and no exercises; an unreadable file, or flights without a UTC time, are said on one line.

<a id="flightlog-fleet"></a>**The aircraft status.** Folded under « Activity »: for each aircraft of your airline’s fleet, the aerodrome where it is (that of its last report, or that of the website when the website shows it elsewhere at a later date, marked « (website) »), the fuel on board noted in that report, its hours flown and the time before its next check when the sheet of the type gives the threshold. « No check recorded »: the threshold is passed, but no check is noted to count from. Opened, it shows the map of the aerodromes; what is not known is said (« fuel unknown », « no flight recorded »); tap a mark to highlight its aircraft; the rows are ordered by aerodrome. The map background comes from the Internet (OpenFreeMap), asked only when the map is on screen; offline, a plain background with the outlines of the countries.

<a id="flightlog-tracks"></a>**The tracks of your measured flights.** The map of the aircraft status (on a phone, unfold its “Map” line) shows the tracks the Fuel Phase Monitor recorded in X-Plane, darker or brighter the higher the altitude. Choose an aircraft and a period above it (30 days, 7 days, this year, all). For an area, move or zoom the map background that comes from the Internet: the list keeps only the flights on screen. Unfold the list and tap a flight, or its track on the map: it stands out and its profile opens, the altitude along the route; tap it again to close it. An aircraft outside the fleet is marked “(not in the fleet)”.

<a id="flightlog-tracks-tilted"></a>**The tilted view.** The “3D” button on the map shows the tracks tilted: a curtain goes from the ground up to the altitude of the flight, and the page says by how much the heights are magnified. The needle marked “N” points north. The view is fixed and is drawn without the Internet map background too; “2D” gives the map back.

<a id="flightlog-tracks-journals"></a>**The journals.** The Fuel Phase Monitor is the suite’s script for X-Plane (FlyWithLua) that writes a journal of each flight: phases, fuel, position, altitude. These journals are on the simulator computer: with the launcher on that computer, the page reads them in the X-Plane Output folder. Elsewhere it says so, and “Choose journals” opens FuelPhaseMonitor files you have copied; the folder button next to the choices opens others. The tracks are neither saved nor sent.

<a id="flightlog-filters"></a>**The filters.** Choose the period (7 days, 31 days, 1 year, all), search for a callsign, a type, a registration, an
airfield, a mission or a report number (the search runs on Enter or when you leave the field), or tick “Without report” to see only the flights waiting for one. Your choices
stay on the device: at the next visit a chip recalls them ("1 year · LFRS ✕") and removes them in one tap. A "—"
instead of the block time: a report without times.

<a id="flightlog-list"></a>**The list.** One line per flight: the date and, below it, the departure time in UTC when it is known ("09:30Z"; nothing for a report without times or for a website-log line, whose time zone is not known), the callsign, the route and the block time; when you fly for more than one airline, the airline of each report. An orange dot marks a flight
without a report. On a computer, the line also shows the aircraft and the report number.

<a id="flightlog-detail"></a>**The details of a flight.** Touch a line to unfold it: where the flight comes from (report, website log, IVAO or
VATSIM network), its time, the aircraft, the mission and the notes. A flight made on an aircraft of the airline’s fleet also gives its
cost: the block hours times the hourly cost, plus the fuel used times its price, computed as on the aircraft’s sheet (without the
maintenance, which belongs to the aircraft). "at least" says that a part is missing, and why. Nothing is given for a personal flight
or one of another airline, nor when the airline has set neither an hourly cost nor a fuel price.

<a id="flightlog-debrief"></a>**The flight debriefing.** A flight whose report kept the Fuel Phase Monitor measures offers
“Flight debriefing” in its detail: the landing found in the landing files, and the fuel burnt. Under the fuel, “Phases and fuel”: one
box per phase of the flight (taxi, take-off, climb, cruise, descent, approach, landing) with its time, then the detail by phase, time
and fuel, folded on a phone. “at least” marks a phase part of which has no known flow; “Other phases” carries the fuel outside these
seven, so that the table makes the total. Last, the altitude along the track, when the report kept the track. A report kept before
the phases has no such part.

<a id="flightlog-report"></a>**Writing or opening the report.** On a flight without one, “Write the report” opens a new report, already filled in
with this flight — date, aircraft, callsign, airfields — and a suggested mission family. On a flight that has one,
“Open the report” opens it again for editing.

<a id="flightlog-current"></a>**The current flight.** A flight started in Fuel (“Start the flight”) and not yet reported appears at the top, “In
progress — started at hh:mm” (a diversion is flagged), even before the website log knows it. “Write the report” opens
the report, which offers this flight first; once the report is saved, the line disappears.

<a id="flightlog-more"></a>**More.** Unfold “More” to export the filtered list as CSV (spreadsheet) or read your IVAO and VATSIM connections again.

## Where the flights come from

- **Your reports**: those you have written, including those of the full suite. A report of the full suite opens in the
  full suite.
- **The website log**: your rows of the airline’s “Log des vols”, taken over by the Website module (pasting, or reading
  by the launcher).
- **The network**: your IVAO and VATSIM connections of the last seven days (IDs set in ⚙). They are shown, never saved
  as flights.
- **No duplicates**: the same flight (same date, same callsign, same registration) appears only once. The report comes
  before the log, the log before the network; a report without hours takes the block time from the log. Two flights of the same day with the same aircraft (a round trip) stay two lines: a
  report covers only one line of the log or the network, in the order of the day's flights.

## Special cases

- **Offline**: the reports and the log already received are shown; the network waits for the connection.
- **No launcher**: IVAO and VATSIM can only be read again through the launcher of a computer.
- **No trigram**: set it (⚙); it is what picks your reports and your rows of the log.

<!-- fr: 57b886c6be2d -->
