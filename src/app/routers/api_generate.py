"""
routers/api_generate.py – G.R.E.A.T. REST-API für Testfall-Generierung und Export.
"""
from __future__ import annotations

import io
import csv
import json
import re
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..oracle import SOURCE_MANUAL, apply_to_generation
from ..database import get_db
from ..project_access import project_access
from ..auth_deps import require_api_capable, require_writer, require_scope
from ..api_types import DbId
from .. import generation_snapshot, models, schemas, value_references
from ..config import get_max_testcases, get_max_combinations, get_generation_timeout, get_max_tuples  # REQ-4018: konfigurierbare Obergrenze
from ..export_utils import ConcreteValues, escape_spreadsheet_value  # B-05, REQ-6007
from combinatorics.utils import compute_cartesian_size
from ..services import (
    load_categories_values,
    load_categories_values_weighted,
    load_result_categories,  # REQ-4016
    generate_cases,
    assignment_from_testcase,
    status_for_assignment,
    load_error_values,
    sort_testcases_error_last,
    calculate_generation_risk_summary,
    apply_business_rules,  # B-20/B-21
)
from combinatorics.risk_based import sort_by_risk_descending
from core.rules.rule_engine import RuleEngine, CombineRule, ConstraintRule

# REQ-6005 Slice 3: Uebersetzte Spaltenkoepfe fuer Exporte
_EXPORT_HEADERS = {
    "de": {
        "testCase": "Testfall",
        "testCaseId": "TC-ID",
        "generationId": "Generierungs-ID",
        "strategy": "Strategie",
        "errorValue": "Fehlerwert",
        "yes": "JA",
        "no": "NEIN",
    },
    "en": {
        "testCase": "Test case",
        "testCaseId": "TC-ID",
        "generationId": "Generation ID",
        "strategy": "Strategy",
        "errorValue": "Error Value",
        "yes": "YES",
        "no": "NO",
    },
}

def _get_export_headers(lang: str = "de") -> dict:
    """Returns translated export column headers for the given language."""
    return _EXPORT_HEADERS.get(lang, _EXPORT_HEADERS["de"])

router = APIRouter(tags=["API"], dependencies=[Depends(require_api_capable), Depends(project_access)])



def build_rule_engine_with_report(db: Session, pid: int) -> tuple[RuleEngine, list[str]]:
    """REQ-3005/REQ-3040/REQ-6001: Regel-Engine aus Projektregeln + Constraints aufbauen.

    BUG R-05: Liefert zusaetzlich Warnungen fuer Constraints, die NICHT angewendet
    werden (als ungueltig markiert oder nicht auswertbar), statt sie nur zu loggen.
    """
    import logging
    log = logging.getLogger("great.api")

    db_rules = db.query(models.Rule).filter(models.Rule.project_id == pid).all()
    categories = db.query(models.Category).filter(models.Category.project_id == pid).all()
    cat_name_by_id = {c.id: c.name for c in categories}
    all_values = db.query(models.Value).filter(
        models.Value.category_id.in_(cat_name_by_id.keys())
    ).all()

    from ..hierarchy import ValueTree
    tree = ValueTree(db, pid)  # REQ-6016: Oberwerte stehen fuer ihre Blattklassen
    engine_rules = []
    skipped: list[str] = []
    for r in db_rules:
        ic = cat_name_by_id.get(r.if_category_id, "")
        tc_name = cat_name_by_id.get(r.then_category_id, "")
        if r.type == "combine" and not json.loads(r.then_values_json or "[]"):
            engine_rules.append(CombineRule(ic, r.if_value, tc_name, []))
            continue
        engine_rules.extend(tree.engine_rules(r, ic, tc_name))

    # REQ-6001: Constraints als ConstraintRule
    cat_map: dict[str, int] = {name: cid for cid, name in cat_name_by_id.items()}
    val_map: dict[tuple[int, str], int] = {(v.category_id, v.value): v.id for v in all_values}
    from ..constraints.references import invalid_references
    for c in (db.query(models.Constraint)
              .filter(models.Constraint.project_id == pid)
              .order_by(models.Constraint.name, models.Constraint.id)):
        if not c.is_valid:
            skipped.append(f"Constraint '{c.name}' ist ungueltig (verweist auf geloeschte Kategorie "
                           "oder geloeschten Wert) und wurde nicht angewendet.")
            continue
        try:
            expression = json.loads(c.expression_json)
            problems = invalid_references(db, pid, expression)
            if problems:
                raise ValueError("; ".join(problems))
            engine_rules.append(ConstraintRule(expression=tree.expand_expression(expression),
                                               category_map=cat_map, value_map=val_map))
        except Exception as e:  # noqa: BLE001 - jedes Problem wird dem Nutzer gemeldet
            log.warning("Skipping invalid constraint id=%d: %s", c.id, e)
            skipped.append(f"Constraint '{c.name}' ist nicht auswertbar und wurde nicht angewendet.")

    return RuleEngine(engine_rules), skipped


def _export_lang(default: str):
    """Exportsprache: ?lang=de|en, sonst Accept-Language (Sprache der Oberflaeche), sonst default.

    Restbefund 9b: Exportspalten erschienen bisher immer deutsch, weil die Oberflaeche
    fuer CSV/XLSX/JSON kein lang mitschickt.
    """
    def dependency(
        request: Request,
        lang: Optional[str] = Query(None, description="Sprache (de/en); ohne Angabe gilt Accept-Language"),
    ) -> str:
        if lang in ("de", "en"):
            return lang
        if request.headers.get("accept-language"):
            from ..i18n.server_messages import detect_language
            return detect_language(request.headers.get("accept-language"))
        return default
    return dependency


class TestcaseCheckRequest(schemas.BaseModel):
    """REQ-6006 / BUG C-19: (Teil-)Belegung {Kategorie: Wert}."""
    assignment: dict


