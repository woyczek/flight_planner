# Meine Flüge

Alle Ihre vergangenen Flüge an einem Ort, eine Zeile pro Flug, vom neuesten zum ältesten: Ihre Berichte, das Flugbuch
der Website der Fluggesellschaft und Ihre IVAO- oder VATSIM-Verbindungen, ohne Doppelungen.

## So geht’s

<a id="flightlog-totals"></a>**Die Summen.** Oben drei Felder: die Anzahl der Flüge, die Blockstunden und die Flüge, die noch keinen Bericht haben,
für den gewählten Zeitraum. Direkt darunter fasst „Aktivität“ denselben Zeitraum zusammen: zugeklappt das meistgeflogene Luftfahrzeug, Ihre Übungen und ihre Aufsetzer, dieser und der letzte Monat; aufgeklappt die Stunden nach Monat (ein Satz, dann höchstens zwölf Balken, der laufende Monat schraffiert), dann Ihre Flüge nach Monat, nach Luftfahrzeug und nach Muster (jeweils Stunden und Aufsetzer). Tippen Sie auf eine dieser Zeilen, um die Liste der Flüge einzuschränken. Die Aufsetzer stammen aus den Landedateien des Rechners oder aus der unter „Mehr“ gewählten; die Landung, die eine Übung beendet, zählt nie als Aufsetzer. Jede Übung führt zur Nachbesprechung ihres Flugs (›). Ohne Landedatei weder Aufsetzer noch Übungen; eine unlesbare Datei oder Flüge ohne UTC-Zeit werden in einer Zeile genannt.

<a id="flightlog-fleet"></a>**Der Zustand der Luftfahrzeuge.** Unter « Aktivität » eingeklappt: für jedes Luftfahrzeug der Flotte Ihrer Gesellschaft der Flugplatz, auf dem es steht (der seines letzten Berichts, oder der der Website, wenn die Website es später anderswo zeigt, markiert « (Website) »), der in diesem Bericht notierte Kraftstoff an Bord, seine Flugstunden und die Zeit bis zur nächsten Wartung, wenn das Datenblatt des Typs die Schwelle angibt. « Keine Wartung erfasst »: die Schwelle ist überschritten, aber keine Wartung ist notiert, ab der gezählt werden kann. Aufgeklappt zeigt er die Karte der Flugplätze; was nicht bekannt ist, wird gesagt (« Kraftstoff unbekannt », « kein Flug erfasst »); tippen Sie auf eine Marke, um ihre Luftfahrzeuge hervorzuheben; die Zeilen sind nach Flugplatz geordnet. Der Kartenhintergrund kommt aus dem Internet (OpenFreeMap), nur angefragt, wenn die Karte zu sehen ist; ohne Verbindung ein einfarbiger Hintergrund mit den Umrissen der Länder.

<a id="flightlog-tracks"></a>**Die Strecken Ihrer gemessenen Flüge.** Die Karte zum Zustand der Luftfahrzeuge (am Telefon die Zeile „Karte“ aufklappen) zeigt die Strecken, die der Fuel Phase Monitor in X-Plane aufgezeichnet hat: je höher, desto dunkler oder kräftiger. Wählen Sie darüber ein Luftfahrzeug und einen Zeitraum (30 Tage, 7 Tage, dieses Jahr, alles). Für ein Gebiet verschieben oder zoomen Sie den Kartenhintergrund aus dem Internet: Die Liste behält nur die sichtbaren Flüge. Klappen Sie die Liste auf und tippen Sie auf einen Flug oder auf seine Strecke in der Karte: Er tritt hervor und sein Profil erscheint, die Höhe entlang der Strecke; erneut tippen schließt es. Ein Luftfahrzeug außerhalb der Flotte ist mit „(nicht in der Flotte)“ bezeichnet.

<a id="flightlog-tracks-tilted"></a>**Die schräge Ansicht.** Die Schaltfläche „3D“ auf der Karte zeigt die Strecken schräg: Ein Vorhang reicht vom Boden bis zur Flughöhe, und die Seite sagt, wie stark die Höhen überhöht sind. Die mit „N“ bezeichnete Nadel zeigt nach Norden. Die Ansicht bleibt fest und wird auch ohne den Kartenhintergrund aus dem Internet gezeichnet; „2D“ bringt die Karte zurück.

