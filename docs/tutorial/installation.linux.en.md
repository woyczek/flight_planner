# Install the suite on Linux with a package (.deb or .rpm)

*[Version française](installation.linux.fr.md) · [Deutsch](installation.linux.de.md) · [Español](installation.linux.es.md) · [Windows](installation.en.md) · [Mac, or Linux without a package](installation.mac-linux.en.md)*

> **Not confirmed.** The packages have been installed, started and removed by a test machine, on two systems only:
> Ubuntu 24.04 for the `.deb`, Fedora for the `.rpm`. No tester has followed this page yet, and nobody has clicked a
> line of the menu yet. If something differs from what is written here, tell us what you see. To tell us: in the suite, open **Settings**, group **About**, “Report a problem”; if the suite does not start, go to the page of the project on GitHub (the one of the download page), open the **Issues** tab, then click **New issue**: this needs a GitHub account. What you write there is public: put no password, no key and no path of your personal folder in it.

A **package** is a file that your system knows how to install by itself, as it installs its own programs. You unzip
nothing: you type **one line** in a terminal, then the suite appears in the menu of your applications.

## What the package installs, and where

- The suite, in the folder `/opt/sog-suite`, for the whole computer. You have nothing to do there: it never writes in it.
- Three lines in the menu of your applications: **SOG Pilot**, **SOG Company** and **SOG Maintenance**.
- **What is yours** (your data, your settings, your keys, the devices you paired) is not in that folder: the suite puts
  it in your personal folder, in `~/.local/share/sog-suite`. The copies of the airfield charts you opened in the Map, which the suite knows how to fetch again by itself, are in `~/.cache/sog-suite`.

**One account at a time.** The application is made for a computer where only one account at a time runs the suite: while it runs, any other account of the machine can reach its local address (127.0.0.1) and read or change what it serves. It is not a separation between accounts.

**Were you already using the suite from a `.zip` file?** The suite installed by the package starts empty, as at a first
installation: it takes nothing from your unzipped folder, and it does not touch it. Your folder stays usable as it is.

The Windows and Linux installers hold a compiled module that makes route calculation faster, for computers with a 64-bit Intel or AMD processor. It is a compiled file that is not signed: an antivirus may hold it back. Without it, the suite calculates the same routes, more slowly. On macOS, routes are calculated without this module.

The packages are made for a 64-bit Intel or AMD processor; on another processor, take the archive: [Install the suite on Mac or Linux](installation.mac-linux.en.md).

## What you need

- A computer running **Linux**, and the package made for it:
  - the **`.deb`** file for Debian, Ubuntu, Linux Mint and the systems that install with `apt`;
  - the **`.rpm`** file for Fedora and the systems that install with `dnf`.

  Only Ubuntu 24.04 and Fedora have been tried. On another system (openSUSE, for example), nothing is proven.
- **Your password**, the one of your session, on an account that has the right to administer the computer: installing a program for the whole computer asks for it.
- An **Internet connection**: your system itself downloads, from its usual provider, what the suite needs and what
  would be missing (**Python**, the program the suite is written in, version 3.11 to 3.14, and **Git**).
- A **browser**: the program you use to visit websites. Tested with Chrome and Edge.
- No account, no password for the suite itself.

## Step 1. Take the file

