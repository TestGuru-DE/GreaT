// Vorschau der Grenzwertanalyse vom Backend: dieselbe Berechnung wie beim Übernehmen.
// Eingaben werden entprellt; ein Ergebnis gilt nur für genau die Eingabe, für die es
// abgefragt wurde (veraltete Antworten werden verworfen).
import { useEffect, useState } from "react";
import { ApiError } from "../../api/ApiError";
import { bvaApi, type BVAExtendedRequest } from "../../api/bva";
import type { MultiRangeBVAPoint } from "../../lib/bva-types";
import { tr } from "../../lib/i18nText";

export interface BvaPreviewState {
  points: MultiRangeBVAPoint[];
  errors: string[];
  /** Fehlercode des Backends (z. B. bva_invalid_timezone), sonst null. */
  errorCode: string | null;
  loading: boolean;
  /** Vorschau für die aktuelle Eingabe liegt fehlerfrei vor (Übernehmen erlaubt). */
  ready: boolean;
}

interface Result {
  key: string;
  points: MultiRangeBVAPoint[];
  errors: string[];
  errorCode: string | null;
}

/** Fehler der Vorschau als Text: bekannter Code übersetzt, sonst die Meldung des Servers. */
export function bvaErrorText(err: unknown): string {
  if (!(err instanceof ApiError)) return tr("errors.unknown", "Unbekannter Fehler");
  const detail = err.detail as { params?: Record<string, unknown> } | null;
  const params = (detail && typeof detail === "object" && detail.params) || {};
  const coded = err.code ? tr(`errors.codes.${err.code}`, "", params) : "";
  const text = coded || err.message;
  const range = params.range;
  return typeof range === "number"
    ? `${tr("bvaValidation.rangePrefix", "Bereich {{n}}", { n: range })}: ${text}`
    : text;
}

export function useBvaPreview(
  categoryId: number,
  request: BVAExtendedRequest | null,
  delayMs = 300,
): BvaPreviewState {
  const key = request ? JSON.stringify([categoryId, request]) : "";
  const [result, setResult] = useState<Result | null>(null);

  useEffect(() => {
    if (!key) return;
    const [cid, req] = JSON.parse(key) as [number, BVAExtendedRequest];
    const controller = new AbortController();
    let cancelled = false;
    const timer = setTimeout(() => {
      bvaApi.preview(cid, req, controller.signal).then(
        (response) => {
          if (cancelled) return;
          setResult({
            key,
            errors: [],
            errorCode: null,
            points: response.values.map((v) => ({
              value: v.value,
              type: v.kind || undefined,
              label: v.label,
              sourceRange: v.source_range || undefined,
              isError: v.is_error,
            })),
          });
        },
        (err: unknown) => {
          if (cancelled) return;
          setResult({
            key,
            points: [],
            errors: [bvaErrorText(err)],
            errorCode: err instanceof ApiError ? err.code ?? null : null,
          });
        },
      );
    }, delayMs);
    return () => {
      cancelled = true;
      clearTimeout(timer);
      controller.abort();
    };
  }, [key, delayMs]);

  if (!key) return { points: [], errors: [], errorCode: null, loading: false, ready: false };
  if (!result || result.key !== key) {
    // Bis die neue Antwort da ist, bleibt das letzte Ergebnis sichtbar (kein Flackern beim Tippen);
    // übernommen werden kann erst mit der Antwort zur aktuellen Eingabe.
    return { points: result?.points ?? [], errors: result?.errors ?? [], errorCode: result?.errorCode ?? null,
      loading: true, ready: false };
  }
  return { ...result, loading: false, ready: result.errors.length === 0 };
}
