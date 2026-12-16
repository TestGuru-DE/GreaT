// Fehlerzustand, der erst beim Rendern uebersetzt wird: gespeichert wird der Fehler selbst, nicht sein Text.
// So erscheint eine Meldung nach einem Sprachwechsel sofort in der neuen Sprache, ohne dass Daten neu geladen
// werden muessen, und Ladeeffekte brauchen die Uebersetzungsfunktion nicht als Abhaengigkeit.
import { useCallback, useState } from "react";
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";

export type ErrorTranslator = (e: unknown, t: TFunction) => string;

/**
 * Liefert den uebersetzten Fehlertext (oder null) und eine stabile Setzfunktion.
 * ``setError(null)`` loescht den Fehler; ein zweites Argument uebersetzt diesen Fehler abweichend.
 */
export function useErrorText(translate: ErrorTranslator): [string | null, (e: unknown, other?: ErrorTranslator) => void] {
  const { t } = useTranslation();
  const [state, setState] = useState<{ e: unknown; other?: ErrorTranslator } | null>(null);
  const setError = useCallback((e: unknown, other?: ErrorTranslator) => {
    setState(e == null ? null : { e, other });
  }, []);
  const text = state ? (state.other ?? translate)(state.e, t) : null;
  return [text, setError];
}
