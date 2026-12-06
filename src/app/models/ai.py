"""KI-Anbindung: Anbieter, Freigaben je Benutzer und Aufrufprotokoll.

AiProvider: ein angebundenes KI-Modell (Anbieter, Modell, verschluesselter API-Key).
AiProviderUser: welche Benutzer einen nicht global freigegebenen Anbieter nutzen duerfen.
AiCallLog: Protokoll jedes KI-Aufrufs (wer, wann, Anbieter, Modell, Tokens) - ohne Inhalte.
AiAgentStep: Schritte der Agenten-Kette mit Prompts DE/EN.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text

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

    Ist die Tabelle leer, gilt die eingebaute Standard-Kette (app.ai.prompts.DEFAULT_CHAIN).
    """
    __tablename__ = "ai_agent_steps"

    id = Column(Integer, primary_key=True, index=True)
    position = Column(Integer, nullable=False, default=0)
    name = Column(String(100), nullable=False, default="")       # leer = Bezeichnung der Rolle
    role = Column(String(20), nullable=False)                     # analyst, critic, merger
    # Eigener Anbieter fuer diesen Schritt; leer = der beim Start der Analyse gewaehlte
    provider_id = Column(Integer, ForeignKey("ai_providers.id", ondelete="SET NULL"), nullable=True)
    max_tokens = Column(Integer, nullable=False, default=4096)
    prompt_de = Column(Text, nullable=False)
    prompt_en = Column(Text, nullable=False)
