# Die Suite unter Windows aktualisieren, Schritt für Schritt

*[Version française](update.fr.md) · [English version](update.en.md) · [Español](update.es.md)*

Diese Seite ist für Sie, wenn Sie die Suite aus einer `.zip`-Datei installiert haben (die Seite [Die Suite unter Windows installieren](installation.de.md)) und eine neuere Datei erschienen ist. Sie brauchen **kein Konto** und Sie **tippen keinen Befehl**. Jeder Schritt ist eine einzige Sache, die Sie tun. Danach sagt die Seite, was Sie sehen sollten.

## Bevor Sie anfangen: eine Regel

**Aktualisieren Sie den Ordner, den Sie schon benutzen. Beginnen Sie nie in einem neuen Ordner.** Die Suite bewahrt auf, was Ihnen gehört (Ihre Schlüssel, die gekoppelten Geräte, Ihre Identität, Ihre Einstellungen), in dem Ordner, aus dem Sie sie gestartet haben, und nicht nur in ihrem Ordner `data/`. Ein Starter, der aus einem anderen Ordner läuft, findet davon nichts: Er beginnt wie bei einer ersten Installation, und Sie müssten Ihre Geräte neu koppeln.

**Wenn Sie Git haben** und die Suite ein Git-Ordner ist, brauchen Sie diese Seite nicht: Öffnen Sie **Einstellungen**, dann **Verwaltung**, dann **Suite aktualisieren**, wählen Sie den Kanal, klicken Sie auf **Prüfen**, dann auf **Aktualisieren**.

*Von keinem Tester bisher nachgespielt: Diese Seite ist nach dem Code und nach der Art geschrieben, wie das Archiv gebaut wird. Sagt ein Fenster von Windows etwas anderes als hier beschrieben, sagen Sie uns, was es sagt.*

## Schritt 1. Das schwarze Fenster schließen

Ist das schwarze Fenster des Starters offen, schließen Sie es (das **×** oben rechts). **Das Schließen dieses schwarzen Fensters beendet die Suite**, und das wollen Sie hier: Dateien lassen sich nicht ersetzen, solange die Suite sie benutzt. Eine andere Art, sie zu beenden, ohne dieses Fenster anzufassen: Öffnen Sie in der Suite **Einstellungen**, dann **Verwaltung**, dann **Suite beenden**; klicken Sie auf die Schaltfläche **Suite beenden** und bestätigen Sie. Ist das Fenster danach noch da, schließen Sie es.

**Sie sollten** das schwarze Fenster verschwinden sehen. Ihr Browser darf die Seite der Suite offen lassen: Lassen Sie sie.

## Schritt 2. Die neue Datei herunterladen

Öffnen Sie [die Download-Seite des Projekts](https://github.com/woyczek/flight_planner/releases): Die neueste Version steht oben auf der Seite. Klicken Sie auf die Datei, deren Name mit `xplane-web-suite-` beginnt und auf `.zip` endet, wie in Schritt 1 der Installation. Ihr Name enthält die Nummer der neuen Version. **Nehmen Sie diese Datei, nicht die beiden, die „Source code“ heißen.**

**Sie sollten** die Datei in der Liste der Downloads Ihres Browsers sehen, meistens im Ordner **Downloads**.

## Schritt 3. Sie entpacken, an einem Ort, der nur zum Durchgang dient

Klicken Sie in **Downloads** mit der **rechten Maustaste** auf die neue Zip-Datei, wählen Sie **Alle extrahieren …** und klicken Sie auf **Extrahieren**, wie in Schritt 2 der Installation.

**Sie sollten** sehen, dass sich ein neuer Ordner, benannt nach der neuen Version (`xplane-web-suite-`, gefolgt von ihrer Nummer), von selbst öffnet, mit Dateien und Ordnern darin (oder einem einzigen Ordner gleichen Namens: das ist normal, Schritt 4 sagt, was damit zu tun ist). **Dieser neue Ordner dient nur zum Durchgang.** Starten Sie die Suite nicht aus ihm: Sie würden in einem neuen Ordner beginnen, was die Regel oben verbietet.

## Schritt 4. Alles, was darin ist, über Ihren Suite-Ordner kopieren

**Sie sollten** im neuen Ordner die Datei `lancer` in diesem Fenster sehen. Sehen Sie nur einen einzigen Ordner, öffnen Sie ihn: Sie ist darin. Drücken Sie dann **Strg + A** (es wählt alles aus), dann **Strg + C** (es kopiert).

Öffnen Sie danach den Ordner Ihrer Suite, den, in dem Sie `lancer` doppelklicken, um sie zu starten (der Ordner aus Schritt 3 der Installation, benannt nach der alten Version). **Sie sollten** `lancer` auch hier sehen. Klicken Sie auf eine leere Stelle darin und drücken Sie **Strg + V** (es fügt ein). Sehen Sie hier `lancer` nicht, sondern einen einzigen Ordner, öffnen Sie diesen zuerst.

Windows wird wahrscheinlich sagen, dass Dateien **schon vorhanden** sind. Wählen Sie die Möglichkeit, die die Dateien im Ziel **ersetzt**. Wählen Sie nicht die, die sie überspringt: Sie behielten die alte Version, ohne es zu wissen.

**Lassen Sie das Kopieren bis zum Ende laufen.** Bricht es vorher ab (ein Fenster geschlossen, der Computer im Ruhezustand), beginnen Sie Schritt 4 von vorn, im selben Ordner: Dieselben Dateien zweimal zu kopieren schadet nicht.

**Sie sollten** das Kopierfenster enden und verschwinden sehen, und Ihr Suite-Ordner enthält weiter seine Dateien und Ordner.

*Von keinem Tester bisher nachgespielt: Die genauen Worte des Windows-Fensters haben wir nicht auf jeder Version festgehalten.*

## Schritt 5. Den Starter aus Ihrem eigenen Ordner starten

Doppelklicken Sie in **Ihrem Suite-Ordner** (nicht im neuen) auf die Datei `lancer`, wie in Schritt 3 der Installation.

**Sie sollten** das schwarze Fenster mit seinen weißen Zeilen sehen, wie beim ersten Mal, dann Ihren Browser, der die Suite öffnet.

## Schritt 6. Die Version prüfen

Öffnen Sie in der Suite **Einstellungen**, dann die Gruppe **Über**.

**Sie sollten** eine Zeile sehen, die **Version** sagt, gefolgt von der Nummer der neuen Version und ihrem Datum. Es ist die Nummer im Namen der Datei aus Schritt 2. Sehen Sie die alte Nummer, wurden die Dateien nicht ersetzt: Beginnen Sie wieder bei Schritt 1 und wählen Sie in Schritt 4 die Möglichkeit, die ersetzt.

Sagt eine Meldung **„Eine neue Version der App ist bereit“**, klicken Sie auf **Neu laden**. Ihr laufender Flug und das, was auf das Schreiben wartet, bleiben erhalten.

## Danach

Sie dürfen den neuen Ordner und die Zip-Datei löschen: Sie brauchen sie nicht mehr. Ihre Daten liegen, wo sie lagen.

## Auf Mac oder Linux

Folgen Sie der Seite [Die Suite unter Mac oder Linux aktualisieren](update.mac-linux.de.md). Kopieren Sie auf einem Mac die Ordner **NICHT** mit dem Finder darüber: Er führt Ordner nicht zusammen, „Ersetzen“ löscht den gesamten Zielordner samt dem, was Ihnen gehört.
