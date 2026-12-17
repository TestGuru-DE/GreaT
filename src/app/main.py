# src/app/main.py - G.R.E.A.T. Application Entry Point
# DEBT-002 behoben: on_event(startup) -> Lifespan Context Manager
# REQ-1202: React-Frontend wird als StaticFiles ausgeliefert (Production Build)
# REQ-4007: GREAT_PORT Umgebungsvariable für portierbare Konfiguration
# REQ-4009: Strukturiertes Logging via structlog
# REQ-6012: API-Tokens mit Bearer-Auth, /api/v1/-Alias, OpenAPI Security-Scheme
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, FileResponse, JSONResponse
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles

from .config import GREAT_PORT, GREAT_HOST, CORS_ORIGINS
from .version import __version__
from .database import Base, engine
from .routers import (
    api_projects,
    api_generate,
    api_dataclasses,
    api_datanodes,
    api_health,
    api_backup,
    api_decision_table,
    api_sharing,
    api_users,
    api_model,
    api_constraints,  # REQ-6001: Logische Constraints
    api_oracle,  # Orakel-Regeln
    api_coverage,     # REQ-6008: Abdeckungsanzeige
    api_seed,         # REQ-6009: Seeds und Lueckenschluss
    api_project_info,  # Projektinformationen und Dateianhaenge
    api_value_updates,  # Wertreferenzierung
    auth,
)
from .routers import api_tokens  # REQ-6012
from .routers import api_tour  # Einsteiger-Tour
from .system_dataclasses import seed_system_dataclasses
from .seed_example import seed_example_analyses, seed_example_project
from .bootstrap import ensure_first_admin, backfill_default_password_flags
from .datavalidation import repair_cycles_on_startup
from . import value_references  # Wertreferenzierung
from .middleware.docs_auth import DocsAuthMiddleware
from .logging_config import setup_logging, get_logger

FRONTEND_DIST = Path(__file__).parent.parent.parent / "frontend" / "dist"

# REQ-4009: Logging initialisieren
setup_logging()
log = get_logger("great.api")

# REQ-6012: HTTPBearer Security-Scheme fuer OpenAPI
http_bearer_security = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _migrate_db()
    # REQ-2005: System-Datenklassen beim ersten Start anlegen
    from .database import SessionLocal
    db = SessionLocal()
    try:
        seed_system_dataclasses(db)
        # Wertreferenzierung: alte, flache Datenklassen einmalig in Datenknoten ueberfuehren
        from .legacy_dataclasses import migrate_once
        migrate_once(db)
        seed_example_project(db)  # REQ-4017: Beispielprojekt Portoberechnung
        seed_example_analyses(db)  # Beispiel-Analysen der KI-Anforderungs-Analyse
        from .review.lists import seed_review_lists
        seed_review_lists(db)  # Statischer Test: Bad-Word-Liste und Checkliste
        # REQ-4020/REQ-4027: Erst-Admin beim Start sicherstellen, Flag-Bestandsmigration
        ensure_first_admin(db)
        backfill_default_password_flags(db)
        # Projektfreigaben: bestehende Projekte einmalig allen bisherigen Nutzern freigeben
        from .project_access import migrate_existing_projects
        migrate_existing_projects(db)
        # B-09: Reparieren zyklischer parent_id-Referenzen in Bestandsdaten
        repaired = repair_cycles_on_startup(db)
        if repaired:
            log.warning("Repaired %d cyclic datanode(s) on startup", repaired)
    except Exception:  # noqa: BLE001
        log.exception("Startup repair/seed failed")
    finally:
        db.close()
    # Updater: im Hintergrund pruefen (blockiert den Start nie); in Tests abgeschaltet
    if os.getenv("GREAT_DISABLE_UPDATE_CHECK") != "1":
        import threading
        from .updater.core import startup_check
        threading.Thread(target=startup_check, args=(SessionLocal,), daemon=True).start()
    yield


# REQ-6012: OpenAPI mit HTTPBearer Security-Scheme
app = FastAPI(
    title="G.R.E.A.T. API",
    version=__version__,
    lifespan=lifespan,
    # REQ-6012: Security-Scheme fuer Bearer-Token
    security=[],  # Global leer; pro-Endpoint ueber dependencies
)

# REQ-6012: Manuelles Security-Schema fuer OpenAPI
app.openapi_tags = [{"name": "api-tokens", "description": "REQ-6012: API-Token Management"}]


