// Hinweis "Modell geändert" an Generierungen mit aufklappbaren Unterschieden
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import GenerationsPanel from "../GenerationsPanel";
import { ModelChangeDetails } from "../ModelChangeHint";
import { generateApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  generateApi: {
    listGenerations: vi.fn(),
    renameGeneration: vi.fn(),
    deleteGeneration: vi.fn(),
    exportGeneration: vi.fn(),
    run: vi.fn(),
    modelDiff: vi.fn(),
  },
  seedApi: { gapFill: vi.fn() },
}));

const GEN = { strategy: "pairwise", created_at: "2026-01-01T00:00:00Z", testcase_count: 4 };
const DIFF = {
  generation_id: 31, available: true, changed: true,
  changes: {
    categories: [{ change: "renamed", name: "Cneu", old_name: "C", fields: [] }],
    values: [{ change: "modified", category: "A", name: "a1", fields: [{ field: "risk", old: 1, new: 5 }] }],
    rules: [{ change: "added", name: "", type: "exclude", if_category: "A", if_value: "a1",
              then_category: "B", then_value: "b1" }],
    constraints: [],
    oracle_rules: [],
  },
};

describe("ModelChangeHint", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(generateApi.modelDiff).mockResolvedValue(DIFF as never);
  });

  it("zeigt den Hinweis nur bei geändertem Modell", async () => {
    vi.mocked(generateApi.listGenerations).mockResolvedValue([
      { ...GEN, id: 31, name: "Geändert", model_changed: true },
      { ...GEN, id: 32, name: "Aktuell", model_changed: false },
      { ...GEN, id: 33, name: "Alt", model_changed: null },
    ] as never);
    render(<GenerationsPanel projectId={1} />);
    expect(await screen.findByTestId("model-changed-31")).toHaveTextContent("modelChange.badge");
    expect(screen.queryByTestId("model-changed-32")).not.toBeInTheDocument();
    expect(screen.queryByTestId("model-changed-33")).not.toBeInTheDocument();
    expect(generateApi.modelDiff).not.toHaveBeenCalled();
  });

  it("klappt die Unterschiede unter der Zeile auf und zeigt sie nach Bereich", async () => {
    vi.mocked(generateApi.listGenerations).mockResolvedValue([
      { ...GEN, id: 31, name: "Geändert", model_changed: true },
    ] as never);
    render(<GenerationsPanel projectId={1} />);
    const badge = await screen.findByTestId("model-changed-31");
    fireEvent.click(badge);
    expect(badge).toHaveAttribute("aria-expanded", "true");
    const panel = await screen.findByTestId("model-diff-31");
    await waitFor(() => expect(panel).toHaveTextContent("modelChange.sections.categories"));
    expect(panel).toHaveTextContent("modelChange.categories.renamed");
    expect(panel).toHaveTextContent("modelChange.values.modified (modelChange.field)");
    expect(panel).toHaveTextContent("modelChange.rules.added");
    expect(panel).not.toHaveTextContent("modelChange.sections.constraints");
    fireEvent.click(badge);
    expect(screen.queryByTestId("model-diff-31")).not.toBeInTheDocument();
    expect(generateApi.modelDiff).toHaveBeenCalledWith(31);
  });

  it("meldet einen Ladefehler", async () => {
    vi.mocked(generateApi.modelDiff).mockRejectedValue(new Error("weg"));
    render(<ModelChangeDetails generationId={31} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("modelChange.error");
  });
});
