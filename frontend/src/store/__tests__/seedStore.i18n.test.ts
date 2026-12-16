// Hinweise des Seed-Stores und die Grenzwert-Prüfung folgen der eingestellten Sprache.
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import i18n from "../../i18n";
import { useSeedStore } from "../seedStore";
import { seedApi } from "../../api/client";
import { bvaErrorText } from "../../components/bva/useBvaPreview";
import { ApiError } from "../../api/ApiError";

vi.mock("../../api/client", () => ({
  seedApi: {
    list: vi.fn().mockResolvedValue([]), create: vi.fn(), get: vi.fn(), update: vi.fn(), delete: vi.fn(),
    importCsv: vi.fn(), gapFill: vi.fn(),
  },
}));

describe("Seed-Store und Grenzwert-Prüfung auf Englisch", () => {
  beforeEach(async () => { await i18n.changeLanguage("en"); });
  afterEach(async () => { await i18n.changeLanguage("de"); });

  it("meldet den Lückenschluss auf Englisch", async () => {
    vi.mocked(seedApi.gapFill).mockResolvedValue({ supplemented_count: 3, warnings: [] } as never);
    await useSeedStore.getState().gapFill(9);
    expect(useSeedStore.getState().msg?.text).toBe(i18n.t("seedStore.gapFilled", { count: 3 }));
    expect(useSeedStore.getState().msg?.text).not.toMatch(/Lueckenschluss|Lückenschluss/);
  });

  it("meldet den Import auf Englisch", async () => {
    vi.mocked(seedApi.importCsv).mockResolvedValue({ seed_count: 5, warnings: [] } as never);
    await useSeedStore.getState().importCsv(9, "Satz", new File(["a"], "a.csv"));
    expect(useSeedStore.getState().msg?.text).toBe(i18n.t("seedStore.imported", { count: 5 }));
    expect(useSeedStore.getState().msg?.text).not.toMatch(/importiert/);
  });

  it("meldet Fehler der Grenzwert-Prüfung auf Englisch", () => {
    const err = new ApiError(400, { code: "bva_range_bounds_required", detail: "Minimum oder Maximum erforderlich",
      params: { range: 2 } }, "bva_range_bounds_required");
    const text = bvaErrorText(err);
    expect(text).toBe(`${i18n.t("bvaValidation.rangePrefix", { n: 2 })}: ${i18n.t("errors.codes.bva_range_bounds_required")}`);
    expect(text).not.toMatch(/erforderlich|Bereich/);
  });
});
