// Fehlertexte im Bereich Reviews: eigene Codes, Importfehler wie in der Anforderungs-Analyse.
import type { TFunction } from "i18next";
import { ApiError } from "../../api/ApiError";
import { runErrorText } from "../analysis/analysisErrors";

export function reviewErrorText(e: unknown, t: TFunction): string {
  if (e instanceof ApiError && e.detail && typeof e.detail === "object" && "code" in (e.detail as object)) {
    const { code, detail } = e.detail as { code: string; detail?: string };
    if (code === "import_failed" && detail) {
      const [reason, value = ""] = detail.split(":");
      return t(`analysis.importErrors.${reason}`, { value, defaultValue: detail });
    }
    // eigene Texte des Bereichs, sonst die der Analyse bzw. KI-Anbindung (z. B. Anbieter, Datenschutz)
    return t(`reviews.errors.${code}`, { value: detail ?? "", defaultValue: runErrorText(code, t) });
  }
  return e instanceof Error ? e.message : String(e);
}
