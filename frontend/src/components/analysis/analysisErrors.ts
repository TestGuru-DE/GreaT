// Fehler der Anforderungs-Analyse in verstaendlichen Text uebersetzen.
// Der Server liefert {code, detail}; beim Import steht im detail "grund:wert" (z. B. "file_too_large:10").
import type { TFunction } from "i18next";
import { ApiError } from "../../api/ApiError";

export function analysisErrorText(e: unknown, t: TFunction): string {
  if (e instanceof ApiError && e.detail && typeof e.detail === "object" && "code" in (e.detail as object)) {
    const { code, detail } = e.detail as { code: string; detail?: string };
    if (code === "import_failed" && detail) {
      const [reason, value = ""] = detail.split(":");
      return t(`analysis.importErrors.${reason}`, { value, defaultValue: detail });
    }
    return runErrorText(code, t);
  }
  return e instanceof Error ? e.message : String(e);
}

/** Fehlercode eines KI-Laufs (oder beim Start): erst die Texte der Analyse, dann die der KI-Anbindung. */
export function runErrorText(code: string, t: TFunction): string {
  return t(`analysis.errors.${code}`, { defaultValue: t(`ai.errors.${code}`, { defaultValue: code }) });
}
