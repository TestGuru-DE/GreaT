from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, LargeBinary
from sqlalchemy.orm import relationship, deferred
from ..database import Base
from sqlalchemy import Boolean

# REQ-4023: Import User first (ProjectMembership references it), then ProjectMembership
from .auth import User  # noqa: F401
from .project_membership import ProjectMembership  # noqa: F401
from .seed import SeedSet, SeedCase  # noqa: F401  # REQ-6009
from .ai import AiProvider, AiProviderUser, AiCallLog, AiAgentStep, AiAnalysis, AiRequirement, AiRun, AiSuggestion, AiTrace  # noqa: F401  # KI-Anbindung
from .review import (Review, ReviewFinding, ReviewItem, ReviewListEntry, ReviewRun,  # noqa: F401
                     StorySplit, StorySplitNode, StorySplitRun)  # Statischer Test (Reviews)


class ProjectGroup(Base):
    """Projektgruppe: fasst zusammengehoerige Projekte zusammen (z. B. alle Projekte einer User Story)."""
    __tablename__ = "project_groups"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), unique=True, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    projects = relationship("Project", back_populates="group", order_by="Project.id")


class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), unique=True, nullable=False)
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), 
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)
    # Projektinformationen (Beschreibung, Testbasis, Umgebung, Beteiligte, Kriterien, Risiken) als JSON
    info_json = Column(Text, nullable=True)
    # Beispielprojekt (wird allen Nutzern freigegeben, auch spaeter angelegten)
    is_example = Column(Boolean, nullable=False, default=False, server_default="0")
    # Archiviert: aus der Projektliste ausgeblendet und schreibgeschuetzt (None = aktiv)
    archived_at = Column(DateTime, nullable=True)
    # Projektgruppe (optional; eine Gruppe aufzuloesen laesst das Projekt bestehen)
    group_id = Column(Integer, ForeignKey("project_groups.id", ondelete="SET NULL"), nullable=True, index=True)

    group = relationship("ProjectGroup", back_populates="projects")
    categories = relationship("Category", back_populates="project", cascade="all, delete-orphan")
    generations = relationship("Generation", back_populates="project", cascade="all, delete-orphan")
    memberships = relationship("ProjectMembership", back_populates="project", cascade="all, delete-orphan")  # REQ-4023
    rules = relationship("Rule", back_populates="project", cascade="all, delete-orphan")
    constraints = relationship("Constraint", back_populates="project", cascade="all, delete-orphan")  # REQ-6001
    oracle_rules = relationship("OracleRule", back_populates="project", cascade="all, delete-orphan",
                                order_by="OracleRule.order_index")  # Orakel-Regeln
    seed_sets = relationship("SeedSet", back_populates="project", cascade="all, delete-orphan")  # REQ-6009
    attachments = relationship("ProjectAttachment", back_populates="project", cascade="all, delete-orphan",
                               order_by="ProjectAttachment.id")


class ProjectAttachment(Base):
    """Dateianhang eines Projekts (z. B. Spezifikation als PDF); Inhalt wird nur bei Bedarf geladen."""
    __tablename__ = "project_attachments"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    content_type = Column(String(150), nullable=False, default="application/octet-stream")
    size = Column(Integer, nullable=False, default=0)
    data = deferred(Column(LargeBinary, nullable=False))
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    project = relationship("Project", back_populates="attachments")

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    order_index = Column(Integer, default=0, nullable=False)
    is_result = Column(Boolean, default=False, nullable=False, server_default='0')  # REQ-4016: Ergebnis-Typ
    category_type = Column(String(20), default="standard", server_default="standard", nullable=False)  # REQ-5002: Kategorie-Typ (standard, cause, effect)
    # Kategoriegewicht 1-10 fuer die risikobasierte Generierung (Anteil am Gesamtrisiko)
    risk_weight = Column(Integer, default=1, server_default="1", nullable=False)
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), 
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)
    # REQ-4024: Name des letzten Bearbeiters fuer die Anzeige (gesammelt nachgeladen)
    last_modifier = relationship("User", foreign_keys=[last_modified_by], lazy="selectin", viewonly=True)

    @property
    def last_modified_by_name(self):
        return self.last_modifier.username if self.last_modifier is not None else None

    project = relationship("Project", back_populates="categories")
    values = relationship("Value", back_populates="category", cascade="all, delete-orphan")