Take the package for your system from [the download page of the project](https://github.com/woyczek/flight_planner/releases): its name starts with `sog-suite` and ends with `.deb` or `.rpm`. Do not take it anywhere else.

**You should see** the file in your browser’s list of downloads, most often in the **Downloads** folder.

## Step 2. Open a terminal in the folder of the file

A **terminal** is a window where you type a line of text and the computer does what the line says.

In your file manager, open the **Downloads** folder, then choose “Open in Terminal” from the right-click menu or from
the menu of the window (if yours has none, open a terminal and type `cd ` followed by the folder).

**You should see** a window with a line waiting for you to type.

## Step 3. Type the installation line

Type the line for your system, as it is, then press **Enter**.

With the `.deb` file:

```
sudo apt install ./sog-suite_*.deb
```

With the `.rpm` file:

```
sudo dnf install ./sog-suite-*.rpm
```

The star stands for the end of the file name: you do not have to copy it. If there are several `sog-suite` files in
the folder, keep only the most recent one there before typing the line.

Then answer what your system asks:

- **Your password**, the one of your session. Type it and press **Enter**. Nothing appears while you type it: that is normal.
- **The list of what is going to be installed.** Your system shows the suite and, if they were missing, Python, Git and **pip** (the
  tool of Python that installs libraries, which the package recommends), sometimes with other packages that pip itself
  recommends, then asks whether it should continue. Accept.

If your system is set not to install recommended packages, pip does not come with the suite. The suite starts without
it: pip is only needed to install the optional libraries, for reading PDFs. To get it, install the `python3-pip` package of your system.

The package recommends in the same way the **window module of Python**: `python3-tk` with the `.deb` file, `python3-tkinter` with the `.rpm` file. It comes with the suite like pip, and serves one button only, “Choose the folder…”, which opens a window to pick a folder. If it is missing, the suite starts all the same: that button is off, it says why (“Choose window unavailable: the Python on this computer lacks its window module. Type the path in the field.”), and the field beside it still works. To get the window, install that package.

**The package is not signed**, and for a file taken from a folder, your system generally checks no signature and will probably not complain about it. A signature would prove who made the file; here, nothing proves it for you. Continue only if you took the file from the download page of the project.

**Install with this line, not by double-clicking the file or with `dpkg -i`.** As far as we have checked, this line first checks that your system
can provide Python 3.11 or newer, and puts no file down if it cannot.

**You should see** the lines go by, then the line that waits come back, with no error message. A note in English saying that the download is performed without a sandbox (“unsandboxed”) is normal for a file taken from your folder; it is not an error.

**If your system refuses and names Python**: it offers no Python recent enough. Nothing has been installed. Tell us which system you have (how to tell us: at the top of this page).

## Step 4. Start the suite from the menu

Open the menu of your applications and look for “SOG”. Click **SOG Pilot**.

A terminal window opens by itself: the **launcher**, the small program that starts the suite for you, writes there what
it does (in French). **Closing this window stops the suite.** You may minimise it. Another way to stop it, without
touching this window: in the suite, open **Settings**, then **Administration**, then **Stop the suite**; click the
**Stop the suite** button, then confirm.

**You should see**, at the end of the lines, “Suite servie sur http://127.0.0.1:8000/” then “Laissez cette fenêtre
ouverte pendant l’utilisation”. Your browser opens by itself on a page of your own computer.

The two other lines of the menu open the same suite on another application: **SOG Company** (the missions, the
register, the fleet) and **SOG Maintenance** (the data, the databases and the settings of the suite on this computer).
If the suite is already running, they only open their page.

## The rest

Go on with **step 7** of the [Windows page](installation.en.md): from the first page of the suite to your first
flight, it is the same. The second part of that page (seeing your airfield charts, which asks to install libraries) is
not yet described for a suite installed by a package: ask us (how to tell us: at the top of this page).

## Update

When a newer package is offered: stop the suite (step 4), take the new file, then do steps 2 and 3
again, with the same line. Your system replaces the old version with the new one. What is yours is not touched: it is in
your personal folder, not in the package.

To check, start the suite, open **Settings**, then the group **About**. **You should see** a line that says
**Version**, followed by the number of the new version and its date.

**A package cannot itself refuse an older file.** If you give by mistake a package older than the installed suite, your
system announces it as a step back and asks whether it goes on. Answer no: type **n**, then press **Enter**.

- `apt` writes “The following packages will be DOWNGRADED”, then asks “Do you want to continue? [Y/n]”.
- `dnf` writes “Downgrading”, then asks “Is this ok [y/N]:”.

The capital letter is the answer the system takes if you only press Enter: for `apt`, that would be yes. So do type
**n**.

**Do not add the `-y` option to the line.** With it, `dnf` goes back to the older version without asking anything.

*Tried by a test machine, with nobody in front of the screen, on Ubuntu 24.04 and Fedora 44 only: the following package
replaced the previous one, and what is yours stayed unchanged. Neither `dpkg -i`, nor `rpm -U`, nor a software centre
has been tried.*

## Remove the suite

Stop the suite (step 4), open a terminal, type the line for your system, then press **Enter**.

With `apt`:

```
sudo apt remove sog-suite
```

With `dnf`:

```
sudo dnf remove sog-suite
```

**You should see** the three “SOG” lines disappear from the menu of your applications.

**With `dnf`, read the list before you accept**: `dnf` removes with the suite what its installation brought and that
nothing else asks for, Python and Git included if they were not there before it. If a program you use is in it,
refuse.

**With `apt`**, this line removes only the suite: what its installation brought stays on the computer.

**What is yours stays**, in the two folders `~/.local/share/sog-suite` and `~/.cache/sog-suite` of your personal
folder: removing the package never erases them. If you install the suite again, it finds them. To erase everything,
delete these two folders yourself.
