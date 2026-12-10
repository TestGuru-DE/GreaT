"""KI-Anbindung: Anbieter, Freigaben je Benutzer und Aufrufprotokoll.

AiProvider: ein angebundenes KI-Modell (Anbieter, Modell, verschluesselter API-Key).
AiProviderUser: welche Benutzer einen nicht global freigegebenen Anbieter nutzen duerfen.
AiCallLog: Protokoll jedes KI-Aufrufs (wer, wann, Anbieter, Modell, Tokens) - ohne Inhalte.
AiAgentStep: Schritte der Agenten-Kette mit Prompts DE/EN.
AiAnalysis, AiRequirement: Anforderungs-Analysen mit Baum der importierten Anforderungen.
AiRun, AiSuggestion: KI-Analyselaeufe mit Dialog und einzeln pruefbaren Vorschlaegen.
AiTrace: Herkunft uebernommener Projektelemente (Rueckverfolgbarkeit).
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text

from ..database import Base


def _now():
    return datetime.now(timezone.utc)


class AiProvider(Base):
    __tablename__ = "ai_providers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)
    # openai, azure_openai, anthropic, gemini, mistral, openai_compatible
    kind = Column(String(30), nullable=False)
    model = Column(String(200), nullable=False)
    base_url = Column(String(500), nullable=True)      # Azure, lokal/kompatibel; sonst Standard-URL
    api_version = Column(String(50), nullable=True)    # nur Azure OpenAI
    api_key_enc = Column(Text, nullable=True)          # Fernet-verschluesselt, nie im Klartext
    key_hint = Column(String(20), nullable=True)       # z. B. "…abcd" zur Wiedererkennung
    # Datenschutz: Erst nach ausdruecklicher Freigabe durch den Admin duerfen Texte gesendet werden
    approved = Column(Boolean, nullable=False, default=False, server_default="0")
    # Fuer alle Benutzer nutzbar; sonst nur die in ai_provider_users eingetragenen
    available_to_all = Column(Boolean, nullable=False, default=True, server_default="1")
    # Temperatur der Antworten (Zufall); None = Standard des Anbieters, es wird nichts mitgeschickt
    temperature = Column(Float, nullable=True, default=0.2)
    created_at = Column(DateTime, default=_now, nullable=False)
    updated_at = Column(DateTime, default=_now, onupdate=_now, nullable=False)


class AiProviderUser(Base):
    __tablename__ = "ai_provider_users"

    provider_id = Column(Integer, ForeignKey("ai_providers.id", ondelete="CASCADE"), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


class AiCallLog(Base):
    __tablename__ = "ai_call_log"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=_now, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    username = Column(String(50), nullable=True)
    provider_id = Column(Integer, ForeignKey("ai_providers.id", ondelete="SET NULL"), nullable=True)
    provider_name = Column(String(100), nullable=False)
    model = Column(String(200), nullable=False)
    purpose = Column(String(50), nullable=False)       # z. B. "connection_test", spaeter "analysis"
    input_tokens = Column(Integer, nullable=False, default=0)
    output_tokens = Column(Integer, nullable=False, default=0)
    success = Column(Boolean, nullable=False, default=True)
    error_code = Column(String(50), nullable=True)
    duration_ms = Column(Integer, nullable=False, default=0)


class AiAgentStep(Base):
    """Ein Schritt der Agenten-Kette (Analyst, Kritiker, Zusammenfuehrer) mit eigenen Prompts DE/EN.

    Es gibt zwei Ketten: ``values`` (Kategorien und Werte) und ``rules`` (Regeln, Constraints,
    Entscheidungstabelle). Hat eine Kette keine Zeilen, gilt ihre eingebaute Standard-Kette.
    """
    __tablename__ = "ai_agent_steps"

    id = Column(Integer, primary_key=True, index=True)
    chain = Column(String(20), nullable=False, default="values", server_default="values", index=True)
    position = Column(Integer, nullable=False, default=0)
    name = Column(String(100), nullable=False, default="")       # leer = Bezeichnung der Rolle
    role = Column(String(20), nullable=False)                     # analyst, critic, merger
    # Eigener Anbieter fuer diesen Schritt; leer = der beim Start der Analyse gewaehlte
    provider_id = Column(Integer, ForeignKey("ai_providers.id", ondelete="SET NULL"), nullable=True)
    max_tokens = Column(Integer, nullable=False, default=4096)
    prompt_de = Column(Text, nullable=False)
    prompt_en = Column(Text, nullable=False)


class AiAnalysis(Base):
    """Eine Anforderungs-Analyse: Sammlung importierter Anforderungen (spaeter mit KI-Vorschlaegen)."""
    __tablename__ = "ai_analyses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    language = Column(String(5), nullable=False, default="de")      # Sprache der Analyse (de/en)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_name = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=_now, nullable=False)
    updated_at = Column(DateTime, default=_now, onupdate=_now, nullable=False)


class AiRequirement(Base):
    """Anforderung (Story, Abschnitt, Szenario, Tabellenzeile) im Baum einer Analyse.

    Text eines Knotens mit Kindern = eigener Text + Texte der Kinder (Zusammenfassen/Zerlegen
    veraendert nur die Struktur, nie den Text). Herkunft (Datei, Stelle) bleibt fuer die
    Rueckverfolgbarkeit erhalten.
    """
    __tablename__ = "ai_requirements"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("ai_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey("ai_requirements.id", ondelete="CASCADE"), nullable=True, index=True)
    position = Column(Integer, nullable=False, default=0)
    key = Column(String(100), nullable=True)            # externe Kennung, z. B. "SHOP-12"
    title = Column(String(300), nullable=False, default="")
    text = Column(Text, nullable=False, default="")
    source_name = Column(String(255), nullable=True)    # Dateiname oder "Text"
    source_kind = Column(String(20), nullable=False, default="text")  # text, txt, md, feature, docx, pdf, csv, xlsx, group
    source_ref = Column(String(200), nullable=True)     # z. B. "Zeile 5", "Seite 2", "Szenario: …"
    created_at = Column(DateTime, default=_now, nullable=False)


class AiRun(Base):
    """Ein KI-Analyselauf fuer eine Anforderung (Agenten-Kette) mit gespeichertem Dialog.

    Der analysierte Text wird als Momentaufnahme gespeichert, damit Belegstellen auch nach
    spaeteren Aenderungen an der Anforderung nachvollziehbar bleiben.
    """
    __tablename__ = "ai_runs"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("ai_analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    requirement_id = Column(Integer, ForeignKey("ai_requirements.id", ondelete="SET NULL"), nullable=True)
    requirement_title = Column(String(300), nullable=False, default="")
    input_text = Column(Text, nullable=False, default="")
    provider_id = Column(Integer, ForeignKey("ai_providers.id", ondelete="SET NULL"), nullable=True)
    provider_name = Column(String(100), nullable=False, default="")
    model = Column(String(200), nullable=False, default="")
    language = Column(String(5), nullable=False, default="de")
    status = Column(String(20), nullable=False, default="running")   # running, done, failed
    # values: Kategorien/Werte; rules: Regeln, Constraints, Entscheidungstabelle auf Basis eines values-Laufs
    kind = Column(String(20), nullable=False, default="values", server_default="values")
    source_run_id = Column(Integer, ForeignKey("ai_runs.id", ondelete="SET NULL"), nullable=True)
    context_json = Column(Text, nullable=True)                       # angenommene Kategorien/Werte (rules)
    error_code = Column(String(50), nullable=True)
    failed_step = Column(Integer, nullable=True)
    step_count = Column(Integer, nullable=False, default=0)          # Schritte der Kette
    chain_version = Column(String(40), nullable=True)                # Fingerabdruck der Kette (Wiederholbarkeit)
    steps_json = Column(Text, nullable=False, default="[]")          # Dialog: Antwort je Schritt
    questions_json = Column(Text, nullable=False, default="[]")      # offene Fragen der KI
    total_tokens = Column(Integer, nullable=False, default=0)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_name = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=_now, nullable=False)
    finished_at = Column(DateTime, nullable=True)
    step_started_at = Column(DateTime, nullable=True)                # Beginn des laufenden Schritts (Fortschritt)


class AiSuggestion(Base):
    """Einzeln pruefbarer KI-Vorschlag (Kategorie oder Wert) mit Belegstelle im analysierten Text."""
    __tablename__ = "ai_suggestions"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("ai_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    # Wert -> Kategorie, Unterklasse -> Wert
    parent_id = Column(Integer, ForeignKey("ai_suggestions.id", ondelete="CASCADE"), nullable=True)
    # category, value (values-Lauf); constraint, dt_role, dt_rule (rules-Lauf)
    kind = Column(String(20), nullable=False)
    data_json = Column(Text, nullable=True)                          # Inhalt von Regeln/ET (Namen statt IDs)
    problem = Column(String(300), nullable=True)                     # z. B. unbekannter Wert in einer Regel
    position = Column(Integer, nullable=False, default=0)
    name = Column(String(300), nullable=False)
    value_kind = Column(String(20), nullable=True)                   # valid, invalid (boundary: alte Laeufe)
    # Gruppe eines Werts: ec = Aequivalenzklasse (fachliche Kombination), boundary = Grenzwert (Wertebereich)
    value_group = Column(String(20), nullable=True)
    source_quote = Column(Text, nullable=True)                       # Zitat laut KI
    quote_start = Column(Integer, nullable=True)                     # Fundstelle im analysierten Text
    quote_end = Column(Integer, nullable=True)
    status = Column(String(20), nullable=False, default="open")      # open, accepted, rejected
    edited = Column(Boolean, nullable=False, default=False)
    # Nachweis der Pruefung: wer hat wann angenommen/abgelehnt, bei Ablehnung optional mit Grund
    reviewed_by_name = Column(String(50), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    reject_reason = Column(String(20), nullable=True)                # wrong, duplicate, irrelevant, no_source
    reject_note = Column(String(500), nullable=True)
    updated_at = Column(DateTime, default=_now, onupdate=_now, nullable=False)


class AiTrace(Base):
    """Rueckverfolgbarkeit: ein Projektelement stammt aus einer Textstelle einer Anforderungs-Analyse.

    element_type: category, value, constraint, dt_rule. element_id zeigt auf Kategorie, Wert oder
    Constraint (fuer dt_rule None, die Regelzeile steht in element_name). Namen, Anforderungstitel und
    Zitat sind Momentaufnahmen, damit die Herkunft auch nach Loeschen der Analyse lesbar bleibt.
    """
    __tablename__ = "ai_traces"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    element_type = Column(String(20), nullable=False)
    element_id = Column(Integer, nullable=True)
    element_name = Column(String(500), nullable=False, default="")
    analysis_id = Column(Integer, ForeignKey("ai_analyses.id", ondelete="SET NULL"), nullable=True, index=True)
    analysis_title = Column(String(200), nullable=False, default="")
    run_id = Column(Integer, ForeignKey("ai_runs.id", ondelete="SET NULL"), nullable=True, index=True)
    requirement_id = Column(Integer, ForeignKey("ai_requirements.id", ondelete="SET NULL"), nullable=True)
    requirement_title = Column(String(300), nullable=False, default="")
    suggestion_id = Column(Integer, ForeignKey("ai_suggestions.id", ondelete="SET NULL"), nullable=True)
    source_quote = Column(Text, nullable=True)
    note = Column(String(50), nullable=True)                         # z. B. boundary (Grenzwert)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_name = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=_now, nullable=False)
