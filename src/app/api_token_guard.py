"""Bereiche, die nur in der Oberflaeche nutzbar sind: API-Tokens werden abgewiesen.

Ergaenzt die zentrale Sperrliste der Token-Authentifizierung als Router-Abhaengigkeit
(z. B. fuer Reviews und Story-Splitting mit vertraulichen Anforderungstexten).
"""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request

from .auth_deps import get_current_user
from .models.auth import User


def reject_api_tokens(request: Request, _: User = Depends(get_current_user)) -> None:
    """403, wenn die Anfrage per API-Token (Bearer) statt per Anmeldung kommt."""
    if isinstance(getattr(request.state, "api_token_auth", None), tuple):
        raise HTTPException(
            status_code=403,
            detail="API-Tokens duerfen nicht fuer diesen Endpunkt verwendet werden",
            headers={"X-Error-Code": "api_token_blocked_endpoint"},
        )
