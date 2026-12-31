# Die Suite unter Linux mit einem Paket (.deb oder .rpm) installieren

*[Version française](installation.linux.fr.md) · [English version](installation.linux.en.md) · [Español](installation.linux.es.md) · [Windows](installation.de.md) · [Mac, oder Linux ohne Paket](installation.mac-linux.de.md)*

> **Nicht bestätigt.** Die Pakete wurden von einer Testmaschine installiert, gestartet und wieder entfernt, auf nur zwei
> Systemen: Ubuntu 24.04 für das `.deb`, Fedora für das `.rpm`. Noch kein Tester hat dieser Seite gefolgt, und noch
> niemand hat auf eine Zeile des Menüs geklickt. Wenn etwas von dem abweicht, was hier steht, sagen Sie uns, was Sie
> sehen. So sagen Sie es uns: Öffnen Sie in der Suite **Einstellungen**, Gruppe **Über**, „Ein Problem melden“; startet die Suite nicht, gehen Sie auf die Seite des Projekts bei GitHub (die der Download-Seite), öffnen Sie den Reiter **Issues** und klicken Sie auf **New issue**: Dafür brauchen Sie ein GitHub-Konto. Was Sie dort schreiben, ist öffentlich: Schreiben Sie weder ein Passwort noch einen Schlüssel noch einen Pfad Ihres persönlichen Ordners hinein.

Ein **Paket** ist eine Datei, die Ihr System selbst installieren kann, so wie es seine eigenen Programme installiert. Sie
entpacken nichts: Sie tippen **eine Zeile** in einem Terminal, dann erscheint die Suite im Menü Ihrer Anwendungen.

## Was das Paket installiert, und wo

- Die Suite, im Ordner `/opt/sog-suite`, für den ganzen Computer. Sie müssen dort nichts tun: Sie schreibt nie dorthin.
- Drei Zeilen im Menü Ihrer Anwendungen: **SOG Pilot**, **SOG Gesellschaft** und **SOG Wartung**.
- **Was Ihnen gehört** (Ihre Daten, Ihre Einstellungen, Ihre Schlüssel, die Geräte, die Sie gekoppelt haben) liegt nicht in
  diesem Ordner: Die Suite legt es in Ihrem persönlichen Ordner ab, in `~/.local/share/sog-suite`. Die Kopien der Flugplatzkarten, die Sie in der Karte geöffnet haben und die die Suite von selbst wieder holen kann, liegen in `~/.cache/sog-suite`.

**Jeweils nur ein Konto.** Die Anwendung ist für einen Rechner gemacht, auf dem jeweils nur ein Konto die Suite laufen lässt: Solange sie läuft, kann jedes andere Konto der Maschine ihre lokale Adresse (127.0.0.1) erreichen und lesen oder ändern, was sie bereitstellt. Das ist keine Trennung zwischen Konten.

**Haben Sie die Suite schon aus einer `.zip`-Datei benutzt?** Die vom Paket installierte Suite startet leer, wie bei einer
ersten Installation: Sie übernimmt nichts aus Ihrem entpackten Ordner und rührt ihn nicht an. Ihr Ordner bleibt so
benutzbar, wie er ist.

Die Installationsprogramme für Windows und Linux enthalten ein kompiliertes Modul, das die Routenberechnung schneller macht, für Computer mit einem 64-Bit-Prozessor von Intel oder AMD. Es ist eine kompilierte, nicht signierte Datei: Ein Virenschutz kann sie zurückhalten. Ohne dieses Modul berechnet die Suite dieselben Routen, nur langsamer. Unter macOS werden die Routen ohne dieses Modul berechnet.

Die Pakete sind für einen 64-Bit-Prozessor von Intel oder AMD gemacht; auf einem anderen Prozessor nehmen Sie das Archiv: [Die Suite unter Mac oder Linux installieren](installation.mac-linux.de.md).

## Was Sie brauchen

- Einen Computer unter **Linux** und das Paket, das für ihn gemacht ist:
  - die Datei **`.deb`** für Debian, Ubuntu, Linux Mint und die Systeme, die mit `apt` installieren;
  - die Datei **`.rpm`** für Fedora und die Systeme, die mit `dnf` installieren.

  Nur Ubuntu 24.04 und Fedora wurden ausprobiert. Auf einem anderen System (openSUSE, zum Beispiel) ist nichts belegt.
- **Ihr Passwort**, das Ihrer Sitzung, auf einem Konto, das den Computer verwalten darf: Ein Programm für den ganzen Computer zu installieren verlangt es.
- Eine **Internetverbindung**: Ihr System lädt bei seinem üblichen Anbieter selbst herunter, was die Suite verlangt und was
  fehlen würde (**Python**, das Programm, in dem die Suite geschrieben ist, Version 3.11 bis 3.14, und **Git**).
- Einen **Browser**: das Programm, mit dem man Websites besucht. Getestet mit Chrome und Edge.
- Kein Konto, kein Passwort für die Suite selbst.

