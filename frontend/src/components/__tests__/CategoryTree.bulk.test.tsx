// Massenbearbeitung im Kategoriebaum: Mehrfachauswahl, Sammelaktionen, Werteliste einfuegen
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import CategoryTree from "../CategoryTree";
import { useCategoryStore } from "../../store/categoryStore";
import i18n from "../../i18n";
import { useToastStore } from "../Toast";

vi.mock("../../store/categoryStore", () => ({ useCategoryStore: vi.fn() }));
vi.mock("../../api/client", () => ({
  categoriesApi: { setDefault: vi.fn(), unsetDefault: vi.fn(), updateProperties: vi.fn() },
  categoryPropertiesApi: { updateCategoryType: vi.fn(), updateRiskWeight: vi.fn() },
  datanodesApi: { getTree: vi.fn().mockResolvedValue([]) },
}));

const val = (id: number, value: string) => ({ id, value, risk_weight: 1, vtype: "string", allowed: true, is_default: false });

let pasteValues: ReturnType<typeof vi.fn>;
let updateValuesBulk: ReturnType<typeof vi.fn>;
let deleteValuesBulk: ReturnType<typeof vi.fn>;

beforeEach(async () => {
  await i18n.changeLanguage("de");
  pasteValues = vi.fn().mockResolvedValue({ created: [val(30, "x"), val(31, "y")], skipped: ["EU"] });
  updateValuesBulk = vi.fn().mockResolvedValue(undefined);
  deleteValuesBulk = vi.fn().mockResolvedValue(undefined);
  vi.mocked(useCategoryStore).mockReturnValue({
    categories: [
      { id: 1, name: "Gewicht", order_index: 0, is_result: false },
      { id: 2, name: "Zone", order_index: 1, is_result: false },
    ],
    values: { 1: [val(10, "leicht"), val(11, "mittel"), val(12, "schwer")], 2: [val(20, "EU")] },
    loading: false, error: null,
    fetchCategories: vi.fn(), createCategory: vi.fn(), deleteCategory: vi.fn(),
    fetchValues: vi.fn().mockResolvedValue(undefined), createValue: vi.fn(), deleteValue: vi.fn(),
    renameCategory: vi.fn(), renameValue: vi.fn(), reorderCategories: vi.fn(), reorderValues: vi.fn(),
    pasteValues, updateValuesBulk, deleteValuesBulk,
    canUndo: false, canRedo: false, undo: vi.fn(), redo: vi.fn(),
  } as unknown as ReturnType<typeof useCategoryStore>);
});

function renderExpanded() {
  render(<CategoryTree projectId={1} />);
  fireEvent.click(screen.getByText("Gewicht"));
  fireEvent.click(screen.getByText("Zone"));
}
const row = (name: string) => screen.getByText(name).closest("li") as HTMLElement;

describe("Mehrfachauswahl", () => {
  it("Strg-Klick wählt mehrere Werte, auch über Kategorien hinweg", () => {
    renderExpanded();
    expect(screen.queryByTestId("bulk-toolbar")).not.toBeInTheDocument();
    fireEvent.click(row("leicht"));
    fireEvent.click(row("schwer"), { ctrlKey: true });
    fireEvent.click(row("EU"), { ctrlKey: true });
    expect(screen.getByTestId("bulk-count").textContent).toBe("3 Werte ausgewählt");
    expect(row("leicht")).toHaveAttribute("aria-selected", "true");
    expect(row("mittel")).toHaveAttribute("aria-selected", "false");
    // nochmal Strg-Klick nimmt ihn wieder raus
    fireEvent.click(row("EU"), { ctrlKey: true });
    expect(screen.getByTestId("bulk-count").textContent).toBe("2 Werte ausgewählt");
    // normaler Klick hebt die Auswahl auf
    fireEvent.click(row("mittel"));
    expect(screen.queryByTestId("bulk-toolbar")).not.toBeInTheDocument();
  });

  it("Umschalt-Klick wählt einen Bereich in der Kategorie", () => {
    renderExpanded();
    fireEvent.click(row("leicht"));
    fireEvent.click(row("schwer"), { shiftKey: true });
    expect(screen.getByTestId("bulk-count").textContent).toBe("3 Werte ausgewählt");
  });

  it("Rechtsklick auf die Kategorie bietet 'Alle Werte auswählen'", () => {
    renderExpanded();
    fireEvent.contextMenu(screen.getByText("Gewicht"));
    fireEvent.click(screen.getByText("Alle Werte auswählen"));
    expect(screen.getByTestId("bulk-count").textContent).toBe("3 Werte ausgewählt");
  });
});

describe("Sammelaktionen", () => {
  function selectTwo() {
    renderExpanded();
    fireEvent.click(row("leicht"));
    fireEvent.click(row("EU"), { ctrlKey: true });
  }

  it("setzt das Risiko für alle ausgewählten Werte", async () => {
    selectTwo();
    fireEvent.change(screen.getByTestId("bulk-risk"), { target: { value: "5" } });
    await waitFor(() => expect(updateValuesBulk).toHaveBeenCalledWith([
      { id: 10, risk_weight: 5 }, { id: 20, risk_weight: 5 },
    ]));
  });

  it("markiert als Fehlerwert und als gültig", async () => {
    selectTwo();
    fireEvent.click(screen.getByTestId("bulk-error"));
    await waitFor(() => expect(updateValuesBulk).toHaveBeenCalledWith([
      { id: 10, allowed: false }, { id: 20, allowed: false },
    ]));
    fireEvent.click(screen.getByTestId("bulk-valid"));
    await waitFor(() => expect(updateValuesBulk).toHaveBeenLastCalledWith([
      { id: 10, allowed: true }, { id: 20, allowed: true },
    ]));
  });

  it("löscht nach Rückfrage und hebt die Auswahl auf", async () => {
    selectTwo();
    const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(true);
    fireEvent.click(screen.getByTestId("bulk-delete"));
    await waitFor(() => expect(deleteValuesBulk).toHaveBeenCalledWith([10, 20], false));
    await waitFor(() => expect(screen.queryByTestId("bulk-toolbar")).not.toBeInTheDocument());
    expect(confirmSpy).toHaveBeenCalledWith(expect.stringContaining("2 Werte löschen?"));
    confirmSpy.mockRestore();
  });

  it("löscht nichts, wenn die Rückfrage abgelehnt wird", () => {
    selectTwo();
    const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(false);
    fireEvent.click(screen.getByTestId("bulk-delete"));
    expect(deleteValuesBulk).not.toHaveBeenCalled();
    confirmSpy.mockRestore();
  });
});

describe("Werteliste aus der Zwischenablage", () => {
  const input = () => screen.getAllByLabelText("Neuer Wert... (Enter)")[1] as HTMLInputElement;

  it("legt mehrere Zeilen (und Tabellenzellen) als einzelne Werte an", async () => {
    renderExpanded();
    fireEvent.paste(input(), { clipboardData: { getData: () => "AT\r\nCH\n\n  FR \tIT\n" } });
    await waitFor(() => expect(pasteValues).toHaveBeenCalledWith(2, ["AT", "CH", "FR", "IT"]));
    await waitFor(() => expect(useToastStore.getState().toasts.map((x) => x.message))
      .toContain("2 Werte eingefügt, 1 schon vorhanden"));
  });

  it("ein einzelner Wert wird normal ins Feld eingefügt", () => {
    renderExpanded();
    fireEvent.paste(input(), { clipboardData: { getData: () => "AT" } });
    expect(pasteValues).not.toHaveBeenCalled();
  });
});
