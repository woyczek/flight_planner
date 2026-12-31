# Install the suite on Windows with the installer (.msi)

*[Version française](installation.windows.fr.md) · [Deutsch](installation.windows.de.md) · [Español](installation.windows.es.md) · [Windows, from the .zip file](installation.en.md) · [Mac and Linux](installation.mac-linux.en.md)*

> **Not confirmed.** The installer has been installed, started and removed by test machines hosted by GitHub, with nobody in front of the screen: a Windows 11 machine with an Arm processor, and a Windows Server 2025 machine with an Intel or AMD processor, under an administrator account. No tester has followed this page on their own computer yet, nobody has clicked in the windows of the installer yet, and no Windows 11 on an Intel or AMD processor has been tried, nor any ordinary account on that processor. If something differs from what is written here, tell us what you see. To tell us: in the suite, open **Settings**, group **About**, “Report a problem”; if the suite does not start, go to the page of the project on GitHub (the one of the download page), open the **Issues** tab, then click **New issue**: this needs a GitHub account. What you write there is public: put no password, no key and no path of your personal folder in it.

An **installer** is a file that Windows knows how to install by itself, as it installs its other programs. You unzip
nothing and you type no command: you open the file, you read what one window says, you click one button, then the suite appears
in the Start menu.

## What the installer installs, and where

- The suite, **for your account only**, without any administrator rights, in the folder
  `AppData\Local\Programs\SOG Suite` of your account. You have nothing to do there: the suite never writes in it.
- Three entries in the Start menu: **SOG Pilot**, **SOG Company** and **SOG Maintenance**.
- **What is yours** (your data, your settings, your keys) is not in that folder: the suite puts it in another folder
  of your account, `AppData\Local\sog-suite`. It stays there when the suite is removed.
- **Python is not in the installer.** The suite needs it (Python is the program the suite is written in), version
  3.11 to 3.14. If it is missing, nothing is downloaded during the installation: the question is asked at the first
  start (step 5).

**One account at a time.** The application is made for a computer where only one account at a time runs the suite: while it runs, any other account of the machine can reach its local address (127.0.0.1) and read or change what it serves. It is not a separation between accounts.

**If other people have an account on this computer.** During the trial, another ordinary account could not remove the suite installed for yours. We have not looked at what the list of applications of Windows shows to another account, nor tried an administrator account. Besides, Windows itself records the path of the folder you opened the installer from, and the other accounts of the computer can read that record; this path often contains the name of your Windows account. Open the installer from a folder of your own account, never from a folder that other accounts can change (step 1).

**Were you already using the suite from a `.zip` file?** The suite installed by the installer starts empty, as at a
first installation: it takes nothing from your unzipped folder, and it does not touch it. Your folder stays usable as
it is.

The Windows and Linux installers hold a compiled module that makes route calculation faster, for computers with a 64-bit Intel or AMD processor. It is a compiled file that is not signed: an antivirus may hold it back. Without it, the suite calculates the same routes, more slowly. On macOS, routes are calculated without this module.

## What you need

- A computer running **Windows 11**. Only Windows 11 and Windows Server 2025 have been tried; on Windows 10, nothing is proven.
- **No administrator password**: the installer does not ask for one.
- A **browser**: the program you use to visit websites. The suite opens in it. Tested with Chrome and Edge.
- An **Internet connection** to get the file, to install Python if it is missing, and afterwards for the data the
  suite downloads as you fly. The suite itself starts without a connection.
- No account, no password for the suite itself.

## Step 1. Get the file, and keep it in a folder of your own

