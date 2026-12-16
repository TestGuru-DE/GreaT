// Verständliche Fehlermeldungen für Hinweise (WCAG 3.3.1/3.3.3):
// Die Ursache aus der Serverantwort (z. B. „Wert existiert bereits“) wird angezeigt statt
// eines allgemeinen „Fehler beim …“. Fehlende Schreibrechte (403) bekommen einen eigenen Text.
import { ApiError } from "../api/ApiError";
import { tr } from "./i18nText";

export function errorText(err: unknown, fallback: string): string {
  if (!(err instanceof ApiError)) return fallback;
  if (err.status === 0) return err.message;
  // Umleitung zur Passwortseite läuft bereits; kein irreführender Lesezugriff-Hinweis
  if (err.code === "password_change_required") return fallback;
  if (err.status === 403) return tr("errors.readOnly", "Keine Berechtigung: Für dieses Projekt haben Sie nur Lesezugriff.");
  // Nur sprechende Texte übernehmen, keine technischen Codes wie "invalid_input"
  if (err.status >= 400 && err.status < 500 && /\s/.test(err.message.trim())) return err.message;
  // Bekannte Fehlercodes des Servers (nur ein Code, kein sprechender Text) übersetzen
  if (err.code) {
    const coded = tr(`errors.codes.${err.code}`, "");
    if (coded) return coded;
  }
  return fallback;
}
