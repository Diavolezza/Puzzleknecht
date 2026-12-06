# Lückensuche (Machbarkeitstest)

Frage: Zu einer Lücke im gelegten Puzzle das passende Teil unter vielen losen Teilen finden – über das Bild, über die Form oder über beides.

- `rect.py` – entzerrt das Motivfoto (`prototyp/testdaten/ulm-poster/poster-holz.jpg`, nicht im Repo) auf das Bild innerhalb der Rahmenlinie → `poster-holz-rect.jpg`.
- `synth.py` – künstlicher Tisch: schneidet Teile mit Nasen aus dem Motiv (36 × 28), verdreht sie beliebig, ändert Helligkeit und Farbe, macht sie unscharf und verrauscht. `FORM=gleich` macht die Nasen fast gleichförmig (ungünstiger Fall).
- `evalgap.py N` – je N Lücken aus glatten (Himmel) und strukturierten Gegenden, jeweils unter 40 Kandidaten (zufällig oder farbähnlich, wie nach Farbe vorsortiert): Rang des richtigen Teils nach Bild (maskierte Kreuzkorrelation in allen Drehungen), nach Form (Umriss der Lücke gegen Umriss des Teils) und nach beidem bei gleicher Drehung.

Aufruf im Ordner mit `poster-holz-rect.jpg`: `python3 evalgap.py 15` bzw. `FORM=gleich python3 evalgap.py 15`.