class Value(Base):
    __tablename__ = "values"
    id = Column(Integer, primary_key=True)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    value = Column(String(500), nullable=False)
    risk_weight = Column(Integer, default=1, nullable=False)
    allowed = Column(Boolean, nullable=False, default=True)      # NEU
    vtype = Column(String(20), nullable=False, default="string") # NEU
    order_index = Column(Integer, nullable=False, default=0)
    is_default = Column(Boolean, nullable=False, default=False)  # REQ-3008
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), 
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)
    # REQ-4024: Name des letzten Bearbeiters fuer die Anzeige (gesammelt nachgeladen)
    last_modifier = relationship("User", foreign_keys=[last_modified_by], lazy="selectin", viewonly=True)

    @property
    def last_modified_by_name(self):
        return self.last_modifier.username if self.last_modifier is not None else None
    # REQ-6016: Hierarchische Klassen (Verfeinerung)
    parent_value_id = Column(Integer, ForeignKey("values.id", ondelete="CASCADE"), nullable=True)

    category = relationship("Category", back_populates="values")
    parent_value = relationship("Value", remote_side=[id], backref="child_values")

class Generation(Base):
    __tablename__ = "generations"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    strategy = Column(String(50), nullable=False)
    name = Column(String(300), nullable=True)  # REQ-2004: Editierbarer Name
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    coverage_meta = Column(Text, nullable=True)  # JSON-String mit gespeicherter Abdeckung (optional)
    # Parameter der Generierung als JSON (Strategie, Limit, Regeln, t, Seeds ...) fuer
    # Anzeige und "mit gleichen Parametern neu generieren"; None bei aelteren Generierungen
    params_json = Column(Text, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # REQ-6009: Referenz auf Seed-Satz (optional)
    seed_set_id = Column(Integer, ForeignKey("seed_sets.id", ondelete="SET NULL"), nullable=True)
    # Abdeckungsstaerke t der Strategie t_wise (fuer "Luecken schliessen" mit gleicher Staerke)
    t_strength = Column(Integer, nullable=True)
    # Hoechstens ein Fehlerwert je Testfall (Abdeckung der Paare zaehlt dann nur gueltige Werte)
    single_error = Column(Boolean, nullable=False, default=False, server_default="0")
    # Modellstand bei der Generierung (generation_snapshot): Schnappschuss als JSON und Fingerabdruck;
    # None bei aelteren Generierungen
    model_snapshot = Column(Text, nullable=True)
    model_hash = Column(String(64), nullable=True)
    # Stabile Neugenerierung (stable_regeneration): Basis und Delta (Zahlen, entfallene Testfaelle)
    base_generation_id = Column(Integer, nullable=True)
    delta_json = Column(Text, nullable=True)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="generations")
    testcases = relationship("TestCase", back_populates="generation", cascade="all, delete-orphan")

