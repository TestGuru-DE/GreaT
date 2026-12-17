"""Datensicherung & Wiederherstellung – REQ-4011.

Vollstaendiger Rewrite mit:
- Backup v2.0 Format (alle Felder, Namen statt IDs)
- Verschlusselung per POST /api/backup (Passwort im Body, nicht URL)
- Robuster Restore mit atomarem Commit, Groessenpruefung, Zip-Bomb-Schutz
- Pydantic-Validierung des Backup-Formats
- Passwort nie in Logs
"""
import os
import io
import json
import zipfile
import base64
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Form, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app import generation_snapshot, legacy_dataclasses, models, schemas, value_references
from app.models.auth import User
from app.logging_config import get_logger
from app.services import reset_database_state
from app.auth_deps import require_admin

try:
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False

LEGACY_SALT = b"great_backup_salt_v1"  # Fallback fuer alte Backups

router = APIRouter(prefix="/api/backup", tags=["backup"])
log = get_logger(__name__)


# ---------------------------------------------------------------------------
# Kryptofunktionen mit Salt
# ---------------------------------------------------------------------------


def _remap_params_seed_set(params_json, new_seed_set_id):
    """Gespeicherte Generierungsparameter auf die neue Seed-Satz-ID der Wiederherstellung setzen."""
    if not params_json:
        return None
    try:
        params = json.loads(params_json)
    except (TypeError, ValueError):
        return None
    if not isinstance(params, dict):
        return None
    if new_seed_set_id:
        params["seed_set_id"] = new_seed_set_id
    else:
        params.pop("seed_set_id", None)
    return json.dumps(params, ensure_ascii=False)

