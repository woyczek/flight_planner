# Pilot — prepare, fly, debrief

*Presentation leaflet for Pilot, published by ASR — Aeronautics Software Resources (“Aviate, Source, Release”). Source of the text of the page `index.en.html` in the same folder:
a sentence changed here is changed there too.*

> **For flight simulation only.** Nothing here is for preparing or conducting a real flight.

## In one sentence

Pilot brings together, in a single application, what you need for a virtual flight: fuel and level, the map,
the weather, the report and the log of your flights. It works on a phone as well as on a computer.

<!-- Cette ligne suit la phrase de l'appli en ligne (TEXT.online de frame/aerodb/base_absent.js), « En ligne, » / « Online, » à la place de son en-tête, sans « ici » / « here » : si elle change là-bas, elle change ici. -->
Online, the quote works, in a straight line. To calculate a route, with the airways, the departures and the arrivals, install the suite on a computer.

## A first quote in three entries

An aircraft, a departure, an arrival: fuel and flight time appear straight away, at the bottom of the screen. No
account to open, no password, no command to type. The world’s airfields and a list of aircraft come with the
application; example sheets let you try it at once.

![The quote on a computer: the level decision on the left, the flight on the map on the right](../tutorial/img/premiers_pas_14_bureau_devis.en.png)

## What you do with it

| | |
| --- | --- |
| **Prepare** | Block fuel, trip fuel, flight time, top of descent. A chart compares each flight level: the most economical, the fastest, your own. |
| **Map** | Your route on an aeronautical map, with its profile: terrain, climb, cruise, descent. Airspaces, airfields, beacons and airways, read from the aeronautical base of your computer: the one of your country prepares itself, the others are added in one step when a flight needs them. |
| **Weather** | The weather at the airfields on your trip and the forecast wind along the route, at your level. |
| **Report** | The finished flight is told in a few fields, prefilled from your preparation and, if you fly online, from IVAO or VATSIM. |
| **My flights** | Your log: every flight prepared, flown, reported. |
| **Company** | For a virtual airline: missions, fleet, assignments. Many families of missions, from medical evacuation to air-to-air refuelling. |

## Three levels, one screen

The application opens at the **Discovery** level: five entries, nothing more. **Everyday** then **Full** add the
tools as you need them. You change level whenever you want, in Settings.

## Your data stays with you

- On your own, everything stays on your device and on your computer. There is no server for the suite and no account for the suite.
- In a virtual airline, your pilot folder is synchronised with that airline’s repository, which it hosts where it has chosen, and with it alone: your mission reports (with your IVAO and VATSIM numbers if you have set them), your mission logs, your fuel settings, your personal fleet, your problem reports, the log of your flights on the airline’s site, your templates, your follow-up notes and your availabilities, if you enter any. Your current flight goes there only on your gesture (“Send this flight to my devices”, “Send everything”, or a tap on the “Data” pill of the header).
- A problem report made without an airline opens a pre-filled page of the project on GitHub: it is created, and public, only if you confirm it; put neither a password nor personal data in it.
- For the weather, the charts and the flight networks, the application reads public sites, among them NOAA (nomads.ncep.noaa.gov) for the weather, on demand: downloaded on its own when the Weather screen opens, at most once every 6 h. A key you set for one of these services is sent to that service only; in a virtual airline, these requests may go through the airline’s computer, which runs them and can see them.
- Aeronautical data comes from official sources (countries’ aeronautical information publications,
  for example the SIA in France) and from open sources (OpenStreetMap, openAIP, Open-Meteo). The application
  downloads the official sources by itself, for your country first; those reserved for personal use, only after you have certified it. It always says where what it shows comes from.
- An account with a third party (IVAO, VATSIM, SimBrief, a country’s service) is asked for only for what it brings, when
  you need it.

## On which device

| Device | Today (alpha 7) | Being prepared |
| --- | --- | --- |
| Windows computer | An archive to unzip, a double-click on “lancer”. | A one-step installer, no black window. |
| macOS or Linux computer | The same archive; path not yet confirmed by a tester. | The same installer. |
| Phone, tablet | In the browser, linked to your computer by a code. | An iPhone and Android application. |

## Open source

Pilot is published by **ASR — Aeronautics Software Resources**, a French non-profit association (“Aviate, Source, Release”). The code is under the MPL 2.0 licence, the documentation and images under CC BY-SA 4.0. The project lives at
[framagit.org/asr/flight_planner](https://framagit.org/asr/flight_planner). The application exists in French, English,
German and Spanish.

## Get started

1. **Install**: [download the suite](https://github.com/woyczek/flight_planner/releases), then follow [the installation tutorial](../tutorial/installation.en.md), step by step. On the page that opens, take the file whose name starts with `xplane-web-suite-` and ends with `.zip`.
2. **Take your first steps**: [from the welcome screen to the first quote](../tutorial/premiers_pas.en.md), ten minutes.
3. **Go further**: the “?” button in the application opens the tutorials “Prepare a flight”, “Write a report”
   and “Join an airline”.
