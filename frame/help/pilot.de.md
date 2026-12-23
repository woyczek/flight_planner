<!-- Fichier produit par frame/help/build_help.py : ne pas le modifier, modifier les sources (modules/<id>/help/). -->

# Pilot — Handbuch

Die App Pilot vereint die Werkzeuge, um einen Flug vorzubereiten und zu verfolgen: Kraftstoff und Flugfläche, Karte,
Bericht, meine Flüge, Übergabe an die Website der Fluggesellschaft. Sie funktioniert auf einem Telefon wie auf einem
Computer, mit oder ohne Netz.

## Erster Start

- **Die Verben.** Auf einem Telefon bietet die untere Leiste fünf Einträge: Vorbereiten, Karte, Wetter, Bericht, Flüge.
  Tippen Sie einen bereits gewählten Reiter, der mehrere Bildschirme bündelt, noch einmal an: Darüber öffnet sich eine kleine
  Liste (Vorbereiten: Kraftstoff und Leistungsdatenblätter). Auf einem Bildschirm ist jedes Werkzeug ein Verb der linken
  Spalte. Die Adresse eines Werkzeugs (`#fuel`, `#report`…) genügt, um zu ihm zurückzukehren. Die Einstellungen sind die
  Schaltfläche ⚙ der Kopfzeile. Der Name der Anwendung oben links öffnet die Liste der Anwendungen: Pilot, Gesellschaft (die Missionen der Fluggesellschaft) und, auf der Stufe Vollständig,
  Wartung (dasselbe Flugzeug in Rot); ein Tippen wechselt dorthin.
- **Die Demo ansehen.** Auf der ersten Karte des Tutorials legt „Die Demo ansehen“ einen Beispielflug (von Toulouse nach Bordeaux) als laufenden Flug dieses Geräts an und öffnet Treibstoff darauf: die Berechnung, die Karte und das Profil, ohne Konto und ohne Einstellung. Dieser Flug bleibt auf diesem Gerät: Er wird nie gesendet, und ein Flug, der aus dem Depot ankommt, ersetzt ihn. „Neuer Flug“ löscht ihn. Das Tutorial ist nicht beendet: Es kommt beim nächsten Start zurück.
- **Ihre Identität.** Stellen Sie unter ⚙ Einstellungen Ihr Kürzel und Ihre IVAO-, VATSIM- und SimBrief-IDs ein: Die
  Werkzeuge nutzen sie zum Vorausfüllen.
- **Die Stufe.** Ebenfalls in den Einstellungen wählt „Stufe“, was das Menü zeigt: Einstieg, Alltag oder Vollständig.
  Ein ausgeblendetes Werkzeug bleibt über seine Adresse erreichbar.
- **Die Hilfe.** Jedes Werkzeug hat unter seinem Inhalt einen eingeklappten Bereich „So geht’s“; die Schaltfläche ? der Kopfzeile (auf
  einem Telefon wie auf einem Bildschirm) öffnet dieses Handbuch beim Kapitel des Bildschirms, auf dem Sie sind.
- **Der Status auf der Schaltfläche ⚙.** In der Kopfzeile trägt die Schaltfläche ⚙ einen Punkt: grün, wenn etwas auf Sie
  wartet (ein gestarteter Flug, ein zu schreibender Bericht), orange (auf einem Telefon), wenn etwas Aufmerksamkeit braucht:
  kein Kürzel, ausstehende Schreibvorgänge, Konflikte, ein Synchronisationsfehler, offline. Die Einstellungen öffnen sich mit
  dem Block „Status“, der die Einzelheiten nennt: der laufende Flug (antippen, um zur Karte zu gehen), die noch zu
  schreibenden Berichte zu Ihren vergangenen Flügen (antippen, um den vorausgefüllten Bericht zu öffnen), das fehlende Kürzel
  (antippen, um es einzustellen), der Zustand der Daten (letzte Synchronisation, ausstehende Schreibvorgänge, genutzter
  Austauschweg), die Luftfahrtdatenbank, solange sie nicht bereit ist, der Starter, „Offline“, wenn kein Netz da ist, der verbrauchte Anteil des 24-Stunden-Wetterkontingents (Open-Meteo-Vorhersagen), das Ende des AIRAC-Zyklus, wenn die veröffentlichte Luftfahrtdatenbank oder die Verfahren hinter
  dem gültigen Zyklus zurückliegen, und
  auf einem Telefon die Quelle der Position während eines Flugs. Auf einem Telefon besteht die Kopfzeile nur aus Name,
  Schaltfläche ? und Schaltfläche ⚙. Verschwindet der Starter des Arbeitsplatzes, während die Seite offen ist, sagt es eine Meldung einmal („Starter antwortet nicht“), und bei seiner Rückkehr „Der Starter antwortet wieder.“.
- **Vollbild.** Auf der Karte (Werkzeuge mit fester Ansicht) blendet eine runde Schaltfläche am Ende der Schaltflächenspalte
  über der Karte die Kopfzeile und die untere Leiste aus, damit die Karte den ganzen Platz hat; dieselbe Schaltfläche oder Esc bringen sie zurück.
- **Telefon im Querformat.** Seitlich gedreht, legt das Telefon die untere Leiste als Symbolleiste an den linken Rand (dieselben
  fünf Einträge; ein zweites Tippen auf Vorbereiten öffnet seine Werkzeuge rechts neben der Leiste), behält die Kopfzeile, stellt
  den Datenblock der Karte als Spalte nach rechts (die erste Zeile antippen oder nach links ziehen, um sie zu verbreitern oder
  zu verschmälern) und gibt der Karte die ganze verbleibende Höhe. Im Vollbild bleibt die Spalte.

## Daten und Synchronisation

- **Position und Spur des Flugs.** Bei der Nutzung „mit mehreren“ werden die tatsächliche Position und die Spur Ihres laufenden
  Flugs (ein Punkt je Seemeile oder je Minute, auf etwa 100 m genau) mit der Gruppe geteilt und bleiben in der Historie des
  Repositorys; sie gehen nie ohne Ihr Zutun an einen externen Dienst.
- **Zuerst offline.** Alles, was Sie tun, bleibt auf dem Gerät und funktioniert ohne Netz.
- **Allein auf diesem Gerät.** Ist in den Einstellungen kein Austausch angekreuzt, geht nichts anderswohin: Exportieren
  Sie ab und zu die Sicherung des Geräts (eine Datei), sie ist die einzige Kopie.
- **Mehrere Geräte oder mehrere Nutzer.** Kreuzen Sie die Nutzung in den Einstellungen an und stellen Sie den Zugang ein
  (GitHub-Repository und persönliches Token oder der Starter eines Rechners). Ihre Änderungen gehen gemeinsam bei der
  Synchronisation hinaus: beim Start, alle 10 Minuten online oder über die Statusschaltfläche oben am Bildschirm.
- **Konflikte.** Eine hier und anderswo gleichzeitig geänderte Datei behält ihre neueste Version; die andere bleibt
  einsehbar (Statusschaltfläche, dann „Konflikte“) und kann zurückgenommen werden; „Gesehen“ nimmt einen Konflikt aus der Liste und
  der Zählung, „Alle als gesehen markieren“ tut das für alle auf einmal.
- **Der Starter fragt, bevor er etwas Löschendes sendet.** Auf dem Rechner des Starters hält ein Durchgang an und fragt Sie, wenn er das **Löschen** einer verfolgten Datei oder **mehr als zwanzig von Hand geänderte Dateien** senden würde: Ein Fenster listet die Dateien auf, mit „Senden“ (sie gehen an alle Piloten, auch die Löschungen), „Wie im Repository wiederherstellen“ (die verfolgten Dateien erhalten ihren Stand im Repository zurück; eine neue Datei wird nie gelöscht) oder „Später“ (nichts wird gesendet, die Liste wird erst wieder gefragt, wenn sie sich ändert). Hinzufügungen und Änderungen gehen wie bisher von allein. Unter den drei Schaltflächen setzt „Alles verwerfen und das Repository übernehmen“ alle verfolgten Dateien wie im Repository zurück, nachdem es Ihnen gezeigt hat, was verloren ginge; es löscht oder überschreibt nie eine nicht verfolgte Datei, und der alte Stand bleibt im lokalen Repository des Rechners erhalten. Ein gekoppeltes Gerät wird nie gefragt: die Antwort gehört dem Rechner. „Wie im Repository wiederherstellen“ sichert Ihre Änderungen zuvor im lokalen Repository des Rechners. Bei der Geste „Synchronisieren“ löst auch der Neuaufbau einer ganzen Zone der Luftfahrtdatenbank (mehr als zwanzig Dateien) die Frage aus.

## Ein Problem melden oder einen Wunsch äußern

In der Hilfe unter „Ein Problem melden oder einen Wunsch äußern“: Wählen Sie eine Art (Fehler, Regression, Ergonomie, Leistung, Wunsch), schreiben Sie einen Titel und was passiert ist (5.000 Zeichen); der Bildschirm, von dem Sie kamen, die Größe, das Design, die Sprache und die Version werden automatisch vermerkt (nie Flugdaten oder Schlüssel) und lassen sich abwählen. Auf dem Rechner der Ergonomie wird die Meldung sofort in die Meldungsdatei der Suite geschrieben, mit bis zu drei Screenshots (sie bleiben auf diesem Rechner, nichts wird veröffentlicht); auf jedem anderen Gerät geht sie mit dem nächsten gebündelten Versand an das Repository der Gesellschaft, ohne E-Mail. Auf einem Gerät ohne Launcher (Telefon, veröffentlichte Seite) lassen sich bis zu drei Fotos oder Screenshots auswählen oder einfügen (Strg+V; der Satz dazu wird auf einem Touchscreen nicht gezeigt): Jedes erscheint vor dem Senden als Vorschaubild mit „×“, ein viertes wird nicht angehängt und eine Benachrichtigung sagt es, und jedes Foto wird auf dem Gerät verkleinert (1 600 px, GPS-Position entfernt), bevor es ins Repository geht, lesbar für die Piloten der Gesellschaft. Antwortet der Launcher eines Rechners nicht oder ist er zu alt, bleibt die Schaltfläche „Dateien auswählen…“ sichtbar, ausgeschaltet, mit ihrer Ursache. Ein Tippen oder Klick auf das Vorschaubild eines angehängten Screenshots, oder auf dem Rechner auf das Foto eines Piloten, öffnet es groß (nie über seine wirkliche Größe hinaus); „×“, Esc oder ein Tippen daneben schließt es. „Meine Meldungen“ unter dem Formular ist die Liste: ein einziges Suchfeld (Akzente und Großschreibung egal, jedes Wort als Anfang eines Wortes; gefundene Wörter werden hervorgehoben), dann auf dem Rechner der Ergonomie die Gruppen Jetzt, Danach, Später und Einzuordnen, je sieben Zeilen („Die nächsten n zeigen“ für den Rest); die Suche zeigt dort auch die passenden Karten des Fahrplans mit der Zahl der verknüpften Meldungen. Eine Zeile nennt die Art, den Titel, den Zustand in Worten, farbig, wenn er etwas sagt („Karte SOG-nnnn“ blau, „Erledigt · SOG-nnnn“ grün, „Abgelehnt“ rot; „gesendet“, „von der Ergonomie gelesen“ oder „Ohne Karte“ bleiben neutral; auf dem Rechner ist eine Meldung „nicht gesendet“ gelb: sie geht beim nächsten Öffnen dieses Bildschirms; eine noch zu übernehmende Pilotenmeldung sagt gelb „zu prüfen“), das Datum, den Bildschirm und die Priorität. Eine Zeile öffnet die Meldung im selben Bildschirm („← Meine Meldungen“ oder Zurück im Browser führen zur Liste, der Entwurf des Formulars bleibt erhalten): der vermerkte Kontext, der Text, die verknüpfte Karte („Im Fahrplan öffnen“) und die Antwort der Ergonomie; auf dem Rechner die Priorität — die Schwere (Blockierend, Störend, Geringfügig) und die Häufigkeit (Immer, Oft, Selten), Ihre eigene Wahl, aus der die Gruppe folgt: Jetzt = Blockierend, oder Störend und Immer; Danach = Störend und Oft, oder Geringfügig und Immer; Später = der Rest — und die Kommentare (5 000 Zeichen, „Hinzufügen“). Ein Pilot sieht die letzten zehn Meldungen dieses Geräts, ihren Zustand, die verknüpfte Karte und die Antwort, ohne Priorität und ohne Kommentar. Ohne Zugriff bleibt die Meldung auf dem Gerät („nicht gesendet“) und geht, sobald der Zugriff zurück ist.

<!-- chapter: fuel -->
# Kraftstoff und Flugfläche

Den Kraftstoff eines Flugs vorbereiten und seine Flugfläche wählen: ein Luftfahrzeug, eine Route, eine Flugfläche, und
die Berechnung steht — Rollen, Streckenkraftstoff, Reserve, Blockkraftstoff, Flugzeit und Sinkflugbeginn.

![Die Kraftstoffberechnung: das Ergebnis in Schritt 4, mit Blockkraftstoff, Streckenverbrauch, Zeit und Beginn des Sinkflugs](manual/img/fuel-quote.de.png)

## So geht’s

<a id="fuel-quote"></a>Die Vorbereitung folgt fünf Schritten, in der Reihenfolge, in der man einen Flug vorbereitet:
**1 Flug, 2 Route, 3 Wetter, 4 Ergebnis, 5 Abflug**. Auf einem Telefon zeigt die obere Leiste jeweils einen Schritt
(tippen Sie auf eine Nummer, um dorthin zu gehen, „Weiter“ unten in jedem Schritt); auf einem breiten Bildschirm stehen
die fünf Schritte untereinander. Bei jeder Änderung wird alles neu berechnet: Korrigieren Sie die Route, und Wetter,
Berechnung und Wind folgen, ohne dass eine Schaltfläche zu drücken ist. Das Ergebnis (Blockkraftstoff,
Streckenkraftstoff, Zeit, Sinkflugbeginn) bleibt bei jedem Schritt unten im Bildschirm sichtbar, mit der Herkunft des
Winds („Wind: METAR LFRS“, „Wind: ICON-Vorhersage FL060“, „Wind eingegeben“). Auf einem Telefon braucht diese Leiste drei Zeilen: den Kontext
(„FA50 · F-GXXX · Block · FL060→090→110→070 · Wind ARPEGE FL060“: zuerst das Luftfahrzeug der Berechnung, „Typschätzung“, wenn kein Datenblatt dient, und ein Tippen darauf öffnet die Wahl des Luftfahrzeugs; dann die Kraftstoffeinheit, „lb · lb/h“; vollständig beim Berühren der Zeile), den Blockkraftstoff, dann drei Kacheln
„Strecke“, „Zeit“ und „TOD“ (Sinkflugbeginn). Der Bildschirm öffnet sich immer mit dem Reiter „Berechnung“; die Datenblätter
öffnen sich über den Reiter „Datenblätter“. Ein ✓ markiert einen ausgefüllten Schritt.
Flugflächen werden überall gleich geschrieben: als FL ab 5000 ft (FL060), darunter in Fuß (3500 ft).

**Der Einsatz.** Ein aus einem Einsatz vorbereiteter Flug trägt oben im Bildschirm den Chip „Einsatz <ID>“: er öffnet das Einsatzblatt über dem Schritt (zuerst die Risiken, dann Zusammenfassung, Ziele, Teams und Zonen, jede auf der Karte), ohne den Schritt zu verlassen; das Kreuz schließt es.

**Von der Mission vorgegebene Punkte.** Treffpunkte, Ziel und Quelle (Wasseraufnahme) einer Mission sind vorgegebene Punkte der Route: In der Punkteliste tragen sie „von der Mission vorgegeben“ und lassen sich weder nach oben oder unten schieben noch entfernen; verliert der Routentext einen davon, wird er beim Verlassen des Feldes wieder eingesetzt. Die anderen Punkte (Transit) gehören Ihnen: Fügen Sie Ihre eigenen frei dazwischen ein oder entfernen Sie sie.

**Neuer Flug.** Die Schaltfläche „Neuer Flug“ oben im Bildschirm löscht den vorbereiteten Flug (Abflug, Ankunft, Strecke, Verfahren, Flugfläche, OFP), nach einer Frage, wenn er schon etwas enthält oder gestartet ist; das Luftfahrzeug bleibt. Ein Flugplatz, der durch einen mehr als 150 NM entfernten ersetzt wird, oder geänderter Abflug und Ankunft ergeben ebenfalls ein neues Paar: Strecke, Verfahren und OFP des vorigen Flugs werden gelöscht, und der Bildschirm sagt es. Ein naher Flugplatz (eine Korrektur) ersetzt nur den alten in der Strecke.

<a id="fuel-step-1"></a>**1 Flug.** Das Luftfahrzeug steht am Anfang des Schritts: ohne es wird nichts berechnet. Abflug, Ankunft und Ausweichflugplatz (ICAO-Codes), das Flugdatum, wenn Sie die Vorhersage (TAF) statt der
Beobachtung wollen, das Luftfahrzeug und die Reiseflugfläche (FL); „Auto“ neben der Flugfläche nimmt unter den Flugflächen der Halbkreisregel (bis zur Dienstgipfelhöhe des Datenblatts) die mit dem geringsten Verbrauch auf der Route, zeigt „auto“ und die Flugzeit unter dem Feld und folgt, wenn sich Route, Luftfahrzeug oder Wind ändern — bis Sie eine Flugfläche eingeben. Ist „Auto“ aus, sagt die Zeile unter der Flugfläche, warum: ohne Datenblatt des Luftfahrzeugs (eine Typschätzung) öffnet „Datenblatt anlegen“ seine Erstellung; fehlt einem vorhandenen Datenblatt ein Feld (die wahre Reisegeschwindigkeit, der Reiseflugverbrauch), nennt der Satz dieses Feld so, wie der Datenblatt-Bildschirm es schreibt, und „Datenblatt ergänzen“ öffnet dieses Datenblatt dort. Die Berechnung tut dasselbe, wenn eines davon fehlt. Keine Geschwindigkeit wird erfunden: ohne gelesene wahre Fluggeschwindigkeit (Datenblatt, Tabelle, Katalog, SimBrief, Schätzung) gibt es weder Berechnung noch Flugzeit; der Navigationsplan behält Distanzen und Kurse, seine Zeiten „—“, und die ICAO-Meldung wird nicht kopiert, solange die Geschwindigkeit fehlt. Unter jedem Code gibt eine feste Zeile den Namen des Flugplatzes zur Kontrolle an („LFPO — Paris-Orly“; „unbekannt“, wenn der Code zu nichts passt). „⇄“ zwischen Abflug und Ankunft tauscht beide: Das ist ein neues Flugplatzpaar, Strecke, Verfahren und OFP des Hinflugs werden gelöscht. Ab zwei Zeichen, einem Code, dem Anfang eines Namens, einer Stadt oder einem Land („LFP“, „orly“, „stockholm“, „schweden“, „usa“), schlägt das Feld höchstens sieben Flugplätze vor: ↑ ↓ zum Wählen, Eingabe zum Bestätigen, Esc zum Schließen oder ein Antippen; die Liste schließt sich, wenn Sie das Feld verlassen, und den ganzen Code von Hand zu tippen funktioniert immer. Auch ein Hubschrauberlandeplatz wird gefunden, über seinen Listencode („LF418“) oder seinen Namen. Der Name kann ganz getippt werden („toulouse“): nur ein gewählter oder getippter Code kommt in die Route, und ein ohne Wahl verlassenes Feld kehrt zum gespeicherten Flugplatz zurück. Das Flugdatum (in der Ortszeit des Geräts eingegeben) ist ein einziger Wert, im aktuellen Flug gespeichert: Das Wetter der Kalkulation (TAF der Flugplätze, Höhenwinde und -temperaturen) wird für dieses Datum gelesen, die ETA der Karte geht davon aus, solange der Flug nicht gestartet ist, und der Schieberegler von Wetter geht von ihm aus; leer heißt jetzt. Das Luftfahrzeug passt auf eine Zeile: das gewählte
Luftfahrzeug, sein Kennzeichen, sein Rufzeichen und woher es stammt. Ein neuer Flug übernimmt das zuletzt auf diesem Gerät
gewählte Luftfahrzeug; ohne Wahl wartet die Kalkulation. „Wechseln“ direkt nach dem Luftfahrzeug öffnet die Suche (das zuletzt gewählte zuerst): Tippen Sie ein
Datenblatt, ein Kennzeichen, ein Rufzeichen oder einen Typ. Die Ergebnisse kommen in dieser Reihenfolge: Ihre
Leistungsdatenblätter, die Luftfahrzeuge der Fluggesellschaft (ihre Flotte, dann die aus ihrem Flugbuch bekannten), die
veröffentlichten Typen und zuletzt der Code so, wie er getippt wurde. Ein Luftfahrzeug der Fluggesellschaft nimmt sein
eigenes Datenblatt, wenn es eines hat, sonst das seines Typs, sonst eine Schätzung des Typs — die Berechnung markiert es
dann „ungefähr“. Das gewählte Kennzeichen und Rufzeichen begleiten den Flug bis zum Bericht. Die Zeile „Reiseflug“ sagt,
woher der Verbrauch stammt; aus der Drehzahl-/Verbrauchstabelle des Datenblatts gelesen, nennt sie die zwei Drehzahlzeilen und, wenn die Tabelle mehrere Höhen hat, die zwei Kurven, zwischen denen die Flughöhe interpoliert wird („2400 U/min zwischen 2300 und 2500 U/min, zwischen den Kurven 4000 und 8000 ft“). Die Tabelle zählt nur, wenn zwei ihrer Zeilen mit Verbrauch die Reiseflugdrehzahl einrahmen (oder eine Zeile bei dieser Drehzahl liegt): sonst zählt der im Datenblatt eingegebene Reiseverbrauch, nie die nächste Zeile verlängert.

Neben dem Datum legt die Uhr „+30“ den Flug 30 Min. in die Zukunft (auf 5 Min. gerundet; jedes Tippen fügt 30 Min.
hinzu), und „Jetzt“ kehrt zur aktuellen Uhrzeit zurück: Flugplatzwetter (die TAF, wenn sie diese Uhrzeit abdeckt) und
Höhenwinde werden sofort neu gelesen.

<a id="fuel-theme"></a>**Familie und Serie.** Unter dem Datum sagen „Familie“ und „Serie“, was Sie vorhaben: ein Fracht-, Passagier- oder Erprobungsflug, eine SAR-Mission… Sie sind freiwillig, werden von der vorbereiteten Mission ausgefüllt und bieten nur die Familien Ihrer Gesellschaft an (eine kommerzielle Gesellschaft: CAT · Gewerblicher Luftverkehr). Der Bericht übernimmt sie und kann sie ändern: hier vergessen, dort gewählt.

<a id="fuel-step-2"></a>**2 Route.** Tippen Sie die Route in das stets sichtbare Feld „Route“ (die Eingabetaste bestätigt sie): die Punkte, die Ein Direktabschnitt wird nach Kompass geflogen: Seine Distanz und sein Kurs sind die der Loxodrome, der geraden Linie der Karte. Ist ein Direktabschnitt nach Kompass mehr als 2 % länger als der Großkreis (eine lange Strecke in einem einzigen Abschnitt), sagt es eine Zeile unter der Route: Fügen Sie Zwischenpunkte hinzu, zum Beispiel mit „A → B berechnen“. Jeder Punkt der Liste kann eine Zeit im Gebiet tragen (⏱, in Minuten): Die Berechnung zählt sie, eine Zeile je Punkt, mit dem Warteverbrauch des Datenblatts (sonst mit dem Reiseflug in der Höhe des Punkts), und die Zeiten der folgenden Punkte verschieben sich entsprechend. Aus einem Einsatz vorbereitet, wird die Zeit im Gebiet seiner Punkte übernommen; ein Bereich („5 bis 40 min“) zählt standardmäßig sein Maximum, und Sie ändern den Wert; eine anders geschriebene Dauer wird gemeldet („Dauer nicht gelesen“).
Luftstraßen und die Flugflächen, wie in einem Flugplan („LFBO/32L TOU UN460 NTS/F280 LFRN/28“). Sie können dort auch einen
ICAO-Flugplan oder die Liste eines OFP einfügen. Wenn Sie das Feld verlassen, wird die Route bereinigt: in
Großbuchstaben auf einer Zeile, ohne DCT und ohne Geschwindigkeits-Flugflächen-Gruppen, Abflug und Ankunft an den Enden,
ein Flugflächenwechsel als „/F280“ nach dem Punkt, an dem er beginnt. Luftstraßen bleiben geschrieben (die Berechnung
folgt den Punkten). Unbekannte Punkte bleiben an ihrer Stelle und werden direkt darunter gemeldet; Koordinaten schreibt
man nach ICAO-Art („4530N00030E“). Die nächste Zeile gibt Entfernung und rechtweisenden Kurs an und woher sie stammen
(die Route, der SimBrief-OFP). Lässt sich die Route nicht auflösen, öffnet „Von Hand eingeben“ die beiden Felder. Mit
eingestellter SimBrief-ID (⚙) übernimmt „Letzter SimBrief-OFP“ Route, Flugfläche, mittleren Wind und Luftfahrzeug Ihres
letzten Plans auf einmal.

<a id="fuel-fpl"></a>**Für Eurocontrol kopieren.** Im Schritt Route kopiert „Für Eurocontrol kopieren“ den Flugplan des Flugs im ICAO-Format, bereit zum Einfügen in die Validierung von Eurocontrol; nichts geht über das Netz, Sie fügen ihn selbst ein. Die Falte „ICAO-Flugplan (Durchsicht)“ zeigt ihn: die Route ist dort umgewandelt (ohne die Flugplätze, „DCT“ zwischen zwei Punkten außerhalb einer Luftstraße, „54/50“ als „54N050W“ geschrieben, eine Geschwindigkeits-Flugflächen-Gruppe am Anfang und bei jedem Flugflächenwechsel, nie zweimal dieselbe, ihre Flugfläche in Zehnerschritten („F205“ als „F200“ geschrieben, und die Falte sagt es); eine STAR folgt ihrem Eintrittspunkt ohne „DCT“; nie ein Bindestrich: ein Abschnitt, den die Quelle nach zwei mit Bindestrich verbundenen Luftstraßen benennt, dieselbe Strecke, wird mit dem ersten Bezeichner geschrieben, und die Falte sagt es). Der Text dient der Prüfung der Route: die Kennung ist standardmäßig neutral („CHECK01“, ein Feld ändert sie, nur für die Seite behalten) und die Ausrüstung ist angenommen (SDGRWY/S, PBN/B2D2, ohne Datenlink: ein CPDLC-Fehler kann bleiben). Der Abflug ist die Zeit des Flugs, sonst jetzt, auf die nächsten fünf Minuten aufgerundet, gesagt. Keine SID oder STAR wird erfunden: ohne Verfahren sagt die Falte, dass Eurocontrol die Direktverbindung beurteilt; NAT-Routen, nordamerikanische Strecken und Punkte des Nordatlantiks werden als von Eurocontrol nicht geprüft genannt. Eine Nachricht, deren Form scheitert (Flugplatz, Flugfläche, Geschwindigkeit, leere Route, Routenelement nicht in ICAO-Form, genannt…), wird nicht kopiert, und die Falte sagt warum. Das Kennzeichen aus dem Luftfahrzeugblatt steht in Feld 18 (REG/): Eurocontrol verlangt es; nennt das Blatt keines, wird ein neutrales Kennzeichen (CHECK01) geschrieben, und die Falte sagt es. Ein Hubschrauberlandeplatz ohne ICAO-Kennung („LF418“) wird ZZZZ geschrieben, sein Ort (Position und Name aus der Datenbank) kommt in Feld 18: DEP/, DEST/ oder ALTN/. Auf einer ozeanischen Route ist HF-Funk vorgeschrieben, und die angenommene Ausrüstung hat ihn nicht: die Meldung beim Kopieren sagt es, nichts wird erfunden. Das Feld « Sonderbehandlung (STS/) » der Falte wählt EINEN Grund aus denen des Doc 4444 (jede Auswahl nennt ihren Code und eine kurze Bedeutung, die ganze Bedeutung steht unter dem Feld; standardmäßig « Keiner », nichts wird vorausgefüllt, auch nicht für eine Sanitätsmission): er wird mit dem Flug gespeichert, als STS/ an den Anfang von Feld 18 geschrieben, und « Neuer Flug » leert ihn.

<a id="fuel-networks"></a>**Bei IVAO oder VATSIM aufgeben.** Im Schritt Abflug, unter „Starten“, öffnen „Bei IVAO aufgeben ↗“ und „Bei VATSIM aufgeben ↗“ die Aufgabeseite des Netzes in einem neuen Tab, der Flugplan vorausgefüllt (mit Ihrer Kennung dieses Netzes unter ⚙ Einstellungen › Identität); Sie melden sich dort an und bestätigen selbst: Ohne Sie wird nichts aufgegeben. Bei VATSIM ist der Plan auch kopiert: Fügen Sie ihn ein, falls die Seite ihn nicht übernommen hat; ist er zu lang für die Adresse, öffnet sich die Seite leer und der Plan bleibt kopiert. Ein von der Prüfung abgelehntes Feld graut den VATSIM-Knopf aus, mit seinem Grund; eine veraltete Route geht unverändert hinaus, und die Zeile unter dem Knopf sagt es.

**Route berechnen und prüfen.** An einem Arbeitsplatz, dessen Launcher die Routenberechnung trägt, erscheinen unter dem Feld zwei Schaltflächen (ist der Launcher inzwischen gestoppt, sagt es das Tippen, „Mit dem Launcher des Arbeitsplatzes verfügbar (er antwortet nicht)“, mit „Erneut versuchen“): „A → B berechnen“ schlägt Routen von einem Flugplatz zum anderen vor (die getippten Punkte sind vorgeschriebene Überflüge), mit Länge, gehaltener Flugfläche und Anzahl der Regelabweichungen; ein Tippen auf eine Route zeigt sie (hier und auf der Karte hervorgehoben, ihr Detail aufgeklappt), ohne sie zu übernehmen; „Auswählen“ schreibt ihre Strecke, SID und STAR. „Prüfen“ analysiert die getippte Route so, wie sie ist: fehlerhafte Abschnitte werden in der Punkteliste rot, mit ihrem Grund (RAD, FRA, Untergrenze, Obergrenze …), und ihre Anzahl erscheint in der Ergebnisleiste; „N Regelabweichungen“ klappt zu einer Zeile je Abweichung auf: der Abschnitt, die Regel (die RAD- oder FRA-Kennung) und der Satz der Berechnung. Eine Route, deren Prüfung mangels Daten unvollständig ist, ist als „unvollständige Prüfung“ markiert: weder bestätigt noch abweichend. Jede Route nennt auch ihren geprüften Anteil: „geprüft 22 % · unvollständig 65 % · Ersatz 14 %“ („Ersatz“: ein Abschnitt, den die Berechnung verbunden hat, ohne ihn prüfen zu können), und eine Klappe listet ihre Abschnitte nach Ebene (SID, FRA, Luftstraßen, STAR). Lässt sich keine Route berechnen, kommt, was die Berechnung gefunden hat, getrennt unter „Nicht bestätigte Vorschläge“: nie als geprüft bezeichnet, zu prüfen, wenn Sie einen übernehmen. Die Liste beginnt dann mit „Keine Route berechnet“ und dem Grund, den die Berechnung nennt; jeder Vorschlag nennt seinen geprüften Anteil und wird mit „Diesen Vorschlag übernehmen“ übernommen. Jeder Abschnitt nennt seine Art mit dem Strich der Karte: Luftstraße (durchgezogen), DCT (gestrichelt), FRA (gepunktet), SID, STAR, Anflug; „Legende“ unter der Liste zeigt sie alle. Die Routen werden auf der Karte gezeichnet: neben dem Kraftstoff auf einem großen Bildschirm oder über „Auf der Karte“; eine berührte Linie wird ebenfalls gezeigt, die Liste bleibt. Ihre Eingabe wird nie ohne „Auswählen“ ersetzt. Ist auf dem Arbeitsplatz kein RAD importiert, führt ein Link zu seiner Zeile in Daten, um es zu importieren. Es ist eine Simulations-Vorprüfung, keine IFPS-Validierung. „Auswählen“ übernimmt die Route und ändert sie: Die anderen Vorschläge verschwinden sofort, hier und auf der Karte, und eine Zeile nennt die übernommene Route. Ab dem Tippen sind beide Knöpfe belegt und „Berechnung läuft…“ zählt die Sekunden ab zwei; ein zweites Tippen startet nichts. Eine Berechnung über 3 s wird unter der Liste genannt, mit ihrem größten Anteil („Berechnet in 7,4 s — davon 6,8 s beim Starter“) und „Diagnose kopieren“: die Dauern in Millisekunden, für eine Meldung. Ohne Flugfläche im Flug rechnet der Rechner auf seiner Standardflugfläche: eine Zeile sagt es über der Route („Flugfläche nicht angegeben: Route standardmäßig auf FL180 berechnet“), mit „Flugfläche angeben“, das zum Feld Flugfläche des Schritts Flug führt; die FL der Routenzeile trägt dann „(Standard)“. Die Berechnung erfolgt auf der Flughöhe, sonst auf der des Angebots; ein Flug ohne Höhe übernimmt die der Berechnung (die Referenzhöhe des Flugzeugblatts, sonst standardmäßig FL180), in den Flug geschrieben — das Feld Flugfläche des Schritts Flug zeigt sie — und angesagt, damit Angebot und Flugplan die Höhe der Route tragen. Eine übernommene Route behält den Text der Engine unverändert. Nur die Punkte, die Sie tippen (oder von Hand hinzufügen), und die von der Mission gesperrten sind der Berechnung vorgegebene Durchgänge: eine Route, die schon im Feld steht, oder eine übernommene Route gibt keine vor. Eine Zeile unter den Schaltflächen nennt sie; löschen Sie sie aus dem Feld, um die Berechnung frei zu lassen. Berechnung und Prüfung erhalten die Geschwindigkeiten Ihres Luftfahrzeugs aus dem Angebot: die Reiseflug-TAS sowie die mittlere Steigrate bis zur Höhe und Sinkrate von ihr; sie bestimmen, wann die Höhe erreicht ist, also welche Strecken und welche Höhenregeln gelten. Ohne bekannte Leistung des Luftfahrzeugs sagt es die Zeile „Standardgeschwindigkeiten der Engine“: seine Höhen werden dann wie die eines schnellen Flugzeugs beurteilt.

**Zuerst die Hauptroute.** „Berechnen“ zeigt zuerst die Hauptroute (wenige Sekunden) mit „Varianten werden gesucht…“; die Varianten kommen darunter hinzu, sobald der Rechner sie gefunden hat, die Hauptroute bleibt, wo sie ist. Scheitert oder endet die Suche, bleibt die Hauptroute und die Zeile sagt es; „Keine andere Variante gefunden“, wenn es keine gibt. Wer während der Suche Abflug, Ziel, Flughöhe oder Punkte ändert, beendet sie und startet die Berechnung neu. Ein auf diesem Rechner schon berechnetes Ergebnis kommt sofort: „Aus dem Cache, berechnet um 14:32Z“ (und „Varianten aus dem Cache“ für die Varianten). Ohne den Launcher des Arbeitsplatzes (die veröffentlichte Seite) sagt der Schritt es: „Die Routenberechnung braucht den Launcher des Arbeitsplatzes.“

**Die Vorschläge bleiben.** Die von „A → B berechnen“ vorgeschlagenen Routen und die, deren Detail offen ist, bleiben, wenn Sie zur Karte wechseln, den Bildschirm wechseln oder die Seite neu laden, ohne neue Berechnung; ihre Uhrzeit wird genannt („Berechnet um 14:32Z“). Sie verschwinden, wenn Sie eine Route übernehmen, „Vorschläge schließen“ tippen, neu berechnen oder Abflug, Ankunft oder Luftfahrzeug ändern. Wenn sich die Luftfahrtdatenbank seitdem geändert hat, am nächsten Tag für eine Route über die NAT oder bei einem neuen AIRAC-Zyklus heißen sie „veraltet“ mit der Ursache, die gilt („Veraltet (berechnet um 14:32Z): neuer AIRAC“), und „Neu berechnen“, wo der Routenrechner des Launchers antwortet, ohne zu verschwinden. Ist der gültige Zyklus noch nicht veröffentlicht, ergäbe eine neue Berechnung dasselbe Ergebnis: sie sagen „Basis eines früheren Zyklus: Der gültige Zyklus ist noch nicht veröffentlicht.“, ohne „Neu berechnen“. Der Text einer Route ist der des Startprogramms, Atemweg für Atemweg, auch ein zusammengesetzter Atemwegname wie die nordamerikanischen Routen („LUGEN N12A-N34B NEPIX“); „Auswählen“ schreibt ihn unverändert in den Flug.

