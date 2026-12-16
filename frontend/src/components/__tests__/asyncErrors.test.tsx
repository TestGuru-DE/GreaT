// Fehlgeschlagene Aufrufe werden angezeigt statt still als unbehandelte Ablehnung zu enden.
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import i18n from "../../i18n";
import RulesPanel from "../RulesPanel";
import RuleVisualization from "../RuleVisualization";
import TestCasePanel from "../TestCasePanel";
import { rulesApi, categoriesApi } from "../../api/client";
import { useGenerateStore } from "../../store/generateStore";
import { useToastStore } from "../Toast";

vi.mock("../../store/generateStore", () => ({ useGenerateStore: vi.fn() }));
vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn() },
  categoriesApi: { list: vi.fn() },
  valuesApi: { list: vi.fn(() => Promise.resolve([])) },
  logicalConstraintsApi: { list: vi.fn(() => Promise.resolve([])) },
  seedApi: { list: vi.fn(() => Promise.resolve([])) },
  generateApi: { listGenerations: vi.fn(), getTestcases: vi.fn() },
}));

const renameGeneration = vi.fn();

beforeEach(async () => {
  await i18n.changeLanguage("de");
  useToastStore.setState({ toasts: [] });
  vi.mocked(rulesApi.list).mockRejectedValue(new Error("Netz weg"));
  vi.mocked(categoriesApi.list).mockResolvedValue([]);
  renameGeneration.mockReset();
  vi.mocked(useGenerateStore).mockReturnValue({
    testcases: [], count: 0, loading: false, error: null, warnings: [], strategy: "each",
    generations: [{ id: 3, name: "G" }], generationsLoading: false, riskSummary: null, resultCategories: [],
    generationId: 3, setStrategy: vi.fn(), generate: vi.fn(), fetchGenerations: vi.fn(), loadGeneration: vi.fn(),
    renameGeneration, updateAssignment: vi.fn(), renameTestcase: vi.fn(), renameAllTestcases: vi.fn(),
  } as unknown as ReturnType<typeof useGenerateStore>);
});

describe("Fehler beim Laden und Speichern", () => {
  it("RulesPanel zeigt einen Ladefehler", async () => {
    render(<RulesPanel projectId={1} />);
    expect(await screen.findByRole("alert")).toHaveTextContent(i18n.t("rulesPanel.loadError"));
  });

  it("RuleVisualization zeigt einen Ladefehler", async () => {
    render(<RuleVisualization projectId={1} />);
    expect(await screen.findByRole("alert")).toHaveTextContent(i18n.t("ruleVisualization.loadError"));
  });

  it("TestCasePanel meldet einen Fehler beim Umbenennen der Generierung und gibt den Knopf wieder frei", async () => {
    renameGeneration.mockRejectedValue(new Error("weg"));
    render(<TestCasePanel projectId={1} />);
    fireEvent.click(screen.getByRole("button", { name: i18n.t("testCasePanel.rename") }));
    fireEvent.change(screen.getByRole("textbox", { name: i18n.t("testCasePanel.editName") }), { target: { value: "Neu" } });
    const save = screen.getByRole("button", { name: i18n.t("common.save") });
    fireEvent.click(save);
    await waitFor(() => expect(useToastStore.getState().toasts.map((t) => t.type)).toContain("error"));
    expect(save).not.toBeDisabled();
  });
});
