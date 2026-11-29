// Risikobasierte Generierung: Anzahl Testfaelle mit Vorschlag und Verteilung nach Kategorie-/Wertgewichten.
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import TestCasePanel from "../TestCasePanel";
import { useGenerateStore } from "../../store/generateStore";
import { generateApi } from "../../api/client";
import i18n from "../../i18n";

vi.mock("../../store/generateStore", () => ({ useGenerateStore: vi.fn() }));
vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn(() => Promise.resolve([])) },
  logicalConstraintsApi: { list: vi.fn(() => Promise.resolve([])) },
  seedApi: { list: vi.fn(() => Promise.resolve([])) },
  generateApi: { riskDistribution: vi.fn() },
}));

const generate = vi.fn();
const DIST = {
  suggested_count: 8, count: 8,
  categories: [{ name: "Gewicht", weight: 3, share: 0.75 }, { name: "Zone", weight: 1, share: 0.25 }],
  values: [
    { category: "Gewicht", value: "leicht", weight: 1, share: 0.1875, focus: 1 },
    { category: "Gewicht", value: "schwer", weight: 3, share: 0.5625, focus: 5 },
    { category: "Zone", value: "EU", weight: 1, share: 0.125, focus: 1 },
    { category: "Zone", value: "Welt", weight: 1, share: 0.125, focus: 1 },
  ],
};

function mockStore(strategy: string) {
  vi.mocked(useGenerateStore).mockReturnValue({
    testcases: [], count: 0, loading: false, error: null, warnings: [], strategy, generations: [],
    generationsLoading: false, riskSummary: null, resultCategories: [], generationId: null,
    setStrategy: vi.fn(), generate, fetchGenerations: vi.fn(), loadGeneration: vi.fn(),
    renameGeneration: vi.fn(), updateAssignment: vi.fn(), renameTestcase: vi.fn(), renameAllTestcases: vi.fn(),
  } as unknown as ReturnType<typeof useGenerateStore>);
}

beforeEach(async () => {
  await i18n.changeLanguage("de");
  generate.mockReset();
  vi.mocked(generateApi.riskDistribution).mockReset().mockResolvedValue(DIST);
});

describe("Risikobasiert: Anzahl und Verteilung", () => {
  it("zeigt die Anzahl nur bei Risikobasiert, mit Vorschlag", async () => {
    mockStore("each");
    const { unmount } = render(<TestCasePanel projectId={3} />);
    expect(screen.queryByLabelText("Anzahl Testfälle")).not.toBeInTheDocument();
    unmount();
    mockStore("risk_based");
    render(<TestCasePanel projectId={3} />);
    const input = await screen.findByLabelText("Anzahl Testfälle");
    await waitFor(() => expect(input).toHaveAttribute("placeholder", "8"));
    expect(screen.getByTestId("risk-info")).toHaveTextContent("Vorschlag: 8 Testfälle");
  });

  it("zeigt die Verteilung mit Anteilen und Fokus-Testfaellen", async () => {
    mockStore("risk_based");
    render(<TestCasePanel projectId={3} />);
    fireEvent.click(await screen.findByRole("button", { name: "Verteilung anzeigen" }));
    const table = screen.getByTestId("risk-distribution");
    expect(table).toHaveTextContent("schwer");
    expect(table).toHaveTextContent("56,3 %");
    expect(table).toHaveTextContent("Fokus-Testfälle (von 8)");
  });

  it("uebergibt die gewaehlte Anzahl an die Generierung und aktualisiert die Verteilung", async () => {
    mockStore("risk_based");
    render(<TestCasePanel projectId={3} />);
    fireEvent.change(await screen.findByLabelText("Anzahl Testfälle"), { target: { value: "20" } });
    await waitFor(() => expect(generateApi.riskDistribution).toHaveBeenLastCalledWith(3, 20));
    fireEvent.click(screen.getByRole("button", { name: /generieren/i }));
    expect(generate).toHaveBeenCalledWith(3, false, undefined, undefined, 20);
  });

  it("nutzt ohne Eingabe den Vorschlag", async () => {
    mockStore("risk_based");
    render(<TestCasePanel projectId={3} />);
    await screen.findByLabelText("Anzahl Testfälle");
    fireEvent.click(screen.getByRole("button", { name: /generieren/i }));
    expect(generate).toHaveBeenCalledWith(3, false, undefined, undefined, undefined);
  });
});
