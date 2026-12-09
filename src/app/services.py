"""
services.py – G.R.E.A.T. Business-Logic-Schicht (DEBT-001)
Alle zustandslosen Hilfsfunktionen aus main.py extrahiert.
Keine HTTP-Konzepte außer HTTPException (FastAPI-Ausnahme).
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy.orm import Session

from . import models
from .database import Base, engine
from .seed_example import seed_example_analyses, seed_example_project
from .system_dataclasses import seed_system_dataclasses
from combinatorics import all_combinations, each_choice, ipo, linear_expansion, t_wise, mcdc
from combinatorics.risk_based import generate as risk_based_generate
from combinatorics.boundary_value import generate_multi_range_bva, BVARange, BVAMultiRangeResult
from core.rules.rule_engine import RuleEngine, ForbiddenRule, DependencyRule, CombineRule, ConstraintRule


def reset_database_state(db: Session) -> dict:
    """Setzt die Fachdaten zurueck und stellt die Startkonfiguration wieder her.

    REQ-1300: KEIN drop_all. Nutzer (users) und Refresh-Tokens bleiben erhalten,
    alle anderen Tabellen werden in abhaengiger Reihenfolge geleert.
    REQ-4026 CR-4026-01 / REQ-4027 AK-10/AK-12: Existiert kein Admin mehr, wird der
    Standard-Admin (DEFAULT_ADMIN_PASSWORD, Flag default_password_active) angelegt.
    Die Antwort enthaelt niemals ein Passwort.
    """
    from .bootstrap import DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD
    from .models.auth import User

    keep = {"users", "refresh_tokens"}
    for table in reversed(Base.metadata.sorted_tables):
        if table.name in keep:
            continue
        db.execute(table.delete())
    # Einsteiger-Tour nach dem Zuruecksetzen wieder anbieten
    db.query(User).update({User.tour_state: None}, synchronize_session=False)
    db.commit()

    seed_system_dataclasses(db)
    seed_example_project(db, force=True)  # Beispiele nach dem Zuruecksetzen wieder anlegen
    seed_example_analyses(db, force=True)
    from .review.lists import seed_review_lists
    seed_review_lists(db, force=True)
    # Freigaben gelten weiter: die Migration "alle Projekte fuer alle" darf nicht erneut laufen
    from .project_access import mark_migrated
    mark_migrated(db)
    db.commit()

    admin_created = False
    if db.query(User).filter(User.role == "admin").first() is None:
        admin = User(
            username=DEFAULT_ADMIN_USERNAME,
            role="admin",
            is_active=True,
            is_first_admin=True,
            default_password_active=True,
        )
        admin.set_password(DEFAULT_ADMIN_PASSWORD)
        db.add(admin)
        db.commit()
        admin_created = True

    return {
        "status": "ok",
        "reset": True,
        "default_admin_created": admin_created,
        "default_admin_username": DEFAULT_ADMIN_USERNAME if admin_created else None,
    }


# ---------------------------------------------------------------------------
# Kategorie-/Werte-Lader
# ---------------------------------------------------------------------------

def load_categories_values(db: Session, project_id: int) -> Dict[str, List[str]]:
    """Gibt {Kategoriename: [erlaubte Werte + Fehlerwerte]} für Kombinatorik zurück.
    
    REQ-4016: is_result=True Kategorien werden AUSGESCHLOSSEN.
    BUG-6 Fix: Fehlerwerte (allowed == False) werden in die Generierung eingeschlossen.
    """
    cats = (
        db.query(models.Category)
        .filter(models.Category.project_id == project_id, models.Category.is_result == False)  # REQ-4016
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    if not cats:
        return {}
    from .hierarchy import parent_value_ids
    parents = parent_value_ids(db, project_id)  # REQ-6016: Oberwerte werden nicht kombiniert
    result: Dict[str, List[str]] = {}
    for c in cats:
        values = (
            db.query(models.Value)
            .filter(models.Value.category_id == c.id)
            .order_by(models.Value.order_index, models.Value.id)
            .all()
        )
        result[c.name] = [v.value for v in values if v.id not in parents]
    return result


def load_default_values(db: Session, project_id: int) -> Dict[str, str]:
    """{Kategoriename: Default-Wert} fuer Kategorien mit markiertem Default (REQ-3008)."""
    rows = (
        db.query(models.Category.name, models.Value.value)
        .join(models.Value, models.Value.category_id == models.Category.id)
        .filter(models.Category.project_id == project_id, models.Value.is_default == True)  # noqa: E712
        .all()
    )
    defaults = {name: value for name, value in rows}
    from .hierarchy import ValueTree
    tree = ValueTree(db, project_id)
    if tree.has_hierarchy:  # REQ-6016: Default auf einem Oberwert gilt fuer eine seiner Blattklassen
        defaults = {name: tree.default_leaf(name, value) for name, value in defaults.items()}
    return defaults


def hierarchy_default_warnings(db: Session, project_id: int) -> List[str]:
    """Hinweise, wenn ein Default auf einem Oberwert (mit Unterklassen) liegt."""
    from .hierarchy import ValueTree
    tree = ValueTree(db, project_id)
    if not tree.has_hierarchy:
        return []
    rows = (
        db.query(models.Category.name, models.Value.id, models.Value.value)
        .join(models.Value, models.Value.category_id == models.Category.id)
        .filter(models.Category.project_id == project_id, models.Category.is_result == False,  # noqa: E712
                models.Value.is_default == True)  # noqa: E712
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    return [
        f"Default '{value}' ({name}) hat Unterklassen; als Default gilt die Blattklasse "
        f"'{tree.default_leaf(name, value)}' (hoechstes Risiko, bei Gleichstand die erste)."
        for name, vid, value in rows if tree.is_parent(vid)
    ]


def default_values_first(categories: Dict[str, List[str]], defaults: Dict[str, str]) -> Dict[str, List[str]]:
    """Stellt den Default-Wert jeder Kategorie an die erste Stelle.

    Die Lineare Expansion nimmt den ersten Wert jeder Kategorie als Basisfall; ohne diese
    Umsortierung blieb die Default-Markierung wirkungslos. Kategorien ohne Default behalten
    ihre Reihenfolge (Basis = erster Wert).
    """
    result: Dict[str, List[str]] = {}
    for name, vals in categories.items():
        d = defaults.get(name)
        result[name] = [d] + [v for v in vals if v != d] if d in vals else list(vals)
    return result


def _fallback_base(vals: List[str], errs: set, weights: Dict[str, float]) -> Tuple[str, str]:
    """Basiswert einer Kategorie ohne (gueltigen) Default.

    Returns:
        (Wert, Grund) mit Grund "risk" (gueltiger Wert mit dem hoechsten Risikogewicht),
        "first" (alle gueltigen Werte gleich gewichtet: erster gueltiger Wert) oder
        "error_only" (nur Fehlerwerte: erster Wert).
    """
    valid = [v for v in vals if v not in errs]
    if not valid:
        return vals[0], "error_only"
    w = [weights.get(v, 1) for v in valid]
    if len(set(w)) <= 1:
        return valid[0], "first"
    # Bei Gleichstand an der Spitze gewinnt der erste dieser Werte
    return valid[w.index(max(w))], "risk"


def linear_base_values(
    categories: Dict[str, List[str]],
    defaults: Dict[str, str],
    error_values: Optional[Dict[str, List[str]]] = None,
    risk_weights: Optional[Dict[str, Dict[str, float]]] = None,
) -> Dict[str, str]:
    """Basiswert je Kategorie fuer die Lineare Expansion (Base Choice).

    Basis ist der Default-Wert. Fehlt er oder ist er ein Fehlerwert, gilt der gueltige Wert mit
    dem hoechsten Risikogewicht; haben alle gueltigen Werte dasselbe Gewicht, der erste gueltige
    Wert. Der Basistestfall enthaelt so nie einen Fehlerwert. Nur wenn eine Kategorie
    ausschliesslich Fehlerwerte hat, ist ihr erster Wert die Basis.
    """
    error_values = error_values or {}
    risk_weights = risk_weights or {}
    base: Dict[str, str] = {}
    for name, vals in categories.items():
        errs = set(error_values.get(name, []))
        d = defaults.get(name)
        if d in vals and d not in errs:
            base[name] = d
        else:
            base[name] = _fallback_base(vals, errs, risk_weights.get(name, {}))[0]
    return base


def linear_categories(
    categories: Dict[str, List[str]],
    defaults: Dict[str, str],
    error_values: Optional[Dict[str, List[str]]] = None,
    risk_weights: Optional[Dict[str, Dict[str, float]]] = None,
) -> Dict[str, List[str]]:
    """Kategorien mit dem Basiswert (linear_base_values) an erster Stelle."""
    return default_values_first(categories, linear_base_values(categories, defaults, error_values, risk_weights))


def load_value_risk_weights(db: Session, project_id: int) -> Dict[str, Dict[str, float]]:
    """{Kategorie: {gueltiger Wert: Risikogewicht}} der Eingangskategorien."""
    return {cat: dict(pairs) for cat, pairs in load_categories_values_weighted(db, project_id).items()}


def linear_base_warnings(
    categories: Dict[str, List[str]],
    defaults: Dict[str, str],
    error_values: Dict[str, List[str]],
    base_case: Optional[Dict[str, str]],
    risk_weights: Optional[Dict[str, Dict[str, float]]] = None,
    method: str = "Lineare Expansion",
) -> List[str]:
    """Hinweise zum Basistestfall (Lineare Expansion, MC/DC): fehlende Defaults, Regelkonflikte."""
    warnings: List[str] = []
    risk_weights = risk_weights or {}
    expected = linear_base_values(categories, defaults, error_values, risk_weights)
    for name, vals in categories.items():
        d = defaults.get(name)
        errs = set(error_values.get(name, []))
        if d in vals and d in errs:
            warnings.append(
                f"{method}: Der Default-Wert '{d}' ({name}) ist ein Fehlerwert und "
                "wird nicht als Basis verwendet.")
    reasons = {
        "risk": "hoechstes Risiko",
        "first": "erster gueltiger Wert, alle Werte mit gleichem Risiko",
        "error_only": "erster Wert, die Kategorie hat nur Fehlerwerte",
    }
    missing = []
    for name, vals in categories.items():
        d = defaults.get(name)
        if len(vals) > 1 and (d not in vals or d in set(error_values.get(name, []))):
            value, reason = _fallback_base(vals, set(error_values.get(name, [])), risk_weights.get(name, {}))
            missing.append(f"{name} = '{value}' ({reasons[reason]})")
    if missing:
        warnings.append(f"{method}: Ohne Default-Wert, Basis ist " + "; ".join(missing) + ".")
    if base_case is None:
        warnings.append(f"{method}: Die Regeln lassen keinen gueltigen Basistestfall zu.")
    else:
        diffs = [f"{k}: '{base_case.get(k)}' statt '{v}'" for k, v in expected.items() if base_case.get(k) != v]
        if diffs:
            warnings.append(
                f"{method}: Die Default-Kombination ist durch Regeln ausgeschlossen. "
                "Der Basistestfall (TF_1) weicht ab in " + "; ".join(diffs) + ".")
    return warnings


def keep_base_first(cases: List[Dict[str, str]], base_case: Optional[Dict[str, str]]) -> List[Dict[str, str]]:
    """Stellt den Basistestfall der Linearen Expansion an die erste Stelle (TF_1).

    Die Sortierung nach Risiko (REQ-3034) und nach Fehlerwerten ordnet nur die Abweichungen;
    der Basistestfall ist die Referenz und bleibt vorn.
    """
    if base_case is None:
        return cases
    for i, tc in enumerate(cases):
        if tc == base_case:
            return [tc] + cases[:i] + cases[i + 1:]
    return cases


def load_risk_model(db: Session, project_id: int, categories: Dict[str, List[str]] = None):
    """Gewichte fuer die risikobasierte Generierung.

    Returns:
        ({Kategorie: [(Wert, Wertgewicht), ...]}, {Kategorie: Kategoriegewicht})
        Werte wie in der Generierung (inkl. Fehlerwerte, ohne Ergebnis-Kategorien).
    """
    categories = categories if categories is not None else load_categories_values(db, project_id)
    cats = {
        c.name: c for c in db.query(models.Category).filter(models.Category.project_id == project_id)
    }
    from .hierarchy import ValueTree
    tree = ValueTree(db, project_id)  # REQ-6016: Blattklasse erbt ein hoeheres Risiko des Oberwerts
    weighted: Dict[str, list] = {}
    for name, values in categories.items():
        cat = cats.get(name)
        weights = {}
        if cat is not None:
            weights = {
                v.value: tree.risk(v.id)
                for v in db.query(models.Value).filter(models.Value.category_id == cat.id)
            }
        weighted[name] = [(v, weights.get(v, 1)) for v in values]
    category_weights = {name: (cats[name].risk_weight or 1) if name in cats else 1 for name in categories}
    return weighted, category_weights


def load_all_categories_values(db: Session, project_id: int) -> Dict[str, List[str]]:
    """Gibt {Kategoriename: [Werte]} für ALLE Kategorien zurück (auch is_result=True).
    
    Für Testfall-Anzeige und Export.
    """
    cats = (
        db.query(models.Category)
        .filter(models.Category.project_id == project_id)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    if not cats:
        return {}
    result: Dict[str, List[str]] = {}
    for c in cats:
        values = (
            db.query(models.Value)
            .filter(models.Value.category_id == c.id)
            .order_by(models.Value.order_index, models.Value.id)
            .all()
        )
        result[c.name] = [v.value for v in values]
    return result


def load_result_categories(db: Session, project_id: int) -> List[dict]:
    """Lädt alle Ergebnis-Kategorien (is_result=True) mit ihren Werten für die Testfall-Tabelle.
    
    REQ-4016: Rückgabe: [{"id": int, "name": str, "values": [{"id": int, "value": str}, ...]}, ...]
    """
    cats = (
        db.query(models.Category)
        .filter(models.Category.project_id == project_id, models.Category.is_result == True)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    result = []
    for c in cats:
        values = (
            db.query(models.Value)
            .filter(models.Value.category_id == c.id)
            .order_by(models.Value.order_index, models.Value.id)
            .all()
        )
        result.append({
            "id": c.id,
            "name": c.name,
            "editable": True,
            "values": [{"id": v.id, "value": v.value} for v in values]
        })
    return result



def load_error_values_by_category(db: Session, project_id: int) -> Dict[str, List[str]]:
    """{Kategoriename: [Fehlerwerte]} der Eingangskategorien (ohne Ergebnis-Kategorien).

    REQ-6016: Eine Blattklasse ist Fehlerwert, wenn sie selbst oder ein Oberwert ungueltig ist.
    """
    from .hierarchy import ValueTree
    tree = ValueTree(db, project_id)
    if tree.has_hierarchy:
        result_cats = {c.name for c in db.query(models.Category).filter(
            models.Category.project_id == project_id, models.Category.is_result == True)}  # noqa: E712
        out_h: Dict[str, List[str]] = {}
        for vid, value in tree.values.items():
            cat = tree.cat_of[vid]
            if cat in result_cats or tree.is_parent(vid) or not tree.is_error(vid):
                continue
            out_h.setdefault(cat, []).append(value.value)
        return out_h
    rows = (
        db.query(models.Category.name, models.Value.value)
        .join(models.Value, models.Value.category_id == models.Category.id)
        .filter(models.Category.project_id == project_id, models.Category.is_result == False,  # noqa: E712
                models.Value.allowed == False)  # noqa: E712
        .order_by(models.Category.order_index, models.Category.id, models.Value.order_index, models.Value.id)
        .all()
    )
    out: Dict[str, List[str]] = {}
    for cat, value in rows:
        out.setdefault(cat, []).append(value)
    return out


def valid_only_catmap(db: Session, project_id: int, catmap: Dict[str, List[str]]) -> Dict[str, List[str]]:
    """catmap ohne Fehlerwerte (Kategorien ohne gueltigen Wert bleiben unveraendert)."""
    from .single_error import split_errors
    return split_errors(catmap, load_error_values_by_category(db, project_id))[0]


def load_error_values(db: Session, project_id: int) -> set:
    """BUG-5 + REQ-3063: Gibt alle Wert-Strings zurück die als Fehlerwert markiert sind (allowed=False).

    REQ-6016: dazu Blattklassen unter einem ungueltigen Oberwert.
    """
    cats = db.query(models.Category).filter(models.Category.project_id == project_id).all()
    error_vals = set()
    from .hierarchy import ValueTree
    tree = ValueTree(db, project_id)
    if tree.has_hierarchy:
        error_vals.update(tree.values[v].value for v in tree.values if tree.is_error(v))
    for c in cats:
        vals = db.query(models.Value).filter(
            models.Value.category_id == c.id,
            models.Value.allowed == False
        ).all()
        error_vals.update(v.value for v in vals)
    return error_vals


def sort_testcases_error_last(testcases: List[Dict[str, str]], error_values: set) -> List[Dict[str, str]]:
    """BUG-5: Sortiert Testfälle sodass Testfälle mit mindestens einem Fehlerwert ans Ende kommen."""
    normal = []
    error = []
    for tc in testcases:
        if any(v in error_values for v in tc.values()):
            error.append(tc)
        else:
            normal.append(tc)
    return normal + error


def load_categories_values_weighted(db: Session, project_id: int) -> dict:
    """Gibt {Kategoriename: [(Wert, risk_weight), ...]} für die risikogewichtete Generierung zurück.

    REQ-4016: is_result=True Kategorien werden AUSGESCHLOSSEN (konsistent mit load_categories_values).
    Sonst kommt es bei der Risikoabdeckungs-Berechnung zu Werten > 100%, weil das Maximum
    mit mehr Kategorien berechnet wird als tatsaechlich in den Testfaehlen vorkommen.
    """
    cats = (
        db.query(models.Category)
        .filter(models.Category.project_id == project_id, models.Category.is_result == False)
        .order_by(models.Category.order_index, models.Category.id)
        .all()
    )
    if not cats:
        return {}
    from .hierarchy import ValueTree
    tree = ValueTree(db, project_id)  # REQ-6016: nur gueltige Blattklassen
    result: dict = {}
    for c in cats:
        values = (
            db.query(models.Value)
            .filter(models.Value.category_id == c.id, models.Value.allowed == True)
            .order_by(models.Value.order_index, models.Value.id)
            .all()
        )
        result[c.name] = [(v.value, tree.risk(v.id)) for v in values
                          if not tree.is_parent(v.id) and not tree.is_error(v.id)]
    return result


def _normalize_forbidden_rule(rule) -> Optional[tuple[str, str, str, str]]:
    """Normalisiert eine verbotene Kombination aus Tuple oder dict."""
    if isinstance(rule, dict):
        if_category = (
            rule.get("if_category")
            or rule.get("if_category_name")
            or rule.get("ifCat")
            or rule.get("if_category_id")
        )
        if_value = rule.get("if_value")
        then_category = (
            rule.get("then_category")
            or rule.get("then_category_name")
            or rule.get("thenCat")
            or rule.get("then_category_id")
        )
        then_value = rule.get("then_value")
        if if_category is None or if_value is None or then_category is None or then_value is None:
            return None
        return (str(if_category), str(if_value), str(then_category), str(then_value))

    if isinstance(rule, (list, tuple)) and len(rule) == 4:
        return (str(rule[0]), str(rule[1]), str(rule[2]), str(rule[3]))

    return None


def _category_value_risk(category_values, value: str) -> Optional[float]:
    """Liest das Risiko eines Werts aus dict- oder tuple-basiertem Mapping."""
    if category_values is None:
        return None
    if isinstance(category_values, dict):
        risk = category_values.get(value)
        if risk is None:
            return None
        return float(risk)

    for entry in category_values:
        if isinstance(entry, (list, tuple)) and len(entry) >= 2:
            if entry[0] == value:
                return float(entry[1])
    return None


def calculate_all_combinations_max_risk(
    category_risk_map: Optional[dict[str, dict[str, float] | list[tuple[str, float]]]] = None,
    forbidden_rules: Optional[list] = None,
) -> float:
    """Berechnet das theoretische Risiko-Maximum für das vollständige All-Combinations-Set."""
    if not category_risk_map:
        return 0.0

    total_cases = 1
    total_average_risk = 0.0
    for values in category_risk_map.values():
        if not values:
            continue
        if isinstance(values, dict):
            entries = list(values.items())
        else:
            entries = list(values)
        if not entries:
            continue
        total_cases *= len(entries)
        total_average_risk += sum(float(risk) for _, risk in entries) / len(entries)

    max_possible_risk = float(total_cases * total_average_risk)

    if forbidden_rules:
        for rule in forbidden_rules:
            normalized = _normalize_forbidden_rule(rule)
            if normalized is None:
                continue
            if_category, if_value, then_category, then_value = normalized
            if if_category not in category_risk_map or then_category not in category_risk_map:
                continue

            if_risk = _category_value_risk(category_risk_map.get(if_category), if_value)
            then_risk = _category_value_risk(category_risk_map.get(then_category), then_value)
            if if_risk is None or then_risk is None:
                continue

            multiplier = 1
            for category_name, values in category_risk_map.items():
                if category_name in (if_category, then_category):
                    continue
                if not values:
                    continue
                multiplier *= len(values)

            penalty = (if_risk + then_risk) * multiplier
            max_possible_risk -= penalty

    return max(0.0, float(max_possible_risk))


def generate_cases(
    categories: Dict[str, List[str]],
    strategy: str,
    db: Session = None,
    project_id: int = None,
    t_strength: int = 2,
    rule_engine=None,
    deadline=None,
    risk_count: Optional[int] = None,
) -> List[Dict[str, str]]:
    """Ruft die gewuenschte Kombinatorik-Strategie auf.

    risk_count: gewuenschte Anzahl Testfaelle fuer die risikobasierte Generierung.
    """
    if strategy == "all":
        return all_combinations.generate(categories)
    if strategy == "each":
        return each_choice.generate(categories, rule_engine=rule_engine)
    if strategy in ("pairwise", "orthogonal"):  # "orthogonal": veralteter Alias fuer pairwise, nicht entfernen
        return ipo.generate(categories, rule_engine=rule_engine, deadline=deadline)
    if strategy == "linear":
        # Basisfall aus den markierten Default-Werten (Handbuch 3.6)
        # (Fehlerwerte nie als Basis; ohne Default der Wert mit dem hoechsten Risiko)
        if db is not None and project_id is not None:
            categories = linear_categories(
                categories, load_default_values(db, project_id), load_error_values_by_category(db, project_id),
                load_value_risk_weights(db, project_id))
        return linear_expansion.generate(categories, rule_engine=rule_engine)
    if strategy == "t_wise":
        # REQ-3039: T-Wise mit konfigurierbarer Staerke
        return t_wise.generate(categories, t=t_strength, rule_engine=rule_engine)
    if strategy == "risk_based":
        # Fokus-Testfaelle nach Kategorie- und Wertgewichten (Gewichte aus der DB)
        if db is not None and project_id is not None:
            weighted, category_weights = load_risk_model(db, project_id, categories)
            # BUG K-07: Regeln beim Erzeugen beachten
            return risk_based_generate(
                weighted, rule_engine=rule_engine, category_weights=category_weights,
                defaults=load_default_values(db, project_id), count=risk_count,
            )
        # Fallback ohne Gewichte: wie each_choice
        return each_choice.generate(categories, rule_engine=rule_engine)
    if strategy == "mcdc":
        # Basis wie bei der Linearen Expansion: Default, sonst hoechstes Risiko, nie ein Fehlerwert
        if db is not None and project_id is not None:
            categories = linear_categories(
                categories, load_default_values(db, project_id), load_error_values_by_category(db, project_id),
                load_value_risk_weights(db, project_id))
        return mcdc.generate(categories, rule_engine=rule_engine)
    raise HTTPException(status_code=400, detail=f"Unbekannte Strategie: {strategy}")


# ---------------------------------------------------------------------------
# Regeln
# ---------------------------------------------------------------------------

def cat_id_to_name_map(db: Session, pid: int) -> Dict[int, str]:
    rows = db.query(models.Category.id, models.Category.name).filter(
        models.Category.project_id == pid
    ).all()
    return {cid: name for cid, name in rows}


def load_rules_structured(db: Session, pid: int) -> Dict[str, list]:
    """
    Lädt alle Regeln für ein Projekt:
    {
      "exclude": [(if_cat_id, if_value, then_cat_id, then_value), ...],
      "dependency": [(if_cat_id, if_value, then_cat_id, then_value), ...],
      "combine": [(if_cat_id, if_value, target_cat_id, [values...]), ...],
    }
    """
    rules = db.query(models.Rule).filter(models.Rule.project_id == pid).all()
    out: Dict[str, list] = {"exclude": [], "dependency": [], "combine": []}
    for r in rules:
        t = (r.if_category_id, r.if_value, r.then_category_id, r.then_value)
        if r.type == "exclude":
            out["exclude"].append(t)
        elif r.type == "dependency":
            out["dependency"].append(t)
        elif r.type == "combine":
            values: list = []
            if r.then_values_json:
                try:
                    values = json.loads(r.then_values_json)
                except Exception:
                    values = []
            out["combine"].append((r.if_category_id, r.if_value, r.then_category_id, values))
    return out


def find_unreachable_values(catmap: Dict[str, List[str]], result: List[Dict[str, str]],
                            rule_engine=None) -> List[str]:
    """Werte, die in keinem Testfall vorkommen. B-20.

    BUG K-07: "durch die Regeln in keinem Testfall erreichbar" nur, wenn der Wert
    tatsaechlich in keinem gueltigen Testfall vorkommen KANN. Fehlt ein erreichbarer
    Wert nur in dieser Generierung, wird das gesondert gemeldet.
    """
    from combinatorics.feasibility import FeasibilityChecker
    checker = FeasibilityChecker(catmap, rule_engine) if rule_engine is not None else None
    present = {(cat, tc.get(cat)) for tc in result for cat in catmap}
    warnings: List[str] = []
    for cat_name, values in catmap.items():
        for val in values:
            if (cat_name, val) in present:
                continue
            if checker is not None and not checker.is_feasible({cat_name: val}):
                warnings.append(f"Wert '{val}' ({cat_name}) ist durch die Regeln in keinem Testfall erreichbar.")
            else:
                warnings.append(f"Wert '{val}' ({cat_name}) kommt in dieser Generierung nicht vor.")
    return warnings


def apply_business_rules(
    pid: int,
    assignments: List[Dict[str, str]],
    db: Session,
    catmap: Dict[str, List[str]] = None,
) -> Tuple[List[Dict[str, str]], List[str]]:
    """
    Wendet alle Geschäftsregeln auf die Testfälle an.
    Reihenfolge: CombineRule → ForbiddenRule → DependencyRule
    + finaler Validierungs-Filter + unreachable values (B-20)

    Returns:
        Tuple von (unique_testcases, warnings)
    """
    from .hierarchy import ValueTree
    id2name = cat_id_to_name_map(db, pid)
    tree = ValueTree(db, pid)  # REQ-6016: Oberwerte in Regeln stehen fuer ihre Blattklassen

    rules: list = []
    db_rules = db.query(models.Rule).filter(models.Rule.project_id == pid).all()
    for kind in ("combine", "exclude", "dependency"):  # Reihenfolge wie bisher
        for r in db_rules:
            if r.type != kind:
                continue
            if_name = id2name.get(r.if_category_id)
            then_name = id2name.get(r.then_category_id)
            if if_name and then_name:
                rules.extend(tree.engine_rules(r, if_name, then_name))

    # REQ-6001: Constraints laden und als ConstraintRule hinzufuegen
    constraints = db.query(models.Constraint).filter(
        models.Constraint.project_id == pid,
        models.Constraint.is_valid == True,  # noqa: E712
    ).all()

    # Mapping: category_name -> category_id
    name2id = {v: k for k, v in id2name.items()}

    # Mapping: (category_id, value_name) -> value_id
    all_values = db.query(models.Value).filter(
        models.Value.category_id.in_(id2name.keys())
    ).all()
    val_name_map: dict[tuple[int, str], int] = {}
    for v in all_values:
        val_name_map[(v.category_id, v.value)] = v.id

    for c in constraints:
        try:
            expression = tree.expand_expression(json.loads(c.expression_json))
            rules.append(ConstraintRule(
                expression=expression,
                category_map=name2id,
                value_map=val_name_map,
            ))
        except Exception as exc:  # noqa: BLE001 - jedes Problem fuehrt nur zum Ueberspringen
            # R-10: nicht still schlucken, sondern im Log nachvollziehbar machen
            import logging
            logging.getLogger(__name__).warning("Constraint %s uebersprungen: %s", c.id, exc)

    engine = RuleEngine(rules=rules)
    result = engine.apply(list(assignments))

    # B-20: Finaler Validierungs-Filter – entferne Testfälle die gegen Regeln verstoßen
    final_result = []
    for tc in result:
        if engine.is_combination_valid(tc):
            final_result.append(tc)

    seen: set = set()
    unique: List[Dict[str, str]] = []
    for a in final_result:
        key = tuple(sorted(a.items()))
        if key not in seen:
            seen.add(key)
            unique.append(a)

    # Unreachable values detection
    warnings: List[str] = []
    if catmap:
        warnings = find_unreachable_values(catmap, unique, engine)

    return unique, warnings


# ---------------------------------------------------------------------------
# Lösch-Hilfsfunktionen
# ---------------------------------------------------------------------------

def project_has_generations(db: Session, pid: int) -> bool:
    return db.query(models.Generation).filter(models.Generation.project_id == pid).first() is not None


def force_delete_project(db: Session, pid: int) -> None:
    gids = [g.id for g in db.query(models.Generation.id).filter(models.Generation.project_id == pid).all()]
    if gids:
        tids = [t.id for t in db.query(models.TestCase.id).filter(models.TestCase.generation_id.in_(gids)).all()]
        if tids:
            db.query(models.TestCaseValue).filter(models.TestCaseValue.testcase_id.in_(tids)).delete(synchronize_session=False)
            db.query(models.TestCase).filter(models.TestCase.id.in_(tids)).delete(synchronize_session=False)
        db.query(models.Generation).filter(models.Generation.id.in_(gids)).delete(synchronize_session=False)
    cids = [c.id for c in db.query(models.Category.id).filter(models.Category.project_id == pid).all()]
    if cids:
        db.query(models.Value).filter(models.Value.category_id.in_(cids)).delete(synchronize_session=False)
        db.query(models.Category).filter(models.Category.id.in_(cids)).delete(synchronize_session=False)
    # Projektbezogene Tabellen ohne ON DELETE CASCADE vorher leeren (keine verwaisten Reste).
    from .models.decision_table_constraint import DecisionTableConstraint
    from .models.project_membership import ProjectMembership
    db.query(DecisionTableConstraint).filter(DecisionTableConstraint.project_id == pid).delete(synchronize_session=False)
    db.query(ProjectMembership).filter(ProjectMembership.project_id == pid).delete(synchronize_session=False)
    db.query(models.ProjectAttachment).filter(models.ProjectAttachment.project_id == pid).delete(synchronize_session=False)
    db.query(models.Project).filter(models.Project.id == pid).delete(synchronize_session=False)


def delete_project(db: Session, pid: int, force: bool = False) -> None:
    """Ein Projekt loeschen. Ohne force: 409 bei Generierungen. Immer: alle Abhaengigkeiten entfernen."""
    from fastapi import HTTPException
    
    project = db.get(models.Project, pid)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    
    if not force and project_has_generations(db, pid):
        raise HTTPException(status_code=409, detail="Project has generations. Use force=true to delete.")
    
    # Alle abhaengigen Daten loeschen (wie force_delete_project)
    force_delete_project(db, pid)
    db.commit()


def force_delete_category(db: Session, cid: int) -> int:
    cat = db.get(models.Category, cid)
    if not cat:
        return 0
    pid = cat.project_id
    # B-18: TestCaseValue-Referenzen auf NULL setzen (nicht loeschen)
    db.query(models.TestCaseValue).filter(
        models.TestCaseValue.category_id == cid
    ).update(
        {models.TestCaseValue.category_id: None},
        synchronize_session=False
    )
    # REQ-6001 AK-10: Constraints, die diese Kategorie referenzieren, als ungueltig markieren
    _invalidate_constraints_for_category(db, pid, cid)
    db.query(models.Value).filter(models.Value.category_id == cid).delete(synchronize_session=False)
    db.delete(cat)
    return pid


def force_delete_value(db: Session, vid: int) -> int:
    v = db.get(models.Value, vid)
    if not v:
        return 0
    cid = v.category_id
    pid = db.get(models.Category, cid).project_id if db.get(models.Category, cid) else None
    # REQ-6001 AK-10: Constraints, die diesen Wert referenzieren, als ungueltig markieren
    if pid:
        _invalidate_constraints_for_value(db, pid, vid)
    db.query(models.TestCaseValue).filter(
        models.TestCaseValue.category_id == cid,
        models.TestCaseValue.value == v.value,
    ).delete(synchronize_session=False)
    db.delete(v)
    return cid


def _invalidate_constraints_for_category(db: Session, project_id: int, category_id: int) -> None:
    """Setzt alle Constraints auf is_valid=False, die category_id im expression referenzieren."""
    import json as json_mod
    for c in db.query(models.Constraint).filter(
        models.Constraint.project_id == project_id,
        models.Constraint.is_valid == True,
    ).all():
        expr = json_mod.loads(c.expression_json) if c.expression_json else {}
        if _expression_refs_category(expr, category_id):
            c.is_valid = False


def _invalidate_constraints_for_value(db: Session, project_id: int, value_id: int) -> None:
    """Setzt alle Constraints auf is_valid=False, die value_id im expression referenzieren."""
    import json as json_mod
    for c in db.query(models.Constraint).filter(
        models.Constraint.project_id == project_id,
        models.Constraint.is_valid == True,
    ).all():
        expr = json_mod.loads(c.expression_json) if c.expression_json else {}
        if _expression_refs_value(expr, value_id):
            c.is_valid = False


def _expression_refs_category(expr: dict, category_id: int) -> bool:
    """Prueft rekursiv, ob category_id im expression vorkommt."""
    if not isinstance(expr, dict):
        return False
    if expr.get("category_id") == category_id:
        return True
    for v in expr.values():
        if isinstance(v, dict) and _expression_refs_category(v, category_id):
            return True
        if isinstance(v, list):
            for item in v:
                if isinstance(item, dict) and _expression_refs_category(item, category_id):
                    return True
    return False


def _expression_refs_value(expr: dict, value_id: int) -> bool:
    """Prueft rekursiv, ob value_id im expression vorkommt (value_id oder in value_ids)."""
    if not isinstance(expr, dict):
        return False
    if expr.get("value_id") == value_id:
        return True
    if isinstance(expr.get("value_ids"), list) and value_id in expr["value_ids"]:
        return True
    for v in expr.values():
        if isinstance(v, dict) and _expression_refs_value(v, value_id):
            return True
        if isinstance(v, list):
            for item in v:
                if isinstance(item, dict) and _expression_refs_value(item, value_id):
                    return True
    return False


# ---------------------------------------------------------------------------
# Export / Status
# ---------------------------------------------------------------------------

def assignment_from_testcase(db: Session, tc_id: int) -> Dict[str, str]:
    from sqlalchemy import outerjoin
    rows = (
        db.query(models.TestCaseValue, models.Category.name)
        .outerjoin(models.Category, models.Category.id == models.TestCaseValue.category_id)
        .filter(models.TestCaseValue.testcase_id == tc_id)
        .all()
    )
    result = {}
    for tcv, cat_name in rows:
        # B-18: Falls Kategorie geloescht (cat_name=None), verwende gespeicherten category_name
        if cat_name is None:
            cat_name = tcv.category_name or f"cat#{tcv.category_id}"
        result[cat_name] = tcv.value
    return result


def status_for_assignment(pid: int, a: Dict[str, str], db: Session) -> str:
    rules = load_rules_structured(db, pid)
    id2name = cat_id_to_name_map(db, pid)
    for (if_cid, if_val, target_cid, target_values) in rules["combine"]:
        if not target_values:
            continue
        if_name = id2name.get(if_cid)
        target_name = id2name.get(target_cid)
        if not if_name or not target_name:
            continue
        if a.get(if_name) == if_val and a.get(target_name) in target_values:
            return f"combined:{target_name}={a.get(target_name)}"
    return "ok"


# ---------------------------------------------------------------------------
# REQ-3064: Multi-Range BVA Service
# ---------------------------------------------------------------------------

def apply_multi_range_bva_to_parameter(
    ranges: List[Dict],  # [{"min_val": "1", "max_val": "100", "allowed": True}, ...]
    points: int = 2,
) -> List[Dict]:
    """
    Erzeugt BVA-Werte für mehrere Bereiche und setzt is_error korrekt.
    
    Args:
        ranges: Liste von Dicts mit min_val, max_val, allowed
        points: 2, 3 oder 4 Werte pro Grenze
        
    Returns:
        Liste von Dicts: [{"name": "1", "is_error": False}, ...]
    """
    bva_ranges = [
        BVARange(
            r["min_val"], 
            r["max_val"], 
            r.get("allowed", True)
        ) 
        for r in ranges
    ]
    results = generate_multi_range_bva(bva_ranges, points)
    return [
        {"name": r.value, "is_error": r.is_error, "allowed": not r.is_error}
        for r in results
    ]


# ---------------------------------------------------------------------------
# Wert-Normalisierung
# ---------------------------------------------------------------------------

def normalize_value_by_vtype(vtype: str, raw: str) -> Tuple[Optional[str], Optional[str]]:
    """Normalisiert raw je nach vtype → (normalized, error_message)."""
    if raw is None:
        return None, "Kein Wert übergeben."
    s = str(raw).strip()

    if vtype == "string":
        return s, None

    if vtype == "integer":
        if re.fullmatch(r"[+-]?\d+", s):
            try:
                return str(int(s)), None
            except Exception:
                return None, "Wert ist kein gültiger Integer."
        return None, "Wert ist kein Integer (z. B. 42, -7)."

    if vtype == "number":
        s2 = s.replace(",", ".")
        try:
            f = float(s2)
            return format(f, "g"), None
        except Exception:
            return None, "Wert ist keine Zahl (z. B. 3.14 oder 3,14)."

    if vtype == "boolean":
        mapping = {
            "true": "true", "false": "false",
            "wahr": "true", "falsch": "false",
            "ja": "true", "nein": "false",
            "y": "true", "n": "false",
            "1": "true", "0": "false",
        }
        key = s.lower()
        if key in mapping:
            return mapping[key], None
        return None, "Wert ist kein Boolean (true/false, ja/nein, 1/0)."

    if vtype == "date":
        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
            try:
                dt = datetime.strptime(s, fmt)
                return dt.strftime("%Y-%m-%d"), None
            except ValueError:
                pass
        return None, "Datum nicht erkennbar (YYYY-MM-DD, DD.MM.YYYY, DD/MM/YYYY)."

    return s, None


def bool_from_form(value: str) -> bool:
    """Checkbox-Wert aus HTML-Form ('on', 'true', '1', ...) in bool wandeln."""
    return str(value).strip().lower() in ("1", "true", "on", "yes", "y")


# ---------------------------------------------------------------------------
# REQ-3051: Risikoabdeckungs-Zusammenfassung
# ---------------------------------------------------------------------------

def calculate_generation_risk_summary(
    testcases: list[dict],
    value_risk_map: dict[str, float],
    num_categories: int,
    category_risk_map: Optional[dict[str, dict[str, float] | list[tuple[str, float]]]] = None,
    forbidden_rules: Optional[list] = None,
) -> dict:
    """
    Berechnet Risikoabdeckungs-Kennzahlen für eine gesamte Generierung.
    
    Args:
        testcases: Liste der Testfälle mit risk_coverage-Werten
        value_risk_map: Mapping von Wert-String zu risk_weight
        num_categories: Anzahl Kategorien im Projekt
        category_risk_map: Optionales Mapping pro Kategorie für die absolute All-Combinations-Basis
        forbidden_rules: Optional Liste verbotener Kombinationen (Tuple oder dict)
    
    Returns:
        {
            "total_risk": float,          # Summe aller risk_coverage
            "max_possible_risk": float,   # Theoretisches Maximum
            "risk_coverage_percent": float,  # Prozentsatz 0-100
            "testcase_count": int,
        }
    """
    if not testcases or not value_risk_map:
        return {
            "total_risk": 0.0,
            "max_possible_risk": 0.0,
            "risk_coverage_percent": 0.0,
            "testcase_count": len(testcases),
        }

    if category_risk_map is not None:
        max_possible_risk = calculate_all_combinations_max_risk(
            category_risk_map,
            forbidden_rules=forbidden_rules,
        )
    else:
        max_weight = max(value_risk_map.values(), default=1.0)
        max_per_testcase = num_categories * max_weight
        max_possible_risk = len(testcases) * max_per_testcase

    total_risk = sum(tc.get("risk_coverage", 0.0) for tc in testcases)
    percent = round((total_risk / max_possible_risk * 100), 1) if max_possible_risk > 0 else 0.0

    return {
        "total_risk": total_risk,
        "max_possible_risk": max_possible_risk,
        "risk_coverage_percent": percent,
        "testcase_count": len(testcases),
    }
