<!-- Fichier produit par frame/help/build_help.py : ne pas le modifier, modifier les sources (modules/<id>/help/). -->

# Pilot — manual

The Pilot application gathers the tools to prepare and follow a flight: fuel and level, map, report, my flights,
hand-off to the airline website. It works on a phone as on a computer, with or without network.

## First start

- **The verbs.** On a phone, the bottom bar gives five entries: Prepare, Map, Weather, Report, Flights. Touch an already
  selected tab again when it groups several screens: a small list opens above it (Prepare: Fuel and Performance sheets). On a
  screen, each tool is a verb of the left column. A tool’s address (`#fuel`, `#report`…) is enough to come back to it.
  Settings are the ⚙ button of the header. The application’s name, top left, opens the list of applications: Pilot, Company (the airline’s missions) and, at the Full level, Maintenance (the same
  plane in red); a tap switches to it.
- **See the demo.** On the first card of the tutorial, “See the demo” sets an example flight (from Toulouse to Bordeaux) as the flight in progress of this device and opens Fuel on it: the quote, the map and the profile, with no account and no setting. The flight stays on this device: it is never sent, and a flight that arrives from the repository replaces it. “New flight” clears it. The tutorial is not finished: it comes back at the next start.
- **Your identity.** In ⚙ Settings, set your trigram and your IVAO, VATSIM and SimBrief IDs: the tools use them to
  prefill.
- **The level.** Also in Settings, "Level" chooses what the menu shows: Discovery, Everyday or Full. A hidden tool stays
  reachable by its address.
- **Help.** Each tool has a folded "How to use" panel below its content; the ? button of the header (on a phone as on a screen) opens
  this manual at the chapter of the screen you are on.
- **The status, on the ⚙ button.** In the header, the ⚙ button carries a dot: green when something is waiting for you (a
  flight started, a report to write), amber (on a phone) when something needs attention: no trigram, pending writes,
  conflicts, a synchronisation error, offline. Settings open on the "Status" block, which gives the detail: the flight in
  progress (touch to go to the Map), the reports still to write for your past flights (touch to open the report,
  pre-filled), the missing trigram (touch to set it), the state of the data (last synchronisation, pending writes, the
  exchange in use), the aeronautical database while it is not ready, the launcher, "Offline" when there is no network, the share of the 24-hour weather quota used (Open-Meteo forecasts), the end of the AIRAC cycle when the published aeronautical database or procedures are behind the
  cycle in force and,
  on a phone, the source of the position during a flight. On a phone the header is reduced to the name, the ? button and the
  ⚙ button. If the workstation’s launcher disappears while the page is open, a notification says it once (“Launcher not answering”), then “The launcher is answering again.” when it is back.
- **Full screen.** On the map (the fixed-view tools), a round button at the bottom of the column of buttons over the map hides
  the header and the bottom bar to give the map all the room; the same button or Escape bring them back.
- **Phone in landscape.** Turned on its side, the phone puts the bottom bar as a rail of icons at the left (the same five
  entries; a second touch on Prepare opens its tools at the right of the rail), keeps the header, lays the map’s data block as a
  column at the right (touch its first line, or drag it to the left, to widen or narrow it) and gives the map the whole height
  that remains. In full screen the column stays.

## Data and synchronisation

- **Position and track of the flight.** With the « several users » use, the actual position and the track of your current
  flight (one point per nautical mile or per minute, to about 100 m) are shared with the group and stay in the repository’s
  history; they never go to an outside service without a gesture of yours.
- **Offline first.** Everything you do is kept on the device and works without network.
- **Alone on this device.** With no exchange ticked in Settings, nothing goes elsewhere: export the device backup (one
  file) from time to time, it is the only copy.
- **Several devices, or several users.** Tick the usage in Settings and set the access (GitHub repository and personal
  token, or a workstation’s launcher). Your writes leave together at synchronisation: at start, every 10 minutes
  online, or with the status button at the top of the screen.
- **Conflicts.** A file changed here and elsewhere at the same time keeps its newest version; the other one stays
  available (status button, then "Conflicts") and can be taken back; "Seen" takes a conflict off the list and the count, "Mark
  all as seen" does it for all of them at once.
- **The launcher asks before sending what deletes.** On the launcher’s workstation, a pass that would send the **deletion** of a tracked file, or **more than twenty files changed by hand**, stops and asks you: a window lists the files, with « Send » (they go to every pilot, deletions included), « Put back as in the repository » (the tracked files get their repository state back; a new file is never deleted) or « Later » (nothing is sent, the list is not asked again until it changes). Additions and modifications go on alone, as before. Under the three buttons, « Throw everything away and take the repository » puts every tracked file back as in the repository, after showing you what would be lost; it never deletes or overwrites an untracked file, and the old state stays kept in the workstation’s local repository. A paired device is never asked: the answer belongs to the workstation. « Put back as in the repository » first keeps your changes in the workstation’s local repository. At the « Synchronise » gesture, rebuilding a whole zone of the aeronautical base (more than twenty files) also raises the question.

## Report a problem or make a request

In Help, "Report a problem or make a request": pick a kind (bug, regression, ergonomics, performance, request), write a title and what happened (5,000 signs); the screen you came from, the size, the design, the language and the version are noted by themselves (never flight data or keys) and can be unticked. On the ergonomist’s workstation the report is written at once to the suite’s reports file, with up to three screenshots (they stay on that workstation, nothing is published); on any other device it goes to the company repository with the next grouped send, with no e-mail. On a device without a launcher (a phone, the published site), up to three photos or screenshots can be chosen or pasted (Ctrl+V; the sentence that says so is not shown on a touch screen): each shows as a thumbnail with its “×” before the send, a fourth is not attached and a notification says so, and each photo is reduced on the device (1,600 px, GPS position removed) before it goes to the repository, readable by the company’s pilots. When a workstation’s launcher does not answer or is too old, the “Choose files…” button stays shown, off, with its cause. One tap or click on the thumbnail of an attached screenshot, or on the workstation of a pilot’s photo, opens it large (never beyond its real size); “×”, Escape or a tap beside it closes it. "My reports", under the form, is the list: one search field (accents and capitals ignored, each word as the start of a word; the words found are highlighted), then, on the ergonomist’s workstation, the groups Now, Next, Later and To sort, seven rows each ("Show the next n" for the rest); the search also shows the matching cards of the Roadmap, with the number of linked reports. A row gives the kind, the title, the state in words, tinted when it says something ("Card SOG-nnnn" in blue, "Done · SOG-nnnn" in green, "Refused" in red; "sent", "read by the ergonomist" or "No card" stay neutral; on the workstation a report "not sent" is yellow: it leaves at the next opening of this screen; a pilot’s report still to take over says "to check" in yellow), the date, the screen and the priority. A row opens the sheet of the report in the same screen ("← My reports" or the browser’s Back return to the list, the draft of the form is kept): the noted context, the text, the linked card ("Open in the Roadmap") and the ergonomist’s answer; on the workstation, the priority — the severity (Blocking, Annoying, Minor) and the frequency (Always, Often, Rarely), your own choice, from which the group follows: Now = Blocking, or Annoying and Always; Next = Annoying and Often, or Minor and Always; Later = the rest — and the comments (5,000 signs, "Add"). A pilot sees the last ten reports of this device, their state, the linked card and the answer, with no priority and no comment. Without access the report stays on the device ("not sent") and leaves when access is back.

<!-- chapter: fuel -->
# Fuel and level

Prepare the fuel of a flight and choose its level: an aircraft, a route, a level, and the quote comes out — taxi,
trip fuel, reserve, block fuel, flight time and top of descent.

![The Fuel quote: the Result at step 4, with block fuel, trip fuel, time and top of descent](manual/img/fuel-quote.en.png)

## How to use

<a id="fuel-quote"></a>Preparation follows five steps, in the order a flight is prepared:
**1 Flight, 2 Route, 3 Weather, 4 Result, 5 Departure**. On a phone, the top bar shows one step at a time (touch a number
to go to it, “Next” at the bottom of each step); on a wide screen, the five steps are one below the other. Everything is
recomputed at each change: correct the route, and the weather, the quote and the wind follow, with no button to press.
The result (block fuel, trip fuel, time, top of descent) stays visible at the bottom of the screen at every step, with
where the wind comes from (“wind: METAR LFRS”, “wind: ICON forecast FL060”, “wind typed”). On a phone this bar takes three lines: the context
(“FA50 · F-GXXX · Block · FL060→090→110→070 · wind ARPEGE FL060”: the aircraft of the quote first, “type estimate” when no sheet serves, and a tap on it opens the aircraft choice; then the fuel unit, “lb · lb/h”; in full when the line is touched), the block fuel, then three tiles “Trip”,
“Time” and “TOD” (top of descent). The screen always opens on the “Quote” tab; the sheets open with the “Sheets” tab. A ✓ marks a completed step.
Levels are written the same way everywhere: as FL from 5,000 ft up (FL060), in feet below (3,500 ft).

**The mission.** A flight prepared from a mission carries, at the top of the screen, the chip "Mission <ID>": it opens the mission sheet over the step (the risks first, then the summary, the objectives, the teams and the zones, each on the map), without leaving the step; the cross closes it.

**Points imposed by the mission.** The rendezvous, the target and the source (water scooping) of a mission are imposed points of the route: in the list of points they read "imposed by the mission" and cannot be moved up, down or removed; if the route text loses one, it is put back when you leave the field. The other points (transit) are yours: add or remove your own freely between them.

**New flight.** The "New flight" button at the top of the screen clears the flight being prepared (departure, arrival, route, procedures, level, OFP), after a question if it already carries something or is started; the aircraft stays. Changing an aerodrome for one more than 150 NM away, or changing both departure and arrival, also makes a new pair: the route, procedures and OFP of the previous flight are cleared, and the screen says so. A nearby aerodrome (a correction) only replaces the old one in the route.

<a id="fuel-step-1"></a>**1 Flight.** The aircraft comes first in the step: nothing is computed without it. The departure, the arrival and the alternate (ICAO codes), the flight date if you want the forecast (TAF)
rather than the observation, the aircraft and the cruise level (as a flight level); “Auto”, next to the level, takes the one that burns the least fuel on the route among the levels of the semicircular rule (up to the sheet’s ceiling), says “auto” and the flight time under the field, and follows it when the route, the aircraft or the wind change — until you type a level. When “Auto” is off, the line under the level says why: without a sheet of the aircraft (a type estimate), “Create the sheet” opens its creation; if the sheet exists but lacks a field (the cruise true airspeed, the cruise fuel flow), the phrase names that field as the sheet screen writes it and “Complete the sheet” opens that sheet on it. The quote does the same when either is missing. No speed is invented: without a true airspeed read (sheet, table, catalogue, SimBrief, estimate) there is no quote and no flight time; the navigation plan keeps the distances and tracks, its times “—”, and the ICAO message is not copied while the speed is missing. Under each code a fixed line gives the aerodrome’s name for checking (“LFPO — Paris-Orly”; “unknown” when the code matches nothing). “⇄”, between departure and arrival, swaps them: it is a new pair of aerodromes, so the route, procedures and OFP of the outbound flight are cleared. From two characters, a code, the start of a name, a town or a country (“LFP”, “orly”, “stockholm”, “sweden”, “usa”), the field offers at most seven aerodromes: ↑ ↓ to choose, Enter to confirm, Esc to close, or a tap; the list closes when you leave the field, and typing the whole code by hand always works. A helipad is found too, by its list code (“LF418”) or its name. The name can be typed in full (“toulouse”): only a chosen or typed code reaches the route, and a field left without a choice goes back to the saved aerodrome. The flight date (entered in the device’s local time) is a single value, kept in the current flight: the quote’s weather (the aerodromes’ TAF, winds and temperatures aloft) is read at that date, the Map’s ETA starts from it while the flight has not started, and Weather’s slider starts from it; empty means now. The aircraft fits on one line: the
chosen aircraft, its registration, its callsign and where it comes from. A new flight takes the last aircraft chosen on this device; with none
chosen, the quote waits. “Change”, right after the aircraft, opens the search (the last chosen first): type a
sheet, a registration, a callsign or a type. The results come in this order: your performance sheets, the airline’s
aircraft (its fleet, then those known from its logbook), the published types, and last the code as typed. An airline
aircraft takes its own sheet if it has one, otherwise its type’s, otherwise an estimate of the type — the quote then
marks it “approximate”. The chosen registration and callsign follow the flight through to the report. A French registration the suite does not know (“F-BHHH”) is looked up in the French register when you leave the field, never while you type (meanwhile, “Searching the French register…”): with Enter, each type of the database that matches gives a “French register” line of the list; with Tab or a tap elsewhere, the line under the field says the same (“Take F-BHHH”, or “Which type?” and one button per type) and the field keeps the text; the choice puts the aircraft in the flight and keeps it in your “Personal” airline (never in an airline’s fleet), where the field finds it again, marked “personal”. With no type recognised, the register line and “Create F-BHHH — Company › Fleet”; with no register on this workstation, “French register not deposited on this workstation.” once, with the link to Data. On the phone, the register published in the data repository answers. The “Cruise” line
says where the fuel flow comes from; read from the sheet’s RPM / fuel flow table, it says the two RPM rows and, when the table has several altitudes, the two curves the level is interpolated between ("2400 rpm between 2300 and 2500 rpm, between the curves of 4000 and 8000 ft"). The table is used only when two of its rows with a flow frame the cruise RPM (or one row is at that RPM): otherwise the cruise flow typed in the sheet counts, never the nearest row stretched.

Next to the date, the “+30” clock sets the flight 30 min from now (rounded to 5 min; each press adds 30 min) and “Now”
goes back to the current time: the aerodrome weather (the TAF if it covers that time) and the winds aloft are read again
at once.

<a id="fuel-theme"></a>**Family and series.** Under the date, "Family" and "Series" say what you are going to do: a cargo flight, a passenger flight, a test flight, a SAR mission… Optional, they are filled by the mission you prepare and offer only your airline’s families (a commercial airline: CAT · Commercial air transport). The report takes them and can change them: forgotten here, they are chosen there.

<a id="fuel-step-2"></a>**2 Route.** Type the route in the “Route” field (Enter confirms it), always visible: the points, the airways and the A direct leg is flown by compass: its distance and course are those of the rhumb line, the straight line of the map. When a direct by compass is more than 2 % longer than the great circle (a long trip in a single leg), a line under the route says so: add intermediate points, for instance with "Compute A → B". Each point of the list can carry a time on area (⏱, in minutes): the quote counts it, one line per point, at the sheet’s holding flow (else at the cruise of the point’s level), and the times of the following points shift accordingly. Prepared from a mission, the time on area of its points is taken; a range ("5 to 40 min") counts its maximum by default, and you change the value; a duration the mission writes otherwise is said ("duration not read").
levels, as in a flight plan (“LFBO/32L TOU UN460 NTS/F280 LFRN/28”). You can also paste an ICAO flight plan or the list of an
OFP there. When you leave the field, the route is tidied up: in capitals on one line, without DCT or speed-level groups,
the departure and the arrival at the ends, a level change written “/F280” after the point where it starts. Airways stay
written (the quote follows the points). Unknown points stay in place and are reported just below; coordinates are
written the ICAO way (“4530N00030E”). The next line gives the distance and the true track, and where they come from (the
route, the SimBrief OFP). If the route does not resolve, “Type them by hand” opens the two fields. With your SimBrief ID
set (⚙), “Last SimBrief OFP” takes the route, the level, the mean wind and the aircraft of your last plan in one go.

<a id="fuel-route-help"></a>**Help with typing the route.** In the “Route” field, a list opens under the word you are writing, from the first letter, and also on an empty word (after a space): seven lines at most, which say what can be written there. ↑ and ↓ choose a line, Enter or a tap writes it where the cursor is, Escape closes the list. After a point, the list is headed “After TOU, nearest first”: the aerodromes, navaids, points and VFR reporting points around the previous point, each with its magnetic bearing and its distance from it; the airways that pass through that point are there too, with where they lead, and an airway once written offers its exits (“Exits of UN460 from TOU”). The letters typed filter the list: the exact ident first, then those that begin that way, then, from two letters on, the names. At the very start of the route, the line “Departure SIDs (3)” opens the list of the SIDs of the departure aerodrome; the SIDs and STARs of both aerodromes are offered by their names. **Speed and level.** The list offers the speed first (“Speed first: N0120, K0220 or M078”), then the level, joined to it, starting with those of the prepared flight, and says what the group means (“flight level 80”, “altitude 3500 ft”, “visual”). After a point, “/ speed and level” attaches the group to that point (“change at TOU”); a “/” typed just after a line taken sticks to the point. Flight rules are chosen the same way: “IFR + speed and level” before “IFR only”, “visual rules from here”, and “direct to the next point”, which is not offered between two points given as coordinates or by bearing and distance. **Bearing and distance from a navaid.** After a navaid, “TOU + radial and distance” offers the radial (magnetic), then the distance, digit after digit: each line is tapped, no digit has to be typed. The point is written as one word (“TOU180025”: 180° and 25 NM from TOU). **A name between quotation marks**, single or double, searches by name in the whole database of the device: aerodromes, navaids, points, and towns too; at least two letters are needed. When you take a line, or when you close the quotation mark on a name that designates only one place, the name is replaced by the word the reading understands: the code of the place, or its coordinates for a town or a VFR reporting point (the line says so: “written as coordinates: …”). Ctrl+Z gives the name back. **Y and Z flights.** As long as no route is written, two buttons, “Y flight: IFR then VFR” and “Z flight: VFR then IFR”, lay down a template whose blanks (‹speed›, ‹point›) are filled one after the other with the list; a text already typed is never replaced. A blank left in the field is named below, “Still to fill in: …”, and does not go into the quote; the flight plan cannot be copied while one remains; “Remove this blank” takes it out. **The little map.** Above the field, a drawing with no map background shows the route as it is written, what is under instrument rules and what is under visual rules, the places around its last point and those of the list: touch a point to write it. “Zoom in” and “Zoom out” change its scale; “Fold the map” puts it away, “Show the map” brings it back, and this choice is kept on the device. On a phone, with the keyboard open, it folds by itself to leave on screen the line being typed and three lines of the list. While you type, nothing goes over the network: the list reads the aeronautical base of the device.

