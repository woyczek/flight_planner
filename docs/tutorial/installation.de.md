# Die Suite unter Windows installieren, Schritt für Schritt

*[Version française](installation.fr.md) · [English version](installation.en.md) · [Mac und Linux](installation.mac-linux.de.md)*

Diese Seite führt Sie von null bis zu Ihrem ersten Flug, der auf der Karte gezeichnet ist. Sie brauchen **kein Konto**,
**kein Passwort**, und Sie **tippen keinen Befehl**: höchstens drücken Sie die **Eingabetaste**, manchmal nach einem **Buchstaben**, wenn ein schwarzes Fenster Ihnen eine Frage stellt. Diese Fragen enden mit zwei Buchstaben in eckigen Klammern, zum Beispiel `[J/n]`: **Der große Buchstabe ist die Antwort, die die Eingabetaste allein gibt**. Jeder Schritt ist eine einzige Sache, die Sie tun.
Danach sagt die Seite, was Sie sehen sollten und was Sie tun, wenn Sie es nicht sehen.

Bei manchen Schritten müssen Sie warten. Die Seite sagt, was Sie währenddessen sehen. Sie nennt keine Dauer: Die Zeit
hängt von Ihrem Computer und Ihrer Internetverbindung ab, und bisher hat sie niemand gemessen.

## Was Sie brauchen

- Einen Computer mit **Windows 10 oder Windows 11**. (Mit Mac oder Linux lesen Sie stattdessen
  [diese Seite](installation.mac-linux.de.md).)
- Einen **Browser**. Ein Browser ist das Programm, mit dem Sie Websites besuchen: Chrome, Edge, Firefox … Die Suite
  öffnet sich darin. Getestet mit Chrome und Edge.
- Eine **Internetverbindung**.
- Sie können nach jedem Schritt aufhören und später weitermachen, außer mitten in einer Wartezeit.

**Jeweils nur ein Konto.** Die Anwendung ist für einen Rechner gemacht, auf dem jeweils nur ein Konto die Suite laufen lässt: Solange sie läuft, kann jedes andere Konto der Maschine ihre lokale Adresse (127.0.0.1) erreichen und lesen oder ändern, was sie bereitstellt. Das ist keine Trennung zwischen Konten.

## Schritt 1. Die Datei herunterladen

