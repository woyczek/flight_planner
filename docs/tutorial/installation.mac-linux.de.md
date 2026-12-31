# Die Suite unter Mac oder Linux installieren

*[Version française](installation.mac-linux.fr.md) · [English version](installation.mac-linux.en.md) · [Español](installation.mac-linux.es.md) · [Windows](installation.de.md) · [Linux, mit einem Paket](installation.linux.de.md) · [Aktualisieren](update.mac-linux.de.md)*

> **Nicht bestätigt.** Der Starter für Mac und Linux wird mitgeliefert, aber noch kein Tester hat diese Seite auf einem
> Mac oder unter Linux durchgespielt. Wenn etwas von dem abweicht, was hier steht, sagen Sie uns, was Sie sehen. So sagen Sie es uns: Öffnen Sie in der Suite **Einstellungen**, Gruppe **Über**, „Ein Problem melden“; startet die Suite nicht, gehen Sie auf die Seite des Projekts bei GitHub (die der Download-Seite), öffnen Sie den Reiter **Issues** und klicken Sie auf **New issue**: Dafür brauchen Sie ein GitHub-Konto. Was Sie dort schreiben, ist öffentlich: Schreiben Sie weder ein Passwort noch einen Schlüssel noch einen Pfad Ihres persönlichen Ordners hinein.
> Die Windows-Seite ist die, die geschrieben wurde, um Wort für Wort befolgt zu werden.

Auf einem Mac starten Sie den Starter per Doppelklick, wie unter Windows. Unter Linux starten Sie ihn in einem
**Terminal** und tippen eine einzige Zeile, die weiter unten steht. Sobald sich der Browser öffnet, ist der Rest wie unter
Windows.

## Was Sie brauchen

- Einen **Mac** oder einen Computer unter **Linux**.
- Einen **Browser**: das Programm, mit dem man Websites besucht. Getestet mit Chrome und Edge. Unter Linux findet die Suite
  Chrome, Chromium und Edge an ihren üblichen Orten (das Paket Ihrer Distribution, `/opt`, snap); eine Flatpak-Version
  wird nicht gefunden.
- Eine **Internetverbindung**.
- Kein Konto, kein Passwort für die Suite. Unter Linux kann die Installation von Python nach Ihrem
  Administratorpasswort fragen (siehe Schritt 4).

**Jeweils nur ein Konto.** Die Anwendung ist für einen Rechner gemacht, auf dem jeweils nur ein Konto die Suite laufen lässt: Solange sie läuft, kann jedes andere Konto der Maschine ihre lokale Adresse (127.0.0.1) erreichen und lesen oder ändern, was sie bereitstellt. Das ist keine Trennung zwischen Konten.

## Schritt 1. Die Datei herunterladen

