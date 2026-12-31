# Die Suite unter Windows mit dem Installationsprogramm (.msi) installieren

*[Version française](installation.windows.fr.md) · [English version](installation.windows.en.md) · [Español](installation.windows.es.md) · [Windows, aus der .zip-Datei](installation.de.md) · [Mac und Linux](installation.mac-linux.de.md)*

> **Nicht bestätigt.** Das Installationsprogramm wurde von Testmaschinen bei GitHub installiert, gestartet und wieder entfernt, ohne dass jemand vor dem Bildschirm saß: ein Windows 11 auf einem Arm-Prozessor und ein Windows Server 2025 auf einem Intel- oder AMD-Prozessor, mit einem Administratorkonto. Noch kein Tester ist dieser Seite auf seinem eigenen Computer gefolgt, noch niemand hat in den Fenstern des Installationsprogramms geklickt, und weder ein Windows 11 auf einem Intel- oder AMD-Prozessor noch ein gewöhnliches Konto auf diesem Prozessor wurde ausprobiert. Wenn
> etwas von dem abweicht, was hier steht, sagen Sie uns, was Sie sehen. So sagen Sie es uns: Öffnen Sie in der Suite **Einstellungen**, Gruppe **Über**, „Ein Problem melden“; startet die Suite nicht, gehen Sie auf die Seite des Projekts bei GitHub (die der Download-Seite), öffnen Sie den Reiter **Issues** und klicken Sie auf **New issue**: Dafür brauchen Sie ein GitHub-Konto. Was Sie dort schreiben, ist öffentlich: Schreiben Sie weder ein Passwort noch einen Schlüssel noch einen Pfad Ihres persönlichen Ordners hinein.

Ein **Installationsprogramm** ist eine Datei, die Windows selbst installieren kann, so wie es seine anderen Programme
installiert. Sie entpacken nichts und tippen keinen Befehl: Sie öffnen die Datei, lesen, was in einem Fenster steht, klicken auf eine
Schaltfläche, dann erscheint die Suite im Startmenü.

## Was das Installationsprogramm installiert, und wo

- Die Suite, **nur für Ihr Konto**, ohne Administratorrechte, im Ordner `AppData\Local\Programs\SOG Suite` Ihres
  Kontos. Sie müssen dort nichts tun: Die Suite schreibt nie dorthin.
- Drei Einträge im Startmenü: **SOG Pilot**, **SOG Gesellschaft** und **SOG Wartung**.
- **Was Ihnen gehört** (Ihre Daten, Ihre Einstellungen, Ihre Schlüssel) liegt nicht in diesem Ordner: Die Suite legt
  es in einem anderen Ordner Ihres Kontos ab, `AppData\Local\sog-suite`. Es bleibt dort, wenn die Suite entfernt wird.
- **Python ist nicht im Installationsprogramm.** Die Suite braucht es (Python ist das Programm, in dem sie geschrieben
  ist), Version 3.11 bis 3.14. Fehlt es, wird während der Installation nichts heruntergeladen: Die Frage wird Ihnen
  beim ersten Start gestellt (Schritt 5).

**Jeweils nur ein Konto.** Die Anwendung ist für einen Rechner gemacht, auf dem jeweils nur ein Konto die Suite laufen lässt: Solange sie läuft, kann jedes andere Konto der Maschine ihre lokale Adresse (127.0.0.1) erreichen und lesen oder ändern, was sie bereitstellt. Das ist keine Trennung zwischen Konten.

**Wenn andere Personen ein Konto auf diesem Computer haben.** Beim Test konnte ein anderes gewöhnliches Konto die für Ihr Konto installierte Suite nicht entfernen. Wir haben nicht nachgesehen, was die Liste der Anwendungen von Windows einem anderen Konto zeigt, und kein Administratorkonto ausprobiert. Außerdem notiert Windows selbst den Pfad des Ordners, aus dem Sie das Installationsprogramm geöffnet haben, und die anderen Konten des Computers können diese Notiz lesen; dieser Pfad enthält oft den Namen Ihres Windows-Kontos. Öffnen Sie das Installationsprogramm aus einem Ordner Ihres eigenen Kontos, nie aus einem Ordner, den andere Konten ändern können (Schritt 1).

**Haben Sie die Suite schon aus einer `.zip`-Datei benutzt?** Die vom Installationsprogramm installierte Suite startet
leer, wie bei einer ersten Installation: Sie übernimmt nichts aus Ihrem entpackten Ordner und rührt ihn nicht an. Ihr
Ordner bleibt so benutzbar, wie er ist.

