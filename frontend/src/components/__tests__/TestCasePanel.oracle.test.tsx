// Orakel-Regeln in der Testfalltabelle: Herkunft der Ergebnisse und "Ergebnisse neu berechnen"
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import TestCasePanel from "../TestCasePanel";
import { useGenerateStore } from "../../store/generateStore";
import { oracleRulesApi } from "../../api/client";
import i18n from "../../i18n";

vi.mock("../../store/generateStore", () => ({ useGenerateStore: vi.fn() }));
vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn(() => Promise.resolve([])) },
  logicalConstraintsApi: { list: vi.fn(() => Promise.resolve([])) },
  seedApi: { list: vi.fn(() => Promise.resolve([])) },
  generateApi: { listGenerations: vi.fn(), getTestcases: vi.fn() },
  oracleRulesApi: { apply: vi.fn(), check: vi.fn() },
}));

const TESTCASES = [
  { id: 1, name: "TC_1", assignments: { Gewicht: "leicht", Porto: "1,00" },
    result_sources: { Porto: { source: "oracle", rule_name: "Sonst" } } },
  { id: 2, name: "TC_2", assignments: { Gewicht: "schwer", Porto: "7,00" },
    result_sources: { Porto: { source: "manual", rule_name: null } } },
  { id: 3, name: "TC_3", assignments: { Gewicht: "mittel", Porto: "" } },
];

const loadGeneration = vi.fn();

function store(strategy = "each") {
  return {
    testcases: TESTCASES,
    count: 3, loading: false, error: null, warnings: [], strategy: "each",
    generations: [{ id: 3, name: "G", strategy }],
    generationsLoading: false, riskSummary: null, generationId: 3,
    resultCategories: [{ id: 9, name: "Porto", editable: true, values: [] }],
    setStrategy: vi.fn(), generate: vi.fn(), fetchGenerations: vi.fn(), loadGeneration,
    renameGeneration: vi.fn(), updateAssignment: vi.fn(), renameTestcase: vi.fn(), renameAllTestcases: vi.fn(),
  } as unknown as ReturnType<typeof useGenerateStore>;
}

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage("de");
  vi.mocked(useGenerateStore).mockReturnValue(store());
});

describe("TestCasePanel – Orakel-Regeln", () => {
  it("kennzeichnet Ergebnisse aus Regeln und von Hand, leere Zellen nicht", () => {
    render(<TestCasePanel projectId={5} />);
    expect(screen.getByRole("img", { name: "Aus Orakel-Regel „Sonst“" })).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /Von Hand eingetragen/ })).toBeInTheDocument();
    expect(screen.getAllByTestId(/^result-source-/)).toHaveLength(2);
  });

  it("berechnet die Ergebnisse neu und lädt die Generierung", async () => {
    vi.mocked(oracleRulesApi.apply).mockResolvedValue({ filled: 2, cleared: 0, manual_kept: 1, testcases: 3 });
    render(<TestCasePanel projectId={5} />);
    fireEvent.click(screen.getByTestId("recalc-results"));
    await waitFor(() => expect(loadGeneration).toHaveBeenCalledWith(3));
    expect(oracleRulesApi.apply).toHaveBeenCalledWith(5, 3);
  });

  it("bietet Neuberechnen bei der Entscheidungstabelle nicht an", () => {
    vi.mocked(useGenerateStore).mockReturnValue(store("decision_table"));
    render(<TestCasePanel projectId={5} />);
    expect(screen.queryByTestId("recalc-results")).not.toBeInTheDocument();
  });
});

describe("TestCasePanel – Ergebnisprüfung", () => {
  const CHECK = {
    testcases: 3,
    counts: { missing: 1, conflict: 1, manual_differs: 0, stale: 0 },
    issues: [
      { testcase_id: 3, testcase_name: "TC_3", category_id: 9, category_name: "Porto", kind: "missing", value: "", rules: [] },
      { testcase_id: 1, testcase_name: "TC_1", category_id: 9, category_name: "Porto", kind: "conflict", value: "1,00",
        rules: [{ id: 1, name: "Schwer", value: "5,00" }, { id: 2, name: "EU", value: "3,00" }] },
    ],
    invalid_rules: [{ id: 7, name: "Alt" }],
  };

  it("zeigt Befunde in Übersicht und Zelle und filtert auf betroffene Testfälle", async () => {
    vi.mocked(oracleRulesApi.check).mockResolvedValue(CHECK as never);
    render(<TestCasePanel projectId={5} />);
    fireEvent.click(screen.getByTestId("oracle-check"));
    await waitFor(() => expect(screen.getByTestId("oracle-check-counts")).toBeInTheDocument());
    expect(oracleRulesApi.check).toHaveBeenCalledWith(5, 3);
    expect(screen.getByTestId("oracle-check-counts")).toHaveTextContent("1 ohne Ergebnis");
    expect(screen.getByTestId("oracle-check-invalid")).toHaveTextContent("Alt");
    expect(screen.getByTestId("result-issue-conflict")).toHaveAccessibleName(
      "Regeln widersprechen sich: Schwer = 5,00, EU = 3,00 (die erste gilt)");
    expect(screen.getByTestId("result-issue-missing")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("oracle-check-filter"));
    expect(screen.getAllByTestId("testcase-name").map((c) => c.textContent)).toEqual(["TC_1", "TC_3"]);
  });

  it("meldet eine saubere Generierung und schließt wieder", async () => {
    vi.mocked(oracleRulesApi.check).mockResolvedValue({
      testcases: 3, counts: { missing: 0, conflict: 0, manual_differs: 0, stale: 0 }, issues: [], invalid_rules: [],
    } as never);
    render(<TestCasePanel projectId={5} />);
    fireEvent.click(screen.getByTestId("oracle-check"));
    expect(await screen.findByTestId("oracle-check-ok")).toHaveTextContent("Alle 3 Testfälle");
    fireEvent.click(screen.getByRole("button", { name: "Ergebnisprüfung schließen" }));
    expect(screen.queryByTestId("oracle-check-panel")).not.toBeInTheDocument();
  });

  it("bietet die Prüfung bei der Entscheidungstabelle nicht an", () => {
    vi.mocked(useGenerateStore).mockReturnValue(store("decision_table"));
    render(<TestCasePanel projectId={5} />);
    expect(screen.queryByTestId("oracle-check")).not.toBeInTheDocument();
  });
});