Get the installer from [the download page of the project](https://github.com/woyczek/flight_planner/releases): its name starts with `sog-suite` and ends with `-windows.msi`. Do not get it anywhere else.

Windows records the path of the folder the installer is opened from, and the other accounts of this computer can read
that record (see above). This path often contains the name of your Windows account: the **Downloads** folder is such a
folder. Open the installer from a folder of your own account, like that one. Do not put it in a folder that other
accounts can change (the folder Windows shares between all accounts, the root of a disk, a shared folder): the installer is not signed, and
someone else could replace the file there before you open it.

**You should see** the file in a folder of your account, most often **Downloads**.

*Picture to come: the installer file in its folder.*

## Step 2. Open the file, and read what Windows says

**Double-click** the file (two quick clicks with the left button).

**The installer is not signed.** A signature would prove who made the file; here, nothing proves it for you. So
Windows may show a warning that says the **publisher is unknown**, and ask whether you want to go on. That warning is
right: Windows is watching over you, and you are the one who decides. Go on only if you got the file from the download
page of the project; at the slightest doubt, refuse and get the file again from that page.

The publisher name the installer carries, “ASR – Aeronautics Software Resources”, is no proof either: any file can
carry that name.

We have not noted the exact words of that warning: nobody has opened the installer by hand yet. If Windows says
something else, tell us what it says (how to tell us: at the top of this page).

**You should see**, after the warning of Windows if there is one, the window of the installer (step 3).

*Picture to come: the warning of Windows about the unknown publisher.*

## Step 3. Read the window of the installer, then click “Install”

Before it copies anything, the installer opens **one** window that says what it is going to do. It is written in the
language of your Windows account (English, French, German or Spanish; this choice by Windows has not been checked
yet). You read there:

- what is installed: “This installs the SOG suite on this computer: the launcher and the pages, with three entries in
  the Start menu”;
- where: “It is installed for your account only, without any administrator right”, with the names of the two folders;
- whether Windows already knows a Python that fits. If it knows one: “Python: a Python 3.11 to 3.14 is registered on
  this computer.” If it knows none: “Nothing is downloaded now.”, and the question will come at the first start
  (step 5);
- that the file is not signed: “This installer is not signed: nothing proves where it comes from but the place you
  took it from.”

Click **Install**. The **Cancel** button stops everything: nothing is then changed on the computer.

**You should see** a window that says “The files of the suite are being copied or removed.”, then the final window
(step 4). Windows should not ask you for any administrator password.

**If the window says** “A more recent version of SOG Suite is already installed for this account. Nothing is
changed.”: you already have a suite more recent than this file. There is nothing to do.

*Picture to come: the first window of the installer.*

## Step 4. Click “Finish”

The final window says “The suite is installed.”, lists the three Start menu entries again, and says how to stop the suite
and how to remove it. Click **Finish**.

**You should see**, in the Start menu, when you type “SOG”, the three entries **SOG Pilot**, **SOG Company** and
**SOG Maintenance**.

**If the window says** “The installation stopped before its end. What had been copied was taken away: the suite is
not installed.”: nothing is left on the computer. Tell us what you saw.

*Picture to come: the final window, and the three entries in the Start menu.*

## Step 5. Start the suite from the Start menu

Open the Start menu, type “SOG”, then click **SOG Pilot**.

A black window with white text opens: the **launcher**, the small program that starts the suite for you, writes what
it does there (in French, except the question about Python, written in the four languages at once: read the one in yours). **Closing this window stops the suite.** You can minimise it. Another way to stop it,
without touching this window: in the suite, open **Settings**, then **Administration**, then **Stop the suite**; click
the **Stop the suite** button, then confirm.

**If the black window asks a question**, it asks it before installing anything. You answer it with the keyboard: the **Enter** key alone means yes (it is the letter in capitals of `[Y/n]`); **n** then **Enter** means no; **d** then **Enter** makes the window say what would be installed and where it would come from, then the question comes back. With no answer within two minutes, nothing is installed.

- **Python is missing**: the window writes “Python is missing on this computer, or too old: the suite needs it.”, then “Install it now with winget (Microsoft)? [Y/n]  (d: details)”. If you press **Enter**, Windows installs Python for you, for your account only; the command then accepts the agreements of Microsoft and of the package for you (type **d** to read it first).
  If you answer no, the window writes “Nothing was installed.” and says where to get Python yourself
  (python.org; tick the box “Add python.exe to PATH” in its installer), then do this step again.
- **Reading PDF files**: step 5 of the [Windows page](installation.en.md) says what the question offers and what to
  answer.

**If your Python is more recent than version 3.14**, the suite starts all the same, and the black window says so
itself, in French: “n'est pas encore pris en charge : la suite démarre, mais l'OCR des constructeurs de poste ne s'y
installe pas”, after the number of your version (this version is not supported yet: the suite starts, but the OCR
does not install on it). OCR is the reading of text in a picture; the rest of the suite works.

**You should see**, in the last lines, “Suite servie sur http://127.0.0.1:8000/” then “Laissez cette fenêtre
ouverte pendant l’utilisation”. Your browser opens by itself on a page of your own computer.

The two other entries of the menu open the same suite in a different application: **SOG Company** (the missions, the
registry, the fleet) and **SOG Maintenance** (the data, the databases and the settings of the suite on this computer).

*Picture to come: the black window of the launcher, showing its last lines.*

## The rest

Go on with **step 7** of the [Windows page](installation.en.md): from the first page of the suite to your first
flight, it is the same. The second part of that page (seeing your airfield charts, which requires installing libraries) is
not yet described for a suite installed by the installer: ask us (how to tell us: at the top of this page).

## Update

When a newer installer is offered: stop the suite (step 5), get the new file, then do steps 1 to 4 again. The new
installer replaces the old version with the new one. What is yours is not touched: it is in the other folder of your
account, not in the folder of the suite.

To check, start the suite, open **Settings**, then the group **About**. **You should see** a line that says
**Version**, followed by the number of the new version and its date.

**If you open by mistake an installer older** than the suite already installed, it refuses to install and changes nothing: step 3
says the sentence it shows.

*Tried by the test machine, with nobody in front of the screen: a newer installer replaced the old one, what is yours
stayed unchanged and the suite started again; an older installer was refused. The window Windows shows during the
replacement, and the refusal window, have not been seen by anyone yet.*

## Remove the suite

Stop the suite (step 5). Windows keeps it in its list of applications, under the name
“SOG Suite”: this is where it is removed from. We have not read on any screen the exact path to that list, nor the
word on the button: this page will give them once they have been read.

**You should see** the three “SOG” entries disappear from the Start menu, and the folder of the suite disappear.
Python, if it was installed for the suite, stays: other programs may use it.

**What is yours stays too**, in the folder `AppData\Local\sog-suite` of your account: removing the suite never erases
it. If you install the suite again, it finds it. To erase everything, delete that folder yourself.

*Not tried by hand yet: the test machine removes the suite with a Windows command, without going through that list.*
