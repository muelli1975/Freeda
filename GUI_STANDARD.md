# Freeda 1.4 · Entwicklungsstand

Maßgeblich ist der [gemeinsame Gestaltungs- und Bedienstandard 0.9](https://github.com/muelli1975/StereoFine/blob/d49262489005ed775356e7cefd5d60aee067b251/docs/Gestaltungs-und-Bedienstandard_0.9.md). Fassung 0.9 ordnet den Untertitel im breiten Kopf rechts neben dem Namen an, in schmalen Seitenleisten darunter. Die Regeln für Farben und Mausrad aus Fassung 0.8 gelten weiter. Vorhandene Scrollleistenpfeile sind hellgold, gesperrte Pfeile und Griffe bleiben grau. Schieberegler und Trennlinien bleiben unverändert. Die Version steht im Hauptfenster nur in der Systemtitelleiste im Format „Programmname – Version“.

## Besonderheiten und Prüffälle

Die breitere Seitenleiste dient den Rahmen- und Beschriftungsoptionen. Beim Scrollen bleiben die beiden Begrenzungslinien sichtbar. Ausschnitt und Bildrand beibehalten.

## Wartung

Die lokalen Module [ui_standard.py](freeda/ui_standard.py), [ui_ctk.py](freeda/ui_ctk.py), [ui_sidebar.py](freeda/ui_sidebar.py) ermöglichen den Offline-Betrieb. [Die gemeinsamen Tests](tests/test_ui_standard.py) prüfen den festgelegten Quellstand und die Interaktion mit Tk. Für die grafischen Tests wird eine aktive Anzeige benötigt.

Änderungen an den gemeinsamen Regeln zuerst in der zentralen Referenz dokumentieren. Bei einer Übernahme die Module mit dem gemeinsamen Stand vergleichen, Prüfsummen abgleichen und die Bedienung am jeweiligen Programm prüfen.

## Abnahme vor einer Veröffentlichung

Abschnitt 9 der Referenz gilt auch für diese Fassung. Am fertigen Paket den ersten sichtbaren Fensteraufbau und wiederholt geöffnete Dialoge prüfen. Auf Deutsch und Englisch die längste mitgelieferte Auswahl geöffnet und geschlossen messen. Mit Full HD bei 100 %, 125 % und 150 % beginnen. Maus, Tab in beiden Richtungen, Eingabetasten, laufende Aufträge und Abbruch prüfen. Die automatisierten Quelltests decken nur einen Teil dieser Abnahme ab.
