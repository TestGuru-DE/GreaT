"""Einheitliche Schnittstelle zu den KI-Anbietern.

Unterstuetzt: OpenAI, Azure OpenAI, Anthropic (Claude), Google Gemini, Mistral und lokale bzw.
OpenAI-kompatible Endpunkte (Ollama, LM Studio, vLLM). Jeder Aufruf liefert Text und Token-Verbrauch.
Fehler werden auf wenige Codes abgebildet; der API-Key erscheint nie in Meldungen oder Protokollen.

Fuer Tests laesst sich der HTTP-Transport ersetzen (``set_transport``), sodass keine echte KI
angesprochen wird.
"""
from __future__ import annotations

import ipaddress
import os
import socket
from dataclasses import dataclass
from typing import Dict, List, Optional
from urllib.parse import quote, urlparse

import httpx

KINDS = ("openai", "azure_openai", "anthropic", "gemini", "mistral", "openai_compatible")

# Cloud-Anbieter: Texte verlassen die Installation (Datenschutzhinweis noetig)
CLOUD_KINDS = ("openai", "azure_openai", "anthropic", "gemini", "mistral")

DEFAULT_URLS = {
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "mistral": "https://api.mistral.ai/v1",
}

# Anbieter, bei denen eine eigene URL Pflicht ist
URL_REQUIRED = ("azure_openai", "openai_compatible")
# Anbieter, die ohne API-Key arbeiten koennen (lokale Server)
KEY_OPTIONAL = ("openai_compatible",)

AZURE_DEFAULT_API_VERSION = "2024-10-21"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_TIMEOUT_S = 120.0
DEFAULT_TEMPERATURE = 0.2      # niedrig: moeglichst gleichbleibende, nachvollziehbare Ergebnisse
TEMPERATURE_MAX = {"anthropic": 1.0}   # sonst 2.0 (OpenAI-Stil, Gemini)

_transport: Optional[httpx.BaseTransport] = None

# Ziele im internen Netz (Loopback, private Netze, Link-Local/Cloud-Metadaten) sind nur erlaubt, wenn der
# Admin sie mit dieser Umgebungsvariable freigibt. Ausnahme: lokale Modelle (OpenAI-kompatibel, z. B.
# Ollama oder LM Studio) auf demselben Rechner (localhost/127.0.0.1/::1).
ALLOW_PRIVATE_ENV = "GREAT_AI_ALLOW_PRIVATE_URLS"
_METADATA_HOSTS = {"metadata.google.internal", "metadata", "instance-data", "instance-data.ec2.internal"}
_INTERNAL_URL = ("Die URL zeigt in ein internes Netz. Lokale Modelle bitte ueber localhost anbinden; "
                 f"andere interne Ziele gibt ein Admin mit {ALLOW_PRIVATE_ENV}=1 frei.")


def set_transport(transport: Optional[httpx.BaseTransport]) -> None:
    """Nur fuer Tests: HTTP-Transport ersetzen (None = echtes Netz)."""
    global _transport
    _transport = transport


@dataclass
class ProviderConfig:
    kind: str
    model: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    api_version: Optional[str] = None
    temperature: Optional[float] = None   # None = Standard des Anbieters (nicht mitschicken)


@dataclass
class Message:
    role: str       # "user" oder "assistant"
    content: str


@dataclass
class AiResult:
    text: str
    input_tokens: int
    output_tokens: int
    truncated: bool = False   # Antwort an der Token-Grenze abgeschnitten


class AiError(Exception):
    """Fehler beim KI-Aufruf mit sprachneutralem Code.

    Codes: auth_failed, not_found, rate_limited, timeout, unreachable, bad_request, bad_response,
    provider_error, config_invalid.
    """

    def __init__(self, code: str, detail: str = ""):
        super().__init__(code)
        self.code = code
        self.detail = detail


def _private_allowed() -> bool:
    return os.getenv(ALLOW_PRIVATE_ENV, "").strip().lower() in ("1", "true", "yes", "on")


