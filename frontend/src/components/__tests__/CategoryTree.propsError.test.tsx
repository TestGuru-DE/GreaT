// Wert-Eigenschaften (Risiko, Typ, Fehlerwert): ein fehlgeschlagenes Speichern wird gemeldet.
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import i18n from "../../i18n";
import CategoryTree from "../CategoryTree";
import { useCategoryStore } from "../../store/categoryStore";
import { useToastStore } from "../Toast";

vi.mock("../../store/categoryStore", () => ({ useCategoryStore: vi.fn() }));
vi.mock("../../api/client", () => ({
  datanodesApi: { getTree: vi.fn().mockResolvedValue([]) },
  renameApi: { renameCategory: vi.fn(), renameValue: vi.fn() },
  reorderApi: { reorderCategories: vi.fn() },
  categoriesApi: { list: vi.fn().mockResolvedValue([]) },
  categoryPropertiesApi: { updateIsResult: vi.fn(), updateCategoryType: vi.fn() },
}));

const updateValueProperties = vi.fn();

beforeEach(async () => {
  await i18n.changeLanguage("de");
  useToastStore.setState({ toasts: [] });
  updateValueProperties.mockReset().mockRejectedValue(new Error("weg"));
  vi.mocked(useCategoryStore).mockReturnValue({
    categories: [{ id: 1, name: "Farbe", order_index: 0, risk_weight: 1 }],
    values: { 1: [{ id: 11, value: "rot", risk_weight: 1, vtype: "string", allowed: true, is_default: false }] },
    loading: false, error: null, fetchCategories: vi.fn(), createCategory: vi.fn(), deleteCategory: vi.fn(),
    fetchValues: vi.fn(), createValue: vi.fn(), deleteValue: vi.fn(), updateValueProperties,
    canUndo: false, canRedo: false, undo: vi.fn(), redo: vi.fn(),
  } as unknown as ReturnType<typeof useCategoryStore>);
});

async function expand() {
  render(<CategoryTree projectId={5} />);
  fireEvent.click(document.querySelector("[data-cat-button=\"1\"]")!);
}

const errors = () => useToastStore.getState().toasts.filter((t) => t.type === "error");

describe("CategoryTree Wert-Eigenschaften", () => {
  it("meldet einen Fehler beim Ändern des Risikos", async () => {
    await expand();
    fireEvent.change(screen.getByRole("spinbutton", { name: i18n.t("categoryTree.valueRiskFor", { name: "rot" }) }),
      { target: { value: "3" } });
    await waitFor(() => expect(errors()).toHaveLength(1));
  });

  it("meldet einen Fehler beim Ändern des Typs", async () => {
    await expand();
    fireEvent.change(screen.getByRole("combobox", { name: i18n.t("categoryTree.valueTypeFor", { name: "rot" }) }),
      { target: { value: "number" } });
    await waitFor(() => expect(errors()).toHaveLength(1));
  });

  it("meldet einen Fehler beim Markieren als Fehlerwert", async () => {
    await expand();
    fireEvent.click(screen.getByRole("checkbox", { name: i18n.t("categoryTree.errorValueFor", { name: "rot" }) }));
    await waitFor(() => expect(errors()).toHaveLength(1));
  });
});
