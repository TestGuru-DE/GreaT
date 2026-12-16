// Kategoriebaum: Default-Wert per Rechtsklick und Taste D, Werte per Drag & Drop sortieren.
// Regression: Das Kontextmenue der Kategorie ueberdeckte das des Werts ("Als Default markieren"
// war nie zu sehen), und Werte liessen sich nicht ziehen (es wurde die ganze Kategorie gezogen).
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import CategoryTree from "../CategoryTree";
import { useCategoryStore } from "../../store/categoryStore";
import { categoriesApi, categoryPropertiesApi } from "../../api/client";
import i18n from "../../i18n";

vi.mock("../../store/categoryStore", () => ({
  useCategoryStore: vi.fn(),
}));

vi.mock("../../api/client", () => ({
  categoriesApi: { setDefault: vi.fn().mockResolvedValue({}), unsetDefault: vi.fn().mockResolvedValue({}) },
  categoryPropertiesApi: { updateCategoryType: vi.fn(), updateRiskWeight: vi.fn().mockResolvedValue({}) },
  datanodesApi: { getTree: vi.fn().mockResolvedValue([]) },
}));

const val = (id: number, value: string, is_default = false) =>
  ({ id, value, risk_weight: 1, vtype: "string", allowed: true, is_default });

let reorderValues: ReturnType<typeof vi.fn>;
let toggleDefault: ReturnType<typeof vi.fn>;
let setCategoryWeight: ReturnType<typeof vi.fn>;
let reorderCategories: ReturnType<typeof vi.fn>;
let fetchValues: ReturnType<typeof vi.fn>;

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(categoriesApi.setDefault).mockClear();
  vi.mocked(categoriesApi.unsetDefault).mockClear();
  reorderValues = vi.fn().mockResolvedValue(undefined);
  toggleDefault = vi.fn().mockResolvedValue(true);
  setCategoryWeight = vi.fn().mockResolvedValue(undefined);
  reorderCategories = vi.fn().mockResolvedValue(undefined);
  fetchValues = vi.fn().mockResolvedValue(undefined);
  vi.mocked(useCategoryStore).mockReturnValue({
    categories: [
      { id: 1, name: "Gewicht", order_index: 0, is_result: false, risk_weight: 3 },
      { id: 2, name: "Zone", order_index: 1, is_result: false },
    ],
    values: { 1: [val(10, "leicht", true), val(11, "schwer")], 2: [val(20, "EU")] },
    loading: false,
    error: null,
    fetchCategories: vi.fn(),
    createCategory: vi.fn(),
    deleteCategory: vi.fn(),
    fetchValues,
    createValue: vi.fn(),
    deleteValue: vi.fn(),
    renameCategory: vi.fn(),
    renameValue: vi.fn(),
    reorderCategories,
    reorderValues,
    toggleDefault,
    setCategoryWeight,
    canUndo: false,
    canRedo: false,
    undo: vi.fn(),
    redo: vi.fn(),
  } as unknown as ReturnType<typeof useCategoryStore>);
});

function renderExpanded() {
  render(<CategoryTree projectId={1} />);
  fireEvent.click(screen.getByText("Gewicht"));
  fireEvent.click(screen.getByText("Zone"));
}

const valueRow = (name: string) => screen.getByText(name).closest("li") as HTMLElement;

