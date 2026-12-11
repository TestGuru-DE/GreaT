// Klassische Regeln bearbeiten und benennen; Hinweis auf tote Werte nach dem Speichern
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import RulesPanel from "../RulesPanel";
import { rulesApi, categoriesApi, valuesApi } from "../../api/client";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({
    t: (key: string, params?: Record<string, unknown>) =>
      params ? `${key} ${JSON.stringify(params)}` : key,
    i18n: { language: "de" },
  }),
}));
vi.mock("../RuleVisualization", () => ({ default: () => null }));
vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn(), create: vi.fn(), update: vi.fn(), delete: vi.fn() },
  categoriesApi: { list: vi.fn() },
  valuesApi: { list: vi.fn() },
}));

const categories = [
  { id: 1, name: "Zahlart", order_index: 0 },
  { id: 2, name: "Land", order_index: 1 },
];
const valuesByCat: Record<number, { value: string }[]> = {
  1: [{ value: "Karte" }, { value: "Bar" }],
  2: [{ value: "DE" }, { value: "AT" }],
};
const rule = {
  id: 7, type: "exclude", name: "Kein Bargeld in AT", if_category_id: 1, if_value: "Bar",
  then_category_id: 2, then_value: "AT", then_values_json: null,
};
const saved = (over: Record<string, unknown> = {}) => ({
  ...rule, conflict_with: [], unreachable_values: [], unsatisfiable: false, check_incomplete: false, ...over,
});

describe("RulesPanel – Regel bearbeiten und benennen", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(rulesApi.list).mockResolvedValue([rule] as never);
    vi.mocked(categoriesApi.list).mockResolvedValue(categories as never);
    vi.mocked(valuesApi.list).mockImplementation((c: number) => Promise.resolve((valuesByCat[c] ?? []) as never));
  });

  it("zeigt den Namen der Regel in der Liste", async () => {
    render(<RulesPanel projectId={1} />);
    expect(await screen.findByText("Kein Bargeld in AT")).toBeInTheDocument();
  });

  it("lädt die Regel ins Formular und speichert Änderungen per update", async () => {
    vi.mocked(rulesApi.update).mockResolvedValue(saved({ name: "Bar nicht nach AT", if_value: "Bar" }) as never);
    render(<RulesPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("rule-edit-7"));

    expect(screen.getByTestId("rule-form-title").textContent).toContain("rulesPanel.editTitle");
    const name = screen.getByLabelText("rulesPanel.nameLabel") as HTMLInputElement;
    await waitFor(() => expect(name.value).toBe("Kein Bargeld in AT"));
    const selects = screen.getAllByRole("combobox") as HTMLSelectElement[];
    await waitFor(() => {
      expect(selects[0].value).toBe("exclude");
      expect(selects[2].value).toBe("Bar");
      expect(selects[4].value).toBe("AT");
    });

    fireEvent.change(name, { target: { value: "Bar nicht nach AT" } });
    fireEvent.click(screen.getByTestId("rule-save"));
    await waitFor(() => expect(rulesApi.update).toHaveBeenCalledWith(1, 7, expect.objectContaining({
      type: "exclude", name: "Bar nicht nach AT", if_category_id: 1, if_value: "Bar",
      then_category_id: 2, then_value: "AT",
    })));
    expect(rulesApi.create).not.toHaveBeenCalled();
    expect(await screen.findByText("Bar nicht nach AT")).toBeInTheDocument();
    expect(screen.getByTestId("rule-form-title").textContent).toContain("rulesPanel.createTitle");
  });

  it("Abbrechen verlässt den Bearbeiten-Modus ohne Speichern", async () => {
    render(<RulesPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("rule-edit-7"));
    fireEvent.click(screen.getByTestId("rule-cancel"));
    expect(screen.getByTestId("rule-form-title").textContent).toContain("rulesPanel.createTitle");
    expect((screen.getByLabelText("rulesPanel.nameLabel") as HTMLInputElement).value).toBe("");
    expect(rulesApi.update).not.toHaveBeenCalled();
  });

  it("meldet tote Werte nach dem Anlegen", async () => {
    vi.mocked(rulesApi.list).mockResolvedValue([] as never);
    vi.mocked(rulesApi.create).mockResolvedValue(saved({
      id: 8, unreachable_values: [{ category: "Zahlart", value: "Bar" }],
    }) as never);
    render(<RulesPanel projectId={1} />);
    await screen.findByTestId("rule-save");
    fireEvent.change(screen.getByLabelText("rulesPanel.nameLabel"), { target: { value: "Neu" } });
    fireEvent.click(screen.getByTestId("rule-save"));
    expect(await screen.findByText(/rulesPanel\.deadValues.*Zahlart = Bar/)).toBeInTheDocument();
    expect(rulesApi.create).toHaveBeenCalledWith(1, expect.objectContaining({ name: "Neu" }));
  });

  it("meldet ein unerfüllbares Modell", async () => {
    vi.mocked(rulesApi.update).mockResolvedValue(saved({ unsatisfiable: true }) as never);
    render(<RulesPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("rule-edit-7"));
    fireEvent.click(screen.getByTestId("rule-save"));
    expect(await screen.findByText(/rulesPanel\.unsatisfiable/)).toBeInTheDocument();
  });
});