<a id="fuel-fpl"></a>**Copy for Eurocontrol.** In the Route step, "Copy for Eurocontrol" copies the flight’s flight plan in ICAO format, ready to paste into Eurocontrol’s validation; nothing goes over the network, you paste it yourself. The line below leads to the Eurocontrol portal ↗ (new tab): paste the copy there in “Free Text Editor”. The fold "ICAO flight plan (review)" shows it: the route is converted there (without the aerodromes, "DCT" between two points off an airway, "54/50" written "54N050W", a speed-level group at the head and at each level change, never twice the same, its level in steps of ten ("F205" written "F200", and the fold says so); a STAR follows its entry point without "DCT"; never a hyphen: a segment the source names after two airways joined by a hyphen, the same track, is written by the first designator, and the fold says so). The text is for checking the route: the identification is neutral by default ("CHECK01", a field changes it, kept for the page only) and the equipment is assumed (SDGRWY/S, PBN/B2D2, without data link: a CPDLC error may remain). The departure is the flight’s time, else now rounded up to the next five minutes, said. No SID or STAR is invented: without a procedure, the fold says the direct connection is judged by Eurocontrol; NAT tracks, North American routes and North Atlantic points are said not checked by Eurocontrol. A message whose form fails (aerodrome, level, speed, empty route, route element not in ICAO form, named…) is not copied, and the fold says why. The registration of the aircraft sheet is written in item 18 (REG/): Eurocontrol requires it; when the sheet gives none, a neutral registration (CHECK01) is written and the fold says so. A helipad without an ICAO indicator (“LF418”) is written ZZZZ, and its place (position and name given by the base) goes in item 18: DEP/, DEST/ or ALTN/. On an oceanic route, HF radio is required and the assumed equipment does not carry it: the notification of the copy says so, nothing is invented. The « Special handling (STS/) » field of the fold picks ONE reason among those of Doc 4444 (each choice says its code and a short meaning, the full meaning being said under the field; « None » by default, nothing is pre-filled, even for a medical mission): it is kept with the flight, written STS/ at the head of item 18, and « New flight » empties it.

<a id="fuel-networks"></a>**File on IVAO or VATSIM.** At the Departure step, under “Start”, “File on IVAO ↗” and “File on VATSIM ↗” open the network’s filing page in a new tab, the flight plan prefilled (with your identifier for that network in ⚙ Settings › Identity); you sign in there and confirm yourself: nothing is filed without you. For VATSIM, the plan is also copied: paste it if the page did not take it; too long for the address, the page opens empty and the plan stays copied. A field refused by the check greys the VATSIM button, with its cause; a stale route leaves as it is, and the line under the button says so.

**Compute and check the route.** On a workstation whose launcher carries the route computation, two buttons appear under the field (if the launcher has stopped since, the tap says so, "Available with the workstation’s launcher (it does not answer)", with "Try again"): "Compute A → B" proposes routes from one aerodrome to the other (the points you typed are imposed passages), with their length, the FL kept and the number of rule deviations; a tap on a route shows it (highlighted here and on the Map, its detail unfolded) without taking it; "Choose" writes its route, its SID and its STAR. "Check" analyses the typed route as it is: the faulty segments turn red in the list of points with their reason (RAD, FRA, floor, ceiling…), and their number shows on the result bar; "N rule deviations" unfolds into one line per deviation: the segment, the rule (the RAD or FRA identifier) and the engine’s sentence. A route whose check is incomplete for missing data is marked "incomplete check": it is neither validated nor in deviation. Each route also says its checked share: "checked 22 % · incomplete 65 % · fallback 14 %" ("fallback": a section the engine joined without being able to check it), and a fold lists its sections by layer (SID, FRA, airways, STAR). When no route can be computed, what the engine found comes apart, under "Unvalidated proposals": never said checked, to be checked if you take one. The list then opens on "No route computed" and the reason the engine gives; each proposal says its checked share and is taken with "Take this proposal". Each section says its nature with the Map’s stroke: airway (solid), DCT (dashed), FRA (dotted), SID, STAR, approach; "Legend", under the list, shows them all. The routes are drawn on the Map: beside Fuel on a large screen, or through "On the map"; touching a trace shows it too, the list stays. Your typing is never replaced without "Choose". Without a RAD imported on the workstation, a link leads to its line in Data to import it. It is a simulation pre-check, not an IFPS validation. "Choose" takes the route and changes it: the other proposals disappear at once, here and on the map, and a line says which route was taken. From the tap, both buttons are busy and "Computing…" counts the seconds beyond two; a second tap starts nothing. A computation over 3 s says so under the list, with its largest part ("Computed in 7.4 s — 6.8 s of it at the launcher") and "Copy the diagnostic": the durations, in milliseconds, to attach to a report. Without a level in the flight, the engine computes at its default level: a line says so at the head of the route ("Level not given: route computed at FL180 by default") with "Give the level", which leads to the Level field of the Flight step; the FL of the route line then reads "by default". The computation is made at the flight’s level, else at the quote’s; a flight without a level takes the one the computation used (the reference level of the aircraft sheet, else FL180 by default), written in the flight — the Level field of the Flight step shows it — and said, so that the quote and the flight plan carry the level of the route. A route taken keeps the engine’s text as it is. Only the points you type (or add by hand) and those the mission locks are passages imposed on the computation: a route already in the field or a route taken imposes none. A line under the buttons names them; erase them from the field to leave the computation free. The computation and the check receive your aircraft’s speeds, taken from the quote: the cruise TAS, and the average climb rate up to the level and descent rate from it; they say when the level is reached, hence which airways and which level rules apply. Without known performance for the aircraft, the line "Engine default speeds" says so: its levels are then judged as those of a fast aeroplane.

**The head route first.** "Compute" first shows the head route (a few seconds), with "Searching for variants…"; the variants are added under it when the workstation has found them, the head route does not move. If the search fails or stops, the head route stays and the line says so; "No other variant found" when there is none. Changing the departure, the arrival, the level or the points during the search stops it and computes again. A result already computed on this workstation comes back at once: "From the cache, computed at 14:32Z" (and "Variants from the cache" for the variants). Without the workstation’s launcher (the published site), the step says so: "Route computation needs the workstation’s launcher."

**The proposals stay.** The routes proposed by "Compute A → B", and the one whose detail is open, stay when you go to the Map, change screen or reload the page, with no new computation; their time is said ("Computed at 14:32Z"). They go when you take a route, tap "Close the proposals", start a new computation or change the departure, arrival or aircraft. When the aeronautical database changed since, the next day for a route over the NAT, or at a new AIRAC cycle, they are said "stale" with the cause that played ("Stale (computed at 14:32Z): new AIRAC"), and "Compute again" where the launcher's route engine answers, without disappearing. If the cycle in force is not published yet, computing again would give the same result: they say "Base of a past cycle: the cycle in force is not published yet.", without "Compute again". The text of a route is the launcher’s, airway by airway, including a compound airway name such as the North American routes ("LUGEN N12A-N34B NEPIX"); "Choose" writes it as is into the flight.

**NAT points.** A point of the North Atlantic tracks is written as in the day’s message: "51/20" (51° N 020° W), "5030/30" (50° 30' N 030° W); it is read as a coordinate and kept as written. Outside the North Atlantic, the slash keeps its usual sense (a point and its level or runway). A proposed route that takes the NAT tracks says so under its controlled share ("via NAT A"), and in amber "stale: NAT tracks of 13/11" when the computation took the tracks of another day: compute again with the day’s message. When the departure and the arrival are on either side of the North Atlantic, a line above "Compute A → B" says the state of the NAT tracks ("NAT tracks of 14/11, valid until 19:00Z", or "not read today"); on the workstation, "Read the day’s NAT tracks" has the launcher read them: the line says the reading while it runs, then the tracks read, or what prevented it (the workstation busy, a new try possible at a stated time after a failure, a message without newer tracks). Once tracks are read, the line says the directions present and their window ("NAT tracks of 17/11: westbound 11:30–19:00Z; none eastbound") and, on the workstation, "Read the NAT tracks again" is always there: the reread says what it brought ("Read again at 14:05Z: 8 eastbound tracks added." or "message of 17/11 unchanged"), one minute at least between two successful rereads (said); never from a paired phone. The line also says the time of the last read, and when the screen opens tracks read more than an hour ago are read again. As soon as newer tracks are read, a proposed route through NAT tracks of an older message (stale, or starting before the message read) is removed, with "Compute again"; an eastbound track of the night, valid the next day, belongs to the message read and stays. In the Route field, the name of a NAT track between two points ("NATG") and the name of the SID or STAR chosen in Procedures ("PARCH4") are kept as written: never "unknown". The points the engine placed for a taken route are known to the field, even when the base the page reads lacks them. When the day’s NAT tracks are read and a track written in the field is not among them, a calm line says so ("NAT track G: not in the tracks of 16/11"). Without the launcher (the published site, a phone), the line says the date of the copy published from the workstation, with no gesture: it is refreshed from the workstation.

**Crossing by a NAT track.** A NAT track written between its entry and its exit ("MALOT NATG 54/50") follows, on the Map and in the distance and the quote, the points of the day’s track G that was read, between those two points. When the day’s tracks are not read, or the entry or the exit is not on the day’s track, the crossing stays drawn direct and a line says so ("NAT track G: the day’s tracks not read, the crossing drawn direct"). For a flight across the ocean (one end west of 35° W, the other east of 15° W), the search of "Compute A → B" can take up to 20 seconds: the waiting line says so. A written airway the base does not join (an airway of a zone not built, for example) stays a direct leg, said by a fixed line under the route: "Airway N260B-N271B: not joined in the base, leg drawn direct". For such a flight, the computed route says under its route where each of its sections comes from: "DOGAL–54/50: published, NAT track E of 16/11" for the crossing taken as published, "EIDW–DOGAL: computed" for a section the engine searched. When no NAT track of the day suits, the engine creates a free route between the entry and the exit: the line says "DOGAL–54/50: free route, created", then, in a closed fold ("6 NAT tracks of the day set aside"), each NAT track set aside and why; without a departure time, a line says "Departure time not given: time validity of the NAT tracks not checked". A line at the head of the route, without a fold, then says why, from the NAT tracks of the flight’s direction: the time ("Free route: no NAT track valid at the ocean entry about 09:21Z (westbound tracks: 11:30–19:00Z)"), the level, or both with their number; for a flight without a time, it ends with the departure time taken, "Departure taken at 07:57Z (now)." When the level is in cause and a NAT track set aside for the level passes within its time window, "Recompute at FL340" (the offered level nearest to the one computed) changes the level of the flight and computes again; otherwise, no button. Under "Computed at …", a grey line says what the simulation check verified and what it did not ("Simulation check: 412 RAD conditions checked, 37 not checked, 2 unknown spaces — this is not a validation") and each itinerary says "0 checked deviations"; the fold "What the check does not cover" lists, when opened, the spaces unknown to the base and the conditions left to examine. A track set aside for the time by less than an hour says so, with the departure limit ("by 9 min: leave at or after 07:31Z"). NAT tracks are judged at their crossing of 30° west, as their message says: the free-route line then says so ("at 30° west about 13:10Z").

The “Auto” button next to the “Route” field writes the airways between the points: for each pair of named points that
follow each other with no airway between them, it looks for the shortest path over the published base’s airways, open at the
planned level (each leg’s floor and ceiling, within 100 ft; with no planned level, 6,500 ft, and a notification says so),
with a direct entry and exit within 60 NM and no detour of more than 40 %. The text becomes “LFRS TSA01 UT460 TSA05 LFML”;
the airway’s middle points, which the text does not write, are kept in the points (distance, map and profile follow them).
A notification gives the result (“3 airways written, 254 NM”) or “no useful airway between X and Y”. Limits: airways are
taken in both directions (the base does not carry one-way yet), with no fine level restriction nor SID / STAR; check the
route. "Auto" always starts again from the pinned points — the departure, the chosen SID’s exit, the points you typed, the STAR’s entry, the arrival — and replaces what a previous "Auto" wrote: two "Auto" in a row give the same text, never a route that grows in loops. A leg that would pass a point twice, or lengthen the whole too much, stays direct, and the notification says why ("no airway near LACOU", "detour of more than 40 %"). When the SID’s name is in the text, its exit is written after it ("LFBO LACOU7B LACOU …") and the leg from the exit to the first point is routed. An airway you type between two points ("GILUX A3 MOTAL") is always read as an airway, never as a point of the same name elsewhere; it is followed only if it really joins those two points, otherwise the leg stays direct and a line says so ("A3 does not join GILUX to MOTAL: direct leg"). The route text follows your procedures, in ICAO form: the SID’s name then its exit after the departure, the STAR’s entry then its name before the arrival, "DCT" between two points without an airway ("LFRS NTS1A NT102 DCT LUGEN … MEN01 MEN1A LFML"); the approach never appears. When the SID’s exit is not on your route, a line says it is joined by a direct ("NTS1A exits at NT102: NT102 DCT LUGEN"). The other way round, the text is read back: typing the name of a SID of the departure or a STAR of the arrival chooses it, deleting it clears the choice. In the "Points (N)" list, each chosen procedure is a single folded row, in its map colour ("SID NTS1A · 2 points", "STAR MEN1A via NEPIX · 4 points"): its fixes show with a tap, never at the rank of the points you typed; the number counts your points and these rows. When an airway does join two points but is not open at the leg’s level, the line names it with its open band, so that you decide ("A34 joins LACOU to LMG, closed at FL260 (open from 6 500 ft to FL195): direct leg"); "Auto" never follows it anyway. While you type in the field, from two characters of the word under the cursor, a list proposes (seven at most) the SIDs of the departure and the STARs of the arrival, the airways around the previous point, the points and navaids of the base: ↑ ↓ and Enter, or a tap, write the word at the cursor; Escape closes the list. The step’s lists stay, for the keyboard and screen readers.

The “Points” fold lists the recognised points, from departure to arrival. The arrows move a point up or down the list,
the cross removes it (the departure and the arrival change only through their own fields); the field at the bottom adds one before the arrival: an identifier (beacon, fix, airfield) or
“NAME latitude longitude”. Each intermediate point has an optional level field, in FL: it is the level held from that
point on, for a step climb or step descent. A point without a level continues the previous one (shown greyed out); the
flight starts at the plan’s level. The quote counts each step (its climb or descent, then the cruise at that level), the
result shows the sequence of levels (FL100 → FL120), and the descent starts from the last level. Every change rewrites
the “Route” field and is passed straight on to the map; a typed airway stays written as long as the two points framing
it stay neighbours and in place.

“Show the map” shows the flight on the map: on a phone the Map opens (the header button brings you back here); on a wide
screen it opens alongside, and follows every change. “Edit the route” on the map brings you back to this step, with the
route field ready for typing. On a wide screen, hovering a point of the route list highlights it on the map with its two legs, without moving the map.

**Runway, SID, STAR and approach.** At the bottom of the Route step, a "Procedures" card holds a Departure side and an Arrival side, one open at a time. A side’s head names the aerodrome ("Departure LFPO Paris-Orly") and carries one gesture, "Choose on the map" (under the name on a phone): the Map opens on the aerodrome’s procedures; what you choose there — runway, procedure, approach — comes back here in one go, applied as a choice made here and said in a single line; a family the Map does not touch stays as it was. Folded, a side reads as one sentence and a mark: "✓ runway 13R · MEN1A · ILS 13R" (complete), "!" while a line waits for its choice, "out of date" when everything is chosen on procedures of a past cycle. Open, it has three lines — Runway, Departure (SID) or Arrival (STAR), and Approach on arrival —, each with its value in words ("13R — headwind 12 kt · crosswind 1 kt", never an arrow alone), its source in small print ("METAR of 13:54Z, 130° / 12 kt", the "Chart" link of the chosen procedure when the database knows its official chart) and a "Change" button on the right, which opens the list of that line only, in place ("Close" closes it). On a procedure’s line, "Chart" opens its drawn chart and "Data" its data page (the AIP’s table) when the database knows it; a "chart" that is only the data page is not called "Chart". The approach is said in words ("ILS 13R", even when the database names it "I13R"), with the ident and the frequency of its navaid when the database carries them ("TST 110.30", the whole line — axis, DME — on hover). The runway list puts the best oriented first ("best oriented"), then the others by decreasing headwind, marks a tailwind ("tailwind") and lists last a runway that no published departure (arrival) serves ("no published departure"). When the chosen runway has a tailwind, its line turns to a warning ("31L — tailwind 12 kt") with "Take 13R (headwind)"; a headwind runway that is not the best oriented keeps a calm line, the best one offered under it. An approach reads in words, RNAV and RNP included ("H01LZ": "RNP AR 01L Z"). At the foot, folded, "Source and charts": the date of the reading ("read on 29/10 16:53Z") and "Read again", the pages not read, the ground reading, "All the charts of the aerodrome" (the aerodrome’s page in its state’s official AIP — the SIA eAIP, ENAIRE, AirNav Ireland — in a new tab; nothing for a state whose AIP the database does not know). An aerodrome with no procedure read shows its reading line, always visible. The same card once the flight has started, on the Departure step. Every list comes from aerodb and shows all the procedures of the aerodrome in one list ordered by runway then name (the runway is in the label only when no runway is chosen and the procedure serves just one: "OPALE 2E" once the runway is chosen). Nothing is forbidden: a procedure in conflict with your choice is marked ⚠ (a SID, STAR or approach that does not serve the chosen runway; with no runway chosen, a STAR that serves no runway of the chosen approach; the reason is in the tooltip — a STAR that does not join the approach is no conflict: the Map links them with a dashed line) and you can still choose it — the ⚠ and the tooltip are enough, no notification repeats it. "out of date" (grey) at the end of a label means read under a past cycle, ⚠ (orange) means in conflict. In every list, what is compatible with your choice comes first, the ⚠ ones after; in the runway list, the runways of the SID or approach already chosen come first. A procedure the source could not read properly (no name, or doubtful) is never offered: the side’s muted line says how many are not read ("3 not read": the pages not read and the procedures to check of the file read). If the data of the aerodrome carry no runway record, the runways offered are those its procedures name. Each runway carries the wind of the aerodrome’s known METAR (the one of the Departure step): "13R — ↓ 12 kt · ← 6 kt": the arrow shows where the wind blows, the runway seen upward as on final (↓ head wind, ↑ tail wind, ← a wind from the right, → a wind from the left). Green for a head wind; orange for a tail wind up to 5 kt or a crosswind over 10 kt; red for a tail wind over 5 kt or a crosswind over 20 kt (or the aircraft sheet’s limit when it has one); the reason in the tooltip. Without a METAR, nothing is shown. Each side’s title ends with the summary of the choice, the same text as the Map’s pane: "13R · ↑ 12 kt", "MEN1A via NEPIX", "I13R" ("SID none" for a departure without a SID). Choosing a STAR or an approach that serves a single runway sets that runway; a STAR offers its transitions, an approach its approach transitions. An approach reads short, its type and runway ("ILS 06", "RNP 06"; the published name in the tooltip). An ILS approach says, under the list, the aid the database carries: "ILS 25 · DO 109.35 · course 246° · DME" (ident, frequency, course); nothing when the database does not carry it; the folded summary of the arrival keeps its ident and frequency ("I13R · TST 110.30"). The initial approach segments the SIA publishes apart ("INA RNAV RWY 06") are never rows: they are the transitions of every final of their runway, "via ODILO 1A" (the IAF then the published name), and "—" stays the direct to the IF. The first choice, "—", means "not chosen"; "none" is a real choice (a direct departure, no SID). A procedure of the workstation’s X-Plane fallback comes last, marked "X-Plane, local"; a procedure read under an earlier cycle ends with "out of date" (to read again). For an aerodrome with no published procedure the muted line says so ("no published procedure · Read the procedures of LFXX"): one aerodrome per gesture, never silently. If the State does not publish its procedures as tables (images, labels only…), the line says so and offers Navigraph and ChartFox rather than a reading bound to fail; a State readable on demand offers "Read on demand". When it is the database’s zone that is missing (not installed, to rebuild, or without points or airways), the same line says so, offers "Add" or "Update" in Data, and names this computer’s fallbacks: Little Navmap if it is there, Navigraph, ChartFox. An aerodrome that already has procedures shows, on that same line, the date of its last reading ("read on 29/10 16:53Z", followed by "out of date" when it is from a past cycle) then "Read again": the same gesture, which replaces the file read. The same line says where the aerodrome’s ground stands (taxiways and parking, read with its procedures, for the Map): "Reading the ground…", "Ground read", or "Ground not read" and why, with "Try again", which reads the ground alone; these are the words of the Map’s Ground panel. A French aerodrome is read from the SIA eAIP, without an account; a State whose AIP publishes procedure tables, from EAD Basic (credentials set on the workstation); for any other State, the message says no table is published. Without a launcher, or on a device paired with the workstation, the reading is done on the workstation — the message says so — and the SimBrief OFP stays the source of the flight. Once the SID and STAR are chosen, the quote runs on the "route + procedures" path (the distance of the SID and STAR included) and the Map draws them with their altitudes and speeds; their altitude constraints do not enter the quote’s level steps, they are read on the vertical profile, which keeps the cruise until the descent has to begin and never climbs again once it has. "Last SimBrief OFP" proposes its SID and STAR for the sides you have not chosen yet only ("none" is a choice): it never replaces your choice, and says what it filled, one line per side ("Arrival: STAR — → LERG1R"). Choices made in a row are written once, a moment after the last. The card opens folded, to be read without scrolling: one summary line per side ("Departure LFRS · 03 · NTS1A", with "On the map"); a tap on the line, or on ▸, unfolds its lists and its secondary line ("Read again", "Charts"), one side at a time. A side without procedures stays unfolded: its line offers the reading. With a METAR of a directed wind (3 kt and more), the runway of the strongest head wind is said first — "Probable runway: 31L (METAR 1230Z, wind 310/12)" — with "Take the probable runway"; it is never set by itself, and nothing is said by a calm or variable wind. When the company flies on IVAO or VATSIM and you have your identifier on that network, the aerodrome’s ATIS is read when the step opens (and on "Read the aerodromes’ weather"): its line carries everything, first: "ATIS F · VATSIM · runway 25 · QNH 1016 · 130° / 12 kt · 1655Z", with "Take the ATIS runway" when its runway is not the flight’s; it is then the only gesture offered (the controller’s choice): the suggestion from the METAR’s wind comes only without an ATIS runway. Only the runway, the letter, the QNH, the wind and the time are taken, and only from a recognised phrasing ("ARR RWY 25", "RWY IN USE 25", "QNH 1016", "ALTIMETER 2992" converted to hPa, "WIND 130/12KT"…); an ATIS older than 90 min, or that contradicts itself, is not said. On the arrival, the "Aerodrome" line gives the aerodrome’s elevation (the database) and the QNH: the ATIS’s first, the METAR’s with its time when it differs ("Elevation 69 ft · QNH 1016 (ATIS IVAO K) · QNH 1015 (METAR of 14:25Z)"); without METAR or ATIS, "QNH unknown". These values are kept in the flight, with their time and source, for the flight follow and the report — only when you read the aerodromes' weather, start the flight or read the procedures again, never by themselves; meanwhile the screen may show fresher ones. The route can also be pasted in the format of the tools' flight plans, runway included: "LFPO/07 OPAL2E OPALE DCT … LFML/31R" sets the departure runway, the SID, the STAR and the arrival runway; a chosen runway is written the same way after its aerodrome. A runway the aerodrome does not have is said, and nothing is chosen; erasing "/07" removes the runway, and says so. A speed and level group in front ("N0450F350") is ignored, and said: the level stays the one of the Flight step.

**Procedures to check.** A SID, a STAR or an approach whose reading is doubtful (rows or values of the coding table not read, a geometry that does not fit…) is still offered, marked "⚑ to check", its reason in the tooltip: you can choose it by hand, nothing chooses it for you. A sheet without a name is never offered. The approaches the AIP gives only as a chart (no coding table) are said under the lists, "Chart only in the AIP", each with its chart. A procedure read in part says so on its line: "read in part, not counted in the distance: see the chart" when none of its path is read (it is neither drawn nor counted), "read in part: the rest is read on the chart" when its path is read (drawn and counted), "read in part, unread leg counted as a straight line: see the chart" when a leg of it is not read (drawn on the chart, counted as a straight line). Once chosen, a procedure to check says its reason on a line under its list, and the folded summary of the side carries "⚑" after it; the chart draws it dotted. After the coded approaches, each approach the AIP gives only as a chart has its line ("NDB RWY 13L — chart only in the AIP · chart"), read with the list open, and it can be chosen: the Approach line then says "VOR 31R — by its chart: no track nor distance" with its chart, and for an ILS or a LOC the ident and frequency read from the database at display (never kept in the flight). Choosing a coded approach replaces it, and the other way round; a chart no longer in the database is said ("its chart is no longer in the database"), nothing is erased. An approach of which the base has only the final (FAF and threshold) is said "— final only". "No approach published" is said only when the AIP really publishes none.

**Procedures read from Little Navmap.** A procedure read in this device’s Little Navmap database reads "Little Navmap, read on this device" in the list; once chosen, a warning line says it again under the lists ("⚠ Read from Little Navmap on this device, for your personal use") and the summary line of the side carries "⚠ Little Navmap", folded too. Before any choice already, a side whose procedures come from Little Navmap says so under its lines, and the Arrival, Departure or Approach lines carry "Little Navmap, read on this device". While the runway is "to choose", the Runway line says the METAR as soon as it is read and offers the best oriented runway: an aerodrome’s METAR missing from the last read is asked again by itself (every 15 s at most, four times). An aerodrome whose procedures are not there yet says so on its side: "Reading the procedures of LFML…", then, after a few seconds, "not read yet; they are read from the workstation", or, when GitLab limits the requests, the same sentence as the banner; the other side and what was already read stay on screen. It stays on this device: the flight keeps only its name, none of its points. The files for X-Plane and MSFS carry it like the other procedures.

**Points read in X-Plane.** A point the base does not know can be found in this device’s X-Plane folder ("Add a point", the Route field, "Direct to a point"): it is placed and counts in the distance and the quote like the others, but its position stays on this device. The flight written for the group keeps only its name: on another device, this point has no position until an official source gives it.

**Read from Little Navmap.** For an aerodrome the base has no procedure for (KDEN, for example), on a device where the launcher found a Little Navmap database, "Read from Little Navmap" reads its procedures in that database, through the launcher. You must first tick personal use in Data › Personal-licence sources; otherwise a line reminds you and nothing is read.

**Departures from the United Kingdom.** For a departure from an aerodrome of the United Kingdom (EGLL, for example), on the launcher’s workstation, "Source and charts" offers "Read the departures in the United Kingdom package": the launcher reads the NATS eAIP package you downloaded and unzipped in Downloads (personal use ticked in Data). The answer is said in the line: the number of SIDs read, personal use to tick, the package not found, or the reason of a failure. What the device holds is still said after a reload (« 2 SIDs read in part on 16/11 09:00Z »), and the gesture becomes « Read the departures in the United Kingdom package again ». These SIDs are read in part (exit point, runway, levels): they are chosen like the others, marked "in part", and their line says "path not read, see the chart". Another procedure read in part (a STAR, an approach) is chosen the same way, and its line says "read in part, not counted in the distance: see the chart": it is not drawn on the Map either; a reading whose cycle could not be dated says "cycle unknown". Under the SID line (departure) and the STAR line (arrival), "AIP SID charts" and "AIP STAR charts" list the charts the aerodrome’s AIP publishes, each by its label ("AD 2.EGLL-7-1") and opened in a new tab: they are not chosen, nothing is read from them. The chosen runway and SID have their chart on their line, and the aerodrome’s page appears in "Source and charts" once the package is read.

**Levels and procedure points.** When the route’s points carry a level ("/F180") and the plan another, a line under the level says so with the climb and cruise that result ("Points at FL180, plan at FL320: 0:36 of climb for 0:09 of cruise"); "Align the points on the plan" removes the points' levels. In the list of points, each point of a chosen SID, STAR or approach has a level field: a level set is followed by the profile (and the Map); above the sheet’s ceiling, or too steep to be reached, it is refused and the screen says why. A route name no database knows but the chosen procedure carries (BEPAN of BEPA4E) takes the procedure’s position; if it stays unknown near an aerodrome around which the database has no published point, the line says so. A name several points carry (homonyms) takes the one nearest the previous point (an aerodrome code stays the aerodrome), and the line under the route says so, as it says a jump of more than 1,000 NM from one point to the next. A name whose only known place is very far from the route (more than twice the direct distance, plus 400 NM) is not placed: the line says so, and the base of its zone may be incomplete. An unknown point says the state of its zone: database not installed ("Add"), the cycle’s file missing ("Update"), or a source without points or airways. A STAR published once per runway follows the runway chosen.

**An aerodrome is never a point of the route.** If the route text still starts with the old departure after a change of aerodrome (or ends with the old arrival), that aerodrome is not listed, not routed by "Auto", not written back: the flight always leaves from its departure. Another aerodrome in the middle of the route stays (a VFR route may pass one). In the list of points, a route name no database knows stays at its place, without position, with its reason ("unknown to the database", or "no published point around EIDW" when the zone is missing): the list shows the whole route, never less.

<a id="fuel-step-3"></a>**3 Weather.** The wind (direction and speed) and the ISA deviation. Without a direction, or without any wind, the block
fuel is given as a range. The wind is counted leg by leg, on the course of each (the wind forecast at its two ends when read, else the flight’s), with the drift: a strong crosswind slows too; the result bar says « wind leg by leg ». “Read the aerodromes’ weather” shows the departure, the arrival, the alternate and the
airfields along the route: all those within 10 NM on either side of the route (radius adjustable in the quote settings)
that have a METAR or a TAF; the others are ignored. Each airfield gives its distance from the departure (the alternate,
from the arrival); beyond two, the intermediate airfields are folded away below the departure, the arrival and the
alternate. For each one, what matters for the flight: the category (VFR, MVFR, IFR, LIFR, in colour), the wind and its
headwind and crosswind components on the airfield’s main runway (the direction closest to the wind), the ceiling, the
visibility, the temperature and the QNH, and a warning when CB or TCU are forecast; the raw message is folded away. With
a flight date, the TAF answers if it covers that time (and its temporary changes), otherwise the METAR. Tick “Real
weather” for the quote’s wind to become the mean of the winds of the airfields on the route (departure, intermediate
airfields, arrival), leg by leg and weighted by their length — an approximation from the surface wind, stated below the
fields. Offline, the last values read stay displayed with their time.

“ISA ±” is the temperature deviation from the standard atmosphere, in °C: it changes the power available, the true
airspeed and the ceiling. Once the weather has been read, the line below computes it from the departure METAR — its
temperature minus the airfield’s standard temperature (15 − 1.98 × airfield elevation in thousands of feet) — and “Use
ISA …” copies it into the field. The deviation chosen is kept in your settings: the next flight starts from the same
one. Once the forecast aloft has been read, a second line offers the deviation at the planned level, averaged along the
route (“ISA −5 at FL060 from the ARPEGE forecast”); with “Real weather”, the quote takes that one, like the wind. “Read
the aerodromes’ weather” says “Reading…” during the calls.

“Read the aerodromes’ weather” also reads the forecast aloft (Open-Meteo, no key, with or without the launcher) at the
route’s points: the “Winds and temperatures aloft” card gives, for each point, the planned level (its steps included),
the wind, the temperature and the ISA deviation at that level, with the model (Météo-France AROME / ARPEGE over France,
ICON elsewhere in Europe, GFS beyond), the target time (the flight date, otherwise now) and the run time. With “Real
weather”, the quote’s wind becomes the mean of these winds at the planned level, along the route, instead of the METARs'
surface wind; the line below the fields says so. The same winds go to the Map, which draws them as arrows. Offline, the
last forecast read stays. When the route or the time changes, the previous wind aloft stays, marked “forecast loading…”,
until the new forecast arrives; if it does not come, the METARs' surface wind takes over and this is stated (“forecast
aloft unavailable”).

