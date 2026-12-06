// Projekt-Reiter "Generierte Testfälle": Abdeckung und Lückenschluss wie auf der Seite "Generierungen"
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import GenerationsPanel from "../GenerationsPanel";
import { generateApi, seedApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  generateApi: {
    listGenerations: vi.fn(),
    renameGeneration: vi.fn(),
    deleteGeneration: vi.fn(),
    exportGeneration: vi.fn(),
  },
  seedApi: { gapFill: vi.fn() },
}));

vi.mock("../CoverageOverviewMatrix", () => ({
  default: ({ generationId }: { generationId: number }) => <div data-testid="matrix">Matrix {generationId}</div>,
}));
vi.mock("../CoverageCurve", () => ({
  default: ({ generationId }: { generationId: number }) => <div data-testid="curve">Kurve {generationId}</div>,
}));

const GEN = {
  id: 11, name: "Run 1", strategy: "pairwise", created_at: "2026-01-01T00:00:00Z",
  testcase_count: 12, coverage_2wise_pct: 87.5,
};

describe("GenerationsPanel – Abdeckung und Lückenschluss", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(generateApi.listGenerations).mockResolvedValue([GEN] as never);
  });

  it("zeigt die gespeicherte 2-wise-Abdeckung in der Zeile", async () => {
    render(<GenerationsPanel projectId={1} />);
    expect(await screen.findByText(/87\.5 %/)).toBeInTheDocument();
  });

  it("klappt Kacheln, Heatmap-Zugang und Kurve auf und wieder zu", async () => {
    render(<GenerationsPanel projectId={1} />);
    const btn = await screen.findByTestId("panel-coverage-11");
    expect(btn).toHaveAttribute("aria-expanded", "false");
    expect(btn).toHaveTextContent("generations.actions.coverage");

    fireEvent.click(btn);
    expect(screen.getByTestId("matrix")).toHaveTextContent("Matrix 11");
    expect(screen.getByTestId("curve")).toHaveTextContent("Kurve 11");
    expect(btn).toHaveAttribute("aria-expanded", "true");

    fireEvent.click(btn);
    expect(screen.queryByTestId("matrix")).not.toBeInTheDocument();
    // Beim Zuklappen wird die Liste neu geladen (gespeicherte Abdeckung)
    await waitFor(() => expect(generateApi.listGenerations).toHaveBeenCalledTimes(2));
  });

  it("schließt Lücken, meldet das Ergebnis und lädt die Liste neu", async () => {
    vi.mocked(seedApi.gapFill).mockResolvedValue({
      seed_count: 12, supplemented_count: 3, coverage_before: 80, coverage_after: 100, impossible_tuples: [],
    } as never);
    render(<GenerationsPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("panel-gapfill-11"));

    expect(await screen.findByTestId("generations-panel-msg")).toHaveTextContent("generations.gapFill.done");
    expect(seedApi.gapFill).toHaveBeenCalledWith(11);
    expect(generateApi.listGenerations).toHaveBeenCalledTimes(2);
  });

  it("zeigt einen Fehler des Lückenschlusses an", async () => {
    vi.mocked(seedApi.gapFill).mockRejectedValue(new Error("Zeitlimit ueberschritten"));
    render(<GenerationsPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("panel-gapfill-11"));

    expect(await screen.findByRole("alert")).toHaveTextContent("Zeitlimit ueberschritten");
    expect(screen.getByTestId("panel-gapfill-11")).not.toBeDisabled();
  });
});