<a id="flightlog-tracks-journals"></a>**Die Protokolle.** Der Fuel Phase Monitor ist das Skript der Suite für X-Plane (FlyWithLua), das zu jedem Flug ein Protokoll schreibt: Phasen, Kraftstoff, Position, Höhe. Diese Protokolle liegen auf dem Simulatorrechner: Mit dem Starter auf diesem Rechner liest die Seite sie im Output-Ordner von X-Plane. Anderswo sagt sie es, und „Protokolle wählen“ öffnet kopierte FuelPhaseMonitor-Dateien; die Ordner-Schaltfläche neben der Auswahl öffnet weitere. Die Strecken werden weder gespeichert noch gesendet.

<a id="flightlog-filters"></a>**Die Filter.** Wählen Sie den Zeitraum (7 Tage, 31 Tage, 1 Jahr, alle), suchen Sie nach einem Rufzeichen, einem
Muster, einem Kennzeichen, einem Flugplatz, einem Einsatz oder einer Berichtsnummer (die Suche startet mit der Eingabetaste oder beim Verlassen des Feldes), oder setzen Sie das Häkchen bei
„Ohne Bericht“, um nur die Flüge zu sehen, die auf einen warten. Ihre Auswahl bleibt auf dem Gerät: Beim nächsten
Besuch erinnert ein Chip daran („1 Jahr · LFRS ✕“) und entfernt sie mit einem Tippen. Ein „—“ statt der Blockzeit:
ein Bericht ohne Zeiten.

<a id="flightlog-list"></a>**Die Liste.** Eine Zeile pro Flug: Datum und darunter die Abflugzeit in UTC, wenn sie bekannt ist („09:30Z“; nichts bei einem Bericht ohne Zeiten oder einer Zeile des Website-Flugbuchs, deren Zeitzone nicht bekannt ist), Rufzeichen, Route und Blockzeit; wenn Sie für mehr als eine Fluggesellschaft fliegen, die Fluggesellschaft jedes Berichts. Ein orangefarbener Punkt markiert einen Flug
ohne Bericht. Auf einem Computer zeigt die Zeile auch das Luftfahrzeug und die Nummer des Berichts.

<a id="flightlog-detail"></a>**Die Einzelheiten eines Flugs.** Tippen Sie auf eine Zeile, um sie aufzuklappen: woher der Flug stammt (Bericht,
Website-Flugbuch, IVAO- oder VATSIM-Netz), seine Uhrzeit, das Luftfahrzeug, der Einsatz und die Bemerkungen. Ein Flug auf einem
Luftfahrzeug der Flotte der Fluggesellschaft nennt auch seine Kosten: die Blockstunden mal die Stundenkosten, plus der verbrauchte
Kraftstoff mal seinem Preis, berechnet wie auf dem Blatt des Luftfahrzeugs (ohne die Wartung, die zum Luftfahrzeug gehört).
„mindestens“ sagt, dass ein Teil fehlt, und warum. Für einen persönlichen Flug oder einen einer anderen Fluggesellschaft wird nichts
genannt, ebenso wenig, wenn die Fluggesellschaft weder Stundenkosten noch Kraftstoffpreis eingestellt hat.

<a id="flightlog-debrief"></a>**Die Flugnachbesprechung.** Ein Flug, dessen Bericht die Messungen des Fuel Phase Monitor behalten
hat, bietet in seinem Detail „Flugnachbesprechung“: die in den Landedateien gefundene Landung und den verbrauchten Kraftstoff. Unter dem
Kraftstoff „Phasen und Kraftstoff“: ein Feld je Flugphase (Rollen, Start, Steigflug, Reiseflug, Sinkflug, Anflug, Landung) mit ihrer
Dauer, dann die Aufstellung nach Phase, Dauer und Kraftstoff, auf dem Telefon eingeklappt. „mindestens“ kennzeichnet eine Phase, für die
ein Teil keinen bekannten Durchfluss hat; „Andere Phasen“ trägt den Kraftstoff außerhalb dieser sieben, damit die Tabelle die Summe
ergibt. Zuletzt die Höhe entlang der Strecke, wenn der Bericht die Strecke behalten hat. Ein vor den Phasen behaltener Bericht hat
diesen Teil nicht.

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

<!-- fr: 57b886c6be2d -->
