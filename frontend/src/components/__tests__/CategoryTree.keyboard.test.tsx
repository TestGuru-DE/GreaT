// Kategorienbaum: vollstaendige Tastaturbedienung und zugaengliche Namen.
// - Enter loest fokussierte Knoepfe ausserhalb des Baums weiterhin aus (kein globales preventDefault)
// - Kategorien sind Knoepfe (aria-expanded), Pfeiltasten wechseln zwischen ihnen
// - Alt+Pfeil verschiebt Kategorien und Werte (Alternative zu Drag & Drop)
// - Aktionen-Menue je Kategorie mit ARIA-Menue-Muster (Fokus, Pfeiltasten, Escape)
// - Loeschen-Knopf der Werte mit Namen und bei Tastaturfokus sichtbar
// - Glyph-Knoepfe (+, ≈) mit zugaenglichem Namen
// - Wertanzahl wird ohne Aufklappen angezeigt
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import CategoryTree from "../CategoryTree";
import { useCategoryStore } from "../../store/categoryStore";
import i18n from "../../i18n";

vi.mock("../../store/categoryStore", () => ({
  useCategoryStore: vi.fn(),
}));

vi.mock("../../api/client", () => ({
  categoriesApi: { setDefault: vi.fn().mockResolvedValue({}), unsetDefault: vi.fn().mockResolvedValue({}) },
  categoryPropertiesApi: { updateCategoryType: vi.fn(), updateRiskWeight: vi.fn().mockResolvedValue({}) },
  datanodesApi: { getTree: vi.fn().mockResolvedValue([]) },
}));

const val = (id: number, value: string) =>
  ({ id, value, risk_weight: 1, vtype: "string", allowed: true, is_default: false });

let reorderCategories: ReturnType<typeof vi.fn>;
let reorderValues: ReturnType<typeof vi.fn>;
let setCategoryType: ReturnType<typeof vi.fn>;
let fetchAllValues: ReturnType<typeof vi.fn>;
let renameCategory: ReturnType<typeof vi.fn>;

function mockStore(values: Record<number, ReturnType<typeof val>[]>) {
  vi.mocked(useCategoryStore).mockReturnValue({
    categories: [
      { id: 1, name: "Gewicht", order_index: 0, is_result: false },
      { id: 2, name: "Zone", order_index: 1, is_result: false },
    ],
    values,
    loading: false,
    error: null,
    fetchCategories: vi.fn().mockResolvedValue(undefined),
    fetchAllValues,
    createCategory: vi.fn(),
    deleteCategory: vi.fn(),
    fetchValues: vi.fn().mockResolvedValue([]),
    createValue: vi.fn(),
    deleteValue: vi.fn(),
    renameCategory,
    renameValue: vi.fn(),
    reorderCategories,
    reorderValues,
    toggleDefault: vi.fn(),
    setCategoryWeight: vi.fn(),
    setCategoryType,
  } as unknown as ReturnType<typeof useCategoryStore>);
}

beforeEach(async () => {
  await i18n.changeLanguage("de");
  reorderCategories = vi.fn().mockResolvedValue(undefined);
  reorderValues = vi.fn().mockResolvedValue(undefined);
  setCategoryType = vi.fn().mockResolvedValue(undefined);
  fetchAllValues = vi.fn().mockResolvedValue(undefined);
  renameCategory = vi.fn().mockResolvedValue(undefined);
  mockStore({ 1: [val(10, "leicht"), val(11, "schwer")], 2: [val(20, "EU")] });
});

const categoryButton = (name: string) => screen.getByRole("button", { name: new RegExp(`^${name}\\b`) });

describe("Enter-Taste ausserhalb des Kategorienbaums", () => {
  it("loest einen fokussierten Knopf auf der Seite weiterhin aus", async () => {
    const user = userEvent.setup();
    const onClick = vi.fn();
    render(<><button type="button" onClick={onClick}>Umbenennen</button><CategoryTree projectId={1} /></>);
    screen.getByRole("button", { name: "Umbenennen" }).focus();
    await user.keyboard("{Enter}");
    expect(onClick).toHaveBeenCalledTimes(1);
  });
});