def custom_openapi():
    """REQ-6012: Fuegt HTTPBearer Security-Scheme zum OpenAPI-Schema hinzu."""
    if app.openapi_schema:
        return app.openapi_schema
    # Use parent's openapi() to avoid recursion
    from fastapi import FastAPI
    openapi_schema = FastAPI.openapi(app)
    openapi_schema["components"]["securitySchemes"] = {
        "HTTPBearer": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "great_pat_...",
            "description": "REQ-6012: API-Token fuer CI und Testwerkzeuge. Format: great_pat_<random>",
        }
    }
    # BUG A-08: Jede /api-Operation verlangt Bearer-Token oder Sitzungs-Cookie,
    # damit "Authorize" in Swagger UI tatsaechlich wirkt.
    openapi_schema["components"]["securitySchemes"]["CookieAuth"] = {
        "type": "apiKey", "in": "cookie", "name": "access_token",
        "description": "Sitzungs-Cookie nach Anmeldung in der Oberflaeche",
    }
    for path, operations in openapi_schema.get("paths", {}).items():
        if not path.startswith("/api/"):
            continue
        for operation in operations.values():
            if isinstance(operation, dict) and "responses" in operation:
                operation.setdefault("security", [{"HTTPBearer": []}, {"CookieAuth": []}])
    app.openapi_schema = openapi_schema
    return openapi_schema


app.openapi = custom_openapi


from starlette.exceptions import HTTPException as StarletteHTTPException


@app.exception_handler(StarletteHTTPException)
async def localized_http_exception_handler(request: Request, exc: StarletteHTTPException):
    """BUG A-16 (REQ-6005): Fehlermeldungen mit sprachneutralem `code` und in der Sprache
    aus Accept-Language (de/en). Ohne Header bleibt die Meldung deutsch."""
    from .i18n.server_messages import detect_language, localize_detail
    lang = detect_language(request.headers.get("accept-language"))
    detail, code = localize_detail(exc.detail, lang)
    content = {"detail": detail}
    if code and not (isinstance(detail, dict) and "code" in detail):
        content["code"] = code
    return JSONResponse(status_code=exc.status_code, content=content, headers=getattr(exc, "headers", None))


@app.exception_handler(Exception)
async def global_exception_handler(request, exc: Exception):
    """Globaler Exception-Handler: loggt mit Stacktrace, liefert JSON 500."""
    log.exception("unhandled_exception", path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Interner Serverfehler", "code": "internal_error"}
    )

# REQ-4xxx (EPIC-18 / ADR-015): CORS-Whitelist aus Config (kein Wildcard)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


# REQ-6012: Das Rate-Limit fuer API-Tokens greift in auth_deps nach der Token-Pruefung
# (BUG A-07: frueher hier per Token-Praefix, damit fremde Tokens sperrbar).


# REQ-4009: Request/Response-Logging Middleware
@app.middleware("http")
async def log_requests(request, call_next):
    """Strukturiertes Logging für HTTP-Requests und Responses."""
    start = time.time()
    try:
        response = await call_next(request)
        duration = round((time.time() - start) * 1000, 2)
        log.info(
            "http_request",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=duration,
        )
        return response
    except Exception as exc:
        duration = round((time.time() - start) * 1000, 2)
        log.error(
            "http_request_failed",
            method=request.method,
            path=request.url.path,
            duration_ms=duration,
            error_type=type(exc).__name__,
        )
        # Der globale Handler protokolliert mit Stacktrace und liefert JSON 500
        # (kein raise, damit die Verbindung intakt bleibt)
        return await global_exception_handler(request, exc)


# RISK-S-006/007: Schutz der API-Dokumentation
app.add_middleware(DocsAuthMiddleware)

# Host-Pruefung, CSRF-Schutz (Herkunft) und Security-Header als aeusserste Schicht (zuletzt registriert,
# LIFO): gilt damit auch fuer Antworten der Doku-Sperre.
from .middleware import security as _security  # noqa: E402
_security.install(app, CORS_ORIGINS)


def _add_default_password_active_column(conn) -> None:
    """REQ-4027 AK-10: Spalte users.default_password_active idempotent ergaenzen."""
    cols = conn.exec_driver_sql("PRAGMA table_info('users')").fetchall()
    if not cols:
        return  # Tabelle existiert (noch) nicht
    have = {c[1] for c in cols}
    if "default_password_active" not in have:
        conn.exec_driver_sql(
            "ALTER TABLE users ADD COLUMN default_password_active BOOLEAN NOT NULL DEFAULT 0"
        )