**NAT-Punkte.** Ein Punkt der Nordatlantik-Routen wird wie in der Tagesmeldung geschrieben: „51/20“ (51° N 020° W), „5030/30“ (50° 30' N 030° W); er wird als Koordinate gelesen und so behalten, wie er geschrieben ist. Außerhalb des Nordatlantiks behält der Schrägstrich seinen üblichen Sinn (ein Punkt und seine Flughöhe oder Piste). Eine vorgeschlagene Route über die NAT-Tracks sagt es unter ihrem kontrollierten Anteil („über NAT A“), und in Bernstein „veraltet: NAT-Tracks vom 13/11“, wenn die Berechnung die Tracks eines anderen Tages genommen hat: mit der Tagesmeldung neu berechnen. Liegen Abflug und Ankunft beiderseits des Nordatlantiks, nennt eine Zeile über „A → B berechnen“ den Stand der NAT-Tracks („NAT-Tracks vom 14/11, gültig bis 19:00Z“ oder „heute nicht gelesen“); am Arbeitsplatz lässt „NAT-Tracks des Tages lesen“ sie vom Launcher lesen: Die Zeile nennt das Lesen, solange es läuft, dann die gelesenen Tracks oder was es verhindert hat (Arbeitsplatz belegt, neuer Versuch nach einem Fehler ab einer genannten Uhrzeit, eine Meldung ohne neuere Tracks). Sind Tracks gelesen, nennt die Zeile die vorhandenen Richtungen und ihr Zeitfenster („NAT-Tracks vom 17/11: nach Westen 11:30–19:00Z; keine nach Osten“), und am Arbeitsplatz steht „NAT-Tracks erneut lesen“ immer bereit: das erneute Lesen sagt, was es gebracht hat („Erneut gelesen um 14:05Z: 8 Tracks nach Osten hinzugefügt.“ oder „Meldung vom 17/11 unverändert“), mindestens eine Minute zwischen zwei erfolgreichen Lesevorgängen (gesagt); nie von einem gekoppelten Telefon. Die Zeile nennt auch die Zeit des letzten Lesens, und beim Öffnen des Bildschirms werden vor mehr als einer Stunde gelesene Tracks erneut gelesen. Sobald neuere Tracks gelesen sind, wird eine vorgeschlagene Route über NAT-Tracks einer älteren Meldung (veraltet oder vor der gelesenen Meldung beginnend) entfernt, mit „Neu berechnen“; ein Osttrack der Nacht, am nächsten Tag gültig, gehört zur gelesenen Meldung und bleibt. Im Feld Route bleiben der Name eines NAT-Tracks zwischen zwei Punkten („NATG“) und der Name der in Verfahren gewählten SID oder STAR („PARCH4“) wie geschrieben: nie „unbekannt“. Die Punkte, die die Engine für eine übernommene Route gesetzt hat, kennt das Feld, auch wenn die von der Seite gelesene Basis sie nicht hat. Sind die NAT-Tracks des Tages gelesen und ist ein im Feld geschriebener Track nicht darunter, sagt es eine ruhige Zeile („NAT-Track G: nicht in den Tracks vom 16/11“). Ohne Launcher (die veröffentlichte Seite, ein Telefon) nennt die Zeile das Datum der vom Arbeitsplatz veröffentlichten Kopie, ohne Geste: sie wird am Arbeitsplatz aufgefrischt.

**Überquerung auf einer NAT-Route.** Eine zwischen Ein- und Austritt geschriebene NAT-Route („MALOT NATG 54/50“) folgt auf der Karte sowie in Entfernung und Berechnung den Punkten der gelesenen Tagesroute G zwischen diesen beiden Punkten. Sind die Tagesrouten nicht gelesen oder liegt der Ein- oder Austritt nicht auf der Tagesroute, bleibt die Überquerung direkt gezeichnet, und eine Zeile sagt es („NAT-Route G: Tagesrouten nicht gelesen, Überquerung direkt gezeichnet“). Für einen Flug über den Ozean (ein Ende westlich von 35° W, das andere östlich von 15° W) kann die Suche von „A → B berechnen“ bis zu 20 Sekunden dauern: die Wartezeile sagt es. Eine geschriebene Luftstraße, die die Basis nicht verbindet (etwa eine Luftstraße einer nicht gebauten Zone), bleibt ein direkter Abschnitt, gesagt von einer festen Zeile unter der Route: „Luftstraße N260B-N271B: in der Basis nicht verbunden, Abschnitt direkt gezeichnet“. Für einen solchen Flug sagt die berechnete Route unter ihrem Verlauf, woher jeder ihrer Abschnitte stammt: „DOGAL–54/50: veröffentlicht, NAT-Route E vom 16/11“ für die wie veröffentlicht genommene Überquerung, „EIDW–DOGAL: berechnet“ für einen vom Rechner gesuchten Abschnitt. Wenn keine NAT-Route des Tages passt, erstellt der Rechner eine freie Route zwischen Ein- und Austritt: die Zeile sagt „DOGAL–54/50: freie Route, erstellt“, dann, in einer geschlossenen Falte („6 NAT-Routen des Tages verworfen“), jede verworfene NAT-Route und warum; ohne Abflugzeit sagt eine Zeile „Abflugzeit nicht angegeben: zeitliche Gültigkeit der NAT-Routen nicht geprüft“. Eine Zeile über der Route, ohne Falte, sagt dann warum, nach den NAT-Routen in Flugrichtung: die Zeit („Freie Route: keine NAT-Route gültig am Ozeaneintritt gegen 09:21Z (Routen nach Westen: 11:30–19:00Z)“), die Flugfläche oder beides mit ihrer Anzahl; bei einem Flug ohne Zeit endet sie mit der angenommenen Abflugzeit, „Abflug angenommen um 07:57Z (jetzt).“ Ist die Flugfläche die Ursache und liegt eine wegen der Flugfläche verworfene NAT-Route in ihrem Zeitfenster, ändert „Neu berechnen auf FL340“ (die angebotene Flugfläche, die der berechneten am nächsten liegt) die Flugfläche des Flugs und rechnet neu; sonst gibt es keine Schaltfläche. Unter „Berechnet um …“ sagt eine graue Zeile, was die Simulationsprüfung geprüft hat und was nicht („Simulationsprüfung: RAD-Bedingungen geprüft: 412, nicht geprüft: 37, unbekannte Lufträume: 2 — das ist keine Validierung“), und jede Route sagt „0 geprüfte Abweichungen“; die Falte „Was die Prüfung nicht abdeckt“ listet beim Öffnen die der Basis unbekannten Lufträume und die zu prüfenden Bedingungen. Eine wegen der Zeit um weniger als eine Stunde verworfene Route sagt es, mit der Abfluggrenze („um 9 min: frühestens um 07:31Z abfliegen“). NAT-Routen werden beim Überflug von 30° West beurteilt, wie ihre Nachricht sagt: die Zeile der freien Route sagt es dann („bei 30° West gegen 13:10Z“).

Die Schaltfläche „Auto“ neben dem Feld „Route“ trägt die Luftstraßen zwischen den Punkten ein: Für jedes Paar benannter
Punkte, die ohne Luftstraße aufeinander folgen, sucht sie den kürzesten Weg über die Luftstraßen der veröffentlichten
Datenbank, die auf der geplanten Flugfläche offen sind (Untergrenze und Obergrenze jedes Abschnitts, auf 100 ft genau; ohne
geplante Flugfläche 6 500 ft, eine Meldung sagt es), mit direktem Einflug und Ausflug bis 60 NM und ohne Umweg über 40 %.
Der Text wird zu „LFRS TSA01 UT460 TSA05 LFML“; die Zwischenpunkte der Luftstraße, die der Text nicht schreibt, bleiben in den
Punkten (Entfernung, Karte und Profil folgen ihnen). Eine Meldung nennt das Ergebnis („3 Luftstraßen eingetragen, 254 NM“)
oder „Keine nutzbare Luftstraße zwischen X und Y“. Grenzen: Die Luftstraßen gelten in beiden Richtungen (die Datenbank kennt
noch keine Einbahnstraßen), ohne feine Flugflächenbeschränkungen und ohne SID / STAR; die Route bleibt zu prüfen. „Auto“ geht immer von den gesetzten Punkten aus — Abflug, Ausgang der gewählten SID, die von Ihnen getippten Punkte, Eingang der STAR, Ankunft — und ersetzt, was ein vorheriges „Auto“ geschrieben hat: zweimal „Auto“ hintereinander ergibt denselben Text, nie eine Route, die in Schleifen wächst. Ein Abschnitt, der einen Punkt zweimal überfliegen oder das Ganze zu sehr verlängern würde, bleibt direkt, und die Benachrichtigung sagt warum („keine Luftstraße nahe LACOU“, „Umweg von mehr als 40 %“). Steht der Name der SID im Text, wird ihr Ausgang danach geschrieben („LFBO LACOU7B LACOU …“) und der Abschnitt vom Ausgang zum ersten Punkt wird geroutet. Eine Luftstraße, die Sie zwischen zwei Punkten tippen („GILUX A3 MOTAL“), wird immer als Luftstraße gelesen, nie als gleichnamiger Punkt anderswo; ihr wird nur gefolgt, wenn sie diese beiden Punkte wirklich verbindet, sonst bleibt der Abschnitt direkt und eine Zeile sagt es („A3 verbindet GILUX nicht mit MOTAL: direkter Abschnitt“). Der Routentext folgt Ihren Verfahren, in ICAO-Form: der Name der SID und ihr Ausgang nach dem Abflug, der Eingang und der Name der STAR vor der Ankunft, „DCT“ zwischen zwei Punkten ohne Luftstraße („LFRS NTS1A NT102 DCT LUGEN … MEN01 MEN1A LFML“); der Anflug steht nie darin. Liegt der Ausgang der SID nicht auf Ihrer Route, sagt eine Zeile, dass sie direkt angeschlossen wird („NTS1A endet bei NT102: NT102 DCT LUGEN“). Umgekehrt wird der Text gelesen: den Namen einer SID des Abflugs oder einer STAR der Ankunft tippen wählt sie, ihn löschen hebt die Wahl auf. In der Liste „Punkte (N)“ ist jedes gewählte Verfahren eine einzige eingeklappte Zeile in seiner Kartenfarbe („SID NTS1A · 2 Punkte“, „STAR MEN1A via NEPIX · 4 Punkte“): seine Fixpunkte erscheinen mit einem Tippen, nie auf der Ebene der von Ihnen getippten Punkte; die Zahl zählt Ihre Punkte und diese Zeilen. Verbindet eine Luftstraße zwei Punkte, ist aber auf der Höhe des Abschnitts nicht offen, nennt die Zeile sie mit ihrem offenen Band, damit Sie entscheiden („A34 verbindet LACOU mit LMG, gesperrt auf FL260 (offen von 6 500 ft bis FL195): direkter Abschnitt“); „Auto“ folgt ihr nie trotzdem. Beim Tippen im Feld schlägt eine Liste ab zwei Zeichen des Wortes unter dem Cursor (höchstens sieben) die SIDs des Abflugs und die STARs der Ankunft vor, die Luftstraßen um den vorigen Punkt, die Punkte und Funkfeuer der Basis: ↑ ↓ und Eingabe oder ein Tippen schreiben das Wort an den Cursor; Escape schließt die Liste. Die Listen des Schritts bleiben, für Tastatur und Bildschirmleser.

Der aufklappbare Bereich „Punkte“ listet die erkannten Punkte auf, vom Abflug bis zur Ankunft. Die Pfeile schieben einen
Zwischenpunkt in der Liste nach oben oder unten (Abflug und Ankunft ändern sich nur über ihre Felder), das Kreuz entfernt ihn; das Feld unten fügt einen vor der Ankunft hinzu: eine
Kennung (Funkfeuer, Wegpunkt, Flugplatz) oder „NAME Breite Länge“. Jeder Zwischenpunkt hat ein freiwilliges Feld für die
Flugfläche, in FL: Das ist die Flugfläche, die ab diesem Punkt gehalten wird, für einen Stufensteigflug oder -sinkflug.
Ein Punkt ohne Flugfläche setzt die vorige fort (grau angezeigt); der Flug beginnt auf der Flugfläche des Plans. Die
Berechnung zählt jede Stufe (ihren Steig- oder Sinkflug, dann den Reiseflug auf dieser Flugfläche), das Ergebnis zeigt
die Folge der Flugflächen (FL100 → FL120), und der Sinkflug beginnt auf der letzten Flugfläche. Jede Änderung schreibt
das Feld „Route“ neu und wird sofort an die Karte weitergegeben; eine getippte Luftstraße bleibt geschrieben, solange
die beiden Punkte, die sie einrahmen, benachbart und an ihrer Stelle bleiben.

„Karte zeigen“ zeigt den Flug auf der Karte: Auf einem Telefon öffnet sich die Karte (die Schaltfläche in der Kopfzeile
führt hierher zurück); auf einem breiten Bildschirm öffnet sie sich daneben und folgt jeder Änderung. „Route bearbeiten“
auf der Karte führt zu diesem Schritt zurück, das Routenfeld bereit zur Eingabe. Auf einem breiten Bildschirm hebt das Überfahren eines Punkts der Routenliste ihn auf der Karte mit seinen beiden Abschnitten hervor, ohne die Karte zu verschieben.

**Piste, SID, STAR und Anflug.** Am Ende des Schritts Route steht eine Karte „Verfahren“ mit einer Abflug- und einer Ankunftsseite, immer nur eine offen. Der Kopf einer Seite nennt den Flugplatz („Abflug LFPO Paris-Orly“) und trägt eine einzige Geste, „Auf der Karte wählen“ (auf einem Telefon unter dem Namen): die Karte öffnet sich auf den Verfahren des Flugplatzes; was dort gewählt wird — Piste, Verfahren, Anflug —, kommt in einem Zug hierher zurück, angewandt wie eine hier getroffene Wahl und in einer einzigen Zeile gemeldet; eine Familie, die die Karte nicht berührt, bleibt, wie sie war. Zugeklappt liest sich eine Seite als ein Satz mit einer Marke: „✓ Piste 13R · MEN1A · ILS 13R“ (vollständig), „!“, solange eine Zeile auf ihre Wahl wartet, „veraltet“, wenn alles auf Verfahren eines vergangenen Zyklus gewählt ist. Offen hat sie drei Zeilen — Piste, Abflug (SID) oder Ankunft (STAR) und bei der Ankunft Anflug —, jede mit ihrem Wert in Worten („13R — Gegenwind 12 kt · Seitenwind 1 kt“, nie ein Pfeil allein), ihrer Quelle klein („METAR von 13:54 Z, 130° / 12 kt“, der Link „Karte“ des gewählten Verfahrens, wenn die Datenbank seine amtliche Karte kennt) und einer Schaltfläche „Ändern“ rechts, die nur die Liste dieser Zeile an ihrer Stelle öffnet („Schließen“ schließt sie). Auf der Zeile eines Verfahrens öffnet „Karte“ seine gezeichnete Karte und „Daten“ seine Datenseite (die Tabelle des AIP), wenn die Datenbank sie kennt; eine „Karte“, die nur die Datenseite ist, heißt nicht „Karte“. Der Anflug wird in Worten genannt („ILS 13R“, auch wenn die Datenbank ihn „I13R“ nennt), mit Kennung und Frequenz seiner Funkhilfe, wenn die Datenbank sie führt („TST 110,30“, die ganze Zeile — Achse, DME — beim Überfahren). Die Pistenliste stellt die am besten ausgerichtete an den Anfang („am besten ausgerichtet“), dann die anderen nach abnehmendem Gegenwind, markiert Rückenwind („Rückenwind“) und führt eine Piste, die kein veröffentlichter Abflug (keine veröffentlichte Ankunft) bedient, zuletzt („kein veröffentlichter Abflug“). Hat die gewählte Piste Rückenwind, wird ihre Zeile zur Warnung („31L — Rückenwind 12 kt“) mit „13R nehmen (Gegenwind)“; eine Piste mit Gegenwind, die nicht die am besten ausgerichtete ist, behält eine ruhige Zeile, die besser ausgerichtete wird darunter angeboten. Ein Anflug wird in Worten gelesen, RNAV und RNP eingeschlossen („H01LZ“: „RNP AR 01L Z“). Am Fuß, zugeklappt, „Quelle und Karten“: das Datum des Lesens („gelesen am 29/10 16:53Z“) und „Neu lesen“, die nicht gelesenen Seiten, das Lesen des Bodens, „Alle Karten des Flugplatzes“ (die Seite des Flugplatzes im amtlichen AIP seines Staates — eAIP des SIA, ENAIRE, AirNav Ireland — in einem neuen Tab; nichts für einen Staat, dessen AIP die Datenbank nicht kennt). Ein Flugplatz ohne gelesenes Verfahren zeigt seine Lesezeile, immer sichtbar. Dieselbe Karte nach dem Start des Flugs, im Schritt Abflug. Jede Liste kommt aus aerodb und zeigt alle Verfahren des Flugplatzes in einer einzigen Liste, nach Piste und dann nach Namen geordnet (die Piste steht im Text nur, wenn keine Piste gewählt ist und das Verfahren nur eine bedient: „OPALE 2E“, sobald die Piste gewählt ist). Nichts ist verboten: Ein Verfahren im Konflikt mit Ihrer Wahl ist mit ⚠ markiert (eine SID, STAR oder ein Anflug, die die gewählte Piste nicht bedienen; ohne gewählte Piste eine STAR, die keine Piste des gewählten Anflugs bedient; der Grund steht im Tooltip — eine STAR, die den Anflug nicht erreicht, ist kein Konflikt: die Karte verbindet gestrichelt), und Sie können es trotzdem wählen — das ⚠ und der Tooltip genügen, keine Meldung wiederholt es. „veraltet“ (grau) am Ende einer Bezeichnung heißt unter einem vergangenen Zyklus gelesen, ⚠ (orange) im Konflikt. In jeder Liste steht, was mit Ihrer Wahl vereinbar ist, vorn, die ⚠-Einträge danach; in der Pistenliste kommen zuerst die Pisten der bereits gewählten SID oder des gewählten Anflugs. Ein Verfahren, das die Quelle nicht richtig lesen konnte (ohne Namen oder zweifelhaft), wird nie angeboten: Die dezente Zeile der Seite sagt, wie viele nicht gelesen sind („3 nicht gelesen“: die nicht gelesenen Seiten und die zu prüfenden Verfahren der gelesenen Datei). Tragen die Daten des Flugplatzes keinen Pistensatz, sind die angebotenen Pisten die, die seine Verfahren nennen. Jede Piste trägt den Wind des bekannten METAR des Flugplatzes (den des Schritts Abflug): „13R — ↓ 12 kt · ← 6 kt“: der Pfeil zeigt, wohin der Wind weht, die Piste nach oben gesehen wie im Endanflug (↓ Gegenwind, ↑ Rückenwind, ← Wind von rechts, → Wind von links). Grün ein Gegenwind; orange ein Rückenwind bis 5 kt oder ein Seitenwind über 10 kt; rot ein Rückenwind über 5 kt oder ein Seitenwind über 20 kt (oder über der Grenze des Datenblatts des Luftfahrzeugs, wenn es eine hat); der Grund im Tooltip. Ohne METAR wird nichts angezeigt. Der Titel jeder Seite endet mit der Zusammenfassung der Wahl, demselben Text wie im Bereich der Karte: „13R · ↑ 12 kt“, „MEN1A via NEPIX“, „I13R“ („SID keine“ für einen Abflug ohne SID). Wer eine STAR oder einen Anflug wählt, die nur eine Piste bedienen, setzt diese Piste; eine STAR bietet ihre Übergänge an, ein Anflug seine Anflugübergänge. Ein Anflug liest sich kurz, Art und Piste („ILS 06“, „RNP 06“; der veröffentlichte Name im Tooltip). Ein ILS-Anflug nennt unter der Liste die Anlage, die die Datenbank führt: „ILS 25 · DO 109.35 · Kurs 246° · DME“ (Kennung, Frequenz, Kurs); nichts, wenn die Datenbank sie nicht führt; die eingeklappte Zusammenfassung der Ankunft behält Kennung und Frequenz („I13R · TST 110.30“). Die Anfangsanflugsegmente, die der SIA getrennt veröffentlicht („INA RNAV RWY 06“), sind nie Zeilen: Sie sind die Übergänge aller Endanflüge ihrer Piste, „via ODILO 1A“ (der IAF, dann der veröffentlichte Name), und „—“ bleibt der Direktflug zum IF. Die erste Wahl „—“ heißt „nicht gewählt“; „keine“ ist eine echte Wahl (ein direkter Abflug ohne SID). Ein Verfahren aus dem X-Plane-Ersatz des Arbeitsplatzes steht zuletzt, markiert „X-Plane, lokal“; ein unter einem früheren Zyklus gelesenes Verfahren endet auf „veraltet“ (neu lesen). Für einen Flugplatz ohne veröffentlichtes Verfahren sagt die dezente Zeile das („kein veröffentlichtes Verfahren · Verfahren von LFXX lesen“): ein Flugplatz pro Geste, nie im Stillen. Veröffentlicht der Staat seine Verfahren nicht als Tabellen (Bilder, nur Beschriftungen …), sagt es die Zeile und bietet Navigraph und ChartFox statt eines aussichtslosen Lesens an; ein auf Anfrage lesbarer Staat bietet „Auf Anfrage lesen“. Fehlt die Zone der Datenbank (nicht installiert, neu aufzubauen oder ohne Punkte und Luftstraßen), sagt es dieselbe Zeile, bietet „Hinzufügen“ oder „Aktualisieren“ in Daten an und nennt die Ausweichwege dieses Rechners: Little Navmap, falls vorhanden, Navigraph, ChartFox. Ein Flugplatz, der schon Verfahren hat, zeigt auf derselben Zeile das Datum seines letzten Lesens („gelesen am 29/10 16:53Z“, gefolgt von „veraltet“, wenn es aus einem früheren Zyklus stammt), dann „Neu lesen“: dieselbe Geste, die die gelesene Datei ersetzt. Dieselbe Zeile sagt, wie es um den Boden des Flugplatzes steht (Rollwege und Abstellplätze, mit seinen Verfahren für die Karte gelesen): „Boden wird gelesen…“, „Boden gelesen“ oder „Boden nicht gelesen“ und warum, mit „Erneut versuchen“, das nur den Boden neu liest; es sind die Worte des Bodenfelds der Karte. Ein französischer Flugplatz wird aus dem eAIP des SIA gelesen, ohne Konto; ein Staat, dessen AIP Verfahrenstabellen veröffentlicht, aus EAD Basic (Zugangsdaten am Arbeitsplatz eingetragen); für jeden anderen Staat sagt die Meldung, dass keine Tabelle veröffentlicht ist. Ohne Launcher oder auf einem mit dem Arbeitsplatz gekoppelten Gerät geschieht das Lesen am Arbeitsplatz — die Meldung sagt es — und der SimBrief-OFP bleibt die Quelle des Flugs. Sind SID und STAR gewählt, läuft die Berechnung auf dem Weg „Route + Verfahren“ (mit der Strecke von SID und STAR), und die Karte zeichnet sie mit ihren Höhen und Geschwindigkeiten; ihre Höhenbeschränkungen gehen nicht in die Stufen der Berechnung ein, sie stehen im Höhenprofil, das den Reiseflug hält, bis der Sinkflug beginnen muss, und danach nicht mehr steigt. „Letzter SimBrief-OFP“ schlägt seine SID und STAR nur für die Seiten vor, die Sie noch nicht gewählt haben („keine“ ist eine Wahl): Er ersetzt nie Ihre Wahl und sagt, was er ausgefüllt hat, eine Zeile pro Seite („Ankunft: STAR — → LERG1R“). Nacheinander getroffene Entscheidungen werden einmal geschrieben, kurz nach der letzten. Die Karte öffnet sich eingeklappt, damit man sie ohne Scrollen liest: eine Zusammenfassungszeile pro Seite („Abflug LFRS · 03 · NTS1A“, mit „Auf der Karte“); ein Tippen auf die Zeile oder auf ▸ klappt ihre Listen und ihre Nebenzeile („Neu lesen“, „Karten“) aus, eine Seite nach der anderen. Eine Seite ohne Verfahren bleibt ausgeklappt: ihre Zeile bietet das Lesen an. Mit einem METAR mit gerichtetem Wind (ab 3 kt) wird die Piste mit dem stärksten Gegenwind zuerst genannt — „Wahrscheinliche Piste: 31L (METAR 1230Z, Wind 310/12)“ — mit „Wahrscheinliche Piste übernehmen“; sie wird nie von selbst gesetzt, und bei Windstille oder umlaufendem Wind wird nichts gesagt. Fliegt die Gesellschaft auf IVAO oder VATSIM und haben Sie Ihre Kennung in diesem Netz, wird die ATIS des Flugplatzes beim Öffnen des Schritts gelesen (und bei „Flugplatzwetter lesen“): ihre Zeile trägt alles, zuerst: „ATIS F · VATSIM · Piste 25 · QNH 1016 · 130° / 12 kt · 1655Z“, mit „Piste der ATIS übernehmen“, wenn ihre Piste nicht die des Flugs ist; sie ist dann die einzige angebotene Geste (die Wahl der Kontrolle): der Vorschlag nach dem Wind des METAR kommt nur ohne ATIS-Piste. Nur Piste, Buchstabe, QNH, Wind und Uhrzeit werden übernommen, und nur aus einer erkannten Formulierung („ARR RWY 25“, „RWY IN USE 25“, „QNH 1016“, „ALTIMETER 2992“ in hPa umgerechnet, „WIND 130/12KT“…); eine ATIS älter als 90 Min. oder in sich widersprüchlich wird nicht angezeigt. Bei der Ankunft nennt die Zeile „Flugplatz“ die Höhe des Flugplatzes (die Datenbank) und das QNH: zuerst das der ATIS, das des METAR mit seiner Uhrzeit, wenn es abweicht („Höhe 69 ft · QNH 1016 (ATIS IVAO K) · QNH 1015 (METAR von 14:25 Z)“); ohne METAR und ATIS „QNH unbekannt“. Diese Werte werden mit Uhrzeit und Quelle im Flug gespeichert, für die Flugverfolgung und den Bericht — nur wenn Sie das Flugplatzwetter lesen, den Flug starten oder die Verfahren neu lesen, nie von selbst; der Bildschirm kann inzwischen frischere zeigen. Die Route lässt sich auch im Format der Flugpläne der Werkzeuge einfügen, mit Piste: „LFPO/07 OPAL2E OPALE DCT … LFML/31R“ setzt Abflugpiste, SID, STAR und Landepiste; eine gewählte Piste wird ebenso nach ihrem Flugplatz geschrieben. Eine Piste, die der Flugplatz nicht hat, wird gemeldet und nichts gewählt; „/07“ zu löschen entfernt die Piste, mit Hinweis. Eine Geschwindigkeits- und Höhengruppe am Anfang („N0450F350“) wird ignoriert, mit Hinweis: Die Flughöhe bleibt die des Schritts Flug.

**Zu prüfende Verfahren.** Eine SID, eine STAR oder ein Anflug, dessen Lesung zweifelhaft ist (Zeilen oder Werte der Codiertabelle nicht gelesen, Geometrie passt nicht…), wird trotzdem angeboten, markiert „⚑ zu prüfen“, sein Grund im Tooltip: Sie können ihn von Hand wählen, nichts wählt ihn für Sie. Ein Datenblatt ohne Namen wird nie angeboten. Die Anflüge, die das AIP nur als Karte gibt (ohne Codiertabelle), stehen unter den Listen, „Nur als Karte im AIP“, jeder mit seiner Karte. Ein teilweise gelesenes Verfahren sagt es in seiner Zeile: „teilweise gelesen, nicht in der Distanz gezählt: siehe Karte“, wenn nichts von seinem Verlauf gelesen ist (es ist weder gezeichnet noch gezählt), „teilweise gelesen: der Rest steht auf der Karte“, wenn sein Verlauf gelesen ist (gezeichnet und gezählt), „teilweise gelesen, ungelesener Abschnitt als Gerade gezählt: siehe Karte“, wenn ein Abschnitt davon nicht gelesen ist (auf der Karte gezogen, als Gerade gezählt). Gewählt, nennt ein zu prüfendes Verfahren seinen Grund in einer Zeile unter seiner Liste, und die eingeklappte Zusammenfassung der Seite trägt danach „⚑“; die Karte zeichnet es gepunktet. Nach den codierten Anflügen hat jeder Anflug, den das AIP nur als Karte gibt, seine Zeile („NDB RWY 13L — nur Karte im AIP · Karte“), bei geöffneter Liste zu lesen, und er kann gewählt werden: Die Zeile Anflug sagt dann „VOR 31R — nach ihrer Karte: weder Bahn noch Strecke“ mit ihrer Karte, und bei einem ILS oder LOC Kennung und Frequenz, beim Anzeigen aus der Datenbank gelesen (nie im Flug gespeichert). Ein codierter Anflug ersetzt ihn und umgekehrt; eine Karte, die nicht mehr in der Datenbank ist, wird genannt („ihre Karte ist nicht mehr in der Datenbank“), nichts wird gelöscht. Ein Anflug, von dem die Basis nur den Endanflug hat (FAF und Schwelle), heißt „— nur Endanflug“. „Kein Anflug veröffentlicht“ steht nur, wenn das AIP wirklich keinen veröffentlicht.

**Aus Little Navmap gelesene Verfahren.** Ein in der Little-Navmap-Datenbank dieses Geräts gelesenes Verfahren trägt in der Liste „Little Navmap, auf diesem Gerät gelesen“; gewählt, sagt es eine Warnzeile unter den Listen noch einmal („⚠ Aus Little Navmap auf diesem Gerät gelesen, für Ihren persönlichen Gebrauch“), und die Zusammenfassungszeile der Seite trägt „⚠ Little Navmap“, auch eingeklappt. Schon vor jeder Wahl sagt eine Seite, deren Verfahren aus Little Navmap stammen, es unter ihren Zeilen, und die Zeilen Ankunft, Abflug oder Anflug tragen „Little Navmap, auf diesem Gerät gelesen“. Solange die Piste „zu wählen“ ist, nennt die Pistenzeile das METAR, sobald es gelesen ist, und schlägt die am besten ausgerichtete Piste vor: ein in der letzten Lesung fehlendes METAR des Flugplatzes wird von selbst neu angefragt (höchstens alle 15 s, viermal). Ein Flugplatz, dessen Verfahren noch nicht da sind, sagt es auf seiner Seite: „Verfahren von LFML werden gelesen…“, nach einigen Sekunden „noch nicht gelesen; sie werden am Arbeitsplatz gelesen“ oder, wenn GitLab die Anfragen begrenzt, derselbe Satz wie das Band; die andere Seite und bereits Gelesenes bleiben angezeigt. Es bleibt auf diesem Gerät: Der Flug behält nur seinen Namen, keinen seiner Punkte. Die Dateien für X-Plane und MSFS enthalten es wie die anderen Verfahren.

**In X-Plane gelesene Punkte.** Ein Punkt, den die Basis nicht kennt, kann im X-Plane-Ordner dieses Geräts gefunden werden („Punkt hinzufügen“, das Feld Route, „Direkt zu einem Punkt“): Er wird gesetzt und zählt in Entfernung und Berechnung wie die anderen, aber seine Position bleibt auf diesem Gerät. Der für die Gruppe geschriebene Flug behält nur seinen Namen: Auf einem anderen Gerät hat dieser Punkt keine Position, solange keine offizielle Quelle sie liefert.

**Aus Little Navmap lesen.** Für einen Flugplatz, für den die Basis kein Verfahren hat (zum Beispiel KDEN), auf einem Gerät, auf dem der Launcher eine Little-Navmap-Datenbank gefunden hat, liest „Aus Little Navmap lesen“ seine Verfahren in dieser Datenbank, über den Launcher. Zuvor muss die persönliche Nutzung in Daten › Quellen mit persönlicher Lizenz angekreuzt sein; sonst erinnert eine Zeile daran und nichts wird gelesen.

**Abflüge im Vereinigten Königreich.** Für einen Abflug von einem Flugplatz des Vereinigten Königreichs (zum Beispiel EGLL) bietet „Quelle und Karten“ am Arbeitsplatz des Launchers „Abflüge im Paket des Vereinigten Königreichs lesen“: Der Launcher liest das eAIP-Paket von NATS, das Sie in Downloads heruntergeladen und entpackt haben (persönliche Nutzung in Daten angekreuzt). Die Antwort steht in der Zeile: die Zahl der gelesenen SIDs, die anzukreuzende persönliche Nutzung, das nicht gefundene Paket oder der Grund eines Fehlers. Was das Gerät hält, wird auch nach einem Neuladen genannt („2 SIDs teilweise gelesen am 16/11 09:00Z“), und die Geste wird zu „Abflüge im Paket des Vereinigten Königreichs erneut lesen“. Diese SIDs sind teilweise gelesen (Ausflugpunkt, Piste, Höhen): Sie werden wie die anderen gewählt, „teilweise“ markiert, und ihre Zeile sagt „Verlauf nicht gelesen, siehe Karte“. Ein anderes teilweise gelesenes Verfahren (eine STAR, ein Anflug) wird ebenso gewählt, und seine Zeile sagt „teilweise gelesen, nicht in der Distanz gezählt: siehe Karte“: Es ist auch nicht auf der Karte gezeichnet; eine Lesung, deren Zyklus nicht datiert werden konnte, sagt „Zyklus unbekannt“. Unter der SID-Zeile (Abflug) und der STAR-Zeile (Ankunft) listen „AIP-Karten SID“ und „AIP-Karten STAR“ die Karten, die das AIP des Flugplatzes veröffentlicht, jede mit ihrer Bezeichnung („AD 2.EGLL-7-1“) und in einem neuen Tab geöffnet: Sie werden nicht gewählt, aus ihnen wird nichts gelesen. Die gewählte Piste und SID haben ihre Karte auf ihrer Zeile, und die Seite des Flugplatzes erscheint unter „Quelle und Karten“, sobald das Paket gelesen ist.

**Flugflächen und Verfahrenspunkte.** Tragen die Punkte der Route eine Flugfläche („/F180“) und der Plan eine andere, sagt es eine Zeile unter der Flugfläche, mit dem Steig- und Reiseflug, der daraus folgt („Punkte auf FL180, Plan auf FL320: 0:36 Steigflug für 0:09 Reiseflug“); „Punkte an den Plan angleichen“ entfernt die Flugflächen der Punkte. In der Punkteliste hat jeder Punkt einer gewählten SID, STAR oder eines Anflugs sein Feld für die Flugfläche: eine gesetzte Flugfläche folgt das Profil (und die Karte); über der Dienstgipfelhöhe des Datenblatts oder zu steil, um erreicht zu werden, wird sie abgelehnt und der Bildschirm sagt warum. Ein Name der Route, den keine Datenbank kennt, den aber das gewählte Verfahren trägt (BEPAN der BEPA4E), nimmt die Position des Verfahrens; bleibt er nahe einem Flugplatz unbekannt, um den die Datenbank keinen veröffentlichten Punkt hat, sagt es die Zeile. Ein Name, den mehrere Punkte tragen (Namensgleiche), nimmt den dem vorigen Punkt nächsten (ein Flugplatzcode bleibt der Flugplatz), und die Zeile unter der Route sagt es, ebenso einen Sprung von mehr als 1 000 NM von einem Punkt zum nächsten. Ein Name, dessen einziger bekannter Ort sehr weit von der Route liegt (mehr als die doppelte Direktentfernung plus 400 NM), wird nicht gesetzt: die Zeile sagt es, und die Basis seiner Zone ist vielleicht unvollständig. Ein unbekannter Punkt nennt den Zustand seiner Zone: Datenbank nicht installiert („Hinzufügen“), Datei des Zyklus fehlt („Aktualisieren“) oder eine Quelle ohne Punkte und Luftstraßen. Eine pro Piste veröffentlichte STAR folgt der gewählten Piste.

**Ein Flugplatz ist nie ein Punkt der Route.** Beginnt der Routentext nach einem Flugplatzwechsel noch mit dem alten Abflugplatz (oder endet er mit der alten Ankunft), wird dieser Flugplatz weder aufgeführt noch von „Auto“ geroutet noch zurückgeschrieben: der Flug startet immer an seinem Abflugplatz. Ein anderer Flugplatz mitten in der Route bleibt (eine VFR-Route kann einen passieren). In der Punkteliste bleibt ein Name der Route, den keine Datenbank kennt, an seiner Stelle, ohne Position, mit seinem Grund („der Datenbank unbekannt“ oder „kein veröffentlichter Punkt um EIDW“, wenn die Zone fehlt): die Liste zeigt die ganze Route, nie weniger.

<a id="fuel-step-3"></a>**3 Wetter.** Der Wind (Richtung und Stärke) und die ISA-Abweichung. Ohne Richtung oder ganz ohne Wind wird der
Blockkraftstoff als Spanne angegeben. Der Wind wird Abschnitt für Abschnitt gerechnet, auf dem Kurs jedes Abschnitts (der an seinen beiden Enden vorhergesagte Wind, sonst der des Flugs), mit dem Luvwinkel: Starker Seitenwind bremst ebenfalls; die Ergebniszeile sagt „Wind je Abschnitt“. „Flugplatzwetter lesen“ zeigt Abflug, Ankunft, Ausweichflugplatz und die
Flugplätze entlang der Route: alle, die weniger als 10 NM beiderseits der Route liegen (Radius in den Einstellungen der
Berechnung einstellbar) und ein METAR oder eine TAF haben; die anderen werden übergangen. Jeder Flugplatz nennt seine
Entfernung vom Abflug (der Ausweichflugplatz: von der Ankunft); sind es mehr als zwei, werden die Zwischenflugplätze
unter Abflug, Ankunft und Ausweichflugplatz zugeklappt. Für jeden, was für den Flug zählt: die Kategorie (VFR, MVFR,
IFR, LIFR, farbig), den Wind und seine Gegen- und Seitenwindkomponente auf der Hauptpiste des Flugplatzes (die Richtung,
die dem Wind am nächsten liegt), die Wolkenuntergrenze, die Sicht, die Temperatur und das QNH sowie eine Warnung, wenn
CB oder TCU gemeldet sind; die Rohmeldung ist zugeklappt. Mit einem Flugdatum antwortet die TAF, wenn sie diese Uhrzeit
abdeckt (samt ihren vorübergehenden Änderungen), sonst das METAR. Setzen Sie das Häkchen bei „Echtes Wetter“, damit der
Wind der Berechnung zum Mittel der Winde der Flugplätze der Route wird (Abflug, Zwischenflugplätze, Ankunft), Abschnitt
für Abschnitt und nach dessen Länge gewichtet — eine Näherung aus dem Bodenwind, unter den Feldern vermerkt. Ohne Netz
bleiben die zuletzt gelesenen Werte mit ihrer Uhrzeit angezeigt.

„ISA ±“ ist die Temperaturabweichung von der Standardatmosphäre, in °C: Sie verändert die verfügbare Leistung, die wahre
Fluggeschwindigkeit und die Gipfelhöhe. Sobald das Wetter gelesen ist, berechnet die Zeile darunter sie aus dem METAR
des Abflugs — dessen Temperatur minus die Standardtemperatur des Flugplatzes (15 − 1,98 × Flugplatzhöhe in tausend Fuß)
— und „ISA … verwenden“ überträgt sie in das Feld. Die gewählte Abweichung bleibt in Ihren Einstellungen gespeichert:
Der nächste Flug beginnt mit derselben. Sobald die Höhenvorhersage gelesen ist, schlägt eine zweite Zeile die Abweichung
auf der geplanten Flugfläche vor, gemittelt entlang der Route („ISA −5 auf FL060 laut ARPEGE-Vorhersage“); mit „Echtes
Wetter“ übernimmt die Berechnung diese, wie den Wind. „Flugplatzwetter lesen“ zeigt „Wird gelesen…“ während der Abrufe.

„Flugplatzwetter lesen“ liest auch die Höhenvorhersage (Open-Meteo, ohne Schlüssel, mit oder ohne Starter) an den
Punkten der Route: Die Karte „Höhenwinde und -temperaturen“ gibt für jeden Punkt die geplante Flugfläche (samt ihren
Stufen), den Wind, die Temperatur und die ISA-Abweichung auf dieser Flugfläche an, mit dem Modell (Météo-France AROME /
ARPEGE über Frankreich, ICON im übrigen Europa, GFS darüber hinaus), der Zielzeit (das Flugdatum, sonst jetzt) und der
Uhrzeit des Modelllaufs. Mit „Echtes Wetter“ wird der Wind der Berechnung zum Mittel dieser Winde auf der geplanten
Flugfläche entlang der Route, anstelle des Bodenwinds der METAR; die Zeile unter den Feldern sagt es. Dieselben Winde
gehen an die Karte, die sie als Pfeile zeichnet. Ohne Netz bleibt die zuletzt gelesene Vorhersage. Ändern sich Route
oder Uhrzeit, bleibt der bisherige Höhenwind, markiert mit „Vorhersage wird geladen…“, bis zur neuen Vorhersage; kommt
sie nicht, übernimmt der Bodenwind der METAR, und das wird gesagt („Höhenvorhersage nicht verfügbar“).

<a id="fuel-wx-hours"></a>**Das Wetter zur Überflugzeit.** Mit dem echten Wetter wird der Höhenwind für jeden Punkt der Route zu der Zeit gelesen, zu der der Flug ihn überfliegt: Die Windtabelle hat eine Spalte „Zeit“. Jeder Flugplatz wird zu seiner Zeit gelesen: der Abflug zur Flugzeit, ein Flugplatz entlang der Route zu der Zeit, zu der der Flug ihn querab passiert, die Ankunft zu ihrer voraussichtlichen Zeit, der Ausweichflugplatz danach; seine Zeile sagt „für“ und die Zeit. Der Pistenwind der Ankunft folgt derselben Lesung. Der Reiseflug nimmt auch die vorhergesagte Temperatur jedes Abschnitts: Weicht sie zwischen Abflug und Ankunft um 3 °C oder mehr ab, sagt es die Reiseflugzeile der Einzelheiten („ISA … °C beim Abflug, … °C bei der Ankunft“). Die Zahl der Berechnung ändert sich also bei einem langen oder späten Flug: Gezählt werden Wind und Temperatur des Augenblicks, in dem Sie dort sind, nicht mehr die der Abflugzeit. Steigflug, Sinkflug und Ausweichflug behalten die mittlere ISA-Abweichung.

<a id="fuel-sigmet"></a>**Die SIGMET des Flugs.** Unter dem Flugplatzwetter zeigt die Karte „SIGMET“ nur jene, die Ihren Flug betreffen: zuerst die, deren Gebiet die Route durchquert, in Ihrer Höhe und zu Ihrer Durchflugzeit, mit 30 Minuten Spielraum („Auf Ihrer Route, in Ihrer Höhe und zu Ihrer Zeit.“); dann die nahen, etwas über oder unter Ihrer Höhe, etwas vor oder nach Ihrem Durchflug; zuletzt, eingeklappt, jene ohne gezeichnetes Gebiet. Jede Zeile nennt die Erscheinung, ihre Höhen, die Entfernung nach dem Abflug und die Zeit Ihres Durchflugs. SIGMET werden nie von selbst gelesen: „Flugplatzwetter lesen“ liest sie mit, das Öffnen des Briefings ebenso, höchstens einmal je halbe Stunde. Solange nichts gelesen ist, sagt die Karte „SIGMET: noch nicht gelesen“, nie „Kein SIGMET“. Sie werden in den 12 Stunden vor dem Abflug gelesen: früher sagt die Karte „zu früh für diesen Flug“. Ein SIGMET auf der Route wird ein Punkt im Briefing. Quelle: aviationweather.gov.

<a id="fuel-step-4"></a>**4 Ergebnis.** Die Zeichnung zeigt für jede Flugfläche den Streckenkraftstoff (durchgezogene Linie) und die Dauer
(gestrichelt). Der grüne Punkt markiert die sparsamste Flugfläche, das orange Quadrat die schnellste; der graue Bereich
die Flugflächen, die auf dieser Strecke nicht zu halten sind. Punkt und Quadrat liegen nie unter der Untergrenze von „Auto“ (FL030, die höchste Vorgabe der gewählten Verfahren, das Gelände der Strecke), die mit „Minimum: FL…“ eingezeichnet ist; eine darunter angetippte Flugfläche wird übernommen, und dieselben Worte sagen es unter dem Feld Flugfläche. Jede Flugfläche wird wie die Kalkulation gerechnet, mit dem vorhergesagten Wind auf dieser
Höhe, wenn das echte Wetter gewählt ist: auf der gewählten Flugfläche zeigen Kurve und Kalkulation dieselbe Zahl. Auf einer Strecke mit Stufen ist jeder Punkt der Kurve ein Horizontalflug auf seiner Flugfläche, ohne die Stufen: Die schwarze Raute markiert die echte Kalkulation des Plans (mit den Stufen der Strecke und dem Planwind), unter der Zeichnung angegeben („Plan: FL160, 856 kg, 0:54“); ihr Abstand zur Kurve sind die Kosten der Stufen. Die Kraftstoffachse folgt der gewählten Einheit (kg oder lb). Tippen Sie auf die Kurve, um eine Flugfläche zu wählen,
oder nutzen Sie die beiden Schaltflächen. „Steigflug“ wählt die Art zu steigen: sparsam, bestes Steigen, schnell, mit
der Geschwindigkeit des Datenblatts oder manuell (Sie geben Geschwindigkeit und Steigrate an).

Der aufklappbare Bereich „Dichtehöhe“ zeigt, mit der ISA-Abweichung auf der waagerechten Achse, die Dichtehöhe jeder
Druckhöhe (eine Gerade je tausend Fuß): Das ist die Höhe, die Rotor, Propeller und Triebwerk „spüren“. Die senkrechte
Linie ist die Abweichung des Flugs, die waagerechte die Gipfelhöhe des Datenblatts; ihr Schnittpunkt sagt, auf welcher
Druckhöhe das Luftfahrzeug an diesem Tag seine Gipfelhöhe erreicht (fett gezeichnete Gerade). Ein Punkt markiert den
Abflug laut METAR (Temperatur und QNH). Wichtig für Hubschrauber: Bei großer Hitze oder in der Höhe kann die
tatsächliche Gipfelhöhe weit unter die des Datenblatts fallen.

Unter dem Diagramm zeigt „Echte Atmosphäre am Abflug“ die vorhergesagte Temperatur in jeder Höhe über dem Abflug
(durchgezogene Linie) gegenüber der Standardatmosphäre (gestrichelt): Wo die Kurve davon abweicht, ändert sich die
ISA-Abweichung mit der Höhe, und Inversionsschichten (die Temperatur steigt mit der Höhe) werden hervorgehoben und
darunter genannt. Die Ablesezeile gibt auf der geplanten Flugfläche die tatsächliche Temperatur, ISA-Abweichung und
Dichtehöhe an.

Der Titel von „Steigflug-Vorgaben“ nennt die Steigflugdrehzahl des Datenblatts („Steigflug: 8000 U/min“), wenn es eine hat. Klappen Sie sie auf, um dem Steigflug bis zur Flugfläche zu folgen: Leistung, Drehzahl,
Geschwindigkeit, Steigrate, Durchfluss, Mach, Zeit und Kraftstoff kumuliert an den Stufen, mit gezeichnetem Profil. Das
Ergebnis gibt Blockkraftstoff, Streckenkraftstoff, Flugzeit und Entfernung des Sinkflugbeginns vor der Ankunft an.
„Einzelheiten“ schlüsselt es Phase für Phase auf.

„Öffnen in“ bereitet denselben Flug anderswo vor, in einem neuen Tab: SimBrief (Flugoptionen vorausgefüllt,
SimBrief-Anmeldung nötig), SkyVector (die Route gezeichnet, mit Geschwindigkeit und Flugfläche), Navigraph und ChartFox
(die Karten von Abflug- und Zielflugplatz, Anmeldung nötig). Ein ausgegrauter Eintrag sagt, was ihm fehlt (Flugplatz,
Luftfahrzeugtyp). Es wird nichts gesendet, was nicht schon im Flug steht. Die Einstellungen der Berechnung (Rollen,
Reserve, Zusatzmenge, Wetterkorridor, Einheiten, Verbrauch dieses Flugs) sind der erste aufklappbare Bereich des Schritts Ergebnis, eingeklappt; sein Titel nennt die Kraftstoffeinheit („Einstellungen · lb/h“).

<a id="fuel-alternate"></a>**Ausweichkraftstoff.** Der Blockkraftstoff zählt jetzt den Ausweichflugplatz mit: Rollen + Strecke + Reserve für Unvorhergesehenes + Ausweich + Endreserve. Im „Detail des Kostenvoranschlags“ steht der Ausweich in drei Teilen, dann seine Summe: das Durchstarten am Zielflugplatz (pauschal 5 min mit dem Steigflugverbrauch), die gerade Strecke von der Ankunft zum Ausweichflugplatz (Entfernung, Flugfläche, Art — „Mittelwert des Datenblatts“ oder „Steigflug, Reiseflug, Sinkflug berechnet“ — und der Wind, der der Route nahe der Ankunft oder „Wind unbekannt“), dann der Anflug am Ausweichflugplatz (pauschal 10 min mit dem Warteverbrauch). Ein Datenblatt kann beide Pauschalen festlegen; sie heißen dann „Pauschale des Datenblatts“. Die Summe eines Flugs mit Ausweichflugplatz ist daher um diese beiden Pauschalen höher als zuvor. Ohne eingegebenen Ausweichflugplatz oder ohne seine Position sagt es die Zeile, und nichts wird hinzugefügt. Der Block eines Flugs mit Ausweichflugplatz ist daher höher als zuvor: das ist gewollt.

<a id="fuel-altn-check"></a>**Ausweichflugplatz prüfen.** Unter den Flugplätzen des Schritts Flug sagt eine Zeile, ob der Ausweichflugplatz passt: ein Zeichen und ein Satz, die Einzelheiten in der Falte „Kriterien des Ausweichflugplatzes“. Drei Kriterien: die PISTE (die Mindestpistenlänge des Luftfahrzeugblatts gegen die längste Piste des passenden Belags), die NAVIGATIONSHILFEN (ein Instrumentenanflug in der Datenbank; keiner: „nur Sichtanflug“) und das WETTER (die schlechteste Kategorie des TAF zwischen einer Stunde vor und einer Stunde nach der Ankunft am Ausweichflugplatz, TEMPO- und PROB-Gruppen eingeschlossen: VFR oder MVFR grün, IFR orange, LIFR rot). Vier Zustände: grün, orange (nutzbar, mit Vorbehalt), rot (nicht geeignet) und grau „nicht geprüft“, wenn eine Angabe fehlt, mit welcher — nie ein grüner Haken für etwas, das nicht geprüft werden konnte. Das Wetter ist ein Indikator (FAA-Kategorien), nie die Einhaltung der Minima des Flugplatzes; es kommt aus dem bereits gelesenen Flugplatzwetter (Schritt Wetter), ohne weiteren Netzaufruf, und braucht das Datum des Flugs. „Ausweichflugplatz vorschlagen“ sucht die Flugplätze zwischen 30 und 300 NM vom Ziel, deren Piste nicht zu kurz ist, und zeigt die drei nächsten — die mit geprüfter Piste und Navigationshilfen zuerst; ein Flugplatz, dessen Piste oder Verfahren die Datenbank nicht kennt, wird trotzdem vorgeschlagen, „Piste nicht geprüft“ oder „Navigationshilfen nicht geprüft“ mit Entfernung und Ausweichkraftstoff; ihr Wetter wird nur für sie gelesen (ein LIFR-TAF: rot, ohne „Übernehmen“). Bis zu sieben werden auf der Karte hervorgehoben; ein auf der Karte berührter Flugplatz kommt als „Vorgeschlagen: … — Übernehmen“ zurück. Ohne „Übernehmen“ wird nichts in das Feld Ausweichflugplatz geschrieben.

<a id="fuel-policy"></a>**Die Kraftstoffregeln.** Die Einzelheiten der Berechnung sagen in jeder Zeile, welche Regel gegolten hat. Die Streckenreserve ist ein Prozentsatz der Strecke (der des Datenblatts, wenn es einen hat), aber nie weniger als 5 min Warteschleife: Bei einem kurzen Flug sagt die Zeile „5 min Warteschleife (Minimum…)“ und was der Prozentsatz ergeben hätte. Die Endreserve beträgt 45 min für einen Kolbenmotor, 30 min für eine Turbine, außer Sie stellen sie ein: sie gilt und heißt dann „Ihre Einstellung“. Die „Zusatzmenge“ kommt aus dem Datenblatt oder wird für diesen Flug eingegeben; ihre Zeile sagt, woher sie kommt. Unter den Einzelheiten gibt der Block „Richtwerte“ drei Mengen, die man im Kopf behält: die Mindestmenge beim Start, die erwartete Menge bei der Landung und die Mindestmenge für die Ausweichung am Ziel. Der Navigationsplan gibt auch den Kraftstoff jedes Abschnitts. Die Zahl der Berechnung ändert sich also bei einem kurzen Flug (die Streckenreserve steigt auf das Minimum) und bei einem Kolbenmotorflugzeug ohne eingestellte Reserve (45 min).

<a id="fuel-load"></a>**Beladung: Passagiere und mitgeführter Kraftstoff.** Im Schritt Flug sagen zwei Schieberegler, was das Luftfahrzeug mitführt: „Passagiere“ und „Mitgeführter Kraftstoff“, jeder mit einem Feld für den genauen Wert. Der mitgeführte Kraftstoff folgt der Berechnung, solange Sie ihn nicht verändern; „Zurück zur Berechnung“ gibt ihn ihr zurück. Ein Regler wird rot, mit seinem Satz, wenn der mitgeführte Kraftstoff unter der Berechnung liegt, wenn die Passagiere die maximale Masse ohne Kraftstoff überschreiten lassen oder wenn der Kraftstoff die maximale Start- oder Landemasse überschreiten lässt. Die Ergebnisleiste wird rot, wenn die Berechnung die Kapazität übersteigt: den kleineren Wert aus dem maximalen Kraftstoff des Musters und dem nutzbaren Kraftstoff des Datenblatts. Ein über die Grenze hinaus eingetippter Wert bleibt angezeigt und markiert; die Berechnung nimmt nur die Kapazität. Nichts wird gesperrt: Der Bildschirm warnt, Sie entscheiden. Ein Passagier zählt pauschal 100 kg.

<a id="fuel-mass"></a>**Massen.** Sobald die Leermasse des Musters bekannt ist (SimBrief, EUROCONTROL oder Airframe DB: die Quelle wird genannt), zeigen die Einzelheiten der Berechnung einen Block „Massen“: ohne Kraftstoff, beim Start, bei der Landung, jede neben ihrem Grenzwert, wenn er bekannt ist, dann die Zuladung. Der Verbrauch im Reiseflug und der Endreserve wird dann um die Masse des Luftfahrzeugs korrigiert, wenn seine Grenzmassen und ein Leistungsmodell vorliegen: Ein leichtes Luftfahrzeug verbraucht weniger als sein Datenblatt angibt, ein schweres mehr, und die Zahl der Berechnung ändert sich entsprechend. Steig- und Sinkflug werden nicht korrigiert. Ohne bekannte Leermasse sagt der Block, warum die Massen fehlen, und die Berechnung bleibt die des Datenblatts.

<a id="fuel-step-5"></a>**5 Abflug.** Eine Zusammenfassung auf einer Seite: das Luftfahrzeug, die Route, wie sie aufgegeben wird, die Flugfläche

**Direkt zu einem Punkt.** Bei einem gestarteten Flug, wenn die Flugsicherung ein Direkt gibt, den Namen des Punkts in „Direkt zu…“ im Schritt Abflug eingeben (oder auf der Karte „Direkt zu diesem Punkt“ tippen), dann „Direkt vorbereiten“. Das Feld sagt, wo das Direkt beginnt (Ihre Position, jünger als zwei Minuten, sonst die geplante Position, sonst der zuletzt überflogene Punkt), die ausgelassenen Punkte und die Differenz (geschätzte Strecke, Zeit und Kraftstoff); nichts wird vor „Direkt anwenden“ geschrieben. Ein Punkt abseits der Route wird eingefügt, die Route wird am nächsten Punkt fortgesetzt (ein anderer ist wählbar). Ein ausgelassener, von der Mission vorgegebener Punkt wird rot angezeigt und verlangt eine zweite Bestätigung; seine Zeit im Gebiet entfällt aus der Berechnung, und der Bericht vermerkt „nicht überflogen: Direkt der Flugsicherung“. Ein Punkt der Route wird mit seinem Namen oder seinem Missionsnamen („PT4“) verlangt. Ein Punkt abseits der Route ist erlaubt, auch weit entfernt: eine Warnung nennt seinen Abstand zur Route. Nur ein bereits überflogener Punkt wird abgelehnt. „Direkt rückgängig machen“ stellt die vorherige Route wieder her, solange sich sonst nichts geändert hat.

**Diesen Flug an meine Geräte senden.** Der aktuelle Flug wird sofort auf diesem Gerät gespeichert, geht aber nicht mit dem gebündelten Senden der Daten hinaus (höchstens alle fünf Minuten): Ihre anderen Geräte (Telefon, Tablet) erhalten ihn erst, wenn Sie ihn senden. Solange er wartet, sagt es die Zusammenfassung und bietet „Diesen Flug an meine Geräte senden“ an; er geht sofort hinaus, und die Zeile sagt „Flug um 17:52 an Ihre Geräte gesendet“. „Synchronisieren“ sendet ihn ebenfalls. Geht er nicht hinaus (offline), sagt es ein Hinweis: Er bleibt auf diesem Gerät.

**Funknavigationshilfen.** Unter der Zusammenfassung zeigt „Funknavigationshilfen“ auf einen Blick das ILS des gewählten Anflugs (Piste, Kennung, Frequenz, Kurs, DME), dann, eingeklappt, die VOR / DME der Route in der Reihenfolge des Flugs, jedes mit seiner Frequenz und dem Abschnitt, auf dem es dient. Nichts wird erfunden: ohne Hilfe in der Basis sagt es die Karte.
(und ihre Stufen), der Wind und seine Quelle, der Blockkraftstoff. „Flug starten“ startet den Flugplan (Anlassen,
Zurückstoßen, Rollen…). Er bleibt ausgeschaltet, mit Begründung, solange der Abflug, die Ankunft oder eine Route mit zwei Punkten fehlt. Die Vorbereitung kann mehrere Tage alt sein: Deshalb wird zuerst alles auf die tatsächliche
Uhrzeit gebracht — das Flugdatum springt auf jetzt zurück, Flugplatzwetter und Höhenwinde werden neu gelesen, die
Berechnung wird neu erstellt — und in einer Zeile gesagt, was sich geändert hat („Wind 273°/35 kt → 284°/44 kt · Block
684 → 644 kg · geplante Ankunft 15:03Z (17:03)“); offline wird das gesagt und mit der letzten Berechnung gestartet. Danach wird
die Abflugzeit eingetragen, die zur Anlasszeit des Berichts wird. Auf einem Telefon öffnet es die Karte, auf einem
großen Bildschirm bleibt es hier mit der Karte rechts. Den Abflugplatz danach zu ändern heißt, einen anderen Flug
vorzubereiten: Die Abflugzeit wird gelöscht. Die Ankunft nach dem Abflug zu ändern ist eine Umleitung: Die Zeit bleibt
erhalten, und die Umleitung wird vermerkt.

Flugplan für den Simulator: Unter der Zusammenfassung laden drei Schaltflächen — „.fms (XP 11/12)“, „.fms (XP 10)“ und „.pln (MSFS)“ — die Route und die gewählten Verfahren (Piste, SID, STAR, Anflug und ihre Übergänge) für X-Plane oder Microsoft Flight Simulator herunter, in einer Datei namens „LFPO-EIDW_2026-10-30.fms“. Die Route braucht mindestens zwei gesetzte Punkte. Kopieren Sie die Datei dann in den Ordner „Output/FMS plans“ von X-Plane (das direkte Senden kommt mit dem Launcher).

Sobald der Flug gestartet ist, enthält dieser Schritt eine Karte „Verfahren“: Nichts ist gesperrt: Abflug- und Ankunftsseite bleiben jederzeit änderbar (ein anderer Abflug ist ein neuer Abflug). Eine Änderung rechnet die Berechnung nicht neu: Block-, Strecken- und Reservekraftstoff bleiben die des Abflugs; nur die Zeiten an den Punkten, das Höhenprofil und die Reststrecke folgen dem neuen Weg. Die Schaltfläche „Ändern“ der Karte öffnet Kraftstoff bei der Ankunftszeile (`#fuel?focus=arr`): vor dem Start den Schritt Route, danach den Schritt Abflug.

Sobald der Flug gestartet ist, zeigt das Ergebnis unten im Bildschirm „Flug gestartet um 11:14Z (13:14) · seit 1 h 10“. Die Zeiten sind UTC („Z“);
die Uhrzeit des Geräts steht in Klammern bei Abflug, geplantem Start und geplanter Ankunft. Ein
gestarteter Flug endet mit dem Schreiben seines Berichts: Beim Speichern kehrt Kraftstoff zur Vorbereitung zurück, und
Meine Flüge entfernt „laufend“. Um ohne Bericht zur Vorbereitung zurückzukehren: „Start abbrechen“ (nach Bestätigung).
Die Karte „Geplanter Fortschritt“ zeigt, wo der Flug theoretisch sein sollte: die geplante Überflugzeit an jedem Punkt
(Rollen, Steigflug, Reiseflug Abschnitt für Abschnitt mit seinem Wind, Sinkflug), den nächsten Punkt hervorgehoben, die
zurückgelegte und die verbleibende Entfernung und den geplanten Restkraftstoff. Sie folgt der Uhr, Minute für Minute,
bis zum Bericht oder zum Abbruch, und geht mit dem Flug an die Karte. Der hier vorbereitete Flug — Luftfahrzeug, Route,
Flugfläche, Steig- und Sinkprofil — wird geteilt: Karte und Bericht haben ihn schon.

<a id="fuel-brief"></a>**Das Flugbriefing.** Im Schritt Abflug öffnet die Schaltfläche „Briefing“ eine Seite, die man vor dem Abflug liest; der Schritt Ergebnis führt ebenfalls dorthin, über die Zeile „Flugbriefing ansehen“. Beide gibt es nur, wenn eine Berechnung vorliegt. Das Briefing berechnet und liest nichts Neues: Es fasst zusammen, was der Bildschirm bereits weiß. Oben nennt „Für diesen Flug nicht gelesen“, was es nicht liest (NOTAM, SIGMET, tatsächliche Aktivität der Zonen) und was vor dem Abflug anderswo zu prüfen ist. Dann folgen die „Hinweise“, Rot vor Orange, jeder mit seiner Quelle; danach die Berechnung, die Massen, das Wetter jedes Flugplatzes zu seiner Zeit mit METAR und TAF im Rohtext, die Route, die Zeiten und der Navigationsplan. Eine PROB-Gruppe eines TAF nennt ihre Zahl („Wahrscheinlichkeit 30 %“). „Drucken“ druckt das Briefing allein, auf A4; Escape oder „Briefing schließen“ schließt es.

## Leistungsdatenblätter <a id="fuel-sheets"></a>

Der Reiter „Datenblätter“ beginnt mit derselben Luftfahrzeugsuche wie der Schritt Flug (das Feld „Datenblatt, Kennzeichen, Rufzeichen oder Typ“: ein angetipptes Ergebnis wird das Luftfahrzeug des Flugs). Danach listet er die Datenblätter der Gesellschaft (zuerst die der Typen der Flotte der aktuellen Gesellschaft, die übrigen eingeklappt unter „Weitere Datenblätter“; auch die Suche nennt ihre Kennzeichen zuerst), geteilt mit allen ihren Geräten, **nur lesbar**: Sie
werden in Wartung › Datenblätter bearbeitet. Sie sind nach Kategorie sortiert (Hubschrauber,
Turboprops, Strahlflugzeuge, Kolbenmotoren, Andere); jeder von der Gesellschaft genutzte Typ (Flotte, Referenz) ohne
Datenblatt steht ebenfalls dort, „Leistungen einzutragen“, mit „In der Wartung anlegen“. Jedes Datenblatt sagt, was fehlt,
nach Familie („Zu ergänzen: Drehzahlen, Geschwindigkeiten, Reiseflug, Rollen, Piste“); „vollständig“, wenn nichts fehlt;
das Blatt des Fluges trägt „für diesen Flug verwendet“.

- **Verwenden**: wählt dieses Datenblatt für den Flug und kehrt zur Berechnung zurück.
- **In der Wartung bearbeiten**: Der Name des Datenblatts und diese Schaltfläche öffnen den Editor im selben Reiter. Dort
  finden der Import (Datei, eingefügter Text, ChatGPT-Antwort), die EUROCONTROL-Ergänzungen, die Vorschau Feld für Feld vor
  jedem Schreiben, Herkunft und Datum jedes Feldes, die Exporte `.lnmperf` und JSON und das Löschen statt.

## Einstellungen und Einheiten

Unter „Einstellungen“ der Berechnung: Minuten für Rollen und Reserve, Prozentsatz der Zusatzmenge und ein
Reiseflugverbrauch nur für diesen Flug (er ersetzt den des Datenblatts), in der Einheit der Berechnung eingegeben, die seine Beschriftung nennt („lb/h“). „Angezeigte Einheiten“ ändert Kraftstoff (kg
oder lb), Geschwindigkeit, Höhen und Entfernungen am Bildschirm; Flugflächen bleiben Flugflächen, und in den
Datenblättern ändert sich nichts. Die angezeigten Einheiten und der Wetterradius sind Einstellungen dieses Geräts: Sie folgen nicht auf Ihre anderen Geräte (ein Telefon kann km zeigen, der Rechner NM).

## Sonderfälle

- **Ohne Luftfahrtbasis oder mit einer veralteten**: Ein Block oben in der Berechnung sagt es und bietet an, was
  dieser Rechner erlaubt.
  - Auf dem Rechner mit dem Starter, ohne Heimatflugplatz: „Meinen Heimatflugplatz angeben“, das Einstellungen › Identität öffnet.
  - Mit einem Heimatflugplatz oder einer Basis eines abgelaufenen Zyklus: „Meine Basis aktualisieren“, dieselbe
    Aktualisierung wie unter Wartung › Daten, für das Land dieses Flugplatzes; die Zeile darunter nennt die
    kontaktierten Websites. Wenn Sie Ihren Heimatflugplatz beim ersten Start angegeben haben, beginnt dieser Aufbau
    von selbst, sobald Sie auf „Einen Flug vorbereiten“ klicken.
  - Während der Arbeit sagt der Block „Luftfahrtbasis wird aufgebaut…“ und bietet „Anhalten“ an. Nach einem Fehler
    nennt er die Ursache und bietet „Erneut versuchen“ an.
  - Die Quellen, die Sie von Hand holen, stehen unter der Schaltfläche, mit der Seite, auf der Sie sie finden.
  - Auf einem Gerät ohne Starter (etwa einem gekoppelten Telefon) sagt der Block nur „Keine Luftfahrtbasis: Sie wird
    auf einem Rechner mit Starter erstellt.“
  - Solange die Basis fehlt, rechnet der Schritt Route den Flug auf der Geraden, vom Abflug bis zur Ankunft.
- In der Online-Version (kein Starter, kein eingerichteter Zugriff) sagt der Bildschirm „Online-Version: Die Berechnung funktioniert hier als Luftlinie. Um eine Route zu berechnen, mit den Luftstraßen sowie den Abflug- und Anflugverfahren, installieren Sie die Suite auf einem Computer.“ und bietet „So installieren Sie die Suite (auf Englisch)“ an, die Installationsanleitung, in einem neuen Tab.
- **Ohne Datenblatt**: Die Berechnung beruht auf einer Schätzung des Typs, markiert „ungefähr“; importieren oder
  erstellen Sie so bald wie möglich ein Datenblatt.
- **Ohne bekannten Verbrauch**: Die Berechnung sagt es, statt eine irreführende Null anzuzeigen.
- **Unbekannte Route**: Die nicht erkannten Punkte werden aufgelistet; Entfernung und rechtweisender Kurs werden von
  Hand getippt.
- **Offline**: Alles wird auf dem Gerät berechnet, aus den bereits empfangenen Datenblättern. Nur SimBrief und das
  Wetter warten auf das Netz; der letzte OFP und das letzte Wetter bleiben auf dem Gerät gespeichert.
- **Wetter ohne Starter** (ein Telefon, ein Tablet): Die METAR kommen dann von metar.vatsim.net, ohne dass etwas
  einzustellen ist. Die TAF (nützlich, wenn Sie ein Flugdatum angeben) kommen von avwx.rest, mit Ihrem persönlichen
  Wetterschlüssel, einmal auf dem Gerät in den Einstellungen, Karte „Wetterschlüssel (TAF, avwx.rest)“, eingegeben; ohne
  Schlüssel sagt es die Karte, und das METAR antwortet stattdessen. Die Wetterkarte sagt, woher die Meldungen stammen.
  Ganz ohne Netz zeigt sie das zuletzt gespeicherte Wetter mit seiner Uhrzeit.

<!-- fr: c9162cb4895f -->

<!-- chapter: maps -->
# Karte

Ihren Flug auf einer Luftfahrtkarte und in seinem Vertikalprofil sehen, oder die Karten einer Mission: Lufträume,
Flugplätze, Funkfeuer, Luftstraßen, Mindesthöhen. Die Route des Flugs lässt sich auch auf der Karte ändern.

## So geht’s

**Der geplante Flug.** Die Karte zeigt den in Kraftstoff vorbereiteten Flug: Abflug, Routenpunkte, Ankunft, und den
Ausweichflugplatz grau gestrichelt. Die in Kraftstoff gewählten Piste, SID, STAR und Anflugverfahren werden über der Route gezeichnet (SID grün, STAR orange, Anflug blau), benannt wie in Kraftstoff („ROYAN6P“, „ILS 06“). Seine Zusammenfassung (Flugfläche, Entfernung, geplant oder im Flug) steht nicht über der Zeichnung (die Zeichnung zeigt sie): der Tooltip des Griffs des Datenblocks unter der Karte nennt sie, mit Abflug und Ankunft, Ausweichflugplatz und Luftfahrzeugtyp. Ändert sich der Flug in Kraftstoff, folgt die Karte von selbst.

**Die Karte und was sie zeigt.** Rund um die Route: die Lufträume, die sie durchquert oder streift (Flugbeschränkungs-,
Gefahren- und Sperrgebiete, kontrollierte Lufträume), die unteren oder oberen Luftstraßen je nach Ihrer Flugfläche, die
Flugplätze und die Funkfeuer, und in jedem Ein-Grad-Feld die Mindestsicherheitshöhe (die braune Zahl, in Tausenden und
Hunderten Fuß: „3⁵“ bedeutet 3 500 ft). Die kleinen violetten Zahlen entlang der Route sind die Entfernungen ab dem
Abflug, in nautischen Meilen. Verschieben Sie die Karte mit einem Finger, spreizen Sie zwei Finger zum Zoomen (während der Geste behält die Karte nur ihre Linien — Lufträume,
Luftstraßen, Route mit der gewählten SID und STAR, Flugplätze und Funkfeuer als kleine Ringe, dieselben wie im Stillstand — und ihre Namen kommen zurück, sobald sie stillsteht);
„Zentrieren“ (das Zielsymbol oben rechts auf der Karte) kehrt zur ganzen Route zurück. Die Karte bleibt, wo Sie sie hingelegt haben, auch wenn sich die Route
ändert: nur „Zentrieren“ (oder ein anderer Flug) richtet sie neu aus. Kehren Sie zur Karte zurück (aus Kraftstoff oder nach „Fertig“),
finden Sie Ihren Ausschnitt wieder, solange Route und gewählte Verfahren unverändert sind; sonst wird der Flug samt Verfahren neu
eingepasst. Auch die Einsatzkarte, die Sie gezeigt haben (mitgelieferte Karte, Fenster oben links), finden Sie wieder, von der Karte neben Kraftstoff zur ganzen Karte und zurück, für denselben Flug und denselben Einsatz, 12 Stunden lang; die Adresse einer Einsatzkarte hat Vorrang. Solange „Nur rund um den Flug“ (Ebenen) angehakt
ist, werden Lufträume und Luftstraßen von weitem nur nahe dem Flug gelesen; entfernen Sie den Haken oder zoomen Sie hinein,
um alles zu sehen.

**Die Orthodrome.** Sobald Abflug und Ankunft bekannt sind, zeichnet die Karte den kürzesten Weg zwischen ihnen (den Großkreis) als feine Punktlinie in der gedämpften Farbe der Route und unter ihr: der Abstand zu Ihrer Route ist auf einen Blick zu sehen. Fahren Sie mit der Maus über die Punktlinie oder tippen Sie sie an: die Blase nennt ihre Länge in NM.

**Ein Direkt der Flugsicherung.** Nach einem „Direkt zu…“ (Kraftstoff) behält die Karte die ursprüngliche Route: der aufgegebene Teil bleibt violett, als dünne, blasse Linie, und das Direkt wird als durchgezogener Strich in dunklem Gold mit der Beschriftung „DCT“ gezeichnet (nie gepunktet: die Punkte sind die Orthodrome). Das Profil folgt dem Direkt. Fahren Sie mit dem Zeiger über den Namen eines Punktes unter dem Profil (oder berühren Sie ihn), hebt die Karte diesen Punkt und seine zwei Teilstrecken hervor, wie die Routenliste von Kraftstoff.

**Die vorgeschlagenen Ausweichziele.** Schlägt Kraftstoff Ausweichflugplätze für das Ziel des Fluges vor, hebt die Karte sie hervor: **höchstens sieben**, ein **grüner** Ring mit ✓ (geeignet) oder ein **oranger** mit ! (zu prüfen), nur mit Kennung (der Name steht im Blatt), nie rot oder grau; die Ansicht behält das Ziel und diese Flugplätze. Ein Tipp auf einen Flugplatz öffnet sein Blatt (Zustand, Entfernung vom Ziel, Gründe, Ausweichkraftstoff), und „Kraftstoff vorschlagen“ gibt ihn an Kraftstoff zurück, das ihn **vorschlägt**: nichts wird von selbst übernommen, Sie drücken „Übernehmen“ in Kraftstoff. Ein Kästchen „Vorgeschlagene Ausweichziele“ im Ebenenfeld blendet sie aus (abgewählt bleibt es so bis zum nächsten Vorschlag). Die Liste stammt nur von diesem Gerät (nie aus dem Repository) und wird nur für das Ziel des gezeigten Fluges gezeichnet.
**Ein Punkt mit auf diesem Gerät unbekannter Position.** Ein im X-Plane des Rechners gelesener Punkt (der Rückgriff der Punktsuche) hat im abgelegten Flug keine Position: sie verlässt diesen Rechner nie. Auf diesem Rechner findet die Karte sie wieder und zeichnet ihn wie die anderen (sein Tooltip sagt „X-Plane, lokal“); auf einem anderen Gerät zeichnet sie nie als sicher, was sie nicht weiß: der Abschnitt zu diesem Punkt ist **grau gepunktet**, ein Hinweis sagt „Position von ALLRY auf diesem Gerät unbekannt“, und Profil und Wetterschnitt sind „auf diesem Gerät nicht verfügbar“ (nichts wird über die Lücke gezeichnet). Die NM-Marken setzen sich nach der Lücke mit der von Kraftstoff berechneten Flugdistanz fort. Die Durchflugzeiten setzen sich ebenso nach der Lücke fort (sonst keine: nie eine falsche Zeit).

**Die vorgeschlagenen Routen.** Berechnet oder prüft Kraftstoff eine Route („A → B berechnen“, „Prüfen“), zeichnet die Karte die vorgeschlagenen Routen: die gewählte durchgezogen, die anderen abgeblendet, die in der Liste überfahrene dicker, die fehlerhaften Abschnitte rot. Auf einer einzelnen Karte zeigt die kleine Liste sofort die erste Route (Linie hervorgehoben, Zeile markiert): Tippen Sie eine andere Linie oder Zeile an, um diese Wahl zu ändern, dann übernimmt „Diese Route wählen“ (immer aktiv) sie: Kraftstoff übernimmt sie wie mit seiner Schaltfläche „Übernehmen“. Die Karte eines anderen Flugs zeichnet nichts. Sagt die Berechnung, was sie von einem Abschnitt geprüft hat, zeigt die Linie es: durchgezogen = geprüft, gestrichelt = unvollständig, gepunktet = Ersatz, rot = Fehler; die kleine Liste nennt die Legende. Die Linie hat die Breite der Flugroute: die gewählte durchgezogen, die anderen abgeschwächt. Sie sagt die Art des Abschnitts, wenn Kraftstoff sie liefert: eine Luftstraße durchgezogen mit ihrem Namen entlang der Linie, ein Direkt (DCT) gestrichelt, eine freie Streckenführung (FRA) gepunktet, SID, STAR oder Anflug in der Farbe der Verfahren, ein Fehler rot, und eine dünnere Linie, wenn der Abschnitt nicht vollständig geprüft ist. Die Punkte der gewählten Route sind markiert und benannt (Eintritt, Austritt und Wechsel der Luftstraße immer, die anderen wenn Platz ist). Eine einklappbare Legende steht in der Liste und in der Kartenlegende; das Überfahren einer Linie auf der Karte hebt sie hervor.

**Detail und Alter der Vorschläge.** Das Fenster der vorgeschlagenen Routen ist neben Kraftstoff und auf der Karte allein dasselbe: es behält die Zeile, deren Detail Sie geöffnet haben (Route, Entfernung, Flugfläche, Abweichungen), auf welchem Bildschirm Sie es auch ansehen, und nennt die Berechnungszeit („Berechnet um 14:32Z“); es sagt „Veraltet“ mit „Neu berechnen“ (statt zu verschwinden), wenn der AIRAC-Zyklus oder die Datenbank gewechselt hat oder — bei einer Route über den NAT — am nächsten Tag. Neben Kraftstoff nimmt die Schaltfläche „Wählen“ von Kraftstoff die Route.

**NAT-Routen, die der Flug nicht nehmen kann.** Mit einem Flug blendet die Karte die NAT-Routen des Tages, denen er nicht folgen kann, ab (blasser, ohne Flugflächen): eine Route der Gegenrichtung (ihre Flugflächen gelten nach Westen, der Flug geht nach Osten, oder umgekehrt) oder deren Gültigkeitsfenster die Zeit nicht enthält, zu der der Flug ihren Eintritt erreicht (das Westende bei einem Flug nach Osten, das Ostende nach Westen). Eine Route, der der Flug folgt, wird nie abgeblendet. Trägt die angezeigte Route die Liste der von der Berechnung verworfenen Routen, blendet die Karte genau diese ab (eine Wahrheit mit Kraftstoff); ohne diese Liste urteilt sie selbst: die Zeit ist der Abflug, den die Berechnung genommen hat (die vorgeschlagenen Routen), sonst die des Flugs; mit keiner von beiden zählt nur die Richtung; ein unlesbares Fenster lässt nur das Zeitkriterium entfallen; ohne Flug ändert sich nichts.

<a id="maps-procs"></a>**Gewählte Piste und Verfahren.** Was Sie in Kraftstoff gewählt haben (Piste, SID, STAR, Anflug), wird über der Route gezeichnet, in deren Farbe und Stärke: die SID, die STAR und der Anflug, von der Schwelle der Abflugpiste bis zum ersten Punkt der Route und vom letzten Punkt der Route bis zur Schwelle der Landepiste. Übergänge sind gestrichelt; der Fehlanflug erscheint nur aus der Nähe, mit den Namen der Anflugpunkte: grau gepunktet, sein Name „Fehlanflug“ darauf; treffen das Ende der STAR und der Beginn des Anflugs nicht aufeinander (kein gemeinsamer Punkt), verbindet sie keine Linie und die Notizen des Blatts sagen es („Keine veröffentlichte Verbindung zwischen …“), und seine beiden Enden tragen in jedem Maßstab ihren Namen; ein Verfahren mit unbekannter Punktreihenfolge wird nicht gezeichnet, seine Punkte erscheinen allein mit ihrem Code; ein Abschnitt ohne Punkt (zum Beispiel ein Steigflug auf einem Kurs) ist ein kurzer Strich entlang seines Kurses, dann eine Strichlinie bis zum nächsten Punkt; eine Kurve mit konstantem Radius ist ein Bogen. Erreicht die SID keinen Punkt der Route, verbindet eine gestrichelte Gerade sie mit der Route (ebenso bei der STAR). Ein teilweise gelesenes Verfahren, dessen Verlauf bekannt ist, wird gezeichnet und in die Entfernung eingerechnet: was nicht gelesen wurde, besonders der Abschnitt bis zur Piste, ist gestrichelt und als Gerade gerechnet; seine Punkte kommen nicht in die für den Simulator geschriebene Flugplandatei. Teilweise und ohne Verlauf gelesen, wird es nicht gezeichnet. Ein nicht gewähltes Verfahren wird nie gezeichnet, und die Ebenenliste hat kein Kästchen dafür. Die Namen der Flugplätze und die Kästchen der Funkfeuer stehen über diesen Linien; eine Beschriftung wird nie dort gesetzt, wo die Linie sie kreuzen würde. Der Name des Verfahrens steht allein auf seiner Linie, gefolgt (grau) von höchstens EINEM Zustand: „zu prüfen“ (ein zweifelhafter Anflug) oder sonst „veraltet“ (nach seinem Zyklus behaltene Daten); die Herkunft seiner Daten (X-Plane, Little Navmap) steht auf der Karte des Flugplatzes. Die Punkte der SID und der STAR Ihres Fluges tragen auf jeder Maßstabsstufe ihren Namen, wie die der Route, wenn Platz frei ist: zuerst der Punkt, an dem das Verfahren auf die Route trifft (außer die Route nennt ihn schon), dann das andere Ende, dann die Zwischenpunkte in der Reihenfolge der Bahn, nie ein Name aus der Mitte allein; kein Name auf dem Flugplatz selbst, der schon seinen eigenen hat; diese Namen lassen Name und Ring der Flugplätze Ihres Fluges, die Routenpunkte, TOC und TOD immer lesbar, mit sichtbarem Abstand, und gleiten entlang der Bahn zu einem freien Platz (ohne Platz steht der Name am Ende der Bahn, auf der Seite des Übergangs); der Anflug behält die Zoomregel. Ab der regionalen Ansicht (auf der Seite der Schwellen einstellbar) trägt jeder Punkt seine Beschränkungen; der Name des Verfahrens steht in jedem Maßstab, über allem anderen, wie auf Verfahrenskarten: eine **unterstrichene** Höhe heißt „mindestens“, eine **überstrichene** „höchstens“, beides „genau“, „5000–7000“ „dazwischen“; „≤ 220 kt“ ist die nicht zu überschreitende Geschwindigkeit. Unter dem Vertikalprofil tragen die Punkte der SID und der STAR Ihres Fluges ihren Namen wie die der Route, nach diesen, wo Platz bleibt (fehlt er: zuerst ein Punkt mit gezeichneter Beschränkung, dann der Übergang zur Route, das andere Ende, die Zwischenpunkte); der Name des Verfahrens steht auf seinem Abschnitt, wie der einer Strecke; die Punkte des Anflugs werden dort nicht benannt. Das Vertikalprofil folgt demselben Weg und zeigt diese Beschränkungen als Stufen (Pfeil nach oben: mindestens, nach unten: höchstens, Punkt: genau, Balken: zwischen zwei Höhen); ihr Text nimmt einen freien Platz oder keinen, nie über dem Namen eines Luftraums, TOC / TOD oder einer Stufe; Entfernungen, geschätzte Zeiten und der Cursor werden entlang dieses Wegs gemessen. Die Karte ändert diese Wahl nie: Tippen Sie auf einen Flugplatz der Route, seine Karte nennt die gewählte Piste und die Verfahren, mit einer Schaltfläche „Ändern“, die Kraftstoff bei der zu ändernden Zeile öffnet; ein Link „Quelle“ öffnet die veröffentlichte Seite des Verfahrens (eAIP des SIA) in einem neuen Tab, ein Link „Karte SID“ (Abflug), „Karte STAR“ und „Karte APP“ (Ankunft) öffnet die veröffentlichte Karte des Verfahrens (PDF) zur Prüfung der Bahn, und bei einem anderswo gelesenen Verfahren erscheint der Name seines Dokuments beim Überfahren der Zeile.

<a id="maps-rwy"></a>**Die Pisten.** Aus der Nähe hat jede Piste jedes gezeichneten Flugplatzes ihre Nummer hinter der Schwelle und dahinter einen kleinen Pfeil auf der Achse, der zur Schwelle zeigt (nie auf der Piste; fiele er auf das Symbol eines Funkfeuers, rückt er entlang der Achse zurück, bis das Symbol frei ist), und der Flugplatz zeigt seinen Namen neben dem Code („LFPO Paris-Orly“); in der VFR-Ansicht hat eine Piste mit bekannter Platzrundenrichtung nur ihre Nummer, der Richtungspfeil sagt sie: die in Kraftstoff gewählte Piste fett in der Farbe der Route, beim Abflug wie bei der Ankunft, die anderen dünn. Sie erscheinen erst ab der von der Fluggesellschaft eingestellten Zoomstufe (Einstellungen › Verwaltung, „Zoomstufe der Pistenschwellen“, ohne Einstellung 11); darunter nichts. In „Auf der Karte wählen“ werden alle Pisten des Flugplatzes so gezeichnet, die gewählte fett; die Zeichnungen der Wahl liegen über den abgeblendeten Beschriftungen des Hintergrunds.

**Die Richtung einer Flugstrecke.** Ein Abschnitt einer Flugstrecke mit Einbahnverkehr behält sein Namensschild mit einer Spitze in der erlaubten Richtung, bei jedem Zoom: die Spitze verlängert das Schild und ist durch eine weiße Linie vom Schild getrennt; ein Abschnitt mit Verkehr in beide Richtungen oder ohne Angabe der Quelle trägt keinen. Der Hinweis zum Namen der Strecke sagt „Einbahn LMG → NEPIX“ oder „beide Richtungen“.

<a id="maps-choose"></a>**Auf der Karte wählen.** Die Schaltfläche „Auf der Karte“ einer Seite im Kraftstoff (Abflug oder Ankunft) öffnet die Karte auf diesem Flugplatz — ebenso „Auf der Karte wählen“ auf der Karte des Abflug- oder Ankunftsflugplatzes (tippen Sie auf sein Symbol; auf einem Telefon in voller Breite): Hintergrundkarte und Ebenen werden abgeblendet, das Blatt öffnet sich ausgeklappt („Fertig“ bleibt unten, immer sichtbar), die Ansicht passt sich dem Flugplatz und seinen zu Ihrer Wahl passenden Verfahren im Umkreis von 40 NM an, der Flugplatz in der Mitte (ferne Einflugpunkte bleiben außerhalb; ein gewähltes Verfahren, das die Ansicht verlässt, erweitert sie nur um sich selbst); von Anfang an ist jedes Verfahren (SID, oder STAR und Anflüge) gezeichnet, jedes mit seiner **Nummer** in einer Scheibe auf seiner Spur und seiner Zeile und mit seinem Farbton (die acht Farbtöne der Reihe nach, der neunte nimmt den ersten): **ein Tippen wählt**, auf der Spur, der Scheibe oder der Zeile. Das gewählte Verfahren erhält die Farbe der Route, seine Zeile sagt „für den Flug gewählt“; ein anderes der Familie anzutippen ersetzt es; entfernt wird es nur über „Keine“ (die anderen bleiben gezeichnet, abgeblendet). Bei den Pisten ist die erste Zeile „Alle“; eine gewählte Piste lässt nur die Verfahren übrig, die sie bedienen (die Nummern ändern sich nicht), und ein Wechsel behält die Wahl, die die neue Piste bedient, und entfernt die übrigen, mit einer Zeile je Entfernung; ein Verfahren zu wählen, das nur eine Piste bedient, wählt diese Piste („Piste 27 · die von BRAVO 3A“). Oben im Datenblock Ihre Auswahl, eine Zeile pro Familie („Piste 31 · ↑ 12 kt“, „OKRI5L“, „I31 über IAF1“); ein Tippen auf den Namen einer Familie („Piste“, „STAR“, „Anflug“) führt zu ihrer Gruppe und klappt sie auf. Darunter die drei Familien auf einmal — die Piste, die SID (Abflug) oder die STAR, der Anflug (Ankunft) — in engen Zeilen: drei Tipper in beliebiger Reihenfolge. Jede Wahl schränkt die beiden anderen Familien auf das Passende ein; der Rest ist unter einer dünnen Zeile „N weitere · Alle“ eingeklappt, die ihn mit ⚠ markiert aufklappt (er bleibt wählbar). SIDs, die auf der eingegebenen Route enden, und STARs, die auf ihr beginnen, kommen zuerst, unter „Zu Ihrer Route“; die anderen folgen, markiert „Ausgang LACOU“ oder „Eintritt OKRIX“. Auf einer Direktroute (kein Punkt und keine Luftstraße zwischen den beiden Flugplätzen) nichts dergleichen: Sie ordnen sich nach ihrer Richtung zum anderen Flugplatz, „Richtung LFPO“ über den am besten ausgerichteten (unter 60°), ein kleiner Pfeil in Flugrichtung auf jeder Zeile. „Keine“ wird unter jedem Titel angeboten, solange sie nicht Ihre Wahl ist; gewählt wird sie zu einem Zustand („Keine · für den Flug gewählt“, ohne Schaltfläche), den ein später gewähltes Verfahren ersetzt. Verfahren, die sich nur durch die Piste unterscheiden (OKRI5L, OKRI5R), bilden eine Zeile „OKRI5“ mit ihren Pisten als kleine Etiketten: ein Tippen wählt die Familie und schränkt die Pisten ein, ein Tippen auf eine Piste wählt das Verfahren. Anflüge tragen ihre Kurzbezeichnung („ILS 06“, „RNP 06“, ohne Pistenetikett, da die Bezeichnung sie nennt, dieselbe auf der Karte; der veröffentlichte Name beim Überfahren); unter dem gewählten Anflug „Ohne Übergang“, dann seine Übergänge, darunter die Anfangsanflugsegmente, die der SIA für die ganze Piste veröffentlicht („via ODILO 1A“), im Farbton ihres Endanflugs; eine gewählte STAR lässt nur die Übergänge, die an einem ihrer Punkte beginnen (sonst geht der Übergang auf „Keine“ zurück); ein Übergang ohne gemeinsamen Punkt mit dem Endanflug wird gestrichelt angeschlossen. Übernimmt der gewählte Anflug nicht das Ende der gewählten STAR, sagt die Liste es darunter, mit dem Satz der Notiz unter dem Profil: „Keine veröffentlichte Verbindung zwischen … und …“. Jedes Verfahren schreibt seinen Namen neben seine Scheibe, wo Platz ist. Das gewählte Verfahren erhält Farbe und Stärke der Route und behält seine Nummer; seine Zeile ist ein Zustand („für den Flug gewählt“) ohne Schaltfläche: man ändert seine Meinung, indem man ein anderes wählt, oder „Keine“. Das überfahrene oder angetippte Verfahren liegt über allem, mit seinem vollen Namen; das Überfahren einer Zeile jeder Familie hebt ihre Spur hervor, das Überfahren einer Spur ihre Zeile; „veraltet“ (grau): unter einem früheren Zyklus gelesen. Der Code des Flugplatzes bleibt über den Verfahren geschrieben; Pistennummern nehmen ihren Platz vor den Funkfeuern ein, die ihnen weichen; eine Nummer, die auf ein Etikett fiele, wird nicht geschrieben (der Pfeil bleibt). Jede Piste trägt den Wind des bereits bekannten METAR, in Worten: „Gegenwind 12 kt · Seitenwind 6 kt“ oder „Rückenwind 12 kt“ (unterstrichen), grün, orange oder rot nach Rücken- und Seitenwind; die am besten ausgerichtete Piste (am meisten Gegenwind, dann am wenigsten Seitenwind) steht oben, Rückenwind zuletzt; der Tooltip nennt die Einzelheiten und die Seite, von der der Wind kommt (← von rechts, → von links); ohne METAR nichts und die übliche Reihenfolge. Ein Tippen auf eine Piste setzt sie (fett); ein Tippen auf ein Verfahren, auf seiner Zeile oder auf der Karte (die nächste Spur im Zielbereich des Fingers, auch dort, wo mehrere Spuren zusammenlaufen), wählt es; noch wird nichts geschrieben. Ein Verfahren, das nur eine Piste bedient, setzt sie, wenn keine gewählt ist; sonst bietet eine Zeile unter der Gruppe die Korrektur mit einem Tippen an: „OPAL2E bedient 25 — Auf 25 wechseln“ oder „OKRIX5A bedient 07 nicht — OKRIX5B wählen“. „Fertig“, das Kreuz ✕ oder Esc bringen Sie mit allem Gewählten zurück zu Kraftstoff; Kraftstoff schreibt es und sagt, was sich geändert hat; die Karte schreibt nichts. Zum Verzichten, ohne etwas zurückzugeben: „← Kraftstoff“ oben.

<a id="maps-consult"></a>**Die Verfahren eines anderen Flugplatzes ansehen.** Auf der Karte eines Flugplatzes, für den nichts in den Flug geschrieben werden kann — Ihr Ausweichflugplatz oder jeder andere Flugplatz als Abflug und Ankunft —, bietet die Karte „Auf der Karte ansehen“ an; sobald ein Verfahren angezeigt wird, nennt es die Zeile „Ausweichflugplatz“ oder „Ansicht“; nie „Ändern“ und nie „Auf der Karte wählen“. Die Schaltfläche öffnet dieselbe Liste wie „Auf der Karte wählen“, auf diesem Flugplatz: ein Tippen **zeigt** ein Verfahren, immer nur eines (ein anderes anzuzeigen entfernt das vorige, gleich welcher Flugplatz); nichts wird in den Flug geschrieben, nichts an Kraftstoff zurückgegeben. Nach „Fertig“ bleibt das Verfahren im Farbton seiner Nummer gezeichnet, unter einem Band oben auf der Karte: „Ansicht: LFMT · ILS 30R — Ausweichflugplatz“ oder „— nicht in Ihrem Flug“ für einen anderen Flugplatz. Es geht in keine Berechnung ein (Kraftstoff, Vertikalprofil, Zeiten). Das ✕ des Bandes entfernt es; ebenso das Schließen oder Lösen der Karte des Flugplatzes oder das Anheften eines anderen. Die Schaltfläche „Boden“ steht auf der Karte des Ausweichflugplatzes und auf der eines anderen Flugplatzes, sobald sein Boden bekannt ist; sie öffnet die Liste der Rollwege, und die Ebene zeichnet ihn aus der Nähe wie den des Abflugs.

**Die Platzrunde.** Die Platzrunden kommen von der VAC-Karte des Flugplatzes auf diesem Arbeitsplatz: ihre geprüften Verläufe, sonst die vom Leser gefundenen Verläufe, auf denselben Flugplätzen wie seine Meldepunkte gezeichnet und unter ihrem eigenen Kästchen „VFR-Platzrunden“ (in der IFR-Ansicht anfangs nicht angekreuzt, wie das der Meldepunkte), und die gelesenen Richtungen, als Pfeile; ein Flugplatz ohne geprüften oder gefundenen Verlauf zeigt nur seine Richtungen. Die Karte liest keine Extraktionsdatei mehr. Die Linien folgen dem Zoom: Platzrunden, ihre Pfeilspitzen, die Richtungspfeile und die Beschriftungen erscheinen erst ab dem Zoom der Pistenschwellen; darunter bleiben die Streckenführungen als dünne Linien mit den Meldepunkten, noch weiter heraus wird nichts VFR gezeichnet, außer für den Flugplatz, den Sie angeheftet haben oder überfahren: er behält seine Meldepunkte, deren Verbindungen und seine Streckenführungen als dünne Linien. Die Linien liegen unter den Flugplätzen, Pisten, Funkfeuern und der Route; jeder Text liegt darüber, auf seinem hellen Grund; das Etikett des Flugplatzes steht nur, wenn ein VFR-Element dieses Flugplatzes in der Ansicht gezeichnet ist. Jeder Verlauf ist eine durchgezogene Linie: dick für eine Platzrunde, dünn für eine Route; schwarz für Flugzeuge, grün für Hubschrauber, violett für einen Abflug, gleich welche Flügelart. Ist für den Flug eine Piste gewählt, sind die Platzrunden der anderen Pisten grau, unter denen der gewählten Piste („Platzrunde einer anderen Piste“ in der Legende, nach einem grauen Punkt); „Piste 05“ behält 05L und 05R. Der Platzrundenpfeil einer anderen Piste ist ebenso grau. Das DME eines gezeichneten ILS hat keinen eigenen Kasten: der Kasten des ILS zeigt „(D)“ und die Kennung, der Tooltip des DME seinen Kanal. Ist die Ecke des ILS belegt (Pistennummer, Pfeil), steht sein Kasten weiter außen entlang der Pistenachse. Er trägt eine Beschriftung „Rolle · Höhe“ („Abflug“, „Ankunft · 1100 ft (1000)“); der Flugzeugtyp ist ein Zeichen (Hubschrauber, Flugzeug, Segelflugzeug, Schleppflugzeug, Ultraleicht) in der Tinte der Strecke, 22 px hoch, entlang seiner Linie gedreht, die Nase in Flugrichtung der Runde, wenn sie bekannt ist (gelesene Hand; ein Abflug mit der Nase zum platzfernen Ende, ein Anflug zum Platz), sonst aufrecht; ohne Hintergrund, direkt auf der Linie; die Strecke für alle Typen bleibt nackt, dort gesetzt, wo sie lesbar ist, über den Linien, nie auf einer Pistennummer, einem Pfeil, einem Pistenstreifen oder einer anderen Beschriftung; die einer Platzrunde sitzt rittlings auf ihrer eigenen Linie, das Zeichen auf der Linie und der Text daneben (auch „départ“), wenn möglich entlang des Gegenanflugs; ohne Platz gleitet sie an ihrer Linie entlang, dann bleibt das Zeichen allein ohne Text, und die Übersicht nennt die Höhenangabe; ist er noch zu prüfen, sagt es die Beschriftung des Flugplatzes („VFR, zu prüfen“), und die Legende unter „VFR-Platzrunden“ nennt, was gezeichnet ist (die Farben als drei Punkte: schwarz, grün, violett). Ein gefundener Verlauf trägt seine Höhenangabe, wenn der Leser sie gelesen hat („1100 ft (1000)“: die Höhe, dann die Höhe über Grund), und die Übersicht gibt ihm eine Zeile; ist keine Höhenangabe bekannt, sagt sie einmal „Höhe der Platzrunde nicht gelesen. Sehen Sie in der VAC nach.“; tragen zwei Legenden derselben Spur für verschiedene Luftfahrzeugmuster verschiedene Höhen, wird keine Zahl gezeigt und das Blatt sagt „Höhe der Platzrunde: mehrere Werte je nach Luftfahrzeugmuster, lesen Sie die Karte.“. Im Inhalt des Flugplatzes: ist seine VAC-Karte nicht auf diesem Rechner, „Platzrunde für diesen Flugplatz nicht gelesen. Sehen Sie in der VAC nach.“, wobei „Sehen Sie in der VAC nach“ die VAC öffnet: Der Launcher behält, liest und georeferenziert sie, und ihre Richtungen kommen mit dem Lesen, ohne weiteren Schritt; während des Lesens „Platzrunde für diesen Flugplatz nicht gelesen: VAC auf diesem Rechner gespeichert, Einpassung läuft.“; gespeichert und nicht gelesen, sagt die Zeile ihren Zustand und ihre Ursache, dieselben wie unter Wartung › Karten („Lesen fehlgeschlagen“ und sein Grund, „noch nicht gelesen“, oder das fehlende PDF-Lesen des Starters und was zu tun ist); der Schritt steht in der Zeile der VAC unter „Karten“, und in der Zeile der Platzrunde nur, wenn die VAC dort keine Zeile hat; gelesen ohne gefundene Richtung (oder mit einem nicht erkannten Aufbau der Platzrunde) „Richtung der Platzrunde auf der VAC dieses Flugplatzes nicht gefunden. Sehen Sie in der VAC nach.“, mit demselben Link; gelesen, ohne Richtung und ohne Linie, „Platzrunde für diesen Flugplatz nicht gelesen. Sehen Sie in der VAC nach.“: die Karte schließt nicht von sich aus auf eine Linksrunde. Ohne Starter wird nichts gezeichnet. Die Karte erfindet nie eine Platzrunde. **Geprüfte Verläufe des Autors (SOG-0889 (a)).** Hat der Autor die VAC-Karte des Flugplatzes auf diesem Arbeitsplatz geprüft (Launcher), zeichnet die Karte seine Verläufe so, wie sie veröffentlicht sind: offene Teilpfade, nie verbunden, geschlossen oder geglättet, mit den vom Autor gesetzten Pfeilen (keiner wird erfunden) und der Höhe an der Platzrunde, wenn sie veröffentlicht ist; die Zeile im Inhalt des Flugplatzes nennt « auf der VAC geprüft », die Richtung (links oder rechts, nur wenn die VAC sie veröffentlicht), die Piste, die Höhe und die Höhe über Grund. Für diesen Flugplatz hat der geprüfte Verlauf Vorrang vor den gefundenen Verläufen: nie beide. Eine VAC, die sich seit der Prüfung geändert hat, liefert keinen geprüften Verlauf. Der Hinweis der Karteikarte und das Etikett auf der Karte sprechen von dem, was gezeichnet ist: werden für den Flugplatz nur geprüfte Verläufe gezeigt, « Maßgeblich ist die VAC-Karte. » und « VFR, geprüft »; wird auch ein extrahiertes Element gezeigt (Sequenz, Punkt, gefundener Verlauf), bleiben der ganze Satz « Aus den VAC-Karten entnommen, zu prüfen… » und « VFR, zu prüfen » (das Vorsichtigere gilt); ist nichts extrahiert und nichts geprüft, keines von beiden. « Geprüft » heißt nicht « garantiert »: maßgeblich ist in jedem Fall die VAC. **Flugplätze in Bosnien und Herzegowina:** die im AD-4-Blatt, das Sie abgelegt haben, GESCHRIEBENE Platzrunde steht in einer Zeile: die veröffentlichte Seite (« Nordseite »: eine Seite ist keine Platzrundenrichtung), das Kurvenverbot und die Höhe in der veröffentlichten Einheit, dann « weitere Anweisungen im veröffentlichten Text », wenn nicht alles eingeordnet werden konnte; darunter die Quelle mit der Änderung der gelesenen Seite und die Falte « Veröffentlichter Text » mit dem Satz wie gedruckt (auf Englisch, nie übersetzt). Ein Text ohne lesbare Angabe sagt « Anweisung im veröffentlichten Text nachlesen », seine Falte ist offen. Das ist keine Garantie des AIP: lesen Sie es. **Lesung der VAC (läuft, zu prüfen).** Ist die VAC des Flugplatzes auf diesem Arbeitsplatz gelesen, nennt die Karte die Richtung jeder Piste: « Platzrunde: 32 Linksplatzrunde · 28 Rechtsplatzrunde · 14 nicht gelesen (Lesung läuft, auf der VAC zu prüfen). Sehen Sie in der VAC nach. », die Piste Ihres Flugs zuerst; zwei veröffentlichte Richtungen: « bevorzugt Linksplatzrunde, Rechtsplatzrunde möglich » oder « Links- und Rechtsplatzrunde ». Diese Lesung zeichnet nichts: die VAC liefert keine Spur. Ohne veröffentlichte Karte für den Flugplatz nennt die Karte die vorgeschriebene Linksplatzrunde: « (vorgeschrieben, nichts veröffentlicht) ». Diese Richtung stammt aus SERA.3225 c) (Durchführungsverordnung (EU) Nr. 923/2012, konsolidiert am 15.02.2024): siehe [Referenztexte](#references-air). Auf der Karte, in der VFR-Ansicht, zeichnet ein kurzer gebogener Pfeil die letzte Kurve jeder gelesenen Piste: von der Seite der Platzrunde endet er auf der Achse, zur Schwelle zeigend, und erscheint nur dort, wo die Piste gezeichnet ist; zwei Richtungen: zwei gefüllte Pfeile, die bevorzugte steht in der Karte. Es ist ein Symbol, keine Spur: seine Größe ändert sich nicht mit dem Zoom. Der VAC-Leser hat mehrere Versionen: Eine an Referenzflugplätzen validierte Version gibt die Richtung ohne Vorbehalt an („Platzrunde: 05 Linksplatzrunde“); eine lesbare, noch nicht validierte Version gibt sie mit „(Lesung läuft, auf der VAC zu prüfen)“ an; eine VAC, die von einem neueren Leser als die Suite gelesen wurde, wird nicht angezeigt: „Platzrunde nicht angezeigt: Die VAC wurde von einem neueren Leser als die Suite gelesen. Sehen Sie in der VAC nach.“. „Platzrunde für diesen Flugplatz nicht gelesen.“ wird nur für eine wirklich nicht gelesene VAC gesagt. Das Etikett des Flugplatzes auf der Karte spricht von allem, was in VFR gezeichnet ist (Punkte, Sequenzen, Spuren, Richtungen): „VFR, zu prüfen“, sobald ein Element aus einer nicht validierten automatischen Lesung stammt; „VFR, geprüft“, wenn alles von einer Person geprüft wurde; kein Etikett, wenn die Richtung von einem validierten Leser stammt, allein oder mit geprüften Spuren.

<a id="maps-ground"></a>**Der Boden eines Flugplatzes.** Die Schaltfläche „Boden“ der Flugplatzkarte oder die Schaltfläche „Boden: Rollweg, Standplatz oder Wartepunkt suchen“ (eine Liste) in der Schaltflächenspalte der Karte (sie erscheint, wenn die Ansicht den Abflug- oder Ankunftsflugplatz zeigt, ab Zoom 11) öffnet die Liste seiner Rollwege, Standplätze und Wartepunkte: ein Feld filtert nach Namen (ohne Groß-/Kleinschreibung und Akzente), Chips wählen die Art, und Darüberfahren oder Antippen einer Zeile hebt sie auf der Karte hervor (das Antippen stellt sie ein). Auf der Karte öffnet das Antippen eines Rollwegs oder Standplatzes seine Zeile; ein Tippen an anderer Stelle des Flugplatzes (zwischen Pisten und Rollwegen) öffnet die Karte des Flugplatzes, und Abflug und Ankunft des Fluges lassen sich ohne Zielen antippen: die Berührungszone ist bei jedem Zoom 44 px breit und geht allem anderen unter dem Finger vor. Die Ebene wird nahe gezeichnet (Rollwege und ihre Namen, Wartepunkte (rotes Schild, weiße Buchstaben) ab Zoom 13, Standplätze ab 16); ein Name ohne Platz ist in der Liste als „nicht gezeichnet“ markiert. Der Boden wird mit den Verfahren des Flugplatzes gelesen: solange sie nicht gelesen sind, sagt das Fenster es und verweist auf die Verfahren; danach zeigt es das Lesedatum. Daten © OpenStreetMap-Mitwirkende, ODbL. Konnte der Boden nicht gelesen werden, sagt das Fenster es mit dem Grund und bietet „Erneut versuchen“ an (nur der Boden, ohne die Verfahren neu zu lesen). Die Piste ist das stärkste Element des Platzes: ein breites, deckendes Band von Schwelle zu Schwelle (tagsüber schwarz, nachts weiß, mit umgekehrter gestrichelter Achse), über den Rollwegen und unter Ihrer Route und dem Platznamen gezeichnet; die Rollwege sind dünner und blasser, und ihr Name steht nie auf dem Band und nie auf dem roten Balken eines Haltepunkts (er wandert an seinem Rollweg entlang und entfällt nur, wenn der Platz fehlt: der Haltepunkt geht vor dem Namen).

**Die Lupe: einen Ort suchen.** Die Lupe in der Schaltflächenspalte öffnet ein Feld: Tippen Sie einen Code oder den Anfang eines Namens („LFMT“, „toul“), und die Karte schlägt Flugplätze, Hubschrauberlandeplätze, Funkfeuer, Punkte und Städte der Datenbank vor. Eine Wahl zentriert die Karte auf den Ort und setzt dort eine rote Markierung; „Flugplatzblatt“ öffnet das Blatt eines Flugplatzes, „Zur Route hinzufügen“ (mit einem Flug) fügt ihn dort ein, wo er die Route am wenigsten verlängert; ein Ort, der schon auf der Route liegt (ihr Start, ihr Ziel, einer ihrer Punkte), lässt diese Schaltfläche aus, der Grund steht darunter. Esc oder das Kreuz schließt die Lupe und entfernt die Markierung. Ohne Luftfahrtbasis auf diesem Gerät sagt die Lupe es, mit derselben Geste wie im Kraftstoff, statt „Kein Ort gefunden“. Lufträume (R, D, P) lassen sich noch nicht suchen.

<a id="maps-coverage"></a>**Abdeckung.** Die Ebene „Abdeckung“ (in der Ebenenliste, anfangs aus, nur über ihr Kästchen eingeschaltet) färbt die Flugplätze danach, was dieses Gerät von ihren Verfahren liefern kann: **grün**, sie liegen vor (veröffentlicht, von Hand erfasst oder auf diesem Rechner gelesen); **orange**, sie liegen vor, sind aber nur teilweise gelesen (Seiten nicht gelesen, Verfahren zu prüfen: die Karte des Flugplatzes sagt, wie viele), oder sie werden auf Anfrage gelesen (Frankreich über das eAIP des SIA, ein Staat mit lesbaren Tabellen, ein Flugplatz der lokalen Little-Navmap-Datenbank); **rot**, nichts Lesbares (nur Bilder, Fließtext, nichts auf diesem Rechner). Die Legende (die „i“-Schaltfläche des Datenblocks) zeigt eine Zeile pro Farbe, solange die Ebene sichtbar ist. Nur die sichtbaren Flugplätze werden abgefragt. Berühren Sie einen Flugplatz: Seine Karte ergänzt eine Zeile mit Punkt, Stufe und Grund („veraltet“, wenn die vorliegenden Verfahren aus einem früheren Zyklus stammen, dann die Zahl der vorliegenden SID, STAR und Anflüge). Kann das Gerät diese Auskunft nicht geben, wird die Ebene nicht angeboten.

<a id="maps-weather"></a>**Profil und Cursor.** Im Datenblock unter der Karte schneidet das Vertikalprofil die Route von Anfang bis Ende: das Gelände, die
Lufträume, in die Sie auf der geplanten Höhe einfliegen, und die Flugbahn in Violett. Fahren Sie mit dem Finger über das
Profil: Ein blauer Cursor folgt ihm, und derselbe Cursor stellt sich auf der Karte ein. Tippen Sie auf die Route auf der
Karte, um ihn dorthin zu setzen. Die Zeile unter dem Profil sagt, was unter dem Cursor liegt: Entfernung ab dem Abflug,
geplante Höhe und Geländehöhe (beide über dem Meeresspiegel, AMSL), Höhe über Grund (ihre Differenz) und der Luftraum, in dem Sie sich an dieser Stelle befinden. Unter der Karte zeigt dieser
Datenblock das Profil; die Liste der Lufträume an einem Punkt oder die Meldepunkte eines Flugplatzes öffnen sich an
seiner Stelle, wenn Sie sie verlangen, und das Profil kommt beim Schließen zurück. Der Wolkenchip, (die drei Chips — Profil, Wolke, „i“ — stehen immer in der obersten Zeile rechts; einer ohne Inhalt ist nur ausgegraut), ersetzt es (der Profilchip bringt es zurück) durch den
Wetterschnitt entlang der Route (Wind, Temperatur, Wolken, Vereisung) auf der Flughöhe; der Schnitt folgt demselben Cursor, und ein Tippen darauf
verschiebt ihn. Die Schaltfläche „Streckenwetter“ ist die einzige Aktion: sie zeigt die bereits gespeicherte Vorhersage, liest sie sonst und nennt dann das über die Streckenmitte gewählte Modell („Streckenwetter · AROME 12 h“); ist der Lauf älter als 12 h (auf dem Gerät gespeicherte Vorhersage, offline), wird sein Alter in Worten gesagt, als Warnung („AROME, Lauf vom 29/11 um 12 h UTC (vor 28 h)“); dieser Name steht in einer Zeile über dem Schnitt, nicht nur im Tooltip der Schaltfläche; ab dem Antippen sagt das Blatt „Streckenwetter wird gelesen…“ mit den verstrichenen Sekunden und die Schaltfläche ist belegt (zehn Antippen sind ein Lesen); das Lesen endet nach 20 s; das Ende wird immer gesagt: der Schnitt oder der Grund (offline, Tageslimit, über 20 s, HTTP-Antwort, nichts erhalten, Flug ohne Höhe) mit „Erneut versuchen“. Der letzte Chip „i“ (ausgegraut, solange die Zeichnung keine Legende hat) öffnet über dem Profil seine Legende (was jede Linie, Fläche und Marke ist); ein Wischen über den Wetterschnitt bewegt den Cursor wie beim Profil. Profil und Schnitt werden auf die genaue Höhe des Blocks gezeichnet, ihre Entfernungsachse bleibt immer sichtbar: in einem niedrigen Block entfallen Höhenbeschriftungen, nie die Achse.

<a id="maps-profile-spaces"></a>**Die Lufträume des Profils.** Das Profil zeigt nur die Lufträume, in die der geplante Vertikalweg eintritt (auf 500 ft genau); sich überlappende Sektoren einer Familie (die CTAs von Dublin) bilden dort eine Hülle, nach der Familie benannt; Free-Route-Luftraum (FRA) und W- oder Wetterforschungsgebiete erscheinen nur bei eingeschalteter Ebene „Andere Lufträume“; höchstens sieben Lufträume werden benannt, die übrigen in der Liste darunter. Die Luftstraßen, denen die Route folgt, sind dort benannte Blöcke („UN460“, Untergrenze – Obergrenze): Wo ein Luftraum höherer Klasse (A bis D) sie überdeckt, wird dieser gezeichnet, nicht die Luftstraße; ein Luftraum der Klasse F überdeckt nichts. Lufträume der Klassen E, F und G werden hell hinterlegt und zuletzt benannt, damit sie nichts verdecken.

**Die Lufträume nach Zoom und Komplexität.** Die Anzeige hängt nur vom Zoom und von der Komplexitätsstufe ab: alle Räume, die großen Familien (FIR und UIR, TMA und CTA, CTR) eingeschlossen, werden im Korridor des Flugs gelesen, solange „Nur rund um den Flug“ angehakt ist, sonst auf der ganzen Ansicht (die Hinweise sagen es und wie man mehr sieht); jede Familie erscheint bei ihrer Zoomschwelle, die eine Komplexitätsstufe um eine Stufe verschiebt. Die Größe des Blatts ändert nichts. FIR gibt es in den veröffentlichten Datenbanken nur für Frankreich.

**Das Blatt eines Luftraums.** Tippen Sie einen Luftraum an — seinen Block im Profil oder seine Zeile in der Liste der Lufträume an einem Kartenpunkt (kein Überfahren: ein Finger hat keines, und Bedingungen reichen über mehrere Zeilen) — und sein Blatt öffnet sich: Name und Art (ein P sagt „verboten“), Grenzen, die veröffentlichte Aktivierung (AZBA, NOTAM), Zeiten und AIP-Bedingungen, wenn die Datenbank sie führt, Stelle und Frequenz, Quelle und Datum. Für R-, D-, TSA- und TRA-Gebiete bleibt eine offene Zeile: „tatsächliche Aktivität unbekannt: nur veröffentlichte Zeiten (weder NOTAM noch AZBA gelesen)“. Sieben Zeilen, dann „n weitere“. Die aktuelle SIA-Datenbank führt die Zeiten und Bemerkungen noch nicht: das Blatt sagt es. Im Profil wählt ein erstes Antippen eines Blocks ihn aus (er wird hervorgehoben, sein Name und seine Grenzen erscheinen über dem Profil mit einer Schaltfläche „Blatt“); ein zweites Antippen dieses Blocks oder die Schaltfläche öffnet das Blatt; ein Antippen anderswo wählt nichts: das Profil wird nie ohne ausdrückliche Geste ersetzt. Das Blatt behält den Stapel der Lufträume des Punkts: Blöcke Untergrenze → Obergrenze auf der Höhenskala, auf ihre Grenzen zugeschnitten (nie leer), der gewählte hervorgehoben; ein Antippen eines Blocks wechselt das Blatt. Es steht in breiter Ansicht neben dem Stapel, am Telefon darunter, wo der Stapel oben bleibt, während das Blatt scrollt.

**Im Blatt einer Zone R, D oder P.** Neben dem Code der übliche Name wie veröffentlicht („R 12 — MONT SAINT MICHEL“); danach, wenn die Datenbank sie führt, die Art der Gefahr und die Stelle mit den Einflugbedingungen (ENR 5.1 des AIP von Frankreich: Französisch, dann Englisch in derselben Zelle, wie veröffentlicht, nie übersetzt), die Zeiten, die Bedingungen und Bemerkungen des AIP, Stelle und Frequenz sowie die Quelle mit dem Zyklus des Textes. Eine Zone von openAIP wird als von der Gemeinschaft gepflegt bezeichnet. Ein Feld, das die Quelle nicht angibt, zeigt nichts: Zeiten werden nie erfunden.

<a id="maps-profile-zoom"></a>**Profil zoomen.** Um das Profil genau zu lesen, zoomen Sie auf einen Teil des Fluges: mit zwei Fingern spreizen oder zusammenziehen (die Mitte der Finger bleibt an ihrem Platz) und mit zwei Fingern ziehen, um das Fenster zu verschieben; ein einzelner Finger bleibt der Lese-Cursor. Die Höhenskala passt sich an das an, was das Fenster zeigt (daher kommt die Genauigkeit), die Entfernungsmarken (NM) rücken mit zusammen, und Punkte außerhalb des Fensters werden nicht gezeichnet. Ein Doppeltipp führt zum ganzen Flug zurück, ebenso die Schaltfläche „Ganzer Flug“, die in der obersten Zeile erscheint, solange das Profil gezoomt ist. Am Bildschirm: das Mausrad zoomt um den Zeiger (mit Strg immer; ohne Strg, außer das Profil scrollt mit der Seite; das seitliche Feld von Kraftstoff bleibt an seinem Platz, das Mausrad zoomt dort auch), das horizontale Mausrad verschiebt das verengte Fenster, Ziehen auch (beim ganzen Flug ist das Ziehen der Lesecursor), Umschalt + Ziehen zeichnet ein Rechteck über die Entfernungen und zoomt es, ein Doppelklick führt zum ganzen Flug zurück. Der Zoom bleibt, solange die Seite geöffnet ist und die Route sich nicht ändert; er wird nie gespeichert. Der Wetterschnitt wird genauso gezoomt (dieselben Gesten, dieselbe Schaltfläche „Ganzer Flug“), und das Fenster ist für beide dasselbe: zoomen Sie in einem, wechseln Sie mit dem Chip zum anderen, und Sie finden denselben Flugabschnitt; der Schnitt passt auch seine Höhenskala an das an, was er zeigt.

**Der Einsatz des Fluges.** Trägt der Flug einen Einsatz, steht der Chip „Einsatz <Kennung>“ in der Kopfzeile des Blatts, rechts von „Ebenen“: Ein Antippen öffnet das Einsatzblatt in Kraftstoff (derselbe Chip wie in der Kopfzeile von Kraftstoff). Ein Flug ohne Einsatz hat keinen Chip.

**Ein feststehender Bildschirm.** Nichts zwischen Kopfzeile und Karte: die Karte und der Datenblock füllen den Bildschirm, und nichts scrollt außer dem Inhalt des Blocks. Die Schaltflächen liegen auf der Karte: rechts von oben „Route bearbeiten“ (der Stift), „Zentrieren“, der Kartenmodus, „Auf der Karte bearbeiten“ (die vier Pfeile) und zuletzt der Vollbildmodus (Esc verlässt ihn). „Ebenen“ sitzt auf der Zeile des Blatts, links von seinem Griff, neben dem, was es öffnet; ohne etwas zu zeichnen besteht das Blatt nur aus dieser Zeile. Der Block ist ein Blatt: Ziehen Sie seine obere Zeile (den kleinen Balken; in normaler Höhe trägt die Zeile über einem Profil oder Schnitt keinen Titel, nur die drei Chips) nach oben, um ihn zu vergrößern, nach unten, um ihn auf diese Zeile zu verkleinern, was der Karte die ganze Höhe
lässt; ein Tippen auf die Zeile klappt ihn ein oder bringt ihn auf seine normale Höhe zurück.

**Sechs Kartenmodi.** Die Modus-Schaltfläche rechts auf der Karte zeigt den gewählten Modus; tippen Sie darauf, um die
sechs Modi zu sehen. „IFR unten“: untere Flugwege, Lufträume, Mindesthöhen und Funkfeuer. „IFR oben“: obere Flugwege
(UN…, UM…), Lufträume über FL195. „VFR“: topografischer Hintergrund mit Städten, den für VFR wichtigen Lufträumen,
Meldepunkten und Hindernissen. „Topo“: der OpenTopoMap-Hintergrund (Gelände und Höhenlinien in seinen Kacheln; „© OpenTopoMap, © OpenStreetMap“ unter dem „i“), nur mit Flugplätzen, Städten und Hindernissen, ohne Rennbahnen und ohne RTBA; das Feld „Höhenlinien“ ist auf diesem Hintergrund ausgegraut (er trägt seine eigenen); kommen seine Kacheln nicht, sagt es die Karte („Topografischer Hintergrund nicht verfügbar: Ersatzhintergrund“) und nimmt den früheren Hintergrund mit Geländeschattierung und unseren Höhenlinien (alle 500 ft oder 100 m je nach Ihrer Einheit, die Zähllinien beschriftet) wieder auf, das Feld wirkt dann; ein angekreuztes Feld „Höhenlinien“, das nichts zeigt, sagt, dass sie erst ab Zoom 9 erscheinen. Das Feld „Geländeschattierung“ schaltet das Relief in den Ansichten aus, die es haben (VFR einer Missionskarte, Ersatzhintergrund), und der Gradrahmen (Breiten- und Längengrade) ist in der VFR- und der topografischen Ansicht angekreuzt. „OAT“: Militärflug, das IFR
Ihrer Flughöhe plus die Luftbetankungsstrecken, die NAT-Tracks des Tages, die Gebiete R, D, P, TSA, TRA, CBA und das
Tiefflugnetz in allen Höhen. „Auto“ wählt nach der Flugfläche Ihres Flugs (IFR oben ab FL195). Der Modus bleibt auf
diesem Gerät erhalten.

**Je näher Sie zoomen, desto mehr zeigt sie.** Von weitem zeigt die Karte nur die großen Flugplätze, die Flugwege und
ihre Namen. Näher: die Punkte der Flugwege (Dreiecke und Funkfeuer), die Mindestflugfläche jedes Flugwegs („F195“), dann
die Länge des Abschnitts, sein Kurs („097°“), die Meldepunkte und die Hindernisse. Aus der Nähe trägt jedes Hindernis
seine Höhe über Grund und die Höhe seiner Spitze in Klammern („434 AGL (771)“). Ein Flugplatz wird so gezeichnet, wie die Datenbank ihn beschreibt: ein Graspistenflugplatz ist ein Flugplatz, ein Flugplatz ohne veröffentlichten Status wird wie die anderen gezeichnet; UL-Plätze und Flugplätze mit beschränkter Nutzung erscheinen aus der Nähe und lassen sich antippen, sobald sie gezeichnet sind. Fehlt der Platz, weicht die Kennung eines Flugplatzes den Punkten der Route, den Meldepunkten und den Funkfeuern: Sie wird bei diesem Zoom nicht geschrieben, sein Symbol bleibt, und Antippen öffnet sein Blatt.

<a id="maps-layers"></a>**Ebenen.** Die Ebenen-Schaltfläche links auf der Karte öffnet im Datenblock, anstelle des Profils, die Liste dessen, was die Karte zeichnet (das ✕ bringt das Profil zurück). Zuerst, unter der Flugauswahl, der Regler „Komplexität“: Er wirkt, als wäre der Zoom ein anderer, eine Zoomstufe pro Raststellung (−4 bis +4) — nach links weniger, nach rechts mehr Details. Was jeder Zoom zeigt, legt der Administrator fest (Einstellungen, Karte „Verwaltung“). Dann die Zeile „Flugplätze“, ohne Kästchen: Flugplätze werden immer angezeigt; darunter ihre fünf Zeichen, jedes mit seinem Wort: befestigte Piste, keine bekannte befestigte Piste, Wasserfläche, militärisch oder privat, Hubschrauberlandeplatz. Dann die
Luftraumfamilien (TMA / CTR, D / R / P, FIR, andere), untere und obere Flugwege, Funkfeuer, Flugwegpunkte,
VFR-Meldepunkte, Hindernisse, Mindesthöhen, Städte, Gradnetz, Ausweichflugplatz, Namen der Lufträume, Namen der
Flugwege. Haken setzen oder entfernen: die Karte folgt, und Ihre Wahl bleibt für diese Einstellung auf diesem Gerät
erhalten. „Alles zurücksetzen“ kehrt zur ursprünglichen Wahl zurück. Ganz oben beschränkt „Nur rund um den
Flug (schneller)“, in IFR vorgewählt, Lufträume und Flugwege auf die Umgebung des Flugs: Der Titel des Bereichs endet dann
mit „rund um den Flug“, und der Chip „i“ sagt, dass außerhalb des Korridors nichts gelesen wird; ohne Haken („sonst die
ganze Ansicht“) wird die ganze Ansicht gelesen, überall gleich dicht, nur nach der Komplexität gefiltert — außer bei einer
Ansicht von mehr als 3 000 NM Breite, die trotzdem rund um den Flug gelesen wird (das Kästchen sagt es, mit Grund). Das Abwählen senkt bei einer breiten Ansicht sofort die Komplexität (eine Zeile sagt es); Sie können sie wieder erhöhen, und erneutes Anwählen gibt die vorherige zurück. Aus der Nähe wird
ohnehin alles gezeichnet. Jedes Element der Karte hat seinen Zoombereich: VFR-Meldepunkte
erscheinen erst ganz nah, CTR aus der Nähe, TMA in mittlerer Ansicht, FIR von weitem. Auch die Größe der Karte zählt: In
einem kleinen Rahmen (Telefon, Fenster der Doppelansicht) zeigt sie bei gleichem Zoom weniger Elemente als in einem
großen, als wären Sie weiter weg (der Zoom wird um den Mittelwert aus Höhe und Breite des Rahmens korrigiert, 900 px
bedeuten keine Korrektur). Unter ihrer Schwelle sagt eine angehakte Ebene es in der Zeile unter ihrem Kästchen: „Ebene bei diesem Zoom ausgeblendet: hineinzoomen.“ (die oberen Flugwege; die Städte, unter der Schwelle der Mittelstädte). Die Zeile folgt dem Zoom; ihr Platz bleibt gehalten, solange die Ebene angehakt ist.

<a id="maps-airspaces"></a>**Antippen oder darüberfahren für mehr.** Tippen, klicken oder fahren Sie über den Namen eines Flugwegs, die
Beschriftung eines Luftraums oder eine Windfieder: eine kleine Blase nennt das Wesentliche in zwei Zeilen — für einen
Flugweg den Abschnitt (Punkt → Punkt), seine Länge, seine Kurse, Unter- und Obergrenze; für einen Luftraum seinen Namen
und seine Grenzen in AIP-Schreibweise („TMA 8 AQUITAINE 2000|FL145 D“). Anderswo in einem Luftraum angetippt, zeigt der
Datenblock unter der Karte die Lufträume unter Ihrem Finger, einen oder mehrere, anstelle des Profils: ein Diagramm der
Höhen wie das Vertikalprofil (eine nummerierte Säule je Luftraum, von der Untergrenze bis zur Obergrenze), dann die
nummerierte Liste mit ihren Grenzen, gelesen wie die senkrechte Achse: das Höchste oben (Nummer 1 ist der Luftraum mit der höchsten Obergrenze, links im Diagramm), das Niedrigste unten. FIR, UIR, SIV und Kontrollsektoren ohne Grenzen, wie jeder Luftraum von der Oberfläche bis zur Obergrenze, werden weder gezeichnet noch gezählt (man durchfliegt sie nicht): ihre Namen stehen in einer eingeklappten Zeile „Auch hier (n)“ unter der Liste und in einer letzten grauen Zeile der Hinweisblase („Auch hier: FIR PARIS · SIV POITIERS“), die FIR oder das SIV, das man ruft, ohne Säule. Das ✕, Escape oder ein Tippen auf eine leere Stelle der Karte schließen ihn und das
Profil kommt zurück, ein weiteres Tippen auf Lufträume ersetzt ihn; die Karte zu bewegen lässt ihn stehen. Die Karte
bewegt sich nicht und ändert ihre Größe nicht. Die Hinweisblase beim Darüberfahren folgt dem Zeiger, bleibt 5 Sekunden,
macht der nächsten Platz und schließt sich mit einem Tippen woanders oder einer Kartenbewegung. Über einer
Funkfeuer-Anlage nennt die Blase Art, Kennung und Frequenz; wo mehrere Anlagen am selben Ort stehen, behält die Karte
die nützlichste (VOR, TACAN oder DME, dann NDB, dann ILS) und die Blase nennt die anderen („auch hier: ILS 25L BG
109.9“). Auf dem Profil geben Finger oder Maus ebenso die durchflogenen Lufträume an.

<a id="maps-vfr"></a>**Die VFR-Meldepunkte eines Flugplatzes.** Fahren Sie mit der Maus über einen Flugplatz: seine Meldepunkte und die
Abläufe aus seinen VAC-Karten leuchten auf (benannte Kreise, Linien zwischen den Punkten). Auf der Karte trägt ein
Meldepunkt nur sein Kurzzeichen („NA“, „E“, „SE“ …), damit die Karte lesbar bleibt; der lange Name steht in der Blase
und in der Liste. Tippen Sie den Flugplatz an: Die Karte zoomt auf seine Punkte, wenn sie gedrängt sind, und der
Datenblock unter der Karte gibt anstelle des Profils die Liste der Punkte (Kurzzeichen, langer Name, Einschränkungen),
die Abläufe (mit der VAC-Seite), dann die Anweisungen der VAC, seitenweise eingeklappt; er scrollt, wenn der Inhalt lang
ist. Er bleibt offen, während Sie die Karte bewegen: das ✕ oder Escape schließen ihn und das Profil kommt zurück, ein
anderer Flugplatz ersetzt ihn. Das Antippen eines Meldepunkts öffnet ebenso den Inhalt seines Flugplatzes, dieser Punkt
zuerst. Im VFR-Modus werden die Punkte des Abflug- und des Ankunftsflugplatzes automatisch gezeigt. Ein Ablauf ist eine dünne durchgezogene Linie, von der Analyse gelesen oder vom Autor geprüft (die geprüfte Route ersetzt dann die gelesenen Abläufe des Flugplatzes); eine bloße Gerade zwischen zwei Meldepunkten, wenn keine Spur gelesen ist, ist dünner und blass; der Strich bleibt Varianten vorbehalten. Diese Daten werden
automatisch aus den VAC extrahiert: Sie sind mit „zu prüfen“ gekennzeichnet und nicht die veröffentlichte Route; die
VAC-Karte hat Vorrang. Wurde der Flugplatz von Hand analysiert, sagt der Block es, die Routen tragen ihren Namen, ihre
Bahnen und Bedingungen, eine gelesene Spur folgt der VAC-Karte und ein Pfeil kennzeichnet eine
Einbahnroute. Die Meldepunkte der Datenbank sind immer da, schwarz für Flugzeuge und grün für Hubschrauber; die Abläufe
und Anweisungen der VAC kommen hinzu, sobald der Administrator sie importiert hat (Einstellungen › Wartung). Ein Meldepunkt ist eine einzige Zeile in der Liste und eine einzige Beschriftung auf der Karte, auch wenn Datenbank und
VAC-Karte ihn beide nennen: die Zeile behält die Beschreibung und die veröffentlichte Position der Datenbank und sagt „VAC-Position 1,2 NM entfernt“,
wenn die VAC-Karte ihn mehr als eine halbe Meile davon setzt.

<a id="maps-started"></a>**Im Flug.** Sobald der Flug in Kraftstoff gestartet ist, zeigt die Karte, wo Sie sein sollten (hohles Flugzeug,
„geplant 14:32Z“), und wo Sie sind (volles Flugzeug, nach Ihrem Kurs gedreht, mit der gepunkteten geflogenen Spur seit dem
Abflug, die ein Wechsel des Tabs nicht verliert). In den Notizen des Datenblocks, unter dem Profil, nennt eine Zeile die Abweichung: voraus oder verspätet (Minuten und NM), wie viele NM neben der
Route, und Ihre Höhe gegenüber der geplanten; das Profil zeigt beide Höhen. Aus der Nähe trägt jeder Punkt seine
voraussichtliche Zeit (ETA) unter seinem Namen, nie über einem Flugplatz, in UTC („14:52Z“), die Ortszeit in Klammern bei Abflug und Ankunft. „Folgen“ hält die Karte auf Ihrer Position; ein Verschieben der Karte beendet es. Die Schaltfläche erscheint nur, wenn die Position bekannt ist, und zwar nicht gedrückt: die Karte bewegt sich nie von allein unter Ihrem Finger (einzige Ausnahme: Sie kommen über die Zeile „Flug läuft › Karte“ des Status, dann wird sie gesetzt, sobald die Position bekannt ist, falls Sie die Karte nicht verschoben haben). Geht die Position verloren und kehrt zurück, kommt sie nur gedrückt zurück, wenn sie es war und Sie die Karte inzwischen nicht verschoben haben. „Folgen“ ändert nie den Zoom: Passen das Flugzeug und seine geplante Position (das hohle Flugzeug „geplant 14:32Z“) zusammen in die Ansicht, wird die Karte auf ihre Mitte zentriert; sonst auf das Flugzeug, das immer Vorrang hat. Ohne
Position (GPS oder Netz nicht aktiviert) gibt es keine Schaltfläche „Folgen“ (auch keine ausgegraute: sie erscheint erst, wenn die Position bekannt ist), eine Benachrichtigung sagt es einmal, die Zeile bleibt in den Notizen, mit einer Schaltfläche „Position aktivieren“; eine Position, die älter als 2
Minuten ist, erscheint grau. Die Zeile endet mit der Quelle der Position: GPS, Netz, IVAO, VATSIM, X-Plane oder Little
Navmap. Die voraussichtlichen Zeiten erscheinen auch für einen in Kraftstoff datierten Flug, vor dem Abflug. Nach der Ankunft ersetzt die Notiz „Angekommen“ die Zeile und „Folgen“ verschwindet; eine Ausweichlandung wird in den Notizen genannt.

**Die Flugverfolgung.** Während eines gestarteten Fluges liegt eine Verfolgung UNTER der Karte (nie darüber: sie verdeckt weder das Flugzeug noch die Route): auf dem Telefon eine Zeile — „LUGEN 5 min → 124°“, der nächste Punkt, die Zeit bis dorthin und der folgende Kurs, der des Navigationsplans —, die man antippt, um sie zu öffnen (sie startet eingeklappt; aufgeklappt klappt sie das untere Blatt auf seinen Griff zu, und das Öffnen des Blatts klappt sie auf ihre Zeile zu: immer nur ein Bereich aufgeklappt, die Karte behält mindestens die halbe Höhe); ab 1 000 px Bildschirmbreite eine 340-px-Spalte rechts der Karte, die schmaler wird. Geöffnet: NÄCHSTER PUNKT (Zeit und Entfernung, „danach Kurs … nach …“), dann drei Felder: SINKFLUG (Zeit und Entfernung bis zum Sinkflugbeginn oder „im Sinkflug“), GEPLANT AM PUNKT (die geplante Zeit und der Restkraftstoff) und SICHERHEIT. Ohne echte Position sagt die Zeile „Nach dem Plan — GPS oder Netz nicht aktiviert“. Keine Geschwindigkeit wird erfunden: ohne echte Grundgeschwindigkeit und ohne wahre Fluggeschwindigkeit im Datenblatt nennt die Zeile den Punkt, seine Distanz und den Kurs („NEPIX 62 NM → 125°“), ohne Zeit; aufgeklappt sagt die Verfolgung warum, mit „Datenblatt ergänzen“, und Vorsprung oder Verspätung wird in NM gesagt. Der Navigationsplan behält dann seine Abschnitte, Distanzen und Kurse, seine Zeiten „—“, und nennt die Ursache einmal, oben (nicht, wenn die aufgeklappte Verfolgung daneben sie schon nennt); auf dem Telefon nimmt der Kurs über Grund die Spalte des Steuerkurses ein (auf einem breiten Bildschirm hat er seine eigene Spalte). „Geplant am Punkt“ zeigt Kraftstoff nur für einen Flug mit Berechnung. Ist der Flug gestartet, aber die Verfolgung hat nichts zu sagen, sagt es die Zeile an ihrer Stelle, ohne Geste: „Flugverfolgung nicht verfügbar: eine Missionskarte wird angezeigt / der Flug ist angekommen / die Route hat weniger als zwei Punkte / weder Position noch Kalkulation aus Kraftstoff / Position unbekannt.“; und ist der laufende Flug eine andere Route als die der Karte: „Flug läuft: A → B. Die Karte zeigt eine andere Route.“ (nur gesagt, wenn der Verlauf wirklich abweicht: weicht nur der Start oder die Phase ab, übernimmt die Karte den Flug des Rahmens von selbst wieder, außerhalb der Bearbeitung der Route, und die Verfolgung kehrt ohne Satz zurück) **Die Live-Markierung.** Am Boden fordert die Karte mit dem Simulator vom Rahmen alle 2 s eine Position an und zeichnet die Flugzeugmarkierung und ihre Spur zwischen zwei Schreibvorgängen des Flugs, ohne die Karte neu zu zeichnen; sie bewegt sich nur ab 2 m oder 3°, und im Stand wird nichts neu gezeichnet; ohne Position seit 20 s kehrt die im Flug geschriebene Markierung zurück.

**Höhenwinde.** Hat Kraftstoff die Windvorhersage in der Flughöhe, zeigt die Karte sie als Windfiedern entlang der
Route: an jedem Punkt und alle 50 NM zwischen zwei Punkten. Der Schaft zeigt, woher der Wind kommt; ein Wimpel steht für
50 kt, eine Fieder für 10 kt, eine halbe Fieder für 5 kt. Tippen Sie eine Fieder an (oder fahren Sie mit der Maus
darüber): die Blase nennt Richtung, Stärke, Temperatur, Flughöhe und die Stunde der Vorhersage. Die Windfiedern liegen nie auf
der Routenlinie: sie sind versetzt, eine links der Flugrichtung, die nächste rechts, mindestens 48 Bildschirmpunkte
voneinander entfernt. Die Ebene „Höhenwinde“ blendet sie aus.
Die Windfiedern werden aus derselben Vorhersage wie der Wetterschnitt gelesen (nichts weiter wird abgefragt): hat der Schnitt Wind, hat ihn die Karte. Wo das gewählte Modell die Route nicht abdeckt (die Streckenmitte wählt es), gibt es keinen Pfeil: die Blase sagt „Hier kein Wind (außerhalb ARPEGE)“; nie derselbe Pfeil wiederholt. Die Aktion „Streckenwetter“ liest dann das abdeckende Modell (GFS) für diese Lücken, und jede Windfieder nennt ihr Modell in der Blase. Auf einer Ansicht von mehr als 3 000 NM Breite (eine Route auf einen anderen Kontinent) sind die Windfiedern ausgeblendet und die Hinweise sagen es: zoomen Sie hinein, um sie zu sehen.

**Online-Lotsen.** Die Ebene „Online-Lotsen (IVAO / VATSIM)“ (anfangs aus) liest die öffentlichen Feeds beider Netze alle 90 s, solange sie an ist. Jeder Lotse ist ein kleines Kästchen an seinem Flugplatz, in der Farbe seines Netzes (IVAO cyan, VATSIM orange), Buchstabe und Rand weiß, bei Tag wie bei Nacht; Antippen nennt die Positionen, ihre Frequenzen und ihr Netz. Der Bereich eines besetzten Lotsen ist innen mit einem Band in der Farbe seines Netzes umrandet, nur an seiner Außenkontur: für einen Turm die CTR, die seinen Flugplatz enthält; für einen Anflug die ganze TMA-Familie über seinem Flugplatz; für eine Zentrale die FIR ihres Codes. Liegen mehrere Familien über dem Flugplatz, sagt die Datenbank nicht welche: nur das Kästchen bleibt, und seine Blase sagt „Bereich der Datenbank nicht bekannt.“. Während eines gestarteten Flugs sagt die Flugverfolgung „Im Bereich: ZZEX_APP 120.500 (IVAO)“, wenn das Flugzeug in seiner Höhe im Bereich ist, und „Bald: … · 2 min“, wenn es in den nächsten 2 Minuten oder 5 NM einfliegt (eingeklappt sagt es die Zeile kurz: „ZZEX_APP 2 min“); vor jeder Zeile steht die Plakette des Netzes, dieselbe wie auf der Karte, und „Bald“ steht in der Warnfarbe; eine Notiz sagt es einmal je Lotse und schließt sich nach 8 s; Antippen zeigt den Luftraum. Eine Höhe außerhalb der Grenzen des Luftraums sagt nichts. Die Einflugwarnung kommt, solange die Karte geöffnet ist.

![Die Plaketten der Online-Lotsen an einem Flugplatz, bei Nacht und bei Tag: IVAO-Turm und ATIS in Cyan, VATSIM-Rollkontrolle in Orange, Buchstabe und Rand weiß](manual/img/atc-pastilles.png)

**Stufen.** Legt die Route in Kraftstoff an einigen Punkten eine Flugfläche fest, zeichnet das Profil die Stufen:
Steigflug, Reiseflug, neuer Steig- oder Sinkflug, mit neu berechnetem Ende des Steigflugs und Beginn des Sinkflugs.
Die Wegpunkte der Route sind auch auf dem Profil markiert.

**Steig- und Sinkflug.** Die violetten Rauten markieren das Ende des Steigflugs (TOC) und den Beginn des Sinkflugs
(TOD), auf der Karte wie im Profil. Sie stammen aus der Berechnung in Kraftstoff; ohne sie schätzt die Karte sie mit
üblichen Steig- und Sinkraten und schreibt dann „≈“ vor TOC / TOD auf der Karte („≈ TOC“) und dahinter im Profil („TOC ≈ 62 NM“). Wenn der Platz knapp ist, schreibt die Karte zuerst den Namen des Flugplatzes, dann die
Pistennummern, die Funkfeuer, die Verfahren, die Route (Namen, Zeiten, TOC / TOD), zuletzt den Rest; eine geschätzte
Zeit oder der Name von TOC / TOD gleitet entlang der Route, bevor sie entfällt (die Raute bleibt).

**Ein Flug, der eine Mission nennt.** Die Karte bleibt die des Flugs, mit allem, was sie kann (Wetter, Verfahren, Routenbearbeitung, Ebenen-Felder, vorgeschlagene Routen); die Mission wird darübergelegt: ihre Gebiete, ihre Punkte mit Rolle (Abflug, Ankunft, Ziel …) und oben links ein Fenster mit Titel, Kennung, Familie und zwei Listen: „Mitgelieferte Karte“ („Flug“ zuerst, dann die Karten der Mission: eine zu wählen zeigt sie an Ort und Stelle, Kraftstoff bleibt daneben, „Flug“ kehrt zum Flug zurück) und „Ansicht“.

**Die Missionskarten.** Eine Mission öffnet sich aus Missionen („Auf der Karte ansehen“) oder aus dem Fenster eines Flugs, der sie nennt; ein Fenster oben links auf der Karte ist der einzige Ort, um Mission, mitgelieferte Karte (Übersicht, Ziel, Detail…) und Ansicht zu wählen; die Ebenen stellen nur ein, was angezeigt wird.
Jede Karte
wird wie im Studio neu gezeichnet: gleicher Rahmen, gleiches Anzeigeprofil, mit den Punkten der Mission, ihren
schraffierten Gebieten und ihrer Route. Das Vertikalprofil zeigt dann das der Mission.
Eine mitgelieferte Karte (im Fenster eines Flugs gewählt oder „Auf der Karte ansehen“ in Missionen) zeigt: eine Leiste oben nennt Titel, Kennung, Familie, die gezeigte mitgelieferte Karte und, wenn es mehrere gibt, deren Auswahl (höchstens sieben). Gebiete sind eine leichte Fläche mit ihrem Namen, Punkte tragen ihre Rolle (Abflug, Ankunft, Ziel …), und die Legende („i“) benennt sie. Die Ansichtsliste der Leiste hängt von der Familie der Mission ab: zivil, VFR, IFR und nur Hintergrund; militärisch, VFR, topografisch, IFR und Tiefflug-Transit (RTBA und Luftbetankung); Rettung, Suche, Zoll, VFR, topografisch, IFR niedrig und IFR hoch. Der Strich „−“ der Leiste klappt sie ein (nichts wird abgebrochen: eine Schaltfläche der Spalte rechts der Karte öffnet sie wieder). Das Kreuz der Leiste einer Mission in Vorbereitung fragt zuerst nach: „Die Vorbereitung der Mission abbrechen?“; abgelehnt ändert sich nichts; bestätigt verschwinden die Leiste, die gewählte Karte und die von der Mission vorgegebenen Punkte (Ihre anderen Punkte bleiben) und man ist zurück beim Flug mit allen seinen Ebenen; eine andere Mission wählt man in der Ebenenliste. Die Karte öffnet sich in der Ansicht ihres Zwecks: das Profil im YAML der Karte hat Vorrang; sonst öffnen sich Ziel-, Detail-, Treffpunkt- und Zonenkarten einer operativen Mission (SAR, MEDEVAC, FIRE, LE, ISR, COMBAT, MARITIME, AAR, AIRLIFT, COMMAND: alles außer kommerziell) in VFR Topo (Relief, Hindernisse, VRP, VFR-Flugplätze, untere Lufträume), die Übersichtskarte und eine kommerzielle Mission behalten die Ansicht des Fluges. Das Banner bietet „Ansicht“: VFR Topo, IFR oder Nur Hintergrund; die Wahl wird für diese Karte auf dem Gerät gemerkt, und das Entfernen des Banners gibt die Ansicht des Fluges zurück.

**Eine Mission in mehreren Teilen.** Die Karte zeigt nur, was der Pilot sehen darf: Was zu einem noch nicht geöffneten Teil gehört (ein Ort, eine Zone, das Ziel), wird weder gezeichnet noch genannt, nichts verrät auch nur, dass es ihn gibt; öffnet sich der Teil im Flug, erscheinen seine Orte. Der Stand der geöffneten Teile ist der, den „Zuordnung der Missionen“ auf diesem Gerät bewahrt: fehlt er oder ist die Mission nicht Ihre, bleibt die Karte beim sichtbaren Teil. Eine Mission ohne verborgenen Teil wird wie immer gezeichnet.

<a id="maps-edit"></a>**Die Route auf der Karte ändern.** Tippen Sie auf „Auf der Karte bearbeiten“ (die vier Pfeile, rechts auf der Karte; ein Einklappbereich „So geht es“ oben links auf der Karte zeigt die Hilfe des Modus): die Wegpunkte erhalten einen
Kreis. Ziehen Sie einen Punkt auf einen Fix, ein Funkfeuer oder einen Flugplatz: er setzt sich dort (anderswo
losgelassen, wird er ein freier Punkt, nach seinen Koordinaten benannt, etwa 4530N00030E). Um einen Punkt hinzuzufügen,
tippen Sie auf „+“ (in derselben Spalte) und dann auf die gewünschte Stelle (oder halten Sie eine halbe Sekunde gedrückt):
auf einem Fix, einem Funkfeuer oder einem Flugplatz setzt er sich dort, anderswo ist es ein freier Punkt; er wird dem
nächstgelegenen Abschnitt hinzugefügt. Ein einfaches Tippen fügt nichts hinzu: es zeigt die Blase. Tippen Sie einen
Routenpunkt an: seine Karte nennt seine Flughöhe und bietet „Entfernen“ an. Ein Punkt, den die Mission vorgibt (Treffpunkt, Ziel, Quelle; gefülltes Quadrat, „von der Mission vorgegeben“ auf seiner Karte), wird weder verschoben noch entfernt: die übrigen Punkte bleiben dem Piloten. Abflug und Ankunft bewegen sich hier nicht.
Auf dem Profil ziehen Sie eine Flughöhe nach oben oder unten: sie ändert sich ab dem Punkt, der diesen Abschnitt
eröffnet, in Schritten von FL10 (auf dem ersten Abschnitt ist es die Flughöhe des Flugs); in der Karte eines Punkts tun
„−“ und „+“ dasselbe. „Rückgängig“ nimmt die letzte Geste zurück. Jede Änderung wird sofort im Flug gespeichert, und
Kraftstoff rechnet neu; das Profil folgt. Erneutes Tippen auf die Schaltfläche (oder Esc) schließt den Modus, und die Karte lässt sich wieder mit dem Finger
verschieben. Um die Route als Text einzugeben, öffnet der Stift oben in der rechten Spalte („Route bearbeiten“) den Schritt Route von Kraftstoff. Solange der Modus aktiv ist, behält die rechte Spalte nur „Auf der Karte bearbeiten“, „+“, „Rückgängig“, „Zentrieren“ und den Vollbildmodus.

**Eine Karte überlagern.** In „Karten des Flugs“ und im Abschnitt „Karten“ eines Flugplatzes trägt eine auf diesem Rechner georeferenzierte Karte die Schaltfläche „Überlagern“: Sie wird auf die Karte gelegt, immer nur eine, und die Ansicht bewegt sich nicht: Ein Tippen auf den Titel ihres Banners bringt die Ansicht zu ihr; liegt sie ganz außerhalb des Bildschirms, schlägt die Notiz „Überlagerte Karte außerhalb des Bildschirms.“ es mit „Anzeigen“ vor. Der Flugplatzplan einer VAC-Seite hat eine eigene Zeile, direkt unter der Zeile seiner Seite: „… · Flugplatzplan“. Eine VAC mit mehreren Seiten hat eine Zeile je georeferenzierter Seite, benannt nach ihrer Seitennummer im PDF, der von Wartung › Karten: „Sichtanflug (VAC) · Seite 2“; dieser Name ändert sich nicht, wenn eine andere Seite georeferenziert wird. Unter ihren georeferenzierten Blättern nennt eine zusammengefasste Zeile die übrigen, noch nicht georeferenzierten Seiten der VAC, „2 weitere Seiten dieser VAC sind nicht georeferenziert.“, als Link zu dieser VAC in Wartung › Karten; eine als „kein Plan“ beurteilte Seite wird nicht gezählt, und bei null entfällt die Zeile. Eine automatisch georeferenzierte Karte, eine VAC oder eine über ihre Gradmarken georeferenzierte Verfahrenskarte (Anflug, Abflug, Ankunft), trägt „automatische Georeferenzierung, zu prüfen“ im Banner der gelegten Karte; eine von Hand oder georeferenziert veröffentlichte Karte nicht. Das Banner nennt, was die Karte ist, den Flugplatz, die Art und ihren Namen (bei einem Verfahren seine Bezeichnung, ohne die Art zu wiederholen: „LFXC · IAC · RNP RWY 05“, „LFXC · SID · RWY 21 — LUGEN 1A“; ein vom Herausgeber gelesener Titel bleibt ganz), dann welches Blatt: „LFXC · VAC · Seite 2“ (der Name einer VAC, der nur ihre Art wiederholt, entfällt), „LFXC · VAC“ für eine VAC mit nur einem Blatt. Passen beide nicht auf eine Zeile, rückt das Blatt ganz in die nächste Zeile: „LFXC · IAC · RNP RWY 05“, darunter „Seite 2 · Flugplatzplan“; die Zeile des Blatts in der Liste ebenso, mit dem ganzen Namen: „Anflug RNP RWY 05“. Gekürzt wird nur, was die Karte ist, zuerst der Flugplatz, zuletzt die Bezeichnung, nie das Blatt. Ein Anflug mit mehreren georeferenzierten Seiten hat eine Zeile pro Seite. Eine Verfahrenskarte (Anflug, Abflug, Ankunft) wird über ihre Karte überlagert: auf diesem Rechner gelesen und georeferenziert, trägt sie „Überlagern“, auch wenn kein Verfahrenseintrag sie nennt; eine Karte mit mehreren Verfahren hat eine Zeile und wird nur einmal aufgelegt. Eine Anflugkarte, die sich nicht überlagern lässt, nennt in ihrer Zeile die Ursache und was zu tun ist: „IAC-Karte noch nicht auf diesem Rechner: Öffnen Sie sie, der Launcher behält und liest sie.“ (während des Lesens: „auf diesem Rechner gespeichert, Einpassung läuft“, bis das Lesen endet, auch wenn der Flugplatz erneut geöffnet wird, nie „noch nicht auf diesem Rechner“; sobald der Launcher gesagt hat, dass er die Karte behält, sagt ihre Zeile „auf diesem Rechner gespeichert“, dann, was er von ihr gelesen hat, ohne das Blatt erneut zu öffnen; lehnt er ab oder antwortet er nicht, öffnet sich das Original auf seiner Website und die Zeile behält „noch nicht auf diesem Rechner“; sobald gelesen, bietet sie „Überlagern“); für eine Karte eines früheren Zyklus, wenn dieser Rechner beim alten Zyklus geblieben ist, „IAC-Karte eines früheren Zyklus: Dieser Rechner hat nicht den gültigen Zyklus. Aktualisieren Sie die Basis unter Daten.“, „Daten“ öffnet den Kopf der Seite, und, wenn dieser Rechner aktuell ist, „IAC-Karte vom Flug genannt: Sie wird im gültigen Zyklus nicht mehr veröffentlicht.“; „IAC-Karte nicht überlagerbar: die automatische Georeferenzierung ist fehlgeschlagen. Von Hand kalibrieren“ (die Kalibrierung dieser Karte von Hand unter Wartung › Karten; ausgegraut mit ihrem Grund unterhalb der Stufe Alltag oder fern vom Launcher), der Link öffnet Karten auf ihrer Seite. Eine Abflug- oder Ankunftskarte (SID, STAR) wird wie ein Anflug über die Gradmarken am Rahmen ihres Plans georeferenziert; auf diesem Rechner gelesen und nicht georeferenziert, nennt sie ihren Grund wie ein Anflug: „SID-Karte nicht überlagerbar: die automatische Georeferenzierung ist fehlgeschlagen.“, gefolgt von „Von Hand kalibrieren“ (die Kalibrierung dieser Karte unter Wartung › Karten; ausgegraut mit ihrem Grund unterhalb der Stufe Alltag oder fern vom Launcher). Fehlt eine Abflug- oder Ankunftskarte auf diesem Rechner, nennt sie ihre Ursache wie eine Anflugkarte: „SID-Karte noch nicht auf diesem Rechner: Öffnen Sie sie, der Launcher behält und liest sie.“ (während des Lesens: „auf diesem Rechner gespeichert, wird gelesen“). Eine gespeicherte, nicht gelesene Karte sagt ihren Zustand unter ihrem Titel, in Grau („Lesen fehlgeschlagen“ und der Grund, „noch nicht gelesen“); sagt es jede nicht gelesene Karte des Platzes so, steht „Karten noch nicht gelesen.“ nicht mehr da. Während der Launcher die Karten liest, sagt die Zeile des Flugplatzes „Die Karten dieses Rechners werden gelesen.“. Haben mehrere Karten einer Gruppe dieselbe Ursache, nennt jede Zeile sie kurz und der Satz steht einmal, am Fuß der Gruppe. Fehlt das Original der Karte beim Überlagern auf diesem Rechner, sagt es ihre Zeile: „Original fehlt auf diesem Rechner: Karte erneut öffnen“; „erneut öffnen“ öffnet die Karte, der Launcher speichert sie wieder, und „Überlagern“ bleibt angeboten. Eine Karte, die der PDF-Leser nicht zeichnen kann, sagt „Karte nicht lesbar: Sie wird nicht überlagert.“. Antwortet der Launcher nicht, sagt es die Meldung des Rahmens: „Der Starter des Arbeitsplatzes antwortet nicht: Starten Sie ihn neu und versuchen Sie es erneut.“, nur einmal, auch wenn mehrere Karten scheitern; „Erneut versuchen“ legt, sobald der Launcher wieder antwortet, die letzte dieser Karten ohne weitere Geste auf. Eine Karte, deren Lesedaten die Suite ablehnt, sagt es in ihrer Zeile, „Lesen fehlgeschlagen, Daten abgelehnt“, mit „Erneut versuchen“; ihr Link bleibt, ohne „Überlagern“, und die anderen Karten des Flugplatzes werden weiter angeboten.

**Was die überlagerte Karte bedeckt.** Die überlagerte Karte liegt über dem, was die Datenbasis zeichnet (Lufträume, Luftstraßen, Funkfeuer, Flugplätze und ihre Pisten, Meldepunkte, auf den VACs gelesene Linien, das Rollfeld), und unter dem, was zum Flug gehört: die Route und ihre Verfahren, deren Namen, Entfernungen und Kurse, TOC und TOD, die gewählte Piste, der Ausweichflugplatz, die Winde, die Online-Lotsen, die Mission, die Position des Luftfahrzeugs. Sie liegt mit 100 % auf; der Regler ihres Schildes macht sie durchsichtig und zeigt, was darunter liegt. Außerhalb ihres Rahmens ändert sich nichts. Ein Tippen auf die überlagerte Karte nimmt das Objekt der Datenbasis darunter, und der Tooltip oder das Blatt nennt seinen Namen: Ist die Karte falsch georeferenziert, ist es nicht das Objekt, das an dieser Stelle auf der Karte gezeichnet ist.

**Route nicht gespeichert.** Verweigert der Speicher des Geräts das Schreiben (voll, gestört), sagt die Karte es einmal und behält Ihre Änderung im Speicher, auch wenn Sie die Karte verlassen, ohne etwas zu speichern, etwa um in den Einstellungen › Offline-Daten Platz zu schaffen: bei Ihrer Rückkehr schreibt die Karte sie erneut, und die geänderte Route ist auf dem Bildschirm. Sie versucht es auch bei jeder Geste erneut. Dasselbe gilt für das Kreuz im Fenster einer Mission.

## Ohne Netz

**Was ohne Netz funktioniert.** Karte, Lufträume, Flugplätze, Funkfeuer und Profil bleiben offline verfügbar für die
bereits angesehenen Gebiete und für die unter Einstellungen › Offline-Daten behaltenen. Behalten Sie dort das Gebiet
Ihres Flugs, bevor Sie losfliegen: Alles ist dann da, auch ohne Netz.

**Die Hintergrundkarte.** Der Hintergrund (Straßen, Städte, farbiges Gelände) kommt aus dem Internet. Ohne Netz wird
die Karte auf einem einfarbigen Hintergrund mit den Ländergrenzen gezeichnet, und eine Zeile weist darauf hin; alles
andere ist da.

**Das Gelände im Profil.** Das Gelände im Profil kommt ebenfalls aus dem Internet. Ohne Netz zeigt das Profil
stattdessen die Mindestsicherheitshöhe jedes durchquerten Felds (braun gestrichelt), und eine Zeile weist darauf hin.

## Sonderfälle

**Kein Flug.** Ohne vorbereiteten Flug bietet ein Block oben auf der Karte „Kraftstoff öffnen“ an (außer Kraftstoff wird schon daneben angezeigt) und nennt darunter den Stand der Luftfahrtbasis dieses Rechners. Die Karte öffnet sich auf Ihrem Heimatflugplatz (Einstellungen › Identität), in der Mitte des sichtbaren Teils; eine Berührung öffnet sein Blatt. Ohne Heimatflugplatz bietet der Block „Meinen Heimatflugplatz angeben“ an. Die Missionskarten bleiben über die Liste der Ebenen erreichbar.

**Flug über die Datumsgrenze.** Ein Flug über den 180. Längengrad (zum Beispiel von Sibirien nach Alaska) wird in einem Stück gezeichnet: die Karte setzt sich jenseits der Linie fort, Entfernungsmarken, Profil und Wetterschnitt folgen der Route, die mit Längen zwischen −180° und 180° gespeichert bleibt.

**Luftfahrtdatenbank fehlt.** Wurde die Luftfahrtdatenbank noch von keinem Gerät der Fluggesellschaft veröffentlicht,
zeigt die Karte nur die Route und sagt es einmal (Benachrichtigung, dann Notiz im Datenblock).

**Gebiet nicht behalten.** Offline, über einem nie angesehenen und nicht behaltenen Gebiet, hat die Karte nichts zu
zeigen; die Schaltfläche „Offline-Daten“ öffnet die Einstellungen, um es beim nächsten Mal zu behalten.

**Anderer Zyklus.** Jede Missionskarte merkt sich den Datenzyklus, mit dem sie erstellt wurde. Stammt die aktuelle
Datenbank aus einem anderen Zyklus, sagt es eine Zeile: Die Lufträume können sich seitdem geändert haben.

**Alte Mission.** Eine vor dieser Version gespeicherte Mission enthält ihr Anzeigeprofil nicht. Die Karte nimmt dann
das übliche Profil des Kartentyps (detailliert für ein Ziel oder ein Detail, sonst vereinfacht) und weist darauf hin.
Es genügt, die Mission im Studio zu öffnen und zu speichern, damit sie danach ihr eigenes behält.

<!-- fr: ff4c3341b041 -->

<!-- chapter: atmosphere -->
# Wetter

Die Atmosphäre entlang des in Kraftstoff vorbereiteten Flugs: eine Wetterkarte in der gewählten Höhe, der senkrechte
Schnitt der Route, der Schnitt eines Punkts, zur Abflugzeit oder später.

## So geht’s

<a id="atmosphere-flight"></a>**Der Flug.** Wetter zeigt immer den in Kraftstoff vorbereiteten Flug (Route, Höhe, Flugdatum). Ohne geplanten Flug
sagt die Seite es und führt zu Kraftstoff; „Beispiel ansehen" zeigt einen Vorführflug, im Griff als solcher markiert.

<a id="atmosphere-load"></a>**Die Vorhersage laden.** Die Ladeschaltfläche (der Pfeil nach unten, rechts auf der Karte) liest die Vorhersage entlang
der Route und um sie herum. Beim Öffnen wird nichts abgefragt: die Seite zeigt, was das Gerät schon gespeichert hat, und die Schaltfläche sagt
vorher, was das Laden kosten würde, als Anteil des 24-Stunden-Kontingents („Laden (≈ 5 % des 24-Stunden-Kontingents)“; unter 1 % nur „Laden“, oder „schon auf dem Gerät“).
Außerhalb des Fluggebiets zeigt die Karte die mit der Anwendung veröffentlichte Weltsynoptik, ohne etwas abzufragen.

<a id="atmosphere-map"></a>**Die Wetterkarte.** Isobaren, Isothermen, Wolken, Wind, Jetstream und Konvektion in der mit dem Höhenchip gewählten
Höhe („Boden", die angeforderte Höhe, die berechnete Bahn oder eine feste Höhe). Der Ebenen-Chip links vom Griff des Blatts
öffnet ein Feld über der Karte, direkt über dem Blatt: Es wählt, was auf der Karte und im Profil gezeichnet wird, und der Schnitt bleibt unten
sichtbar und wird bei jedem Kästchen neu gezeichnet; das Kreuz oder Esc schließt es. Tippen Sie auf einen bereits gelesenen Punkt der Karte (ein Ort der Route oder ein Rasterpunkt mit seinen Windfahnen), um seinen Schnitt zu öffnen: ein Finger nimmt den Punkt im Umkreis von 22 px (der nächste gewinnt), eine Maus im Umkreis von 8 px; ein Tippen auf die leere Karte liest nichts.

<a id="atmosphere-zones"></a>**Das Fluggebiet und die Welt.** Eine dünne Linie umgibt das Fluggebiet: innen die für den Flug geladene feine Vorhersage
(Météo-France AROME 1,3 km und ARPEGE 0,1° über Frankreich, ICON in Europa); außen die Weltsynoptik (NOAA GFS, mit
einem 5°-Raster veröffentlicht). Die beiden Modelle sagen nicht ganz dasselbe: ein Sprung der Linien an der Grenzlinie
ist normal. Das Ebenen-Feld nennt beide Modelle und ihr Raster. Ohne Weltsynoptik oder mit einer, die älter als 12 h ist, sagt die erste Zeile des unteren Blatts das und bietet „Erstellen (2 Min.)“ an: der Launcher dieses Rechners berechnet sie (NOAA GFS, ohne Schlüssel) und die Ebene erscheint auf der Karte; ohne Launcher sagt die Zeile, wo es geht.

<a id="atmosphere-date"></a>**Das Flugdatum.** Der Regler unter dem Griff verschiebt die Zeit von 0 bis 72 Stunden nach dem geplanten Abflug: Karte,
Schnitt und Punktschnitte folgen. Liegt ein Teil des Reglers außerhalb der gelesenen Vorhersage (ein geplanter Abflug in
der Vergangenheit, noch nicht geladene Tage), zeigt ein Band unter dem Regler die abgedeckten Stunden; sonst wird die
nächste Stunde gezeigt, ⚠ sagt es in der Zeile des Reglers und im Griff, und eine Warnung erscheint.

<a id="atmosphere-cut"></a>**Der Schnitt und die Punktschnitte.** Unter der Karte zeigt der Schnitt die Route von Anfang bis Ende, vom Boden bis
über die Flughöhe. Tippen Sie darauf, um den Schnitt des nächsten Punkts zu öffnen (das senkrechte Profil der
Atmosphäre dort); ◀ und ▶ wechseln zum Nachbarschnitt, ✕ kehrt zum Schnitt zurück. Die Zeichnung passt immer in den
Block, ihre Entfernungsachse sichtbar; vergrößern Sie den Block für mehr Einzelheiten.

<a id="atmosphere-zoom"></a>**Den Schnitt zoomen.** Ziehen Sie den Schnitt mit zwei Fingern auf (oder Strg + Mausrad), um nur einen Teil zu zeigen,
und verschieben Sie ihn mit zwei Fingern; Entfernungen, Punkte, Winde und die Höhenskala folgen dem gezeigten Teil. Ein
einzelner Finger behält seine Rolle (Punktschnitt öffnen, Block verschieben). „Ganzer Flug" in der Griffzeile, ein
Doppeltipp oder ein Doppelklick kehren zur ganzen Route zurück; eine Routenänderung ebenfalls.

<a id="atmosphere-details"></a>**Die Details.** Die Listen-Schaltfläche rechts auf der Karte zeigt im Block die Zusammenfassung
des Flugs (Entfernung, Profil, Steigflug, mittlerer Wind und Abweichung von der Normatmosphäre im Reiseflug,
0-°C-Isotherme), die Flugplätze (METAR und TAF) und die Tabelle entlang der berechneten Bahn; tippen Sie auf eine Zeile der
Tabelle, um den Schnitt dieses Orts zu öffnen.

<a id="atmosphere-settings"></a>**Flug und Einstellungen.** Die Flugzeug-Schaltfläche rechts auf der Karte öffnet den
gezeigten Flug: seine Quelle (der aktuelle Flug aus Kraftstoff, das Beispiel, eine Datei `current_flight.json` oder eine
eingegebene Route), den Abflug (UTC), die angeforderte Höhe, die Reisegeschwindigkeit, die Daten (Open-Meteo-Vorhersage
oder Offline-Vorführung) und das Raster der Karte. Ein zweites Tippen auf die Schaltfläche kehrt zum Schnitt zurück.

<a id="atmosphere-legend"></a>**Die Legende.** Der Chip „i" in der Griffzeile rechts (nach ◀ und ▶) zeigt die Legende des Gezeichneten; ein Tippen auf
die Legende, den Chip oder Escape schließt sie.

- Schnitt: berechnete Bahn (durchgezogen: Steigflug, Reiseflug, Sinkflug), geplante Höhe (gestrichelt), angeforderte
  Höhe (gepunktet), Steigflugende und Sinkflugbeginn (TOC, TOD), Wolken (grau, dunkler: mehr Bedeckung), Isothermen
  alle 5 °C (0 °C dick blau), Inversionen und Vereisung (Schraffur), Wind (Fiedern: halb 5 kt, voll 10, Wimpel 50),
  geschätzte Cumulus-Basis (grau gepunktet), Gelände, Routenpunkte (senkrechte Linien); bei einem hohen Block die
  Bänder unten: tiefe, mittlere, hohe Bewölkung, Niederschlag, Sicht unter 8 km.
- Punktschnitt: Temperatur (rot), Taupunkt (grün), Normatmosphäre (gestrichelt), die drei Höhen des Flugs an diesem
  Ort, Inversionen, Wolken (Spalte rechts), Wind, Gelände.

## Gut zu wissen

- Die Vorhersage kommt von Open-Meteo (Météo-France AROME und ARPEGE über Frankreich, ICON in Europa, GFS anderswo);
  die Weltsynoptik kommt von GFS (NOAA), alle 3 Stunden bis 72 Stunden.
- Das Geladene bleibt auf dem Gerät und dient offline, im Wetterspeicher, den Kraftstoff, Karte und Wetter teilen;
  die Karte übernimmt seinen Wetterschnitt. Der auf diesem Gerät schon verbrauchte Anteil des 24-Stunden-Kontingents von Open-Meteo
  steht in der Statuszeile von Wetter und im Statusblock der Einstellungen; ist es erreicht, nennt der Bildschirm die
  Uhrzeit, ab der eine neue Anfrage möglich ist.

<!-- fr: 914b8ea90c72 -->

<!-- chapter: report -->
# Bericht

Den Bericht eines Flugs mit wenigen Berührungen schreiben, mit oder ohne Einsatz: Das Modul übernimmt, was es über
Ihren Flug schon weiß, Sie ergänzen, Sie speichern — und, wenn Sie möchten, wird der Flug im selben Zug auf der Website
der Fluggesellschaft eingetragen.

## So geht’s

<a id="report-steps"></a>**Drei Schritte.** Unter dem Titel nennt „Bericht für …“ die Fluggesellschaft und ihre Art (ohne benannte Gesellschaft auf dem Gerät keine Zeile); solange der Bericht nicht gespeichert ist, bietet „Ändern“ daneben die Gesellschaften und „Persönlich“ an: die Wahl geschieht an Ort und Stelle, der Entwurf bleibt, wie er ist; gespeichert behält er seine, und die Kopfzeile zeigt „AAA ≠ BBB“, wenn die aktuelle Gesellschaft nicht seine ist. Der Bericht wird in drei Schritten ausgefüllt: Flug, Einsatz, Ergebnis. Auf einem Telefon ein
Schritt nach dem anderen („Weiter“ unten); auf einem Computer alle drei nebeneinander. Nichts ist Pflicht: Was fehlt,
wird im letzten Schritt genannt, ohne das Speichern je zu blockieren.

<a id="report-step-1"></a>**Der letzte Flug.** Ist Ihre IVAO- (oder VATSIM-)Kennung eingestellt (⚙) und das Gerät online, schlägt eine Karte Ihren
letzten Flug im Netz vor: „Übernehmen“ füllt Luftfahrzeug, Rufzeichen, Strecke und die aus der Spur gewonnenen Zeiten
aus. Der in Kraftstoff oder Karte vorbereitete Flug wird auf die gleiche Weise vorgeschlagen („Aktueller Flug“); wurde
er in Kraftstoff gestartet („Flug starten“), steht er an erster Stelle, „Flug gestartet um hh:mm“. Die Karte nennt in
einer Zeile alles, was übernommen wird, auch das, wofür eine Einsatzart kein Feld hat (Entfernung, Flugfläche).
„Übernehmen“ füllt auch die Anlasszeit (die Abflugzeit in Kraftstoff) und den Kraftstoff beim Start (den Blockkraftstoff
der Kalkulation) aus, alles in der Zeile „Vorausgefüllt aus: …“ unter dem Kartentitel festgehalten. Das Speichern des Berichts beendet den gestarteten Flug:
Kraftstoff kehrt zur Vorbereitung zurück, Meine Flüge entfernt „Laufend“, und der Flug wird nicht mehr vorgeschlagen.

**Ein Flug einer anderen Gesellschaft.** Ein für eine Gesellschaft vorbereiteter Flug, übernommen, nachdem das Gerät zu einer anderen gewechselt hat, behält seine: Die Kopfzeile nennt sie, die Liste der Familien ist ihre, und der Bericht wird für sie gespeichert. Familie und Serie kommen aus dem Schritt Flug von Kraftstoff (von der Mission ausgefüllt); wurden sie beim Abflug vergessen, wählen Sie sie hier: Der Bericht hat das letzte Wort.

**Die anderen Quellen.** Klappen Sie „Andere Quellen“ auf, um Ihren letzten IVAO- oder VATSIM-Flug, Ihren
SimBrief-Flugplan oder einen eingefügten Text zu übernehmen: einen ICAO-Flugplan, die Seite eines Flugs aus dem
IVAO-Tracker oder von StatSim, ein METAR. Nur leere Felder werden ausgefüllt; die Zeile „Vorausgefüllt aus: …“ unter dem Kartentitel nennt ihre Herkunft. Liefert
eine Quelle etwas anderes für bereits ausgefüllte Felder, bietet eine Schaltfläche an, sie zu ersetzen.

<a id="report-step-2"></a>**Der Einsatz.** Im zweiten Schritt: die Familie, mit Kürzel und dann Namen („SAR · Personenbergung“, vorgeschlagen nach Ihrem letzten Bericht), die Serie, die Kennung des
Einsatzes, wenn der Flug einem folgt, dann die Blöcke der Familie. Manche Blöcke erscheinen nur für eine Serie (zum
Beispiel VIP oder Überführung bei den Sondereinsätzen). Solange Sie diesen Schritt nicht geöffnet haben, steht dort
„prüfen“ statt ✓: Familie und Serie eines neuen Berichts sind standardmäßig übernommen. Die Standardserie ist die erste der Familie, außer bei Commercial: „Passagiere“. Eine von der Fluggesellschaft hinzugefügte Familie nummeriert ihre Berichte mit dem Buchstaben, den sie in den Einstellungen erhalten hat.

<a id="report-step-3"></a>**Das Ergebnis.** Im letzten Schritt: das Ergebnis, Ihre Beobachtungen, die Besatzung (Sie zuerst, als Kommandant) und
der Kraftstoff beim Start und bei der Landung. Unstimmigkeiten — Zeiten in falscher Reihenfolge, Datum in der Zukunft,
Kraftstoff, der zunimmt — werden gemeldet. Der Flug einer Mission, übernommen mit „Aktueller Flug“, bringt seine Präzisionslandungen
mit: die Stufe (ausgezeichnet, perfekt, gelungen, teilweise) und den Abstand zum Zielpunkt, neu berechnet aus dem Einsatzlogbuch nach
der Regel der Missionsdatei; „Einsatzlogbuch“ sagt, woher sie kommen. Nur die Landungen dieses Fluges zählen (seit seinem Start). Ein
korrigierter Abstand bewertet die Stufe neu; die Stufe bleibt änderbar, und nichts wird ohne Sie gesendet. Ein von Hand geändertes
Logbuch spielt eine Stufe nach, es beweist sie nicht.

<a id="report-load"></a>**Zuladung.** „Verwenden“ übernimmt Familie und Serie des Flugs; Sie können sie ändern, der Bericht hat das letzte Wort. Eine Serie, die etwas befördert (Fracht, Passagiere, VIP), fügt im letzten Schritt die Karte „Zuladung“ mit einem einzigen Feld hinzu: die beförderte Fracht in kg oder die Zahl der Passagiere. Jede andere Serie fügt nichts hinzu.

<a id="report-measures"></a>**Messungen.** Am Ende des letzten Schritts liest „Messungen“ die Protokolle des Fuel Phase Monitor („Protokolle wählen“ oder „Aus dem Output-Ordner“ am Arbeitsplatz) und schlägt den Flug vor, der am Abflugort dieses Berichts gestartet und an seinem Ankunftsort gelandet ist, zu seinen UTC-Zeiten auf eine Stunde genau — nie nach dem Kennzeichen, das einer X-Plane-Lackierung ist nicht Ihres; passen mehrere Flüge, werden sie aufgelistet und Sie wählen; „Diesen Flug behalten“ übernimmt seinen Verbrauch, seine Dauer und seine Phasen in den Bericht, mit ihm gespeichert. Sonst wird nichts aus dem Protokoll behalten.

<a id="report-save"></a>**Speichern.** Die Schaltfläche unten speichert den Bericht und gibt ihm beim ersten Speichern seine Nummer. Solange Sie
nicht gespeichert haben, bleibt Ihre Eingabe auf dem Gerät und wird beim nächsten Öffnen wiederhergestellt.

**Auf der Website eintragen.** „Speichern und auf der Website eintragen“ speichert und öffnet im selben Zug das Formular
„Flug hinzufügen“ der Website der Fluggesellschaft mit Ihrem Flug. Melden Sie sich bei Bedarf auf der Website an,
starten Sie das Lesezeichen „→ Vol“: Es füllt das Formular aus, ohne es abzusenden; prüfen Sie, dann senden Sie es auf
der Website ab. Die Schaltfläche ist ausgegraut, solange die Adresse der Website nicht eingestellt ist (Modul Website).

**Meine letzten Berichte.** Eingeklappt am Ende des ersten Schritts, eine Zeile je Bericht: Tippen Sie einen an, um ihn
wieder zu öffnen und zu ändern. „Neuer Bericht“ beginnt mit einem leeren Bericht; ist das Eingegebene nicht gespeichert (ebenso beim Öffnen eines anderen Berichts), fragt der Bildschirm zuerst, ob die Eingabe verworfen werden soll.

## Das Vorausfüllen im Einzelnen

- **IVAO und VATSIM**: die Flüge der letzten sieben Tage Ihrer Kennung. Ein durch Verbindungsabbrüche unterbrochener
  Flug zählt als ein einziger Flug. Anlassen und Abstellen entsprechen Verbindung und Trennung, wenn die Spur am Boden
  beginnt und endet; Start und Landung stammen aus der Spur.
- **Die Zeiten** sind UTC, mit „(Z)“ an den Feldern; der gestartete Flug und das Netz füllen sie in UTC. Ein älterer
  Bericht, in der Uhrzeit des Geräts eingegeben, wird umgerechnet gezeigt, dazu in der Zeile unter dem Kartentitel die eingegebene Zeit („Start lokal
  eingegeben 18:30“); er wird nur in UTC neu geschrieben, wenn Sie ihn speichern.
- **SimBrief**: Ihr letzter Plan (Kennung in ⚙ eingestellt) — Luftfahrzeug, Route, Flugfläche, Geschwindigkeit,
  geplanter Kraftstoff, METAR und TAF.
- **Aus Meine Flüge**: „Bericht schreiben“ bei einem Flug öffnet einen neuen Bericht, bereits mit diesem Flug und seinem
  Datum ausgefüllt; „Bericht öffnen“ öffnet den vorhandenen wieder.

## Die Berichtsnummern

Mit einer Einsatzkennung folgt die Nummer dem Einsatz und zählt die Versuche (CRM-016-1, CRM-016-2…). Ohne Einsatz hat
jede Familie ihre eigene Folge (CRM-A01-0, CRM-A02-0… für HEMS). Bereits vergebene Nummern, auch die der Berichte der
vollständigen Suite, werden nie wiederverwendet.

## Das Lesezeichen „→ Vol“

Klappen Sie im letzten Schritt „Auf der Website der Fluggesellschaft“ auf und ziehen Sie den Link „→ Vol“ in die
Lesezeichenleiste Ihres Browsers. Es wirkt nur auf der Website: in der Liste der Luftfahrzeuge öffnet es das Ihres
Flugs; auf dessen Seite „Flug hinzufügen“; im Formular füllt es die Felder aus und meldet die Abweichungen. Auf einem
Telefon, wo Lesezeichen umständlich sind, legt „Felder kopieren“ die Zeile des Flugs in die Zwischenablage.

## Sonderfälle

- **Offline**: Alles wird auf dem Gerät geschrieben und gespeichert; der Bericht geht bei der nächsten Synchronisation
  hinaus. Nur die Netzquellen (IVAO, VATSIM, SimBrief) warten auf das Netz.
- **Ohne Starter**: IVAO und VATSIM sind nur über den Starter eines Rechners erreichbar; anderswo fügen Sie die Seite
  des Flugs (IVAO-Tracker, StatSim) in „Andere Quellen“ ein.
- **Ohne Trigramm**: Der Bericht wird trotzdem geschrieben; stellen Sie Ihr Trigramm ein (⚙), damit er auf Ihren Namen
  lautet.

<!-- fr: 50ded63b1de9 -->

<!-- chapter: flightlog -->
# Meine Flüge

Alle Ihre vergangenen Flüge an einem Ort, eine Zeile pro Flug, vom neuesten zum ältesten: Ihre Berichte, das Flugbuch
der Website der Fluggesellschaft und Ihre IVAO- oder VATSIM-Verbindungen, ohne Doppelungen.

## So geht’s

<a id="flightlog-totals"></a>**Die Summen.** Oben drei Felder: die Anzahl der Flüge, die Blockstunden und die Flüge, die noch keinen Bericht haben,
für den gewählten Zeitraum. Direkt darunter die drei Muster, die Sie am meisten geflogen sind.

<a id="flightlog-filters"></a>**Die Filter.** Wählen Sie den Zeitraum (7 Tage, 31 Tage, 1 Jahr, alle), suchen Sie nach einem Rufzeichen, einem
Muster, einem Kennzeichen, einem Flugplatz, einem Einsatz oder einer Berichtsnummer, oder setzen Sie das Häkchen bei
„Ohne Bericht“, um nur die Flüge zu sehen, die auf einen warten. Ihre Auswahl bleibt auf dem Gerät: Beim nächsten
Besuch erinnert ein Chip daran („1 Jahr · LFRS ✕“) und entfernt sie mit einem Tippen. Ein „—“ statt der Blockzeit:
ein Bericht ohne Zeiten.

<a id="flightlog-list"></a>**Die Liste.** Eine Zeile pro Flug: Datum, Rufzeichen, Route und Blockzeit; wenn Sie für mehr als eine Fluggesellschaft fliegen, die Fluggesellschaft jedes Berichts. Ein orangefarbener Punkt markiert einen Flug
ohne Bericht. Auf einem Computer zeigt die Zeile auch das Luftfahrzeug und die Nummer des Berichts.

<a id="flightlog-detail"></a>**Die Einzelheiten eines Flugs.** Tippen Sie auf eine Zeile, um sie aufzuklappen: woher der Flug stammt (Bericht,
Website-Flugbuch, IVAO- oder VATSIM-Netz), seine Uhrzeit, das Luftfahrzeug, der Einsatz und die Bemerkungen.

<a id="flightlog-report"></a>**Den Bericht schreiben oder öffnen.** Bei einem Flug ohne Bericht öffnet „Bericht schreiben“ einen neuen Bericht,
bereits mit diesem Flug ausgefüllt — Datum, Luftfahrzeug, Rufzeichen, Flugplätze — und mit einer vorgeschlagenen
Einsatzart. Bei einem Flug mit Bericht öffnet „Bericht öffnen“ ihn erneut zum Bearbeiten.

<a id="flightlog-current"></a>**Der laufende Flug.** Ein in Kraftstoff gestarteter („Flug starten“) und noch nicht berichteter Flug erscheint oben,
„Laufend — gestartet um hh:mm“ (eine Ausweichlandung wird angezeigt), noch bevor das Website-Flugbuch ihn kennt.
„Bericht schreiben“ öffnet den Bericht, der diesen Flug zuerst vorschlägt; sobald der Bericht gespeichert ist,
verschwindet die Zeile.

<a id="flightlog-more"></a>**Mehr.** Klappen Sie „Mehr“ auf, um die gefilterte Liste als CSV (Tabellenkalkulation) zu exportieren oder Ihre IVAO-
und VATSIM-Verbindungen neu zu lesen.

## Woher die Flüge kommen

- **Ihre Berichte**: die, die Sie geschrieben haben, einschließlich derer aus der vollständigen Suite. Ein Bericht der
  vollständigen Suite öffnet sich in der vollständigen Suite.
- **Das Website-Flugbuch**: Ihre Zeilen im „Log des vols“ der Fluggesellschaft, übernommen vom Modul Website (Einfügen
  oder Lesen durch den Starter).
- **Das Netz**: Ihre IVAO- und VATSIM-Verbindungen der letzten sieben Tage (Kennungen eingestellt unter ⚙). Sie werden
  angezeigt, nie als Flüge gespeichert.
- **Ohne Doppelungen**: Derselbe Flug (gleiches Datum, gleiches Rufzeichen, gleiches Kennzeichen) erscheint nur einmal.
  Der Bericht geht vor dem Flugbuch, das Flugbuch vor dem Netz; ein Bericht ohne Stunden übernimmt die Blockzeit aus
  dem Flugbuch. Zwei Flüge desselben Tages mit demselben Luftfahrzeug (Hin- und Rückflug) bleiben zwei Zeilen: Ein Bericht
  deckt nur eine Zeile des Flugbuchs oder des Netzes ab, in der Reihenfolge der Flüge des Tages.

## Sonderfälle

- **Offline**: Die bereits empfangenen Berichte und das Flugbuch werden angezeigt; das Netz wartet auf die Verbindung.
- **Ohne Starter**: IVAO und VATSIM lassen sich nur über den Starter eines Rechners neu lesen.
- **Ohne Kürzel**: Stellen Sie es ein (⚙); es wählt Ihre Berichte und Ihre Zeilen im Flugbuch aus.

<!-- fr: 54ba23611709 -->

<!-- chapter: website -->
# Website der Fluggesellschaft

Die Verbindung zwischen der App und der Website der Fluggesellschaft, die keine Schnittstelle für Anwendungen hat: Ihr
Flugbuch und ihre Flotte kommen per Kopieren und Einfügen (oder über den Starter eines Rechners), und die Adresse der
Website wird hier eingestellt, einmal für die ganze Fluggesellschaft.

## So geht’s

**Mein Flugbuch.** Öffnen Sie auf der Website die Seite „Log des vols“ (der Link „Seite öffnen“ führt dorthin), alles
markieren, kopieren, dann in das Feld der Karte einfügen und „Lesen“. Nur Ihre Zeilen, die Ihres Trigramms, werden
behalten; sie speisen Meine Flüge.

**Flotte der Fluggesellschaft.** Derselbe Handgriff mit der Seite „Flotte“ der Website: die Luftfahrzeuge, ihre
Rufzeichen, ihre Basis und ihr Standort. Bericht und Karte nutzen sie.

**Nichts wird ohne Sie geschrieben.** Nach „Lesen“ sagt eine Vorschau, was sich ändert: neue, geänderte, unveränderte
Zeilen oder Luftfahrzeuge (und beim Flugbuch die Zeilen der anderen Piloten, ignoriert). „Speichern“ schreibt,
„Abbrechen“ lässt alles wie zuvor.

**Über den Starter lesen.** Auf einem Rechner, auf dem die App vom Starter bereitgestellt wird, holt „Über den Starter
lesen“ die Seite der Website für Sie, ohne Einfügen, und zeigt dann dieselbe Vorschau, mit **dem Host, von dem die Daten stammen** („Von der Website gelesen: …“). Ist dieser Host nicht mehr der des zuletzt gespeicherten Imports, weist die Vorschau darauf hin: Die Adresse der Website steht in der Einstellung der Fluggesellschaft, die jeder Pilot ändern kann. Wo die Website nicht erreichbar
ist (Telefon ohne Starter), verschwindet die Schaltfläche und das Einfügen bleibt der Weg.

**Die Fluggesellschaft.** Die Karte Fluggesellschaft gibt den Namen, die Adresse der Website und den Pfad ihrer Seiten
an („Flug eintragen“, Flugbuch, Flotte, Seite eines Luftfahrzeugs). Sie wird an einem Computerbildschirm
bearbeitet und auf einem Telefon nur angezeigt. Diese Einstellung gilt für die ganze Fluggesellschaft; sie schaltet im
Bericht „Speichern und auf der Website eintragen“ frei.

## Gut zu wissen

- **Die App schreibt nie auf die Website** und kennt Ihr Passwort nie: Sie melden sich selbst auf der Website an, und
  das Lesezeichen „→ Vol“ des Berichts füllt das Formular aus, ohne es abzusenden.
- **HTML einfügen**: Wer die Seite aus dem Browser kopiert, behält die Links der Luftfahrzeuge; „Aus der Zwischenablage
  einfügen“ liest sie direkt, wenn der Browser es erlaubt.
- **Das Flugbuch wird ergänzt**: Die Zeilen, die die Seite der Website nicht mehr zeigt (frühere Seiten), bleiben
  erhalten.
- **Die Flotte wird zusammengeführt**: Ein Luftfahrzeug der Seite ersetzt das schon bekannte (seine zusätzlichen
  Rufzeichen bleiben erhalten); die nicht auf der Seite stehen, bleiben.

## Sonderfälle

- **Ohne Trigramm**: Das Flugbuch kann Ihre Zeilen nicht auswählen; stellen Sie es ein (⚙).
- **Adresse nicht eingestellt**: Die Links zu den Seiten und das Eintragen des Flugs warten auf die Karte
  Fluggesellschaft.
- **Offline**: Das Einfügen funktioniert immer; was gespeichert ist, geht bei der nächsten Synchronisierung hinaus.

<!-- fr: 34561ef000c6 -->

<!-- chapter: settings -->
# Einstellungen

Die Einstellungen dieses Geräts (⚙ oben am Bildschirm): Ihre Identität, was die App Ihnen zeigt, wie Daten ausgetauscht
werden und was das Gerät offline behält. Sie bleiben auf dem Gerät, nie synchronisiert.

## So geht’s

**Der Status.** Der Bildschirm öffnet sich mit dem Block „Status“, mit demselben Punkt wie die Schaltfläche ⚙ der Kopfzeile
(grün: etwas Neues; orange: Aufmerksamkeit). Eine Zeile pro Sache, zum Handeln antippen: der laufende Flug (zur Karte), die zu
schreibenden Berichte (zum vorausgefüllten Bericht), das fehlende Kürzel (zu „Identität“), die Luftfahrtdatenbank, solange
sie nicht bereit ist (zu „Datenzugang“), der Zustand der Daten und der genutzte Austauschweg (zu „Synchronisation“ oder zu den
Konflikten), der Starter, „Offline“ und auf einem Telefon die Position während eines Flugs.

**Ein Punkt hat immer seinen Satz.** Trägt ein Abschnitt der Einstellungen einen Punkt (gelb: Aufmerksamkeit; rot: dringend), sagt seine Zusammenfassung statt der Häufigkeit, was nicht stimmt („Datenzugang: das Token läuft in 4 Tagen ab“), und die betroffene Karte trägt denselben Punkt vor ihrem Titel; das ⚙ der Kopfzeile sagt dasselbe in seinem Titel. Ein Token warnt nicht vor 5 Tagen vor Ablauf: gelb von 5 bis 2 Tagen, rot am Vortag; nach Ablauf steht der Satz rot oben in den Einstellungen und unter der Kopfzeile, bis es erneuert ist.

**Die Gruppen.** Auf der Stufe Einstieg zeigt der Bildschirm höchstens sieben Karten untereinander: Identität,
Datenzugang, Synchronisation (wenn sie gebraucht wird), Nutzungen, die Offline-Daten, die Sicherung (wenn kein Austausch angekreuzt ist: das Gerät hält dann die einzige Kopie), Stufe, Design und Über. Der Wetterschlüssel, die Little-Navmap-Profile und der Zugang des Rechners kommen ab der Stufe Alltag.
Auf den Stufen Alltag und Vollständig ist der Bildschirm **nach Nutzungshäufigkeit** geordnet: immer sichtbar der Block „Status“, die Anzeige (Nutzungsstufe, Design) und die Gesellschaft des Geräts; was ab und zu gebraucht wird, ist eingeklappt, mit seiner Häufigkeit rechts: Daten (einmal im Monat), Synchronisierung (bei Problemen), Gerät; Verwaltung ist eine Zeile „›“, die ihre eigene Seite öffnet (mit „← Einstellungen“ zurück); was nur einmal gebraucht wird, steht ganz unten, eingeklappt, unter „Einrichtung“ (Identität, Zugang, Gesellschaft gründen oder beitreten); „Über“ beschließt den Bildschirm. Tippen Sie einen eingeklappten Titel an, um ihn zu öffnen. Eine Gruppe, die Aufmerksamkeit braucht (eine Warnung, ein Fehler oder
die Karte, zu der eine orange Statuszeile führt), öffnet sich von selbst, mit einem orangen Punkt; eine Zeile des Blocks
„Status“ öffnet die Gruppe ihrer Karte. Eine von Hand geöffnete Gruppe bleibt offen, solange die Seite offen ist. Die
Karten des Augenblicks (gefundene V2-Einstellungen, erhaltene Konfiguration, Fortsetzung des Beitritts) stehen auf jeder
Stufe oben und verschwinden, sobald sie erledigt sind. Eine über ihre Adresse geöffnete Karte (etwa die Schaltfläche
„Offline-Daten“ des Assistenten „Der Fluggesellschaft beitreten“) wird allein gezeigt, auf jeder Stufe; „← Einstellungen“
führt zur Liste zurück.

**Ihre Identität.** Tippen Sie unter „Identität“ Ihr Kürzel und Ihre IVAO-VID, VATSIM-CID und SimBrief-ID, dann
„Speichern“. Die Werkzeuge nutzen sie zum Vorausfüllen; mit mehreren Nutzern ist das Kürzel nötig. Der „Heimatflugplatz“ (der, von dem Sie meistens starten) bleibt auf diesem Gerät und wird nie synchronisiert: Wählen Sie ihn aus der Liste, nur ein bekannter Flugplatz wird behalten; seine einzige Wirkung ist, die Daten seines Landes im Hintergrund vorzubereiten (ohne Konto); ihn zu leeren entfernt keine Daten. Die Liste der vorgeschlagenen Flugplätze ist die von OurAirports (gemeinfrei) und wird mit der Suite ausgeliefert; ein Code, der weder in dieser Liste noch in Ihrer Basis steht, wird nicht behalten; das Land wird nie aus den ersten Buchstaben des Codes erraten.

**Die Stufe.** „Stufe“ wählt, was das Menü zeigt: Einstieg, Alltag oder Vollständig. Drei Zeilen: Die gewählte Stufe ist mit ihrem Satz geöffnet, die beiden anderen sind mit ihrem Satz eingeklappt (neben den Namen tippen, um ihn ohne Auswahl zu lesen); das runde Feld wählt. Am Satz der gewählten Stufe sagt der Tooltip „Menü:“, welche Werkzeuge sie zeigt; ein ausgeblendetes Werkzeug bleibt über seine Adresse erreichbar.

**Die Sprache.** „Sprache“ wählt die Sprache der ganzen Suite: Automatisch (die des Browsers), Français, English, Deutsch oder Español. Die Wahl gilt für alle Bildschirme, und der Bildschirm lädt sofort neu. Sie gehört zu DIESER Adresse des Browsers: localhost und 127.0.0.1 sind zwei getrennte Bereiche, die jeweils ihre eigene Sprache behalten.

**Das Design.** „Design“ zeigt eine Vorschau je Aussehen — Standard, Kabinett, Robust — und den Ton: Automatisch (wie
das System), Tag oder Nacht. Ein Tippen wendet es sofort an, nur auf diesem Gerät. Ein dem Computer vorbehaltenes
Design gilt nicht auf einem Telefon: Die Karte sagt, welches stattdessen gezeigt wird, und seine Vorschau ist markiert;
ein Tippen auf eine Vorschau ersetzt diese Wahl.

**Der Abstand.** „Abstand“ stellt die Dichte ein: Komfortabel (das Fingerziel, 44 px) oder Kompakt (28 px, mehr Zeilen auf dem Bildschirm; die Schrift behält ihre Größe). Es ist eine Wahl des Geräts, nie eine Erkennung: Sie gilt sofort, nur auf einem Bildschirm ab 760 px Breite; darunter wird die Zeile nicht gezeichnet und nichts ändert sich. Die Willkommenskarte bietet sie einmal an, nach ihrem Hinweis.

**Die Nutzungen.** Der Satz oben in „Nutzungen“ sagt, wie Daten ausgetauscht werden. Ohne angekreuztes Kästchen sind Sie
„Allein auf diesem Gerät“: Nichts geht anderswohin. Kreuzen Sie „Allein, auf mehreren Geräten“ oder „Mehrere Nutzer
(Git-Datenrepository)“ an, um auszutauschen. Auf einem vom Starter bedienten Rechner liest und schreibt die App bereits
den Ordner `data/` des Starters, auch ohne angekreuztes Kästchen; eine Austauschnutzung teilt ihn zusätzlich über git.

**Der Datenzugang.** Auf einem Telefon oder auf der Website stellen Sie unter „Datenzugang“ das Repository
(Konto/Repository), den Zweig und Ihr persönliches Token ein, dann „Testen“ und „Speichern“. Auf einem vom Starter
bedienten Rechner gibt es kein Token; solange `data/` kein Git-Repository ist, öffnet die Karte den Weg, es zu holen
oder zu übernehmen; sein entferntes Repository wird in der Karte „Verwaltung“ eingestellt (siehe „Ein Git-Repository
für data/“). Auf dem Rechner des Starters beginnt die Karte „Datenzugriff“ mit der Zeile „Datenrepository:“, die Adresse und Zweig des entfernten Repositorys nennt: Der Bildschirm wartet nicht darauf (der Starter braucht zum Lesen mitunter mehrere Sekunden), die Zeile zeigt „…“ und dann ihren Wert, ohne sich zu bewegen; was vom Repository abhängt (zum Beispiel das Feld „Entferntes Repository“ der Administration), erscheint bei seinem Eintreffen. Eine anhaltende Anfragebegrenzung kann am Token liegen: Das Repository zählt die Anfragen pro Benutzer des Tokens, und ein Projekt-Token dient oft mehreren Geräten. Ein Token pro Gerät oder ein erneuertes Token hebt sie auf.

**Der Ablauf des GitHub-Tokens.** GitHub gibt einer Seite das Ablaufdatum nicht: Eine Zeile des Blocks „Status“ fragt danach, und das optionale Feld „Dieses Token läuft ab am“ der Karte „Zugang“ bewahrt es auf. Es bleibt auf diesem Gerät (nie im Repository) und Sie werden 5 Tage vorher gewarnt, wie bei GitLab; das Datum heißt „angegeben“. Ein Token ohne Ablauf wird mit dem Kästchen „Dieses Token läuft nicht ab“ gemeldet: Die Zeile verschwindet. „Zugang trennen“ vergisst das Datum.

**Ohne Zugang und ohne Starter keine Basen.** Ein Gerät ohne eingestellten Zugang und ohne Starter — etwa die Website,
zum ersten Mal auf einem Telefon geöffnet — hat weder die Luftfahrtdatenbasis (Lufträume, Flugplätze, Funkfeuer) noch
die Flugzeugbasis: „Offline-Daten“ sagt es. Zwei Wege: Stellen Sie den Zugang zum Datenrepository ein, auch ohne
Austausch anzukreuzen (er liest dann nur die Basen); oder geben Sie Ihren Heimatflugplatz an (Einstellungen › Identität › „Heimatflugplatz“): das Land dieses Flugplatzes wird ohne Schaltfläche von selbst aufgebaut; ein anderes Land wird aufgebaut, wenn ein Flug es verlangt (die Schaltfläche „hinzufügen“ mit dem Land), und Wartung › Daten bleibt die volle Steuerung (die anderen Geräte erhalten die Basen dann über die Synchronisation). Drei getrennte Zustände, wenn die Basis fehlt: der Statusblock sagt „Luftfahrtdatenbank wird geladen…“ (das Lesen ist nicht beendet: warten) und „Luftfahrtdatenbank nicht veröffentlicht“ (der Zugang funktioniert, im Repository ist nichts veröffentlicht); ohne eingerichteten Zugang sagt er nichts (ein nie eingerichtetes Gerät ist kein Fehler): der Bildschirm, der die Basis braucht, zum Beispiel Treibstoff, sagt, dass sie fehlt (Zugang oben einrichten; eine zum Home-Bildschirm hinzugefügte App hat ihren eigenen Speicher, nichts aus Safari ist dort).

**Die Synchronisation.** Die Karte „Synchronisation“ ist die Übersicht dessen, was noch nicht gesendet ist: oben ein Zähler je Art (Flugzeug-Datenblätter, Missionen, Flüge, Flotte; „Weitere“ nur,
wenn es etwas gibt), dann der letzte Erfolg, das Netz und der letzte Fehler. Eine eingeklappte Liste je Art zeigt, was wartet: den lesbaren Titel (zum Beispiel „Datenblatt A320 Navy“, „Flug LFPO → LFBO vom 3/11“),
das Datum, ✕ für eine Löschung und, falls es einen gibt, den Fehler, der die Warteschlange hält; höchstens sieben Einträge sichtbar, „… und n weitere“ für den Rest. Mit dem Starter des Arbeitsplatzes kommen
„hier geändert“ (noch nicht in den Daten gespeichert) und „zu senden“ (gespeichert, noch nicht gesendet) hinzu. „Alles senden“ sendet und empfängt sofort; sonst läuft die Synchronisation von selbst beim
Start, alle 10 Minuten online und bei Rückkehr des Netzes. Die Karte erscheint, sobald ein Austausch angekreuzt ist oder etwas wartet. Darunter sagt eine Zeile, was gerade gesendet wurde („Gesendet um 18:04: Flugzeug-Datenblätter: 2 · Missionen: 1“, mit „davon 1 abgelehnt“, falls es welche gibt); aufgeklappt nennt sie die Dateien einzeln mit ihrem lesbaren Titel, die abgelehnten zuerst mit dem vom Transport genannten Grund, höchstens sieben. Es ist die letzte Synchronisation, die etwas gesendet hat: Ein Durchlauf ohne Sendung lässt sie unverändert, und vor dem ersten Senden wird nichts gesagt. Auf einem Rechner mit Starter sagen zwei Zeilen, **wie lange die Synchronisation gedauert hat**: die letzte und **die längste von heute** (auf diesem Gerät gespeichert), in Sekunden, Schritt für Schritt (Abgleich, Commit, Empfang, Senden …), mit der Zahl der Git-Befehle und dem Gesendeten („8 s — Commit 1 s · Empfang 2 s · Senden 4 s · 12 Git-Befehle (1 s) · 38 Ko gesendet“); ein kürzerer Durchlauf ersetzt die längste nicht, ein anderer Tag löscht sie.

**Die Sicherung.** Allein auf diesem Gerät bewahrt „Exportieren (eine Datei)“ alle Ihre Daten in einer Datei auf: Sie
ist die einzige Kopie. Sie wird auf jeder Stufe angeboten, wenn kein Austausch angekreuzt ist, und nur auf der Stufe Vollständig, wenn einer es ist (die Daten liegen dann auch im Repository). Auf der Stufe Einstieg hat sie nur „Exportieren (eine Datei)“ und „Importieren (zusammenführen)…“ (genug, um ein neues Gerät wieder aufzusetzen); „Durch eine Datei ersetzen…“, das einzige, das überschreibt, kommt ab der Stufe Alltag. Unter den Schaltflächen sind die Archive vor einem Ersetzen (die letzten 3) aufgelistet, je eine Zeile: Datum und Uhrzeit, Anzahl der Dateien und rechts das Export-Symbol (sein Name sagt, um welches Archiv es geht) — damit keines mit der Meldung nach dem Ersetzen verloren geht. „Importieren (zusammenführen)…“ übernimmt sie, ohne hier etwas zu verlieren; „Durch eine Datei
ersetzen…“ löscht zuerst, was auf dem Gerät ist, außer dem, was die Sicherung nicht enthält: ohne Identität bleiben Trigramm und Zugang des Geräts; mit einem anderen Trigramm ersetzt dieses das hiesige, und die Frage sagt es.

**Repository-Kopien leeren.** Wenn etwas seltsam wirkt, leert „Repository-Kopien leeren“ (Gruppe „Gerät“; eine Zeile des Blocks „Status“ führt dorthin) die Kopien der Repository-Dateien, die das Gerät wieder lesen kann, und liest sie neu. Es nennt vorher die Zahlen, stellt eine einzige Frage und sendet zuerst, was wartet. Nie Ihre wartenden Sendungen, Ihr Profil (Trigramm, Zugang), Ihre Einstellungen, Entwürfe oder Dokumente. Ohne Netz oder wenn das Repository nicht antwortet, wird nichts geleert: Das Gerät hätte bis zur Rückkehr des Netzes keine Basen.

**Alles auf diesem Gerät zurücksetzen.** Um zum ersten Start zurückzukehren: „Alles zurücksetzen“ (Gruppe „Gerät“, unter „Repository-Kopien leeren“) löscht das Profil, die Einstellungen, die Dokumente und die auf diesem Gerät gehaltenen Kopien und startet die Seite danach mit der Einführung neu. Das Fenster sagt, was geht und was bleibt (die Daten des Rechners), öffnet sich auf „Abbrechen“, und sein roter Knopf reagiert nur auf Finger oder Maus der Person. Offline oder mit wartenden Sendungen wird nichts gelöscht. Bei einem gekoppelten Gerät wird der Rechner gebeten, es zu vergessen; antwortet er nicht, sagt das Fenster es, und Sie entfernen das Gerät unter Wartung › Verbundene Geräte. Auf einer mit anderen Websites geteilten Adresse (github.io) wird nur gelöscht, was die Suite dort geschrieben hat.

**Die Offline-Daten.** Jede veröffentlichte Zone hat ihre Zeile: ihren Status auf diesem Gerät, ihren Zyklus und ihre
Größe. „Offline behalten“ lädt sie ganz herunter (am besten im WLAN); „Freigeben“ gibt den Platz zurück. Mit dem Starter sagt eine Zeile „Auf diesem Rechner (Starter)“, wie viel die lokalen Daten des Rechners wiegen, die vom Starter gespeicherten Karten eingeschlossen; sie ist nur lesbar und fehlt ohne Starter. Größen werden überall in denselben Einheiten geschrieben (KiB, MiB, GiB).

**Die Aufgaben des Starters.** Auf dem Rechner mit Starter sagt eine Karte (unter „Gerät“), was der Starter gerade tut: jede Aufgabe in zwei Zeilen — was und wie lange („Basis · Aktualisieren (fr) — 2 min“), dann wer sie angefordert hat, von welchem Bildschirm und warum („Sie (ABC), Kraftstoff · für die Ebene Auto“). Eine dritte Zeile erscheint nur bei einer Auffälligkeit (Stopp angefordert, keine Antwort; orange) oder einer Erklärung („lässt sich nicht abbrechen: …“, „Zurückgestellt: …“; grau). Das Kreuz einer sauberen Aufgabe öffnet eine Frage, die sagt, was der Stopp zurücklässt; das einer Aufgabe, die nur zwischen zwei Schritten anhält, fordert den Stopp sofort an; eine Aufgabe, die sich nicht abbrechen lässt, hat keines. „Alle abbrechen“ erscheint ab zwei Aufgaben und sagt, was bleibt. Die Zeile „Starter-Aufgaben“ der Karte „Zustand“ gibt die Anzahl („4 laufen · 2 wartend“). Die Karte gibt es nur auf dem Rechner, nie von einem gekoppelten Gerät. Solange eine Aufgabe läuft, nennt sie die Pastille der Kopfzeile in einer Zeile mit ihrem Stand und einem feinen Fortschrittsstreifen („Verfahren · Erstellen — 117 von 141“); auf einem Telefon ist es das Band unter der Kopfzeile, das jeder bereits vorhandenen Warnung weicht. Ein Antippen öffnet die Karte „Zustand“ der Einstellungen, die die Aufgaben mit „Anhalten“ zeigt; „fortgesetzt“ erscheint, wenn eine Aufgabe nach einem Neustart des Starters oder nach einer Geste weiterläuft, bis ihr Stand vorrückt. Eine fehlgeschlagene Aufgabe lässt die Pastille orange, bis das Detail geöffnet wurde; das Ende einer Aufgabe wird einmal gemeldet, mit dem festgestellten Stand („Karten · Lesen: beendet — 2.062 Karten gelesen.“; „nicht gelesen“ kommt nur dazu, wenn die Aufgabe selbst eine Zahl fehlgeschlagener Lesungen meldet).

## Der Wetterschlüssel

METAR funktioniert ohne Schlüssel. TAF braucht auf einem Gerät ohne Starter (Telefon, Website) einen persönlichen und
kostenlosen avwx.rest-Schlüssel: „Schlüssel auf avwx.rest erstellen ↗“ öffnet die Seite des Anbieters. Fügen Sie ihn
unter „Wetterschlüssel (TAF, avwx.rest)“ ein, dann „Speichern“; „Testen“ fragt das TAF eines Flugplatzes ab, „Löschen“
entfernt ihn. Der Schlüssel bleibt nur auf diesem Gerät (zusammen mit Ihrer Identität gespeichert: Er überlebt das Schließen des Browsers), nie im Repository oder in einer Sicherung, und wird nie wieder
angezeigt. Auf einem vom Starter bedienten Rechner ist er unnötig: Der Starter liefert das TAF.

## Little-Navmap-Profile

Auf einem vom Starter bedienten Rechner exportiert die Karte „Little-Navmap-Profile (.lnmperf)“ Ihre Leistungsprofile
in die .lnmperf-Dateien eines Ordners. Das JSON-Profil ist die einzige Quelle: Ordner wählen (der von Little Navmap
wird vorgeschlagen, wenn er gefunden wird), „Speichern“, dann „Profile exportieren“, wann Sie wollen; im Hintergrund
geschieht nichts. Ein Profil ohne Datei erhält eine, ein geändertes Profil schreibt seine neu; eine in Little Navmap
geänderte oder nur aus Little Navmap stammende Datei wird nie stillschweigend übernommen oder überschrieben: die Karte
listet sie, und sie wird über Luftfahrzeuge › „Datei importieren“ importiert, das das Profil vor dem Schreiben zeigt.
Eine Datei wird nie gelöscht: die eines entfernten Profils kommt in den Unterordner `_removed`. „Beenden“ trennt die
Verbindung. Profile, denen ein von Little Navmap verlangter Wert fehlt, werden aufgelistet und nicht geschrieben. Auf
einem Telefon lädt Kraftstoff das Profil als .lnmperf-Datei herunter.

## Die API-Schlüssel der Fluggesellschaft

Auf einem vom Starter bedienten Rechner klappt auf der Stufe Vollständig die Schaltfläche „API-Schlüssel der
Fluggesellschaft (IVAO, EAD Basic)“ der Karte „Verwaltung“ die Einstellung des IVAO-API-Schlüssels auf: Er bleibt im Ordner
`secrets/` des Starters, nie im Browser oder in den Daten. „Testen“ prüft, ob IVAO antwortet; „Löschen“ entfernt ihn.

Unter dem IVAO-Schlüssel nimmt der Block „EAD Basic (EUROCONTROL)“ Benutzername und Passwort Ihres EAD-Basic-Kontos auf: Sie geben sie einmal dem Starter dieses Rechners (Ordner `secrets/`), der sie verwahrt; die Seite zeigt sie nie wieder an, sie sagt nur, ob und wann sie gespeichert sind. Es ist ein persönliches Konto, das Sie selbst auf der Website von EUROCONTROL anlegen, kein Schlüssel der Fluggesellschaft. Sie dienen zu „Verfahren von … lesen“ (ein Flugplatz pro Geste) und, in Daten, zu „Aktualisieren“ und „Mit dem EAD lesen“. EAD Basic ist ein Demonstrationswerkzeug mit nicht operativen Daten, nur für die Simulation zu verwenden (der Hinweis bleibt angezeigt). „Löschen“ entfernt sie aus dem Starter. Eine abgelehnte Kennung oder ein abgelehntes Passwort setzt den EAD-Zugang 24 Std. aus: Prüfen Sie beides vor dem Speichern.

<a id="settings-ivao-app"></a>Unter dem Block EAD Basic führt ein Link zum Assistenten „IVAO-Anwendung (Anmeldung der Piloten)“ (die gleichnamige Karte, Gruppe „Verwaltung“, oder `#settings?card=ivaoapp`). Er ermöglicht den Piloten, sich über das Relais der Fluggesellschaft oder über diesen Rechner bei IVAO anzumelden; sein Geheimnis bleibt im Starter (Ordner `secrets/`), nie in der Seite oder in den Daten.

1. Öffnen Sie die IVAO-Seite, die der Assistent angibt (`https://developers.ivao.aero/create`; IVAO-Konto erforderlich).
2. Füllen Sie das Formular aus: Name = Name der Fluggesellschaft; App Type = Third Party; Active = Enabled.
3. Klicken Sie „+ Add Redirect URL“ einmal pro Rücksprungadresse, die der Assistent auflistet, und fügen Sie sie unverändert ein („Kopieren“ liefert sie exakt).
4. Klicken Sie Submit und übertragen Sie die von IVAO angezeigte Client ID und das Client Secret in den Assistenten.

Der Starter schreibt Client ID und Client Secret nach `secrets/ivao_oauth.json`: Sie bearbeiten keine Datei, und die Seite zeigt sie nie wieder an (sie sagt nur, ob und wann die Anwendung gespeichert ist). „Testen“ erreicht das OpenID-Discovery-Dokument von IVAO; „Löschen“ entfernt die Anwendung. Der API-Schlüssel der Anwendung (`secrets/ivao.json`) ist eine andere Einstellung: Der Schlüssel einer neuen Anwendung wird unter „IVAO-Schlüssel“ übernommen.

## Das Tablet neben dem Simulator

<a id="settings-lan-access"></a>Sie fliegen am Rechner (X-Plane) und möchten die Karte auf einem Tablet oder Telefon: Auf dem Rechner, den der
Starter bedient, öffnet „Zugang des Rechners“ die Pilot-App für Geräte im selben lokalen Netz (oder starten Sie
`lancer.cmd --lan`).

1. **Für Geräte im lokalen Netz öffnen**: Die Karte zeigt die auf dem Gerät zu öffnende Adresse, ihren QR-Code und
   einen 8-stelligen Kopplungscode. Windows fragt eventuell, ob Python erlaubt werden soll: nur für private
   Netzwerke zulassen.
2. Scannen Sie auf dem Tablet den QR-Code mit der Kamera (oder tippen Sie die Adresse), dann geben Sie den Code ein.
   Er wird nur **einmal pro Gerät** abgefragt.
3. Das Tablet sieht dann die Daten des Rechners, die Position des Simulators im Flugabzeichen und oben „Starter auf
   <Rechner>“.

- **Nur in einem vertrauenswürdigen Netz**: Alles läuft über http, unverschlüsselt. Zu Hause ja; in einem
  öffentlichen oder Hotel-WLAN nie.
- Der Zugang schließt sich mit dem Starter oder mit „Zugang schließen“. Ein gekoppeltes Gerät bleibt gekoppelt;
  „Geräte vergessen“ verlangt von allen erneut einen Code (zum Beispiel bei einem verlorenen Tablet).
- Auf dem Tablet funktioniert die App nicht offline und nutzt nicht sein GPS: Der Browser gewährt beides nur über
  https. Die Position kommt vom Simulator des Rechners.
- Ein Code gilt nur einmal und 10 Minuten: „Neuer Code“ gibt einen anderen. 5 falsche Codes von einem Gerät: eine
  Minute Wartezeit; 30 in einer Stunde: Die Kopplung schließt sich bis zum nächsten „Neuer Code“. „Vergessen“ neben
  einem Gerät (mit seinem Kopplungsdatum, in UTC) entfernt nur dieses.
- Nur die Hauptadresse des Rechners wird geöffnet; die anderen (VPN, virtuelle Maschinen) nur über „Auch öffnen“. Eine
  Adresse, die sich nicht öffnen lässt, wird in der Karte genannt; das Fenster des Starters sagt, warum.

## Ein Git-Repository für data/

**GitHub oder GitLab?** Das ist keine Einstellung: Der Anbieter wird aus der Adresse des entfernten Repositorys gelesen und oben in „Verwaltung › Entferntes Repository von data/“ angezeigt; die Karte „Datenzugang“ führt dorthin.

Auf einem vom Starter bedienten Rechner zeigt auf der Stufe Vollständig die Schaltfläche „Entferntes Repository von
data/“ der Karte „Verwaltung“ das entfernte Repository von `data/`: seine Adresse und seinen Zweig. Um es einzustellen oder zu ändern, tippen Sie die Adresse (`git@host:konto/repo.git` oder `https://…`,
ohne Passwort oder Token darin): „Prüfen“ sagt, ob das Repository antwortet, „Speichern“ stellt es ein. Für eine andere Adresse als die der Konfiguration öffnet sich ein Ja-/Nein-Fenster auf dem Computer, nicht auf der Seite: Die Karte sagt es vor dem Klick; beantworten Sie es (es kann hinter anderen Fenstern liegen), dann kehren Sie zurück. Abgelehnt, geschlossen oder schon geöffnet: Die Karte nennt den Grund, und `data/` bleibt, wie es ist. Das ist gewollt: Eine präparierte Seite darf Ihre Daten nicht anderswohin senden können. Nichts blockiert: Ein
Repository, das nicht antwortet, wird nur gemeldet.

- **Der Zugang zum Repository** wird auf dem Computer eingestellt: ein SSH-Schlüssel für eine Adresse `git@…`, in Git
  gespeicherte Zugangsdaten für eine Adresse `https://…`.
- **Der Anbieter** einer Konfiguration wird gewählt (github oder gitlab), nie erraten; der Bereich liest nur die Adresse des entfernten Repositorys (GitHub, gitlab.com, framagit.org oder ein selbst gehostetes GitLab, das die Konfiguration des Geräts mit demselben Host nennt; sonst „Anbieter nicht erkannt“). Oben im Bereich steht „Anbieter: GitLab · Projekt Gruppe/Projekt“ (das Projekt ist ein Link zu seiner Seite); bei GitLab führt der Link „Token der Piloten“ zur Erstellung der Aufnahme-Tokens; bei GitHub schlägt der Bereich vor, die Adresse eines GitLab-Projekts einzugeben, denn die Aufnahme per Projekt-Token setzt eines voraus. Die Seite schlägt nur vor: Ein Repository-Wechsel läuft wie immer über das Ja-/Nein-Fenster des Starters. Die exportierte Konfiguration trägt immer den Anbieter (github oder gitlab; ein unbekanntes Repository wird abgelehnt, nie als „other“ exportiert), und die Seite des Piloten öffnet sich darauf. Eine alte Konfiguration ohne Anbieter wird nur für github.com akzeptiert. Ohne Starter wird eine GitLab-Konfiguration auf dem Gerät wie eine GitHub-Konfiguration angewendet.
- **Mehrere Nutzer über git** brauchen dieses entfernte Repository: Ohne es führt das Kästchen „Mehrere Nutzer“ nirgends
  hin, und die Karte „Nutzungen“ erinnert daran.
- **data/ fehlt oder ohne git**: Die Karte „Datenzugang“ öffnet einen Weg, auf jeder Stufe. `data/` ist ein vom Code-Repository ignorierter Ordner;
  er wird ein eigenes Git-Repository, verbunden mit dem Datenrepository (kein Submodul). Tippen Sie die Adresse des
  Datenrepositorys und bei Bedarf einen Benutzernamen und ein Passwort oder Token (nie von der Seite gespeichert;
  „Merken“ überlässt sie Git auf diesem Computer). Ohne `data/` klont „Daten holen“ es; bei einem `data/` ohne git
  verbindet „data/ in dieses Repository übernehmen“ es mit dem Repository. Die Karte verfolgt
  die Arbeit und liest den Zustand am Ende neu; ein Fehlschlag wird erklärt, nichts geht verloren.
- **Neu geschriebene Historie des Repositorys** (etwa um große Dateien daraus zu entfernen): Die Synchronisation
  dieses Rechners verweigert dann jede Zusammenführung und sagt es; nichts geht verloren. Hier zeigt „Neue Historie
  übernehmen“ zuerst, was hinausgeht (Ihre Commits, die übertragenen Datendateien), fragt nach, bewahrt den alten Stand
  in einer lokalen Referenz, überträgt Ihre Datendateien auf die neue Historie und synchronisiert dann. Eine Datei
  außerhalb der synchronisierten Daten wird nie erneut gesendet.

## Konto und Token erstellen

<a id="settings-github-token"></a>**GitHub-Konto und Token (Pilot).** Noch kein GitHub-Konto? Erstellen Sie eines und dann Ihr Token für das Datenrepository.

1. Gehen Sie auf https://github.com/signup, bestätigen Sie die E-Mail-Adresse, wählen Sie einen einfachen Benutzernamen.
2. Geben Sie diesen Namen dem Administrator: Er lädt Sie zum Datenrepository ein.
3. Nehmen Sie die per E-Mail erhaltene Einladung an (https://github.com/<Repository>/invitations).

**Repository eines Benutzers** (GitHub erlaubt dafür kein feingranulares, auf dieses Repository beschränktes Token): ein „klassisches“ Token.

1. Melden Sie sich bei GitHub mit dem zum Repository eingeladenen Konto an.
2. Öffnen Sie https://github.com/settings/tokens/new?scopes=repo&description=SOG%20Pilote (ein „klassisches“ Token, bereits vorausgefüllt; oder: Ihr Avatar › „Settings“ › „Developer settings“ › „Personal access tokens“ › „Tokens (classic)“ › „Generate new token (classic)“).
3. „Note“: SOG Pilot.
4. „Expiration“: „Custom“, in einem Jahr.
5. „Select scopes“: nur „repo“ (bereits angekreuzt).
6. „Generate token“, dann sofort kopieren: GitHub zeigt es nur einmal.
7. Fügen Sie es unter „Persönliches Token“ ein. Senden Sie es nie in einer Nachricht.

Dieses klassische Token öffnet alle Repositorys Ihres Kontos: Hat dieses Konto weitere, erstellen Sie besser ein eigenes GitHub-Konto nur für das Fliegen.

**Repository einer Organisation**: ein feingranulares Token.

1. Melden Sie sich bei GitHub mit dem Konto an, das Zugriff auf das Repository hat.
2. Öffnen Sie https://github.com/settings/personal-access-tokens/new.
3. „Token name“: SOG Pilot.
4. „Expiration“: „Custom“, in einem Jahr.
5. „Resource owner“: die Organisation.
6. „Repository access“: „Only select repositories“, dann das Repository.
7. „Permissions“ › „Repository permissions“ › „Contents“: „Read and write“ („Metadata“ lesend kommt von selbst).
8. „Generate token“, dann sofort kopieren: GitHub zeigt es nur einmal.
9. Fügen Sie es unter „Persönliches Token“ ein. Senden Sie es nie in einer Nachricht.

Erstellen Sie nach Ablauf auf dieselbe Weise ein neues. Die Organisation muss feingranulare Tokens akzeptieren (Organisationseinstellungen › Personal access tokens).

<a id="settings-gitlab-pilot-token"></a>**Token eines Piloten auf GitLab, von Hand (Administrator).** Ein Projekt-Token pro Pilot; mit dem Starter erstellt „Token erstellen“ (Bildschirm „Token der Piloten“) es für Sie.

1. Öffnen Sie die Seite der Zugriffstoken des Projekts (Settings › Access tokens).
2. „Token name“: das Kürzel des Piloten.
3. „Expiration date“: 90 Tage empfohlen, höchstens 365, nie ohne Datum.
4. „Role“: Developer.
5. „Scopes“: api, sonst nichts.
6. Klicken Sie „Create project access token“ und kopieren Sie das Token sofort: GitLab zeigt es nur einmal.
7. Prüfen Sie, dass der Datenzweig Developers pushen lässt (Settings › Repository › Protected branches: „Allowed to push and merge“ = „Developers + Maintainers“, Force-Push aus), sonst schlagen Schreibvorgänge mit einem 403-Fehler fehl.

Zum Entziehen des Zugriffs eines Piloten: Settings › Access tokens › Revoke, in der Zeile seines Kürzels.

## Einen Piloten einrichten

**Die Konfiguration vorbereiten (Administrator).** In der Karte „Verwaltung“ (Stufe „Vollständig“) bereitet „Piloten hinzufügen“ die Konfiguration eines Piloten vor (siehe „Piloten hinzufügen (Administrator)“ weiter unten). Sie gibt **drei Formen derselben Konfiguration**: die Datei sog-config-<TRI>.json, den Link und seinen QR-Code; senden Sie, welche Sie möchten. Der Pilot scannt den QR-Code mit der Kamera seines Telefons: Er öffnet den Link, der zum Assistenten führt. Sie enthalten die Fluggesellschaft, das Datenrepository, das Kürzel und die Token-Anleitung, nie ein Token oder ein Geheimnis; der Eigentümer des Repositorys (Benutzer oder Organisation) ist dort vermerkt, er entscheidet, welches Token zu erstellen ist. Für ein GitHub-Repository laden Sie zuerst den GitHub-Namen des Piloten mit dem Recht Write auf das Repository ein (der Link führt zur Mitarbeiterseite des Repositorys).

**Der Fluggesellschaft beitreten (Pilot).** Der QR-Code (mit der Kamera des Telefons gescannt: Er öffnet den Link), der Link, „Der Fluggesellschaft beitreten…“ (Karte „Datenzugang“: Der Assistent ohne Konfiguration bittet, den erhaltenen Link einzufügen oder die Datei zu wählen) und die dritte Karte des Tutorials beim ersten Start öffnen den Assistenten
„Der Fluggesellschaft beitreten“, ein Bildschirm pro Schritt: die erhaltene Konfiguration; das Konto (bei Bedarf mit dem
Registrierungslink erstellen) und der Benutzername; die anzunehmende Einladung; das Token, Schritt für Schritt
(klassisch für das Repository eines Benutzers, feingranular für das einer Organisation); das eingefügte und getestete
Token; die Netzwerk-IDs; zuletzt „Abschließen und synchronisieren“, dann die Offline-Daten. Angekreuzte Kästchen bleiben
auf dem Gerät: Eine Karte der Einstellungen bietet an, dort fortzusetzen, wo Sie waren. Das Tutorial „Der
Fluggesellschaft beitreten“ folgt denselben Schritten.

**Beitritt zu einem GitLab-Projekt (Pilot).** Ist die empfangene Konfiguration ein GitLab-Projekt, erstellen Sie nichts: kein Konto, keine Einladung, kein Token. Der Assistent hat nur drei Bildschirme: die gelesene Konfiguration (Fluggesellschaft, Projekt), dann „Das Token einfügen“ — fügen Sie das Token ein, das der Administrator Ihnen getrennt gesendet hat (nie im Link); Ihr Kürzel wird aus der Konfiguration gelesen, Sie tippen es nicht — dann „Beenden und synchronisieren“. Ihre VID-, CID- und SimBrief-Kennungen tragen Sie später unter Einstellungen › Identität ein. Bevor das Token angenommen wird, fragt die App GitLab, um welches Token es sich handelt. Ein persönliches Token (es gilt für alle Ihre Projekte) löst eine Frage aus: Bevorzugen Sie das Projekt-Token vom Administrator; antworten Sie „Nein“, wird nichts gespeichert. Ein Token ohne Ablaufdatum (oder mit mehr als einem Jahr) oder mit mehr Rechten als nötig wird mit einer Warnzeile gemeldet, ohne Sie zu blockieren. Die Karte „Zugang zu den Daten“ sagt dasselbe über ein persönliches Token, ohne Frage: Allein mit Ihrem eigenen Repository ist ein persönliches Token das richtige.

**Nicht mehr als die Datei.** Nur was die Konfiguration enthält, wird eingerichtet, und der Zugang wird erst
gespeichert, wenn das Token getestet ist; „Testen“ sagt, was nicht stimmt: Einladung noch nicht angenommen, Token falsch
kopiert oder abgelaufen, Token ohne Recht auf den Inhalt. Ein klassisches Token öffnet alle Repositorys des Kontos: Für
das Repository eines Benutzers wird ein eigenes GitHub-Konto nur für das Fliegen empfohlen. Eine Datei in einem anderen
Format wird mit einer Meldung abgelehnt. Die Fluggesellschaft wird nur ins Repository geschrieben, wenn es noch keine
hat. Auf einem Rechner, dessen data/ diesem Repository bereits folgt, überspringt der Assistent Konto und Token. Ohne
Starter erreicht die App ein GitHub-Repository oder ein Projekt auf einer GitLab-Instanz (gitlab.com): Fügen
Sie die Adresse des Projekts (https://gitlab.com/gruppe/projekt) und das Projektzugangstoken ein, das der Administrator
Ihnen gegeben hat; das Token wird nur an diese Instanz gesendet. Ist die empfangene Konfiguration oder der Zugang des Geräts ein GitLab-Projekt, erwartet die Karte „Datenzugang“ die Adresse des Projekts und beschreibt das Projekt-Token (Rolle Developer, `write_repository`).

## Verwaltung

**Die Verwaltungsseiten.** Auf der Stufe „Vollständig“ (Karte „Stufe“) sammelt die Karte „Verwaltung“ unter „Über“ die
Verwaltungs- und Testseiten, **eine Schaltfläche pro Seite**, jede mit einem Satz; auf den anderen Stufen erscheint sie nicht, und nichts vom Administrator steht auf den anderen Karten. In der App: die Schaltfläche
„Abstimmung der Kartenschwellen“ (`#maps?tune=1`, auf einem Telefon nur lesbar; sie öffnet die Abstimmungsseite: für jedes Kartenelement und jeden Modus die Zoomstufen, in denen es erscheint, für die Fluggesellschaft gespeichert, `airline/map_profiles.json`; ein Modus, den Sie nie gespeichert haben, übernimmt die Schwellen eines abgestimmten Modus, die Seite sagt es; der Regler „Komplexität“ der Karte verschiebt nur den Zoom), zurück mit dem Zurück-Pfeil; die Schaltfläche „Grenze der Flugzone“, die ein Kästchen
„Linie der Flugzonengrenze anzeigen“ aufklappt (sofort für die Fluggesellschaft gespeichert, mit den Schwellen, in `airline/map_profiles.json`,
Schlüssel `edge`; die Linie wird angezeigt, bis Sie etwas einstellen); die Schaltfläche „Pistenschwellen auf der Karte“, die eine Liste von 8 bis 16 aufklappt: die Zoomstufe, ab der die Karte die Pistenschwellen zeichnet (sofort für die Fluggesellschaft gespeichert, dieselbe Datei, Schlüssel `runwayZoom`; 11, bis Sie etwas einstellen); die Schaltfläche „Piloten hinzufügen“ (siehe weiter unten); auf einem vom
Starter bedienten Rechner die Schaltflächen „Entferntes Repository von data/“ und „API-Schlüssel der Fluggesellschaft
(IVAO, EAD Basic)“, die ihre Einstellung aufklappen (siehe „Ein Git-Repository für data/“ und „Die API-Schlüssel der
Fluggesellschaft“);
der Fahrplan (`#roadmap`, der sich auf „Plan“ öffnet: eine Summe „n Funktionen von m geliefert“, ein oranger Kasten, der die zu klärenden Fragen zählt (jede in einer Zeile, beim Antippen), sechs eingeklappte Blöcke (Flug, Basis, Missionen, Analysen, Team, Rahmen) mit ihrem „n von m geliefert“, höchstens 7 Zeilen je Funktion (in Arbeit, angekündigt, zu klären, dann geliefert); eine Funktion in Arbeit, angekündigt oder zu klären, und eine gelieferte mit einer offenen Karte tragen eine Temperatur, Kalt, Lauwarm oder Heiß: Ein Antippen ihrer Zeile öffnet sie als drei 44-px-Knöpfe und einen Kommentar („warum diese Temperatur“), vom Launcher in `organisation/PRIORITES.json` geschrieben oder, ohne Launcher, auf dem Gerät behalten („nicht gesendet“); höchstens 7 heiße Funktionen, die achte ist mit ihrer Ursache darunter ausgeschaltet; „Prioritäten“ zeigt zuerst die heißen Funktionen (geöffnet), dann die sechs eingeklappten Blöcke in der Reihenfolge des Plans, dann die kalten (eingeklappt), die Fehler unter ihrer Funktion, ein Änderungswunsch unter jeder Karte); die Abnahme (`#recette`): ein Funktionstest je gelieferte Karte mit „Bestanden“, „Abgelehnt“ und einem Kommentar (bei einer Ablehnung Pflicht), vom Starter in `organisation/RECETTE.json` geschrieben; ein bereits bekannter Fehler sagt „in Arbeit, nicht erneut testen“; ein zweiter Reiter „Zu entscheiden (n)“ stellt die zu entscheidenden Punkte als Multiple-Choice mit freiem Feld (Antworten vom Starter in `organisation/DECISIONS_REPONSES.json` geschrieben; ohne Starter, auf dem Telefon, oder auf einem Rechner, dessen Starter keinen Ordner `organisation/` hat, gehen die Antworten und die Urteile über das Datenarchiv, und der Rechner mit diesem Ordner trägt sie ohne Geste in seine Dateien ein, das neueste gewinnt („vom Telefon“), ein mehr als 5 Min. in der Zukunft datierter Eintrag wird ignoriert und gezählt; eine Antwort oder ein Urteil, das nicht abgeht, sagt es mit einer Meldung, samt Grund); ein Reiter „Zu korrigierende Leser (n)“, vorhanden, wenn es Anmerkungen zu den Lesern gibt, führt sie je eine Zeile auf (die Datei, die Anmerkung, „Erwartet: …“ und gegebenenfalls „Blockiert: …“) mit zwei Gesten, „Berücksichtigt“ und „Neu geliefert“, geschrieben wie die Antwort auf einen zu entscheidenden Punkt; die Zeile bleibt, bis sie gelöst ist (vom Relais geschlossen, sobald die Lieferung festgestellt ist), und die Zahl am Reiter zählt die noch nicht neu gelieferten; jeder Abschnitt sagt oben, was er verlangt: testen, entscheiden, korrigieren; und die Diagnose der Karte „Über“.

**Der Assistent des Administrators.** Die Schaltfläche „Assistent des Administrators“ (Karte „Verwaltung“ oder die Adresse `#settings?card=assistant`) nimmt den Administrator an die Hand: sechs Schritte, der Reihe nach, jeder mit seinem an der Installation gelesenen Zustand (erledigt, zu tun, optional, unbekannt), einem Satz und einer Schaltfläche zur Karte, die den Schritt einstellt. Der erste offene Schritt hat die farbige Schaltfläche. Das Datenrepository (ein Remote-Repository für data/ und, bei GitLab, Ihr Administrator-Token auf diesem Rechner), die Fluggesellschaft (ihr Name, im Modul Website; Ihr Kürzel steht unter Einstellungen › Identität), die Luftfahrtbasis (mindestens eine veröffentlichte Zone), der erste Pilot („Piloten hinzufügen“), dann, optional, die Geräte und die Schlüssel (IVAO, EAD). Der Zustand der Installation, wie der Rahmen ihn gibt, steht unten. Der Assistent schreibt nichts: Jede Schaltfläche öffnet die schon vorhandene Karte.

**Piloten hinzufügen (Administrator).** Auf der Stufe „Vollständig“ bereitet die Schaltfläche „Piloten hinzufügen“ der Karte „Verwaltung“ (wo der Export möglich ist) alles für einen Piloten vor, der noch nichts hat. Tippen Sie sein Kürzel, seinen Namen, wenn Sie ihn anreden wollen, die Sprache der Nachricht und die Adresse der veröffentlichten App, dann „Vorbereiten“: Sie erhalten Datei, Link und QR-Code (drei Formen derselben Konfiguration), Ihre Schritte und eine Nachricht zum Kopieren in der gewählten Sprache. Für ein GitLab-Repository sind Ihre Schritte: das Projekt-Token des Piloten erstellen (eines pro Pilot, Name = sein Kürzel, Rolle Developer, Bereich `api`, Ablaufdatum 90 Tage empfohlen und höchstens 365, nie ohne Datum), es sofort kopieren (GitLab zeigt es nur einmal), prüfen, dass der Datenzweig Developers pushen lässt, und wissen, wie man widerruft (Settings › Access tokens › Revoke). Mit dem Starter öffnet „Token erstellen“ den Bildschirm „Token der Piloten“ mit dem bereits eingetippten Kürzel: Der Starter erstellt das Token mit dem des Administrators; die Schritte von Hand bleiben darunter eingeklappt. Ohne Starter sind sie offen. **Senden Sie das Token getrennt von der Nachricht** (anderer Kanal, oder fügen Sie es vor dem Piloten ein): Es steht nie im Link und nie in der Nachricht. Für ein GitHub-Repository sind die Schritte die des Exports.

<a id="settings-sources"></a>**Datenquellen.** Die Taste „Datenquellen“ (`#sources`, Stufe Vollständig) listet die Quellen der Luftfahrtdaten, die die Suite nutzt, erwägt oder zurückgestellt hat: für jede, was sie liefert, ihre Lizenz, ihren Status und einen Link, der sich in einem neuen Tab öffnet; für die, die sich mit jedem AIRAC-Zyklus ändern (SIA, VAC, eAIP, CIFP), ist der Link der des gültigen Zyklus, oben auf dem Bildschirm angegeben. Der Bildschirm lädt nichts herunter. Unter der Taste der Verwaltungskarte die absolute Adresse des Bildschirms, zum Öffnen oder als Lesezeichen („Link kopieren“). Er ersetzt das Daten-Labor, das am 28. Oktober 2026 entfernt wurde.

**Die Prüfstände, auf einem Rechner.** Vom Starter bedient, öffnen sie sich nur auf einem Rechner mit Starter (anderswo
werden sie ohne Link genannt); Pfade relativ zur Wurzel der Suite: `frame/aerodb/bench.html` und `frame/aerodb/offline_bench.html` (Luftfahrtbasis, online und offline),
`frame/store/test/` (Datenschicht, gegen das falsche GitHub) und `modules/maps/test/render.html` (Kartendarstellung).

**Die V2-Seiten.** Keine Schaltfläche mehr in dieser Karte: Alle Seiten der alten Version (Einstellungen › Wartung, Erster Start, Kartenstudio …) liegen im Bildschirm „Alte Seiten (V2)“ (`#legacy`), dem letzten Eintrag der Navigationsspalte jeder Anwendung, auf der Stufe Vollständig.

## Gut zu wissen

- **IVAO-Konto**: Die Karte „IVAO-Konto“ verbindet dieses Gerät über das Relais der Fluggesellschaft (oder den
  Starter des Arbeitsplatzes) mit Ihrem IVAO-Konto: „Bei IVAO anmelden“ öffnet die Seite von IVAO und kehrt dann hierher
  zurück. Das Relais verwahrt das Geheimnis der Anwendung der Fluggesellschaft; Ihr Token bleibt auf diesem Gerät, wird
  von selbst erneuert, nie in einer Sicherung. „Trennen“ löscht es und bittet IVAO, den Zugriff zu
  entziehen; kann IVAO das nicht, sagt Ihnen die Suite, ihn in Ihrem IVAO-Konto zu entziehen. Ohne eingerichtete
  IVAO-Anwendung ist die Schaltfläche aus und die Karte sagt, wo sie fehlt: auf diesem Arbeitsplatz richtet Verwaltung ›
  „IVAO-Anwendung“ sie ein (sie nennt die bei IVAO anzugebende Rückkehradresse); auf dem Relais richtet der Administrator
  sie ein.
- **Geräte**: ein einziger Bildschirm, Wartung › „Geräte“, für alle Geräte der Piloten, ob sie aus dem lokalen Netz oder
  über das Relais der Fluggesellschaft kommen (wenn der Starter als Relais läuft, hinter dem Reverse-Proxy des NAS, in
  https). Ein Pilot koppelt jedes Gerät einmal mit einem 8-stelligen Code, den der Administrator dort für sein Kürzel
  anfordert (einmal, 10 Minuten, auf dem einen oder anderen Kanal); seine Änderungen tragen dieses Kürzel. Jede Zeile
  nennt den Kanal des Geräts; ein mit dem Konsolencode gekoppeltes Gerät zeigt „Konsolencode“, und „Benennen“ gibt ihm ein
  Kürzel. Ein verlorenes Gerät oder alle eines Piloten, der geht, werden dort widerrufen.
- **Suite aktualisieren** (Verwaltung, mit dem Starter): einen Kanal wählen — stabil, Vorabversionen oder Entwicklungsstand —,
  „Prüfen“ sagt, was sich ändern würde, ohne etwas anzurühren, dann „Aktualisieren“ (nach einer Frage). Nie ein Schritt zurück;
  abgelehnt, wenn Dateien der Suite auf diesem Rechner geändert wurden, und während ein Auftrag des Moduls Daten oder eine
  Synchronisierung läuft (erneut versuchen, wenn er beendet ist). Die Daten bleiben unberührt. Genommen wird die Version, die
  das Repository der Suite angibt: Seine Tags sind nicht signiert, das Vertrauen ist dasselbe wie bei einer Aktualisierung von
  Hand mit git. Es ist die Version, die „Prüfen“ gezeigt hat: Hat sich der Kanal inzwischen geändert, wird nichts
  geschrieben und der Bereich bittet, erneut zu prüfen.
  Danach das Fenster des Starters schließen und lancer.cmd erneut starten.
- **Ordner dieses Rechners** (Verwaltung, mit dem Starter): wo die Suite, die Daten, die Downloads, die Datenbanken und
  Blätter von Little Navmap auf diesem Rechner liegen, der Pfad nur lesbar und woher er kommt; „Öffnen“ zeigt den Ordner im
  Dateiexplorer. Ein Pfad wird dort geändert, wo es angegeben ist, nie hier; X-Plane ist dem Starter unbekannt.
- **Websites, die die Suite kontaktieren kann** (Verwaltung, mit dem Starter): die Websites, die die Seiten der Suite aufrufen
  dürfen, nur lesbar, nach Herkunft geordnet (der Code, die Konfiguration, jedes Modul, die Werkzeugseiten, die von Ihnen
  hinzugefügten), jede in einem geschlossenen Block mit der Anzahl ihrer Websites (nur „Von Ihnen hinzugefügt“ ist offen), alle über https; eine Website, die der Starter anstelle der Seite aufruft, trägt den Vermerk „läuft über den Starter“. Eine
  Website wird in der Wartung entfernt, nie hier.
  Ein letzter Block, „Vom Starter gelesen“, sagt, was der Starter selbst liest, wozu jede Website dient und wann sie gelesen wird (automatisch, wenn ein Flug es braucht, beim Öffnen eines Bildschirms, den die Zeile nennt, oder auf Ihre Anfrage).

<!-- generated:launcher-sites:begin (tools/help_sites.py --write ; do not edit by hand) -->
Vom Starter gelesen, nicht über eine Seite (aus seinen geschlossenen Tabellen von Websites berechnete Liste; für jede Website, wozu sie dient, dann was das Lesen auslöst: „automatisch“: der Starter liest eigenständig, innerhalb der genannten Grenze; „wenn ein Flug es braucht“: ein Flug oder der Bedarf eines Platzes oder eines Zyklus verlangt es, nie von sich aus; „beim Öffnen von …“: der genannte Bildschirm verlangt es beim Öffnen; „auf Ihre Anfrage“: eine Schaltfläche, ein Klick oder ein Import):

- `aeronav.faa.gov`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `aim-prod.avinor.no`: Website eines eAIP-Herausgebers; auf Ihre Anfrage.
- `aim.eans.ee`: Website eines eAIP-Herausgebers; auf Ihre Anfrage.
- `aip.dfs.de`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `aip.enaire.es`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `airframedb.com`: Luftfahrzeugtypen; auf Ihre Anfrage.
- `ais.lgs.lv`: Website eines eAIP-Herausgebers; auf Ihre Anfrage.
- `ais.nav.pt`: Website eines eAIP-Herausgebers; auf Ihre Anfrage.
- `api.github.com`: Lotsensektoren (VATSpy); auf Ihre Anfrage.
- `atc-bookings.vatsim.net`: ATC-Reservierungen von VATSIM; auf Ihre Anfrage.
- `cfapps.icao.int`: Luftfahrzeugtypen; auf Ihre Anfrage.
- `doc8643.icao.int`: Luftfahrzeugtypen; auf Ihre Anfrage.
- `eaip.avians.is`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `eaip.eans.ee`: Website eines eAIP-Herausgebers; auf Ihre Anfrage.
- `eaip.isavia.is`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `eaip.lvnl.nl`: Website eines eAIP-Herausgebers; auf Ihre Anfrage.
- `en.wikipedia.org`: Luftfahrzeugtypen; auf Ihre Anfrage.
- `files.pythonhosted.org`: optionale Python-Bibliotheken; auf Ihre Anfrage.
- `learningzone.eurocontrol.int`: Luftfahrzeugtypen; auf Ihre Anfrage.
- `nfdc.faa.gov`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `nms.aim.faa.gov`: NAT-Routen des Tages (Nordatlantik, FAA); beim Öffnen von Karte.
- `nms.aim.faa.gov`: NAT-Routen des Tages (Nordatlantik, FAA); wenn ein Flug es braucht.
- `nomads.ncep.noaa.gov`: Weltwetter (globale Vorhersage); automatisch, höchstens alle 6 h einmal.
- `overpass-api.de`: Bodenebene eines Platzes: Rollwege, Positionen, Haltepunkte (OpenStreetMap); wenn ein Flug es braucht, höchstens einmal pro AIRAC-Zyklus für jeden Platz; nach einem Fehlschlag kein neuer Versuch vor 10 min; vor 1 h nach 3 Fehlschlägen; vor 6 h nach 6 Fehlschlägen.
- `pypi.org`: optionale Python-Bibliotheken; auf Ihre Anfrage.
- `raw.githubusercontent.com`: Lotsensektoren (VATSpy); auf Ihre Anfrage.
- `s3.openaip.net`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `services6.arcgis.com`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `www.aidu.mod.uk`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `www.airnav.ie`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `www.ais.fi`: Website eines eAIP-Herausgebers; auf Ihre Anfrage.
- `www.aurora.nats.co.uk`: Karten, die die Karte öffnet; auf Ihre Anfrage.
- `www.aviationfanatic.com`: Luftfahrzeugtypen; auf Ihre Anfrage.
- `www.ead.eurocontrol.int`: EAD-Luftfahrtdatenbank, mit Ihrem Konto; auf Ihre Anfrage.
- `www.faa.gov`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `www.lvnl.nl`: Website eines eAIP-Herausgebers; auf Ihre Anfrage.
- `www.navcanada.ca`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `www.nm.eurocontrol.int`: RAD von EUROCONTROL (Streckenbeschränkungen); auf Ihre Anfrage.
- `www.sia.aviation-civile.gouv.fr`: Luftfahrtdatenbank eines Landes; auf Ihre Anfrage.
- `www.sia.aviation-civile.gouv.fr`: Karten, die die Karte öffnet; auf Ihre Anfrage.
- `www.sia.aviation-civile.gouv.fr`: Verfahren eines Platzes (SIA); wenn ein Flug es braucht, höchstens einmal pro AIRAC-Zyklus für jeden gelesenen Platz oder jedes gelesene Archiv.
- `www.simbrief.com`: Luftfahrzeugtypen; auf Ihre Anfrage.
- `www.wikidata.org`: Luftfahrzeugtypen; auf Ihre Anfrage.
<!-- generated:launcher-sites:end -->
- **Token der Piloten (GitLab)**: In der Anwendung Maintenance erstellt „Token der Piloten“ auf dem Rechner des Starters
  ein Projektzugangstoken je Pilot (nach seinem Kürzel benannt, Rolle Developer, höchstens ein Jahr) und widerruft es.
  Nach „Token erstellen“ zeigt der Bildschirm nur dieses Token, oben: Kopieren Sie es sofort (es wird nicht wieder
  angezeigt), mit dem, was dem Piloten zu sagen ist, und dem Link zu seiner Nachricht („Pilot hinzufügen“); die Liste
  „Vorhandene Token“ ist darunter eingeklappt, das neue steht dort als „gerade erstellt“. Der Starter verwendet dafür das Token des Administrators, das er nie zeigt: ein persönliches
  Zugangstoken Ihres GitLab-Kontos (Preferences › Access tokens), Bereich api, mit Ablaufdatum (höchstens ein Jahr),
  wobei dieses Konto Maintainer oder Owner des Projekts ist. Fügen Sie es unter „Token des Administrators“ unter der
  Liste ein; „Token des Administrators testen“ nennt das Konto, seine Rolle, seine Bereiche und sein Ablaufdatum; der Titel des Blocks sagt, ob ein Token gesetzt ist
  (sein Datum, die Instanz, das Projekt, die Uhrzeit des letzten Tests), nie seinen Wert. Eine
  Ablehnung durch GitLab wird mit ihrem Grund angegeben: Token abgelehnt (fehlt, abgelaufen oder ohne api), Konto ist
  nicht Maintainer, Projekt nicht gefunden. Der Datenzweig muss geschützt, für die Rolle Developer offen
  und ohne erzwungenes Pushen sein (auf gitlab.com ist der Standardzweig Maintainern vorbehalten): Der Bildschirm prüft es, und „Zweig für Developer öffnen“
  erledigt es nach einer Frage, die auch vor dem ersten Token gestellt wird. Ein Pilot, dessen Token beim Schreiben
  abgelehnt wird, liest „Der Zweig main des Projekts ist nicht für Developer offen“.
- **Ablauf der Token (GitLab)**: Die Liste „Vorhandene Token“ nennt je Token „läuft ab am … · in 12 Tagen“ (nichts vor 5 Tagen, orange von 5 bis 2 Tagen, rot am Vortag, „ist am … abgelaufen“ nach dem Datum); das Datum wird bei jedem Öffnen des Bildschirms bei GitLab neu gelesen, nichts davon wird gespeichert. Auf dem Rechner des Starters nennt der Block „Status“ der Einstellungen „2 Pilotentoken laufen bald ab (nächster: …)“: die Anzahl und das nächste Datum, höchstens einmal täglich neu gelesen, nie ein Name. Für das eigene Token behält das Gerät nur das Ablaufdatum, das GitLab angibt (nie das Token), liest es höchstens einmal täglich neu, nennt es im Block „Status“ und, unter 5 Tagen (rot am Vortag; nach Ablauf steht der Satz oben in den Einstellungen und unter der Kopfzeile), einmal täglich in einer Meldung. Ein abgelehntes Token heißt nur dann „abgelaufen am …“, wenn dieses bekannte Datum vorbei ist: GitLab antwortet auf ein abgelaufenes, ein widerrufenes und ein unbekanntes Token gleich. Bei GitHub wird kein Datum gelesen (der Browser kann den Header, der es trägt, nicht lesen).
- **Das Token**: auf github.com ein feingranulares Token, nur für das Datenrepository, „Contents“ lesen und schreiben,
  höchstens 90 Tage; auf GitLab ein Projektzugangstoken (eines je Pilot, nach seinem Kürzel benannt), vom Administrator
  erstellt. Es wird nie wieder angezeigt; fügen Sie es in keine Nachricht ein.
- **Ihre Einstellungen bleiben nach dem Schließen des Browsers**: Identität, Token und Wetterschlüssel liegen am selben Ort
  des Geräts, nie synchronisiert und nie in einer Sicherung. Hat Safari sie Ihnen trotzdem genommen (er löscht den Speicher
  einer kaum genutzten Seite), fügen Sie die App dem Home-Bildschirm hinzu: Dort ist sie besser geschützt. Die Diagnose
  („Kopieren“) sagt, ob der Browser versprochen hat, nicht zu löschen (`storage.persisted`).
- **Zugang trennen**: löscht das Token von diesem Gerät; ausstehende Änderungen bleiben und gehen hinaus, sobald der
  Zugang wieder eingestellt ist. Telefon verloren oder gestohlen: Löschen Sie das Token auch beim Anbieter (github.com, gitlab.com…).
- **V2-Einstellungen**: Wurde dieser Browser schon für V2 benutzt, bietet die Karte „V2-Einstellungen gefunden“ einmal
  an, Ihre Identität und Ihren Zugang zu übernehmen.
- **Über**: Links zu dieser Hilfe und zum Fahrplan (was geliefert, in Arbeit, geplant ist), dann die Diagnose,
  eingeklappt: Transport, letzte Synchronisation, Fehler, Repository-Baum, Referenzbasen und Luftfahrtbasis, Zeile
  für Zeile; „Kopieren“ legt alles in die Zwischenablage, zum Einfügen in Ihre Nachricht, um ein Problem zu melden. Das
  Token steht nie darin.

**Die Fluggesellschaft.** Auf der Stufe „Vollständig“ (oder über #settings?card=company) listet die Karte „Fluggesellschaft“ die Gesellschaften aus data/airline/index.json und „Persönlich“: Name, Code, Netzwerke (IVAO, VATSIM, offline) und Zahl der Luftfahrzeuge der Flotte. Die Karte heißt „Fluggesellschaft dieses Geräts“: eine Liste mit Optionsfeldern, eine Zeile je Gesellschaft (Name, Code, die Art in Worten — „Kommerziell“, „SO-Staffel“ oder „Persönlich“ —, Netzwerke und Flotte). Ein Tippen auf eine Zeile macht sie zur aktuellen Gesellschaft dieses Geräts (die Wahl gilt pro Gerät): nur die Optionsfelder ändern sich, die Liste wird nicht neu gezeichnet. Solange der Rahmen diese Wahl noch nicht speichern kann, sind die Felder grau, und die Karte sagt es. Darunter das Blatt der gewählten Gesellschaft (die anderen haben keins), aufgeklappt: die **Art** (zwei Optionsfelder, je ein Satz) und die **Missionsfamilien** (ein Feld je Familie: das Kürzel und der Name), vom Typ vorab angekreuzt, solange nichts angekreuzt wurde; Ankreuzen oder Abwählen schreibt themes.json, mindestens eine Familie bleibt angekreuzt. **Familie hinzufügen** (ein Kürzel aus 2 bis 8 Buchstaben oder Ziffern, ein Name von 1 bis 40 Zeichen; höchstens acht; ein freier **Buchstabe** wird vorgeschlagen, der die Berichte der Familie nummeriert, mit Begründung abgelehnt, wenn ihn schon eine Familie der Tabelle, M, D, X oder eine andere hinzugefügte Familie hat; eine vor den Buchstaben hinzugefügte Familie erhält einen freien Buchstaben vorgeschlagen, der erst beim Festlegen geschrieben wird) und **Serie hinzufügen** (eine Familie der Liste, ein Name; zwanzig je Familie): der in der Sprache des Bildschirms eingegebene Name wird in die vier Sprachen kopiert; Familie oder Serie entfernen Sie mit „Entfernen“. Danach drei Handgriffe in dieser Reihenfolge: „Fluggesellschaft anlegen“ öffnet einen **Assistenten auf demselben Bildschirm**: der Schritt **Identität** (der Name; der Code, nach dem Namen vorgeschlagen und änderbar, 2 bis 8 Kleinbuchstaben oder Ziffern, nie schon vergeben; die **Art**, Kommerziell oder SO-Staffel, Kommerziell vorgewählt; die Netzwerke), dann der Schritt **Flugfamilien** (die der Art, vorab angekreuzt: entfernen Sie, was Sie nicht fliegen; für die Familien wird nichts geschrieben, wenn Sie nichts anfassen), dann der Schritt **Flotte** („Flotte · 2 Luftfahrzeuge“: einen Typ in der Datenblatt-Basis suchen, das Kennzeichen tippen, „Luftfahrzeug hinzufügen“; „Entfernen“; „Später“, wenn Sie die Luftfahrzeuge lieber unter Luftfahrzeuge hinzufügen), dann die **Zusammenfassung** in Worten („Rennes Motoculture · Kommerziell · IVAO · 1 Familie · 2 Luftfahrzeuge“). „Zurück“ behält alles Eingegebene. **Vor „Fluggesellschaft anlegen“ wird nichts geschrieben**: dann die Einstellungen, die (leere) Flotte und zuletzt der Eintrag in der Liste (eine Gesellschaft steht nur vollständig in der Liste); eine vorhandene Datei wird nie überschrieben. Wird das Anlegen unterbrochen, sagt die Meldung, was erledigt ist, und „Fortsetzen“ beendet es, ohne etwas zu überschreiben. Am Ende wählt „Für diese Gesellschaft fliegen“ sie aus und öffnet Missionen. Hat der eingegebene Code schon seinen Ordner, die Gesellschaft fehlt aber in der Liste, sagt der Assistent das und bietet **„Diese Gesellschaft übernehmen“** an: sie kommt zurück in die Liste, sonst wird nichts geschrieben. Höchstens zwanzig Gesellschaften; alles, was aus data/airline/ gelesen wird, gilt als nicht vertrauenswürdiger Text. „Einer Fluggesellschaft beitreten“ öffnet einen weiteren Assistenten: Fügen Sie die Seite „Flotte“ der Webseite der Gesellschaft ein (oder „Zwischenablage lesen“), dann „Seite lesen“; der Bildschirm zeigt **was gelesen wurde** („4 Luftfahrzeuge · 3 Betreiber“), den vorgeschlagenen Namen und Code, die Art („SO-Staffel“ vorgewählt), die Netzwerke und die Adresse der Webseite (optional, https), **bevor etwas geschrieben wird**; „Beitreten“ schreibt dann die Einstellungen, die gelesene Flotte und zuletzt den Eintrag in der Liste. Der Schritt „Was gelesen wurde“ sagt auch, **wie viele Missionen des Registers schon diesen Code haben** („Register: 2 Missionen schon mit diesem Code“), und folgt dem eingegebenen Code. Eine Gesellschaft, die schon in der Liste steht, wird nicht erneut aufgenommen: ihre Flotte wird durch das Einfügen im Bildschirm der Webseite der Gesellschaft aktualisiert. Auf dem Rechner des Launchers bietet die Karte, solange Ihre Gesellschaft noch im Stammordner von data/airline/ liegt, die **Migration** an: ein optionaler Code (nach dem Namen vorgeschlagen), „Anzeigen, was geschähe“ (der Name, der Ordner data/airline/<code>/, die Dateien und ihre Größe, die dort leere Flotte), dann „Nach „<code>“ migrieren“. Nichts wird gelöscht oder überschrieben: Die jetzigen Dateien bleiben als Kopie liegen. Im Blatt: Ohne Art sind alle Familien vorab angekreuzt und das Blatt bittet, die Art zu wählen; eine kommerzielle Gesellschaft hat die Familie Kommerziell (Fracht, Passagiere, Leerflug, VIP, Training, Transit, Testflüge), eine Staffel die sechzehn militärischen Familien. „Persönlich“ (alle Familien) hat nichts einzustellen.

<!-- fr: 8d65a88bd77f -->

<!-- chapter: references -->
# Referenztexte

## Die zitierten Texte

<a id="references-intro"></a>Die Texte, aus denen die Suite eine Regel ableitet, mit der zitierten Fassung: Prüfen Sie selbst, ob sie noch die neueste ist. Die Suite liest sie nicht; der Link öffnet den Text in einem neuen Tab.

<a id="references-air"></a>**Luftverkehrsregeln.**

- **SERA**, Durchführungsverordnung (EU) Nr. 923/2012, Art. SERA.3225 c). Der Artikel verlangt, alle Kurven beim Anflug zur Landung und nach dem Start nach links zu fliegen, sofern die Flugverkehrskontrolle nichts anderes anweist oder angibt. Was die Suite daraus ableitet: die Linksplatzrunde als Voreinstellung, wenn für eine Piste nichts veröffentlicht ist. Konsolidierte Fassung vom 15.02.2024. [Offizieller konsolidierter Text auf EUR-Lex (Deutsch)](https://eur-lex.europa.eu/legal-content/DE/TXT/HTML/?uri=CELEX:02012R0923-20240215)

<a id="references-fire"></a>**Waldbrände und Wasseraufnahme.** Adressen erfasst am 15.12.2026; sie können sich ändern.

- Ordre national d’opérations feux de forêt et d’espaces naturels (ONO FDF) 2024, Innenministerium (auf Französisch): Wasseraufnahmegebiete, Brandbekämpfungseinsätze. [ONO FDF 2024 (PDF, auf Französisch, Kopie auf enasis.fr)](https://enasis.fr/pluginfile.php/106177/mod_resource/content/6/ONO%20FDF%202024.pdf).
- Préfecture maritime de la Méditerranée, Verfügung Nr. 059/2021 vom 01.04.2021 (auf Französisch): Wasseraufnahmeachsen. [Verfügung (PDF, auf Französisch)](https://www.premar-mediterranee.gouv.fr/uploads/mediterranee/arretes/4e33402666a06f854853da46481bbe5e.pdf).
- Préfecture maritime de l’Atlantique, Verfügung Nr. 2024/031 vom 15.03.2024 (auf Französisch): Wasseraufnahme im Atlantik, geltender Text. [Verfügung (PDF, auf Französisch)](https://www.premar-atlantique.gouv.fr/uploads/atlantique/arretes/a0a173662bf5cf5a136d6b02ffd7f72b.pdf).
- Préfecture maritime de l’Atlantique, Verfügung Nr. 2023/092 vom 14.06.2023 (auf Französisch) — aufgehoben durch die Verfügung 2024/031. Die Suite entnimmt ihr die Wasseraufnahmeachsen des Atlantiks. [Verfügung (PDF, auf Französisch)](https://www.premar-atlantique.gouv.fr/uploads/atlantique/arretes/16de290b4cdbe5cab8fb7067e60d78e8.pdf).

<!-- fr: 4fae08d6bb25 -->