describe("Kategorien per Tastatur", () => {
  it("Kategorie ist ein Knopf mit aria-expanded; Enter klappt auf", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    const btn = categoryButton("Gewicht");
    expect(btn).toHaveAttribute("aria-expanded", "false");
    btn.focus();
    await user.keyboard("{Enter}");
    expect(categoryButton("Gewicht")).toHaveAttribute("aria-expanded", "true");
  });

  it("Pfeil nach unten setzt den Fokus auf die naechste Kategorie", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    categoryButton("Gewicht").focus();
    await user.keyboard("{ArrowDown}");
    expect(categoryButton("Zone")).toHaveFocus();
    await user.keyboard("{ArrowUp}");
    expect(categoryButton("Gewicht")).toHaveFocus();
  });

  it("Alt+Pfeil nach unten verschiebt die Kategorie", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    categoryButton("Gewicht").focus();
    await user.keyboard("{Alt>}{ArrowDown}{/Alt}");
    await waitFor(() => expect(reorderCategories).toHaveBeenCalledWith(1, [2, 1]));
  });

  it("F2 auf der Kategorie startet das Umbenennen mit Fokus im Feld", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    categoryButton("Zone").focus();
    await user.keyboard("{F2}");
    const input = screen.getByRole("textbox", { name: "Kategorie umbenennen" });
    expect(input).toHaveFocus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("textbox", { name: "Kategorie umbenennen" })).not.toBeInTheDocument();
    expect(renameCategory).not.toHaveBeenCalled();
  });
});

describe("Aktionen-Menue je Kategorie", () => {
  it("oeffnet ein Menue mit Fokus auf dem ersten Eintrag; Pfeiltasten und Enter waehlen", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    const trigger = screen.getByRole("button", { name: "Aktionen für Kategorie Gewicht" });
    expect(trigger).toHaveAttribute("aria-haspopup", "menu");
    trigger.focus();
    await user.keyboard("{Enter}");
    const menu = screen.getByRole("menu");
    const items = within(menu).getAllByRole("menuitem");
    expect(items[0]).toHaveFocus();
    await user.keyboard("{ArrowDown}{ArrowDown}");
    expect(within(menu).getByRole("menuitem", { name: "Typ: Ursache" })).toHaveFocus();
    await user.keyboard("{Enter}");
    await waitFor(() => expect(setCategoryType).toHaveBeenCalledWith(1, "cause"));
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("Escape schliesst das Menue und gibt den Fokus an den Ausloeser zurueck", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    const trigger = screen.getByRole("button", { name: "Aktionen für Kategorie Zone" });
    trigger.focus();
    await user.keyboard("{Enter}");
    expect(screen.getByRole("menu")).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });

  it("bietet Verschieben nach oben/unten an", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    await user.click(screen.getByRole("button", { name: "Aktionen für Kategorie Zone" }));
    await user.click(screen.getByRole("menuitem", { name: /Nach oben verschieben/ }));
    await waitFor(() => expect(reorderCategories).toHaveBeenCalledWith(1, [2, 1]));
  });
});

describe("Werte per Tastatur", () => {
  it("Loeschen-Knopf hat einen Namen und wird bei Tastaturfokus sichtbar", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    await user.click(categoryButton("Gewicht"));
    const del = screen.getByRole("button", { name: "Wert schwer löschen" });
    expect(del.className).toMatch(/focus-visible:opacity-100/);
  });

  it("Alt+Pfeil nach oben verschiebt einen Wert", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    await user.click(categoryButton("Gewicht"));
    screen.getByRole("button", { name: /^schwer/ }).focus();
    await user.keyboard("{Alt>}{ArrowUp}{/Alt}");
    await waitFor(() => expect(reorderValues).toHaveBeenCalledWith(1, [11, 10]));
  });
});

describe("Zugaengliche Namen und Wertanzahl", () => {
  it("Glyph-Knoepfe haben sprechende Namen", async () => {
    const user = userEvent.setup();
    render(<CategoryTree projectId={1} />);
    expect(screen.getByRole("button", { name: "Grenzwertanalyse für Gewicht" })).toBeInTheDocument();
    await user.click(categoryButton("Gewicht"));
    expect(screen.getByRole("button", { name: "Wert zu Gewicht hinzufügen" })).toBeInTheDocument();
  });

  it("laedt die Werte aller Kategorien, damit die Anzahl ohne Aufklappen stimmt", async () => {
    mockStore({});
    render(<CategoryTree projectId={1} />);
    await waitFor(() => expect(fetchAllValues).toHaveBeenCalled());
  });

  it("zeigt die Anzahl der Werte im Badge", () => {
    render(<CategoryTree projectId={1} />);
    expect(screen.getByTitle("2 Werte")).toHaveTextContent("2");
  });
});
