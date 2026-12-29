# Update the suite on Mac or Linux

*[Version française](update.mac-linux.fr.md) · [Deutsch](update.mac-linux.de.md) · [Español](update.mac-linux.es.md) · [Windows](update.en.md)*

> **Not confirmed.** This page is written from the code and from the way the archive is made: no tester has followed it
> yet on a Mac or on Linux. If something differs from what is written here, tell us what you see. To tell us: in the suite, open **Settings**, group **About**, “Report a problem”; if the suite does not start, go to the page of the project on GitHub (the one of the download page), open the **Issues** tab, then click **New issue**: this needs a GitHub account. What you write there is public: put no password, no key and no path of your personal folder in it.

This page is for you if you installed the suite from a `.zip` file (the page
[Install the suite on Mac or Linux](installation.mac-linux.en.md)) and a newer file has come out. You need **no
account**. You type **one single line** in a terminal, at step 4. On Linux, if you installed the suite with a `.deb` or
`.rpm` package, this page is not yours: see “Update” in the page
[Install the suite on Linux with a package](installation.linux.en.md).

## Before you start: two rules

**Update the folder you already use. Never start from a new folder.** The suite keeps what is yours (your keys, the
devices you paired, your identity, your settings) in the folder you started it from, and not only in its `data/` folder.
A launcher started from another folder finds none of it: it starts like a first installation, and you would pair your
devices again.

**On a Mac, never copy the new folder over the old one with the Finder.** The Finder does not merge two folders:
“Replace” erases the whole destination folder, with what is yours inside it. Step 4 does the copy another way.

**If you have Git** and the suite is a Git folder, you do not need this page: open **Settings**, then **Administration**, then **Update the suite**, choose the channel, click **Check**, then **Update**.

## Step 1. Close the Terminal window

If the Terminal window where the launcher writes is open, close it. **Closing this window stops the suite**, and that is
what you want here: files cannot be replaced while the suite uses them. Another way to stop it, without touching this
window: in the suite, open **Settings**, then **Administration**, then **Stop the suite**; click the **Stop the suite**
button, then confirm. If the window is still there afterwards, close it.

**You should see** the window disappear. Your browser may keep the suite’s page open: leave it.

## Step 2. Download the new file

Open [the download page of the project](https://github.com/woyczek/flight_planner/releases): the most recent version
is at the top of the page. Take the file whose name starts with `xplane-web-suite-` and ends with `.zip`, as in step 1
of the installation. **Take this file, not the two called “Source code”.**

**You should see** the file in your browser’s list of downloads, most often in the **Downloads** folder.

## Step 3. Unzip it, in a place that is only for passing through

- **Mac**: double-click the new zip file in **Downloads**.
- **Linux**: in your file manager, right-click the zip file and choose the line that extracts it (“Extract Here” in
  most file managers).

**You should see** a new folder, named after the new version, with files and folders inside (or a single folder of the
same name: open it, it is inside). The right folder is the one where you see the file `lancer.sh`. **This new folder is
only a place to pass through.** Do not start the suite from it.

## Step 4. Copy what is inside it over your suite folder

You have two folders: the **new** one (the one from step 3) and **yours** (the one you start the suite from, named after
the old version). In both, you should see the file `lancer.sh`.

**Mac.** Open the **Terminal** application (in **Applications**, folder **Utilities**). In its window:

1. type `ditto` then a space, without pressing Enter;
2. drag the **new** folder from the Finder into the Terminal window: its location is written by itself;
3. drag **your** suite folder in the same way;
4. press **Enter**.

The line looks like this, with your two locations in place of the words:

```
ditto new-folder your-folder
```

`ditto` puts the new files one by one in your folder and replaces those that have the same name. It erases nothing
else: what is yours stays in place.

**Linux.** Open a terminal **in the new folder** (“Open in Terminal”, as at step 3 of the installation). Type `cp -a . `
(a dot between two spaces, and a space at the end), then the location of **your** suite folder (in many terminals, you
can drag it from the file manager), then press **Enter**. The line looks like this:

```
cp -a . your-folder
```

**Keep the order: the new one first, yours after.** The other way round, you would copy the old version into the new
folder: your folder has lost nothing, but the new one is no longer good. Delete the new folder, do step 3 again, then step 4 in the right order.

**You should see** the line that waits come back, with no message at all. If the copy stops before the end, start step 4
again: copying the same files twice does no harm.

## Step 5. Start the launcher, from your own folder

In **your suite folder** (not in the new one), start the launcher as at step 3 of the installation: double-click
`lancer.command` on a Mac, `sh lancer.sh` in a terminal on Linux.

On a Mac, macOS may refuse the first double-click again: the file `lancer.command` has just been replaced by a file that
came from the Internet. Answer as at step 4 of the installation.

**You should see** the lines of the launcher go by, as the first time, then your browser opening the suite.

## Step 6. Check the version

In the suite, open **Settings**, then the group **About**.

**You should see** a line that says **Version**, followed by the number of the new version and its date. It is the
number in the name of the file of step 2. If you see the old number, the files were not replaced: start again from
step 1, and at step 4 check the order of the two folders.

If a note says **“A new version of the app is ready”**, click **Reload**. Your flight in progress and what is waiting to
be written are kept.

## Afterwards

You may delete the new folder and the zip file: you do not need them any more. Your data is where it was.