<a id="fuel-wx-hours"></a>**The weather at the hour of passage.** With the real weather, the wind aloft is read, for each point of the route, at the hour the flight passes it: the winds table has a “Time” column. Each aerodrome is read at its own hour: the departure at the hour of the flight, an aerodrome along the route at the hour the flight passes abeam, the arrival at its estimated hour, the alternate after it; its line says “for” followed by the hour. The arrival’s runway wind follows the same reading. The cruise also takes the forecast temperature of each leg: when it differs by 3 °C or more between the departure and the arrival, the cruise line of the details says so (“ISA … °C at departure, … °C at arrival”). The figure of the quote therefore changes on a long or late flight: the wind and the temperature counted are those of the moment you will be there, no longer those of the departure hour. Climb, descent and the alternate keep the mean ISA deviation.

<a id="fuel-sigmet"></a>**The SIGMET of the flight.** Under the aerodromes’ weather, the “SIGMET” card shows only those that concern your flight: first those whose area the route crosses, at your level and at your hour of passage, with a margin of 30 minutes (“On your route, at your level and at your hour.”); then the near ones, a little above or below your level, a little before or after your passage; last, folded, those whose area is not drawn. Each line says the hazard, its levels, the distance after departure and the hour you pass there. SIGMET are never read by themselves: “Read the aerodromes’ weather” reads them, and so does opening the brief, at most once per half hour. As long as nothing is read, the card says “SIGMET: not read yet”, never “No SIGMET”. They are read in the 12 hours before departure: earlier, the card says “too early for this flight”. A SIGMET on the route becomes a point of attention of the brief. Source: aviationweather.gov.

<a id="fuel-step-4"></a>**4 Result.** The drawing shows, for each level, the trip fuel (solid line) and its duration (dashes). The green dot
marks the most economical level, the orange square the fastest; the grey area, the levels that cannot be held on this
trip. The red line is the calculated climb limit, named on the chart (“Calculated climb limit: FL…”); the curve stops at it; past it, up to the ceiling the sheet declares, a tinted band: the quote is figured there (the diamonds and the “Plan: …” line give its figures) and a touch there picks a level; above the declared ceiling, nothing is figured. The dot and the square never go under the floor of “Auto” (FL030, the highest constraint of the chosen procedures, the terrain of the route), drawn with “Minimum: FL…”; a level touched under it is taken, and the same words say so under the Level field. Each level is worked out like the quote, with the forecast wind at that level when the real weather is on:
at the chosen level, the curve and the quote give the same figure. On a route with steps, every point of the curve is a flat flight at its level, without the steps: the black diamond marks the plan’s real quote (with the route’s steps and the plan’s wind), given under the drawing (“Plan: FL160, 856 kg, 0:54”), and its gap from the curve is the cost of the steps. The fuel axis follows the chosen unit (kg or lb). Touch the curve to choose a level, or use the "Use FL…" buttons (absent when the plan is already at that level). “Climb” chooses how to climb: economical, best rate,
fast, at the sheet’s airspeed, or manual (you give airspeed and rate of climb).

The “Density altitude” fold shows, for the ISA deviation on the horizontal axis, the density altitude of each pressure
altitude (one line per thousand feet): it is the altitude “felt” by the rotor, the propellers and the engine. The
vertical line is the flight’s deviation, the horizontal line the sheet’s ceiling; where they cross tells at which
pressure altitude the aircraft reaches its ceiling that day (line in bold). A dot marks the departure according to the
METAR (temperature and QNH). Important for helicopters: in great heat or at altitude, the real ceiling can fall well
below the sheet’s.

Below the chart, “Real atmosphere at departure” shows the forecast temperature at each altitude above the departure
(solid line) against the standard atmosphere (dashes): where the curve moves away from it, the ISA deviation changes
with altitude, and inversion layers (temperature rising with altitude) are highlighted and stated below. The reading
line gives, at the planned level, the real temperature, ISA deviation and density altitude.

The title of “Climb instructions” says the sheet’s climb RPM (“Climb: 8000 rpm”) when it has one. Unfold them to follow the climb up to the level: power, RPM, airspeed, rate of climb, fuel flow, Mach,
time and fuel totals at each step, with the profile drawn. The result gives block fuel, trip fuel, flight time and
distance of the top of descent before arrival. “Quote details” breaks it down phase by phase.

“Open in” prepares the same flight elsewhere, in a new tab: SimBrief (flight options prefilled, SimBrief login
required), SkyVector (the route drawn, with speed and level), Navigraph and ChartFox (the charts of the departure and
arrival airfields, login required). A greyed-out entry says what it lacks (airfield, aircraft type). Nothing is sent
that is not already in the flight. The quote settings (taxi, reserve, margin, weather corridor, units, this flight’s fuel flow) are the first
fold of the Result step, folded, its title saying the fuel unit ("Quote settings · lb/h").

<a id="fuel-alternate"></a>**Alternate fuel.** The block fuel now counts the alternate: taxi + trip + contingency + alternate + final reserve. In "Quote details", the alternate reads as three parts, then its total: the go-around at the destination (a flat 5 min at the climb flow), the straight-line leg from the arrival to the alternate (its distance, its level, its nature — "average of the sheet" or "climb, cruise, descent computed" — and the wind, the route’s near the arrival or "wind unknown"), then the approach at the alternate (a flat 10 min at the holding flow). A sheet can set both allowances; they are then said "flat allowance of the sheet". The quote total of a flight with an alternate is therefore higher than before these two allowances. Without an alternate entered, or without its position, the line says so and nothing is added. The block of a flight with an alternate is therefore higher than before: this is intended.

<a id="fuel-altn-check"></a>**Checking the alternate.** Under the aerodromes of the Flight step, a line says whether the alternate suits: a sign and a sentence, the detail in the fold "Alternate criteria". Three criteria: the RUNWAY (the aircraft sheet’s minimum runway length against the aerodrome’s longest runway of the right surface), the AIDS (an instrument approach in the base; none: "visual only") and the WEATHER (the worst category of the TAF between an hour before and an hour after the arrival at the alternate, TEMPO and PROB groups included: VFR or MVFR green, IFR orange, LIFR red). Four states: green, orange (usable, with a reservation), red (not suitable) and grey "not checked" when a piece of data is missing, saying which — never a green check on what could not be checked. The weather is an indicator (the FAA’s categories), never compliance with the aerodrome’s minima; it comes from the aerodromes' weather already read (Weather step), with no other network call, and needs the flight’s date. "Suggest an alternate" looks for the aerodromes between 30 and 300 NM from the arrival whose runway is not too short, and shows the three closest — those whose runway and aids are checked first; an aerodrome whose runway or procedures the base does not give is still offered, “runway not checked” or “aids not checked” with their distance and alternate fuel; their weather is read for them only (a LIFR TAF: red, without "Take"). Up to seven are highlighted on the Map; an aerodrome touched on the Map comes back "Suggested: … — Take". Nothing is written in the Alternate field without "Take".