describe("Default-Wert", () => {
  it("Rechtsklick auf einen Wert zeigt das Wert-Menue mit 'Als Default markieren'", async () => {
    renderExpanded();
    fireEvent.contextMenu(valueRow("schwer"));
    expect(screen.getByText("★ Als Default markieren (D)")).toBeInTheDocument();
    expect(screen.queryByText("Typ: Ursache")).not.toBeInTheDocument();
    fireEvent.click(screen.getByText("★ Als Default markieren (D)"));
    await waitFor(() => expect(toggleDefault).toHaveBeenCalledWith(1, 11));
  });

  it("bietet beim Default-Wert 'Default entfernen' an", async () => {
    renderExpanded();
    fireEvent.contextMenu(valueRow("leicht"));
    fireEvent.click(screen.getByText("✕ Default entfernen (D)"));
    await waitFor(() => expect(toggleDefault).toHaveBeenCalledWith(1, 10));
  });

  it("Rechtsklick auf die Kategorie zeigt weiterhin das Kategorie-Menue", () => {
    renderExpanded();
    fireEvent.contextMenu(screen.getByText("Gewicht"));
    expect(screen.getByText("Typ: Ursache")).toBeInTheDocument();
    expect(screen.queryByText("★ Als Default markieren (D)")).not.toBeInTheDocument();
  });

  it("Taste D schaltet den Default des gewaehlten Werts um", async () => {
    renderExpanded();
    fireEvent.click(valueRow("schwer"));
    fireEvent.keyDown(window, { key: "d" });
    await waitFor(() => expect(toggleDefault).toHaveBeenCalledWith(1, 11));
  });

  it("Tippen von 'd' oder Entf in einem Eingabefeld loest keine Kuerzel aus", () => {
    const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(false);
    renderExpanded();
    fireEvent.click(valueRow("schwer"));
    const input = screen.getAllByPlaceholderText(/Neuer Wert/)[0];
    fireEvent.keyDown(input, { key: "d" });
    fireEvent.keyDown(input, { key: "Delete" });
    expect(toggleDefault).not.toHaveBeenCalled();
    expect(confirmSpy).not.toHaveBeenCalled();
    confirmSpy.mockRestore();
  });
});

describe("Werte per Drag & Drop sortieren", () => {
  it("verschiebt einen Wert innerhalb der Kategorie, ohne die Kategorie zu ziehen", async () => {
    renderExpanded();
    const dataTransfer = { effectAllowed: "" };
    fireEvent.dragStart(valueRow("schwer"), { dataTransfer });
    fireEvent.dragOver(valueRow("leicht"), { dataTransfer });
    fireEvent.drop(valueRow("leicht"), { dataTransfer });
    await waitFor(() => expect(reorderValues).toHaveBeenCalledWith(1, [11, 10]));
    expect(reorderCategories).not.toHaveBeenCalled();
  });

  it("ignoriert das Ablegen in einer anderen Kategorie", () => {
    renderExpanded();
    const dataTransfer = { effectAllowed: "" };
    fireEvent.dragStart(valueRow("schwer"), { dataTransfer });
    fireEvent.dragOver(valueRow("EU"), { dataTransfer });
    fireEvent.drop(valueRow("EU"), { dataTransfer });
    fireEvent.drop(screen.getByText("Zone").closest("li") as HTMLElement, { dataTransfer });
    expect(reorderValues).not.toHaveBeenCalled();
    expect(reorderCategories).not.toHaveBeenCalled();
  });

  it("Kategorien lassen sich weiterhin ziehen", async () => {
    renderExpanded();
    const zone = screen.getByText("Zone").closest("li[data-category-id]") as HTMLElement;
    const gewicht = screen.getByText("Gewicht").closest("li[data-category-id]") as HTMLElement;
    fireEvent.dragStart(zone);
    fireEvent.dragOver(gewicht);
    fireEvent.drop(gewicht);
    await waitFor(() => expect(reorderCategories).toHaveBeenCalledWith(1, [2, 1]));
    expect(reorderValues).not.toHaveBeenCalled();
  });
});

describe("Kategoriegewicht (risikobasierte Generierung)", () => {
  it("zeigt ein Gewicht ueber 1 in der Kopfzeile", () => {
    render(<CategoryTree projectId={1} />);
    expect(screen.getByTestId("category-weight-badge-1")).toHaveTextContent("×3");
    expect(screen.queryByTestId("category-weight-badge-2")).not.toBeInTheDocument();
  });

  it("speichert ein geaendertes Gewicht und laedt die Kategorien neu", async () => {
    renderExpanded();
    const input = screen.getByLabelText("Kategoriegewicht Zone");
    expect(input).toHaveValue(1);
    fireEvent.change(input, { target: { value: "4" } });
    await waitFor(() => expect(setCategoryWeight).toHaveBeenCalledWith(2, 4));
    fireEvent.change(input, { target: { value: "42" } });
    await waitFor(() => expect(setCategoryWeight).toHaveBeenLastCalledWith(2, 10));
  });
});