def _make_key(password: str, salt: bytes) -> bytes:
    """Derive encryption key from password using PBKDF2 with custom salt."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


def _decrypt(data: bytes, password: str, salt: bytes = None) -> bytes:
    """Decrypt data with password. Falls kein Salt: LEGACY_SALT als Fallback."""
    if salt is None:
        salt = LEGACY_SALT
    try:
        return Fernet(_make_key(password, salt)).decrypt(data)
    except InvalidToken:
        raise HTTPException(status_code=400, detail="Falsches Passwort oder beschadigte Datei") from None


# ---------------------------------------------------------------------------
# Export (Backup v2.0)
# ---------------------------------------------------------------------------

def _export_dataclasses(db: Session) -> list[dict]:
    """Benutzerdefinierte Datenklassen (is_system=False) serialisieren."""
    return [
        {
            "name": dc.name,
            "value_type": dc.value_type,
            "description": dc.description,
            "values": [dv.value for dv in dc.dc_values],
        }
        for dc in db.query(models.DataClass).filter(models.DataClass.is_system.is_(False))
        .order_by(models.DataClass.id).all()
    ]


def _export_data_nodes(db: Session, parent_id: int | None = None) -> list[dict]:
    """Benutzerdefinierte Datenknoten (is_system=False) rekursiv serialisieren."""
    nodes = db.query(models.DataNode).filter(
        models.DataNode.parent_id.is_(None) if parent_id is None else models.DataNode.parent_id == parent_id,
        models.DataNode.is_system.is_(False),
    ).order_by(models.DataNode.sort_order, models.DataNode.id).all()
    return [
        {
            "name": node.name,
            "sort_order": node.sort_order,
            "source": node.source,
            "values": [nv.value for nv in node.values],
            "children": _export_data_nodes(db, node.id),
        }
        for node in nodes
    ]


def _export_data(db: Session, blobs: dict[str, bytes] | None = None,
                 project_ids: list[int] | None = None, include_global: bool = True) -> dict:
    """Alle Daten als dict serialisieren (v2.0 Format mit Namen statt IDs).

    blobs: Wird ein dict uebergeben, landen die Inhalte der Dateianhaenge darin
    (Pfad im ZIP -> Bytes) und die Anhaenge verweisen ueber "file" darauf.

    Enthalt:
    - Projekte mit allen Feldern
    - Kategorien: name, order_index, is_result, category_type, values
    - Werte: value, risk_weight, vtype, allowed, order_index, is_default
    - Regeln: type, if_category_name (NAMEN!), if_value, then_category_name, then_value, then_values_json
    - Generierungen + TestCases (category_name als NAME)
    - Datenklassen (is_system=False) und Datenknoten (is_system=False, rekursiv)
      einmal auf oberster Ebene; die Listen in den Projekten bleiben leer
    - Decision Constraints (project_name als NAME)
    - version: "2.0", exported_at: UTC ISO

    Enthalt NICHT:
    - Benutzer / Passwoerter
    - System-Datenklassen (is_system=True)
    - System-Datenknoten (is_system=True)

    project_ids: nur diese Projekte (Projektarchiv); include_global=False laesst die
    projektuebergreifenden Datenklassen und Datenknoten weg.
    """
    query = db.query(models.Project)
    if project_ids is not None:
        query = query.filter(models.Project.id.in_(project_ids or [-1]))
    projects = query.order_by(models.Project.id).all()
    result = {
        "version": "2.0",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "projects": [],
        # Projektuebergreifende Daten genau einmal (aeltere Sicherungen: je Projekt)
        "dataclasses": _export_dataclasses(db) if include_global else [],
        "data_nodes": _export_data_nodes(db) if include_global else [],
    }

    for p in projects:
        # Kategorie-Namen -> IDs Mapping fuer Regeln
        cat_id_to_name: dict[int, str] = {}
        cat_name_to_id: dict[str, int] = {}

        proj_data: dict = {
            "name": p.name,
            "archived_at": p.archived_at.isoformat() if p.archived_at else None,
            "group": p.group.name if p.group else None,
            "categories": [],
            "rules": [],
            "generations": [],
            "dataclasses": [],
            "data_nodes": [],
            "decision_constraints": [],
            "constraints": [],
            "oracle_rules": [],
        }

        # Kategorien
        for cat in p.categories:
            cat_id_to_name[cat.id] = cat.name
            cat_name_to_id[cat.name] = cat.id

            cat_data: dict = {
                "name": cat.name,
                "order_index": cat.order_index,
                "is_result": cat.is_result,
                "risk_weight": cat.risk_weight or 1,
                "category_type": cat.category_type,
                "values": [
                    {
                        "value": v.value,
                        "risk_weight": v.risk_weight,
                        "vtype": v.vtype,
                        "allowed": v.allowed,
                        "order_index": v.order_index,
                        "is_default": v.is_default,
                    }
                    for v in cat.values
                ],
            }
            proj_data["categories"].append(cat_data)

        # Regeln (Kategorie-Namen statt IDs)
        for rule in p.rules:
            if_cat_name = cat_id_to_name.get(rule.if_category_id, "")
            then_cat_name = cat_id_to_name.get(rule.then_category_id, "")
            rule_data: dict = {
                "type": rule.type,
                "name": rule.name,
                "if_category_name": if_cat_name,
                "if_value": rule.if_value,
                "then_category_name": then_cat_name,
                "then_value": rule.then_value,
                "then_values_json": rule.then_values_json,
            }
            proj_data["rules"].append(rule_data)

        # Seed-Saetze (Belegungen ueber Kategorienamen)
        seed_names: dict[int, str] = {}
        proj_data["seed_sets"] = []
        for seed_set in sorted(p.seed_sets, key=lambda s: s.id):
            seed_names[seed_set.id] = seed_set.name
            proj_data["seed_sets"].append({
                "name": seed_set.name,
                "cases": [json.loads(sc.assignment_json or "{}")
                          for sc in sorted(seed_set.seed_cases, key=lambda c: (c.order_index, c.id))],
            })

        # Generierungen + TestCases
        oracle_names = {r.id: r.name for r in db.query(models.OracleRule.id, models.OracleRule.name)
                        .filter(models.OracleRule.project_id == p.id)}
        gen_index = {g.id: i for i, g in enumerate(p.generations)}
        for gen in p.generations:
            gen_data: dict = {
                "strategy": gen.strategy,
                "name": gen.name,
                "created_at": gen.created_at.isoformat() if gen.created_at else None,
                "coverage_meta": gen.coverage_meta,
                "t_strength": gen.t_strength,
                "single_error": bool(gen.single_error),
                "params_json": gen.params_json,
                "model_snapshot": gen.model_snapshot,
                "model_hash": gen.model_hash,
                # Stabile Neugenerierung: Basis als Position in dieser Liste (IDs aendern sich)
                "base_generation_index": gen_index.get(gen.base_generation_id),
                "delta_json": gen.delta_json,
                "seed_set_name": seed_names.get(gen.seed_set_id),
                "testcases": [],
            }
            for tc in gen.testcases:
                tc_data: dict = {
                    "name": tc.name,
                    "origin": tc.origin,
                    "delta_status": tc.delta_status,
                    "delta_json": tc.delta_json,
                    "assignments": {},
                }
                for tcval in tc.values:
                    # Geloeschte Kategorie: gespeicherter Name (B-18) statt Platzhalter
                    cat_name = cat_id_to_name.get(tcval.category_id) or tcval.category_name or f"unknown_{tcval.category_id}"
                    tc_data["assignments"][cat_name] = tcval.value
                    if tcval.source:  # Orakel-Regeln: Herkunft des Ergebniswerts
                        tc_data.setdefault("result_sources", {})[cat_name] = {
                            "source": tcval.source,
                            "rule": oracle_names.get(tcval.oracle_rule_id),
                        }
                gen_data["testcases"].append(tc_data)
            proj_data["generations"].append(gen_data)

        # Decision Constraints
        from app.models.decision_table_constraint import DecisionTableConstraint
        constraints_dt = db.query(DecisionTableConstraint).filter(
            DecisionTableConstraint.project_id == p.id
        ).all()
        from app.dt_constraint_targets import targets_to_names
        dt_id_to_name = {c.id: c.name for c in p.categories}
        for dc in constraints_dt:
            named = targets_to_names(dc.targets, dt_id_to_name)
            if named is None:
                continue  # verweist auf geloeschte Kategorie
            dc_data: dict = {
                "constraint_type": dc.constraint_type,
                "targets": named,
                "description": dc.description,
            }
            proj_data["decision_constraints"].append(dc_data)

        # Gespeicherte Entscheidungstabelle (Namen statt IDs)
        from app.services_decision_table_state import state_to_named
        proj_data["decision_table"] = state_to_named(db, p.id)

        # REQ-6001 AK-10: Constraints export (IDs -> Namen)
        import json as json_mod
        # Wert-ID -> Name Mapping
        val_id_to_name: dict[int, str] = {}
        for cat in p.categories:
            for val in cat.values:
                val_id_to_name[val.id] = val.value

        def _resolve_expr(expr: dict) -> dict:
            if not isinstance(expr, dict):
                return expr
            resolved = {}
            for k, v in expr.items():
                if k == "category_id" and isinstance(v, int):
                    resolved[k] = cat_id_to_name.get(v, f"unknown_{v}")
                elif k == "value_id" and isinstance(v, int):
                    resolved[k] = val_id_to_name.get(v, f"unknown_{v}")
                elif k == "value_ids" and isinstance(v, list):
                    resolved[k] = [val_id_to_name.get(vid, f"unknown_{vid}") for vid in v]
                elif isinstance(v, dict):
                    resolved[k] = _resolve_expr(v)
                elif isinstance(v, list):
                    resolved[k] = [_resolve_expr(item) if isinstance(item, dict) else item for item in v]
                else:
                    resolved[k] = v
            return resolved

        for c in db.query(models.Constraint).filter(
            models.Constraint.project_id == p.id
        ).all():
            expr_raw = json_mod.loads(c.expression_json) if c.expression_json else {}
            expr_resolved = _resolve_expr(expr_raw)
            c_data: dict = {
                "name": c.name,
                "kind": c.kind,
                "expression": expr_resolved,
                "is_valid": c.is_valid,
            }
            proj_data["constraints"].append(c_data)

        for r in db.query(models.OracleRule).filter(models.OracleRule.project_id == p.id).order_by(
                models.OracleRule.order_index, models.OracleRule.id):
            cond = json_mod.loads(r.condition_json) if r.condition_json else None
            proj_data["oracle_rules"].append({
                "name": r.name,
                "order_index": r.order_index,
                "condition": _resolve_expr(cond) if cond else None,
                "result_category": cat_id_to_name.get(r.result_category_id, f"unknown_{r.result_category_id}"),
                "result_value": r.result_value,
                "is_valid": r.is_valid,
            })

        # Projektinformationen und Dateianhaenge (Inhalt als eigener ZIP-Eintrag)
        from app.project_info import load_info
        info = load_info(p.info_json)
        proj_data["info"] = None if info.is_empty() else info.model_dump(mode="json")
        proj_data["attachments"] = []
        for att in p.attachments:
            att_data: dict = {"filename": att.filename, "content_type": att.content_type, "size": att.size}
            if blobs is not None:
                path = f"attachments/{len(blobs) + 1}"
                blobs[path] = att.data
                att_data["file"] = path
            proj_data["attachments"].append(att_data)

        result["projects"].append(proj_data)

    return result


# ---------------------------------------------------------------------------
# Restore (atomar, robust)
# ---------------------------------------------------------------------------

def _restore_dataclasses(db: Session, dataclasses: list) -> None:
    """Datenklassen zusammenfuehren statt doppelt anlegen (wie die Datenknoten).

    Eine benutzerdefinierte Datenklasse mit gleichem Namen wird wiederverwendet; fehlende
    Werte werden hinten angefuegt, eine leere Beschreibung wird ergaenzt. Wertetyp und
    vorhandene Werte bleiben unveraendert. System-Datenklassen werden nicht veraendert.
    """
    for dc_data in dataclasses:
        dc = db.query(models.DataClass).filter(models.DataClass.name == dc_data.name).first()
        if dc is None:
            dc = models.DataClass(
                name=dc_data.name,
                value_type=dc_data.value_type,
                description=dc_data.description,
                is_system=False,
            )
            db.add(dc)
            db.flush()
        elif dc.is_system:
            continue
        elif not dc.description and dc_data.description:
            dc.description = dc_data.description
        rows = db.query(models.DataClassValue.value, models.DataClassValue.sort_order) \
            .filter(models.DataClassValue.dataclass_id == dc.id).all()
        existing = {value for value, _ in rows}
        next_order = max((order or 0 for _, order in rows), default=-1) + 1
        for v in dc_data.values:
            if v not in existing:
                db.add(models.DataClassValue(dataclass_id=dc.id, value=v, sort_order=next_order))
                existing.add(v)
                next_order += 1
        db.flush()


def _merge_data_nodes(db: Session, nodes: list, parent_id: int | None) -> None:
    """Datenknoten zusammenfuehren statt doppelt anlegen.

    Ein benutzerdefinierter Knoten mit gleichem Namen unter gleichem Elternknoten wird
    wiederverwendet; fehlende Werte und Kinder werden ergaenzt.
    """
    for node_data in nodes:
        node = db.query(models.DataNode).filter(
            models.DataNode.parent_id.is_(None) if parent_id is None else models.DataNode.parent_id == parent_id,
            models.DataNode.name == node_data.name,
            models.DataNode.is_system.is_(False),
        ).order_by(models.DataNode.id).first()
        if node is None:
            node = models.DataNode(
                name=node_data.name,
                parent_id=parent_id,
                is_system=False,
                source=node_data.source,
                sort_order=node_data.sort_order,
            )
            db.add(node)
            db.flush()
        existing = {nv.value for nv in db.query(models.DataNodeValue.value)
                    .filter(models.DataNodeValue.node_id == node.id)}
        for v in node_data.values:
            if v not in existing:
                db.add(models.DataNodeValue(node_id=node.id, value=v, sort_order=0))
                existing.add(v)
        db.flush()
        _merge_data_nodes(db, node_data.children, node.id)


def _restore_data(db: Session, backup: schemas.BackupSchema, blobs: dict[str, bytes] | None = None,
                  keep_archived: bool = True, created: list | None = None) -> int:
    """Restore Backup-Daten atomar in die Datenbank.

    - Namenskonflikt-Handling: bestehende Projekte bekommen Suffix _restored_{n}
    - Kategorien mit allen Feldern (order_index, is_result, category_type)
    - Werte mit allen Feldern (order_index, is_default)
    - Regeln: Kategorie-Namen zurueck zu IDs mappen
    - Generierungen + TestCases: Kategorie-Namen zurueck zu IDs mappen
    - Datenklassen werden mit vorhandenen zusammengefuehrt (gleicher Name), fehlende Werte
      ergaenzt; System-Datenklassen bleiben unveraendert
    - Datenknoten werden mit vorhandenen zusammengefuehrt (gleicher Name unter gleichem
      Elternknoten), fehlende Werte ergaenzt; nichts wird doppelt angelegt
    - Decision Constraints
    - EIN db.commit() am Ende (atomar)

    keep_archived=False legt archivierte Projekte als aktive an (Import eines Projektarchivs);
    created sammelt die angelegten Projekte.

    Gibt Anzahl wiederhergestellter Projekte zurueck.
    """
    restored = 0
    _restore_dataclasses(db, backup.dataclasses)
    legacy_dataclasses.migrate_to_nodes(db, [dc.name for dc in backup.dataclasses])
    _merge_data_nodes(db, backup.data_nodes, None)

    for proj_data in backup.projects:
        name = proj_data.name

        # Namenskonflikt-Handling
        existing = db.query(models.Project).filter(models.Project.name == name).first()
        if existing:
            counter = 1
            while True:
                candidate = f"{name}_restored_{counter}"
                if not db.query(models.Project).filter(models.Project.name == candidate).first():
                    name = candidate
                    break
                counter += 1
                if counter > 100:
                    raise ValueError(f"Zu viele Konflikte fuer Projekt '{name}'")

        project = models.Project(name=name)
        if keep_archived and proj_data.archived_at:
            try:
                project.archived_at = datetime.fromisoformat(proj_data.archived_at)
            except ValueError:
                project.archived_at = datetime.now(timezone.utc)
        if proj_data.group:
            from .api_project_groups import get_or_create_group
            project.group_id = get_or_create_group(db, proj_data.group).id
        db.add(project)
        db.flush()
        if created is not None:
            created.append(project)

        # Projektinformationen und Dateianhaenge (Anhaenge nur, wenn ihr Inhalt in der Sicherung liegt)
        from app.project_info import dump_info, safe_content_type
        if proj_data.info is not None:
            project.info_json = dump_info(proj_data.info)
        for att_data in proj_data.attachments:
            content = (blobs or {}).get(att_data.file or "")
            if content is None:
                continue
            db.add(models.ProjectAttachment(
                project_id=project.id,
                filename=att_data.filename,
                content_type=safe_content_type(att_data.content_type),
                size=len(content),
                data=content,
            ))

        # Kategorie-Namen -> neue IDs mappen
        cat_name_to_id: dict[str, int] = {}

        for cat_data in proj_data.categories:
            cat = models.Category(
                name=cat_data.name,
                project_id=project.id,
                order_index=cat_data.order_index,
                is_result=cat_data.is_result,
                category_type=cat_data.category_type,
                risk_weight=cat_data.risk_weight,
            )
            db.add(cat)
            db.flush()
            cat_name_to_id[cat_data.name] = cat.id

            for val_data in cat_data.values:
                val = models.Value(
                    value=val_data.value,
                    category_id=cat.id,
                    risk_weight=val_data.risk_weight,
                    vtype=val_data.vtype,
                    allowed=val_data.allowed,
                    order_index=val_data.order_index,
                    is_default=val_data.is_default,
                )
                db.add(val)

        # Regeln (Kategorie-Namen -> IDs)
        for rule_data in proj_data.rules:
            if_cat_id = cat_name_to_id.get(rule_data.if_category_name)
            then_cat_id = cat_name_to_id.get(rule_data.then_category_name)
            if if_cat_id and then_cat_id:
                rule = models.Rule(
                    project_id=project.id,
                    type=rule_data.type,
                    name=rule_data.name or None,
                    if_category_id=if_cat_id,
                    if_value=rule_data.if_value,
                    then_category_id=then_cat_id,
                    then_value=rule_data.then_value or "",
                    then_values_json=rule_data.then_values_json,
                )
                db.add(rule)

        # Seed-Saetze
        seed_ids: dict[str, int] = {}
        for seed_data in proj_data.seed_sets:
            seed_set = models.SeedSet(project_id=project.id, name=seed_data.name)
            db.add(seed_set)
            db.flush()
            seed_ids.setdefault(seed_data.name, seed_set.id)
            for index, case in enumerate(seed_data.cases):
                db.add(models.SeedCase(seed_set_id=seed_set.id, order_index=index,
                                       assignment_json=json.dumps(case, ensure_ascii=False)))

        # Generierungen + TestCases
        pending_sources: list = []  # Orakel-Regeln: (TestCaseValue, Regelname) nach dem Anlegen der Regeln
        pending_snapshots: list = []  # Modellstand: IDs erst nach dem Anlegen aller Modellteile umschreiben
        restored_gens: list = []      # Reihenfolge wie in der Sicherung (Basis der Neugenerierung)
        pending_bases: list = []
        for gen_data in proj_data.generations:
            gen = models.Generation(
                project_id=project.id,
                strategy=gen_data.get("strategy", "all"),
                name=gen_data.get("name"),
                coverage_meta=gen_data.get("coverage_meta"),
                t_strength=gen_data.get("t_strength"),
                single_error=bool(gen_data.get("single_error", False)),
                params_json=_remap_params_seed_set(
                    gen_data.get("params_json"), seed_ids.get(gen_data.get("seed_set_name") or "")),
                seed_set_id=seed_ids.get(gen_data.get("seed_set_name") or ""),
                model_hash=gen_data.get("model_hash"),
                delta_json=gen_data.get("delta_json"),
            )
            pending_snapshots.append((gen, gen_data.get("model_snapshot")))
            db.add(gen)
            db.flush()
            restored_gens.append(gen)
            base_index = gen_data.get("base_generation_index")
            if isinstance(base_index, int) and 0 <= base_index < len(restored_gens):
                gen.base_generation_id = restored_gens[base_index].id
            elif isinstance(base_index, int):
                pending_bases.append((gen, base_index))

            for tc_data in gen_data.get("testcases", []):
                tc_name = tc_data.get("name", "TC_unknown")
                tc = models.TestCase(
                    generation_id=gen.id,
                    name=tc_name,
                    origin=tc_data.get("origin"),
                    delta_status=tc_data.get("delta_status"),
                    delta_json=tc_data.get("delta_json"),
                )
                db.add(tc)
                db.flush()

                for cat_name, val_value in tc_data.get("assignments", {}).items():
                    tc_cat_id = cat_name_to_id.get(cat_name)
                    if tc_cat_id:
                        tcval = models.TestCaseValue(
                            testcase_id=tc.id,
                            category_id=tc_cat_id,
                            category_name=cat_name,
                            value=val_value,
                        )
                        db.add(tcval)
                        src = (tc_data.get("result_sources") or {}).get(cat_name)
                        if isinstance(src, dict) and src.get("source") in ("oracle", "manual"):
                            tcval.source = src["source"]
                            pending_sources.append((tcval, src.get("rule")))

        # Aeltere Sicherungen: projektuebergreifende Daten je Projekt (zusammenfuehren)
        _restore_dataclasses(db, proj_data.dataclasses)
        legacy_dataclasses.migrate_to_nodes(db, [dc.name for dc in proj_data.dataclasses])
        _merge_data_nodes(db, proj_data.data_nodes, None)

        # Decision Constraints
        from app.models.decision_table_constraint import DecisionTableConstraint
        from app.dt_constraint_targets import targets_from_names
        for dc_data in proj_data.decision_constraints:
            dc_targets = targets_from_names(dc_data.targets, cat_name_to_id, cat_name_to_id.values())
            if dc_targets is None:
                continue  # Ziel nicht aufloesbar (z. B. alte Sicherung mit fremden IDs)
            dc = DecisionTableConstraint(
                project_id=project.id,
                constraint_type=dc_data.constraint_type,
                targets=dc_targets,
                description=dc_data.description,
            )
            db.add(dc)

        # Gespeicherte Entscheidungstabelle (innerhalb der Wiederherstellungs-Transaktion)
        from app.services_decision_table_state import state_from_named
        state_from_named(db, project.id, proj_data.decision_table, commit=False)

        # REQ-6001 AK-10: Constraints restore (Namen -> IDs)
        # Kategorie-Namen -> IDs mappen
        cat_name_to_id_r: dict[str, int] = {}
        for cat in project.categories:
            cat_name_to_id_r[cat.name] = cat.id

        # (Kategoriename, Wertname) -> Wert-ID mappen
        catval_to_id_r: dict[tuple[str, str], int] = {}
        for cat in project.categories:
            for val in cat.values:
                catval_to_id_r[(cat.name, val.value)] = val.id

        def _resolve_expr_backup(expr: dict, parent_cat: str | None = None) -> dict:
            if not isinstance(expr, dict):
                return expr
            resolved = {}
            current_cat = parent_cat
            for k, v in expr.items():
                if k == "category_id" and isinstance(v, str):
                    # Im Backup ist category_id als Name gespeichert
                    cat_id = cat_name_to_id_r.get(v)
                    if cat_id is not None:
                        resolved["category_id"] = cat_id
                        current_cat = v
                    else:
                        resolved["category_id"] = None
                    continue
                if k == "value_id" and isinstance(v, str) and current_cat:
                    val_id = catval_to_id_r.get((current_cat, v))
                    resolved["value_id"] = val_id if val_id else None
                    continue
                if k == "value_ids" and isinstance(v, list) and current_cat:
                    val_ids = []
                    for vn in v:
                        vid = catval_to_id_r.get((current_cat, vn))
                        val_ids.append(vid if vid else None)
                    resolved["value_ids"] = val_ids
                    continue
                if isinstance(v, dict):
                    child = _resolve_expr_backup(v, current_cat)
                    resolved[k] = child
                    # Wenn das Kind eine category_id hat, aktualisiere current_cat
                    if isinstance(child, dict) and "category_id" in child and isinstance(child["category_id"], int):
                        for cn, cid in cat_name_to_id_r.items():
                            if cid == child["category_id"]:
                                current_cat = cn
                                break
                elif isinstance(v, list):
                    resolved[k] = [_resolve_expr_backup(item, current_cat) if isinstance(item, dict) else item for item in v]
                else:
                    resolved[k] = v
            return resolved

        def _has_none_ids(e) -> bool:
            if not isinstance(e, dict):
                return False
            if "category_id" in e and e["category_id"] is None:
                return True
            if "value_id" in e and e["value_id"] is None:
                return True
            if "value_ids" in e and isinstance(e["value_ids"], list) and None in e["value_ids"]:
                return True
            for v in e.values():
                if _has_none_ids(v):
                    return True
            return False

        for c_data in proj_data.constraints:
            expr_raw = c_data.expression
            if not isinstance(expr_raw, dict):
                continue
            expr_resolved = _resolve_expr_backup(expr_raw)
            has_invalid = _has_none_ids(expr_resolved)
            import json as json_mod_b
            c = models.Constraint(
                project_id=project.id,
                name=c_data.name,
                kind=c_data.kind,
                expression_json=json_mod_b.dumps(expr_resolved, ensure_ascii=False),
                is_valid=c_data.is_valid and not has_invalid,
            )
            db.add(c)

        # Orakel-Regeln (nach den Generierungen, damit die Herkunft der Ergebnisse verknuepft werden kann)
        oracle_ids: dict[str, int] = {}
        for r_data in proj_data.oracle_rules:
            result_cat_id = cat_name_to_id.get(r_data.result_category)
            if result_cat_id is None:
                continue  # Ergebniskategorie fehlt: Regel waere wirkungslos
            cond = _resolve_expr_backup(r_data.condition) if isinstance(r_data.condition, dict) else None
            rule = models.OracleRule(
                project_id=project.id,
                name=r_data.name,
                order_index=r_data.order_index,
                condition_json=json.dumps(cond, ensure_ascii=False) if cond is not None else None,
                result_category_id=result_cat_id,
                result_value=r_data.result_value,
                is_valid=r_data.is_valid and not (cond is not None and _has_none_ids(cond)),
            )
            db.add(rule)
            db.flush()
            oracle_ids.setdefault(r_data.name, rule.id)
        for tcval, rule_name in pending_sources:
            tcval.oracle_rule_id = oracle_ids.get(rule_name) if rule_name else None
        for gen, base_index in pending_bases:
            if base_index < len(restored_gens):
                gen.base_generation_id = restored_gens[base_index].id
        # Wertreferenzierung: Testfall-Werte mit den wiederhergestellten Kategorie-Werten verknuepfen
        value_references.link_generations(db, [g.id for g in restored_gens])
        if pending_snapshots:
            current = generation_snapshot.build(db, project.id)
            for gen, raw in pending_snapshots:
                try:
                    snap = json.loads(raw) if raw else None
                except ValueError:
                    snap = None
                if isinstance(snap, dict):
                    gen.model_snapshot = json.dumps(generation_snapshot.rebind(snap, current), ensure_ascii=False)
                else:
                    gen.model_hash = None      # ohne Schnappschuss kein verlaesslicher Vergleich

        restored += 1

    return restored


# ---------------------------------------------------------------------------
# ZIP-Aufbau (auch fuer die Sicherung vor einem Update)
# ---------------------------------------------------------------------------

ATTACHMENTS_PREFIX = "attachments/"


def build_backup_zip(db: Session, password: str | None = None) -> tuple[bytes, int]:
    """Sicherung als ZIP-Bytes; mit Passwort sind Daten und Anhaenge verschluesselt.

    Gibt (ZIP-Inhalt, Anzahl Projekte) zurueck.
    """
    blobs: dict[str, bytes] = {}
    data = _export_data(db, blobs)
    json_bytes = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        if password is None:
            zf.writestr("backup.json", json_bytes)
            for path, content in blobs.items():
                zf.writestr(path, content)
        else:
            salt = os.urandom(16)
            fernet = Fernet(_make_key(password, salt))
            zf.writestr("backup.json.enc", fernet.encrypt(json_bytes))
            zf.writestr("backup.salt", base64.b64encode(salt).decode())
            zf.writestr("README.txt", "Diese Sicherung ist verschluesselt.")
            for path, content in blobs.items():
                zf.writestr(path + ".enc", fernet.encrypt(content))
    return zip_buffer.getvalue(), len(data["projects"])


def _read_attachment_blobs(zf: zipfile.ZipFile, fernet=None) -> dict[str, bytes]:
    """Anhaenge aus dem ZIP lesen (bei verschluesselter Sicherung entschluesseln)."""
    blobs: dict[str, bytes] = {}
    for name in zf.namelist():
        if not name.startswith(ATTACHMENTS_PREFIX):
            continue
        if fernet is not None:
            if not name.endswith(".enc"):
                continue
            try:
                blobs[name[:-4]] = fernet.decrypt(zf.read(name))
            except InvalidToken:
                raise HTTPException(status_code=400, detail="Falsches Passwort oder beschadigte Datei") from None
        else:
            blobs[name] = zf.read(name)
    return blobs


def load_backup_zip(content: bytes, password: str | None, max_bytes: int) -> tuple[schemas.BackupSchema, dict[str, bytes]]:
    """Sicherungs-ZIP pruefen und lesen (Zip-Bomb-Schutz, optional entschluesseln, Schema pruefen).

    Wird auch fuer Projektarchive genutzt. Die Eintraege werden nur im Speicher gelesen, nie entpackt.
    """
    zip_buffer = io.BytesIO(content)
    try:
        with zipfile.ZipFile(zip_buffer, "r") as zf:
            # Zip-Bomb-Schutz: je Eintrag und insgesamt (Anhaenge duerfen die Sicherung groesser machen)
            infos = zf.infolist()
            total_limit = max_bytes * 20
            if len(infos) > 10_000 or sum(i.file_size for i in infos) > total_limit:
                raise HTTPException(status_code=413, detail="Die Sicherung ist entpackt zu gross")
            for info in infos:
                if info.file_size > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"Datei '{info.filename}' zu gross nach Entpacken."
                    )

            names = zf.namelist()
            if "backup.json.enc" in names:
                if not password:
                    raise HTTPException(
                        status_code=400,
                        detail="Passwort erforderlich"
                    )
                if not CRYPTO_AVAILABLE:
                    raise HTTPException(
                        status_code=501,
                        detail="Verschluesselung nicht verfuegbar"
                    )

                encrypted = zf.read("backup.json.enc")
                salt_b64 = zf.read("backup.salt").decode() if "backup.salt" in names else None
                salt = base64.b64decode(salt_b64) if salt_b64 else None
                json_bytes = _decrypt(encrypted, password, salt)
                blobs = _read_attachment_blobs(zf, Fernet(_make_key(password, salt or LEGACY_SALT)))
            elif "backup.json" in names:
                json_bytes = zf.read("backup.json")
                blobs = _read_attachment_blobs(zf)
            else:
                raise HTTPException(
                    status_code=400,
                    detail="Ungueltige Backup-Datei"
                )
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Keine gueltige ZIP-Datei") from None

    # JSON + Pydantic-Validierung
    try:
        data = json.loads(json_bytes)
    except json.JSONDecodeError as e:
        log.warning("backup_invalid_json", error=str(e))
        raise HTTPException(status_code=400, detail="Ungueltiges JSON in der Sicherung") from e

    try:
        backup = schemas.BackupSchema.model_validate(data)
    except Exception as e:
        # Validierungsdetails nur ins Log (sie enthalten Inhalte der Datei)
        log.warning("backup_invalid_format", error_type=type(e).__name__,
                    errors=getattr(e, "error_count", lambda: None)())
        raise HTTPException(status_code=400, detail="Ungueltiges Backup-Format") from e
    return backup, blobs


# ---------------------------------------------------------------------------
# GET /api/backup – Nur unverschlusselt, Passwort in URL -> 400
# ---------------------------------------------------------------------------

@router.get("")
def create_backup(
    password: str = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),  # Komplett-Sicherung nur fuer Admins
):
    """Backup aller Daten als ZIP herunterladen (unverschlusselt).

    B-12: Passwort in der URL wird abgewiesen (400).
    Nutze POST /api/backup mit JSON-Body fuer verschluesseltes Backup.
    """
    if password is not None:
        raise HTTPException(
            status_code=400,
            detail="Das Passwort darf nicht in der URL uebergeben werden. Nutze POST /api/backup mit JSON-Body."
        )

    content, projects_count = build_backup_zip(db)
    log.info("backup_created", projects_count=projects_count)
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=great_backup.zip"},
    )


# ---------------------------------------------------------------------------
# POST /api/backup – Verschlusseltes Backup
# ---------------------------------------------------------------------------

@router.post("")
def create_backup_encrypted(
    body: schemas.BackupPasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),  # Komplett-Sicherung nur fuer Admins
):
    """Verschluesseltes Backup aller Daten als ZIP herunterladen.

    B-12: Passwort kommt im JSON-Body an (nicht in der URL).
    Salt wird zufaellig generiert und in der ZIP gespeichert.
    """
    if not CRYPTO_AVAILABLE:
        raise HTTPException(
            status_code=501,
            detail="Verschluesselung nicht verfuegbar. Installiere 'cryptography'."
        )

    content, projects_count = build_backup_zip(db, body.password)
    log.info("encrypted_backup_created", projects_count=projects_count)
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=great_backup_encrypted.zip"},
    )


# ---------------------------------------------------------------------------
# POST /api/backup/restore – Robust, atomar, Passwort im Form
# ---------------------------------------------------------------------------

def _confirm_password(user: User, current_password: str | None) -> None:
    """Aktionen, die alle Daten ersetzen, bestaetigt der Admin mit seinem Anmeldepasswort."""
    if not current_password or not user.check_password(current_password):
        log.warning("backup_password_confirmation_failed", user_id=user.id)
        raise HTTPException(status_code=403,
                            detail="Bitte bestaetigen Sie die Aktion mit Ihrem aktuellen Passwort")


@router.post("/restore")
def restore_backup(
    file: UploadFile = File(...),
    password: str = Form(default=None),
    current_password: str = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
    request: Request = None,
):
    """Backup wiederherstellen.

    B-11: Groessenpruefung, Zip-Bomb-Schutz, atomarer Commit.
    B-12: Passwort im Form-Body (nicht in URL).
    Ersetzt alle Daten: nur mit Bestaetigung durch das Anmeldepasswort (current_password).
    """
    # B-12: Passwort in URL pruefen (auch bei multipart-Requests)
    if request and (request.query_params.get("password") or request.query_params.get("current_password")):
        raise HTTPException(
            status_code=400,
            detail="Das Passwort darf nicht in der URL uebergeben werden."
        )
    _confirm_password(current_user, current_password)

    # Groessenpruefung (dynamisch aus Config lesen, damit monkeypatch in Tests funktioniert)
    from app.config import GREAT_MAX_BACKUP_MB as MAX_MB
    max_bytes = MAX_MB * 1024 * 1024
    if file.size and file.size > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Datei zu gross. Maximum: {MAX_MB} MB."
        )

    content = file.file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Datei zu gross. Maximum: {MAX_MB} MB."
        )

    backup, blobs = load_backup_zip(content, password, max_bytes)

    # Atomarer Restore
    try:
        restored = _restore_data(db, backup, blobs)
        db.commit()
        log.info("backup_restored", projects_restored=restored)
        return {"status": "ok", "projects_restored": restored}
    except Exception as e:
        db.rollback()
        log.exception("restore_failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Restore fehlgeschlagen. Datenbank wurde nicht geaendert."
        ) from e


# ---------------------------------------------------------------------------
# POST /api/backup/reset – Unveraendert belassen
# ---------------------------------------------------------------------------

@router.post("/reset")
def reset_database(
    body: Optional[schemas.ConfirmPasswordRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """Setzt die komplette Datenbank auf den Standard-Startzustand zurueck.

    BLOCKER B2: Nur Admin darf die DB zuruecksetzen; Bestaetigung mit dem Anmeldepasswort.
    """
    _confirm_password(current_user, body.current_password if body else None)
    try:
        result = reset_database_state(db)
        log.info("database_reset", reset=result.get("reset"))
        return result
    except Exception as exc:
        log.exception("database_reset_failed", error=str(exc))
        raise HTTPException(status_code=500, detail="Datenbank konnte nicht zurueckgesetzt werden") from exc