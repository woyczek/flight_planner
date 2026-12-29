# Die Suite unter Mac oder Linux aktualisieren

*[Version française](update.mac-linux.fr.md) · [English version](update.mac-linux.en.md) · [Español](update.mac-linux.es.md) · [Windows](update.de.md)*

> **Nicht bestätigt.** Diese Seite ist nach dem Code und nach der Art geschrieben, wie das Archiv gebaut wird: Noch kein
> Tester ist ihr auf einem Mac oder unter Linux gefolgt. Wenn etwas von dem abweicht, was hier steht, sagen Sie uns, was
> Sie sehen. So sagen Sie es uns: Öffnen Sie in der Suite **Einstellungen**, Gruppe **Über**, „Ein Problem melden“; startet die Suite nicht, gehen Sie auf die Seite des Projekts bei GitHub (die der Download-Seite), öffnen Sie den Reiter **Issues** und klicken Sie auf **New issue**: Dafür brauchen Sie ein GitHub-Konto. Was Sie dort schreiben, ist öffentlich: Schreiben Sie weder ein Passwort noch einen Schlüssel noch einen Pfad Ihres persönlichen Ordners hinein.

Diese Seite ist für Sie, wenn Sie die Suite aus einer `.zip`-Datei installiert haben (die Seite
[Die Suite unter Mac oder Linux installieren](installation.mac-linux.de.md)) und eine neuere Datei erschienen ist. Sie
brauchen **kein Konto**. Sie tippen **eine einzige Zeile** in einem Terminal, in Schritt 4. Wenn Sie die Suite unter
Linux mit einem Paket `.deb` oder `.rpm` installiert haben, ist diese Seite nicht Ihre: Sehen Sie „Aktualisieren“ auf der
Seite [Die Suite unter Linux mit einem Paket installieren](installation.linux.de.md).

## Bevor Sie anfangen: zwei Regeln

**Aktualisieren Sie den Ordner, den Sie schon benutzen. Beginnen Sie nie in einem neuen Ordner.** Die Suite bewahrt auf,
was Ihnen gehört (Ihre Schlüssel, die gekoppelten Geräte, Ihre Identität, Ihre Einstellungen), in dem Ordner, aus dem Sie
sie gestartet haben, und nicht nur in ihrem Ordner `data/`. Ein Starter, der aus einem anderen Ordner läuft, findet davon
nichts: Er beginnt wie bei einer ersten Installation, und Sie müssten Ihre Geräte neu koppeln.

**Kopieren Sie auf einem Mac nie den neuen Ordner mit dem Finder über den alten.** Der Finder führt zwei Ordner nicht
zusammen: „Ersetzen“ löscht den gesamten Zielordner samt dem, was Ihnen gehört. Schritt 4 kopiert auf andere Weise.

**Wenn Sie Git haben** und die Suite ein Git-Ordner ist, brauchen Sie diese Seite nicht: Öffnen Sie **Einstellungen**, dann **Verwaltung**, dann **Suite aktualisieren**, wählen Sie den Kanal, klicken Sie auf **Prüfen**, dann auf
**Aktualisieren**.

## Schritt 1. Das Terminal-Fenster schließen

Ist das Terminal-Fenster, in das der Starter schreibt, offen, schließen Sie es. **Das Schließen dieses Fensters beendet
die Suite**, und das wollen Sie hier: Dateien lassen sich nicht ersetzen, solange die Suite sie benutzt. Eine andere
Art, sie zu beenden, ohne dieses Fenster anzufassen: Öffnen Sie in der Suite **Einstellungen**, dann **Verwaltung**,
dann **Suite beenden**; klicken Sie auf die Schaltfläche **Suite beenden** und bestätigen Sie. Ist das Fenster danach
noch da, schließen Sie es.

**Sie sollten** das Fenster verschwinden sehen. Ihr Browser darf die Seite der Suite offen lassen: Lassen Sie sie.

## Schritt 2. Die neue Datei herunterladen

