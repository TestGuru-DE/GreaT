"""Groessengrenze fuer hochgeladene Dateien.

Dateien werden hoechstens bis zur Grenze plus ein Byte gelesen; groessere Dateien werden mit 413
abgelehnt, bevor sie vollstaendig im Speicher liegen.
"""
from __future__ import annotations

from fastapi import HTTPException, UploadFile

# Grenze fuer JSON- und CSV-Importe (Datenknoten, Datenklassen, Startwerte)
MAX_IMPORT_BYTES = 5 * 1024 * 1024


def too_large() -> HTTPException:
    return HTTPException(status_code=413, detail="Die Datei ist zu gross")


async def read_upload(file: UploadFile, max_bytes: int = MAX_IMPORT_BYTES) -> bytes:
    """Datei lesen, aber nie mehr als max_bytes + 1 Byte; zu grosse Dateien -> 413."""
    if file.size is not None and file.size > max_bytes:
        raise too_large()
    data = await file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise too_large()
    return data


def read_upload_sync(file: UploadFile, max_bytes: int = MAX_IMPORT_BYTES) -> bytes:
    """Wie read_upload, fuer synchrone Endpunkte."""
    if file.size is not None and file.size > max_bytes:
        raise too_large()
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise too_large()
    return data
