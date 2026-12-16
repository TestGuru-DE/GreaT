// BUG C-02: Optionen der Grenzwertanalyse fuer Datum, Uhrzeit, Datum+Uhrzeit und
// Stringlaenge (REQ-6007). Die Eingaben prueft das Backend in der Vorschau
// (POST /categories/{cid}/bva/preview), damit Pruefung und Berechnung uebereinstimmen.
import type { BVADataType, BVAExtendedOptions } from "../api/bva";

type ExtendedType = Exclude<BVADataType, "number">;

/** Zusatzwert-Schluessel exakt wie im Backend (snake_case, boundary_value.py). */
export const EXTRAS_BY_TYPE: Record<ExtendedType, string[]> = {
  date: ["leap_year", "non_leap_year", "month_ends", "year_transition", "invalid_date"],
  time: ["midnight", "end_of_day", "invalid_2400", "midnight_crossing"],
  datetime: ["leap_year", "midnight"],
  strlen: ["empty", "whitespace_only", "leading_whitespace", "trailing_whitespace"],
};

export const DATE_FORMATS = ["iso", "de"] as const;
export const TIME_FORMATS = ["HH:MM", "HH:MM:SS"] as const;
export const STEPS = ["minute", "second"] as const;
export const CHARSETS = ["alpha", "alnum", "alpha_de", "special", "unicode"] as const;

export function defaultExtendedOptions(type: BVADataType): BVAExtendedOptions {
  if (type === "number") return {};
  const extras = Object.fromEntries(EXTRAS_BY_TYPE[type].map((k) => [k, false]));
  switch (type) {
    case "date":
      return { format: "iso", extras };
    case "time":
      return { format: "HH:MM", step: "minute", extras };
    case "datetime":
      return { step: "minute", extras };
    case "strlen":
      return { charset: "alnum", extras };
  }
}

export const PLACEHOLDERS: Record<ExtendedType, { min: string; max: string }> = {
  date: { min: "2024-01-01", max: "2024-12-31" },
  time: { min: "08:00", max: "17:30" },
  datetime: { min: "2024-01-01T08:00", max: "2024-12-31T17:30" },
  strlen: { min: "1", max: "50" },
};
