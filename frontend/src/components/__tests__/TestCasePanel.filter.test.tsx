// Testfalltabelle filtern: Negativ/Positiv/Herkunft und Suche nach Name oder Wert; CSV-Export der Ansicht
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import TestCasePanel, { filterTestcaseRows } from "../TestCasePanel";
import { useGenerateStore } from "../../store/generateStore";
import i18n from "../../i18n";

vi.mock("../../store/generateStore", () => ({ useGenerateStore: vi.fn() }));
vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn(() => Promise.resolve([])) },
  logicalConstraintsApi: { list: vi.fn(() => Promise.resolve([])) },
  seedApi: { list: vi.fn(() => Promise.resolve([])) },
  generateApi: { listGenerations: vi.fn(), getTestcases: vi.fn() },
}));

const TESTCASES = [
  { id: 1, name: "TC_1", assignments: { Gewicht: "leicht", Land: "DE" }, has_error_value: false, origin: "seed" },
  { id: 2, name: "TC_2", assignments: { Gewicht: "schwer", Land: "AT" }, has_error_value: false, origin: "generated" },
  { id: 3, name: "Brief ins Ausland", assignments: { Gewicht: "-1", Land: "AT" }, has_error_value: true, origin: "generated" },
];

function store() {
  return {
    testcases: TESTCASES,
    count: 3, loading: false, error: null, warnings: [], strategy: "each", generations: [{ id: 3, name: "G" }],
    generationsLoading: false, riskSummary: null, resultCategories: [], generationId: 3,
    setStrategy: vi.fn(), generate: vi.fn(), fetchGenerations: vi.fn(), loadGeneration: vi.fn(),
    renameGeneration: vi.fn(), updateAssignment: vi.fn(), renameTestcase: vi.fn(), renameAllTestcases: vi.fn(),
  } as unknown as ReturnType<typeof useGenerateStore>;
}

const names = () => screen.getAllByTestId("testcase-name").map((c) => c.textContent);

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(useGenerateStore).mockReturnValue(store());
});

describe("filterTestcaseRows", () => {
  const rows = TESTCASES.map((tc) => ({
    __testcaseName: tc.name, __hasError: tc.has_error_value, __origin: tc.origin, ...tc.assignments,
  }));
  const cols = ["Gewicht", "Land"];

  it("filtert nach Art und Herkunft", () => {
    expect(filterTestcaseRows(rows, "all", "", cols)).toHaveLength(3);
    expect(filterTestcaseRows(rows, "negative", "", cols).map((r) => r.__testcaseName)).toEqual(["Brief ins Ausland"]);
    expect(filterTestcaseRows(rows, "positive", "", cols)).toHaveLength(2);
    expect(filterTestcaseRows(rows, "seed", "", cols).map((r) => r.__testcaseName)).toEqual(["TC_1"]);
    expect(filterTestcaseRows(rows, "supplemented", "", cols)).toHaveLength(0);
  });

  it("sucht ohne Groß-/Kleinschreibung in Name und Werten, kombiniert mit der Art", () => {
    expect(filterTestcaseRows(rows, "all", "at", cols)).toHaveLength(2);
    expect(filterTestcaseRows(rows, "all", "  AUSLAND ", cols)).toHaveLength(1);
    expect(filterTestcaseRows(rows, "positive", "at", cols).map((r) => r.__testcaseName)).toEqual(["TC_2"]);
  });
});

describe("Testfalltabelle filtern", () => {
  it("zeigt nur Negativtests und die Anzahl", () => {
    render(<TestCasePanel projectId={1} />);
    expect(names()).toHaveLength(3);
    fireEvent.change(screen.getByLabelText("Anzeigen:"), { target: { value: "negative" } });
    expect(names()).toEqual(["Brief ins Ausland"]);
    expect(screen.getByTestId("filter-count")).toHaveTextContent("1 von 3 angezeigt");
  });

  it("bietet Seeds nur an, wenn es Seed-Testfälle gibt", () => {
    render(<TestCasePanel projectId={1} />);
    const options = Array.from((screen.getByLabelText("Anzeigen:") as HTMLSelectElement).options).map((o) => o.value);
    expect(options).toEqual(["all", "negative", "positive", "seed"]);
  });

  it("sucht nach Wert, meldet leere Treffer und setzt zurück", () => {
    render(<TestCasePanel projectId={1} />);
    const search = screen.getByRole("searchbox", { name: "Testfälle nach Name oder Wert filtern" });
    fireEvent.change(search, { target: { value: "schwer" } });
    expect(names()).toEqual(["TC_2"]);
    fireEvent.change(search, { target: { value: "gibt es nicht" } });
    expect(screen.getByTestId("filter-empty")).toHaveTextContent("Kein Testfall passt zum Filter.");
    fireEvent.click(screen.getByRole("button", { name: "Filter zurücksetzen" }));
    expect(names()).toHaveLength(3);
    expect(screen.queryByTestId("filter-count")).not.toBeInTheDocument();
  });

  it("exportiert als CSV nur die gefilterten Zeilen", async () => {
    const blobs: Blob[] = [];
    const origCreate = URL.createObjectURL;
    URL.createObjectURL = vi.fn((b: Blob) => { blobs.push(b); return "blob:x"; }) as never;
    URL.revokeObjectURL = vi.fn();
    try {
      render(<TestCasePanel projectId={1} />);
      fireEvent.change(screen.getByLabelText("Anzeigen:"), { target: { value: "positive" } });
      fireEvent.click(screen.getByTitle(/als CSV exportieren/));
      const text = await new Promise<string>((resolve) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result));
        reader.readAsText(blobs[0]);
      });
      const withoutBom = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
      const lines = withoutBom.split("\r\n");
      expect(lines).toHaveLength(3);  // Kopf + 2 Positivtests
      expect(text).not.toContain("Brief ins Ausland");
    } finally {
      URL.createObjectURL = origCreate;
    }
  });
});