@router.post("/projects/{pid}/testcases/check")
def check_testcase(pid: DbId, payload: TestcaseCheckRequest, db: Session = Depends(get_db)):
    """REQ-6006 / BUG C-19: Prueft einen manuellen Testfall gegen Regeln und Constraints.

    Liefert die verletzten Regeln/Constraints (sicher verletzt, auch bei Teilbelegung)
    und ob sich die Belegung noch zu einem gueltigen Testfall vervollstaendigen laesst.
    """
    from combinatorics.feasibility import FeasibilityChecker
    from ..services import load_categories_values

    project = db.get(models.Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    assignment = {str(k): str(v) for k, v in payload.assignment.items() if v not in (None, "")}
    catmap = load_categories_values(db, pid)
    unknown = [f"{c}={v}" for c, v in assignment.items() if v not in catmap.get(c, [])]
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unbekannte Kategorie oder unbekannter Wert: {', '.join(unknown)}")

    from ..hierarchy import ValueTree
    tree = ValueTree(db, pid)  # REQ-6016: Oberwert in einer Regel = eine seiner Blattklassen
    violations: list[str] = []
    names = {c.id: c.name for c in db.query(models.Category).filter(models.Category.project_id == pid)}
    for r in db.query(models.Rule).filter(models.Rule.project_id == pid).order_by(models.Rule.id):
        ic, tc = names.get(r.if_category_id), names.get(r.then_category_id)
        if not tree.matches(ic, r.if_value, assignment.get(ic)) or tc not in assignment:
            continue
        if r.type == "exclude" and tree.matches(tc, r.then_value, assignment[tc]):
            violations.append(f"Regel: {ic}={r.if_value} schliesst {tc}={r.then_value} aus")
        elif r.type == "dependency" and not tree.matches(tc, r.then_value, assignment[tc]):
            violations.append(f"Regel: {ic}={r.if_value} verlangt {tc}={r.then_value}")
        elif r.type == "combine" and not any(tree.matches(tc, v, assignment[tc])
                                             for v in json.loads(r.then_values_json or "[]")):
            violations.append(f"Regel: {ic}={r.if_value} erlaubt fuer {tc} nur bestimmte Werte")

    cat_map = {name: cid for cid, name in names.items()}
    val_map = {(v.category_id, v.value): v.id for v in db.query(models.Value).filter(
        models.Value.category_id.in_(cat_map.values()))}
    for c in (db.query(models.Constraint)
              .filter(models.Constraint.project_id == pid, models.Constraint.is_valid.is_(True))
              .order_by(models.Constraint.name)):
        rule = ConstraintRule(expression=tree.expand_expression(json.loads(c.expression_json)),
                              category_map=cat_map, value_map=val_map)
        if rule.is_violated(assignment):
            violations.append(f"Constraint: {c.name}")

    engine, _ = build_rule_engine_with_report(db, pid)
    completable = False
    if not violations:
        # Zeitlimit wie bei der Generierung; bei Ueberschreitung konservativ "vervollstaendigbar"
        # (wie beim erschoepften Suchbudget: nichts wird faelschlich als unmoeglich gemeldet)
        import time as _time
        from combinatorics.budget import BudgetExceeded, time_budget
        try:
            with time_budget(_time.time() + get_generation_timeout()):
                completable = FeasibilityChecker(catmap, engine).is_feasible(assignment)
        except BudgetExceeded:
            completable = True
    return {"valid": not violations, "completable": completable, "violations": violations}


def generation_params(payload: schemas.GenerateRequest) -> dict:
    """Angeforderte Parameter einer Generierung, wie sie gespeichert und wieder abgespielt werden.

    t_strength nur bei T-Wise, testcase_count nur bei Risikobasiert (sonst ohne Wirkung).
    """
    params = {
        "strategy": payload.strategy,
        "apply_rules": payload.apply_rules,
        "single_error": payload.single_error,
        "limit": payload.limit,
        "t_strength": payload.t_strength if payload.strategy == "t_wise" else None,
        "testcase_count": payload.testcase_count if payload.strategy == "risk_based" else None,
        "seed_set_id": payload.seed_set_id,
        "seeds": payload.seeds,
    }
    return {k: v for k, v in params.items() if v is not None}


def _build_rule_engine(db: Session, pid: int) -> RuleEngine:
    """Regel-Engine ohne Bericht (siehe build_rule_engine_with_report)."""
    return build_rule_engine_with_report(db, pid)[0]

def _timeout_error(timeout) -> HTTPException:
    """BUG B-03 / N-03: Einheitliche Antwort bei ueberschrittenem Zeitbudget (422 + Code)."""
    return HTTPException(
        status_code=422,
        detail={
            "code": "generation_timeout",
            "detail": f"Die Generierung hat das Zeitlimit von {timeout} s ueberschritten. Bitte Modell verkleinern oder andere Strategie waehlen.",
        },
    )


@router.get("/projects/{pid}/risk-distribution")
def risk_distribution(pid: DbId, count: Optional[int] = Query(None, ge=1, le=100000), db: Session = Depends(get_db)):
    """Verteilung der risikobasierten Generierung: Anteil je Kategorie und Wert, Vorschlag fuer
    die Anzahl Testfaelle und Fokus-Testfaelle je Wert (fuer die angegebene oder vorgeschlagene Anzahl)."""
    from combinatorics.risk_based import allocate, risk_shares, suggested_count
    from ..services import load_categories_values, load_risk_model

    if db.get(models.Project, pid) is None:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")
    weighted, category_weights = load_risk_model(db, pid, load_categories_values(db, pid))
    weighted = {c: v for c, v in weighted.items() if v}
    shares = risk_shares(weighted, category_weights)
    suggestion = suggested_count(shares)
    effective = max(count or suggestion, len(shares))
    quota = allocate(shares, effective) if shares else {}
    return {
        "suggested_count": suggestion,
        "count": effective if shares else 0,
        "categories": [
            {"name": c, "weight": category_weights.get(c, 1),
             "share": round(sum(shares[(c, v)] for v, _ in vals), 6)}
            for c, vals in weighted.items()
        ],
        "values": [
            {"category": c, "value": v, "weight": w, "share": round(shares[(c, v)], 6), "focus": quota.get((c, v), 0)}
            for c, vals in weighted.items() for v, w in vals
        ],
    }


@router.post("/projects/{pid}/generate", response_model=schemas.GenerateResponse, dependencies=[Depends(require_writer), Depends(require_scope("generate"))])
def generate(
    pid: DbId,
    payload: schemas.GenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
    export: Optional[str] = Query(None, description="REQ-6012: Ergebnis direkt in diesem Exportformat liefern"),
    persist: bool = Query(True, description="REQ-6012: false = Generierung nicht dauerhaft speichern (nur mit export)"),
    lang: str = Depends(_export_lang("de")),
    current_user=Depends(require_writer),
):
    import time as _time

    project = db.get(models.Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    # BUG A-09: Komfort-Endpunkt – Parameter vor der Generierung pruefen
    if export is not None:
        if export not in _GENERATE_EXPORT_FORMATS and get_exporter(export) is None:
            raise HTTPException(status_code=422, detail={
                "code": "invalid_export_format", "detail": "Unbekanntes Exportformat"})
        api_auth = getattr(request.state, "api_token_auth", None)
        if api_auth and not api_auth[1].has_scope("export"):
            raise HTTPException(status_code=403, detail="API-Token hat nicht den erforderlichen Scope: export",
                                headers={"X-Error-Code": "insufficient_scope"})
    elif not persist:
        raise HTTPException(status_code=422, detail={
            "code": "persist_requires_export",
            "detail": "persist=false ist nur zusammen mit export moeglich"})

    # limit Validation via Pydantic (ge=1, le=100000) – kein manueller Check mehr

    # BUG B-04: Duplikate vor Generierung pruefen
    from collections import Counter
    all_cats = (
        db.query(models.Category)
        .filter(models.Category.project_id == pid)
        .all()
    )
    cat_names = [c.name.casefold() for c in all_cats]
    duplicates = [name for name, count in Counter(cat_names).items() if count > 1]
    if duplicates:
        raise HTTPException(status_code=409, detail=f"Doppelte Kategorienamen: {', '.join(duplicates)}. Bitte umbenennen.")

    catmap = load_categories_values(db, pid)
    if not catmap:
        raise HTTPException(status_code=400, detail="Projekt muss Kategorien und Werte enthalten.")
    empty = [name for name, vals in catmap.items() if len(vals) == 0]
    if empty:
        # Betroffene Kategorien nennen, damit sie sich auch in grossen Modellen finden lassen
        raise HTTPException(status_code=400, detail={
            "code": "category_without_values", "categories": empty,
            "detail": f"Diese Kategorien haben keine Werte: {', '.join(empty)}. "
                      "Bitte Werte ergaenzen oder die Kategorien loeschen."})

    # Groessenpruefung vor Generierung
    cat_count = len(catmap)
    total_possible = compute_cartesian_size(catmap)

    # t_strength: field_validator konvertiert None->2, aber bei HTTP-Requests
    # kann das nicht funktionieren; hier expliziter Fallback
    t_strength = payload.t_strength if payload.t_strength is not None else 2

    # Fuer 'all' oder t_wise mit t >= cat_count: kartesisches Produkt-Prüfung
    effective_strategy = payload.strategy
    # t_strength > cat_count gilt nur fuer pairwise/orthogonal (nicht fuer t_wise, da t>=cat_count -> cartesian)
    # "orthogonal": veralteter Alias fuer pairwise, nicht entfernen
    if effective_strategy in ("pairwise", "orthogonal") and t_strength > cat_count:
        raise HTTPException(
            status_code=422,
            detail=f"t_strength ({t_strength}) ueberschreitet Anzahl Kategorien ({cat_count}).",
        )

    if effective_strategy == "all" or (effective_strategy == "t_wise" and t_strength >= cat_count):
        max_comb = get_max_combinations()
        if total_possible > max_comb:
            # BUG N-03: 422 mit stabilem Code statt 409 (409 ist fuer Konflikte reserviert)
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "too_many_combinations",
                    "detail": f"Kartesisches Produkt ({total_possible}) ueberschreitet GREAT_MAX_COMBINATIONS ({max_comb}). Strategie oder Kategorien reduzieren.",
                },
            )

    # BUG B-03: Groessenpruefung auch fuer t-Tupel (T-Wise/Pairwise), bevor gerechnet wird.
    # Begrenzt Laufzeit und Speicher (Abdeckungsziel wird als Tupelmenge aufgebaut).
    if effective_strategy in ("t_wise", "pairwise", "orthogonal"):
        from combinatorics.budget import count_t_tuples
        t_eff = 2 if effective_strategy != "t_wise" else t_strength
        if t_eff < cat_count:
            n_tuples = count_t_tuples(catmap, t_eff)
            max_tuples = get_max_tuples()
            if n_tuples > max_tuples:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "code": "too_many_combinations",
                        "detail": f"Zu viele {t_eff}-Tupel ({n_tuples}) fuer Staerke {t_eff}. Maximal erlaubt: {max_tuples} (GREAT_MAX_TUPLES). Bitte Staerke oder Werte reduzieren.",
                    },
                )

    # Timeout (deadline wird direkt an generate_cases() weitergegeben)
    timeout = get_generation_timeout()
    deadline = _time.time() + timeout

    # BUG B-03: Zeitbudget gilt fuer die gesamte Generierung inkl. Seeds und Regelanwendung.
    from combinatorics.budget import BudgetExceeded, time_budget
    try:
        with time_budget(deadline):
            # REQ-3005/REQ-3040: Regeln VOR der Generierung an die Strategien uebergeben
            rule_engine = None
            skipped_constraints: list[str] = []
            if payload.apply_rules:
                # BUG R-05: nicht angewendete Constraints werden gemeldet
                rule_engine, skipped_constraints = build_rule_engine_with_report(db, pid)

            # REQ-6009: Seed-Generierung oder normale Generierung
            seeds_count = 0
            supplemented_count = 0
            coverage_before = 0.0
            coverage_after = 0.0
            warnings: list[str] = list(skipped_constraints)
            if payload.strategy == "t_wise" and t_strength > cat_count:
                # Mehr als alle Kategorien laesst sich nicht kombinieren: es entstehen alle Kombinationen
                warnings.append(f"Die t-Staerke {t_strength} ist groesser als die Anzahl der Kategorien ({cat_count}); "
                                f"erzeugt wurden alle Kombinationen (entspricht t = {cat_count}).")
            from ..services import hierarchy_default_warnings
            warnings.extend(hierarchy_default_warnings(db, pid))  # REQ-6016
            rule_count = len(db.query(models.Rule).filter(models.Rule.project_id == pid).all())
            single_error = False

            if payload.seed_set_id or payload.seeds:
                # Seed-Generierung
                from ..services_seed import generate_with_seeds

                try:
                    cases, report, seed_warnings = generate_with_seeds(
                        db, pid, payload.seed_set_id, payload.seeds,
                        payload.strategy, t_strength, rule_engine, deadline,
                    )
                except ValueError as e:  # BUG K-11: unbekannte Strategie
                    raise HTTPException(status_code=422, detail={"code": "invalid_strategy", "detail": str(e)}) from e
                warnings.extend(seed_warnings)
                seeds_count = report.seeds_count
                supplemented_count = report.supplemented_count
                coverage_before = report.coverage_before
                coverage_after = report.coverage_after
            else:
                # Normale Generierung
                from ..services import load_error_values_by_category, load_default_values
                from ..single_error import build_error_cases, split_errors
                valid_map, error_map = split_errors(catmap, load_error_values_by_category(db, pid))
                single_error = bool(payload.single_error and error_map)
                cases = generate_cases(
                    valid_map if single_error else catmap, payload.strategy, db=db, project_id=pid,
                    t_strength=t_strength, rule_engine=rule_engine, deadline=deadline,
                    risk_count=payload.testcase_count,
                )
                # Lineare Expansion und MC/DC: Basistestfall merken (bleibt nach dem Sortieren TF_1)
                linear_base = None
                if payload.strategy in ("linear", "mcdc"):
                    from ..services import linear_base_warnings, load_value_risk_weights
                    linear_base = dict(cases[0]) if cases else None
                    warnings.extend(linear_base_warnings(
                        catmap, load_default_values(db, pid), load_error_values_by_category(db, pid), linear_base,
                        load_value_risk_weights(db, pid),
                        method="Lineare Expansion" if payload.strategy == "linear" else "MC/DC"))
                if single_error:
                    # Je Fehlerwert ein eigener Testfall; Each Choice: zuletzt alle Fehlerwerte zusammen
                    cases, error_warnings = build_error_cases(
                        cases, valid_map, error_map, defaults=load_default_values(db, pid),
                        rule_engine=rule_engine, combined=payload.strategy == "each",
                    )
                    warnings.extend(error_warnings)

                # Nach Generierung pruefen, ob Timeout erreicht wurde
                if _time.time() > deadline:
                    raise _timeout_error(timeout)

                # B-20/B-21: Regeln anwenden
                if payload.apply_rules:
                    cases, unreachable_warnings = apply_business_rules(pid, cases, db, catmap=catmap)
                    warnings.extend(unreachable_warnings)
                else:
                    # Auch logische Constraints werden ohne apply_rules nicht angewendet
                    constraint_count = db.query(models.Constraint).filter(
                        models.Constraint.project_id == pid,
                        models.Constraint.is_valid.is_(True),
                    ).count()
                    parts = []
                    if rule_count > 0:
                        parts.append(f"{rule_count} {'Regeln' if rule_count > 1 else 'Regel'}")
                    if constraint_count > 0:
                        parts.append(f"{constraint_count} {'Constraints' if constraint_count > 1 else 'Constraint'}")
                    if parts:
                        warnings.append(f"Das Projekt hat {' und '.join(parts)}, sie wurden nicht angewendet (apply_rules=false).")

                # MC/DC: Werte ohne Unabhaengigkeitspaar melden (Regeln verbieten jedes Umfeld)
                if payload.strategy == "mcdc" and payload.apply_rules:
                    from combinatorics.mcdc import values_without_pair
                    for cat, val in values_without_pair(valid_map if single_error else catmap, cases):
                        warnings.append(
                            f"MC/DC: Fuer Wert '{val}' ({cat}) gibt es unter den Regeln kein Testfallpaar, "
                            "das sich nur in dieser Kategorie unterscheidet.")

                # REQ-3034: Risiko-Sortierung
                category_risk_map = load_categories_values_weighted(db, pid)
                cases = sort_by_risk_descending(cases, category_risk_map)

                # BUG-5/REQ-3018: Fehlerwert-Sortierung
                error_values = load_error_values(db, pid)
                cases = sort_testcases_error_last(cases, error_values)
                if single_error:
                    from ..single_error import move_combined_last
                    cases = move_combined_last(cases, error_map)
                # Base Choice: der Basistestfall ist die Referenz und bleibt vorn
                from ..services import keep_base_first
                cases = keep_base_first(cases, linear_base)
    except BudgetExceeded:
        raise _timeout_error(timeout) from None

    # REQ-4018: Maximale Anzahl Testfaelle respektieren; ein Limit im Request darf die
    # konfigurierte Obergrenze (GREAT_MAX_TESTCASES) nur unterschreiten.
    max_testcases = get_max_testcases()
    effective_limit = min(payload.limit, max_testcases) if payload.limit is not None else max_testcases
    if payload.limit is not None and payload.limit > max_testcases:
        warnings.append(f"Das Limit {payload.limit} ueberschreitet die Obergrenze GREAT_MAX_TESTCASES; "
                        f"es gilt {max_testcases}.")
    truncated = len(cases) > effective_limit
    seed_cases = [c for c in cases if c.get("origin") == "seed"]
    if seed_cases:
        # BUG K-12: Seeds sind Pflicht-Testfaelle und werden nie still abgeschnitten;
        # das Limit begrenzt nur die Ergaenzung.
        others = [c for c in cases if c.get("origin") != "seed"]
        keep = max(0, effective_limit - len(seed_cases))
        if len(seed_cases) > effective_limit:
            warnings.append(
                f"Limit {effective_limit} ist kleiner als die Anzahl der Seeds ({len(seed_cases)}). "
                "Alle Seeds wurden uebernommen, es wurde nichts ergaenzt.")
        elif len(others) > keep:
            warnings.append(
                f"Limit {effective_limit}: {len(others) - keep} ergaenzte Testfaelle wurden nicht uebernommen; "
                "die Abdeckung ist daher unvollstaendig.")
        kept = {id(c) for c in others[:keep]}
        cases = [c for c in cases if c.get("origin") == "seed" or id(c) in kept]
    else:
        cases = cases[:effective_limit]

    gen = models.Generation(
        project_id=pid,
        strategy=payload.strategy,
        seed_set_id=payload.seed_set_id,  # REQ-6009
        t_strength=t_strength if payload.strategy == "t_wise" else None,
        single_error=single_error,
        params_json=json.dumps(generation_params(payload), ensure_ascii=False),
        created_by=getattr(current_user, "id", None),
    )
    generation_snapshot.stamp(db, gen)
    db.add(gen)
    db.flush()

    categories = (
        db.query(models.Category)
        .filter(models.Category.project_id == pid)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )

    for idx, assignment in enumerate(cases, start=1):
        origin = assignment.get("origin")  # REQ-6009
        tc = models.TestCase(
            generation_id=gen.id,
            name=f"TC_{idx}",
            origin=origin,  # REQ-6009: "seed" | "supplemented" | "generated"
        )
        db.add(tc)
        db.flush()

        persisted_assignment = {
            k: v for k, v in assignment.items() if k != "origin"
        }
        for cat in categories:
            if cat.is_result and cat.name not in persisted_assignment:
                persisted_assignment[cat.name] = ""

        for cat in categories:
            if cat.name not in persisted_assignment:
                continue
            db.add(
                models.TestCaseValue(
                    testcase_id=tc.id,
                    category_id=cat.id,
                    category_name=cat.name,  # B-18: Schnappschuss
                    value=persisted_assignment[cat.name],
                )
            )

    # Orakel-Regeln: Ergebniskategorien aus den Regeln fuellen (unabhaengig von apply_rules)
    db.flush()
    db.refresh(gen)
    apply_to_generation(db, gen)
    value_references.link_generations(db, [gen.id])
    if export is None or persist:
        # Abdeckung einmal beim Anlegen berechnen und speichern
        from .api_coverage import store_generation_coverage
        store_generation_coverage(db, gen)

    if export is not None:
        # BUG A-09: Export aus derselben Sitzung; bei persist=false wird alles verworfen.
        db.flush()
        response = _export_generation(db, gen.id, export, lang)
        if persist:
            db.commit()
        else:
            db.rollback()
        return response

    db.commit()

    return schemas.GenerateResponse(
        generation_id=gen.id,
        count=len(cases),
        total_possible=total_possible,
        truncated=truncated,
        rules_applied=payload.apply_rules,
        rule_count=rule_count,
        warnings=warnings,
        seeds_count=seeds_count,
        supplemented_count=supplemented_count,
        coverage_before=coverage_before,
        coverage_after=coverage_after,
    )