Wie Schritt 1 der [Windows-Seite](installation.de.md): Nehmen Sie auf [der Download-Seite des Projekts](https://github.com/woyczek/flight_planner/releases), wo die neueste Version oben steht, die Datei `xplane-web-suite-….zip`, nicht die beiden,
die „Source code“ heißen.

## Schritt 2. Die Datei entpacken

- **Mac**: Doppelklicken Sie auf die Zip-Datei in **Downloads**. Ein Ordner `xplane-web-suite-…` erscheint
  daneben.
- **Linux**: Klicken Sie in Ihrem Dateimanager mit der rechten Maustaste auf die Zip-Datei und wählen Sie die Zeile, die
  sie entpackt („Hier entpacken“ in den meisten Dateimanagern).

**Sie sollten** den neuen Ordner sehen, mit Dateien darin.

## Schritt 3. Den Starter starten

Der **Starter** ist das kleine Programm, das die Suite für Sie startet.

- **Mac**: **Doppelklicken** Sie im Ordner auf die Datei `lancer.command` (zwei schnelle Klicks). Ein
  **Terminal**-Fenster öffnet sich von selbst: Ein Terminal ist ein Fenster, in dem der Computer schreibt, was er tut, und
  in dem man eine Textzeile tippen kann.
- **Linux**: Öffnen Sie ein Terminal in diesem Ordner: Öffnen Sie in Ihrem Dateimanager den Ordner und wählen Sie dann
  „Im Terminal öffnen“ im Menü der rechten Maustaste oder im Menü des Fensters (hat Ihres keins, öffnen Sie ein Terminal
  und tippen `cd ` gefolgt vom Ordner). Ein Terminal ist ein Fenster, in dem man eine Textzeile tippt und der Computer
  tut, was die Zeile sagt. Tippen Sie dann diese einzige Zeile und drücken Sie die **Eingabetaste**:

  ```
  sh lancer.sh
  ```

  Es ist der einzige Befehl, den Sie in der ganzen Suite tippen.

**Sie sollten** Textzeilen im Terminal-Fenster erscheinen sehen (sie sind auf Französisch geschrieben). Auf einem Mac sehen
Sie vielleicht zuerst ein Fenster von macOS: weiter mit Schritt 4.

## Schritt 4. Antworten, was Ihr System fragt, falls es fragt

**Mac: Der erste Doppelklick kann abgelehnt werden.** macOS hält jede Datei zurück, die aus dem Internet kommt, und sagt,
die Datei „kann nicht geöffnet werden, da Apple nicht prüfen kann, ob sie Schadsoftware enthält“. Öffnen Sie
**Systemeinstellungen › Datenschutz & Sicherheit**, scrollen Sie bis zur Meldung über `lancer.command`, klicken Sie auf
**Trotzdem öffnen** und bestätigen Sie. Bei einem älteren macOS: Klicken Sie mit der rechten Maustaste auf die Datei,
wählen Sie **Öffnen**, dann noch einmal **Öffnen**. Tun Sie das nur, wenn Sie die Zip-Datei vom offiziellen Link genommen
haben, und nur für diese Datei. Es wird einmal gefragt. Öffnet sich die Datei immer noch nicht, sagen Sie uns, was Sie sehen.

**Python.** Der Starter sucht **Python**, das Programm, in dem die Suite geschrieben ist (Version 3.11 bis 3.14). Fehlt es:

- **Mac mit Homebrew** (ein Werkzeug zum Installieren von Programmen): Der Starter schreibt „Python fehlt auf diesem Rechner oder ist zu alt: Die Suite braucht es.“ und fragt dann „Jetzt mit Homebrew installieren? [J/n]   (d: Details)“. Drücken Sie die **Eingabetaste**: Er führt `brew install python@3.14` aus. Warten Sie. Tippen Sie `n` und drücken dann die **Eingabetaste**, wird nichts installiert und der Starter hält an.
- **Mac ohne Homebrew**: Die Seite python.org/downloads/macos öffnet sich. Laden Sie dort Python 3.14 herunter, öffnen Sie
  die Datei und folgen Sie ihrem Installationsprogramm, dann doppelklicken Sie erneut auf `lancer.command`.
- **Linux**: Der Starter schreibt denselben Satz und fragt dann „Jetzt mit dem Paketmanager des Systems installieren? [J/n]   (d: Details)“. Drücken Sie die **Eingabetaste**, tippen Sie dann Ihr **Administratorpasswort** (beim Tippen erscheint nichts: das ist normal) und drücken Sie die **Eingabetaste**. Er installiert Python mit der Paketverwaltung Ihrer Distribution (apt, dnf, pacman oder zypper). Tippen Sie `n` und drücken dann die **Eingabetaste**, wird nichts installiert und der Starter hält an.
- **Die Eingabetaste allein heißt ja**: Das ist der große Buchstabe in `[J/n]`. Um zuerst den genauen Befehl und die Herkunft des Pakets zu lesen, tippen Sie `d` und drücken dann die **Eingabetaste**: Der Starter sagt es und stellt die Frage erneut. Python wird dann für den ganzen Computer installiert, nicht nur für Ihr Konto. Die Frage steht in der Sprache Ihres Systems (Französisch, Englisch, Deutsch oder Spanisch; auf Französisch bei jeder anderen Sprache).
- **Lesen von PDF**: Der Starter kann danach „Zum Lesen der PDF-Karten (VAC, Verfahren) fehlen Python-Bibliotheken.“ schreiben und dann „Jetzt installieren? [J/n]   (d: Details)“ fragen. Diese Bibliotheken dienen dazu, die Flugplatzkarten auf der Karte zu sehen: Drücken Sie die **Eingabetaste**, um sie zu installieren, oder tippen Sie `n` und dann die **Eingabetaste**, um abzulehnen. Lehnen Sie ab, sagt das Ende dieser Seite, wie Sie sie später installieren.
- **Python ist da, aber zu alt**: Der Starter sagt es, sagt, was zu installieren ist, und hält dann an. Installieren Sie
  Python 3.11 bis 3.14 und starten Sie den Starter erneut.

Wird nichts gefragt, weiter mit Schritt 5.

## Schritt 5. Warten und das Terminal-Fenster offen lassen

Die Zeilen laufen durch. **Wenn Sie das Terminal-Fenster schließen, hält die Suite an.** Sie können es minimieren. Eine
andere Art, sie zu beenden, ohne dieses Fenster anzufassen: Öffnen Sie in der Suite **Einstellungen**, dann
**Verwaltung**, dann **Suite beenden**; klicken Sie auf die Schaltfläche **Suite beenden** und bestätigen Sie.

**Sie sollten** am Ende „Suite servie sur http://127.0.0.1:8000/“ und „Laissez cette fenêtre ouverte pendant
l’utilisation“ sehen (diese beiden Zeilen schreibt der Starter nur auf Französisch). Die Suite läuft, und Ihr Browser öffnet
sich von selbst.

## Der Rest

Machen Sie mit **Schritt 7** der [Windows-Seite](installation.de.md) weiter: Von der ersten Seite der Suite bis zu Ihrer
ersten Karte ist alles gleich. Ein einziger Unterschied, bei den PDF-Karten: Statt auf `installer_bibliotheques.cmd` zu
doppelklicken, doppelklicken Sie auf einem Mac auf `installer_bibliotheques.command` (macOS kann dieselbe Frage stellen
wie in Schritt 4: Beantworten Sie sie auf dieselbe Weise); unter Linux tippen Sie `sh installer_bibliotheques.sh` im
Terminal.

Wenn eine neuere Version erscheint, folgen Sie der Seite [Die Suite unter Mac oder Linux aktualisieren](update.mac-linux.de.md).