class TestCase(Base):
    __tablename__ = "testcases"
    id = Column(Integer, primary_key=True)
    generation_id = Column(Integer, ForeignKey("generations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    # REQ-6009: Herkunft (seed | supplemented | generated)
    origin = Column(String(20), nullable=True)
    # Stabile Neugenerierung: unchanged | changed | new und die Aenderungen als JSON
    delta_status = Column(String(12), nullable=True)
    delta_json = Column(Text, nullable=True)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)
    # REQ-4024: Name des letzten Bearbeiters fuer die Anzeige (gesammelt nachgeladen)
    last_modifier = relationship("User", foreign_keys=[last_modified_by], lazy="selectin", viewonly=True)

    @property
    def last_modified_by_name(self):
        return self.last_modifier.username if self.last_modifier is not None else None

    generation = relationship("Generation", back_populates="testcases")
    values = relationship("TestCaseValue", back_populates="testcase", cascade="all, delete-orphan")

class TestCaseValue(Base):
    __tablename__ = "testcase_values"
    id = Column(Integer, primary_key=True)
    testcase_id = Column(Integer, ForeignKey("testcases.id", ondelete="CASCADE"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    category_name = Column(String(300), nullable=True)  # B-18: Schnappschuss des Kategorienamens
    value = Column(String(500), nullable=False)
    # Wertreferenzierung: verknuepfter Kategorie-Wert (NULL = freier Text oder Wert geloescht).
    # "value" bleibt der angezeigte und exportierte Text; weicht er vom Kategorie-Wert ab, liegt
    # eine offene Wertaenderung vor (siehe value_references.py).
    value_id = Column(Integer, ForeignKey("values.id", ondelete="SET NULL"), nullable=True, index=True)
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)
    # Orakel-Regeln: Herkunft eines Ergebniswerts ("oracle" = aus Regel, "manual" = von Hand, None = sonst)
    source = Column(String(10), nullable=True)
    oracle_rule_id = Column(Integer, ForeignKey("oracle_rules.id", ondelete="SET NULL"), nullable=True)

    testcase = relationship("TestCase", back_populates="values")


class ValueChangeSet(Base):
    """Wertreferenzierung: ein Uebernahme-Vorgang geaenderter Werte in Testfaelle.

    payload_json haelt je Testfall-Wert alten und neuen Text sowie den vorherigen Modellstand der
    betroffenen Generierungen; damit laesst sich der Vorgang zuruecknehmen.
    """
    __tablename__ = "value_change_sets"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    reverted_at = Column(DateTime, nullable=True)
    payload_json = Column(Text, nullable=False)


class Rule(Base):
    """
    Abhängigkeitsregel auf Projektebene:
    - type: aktuell nur 'dependency' (Wenn KategorieA=WertX, Dann KategorieB=WertY)
    - if_category_id / if_value: Auslöser (Antezedens)
    - then_category_id / then_value: Konsequenz (Konzedens)

    Alle IDs referenzieren das aktuelle Projekt (project_id).
    """
    __tablename__ = "rules"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021

    type = Column(String(20), nullable=False, default="dependency")
    name = Column(String(200), nullable=True)  # frei vergebener Name (optional)

    if_category_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    if_value       = Column(String, nullable=False)

    then_category_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    then_value       = Column(String, nullable=False)
    # Für type='combine': Ziel-Kategorie steht in then_category_id,
    # die Zielwerte stehen JSON-kodiert als Array in then_values_json (z. B. '["DE","US","FR"]').
    then_values_json = Column(Text, nullable=True)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="rules")


# ---------------------------------------------------------------------------
# REQ-6001: Logische Constraints (Mehrbedingungs-Regeln)
# ---------------------------------------------------------------------------

class Constraint(Base):
    """
    REQ-6001: Logische Constraints als Mehrbedingungs-Regeln.
    - kind: 'forbid' (NICHT Bedingung) oder 'implies' (WENN Bedingung DANN Folge)
    - expression_json: JSON-AST nach ADR-020
    - is_valid: False wenn referenzierte Kategorie/Wert geloescht wurden
    """
    __tablename__ = "constraints"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(300), nullable=False)
    kind = Column(String(10), nullable=False)  # "forbid" oder "implies"
    expression_json = Column(Text, nullable=False)  # JSON-AST als Text
    is_valid = Column(Boolean, default=True, nullable=False)
    version = Column(Integer, default=0, server_default="0", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="constraints")




class OracleRule(Base):
    """Orakel-Regel: WENN Bedingung ueber Eingaben DANN Ergebniskategorie = Wert.

    - condition_json: Bedingungs-AST wie bei logischen Constraints (ADR-020); NULL = immer
      (Sonst-Regel, wirkt am Ende der Liste als Vorgabe).
    - Je Ergebniskategorie gewinnt die erste passende Regel in order_index-Reihenfolge.
    - is_valid: False, wenn eine referenzierte Kategorie oder ein Wert geloescht wurde.
    """
    __tablename__ = "oracle_rules"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(300), nullable=False)
    order_index = Column(Integer, default=0, nullable=False)
    condition_json = Column(Text, nullable=True)
    result_category_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    result_value = Column(String(500), nullable=False)
    is_valid = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="oracle_rules")
    result_category = relationship("Category", lazy="joined")
    last_modifier = relationship("User", foreign_keys=[last_modified_by], lazy="selectin", viewonly=True)

    @property
    def last_modified_by_name(self):
        return self.last_modifier.username if self.last_modifier is not None else None