<a id="fuel-policy"></a>**The fuel rules.** The quote details say, on each line, which rule applied. The contingency is a percentage of the trip (the sheet’s when it has one), but never less than 5 min of holding: on a short flight the line says “5 min of holding (minimum…)” and what the percentage would have given. The final reserve is 45 min for a piston engine, 30 min for a turbine, unless you set it: your setting wins and is said “your setting”. The “Extra fuel” comes from the sheet or is entered for this flight; its line says where it comes from. Under the details, the “Reference figures” block gives three quantities to keep in mind: the minimum fuel at take-off, the fuel expected at landing, and the minimum fuel for the diversion at destination. The navigation plan also gives the fuel of each leg. The figure of the quote therefore changes on a short flight (the contingency rises to the minimum) and for a piston aircraft without a reserve setting (45 min).

<a id="fuel-load"></a>**Load: passengers and fuel carried.** On the Flight step, two sliders say what the aircraft carries: “Passengers” and “Fuel carried”, each with a box to type the exact value. The fuel carried follows the quote until you move it; “Back to the quote” gives it back. A slider turns red, with its sentence, when the fuel carried is below the quote, when the passengers take the aircraft over its maximum zero-fuel mass, or when the fuel carried takes it over its maximum take-off or landing mass. The result bar turns red when the quote exceeds the capacity: the smaller of the type’s maximum fuel and the sheet’s usable fuel. A value typed beyond the bound stays displayed and marked; the quote keeps the capacity only. Nothing is blocked: the screen warns, you decide. A passenger counts for 100 kg, a flat allowance.

<a id="fuel-mass"></a>**Masses.** As soon as the type’s empty mass is known (SimBrief, EUROCONTROL or Airframe DB: the source is named), the quote details show a “Masses” block: zero fuel, at take-off, at landing, each beside its limit when it is known, then the load. The cruise and final-reserve fuel flows are then corrected for the aircraft’s mass, if its limit masses and a performance model exist: a light aircraft burns less than its sheet says, a heavy one more, and the figure of the quote changes accordingly. Climb and descent are not corrected. Without a known empty mass, the block says why the masses are missing and the quote stays the sheet’s.

<a id="fuel-step-5"></a>**5 Departure.** A one-page summary: the aircraft, the route as it will be filed, the level (and its steps), the wind

**Direct to a point.** On a started flight, when ATC gives a direct, type the point’s name in "Direct to…" of the Departure step (or tap "Direct to this point" on the Map), then "Prepare the direct". The panel says where the direct starts (your position under two minutes old, else the planned position, else the last point passed), the points skipped and the difference (estimated distance, time and fuel); nothing is written before "Apply the direct". A point off the route is inserted, the route resumes at the next point (another can be chosen). A point imposed by the mission that is skipped is said in red and asks a second confirmation; its time on area is removed from the quote, and the report will say "not overflown: direct from ATC". A point of the route is asked by its name or its mission name ("PT4"). A point off the route is allowed, even far: a warning says its distance to the route. Only a point already passed is refused. "Undo the direct" gives back the route of before as long as nothing else has changed.

**Send this flight to my devices.** The current flight is saved at once on this device, but it does not leave with the grouped send of the data (every five minutes at most): your other devices (phone, tablet) receive it only when you send it. While it waits, the summary says so and offers "Send this flight to my devices"; it leaves at once, and the line says "Flight sent to your devices at 17:52". "Synchronise" sends it too. If it does not leave (offline), a note says so: it stays on this device.

**Radio aids.** Under the summary, "Radio aids" gives at a glance the ILS of the chosen approach (runway, ident, frequency, course, DME), then, folded, the VOR / DME of the route in the order of the flight, each with its frequency and the leg it serves. Nothing is invented: without an aid in the base, the card says so.
and its source, the block fuel. “Start the flight” launches the flight plan (start-up, pushback, taxi…). It stays off, with its reason, while the departure, the arrival or a route of two points is missing. The preparation
may date back several days: so it begins by redoing everything at the real time — the flight date returns to now, the
aerodrome weather and the winds aloft are read again, the quote is redone — and says in one line what has changed (“wind
273°/35 kt → 284°/44 kt · block 684 → 644 kg · planned arrival 15:03Z (17:03)”); offline, it says so and starts with the last
quote. It then records the departure time, which becomes the report’s start-up time. On a phone it opens the Map, on a
large screen it stays here with the Map on the right. Changing the departure airfield afterwards means preparing another
flight: the departure time is cleared. Changing the arrival after departure is a diversion: the time is kept and the
diversion recorded.

Flight plan for the simulator: under the summary, three buttons — ".fms (XP 11/12)", ".fms (XP 10)" and ".pln (MSFS)" — download the route and the chosen procedures (runway, SID, STAR, approach and their transitions) for X-Plane or Microsoft Flight Simulator, in a file named "LFPO-EIDW_2026-10-30.fms". The route needs at least two placed points. Then copy the file into X-Plane’s "Output/FMS plans" folder (sending it directly will come with the launcher).

Once the flight has started, this step carries a "Procedures" card: nothing is locked: the Departure and Arrival sides stay editable at any time (another departure is a new departure). A change does not redo the quote: the block fuel, the trip fuel and the reserves stay those of the departure; only the times at the points, the vertical profile and the remaining distance follow the new path. The Map’s "Change" button opens Fuel on the Arrival row (`#fuel?focus=arr`): the Route step before the start, the Departure step after.

Once the flight has started, the result at the bottom of the screen says “Flight started at 11:14Z (13:14) · for 1 h 10”. Times are UTC (“Z”);
the device’s time is added in brackets at the departure, the planned take-off and the planned arrival. A
started flight ends with the writing of its report: when it is saved, Fuel goes back to preparation and My flights
removes “in progress”. To go back to preparation without a report, “Cancel the start” (after confirmation). The “Planned
progress” card shows where the flight should be, in theory: the planned time over each point (taxi, climb, cruise leg by
leg with its wind, descent), the next point highlighted, the distance flown and remaining, and the planned remaining
fuel. It follows the clock, minute by minute, until the report or the cancellation, and goes to the Map with the flight.
The flight prepared here — aircraft, route, level, climb and descent profile — is shared: Map and Report already have
it.

<a id="fuel-brief"></a>**The flight brief.** On the Departure step, the “Brief” button opens a page to read before leaving; the Result step also leads to it, by the line “See the flight brief”. Both exist only once a quote is computed. The brief computes and reads nothing new: it gathers what the screen already knows. At the top, “Not read for this flight” names what it does not read (NOTAM, SIGMET, real activity of the zones), to check elsewhere before leaving. Then come the “Points of attention”, red before amber, each with its source; then the quote, the masses, the weather of each aerodrome at its own hour with the raw METAR and TAF, the route, the times and the navigation plan. A PROB group of a TAF says its figure (“probability 30%”). Under the times, “Endurance” says how long the fuel carried keeps you in the air and until what hour: the flight time, then the holding time possible at the arrival with what is left, at the flow of the final reserve; with an unknown wind it is the prudent figure, and the line says so. The endurance counts ALL the fuel carried at take-off, final reserve included: it is not the hour until which you may fly. Under the route, « Terrain along the route » gives the highest MORA of the cells the route crosses, read from the base of this device (« read in part » when the base does not hold every cell); a lower flight level becomes an attention point, never a refusal. The navigation plan of the brief also gives it leg by leg, in its last column, « MORA ft »: each row gives the highest cell of the leg leading to it, and a TOC or TOD row that of the whole leg it cuts; « ≥ » means the base lacks some cells of the leg. A piston aircraft cruising above 10,000 ft gets an attention point about oxygen; ticking « Pressurised cabin » on the aircraft sheet silences it. Under the METAR of each aerodrome, the brief says in plain words the runway visual range (RVR) and the trend (“at times”, “becoming”) when the message carries them; a trend announcing IFR at the hour the aircraft is on the aerodrome becomes an attention point when no TAF is read for that aerodrome. The departure, the arrival and the alternate follow the same rule: IFR at their hour, by the TAF first, else by the METAR. “Sun at” gives dawn, sunrise, sunset and night for the departure and for the arrival (in UTC; night begins at the end of civil twilight), and “Day and night of the flight” says whether the flight is flown by day, by night, or at what hour night falls on the way and for how long you fly by night. These hours are computed from the date and the positions: nothing is downloaded. “Print” prints the brief alone, on A4; “Copy” puts the same brief as text on the clipboard, to paste into a message or a note (if the device refuses the copy, the text is shown to be copied by hand); Escape or “Close the brief” closes it.

## Performance sheets <a id="fuel-sheets"></a>

The "Sheets" tab starts with the same aircraft search as the Flight step (the field "Sheet, registration, callsign or type": a result tapped becomes the flight’s aircraft). It then lists the company’s sheets (those of the types of the current airline’s fleet first, the others in "Other sheets", folded; the search also gives its registrations first), shared with all its devices, **read-only**: they are edited in
Maintenance › Sheets. They are sorted by category (helicopters, turboprops, jets, piston engines, others);
every type used by the company (fleet, reference) that has no sheet yet is listed too, "performance to fill in", with
"Create in Maintenance". Each sheet says what it lacks, by family ("To complete: rpm, speeds, cruise, taxi, runway"),
"complete" when nothing is missing; the sheet of the flight reads "used for this flight".

- **Use**: chooses this sheet for the flight and goes back to the quote.
- **Edit in Maintenance**: the sheet’s name and this button open its editor in the same tab. That is where the import
  (file, pasted text, ChatGPT answer), the EUROCONTROL completions, the field-by-field preview before any write, the origin
  and date of each field, the `.lnmperf` and JSON exports and the removal live.

## Settings and units

In “Quote settings”: taxi and reserve minutes, contingency percentage, and a cruise fuel flow for this flight only (it
replaces the sheet’s), typed in the unit of the quote that its label says ("lb/h"). “Displayed units” changes fuel (kg or lb), speed, altitudes and distances on screen; levels stay
flight levels, and nothing changes in the sheets. The displayed units and the weather radius are settings of this device: they do not follow on your other devices (a phone may show km, the computer NM).

## Special cases

- **Without an aeronautical base**: a block at the top of the quote says so, and offers what
  this computer allows.
  - On the computer that runs the launcher, without a home aerodrome: “Set my home aerodrome”, which opens Settings › Identity.
  - With a home aerodrome: “Update my base”, the same update as in Maintenance › Data, for
    the country of that aerodrome; the line below names the sites contacted. If you gave your home aerodrome at the
    first start, this build starts on its own when you click “Prepare a flight”.
  - While it works, the block says “Aeronautical base being built…” and offers “Stop”. After a failure, it gives the
    cause and offers “Try again”.
  - The sources you take by hand are listed under the button, with the page where to get them.
  - On a device without the launcher (a paired phone, for example), the block only says “No aeronautical base: it is
    built on a computer with the launcher.”
  - As long as the base is missing, the Route step counts the flight in a straight line, from departure to arrival.
- **Base of a past cycle**: it stays valid, the quote is computed as usual and no block is shown. A floating note says so, once per session
  (“Aeronautical base: cycle 2612; cycle 2613 is in force.”, for example), with “Update”, which opens Maintenance › Data (on a device without the launcher, the sentence alone: it says “on a computer with the launcher”). Below the Full level,
  this gesture shows the update block at the top of the quote (“Update my base”). Once closed, the note does not come back in the session.
- On the online version (no launcher, no data access), the screen says “Online version: the quote works here, in a straight line. To calculate a route, with the airways, the departures and the arrivals, install the suite on a computer.” and offers “How to install the suite”, the installation notice, in a new tab.
- **No sheet**: the quote rests on an estimate of the type, marked “approximate”; import or create a sheet as soon as
  you can.
- **No known fuel flow**: the quote says so rather than showing a misleading zero.
- **Unknown route**: the points not recognised are listed; the distance and the true track are typed by hand.
- **Offline**: everything is computed on the device, from the sheets already received. Only SimBrief and the weather
  wait for the network; the last OFP and the last weather stay kept on the device.
- **Weather without the launcher** (a phone, a tablet): METARs then come from metar.vatsim.net, with nothing to set up.
  TAFs (useful when you give a flight date) come from avwx.rest, with your personal weather key, entered once on the
  device in Settings, “Weather key (TAF, avwx.rest)” card; without a key, the card says so and the METAR answers
  instead. The weather card says where the messages come from. With no network at all, it shows the last weather kept,
  with its time.

<!-- fr: 071ca37e6554 -->

<!-- chapter: maps -->
# Map

See your flight on an aeronautical chart and its vertical profile, or the maps of a mission: airspaces, airfields,
beacons, airways, minimum altitudes. The flight’s route can also be changed on the map.

## How to use

**The planned flight.** The map shows the flight prepared in Fuel: departure, route points, arrival, and the alternate
airfield in grey dashes. The runway, SID, STAR and approach chosen in Fuel are drawn over the route (SID in green, STAR in orange, approach in blue), named as in Fuel ("ROYAN6P", "ILS 06"). Its summary (level, distance, planned or in-flight) is not written over the drawing (the drawing shows it): the tooltip of the data block’s handle under the map gives it, with departure and arrival, alternate and aircraft type. When the flight changes in Fuel, the map follows by itself.

**The map and what it shows.** Around the route: the airspaces it crosses or skirts (restricted, danger and prohibited
areas, controlled airspace), the low or high airways depending on your level, the airfields (not a closed one, unless it is an airfield of your flight or its sheet is open: its label then says “closed”, as do its line in the route, the navigation plan and the title of the flight; “Add to the route” stays offered) and the beacons, and in each
one-degree square the minimum safe altitude (the brown figure, in thousands and hundreds of feet: “3⁵” means 3,500 ft).
The small purple figures along the route are the distances from the departure, in nautical miles. Drag the map with one
finger, spread two fingers to zoom (during the gesture the map keeps only its lines — airspaces, airways, route with the chosen SID and STAR,
aerodromes and beacons as small rings, the very ones it shows at rest — and its names come back as soon as it stops); “Recentre” (the target, at the top right of the map) comes back to the whole route. The map stays where you put it, even when
the route changes: only “Recentre” (or another flight) reframes it. Coming back to the map (from Fuel, or after “Done”), you find your framing
again as long as the route and the chosen procedures have not changed; otherwise the flight is framed, procedures included. The mission map you were showing (provided map, window at the top left) is found again too, from the Map beside Fuel to the whole Map and back, for the same flight and the same mission, for 12 hours; the address of a mission map comes first. While “Around the flight only” is ticked (Layers),
airspaces and airways are read only near the flight, from afar; untick it or zoom in to see everything.

**The great-circle route.** As soon as the departure and the arrival are known, the map draws the shortest path between them (the great circle) as a thin dotted line, in the muted tint of the route and under it: the gap with your route shows at a glance. Hover or touch the dotted line: the bubble gives its length in NM.

**A direct from the controller.** After a “Direct to…” (Fuel) the map keeps the original route: the abandoned part stays violet, as a thin, pale line, and the direct is drawn as a plain stroke in dark gold with the label “DCT” (never dotted: the dots are the great circle). The profile follows the direct. When you hover (or touch) the name of a point under the profile, the map highlights that point and its two legs, as the route list of Fuel does.

**The proposed alternates.** When Fuel proposes alternate aerodromes for the arrival of the flight, the map puts them forward: **seven at most**, a **green** ring with ✓ (suitable) or an **orange** one with ! (to check), with their identifier alone (the name is in the sheet), never red or grey; the view keeps the arrival and these aerodromes. Touching an aerodrome opens its sheet (state, distance from the arrival, reasons, alternate fuel) and “Propose to Fuel” hands it back to Fuel, which **proposes** it: nothing is taken by itself, you press “Take” in Fuel. A “Proposed alternates” box in the layers panel hides them (unticked, it stays so until the next proposal). The list comes from this device only (never from the repository) and is drawn only for the arrival of the flight shown.
**A point whose position is unknown on this device.** A point read in the workstation’s X-Plane (the point-search fallback) has no position in the deposited flight: it never leaves that workstation. On that workstation the map finds it again and draws it like the others (its tip says “X-Plane, local”); on another device it never draws as certain what it does not know: the leg that leads to that point is in **grey dots**, a note says “Position of ALLRY unknown on this device”, and the profile and the weather cut are “unavailable on this device” (nothing is drawn across the hole). The NM marks resume after the hole at the flight distance computed by Fuel. The times of passage resume the same way after the hole (otherwise none: never a wrong time).

**The proposed routes.** When Fuel computes or checks a route (“Calculate A → B”, “Check”), the map draws the proposed routes: the one taken solid, the others faded, the one you hover in the list thicker, the faulty segments red. On a map alone, the small list shows the first route at once (route highlighted, row marked): touch another route or row to change that choice, then “Choose this route” (always active) takes it: Fuel takes it as its “Take” button does. The map of another flight draws nothing. When the engine says what it checked of a segment, the line shows it: solid = checked, dashed = incomplete, dotted = fallback, red = error; the small list gives the key. The line has the width of the flight’s route: the chosen one solid, the others faded. It tells the nature of the stretch when Fuel gives it: an airway solid with its name along the line, a direct (DCT) dashed, a free route (FRA) dotted, a SID, a STAR or an approach in the procedures' tint, a fault red, and a thinner line when the stretch is not fully checked. The points of the chosen route are marked and named (entry, exit and changes of airway always, the others when there is room). A collapsible key is in the list, and in the map’s legend; hovering a line on the map highlights it.

**The detail and the age of the proposals.** The window of the proposed routes is the same beside Fuel and on the Map alone: it keeps the row whose detail you opened (route, distance, level, deviations), whatever screen you look at it on, and says the time of the computation (“Computed at 14:32Z”); it says “Stale” with “Recompute” (instead of disappearing) when the AIRAC cycle changed, the database changed or — for a route over the NAT — the next day. Beside Fuel, it is Fuel’s “Choose” button that takes the route.

**NAT routes the flight cannot take.** With a flight, the map withdraws (paler, without the levels) the day’s NAT routes it cannot follow: a route of the other sense (its levels are westbound while the flight goes east, or the reverse), or whose validity window does not hold the time the flight reaches its entry (the west end for a flight to the east, the east end for a flight to the west). A route the flight follows is never withdrawn. When the itinerary shown carries the list of the routes the calculation dropped, the map withdraws exactly those (one truth with Fuel); without that list it judges itself: the time is the departure the calculation took (the proposed routes), else the flight’s own; with neither, only the sense counts; a window that cannot be read only drops the time criterion; with no flight, nothing changes.