def _add_token_version_column(conn) -> None:
    """B-06: Spalte users.token_version idempotent ergaenzen."""
    cols = conn.exec_driver_sql("PRAGMA table_info('users')").fetchall()
    if not cols:
        return
    have = {c[1] for c in cols}
    if "token_version" not in have:
        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0")


def _add_language_column(conn) -> None:
    """REQ-6005: Spalte users.language idempotent ergaenzen."""
    cols = conn.exec_driver_sql("PRAGMA table_info('users')").fetchall()
    if not cols:
        return
    have = {c[1] for c in cols}
    if "language" not in have:
        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN language VARCHAR(2)")
    # Einsteiger-Tour: Fortschritt je Benutzer
    if "tour_state" not in have:
        conn.exec_driver_sql("ALTER TABLE users ADD COLUMN tour_state TEXT")


def _migrate_db() -> None:
    if engine.url.get_backend_name() != "sqlite":
        return
    with engine.begin() as conn:
        _add_default_password_active_column(conn)
        _add_token_version_column(conn)
        _add_language_column(conn)
        cols = conn.exec_driver_sql("PRAGMA table_info('values')").fetchall()
        have = {c[1] for c in cols}
        if "allowed" not in have:
            conn.exec_driver_sql("ALTER TABLE 'values' ADD COLUMN allowed INTEGER DEFAULT 1")
            conn.exec_driver_sql("UPDATE 'values' SET allowed=1 WHERE allowed IS NULL")
        if "vtype" not in have:
            conn.exec_driver_sql("ALTER TABLE 'values' ADD COLUMN vtype TEXT DEFAULT 'string'")
            conn.exec_driver_sql("UPDATE 'values' SET vtype='string' WHERE vtype IS NULL")
        # Projektinformationen
        proj_have = {c[1] for c in conn.exec_driver_sql("PRAGMA table_info('projects')").fetchall()}
        if proj_have and "info_json" not in proj_have:
            conn.exec_driver_sql("ALTER TABLE 'projects' ADD COLUMN info_json TEXT")
        if proj_have and "is_example" not in proj_have:
            conn.exec_driver_sql("ALTER TABLE 'projects' ADD COLUMN is_example INTEGER NOT NULL DEFAULT 0")
        if proj_have and "archived_at" not in proj_have:
            conn.exec_driver_sql("ALTER TABLE 'projects' ADD COLUMN archived_at DATETIME")
        cols_rules = conn.exec_driver_sql("PRAGMA table_info('rules')").fetchall()
        rules_have = {c[1] for c in cols_rules}
        if "then_values_json" not in rules_have:
            conn.exec_driver_sql("ALTER TABLE 'rules' ADD COLUMN then_values_json TEXT")
        if "order_index" not in have:
            conn.exec_driver_sql("ALTER TABLE 'values' ADD COLUMN order_index INTEGER NOT NULL DEFAULT 0")
        # REQ-2005: is_system Flag fuer Datenklassen
        dc_cols = conn.exec_driver_sql("PRAGMA table_info('dataclasses')").fetchall()
        dc_have = {c[1] for c in dc_cols}
        if "is_system" not in dc_have:
            conn.exec_driver_sql("ALTER TABLE 'dataclasses' ADD COLUMN is_system INTEGER NOT NULL DEFAULT 0")
        # REQ-2004: Editierbarer Name fuer Generierungen
        gen_cols = conn.exec_driver_sql("PRAGMA table_info('generations')").fetchall()
        gen_have = {c[1] for c in gen_cols}
        if "name" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN name TEXT")
        # REQ-6008: coverage_meta fuer Abdeckungsanzeige
        if "coverage_meta" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN coverage_meta TEXT")
        # REQ-6009: seed_set_id fuer Pflicht-Testfaelle
        if "seed_set_id" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN seed_set_id INTEGER")
        # Staerke t der Generierung (Luecken schliessen mit gleicher Staerke)
        if "t_strength" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN t_strength INTEGER")
        if "single_error" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN single_error INTEGER NOT NULL DEFAULT 0")
        # Parameter und Ersteller der Generierung
        if "params_json" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN params_json TEXT")
        if "created_by" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN created_by INTEGER")
        # Modellstand bei der Generierung (Hinweis "Modell seitdem geaendert")
        if "model_snapshot" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN model_snapshot TEXT")
        if "model_hash" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN model_hash VARCHAR(64)")
        # Klassische Regeln: frei vergebener Name
        rule_have = {c[1] for c in conn.exec_driver_sql("PRAGMA table_info('rules')").fetchall()}
        if rule_have and "name" not in rule_have:
            conn.exec_driver_sql("ALTER TABLE 'rules' ADD COLUMN name VARCHAR(200)")
        # Stabile Neugenerierung: Basis und Delta
        if "base_generation_id" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN base_generation_id INTEGER")
        if "delta_json" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN delta_json TEXT")
        tc_have = {c[1] for c in conn.exec_driver_sql("PRAGMA table_info('testcases')").fetchall()}
        if tc_have and "delta_status" not in tc_have:
            conn.exec_driver_sql("ALTER TABLE 'testcases' ADD COLUMN delta_status VARCHAR(12)")
        if tc_have and "delta_json" not in tc_have:
            conn.exec_driver_sql("ALTER TABLE 'testcases' ADD COLUMN delta_json TEXT")
        # REQ-4024: Audit-Trail fuer generations
        if "last_modified_by" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN last_modified_by INTEGER")
        if "last_modified_at" not in gen_have:
            conn.exec_driver_sql("ALTER TABLE 'generations' ADD COLUMN last_modified_at DATETIME")
        # Kategoriegewicht fuer die risikobasierte Generierung
        cat_cols = conn.exec_driver_sql("PRAGMA table_info('categories')").fetchall()
        if "risk_weight" not in {c[1] for c in cat_cols}:
            conn.exec_driver_sql("ALTER TABLE 'categories' ADD COLUMN risk_weight INTEGER NOT NULL DEFAULT 1")
        # REQ-3008: Default-Wert pro Kategorie
        if "is_default" not in have:
            conn.exec_driver_sql("ALTER TABLE 'values' ADD COLUMN is_default INTEGER NOT NULL DEFAULT 0")
        # REQ-6016: parent_value_id fuer hierarchische Werte (self-referencing FK)
        if "parent_value_id" not in have:
            conn.exec_driver_sql('ALTER TABLE "values" ADD COLUMN parent_value_id INTEGER')
        # B-18: category_name Spalte zu testcase_values hinzufuegen (idempotent)
        tcv_cols = conn.exec_driver_sql("PRAGMA table_info('testcase_values')").fetchall()
        tcv_have = {c[1] for c in tcv_cols}
        if "category_name" not in tcv_have:
            conn.exec_driver_sql("ALTER TABLE testcase_values ADD COLUMN category_name VARCHAR(300)")
            # Backfill: category_name aus category.name befuellen
            conn.exec_driver_sql("""
                UPDATE testcase_values
                SET category_name = (SELECT name FROM categories WHERE categories.id = testcase_values.category_id)
                WHERE category_name IS NULL AND category_id IS NOT NULL
            """)
        # REQ-6009: origin Spalte zu testcases hinzufuegen
        tc_cols = conn.exec_driver_sql("PRAGMA table_info('testcases')").fetchall()
        tc_have = {c[1] for c in tc_cols}
        if "origin" not in tc_have:
            conn.exec_driver_sql("ALTER TABLE testcases ADD COLUMN origin VARCHAR(20)")
        # REQ-4024: Audit-Trail fuer testcases
        if "last_modified_by" not in tc_have:
            conn.exec_driver_sql("ALTER TABLE testcases ADD COLUMN last_modified_by INTEGER")
        if "last_modified_at" not in tc_have:
            conn.exec_driver_sql("ALTER TABLE testcases ADD COLUMN last_modified_at DATETIME")
        # Orakel-Regeln: Herkunft der Ergebniswerte
        _add_columns(conn, "testcase_values", {"source": "VARCHAR(10)", "oracle_rule_id": "INTEGER"})
        # Wertreferenzierung: Testfall-Werte mit dem Kategorie-Wert verknuepfen (Rueckfuellung idempotent)
        _add_columns(conn, "testcase_values",
                     {"value_id": 'INTEGER REFERENCES "values"(id) ON DELETE SET NULL'})
        if {c[1] for c in conn.exec_driver_sql("PRAGMA table_info('testcase_values')").fetchall()}:
            conn.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_testcase_values_value_id "
                                 "ON testcase_values (value_id)")
            # Suche (Kategorie, Text) -> Wert fuer Rueckfuellung und Verknuepfen neuer Testfaelle.
            # Bewusst nur auf category_id: ein Index mit "value" aenderte die Reihenfolge ungeordneter
            # Werteabfragen (alphabetisch statt Anlagereihenfolge).
            conn.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_values_category_id ON "values" (category_id)')
            value_references.link_all(conn)
        # KI-Analyse: zweite Kette (Regeln) und Regel-Laeufe
        _add_columns(conn, "ai_agent_steps", {"chain": "VARCHAR(20) NOT NULL DEFAULT 'values'"})
        _add_columns(conn, "ai_runs", {"kind": "VARCHAR(20) NOT NULL DEFAULT 'values'",
                                       "source_run_id": "INTEGER", "context_json": "TEXT",
                                       "step_started_at": "DATETIME", "chain_version": "VARCHAR(40)"})
        # Temperatur je KI-Anbieter: bestehende Anbieter erhalten den Standard 0,2
        _add_columns(conn, "ai_providers", {"temperature": "FLOAT DEFAULT 0.2"})
        _add_columns(conn, "ai_suggestions", {"data_json": "TEXT", "problem": "VARCHAR(300)",
                                              "value_group": "VARCHAR(20)", "reviewed_by_name": "VARCHAR(50)",
                                              "reviewed_at": "DATETIME", "reject_reason": "VARCHAR(20)",
                                              "reject_note": "VARCHAR(500)"})
        # Projektgruppen
        _add_columns(conn, "projects", {"group_id": "INTEGER REFERENCES project_groups(id) ON DELETE SET NULL"})