# ---------------------------------------------------------------------------
# Datenklassen (REQ-2003) – Wiederverwendbare Äquivalenzklassen-Bibliothek
# ---------------------------------------------------------------------------

DATACLASS_TYPES = ("text", "number", "date", "time", "boolean", "email", "freetext")


class DataClass(Base):
    """Wiederverwendbare Äquivalenzklasse – benutzerdefiniert oder System."""
    __tablename__ = "dataclasses"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), unique=True, nullable=False)
    value_type = Column(String(30), nullable=False, default="text")
    description = Column(String(500), nullable=True)
    is_system = Column(Boolean, nullable=False, default=False)  # REQ-2005: System-Datenklassen
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)

    dc_values = relationship("DataClassValue", back_populates="dataclass", cascade="all, delete-orphan")


class DataClassValue(Base):
    """Ein konkreter Wert einer Datenklasse."""
    __tablename__ = "dataclass_values"
    id = Column(Integer, primary_key=True)
    dataclass_id = Column(Integer, ForeignKey("dataclasses.id", ondelete="CASCADE"), nullable=False)
    value = Column(String(500), nullable=False)
    sort_order = Column(Integer, nullable=False, default=0)  # REQ-4014: Drag & Drop Reihenfolge
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)

    dataclass = relationship("DataClass", back_populates="dc_values")


# ---------------------------------------------------------------------------
# REQ-4018: Hierarchische Datenklassen – Selbstreferenzierender Baum
# ---------------------------------------------------------------------------

class DataNode(Base):
    """REQ-4018: Hierarchischer Datenknoten (Kategorie/Gruppe/Klasse)."""
    __tablename__ = "data_nodes"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    parent_id = Column(Integer, ForeignKey("data_nodes.id", ondelete="CASCADE"), nullable=True)
    is_system = Column(Boolean, default=False, nullable=False, server_default='0')
    source = Column(String(100), nullable=True)  # z.B. "bugmagnet"
    sort_order = Column(Integer, default=0, nullable=False, server_default='0')
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)
    
    # Relationships
    parent = relationship("DataNode", back_populates="children", remote_side="DataNode.id")
    children = relationship("DataNode", back_populates="parent", order_by="DataNode.sort_order", cascade="all, delete-orphan")
    values = relationship("DataNodeValue", back_populates="node", order_by="DataNodeValue.sort_order", cascade="all, delete-orphan")


class DataNodeValue(Base):
    """REQ-4018: Wert eines Datenknotens."""
    __tablename__ = "data_node_values"
    
    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, ForeignKey("data_nodes.id", ondelete="CASCADE"), nullable=False)
    value = Column(String(500), nullable=False)
    sort_order = Column(Integer, default=0, nullable=False, server_default='0')
    version = Column(Integer, default=0, server_default="0", nullable=False)  # REQ-4021
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    # REQ-4024: Audit-Trail
    last_modified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    last_modified_at = Column(DateTime, nullable=True)
    
    node = relationship("DataNode", back_populates="values")



class AppState(Base):
    """Kleine Schluessel-Wert-Ablage fuer Zustand der Installation.

    Z. B. "examples_version": Die Beispielprojekte wurden in dieser Fassung angelegt.
    Beim Zuruecksetzen der Datenbank wird die Tabelle geleert.
    """
    __tablename__ = "app_state"
    key = Column(String(100), primary_key=True)
    value = Column(String(500), nullable=False, default="")


class DecisionTableState(Base):
    """Gespeicherte Entscheidungstabelle eines Projekts (Regeln mit Ursachen und Wirkungen).

    data = {"rules": [{"id": 1, "causes": {"<cause_id>": "Y"|"N"|"-"|Wert},
                       "effects": {"<effect_id>": "X"|Text|"-"|None}}]}
    Schluessel sind Kategorie-IDs (als Text); Backup und Modelldatei verwenden Namen.
    """
    __tablename__ = "decision_table_states"
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True)
    effect_mode = Column(String(20), nullable=False, default="binary")
    data = Column(Text, nullable=False, default='{"rules": []}')
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc), nullable=False)
