# Release-Checkliste

Ablauf für jedes Release von G.R.E.A.T. Ziel ist vor allem, dass das **automatische Update** aus älteren Versionen funktioniert und vorhandene Daten erhalten bleiben.

## Kompatibilitätsfenster

Garantiert und bei jedem Release automatisch geprüft werden **alle Releases ab 1.12.0** (erste Version mit Updater):

- Datenbank-Upgrade beim Start
- Update-Ablauf über `Start.bat` / `Start.sh`
- Import von Datensicherung, Modelldatei (YAML/JSON) und Projektarchiv

Fortlaufend gelten mindestens die letzten zwei Hauptversionen. Das Fenster wird nur mit einer neuen Hauptversion verkürzt, mit Ankündigung im CHANGELOG. Ältere Versionen vor 1.12.0 werden nach Möglichkeit unterstützt, aber nicht garantiert.

## Vor dem Release

1. Alle Prüfungen grün (siehe `TESTING_GUIDE.md`):
   - `python -m pytest -q` – enthält die Kompatibilitätstests `tests/test_compat_releases.py` (Datenbank und Importe aller unterstützten Releases) und `tests/test_update_compatibility.py` (Update-Ablauf der Startskripte)
   - in `frontend/`: `npx vitest run`, `npx eslint --quiet src`, `npm run build`
2. Neue Datenbankspalten stehen zusätzlich in `_migrate_db()` (`src/app/main.py`).
3. **Start.bat:** Den Kopf mit den Landestellen (`goto :great_main`) nicht verändern. Ältere Startskripte lesen nach dem Update an fester Byte-Position weiter.
4. Version anheben: `src/app/version.py`, `frontend/package.json` und `package-lock.json`, Handbuch (de/en), README, Golden-Dateien unter `tests/golden/export/`, CHANGELOG-Abschnitt.

## Release

1. Pull Request nach `main`, CI grün, mergen.
2. Tag setzen: `git tag -a vX.Y.Z -m "G.R.E.A.T. X.Y.Z"` und `git push origin vX.Y.Z`.
3. **Signiertes Update-Paket** bauen und mit dem Release hochladen. Ohne dieses Paket bietet der Updater die Version nicht an:

   ```bash
   python tools/make_release.py build X.Y.Z
   gh release create vX.Y.Z dist-release/great-X.Y.Z.zip dist-release/great-X.Y.Z.zip.sig --latest --notes-file <Notizen>
   ```

## Nach dem Release

1. Kompatibilitäts-Fixtures für das neue Release erzeugen und einchecken:

   ```bash
   python tools/make_compat_fixture.py vX.Y.Z
   python -m pytest -q tests/test_compat_releases.py
   ```

   Der Test `test_fixtures_cover_every_supported_release` schlägt fehl, solange ein Release ohne Fixtures ist.
2. Gemergte Branches lokal und auf GitHub löschen.
