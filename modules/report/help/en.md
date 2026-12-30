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

<!-- fr: 50ded63b1de9 -->
