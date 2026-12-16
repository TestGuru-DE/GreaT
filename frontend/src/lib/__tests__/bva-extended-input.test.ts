// Optionen der Grenzwertanalyse fuer Datum, Uhrzeit, Datum+Uhrzeit und Stringlaenge.
// Die Pruefung der Eingaben rechnet das Backend (Vorschau, tests/test_bva_preview.py).
import { describe, it, expect } from "vitest";
import { defaultExtendedOptions, EXTRAS_BY_TYPE } from "../bva-extended-input";

describe("defaultExtendedOptions", () => {
  it("nutzt die snake_case-Schluessel des Backends", () => {
    expect(Object.keys(defaultExtendedOptions("date").extras!)).toEqual(EXTRAS_BY_TYPE.date);
    expect(EXTRAS_BY_TYPE.date).toContain("leap_year");
    for (const keys of Object.values(EXTRAS_BY_TYPE)) {
      for (const k of keys) expect(k).toMatch(/^[a-z0-9_]+$/);
    }
  });

  it("Zahlen haben keine Optionen", () => {
    expect(defaultExtendedOptions("number")).toEqual({});
  });
});