def _delta_changes(tc: models.TestCase) -> list:
    if not tc.delta_json:
        return []
    try:
        data = json.loads(tc.delta_json)
    except ValueError:
        return []
    return data if isinstance(data, list) else []


@router.post("/generations/{gid}/regenerate", status_code=201,
             dependencies=[Depends(require_writer), Depends(require_scope("generate"))])
def regenerate_stable(gid: DbId, db: Session = Depends(get_db), current_user=Depends(require_writer)) -> dict:
    """Stabile Neugenerierung: neue Generierung auf Basis dieser; Testfaelle behalten ihre Namen.

    Antwort: generation_id, counts {unchanged, changed, new, removed}, warnings.
    """
    import time as _time
    from combinatorics.budget import BudgetExceeded, time_budget
    from ..stable_regeneration import regenerate
    base = db.get(models.Generation, gid)
    if base is None:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")
    timeout = get_generation_timeout()
    deadline = _time.time() + timeout
    try:
        with time_budget(deadline):
            result = regenerate(db, base, getattr(current_user, "id", None), deadline)
    except BudgetExceeded:
        db.rollback()
        raise _timeout_error(timeout) from None
    db.commit()
    return result


_DELTA_WORDS = {
    "de": {"status": "Status", "testCase": "Testfall", "changes": "Aenderungen",
           "unchanged": "unveraendert", "changed": "geaendert", "new": "neu", "removed": "entfallen",
           "renamed": "umbenannt", "value_removed": "Wert entfernt", "category_new": "neue Kategorie",
           "category_removed": "Kategorie entfernt", "rule": "Regel", "not_repairable": "nicht reparierbar",
           "duplicate": "doppelt"},
    "en": {"status": "Status", "testCase": "Test case", "changes": "Changes",
           "unchanged": "unchanged", "changed": "changed", "new": "new", "removed": "removed",
           "renamed": "renamed", "value_removed": "value removed", "category_new": "new category",
           "category_removed": "category removed", "rule": "rule", "not_repairable": "not repairable",
           "duplicate": "duplicate"},
}