<a id="maps-procs"></a>**The runway and procedures chosen.** What you chose in Fuel (runway, SID, STAR, approach) is drawn over the route, in its colour and thickness: the SID, the STAR and the approach, from the threshold of the departure runway to the first point of the route, and from the last point of the route to the threshold of the arrival runway. Transitions are dashed; the missed approach appears only close up, with the names of the approach’s points: dotted grey, its name, “missed approach”, written on it; when the end of the STAR and the start of the approach do not meet (no common point), no line joins them and the sheet notes say so (“No published link between …”), and its two ends are named at every scale; a procedure whose point order is unknown is not traced, its points are drawn alone with their code; a leg without a fix (a climb on a heading, for example) is a short stroke along its course, then dashes to the next point; a constant-radius turn is an arc. When the SID does not reach a point of the route, a dashed straight line joins it to the route (likewise for the STAR). A procedure read in part whose track is known is drawn and counted in the distance: what was not read, in particular the leg to the runway, is dashed and counted as a straight line; its points do not enter the flight plan file written for the simulator. Read in part without a track, it is not drawn. A procedure you did not choose is never drawn, and the Layers list has no box for it. The names of the aerodromes and the boxes of the beacons are written over these traces; a label is never placed where the trace would cross it. The procedure’s name is written alone on its trace, followed, in grey, by ONE state at most: “to be checked” (a doubtful approach) or, failing that, “out of date” (a datum kept after its cycle); where its data come from (X-Plane, Little Navmap) is read on the aerodrome’s card. The points of the SID and of the STAR of your flight are named at every scale, like those of the route, when there is room: first the point where the procedure joins the route (unless the route already names it), then the other end, then the intermediate points in the order of the track, never a middle name alone; no name on the aerodrome itself, which already has its own; these names always leave readable the name and the ring of the aerodromes of your flight, the route points, TOC and TOD, with a visible gap, and slide along the track to a free place (with none, the name goes to the end of the track, on the junction side); the approach keeps the zoom rule. From the regional view on (adjustable on the thresholds page), each point carries its constraints; the procedure’s name is written at every scale, over everything else, as on procedure charts: an **underlined** altitude means "at or above", **overlined** "at or below", both "exactly", "5000–7000" "between the two"; "≤ 220 kt" is the speed not to exceed. Under the vertical profile, the points of the SID and of the STAR of your flight are named like those of the route, after them, where there is room (when it lacks: first a point that carries a drawn constraint, then the junction with the route, the other end, the intermediate points); the name of the procedure is written on its segment, like that of an airway; the points of the approach are not named there. The vertical profile follows the same path and shows these constraints as steps (up arrow: at or above, down arrow: at or below, dot: exactly, bar: between two altitudes); their text takes a free place or none, never over a space’s name, TOC / TOD or a level; distances, estimated times and the cursor are measured along that path. The map never changes this choice: touch an aerodrome of the route and its card gives the runway and procedures chosen, with a "Change" button that opens Fuel on the row to change; a "Source" link opens the procedure’s published page (the SIA’s eAIP) in a new tab, a "Chart SID" link (departure), "Chart STAR" and "Chart APP" links (arrival) open the published chart of the procedure (PDF) to check the track, and for a procedure read elsewhere its document’s name shows when hovering the row.

<a id="maps-rwy"></a>**The runways.** Close in, each runway of every aerodrome drawn has its number behind its threshold and a small arrow beyond it, on the axis, pointing to the threshold (never on the runway; if it would fall on a beacon’s symbol, it moves back along the axis until the symbol is clear), and the aerodrome shows its name next to its code ("LFPO Paris-Orly"); in the VFR view, a runway whose circuit hand is known has its number only, the hand arrow says it; the runway chosen in Fuel bold in the colour of the route, departure as arrival, the others thin. They appear only from the zoom set by the airline (Settings › Administration, "Runway thresholds zoom", 11 with no setting); below it, nothing. In "Choose on the map", every runway of the aerodrome is drawn so, the chosen one bold; the choice’s drawings go over the base map’s labels, which are dimmed.

**The direction of an airway.** A one-way airway segment keeps its name label with a point in the allowed direction, at every zoom: the point prolongs the label and is cut from it by a white line; a two-way segment, or one whose source says nothing, carries none. The tooltip of the airway’s name says “one way LMG → NEPIX” or “both ways”.

<a id="maps-choose"></a>**Choosing on the map.** The "On the map" button of a side in Fuel (departure or arrival) opens the map on that aerodrome — as does "Choose on the map" on the card of the departure or arrival aerodrome (touch its pin; full width on a phone): the sheet opens expanded (“Done” stays at its foot, always in sight), the base map and the layers are dimmed and the view fits the aerodrome and its procedures that suit your choice, within 40 NM of it, the aerodrome at the centre (far entries stay out of the frame; a chosen procedure leaving the view widens it to that procedure alone); from the start, every procedure (SID, or STAR and approaches) is drawn, each with its **number** in a disc on its trace and on its row, and its hue (the eight hues in order, the ninth takes the first): **one touch chooses**, on the trace, the disc or the row. The chosen procedure takes the colour of the route and its row says "chosen for the flight"; touching another of the family replaces it; it is removed only through "None" (the others stay drawn, faded). For the runways, the first row is "All"; a chosen runway leaves only the procedures that serve it (the numbers do not change), and changing it keeps the choices that serve the new runway and removes the others, with one line for each removal; choosing a procedure that serves only one runway chooses that runway ("Runway 27 · that of BRAVO 3A"). At the top of the data block, your selection in one line per family ("Runway 31 · ↑ 12 kt", "OKRI5L", "I31 via IAF1"); touching a family’s name ("Runway", "STAR", "Approach") goes to its group and unfolds it. Below, the three families at once — the runway, the SID (departure) or the STAR, the approach (arrival) — in tight rows: three taps in whatever order suits you. Each choice narrows the two other families to what fits it; the rest is folded under one thin line "N more · All", which unfolds it marked ⚠ (it can still be chosen). SIDs leaving and STARs entering on the route you typed come first, under "Towards your route"; the others follow, marked "exit LACOU" or "entry OKRIX". On a direct route (no point and no airway between the two aerodromes), nothing of the kind: they rank by their direction towards the other aerodrome, "Towards LFPO" over the best aligned (within 60°), a small arrow along the way flown on each row. "None" is offered under each title as long as it is not your choice; once chosen it becomes a state ("None · chosen for the flight", no button) that a procedure chosen afterwards replaces. Procedures that differ only by their runway (OKRI5L, OKRI5R) are one row "OKRI5" with its runways as small tags: tapping it chooses the family and narrows the runways, tapping a runway chooses the procedure. Approaches read by their short label ("ILS 06", "RNP 06", with no runway tag since the label says it, the same on the map; the published name on hover); under the chosen approach, "No transition" then its transitions, among them the initial approach segments the SIA publishes for the whole runway ("via ODILO 1A"), in their final’s hue; a chosen STAR leaves only the transitions starting from one of its points (otherwise the transition goes back to “None”); a transition that does not meet the final on a shared point joins it with a dashed line. When the chosen approach does not take up the end of the chosen STAR, the list says so under it, with the sentence of the note under the profile: “No published link between … and …”. Each procedure writes its name beside its disc where there is room. The chosen procedure takes the colour and thickness of the route and keeps its number; its row is a state ("chosen for the flight") with no button: one changes one’s mind by choosing another, or "None". The procedure hovered or touched goes over everything, with its full name; hovering a row of any family highlights its trace, hovering a trace highlights its row; “out of date” (grey): read under an earlier cycle. The aerodrome’s code stays written above the procedures; runway numbers take their place before the beacons, which give way; a number that would fall on a label is not written (the arrow stays). Each runway carries the wind of the METAR already known, said in words: "head 12 kt · cross 6 kt", or "tail 12 kt" (underlined), in green, orange or red by the tailwind and the crosswind; the best-oriented runway (the most head wind, then the least cross wind) comes first, a tail wind last; the tooltip gives the detail and the side the wind comes from (← from the right, → from the left); without a METAR, nothing and the usual order. A tap on a runway sets it (bold); a tap on a procedure, on its row or on the map (the nearest trace within the finger’s target, even where several traces converge), chooses it; nothing is written yet. A procedure that serves one runway sets it when none is chosen; otherwise a line under the group offers the correction, in one tap: "OPAL2E serves 25 — Switch to 25", or "OKRIX5A does not serve 07 — Choose OKRIX5B". "Done", the ✕ cross or Escape take you back to Fuel with everything you chose; Fuel writes it and says what changed; the map writes nothing. To give up without handing anything back: "← Fuel" at the top.

<a id="maps-consult"></a>**Seeing the procedures of another aerodrome.** On the card of an aerodrome where nothing can be written into the flight — your alternate, or any aerodrome other than the departure and the arrival —, the card offers "See on the map"; once a procedure is shown, the row "Alternate" or "Viewing" names it; never "Change" nor "Choose on the map". The button opens the same list as "Choose on the map", on that aerodrome: one touch **shows** a procedure, and only one at a time (showing another removes the previous one, whatever its aerodrome); nothing is written into the flight, nothing is handed back to Fuel. After "Done", the procedure stays drawn, in its number’s hue, under a banner at the top of the map: "Viewing: LFMT · ILS 30R — alternate", or "— not in your flight" for another aerodrome. It enters no computation (fuel, vertical profile, times). The ✕ of the banner removes it; so does closing or unpinning the aerodrome’s card, or pinning another one. The "Ground" button is on the alternate’s card, and on another aerodrome’s card as soon as its ground is known; it opens the list of the taxiways, and the layer draws it close in, like the departure’s.

