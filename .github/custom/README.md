# SystemTechnics-Anpassungen

Dieser Fork baut einen Windows-Client mit festem Server und Public Key.

| Datei | Zweck |
|---|---|
| `apply-customization.sh` | Setzt Server, Key und Datei-Metadaten vor dem Kompilieren ein. Bricht ab, wenn der Quellcode sich geändert hat. |
| `generate-workflow.py` | Erzeugt `.github/workflows/systemtechnics-windows.yml` aus dem offiziellen `flutter-build.yml`. |
| `../workflows/systemtechnics-windows.yml` | Der Build (Windows x64). Manuell starten, Ergebnis unter Releases. Nicht von Hand bearbeiten, wird erzeugt. |
| `../workflows/check-upstream-release.yml` | Prüft wöchentlich auf neue RustDesk-Releases und legt ein Issue an. |
| `res/icon*`, `res/*.png`, `flutter/windows/runner/resources/app_icon.ico` | Eigenes Icon. |

## Auf ein neues RustDesk-Release aktualisieren

```
git remote add upstream https://github.com/rustdesk/rustdesk   # einmalig
git fetch upstream --tags
git merge <tag>                                               # z. B. 1.5.6
python3 .github/custom/generate-workflow.py                   # Workflow neu erzeugen
git add -A && git commit -m "Update to <tag>" && git push origin HEAD:master
```

Danach unter Actions den "SystemTechnics Windows Build" starten.

- Konflikte sind nur bei den Icons und in `flutter-nightly.yml` (Zeitplan entfernt) zu erwarten. Eigene Version behalten.
- Meldet `apply-customization.sh` einen fehlenden Treffer, hat RustDesk die Zeilen in `hbb_common` oder `Runner.rc` geändert. Das Skript dann anpassen, nicht umgehen.
- Der Server (hbbs/hbbr) sollte ungefähr auf dem Versionsstand des Clients sein.
