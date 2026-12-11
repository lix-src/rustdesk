# SystemTechnics-Anpassungen

Dieser Fork baut Windows-, macOS- und Linux-Clients mit festem Server und Public Key.

| Datei | Zweck |
|---|---|
| `apply-customization.sh` | Setzt Server, Key und Datei-Metadaten vor dem Kompilieren ein. Bricht ab, wenn der Quellcode sich geändert hat. |
| `generate-workflow.py` | Erzeugt `.github/workflows/systemtechnics-build.yml` aus dem offiziellen `flutter-build.yml`. |
| `../workflows/systemtechnics-build.yml` | Der Build (Windows x64, macOS Apple Silicon, Linux .deb für x86_64 und arm64). Manuell starten, per Schalter einzeln wählbar, Ergebnis unter Releases. Nicht von Hand bearbeiten, wird erzeugt. |
| `../workflows/check-upstream-release.yml` | Prüft wöchentlich auf neue RustDesk-Releases und legt ein Issue an. |
| `res/icon*`, `res/*.png`, `flutter/windows/runner/resources/app_icon.ico`, `flutter/macos/Runner/AppIcon.icns`, `res/scalable.svg` (Linux) | Eigenes Icon. |

## Auf ein neues RustDesk-Release aktualisieren

```
git remote add upstream https://github.com/rustdesk/rustdesk   # einmalig
git fetch upstream --tags
git merge <tag>                                               # z. B. 1.5.6
python3 .github/custom/generate-workflow.py                   # Workflow neu erzeugen
git add -A && git commit -m "Update to <tag>" && git push origin HEAD:master
```

Danach unter Actions den "SystemTechnics Build" starten.

- Konflikte sind nur bei den Icons und in `flutter-nightly.yml` (Zeitplan entfernt) zu erwarten. Eigene Version behalten.
- Meldet `apply-customization.sh` einen fehlenden Treffer, hat RustDesk die Zeilen in `hbb_common` oder `Runner.rc` geändert. Das Skript dann anpassen, nicht umgehen.
- Der Server (hbbs/hbbr) sollte ungefähr auf dem Versionsstand des Clients sein.

## macOS

Nur Apple Silicon (M1 und neuer). Intel-Macs sind nicht dabei: Homebrew baut dafür keine fertigen Pakete mehr, der Build braucht dadurch über 6 Stunden und bricht ab. Läuft der Job nicht an ("not acquired by Runner"), liegt es an GitHubs ARM-Mac-Kapazität: später erneut starten.

Die .dmg ist nicht signiert (kein Apple-Entwicklerzertifikat). Beim ersten Start: Rechtsklick auf die App → Öffnen, oder `xattr -cr /Applications/RustDesk.app`.

## Linux

Veröffentlicht werden nur die `.deb`-Pakete (`SystemTechnics-IT-Remote-<Version>-x86_64.deb` und `-aarch64.deb`). Das Paket heißt intern weiter `rustdesk` und ersetzt eine vorhandene RustDesk-Installation. Installation: `sudo apt install ./SystemTechnics-IT-Remote-*.deb`.
