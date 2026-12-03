# GeldKlar — tägliche TikTok-Videoproduktion

Dieses Repository erzeugt zweimal täglich ein eigenständiges deutsches Kurzvideo zur allgemeinen Finanzbildung. Die Produktion läuft mit kostenlosen Open-Source-Werkzeugen in GitHub Actions (Pillow, eSpeak NG und FFmpeg).

## Ablauf
- Automatische Läufe täglich um 07:00 und 16:00 UTC (im Winter 08:00 und 17:00 Uhr deutscher Zeit).
- Je Lauf wird ein 18-Sekunden-Video im Hochformat 720×1280 gerendert.
- Das MP4 und Metadaten werden als GitHub Actions-Artefakt für 7 Tage bereitgestellt.
- Manueller Start: GitHub → Actions → „GeldKlar daily video production“ → Run workflow.

## Wichtige Grenze
Diese erste Stufe produziert und prüft Videos, veröffentlicht sie aber **noch nicht automatisch** auf TikTok. Buffer benötigt eine gültige Verbindung und eine erreichbare Videodatei-URL. Es werden keine Passwörter oder API-Schlüssel im Repository gespeichert. Eine Veröffentlichung wird erst aktiviert, wenn der offizielle Buffer-Uploadweg mit deinen Kontoeinstellungen getestet wurde.

## Inhalt / Sicherheit
Die Inhalte sind allgemeine Finanzbildung, keine persönliche Finanz- oder Anlageberatung. Vor einer öffentlichen Veröffentlichung muss das MP4 visuell und akustisch geprüft werden. Keine Renditeversprechen, keine individuellen Anlageempfehlungen.

## Secrets
Der Video-Generator benötigt keine API-Schlüssel. Zugangsdaten für eine spätere Buffer-Integration dürfen ausschließlich als GitHub Actions Secrets hinterlegt werden.