def _add_columns(conn, table: str, columns: dict) -> None:
    """Fehlende Spalten einer vorhandenen Tabelle ergaenzen (idempotent)."""
    have = {c[1] for c in conn.exec_driver_sql(f"PRAGMA table_info('{table}')").fetchall()}
    if not have:
        return
    for name, ddl in columns.items():
        if name not in have:
            conn.exec_driver_sql(f"ALTER TABLE '{table}' ADD COLUMN {name} {ddl}")


# ---------------------------------------------------------------------------
# API-Routers (unveraendert)
# ---------------------------------------------------------------------------

app.include_router(api_projects.router, prefix="/api")
app.include_router(api_generate.router, prefix="/api")
app.include_router(api_dataclasses.router, prefix="/api")
app.include_router(api_datanodes.router, prefix="/api")  # REQ-4018: Hierarchische Datenklassen
app.include_router(api_health.router)  # BUG-FIX: /health ohne /api-Prefix
app.include_router(api_backup.router)  # REQ-4011: Datensicherung & Wiederherstellung (Prefix /api/backup)
app.include_router(api_decision_table.router)  # Entscheidungstabelle (Prefix /api/decision-table)
app.include_router(api_sharing.router)  # Projektfreigaben (Prefix /api/sharing)
app.include_router(api_users.router)  # REQ-4025: Benutzerverwaltung (Prefix /api/users, Admin)
app.include_router(api_users.password_router)  # REQ-4025: Passwort-Reset (PUT /api/users/{id}/password)
app.include_router(api_model.router)  # REQ-6013: Modell-Export/Import (Prefix /api/v1/projects)
app.include_router(api_constraints.router, prefix="/api/v1")  # REQ-6001: Logische Constraints (Prefix /api/v1/projects)
app.include_router(api_oracle.router, prefix="/api/v1")  # Orakel-Regeln (Prefix /api/v1/projects)
app.include_router(api_coverage.router, prefix="/api")          # REQ-6008: Abdeckungsanzeige
app.include_router(api_seed.router, prefix="/api")              # REQ-6009: Seeds + Lueckenschluss
app.include_router(api_project_info.router, prefix="/api")      # Projektinformationen
app.include_router(api_value_updates.router, prefix="/api")     # Wertreferenzierung
app.include_router(auth.router)  # REQ-4001: Login/JWT (Prefix /auth)
app.include_router(api_tour.router)  # Einsteiger-Tour (Prefix /auth/me/tour)

