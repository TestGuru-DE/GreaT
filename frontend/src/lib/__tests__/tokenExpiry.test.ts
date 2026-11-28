import { describe, it, expect } from "vitest";
import { expiresAtToDays, localDateInDays, localDateString } from "../tokenExpiry";

describe("Token-Ablaufdatum (lokale Zeit)", () => {
  it("formatiert das lokale Datum, nicht UTC", () => {
    // 00:30 Uhr lokal: in UTC+1 waere toISOString() noch der Vortag
    expect(localDateString(new Date(2026, 10, 29, 0, 30))).toBe("2026-11-29");
  });

  it("Vorschlag 90 Tage ergibt auch kurz nach Mitternacht 90 Tage", () => {
    const today = new Date(2026, 10, 29, 0, 30);
    expect(expiresAtToDays(localDateInDays(90, today), today)).toBe(90);
  });

  it("rechnet ueber Monats- und Jahresgrenzen", () => {
    expect(localDateInDays(40, new Date(2026, 10, 29))).toBe("2027-01-08");
  });
});
