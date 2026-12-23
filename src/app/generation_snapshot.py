"""Modellstand an der Generierung: Schnappschuss, Fingerabdruck und Unterschiede.

Bei jeder neuen Generierung wird festgehalten, aus welchem Testmodell sie entstand. Der Schnappschuss
enthaelt nur, was Testfaelle und erwartete Ergebnisse beeinflusst: Kategorien und Werte (mit Risiko,
Fehlerwert, Typ, Standardwert), klassische Regeln, logische Constraints und Orakel-Regeln. Reihenfolge
von Kategorien und Werten, Projektinfo, Anhaenge und Seeds gehoeren nicht dazu.

Die IDs bleiben im Schnappschuss, damit Umbenennungen als solche erkannt werden (und spaeter bei der
stabilen Neugenerierung Werte zugeordnet werden koennen); in den Fingerabdruck gehen sie nicht ein.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from . import models

SNAPSHOT_VERSION = 1


def _load(text: Optional[str]) -> Any:
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return text


def build(db: Session, project_id: int) -> Dict[str, Any]:
    """Aktueller Modellstand eines Projekts (nur testrelevante Teile)."""
    cats = (db.query(models.Category).filter(models.Category.project_id == project_id)
            .order_by(models.Category.order_index, models.Category.id).all())
    cat_ids = [c.id for c in cats]
    values: Dict[int, List[models.Value]] = {}
    if cat_ids:
        for v in (db.query(models.Value).filter(models.Value.category_id.in_(cat_ids))
                  .order_by(models.Value.order_index, models.Value.id)):
            values.setdefault(v.category_id, []).append(v)
    rules = db.query(models.Rule).filter(models.Rule.project_id == project_id).order_by(models.Rule.id).all()
    cons = (db.query(models.Constraint).filter(models.Constraint.project_id == project_id)
            .order_by(models.Constraint.id).all())
    oracle = (db.query(models.OracleRule).filter(models.OracleRule.project_id == project_id)
              .order_by(models.OracleRule.order_index, models.OracleRule.id).all())
    return {
        "version": SNAPSHOT_VERSION,
        "categories": [{
            "id": c.id, "name": c.name, "is_result": bool(c.is_result), "type": c.category_type or "standard",
            "risk": c.risk_weight or 1,
            "values": [{"id": v.id, "value": v.value, "risk": v.risk_weight or 1, "allowed": bool(v.allowed),
                        "vtype": v.vtype or "string", "default": bool(v.is_default),
                        "parent": v.parent_value_id} for v in values.get(c.id, [])],
        } for c in cats],
        "rules": [{"id": r.id, "type": r.type, "if_category": r.if_category_id, "if_value": r.if_value,
                   "then_category": r.then_category_id, "then_value": r.then_value or "",
                   "then_values": _load(r.then_values_json)} for r in rules],
        "constraints": [{"id": c.id, "name": c.name, "kind": c.kind, "expression": _load(c.expression_json),
                         "valid": bool(c.is_valid)} for c in cons],
        "oracle_rules": [{"id": o.id, "name": o.name, "condition": _load(o.condition_json),
                          "result_category": o.result_category_id, "result_value": o.result_value,
                          "valid": bool(o.is_valid)} for o in oracle],
    }


def _cat_names(snap: Dict[str, Any]) -> Dict[int, str]:
    return {c["id"]: c["name"] for c in snap.get("categories", [])}


def _value_names(snap: Dict[str, Any]) -> Dict[int, str]:
    return {v["id"]: f'{c["name"]}={v["value"]}' for c in snap.get("categories", []) for v in c["values"]}


def _named(obj: Any, cats: Dict[int, str], vals: Dict[int, str]) -> Any:
    """IDs in Ausdruecken (category_id, value_id) durch Namen ersetzen, damit Vergleiche ID-unabhaengig sind."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k == "category_id" and isinstance(v, int):
                out[k] = cats.get(v, f"#{v}")
            elif k == "value_id" and isinstance(v, int):
                out[k] = vals.get(v, f"#{v}")
            else:
                out[k] = _named(v, cats, vals)
        return out
    if isinstance(obj, list):
        return [_named(x, cats, vals) for x in obj]
    return obj


def _dump(obj: Any, snap: Dict[str, Any]) -> str:
    return json.dumps(_named(obj, _cat_names(snap), _value_names(snap)), sort_keys=True, ensure_ascii=False)