# REQ-6012: API-Token Management
app.include_router(api_tokens.router)  # /api/v1/api-tokens
app.include_router(api_tokens.admin_router)  # /api/v1/admin/api-tokens

# ---------------------------------------------------------------------------
# REQ-6012: /api/v1/-Alias (gleiche Implementierung wie /api/)
# ---------------------------------------------------------------------------

app.include_router(api_projects.router, prefix="/api/v1")
app.include_router(api_generate.router, prefix="/api/v1")
app.include_router(api_dataclasses.router, prefix="/api/v1")
app.include_router(api_datanodes.router, prefix="/api/v1")
app.include_router(api_coverage.router, prefix="/api/v1")  # REQ-6008: v1-Alias
app.include_router(api_seed.router, prefix="/api/v1")      # REQ-6009: v1-Alias
app.include_router(api_project_info.router, prefix="/api/v1")
app.include_router(api_value_updates.router, prefix="/api/v1")


def _v1_alias(router):
    """REQ-6012: /api/v1-Alias fuer Router, deren Pfade bereits mit /api/ beginnen.

    Die Routen werden mit gekuerztem Pfad kopiert und unter /api/v1 eingebunden
    (gleiche Endpunkte, Abhaengigkeiten und Schemas).
    """
    import copy
    from fastapi import APIRouter
    from fastapi.routing import APIRoute

    stripped = APIRouter()
    for route in router.routes:
        if isinstance(route, APIRoute) and route.path.startswith("/api/") and not route.path.startswith("/api/v1/"):
            clone = copy.copy(route)
            clone.path = route.path[len("/api"):]
            stripped.routes.append(clone)
    return stripped


