# G.R.E.A.T. – Betrieb im Netz

Diese Anleitung richtet sich an alle, die G.R.E.A.T. nicht nur am eigenen Rechner nutzen, sondern einem Team im Netz bereitstellen. Installation: [INSTALLATION.md](../INSTALLATION.md), Start: [QUICKSTART.md](../QUICKSTART.md). Alle Einstellungen stehen mit Standardwerten in [`.env.example`](../.env.example).

Ohne weitere Einstellung ist G.R.E.A.T. nur am eigenen Rechner erreichbar (`127.0.0.1`). Für den Einzelplatz ist nichts weiter zu tun.

---

## Checkliste vor dem Betrieb im Netz

1. **Admin-Passwort ändern.** Am eigenen Rechner mit dem Erst-Passwort anmelden; G.R.E.A.T. verlangt sofort ein neues Passwort. Das Erst-Passwort wird nur am eigenen Rechner angenommen (hinter einem Reverse-Proxy zählt dafür die vom vertrauenswürdigen Proxy gemeldete Adresse).
2. **Reverse-Proxy mit HTTPS** davorschalten (Abschnitt [Reverse-Proxy mit HTTPS](#reverse-proxy-mit-https)). G.R.E.A.T. selbst bleibt an `127.0.0.1` gebunden.
3. **Host-Namen festlegen:** `GREAT_ALLOWED_HOSTS` auf den Namen setzen, unter dem das Team die Anwendung aufruft.
4. **Proxy-Adressen festlegen:** `GREAT_TRUSTED_PROXIES` auf die Adresse(n) des Reverse-Proxys setzen (Standard `127.0.0.1,::1` passt, wenn der Proxy auf demselben Rechner läuft).
5. **Schlüssel sichern oder setzen:** `jwt_secrets.json` und `great_secret.key` gehören zur Datenbank (Abschnitt [Datensicherung](#datensicherung)); alternativ `JWT_SECRET_KEY`, `JWT_REFRESH_SECRET_KEY` und `GREAT_SECRET_KEY` setzen.
6. **Benutzer und Rollen anlegen** (Abschnitt [Benutzer, Rollen und API-Tokens](#benutzer-rollen-und-api-tokens)), jedem Teammitglied ein eigenes Konto.
7. **Datensicherung einrichten und die Wiederherstellung einmal ausprobieren.**
8. **Dienst einrichten**, damit G.R.E.A.T. nach einem Neustart des Rechners wieder läuft (Abschnitt [Als Dienst betreiben](#als-dienst-betreiben)).

---

## Reverse-Proxy mit HTTPS

Empfohlener Aufbau: Ein Webserver (z. B. Caddy, nginx, Apache oder IIS) nimmt die Verbindungen aus dem Netz über HTTPS an und leitet sie an G.R.E.A.T. auf demselben Rechner weiter.

```
Browser ──HTTPS──▶ Reverse-Proxy (Port 443) ──HTTP──▶ G.R.E.A.T. (127.0.0.1:8000)
```

So bleiben Passwörter und Anmelde-Cookies im Netz verschlüsselt, und G.R.E.A.T. ist nur über den Proxy erreichbar.

Anforderungen an den Proxy:

- den ursprünglichen `Host`-Header weitergeben,
- `X-Forwarded-For` mit der Adresse des Clients **setzen** (nicht von außen übernehmen) und `X-Forwarded-Proto` auf `https`,
- Uploads bis zur Größe der größten Sicherung zulassen (`GREAT_MAX_BACKUP_MB`, Standard 50 MB),
- HTTP auf HTTPS umleiten.

**Beispiel Caddy** (besorgt das Zertifikat selbst):

```
great.example.org {
    reverse_proxy 127.0.0.1:8000
    request_body {
        max_size 60MB
    }
}
```

**Beispiel nginx:**

```nginx
server {
    listen 443 ssl;
    server_name great.example.org;
    ssl_certificate     /etc/ssl/great/fullchain.pem;
    ssl_certificate_key /etc/ssl/great/privkey.pem;
    client_max_body_size 60m;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
server {
    listen 80;
    server_name great.example.org;
    return 301 https://$host$request_uri;
}
```

Dazu in `.env`:

```ini
GREAT_HOST=127.0.0.1
GREAT_ALLOWED_HOSTS=great.example.org
GREAT_TRUSTED_PROXIES=127.0.0.1,::1
GREAT_TRUST_PROXY_HEADERS=true
```

Bei HTTPS setzt G.R.E.A.T. das Secure-Flag der Anmelde-Cookies automatisch und sendet `Strict-Transport-Security`. `GREAT_COOKIE_SECURE=true` erzwingt das Secure-Flag auch dann, wenn die Anfrage nicht als HTTPS erkannt wird.

**Ohne Reverse-Proxy** (nur in einem abgeschotteten Netz, z. B. Schulungsraum): `GREAT_HOST=0.0.0.0` lässt G.R.E.A.T. auf allen Netzwerkschnittstellen lauschen; die Verbindung ist dann unverschlüsselt. Die Firewall des Rechners sollte den Port nur für das betreffende Netz öffnen.

---

## Konfiguration

Die Einstellungen stehen in der Datei `.env` im Programmordner (Vorlage `.env.example`) oder als Umgebungsvariablen. Nach einer Änderung G.R.E.A.T. neu starten.

| Variable | Standard | Bedeutung |
|---|---|---|
| `GREAT_PORT` | `8000` | Port des Servers |
| `GREAT_HOST` | `127.0.0.1` | Adresse, an die der Server bindet; `0.0.0.0` = alle Schnittstellen |
| `GREAT_ALLOWED_HOSTS` | localhost, 127.0.0.1, ::1, Rechnername und eigene IP-Adressen | Kommagetrennte Host-Namen, unter denen die Instanz aufgerufen werden darf; `*` schaltet die Prüfung ab |
| `GREAT_TRUSTED_PROXIES` | `127.0.0.1,::1` | Kommagetrennte IP-Adressen oder Netze (z. B. `10.0.0.0/24`) der eigenen Reverse-Proxies; nur von diesen wertet G.R.E.A.T. `X-Forwarded-For` und `X-Forwarded-Proto` aus |
| `GREAT_TRUST_PROXY_HEADERS` | `false` | Weitergeleitete Header hinter einem Reverse-Proxy auswerten |
| `GREAT_COOKIE_SECURE` | `false` (automatisch) | Secure-Flag der Cookies; bei HTTPS ohnehin gesetzt, `true` erzwingt es immer |
| `CORS_ORIGINS` | `http://localhost:5173` und die eigene Adresse auf `GREAT_PORT` | Weitere Ursprünge für Browser-Zugriffe von anderen Adressen (nur bei Bedarf) |
| `GREAT_DOCS_AUTH` | `true` | API-Dokumentation (`/docs`) nur nach Anmeldung |
| `JWT_SECRET_KEY`, `JWT_REFRESH_SECRET_KEY` | Datei `jwt_secrets.json` | Schlüssel der Anmelde-Tokens; ändern meldet alle Benutzer ab |
| `GREAT_SECRET_KEY` | Datei `great_secret.key` | Schlüssel für gespeicherte KI-API-Keys |
| `GREAT_LOGIN_ACCOUNT_MAX_FAILURES`, `GREAT_LOGIN_ACCOUNT_WINDOW_SECONDS` | `10`, `900` | Fehlversuche je Konto (über alle Adressen) im Zeitfenster; danach ist das Konto vorübergehend gesperrt |
| `GREAT_LOGIN_IP_MAX_FAILURES`, `GREAT_LOGIN_IP_WINDOW_SECONDS` | `30`, `600` | Fehlversuche je Adresse (über alle Konten) im Zeitfenster; wer danach die richtigen Anmeldedaten eingibt, kommt trotzdem hinein |
| `GREAT_TOKEN_RATE_LIMIT` | `600` | Anfragen pro Minute und API-Token |
| `DATABASE_URL` | SQLite `great.db` | Datenbank; PostgreSQL ist experimentell (siehe [INSTALLATION.md](../INSTALLATION.md#postgresql-experimentell)) |
| `LOG_LEVEL`, `LOG_FORMAT` | `INFO`, `text` | Protokoll; `json` für Log-Sammelsysteme |
| `GREAT_DISABLE_UPDATE_CHECK` | – | `1` schaltet die Update-Prüfung beim Start ab |

Weitere Grenzen (Testfälle je Generierung, Zeitbudget, Größe von Sicherungen und Anhängen) beschreibt `.env.example`.

`JWT_ALGORITHM` wird nicht mehr ausgewertet; die Tokens sind immer mit HS256 signiert.

**Erreichbarkeit prüfen:** `GET /health` antwortet ohne Anmeldung nur mit dem Status (`{"status": "..."}`), geeignet für Monitoring. Version, Datenbankzustand und Laufzeit sehen angemeldete Admins.

---

## Benutzer, Rollen und API-Tokens

| Rolle | Rechte |
|---|---|
| **Admin** | Alles, zusätzlich Benutzerverwaltung, Datensicherung, Updates, KI-Anbindung |
| **Editor** | Eigene und freigegebene Projekte bearbeiten |
| **Viewer** | Nur lesen und exportieren |

Empfehlungen:

- Jede Person bekommt ein eigenes Konto; geteilte Konten vermeiden.
- Nur wenige Admin-Konten; für die tägliche Arbeit ein Editor-Konto verwenden.
- Projekte gezielt freigeben (Lesen oder Bearbeiten) statt allen Benutzern Schreibrechte zu geben.
- Konten ausgeschiedener Personen deaktivieren.
- Für CI und Testwerkzeuge **API-Tokens** mit den kleinstmöglichen Scopes und einem Ablaufdatum verwenden (Handbuch, Kapitel 17.2); nicht mehr benötigte Tokens widerrufen.

Details: Handbuch Kapitel 13 (in der App unter **Hilfe**).

---

## Datensicherung

Zu einer Installation gehören **drei Dateien**, die zusammen gesichert werden müssen (Standard: im Programmordner, bei der portablen EXE unter `%USERPROFILE%\.great\`):

| Datei | Inhalt | Folge bei Verlust |
|---|---|---|
| `great.db` | Alle Daten (Projekte, Benutzer, Analysen, Reviews) | Datenverlust |
| `jwt_secrets.json` | Schlüssel der Anmelde-Tokens (falls nicht per Umgebungsvariable gesetzt) | Alle Benutzer müssen sich neu anmelden |
| `great_secret.key` | Schlüssel der gespeicherten KI-API-Keys (falls `GREAT_SECRET_KEY` nicht gesetzt) | Alle KI-API-Keys müssen neu eingegeben werden |

Dazu die eigene `.env`. Die Dateien enthalten vertrauliche Daten: Sicherungen nur an Orten ablegen, auf die allein die Betreiber zugreifen.

**Vollständige Sicherung (empfohlen):** G.R.E.A.T. beenden, die drei Dateien kopieren (bei SQLite zusätzlich vorhandene `great.db-wal` und `great.db-shm`), G.R.E.A.T. wieder starten. Bei PostgreSQL stattdessen `pg_dump`.

**Sicherung in der Anwendung:** Admins laden unter **Einstellungen → Datensicherung** eine Sicherung herunter, auf Wunsch mit Passwort verschlüsselt (Handbuch Kapitel 10.3). Sie enthält Projekte, Datenklassen und Anhänge, aber **keine Benutzer, KI-Anbindung, KI-Analysen und Reviews**. Sie eignet sich zum Übertragen von Projekten, ersetzt aber nicht die vollständige Sicherung.

**Wiederherstellung testen:** Eine Sicherung ist erst dann verlässlich, wenn sie einmal auf einem Testrechner wiederhergestellt wurde.

---

## Updates

- **Updater in der Anwendung** (Admins, *Einstellungen → Updates*): lädt signierte Pakete von GitHub, legt vorher auf Wunsch eine Sicherung im Ordner `backups/` an und spielt das Update beim Neustart über `Start.bat` bzw. `Start.sh` ein. Daten, Schlüsseldateien und `.env` bleiben unberührt (Handbuch Kapitel 10.4).
- **Installation per `git clone`:** `git pull`, danach G.R.E.A.T. neu starten; die Startskripte installieren geänderte Pakete und bauen das Frontend neu.
- **Vor jedem Update** eine vollständige Sicherung anlegen; die Release-Notes im [CHANGELOG.md](../CHANGELOG.md) lesen.
- **PostgreSQL:** Es gibt keinen automatischen Migrationsweg; Vorgehen in [INSTALLATION.md](../INSTALLATION.md#postgresql-experimentell).
- Betriebssystem, Python, Node.js und den Reverse-Proxy ebenfalls aktuell halten.

---

## Als Dienst betreiben

**Linux (systemd),** Beispiel `/etc/systemd/system/great.service` – G.R.E.A.T. läuft unter einem eigenen Benutzer ohne Administratorrechte:

```ini
[Unit]
Description=G.R.E.A.T. TestcaseDesigner
After=network.target

[Service]
User=great
WorkingDirectory=/opt/great
ExecStart=/opt/great/.venv/bin/python -m uvicorn app.main:app --app-dir src --host 127.0.0.1 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Vorher einmal `./Start.sh` ausführen (legt `.venv` an und baut das Frontend). Danach `sudo systemctl enable --now great`. Beim Dienstbetrieb spielt der Updater kein Update ein (das übernehmen die Startskripte); aktualisieren Sie dann mit `git pull`, `./Start.sh` einmal starten und beenden, Dienst neu starten.

**Windows:** `Start.bat` über die Aufgabenplanung beim Systemstart ausführen lassen („Beim Start“, Benutzer mit Zugriff auf den Programmordner, „Unabhängig von der Benutzeranmeldung ausführen“).

---

## Härtung

- G.R.E.A.T. unter einem eigenen Betriebssystem-Benutzer ohne Administratorrechte betreiben.
- Lese- und Schreibrechte auf `.env`, `great.db`, `jwt_secrets.json`, `great_secret.key` und `backups/` nur für diesen Benutzer und die Betreiber.
- In der Firewall nur den HTTPS-Port des Reverse-Proxys öffnen; den Port von G.R.E.A.T. (Standard 8000) nicht.
- `GREAT_DOCS_AUTH` eingeschaltet lassen.
- KI-Anbieter nur freigeben, wenn die Weitergabe der Anforderungstexte an den Anbieter mit dem Datenschutz vereinbar ist (Handbuch Kapitel 11.9).
- Protokolle (`LOG_LEVEL=INFO`) regelmäßig sichten; `LOG_FORMAT=json` erleichtert die Auswertung in einem Log-System.