**The traffic circuit.** The circuits come from the aerodrome’s VAC chart on this workstation: its reviewed traces, otherwise the traces found by the reader, drawn on the same aerodromes as its reporting points and under their own box “VFR circuits” (unticked by default in the IFR view, as the box of the points), and the hands read, as arrows; an aerodrome with no reviewed nor found trace shows only its hands. The Map no longer reads an extraction file. The tracks follow the zoom: the circuits, their heads, the hand arrows and the labels appear only from the runway threshold zoom; below it, the itineraries stay as thin lines with the reporting points, and further out nothing VFR is drawn, except for the aerodrome you pinned or hover: it keeps its reporting points, their links and its itineraries as thin lines. The tracks pass under the aerodromes, the runways, the beacons and the route; every text passes over them, on its pale background; the aerodrome's tag is placed only when a VFR element of that aerodrome is drawn in the view. Every track is a solid line: thick for a traffic circuit, thin for a route; black for aeroplanes, green for helicopters, purple for a departure, whatever the wing. A departure or an arrival, like a route, follows the box “VFR reporting points”; the box “VFR circuits” keeps the traffic circuits only. A departure for which the chart gives no hand has an arrow head at its end away from the aerodrome, when that end can be told. When a runway is chosen for the flight, the circuits of the other runways are grey, under those of the chosen runway (“circuit of another runway” in the legend, after a grey dot); “runway 05” keeps 05L and 05R. The hand arrow of another runway is grey too. The DME of a drawn ILS has no box of its own: the box of the ILS says “(D)” and the ident, the tooltip of the DME gives its channel. When the corner of the ILS is taken (a runway number, an arrow), its box goes further along the runway axis, outward. It carries one label, “role · height” (“departure”, “arrival · 1100 ft (1000)”); the aircraft type is a sign (helicopter, plane, glider, tug, microlight) in the ink of the track, 22 px high, laid along its track with its nose the way the circuit is flown when that way is known (the hand read; a departure nose to its end far from the aerodrome, an arrival to the aerodrome), else upright; no background, set right on the track; the track for all types stays bare, placed where it can be read, over the lines, never on a runway number, an arrow, a runway band or another label; a circuit's label sits astride its own track, the sign on the track and the text beside it (« départ » too), along its downwind if possible; with no place it slides along its track, then the sign stays alone without the text, and the card gives the cote; when it is still to be checked, the aerodrome’s tag says so (“VFR, to be checked”), and the legend under each box names what that box draws (the inks as three dots: black, green, purple). A found trace carries its cote when the reader read it (« 1100 ft (1000) »: the altitude, then the height), and the card gives it a line (« Traffic circuit: right-hand (track read on the VAC) · runway 23 · altitude 1100 ft · height 1000 ft »); with no cote known, the card says once « Traffic circuit altitude not read. Check the VAC. »; when two legends of one track, for different aircraft types, carry different cotes, no number is shown and the card says « Traffic circuit altitude: several values depending on the aircraft type, read the chart. ». When the height read is greater than the altitude read, no number is shown either: the pair is kept as doubtful, nothing is corrected, read the chart. A track that the chart interrupts under the triangle of a reporting point or under a pictogram is drawn in one piece when both its ends fall inside the symbol and it comes out in the same direction; otherwise (a sharp bend, a crossing) it stays cut. In the aerodrome’s content: if its VAC chart is not on this workstation, “Traffic circuit not read for this aerodrome. Check the VAC.”, where “Check the VAC” opens the VAC: the launcher keeps it, reads it and georeferences it, and its hands come with the read, no further gesture; while it is read, “Traffic circuit not read for this aerodrome: VAC kept on this workstation, calibration under way.”; kept and not read, the line says its state and its cause, the same as in Maintenance › Charts (“reading failed” and its reason, “not read yet”, or PDF reading missing from the launcher and what to do); the gesture is on the row of the VAC in « Charts », and on the line of the circuit only when the VAC has no row there; read with no hand found (or a circuit layout not recognised), “Traffic circuit hand not found on the VAC of this aerodrome. Check the VAC.”, with the same link; read, with no hand nor track, “Traffic circuit not read for this aerodrome. Check the VAC.”: the Map does not conclude a left-hand circuit by itself. Without the launcher nothing is drawn. The Map never invents a circuit. **Reviewed traces of the author (SOG-0889 (a)).** When the author has reviewed the aerodrome’s VAC chart on this workstation (launcher), the Map draws his traces as published: open sub-paths, never joined, closed or smoothed, with the arrows the author placed (none is invented) and the altitude on the traffic circuit when it is published; the line in the aerodrome’s content says « reviewed on the VAC », the hand (left or right, only when the VAC publishes it), the runway, the altitude and the height. For that aerodrome the reviewed trace wins over the found traces: never both. A VAC that changed since the review gives no reviewed trace. The warning of the card and the tag on the map speak of what is drawn: if only reviewed traces are shown for the aerodrome, « The VAC chart prevails. » and « VFR, reviewed »; if an extracted element is shown too (a sequence, a point, a found trace), the whole sentence « Extracted from the VAC charts, to be checked… » and « VFR, to be checked » stay (the more cautious wins); if nothing is extracted nor reviewed, neither. « Reviewed » does not mean « guaranteed »: the VAC prevails in every case. **Bosnia and Herzegovina aerodromes:** the traffic circuit WRITTEN in the AD 4 sheet you dropped is said on one line: the published side (« north side »: a side is not a hand), the no-turn limit and the height, in the published unit, then « other instructions in the published text » when not everything could be filed; under the line, the source with the amendment of the page read, and the « Published text » fold holding the sentence as printed (in English, never translated). A text with no readable fact says « instruction to read in the published text » and its fold is open. It is not a guarantee of the AIP: read it. **Reading of the VAC (in progress, to be checked).** When the VAC of the aerodrome is read on this workstation, the card gives the hand of each runway: « Traffic circuit: 32 left-hand · 28 right-hand · 14 not read (reading in progress, to be checked on the VAC). Check the VAC. », your flight’s runway first; two hands published: « left-hand preferred, right-hand possible », or « left-hand and right-hand ». When the reader has read the circuit entries of at least one runway, the card shows one line per runway, all the runways, under « Traffic circuit (reading in progress, to be checked on the VAC) »: « 23 left-hand: glider 1400 ft (1000) · microlight 800 ft (700) », then « 05 right-hand » for a runway without entries: the aircraft type, then the altitude and the height when they are read; the hand is said once; a runway with both hands has one line per hand (« 23 left-hand: glider 1500 ft (1400) », then « 23 right-hand: powered aircraft 1100 ft (1000) »), and when a preference is read, each line says it (« 23 left-hand, preferred: … », « 23 right-hand, possible: … »); several entries are separated by « · ». The types are those the chart names: powered aircraft, glider, microlight, towing aircraft, rotary wing, jet, turboprop, all aircraft. « category unread »: the reader has read the entry but cannot say which aircraft type it is for; it may apply to one of them only, read the VAC. An entry received malformed is never shown with a guessed value: the reading of the airfield is then not shown. This reading draws nothing: the VAC gives no track. With no chart published for the aerodrome, the card gives the regulatory left hand: « (regulatory, nothing published) ». This hand comes from SERA.3225 c) (Implementing Regulation (EU) No 923/2012, consolidated 15 February 2024): see [Reference texts](#references-air). On the map, in the VFR view, a short curved arrow draws the last turn of each runway read: from the side of the hand, it ends pointing to the threshold, on the axis, and appears only where the runway is drawn; two hands: two full arrows, the preference is read on the card. It is a symbol, not a track: its size does not change with the zoom. The VAC reader has several versions: a version validated on reference aerodromes gives the hand without a reserve (“Traffic circuit: 05 left-hand”); a version readable but not yet validated gives it with “(reading in progress, to be checked on the VAC)”; a VAC read by a reader newer than the suite is not shown: “Traffic circuit not shown: the VAC is read by a reader newer than the suite. Check the VAC.”. “Traffic circuit not read for this aerodrome.” is only said of a VAC really not read. The aerodrome’s tag on the map speaks of everything drawn in VFR (points, sequences, tracks, hands): “VFR, to be checked” as soon as an element comes from an automatic reading that is not validated; “VFR, reviewed” when everything was reviewed by a person; no tag when the hand comes from a validated reader, alone or with reviewed tracks.

<a id="maps-ground"></a>**The ground of an aerodrome.** The “Ground” button of the aerodrome card, or the “Ground: search a taxiway, a stand, a holding point” button (a list) in the map’s column of buttons (it appears when the view shows the flight’s departure or arrival, from zoom 11), opens the list of its taxiways, stands and holding points: a field filters by name (no case, no accent), chips choose the kind, and hovering or touching a row highlights it on the map (the touch frames it). On the map, a touch on a taxiway or a stand opens its row; a touch elsewhere in the aerodrome (between the runways and the taxiways) opens the aerodrome’s card, and the flight’s departure and arrival can be touched without aiming: the touch zone is 44 px across at any zoom and comes before anything else under the finger. The layer is drawn close up (taxiways and their names, holds (red sign, white letters) from zoom 13, stands at 16); a name that found no place is marked “not drawn” in the list. The ground is read with the aerodrome’s procedures: until they are read, the panel says so and links to the procedures; once read, it shows the date. Data © OpenStreetMap contributors, ODbL. If the ground could not be read, the panel says so with the reason and offers “Try again” (the ground alone, without reading the procedures again). The runway is the strongest thing on the aerodrome: a wide opaque band from threshold to threshold (black by day, white at night, with an inverted dashed axis), painted above the taxiways and under your route and the aerodrome name; taxiways are thinner and paler, and their name is never placed on the band nor on the red bar of a hold point (it moves along its taxiway, and drops only for lack of room: the hold point comes before the name).

**The loupe: find a place.** The loupe in the column of buttons opens a field: type a code or the start of a name (“LFMT”, “toul”), and the map proposes aerodromes (each with its nature when the base knows it, “microlight site” for instance, a word never cut: on a narrow screen, the name is shortened instead; a closed aerodrome is proposed only by its full code or full name, with “closed”), heliports, navaids, points and towns of the base. A choice centres the map on the place and puts a red mark there; “Aerodrome sheet” opens the sheet of an aerodrome, “Add to the route” (with a flight) inserts it where it lengthens the route least; a place already on the route (its departure, its arrival, one of its points) leaves that button off, the reason written under it. Escape, or the cross, closes the loupe and removes the mark. Without an aeronautical base on this device, the loupe says so, with the same gesture as Fuel, instead of “No place found”. Airspaces (R, D, P) cannot be searched yet.

<a id="maps-coverage"></a>**Coverage.** The "Coverage" layer (in the layers list, off to start with, switched on by its box only) colours the aerodromes by what this device can give of their procedures: **green**, they are held (published, entered by hand or read on this computer); **orange**, they are held but partly read (pages not read, records to check: the aerodrome’s card says how many) or they are read on demand (France through the SIA’s eAIP, a State whose tables can be read, an aerodrome of Little Navmap’s local database); **red**, nothing readable (images only, prose text, nothing on this computer). The legend (the "i" chip of the data block) gives one line per colour while the layer is shown. Only the visible aerodromes are asked. Touch an aerodrome: its card adds a line with the pin, the level and the reason (“out of date” when the procedures held are from an earlier cycle, then how many SIDs, STARs and approaches are held). When the device cannot give this information, the layer is not offered.

<a id="maps-weather"></a>**The profile and the cursor.** In the data block under the map, the vertical profile cuts through the route from end to end: the terrain,
the airspaces you enter at the planned altitude, and the flight path in purple. Slide your finger along the profile: a
blue cursor follows it, and the same cursor moves on the map. Tap the route on the map to put it there. The line below
the profile says what is under the cursor: distance from the departure, planned altitude and terrain altitude (both above sea level, AMSL), height above ground (their difference), and the
airspace you are in at that point. Under the map, this data block shows the profile; the list of airspaces at a point or
an airfield’s reporting points open in its place when you ask for them, and the profile comes back when they are closed. The cloud chip, (the three chips — profile, cloud, “i” — are always in the top line, at the right; one with nothing to show is only greyed out), replaces it (the profile chip brings it back) with the weather
cross-section along the route (wind, temperature, cloud, icing) against the flight’s level; the cross-section follows the same cursor, and a tap on
it moves the cursor. The “Route weather” button is the one action: it shows the forecast already kept, otherwise it reads it, then names the model chosen by the middle of the route (“Route weather · AROME 12 h”); when the run is more than 12 h old (a forecast kept on the device, offline), its age is said in words, in alert (“AROME, run of 29/11 at 12 h UTC (28 h ago)”); this name is written on a line above the cut, not only in the tooltip of the button; from the tap, the sheet says “Reading the route weather…” with the seconds elapsed and the button is busy (ten taps are one reading); the reading stops after 20 s; the end is always said: the cut, or the reason (offline, daily limit, over 20 s, HTTP answer, nothing received, flight without a level) with “Try again”. The last chip, “i” (greyed out while the drawing has no legend), opens the legend of the profile over it (what each line, band and mark is); dragging a finger on the cross-section moves the cursor like on the profile. The profile and the cross-section are drawn to the exact height of the block, their distance axis always in view: on a low block they drop level labels, never the axis.

<a id="maps-profile-spaces"></a>**The profile’s airspaces.** The profile shows only the airspaces the planned vertical path enters (within 500 ft); overlapping sectors of one family (Dublin’s CTAs) make one envelope there, named by the family; free route airspace (FRA) and W or weather research areas appear only when the "Other airspaces" layer is on; at most seven airspaces are named, the others in the list below. The airways the route follows are named blocks there (« UN460 », floor – ceiling): where a space of a higher class (A to D) covers them, that space is drawn, not the airway; a class F space covers nothing. Class E, F and G spaces are drawn in a light fill and named last, so as not to hide the rest.

**The airspaces by zoom and complexity.** The display depends on the zoom and the complexity step only: all the spaces, the big families (FIR and UIR, TMA and CTA, CTR) included, are read in the flight’s corridor while “Around the flight only” is ticked, over the whole view otherwise (the notes say so, and how to see more); each family appears at its own zoom threshold, which one step of complexity shifts by one level. The size of the sheet changes nothing. FIR exist in the published bases for France only.

**The sheet of an airspace.** Touch a space — its block in the profile, or its row in the list of the spaces at a point of the map (no hover: a finger has none, and conditions run to several lines) — and its sheet opens: name and type (a P says “prohibited”), limits, the activation published (AZBA, NOTAM), hours and AIP conditions when the base carries them, unit and frequency, source and date. A frank line remains for R, D, TSA and TRA areas: “actual activity not known: published hours only (neither NOTAM nor AZBA read)”. Seven lines, then “n more”. The current SIA base does not carry the hours or the remarks yet: the sheet says so. In the profile, a first tap on a block chooses it (it is highlighted, its name and limits show over the profile with a “Sheet” button); a second tap on that block, or the button, opens the sheet; a tap elsewhere chooses nothing: the profile is never replaced without an explicit gesture. The sheet keeps the stack of the point’s spaces: blocks floor → ceiling on the level scale, framed on their limits (never empty), the chosen one highlighted; a tap on a block changes the sheet. It sits beside the stack in a wide view, under it on a phone, where the stack stays at the top while the sheet scrolls.

**In the sheet of an R, D or P zone.** Beside the code, the usual name as published (“R 12 — MONT SAINT MICHEL”); then, when the base carries them, the nature of the hazard and the authority with the conditions of penetration (ENR 5.1 of the AIP of France: French then English in the same cell, as published, never translated), the hours, the AIP conditions and remarks, the unit and frequency, and the source with the cycle of the text. An openAIP zone is said to be community-maintained. A field the source does not give shows nothing: no hours are ever invented.

<a id="maps-profile-zoom"></a>**Zooming the profile.** To read the profile precisely, tighten it on part of the flight: pinch it with two fingers (the middle of the fingers stays in place) and drag with two fingers to move the window; one finger stays the reading cursor. The altitude scale refits to what the window shows (that is where the precision comes from), the distance marks (NM) tighten with it, and points outside the window are not drawn. A double tap goes back to the whole flight, as does the “Whole flight” button, which appears in the top line while the profile is zoomed. On a screen: the wheel zooms around the pointer (with Ctrl always; without Ctrl unless the profile moves with a page that scrolls; the side pane of Fuel stays in place, so the wheel zooms there too), the horizontal wheel moves the tight window, a drag does too (on the whole flight the drag is the reading cursor), Shift + drag draws a rectangle on the distances and zooms it, a double click goes back to the whole flight. The zoom is kept while the page stays open and the route does not change; it is never stored. The weather cross-section zooms the same way (same gestures, same “Whole flight” button) and the window is the same for both: zoom on one, switch to the other with the chip, and you find the same part of the flight; the cross-section also refits its height scale to what it shows.

**The mission of the flight.** When the flight carries a mission, the “Mission <identifier>” chip is on the sheet’s header line, to the right of “Layers”: a touch opens the mission sheet in Fuel (the same chip as in Fuel’s header). A flight without a mission has no chip.

**A fixed screen.** Nothing between the header and the map: the map and the data block fill the screen, and nothing scrolls but the block’s content. The buttons sit on the map: on the right, from the top, “Edit the route” (the pencil), “Recentre”, the map mode, “Edit on the map” (the four arrows) and, last, full screen (Escape leaves it). “Layers” sits on the sheet’s line, left of its grip, next to what it opens; with nothing to draw, the sheet is that line alone. The block is a sheet: drag its top line (the small bar; at its normal height the line carries no title above a profile or a cross-section, only the three chips) up to enlarge it, down to shrink it to
that line, which leaves the whole height to the map; a tap on the line collapses it or brings it back to its normal
height.

**Six map modes.** The mode button, at the right of the map, shows the chosen mode; tap it to see the six modes. “Low IFR”:
low airways, airspaces, minimum altitudes and beacons. “High IFR”: upper airways (UN…, UM…), airspaces above FL195.
“VFR”: topographic background with towns, the airspaces that matter in VFR, reporting points and obstacles. “Topo”: the
OpenTopoMap base (relief and contour lines in its tiles; “© OpenTopoMap, © OpenStreetMap” under the “i”), with only airfields, towns and obstacles, no racetracks and no RTBA; the “Contour lines” box is greyed on that base (it carries its own); if its tiles do not come, the Map says so (“topographic base unavailable: fallback base”) and takes the former base back with the shaded relief and our own contour lines (every 500 ft or 100 m depending on your unit, the index contours numbered), the box then acts; a ticked “Contour lines” box that shows nothing says they only appear from zoom 9. The “Shaded relief” box switches the relief off in the views that have it (the VFR of a mission map, the fallback base), and the graduated frame (latitude and longitude degrees) is ticked in the VFR and topographic views. “OAT”: military flight, the IFR of your level plus the air refuelling tracks,
the day’s NAT tracks, the R, D, P, TSA, TRA, CBA areas and the low-flying network at all levels. “Auto” chooses from
your flight’s level (High IFR from FL195). The mode is kept on this device.

**The closer you zoom, the more it tells.** From afar, the map shows only the large airfields, the airways and their
names. Closer: the airway points (triangles and beacons), each airway’s minimum level (“F195”), then the segment’s
distance, its track (“097°”), the reporting points and the obstacles. Close up, each obstacle carries its height above
ground, and the elevation of its top in brackets (“434 AGL (771)”). An aerodrome is drawn as the base describes it: a grass aerodrome is an aerodrome, an aerodrome whose status is not published is drawn like the others; ULM platforms and restricted aerodromes appear close up, and can be touched as soon as they are drawn. When room is short, an aerodrome’s code gives way to the route’s points, the reporting points and the beacons: it is not written at that zoom, its symbol stays, and a touch opens its sheet.

<a id="maps-layers"></a>**Layers.** The layers button, at the left of the map, opens in the data block, in place of the profile, the list of what the map draws (the ✕ brings the profile back). First, under the flight selector, the “Complexity” slider: it acts as if the zoom were different, one zoom level per step (−4 to +4) — fewer details to the left, more to the right. What each zoom shows is set by the administrator (Settings, “Administration” card). Then the line “Aerodromes”; under it, their five signs, each with its box and its word: paved runway, no known paved runway, water, military or private, heliport. An unticked box takes the aerodromes of that sign off the map; those of your flight (departure, arrival, alternates) are always drawn, and so is the one whose card you open (the search still finds it). All are ticked by default except “heliport”, ticked by default only when the flight’s aircraft is a helicopter; your choice is kept, the reset button of the list gives the defaults back. Then the airspace families (TMA /
CTR, D / R / P, FIR, others), lower and upper airways, beacons, airway points, VFR reporting points, obstacles, minimum
altitudes, towns, graticule, alternate, airspace names, airway names. Tick or untick: the map follows, and your choice
is kept for this setting on this device. “Reset all” goes back to the original choice. At the top, “Around the flight only
(faster)”, ticked by default in IFR, keeps airspaces and airways near the flight: the pane title then ends with “around
the flight”, and the “i” chip says nothing is read outside the corridor; unticked (“otherwise the whole view”), the whole
view is read, at the same density everywhere, filtered by complexity alone — except a view wider than 3,000 NM, read around
the flight anyway (the box says so, with its reason). Unticking the box lowers the Complexity at once when the view is wide (a line says so); raise it if you wish, and ticking again gives the earlier one back. Close up, everything is drawn anyway. Each element of the map has its zoom range: VFR reporting points appear only
very close, CTRs close up, TMAs in a medium view, FIRs from afar. The size of the map counts too: in a small frame
(phone, pane of the dual view) it shows fewer elements than a large one at the same zoom, as if you were further out
(the zoom is corrected by the mean of the frame’s height and width, 900 px meaning no correction). Under its threshold, a ticked layer says so on the line under its box: “Layer hidden at this zoom: zoom in.” (the upper airways; the towns, under the threshold of the medium towns). The line follows the zoom; its place is held while the layer is ticked.

<a id="maps-airspaces"></a>**Tap or hover to learn more.** Tap, click or hover over an airway’s name, an airspace’s label or a wind barb: a small
bubble gives the essentials in two lines — for an airway, the segment (point → point), its distance, its tracks, its
floor and ceiling; for an airspace, its name and its limits in AIP notation (“TMA 8 AQUITAINE 2000|FL145 D”). Tapped
elsewhere inside an airspace, the data block under the map shows the airspaces under your finger, one or several, in
place of the profile: a chart of levels, like the vertical profile (one numbered column per airspace, from its floor to
its ceiling), then the numbered list with their limits, read like the vertical axis: the highest on top (number 1 is the airspace with the highest ceiling, on the left of the chart), the lowest at the bottom. FIRs, UIRs, SIVs and control sectors without limits, like any airspace from the surface to the ceiling, are neither drawn nor counted (you do not cross them): their names read on a folded line “Also here (n)” under the list and on a last grey line of the hover bubble (“Also here: FIR PARIS · SIV POITIERS”), the FIR or the SIV to call, without a column. The ✕, Escape or a tap on an empty spot of the map close it and
the profile comes back, another tap on airspaces replaces it; moving the map leaves it. The map neither moves nor
changes size. The hover bubble follows the pointer, stays 5 seconds, gives way to the next one, and closes with a tap
elsewhere or a move of the map. Over a beacon, the bubble gives its type, ident and frequency; where several beacons
share a place, the map keeps the most useful one (VOR, TACAN or DME, then NDB, then ILS) and the bubble names the others
(“also here: ILS 25L BG 109.9”). On the profile, your finger or the mouse give the airspaces crossed in the same way.

<a id="maps-vfr"></a>**The VFR reporting points of an airfield.** Move the mouse over an airfield: its reporting points and the sequences
taken from its VAC charts light up (named circles, lines between the points). On the map, a reporting point carries
only its short code (“NA”, “E”, “SE”…), so that the map stays legible; the long name is in the bubble and in the list.
Tap the airfield: the map zooms in on its points when they are crowded, and the data block (its line says the code, then the nature of the airfield when the base knows it — “closed”, “altiport”, “microlight site”… —, then the name) under the map, in place of
the profile, gives the list of points (code, long name, restrictions), the sequences (with the VAC page), then the
instructions of the VAC, folded page by page; it scrolls when the content is long. It stays open while you move the map:
the ✕ or Escape closes it and the profile comes back, another airfield replaces it. The drawing of an airfield you tapped stays when you tap another one: you can follow several airfields at once; the ✕ removes the one of the card. Tapping a reporting point opens its
airfield’s content in the same way, that point first. In VFR mode, the points of the departure, arrival and alternate airfields are
shown automatically; close up (at the zoom of the reporting points), those of the airfields in view too, the six nearest to the centre. A sequence is a thin solid line, read by the analysis or reviewed by the author (the reviewed route then replaces the sequences read for the aerodrome); a mere straight line between two reporting points, when no track is read, is thinner and pale; the dash is kept for variants. These data are extracted automatically from the VAC: they are marked “to be checked” and are not
the published route; the VAC chart prevails. When the airfield has been analysed by hand, the block says so, the routes
carry their name, runways and conditions, a track read follows the VAC chart and an arrow marks a
one-way route. The reporting points of the database are always there, in black for aeroplanes and in green for
helicopters; the sequences and instructions of the VAC are added once the administrator has imported them (Settings ›
Maintenance). A reporting point is one line in the list and one label on the map, even when the database and the VAC chart both name
it: the line keeps the database’s description and published position, and says “VAC position 1.2 NM away” when the VAC chart puts it more than half
a mile from there. When an airfield has both its visual approach chart (VAC) and its helicopter chart (VACH) on this workstation, they are read together: the reporting points of both are in the same list and on the map. Two nearby points that the charts name with two different codes stay two points. A point given by the helicopter chart alone says so after its name: « HA (helicopters) ». A chart that arrives after the other in the same cycle has the airfield read again, with no action from you. This holds for airfields with a four-letter code; the reading remains partial: what the reader has not read is not shown, the charts prevail.

<a id="maps-started"></a>**In flight.** Once the flight is started in Fuel, the map shows where you should be (hollow aircraft, “planned 14:32Z”)
and where you are (filled aircraft, turned to your track, with the flown trail dotted, since departure, kept across a change of tab). In the data block’s notes, under the profile, a line gives the difference: ahead or late (minutes and NM), how many NM off the route, and your altitude against the
planned one; the profile shows both altitudes. Close up, each point carries its estimated time (ETA) under its name, never over an airfield, in UTC (“14:52Z”), the local time in brackets at departure and arrival. “Follow” keeps the
map on your position; moving the map stops it. It is shown only when the position is known, and it appears not pressed: the map never moves by itself under your finger (the one exception: you arrive by the “Flight in progress › Map” line of the status, it is then set as soon as the position is known, if you have not moved the map). If the position is lost and comes back, it returns pressed only if it was pressed and you have not moved the map meanwhile. “Follow” never changes the zoom: when the aircraft and its planned position (the hollow aircraft “planned 14:32Z”) fit together in the view, the map is centred between the two; otherwise on the aircraft, which always has priority. Without a position (GPS or network not enabled) there is no “Follow” button at all (not even greyed: it appears only once the position is known), a notification says so once, the line stays in the notes with an “Enable the position” button; a position older than 2 minutes is greyed. The line ends with the position’s source: GPS, network,
IVAO, VATSIM, X-Plane or Little Navmap. The estimated times are also shown for a flight dated in Fuel, before it leaves. Once arrived, the note “Arrived” replaces the line and “Follow” goes; a diversion is said in the notes.

**The flight follow-up.** During a started flight a follow-up sits UNDER the map (never over it: it hides neither the aircraft nor the route): on a phone one line — “LUGEN 5 min → 124°”, the next point, the time to it and the track that follows, the one of the navigation plan —, which you touch to open (it starts folded; unfolded, it folds the bottom sheet to its handle, and opening the sheet folds it to its line: one panel unfolded at a time, the map keeps at least half of the height); on a screen of 1 000 px and more, a 340 px column to the right of the map, which shrinks. Open: NEXT POINT (the time and distance, “then track … to …”), then three cells: DESCENT (the time and distance before the start of the descent, or “descending”), PLANNED AT THE POINT (the planned time and the fuel remaining) and SAFETY. Without a real position the line says “From the plan — GPS or network not enabled”. No speed is invented: without a real ground speed nor a true airspeed in the sheet, the line gives the point, its distance and the track (“NEPIX 62 NM → 125°”), no time; unfolded, the follow-up says why, with “Complete the sheet”, and ahead or late is said in NM. The navigation plan then keeps its legs, distances and tracks, its times “—”, and says the cause once, at its head (not when the unfolded follow-up beside it already says it); on a phone, the track takes the heading’s column (on a wide screen it has its own column). “Planned at the point” gives a fuel only for a flight with a quote. When the flight has started but the follow-up has nothing to say, the line says so in its place, without a gesture: “Flight follow-up unavailable: a mission map is shown / the flight has arrived / the route has fewer than two points / no position, no quote from Fuel / position unknown.”; and if the flight in progress is another route than the one the Map shows: “Flight in progress: A → B. The Map shows another route.” (said only when the course really differs: if only the start or the phase differs, the Map takes the flight of the frame again by itself, outside the edit of the route, and the follow-up comes back with no sentence) **The live marker.** On the ground, with the simulator, the Map asks the frame for a fix every 2 s and draws the aircraft marker and its trail between two writings of the flight, without redrawing the map; it moves only by 2 m or more, or 3° or more, and at rest nothing is redrawn; with no fix for 20 s, the marker written in the flight comes back.

**Winds aloft.** When Fuel has the wind forecast at the flight level, the map shows it as barbs along the route: at
each point, and every 50 NM between two points. The staff points to where the wind comes from; a pennant is 50 kt, a
barb 10 kt, a half barb 5 kt. Tap a barb (or move the mouse over it): the bubble gives the direction, the speed, the
temperature, the level and the forecast hour. The barbs never sit on the route line: they are shifted off it, one on the
left of the direction of flight, the next on the right, at least 48 screen points apart. The “Winds aloft” layer hides them.
The barbs are read from the same forecast as the weather cross-section (nothing more is asked): if the cross-section has wind, the map has. Where the chosen model does not cover the route (the middle of the route chooses it) there is no arrow: the bubble says “No wind here (outside ARPEGE)”; never the same arrow repeated. The “Route weather” gesture then reads the covering model (GFS) for those holes, and each barb says its model in the bubble. On a view more than 3,000 NM wide (a route to another continent) the barbs are hidden and the notes say so: zoom in to see them.

**Online controllers.** The layer “Online controllers (IVAO / VATSIM)” (off at first) reads the public feeds of both networks every 90 s while it is on. Each controller is a small chip at its aerodrome, in the tint of its network (IVAO cyan, VATSIM orange), its letter and its edge white, by day as by night; touching it gives the positions, their frequencies and their network. The perimeter of a controller online is edged, inside, with a band in the tint of its network, on its outer contour only: for a tower, the CTR that contains its aerodrome; for an approach, the whole TMA family that covers its aerodrome; for a centre, the FIR of its code. When several families lie above the aerodrome, the database does not say which: only the chip stays, and its bubble says “Perimeter not known to the database.”. During a started flight, the follow-up says “Inside: ZZEX_APP 120.500 (IVAO)” when the aircraft is in the perimeter at its altitude, and “Soon: … · 2 min” when it enters within the next 2 minutes or 5 NM (folded, its line says it short: “ZZEX_APP 2 min”); each line is preceded by the network’s chip, the one of the map, and “Soon” is written in the warning ink; a note says it once per controller and closes by itself after 8 s; touching it shows the airspace. An altitude outside the airspace’s limits says nothing. The entry warning is given while the Map is open.

![The chips of the online controllers at an aerodrome, by night then by day: IVAO tower and ATIS in cyan, VATSIM ground in orange, white letter and edge](manual/img/atc-pastilles.png)

**Steps.** If the route sets a level at some points in Fuel, the profile draws the steps: climb, level-off, new
climb or descent, with the top of climb and top of descent computed again. The route’s waypoints are also marked on
the profile.

**Climb and descent.** The purple diamonds mark the top of climb (TOC) and the top of descent (TOD), on the map as on
the profile. They come from the Fuel calculation; without it, the map estimates them with common rates of climb and
descent, and then write « ≈ » before TOC / TOD on the map (« ≈ TOC ») and after on the profile (« TOC ≈ 62 NM »). When room is short, the map writes the aerodrome’s name first, then the runway numbers, the beacons, the
procedures, the route (names, times, TOC / TOD), then the rest; an estimated time or the name of TOC / TOD slides
along the route before it gives up (the diamond stays).

**A flight that names a mission.** The map stays the flight’s, with all it can do (weather, procedures, route editing, Layers boxes, proposed routes); the mission is drawn over it: its zones, its points with a role (departure, arrival, target…) and, at the top left, a window giving its title, identifier, family and two lists: “Provided map” (“Flight” first, then the mission’s maps: choosing one shows it on the spot, Fuel stays beside, “Flight” goes back to the flight) and “View”.

**Mission maps.** A mission opens from Missions (“See on the Map”), or from the window of a flight that names it; a window at the top left of the map is the only place to choose the mission, its provided map (overview, target, detail…) and its view; the Layers tab only sets what is shown.
Each map is redrawn as in
the studio: same frame, same display profile, with the mission’s points, its hatched areas and its route. The vertical
profile then shows the mission’s.
A provided map (chosen in the window of a flight, or “See on the Map” from Missions) gives: a banner at the top gives its title, identifier, family, the provided map shown and, when there are several, the choice among them (seven at most). Zones are a light flat tint with their name, points carry their role (departure, arrival, target…), and the legend (“i”) names them. The list of views of the banner depends on the mission’s family: civil, VFR, IFR and base only; military, VFR, topographic, IFR and low-level transit (RTBA and refuelling); rescue, search, customs, VFR, topographic, low IFR and high IFR. The banner’s dash « − » folds it (nothing is abandoned: a button of the column, at the right of the map, opens it again). The cross of the banner of a mission in preparation asks first: « Abandon the preparation of the mission? »; refused, nothing changes; accepted, the banner, the chosen map and the points the mission imposes go (your other points stay) and you are back on the flight with all its layers; another mission is chosen in the layers list. The map opens in the view of its use: the profile carried by the map’s YAML comes first; otherwise the target, detail, rendezvous and zone maps of an operational mission (SAR, MEDEVAC, FIRE, LE, ISR, COMBAT, MARITIME, AAR, AIRLIFT, COMMAND: everything but commercial) open in VFR topo (relief, obstacles, VRPs, VFR aerodromes, low spaces), the general map and a commercial mission keep the flight’s view. The banner offers “View”: VFR topo, IFR or Base map only; the choice is kept for that map on the device, and removing the banner gives the flight’s view back.

**A mission in several parts.** The map shows only what the pilot may see: what belongs to a part not yet opened (a place, a zone, the target) is neither drawn nor named, nothing even says it exists; when the part opens in flight, its places appear. The state of the open parts is the one “Mission assignment” keeps on this device: when it is missing, or when the mission is not yours, the map stays at the visible part. A mission with no hidden part is drawn as always.

<a id="maps-edit"></a>**Editing the route on the map.** Tap “Edit on the map” (the four arrows, at the right of the map; a fold “How to”, at the top left of the map, gives the help of the mode): the waypoints get a circle. Drag a point onto
a fix, a beacon or an airfield: it settles there (dropped elsewhere, it becomes a free point named by its coordinates,
such as 4530N00030E). To add a point, tap “+” (in the same column), then tap the place you want (or keep pressing for half a
second): on a fix, a beacon or an airfield it settles there, elsewhere it is a free point; it is added to the nearest
segment. A simple tap adds nothing: it shows the bubble. Tap a route point: its card gives its level and offers
“Remove”. A point the mission imposes (rendezvous, target, source; a filled square, “set by the mission” on its card) is neither moved nor removed: the pilot keeps the other points. Departure and arrival do not move here. On the profile, drag a level up or down: the level changes from the
point that opens that segment, in steps of FL10 (on the first segment, it is the flight’s level); in a point’s card, “−”
and “+” do the same. “Undo” takes back the last gesture. Each change is saved in the flight at once, and Fuel redoes the
quote; the profile follows. Tapping the button again (or Escape) closes the mode, and the map moves under your finger again. To type the route as
text, the pencil at the top of the right column (“Edit the route”) opens Fuel’s Route step. While the mode is on, the right column keeps only “Edit on the map”, “+”, “Undo”, “Recentre” and full screen.

**Overlaying a chart.** In « Flight charts » and in the « Charts » section of an aerodrome, a chart georeferenced on this workstation has the « Overlay » button: it is laid over the map, one at a time, and the view does not move: touching the title of its banner brings the view onto it; laid wholly off the screen, the note « Chart laid off the screen. » offers it with « Show ». The aerodrome plan of a VAC page has its own row, just under the row of its page: « … · aerodrome plan ». A VAC of several pages has one row per georeferenced page, named by its page number in the PDF, the one of Maintenance › Charts: « Visual approach (VAC) · page 2 »; that name does not change when another page gets georeferenced. Under its georeferenced sheets, one grouped line tells the other pages of the VAC not georeferenced yet, « 2 other pages of this VAC are not georeferenced. », a link to this VAC in Maintenance › Charts; a page judged « not a map » is not counted, and the line is silent at zero. A chart georeferenced automatically, a VAC or a procedure chart (approach, departure, arrival) georeferenced by its graduations, carries « automatic georeferencing, to be checked » on the banner of the laid chart; a chart georeferenced by hand or published georeferenced does not. The banner says what the chart is, the aerodrome, the kind and its name (for a procedure, its designation, without repeating its kind: « LFXC · IAC · RNP RWY 05 », « LFXC · SID · RWY 21 — LUGEN 1A »; a title read from the publisher stays whole), then which sheet: « LFXC · VAC · page 2 » (the name of a VAC that only repeats its kind is left out), « LFXC · VAC » for a VAC of one sheet. When both do not fit on one line, the sheet moves whole to the next line: « LFXC · IAC · RNP RWY 05 », then under it « page 2 · aerodrome plan »; the row of the sheet in the list does the same, with the whole name: « Approach RNP RWY 05 ». Only what the chart is may be cut, the aerodrome first, the designation last, never the sheet. An approach with several georeferenced pages has one row per page. A procedure chart (approach, departure, arrival) is overlaid by its chart: read and georeferenced on this workstation, it offers « Overlay », even when no procedure record names it; a chart that carries several procedures has one row and is laid once. An approach chart that cannot be overlaid says its cause on its row, and what to do: « IAC chart not yet on this workstation: open it and the launcher keeps it and reads it. » (while it is read: « kept on this workstation, calibration under way », until the reading ends, even when the aerodrome is opened again, never « not yet on this workstation »; as soon as the launcher has said that it keeps the chart, its row says « kept on this workstation », then what it read of it, without reopening the card; if it refuses or does not answer, the original opens on its own site and the row keeps « not yet on this workstation »; it offers « Overlay » once read); for a chart of a past cycle, when this workstation stayed at the old cycle, « IAC chart of a past cycle: this workstation does not have the cycle in force. Update the base in Data. », « Data » opening the head of the page, and, when this workstation is up to date, « IAC chart cited by the flight: it is no longer published in the cycle in force. »; « IAC chart cannot be overlaid: its automatic georeferencing failed. Calibrate by hand » (this chart's hand calibration in Maintenance › Charts; greyed with its reason below the Everyday level or away from the launcher), the link opening Charts on its page. A departure or arrival chart (SID, STAR) is georeferenced like an approach, by the graduations of the frame of its plan; read on this workstation and not georeferenced, it says its cause like an approach: « SID chart cannot be overlaid: its automatic georeferencing failed. », followed by « Calibrate by hand » (this chart's calibration in Maintenance › Charts; greyed with its reason below the Everyday level or away from the launcher). Missing from this workstation, a departure or arrival chart says its cause as an approach does: « SID chart not yet on this workstation: open it and the launcher keeps it and reads it. » (while it is read: « kept on this workstation, being read »). A chart kept and not read says its state under its title, in grey (“reading failed” and its reason, “not read yet”); when each chart of the aerodrome not read says so, “Charts not read yet.” is no longer written. While the launcher reads the charts, the line of the aerodrome says « The charts of this workstation are being read. ». When several charts of a group share a cause, each row says it in short words and the sentence is written once, at the foot of the group. If the original of the chart is missing from this workstation when you overlay it, its row says so: “original missing from this workstation: reopen the chart”; “reopen” opens the chart, the launcher keeps it again, and “Overlay” stays offered. A chart that the PDF reader cannot draw says “Unreadable chart: it is not overlaid.”. If the launcher is not answering, the frame’s note says so: “The workstation’s launcher is not answering: start it again, then retry.”, only once even if several charts fail; “Retry”, once the launcher is found again, lays the last of these charts with no other gesture. A chart whose reading data the suite refuses says so on its row, « reading failed, data refused », with « Try again »; its link stays, without « Overlay », and the other charts of the aerodrome are still served.

**What the laid chart covers.** The laid chart sits over what the base draws (airspaces, airways, beacons, aerodromes and their runways, reporting points, tracks read on the VACs, the ground) and under what belongs to the flight: the route and its procedures, their names, distances and headings, TOC and TOD, the chosen runway, the alternate, the winds, the online controllers, the mission, the aircraft’s position. It is laid at 100 %; the slider of its chip makes it transparent and shows what lies under it. Outside its frame, nothing changes. A tap on the laid chart takes the object of the base under it, and the tooltip or the sheet says its name: if the chart is badly georeferenced, it is not the object drawn on the chart at that place.

**Route not saved.** If the device’s storage refuses the write (full, out of order), the Map says so once and keeps your edit in memory, even if you leave the Map without saving anything, for example to free some space in Settings › Offline data: when you come back, the Map writes it again and the edited route is on the screen. It also tries again at each gesture. The same goes for the cross of a mission’s window.

## Without network

**What works without network.** The map, the airspaces, the airfields, the beacons and the profile stay available
offline for the areas already viewed, and for those kept in Settings › Offline data. Keep the area of your flight there
before you leave: everything will be there, even without network.

**The base map.** The background (roads, towns, coloured terrain) comes from the Internet. Without network, the map is
drawn on a plain background with country outlines, and a line says so; everything else is there.

**The profile terrain.** The profile terrain also comes from the Internet. Without network, the profile shows instead
the minimum safe altitude of each square crossed (in brown dashes), and a line says so.

## Special cases

**No flight.** Without a prepared flight, a card at the top of the map offers “Open Fuel” (unless Fuel is already shown beside it) and, under it, says the state of the aeronautical base of this computer. The map opens on your home aerodrome (Settings › Identity), in the middle of the visible part; touching it opens its sheet. Without a home aerodrome, the card offers “Set my home aerodrome”. The mission maps stay available from the layers list.

**Flight across the date line.** A flight that crosses the 180° meridian (Siberia to Alaska, for instance) is drawn in one piece: the map goes on past the line, the distance marks, the profile and the weather section follow the route, which stays stored with longitudes between −180° and 180°.

**No aeronautical database.** If the aeronautical database has not yet been published by a device of the airline, the
map shows only the route, and says so once (a notification, then a note in the data block).

**Area not kept.** Offline, over an area never viewed nor kept, the map has nothing to show; the “Offline data” button
opens the settings to keep it next time.

**Different cycle.** Each mission map remembers the data cycle it was made with. If the current database is from
another cycle, a line says so: the airspaces may have changed since.

**Old mission.** A mission saved before this version does not carry its display profile. The map then takes the usual
profile for the type of map (detailed for a target or a detail, simplified otherwise) and says so. Opening the mission
in the studio and saving it is enough for it to keep its own from then on.

<!-- fr: ff4c3341b041 -->

<!-- chapter: atmosphere -->
# Weather

The atmosphere along the flight prepared in Fuel: a weather map at the chosen level, the vertical cross-section of the
route, the slice of a point, at the departure time or later.

## How to use it

<a id="atmosphere-flight"></a>**The flight.** Weather always shows the flight prepared in Fuel (route, level, flight date). With no planned flight, the
page says so and leads to Fuel; "See the example" shows a demonstration flight, marked as such in the grip.

<a id="atmosphere-load"></a>**Loading the forecast.** The load button (the downward arrow, at the right of the map) reads the forecast along the
route and around it. Nothing is asked at opening: the page shows what the device has already kept, and the button says beforehand what
loading would cost, as a share of the 24-hour quota ("Load (≈ 5% of the 24-hour quota)"; "Load" alone under 1%, or "already on the device"). Outside the flight’s
area, the map shows the world synoptic published with the application, asking for nothing.

<a id="atmosphere-map"></a>**The weather map.** Isobars, isotherms, cloud, wind, jet stream and convection, at the level chosen with the level chip
("SFC", the requested level, the computed path or a fixed altitude). The Layers chip, left of the sheet’s grip, opens a
panel over the map, just above the sheet: it chooses what is drawn on the map and in the profile, and the cut stays in view below, redrawn by each box; the
cross or Escape closes it. Touch a point already read on the map (a place of the route or a point of the grid, with its barbs) to open its slice: a finger takes the point within 22 px (the nearest wins), a mouse within 8 px; a touch on the empty map reads nothing.

<a id="atmosphere-zones"></a>**The flight area and the world.** A thin line surrounds the flight area: inside, the fine forecast loaded for the flight
(Météo-France AROME 1.3 km and ARPEGE 0.1° over France, ICON in Europe); outside, the world synoptic (NOAA GFS,
published on a 5° grid). The two models do not say quite the same thing: a jump of the lines where they cross the line
is normal. The layers panel names both models and their grid. Without a world synoptic, or with one more than 12 h old, the first line of the bottom sheet says so and offers “Build (2 min)”: this workstation’s launcher computes it (NOAA GFS, no key) and the layer arrives on the map; without a launcher, the line says where to do it.

<a id="atmosphere-date"></a>**The flight date.** The slider under the grip moves the time from 0 to 72 hours after the planned departure: the map,
the cross-section and the slices follow. When part of the slider is outside the forecast read (a planned departure
already past, days not loaded yet), a band under the slider shows the hours covered; elsewhere the nearest hour is shown,
⚠ says so on the slider line and in the grip, and a warning appears.

<a id="atmosphere-cut"></a>**The cross-section and the slices.** Under the map, the cross-section shows the route from end to end, from the ground
to above the flight level. Touch it to open the slice of the nearest point (the vertical profile of the atmosphere
there); ◀ and ▶ move to the next slice, ✕ goes back to the cross-section. The drawing always fits the block, its distance
axis visible; expand the block for more detail.

<a id="atmosphere-zoom"></a>**Zooming the cross-section.** Pinch the cross-section with two fingers (or Ctrl + wheel) to show only part of it, and
slide it with two fingers; distances, points, winds and the height scale follow the part shown. One finger keeps its role
(opening a slice, moving the block). "Whole flight", in the grip row, a double tap or a double click go back to the whole
route; a change of route goes back to it too.

<a id="atmosphere-details"></a>**The details.** The list button, at the right of the map, shows in the block the flight’s summary
(distance, profile, climb, mean wind and deviation from the standard atmosphere in cruise, 0 °C isotherm), the aerodromes
(METAR and TAF) and the table along the computed path; touch a row of the table to open the slice of that place.

<a id="atmosphere-settings"></a>**Flight and settings.** The plane button, at the right of the map, opens the flight shown:
its source (Fuel’s current flight, the example, a `current_flight.json` file or a typed route), the departure (UTC), the
requested level, the cruise speed, the data (Open-Meteo forecast or offline demonstration) and the map’s grid. A second
touch on the button goes back to the cross-section.

<a id="atmosphere-legend"></a>**The legend.** The "i" chip, in the grip row at the right (after ◀ and ▶), shows the legend of what is drawn; a touch on
the legend, the chip or Escape closes it.

- Cross-section: computed path (solid: climb, cruise, descent), planned level (dashed), requested level (dotted), top of
  climb and top of descent (TOC, TOD), cloud (grey, darker: more cover), isotherms every 5 °C (0 °C thick blue),
  inversions and icing (hatching), wind (barbs: half 5 kt, feather 10, pennant 50), estimated cumulus base (grey
  dotted), terrain, route points (vertical lines); on a tall block, the bottom strips: low, mid, high cloud,
  precipitation, visibility under 8 km.
- Slice: temperature (red), dew point (green), standard atmosphere (dashed), the flight’s three levels at that point,
  inversions, cloud (column at the right), wind, terrain.

## Good to know

- The forecast comes from Open-Meteo (Météo-France AROME and ARPEGE over France, ICON in Europe, GFS elsewhere); the
  world synoptic comes from GFS (NOAA), every 3 hours up to 72 hours.
- What is loaded stays on the device and works offline, in the weather store shared by Fuel, the Map and Weather; the
  Map reuses its weather cross-section. The share of Open-Meteo’s 24-hour quota already used on this device is
  told in the status line of Weather and in the status block of Settings; when it is reached, the screen gives the
  time at which a new request will be possible.

<!-- fr: 914b8ea90c72 -->

<!-- chapter: report -->
# Report

Write the report of a flight in a few touches, with or without a mission: the module takes what it already knows about
your flight, you complete it, you save — and, if you wish, the flight is recorded on the airline website in the same
move.

## How to use

<a id="report-steps"></a>**Three steps.** Under the title, "Report for …" says the airline and its kind (no line when no airline is named on the device); until the report is saved, "Change" beside it offers the airlines and "Personal": the choice is made in place, the draft stays as it is; once saved it keeps its own, and the header says "AAA ≠ BBB" when the current airline is not its own. The report is filled in three steps: Flight, Mission, Result. On a phone, one step at a time (“Next”
at the bottom); on a computer, the three side by side. Nothing is mandatory: what is missing is shown at the last step,
without ever blocking the save.

<a id="report-step-1"></a>**The last flight.** If your IVAO (or VATSIM) identifier is set (⚙) and the device is online, a card offers your last
flight on the network: “Use” fills in the aircraft, the callsign, the route and the times taken from the track. The
flight prepared in Fuel or Map is offered the same way (“Current flight”); if it was started in Fuel (“Start the
flight”), it comes first, “Flight started at hh:mm”. The card says in one line everything that will be taken, even what
a mission type has no box to show (distance, level). “Use” also fills in the start-up time (the departure time in Fuel)
and the fuel at departure (the block fuel of the quote), the whole recalled in the “Prefilled from: …” line under the card’s title. Saving the report ends the started
flight: Fuel goes back to preparation, My flights removes “In progress”, and the flight is no longer offered.

**A flight of another company.** A flight prepared for a company and taken when the device has moved to another keeps its own: the heading says it, the list of families is its own, and the report is saved for it. Its family and series come from Fuel’s Flight step (filled by the mission); if they were forgotten at the departure, choose them here: the report has the last word.

**The other sources.** Unfold “Other sources” to take your last IVAO or VATSIM flight, your SimBrief flight plan, or a
pasted text: an ICAO flight plan, the page of a flight from the IVAO tracker or from StatSim, a METAR. Only empty fields
are filled; the “Prefilled from: …” line under the card’s title says where they come from. If a source gives something else for fields already entered, a button offers
to replace them.

<a id="report-hard"></a>**Hard landing.** Under the times, check « Hard landing » after a rough landing and say in one line what happened. Maintenance reads it: the aircraft's overhaul becomes due. Unchecked, nothing is noted.

<a id="report-step-2"></a>**The mission.** At the second step: the family, said by its acronym then its name ("SAR · Personnel recovery", suggested from your last report), the series, the mission identifier
if the flight follows one, then the blocks specific to the family. Some blocks only appear for one series (for example
VIP or ferry for special missions). Until you open this step it is marked "to check" instead of ✓: the family and
the series of a new report are taken by default. The default series is the family’s first, except for Commercial: "Passengers". A family added by the airline numbers its reports with the letter it was given in Settings.

<a id="report-step-3"></a>**The result.** At the last step: the outcome, your observations, the crew (you first, as aircraft commander) and the
fuel at departure and at landing. Inconsistencies — times out of order, a future date, fuel that goes up — are
flagged. The flight of a mission taken by « Current flight » brings its precision landings: the tier (excellent, perfect, good,
partial) and the distance to the point aimed at, recomputed from the mission logbook on the rule of the mission file, « Mission logbook »
says where they come from. Only the landings of this flight count (since its departure). A corrected distance re-judges the tier; the
tier stays editable, and nothing is sent without you. A logbook edited by hand replays a tier, it does not prove it.

<a id="report-load"></a>**Load.** “Use” takes the flight’s family and series; you can change them, the report has the last word. A series that carries (Cargo, Passengers, VIP) adds, on the last step, the “Load” card with a single field: the freight carried in kg, or the number of passengers. Any other series adds nothing.

<a id="report-measures"></a>**Measurements.** At the end of the last step, "Measurements" reads the Fuel Phase Monitor journals ("Choose journals", or "From the Output folder" on the workstation) and proposes the flight that left this report’s departure and reached its arrival, at its UTC times within an hour — never by the registration, an X-Plane livery’s not being yours; several flights fit: they are listed, you choose; "Keep this flight" puts its fuel used, its duration and its phases in the report, saved with it, together with its track reduced to 100 points: the whole airline can read it, and the screen says so before the touch. A track too long or too broken up is not kept (its line says so); its measurements are. "Remove" takes the flight and its track out of the report. Nothing else of the journal is kept.

<a id="report-save"></a>**Saving.** The button at the bottom saves the report and gives it its number at the first save. As long as you have
not saved, what you entered is kept on the device and restored the next time you open it.

**Recording on the website.** “Save and record on the website” saves and opens, in the same move, the “Add a flight”
form of the airline website with your flight. Log in on the website if needed, run the “→ Vol” bookmark: it fills the
form without submitting it; check it, then submit on the website. The button is greyed out as long as the website
address is not set (Website module).

**My last reports.** Folded at the end of the first step, one line per report: touch one to reopen and edit it. “New
report” starts again from a blank report; if what is typed is not saved (as when reopening another report), the screen first asks whether to discard it.

## Prefilling in detail

- **IVAO and VATSIM**: the flights of the last seven days for your identifier. A flight cut by disconnections counts as
  a single flight. Start-up and shutdown match the connection and the disconnection when the track begins and ends on
  the ground; take-off and landing come from the track.
- **Times** are UTC, marked "(Z)" on the fields; the started flight and the network fill them in UTC. An older
  report, entered in the device’s time, is shown converted with the entered time in the line under the card’s title ("Take-off entered 18:30 local"); it
  is rewritten in UTC only if you save it.
- **SimBrief**: your last plan (identifier set in ⚙) — aircraft, route, level, speed, planned fuel, METAR and TAF.
- **From My flights**: “Write the report” on a flight opens a new report, already filled with that flight and its date;
  “Open the report” reopens the existing one.

## Report numbers

With a mission identifier, the number follows the mission and counts the attempts (CRM-016-1, CRM-016-2…). Without a
mission, each family has its own sequence (CRM-A01-0, CRM-A02-0… for HEMS). Numbers already taken, including by the
reports of the full suite, are never reused.

## The “→ Vol” bookmark

Unfold “On the airline website” at the last step and drag the “→ Vol” link to your browser’s bookmarks bar. It only
works on the website: on the list of aircraft, it opens the one of your flight; on its page, “Add a flight”; on the
form, it fills the fields and flags the differences. On a phone, where bookmarks are awkward, “Copy the fields” puts the
flight’s line on the clipboard.

## Special cases

- **Offline**: everything is written and saved on the device; the report leaves at the next synchronisation. Only the
  network sources (IVAO, VATSIM, SimBrief) wait for the network.
- **Without the launcher**: IVAO and VATSIM can only be reached through a computer’s launcher; elsewhere, paste the
  flight’s page (IVAO tracker, StatSim) into “Other sources”.
- **Without a trigram**: the report is written all the same; set your trigram (⚙) so that it is in your name.

<!-- fr: 5af6b1c1e325 -->

<!-- chapter: flightlog -->
# My flights

All your past flights in one place, one line per flight, from the most recent to the oldest: your reports, the
airline website’s log and your IVAO or VATSIM connections, with no duplicates.

## How to use

<a id="flightlog-totals"></a>**The totals.** At the top, three boxes: the number of flights, the block hours and the flights that do not have a
report yet, for the chosen period. Just below, the three aircraft types you have flown the most.

<a id="flightlog-fleet"></a>**The aircraft status.** Folded under « Activity »: for each aircraft of your airline’s fleet, the aerodrome where it is (that of its last report, or that of the website when the website shows it elsewhere at a later date, marked « (website) »), the fuel on board noted in that report, its hours flown and the time before its next check when the sheet of the type gives the threshold. « No check recorded »: the threshold is passed, but no check is noted to count from. Opened, it shows the map of the aerodromes; what is not known is said (« fuel unknown », « no flight recorded »); tap a mark to highlight its aircraft; the rows are ordered by aerodrome. The map background comes from the Internet (OpenFreeMap), asked only when the map is on screen; offline, a plain background with the outlines of the countries.

<a id="flightlog-tracks"></a>**The tracks of your measured flights.** The map of the aircraft status (on a phone, unfold its “Map” line) shows the tracks the Fuel Phase Monitor recorded in X-Plane, darker or brighter the higher the altitude. Choose an aircraft and a period above it (30 days, 7 days, this year, all). For an area, move or zoom the map background that comes from the Internet: the list keeps only the flights on screen. Unfold the list and tap a flight, or its track on the map: it stands out and its profile opens, the altitude along the route; tap it again to close it. An aircraft outside the fleet is marked “(not in the fleet)”.

<a id="flightlog-tracks-tilted"></a>**The tilted view.** The “3D” button on the map shows the tracks tilted: a curtain goes from the ground up to the altitude of the flight, and the page says by how much the heights are magnified. The needle marked “N” points north. The view is fixed and is drawn without the Internet map background too; “2D” gives the map back.

<a id="flightlog-tracks-journals"></a>**The journals.** The Fuel Phase Monitor is the suite’s script for X-Plane (FlyWithLua) that writes a journal of each flight: phases, fuel, position, altitude. These journals are on the simulator computer: with the launcher on that computer, the page reads them in the X-Plane Output folder. Elsewhere it says so, and “Choose journals” opens FuelPhaseMonitor files you have copied; the folder button next to the choices opens others. The tracks are neither saved nor sent.

<a id="flightlog-filters"></a>**The filters.** Choose the period (7 days, 31 days, 1 year, all), search for a callsign, a type, a registration, an
airfield, a mission or a report number, or tick “Without report” to see only the flights waiting for one. Your choices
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

<!-- chapter: website -->
# Airline website

The link between the app and the airline’s website, which has no interface for applications: its flight log and its
fleet come in by copy and paste (or through the launcher of a computer), and the website address is set here, once for
the whole airline.

## How to use

**My flight log.** On the website, open the “Log des vols” page (the “Open the page” link leads there), select all,
copy, then paste into the card’s box and “Read”. Only your rows, those of your trigram, are kept; they feed My flights.

**The airline fleet.** Same move with the website’s “Flotte” page: the aircraft, their callsigns, their base and their
location. The report and the map use it.

**Nothing is written without you.** After “Read”, a preview tells what changes: new, changed and unchanged rows or
aircraft (and, for the log, the other pilots' rows, ignored). “Save” writes, “Cancel” leaves everything as it was.

**Read through the launcher.** On a computer where the app is served by the launcher, “Read through the launcher”
fetches the website’s page for you, with no pasting, then shows the same preview, with **the host the data was read from** (“Read from the website: …”). If that host is no longer the one of the last saved import, the preview says so: the website address is written in the airline setting, which any pilot can change. Where the website cannot be reached
(phone without a launcher), the button goes away and pasting remains the way in.

**The airline.** The Airline card gives the name, the website address and the path of its pages (“Record my flight”, log, fleet, aircraft page). It is edited on a computer screen and shown read only on a phone. This setting is
shared by the whole airline; it is what turns on “Save and record on the website” in the report.

## Good to know

- **The app never writes on the website** and never knows your password: you log in on the website yourself, and the
  report’s “→ Vol” bookmark fills in the form without submitting it.
- **Pasting the HTML**: copying the page from the browser keeps the aircraft links; “Paste from the clipboard” reads
  them directly when the browser allows it.
- **The log grows**: the rows the website’s page no longer shows (earlier pages) stay kept.
- **The fleet is merged**: an aircraft on the page replaces the one already known (its extra callsigns are kept); those
  not on the page stay.

## Special cases

- **No trigram**: the log cannot pick your rows; set it (⚙).
- **Address not set**: the links to the pages and the recording of the flight wait for the Airline card.
- **Offline**: pasting always works; what is saved goes out at the next synchronisation.

<!-- fr: 34561ef000c6 -->

<!-- chapter: settings -->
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
Read by the launcher, not through a page (list computed from its closed tables of sites; for each site, what it is for, then what starts the read: “automatically”: the launcher does it on its own, within the limit stated; “when a flight needs it”: a flight, or the need of a field or of a cycle, asks for it, never on its own; “when … opens”: the screen named asks for it as it opens; “at your request”: a button, a click or an import):

- `aeronav.faa.gov`: aeronautical base of a country; at your request.
- `aim-prod.avinor.no`: site of an eAIP publisher; at your request.
- `aim.eans.ee`: site of an eAIP publisher; at your request.
- `aip.dfs.de`: aeronautical base of a country; at your request.
- `aip.enaire.es`: aeronautical base of a country; at your request.
- `airframedb.com`: aircraft types; at your request.
- `ais.lgs.lv`: site of an eAIP publisher; at your request.
- `ais.nav.pt`: site of an eAIP publisher; at your request.
- `api.github.com`: controller sectors (VATSpy); at your request.
- `atc-bookings.vatsim.net`: ATC bookings of VATSIM; at your request.
- `cfapps.icao.int`: aircraft types; at your request.
- `doc8643.icao.int`: aircraft types; at your request.
- `eaip.avians.is`: aeronautical base of a country; at your request.
- `eaip.eans.ee`: site of an eAIP publisher; at your request.
- `eaip.isavia.is`: aeronautical base of a country; at your request.
- `eaip.lvnl.nl`: site of an eAIP publisher; at your request.
- `en.wikipedia.org`: aircraft types; at your request.
- `files.pythonhosted.org`: optional Python libraries; at your request.
- `learningzone.eurocontrol.int`: aircraft types; at your request.
- `nfdc.faa.gov`: aeronautical base of a country; at your request.
- `nms.aim.faa.gov`: NAT tracks of the day (North Atlantic, FAA); when the Map opens.
- `nms.aim.faa.gov`: NAT tracks of the day (North Atlantic, FAA); when a flight needs it.
- `nomads.ncep.noaa.gov`: world weather (global forecast); automatically, at most once every 6 h.
- `overpass-api.de`: ground layer of a field: taxiways, stands, holding points (OpenStreetMap); when a flight needs it, at most once per AIRAC cycle for each field; after a failure, no new attempt before 10 min; before 1 h after 3 failures; before 6 h after 6 failures.
- `pypi.org`: optional Python libraries; at your request.
- `raw.githubusercontent.com`: controller sectors (VATSpy); at your request.
- `s3.openaip.net`: aeronautical base of a country; at your request.
- `services6.arcgis.com`: aeronautical base of a country; at your request.
- `www.aidu.mod.uk`: aeronautical base of a country; at your request.
- `www.airnav.ie`: aeronautical base of a country; at your request.
- `www.ais.fi`: site of an eAIP publisher; at your request.
- `www.aurora.nats.co.uk`: charts that the map opens; at your request.
- `www.aviationfanatic.com`: aircraft types; at your request.
- `www.ead.eurocontrol.int`: EAD aeronautical base, with your account; at your request.
- `www.eurocontrol.int`: EUROCONTROL FRA points (free route airspace); when a flight needs it, at most once per AIRAC cycle for each field or archive read.
- `www.faa.gov`: aeronautical base of a country; at your request.
- `www.lvnl.nl`: site of an eAIP publisher; at your request.
- `www.navcanada.ca`: aeronautical base of a country; at your request.
- `www.nm.eurocontrol.int`: EUROCONTROL RAD (route restrictions); at your request.
- `www.sia.aviation-civile.gouv.fr`: aeronautical base of a country; at your request.
- `www.sia.aviation-civile.gouv.fr`: charts that the map opens; at your request.
- `www.sia.aviation-civile.gouv.fr`: procedures of a field (SIA); when a flight needs it, at most once per AIRAC cycle for each field or archive read.
- `www.simbrief.com`: aircraft types; at your request.
- `www.wikidata.org`: aircraft types; at your request.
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

<!-- chapter: references -->
# Reference texts

## The texts cited

<a id="references-intro"></a>The texts the suite takes a rule from, with the version quoted: it is for you to check that it is still the latest. The suite does not read them; the link opens the text in a new tab.

<a id="references-air"></a>**Rules of the air.**

- **SERA**, Implementing Regulation (EU) No 923/2012, art. SERA.3225 c). The article asks for all turns to be made to the left when approaching to land and after take-off, unless ATC instructs or indicates otherwise. What the suite takes from it: the default left hand, when nothing is published for a runway. Consolidated version of 15 February 2024. [Official consolidated text on EUR-Lex (English)](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02012R0923-20240215)

<a id="references-fire"></a>**Forest fires and water scooping.** Addresses noted on 15/12/2026; they may change.

- Ordre national d’opérations feux de forêt et d’espaces naturels (ONO FDF) 2024, Ministry of the Interior (in French): scooping areas, firefighting missions. [ONO FDF 2024 (PDF, in French, copy on enasis.fr)](https://enasis.fr/pluginfile.php/106177/mod_resource/content/6/ONO%20FDF%202024.pdf).
- Préfecture maritime de la Méditerranée, order no. 059/2021 of 1 April 2021 (in French): scooping axes. [Order (PDF, in French)](https://www.premar-mediterranee.gouv.fr/uploads/mediterranee/arretes/4e33402666a06f854853da46481bbe5e.pdf).
- Préfecture maritime de l’Atlantique, order no. 2024/031 of 15 March 2024 (in French): scooping in the Atlantic, text in force. [Order (PDF, in French)](https://www.premar-atlantique.gouv.fr/uploads/atlantique/arretes/a0a173662bf5cf5a136d6b02ffd7f72b.pdf).
- Préfecture maritime de l’Atlantique, order no. 2023/092 of 14 June 2023 (in French) — repealed by order 2024/031. The suite takes the scooping axes of the Atlantic from it. [Order (PDF, in French)](https://www.premar-atlantique.gouv.fr/uploads/atlantique/arretes/16de290b4cdbe5cab8fb7067e60d78e8.pdf).

<!-- fr: 4fae08d6bb25 -->