def _canonical(snap: Dict[str, Any]) -> Any:
    """Inhalt ohne IDs und ohne Reihenfolge von Kategorien und Werten (Orakel-Reihenfolge zaehlt)."""
    names = _cat_names(snap)
    cats = sorted(
        [c["name"], c["is_result"], c["type"], c["risk"],
         sorted([v["value"], v["risk"], v["allowed"], v["vtype"], v["default"], v["parent"] is not None]
                for v in c["values"])]
        for c in snap.get("categories", []))
    rules = sorted([r["type"], names.get(r["if_category"], "?"), r["if_value"], names.get(r["then_category"], "?"),
                    r["then_value"], json.dumps(r["then_values"], sort_keys=True)] for r in snap.get("rules", []))
    cons = sorted([c["name"], c["kind"], _dump(c["expression"], snap), c["valid"]]
                  for c in snap.get("constraints", []))
    oracle = [[o["name"], _dump(o["condition"], snap), names.get(o["result_category"], "?"),
               o["result_value"], o["valid"]] for o in snap.get("oracle_rules", [])]
    return [cats, rules, cons, oracle]


def fingerprint(snap: Dict[str, Any]) -> str:
    payload = json.dumps(_canonical(snap), ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def stamp(db: Session, gen: models.Generation) -> None:
    """Schnappschuss und Fingerabdruck an einer neuen Generierung speichern."""
    snap = build(db, gen.project_id)
    gen.model_snapshot = json.dumps(snap, ensure_ascii=False)
    gen.model_hash = fingerprint(snap)


def stored(gen: models.Generation) -> Optional[Dict[str, Any]]:
    if not gen.model_snapshot:
        return None
    try:
        snap = json.loads(gen.model_snapshot)
    except ValueError:
        return None
    return snap if isinstance(snap, dict) else None


def rename_value(snap: Dict[str, Any], category_id: int, value_id: int, old: str, new: str) -> bool:
    """Umbenennung eines Werts im Schnappschuss nachziehen (Wertreferenzierung).

    Wie beim Umbenennen im Modell gehen Regeln und Orakel-Ergebnisse dieser Kategorie mit.
    Liefert True, wenn sich etwas geaendert hat.
    """
    hit = False
    for c in snap.get("categories", []):
        if c.get("id") != category_id:
            continue
        for v in c.get("values", []):
            if v.get("id") == value_id and v.get("value") == old:
                v["value"] = new
                hit = True
    if not hit:
        return False
    for r in snap.get("rules", []):
        if r.get("if_category") == category_id and r.get("if_value") == old:
            r["if_value"] = new
        if r.get("then_category") == category_id:
            if r.get("then_value") == old:
                r["then_value"] = new
            if isinstance(r.get("then_values"), list):
                r["then_values"] = [new if x == old else x for x in r["then_values"]]
    for o in snap.get("oracle_rules", []):
        if o.get("result_category") == category_id and o.get("result_value") == old:
            o["result_value"] = new
    return True


def changed(gen: models.Generation, current_hash: str) -> Optional[bool]:
    """True/False, ob sich das Modell seit der Generierung geaendert hat; None ohne Schnappschuss."""
    return None if not gen.model_hash else gen.model_hash != current_hash


# ---------------------------------------------------------------------------
# Unterschiede
# ---------------------------------------------------------------------------

_CAT_FIELDS = ("is_result", "type", "risk")
_VALUE_FIELDS = ("risk", "allowed", "vtype", "default")


def _fields(old: dict, new: dict, keys) -> List[Dict[str, Any]]:
    return [{"field": k, "old": old.get(k), "new": new.get(k)} for k in keys if old.get(k) != new.get(k)]


def _rule_text(r: dict, names: Dict[int, str]) -> Dict[str, Any]:
    then = r["then_values"] if isinstance(r["then_values"], list) and r["then_values"] else r["then_value"]
    return {"type": r["type"], "if_category": names.get(r["if_category"], "?"), "if_value": r["if_value"],
            "then_category": names.get(r["then_category"], "?"),
            "then_value": ", ".join(then) if isinstance(then, list) else then}


def diff(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    """Unterschiede zwischen zwei Schnappschuessen: hinzugefuegt, entfernt, umbenannt, geaendert."""
    out: Dict[str, List[Dict[str, Any]]] = {"categories": [], "values": [], "rules": [], "constraints": [],
                                            "oracle_rules": []}
    old_cats = {c["id"]: c for c in old.get("categories", [])}
    new_cats = {c["id"]: c for c in new.get("categories", [])}
    for cid, c in new_cats.items():
        o = old_cats.get(cid)
        if o is None:
            out["categories"].append({"change": "added", "name": c["name"]})
            continue
        fields = _fields(o, c, _CAT_FIELDS)
        if o["name"] != c["name"]:
            out["categories"].append({"change": "renamed", "name": c["name"], "old_name": o["name"],
                                      "fields": fields})
        elif fields:
            out["categories"].append({"change": "modified", "name": c["name"], "fields": fields})
        old_vals = {v["id"]: v for v in o["values"]}
        new_vals = {v["id"]: v for v in c["values"]}
        for vid, v in new_vals.items():
            ov = old_vals.get(vid)
            if ov is None:
                out["values"].append({"change": "added", "category": c["name"], "name": v["value"]})
                continue
            vf = _fields(ov, v, _VALUE_FIELDS)
            if ov["value"] != v["value"]:
                out["values"].append({"change": "renamed", "category": c["name"], "name": v["value"],
                                      "old_name": ov["value"], "fields": vf})
            elif vf:
                out["values"].append({"change": "modified", "category": c["name"], "name": v["value"], "fields": vf})
        for vid, ov in old_vals.items():
            if vid not in new_vals:
                out["values"].append({"change": "removed", "category": c["name"], "name": ov["value"]})
    for cid, o in old_cats.items():
        if cid not in new_cats:
            out["categories"].append({"change": "removed", "name": o["name"], "value_count": len(o["values"])})

    old_names, new_names = _cat_names(old), _cat_names(new)
    old_rules = {json.dumps(_rule_text(r, old_names), sort_keys=True): r for r in old.get("rules", [])}
    new_rules = {json.dumps(_rule_text(r, new_names), sort_keys=True): r for r in new.get("rules", [])}
    for key, r in new_rules.items():
        if key not in old_rules:
            out["rules"].append({"change": "added", **_rule_text(r, new_names)})
    for key, r in old_rules.items():
        if key not in new_rules:
            out["rules"].append({"change": "removed", **_rule_text(r, old_names)})

    def comparable(snap: Dict[str, Any], x: dict, keys) -> str:
        data = {k: x.get(k) for k in keys}
        if "result_category" in data:
            data["result_category"] = _cat_names(snap).get(data["result_category"], "?")
        return _dump(data, snap)

    for kind, keys in (("constraints", ("kind", "expression", "valid")),
                       ("oracle_rules", ("condition", "result_category", "result_value", "valid"))):
        olds = {x["id"]: x for x in old.get(kind, [])}
        news = {x["id"]: x for x in new.get(kind, [])}
        for xid, x in news.items():
            o = olds.get(xid)
            if o is None:
                out[kind].append({"change": "added", "name": x["name"]})
            elif o["name"] != x["name"]:
                out[kind].append({"change": "renamed", "name": x["name"], "old_name": o["name"]})
            elif comparable(old, o, keys) != comparable(new, x, keys):
                out[kind].append({"change": "modified", "name": x["name"]})
        for xid, o in olds.items():
            if xid not in news:
                out[kind].append({"change": "removed", "name": o["name"]})
    old_order = [o["id"] for o in old.get("oracle_rules", [])]
    new_order = [x["id"] for x in new.get("oracle_rules", [])]
    if set(old_order) == set(new_order) and old_order != new_order:
        out["oracle_rules"].append({"change": "reordered", "name": ""})   # erste passende Regel gewinnt
    return out


def rebind(snap: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    """IDs eines Schnappschusses auf ein wiederhergestelltes Projekt umschreiben (Zuordnung ueber Namen).

    Nach dem Wiederherstellen einer Datensicherung haben Kategorien, Werte und Regeln neue IDs. Ohne
    Zuordnung erschiene beim Vergleich alles als entfernt und neu angelegt. Nicht zuordenbare Elemente
    erhalten negative IDs und bleiben so von allen aktuellen verschieden.
    """
    cur_cats = {c["name"]: c for c in current.get("categories", [])}
    cat_map: Dict[int, int] = {}
    val_map: Dict[int, int] = {}
    fake = [0]

    def missing() -> int:
        fake[0] -= 1
        return fake[0]

    for c in snap.get("categories", []):
        cc = cur_cats.get(c["name"])
        cat_map[c["id"]] = cc["id"] if cc else missing()
        cur_vals = {v["value"]: v["id"] for v in cc["values"]} if cc else {}
        for v in c["values"]:
            val_map[v["id"]] = cur_vals.get(v["value"]) or missing()

    def ids(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: (cat_map.get(v, v) if k == "category_id" and isinstance(v, int)
                        else val_map.get(v, v) if k == "value_id" and isinstance(v, int) else ids(v))
                    for k, v in obj.items()}
        if isinstance(obj, list):
            return [ids(x) for x in obj]
        return obj

    out = json.loads(json.dumps(snap))
    for c in out.get("categories", []):
        c["id"] = cat_map[c["id"]]
        for v in c["values"]:
            v["id"] = val_map[v["id"]]
            if v.get("parent") is not None:
                v["parent"] = val_map.get(v["parent"], v["parent"])
    for r in out.get("rules", []):
        r["if_category"] = cat_map.get(r["if_category"], r["if_category"])
        r["then_category"] = cat_map.get(r["then_category"], r["then_category"])
    for kind in ("constraints", "oracle_rules"):
        cur = {x["name"]: x["id"] for x in current.get(kind, [])}
        for x in out.get(kind, []):
            x["id"] = cur.get(x["name"]) or missing()
            if "expression" in x:
                x["expression"] = ids(x["expression"])
            if "condition" in x:
                x["condition"] = ids(x["condition"])
            if "result_category" in x:
                x["result_category"] = cat_map.get(x["result_category"], x["result_category"])
    return out
