# Install the suite on Mac or Linux

*[Version française](installation.mac-linux.fr.md) · [Deutsch](installation.mac-linux.de.md) · [Español](installation.mac-linux.es.md) · [Windows](installation.en.md) · [Linux, with a package](installation.linux.en.md) · [Update](update.mac-linux.en.md)*

> **Not confirmed.** The launcher for Mac and Linux is provided, but no tester has played this page on a Mac or on
> Linux yet. If something differs from what is written here, tell us what you see. To tell us: in the suite, open **Settings**, group **About**, “Report a problem”; if the suite does not start, go to the page of the project on GitHub (the one of the download page), open the **Issues** tab, then click **New issue**: this needs a GitHub account. What you write there is public: put no password, no key and no path of your personal folder in it.
> The Windows page is the one that has been written to be followed word for word.

On a Mac, you start the launcher with a double-click, as on Windows. On Linux, you start it from a **terminal** and
type one single line, written below. From the moment the browser opens, the rest is the same as on Windows.

## What you need

- A **Mac**, or a **Linux** computer.
- A **browser**: the program you use to visit websites. Tested with Chrome and Edge. On Linux, the suite finds
  Chrome, Chromium and Edge at their usual places (the package of your distribution, `/opt`, snap); a Flatpak version
  is not found.
- An **Internet connection**.
- No account, no password for the suite. On Linux, installing Python may ask for your administrator password (see
  step 4).

**One account at a time.** The application is made for a computer where only one account at a time runs the suite: while it runs, any other account of the machine can reach its local address (127.0.0.1) and read or change what it serves. It is not a separation between accounts.

## Step 1. Download the file

The same as step 1 of the [Windows page](installation.en.md): on [the download page of the project](https://github.com/woyczek/flight_planner/releases), where the most recent version is at the top, take the file `xplane-web-suite-….zip`, not the two
called "Source code".

## Step 2. Unzip the file

- **Mac**: double-click the zip file in **Downloads**. A folder `xplane-web-suite-…` appears next to it.
- **Linux**: in your file manager, right-click the zip file and choose the line that extracts it ("Extract Here" in
  most file managers).

**You should see** the new folder, with files inside.

## Step 3. Start the launcher

The **launcher** is the small program that starts the suite for you.

- **Mac**: in the folder, **double-click** the file `lancer.command` (two quick clicks). A **Terminal** window opens by
  itself: a terminal is a window where the computer writes what it does, and where you can type a line of text.
- **Linux**: open a terminal in that folder: in your file manager, open the folder, then use "Open in Terminal" from the
  right-click menu or from the menu of the window (if yours has none, open a terminal and type `cd ` followed by the
  folder). A terminal is a window where you type a line of text and the computer does what the line says. Then type
  this single line and press **Enter**:

  ```
  sh lancer.sh
  ```

  It is the only command you type in the whole suite.

**You should see** lines of text appear in the Terminal window (they are written in French). On a Mac, you may see a
window from macOS first: go to step 4.

## Step 4. Answer what your system asks, if it asks

**Mac: the first double-click may be refused.** macOS holds back any file that came from the Internet, and says that
the file "cannot be opened, because Apple cannot check it for malicious software". Open **System Settings › Privacy &
Security**, scroll down to the message about `lancer.command`, click **Open Anyway**, and confirm. On an older macOS:
right-click the file, choose **Open**, then **Open** again. Do this only if you took the zip file from the official link,
and only for this file. It is asked once. If the file still does not open, tell us what you see.

**Python.** The launcher looks for **Python**, the program the suite is written in (version 3.11 to 3.14). If it is
missing:

- **Mac with Homebrew** (a tool for installing programs): the launcher writes "Python is missing on this computer, or too old: the suite needs it.", then asks "Install it now with Homebrew? [Y/n]   (d: details)". Press **Enter**: it runs `brew install python@3.14`. Wait. If you type `n` then **Enter**, nothing is installed and the launcher stops.
- **Mac without Homebrew**: the page python.org/downloads/macos opens. Download Python 3.14 from it, open the file and
  follow its installer, then double-click `lancer.command` again.
- **Linux**: the launcher writes the same sentence, then asks "Install it now with the system's package manager? [Y/n]   (d: details)". Press **Enter**, then type your **administrator password** (nothing appears while you type it: that is normal) and press **Enter**. It installs Python with your distribution’s package manager (apt, dnf, pacman or zypper). If you type `n` then **Enter**, nothing is installed and the launcher stops.
- **The Enter key alone means yes**: it is the letter in capitals of `[Y/n]`. To read first the exact command and where the package comes from, type `d` then **Enter**: the launcher says it, then asks the question again. Python is then installed for the whole computer, not for your account alone. The question is written in the language of your system (French, English, German or Spanish; in French for any other language).
- **PDF reading**: the launcher may then write “Python libraries needed to read the PDF charts (VAC, procedures) are missing.”, then ask “Install them now? [Y/n]   (d: details)”. These libraries are used to see the airfield charts on the Map: press **Enter** to install them, or type `n` then **Enter** to refuse. If you refuse, the end of this page says how to install them later.
- **Python is there but too old**: the launcher says so, says what to install, then stops. Install Python 3.11 to 3.14,
  then start the launcher again.

If nothing is asked, go to step 5.

## Step 5. Wait, and leave the Terminal window open

The lines go by. **Closing the Terminal window stops the suite.** You may minimise it. Another way to stop it, without
touching this window: in the suite, open **Settings**, then **Administration**, then **Stop the suite**; click the
**Stop the suite** button, then confirm.

**You should see**, at the end, "Suite servie sur http://127.0.0.1:8000/" and "Laissez cette fenêtre ouverte pendant
l’utilisation". The suite is running, and your browser opens by itself.

## The rest

Go on with **step 7** of the [Windows page](installation.en.md): from the first page of the suite to your first map,
it is the same. One difference, for the PDF charts: instead of double-clicking `installer_bibliotheques.cmd`, on a Mac,
double-click `installer_bibliotheques.command` (macOS may ask the same question as in step 4: answer it the same way);
on Linux, type `sh installer_bibliotheques.sh` in the terminal.

When a newer version comes out, follow the page [Update the suite on Mac or Linux](update.mac-linux.en.md).
