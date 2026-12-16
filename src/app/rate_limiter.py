"""Rate Limiter fuer Login-Endpoint.

REQ-EPIC18-PRE: RISK-S-007 (Brute-Force-Schutz)
Max attempts pro IP pro time_window Sekunden.
In-Memory Implementation (fuer MVP; in Production: Redis-basiert).
"""
import threading
import time
from collections import defaultdict
from typing import Dict, List, Tuple


class RateLimiter:
    """In-Memory Rate Limiter.
    
    Args:
        max_attempts: Maximale Anzahl Versuche im Zeitfenster
        time_window: Zeitfenster in Sekunden
    """
    
    def __init__(self, max_attempts: int = 5, time_window: int = 60):
        self.max_attempts = max_attempts
        self.time_window = time_window
        self._requests: Dict[str, List[float]] = defaultdict(list)
        self._lock = threading.Lock()
    
    def is_rate_limited(self, key: str, is_failure: bool = True) -> Tuple[bool, int]:
        """Prueft ob key (z.B. IP-Adresse) rate-limited ist.

        B-08: is_failure=False loescht den Key (Reset nach erfolgreichem Login).

        Args:
            key: Identifier (z.B. Client-IP|username)
            is_failure: True bei fehlgeschlagenem Versuch, False bei Erfolg (Reset)

        Returns:
            (is_limited, retry_after_seconds)
            - is_limited: True wenn Rate-Limit erreicht
            - retry_after_seconds: Sekunden bis naechster Versuch moeglich (0 wenn nicht limited)
        """
        with self._lock:
            return self._check(key, is_failure)

    def _check(self, key: str, is_failure: bool) -> Tuple[bool, int]:
        now = time.time()
        self._purge_if_large(now)

        # Alte Eintraege auerraumen (außerhalb des Zeitfensters)
        self._requests[key] = [
            t for t in self._requests[key]
            if now - t < self.time_window
        ]

        if len(self._requests[key]) >= self.max_attempts:
            # Retry-After: Sekunden bis altester Eintrag im Fenster ablaeuft
            oldest = self._requests[key][0]
            retry_after = int(self.time_window - (now - oldest)) + 1
            return True, max(1, retry_after)

        if is_failure:
            self._requests[key].append(now)
        else:
            # B-08: Erfolgreicher Login – Key zuruecksetzen
            self._requests[key] = []

        if not self._requests[key]:
            del self._requests[key]

        return False, 0

    def _purge_if_large(self, now: float, limit: int = 10_000) -> None:
        """Abgelaufene Eintraege entfernen, wenn viele Schluessel angefallen sind (kein unbegrenztes Wachstum)."""
        if len(self._requests) <= limit:
            return
        for k in list(self._requests):
            if not any(now - t < self.time_window for t in self._requests[k]):
                del self._requests[k]

    def peek(self, key: str) -> Tuple[bool, int]:
        """Prueft das Limit, ohne einen Versuch zu zaehlen oder zurueckzusetzen."""
        with self._lock:
            return self._peek(key)

    def _peek(self, key: str) -> Tuple[bool, int]:
        now = time.time()
        recent = [t for t in self._requests.get(key, []) if now - t < self.time_window]
        if recent:
            self._requests[key] = recent
        else:
            self._requests.pop(key, None)
        if len(recent) >= self.max_attempts:
            return True, max(1, int(self.time_window - (now - recent[0])) + 1)
        return False, 0


# Globale Instanz fuer Login-Endpoint (fuer MVP)
# In Production: Redis-basiert mit shared state zwischen Worker-Instances
login_rate_limiter = RateLimiter(max_attempts=5, time_window=60)
from .config import (  # noqa: E402
    GREAT_LOGIN_ACCOUNT_MAX_FAILURES, GREAT_LOGIN_ACCOUNT_WINDOW_SECONDS,
    GREAT_LOGIN_IP_MAX_FAILURES, GREAT_LOGIN_IP_WINDOW_SECONDS,
)
# Password-Spraying: Fehlversuche je IP ueber alle Benutzernamen
login_ip_rate_limiter = RateLimiter(max_attempts=GREAT_LOGIN_IP_MAX_FAILURES, time_window=GREAT_LOGIN_IP_WINDOW_SECONDS)
# Passwortraten gegen ein Konto ueber wechselnde Adressen: Fehlversuche je Konto
login_account_rate_limiter = RateLimiter(max_attempts=GREAT_LOGIN_ACCOUNT_MAX_FAILURES,
                                         time_window=GREAT_LOGIN_ACCOUNT_WINDOW_SECONDS)

# REQ-4027 AK-11: Statusendpunkt GET /auth/first-start-hint, 10 Anfragen/Minute/IP
first_start_hint_rate_limiter = RateLimiter(max_attempts=10, time_window=60)
# REQ-4028 AK-8: Fehlversuche Selbst-Passwortwechsel, 10 Versuche/Minute/Konto
password_change_rate_limiter = RateLimiter(max_attempts=10, time_window=60)

# REQ-6012: Rate-Limit pro API-Token (Standard 600/Minute, konfigurierbar via GREAT_TOKEN_RATE_LIMIT)
# In-Memory: dokumentiert als MVP; in Production: Redis-basiert
# BUG A-07: Schluessel ist die Token-ID, gezaehlt wird erst nach erfolgreicher Pruefung.
from .config import GREAT_TOKEN_RATE_LIMIT
token_rate_limiter = RateLimiter(max_attempts=GREAT_TOKEN_RATE_LIMIT, time_window=60)
# BUG A-07: Fehlgeschlagene Token-Pruefungen je Client-IP (begrenzt auch den argon2-Aufwand)
token_failure_rate_limiter = RateLimiter(max_attempts=20, time_window=60)