Öffnen Sie [die Download-Seite des Projekts](https://github.com/woyczek/flight_planner/releases): Die neueste Version steht oben auf der
Seite. Suchen Sie dort die Datei, deren Name mit `xplane-web-suite-` beginnt und auf `.zip` endet (dazwischen steht die
Versionsnummer). Klicken Sie darauf.
Ihr Browser speichert sie, meistens im Ordner **Downloads** (ein Ordner ist ein Ort, an dem Dateien zusammen liegen).

Eine `.zip`-Datei ist ein Ordner, der in eine einzige Datei gepresst ist, wie Kleidung in einem Vakuumbeutel.

**Nehmen Sie diese Datei, nicht die beiden, die „Source code“ heißen.** Die Seite listet auch „Source code (zip)“ und
„Source code (tar.gz)“: Das ist nicht die Suite, und sie startet nicht.
Die richtige Datei endet auf `.zip`, ohne etwas dahinter: Die anderen Dateien der Seite (die auf `.sha256` oder `.txt`
enden, und die, deren Name mit `dispos-module-` beginnt) brauchen Sie nicht. Wenn die Liste der Dateien eingeklappt ist,
klicken Sie auf **Assets**.

**Sie sollten** die Datei in der Download-Liste Ihres Browsers sehen. Wenn Ihr Browser fragt, ob er die Datei behalten
soll, behalten Sie sie. Wenn Sie sie nicht finden: Öffnen Sie den **Datei-Explorer** (das Ordner-Symbol in der Leiste am
unteren Bildschirmrand), dann **Downloads** in der linken Spalte.

## Schritt 2. Die Datei entpacken

„Entpacken“ heißt, den Ordner aus seinem Beutel zu holen. Machen Sie in **Downloads** einen **Rechtsklick** auf die
Zip-Datei (ein Klick mit der rechten Maustaste), wählen Sie **Alle extrahieren…** und klicken Sie auf **Extrahieren**.

**Sie sollten** sehen, dass sich ein neuer Ordner namens `xplane-web-suite-…` von selbst öffnet, mit Dateien
und Ordnern darin. **Sie sollten die Datei `lancer` in diesem Fenster sehen.** Sehen Sie nur einen einzigen Ordner
(gleichen Namens), öffnen Sie ihn: Sie ist darin.

Wenn Sie nur die Zip-Datei und ein Fenster sehen, das wie ein Ordner aussieht, aber noch „ZIP-komprimierter Ordner“
heißt, haben Sie den Beutel geöffnet, aber nichts herausgenommen: Gehen Sie zurück und wählen Sie **Alle extrahieren…**.
Starten Sie nichts aus dem Inneren des Beutels: Der Starter des nächsten Schritts würde seine anderen Dateien nicht
finden.

## Schritt 3. Den Starter starten

Der **Starter** ist das kleine Programm, das die Suite für Sie startet. Suchen Sie in dem Ordner, den Sie gerade geöffnet
haben, die Datei `lancer` (Windows blendet ihre Endung `.cmd` eventuell aus; ihr Typ lautet „Windows-Befehlsskript“).
**Doppelklicken** Sie darauf (zwei schnelle Klicks mit der linken Maustaste).

**Sie sollten** entweder ein schwarzes Fenster mit weißem Text sehen (weiter mit Schritt 5) oder ein Fenster von Windows,
das eine Frage stellt (weiter mit Schritt 4).

Wenn nach einigen Sekunden nichts geschieht, doppelklicken Sie noch ein einziges Mal: Zwei schwarze Fenster würden sich
gegenseitig stören.

## Schritt 4. Windows antworten, falls es fragt

Ihre Datei kommt aus dem Internet, deshalb fragt Windows eventuell, ob Sie ihr vertrauen. Das ist Windows, das auf Sie
aufpasst. Die Datei ist die, die Sie in Schritt 1 heruntergeladen haben.

- Wenn ein Fenster sagt, dass Windows **Ihren PC geschützt hat**: Klicken Sie auf **Weitere Informationen**, dann auf
  **Trotzdem ausführen**.
- Wenn ein Fenster fragt, ob Sie diese Datei öffnen oder ausführen möchten: Klicken Sie auf **Öffnen** oder
  **Ausführen**.
- Wenn kein Fenster etwas fragt, weiter mit Schritt 5.

Wir haben den genauen Wortlaut nicht in jeder Windows-Version festgehalten. Wenn Ihr Fenster etwas anderes sagt, sagen
Sie uns, was es sagt.

## Schritt 5. Dem schwarzen Fenster antworten, falls es fragt

Das schwarze Fenster zeigt Zeilen mit weißem Text: Das ist der Starter bei der Arbeit. In zwei Fällen **hält es an und
stellt Ihnen eine Frage**, bevor es irgendetwas installiert. Stellt es keine Frage, weiter mit Schritt 6. Das
antworten Sie:

- **Python** (die Frage spricht von Python und von winget): Drücken Sie die **Eingabetaste**. Die Suite braucht es.
- **Lesen von PDF** (die Frage spricht von PDF-Karten): Drücken Sie die **Eingabetaste**, wenn Sie die Flugplatzkarten
  auf der Karte sehen möchten. Sonst tippen Sie **n** und drücken dann die Eingabetaste.

Ein schwarzes Fenster klickt man nicht an: Man antwortet ihm mit der Tastatur. Die Frage endet mit `[J/n]`: Die **Eingabetaste** allein heißt **ja**. Zum Ablehnen tippen Sie **n** und drücken dann die Eingabetaste. Um zuerst zu lesen, was installiert würde und woher es käme, tippen Sie **d** und drücken dann die Eingabetaste: Das Fenster sagt es und stellt die Frage erneut. Antworten Sie nicht innerhalb von zwei Minuten, wird nichts installiert.

**Wenn Ihr Computer kein Python hat.** Die Suite braucht ein Programm namens Python (die Sprache, in der die Suite geschrieben ist). Fehlt es, schreibt das Fenster „Python fehlt auf diesem Rechner oder ist zu alt: Die Suite braucht es.“, dann die Frage „Jetzt mit winget (Microsoft) installieren? [J/n]  (d: Details)“. Es schreibt den Satz und die Frage viermal, einmal je Sprache: Lesen Sie die in Ihrer Sprache. Wenn Sie die Eingabetaste drücken, installiert Windows Python für Sie, nur für Ihr Konto. Der Befehl akzeptiert dann für Sie die Vereinbarungen von Microsoft und des Pakets: Tippen Sie **d**, um ihn zu lesen, bevor Sie antworten.

**Für das Lesen von PDF.** Fehlen die kleinen Programme, die PDF-Dateien lesen, schreibt das Fenster „Zum Lesen der PDF-Karten (VAC, Verfahren) fehlen Python-Bibliotheken.“ (eine VAC-Karte ist die Sichtanflugkarte eines Flugplatzes, eine PDF-Datei) und stellt dann die Frage „Jetzt installieren? [J/n]   (d: Details)“. Wenn Sie die Eingabetaste drücken, sagt es, was es installiert und woher es kommt (PyPI, der öffentliche Speicher der Python-Programme), und installiert es dann. Antworten Sie **n**, schreibt es „Es wird nichts installiert. Später: starten Sie installer_bibliotheques.“; antworten Sie nicht, „Keine Antwort: Es wird nichts installiert.“. In beiden Fällen wird das Angebot nicht wiederholt: Der zweite Teil dieser Seite lässt Sie das Lesen von PDF später installieren.

**Sie sollten** nach Ihrer Antwort Zeilen sehen, die vorbeilaufen. Endet das
Fenster mit einem Fehler, statt weiterzumachen, kopieren Sie, was es sagt, und teilen Sie es uns mit.

> **Wenn Sie bei Python mit Nein geantwortet haben.** Das Fenster schreibt „Es wurde nichts installiert.“, dann, wo Sie
> Python selbst holen (python.org). Klicken Sie auf dieser Seite auf **Download Python**, öffnen Sie die Datei, die
> heruntergeladen wird, **setzen Sie den Haken bei „Add python.exe to PATH“** unten im ersten Fenster ihres
> Installationsprogramms, klicken Sie auf **Install Now** und beginnen Sie dann wieder bei Schritt 3.

## Schritt 6. Warten und das schwarze Fenster offen lassen

Tun Sie nichts. Lassen Sie die Zeilen durchlaufen: Sie sind auf Französisch geschrieben, und die Seite, die Sie gleich
benutzen, folgt der Sprache Ihres Browsers. Wurde Python gerade installiert, laufen eine Weile viele Zeilen durch: Das
ist normal. Der Starter fragt nach keinem Passwort.

**Wenn Sie dieses schwarze Fenster schließen, hält die Suite an.** Sie können ein anderes Fenster anklicken oder dieses
minimieren (die Schaltfläche „–“ oben rechts), aber schließen Sie es nicht, solange Sie die Suite benutzen. Eine andere
Art, sie zu beenden, ohne dieses Fenster anzufassen: Öffnen Sie in der Suite **Einstellungen**, dann **Verwaltung**,
dann **Suite beenden**; klicken Sie auf die Schaltfläche **Suite beenden** und bestätigen Sie.

**Sie sollten** am Ende der Zeilen „Suite servie sur http://127.0.0.1:8000/“ und dann „Laissez cette fenêtre ouverte
pendant l'utilisation“ sehen. Diese beiden Zeilen schreibt der Starter nur auf Französisch. Die Suite läuft.

## Schritt 7. Die erste Seite finden

Ihr Browser öffnet sich von selbst auf einer Seite Ihres eigenen Computers, deren Adresse mit
`http://127.0.0.1:8000/frame/` beginnt. Nichts verlässt Ihren Computer, um sie anzuzeigen.

**Sie sollten** eine kleine Karte sehen, die auf der Seite liegt und „Willkommen bei Pilot“ sagt, und oben rechts
„Karte 1 von 3“. Sie hat ein Menü „Sprache“ (die Sprache Ihres Browsers ist schon gewählt), drei kurze Sätze und zwei
Schaltflächen: **Überspringen** und **Weiter**. Um die Sprache zu wechseln, wählen Sie sie im Menü: Die Seite lädt in
dieser Sprache neu, auf derselben Karte. Wenn die Sprache passt, klicken Sie auf **Weiter**.

![Die erste Karte des ersten Starts: die Sprache, drei Zeilen, zwei Schaltflächen](img/install_07_card1.de.png)

Wenn sich kein Browser geöffnet hat: Nehmen Sie die Adresse, die im schwarzen Fenster nach „Suite servie sur“ steht,
tippen Sie sie in die Leiste oben in Ihrem Browser und hängen Sie `frame/` an. Die Zahl nach dem Doppelpunkt ist
vielleicht nicht 8000: Wenn ein anderes Programm sie schon benutzt, nimmt der Starter die nächste freie Zahl (8001,
8002 …) und schreibt sie ins schwarze Fenster.

Wenn Sie auf **Überspringen** klicken, geht die Karte weg und die Seite ist frei: Die Schaltfläche „?“ oben auf der Seite
öffnet sie später wieder („Das Tutorial erneut ansehen“).

## Schritt 8. Ihr Kürzel angeben

Die Karte „Ihr Kürzel“ („Karte 2 von 3“) erscheint. Ein **Kürzel** ist der kleine Code aus drei Buchstaben, der für Sie
steht (Ihr eigener oder einer, den man Ihnen gegeben hat, zum Beispiel `ABC`). Tippen Sie ihn in das Feld „Kürzel“ und
klicken Sie dann auf **Weiter**.

**Sie sollten** unter dem Feld sehen: „Drei Buchstaben, die Ihre Dokumente unterzeichnen. Ohne sie bleiben sie auf diesem
Gerät. Sie können es später einstellen: ⚙ Einstellungen › Identität.“ Sie haben noch kein Kürzel? Lassen Sie das Feld
leer und klicken Sie auf **Weiter**: Nichts geht verloren. Sagt die Karte „Zwei bis fünf Buchstaben oder Ziffern.“, hat
das, was Sie getippt haben, nicht die richtige Form: Tippen Sie es neu.

![Die zweite Karte: das Feld des Kürzels, mit ABC ausgefüllt](img/install_08_card2.de.png)

## Schritt 9. Ihren Heimatflugplatz wählen, dann „Einen Flug vorbereiten“

Die Karte „Ihr Heimatflugplatz“ („Karte 3 von 3“) sagt: „Die Flugplätze und eine Liste von Luftfahrzeugen sind schon da,
ohne Konto: Tippen Sie einen Code oder Namen und wählen Sie aus der Liste.“ Tippen Sie im Feld „Heimatflugplatz“ den
**ICAO-Code** des Flugplatzes, von dem Sie am häufigsten starten (vier Buchstaben, zum Beispiel `LFRN`), und drücken Sie dann die **Tab**-Taste, um das Feld zu verlassen. Sie können auch seinen Namen tippen (`Rennes`) und dann **auf die Zeile klicken**, die in der Liste dazu erscheint.

**Sie sollten** unter dem Feld den Namen des gewählten Flugplatzes sehen, dann einen Satz, der sagt, was
geschieht: „Die Daten von … werden von … heruntergeladen und dann im Hintergrund vorbereitet, ohne Konto.“ Er
sagt, wo die Suite die Daten dieses Landes (seine Flugplätze, seine Lufträume, seine Funkfeuer) holt: auf
öffentlichen Websites, ohne Konto. Die Vorbereitung beginnt von selbst, sobald der Flugplatz gewählt ist: Sie müssen sonst nichts starten. Geben Sie für
dieses Tutorial einen Flugplatz an: Er sagt, welches Land vorzubereiten ist.

![Die dritte Karte: der Flugplatz LFRN gewählt, mit dem Satz über die Daten seines Landes](img/install_09_card3.de.png)

Klicken Sie auf **Einen Flug vorbereiten**. Die Karte geht weg, und die Seite öffnet sich auf **Pilot › Kraftstoff**.

Sagt die Zeile unter dem Feld „Unbekannter Flugplatz: Wählen Sie ihn aus der Liste.“, ist das, was Sie getippt haben,
kein Flugplatz der Liste: Klicken Sie auf eine der vorgeschlagenen Zeilen.

> **Zwischenstand: Die Suite ist offen.** Wenn Sie hier aufhören, geht nichts verloren: Sie sind auf der Seite
> „Kraftstoff und Flugfläche“, bereit, einen Flug aufzunehmen.

## Schritt 10. Ihr Luftfahrzeug wählen

**Sie müssen nichts aufbauen, bevor Sie einen Flug vorbereiten.** Die Flugplätze der Welt, eine Liste von Luftfahrzeugen
und Beispiel-Datenblätter werden mit der Suite geliefert, und der Kraftstoffplan funktioniert sofort. Die
**Luftfahrtbasis** (Lufträume, Luftstraßen und Funkfeuer) füllt sich dann mit Ihren Flügen: Je mehr Sie die Suite
nutzen, desto vollständiger wird sie.

Oben auf der Seite Kraftstoff sagt der Block der Luftfahrtbasis „Luftfahrtbasis wird aufgebaut…“, mit einer
Schaltfläche **Anhalten**: Das ist die Vorbereitung, die Sie gerade gestartet haben; Sie müssen nichts tun, klicken Sie
nicht auf **Anhalten**. Der Block sagt dann „Luftfahrtbasis wird aufgebaut: … von … Ländern…“ (die erste Zahl ist die
der Länder, die schon fertig sind). Die Suite bereitet die Daten Ihres Landes **im Hintergrund** vor: Machen Sie weiter,
die Schritte 10 bis 15 brauchen sie nicht.

Haben Sie die Karte 3 übersprungen, sagt der Block „Luftfahrtbasis auf diesem Rechner noch nicht aufgebaut.“ und bietet
**Meinen Heimatflugplatz angeben** an: Klicken Sie darauf, wählen Sie Ihren Flugplatz und kehren Sie hierher zurück. Ist
Ihr Flugplatz angegeben, konnte die Vorbereitung aber nicht starten, bietet der Block **Meine Basis aktualisieren** an:
Klicken Sie darauf. Sagt er „Die Basis wurde nicht aufgebaut: kein Netz.“ oder „Die Aktualisierung der Basis ist nicht
abgeschlossen.“, fehlt oft die Internetverbindung: Klicken Sie auf **Erneut versuchen**, wenn sie wieder da ist; der
Rest dieser Seite lässt sich ohne die Basis nachvollziehen.

Unter „Flug“ sagt die Zeile unter dem Feld **Luftfahrzeug** „Kein Luftfahrzeug: suchen.“ Klicken Sie ins Feld (es sagt
„Datenblatt, Kennzeichen, Rufzeichen oder Typ“), tippen Sie `C172` und klicken Sie auf die Zeile „C172 — Cessna 172S
Skyhawk SP · Beispiel“. Das ist ein **Beispiel-Datenblatt**: Es wird mit der Suite geliefert, Sie müssen nichts
herunterladen oder aufbauen.

**Sie sollten** die Zeile „Kein Luftfahrzeug: suchen.“ durch das Wort „Beispiel“ unter Ihrem Luftfahrzeug ersetzt sehen.
Die Liste bietet auch „C172 — Cessna 172 Skyhawk · veröffentlichter Typ“ an: Das ist eine Schätzung, kein Datenblatt;
nehmen Sie die Zeile „Beispiel“. Weitere Beispiel-Datenblätter werden mit der Suite geliefert (ein Airbus A319, eine
Robin DR400, ein Hubschrauber H145 …).

![Das Feld des Luftfahrzeugs mit dem gewählten Beispielblatt C172](img/install_10_aircraft.de.png)

## Schritt 11. Die beiden Flugplätze tippen

Tippen Sie unter **Abflug** die vier Buchstaben des Flugplatzes, den Sie verlassen, zum Beispiel `LFRN`. Tippen Sie unter
**Ankunft** den, zu dem Sie fliegen, zum Beispiel `LFRS`.

**Sie sollten** sehen, dass die beiden Felder Ihre Buchstaben behalten, wenn Sie woanders klicken. Ist ein Flugplatz der
Suite unbekannt, kann der nächste Schritt die Route nicht messen: Prüfen Sie die Buchstaben.

## Schritt 12. Eine Flugfläche tippen, dann „Weiter · Route“ anklicken

Tippen Sie unter **Flugfläche (FL)** eine Flugfläche: die Höhe, in der Sie fliegen, in Hundert Fuß. Für ein Leichtflugzeug
ist `060` ein guter erster Versuch. Klicken Sie dann auf **Weiter · Route**.

Ist Ihr Fenster sehr breit, werden die fünf Teile des Flugs auf einer einzigen Seite gezeigt, und es gibt keine
Schaltfläche **Weiter**: Füllen Sie sie von oben nach unten aus und überspringen Sie die Klicks auf „Weiter“ der Schritte
12 bis 15.

**Sie sollten** den Schritt **Route** sehen: ein Feld mit dem Namen „Route (Punkte, Luftstraßen, Flugflächen: LFBO/32L
TOU UN460 NTS/F280 LFRN/28)“, von der Suite schon mit `LFRN LFRS` ausgefüllt (sobald Abflug und Ankunft bekannt sind), und drei **ausgegraute**
Schaltflächen: **Auto**, **A → B berechnen** und **Prüfen**. Sie bleiben aus, solange die Luftfahrtbasis nicht aufgebaut
ist (der Block am Seitenanfang sagt es) und gehen danach von selbst an: Versuchen Sie nicht, sie anzuklicken. Eine berechnete
Route kommt später (siehe „Weiterführendes“).

## Schritt 13. Die direkte Route lesen, dann „Weiter · Wetter“ anklicken

Es gibt nichts zu tippen. Ohne berechnete Route zählt die Suite den Flug auf der Geraden von einem Flugplatz zum anderen:
unter **Auto** sagt die Seite „Ohne Datenbasis wird der Flug auf der Geraden von LFRN nach LFRS gerechnet.“ Das ist eine
**direkte** Route.

**Sie sollten** unter dem Feld die Zeile „55 NM · rechtweisender Kurs 175° · aus der Route“ sehen (diese Zahlen gelten für
LFRN nach LFRS; Ihre hängen von Ihren Flugplätzen ab) und die Falte **Punkte (2)**. Klicken Sie dann auf **Weiter · Wetter**.

## Schritt 14. Das echte Wetter ankreuzen, dann „Weiter · Ergebnis“ anklicken

Kreuzen Sie im Schritt **Wetter**, mit Ihrer Internetverbindung, **Echtes Wetter: Wind entlang der Route** an: Die
Windfelder nehmen den vorhergesagten Wind auf Ihrer Flugfläche. Klicken Sie dann auf **Weiter · Ergebnis**.

**Sie sollten** die Windfelder gefüllt sehen und darunter eine Zeile je Flugplatz der Strecke (sein Wind auf der Bahn,
seine Wolkenuntergrenze, seine Sicht). Füllt sich nichts, haben Sie keine Internetverbindung: Tippen Sie selbst einen
Wind in die Felder oder machen Sie weiter. Ohne Verbindung sagt die Zeile jedes Flugplatzes „kein METAR oder TAF“.

## Schritt 15. Ihr Ergebnis lesen, dann „Weiter · Abflug“ anklicken

Der Schritt **Ergebnis** ist Ihr Kraftstoffplan: der Kraftstoff, der an Bord kommt, die Flugzeit und der Ort, an dem der
Sinkflug beginnt.

**Sie sollten** eine Zeichnung sehen (der Kraftstoff als durchgezogene Linie und die Zeit gestrichelt, für jede
Flugfläche, ein grüner Punkt markiert die wirtschaftlichste) und unten auf dem Bildschirm eine Leiste mit dem
Blockkraftstoff, dem Streckenkraftstoff, der Flugzeit und dem Ort, an dem der Sinkflug beginnt. Lesen Sie sie und klicken
Sie dann auf **Weiter · Abflug**.

## Schritt 16. „Flug starten“ anklicken

Der letzte Schritt gibt eine Zusammenfassung auf einer einzigen Karte. Klicken Sie auf **Flug starten**.

**Sie sollten sehen, wie sich die Karte auf Ihrer direkten Route öffnet.** Was die Karte drumherum zeigt, hängt davon ab,
ob der Aufbau der Daten Ihres Landes (Schritt 9) schon fertig ist:

- **Wenn er fertig ist** (der Block sagt „Luftfahrtbasis aktuell …“), zeigt die Karte die Lufträume, die Flugplätze und
  die Funkfeuer: Das ist Ihre erste Karte.
- **Wenn er nicht fertig ist**, zeigt die Karte nur Ihre Route. Ihr Datenblock sagt „Luftfahrtbasis wird aufgebaut…“
  (oder „Luftfahrtbasis auf diesem Rechner noch nicht aufgebaut.“, wenn Sie die Karte 3 übersprungen haben) und darunter: „Die Karte zeigt nur die Route.“ Warten Sie auf das Ende des Aufbaus; für Ihren Flug
  müssen Sie nichts neu machen.

Der erste Teil ist beendet; der zweite, unten, fügt die Flugplatzkarten hinzu, und „Weiterführendes“ handelt von den
berechneten Routen.

## Zweiter Teil: Ihre Flugplatzkarten sehen

Um auf der Karte die **Karten** der Flugplätze zu sehen (die VAC, die Sichtanflugkarte, eine PDF-Datei), braucht die
Suite die kleinen Programme, die PDF-Dateien lesen. Haben Sie in Schritt 5 zugestimmt, sind sie schon da: weiter
mit Schritt 21. Sonst installiert dieser Teil sie.

## Schritt 17. Den Ordner der Suite öffnen und „installer_bibliotheques“ doppelklicken

Öffnen Sie im **Datei-Explorer** den Ordner der Suite (den aus Schritt 3) und doppelklicken Sie dann auf die Datei
**`installer_bibliotheques.cmd`**.

**Sie sollten** ein schwarzes Fenster sich öffnen sehen. Windows fragt nicht nach dem Passwort des Administrators. Das Fenster schreibt, wo Python liegt, und stellt dann eine Frage: Das ist Schritt 18. Sagt das Fenster, dass Python nicht gefunden wird, doppelklicken Sie zuerst auf `lancer.cmd` (es
bietet an, Python zu installieren) und kehren Sie dann zu diesem Schritt zurück.

## Schritt 18. Die Frage beantworten: die Eingabetaste drücken

Das schwarze Fenster schreibt „Zum Lesen der PDF-Karten (VAC, Verfahren) fehlen Python-Bibliotheken.“ und stellt dann die Frage „Jetzt installieren? [J/n]   (d: Details)“: dieselbe wie in Schritt 5. Diese Frage ist **Ihre Zustimmung** zum Herunterladen: Nichts wird heruntergeladen, bevor Sie Ja sagen. Drücken Sie die **Eingabetaste**.

Um zuerst die Liste der Pakete zu lesen und woher sie kommen, tippen Sie **d** und drücken dann die Eingabetaste: Das Fenster sagt es und stellt die Frage erneut. Zum Ablehnen tippen Sie **n** und drücken dann die Eingabetaste.

**Sie sollten**, nachdem Sie die Eingabetaste gedrückt haben, die Zeile „Gruppe „Lesen von PDF““ gefolgt von der Liste der Pakete sehen, eine Zeile, die sagt, dass die Pakete von `https://pypi.org/simple` kommen (PyPI, der öffentliche Speicher der Python-Programme), dann Zeilen, die vorbeilaufen.

## Schritt 19. Auf „bereit“ warten

Das Fenster zeigt jetzt die Arbeit des Installationsprogramms, mit Zeilen wie „Downloading…“, dann „Successfully
installed…“. **Warten Sie, bis das Fenster schreibt, dass die Gruppe „Lesen von PDF“ bereit ist.** Danach listet es die
Versionen auf, die es sieht.

Stellt das Fenster unter Python 3.11 oder 3.12 eine **zweite Frage**, zur Gruppe „OCR“, wird sie zum Sehen der Karten nicht gebraucht, und sie endet mit `[j/N]`: Drücken Sie nur die **Eingabetaste**, das heißt nein.

**Sie sollten** die Zeile „Gruppe „Lesen von PDF“: bereit.“ sehen, dann den Satz „Läuft der Starter schon, schließen Sie
sein Fenster und starten Sie ihn neu (lancer.cmd unter Windows, lancer.command unter macOS): er liest die Versionen beim
Start der Seite.“ Was das Fenster zu OCR sagt, zählt für dieses Tutorial nicht. Endet das Fenster stattdessen mit einem
Fehler, kopieren Sie, was es sagt, und teilen Sie es uns mit.

## Schritt 20. Eine Taste drücken, dann die Suite neu starten

Unten im schwarzen Fenster steht „Drücken Sie eine beliebige Taste…“: Drücken Sie eine Taste, das Fenster schließt sich.
Schließen Sie jetzt das **erste** schwarze Fenster, das der Suite (das Sie seit Schritt 6 offen gelassen haben).
Doppelklicken Sie dann erneut auf **`lancer.cmd`**.

**Sie sollten** die Suite sich erneut in Ihrem Browser öffnen sehen, auf der Seite, die Sie verlassen hatten.

## Schritt 21. Die Karte Ihres Abflugplatzes öffnen

Suchen Sie auf der Karte im Feld Ihres Flugs **Karten des Flugs**. Öffnen Sie die Falte **Abflug**: Die VAC-Karte des
Flugplatzes ist die erste Zeile. Klicken Sie auf ihren Titel.

**Sie sollten** die Karte in einem neuen Tab Ihres Browsers sich öffnen sehen. Sagt das Feld „VAC-Karten noch nicht auf
diesem Rechner: Öffnen Sie eine, der Launcher behält sie.“, ist das genau das, was Sie gerade getan haben: Die Suite
behält die Karte für das nächste Mal. Kehren Sie zum Tab der Suite zurück.

Gibt es für Ihren Flugplatz keine Kartenzeile, hat die Suite keine Karte für ihn: Sagen Sie uns, für welchen.

## Schritt 22. „Überlagern“ anklicken

Nach einem Moment hat der Starter die Karte gelesen und gefunden, wo sie auf der Erde liegt. Die Zeile der Karte zeigt dann
eine Schaltfläche **Überlagern** (zwei Quadrate übereinander). Klicken Sie darauf.

**Sie sollten** die Karte über der Weltkarte am richtigen Ort sehen, mit einem Regler für ihre Deckkraft. Eine von der
Suite selbst ausgerichtete Karte trägt die Worte „automatische Georeferenzierung, zu prüfen“: Prüfen Sie, dass die Bahn
der Karte auf der Bahn der Karte liegt. **Das ist Ihre Karte auf der Karte.** Sie sind fertig.

![Eine auf die Karte gelegte Karte. Die gelbe Zeichnung ist eine erfundene Beispielkarte: bei Ihnen ist es die echte Karte Ihres Flugplatzes.](img/install_22_laid.de.png)

Kommt die Schaltfläche **Überlagern** nicht, sagt die Zeile den Grund in Worten: Folgen Sie dem, was sie sagt.

## Weiterführendes

- **Berechnete Routen** (eine Route, die den veröffentlichten Flugstrecken folgt, statt einer geraden Linie): Sie
  brauchen zusätzliche Daten, die die Suite nicht von selbst holt. Am Ende des Aufbaus der Daten Ihres Landes listet
  der Block der Basis (oben in **Kraftstoff** und auf der **Karte**) sie unter „Noch von Hand zu übernehmen“ auf: Jede
  Zeile sagt, welche es sind und wie man sie holt. Ohne sie bleiben die vorigen Teile dieser Seite, wie sie sind.
- **Ein Datenblatt von Hand für ein Luftfahrzeug**, mit den Zahlen aus Ihrem Flughandbuch: Es wird in Wartung ›
  Datenblätter angelegt, auf der Stufe Alltag (⚙ Einstellungen).
- **Weitere Luftfahrzeugmuster**, für ein Luftfahrzeug, das in der mitgelieferten Liste fehlt: Wartung › Daten, Gruppe
  „Luftfahrzeuge“, auf der Stufe Vollständig (⚙ Einstellungen). Die Suite lädt dann ihre Beschreibung von diesen Websites
  herunter, und nur von ihnen: doc8643.icao.int, cfapps.icao.int, learningzone.eurocontrol.int, www.wikidata.org, en.wikipedia.org, www.simbrief.com, airframedb.com, www.aviationfanatic.com.
  Sie gibt sich unter ihrem echten Namen zu erkennen und sendet nur das gesuchte Luftfahrzeugmuster.
- **Die PDF-Karten** (VAC- und eAIP-Karten, Bodenpläne, Verfahren), **ein Repository anhängen**, **einen Fehler melden**,
  **die Seiten, die die Suite kontaktiert**, und **das Wetter beim Start abschalten**: Abschnitt 9 der Datei `INSTALL.md` im Ordner der
  Suite (auf Englisch).
- **Ihr Name und Ihre Sprache**: Das Zahnrad oben auf der Seite (**Einstellungen**) enthält Ihr Kürzel und die Sprache
  (die Suite folgt Ihrem Browser); die Schaltfläche „?“ öffnet das Tutorial der ersten Seite wieder („Das Tutorial
  erneut ansehen“).
- **Sie treten einer Fluggesellschaft bei?** Der Link „Sie treten einer Fluggesellschaft bei? Hier beginnen“ steht auf
  der Karte „Ihr Heimatflugplatz“ der ersten Seite und, solange die Basis nicht da ist, unter dem Block der Basis oben in
  **Kraftstoff**.
- **Ihre nächsten Flüge**: Die Schaltfläche „?“ oben auf der Seite öffnet das Handbuch und die kurzen Tutorials, darunter
  „Einen Flug vorbereiten“.
