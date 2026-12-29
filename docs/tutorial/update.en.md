# Update the suite on Windows, step by step

*[Version française](update.fr.md) · [Deutsch](update.de.md) · [Español](update.es.md)*

This page is for you if you installed the suite from a `.zip` file (the page [Install the suite on Windows](installation.en.md)) and a newer file has come out. You need **no account** and you **type no command**. Each step is one thing to do. After it, the page tells you what you should see.

## Before you start: one rule

**Update the folder you already use. Never start from a new folder.** The suite keeps what is yours (your keys, the devices you paired, your identity, your settings) in the folder you started it from, and not only in its `data/` folder. A launcher started from another folder finds none of it: it starts like a first installation, and you would pair your devices again.

**If you have Git** and the suite is a Git folder, you do not need this page: open **Settings**, then **Administration**, then **Update the suite**, choose the channel, click **Check**, then **Update**.

*Not replayed by a tester yet: this page is written from the code and from the way the archive is made. If a window of Windows says something else than what is described, tell us what it says.*

## Step 1. Close the black window

If the black window of the launcher is open, close it (the **×** at its top right). **Closing this black window stops the suite**, and that is what you want here: files cannot be replaced while the suite uses them. Another way to stop it, without touching this window: in the suite, open **Settings**, then **Administration**, then **Stop the suite**; click the **Stop the suite** button, then confirm. If the window is still there afterwards, close it.

**You should see** the black window disappear. Your browser may keep the suite’s page open: leave it.

## Step 2. Download the new file

Open [the download page of the project](https://github.com/woyczek/flight_planner/releases): the most recent version is at the top of the page. Click the file whose name starts with `xplane-web-suite-` and ends with `.zip`, as in step 1 of the installation. Its name holds the number of the new version. **Take this file, not the two called "Source code".**

**You should see** the file in your browser’s list of downloads, most often in the **Downloads** folder.

## Step 3. Unzip it, in a place that is only for passing through

In **Downloads**, **right-click** the new zip file, choose **Extract All…**, then click **Extract**, as in step 2 of the installation.

**You should see** a new folder named after the new version (`xplane-web-suite-` followed by its number) open by itself, with files and folders inside (or a single folder of the same name: that is normal, step 4 says what to do with it). **This new folder is only a place to pass through.** Do not start the suite from it: you would be starting from a new folder, which is exactly what the rule above forbids.

## Step 4. Copy everything that is inside it over your suite folder

In the new folder, **you should see the file `lancer` in this window.** If you see only one folder, open it: it is inside. Then press **Ctrl + A** (it selects everything), then **Ctrl + C** (it copies).

Then open the folder of your suite, the one where you double-click `lancer` to start the suite (the folder of step 3 of the installation, named after the old version). **You should see `lancer` here too.** Click an empty place in it, then press **Ctrl + V** (it pastes). If you do not see `lancer` here but a single folder, open it first.

Windows will probably say that some files **already exist**. Choose the choice that **replaces** the files in the destination. Do not choose the one that skips them: you would keep the old version without knowing it.

**Let the copy go to the end.** If it stops before the end (a window closed, the computer went to sleep), start step 4 again from the beginning, in the same folder: copying the same files twice does no harm.

**You should see** the copy window end and disappear, and your suite folder still hold its files and folders.

*Not replayed by a tester yet: we have not recorded the exact words of the window of Windows on every version.*

## Step 5. Start the launcher, from your own folder

In **your suite folder** (not in the new one), **double-click** the file called `lancer`, as in step 3 of the installation.

**You should see** the black window with its white lines, as the first time, then your browser opening the suite.

## Step 6. Check the version

In the suite, open **Settings**, then the group **About**.

**You should see** a line that says **Version** followed by the number of the new version and its date. It is the number in the name of the file of step 2. If you see the old number, the files were not replaced: go back to step 1, and at step 4 choose the choice that replaces.

If a note says **"A new version of the app is ready"**, click **Reload**. Your flight in progress and what is waiting to be written are kept.

## Afterwards

You may delete the new folder and the zip file: you do not need them any more. Your data is where it was.

## On Mac or Linux

Follow the page [Update the suite on Mac or Linux](update.mac-linux.en.md). On a Mac, **do NOT copy the folders over with the Finder**: it does not merge folders, “Replace” erases the whole destination folder, with what is yours inside it.
