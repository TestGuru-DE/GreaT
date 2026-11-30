// Testfaelle umbenennen: Doppelklick auf den Namen und Gruppenumbenennung ("Portotestfall 1, 2, ...").
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import TestCasePanel from "../TestCasePanel";
import { useGenerateStore } from "../../store/generateStore";
import { useToastStore } from "../Toast";
import { ApiError } from "../../api/ApiError";
import i18n from "../../i18n";

vi.mock("../../store/generateStore", () => ({ useGenerateStore: vi.fn() }));
vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn(() => Promise.resolve([])) },
  logicalConstraintsApi: { list: vi.fn(() => Promise.resolve([])) },
  seedApi: { list: vi.fn(() => Promise.resolve([])) },
  generateApi: { listGenerations: vi.fn(), getTestcases: vi.fn() },
}));

const renameTestcase = vi.fn();
const renameAllTestcases = vi.fn();

function store() {
  return {
    testcases: [
      { id: 7, name: "TC_1", assignments: { Gewicht: "leicht" }, risk_coverage: 1 },
      { id: 8, name: "TC_2", assignments: { Gewicht: "schwer" }, risk_coverage: 2 },
    ],
    count: 2, loading: false, error: null, warnings: [], strategy: "each", generations: [{ id: 3, name: "G" }],
    generationsLoading: false, riskSummary: null, resultCategories: [], generationId: 3,
    setStrategy: vi.fn(), generate: vi.fn(), fetchGenerations: vi.fn(), loadGeneration: vi.fn(),
    renameGeneration: vi.fn(), updateAssignment: vi.fn(), renameTestcase, renameAllTestcases,
  } as unknown as ReturnType<typeof useGenerateStore>;
}

beforeEach(async () => {
  await i18n.changeLanguage("de");
  renameTestcase.mockReset().mockResolvedValue(undefined);
  renameAllTestcases.mockReset().mockResolvedValue(undefined);
  vi.mocked(useGenerateStore).mockReturnValue(store());
});

describe("Testfall umbenennen per Doppelklick", () => {
  it("zeigt den Namen in einer eigenen Spalte", () => {
    render(<TestCasePanel projectId={1} />);
    expect(screen.getByRole("columnheader", { name: /Name/ })).toBeInTheDocument();
    expect(screen.getAllByTestId("testcase-name").map((c) => c.textContent)).toEqual(["TC_1", "TC_2"]);
  });

  it("speichert den neuen Namen mit Enter", async () => {
    render(<TestCasePanel projectId={1} />);
    fireEvent.doubleClick(screen.getByText("TC_1"));
    const input = screen.getByRole("textbox", { name: "Testfall TC_1 umbenennen" });
    fireEvent.change(input, { target: { value: "  Leichter Brief " } });
    fireEvent.keyDown(input, { key: "Enter" });
    await waitFor(() => expect(renameTestcase).toHaveBeenCalledWith(7, "Leichter Brief"));
  });

  it("bricht mit Esc ab und speichert nichts", () => {
    render(<TestCasePanel projectId={1} />);
    fireEvent.doubleClick(screen.getByText("TC_2"));
    const input = screen.getByRole("textbox", { name: "Testfall TC_2 umbenennen" });
    fireEvent.change(input, { target: { value: "Anders" } });
    fireEvent.keyDown(input, { key: "Escape" });
    expect(renameTestcase).not.toHaveBeenCalled();
    expect(screen.getByText("TC_2")).toBeInTheDocument();
  });

  it("laesst sich per Tastatur (F2) starten", () => {
    render(<TestCasePanel projectId={1} />);
    fireEvent.keyDown(screen.getByText("TC_1"), { key: "F2" });
    expect(screen.getByRole("textbox", { name: "Testfall TC_1 umbenennen" })).toBeInTheDocument();
  });

  it("meldet einen doppelten Namen", async () => {
    renameTestcase.mockRejectedValue(new ApiError(409, "Ein Testfall mit diesem Namen existiert in dieser Generierung bereits"));
    const add = vi.spyOn(useToastStore.getState(), "add");
    render(<TestCasePanel projectId={1} />);
    fireEvent.doubleClick(screen.getByText("TC_2"));
    const input = screen.getByRole("textbox", { name: "Testfall TC_2 umbenennen" });
    fireEvent.change(input, { target: { value: "TC_1" } });
    fireEvent.blur(input);
    await waitFor(() => expect(add).toHaveBeenCalledWith(expect.stringContaining("existiert"), "error"));
  });
});

