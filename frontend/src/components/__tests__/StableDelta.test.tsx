// Stabile Neugenerierung: Knopf, Delta-Zeile, Delta-Details und Kennzeichnung in der Tabelle
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import GenerationsPanel from "../GenerationsPanel";
import { DeltaBadge } from "../StableDelta";
import { filterTestcaseRows } from "../TestCasePanel";
import { generateApi } from "../../api/client";
import { useTourStore } from "../../store/tourStore";

vi.mock("../../api/client", () => ({
  generateApi: {
    listGenerations: vi.fn(),
    renameGeneration: vi.fn(),
    deleteGeneration: vi.fn(),
    exportGeneration: vi.fn(),
    run: vi.fn(),
    modelDiff: vi.fn(),
    regenerateStable: vi.fn(),
    delta: vi.fn(),
    getTestcases: vi.fn(),
    exportDelta: vi.fn(),
  },
  seedApi: { gapFill: vi.fn() },
}));
vi.mock("../../lib/classificationTreeExport", () => ({ downloadBlob: vi.fn() }));

const GEN = { strategy: "pairwise", created_at: "2026-01-01T00:00:00Z", testcase_count: 4 };
const BASE = { ...GEN, id: 40, name: "Basis", model_changed: true };
const COUNTS = { unchanged: 2, changed: 1, new: 1, removed: 1 };
const NEXT = { ...GEN, id: 41, name: "Neugenerierung: Basis", base_generation_id: 40,
  base_generation_name: "Basis", delta_counts: COUNTS };

describe("Stabile Neugenerierung", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(generateApi.delta).mockResolvedValue({
      generation_id: 41, base_generation_id: 40, base_generation_name: "Basis", counts: COUNTS,
      removed: [{ name: "TC_3", values: {}, reason: "duplicate", same_as: "TC_1" }],
    } as never);
    vi.mocked(generateApi.getTestcases).mockResolvedValue({ testcases: [
      { id: 1, name: "TC_1", assignments: {}, delta_status: "unchanged", delta_changes: [] },
      { id: 2, name: "TC_2", assignments: {}, delta_status: "changed",
        delta_changes: [{ category: "A", old: "a1", new: "a1neu", reason: "renamed" }] },
      { id: 4, name: "TC_5", assignments: {}, delta_status: "new", delta_changes: [] },
    ], risk_summary: {}, result_categories: [] } as never);
  });

  it("startet die Neugenerierung, meldet die Zahlen und öffnet das Delta", async () => {
    vi.mocked(generateApi.listGenerations).mockResolvedValueOnce([BASE] as never)
      .mockResolvedValue([NEXT, BASE] as never);
    vi.mocked(generateApi.regenerateStable).mockResolvedValue({ generation_id: 41, counts: COUNTS, warnings: [] } as never);
    const complete = vi.spyOn(useTourStore.getState(), "complete").mockImplementation(() => undefined as never);
    render(<GenerationsPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("panel-stable-40"));
    await waitFor(() => expect(generateApi.regenerateStable).toHaveBeenCalledWith(40));
    // Lernpfad: erst nach erfolgreicher Neugenerierung
    await waitFor(() => expect(complete).toHaveBeenCalledWith("stable_regenerate"));
    complete.mockRestore();
    expect(await screen.findByTestId("generations-panel-msg")).toHaveTextContent("stableDelta.done");
    expect(await screen.findByTestId("panel-delta-41")).toHaveTextContent("stableDelta.base");
    const details = await screen.findByTestId("stable-delta-41");
    await waitFor(() => expect(details).toHaveTextContent("stableDelta.intro"));
    expect(screen.getByTestId("delta-changed-list")).toHaveTextContent("TC_2");
    expect(screen.getByTestId("delta-changed-list")).toHaveTextContent("stableDelta.change");
    expect(screen.getByTestId("delta-new-list")).toHaveTextContent("TC_5");
    expect(screen.getByTestId("delta-removed-list")).toHaveTextContent("stableDelta.duplicateOf");
  });

  it("exportiert nur das Delta als CSV", async () => {
    vi.mocked(generateApi.listGenerations).mockResolvedValue([NEXT] as never);
    vi.mocked(generateApi.exportDelta).mockResolvedValue(new Blob(["x"]) as never);
    render(<GenerationsPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("panel-delta-toggle-41"));
    await waitFor(() => expect(screen.getByTestId("stable-delta-41")).toHaveTextContent("stableDelta.intro"));
    fireEvent.click(screen.getByTestId("delta-export-csv"));
    await waitFor(() => expect(generateApi.exportDelta).toHaveBeenCalledWith(41, "csv", "delta", expect.any(String)));
  });

  it("bietet die Neugenerierung nicht für Entscheidungstabellen an", async () => {
    vi.mocked(generateApi.listGenerations).mockResolvedValue([{ ...GEN, id: 42, name: "ET", strategy: "decision_table" }] as never);
    render(<GenerationsPanel projectId={1} />);
    await screen.findByText("ET");
    expect(screen.queryByTestId("panel-stable-42")).not.toBeInTheDocument();
  });

  it("kennzeichnet geänderte und neue Testfälle", () => {
    const { rerender } = render(<DeltaBadge status="changed"
      changes={[{ category: "A", old: "a1", new: "a1neu", reason: "renamed" }]} />);
    expect(screen.getByTestId("delta-changed")).toHaveAttribute("title", "stableDelta.change");
    rerender(<DeltaBadge status="new" />);
    expect(screen.getByTestId("delta-new")).toHaveTextContent("stableDelta.status.new");
    rerender(<DeltaBadge status="unchanged" />);
    expect(screen.queryByTestId("delta-new")).not.toBeInTheDocument();
  });

  it("filtert die Tabelle nach Delta-Status", () => {
    const rows = [{ __delta: "changed", __testcaseName: "TC_1" }, { __delta: "new", __testcaseName: "TC_2" },
      { __delta: "unchanged", __testcaseName: "TC_3" }];
    expect(filterTestcaseRows(rows, "changed", "", []).map((r) => r.__testcaseName)).toEqual(["TC_1"]);
    expect(filterTestcaseRows(rows, "new", "", []).map((r) => r.__testcaseName)).toEqual(["TC_2"]);
  });
});
