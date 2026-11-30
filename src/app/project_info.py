"""Projektinformationen (angelehnt an ISTQB-Testplan und ISO/IEC/IEEE 29119-3).

Ein Schema fuer API, Modelldatei (camelCase-Aliase) und Datensicherung (snake_case).
Gespeichert als JSON in projects.info_json; Dateianhaenge liegen in project_attachments.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Steuerzeichen ausser Tab/Zeilenumbruch (mehrzeilige Felder) bzw. ganz ohne Umbruch (einzeilige Felder)
_CTRL_MULTI = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CTRL_SINGLE = re.compile(r"[\x00-\x1f\x7f]")

TEXT_MAX = 20_000
DESCRIPTION_MAX = 100_000


def _single(v: str) -> str:
    if _CTRL_SINGLE.search(v):
        raise ValueError("Steuerzeichen oder Zeilenumbrueche sind hier nicht erlaubt.")
    return v.strip()


def _multi(v: str) -> str:
    if _CTRL_MULTI.search(v):
        raise ValueError("Steuerzeichen sind nicht erlaubt.")
    return v.replace("\r\n", "\n")


class _Base(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")


class RequirementRef(_Base):
    """Anforderung der Testbasis, z. B. ein Jira-Ticket."""
    id: str = Field(default="", max_length=100)
    title: str = Field(default="", max_length=500)
    link: str = Field(default="", max_length=2000)

    @field_validator("id", "title")
    @classmethod
    def check_single(cls, v: str) -> str:
        return _single(v)

    @field_validator("link")
    @classmethod
    def check_link(cls, v: str) -> str:
        v = _single(v)
        if v and not re.match(r"^https?://", v, re.IGNORECASE):
            raise ValueError("Der Link muss mit http:// oder https:// beginnen.")
        return v


class Stakeholder(_Base):
    """Beteiligte Person mit Rolle und Kontakt."""
    name: str = Field(default="", max_length=200)
    role: str = Field(default="", max_length=200)
    contact: str = Field(default="", max_length=300)

    @field_validator("name", "role", "contact")
    @classmethod
    def check_single(cls, v: str) -> str:
        return _single(v)


class ProjectRisk(_Base):
    """Projektrisiko mit Stufe und Massnahme."""
    risk: str = Field(default="", max_length=2000)
    level: Literal["", "low", "medium", "high"] = ""
    mitigation: str = Field(default="", max_length=2000)

    @field_validator("risk", "mitigation")
    @classmethod
    def check_multi(cls, v: str) -> str:
        return _multi(v)


class ProjectInfo(_Base):
    """Alle Projektinformationen; leere Felder sind erlaubt."""
    # Allgemein
    description: str = Field(default="", max_length=DESCRIPTION_MAX)
    test_object: str = Field(default="", max_length=300, alias="testObject")
    test_object_version: str = Field(default="", max_length=100, alias="testObjectVersion")
    objectives: str = Field(default="", max_length=TEXT_MAX)
    scope_in: str = Field(default="", max_length=TEXT_MAX, alias="scopeIn")
    scope_out: str = Field(default="", max_length=TEXT_MAX, alias="scopeOut")
    assumptions: str = Field(default="", max_length=TEXT_MAX)
    # Testbasis
    requirements: List[RequirementRef] = Field(default_factory=list, max_length=500)
    # Testumgebung
    env_hardware: str = Field(default="", max_length=TEXT_MAX, alias="envHardware")
    env_software: str = Field(default="", max_length=TEXT_MAX, alias="envSoftware")
    env_network: str = Field(default="", max_length=TEXT_MAX, alias="envNetwork")
    env_test_data: str = Field(default="", max_length=TEXT_MAX, alias="envTestData")
    # Beteiligte
    stakeholders: List[Stakeholder] = Field(default_factory=list, max_length=200)
    # Kriterien und Risiken
    entry_criteria: str = Field(default="", max_length=TEXT_MAX, alias="entryCriteria")
    exit_criteria: str = Field(default="", max_length=TEXT_MAX, alias="exitCriteria")
    risks: List[ProjectRisk] = Field(default_factory=list, max_length=200)

    @field_validator("test_object", "test_object_version")
    @classmethod
    def check_single(cls, v: str) -> str:
        return _single(v)

    @field_validator("description", "objectives", "scope_in", "scope_out", "assumptions",
                     "env_hardware", "env_software", "env_network", "env_test_data",
                     "entry_criteria", "exit_criteria")
    @classmethod
    def check_multi(cls, v: str) -> str:
        return _multi(v)

    def is_empty(self) -> bool:
        return self == ProjectInfo()


class AttachmentRef(_Base):
    """Eintrag eines Dateianhangs (ohne Inhalt) fuer Modelldatei und Anzeige."""
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(default="application/octet-stream", max_length=150, alias="contentType")
    size: int = Field(default=0, ge=0)


# ---------------------------------------------------------------------------
# Speicherung
# ---------------------------------------------------------------------------

def load_info(raw: Optional[str]) -> ProjectInfo:
    """Liest info_json; defekte oder fehlende Daten ergeben leere Informationen."""
    if not raw:
        return ProjectInfo()
    try:
        return ProjectInfo.model_validate(json.loads(raw))
    except (ValueError, TypeError):
        return ProjectInfo()


def dump_info(info: ProjectInfo) -> Optional[str]:
    """Serialisiert die Informationen (snake_case); leer ergibt NULL."""
    if info.is_empty():
        return None
    return json.dumps(info.model_dump(mode="json"), ensure_ascii=False)


# ---------------------------------------------------------------------------
# Dateianhaenge
# ---------------------------------------------------------------------------

def max_attachment_bytes() -> int:
    """Limit je Datei (Standard 10 MB, ueber GREAT_MAX_ATTACHMENT_MB einstellbar)."""
    try:
        mb = int(os.getenv("GREAT_MAX_ATTACHMENT_MB", "10"))
    except ValueError:
        mb = 10
    return max(1, mb) * 1024 * 1024


MAX_ATTACHMENTS_PER_PROJECT = 50

# Inhaltstypen, die beim Herunterladen unveraendert ausgeliefert werden; alles andere als Binaerdaten
SAFE_CONTENT_TYPES = {
    "application/pdf", "text/plain", "text/csv", "text/markdown", "application/json",
    "image/png", "image/jpeg", "image/gif", "image/webp",
    "application/zip", "application/xml",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/msword", "application/vnd.ms-excel", "application/vnd.ms-powerpoint",
}


def clean_filename(name: Optional[str]) -> str:
    """Nur der Dateiname, ohne Pfad und Steuerzeichen, hoechstens 255 Zeichen."""
    base = re.split(r"[\\/]", name or "")[-1]
    base = unicodedata.normalize("NFC", base)
    base = _CTRL_SINGLE.sub("", base).strip().strip(".")
    if not base:
        base = "Anhang"
    if len(base) > 255:
        stem, dot, ext = base.rpartition(".")
        base = (stem[: 255 - len(ext) - 1] + "." + ext) if dot and len(ext) < 20 else base[:255]
    return base


def safe_content_type(content_type: Optional[str]) -> str:
    ct = (content_type or "").split(";")[0].strip().lower()
    return ct if ct in SAFE_CONTENT_TYPES else "application/octet-stream"