describe("Gruppenumbenennung", () => {
  it("zeigt eine Vorschau und benennt alle Testfaelle", async () => {
    render(<TestCasePanel projectId={1} />);
    fireEvent.click(screen.getByRole("button", { name: /Testfälle benennen/ }));
    fireEvent.change(screen.getByPlaceholderText("z. B. Portotestfall"), { target: { value: "Portotestfall" } });
    expect(screen.getByTestId("bulk-preview")).toHaveTextContent("Portotestfall 1, Portotestfall 2, … (2 Testfälle)");
    fireEvent.click(screen.getByRole("button", { name: "Benennen" }));
    await waitFor(() => expect(renameAllTestcases).toHaveBeenCalledWith("Portotestfall", 1));
  });

  it("nutzt die gewaehlte Startnummer und verlangt einen Namen", async () => {
    render(<TestCasePanel projectId={1} />);
    fireEvent.click(screen.getByRole("button", { name: /Testfälle benennen/ }));
    expect(screen.getByRole("button", { name: "Benennen" })).toBeDisabled();
    fireEvent.change(screen.getByPlaceholderText("z. B. Portotestfall"), { target: { value: "Fall" } });
    fireEvent.change(screen.getByRole("spinbutton"), { target: { value: "10" } });
    expect(screen.getByTestId("bulk-preview")).toHaveTextContent("Fall 10, Fall 11");
    fireEvent.click(screen.getByRole("button", { name: "Benennen" }));
    await waitFor(() => expect(renameAllTestcases).toHaveBeenCalledWith("Fall", 10));
  });

  it("fragt nach, bevor eigene Namen ersetzt werden", async () => {
    const base = store();
    vi.mocked(useGenerateStore).mockReturnValue({
      ...base, testcases: [{ ...base.testcases[0], name: "Leichter Brief" }, base.testcases[1]],
    } as unknown as ReturnType<typeof useGenerateStore>);
    const confirmSpy = vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
    render(<TestCasePanel projectId={1} />);
    fireEvent.click(screen.getByRole("button", { name: /Testfälle benennen/ }));
    fireEvent.change(screen.getByPlaceholderText("z. B. Portotestfall"), { target: { value: "Fall" } });
    fireEvent.click(screen.getByRole("button", { name: "Benennen" }));
    expect(confirmSpy).toHaveBeenCalledWith(expect.stringContaining("1 Testfälle haben bereits eigene Namen"));
    expect(renameAllTestcases).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Benennen" }));
    await waitFor(() => expect(renameAllTestcases).toHaveBeenCalledWith("Fall", 1));
    confirmSpy.mockRestore();
  });

  it("fragt bei Standardnamen TC_n nicht nach", async () => {
    const confirmSpy = vi.spyOn(window, "confirm");
    render(<TestCasePanel projectId={1} />);
    fireEvent.click(screen.getByRole("button", { name: /Testfälle benennen/ }));
    fireEvent.change(screen.getByPlaceholderText("z. B. Portotestfall"), { target: { value: "Fall" } });
    fireEvent.click(screen.getByRole("button", { name: "Benennen" }));
    await waitFor(() => expect(renameAllTestcases).toHaveBeenCalled());
    expect(confirmSpy).not.toHaveBeenCalled();
    confirmSpy.mockRestore();
  });
});