Öffnen Sie [die Download-Seite des Projekts](https://github.com/woyczek/flight_planner/releases): Die neueste Version
steht oben auf der Seite. Nehmen Sie die Datei, deren Name mit `xplane-web-suite-` beginnt und auf `.zip` endet, wie in
Schritt 1 der Installation. **Nehmen Sie diese Datei, nicht die beiden, die „Source code“ heißen.**

**Sie sollten** die Datei in der Liste der Downloads Ihres Browsers sehen, meistens im Ordner **Downloads**.

## Schritt 3. Sie entpacken, an einem Ort, der nur zum Durchgang dient

- **Mac**: Doppelklicken Sie in **Downloads** auf die neue Zip-Datei.
- **Linux**: Klicken Sie in Ihrem Dateimanager mit der rechten Maustaste auf die Zip-Datei und wählen Sie die Zeile, die
  sie entpackt („Hier entpacken“ in den meisten Dateimanagern).

**Sie sollten** einen neuen Ordner sehen, benannt nach der neuen Version, mit Dateien und Ordnern darin (oder einen
einzigen Ordner gleichen Namens: Öffnen Sie ihn, es ist darin). Der richtige Ordner ist der, in dem Sie die Datei
`lancer.sh` sehen. **Dieser neue Ordner dient nur zum Durchgang.** Starten Sie die Suite nicht aus ihm.

## Schritt 4. Alles, was darin ist, über Ihren Suite-Ordner kopieren

Sie haben zwei Ordner: den **neuen** (den aus Schritt 3) und **Ihren** (den, aus dem Sie die Suite starten, benannt nach
der alten Version). In beiden sollten Sie die Datei `lancer.sh` sehen.

**Mac.** Öffnen Sie die Anwendung **Terminal** (in **Programme**, Ordner **Dienstprogramme**). In ihrem Fenster:

1. tippen Sie `ditto`, dann ein Leerzeichen, ohne die Eingabetaste zu drücken;
2. ziehen Sie den **neuen** Ordner aus dem Finder in das Terminal-Fenster: Sein Speicherort schreibt sich von selbst;
3. ziehen Sie **Ihren** Suite-Ordner auf die gleiche Weise;
4. drücken Sie die **Eingabetaste**.

Die Zeile sieht so aus, mit Ihren beiden Speicherorten anstelle der Wörter:

```
ditto neuer-ordner ihr-ordner
```

`ditto` legt die neuen Dateien eine nach der anderen in Ihren Ordner und ersetzt die, die denselben Namen tragen. Es
löscht sonst nichts: Was Ihnen gehört, bleibt an seinem Platz.

**Linux.** Öffnen Sie ein Terminal **im neuen Ordner** („Im Terminal öffnen“, wie in Schritt 3 der Installation). Tippen
Sie `cp -a . ` (ein Punkt zwischen zwei Leerzeichen, und ein Leerzeichen am Ende), dann den Speicherort **Ihres**
Suite-Ordners (in vielen Terminals können Sie ihn aus dem Dateimanager hineinziehen), dann drücken Sie die
**Eingabetaste**. Die Zeile sieht so aus:

```
cp -a . ihr-ordner
```

**Halten Sie die Reihenfolge ein: erst der neue, dann Ihrer.** In der anderen Richtung würden Sie die alte Version in den
neuen Ordner kopieren: Ihr Ordner hat nichts verloren, aber der neue ist nicht mehr brauchbar. Löschen Sie den neuen Ordner, wiederholen Sie Schritt 3 und dann Schritt 4 in der richtigen Reihenfolge.

**Sie sollten** die wartende Zeile zurückkehren sehen, ohne jede Meldung. Bricht das Kopieren vor dem Ende ab, wiederholen
Sie Schritt 4: Dieselben Dateien zweimal zu kopieren schadet nicht.

## Schritt 5. Den Starter aus Ihrem eigenen Ordner starten

Starten Sie in **Ihrem Suite-Ordner** (nicht im neuen) den Starter wie in Schritt 3 der Installation: Doppelklick auf
`lancer.command` auf einem Mac, `sh lancer.sh` in einem Terminal unter Linux.

Auf einem Mac kann macOS den ersten Doppelklick erneut ablehnen: Die Datei `lancer.command` wurde gerade durch eine Datei
ersetzt, die aus dem Internet kommt. Antworten Sie wie in Schritt 4 der Installation.

**Sie sollten** die Zeilen des Starters durchlaufen sehen, wie beim ersten Mal, dann Ihren Browser, der die Suite öffnet.

## Schritt 6. Die Version prüfen

Öffnen Sie in der Suite **Einstellungen**, dann die Gruppe **Über**.

**Sie sollten** eine Zeile sehen, die **Version** sagt, gefolgt von der Nummer der neuen Version und ihrem Datum. Es ist
die Nummer im Namen der Datei aus Schritt 2. Sehen Sie die alte Nummer, wurden die Dateien nicht ersetzt: Beginnen Sie
wieder bei Schritt 1 und prüfen Sie in Schritt 4 die Reihenfolge der beiden Ordner.

Sagt eine Meldung **„Eine neue Version der App ist bereit“**, klicken Sie auf **Neu laden**. Ihr laufender Flug und das,
was auf das Schreiben wartet, bleiben erhalten.

## Danach

Sie dürfen den neuen Ordner und die Zip-Datei löschen: Sie brauchen sie nicht mehr. Ihre Daten liegen, wo sie lagen.