## Schritt 1. Die Datei nehmen

Nehmen Sie das Paket Ihres Systems auf [der Download-Seite des Projekts](https://github.com/woyczek/flight_planner/releases): Sein Name beginnt mit `sog-suite` und endet auf `.deb` oder auf `.rpm`. Nehmen Sie es nirgendwo anders.

**Sie sollten** die Datei in der Liste der Downloads Ihres Browsers sehen, meistens im Ordner **Downloads**.

## Schritt 2. Ein Terminal im Ordner der Datei öffnen

Ein **Terminal** ist ein Fenster, in dem man eine Textzeile tippt und der Computer tut, was die Zeile sagt.

Öffnen Sie in Ihrem Dateimanager den Ordner **Downloads**, dann wählen Sie „Im Terminal öffnen“ im Menü der rechten
Maustaste oder im Menü des Fensters (hat Ihres keins, öffnen Sie ein Terminal und tippen `cd ` gefolgt vom Ordner).

**Sie sollten** ein Fenster mit einer Zeile sehen, die darauf wartet, dass Sie tippen.

## Schritt 3. Die Installationszeile tippen

Tippen Sie die Zeile Ihres Systems, so wie sie ist, dann drücken Sie die **Eingabetaste**.

Mit der Datei `.deb`:

```
sudo apt install ./sog-suite_*.deb
```

Mit der Datei `.rpm`:

```
sudo dnf install ./sog-suite-*.rpm
```

Der Stern ersetzt das Ende des Dateinamens: Sie müssen ihn nicht abtippen. Gibt es mehrere Dateien `sog-suite` im Ordner,
behalten Sie dort nur die neueste, bevor Sie die Zeile tippen.

Antworten Sie dann auf das, was Ihr System fragt:

- **Ihr Passwort**, das Ihrer Sitzung. Tippen Sie es und drücken Sie die **Eingabetaste**. Beim Tippen erscheint nichts: Das ist
  normal.
- **Die Liste dessen, was installiert wird.** Ihr System zeigt die Suite und, falls sie fehlten, Python, Git und **pip** (das
  Werkzeug von Python, das Bibliotheken installiert und das das Paket empfiehlt), manchmal mit weiteren Paketen, die pip
  selbst empfiehlt, dann fragt es, ob es weitermachen soll. Akzeptieren Sie.

Ist Ihr System so eingestellt, dass es empfohlene Pakete nicht installiert, kommt pip nicht mit der Suite. Sie startet
ohne pip: Es wird nur gebraucht, um die optionalen Bibliotheken zu installieren, für das Lesen von PDF. Um es zu bekommen, installieren Sie das Paket
`python3-pip` Ihres Systems.

Das Paket empfiehlt auf dieselbe Weise das **Fenstermodul von Python**: `python3-tk` mit der Datei `.deb`, `python3-tkinter` mit der Datei `.rpm`. Es kommt wie pip mit der Suite und dient nur einer Schaltfläche, „Ordner wählen…“, die ein Fenster zum Auswählen eines Ordners öffnet. Fehlt es, startet die Suite trotzdem: Diese Schaltfläche ist aus, sie sagt warum („Auswahlfenster nicht verfügbar: Dem Python auf diesem Rechner fehlt das Fenstermodul. Schreiben Sie den Pfad ins Feld.“), und das Feld daneben funktioniert weiter. Um das Fenster zu bekommen, installieren Sie dieses Paket.

**Das Paket ist nicht signiert**, und bei einer Datei aus einem Ordner prüft Ihr System in der Regel keine Signatur und wird sich darüber wahrscheinlich nicht beschweren. Eine Signatur würde belegen, wer die Datei gemacht hat; hier belegt es nichts an Ihrer Stelle. Machen Sie nur weiter, wenn Sie die Datei von der Download-Seite des Projekts genommen haben.

**Installieren Sie mit dieser Zeile, nicht per Doppelklick auf die Datei und nicht mit `dpkg -i`.** Soweit wir es geprüft haben, prüft diese Zeile zuerst, ob Ihr System Python 3.11 oder neuer bereitstellen kann, und legt keine Datei ab, wenn es das nicht kann.

**Sie sollten** die Zeilen durchlaufen sehen, dann die wartende Zeile zurückkehren, ohne Fehlermeldung. Ein Hinweis auf Englisch, dass der Download ohne Sandbox erfolgt („unsandboxed“), ist bei einer Datei aus Ihrem Ordner normal; das ist kein Fehler.

**Wenn Ihr System ablehnt und Python nennt**: Es bietet kein ausreichend neues Python an. Nichts wurde installiert. Sagen Sie uns, welches System Sie haben (wie Sie es uns sagen: oben auf dieser Seite).

## Schritt 4. Die Suite aus dem Menü starten

Öffnen Sie das Menü Ihrer Anwendungen und suchen Sie „SOG“. Klicken Sie auf **SOG Pilot**.

Ein Terminal-Fenster öffnet sich von selbst: Der **Starter**, das kleine Programm, das die Suite für Sie startet,
schreibt dort, was er tut (auf Französisch). **Das Schließen dieses Fensters beendet die Suite.** Sie können es
minimieren. Eine andere Art, sie zu beenden, ohne dieses Fenster anzufassen: Öffnen Sie in der Suite **Einstellungen**,
dann **Verwaltung**, dann **Suite beenden**; klicken Sie auf die Schaltfläche **Suite beenden** und bestätigen Sie.

**Sie sollten** am Ende der Zeilen „Suite servie sur http://127.0.0.1:8000/“ und dann „Laissez cette fenêtre ouverte
pendant l’utilisation“ sehen. Ihr Browser öffnet sich von selbst auf einer Seite Ihres eigenen Computers.

Die beiden anderen Zeilen des Menüs öffnen dieselbe Suite in einer anderen Anwendung: **SOG Gesellschaft** (die
Missionen, das Register, die Flotte) und **SOG Wartung** (die Daten, die Datenbanken und die Einstellungen der Suite auf
diesem Rechner). Läuft die Suite schon, öffnen sie nur ihre Seite.

## Der Rest

Machen Sie mit **Schritt 7** der [Windows-Seite](installation.de.md) weiter: Von der ersten Seite der Suite bis zu Ihrem
ersten Flug ist alles gleich. Der zweite Teil dieser Seite (Ihre Flugplatzkarten sehen, was das Installieren von
Bibliotheken verlangt) ist für eine mit einem Paket installierte Suite noch nicht beschrieben: Fragen Sie uns (wie Sie es uns sagen: oben auf dieser Seite).

## Aktualisieren

Wenn ein neueres Paket angeboten wird: Beenden Sie die Suite (Schritt 4), nehmen Sie die neue Datei, dann
wiederholen Sie die Schritte 2 und 3, mit derselben Zeile. Ihr System ersetzt die alte Version durch die neue. Was Ihnen
gehört, wird nicht berührt: Es liegt in Ihrem persönlichen Ordner, nicht im Paket.

Zur Prüfung starten Sie die Suite, öffnen **Einstellungen**, dann die Gruppe **Über**. **Sie sollten** eine Zeile sehen,
die **Version** sagt, gefolgt von der Nummer der neuen Version und ihrem Datum.

**Ein Paket kann eine ältere Datei nicht selbst ablehnen.** Geben Sie versehentlich ein älteres Paket als die
installierte Suite an, kündigt Ihr System es als Rückschritt an und fragt, ob es fortfährt. Antworten Sie nein: Tippen
Sie **n**, dann drücken Sie die **Eingabetaste**.

- `apt` schreibt „The following packages will be DOWNGRADED“ und fragt dann „Do you want to continue? [Y/n]“.
- `dnf` schreibt „Downgrading“ und fragt dann „Is this ok [y/N]:“.

Der Großbuchstabe ist die Antwort, die das System nimmt, wenn Sie nur die Eingabetaste drücken: Bei `apt` wäre das Ja.
Tippen Sie also wirklich **n**.

**Fügen Sie der Zeile nicht die Option `-y` hinzu.** Mit ihr kehrt `dnf` zur älteren Version zurück, ohne etwas zu
fragen.

*Von einer Testmaschine ausprobiert, ohne dass jemand vor dem Bildschirm saß, nur auf Ubuntu 24.04 und Fedora 44: Das
folgende Paket hat das vorherige ersetzt, und was Ihnen gehört, blieb unverändert. Weder `dpkg -i` noch `rpm -U` noch
ein Software-Center wurden ausprobiert.*

## Die Suite entfernen

Beenden Sie die Suite (Schritt 4), öffnen Sie ein Terminal, tippen Sie die Zeile Ihres Systems, dann
drücken Sie die **Eingabetaste**.

Mit `apt`:

```
sudo apt remove sog-suite
```

Mit `dnf`:

```
sudo dnf remove sog-suite
```

**Sie sollten** die drei „SOG“-Zeilen aus dem Menü Ihrer Anwendungen verschwinden sehen.

**Lesen Sie bei `dnf` die Liste, bevor Sie akzeptieren**: `dnf` entfernt mit der Suite, was ihre Installation
mitgebracht hat und was nichts anderes verlangt, auch Python und Git, wenn sie vor ihr nicht vorhanden waren. Steht ein
Programm darin, das Sie benutzen, lehnen Sie ab.

**Bei `apt`** entfernt diese Zeile nur die Suite: Was ihre Installation mitgebracht hat, bleibt auf dem Computer.

**Was Ihnen gehört, bleibt**, in den beiden Ordnern `~/.local/share/sog-suite` und `~/.cache/sog-suite` Ihres
persönlichen Ordners: Das Entfernen des Pakets löscht sie nie. Installieren Sie die Suite neu, findet sie sie wieder. Um
alles zu löschen, löschen Sie diese beiden Ordner selbst.
