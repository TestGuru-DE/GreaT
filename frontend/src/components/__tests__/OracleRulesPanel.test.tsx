// Orakel-Regeln pflegen: Liste in Prioritaetsreihenfolge, anlegen, verschieben, umwandeln
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import OracleRulesPanel from "../OracleRulesPanel";
import { categoriesApi, oracleRulesApi, rulesApi, valuesApi } from "../../api/client";
import i18n from "../../i18n";

vi.mock("../../api/client", () => ({
  categoriesApi: { list: vi.fn() },
  valuesApi: { list: vi.fn() },
  rulesApi: { list: vi.fn() },
  oracleRulesApi: {
    list: vi.fn(), create: vi.fn(), update: vi.fn(), remove: vi.fn(), reorder: vi.fn(), fromRule: vi.fn(),
  },
}));

const CATS = [
  { id: 1, project_id: 5, name: "Gewicht", is_result: false },
  { id: 2, project_id: 5, name: "Porto", is_result: true },
];
const VALUES: Record<number, { id: number; value: string; category_id: number }[]> = {
  1: [{ id: 11, value: "leicht", category_id: 1 }, { id: 12, value: "schwer", category_id: 1 }],
  2: [{ id: 21, value: "1,00", category_id: 2 }],
};
const RULES = [
  { id: 7, project_id: 5, name: "Schwer", order_index: 0, condition: { op: "eq", category_id: 1, value_id: 12 },
    result_category_id: 2, result_category_name: "Porto", result_value: "5,00", is_valid: true },
  { id: 8, project_id: 5, name: "Sonst", order_index: 1, condition: null,
    result_category_id: 2, result_category_name: "Porto", result_value: "1,00", is_valid: false },
];

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage("de");
  vi.mocked(categoriesApi.list).mockResolvedValue(CATS as never);
  vi.mocked(valuesApi.list).mockImplementation((cid: number) => Promise.resolve(VALUES[cid] ?? []) as never);
  vi.mocked(oracleRulesApi.list).mockResolvedValue(RULES as never);
  vi.mocked(rulesApi.list).mockResolvedValue([
    { id: 40, type: "dependency", if_category_id: 1, if_value: "leicht", then_category_id: 2, then_value: "1,00", then_values_json: null },
    { id: 41, type: "exclude", if_category_id: 1, if_value: "leicht", then_category_id: 2, then_value: "1,00", then_values_json: null },
  ] as never);
});

describe("OracleRulesPanel", () => {
  it("zeigt die Regeln in Reihenfolge mit WENN/DANN, Sonst-Regel und Ungültig-Hinweis", async () => {
    render(<OracleRulesPanel projectId={5} />);
    const first = await screen.findByTestId("oracle-rule-7");
    expect(first).toHaveTextContent('WENN Gewicht = "schwer" DANN Porto = „5,00“');
    const second = screen.getByTestId("oracle-rule-8");
    expect(second).toHaveTextContent("Immer DANN Porto = „1,00“");
    expect(second).toHaveTextContent("Ungültig");
    expect(screen.getByRole("button", { name: "„Schwer“ nach oben" })).toBeDisabled();
  });

  it("verschiebt eine Regel nach oben", async () => {
    vi.mocked(oracleRulesApi.reorder).mockResolvedValue([RULES[1], RULES[0]] as never);
    render(<OracleRulesPanel projectId={5} />);
    fireEvent.click(await screen.findByRole("button", { name: "„Sonst“ nach oben" }));
    await waitFor(() => expect(oracleRulesApi.reorder).toHaveBeenCalledWith(5, [8, 7]));
    const items = within(screen.getByTestId("oracle-list")).getAllByRole("listitem");
    expect(items[0]).toHaveTextContent("Sonst");
  });

  it("legt eine Regel ohne Bedingung an", async () => {
    vi.mocked(oracleRulesApi.create).mockResolvedValue(RULES[1] as never);
    render(<OracleRulesPanel projectId={5} />);
    fireEvent.click(await screen.findByTestId("oracle-new"));
    const form = screen.getByTestId("oracle-form");
    fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Standard" } });
    fireEvent.click(within(form).getByLabelText(/Ohne Bedingung/));
    fireEvent.change(within(form).getByLabelText(/Wert/), { target: { value: "1,00" } });
    fireEvent.click(screen.getByTestId("oracle-save"));
    await waitFor(() => expect(oracleRulesApi.create).toHaveBeenCalledWith(5, {
      name: "Standard", condition: null, result_category_id: 2, result_value: "1,00",
    }));
  });

  it("speichert ohne Bedingung und ohne 'immer' nicht", async () => {
    render(<OracleRulesPanel projectId={5} />);
    fireEvent.click(await screen.findByTestId("oracle-new"));
    const form = screen.getByTestId("oracle-form");
    fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "X" } });
    fireEvent.change(within(form).getByLabelText(/Wert/), { target: { value: "1,00" } });
    fireEvent.click(screen.getByTestId("oracle-save"));
    expect(oracleRulesApi.create).not.toHaveBeenCalled();
  });

  it("bietet nur Abhängigkeitsregeln mit Ergebnis zum Umwandeln an", async () => {
    vi.mocked(oracleRulesApi.fromRule).mockResolvedValue(RULES[0] as never);
    render(<OracleRulesPanel projectId={5} />);
    const legacy = await screen.findByTestId("oracle-legacy");
    expect(within(legacy).getAllByRole("listitem")).toHaveLength(1);
    fireEvent.click(screen.getByTestId("oracle-convert-40"));
    await waitFor(() => expect(oracleRulesApi.fromRule).toHaveBeenCalledWith(5, 40));
  });

  it("erklärt, dass eine Ergebniskategorie fehlt", async () => {
    vi.mocked(categoriesApi.list).mockResolvedValue([CATS[0]] as never);
    render(<OracleRulesPanel projectId={5} />);
    expect(await screen.findByTestId("oracle-no-results")).toHaveTextContent("Ergebniskategorie");
  });
});
