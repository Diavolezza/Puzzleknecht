# Architektur von Puzzleknecht

[English](arc42.md)

Kurzfassung nach der [arc42-Vorlage](https://docs.arc42.org/home/). Die Nummern entsprechen den Abschnitten der Vorlage. Das Verfahren in Einzelschritten und die Bedienung von `pk-eval` stehen in der [README](../README.de.md), die Messungen in [`energy.md`](energy.md).

## 1 Ziele

Puzzleknecht zeigt, wo ein einzelnes Puzzleteil hingehört. Man fotografiert einmal das fertige Motiv (Schachtel oder Poster) und danach das Teil. Die App zeigt bis zu drei Stellen mit Wahrscheinlichkeit und die nötige Drehung.

| Rang | Qualitätsziel | Bedeutung |
|---|---|---|
| 1 | Treffsicherheit | Die richtige Stelle ist unter den drei Vorschlägen. Unsichere Ergebnisse sind als unsicher gekennzeichnet. |
| 2 | Einfache Bedienung | Zwei Fotos genügen. Niemand muss etwas eichen oder die Lage des Motivs bestätigen. |
| 3 | Datenschutz | Die Fotos bleiben auf dem iPhone, bis der Benutzer selbst einen Bericht verschickt. |
| 4 | Kurze Wartezeit und wenig Energie | Die Suche dauert wenige Sekunden. Zusätzliche Rechenschritte laufen nur bei unsicheren Teilen. |

Benutzt wird die App von Menschen, die puzzeln. Das Repository ist außerdem ein Beispiel für die Green-IT-Vorlesung an der HFT Stuttgart.

## 2 Randbedingungen

- iPhone mit iOS 17 oder neuer, SwiftUI und SwiftData
- OpenCV als einzige fremde Bibliothek, eingebunden über [opencv-spm](https://github.com/yeatse/opencv-spm) ohne das Modul für neuronale Netze
- Verteilung über den App Store, Testversionen über TestFlight
- Oberfläche auf Deutsch und Englisch, je nach Systemsprache
- Eine Person entwickelt und betreut die App. Es gibt keinen Server, der betrieben werden müsste.
- Die Rechte an Puzzlemotiven liegen bei Verlagen und Illustratoren. Testfotos liegen deshalb nicht im Repository. Das mitgelieferte Beispiel ist ein gemeinfreies Gemälde.

## 3 Kontext

```mermaid
flowchart LR
    user([Benutzer])
    pk[["Puzzleknecht"]]
    camera[Kamera und<br/>Bewegungssensor]
    photos[Fotomediathek]
    mail[Mail oder<br/>Teilen-Menü]
    dev([Entwickler])
    store[App Store<br/>und TestFlight]

    user -- "fotografiert, markiert gelegte Teile" --> pk
    pk -- "Vorschläge, Drehung" --> user
    camera -- "Foto, Neigung" --> pk
    photos -- "ausgewähltes Foto" --> pk
    pk -- "Diagnose, Statistik<br/>(vom Benutzer gesendet)" --> mail
    mail --> dev
    dev -- "Versionen" --> store
    store -- "Installation, Updates" --> pk
```

Die App stellt selbst keine Netzverbindung her. Die Links in den Einstellungen (Bewertung, weitere Apps) werden vom System geöffnet. Berichte gehen über die Mail-App oder das Teilen-Menü von iOS.

## 4 Lösungsstrategie

- **Klassische Bildverarbeitung für die Suche.** Das Teil wird mit OpenCV über das ganze Motiv geschoben und verglichen. Dazu kommen markante Bildpunkte (SIFT). Nur zum Freistellen des Teils wird ein gelerntes Verfahren benutzt, das iOS mitbringt (Vision).
- **Erst suchen, dann dem Raster zuordnen.** Motivfoto und Puzzle decken sich nie genau. Die Suche liefert deshalb eine Lage im Bild. Die Zelle ergibt sich erst nach Abzug des Versatzes, den die App aus ihren sicheren Treffern berechnet.
- **Zusatzaufwand nur bei Bedarf.** Liegt der beste Vorschlag unter 50 %, folgt ein Vergleich in vergrößerten Ausschnitten.
- **Verfahren getrennt von der Oberfläche.** Das Paket `PuzzleknechtCore` enthält kein SwiftUI. Es läuft in den Tests und im Kommandozeilenprogramm `pk-eval`, mit dem sich jede Änderung an echten Fotos messen lässt.

## 5 Bausteine

```mermaid
flowchart TB
    subgraph app["App (Puzzleknecht/)"]
        views["Ansichten<br/>PuzzleListView, NewPuzzleView,<br/>PuzzleDetailView, ResultView"]
        camera["CameraScreen"]
        engine["MatchingEngine"]
        puzzle["Puzzle<br/>(SwiftData)"]
        report["DiagnosisExport,<br/>UsageLog"]
    end
    subgraph core["PuzzleknechtCore"]
        rect["PosterRectification,<br/>PosterOutline"]
        segment["PieceSegmentation,<br/>PreparedPiece"]
        matcher["Matcher,<br/>PreparedPoster"]
        free["FreeSearchIndex"]
        keys["PosterKeypoints"]
        grid["PuzzleGrid,<br/>GridCalibration"]
    end
    cli["pk-eval"]
    vision["Vision (iOS)"]
    opencv["OpenCV"]

    views --> camera
    views --> engine
    views --> puzzle
    views --> report
    camera --> vision
    engine --> rect
    engine --> segment
    engine --> matcher
    puzzle --> grid
    cli --> rect
    cli --> segment
    cli --> matcher
    matcher --> free
    matcher --> keys
    matcher --> grid
    rect --> vision
    segment --> vision
    free --> opencv
    keys --> opencv
```

| Baustein | Aufgabe |
|---|---|
| Ansichten | Liste der Puzzles, neues Puzzle, Ergebnis, Einstellungen |
| `CameraScreen` | Kamera mit Wasserwaage. Etwa zweimal pro Sekunde wird geprüft, ob das Teil groß genug und ganz im Bild ist. |
| `MatchingEngine` | Führt Entzerren und Suche außerhalb des Main Threads aus und hält das vorbereitete Motiv des zuletzt benutzten Puzzles im Speicher |
| `Puzzle` | Motiv, Raster, gelegte Teile und beobachtete Lagen eines Puzzles |
| `DiagnosisExport`, `UsageLog` | Diagnosebericht als ZIP-Datei, Zählung der passenden Vorschläge auf dem Gerät |
| `PosterRectification`, `PosterOutline` | Finden das Motiv und seine Rahmenlinie im Foto und entzerren es |
| `PieceSegmentation`, `PreparedPiece` | Stellen das Teil frei, richten es aus und erkennen gerade Außenkanten |
| `PreparedPoster`, `Matcher` | Bereiten das Motiv vor, führen die Suchschritte aus und bilden daraus bis zu drei Vorschläge |
| `FreeSearchIndex` | Sucht das Teil im ganzen Motiv, Randteile zusätzlich im passenden Randstreifen |
| `PosterKeypoints` | Vergleicht markante Bildpunkte, im ganzen Motiv und in vergrößerten Ausschnitten |
| `PuzzleGrid`, `GridCalibration` | Schlagen Raster zur Teilezahl vor, berechnen den Versatz und ordnen eine Lage einer Zelle zu |
| `pk-eval` | Misst Trefferquote und Zeit je Schritt an einem Ordner mit Testfotos |

## 6 Abläufe

### Neues Puzzle

1. Das Motiv wird fotografiert oder aus der Fotomediathek gewählt.
2. `PosterRectification` sucht den Umriss vor dem Tisch und darin die Rahmenlinie. Wird nichts gefunden, folgt die Rechteckerkennung von Vision. Ohne Ergebnis bleibt das Foto unverändert.
3. Stimmt der Ausschnitt nicht, lassen sich die Ecken von Hand setzen.
4. Aus Teilezahl und Seitenverhältnis schlägt `PuzzleGrid` passende Raster vor, die sich ändern lassen.

### Suche nach einem Teil

```mermaid
sequenceDiagram
    actor U as Benutzer
    participant V as PuzzleDetailView
    participant E as MatchingEngine
    participant S as PieceSegmentation
    participant M as Matcher
    participant P as Puzzle

    U->>V: Teil fotografieren
    V->>E: locate(Foto, Motiv, gelegte Teile, Versatz)
    opt Motiv noch nicht vorbereitet
        E->>E: PreparedPoster erzeugen
    end
    E->>S: Teil freistellen
    S-->>E: Bild und Maske
    E->>M: locate(Teil, Motiv)
    M->>M: freie Suche im ganzen Motiv
    opt Teil mit gerader Kante
        M->>M: Suche im Randstreifen
    end
    M->>M: markante Bildpunkte vergleichen
    opt bester Vorschlag unter 50 %
        M->>M: 30 Ausschnitte vergrößert vergleichen
    end
    M-->>E: bis zu drei Vorschläge
    E-->>V: Ergebnis
    V->>P: sichere Lage für den Versatz merken
    V-->>U: grober Bereich, auf Tippen die genaue Stelle
    U->>P: „Passt“: Zelle gilt als gelegt
```

Während der Suche steht der laufende Schritt im Klartext auf dem Bildschirm. Wird kein Teil erkannt, erscheint ein Hinweis zum Fotografieren.

### Diagnose

1. Der Benutzer tippt im Ergebnis auf „Diagnose an den Entwickler senden“ und gibt die richtige Stelle an, falls er sie kennt.
2. `DiagnosisExport` packt Motiv, Teilfoto und Vorschläge in eine ZIP-Datei. Die richtige Stelle steht im Dateinamen.
3. Der Benutzer verschickt die Datei selbst. Entpackt ist sie ohne Umbau ein Testfall für `pk-eval`.

## 7 Verteilung

Die App läuft vollständig auf dem iPhone. Ihre Daten liegen im Container der App:

| Ort | Inhalt |
|---|---|
| SwiftData-Datenbank | Puzzles mit Raster, gelegten Teilen und beobachteten Lagen. Das Motiv ist als JPEG extern gespeichert. |
| `usage-log.json` in Application Support | Ausgang der letzten 5.000 Suchen, ohne Fotos und Namen |
| Einstellungen (`UserDefaults`) | Art der Hinweise, Einführung schon gezeigt |
| Temporärer Ordner | Diagnose und Statistik zum Verschicken |

`tools/appstore/release.sh` archiviert die App auf dem Mac und lädt sie zu App Store Connect hoch. `tools/appstore/appstore.py` pflegt den Eintrag im App Store ([Ablauf](appstore/release.md)). TestFlight und App Store bekommen denselben Build. Ob eine Testversion läuft, erkennt die App am Kaufbeleg. Nur dann lässt sich die Statistik senden.

## 8 Übergreifende Konzepte

- **Versatz:** Jedes Teil liegt im Puzzle in der Mitte einer Zelle. Der Abstand der gefundenen Lage von der Zellmitte ist deshalb der Versatz zwischen Motivfoto und Puzzle. `GridCalibration` mittelt ihn über Treffer ab 50 %, vom Benutzer bestätigte Teile zählen doppelt. Ab zwei Beobachtungen gilt er als bekannt. Vorher kann die App die Nachbarzelle als weiteren Vorschlag anbieten.
- **Umgang mit Unsicherheit:** Unter 50 % ist ein Ergebnis als unsicher gekennzeichnet. Sind mehrere Zellen plausibel, wird der Bereich eingefärbt. Bei mehr als 30 plausiblen Zellen steht stattdessen im Text, dass das Teil kaum Zeichnung hat.
- **Gegenprobe:** Ein Treffer über markante Bildpunkte zählt nur, wenn er zur freien Suche passt. Sich wiederholende Muster wie dunkles Laub führen sonst zu falschen Treffern.
- **Speicherbedarf:** Bildpunkte werden in Kacheln von 1.200 Pixeln berechnet. Es ist immer nur ein Motiv vorbereitet, das alte wird vor dem neuen freigegeben.
- **Nebenläufigkeit:** `MatchingEngine` ist ein Swift-Actor. Suchen laufen nacheinander und außerhalb des Main Threads.
- **Zweisprachigkeit:** Die Texte stehen in `Localizable.xcstrings`, die Sprache richtet sich nach dem System.
- **Tests:** 27 Unit-Tests prüfen das Paket mit künstlichen Bildern. Die Trefferquote wird mit `pk-eval` an echten Fotos gemessen, die nur auf dem Mac des Entwicklers liegen.

## 9 Entscheidungen

| Entscheidung | Grund | Folge |
|---|---|---|
| Alles auf dem Gerät | Es werden keine Fotos übertragen. Für die App läuft kein Rechenzentrum. | Rechenzeit und Speicher des iPhones begrenzen das Verfahren. |
| OpenCV statt eines eigenen neuronalen Netzes | DINOv2 fand im Machbarkeitstest 2 von 24 Teilen. DISK mit LightGlue ergab keinen zusätzlichen Treffer auf Platz 1. | Kein Modell in der App. Bei Wasser und Himmel half auch kein gelerntes Verfahren. |
| Freie Suche statt eines Fensters um jede Zellmitte | Poster und Puzzle waren im Test bis zu 0,47 Zellen gegeneinander versetzt. Mit dem Fenster waren 3 von 14 Teilen richtig, mit freier Suche und Versatz 10 von 14. | Der Versatz muss bestimmt werden. |
| Versatz aus den eigenen Treffern | Die Benutzer sollen nichts zählen oder bestätigen müssen. | Bei den ersten Teilen ist die Nachbarzelle noch möglich. |
| Vergleich in Ausschnitten statt einer gründlicheren Suche | Die gründliche Suche dauerte 26 s je Teil und änderte im Testsatz kein Ergebnis. | Etwa 1 s zusätzlich bei unsicheren Teilen. Die gründliche Suche gibt es nur noch in `pk-eval`. |
| Raster vorschlagen und wählen lassen | Aus der Teilezahl folgt das Raster nicht eindeutig. | Ein Schritt mehr beim Anlegen eines Puzzles |
| Hinweise in zwei Stufen | Die App soll nicht gleich die ganze Lösung zeigen. | Ein zusätzliches Tippen, in den Einstellungen abschaltbar |
| Gelegte Zellen nur bei klarem Treffer vorschlagen | Gelegte Teile scheiden aus. Ein falsch eingetragenes Feld soll trotzdem auffallen. | Ab 8 passenden Bildpunkten erscheint die Zelle mit einem Hinweis. |
| Diagnose und Statistik nur von Hand senden | Datenschutz | Rückmeldungen gibt es nur, wenn jemand sie schickt. |

## 10 Qualitätsanforderungen

Gemessen wurde mit `pk-eval` auf einem Mac (Apple M3) an 19 Fotos eines Puzzles mit 1.000 Teilen.

| Ziel | Szenario | Messwert |
|---|---|---|
| Treffsicherheit | Ein Teil wird bei gutem Motivfoto gesucht. | Erster Vorschlag richtig bei 16 von 19, einer der drei Vorschläge bei 18 von 19 |
| Kurze Wartezeit | Ein Teil wird gesucht, das Motiv ist schon vorbereitet. | 4,0 s im Mittel, vorher 12,0 s |
| Kurze Wartezeit | Ein Puzzle wird geöffnet und das Motiv vorbereitet. | Etwa 1,2 s |
| Wenig Speicher | Ein Motiv mit 3.600 Pixeln Breite wird vorbereitet. | Etwa 200 MB, ohne Kacheln etwa 2 GB |
| Datenschutz | Ein Teil wird im Flugmodus gesucht. | Kein Unterschied, die App braucht kein Netz (aus dem Code abgeleitet) |

Zeit und Energiebedarf auf dem iPhone sind noch nicht gemessen.

## 11 Risiken und technische Schulden

| Risiko oder Schuld | Umgang damit |
|---|---|
| Der Testsatz besteht aus 19 Fotos eines einzigen Puzzles. Bei anderen Motiven kann die Trefferquote abweichen. | Diagnoseberichte liefern neue Testfälle. Ein zweites Motiv ist geplant. |
| Gleichförmige Teile (Wasser, Himmel) lassen sich über das Bild kaum finden. | Die App zeigt die Unsicherheit an. Der Vergleich der Form mit gelegten Nachbarn ist eine offene Idee. |
| Ein schräges oder schlecht beleuchtetes Motivfoto verschlechtert alle Ergebnisse. | Fototipps, Ecken von Hand, Motiv später neu fotografieren |
| Die angezeigten Wahrscheinlichkeiten sind nicht geeicht. | Die Statistik der Testversionen vergleicht sie mit den bestätigten Treffern. |
| Beim Vorbereiten eines Motivs werden noch zwei Bildstufen der früheren Fenstersuche berechnet. Benutzt werden sie nur in `Matcher.diagnose`, das nirgends aufgerufen wird. | Offen. Ausbauen spart Rechenzeit und Speicher. |
| Das vorbereitete Motiv wird nicht gespeichert und nach jedem Start neu berechnet. | Offen, in `energy.md` vorgemerkt |
| OpenCV kommt als fertig übersetztes Paket von einem fremden Projekt. | Die Version ist fest eingetragen. OpenCV wird nur in `FreeSearch.swift` und `Keypoints.swift` benutzt. |
| Die Oberfläche hat keine automatischen Tests. | Das Paket hat Tests, die Oberfläche wird mit dem Beispielpuzzle von Hand geprüft. |
| Eine Person betreut die App. | Diese Beschreibung und offener Quelltext |

## 12 Glossar

| Begriff | Bedeutung |
|---|---|
| Motiv | Das fertige Bild des Puzzles, fotografiert von Schachtel oder Poster |
| Entzerren | Ein schräg fotografiertes Motiv in ein gerades Rechteck umrechnen |
| Raster | Anzahl der Spalten und Reihen eines Puzzles |
| Zelle | Platz eines Teils im Raster, angegeben als Reihe und Spalte |
| Körper | Das Teil ohne seine Nasen, daraus ergibt sich der Maßstab |
| Lage | Gefundene Position eines Teils im Motiv, vor der Zuordnung zu einer Zelle |
| Versatz | Verschiebung zwischen Motivfoto und Puzzle, gemessen in Zellen |
| Freie Suche | Vergleich des Teils mit jeder Stelle des Motivs, ohne Rücksicht auf das Raster |
| SIFT | Verfahren, das markante Bildpunkte findet und trotz Drehung wiedererkennt |
| Plausibler Bereich | Zellen, die bei einem unsicheren Teil ebenfalls infrage kommen |
