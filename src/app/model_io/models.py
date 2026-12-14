"""REQ-6013: Pydantic-Modelle fuer das G.R.E.A.T. Modell-Format.

Single Source of Truth fuer Export/Import.
Schema-Version 1: entspricht dem Backup v2.0 Format, aber pro-Projekt.
Unterstuetzt sowohl snake_case (intern) als auch camelCase (YAML/JSON).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator
from ..name_validation import check_expression_size, reject_control_chars  # BUG A-02
from ..project_info import AttachmentRef, ProjectInfo


# ---------------------------------------------------------------------------
# Wert
# ---------------------------------------------------------------------------

class ModelValue(BaseModel):
    """Ein Wert innerhalb einer Kategorie."""
    value: str = Field(min_length=0, max_length=500)
    risk_weight: int = Field(default=1, ge=1, le=10, alias="riskWeight")
    vtype: str = Field(default="string")
    allowed: bool = Field(default=True)
    order_index: int = Field(default=0, ge=0, alias="orderIndex")
    is_default: bool = Field(default=False, alias="isDefault")

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")  # BUG A-13

    @field_validator("vtype")
    @classmethod
    def validate_vtype(cls, v: str) -> str:
        valid = {"string", "number", "date", "time", "boolean", "email", "text"}
        if v not in valid:
            raise ValueError(f"vtype must be one of {sorted(valid)}, got '{v}'")
        return v


# ---------------------------------------------------------------------------
# Kategorie
# ---------------------------------------------------------------------------

class ModelCategory(BaseModel):
    """Eine Kategorie mit ihren Werten."""
    name: str = Field(min_length=1, max_length=200)
    order_index: int = Field(default=0, ge=0, alias="orderIndex")
    is_result: bool = Field(default=False, alias="isResult")
    category_type: str = Field(default="standard", alias="categoryType")
    # Kategoriegewicht fuer die risikobasierte Generierung
    risk_weight: int = Field(default=1, ge=1, le=10, alias="riskWeight")
    values: List[ModelValue] = Field(default_factory=list)

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")  # BUG A-13

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        return reject_control_chars(v)  # BUG A-02

    @field_validator("category_type")
    @classmethod
    def validate_category_type(cls, v: str) -> str:
        valid = {"standard", "cause", "effect"}
        if v not in valid:
            raise ValueError(f"category_type must be one of {sorted(valid)}, got '{v}'")
        return v


# ---------------------------------------------------------------------------
# Regel
# ---------------------------------------------------------------------------

class ModelRule(BaseModel):
    """Abhaengigkeitsregel (Referenzen ueber Namen, nicht IDs)."""
    type: str = Field(default="dependency")
    name: Optional[str] = Field(default=None, max_length=200)
    if_category_name: str = Field(alias="ifCategoryName")
    if_value: str = Field(alias="ifValue")
    then_category_name: str = Field(alias="thenCategoryName")
    then_value: str = Field(default="", alias="thenValue")
    then_values_json: Optional[str] = Field(default=None, alias="thenValuesJson")

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")  # BUG A-13

    @field_validator("type")
    @classmethod
    def validate_rule_type(cls, v: str) -> str:
        valid = {"dependency", "combine", "exclude"}
        if v not in valid:
            raise ValueError(f"rule type must be one of {sorted(valid)}, got '{v}'")
        return v


# ---------------------------------------------------------------------------
# Decision Constraint (optional, wenn EPIC-20 aktiv)
# ---------------------------------------------------------------------------

class ModelDecisionConstraint(BaseModel):
    """Constraint fuer Entscheidungstabelle."""
    constraint_type: str = Field(alias="constraintType")
    # Kategorienamen: Liste fuer E/O/I, {"from", "to"} fuer R/M (aeltere Dateien: IDs)
    targets: Union[List[Union[str, int]], Dict[str, Union[str, int]]] = Field(default_factory=dict)
    description: Optional[str] = None

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")  # BUG A-13


# ---------------------------------------------------------------------------
# Orakel-Regel: WENN Bedingung DANN Ergebniskategorie = Wert (Namen statt IDs)
# ---------------------------------------------------------------------------

class ModelOracleRule(BaseModel):
    """Orakel-Regel; condition wie Constraint-Ausdruecke, None = gilt immer (Sonst-Regel).

    Die Reihenfolge der Liste ist die Prioritaet (erste passende Regel gewinnt).
    """
    name: str = Field(min_length=1, max_length=300)
    condition: Optional[Dict[str, Any]] = None
    result_category: str = Field(alias="resultCategory", min_length=1)
    result_value: str = Field(alias="resultValue", min_length=1, max_length=500)
    is_valid: bool = Field(default=True)

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")


# ---------------------------------------------------------------------------
# REQ-6001 AK-10: Logischer Constraint (Referenzen ueber Namen, nicht IDs)
# ---------------------------------------------------------------------------

class ModelConstraint(BaseModel):
    """REQ-6001: Logischer Constraint fuer Modell-Export/Import.

    expression verwendet category_name und value_name statt IDs,
    analog zu ModelRule.
    """
    name: str = Field(min_length=1, max_length=300)
    kind: str = Field(description="'forbid' oder 'implies'")
    expression: Dict[str, Any] = Field(default_factory=dict, description="JSON-AST mit category_name/value_name")
    is_valid: bool = Field(default=True)

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")  # BUG A-13

    @field_validator("kind")
    @classmethod
    def validate_kind(cls, v: str) -> str:
        if v not in ("forbid", "implies"):
            raise ValueError(f"kind must be 'forbid' or 'implies', got '{v}'")
        return v

    @field_validator("expression")
    @classmethod
    def _limit_expression_size(cls, v):
        return v if v is None else check_expression_size(v)


# ---------------------------------------------------------------------------
# REQ-6009 / BUG A-13: Seed-Satz (Belegung ueber Kategorienamen)
# ---------------------------------------------------------------------------

class ModelSeedSet(BaseModel):
    """Seed-Satz mit Pflicht-Testfaellen; je Fall {Kategorie: Wert oder null}."""

    name: str = Field(min_length=1, max_length=300)
    cases: List[Dict[str, Optional[str]]] = Field(default_factory=list)

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")


# ---------------------------------------------------------------------------
# Gespeicherte Entscheidungstabelle (Verweise ueber Kategorienamen)
# ---------------------------------------------------------------------------

class ModelDecisionTableRule(BaseModel):
    """Eine Regel: Ursachen Y/N/- (oder Wert), Wirkungen X/Text/- oder null."""

    causes: Dict[str, str] = Field(default_factory=dict)
    effects: Dict[str, Optional[str]] = Field(default_factory=dict)

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")


class ModelDecisionTable(BaseModel):
    effect_mode: str = Field(default="binary", alias="effectMode")
    rules: List[ModelDecisionTableRule] = Field(default_factory=list)

    model_config = ConfigDict(frozen=False, populate_by_name=True, extra="forbid")

    @field_validator("effect_mode")
    @classmethod
    def validate_effect_mode(cls, v: str) -> str:
        if v not in ("binary", "text"):
            raise ValueError(f"effectMode must be 'binary' or 'text', got '{v}'")
        return v


# ---------------------------------------------------------------------------
# Hauptmodell
# ---------------------------------------------------------------------------

class GreatModel(BaseModel):
    """Vollstaendiges Testmodell eines G.R.E.A.T.-Projekts.

    Nicht enthalten: Generierungen, Benutzer, IDs, Zeitstempel.
    Referenzen innerhalb der Datei erfolgen ueber Namen.
    """
    # Restbefund 9b: Pflichtfeld und echte Zahl ("1" als Text wird abgelehnt)
    schema_version: int = Field(alias="schemaVersion", strict=True)
    project_name: str = Field(min_length=1, max_length=200, alias="projectName")

    @field_validator("project_name")
    @classmethod
    def validate_project_name(cls, v: str) -> str:
        return reject_control_chars(v)  # BUG A-02

    categories: List[ModelCategory] = Field(default_factory=list)
    rules: List[ModelRule] = Field(default_factory=list)
    decision_constraints: List[ModelDecisionConstraint] = Field(
        default_factory=list,
        alias="decisionConstraints",
    )
    constraints: List[ModelConstraint] = Field(
        default_factory=list,
        alias="constraints",
    )
    oracle_rules: List[ModelOracleRule] = Field(default_factory=list, alias="oracleRules")

    # REQ-6009 / BUG A-13: Seed-Saetze gehoeren zum Modell
    seed_sets: List[ModelSeedSet] = Field(default_factory=list, alias="seedSets")
    # Gespeicherte Entscheidungstabelle (optional)
    decision_table: Optional[ModelDecisionTable] = Field(default=None, alias="decisionTable")
    # Projektinformationen (optional); Anhaenge nur als Liste, ihr Inhalt geht nur in die Datensicherung
    project_info: Optional[ProjectInfo] = Field(default=None, alias="projectInfo")
    attachments: List[AttachmentRef] = Field(default_factory=list)

    model_config = ConfigDict(
        populate_by_name=True,
        frozen=False,
        extra="forbid",  # BUG A-13: Tippfehler wie "categoriez" werden abgelehnt
    )

    @field_validator("schema_version")
    @classmethod
    def validate_schema_version(cls, v: int) -> int:
        if v < 1:
            raise ValueError(f"schemaVersion must be >= 1, got {v}")
        return v