def _resolve(host: str) -> List[str]:
    """IP-Adressen eines Hostnamens (leer, wenn er sich nicht aufloesen laesst)."""
    try:
        return [info[4][0] for info in socket.getaddrinfo(host, None)]
    except (OSError, UnicodeError):
        return []


def _check_target(cfg: ProviderConfig, host: str) -> None:
    """Ziel-URL pruefen: kein internes Netz ohne Freigabe (Schutz der gespeicherten Keys und interner Dienste)."""
    if _private_allowed():
        return
    host = host.rstrip(".").lower()
    if host in _METADATA_HOSTS:
        raise AiError("config_invalid", _INTERNAL_URL)
    if host == "localhost" or host.endswith(".localhost"):
        addresses = ["127.0.0.1"]
    else:
        try:
            addresses = [str(ipaddress.ip_address(host))]
        except ValueError:
            # Hostname: aufloesen (im Test mit ersetztem Transport gibt es kein echtes Netz)
            addresses = _resolve(host) if _transport is None else []
    for text in addresses:
        try:
            ip = ipaddress.ip_address(text.split("%", 1)[0])
        except ValueError:
            continue
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if ip.is_loopback:
            if cfg.kind == "openai_compatible":
                continue  # lokales Modell auf demselben Rechner
            raise AiError("config_invalid", _INTERNAL_URL)
        if ip.is_private or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise AiError("config_invalid", _INTERNAL_URL)


def validate_config(cfg: ProviderConfig) -> None:
    if cfg.kind not in KINDS:
        raise AiError("config_invalid", f"Unbekannter Anbieter: {cfg.kind}")
    if not cfg.model.strip():
        raise AiError("config_invalid", "Modell fehlt")
    if cfg.kind in URL_REQUIRED and not cfg.base_url:
        raise AiError("config_invalid", "URL fehlt")
    if cfg.base_url:
        parsed = urlparse(cfg.base_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or not parsed.hostname:
            raise AiError("config_invalid", "URL muss mit http:// oder https:// beginnen")
        _check_target(cfg, parsed.hostname)
    if cfg.kind not in KEY_OPTIONAL and not cfg.api_key:
        raise AiError("config_invalid", "API-Key fehlt")
    if cfg.temperature is not None:
        top = TEMPERATURE_MAX.get(cfg.kind, 2.0)
        if not 0 <= cfg.temperature <= top:
            raise AiError("config_invalid", f"Temperatur muss zwischen 0 und {top:g} liegen")


def _path_part(value: str) -> str:
    """Modellname als einzelnes Pfadsegment (kodiert; kein Ausbrechen aus dem Pfad)."""
    return quote(value, safe="-._~")


def _base(cfg: ProviderConfig) -> str:
    return (cfg.base_url or DEFAULT_URLS.get(cfg.kind, "")).rstrip("/")


def _openai_style(cfg: ProviderConfig, system: str, messages: List[Message], max_tokens: int,
                  json_mode: bool) -> tuple[str, Dict[str, str], dict]:
    msgs = ([{"role": "system", "content": system}] if system else []) + \
           [{"role": m.role, "content": m.content} for m in messages]
    body: dict = {"messages": msgs, "max_tokens": max_tokens}
    headers = {"Content-Type": "application/json"}
    if cfg.kind == "azure_openai":
        version = cfg.api_version or AZURE_DEFAULT_API_VERSION
        url = (f"{_base(cfg)}/openai/deployments/{_path_part(cfg.model)}/chat/completions"
               f"?api-version={quote(version, safe='-._~')}")
        headers["api-key"] = cfg.api_key or ""
    else:
        url = f"{_base(cfg)}/chat/completions"
        body["model"] = cfg.model
        if cfg.api_key:
            headers["Authorization"] = f"Bearer {cfg.api_key}"
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    if cfg.temperature is not None:
        body["temperature"] = cfg.temperature
    return url, headers, body


def _anthropic(cfg: ProviderConfig, system: str, messages: List[Message], max_tokens: int,
               json_mode: bool) -> tuple[str, Dict[str, str], dict]:
    body: dict = {"model": cfg.model, "max_tokens": max_tokens,
                  "messages": [{"role": m.role, "content": m.content} for m in messages]}
    if system:
        body["system"] = system
    if cfg.temperature is not None:
        body["temperature"] = cfg.temperature
    headers = {"Content-Type": "application/json", "x-api-key": cfg.api_key or "",
               "anthropic-version": ANTHROPIC_VERSION}
    return f"{_base(cfg)}/messages", headers, body


def _gemini(cfg: ProviderConfig, system: str, messages: List[Message], max_tokens: int,
            json_mode: bool) -> tuple[str, Dict[str, str], dict]:
    contents = [{"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]}
                for m in messages]
    gen: dict = {"maxOutputTokens": max_tokens}
    if json_mode:
        gen["responseMimeType"] = "application/json"
    if cfg.temperature is not None:
        gen["temperature"] = cfg.temperature
    body: dict = {"contents": contents, "generationConfig": gen}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    headers = {"Content-Type": "application/json", "x-goog-api-key": cfg.api_key or ""}
    return f"{_base(cfg)}/models/{_path_part(cfg.model)}:generateContent", headers, body


def _parse(cfg: ProviderConfig, data: dict) -> AiResult:
    try:
        if cfg.kind == "anthropic":
            text = "".join(part.get("text", "") for part in data["content"] if part.get("type") == "text")
            usage = data.get("usage", {})
            return AiResult(text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0)),
                            data.get("stop_reason") == "max_tokens")
        if cfg.kind == "gemini":
            cand = data["candidates"][0]
            parts = cand["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts)
            usage = data.get("usageMetadata", {})
            return AiResult(text, int(usage.get("promptTokenCount", 0)),
                            int(usage.get("candidatesTokenCount", 0)), cand.get("finishReason") == "MAX_TOKENS")
        choice = data["choices"][0]
        text = choice["message"]["content"] or ""
        usage = data.get("usage") or {}
        return AiResult(text, int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0)),
                        choice.get("finish_reason") == "length")
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise AiError("bad_response", "Unerwartete Antwort des Anbieters") from exc


