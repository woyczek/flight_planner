# Install the suite on Windows, step by step

*[Version française](installation.fr.md) · [Mac and Linux](installation.mac-linux.en.md)*

This page takes you from nothing to your first flight drawn on the map. You need **no account**, **no password**, and
you **type no command**: at most you press the **Enter** key, sometimes after one **letter**, when a black window asks you a question. These questions end with two letters between square brackets, such as `[Y/n]`: **the letter in capitals is the answer that the Enter key alone gives**. Each step is one thing to do. After it, the page tells you what you should see, and what to do if you
do not see it.

Some steps make you wait. The page says what you will see while you wait. It gives no duration: the time depends on your
computer and on your Internet connection, and nobody has measured it yet.

## What you need

- A computer with **Windows 10 or Windows 11**. (On Mac or Linux, read [this page](installation.mac-linux.en.md)
  instead.)
- A **browser**. A browser is the program you use to visit websites: Chrome, Edge, Firefox… The suite opens in it.
  Tested with Chrome and Edge.
- An **Internet connection**.
- You may stop after any step and come back later, except in the middle of a wait.

**One account at a time.** The application is made for a computer where only one account at a time runs the suite: while it runs, any other account of the machine can reach its local address (127.0.0.1) and read or change what it serves. It is not a separation between accounts.

## Step 1. Download the file

