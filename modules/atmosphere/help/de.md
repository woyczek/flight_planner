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
