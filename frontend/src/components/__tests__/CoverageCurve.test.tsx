// Abdeckungskurve und Schalter "Hoechstens ein Fehlerwert je Testfall".
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import CoverageCurve from "../CoverageCurve";
import { coverageApi, generateApi } from "../../api/client";
import { useGenerateStore } from "../../store/generateStore";
import i18n from "../../i18n";

vi.mock("../../api/client", () => ({
  coverageApi: { getCurve: vi.fn() },
  generateApi: { run: vi.fn(), getTestcases: vi.fn() },
}));

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(coverageApi.getCurve).mockReset().mockResolvedValue({
    generation_id: 4, t: 2, possible: 10,
    points: [{ n: 1, covered: 3, pct: 30 }, { n: 2, covered: 6, pct: 60 }, { n: 3, covered: 8, pct: 80 }, { n: 4, covered: 10, pct: 100 }],
    n_80: 3, n_100: 4,
  });
});

describe("Abdeckungskurve", () => {
  it("nennt, wann 80 % und 100 % erreicht sind, und zeigt Werte beim Ueberfahren", async () => {
    render(<CoverageCurve generationId={4} />);
    expect(await screen.findByTestId("coverage-curve-summary"))
      .toHaveTextContent("80 % der Paare sind nach 3 von 4 Testfällen abgedeckt, 100 % nach 4.");
    const svg = screen.getByRole("img");
    svg.getBoundingClientRect = () => ({ left: 0, width: 640, top: 0, height: 220, right: 640, bottom: 220, x: 0, y: 0, toJSON: () => ({}) });
    fireEvent.mouseMove(svg, { clientX: 640, clientY: 100 });
    expect(screen.getByTestId("coverage-curve-tooltip")).toHaveTextContent("Testfall 4: 100 % (10 von 10 Paaren)");
    expect(screen.getByText("Als Tabelle anzeigen")).toBeInTheDocument();
  });
});

describe("Hoechstens ein Fehlerwert je Testfall", () => {
  it("ist standardmaessig an und wird an die Generierung uebergeben", async () => {
    vi.mocked(generateApi.run).mockResolvedValue({ generation_id: 9, count: 0 } as never);
    vi.mocked(generateApi.getTestcases).mockResolvedValue({ testcases: [], risk_summary: null, result_categories: [] } as never);
    expect(useGenerateStore.getState().singleError).toBe(true);
    await useGenerateStore.getState().generate(1);
    expect(vi.mocked(generateApi.run).mock.calls[0][1]).toMatchObject({ single_error: true });
    useGenerateStore.getState().setSingleError(false);
    await useGenerateStore.getState().generate(1);
    await waitFor(() => expect(vi.mocked(generateApi.run).mock.calls[1][1]).toMatchObject({ single_error: false }));
  });
});