Die Installationsprogramme für Windows und Linux enthalten ein kompiliertes Modul, das die Routenberechnung schneller macht, für Computer mit einem 64-Bit-Prozessor von Intel oder AMD. Es ist eine kompilierte, nicht signierte Datei: Ein Virenschutz kann sie zurückhalten. Ohne dieses Modul berechnet die Suite dieselben Routen, nur langsamer. Unter macOS werden die Routen ohne dieses Modul berechnet.

## Was Sie brauchen

- Einen Computer unter **Windows 11**. Nur Windows 11 und Windows Server 2025 wurden ausprobiert; unter Windows 10 ist nichts belegt.
- **Kein Administratorkennwort**: Das Installationsprogramm verlangt keines.
- Einen **Browser**: das Programm, mit dem man Websites besucht. Die Suite öffnet sich darin. Getestet mit Chrome und
  Edge.
- Eine **Internetverbindung**, um die Datei zu holen, um Python zu installieren, falls es fehlt, und danach für die
  Daten, die die Suite im Lauf Ihrer Flüge herunterlädt. Die Suite selbst startet ohne Verbindung.
- Kein Konto, kein Passwort für die Suite selbst.

## Schritt 1. Die Datei holen und in einem eigenen Ordner behalten

Holen Sie das Installationsprogramm auf [der Download-Seite des Projekts](https://github.com/woyczek/flight_planner/releases): Sein Name beginnt mit `sog-suite` und endet auf `-windows.msi`. Holen Sie es nirgendwo anders her.

Windows notiert den Pfad des Ordners, aus dem das Installationsprogramm geöffnet wird, und die anderen Konten dieses
Computers können diese Notiz lesen (siehe oben). Dieser Pfad enthält oft den Namen Ihres Windows-Kontos: Der Ordner
**Downloads** ist ein solcher Ordner. Öffnen Sie das Installationsprogramm aus einem Ordner Ihres eigenen Kontos, wie
diesem. Legen Sie es nicht in einen Ordner, den andere Konten ändern können (den Ordner, den Windows allen Konten gemeinsam gibt, das
Stammverzeichnis eines Laufwerks, einen freigegebenen Ordner): Das Installationsprogramm ist nicht signiert, und jemand
anderes könnte die Datei dort ersetzen, bevor Sie sie öffnen.

**Sie sollten** die Datei in einem Ordner Ihres Kontos sehen, meistens in **Downloads**.

*Bild folgt: die Datei des Installationsprogramms in ihrem Ordner.*

## Schritt 2. Die Datei öffnen und lesen, was Windows sagt

**Doppelklicken** Sie auf die Datei (zwei schnelle Klicks mit der linken Taste).

**Das Installationsprogramm ist nicht signiert.** Eine Signatur würde beweisen, wer die Datei gemacht hat; hier
gibt es für Sie keinen solchen Beweis. Windows kann deshalb eine Warnung zeigen, die sagt, dass der **Herausgeber
unbekannt** ist, und fragen, ob Sie fortfahren wollen. Diese Warnung ist richtig: Windows wacht über Sie, und Sie
entscheiden. Fahren Sie nur fort, wenn Sie die Datei von der Download-Seite des Projekts haben; beim
geringsten Zweifel lehnen Sie ab und holen die Datei erneut von dieser Seite.

Der Herausgebername, den das Installationsprogramm trägt, „ASR – Aeronautics Software Resources“, ist ebenfalls kein
Beweis: Jede Datei kann diesen Namen tragen.

Wir haben den genauen Wortlaut dieser Warnung nicht festgehalten: Noch niemand hat das Installationsprogramm von Hand
geöffnet. Sagt Windows etwas anderes, sagen Sie uns, was es sagt (wie Sie es uns sagen: oben auf dieser Seite).

**Sie sollten** nach der Warnung von Windows, falls es eine gibt, das Fenster des Installationsprogramms sehen
(Schritt 3).

*Bild folgt: die Warnung von Windows zum unbekannten Herausgeber.*

## Schritt 3. Das Fenster des Installationsprogramms lesen, dann auf „Installieren“ klicken

Bevor es irgendetwas kopiert, öffnet das Installationsprogramm **ein** Fenster, das sagt, was es tun wird. Es ist in
der Sprache Ihres Windows-Kontos geschrieben (Deutsch, Englisch, Französisch oder Spanisch; diese Wahl durch Windows
wurde noch nicht geprüft, das Fenster kann auf Englisch sein). Sie lesen dort:

- was installiert wird: „Dies installiert die SOG-Suite auf diesem Rechner: den Starter und die Seiten, mit drei
  Einträgen im Startmenü“;
- wo: „Sie wird nur für Ihr Konto installiert, ohne Administratorrechte“, mit den Namen der beiden Ordner;
- ob Windows schon ein passendes Python kennt. Kennt es eines: „Python: Auf diesem Rechner ist ein Python 3.11 bis
  3.14 registriert.“ Kennt es keines: „Jetzt wird nichts heruntergeladen.“, und die Frage kommt beim ersten Start
  (Schritt 5);
- dass die Datei nicht signiert ist: „Dieses Installationsprogramm ist nicht signiert: Nichts beweist seine Herkunft
  außer dem Ort, von dem Sie es haben.“

Klicken Sie auf **Installieren**. Die Schaltfläche **Abbrechen** hält alles an: Auf dem Computer wird dann nichts
geändert.

**Sie sollten** ein Fenster sehen, das „Die Dateien der Suite werden kopiert oder entfernt.“ sagt, dann das
Schlussfenster (Schritt 4). Windows sollte Sie nach keinem Administratorkennwort fragen.

**Wenn das Fenster sagt** „Eine neuere Version von SOG Suite ist für dieses Konto bereits installiert. Nichts wird
geändert.“: Sie haben schon eine neuere Suite als diese Datei. Es gibt nichts zu tun.

*Bild folgt: das erste Fenster des Installationsprogramms.*

## Schritt 4. Auf „Fertig“ klicken

Das Schlussfenster sagt „Die Suite ist installiert.“, nennt noch einmal die drei Einträge des Startmenüs und sagt, wie
man die Suite beendet und wie man sie entfernt. Klicken Sie auf **Fertig**.

**Sie sollten** im Startmenü, wenn Sie „SOG“ tippen, die drei Einträge **SOG Pilot**, **SOG Gesellschaft** und
**SOG Wartung** sehen. War das Fenster des Installationsprogramms auf Englisch, heißen sie **SOG Pilot**,
**SOG Company** und **SOG Maintenance**.

**Wenn das Fenster sagt** „Die Installation wurde vor ihrem Ende abgebrochen. Was kopiert worden war, wurde wieder
entfernt: Die Suite ist nicht installiert.“: Auf dem Computer ist nichts geblieben. Sagen Sie uns, was Sie gesehen
haben.

*Bild folgt: das Schlussfenster und die drei Einträge im Startmenü.*

## Schritt 5. Die Suite aus dem Startmenü starten

Öffnen Sie das Startmenü, tippen Sie „SOG“ und klicken Sie auf **SOG Pilot**.

Ein schwarzes Fenster mit weißem Text öffnet sich: Der **Starter**, das kleine Programm, das die Suite für Sie
startet, schreibt dort, was er tut (auf Französisch, außer der Frage zu Python, die in den vier Sprachen zugleich geschrieben ist: Lesen Sie die in Ihrer Sprache). **Dieses Fenster zu schließen beendet die Suite.** Sie können es
minimieren. Eine andere Art, sie zu beenden, ohne dieses Fenster anzufassen: Öffnen Sie in der Suite **Einstellungen**,
dann **Verwaltung**, dann **Suite beenden**; klicken Sie auf die Schaltfläche **Suite beenden** und bestätigen Sie.

**Wenn das schwarze Fenster eine Frage stellt**, stellt es sie, bevor es irgendetwas installiert. Sie antworten ihm mit der Tastatur: Die **Eingabetaste** allein heißt ja (das ist der große Buchstabe in `[J/n]`); **n** und dann die **Eingabetaste** heißt nein; **d** und dann die **Eingabetaste** lässt das Fenster sagen, was installiert würde und woher es käme, dann kommt die Frage wieder. Ohne Antwort innerhalb von zwei Minuten wird nichts installiert.

- **Python fehlt**: Das Fenster schreibt „Python fehlt auf diesem Rechner oder ist zu alt: Die Suite braucht es.“, dann „Jetzt mit winget (Microsoft) installieren? [J/n]  (d: Details)“. Drücken Sie die **Eingabetaste**, installiert Windows Python für Sie, nur für Ihr Konto; der Befehl akzeptiert dann für Sie die Vereinbarungen von Microsoft und des Pakets (tippen Sie **d**, um ihn vorher zu lesen).
  Antworten Sie nein, schreibt das Fenster „Es wurde nichts installiert.“ und sagt, wo Sie Python
  selbst holen können (python.org; kreuzen Sie in dessen Installationsprogramm das Kästchen „Add python.exe to PATH“
  an), dann wiederholen Sie diesen Schritt.
- **PDF-Dateien lesen**: Schritt 5 der [Windows-Seite](installation.de.md) sagt, was die Frage anbietet und was Sie
  antworten.

**Ist Ihr Python neuer als die Version 3.14**, startet die Suite trotzdem, und das schwarze Fenster sagt es selbst, auf
Französisch: „n'est pas encore pris en charge : la suite démarre, mais l'OCR des constructeurs de poste ne s'y installe
pas“, nach der Nummer Ihrer Version (diese Version wird noch nicht unterstützt: Die Suite startet, aber die OCR lässt
sich darauf nicht installieren). OCR ist das Lesen von Text in einem Bild; der Rest der Suite funktioniert.

**Sie sollten** in den letzten Zeilen „Suite servie sur http://127.0.0.1:8000/“ und dann „Laissez cette fenêtre ouverte
pendant l’utilisation“ sehen. Ihr Browser öffnet sich von selbst auf einer Seite Ihres eigenen Computers.

Die beiden anderen Einträge des Menüs öffnen dieselbe Suite in einer anderen Anwendung: **SOG Gesellschaft** (die
Missionen, das Register, die Flotte) und **SOG Wartung** (die Daten, die Datenbanken und die Einstellungen der Suite
auf diesem Rechner).

*Bild folgt: das schwarze Fenster des Starters mit seinen letzten Zeilen.*

## Der Rest

Machen Sie mit **Schritt 7** der [Windows-Seite](installation.de.md) weiter: Von der ersten Seite der Suite bis zu Ihrem
ersten Flug ist alles gleich. Der zweite Teil jener Seite (Ihre Flugplatzkarten sehen, was das Installieren von
Bibliotheken verlangt) ist für eine mit dem Installationsprogramm installierte Suite noch nicht beschrieben: Fragen Sie
uns (wie Sie es uns sagen: oben auf dieser Seite).

## Aktualisieren

Wenn ein neueres Installationsprogramm angeboten wird: Beenden Sie die Suite (Schritt 5), holen Sie die neue Datei,
dann wiederholen Sie die Schritte 1 bis 4. Das neue Installationsprogramm ersetzt die alte Version durch die neue. Was
Ihnen gehört, wird nicht berührt: Es liegt im anderen Ordner Ihres Kontos, nicht im Ordner der Suite.

Zur Prüfung starten Sie die Suite, öffnen **Einstellungen**, dann die Gruppe **Über**. **Sie sollten** eine Zeile sehen,
die **Version** sagt, gefolgt von der Nummer der neuen Version und ihrem Datum.

**Öffnen Sie versehentlich ein Installationsprogramm, das älter ist** als die schon installierte Suite, verweigert es die Installation und ändert
nichts: Schritt 3 nennt den Satz, den es zeigt.

*Von der Testmaschine ausprobiert, ohne dass jemand vor dem Bildschirm saß: Ein neueres Installationsprogramm hat das
alte ersetzt, was Ihnen gehört, blieb unverändert, und die Suite ist wieder gestartet; ein älteres Installationsprogramm
wurde abgelehnt. Das Fenster, das Windows während des Ersetzens zeigt, und das der Ablehnung hat noch niemand gesehen.*

## Die Suite entfernen

Beenden Sie die Suite (Schritt 5). Windows führt sie in seiner Liste der Anwendungen unter dem Namen
„SOG Suite“: Von dort wird sie entfernt. Den genauen Weg zu dieser Liste und das Wort der Schaltfläche haben wir auf
keinem Bildschirm gelesen: Diese Seite nennt sie, sobald sie gelesen wurden.

**Sie sollten** die drei „SOG“-Einträge aus dem Startmenü verschwinden sehen, und den Ordner der Suite ebenfalls.
Python bleibt, falls es für die Suite installiert wurde: Andere Programme können es benutzen.

**Was Ihnen gehört, bleibt ebenfalls**, im Ordner `AppData\Local\sog-suite` Ihres Kontos: Das Entfernen der Suite
löscht es nie. Installieren Sie die Suite neu, findet sie es wieder. Um alles zu löschen, löschen Sie diesen Ordner
selbst.

*Noch nicht von Hand ausprobiert: Die Testmaschine entfernt die Suite mit einem Windows-Befehl, ohne über diese
Liste zu gehen.*