from .routers import api_updates  # noqa: E402
app.include_router(api_updates.router)  # Updater (nur Admins)
from .routers import api_ai  # noqa: E402
from .routers import api_ai_analysis  # noqa: E402
app.include_router(api_ai.router)  # KI-Anbindung (Einstellungen; nur in der Oberflaeche)
app.include_router(api_ai_analysis.router)  # Anforderungs-Analyse (nur in der Oberflaeche)
from .routers import api_ai_trace  # noqa: E402
app.include_router(api_ai_trace.router)  # Herkunft uebernommener Elemente (nur in der Oberflaeche)
from .routers import api_reviews  # noqa: E402
app.include_router(api_reviews.router)  # Statischer Test (Reviews)
from .routers import api_story_splits  # noqa: E402
app.include_router(api_story_splits.router)  # Story-Splitting (Bereich Reviews)
from .routers import api_project_groups  # noqa: E402
app.include_router(api_project_groups.router, prefix="/api")  # Projektgruppen
app.include_router(api_project_groups.router, prefix="/api/v1")

for _router in (api_backup.router, api_decision_table.router, api_sharing.router,
                api_users.router, api_users.password_router, api_updates.router, api_ai.router,
                api_ai_analysis.router, api_ai_trace.router, api_reviews.router, api_story_splits.router):
    app.include_router(_v1_alias(_router), prefix="/api/v1")

# ---------------------------------------------------------------------------
# Komfort-Redirects (muessen VOR dem SPA-Fallback definiert werden)
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
def root():
    # React-App oder 503 wenn kein Build vorhanden
    if FRONTEND_DIST.exists():
        return RedirectResponse(url="/app")
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=503,
        content={"detail": "Frontend ist nicht gebaut. Bitte 'npm run build' im Ordner frontend ausfuehren."}
    )

@app.get("/ui", include_in_schema=False)
def ui_root():
    if FRONTEND_DIST.exists():
        return RedirectResponse(url="/app")
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=503,
        content={"detail": "Frontend ist nicht gebaut. Bitte 'npm run build' im Ordner frontend ausfuehren."}
    )

# ---------------------------------------------------------------------------
# React-Frontend (Production Build) - REQ-1202
# ---------------------------------------------------------------------------

if FRONTEND_DIST.exists():
    # Statische Assets (JS, CSS, Icons)
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/app", include_in_schema=False)
    @app.get("/app/{path:path}", include_in_schema=False)
    @app.get("/dataclasses", include_in_schema=False)
    @app.get("/login", include_in_schema=False)
    @app.get("/account/password", include_in_schema=False)
    @app.get("/projects/{path:path}", include_in_schema=False)
    @app.get("/generations", include_in_schema=False)
    @app.get("/settings", include_in_schema=False)
    @app.get("/analysis", include_in_schema=False)
    @app.get("/analysis/{path:path}", include_in_schema=False)
    @app.get("/reviews", include_in_schema=False)
    @app.get("/reviews/{path:path}", include_in_schema=False)
    @app.get("/help", include_in_schema=False)  # B-28: /help fuer SPA
    def serve_react(path: str = ""):
        response = FileResponse(str(FRONTEND_DIST / "index.html"))
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
        return response


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=GREAT_HOST, port=GREAT_PORT, reload=False)