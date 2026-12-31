# Freeda 1.4 · Entwicklungsstand

Maßgeblich ist der [gemeinsame Gestaltungs- und Bedienstandard 0.10](docs/Gestaltungs-und-Bedienstandard_0.10.md). Fassung 0.10 ergänzt gemeinsame Feldmaße, Checkboxen mit 2 px Radius, den neutralen Tooltip-Rahmen sowie Prüfungen für Abbruch, Menüs und Skalierungswechsel. Die Norm beschreibt das Ziel. Die folgenden lokalen Angaben dokumentieren den jeweiligen Umsetzungsstand. Die Kopfregel ordnet den Untertitel im breiten Kopf rechts neben dem Namen an, in schmalen Seitenleisten darunter. Die Regeln für Farben und Mausrad aus Fassung 0.8 gelten weiter. Vorhandene Scrollleistenpfeile sind hellgold, gesperrte Pfeile und Griffe bleiben grau. Schieberegler und Trennlinien bleiben unverändert. Die Version steht im Hauptfenster nur in der Systemtitelleiste im Format „Programmname – Version“.

## Geltungsbereich und Nachweise

- Die [lokale Normfassung 0.10](docs/Gestaltungs-und-Bedienstandard_0.10.md) entspricht dem [festen Stand in StereoFine](https://github.com/muelli1975/StereoFine/blob/8e0d1252da6f81817bb52036827ceb2e16095954/docs/Gestaltungs-und-Bedienstandard_0.10.md). Die Git-Dateikennung lautet `90a03f633439ec91d6ef7999cd6343ceb539255e`. Der Abgleich funktioniert ohne Netzwerk.
- Die Konstante `STANDARD` in [`ui_standard.py`](freeda/ui_standard.py) nennt die Fassung des gemeinsamen Tk-Bausteins. Für Kopfzeilen und das Anwendungsfenster ist der jeweilige Aufrufer zuständig.
- Der lokale CustomTkinter-Adapter in [`freeda/ui_ctk.py`](freeda/ui_ctk.py) setzt die Interaktion für zusammengesetzte Felder um. Die lokale Prüfsumme in `tests/test_ui_standard.py` erfasst seine programmspezifische Fassung.
- Die Windows-Messung 0.5 prüft in der Messfassung zusätzliche interne Zustände. Die reguläre Fassung wird von außen auf Fensterstart, Bedienung und Schließen geprüft. Maßgeblich sind die tatsächlich ausgeführten Fälle mit Archivprüfsumme. Eine bestandene Quellprüfung lässt noch keine Aussage über den Paketstart zu.
- `python tests/test_ui_actions.py` prüft Normkopie, Baustein, Pflichtaktionen und Gegenproben. Bei einer neuen Fassung Referenz, lokale Kopie und Prüfwerte gemeinsam aktualisieren. Vor dem Austausch die unten aufgeführten Besonderheiten am Programm nachprüfen.

## Besonderheiten und Prüffälle

Die breitere Seitenleiste dient den Rahmen- und Beschriftungsoptionen. Beim Scrollen bleiben die beiden Begrenzungslinien sichtbar. Ausschnitt und Bildrand beibehalten.

## Zuständigkeiten bei der Bedienung

Die Maße sind logische Pixel. `gui.py` steuert die Aktion und ihre Verfügbarkeit. `ui_ctk.py` zeichnet Fläche, Beschriftung und Rand aus der jeweiligen Rolle in `ui_standard.py`. Die Tastaturbindung `Standard04Keys` liegt vor der Tk-Klassenbindung. Eingabe, Eingabe am Nummernblock und Leertaste dürfen bei gedrückter Taste nur einmal auslösen.

| Element | Aktion und Maße | Sperren und Ausnahmen |
| --- | --- | --- |
| Bild exportieren | `start_batch`, Rolle Start, Standardhöhe 28 | Ohne Quelle, bei ausstehendem Logo oder aktivem Auftrag gesperrt |
| Abbrechen | `cancel_job`, Rolle Gefahr, Standardhöhe 28 | Nur während des Auftrags aktiv |
| Schriftwahl | Neutrale Schaltflächen mit der jeweils ausgewählten Schrift | Die Schriftvorschau bleibt lokal. Beim Wechsel zwischen Web und Druck darf Tab keine verborgenen Einträge erreichen |
| F1 und Bedienhilfe | Neutrale Taste, 112 × 28 | Beschriftung und Kante in beiden Sprachen bei allen drei Skalierungen prüfen. Escape schließt die Hilfe |

`scripts/check_family_ui.py` prüft die gezeichneten Zustände im lokalen Programm. Beim Tabwechsel muss die Seitenleiste das Ziel in den sichtbaren Bereich holen. Tab und Umschalt+Tab überspringen verborgene und gesperrte Ziele.

## Prüfung der Dialoge und Pakete

Vor dem Einblenden müssen Dialogtasten dieselben Maße anfordern wie im sichtbaren Fenster. Die Tasten der Hauptanwendung verwenden die gemeinsame Tastatursteuerung. Eigenständig geöffnete Dialoge behalten die lokale Steuerung. Die ausgewählte Ansicht beim Zuschneiden behält ihre eigene Textfarbe.

Mit `[startup-test] LAUFNUMMER SHA256` lassen sich die ersten sichtbaren Bilder und die sofortige Tab-Reaktion getrennt mit wechselnder Skalierungsreihenfolge am selben regulären ZIP-Archiv prüfen.

Die drei nativen Archiv- und Startdateiprüfsummen lassen sich mit `[identity-test] LAUFNUMMER` anhand der Inventare aus demselben nativen Paketlauf belegen. Alle drei Paketaufträge müssen erfolgreich sein.

Beim erneuten Öffnen eines Dialogs darf eine weitere Taste den bereits eingerichteten Stil im selben Tk-Thema nicht neu konfigurieren. Die Maße, die Schriften und die sichtbaren Zustände müssen sich mit denen der ersten Taste decken.

## Wartung

Die lokalen Module [ui_standard.py](freeda/ui_standard.py), [ui_ctk.py](freeda/ui_ctk.py), [ui_sidebar.py](freeda/ui_sidebar.py) ermöglichen den Offline-Betrieb. [Die gemeinsamen Tests](tests/test_ui_standard.py) prüfen den festgelegten Quellstand und die Interaktion mit Tk. Für die grafischen Tests wird eine aktive Anzeige benötigt.

Änderungen an den gemeinsamen Regeln zuerst in der zentralen Referenz dokumentieren. Bei einer Übernahme die Module mit dem gemeinsamen Stand vergleichen, Prüfsummen abgleichen und die Bedienung am jeweiligen Programm prüfen.

## Abnahme vor einer Veröffentlichung

Abschnitt 9 der Referenz gilt auch für diese Fassung. Am fertigen Paket den ersten sichtbaren Fensteraufbau und wiederholt geöffnete Dialoge prüfen. Auf Deutsch und Englisch die längste mitgelieferte Auswahl geöffnet und geschlossen messen. Mit Full HD bei 100 %, 125 % und 150 % beginnen. Maus, Tab in beiden Richtungen, Eingabetasten, laufende Aufträge und Abbruch prüfen. Die automatisierten Quelltests decken nur einen Teil dieser Abnahme ab.