Open [the download page of the project](https://github.com/woyczek/flight_planner/releases): the most recent version is at the top of the
page. Find there the file whose name starts with `xplane-web-suite-` and ends with `.zip` (the version number sits between
the two). Click it. Your browser
saves it, most often in the **Downloads** folder (a folder is a place where files are kept together).

A `.zip` file is a folder squeezed into one single file, like clothes pressed into a bag.

**Take this file, not the two called “Source code”.** The page also lists “Source code (zip)” and “Source code
(tar.gz)”: they are not the suite and will not start.
The right file ends with `.zip`, with nothing after it: the other files of the page (those that end with `.sha256` or
`.txt`, and the one whose name starts with `dispos-module-`) are of no use to you. If the list of files is folded, click
**Assets**.

**You should see** the file in your browser's list of downloads. If your browser asks whether to keep the file, keep
it. If you cannot find it: open **File Explorer** (the folder icon in the bar at the bottom of your screen), then
**Downloads** in the left column.

## Step 2. Unzip the file

“Unzip” means taking the folder out of its bag. In **Downloads**, **right-click** the zip file (click with the right
button of your mouse), choose **Extract All…**, then click **Extract**.

**You should see** a new folder named `xplane-web-suite-…` open by itself, with files and folders inside.
**You should see the file `lancer` in this window.** If you see only one folder (of the same name), open it: it is
inside.

If you see only the zip file and a window that looks like a folder but is still called “Compressed (zipped) Folder”,
you opened the bag but did not take anything out: go back and choose **Extract All…**. Do not start anything from
inside the bag: the launcher of the next step would not find its other files.

## Step 3. Start the launcher

The **launcher** is the small program that starts the suite for you. In the folder you just opened, find the file called
`lancer` (Windows may hide its ending `.cmd`; its type says “Windows Command Script”). **Double-click** it (two quick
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

## Step 5. Answer the black window, if it asks a question

The black window shows lines of white text: this is the launcher at work. In two cases, **it stops and asks you a
question**, before installing anything. If it asks none, go to step 6. Here is what to answer:

- **Python** (the question is about Python and winget): press **Enter**. The suite needs it.
- **PDF reading** (the question is about PDF charts): press **Enter** if you want to see the airfield charts on the Map.
  Otherwise, type **n**, then press Enter.

A black window cannot be clicked: you answer it with the keyboard. The question ends with `[Y/n]`: the **Enter** key alone means **yes**. To refuse, type **n**, then press Enter. To read first what would be installed and where it would come from, type **d**, then press Enter: the window says it, then asks the question again. If you do not answer within two minutes, nothing is installed.

**If your computer has no Python.** The suite needs a program called Python (it is the language the suite is written in). If it is missing, the window writes “Python is missing on this computer, or too old: the suite needs it.”, then the question “Install it now with winget (Microsoft)? [Y/n]  (d: details)”. It writes the sentence and the question four times, once per language: read the ones in your language. If you press Enter, Windows installs Python for you, for your account only. The command then accepts the agreements of Microsoft and of the package for you: type **d** to read it before you answer.

**For PDF reading.** If the small programs that read PDF files are missing, the window writes “Python libraries needed to read the PDF charts (VAC, procedures) are missing.” (a VAC chart is the visual approach chart of an airfield, a PDF file), then asks the question “Install them now? [Y/n]   (d: details)”. If you press Enter, it says what it installs and where it comes from (PyPI, the public store of Python programs), then installs it. If you answer **n**, it writes “Nothing is installed. Later: run installer_bibliotheques.”; if you do not answer, “No answer: nothing is installed.”. In both cases, the offer is not made again: the second part of this page lets you install PDF reading later.

**You should see**, after your answer, lines that scroll by. If the window ends with an error
instead of going on, copy what it says and tell us.

> **If you answered no for Python.** The window writes “Nothing was installed.”, then where to get Python yourself
> (python.org). On that page, click **Download Python**, open the file that is downloaded, **tick the box “Add
> python.exe to PATH”** at the bottom of the first window of its installer, click **Install Now**, then start again at
> step 3.

## Step 6. Wait, and leave the black window open

Do nothing. Let the lines go by: those of the suite are written in French, and the page you are going to use follows the
language of your browser. If Python has just been installed, many lines scroll for a while: that is normal. The launcher
asks for no password.

**Closing this black window stops the suite.** You may click on another window, or minimise this one (the “–” button at
its top right), but do not close it while you use the suite. Another way to stop it, without touching this window: in
the suite, open **Settings**, then **Administration**, then **Stop the suite**; click the **Stop the suite** button,
then confirm.

**You should see**, at the end of the lines, “Suite servie sur http://127.0.0.1:8000/” then “Laissez cette fenêtre
ouverte pendant l'utilisation” (these two lines are written in French only). The suite is running.

## Step 7. Find the first page

Your browser opens by itself on a page of your own computer, whose address begins with `http://127.0.0.1:8000/frame/`.
Nothing leaves your computer to show it.

**You should see** a small card laid on the page, which says “Welcome to Pilot” and, at the top right, “Card 1 of 3”.
It has a “Language” menu (the language of your browser is already chosen), three short sentences, and two buttons:
**Skip** and **Next**. To change the language, choose it in the menu: the page reloads in that language, on the same
card. When the language suits you, click **Next**.

![The first card of the first start: the language, three lines, two buttons](img/install_07_card1.en.png)

If no browser opened: take the address written after “Suite servie sur” in the black window, type it in the bar at the
top of your browser and add `frame/` at its end. The number after the colon may not be 8000: if another program already
uses it, the launcher takes the next free number (8001, 8002…) and writes it in the black window.

If you click **Skip**, the card goes away and the page is free: the “?” button at the top of the page opens it again
later (“Watch the tutorial again”).

## Step 8. Give your trigram

The card “Your trigram” (“Card 2 of 3”) appears. A **trigram** is the small code of three letters that stands for you
(yours, or the one you were given, for example `ABC`). Type it in the field “Trigram”, then click **Next**.

**You should see** under the field: “Three letters that sign your documents. Without it they stay on this device. You
can set it later: ⚙ Settings › Identity.” You do not have a trigram yet? Leave the field empty and click **Next**:
nothing is lost. If the card says “Two to five letters or digits.”, what you typed does not have the right shape: type
it again.

![The second card: the trigram field, filled in with ABC](img/install_08_card2.en.png)

## Step 9. Choose your home airfield, then “Prepare a flight”

The card “Your home airfield” (“Card 3 of 3”) says: “The airfields and a list of aircraft are already there, no account
needed: type a code or a name, pick from the list.” In the field “Home airfield”, type the **ICAO code** of the
airfield you leave from most often (four letters, for example `LFRN`), then press the **Tab** key to leave the field. You can also type its name (`Rennes`), then **click the line** that goes with it in the list.

**You should see** under the field the name of the airfield you chose, then a sentence that says what is
happening: “The data of … is downloading from …, then gets prepared in the background, with no account.” It says
where the suite fetches the data of that country (its airfields, its airspaces, its beacons): from public sites, with
no account. The preparation starts by itself, as soon as the airfield is chosen: you have nothing else to start. For this tutorial, give an airfield: it is what
says which country to prepare.

![The third card: the airfield LFRN chosen, with the sentence about the data of its country](img/install_09_card3.en.png)

Click **Prepare a flight**. The card goes away, and the page opens on **Pilot › Fuel**.

If the line under the field says “Unknown airfield: choose it from the list.”, what you typed is not an airfield of the
list: click one of the lines offered.

> **Milestone: the suite is open.** If you stop here, nothing is lost: you are on the page “Fuel and level”, ready to
> receive a flight.

## Step 10. Choose your aircraft

**You have nothing to build before you prepare a flight.** The airfields of the world, a list of aircraft and example
sheets come with the suite, and the fuel plan works at once. The **aeronautical base** (airspaces, airways and beacons)
then fills in as you fly: the more you use the suite, the more complete it gets.

At the top of the Fuel page, the block of the aeronautical base says “Aeronautical base being built…”, with a **Stop**
button: this is the preparation you have just started; you have nothing to do, do not click **Stop**. The block then
says “Aeronautical base being built: … of … countries…” (the first number is the number of countries already done).
The suite prepares the data of your country **in the background**: go on, steps 10 to 15 do not need it.

If you skipped card 3, the block says “Aeronautical base not built yet on this computer.” and offers **Set my home
aerodrome**: click it, choose your airfield, then come back here. If your airfield is given but the preparation could
not start, the block offers **Update my base**: click it. If it says “The base was not built: no network.” or “The base
update did not complete.”, it is often for lack of an Internet connection: click **Try again** when it is back; the
rest of this page can be followed without the base.

Under “Flight”, the line under the **Aircraft** field says “No aircraft: search for it.” Click in the field (it says
“Sheet, registration, callsign or type”), type `C172`, and click the line “C172 — Cessna 172S Skyhawk SP · example”.
This is an **example sheet**: it comes with the suite, you have nothing to download or build.

**You should see** the line “No aircraft: search for it.” replaced by the word “example” under your aircraft. The list
also offers “C172 — Cessna 172 Skyhawk · published type”: it is an estimate, not a sheet; take the “example” line. Other
example sheets come with the suite (an Airbus A319, a Robin DR400, an H145 helicopter…).

![The aircraft field with the example sheet C172 chosen](img/install_10_aircraft.en.png)

## Step 11. Type the two airfields

In **Departure**, type the four letters of the airfield you leave, for example `LFRN`. In **Arrival**, type the one you
go to, for example `LFRS`.

**You should see** the two fields keep your letters when you click elsewhere. If an airfield is unknown to the suite,
the next step cannot measure the route: check the letters.

## Step 12. Type a level, then click “Next · Route”

In **Level (FL)**, type a flight level: the height you fly at, in hundreds of feet. For a light aircraft, `060` is a
good first try. Then click **Next · Route**.

If your window is very wide, the five parts of the flight show on one page and there is no **Next** button: fill them
from top to bottom, and skip the clicks on “Next” of steps 12 to 15.

**You should see** the **Route** step: a field named “Route (points, airways, levels: LFBO/32L TOU UN460 NTS/F280
LFRN/28)”, already filled in by the suite with `LFRN LFRS` (as soon as the departure and the arrival are known), and three
**greyed-out** buttons: **Auto**, **Compute A → B** and **Check**. They stay off until the aeronautical base is built (the
block at the top of the page says so) and light up by themselves afterwards: do not try to click them. A computed route comes
later (see “Going further”).

## Step 13. Read the direct route, then click “Next · Weather”

There is nothing to type. With no computed route, the suite counts the flight on the straight line from one airfield to the
other: under **Auto**, the page says “Without a base, the flight is counted on the straight line from LFRN to LFRS.” This is
a **direct** route.

**You should see** under the field the line “55 NM · true track 175° · from the route” (these figures are those of LFRN
to LFRS; yours depend on your airfields) and the fold **Points (2)**. Then click **Next · Weather**.

## Step 14. Tick the real weather, then click “Next · Result”

On the **Weather** step, with your Internet connection, tick **Real weather: wind along the route**: the wind fields
take the forecast wind at your level. Then click **Next · Result**.

**You should see** the wind fields filled and, below them, one line per airfield of the trip (its wind on the runway, its
ceiling, its visibility). If nothing fills, you have no Internet connection: type a wind in the fields yourself, or go
on. Without a connection, the line of each airfield says “no METAR or TAF”.

## Step 15. Read your result, then click “Next · Departure”

The **Result** step is your fuel plan: the fuel to put on board, the time of the flight, and where to start the descent.

**You should see** a drawing (the fuel as a solid line and the time as dashes, for each level, a green dot marking the
most economical one) and, at the bottom of the screen, a bar with the block fuel, the trip fuel, the flight time and
where the descent starts. Read it, then click **Next · Departure**.

## Step 16. Click “Start the flight”

The last step gives a summary in one card. Click **Start the flight**.

**You should see the Map open on your direct route.** What the Map shows around it depends on the building of the data
of your country (step 9), which may or may not be finished:

- **If it is finished** (the block says “Aeronautical base up to date…”), the Map shows the airspaces, the airfields and
  the beacons: this is your first map.
- **If it is not finished**, the Map shows only your route. Its data block says “Aeronautical base being built…” (or
  “Aeronautical base not built yet on this computer.” if you skipped card 3) and, under it: “The map
  shows the route only.” Wait for the building to end; you have nothing to redo for your flight.

The first part is finished; the second part, below, adds the airfield charts, and “Going further” is about computed
routes.

## Part two: see your airfield charts

To see the **charts** of the airfields on the Map (the VAC, the visual approach chart, which is a PDF file), the suite
needs the small programs that read PDFs. If you accepted in step 5, they are already there: go to step 21.
Otherwise, this part installs them.

## Step 17. Open the folder of the suite and double-click “installer_bibliotheques”

In **File Explorer**, open the folder of the suite (the one of step 3), then double-click the file
**`installer_bibliotheques.cmd`**.

**You should see** a black window open. Windows does not ask for the administrator's password. The window writes where Python is, then asks a question: that is step 18. If the window says that Python
cannot be found, double-click `lancer.cmd` first (it offers to install it), then come back to this step.

## Step 18. Answer the question: press Enter

The black window writes “Python libraries needed to read the PDF charts (VAC, procedures) are missing.”, then asks the question “Install them now? [Y/n]   (d: details)”: the same one as in step 5. This question is **your agreement** for the download: nothing is downloaded before you say yes. Press **Enter**.

To read first the list of the packages and where they come from, type **d**, then press Enter: the window says it, then asks the question again. To refuse, type **n**, then press Enter.

**You should see**, once you have pressed Enter, the line “Group “reading PDFs”” followed by the list of the packages, a line saying that the packages come from `https://pypi.org/simple` (PyPI, the public store of Python programs), then lines that scroll by.

## Step 19. Wait for “ready”

The window now shows the work of the installer, with lines such as “Downloading…” then “Successfully installed…”.
**Wait until the window writes that the group “reading PDFs” is ready.** Then it lists the versions it sees.

If, on Python 3.11 or 3.12, the window asks a **second question**, about the group “OCR”, it is not needed to see the charts, and it ends with `[y/N]`: press **Enter** alone, which answers no.

**You should see** the line “Group “reading PDFs”: ready.”, then the sentence “If the launcher is already running, close
its window and start it again (lancer.cmd on Windows, lancer.command on macOS): it reads the versions when the page
starts.” What the window says about OCR does not matter for this tutorial. If the window ends with an error instead,
copy what it says and tell us.

## Step 20. Press a key, then start the suite again

At the bottom of the black window, “Press any key to continue . . .”: press a key, and the window closes. Now close the
**first** black window, the one of the suite (the one you left open since step 6). Then double-click **`lancer.cmd`**
again.

**You should see** the suite open in your browser again, on the page you left.

## Step 21. Open the chart of your departure airfield

On the Map, in the panel of your flight, find **Flight charts**. Open the fold **Departure**: the VAC chart of the
airfield is the first line. Click its title.

**You should see** the chart open in a new tab of your browser. If the panel says “VAC charts not yet on this
workstation: open one and the launcher keeps it.”, that is what you just did: the suite keeps the chart for next time. Go
back to the tab of the suite.

If there is no line of charts for your airfield, the suite has no chart for it: tell us which airfield.

## Step 22. Click “Overlay”

After a moment, the launcher has read the chart and found where it goes on the Earth. The line of the chart then shows an
**Overlay** button (two squares, one over the other). Click it.

**You should see** the chart laid over the map, at the right place, with a slider for its opacity. A chart placed by the
suite itself carries the words “automatic georeferencing, to be checked”: check that the runway of the chart is on the
runway of the Map. **That is your chart on the Map.** You have finished.

![A chart laid on the Map. The yellow drawing is an invented example chart: on your own device, it will be the real chart of your airfield.](img/install_22_laid.en.png)

If the **Overlay** button does not come, the line says why in words: follow what it says.

## Going further

- **Computed routes** (a route that follows the published air routes, instead of a straight line): they need more data,
  which the suite does not take by itself. When the building of the data of your country ends, the base block (at the
  top of **Fuel**, and on the **Map**) lists them under “Still to take by hand:”: each line says which ones and how to
  take them. Without them, the earlier parts of this page stay as they are.
- **A sheet by hand for an aircraft**, with the figures from your flight manual: it is created in Maintenance › Sheets,
  at the Everyday level (⚙ Settings).
- **More aircraft types**, for an aircraft missing from the delivered list: Maintenance › Data, group “Aircraft”, at the
  Full level (⚙ Settings). The suite then downloads their description from these sites, and only these:
  doc8643.icao.int, cfapps.icao.int, learningzone.eurocontrol.int, www.wikidata.org, en.wikipedia.org, www.simbrief.com, airframedb.com, www.aviationfanatic.com.
  It introduces itself under its real name and sends only the aircraft type searched for.
- **The charts in PDF** (VAC and eAIP charts, ground plans, procedures), **attaching a repository**, **reporting a
  defect**, **the sites the suite contacts** and **turning off the weather at startup**: section 9 of the file `INSTALL.md`, in the suite's folder.
- **Your name and your language**: the cogwheel at the top of the page (**Settings**) holds your trigram and the
  language (the suite follows your browser); the “?” button opens the tutorial of the first page again (“Watch the
  tutorial again”).
- **Joining an airline?** The link “Joining an airline? Start here” is on the card “Your home airfield” of the first page
  and, as long as the base is not there, under the base block at the top of **Fuel**.
- **Your next flights**: the “?” button at the top of the page opens the manual and the short tutorials, among them
  “Prepare a flight”.