def _delta_data(db: Session, gen: models.Generation) -> dict:
    from ..stable_regeneration import delta as stored_delta
    from .api_projects import _generation_display_name
    data = stored_delta(gen)
    if data is None:
        raise HTTPException(status_code=404, detail={
            "code": "no_delta", "detail": "Diese Generierung ist keine stabile Neugenerierung."})
    base = db.get(models.Generation, gen.base_generation_id) if gen.base_generation_id else None
    return {"generation_id": gen.id, "base_generation_id": gen.base_generation_id,
            "base_generation_name": _generation_display_name(base) if base else None,
            "counts": data.get("counts", {}), "removed": data.get("removed", [])}


@router.get("/generations/{gid}/delta")
def generation_delta(gid: DbId, db: Session = Depends(get_db)) -> dict:
    """Delta einer stabil neu generierten Generierung zur Basis: Zahlen und entfallene Testfaelle."""
    gen = db.get(models.Generation, gid)
    if gen is None:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")
    return _delta_data(db, gen)


@router.get("/generations/{gid}/delta/export")
def export_generation_delta(
    gid: DbId,
    format: str = Query("csv", pattern="^(csv|json)$"),
    scope: str = Query("delta", pattern="^(delta|all)$",
                       description="delta = nur neue, geaenderte und entfallene Testfaelle; all = alle"),
    lang: str = Depends(_export_lang("de")),
    db: Session = Depends(get_db),
):
    """Testfaelle mit Status (unveraendert/geaendert/neu/entfallen) fuer den Abgleich im Testmanagement."""
    gen = db.get(models.Generation, gid)
    if gen is None:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")
    data = _delta_data(db, gen)
    words = _DELTA_WORDS["en" if lang == "en" else "de"]
    cats = (db.query(models.Category).filter(models.Category.project_id == gen.project_id)
            .order_by(models.Category.order_index, models.Category.id).all())
    headers = [c.name for c in cats]
    rows: list = []
    for tc in (db.query(models.TestCase).filter(models.TestCase.generation_id == gid)
               .order_by(models.TestCase.id)):
        status = tc.delta_status or "unchanged"
        if scope == "delta" and status == "unchanged":
            continue
        values = {r.category_name or "": r.value for r in tc.values}
        for r in tc.values:
            if r.category_id is not None:
                values[next((c.name for c in cats if c.id == r.category_id), r.category_name or "")] = r.value
        rows.append({"status": status, "name": tc.name, "values": values, "changes": _delta_changes(tc)})
    for item in data["removed"]:
        rows.append({"status": "removed", "name": item.get("name", ""), "values": item.get("values", {}),
                     "changes": [], "reason": item.get("reason")})
    base_name = re.sub(r"[^\w.-]+", "_", gen.name or f"generation_{gid}")
    if format == "json":
        payload = {**data, "scope": scope, "testcases": rows}
        return Response(content=json.dumps(payload, ensure_ascii=False, indent=2),
                        media_type="application/json; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{base_name}_delta.json"'})

    def describe(row: dict) -> str:
        if row["status"] == "removed":
            return words.get(row.get("reason") or "", row.get("reason") or "")
        return "; ".join(f"{c.get('category')}: {c.get('old') or '–'} → {c.get('new') or '–'} "
                         f"({words.get(c.get('reason') or '', c.get('reason') or '')})" for c in row["changes"])

    out = io.StringIO(newline="")
    writer = csv.writer(out, delimiter=";", lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    writer.writerow([escape_spreadsheet_value(h) for h in
                     [words["status"], words["testCase"], *headers, words["changes"]]])
    concrete = ConcreteValues()
    for row in rows:
        writer.writerow([words[row["status"]], escape_spreadsheet_value(row["name"]),
                         *[escape_spreadsheet_value(concrete.value(row["values"].get(h, ""))) for h in headers],
                         escape_spreadsheet_value(describe(row))])
    return Response(content=("\ufeff" + out.getvalue()).encode("utf-8"),
                    media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{base_name}_delta.csv"'})


@router.get("/generations/{gid}/testcases", response_model=schemas.TestcasesResponse)
def get_testcases(gid: int, db: Session = Depends(get_db)):
    """REQ-3050 + REQ-3051: Testfälle mit risk_coverage + risk_summary."""
    gen = db.get(models.Generation, gid)
    if gen is None:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")

    categories = (
        db.query(models.Category)
        .filter(models.Category.project_id == gen.project_id)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    name_by_id = {c.id: c.name for c in categories}

    # REQ-3050: risk_weight-Map laden (value_string -> risk_weight)
    all_values = (
        db.query(models.Value)
        .join(models.Category)
        .filter(models.Category.project_id == gen.project_id)
        .all()
    )
    from ..hierarchy import ValueTree
    tree = ValueTree(db, gen.project_id)  # REQ-6016: wirksames Gewicht (max. mit Oberwerten)
    value_risk_map = {v.value: tree.risk(v.id) for v in all_values}

    testcases = (
        db.query(models.TestCase)
        .filter(models.TestCase.generation_id == gid)
        .order_by(models.TestCase.id)
        .all()
    )

    # REQ-3063: Fehlerwerte laden für Markierung
    error_values = load_error_values(db, gen.project_id)

    result_categories = load_result_categories(db, gen.project_id)

    # Alle Werte der Generierung in einer Abfrage (frueher eine je Testfall)
    values_by_tc: dict[int, list] = {}
    for value_row in (
        db.query(models.TestCaseValue)
        .join(models.TestCase, models.TestCase.id == models.TestCaseValue.testcase_id)
        .filter(models.TestCase.generation_id == gid)
        .order_by(models.TestCaseValue.id)
    ):
        values_by_tc.setdefault(value_row.testcase_id, []).append(value_row)

    # Orakel-Regeln: Herkunft der Ergebniswerte (Regelname fuer die Anzeige)
    oracle_names = {
        r.id: r.name for r in db.query(models.OracleRule.id, models.OracleRule.name)
        .filter(models.OracleRule.project_id == gen.project_id)
    }

    out: List[dict] = []
    for tc in testcases:
        vals = values_by_tc.get(tc.id, [])
        result_sources: dict = {}
        assignments = {category.name: "" for category in categories}
        # B-18: Der gespeicherte Name zaehlt nur fuer GELOESCHTE Kategorien. Eine umbenannte
        # Kategorie ist ueber category_id weiter zugeordnet und erhaelt keine zweite Spalte
        # (frueher: {"Eingabe-neu": "x", "Eingabe": ""}).
        for value_row in vals:
            if value_row.category_id not in name_by_id and value_row.category_name:
                assignments.setdefault(value_row.category_name, "")

        for value_row in vals:
            cat_name = name_by_id.get(value_row.category_id)
            if cat_name is None and value_row.category_name:
                cat_name = value_row.category_name  # B-18: geloeschte Kategorie -> gespeicherter Name
            elif cat_name is None:
                cat_name = f"cat#{value_row.category_id}"  # Fallback wenn beides NULL
            assignments[cat_name] = value_row.value
            if value_row.source and value_row.value:
                result_sources[cat_name] = {
                    "source": value_row.source,
                    "rule_name": oracle_names.get(value_row.oracle_rule_id),
                }
        has_error = any(v in error_values for v in assignments.values() if v)  # REQ-4016: Ignoriere leere Werte
        
        # REQ-3050: Risikoabdeckung berechnen (Summe der risk_weight, leere Werte = 0)
        risk_coverage = sum(value_risk_map.get(val, 0) if val else 0 for val in assignments.values())
        
        out.append({
            "id": tc.id,
            "name": tc.name,
            "assignments": assignments,
            "has_error_value": has_error,
            "risk_coverage": float(risk_coverage),
            "origin": tc.origin,  # REQ-6009
            "filled_categories": [],
            "last_modified_at": tc.last_modified_at,  # REQ-4024
            "last_modified_by_name": tc.last_modified_by_name,
            "result_sources": result_sources,
            "delta_status": tc.delta_status,
            "delta_changes": _delta_changes(tc),
        })

    # Restbefund 9c: Aufgefuellte Felder von Seeds kennzeichnen. Jeder Seed-Testfall wird dem
    # ersten passenden Seed des Satzes zugeordnet; dessen leere Felder hat die Generierung belegt.
    if gen.seed_set_id:
        seed_cases = (
            db.query(models.SeedCase)
            .filter(models.SeedCase.seed_set_id == gen.seed_set_id)
            .order_by(models.SeedCase.order_index, models.SeedCase.id)
            .all()
        )
        open_seeds = [json.loads(sc.assignment_json or "{}") for sc in seed_cases]
        for item in out:
            if item["origin"] != "seed":
                continue
            for idx, seed in enumerate(open_seeds):
                if all(v is None or item["assignments"].get(k) == v for k, v in seed.items()):
                    item["filled_categories"] = [k for k, v in seed.items() if v is None]
                    open_seeds.pop(idx)
                    break

    # REQ-3051: Generierungsweite Risikoabdeckung berechnen
    category_risk_map = load_categories_values_weighted(db, gen.project_id)
    forbidden_rules = []
    db_rules = db.query(models.Rule).filter(models.Rule.project_id == gen.project_id).all()
    for rule in db_rules:
        if_category_name = name_by_id.get(rule.if_category_id)
        then_category_name = name_by_id.get(rule.then_category_id)
        if not if_category_name or not then_category_name:
            continue

        if rule.type == "exclude":
            forbidden_rules.append((if_category_name, rule.if_value, then_category_name, rule.then_value))
        elif rule.type == "combine":
            allowed = []
            if rule.then_values_json:
                try:
                    allowed = json.loads(rule.then_values_json) or []
                except Exception:
                    allowed = []
            allowed_set = set(allowed)
            then_values = [
                row.value
                for row in db.query(models.Value)
                .filter(models.Value.category_id == rule.then_category_id)
                .order_by(models.Value.order_index, models.Value.id)
                .all()
            ]
            for value in then_values:
                if value not in allowed_set:
                    forbidden_rules.append((if_category_name, rule.if_value, then_category_name, value))

    risk_summary = calculate_generation_risk_summary(
        out,
        value_risk_map,
        len(categories),
        category_risk_map=category_risk_map,
        forbidden_rules=forbidden_rules,
    )

    return {
        "testcases": out,
        "risk_summary": risk_summary,
        "result_categories": result_categories,
    }


@router.patch("/testcases/{tcid}/assignments", response_model=schemas.TestCaseAssignmentUpdateResponse, dependencies=[Depends(require_writer)])
def update_testcase_assignment(
    tcid: DbId,
    payload: schemas.TestCaseAssignmentUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_writer),
):
    testcase = db.get(models.TestCase, tcid)
    if testcase is None:
        raise HTTPException(status_code=404, detail="Testfall nicht gefunden")

    generation = db.get(models.Generation, testcase.generation_id)
    if generation is None:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")

    category = (
        db.query(models.Category)
        .filter(
            models.Category.project_id == generation.project_id,
            models.Category.name == payload.category_name,
        )
        .first()
    )
    if category is None:
        raise HTTPException(status_code=404, detail="Kategorie nicht gefunden")

    testcase_value = (
        db.query(models.TestCaseValue)
        .filter(
            models.TestCaseValue.testcase_id == tcid,
            models.TestCaseValue.category_id == category.id,
        )
        .first()
    )
    if testcase_value is None:
        testcase_value = models.TestCaseValue(
            testcase_id=tcid,
            category_id=category.id,
            category_name=category.name,  # B-18: Schnappschuss
            value=payload.value,
        )
        db.add(testcase_value)
    else:
        testcase_value.value = payload.value
        # B-18: category_name aktualisieren falls Kategorie umbenannt wurde
        if testcase_value.category_name != category.name:
            testcase_value.category_name = category.name
    # Wertreferenzierung: bekannter Wert wird verknuepft, freier Text nicht
    testcase_value.value_id = value_references.resolve(db, category.id, payload.value)

    # Orakel-Regeln: von Hand gesetzte Ergebnisse werden beim Neuberechnen nicht ueberschrieben;
    # eine geleerte Zelle darf wieder aus den Regeln gefuellt werden.
    if category.is_result:
        testcase_value.source = SOURCE_MANUAL if payload.value.strip() else None
        testcase_value.oracle_rule_id = None

    # Eingaben bestimmen die Abdeckung: gespeicherte Abdeckung verwerfen
    if not category.is_result:
        from .api_coverage import invalidate_generation_coverage
        invalidate_generation_coverage(generation)

    # REQ-4024: Audit-Trail
    testcase.last_modified_by = getattr(current_user, "id", None)
    testcase.last_modified_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "testcase_id": tcid,
        "category_name": payload.category_name,
        "value": payload.value,
    }


def _clean_testcase_name(raw: str) -> str:
    """Einzeilig, ueberzaehlige Leerzeichen entfernt; leer -> 422."""
    name = " ".join(raw.split())
    if not name:
        raise HTTPException(status_code=422, detail="Der Testfallname darf nicht leer sein")
    return name


@router.patch("/testcases/{tcid}/name", response_model=schemas.TestCaseRenameResponse, dependencies=[Depends(require_writer)])
def rename_testcase(tcid: DbId, payload: schemas.TestCaseRename, db: Session = Depends(get_db),
                    current_user=Depends(require_writer)):
    """Testfall umbenennen; der Name ist innerhalb der Generierung eindeutig."""
    testcase = db.get(models.TestCase, tcid)
    if testcase is None:
        raise HTTPException(status_code=404, detail="Testfall nicht gefunden")
    name = _clean_testcase_name(payload.name)
    clash = (
        db.query(models.TestCase.id)
        .filter(models.TestCase.generation_id == testcase.generation_id,
                models.TestCase.id != testcase.id,
                func.lower(models.TestCase.name) == name.lower())
        .first()
    )
    if clash:
        raise HTTPException(status_code=409, detail="Ein Testfall mit diesem Namen existiert in dieser Generierung bereits")
    testcase.name = name
    testcase.last_modified_by = getattr(current_user, "id", None)
    testcase.last_modified_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": testcase.id, "name": testcase.name}


@router.post("/generations/{gid}/testcases/rename", response_model=schemas.TestCaseBulkRenameResponse,
             dependencies=[Depends(require_writer)])
def rename_all_testcases(gid: DbId, payload: schemas.TestCaseBulkRename, db: Session = Depends(get_db),
                         current_user=Depends(require_writer)):
    """Alle Testfaelle einer Generierung fortlaufend benennen (Reihenfolge der Erzeugung)."""
    generation = db.get(models.Generation, gid)
    if generation is None:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")
    prefix = _clean_testcase_name(payload.prefix)
    testcases = (
        db.query(models.TestCase)
        .filter(models.TestCase.generation_id == gid)
        .order_by(models.TestCase.id)
        .all()
    )
    now = datetime.now(timezone.utc)
    names = []
    for offset, tc in enumerate(testcases):
        tc.name = f"{prefix} {payload.start + offset}"
        tc.last_modified_by = getattr(current_user, "id", None)
        tc.last_modified_at = now
        names.append(tc.name)
    db.commit()
    return {"count": len(names), "names": names}


@router.get("/generations/{gen_id}/export/csv")
def export_generation_csv(
    gen_id: DbId,
    include_status: bool = Query(False, alias="status"),
    encoding: str = Query("utf-8-sig", description="z. B. utf-8-sig, utf-8, cp1252, iso-8859-1, utf-16le, utf-16be, utf-16"),
    excel: bool = Query(True, description="Wenn True: erste Zeile 'sep=;' für Excel"),
    bom: Optional[bool] = Query(None, description="BOM explizit setzen/entfernen; Standard je nach Encoding"),
    lang: str = Depends(_export_lang("de")),
    db: Session = Depends(get_db),
):
    gen = db.get(models.Generation, gen_id)
    if not gen:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")

    tcs = (
        db.query(models.TestCase)
        .filter(models.TestCase.generation_id == gen_id)
        .order_by(models.TestCase.id)
        .all()
    )
    cats = (
        db.query(models.Category)
        .filter(models.Category.project_id == gen.project_id)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    cat_headers: List[str] = [c.name for c in cats]

    # B-18: Sammle alle Kategorienamen (einschliesslich geloeschter) aus historischen TestCaseValue
    tcv_rows = (
        db.query(models.TestCaseValue.category_name)
        .join(models.TestCase, models.TestCase.id == models.TestCaseValue.testcase_id)
        .filter(models.TestCase.generation_id == gen_id)
        # B-18: nur geloeschte Kategorien; umbenannte sind ueber category_id zugeordnet
        .filter(models.TestCaseValue.category_id.is_(None))
        .distinct()
        .all()
    )
    historical_cat_names = {row[0] for row in tcv_rows if row[0]}
    existing_names = {c.name for c in cats}
    for hname in sorted(historical_cat_names - existing_names):
        cat_headers.append(hname)

    # REQ-3063: Fehlerwert-Spalte im Export
    error_values = load_error_values(db, gen.project_id)

    out = io.StringIO(newline="")
    writer = csv.writer(out, delimiter=";", lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)

    if excel:
        writer.writerow(["sep=;"])

    exh = _get_export_headers(lang)

    # Testfallname vorne (frei vergebbar), danach die Kategorien
    headers = [escape_spreadsheet_value(exh["testCase"])] + [escape_spreadsheet_value(h) for h in cat_headers] + [  # B-05
        escape_spreadsheet_value(exh["testCaseId"]),
        escape_spreadsheet_value(exh["generationId"]),
        escape_spreadsheet_value(exh["strategy"]),
    ]
    if include_status:
        headers.append("Status")
    headers.append(exh["errorValue"])  # REQ-3063 / REQ-6005
    writer.writerow(headers)

    concrete = ConcreteValues()
    for tc in tcs:
        a = assignment_from_testcase(db, tc.id)
        row = [escape_spreadsheet_value(tc.name)]
        row += [escape_spreadsheet_value(concrete.value(a.get(h, ""))) for h in cat_headers]  # B-05, REQ-6007
        row += [tc.id, gen.id, gen.strategy]
        if include_status:
            row.append(status_for_assignment(gen.project_id, a, db))
        # REQ-3063: Fehlerwert markieren
        has_error = any(v in error_values for v in a.values() if v)
        row.append(exh["yes"] if has_error else exh["no"])
        writer.writerow(row)

    csv_text: str = out.getvalue()

    enc_norm = encoding.lower().strip()
    aliases = {"latin1": "iso-8859-1", "latin-1": "iso-8859-1"}  # B-35
    enc = aliases.get(enc_norm, enc_norm)

    allowed = {"utf-8", "utf-8-sig", "cp1252", "iso-8859-1", "utf-16", "utf-16le", "utf-16be"}
    if enc not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported encoding '{encoding}'. Allowed: {sorted(allowed)}")

    if bom is None:
        bom_default = enc in {"utf-8-sig", "utf-16", "utf-16le", "utf-16be"}
    else:
        bom_default = bool(bom)

    content_charset = enc if enc != "utf-8-sig" else "utf-8"

    if enc == "utf-8-sig":
        data_bytes = csv_text.encode("utf-8-sig")
    elif enc in {"utf-16", "utf-16le", "utf-16be"}:
        data_bytes = csv_text.encode(enc if enc != "utf-16" else "utf-16")
        if bom_default:
            if enc == "utf-16le" and not data_bytes.startswith(b"\xff\xfe"):
                data_bytes = b"\xff\xfe" + data_bytes
            elif enc == "utf-16be" and not data_bytes.startswith(b"\xfe\xff"):
                data_bytes = b"\xfe\xff" + data_bytes
        else:
            if data_bytes.startswith(b"\xff\xfe"):
                data_bytes = data_bytes[2:]
            if data_bytes.startswith(b"\xfe\xff"):
                data_bytes = data_bytes[2:]
    else:
        try:
            data_bytes = csv_text.encode(enc, errors="strict")
        except UnicodeEncodeError as exc:
            # Zeichen ausserhalb des gewaehlten Zeichensatzes (z. B. cp1252): Eingabefehler, kein 500
            raise HTTPException(status_code=422, detail={
                "code": "export_encoding_unsupported",
                "detail": f"Das Zeichen '{exc.object[exc.start:exc.end]}' ist in {encoding} nicht darstellbar. "
                          "Bitte UTF-8 waehlen.",
            }) from None
        if bom_default and enc == "utf-8":
            data_bytes = b"\xef\xbb\xbf" + data_bytes

    filename = f"great_generation_{gen.id}.csv"
    resp_headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Content-Type": f"text/csv; charset={content_charset}",
    }
    return Response(content=data_bytes, headers=resp_headers, media_type=f"text/csv; charset={content_charset}")


# ---------------------------------------------------------------------------
# JSON Export – REQ-1001
# ---------------------------------------------------------------------------

def _values_by_testcase(db: Session, gen_id: int) -> dict:
    """Testfallwerte einer Generierung je Testfall (nach ID sortiert), in einer Abfrage."""
    out: dict = {}
    for v in (db.query(models.TestCaseValue)
              .join(models.TestCase, models.TestCase.id == models.TestCaseValue.testcase_id)
              .filter(models.TestCase.generation_id == gen_id)
              .order_by(models.TestCaseValue.id)):
        out.setdefault(v.testcase_id, []).append(v)
    return out


@router.get("/generations/{gen_id}/export/json")
def export_generation_json(
    gen_id: DbId,
    lang: str = Depends(_export_lang("de")),
    db: Session = Depends(get_db),
):
    """Exportiert alle Testfälle einer Generation als strukturiertes JSON.

    REQ-1001: JSON Export mit project/categories/testcases-Hierarchie.
    REQ-6005: lang-Parameter fuer API-Konsistenz.
    """
    gen = db.get(models.Generation, gen_id)
    if not gen:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")

    categories = (
        db.query(models.Category)
        .filter(models.Category.project_id == gen.project_id)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    name_by_id = {c.id: c.name for c in categories}

    testcases_db = (
        db.query(models.TestCase)
        .filter(models.TestCase.generation_id == gen_id)
        .order_by(models.TestCase.id)
        .all()
    )

    # REQ-3063: Fehlerwert-Spalte im Export
    error_values = load_error_values(db, gen.project_id)

    values_by_tc = _values_by_testcase(db, gen_id)  # eine Abfrage statt einer je Testfall
    testcases_out: List[dict] = []
    concrete = ConcreteValues()
    for tc in testcases_db:
        vals = values_by_tc.get(tc.id, [])
        assignments = {}
        for v in vals:
            cat_name = name_by_id.get(v.category_id)
            if cat_name is None and v.category_name:
                cat_name = v.category_name  # B-18
            elif cat_name is None:
                cat_name = f"cat#{v.category_id}"
            assignments[cat_name] = v.value
        # REQ-3063: Fehlerwert markieren
        has_error = any(val in error_values for val in assignments.values() if val)
        testcases_out.append({
            "name": tc.name,
            "assignments": concrete.assignments(assignments),  # REQ-6007: symbolische Werte aufloesen
            "has_error_value": has_error,
        })

    payload = {
        "generation_id": gen.id,
        "project_id": gen.project_id,
        "strategy": gen.strategy,
        "testcase_count": len(testcases_out),
        "testcases": testcases_out,
    }

    return Response(
        content=json.dumps(payload, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="great_generation_{gen.id}.json"'},
    )


# ---------------------------------------------------------------------------
# Excel Export – REQ-1002
# ---------------------------------------------------------------------------

@router.get("/generations/{gen_id}/export/xlsx")
def export_generation_xlsx(
    gen_id: DbId,
    lang: str = Depends(_export_lang("de")),
    db: Session = Depends(get_db),
):
    """Exportiert alle Testfälle einer Generation als Excel-Datei (.xlsx).

    REQ-1002: Excel Export mit openpyxl – Kategorien als Spaltenüberschriften.
    REQ-6005: Spaltenkoepfe pro Sprache.
    """
    try:
        import openpyxl
        from openpyxl.styles import Font
    except ImportError:
        raise HTTPException(status_code=500, detail="openpyxl nicht installiert.") from None

    gen = db.get(models.Generation, gen_id)
    if not gen:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")

    categories = (
        db.query(models.Category)
        .filter(models.Category.project_id == gen.project_id)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    cat_headers: List[str] = [c.name for c in categories]
    name_by_id = {c.id: c.name for c in categories}

    # B-18: Sammle alle Kategorienamen (einschliesslich geloeschter) aus historischen TestCaseValue
    tcv_rows_xlsx = (
        db.query(models.TestCaseValue.category_name)
        .join(models.TestCase, models.TestCase.id == models.TestCaseValue.testcase_id)
        .filter(models.TestCase.generation_id == gen_id)
        # B-18: nur geloeschte Kategorien; umbenannte sind ueber category_id zugeordnet
        .filter(models.TestCaseValue.category_id.is_(None))
        .distinct()
        .all()
    )
    historical_cat_names_xlsx = {row[0] for row in tcv_rows_xlsx if row[0]}
    existing_names_xlsx = {c.name for c in categories}
    for hname in sorted(historical_cat_names_xlsx - existing_names_xlsx):
        cat_headers.append(hname)

    testcases_db = (
        db.query(models.TestCase)
        .filter(models.TestCase.generation_id == gen_id)
        .order_by(models.TestCase.id)
        .all()
    )

    # REQ-3063: Fehlerwert-Spalte im Export
    error_values = load_error_values(db, gen.project_id)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Generation_{gen.id}"

    # REQ-6005: Spaltenkoepfe pro Sprache
    exh = _get_export_headers(lang)

    # Header-Zeile (fett) – B-05: Formel-Injection verhindern
    headers = [exh["testCase"]] + cat_headers + [exh["testCaseId"], exh["generationId"], exh["strategy"], exh["errorValue"]]
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx, value=escape_spreadsheet_value(header))
        cell.data_type = "s"  # B-05: explizit als String
        cell.font = Font(bold=True)

    # Datenzeilen – B-05: Textwerte escapen, IDs als Zahl belassen
    values_by_tc = _values_by_testcase(db, gen_id)  # eine Abfrage statt einer je Testfall
    concrete = ConcreteValues()
    for row_idx, tc in enumerate(testcases_db, start=2):
        vals = values_by_tc.get(tc.id, [])
        assignments = {}
        for v in vals:
            cat_name = name_by_id.get(v.category_id)
            if cat_name is None and v.category_name:
                cat_name = v.category_name  # B-18
            elif cat_name is None:
                cat_name = f"cat#{v.category_id}"
            assignments[cat_name] = v.value
        row_data = [tc.name] + [concrete.value(assignments.get(h, "")) for h in cat_headers]  # REQ-6007
        row_data += [tc.id, gen.id, gen.strategy]
        # REQ-3063: Fehlerwert markieren
        has_error = any(val in error_values for val in assignments.values() if val)
        row_data.append(exh["yes"] if has_error else exh["no"])
        for col_idx, value in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx)
            # B-05: TC-ID und Generierungs-ID (nach Testfallname und Kategorien) als Zahl
            if col_idx == len(cat_headers) + 2 or col_idx == len(cat_headers) + 3:
                cell.value = value  # int, unveraendert
            else:
                cell.value = escape_spreadsheet_value(str(value) if not isinstance(value, str) else value)
                cell.data_type = "s"  # B-05: explizit als String

    # In Bytes-Buffer schreiben
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    filename = f"great_generation_{gen.id}.xlsx"
    mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(
        content=buffer.read(),
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------------------------------------------------------------------
# REQ-6011: Exporte fuer Testmanagement/Automatisierung
# ---------------------------------------------------------------------------

from ..exporters import get_exporter


@router.get("/generations/{gen_id}/export/{format}")
def export_generation_format(
    gen_id: DbId,
    format: str,
    lang: str = Depends(_export_lang("en")),
    deterministic: bool = Query(False, description="Deterministischer Export (fixes Datum)"),
    values: str | None = Query(None, description="Komma-separierte TC-Namen (Teilmengen-Auswahl)"),
    db: Session = Depends(get_db),
):
    """REQ-6011: Export generation in various formats.

    Supported formats: gherkin, pytest, json-data-driven, robot,
    xray-csv, testrail-csv, azuredevops-csv, markdown.
    """
    exporter = get_exporter(format)
    if not exporter:
        raise HTTPException(404, f"Unknown export format: {format}")

    gen = db.get(models.Generation, gen_id)
    if not gen:
        raise HTTPException(status_code=404, detail="Generierung nicht gefunden")

    project = db.get(models.Project, gen.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Projekt nicht gefunden")

    categories = (
        db.query(models.Category)
        .filter(models.Category.project_id == gen.project_id)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    name_by_id = {c.id: c.name for c in categories}

    testcases_db = (
        db.query(models.TestCase)
        .filter(models.TestCase.generation_id == gen_id)
        .order_by(models.TestCase.id)
        .all()
    )

    # BUG A-10: Spalten = Kategorien, die in DIESER Generierung belegt sind (unveraenderliche
    # Historie). Noch vorhandene in aktueller Reihenfolge, geloeschte danach (gespeicherter Name);
    # spaeter angelegte Kategorien erscheinen nicht.
    used_ids, deleted_names = set(), []
    for cid, cname in (
        db.query(models.TestCaseValue.category_id, models.TestCaseValue.category_name)
        .join(models.TestCase, models.TestCase.id == models.TestCaseValue.testcase_id)
        .filter(models.TestCase.generation_id == gen_id)
        .order_by(models.TestCaseValue.id)
    ):
        if cid in name_by_id:
            used_ids.add(cid)
        else:
            label = cname or f"cat#{cid}"
            if label not in deleted_names:
                deleted_names.append(label)
    used_names = [c.name for c in categories if c.id in used_ids]
    cat_names = used_names + [n for n in deleted_names if n not in used_names]
    # Ergebnis-Kategorien; bei Generierungen aus der Entscheidungstabelle sind die Wirkungen das
    # erwartete Ergebnis (Gherkin "Then", "Expected Result" in Xray/TestRail/Azure)
    result_cats = [c.name for c in categories if c.id in used_ids and (
        c.is_result or (gen.strategy == "decision_table" and c.category_type == "effect"))]

    # REQ-3063: Fehlerwerte
    error_values = load_error_values(db, gen.project_id)

    # Teilmengen-Auswahl
    if values:
        allowed_names = {v.strip() for v in values.split(",")}
        testcases_db = [tc for tc in testcases_db if tc.name in allowed_names]

    # generation_view aufbauen
    from ..version import __version__

    values_by_tc = _values_by_testcase(db, gen_id)  # eine Abfrage statt einer je Testfall
    testcases_out: list[dict] = []
    concrete = ConcreteValues()
    for tc in testcases_db:
        vals = values_by_tc.get(tc.id, [])
        assignments = {}
        for v in vals:
            cat_name = name_by_id.get(v.category_id)
            if cat_name is None and v.category_name:
                cat_name = v.category_name
            elif cat_name is None:
                cat_name = f"cat#{v.category_id}"
            assignments[cat_name] = v.value

        has_error = any(val in error_values for val in assignments.values() if val)
        testcases_out.append({
            "id": tc.id,
            "name": tc.name,
            "assignments": concrete.assignments(assignments),  # REQ-6007: symbolische Werte aufloesen
            "has_error_value": has_error,
            "origin": tc.origin,  # REQ-6009 / Restbefund 9b: Herkunft im Export
        })

    generation_view = {
        "project_name": project.name,
        "project_id": gen.project_id,
        "generation_id": gen.id,
        "strategy": gen.strategy,
        "name": gen.name or "",
        "created_at": gen.created_at.strftime("%Y-%m-%d") if gen.created_at else "",
        "version": __version__,
        "categories": cat_names,
        "result_categories": result_cats,
        "error_values": sorted(error_values),
        "testcases": testcases_out,
    }

    options = {
        "lang": lang,
        "deterministic": deterministic,
    }

    # BUG A-02: Namen einzeilig machen, bevor sie in Code-/Zeilenformate gelangen
    from ..exporters.base import sanitize_generation_view
    content = exporter.render(sanitize_generation_view(generation_view), options)
    return Response(
        content=content,
        media_type=exporter.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="generation_{gen.id}{exporter.file_extension}"',
        },
    )


# ---------------------------------------------------------------------------
# BUG A-09: Komfort-Endpunkt generate?export=…&persist=…
# ---------------------------------------------------------------------------

_GENERATE_EXPORT_FORMATS = ("csv", "json", "xlsx")


def _export_generation(db: Session, gen_id: int, fmt: str, lang: str):
    """Liefert eine (ggf. noch nicht festgeschriebene) Generierung im Exportformat."""
    if fmt == "csv":
        return export_generation_csv(gen_id, include_status=False, encoding="utf-8-sig",
                                     excel=True, bom=None, lang=lang, db=db)
    if fmt == "json":
        return export_generation_json(gen_id, lang=lang, db=db)
    if fmt == "xlsx":
        return export_generation_xlsx(gen_id, lang=lang, db=db)
    return export_generation_format(gen_id, fmt, lang=lang, deterministic=False, values=None, db=db)