_STATUS_CODES = {400: "bad_request", 401: "auth_failed", 403: "auth_failed", 404: "not_found",
                 408: "timeout", 429: "rate_limited"}


def complete(cfg: ProviderConfig, messages: List[Message], system: str = "", max_tokens: int = 1024,
             json_mode: bool = False, timeout_s: float = DEFAULT_TIMEOUT_S) -> AiResult:
    """Schickt eine Unterhaltung an den Anbieter und liefert die Antwort."""
    validate_config(cfg)
    if cfg.kind == "anthropic":
        url, headers, body = _anthropic(cfg, system, messages, max_tokens, json_mode)
    elif cfg.kind == "gemini":
        url, headers, body = _gemini(cfg, system, messages, max_tokens, json_mode)
    else:
        url, headers, body = _openai_style(cfg, system, messages, max_tokens, json_mode)
    try:
        with httpx.Client(timeout=timeout_s, transport=_transport) as client:
            resp = client.post(url, headers=headers, json=body)
    except httpx.TimeoutException as exc:
        raise AiError("timeout", "Zeitueberschreitung beim Anbieter") from exc
    except httpx.HTTPError as exc:
        raise AiError("unreachable", "Anbieter nicht erreichbar") from exc
    if resp.status_code >= 400:
        code = _STATUS_CODES.get(resp.status_code, "provider_error")
        raise AiError(code, f"HTTP {resp.status_code}")
    try:
        data = resp.json()
    except ValueError as exc:
        raise AiError("bad_response", "Antwort ist kein JSON") from exc
    return _parse(cfg, data)
