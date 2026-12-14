// Orakel-Regeln: Löschen (mit Hinweis) und Verschieben rückgängig machen
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import OracleRulesPanel from "../OracleRulesPanel";
import { categoriesApi, oracleRulesApi, rulesApi, valuesApi } from "../../api/client";
import { useProjectHistory } from "../../store/projectHistoryStore";
import { useToastStore } from "../Toast";
import i18n from "../../i18n";

vi.mock("../../api/client", () => ({
  categoriesApi: { list: vi.fn() },
  valuesApi: { list: vi.fn() },
  rulesApi: { list: vi.fn(), create: vi.fn() },
  oracleRulesApi: {
    list: vi.fn(), create: vi.fn(), update: vi.fn(), remove: vi.fn(), reorder: vi.fn(), fromRule: vi.fn(),
  },
}));

const RULES = [
  { id: 7, project_id: 5, name: "Schwer", order_index: 0, condition: { op: "eq", category_id: 1, value_id: 12 },
    result_category_id: 2, result_value: "5,00", is_valid: true },
  { id: 8, project_id: 5, name: "Sonst", order_index: 1, condition: null, result_category_id: 2, result_value: "1,00", is_valid: true },
];

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage("de");
  useProjectHistory.setState({ projectId: null });
  useProjectHistory.getState().setProject(5);
  vi.mocked(categoriesApi.list).mockResolvedValue([
    { id: 1, project_id: 5, name: "Gewicht", is_result: false }, { id: 2, project_id: 5, name: "Porto", is_result: true },
  ] as never);
  vi.mocked(valuesApi.list).mockResolvedValue([{ id: 12, value: "schwer", category_id: 1 }] as never);
  vi.mocked(oracleRulesApi.list).mockResolvedValue(RULES as never);
  vi.mocked(rulesApi.list).mockResolvedValue([] as never);
});

describe("OracleRulesPanel – Rückgängig", () => {
  it("Löschen: Hinweis mit Rückgängig legt die Regel an alter Stelle wieder an", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(oracleRulesApi.remove).mockResolvedValue(undefined as never);
    vi.mocked(oracleRulesApi.create).mockResolvedValue({ ...RULES[0], id: 17 } as never);
    render(<OracleRulesPanel projectId={5} />);
    fireEvent.click(await screen.findByRole("button", { name: i18n.t("oracleRules.deleteNamed", { name: "Schwer" }) }));
    await waitFor(() => expect(oracleRulesApi.remove).toHaveBeenCalledWith(5, 7));
    const toast = useToastStore.getState().toasts.find((x) => x.message === "Orakel-Regel gelöscht.");
    await act(async () => { toast!.action!.run(); });
    await waitFor(() => expect(oracleRulesApi.create).toHaveBeenCalledWith(5, {
      name: "Schwer", condition: { op: "eq", category_id: 1, value_id: 12 }, result_category_id: 2, result_value: "5,00",
    }));
    await waitFor(() => expect(oracleRulesApi.reorder).toHaveBeenCalledWith(5, [17, 8]));
  });

  it("Verschieben: Undo stellt die alte Reihenfolge her", async () => {
    vi.mocked(oracleRulesApi.reorder).mockResolvedValue([RULES[1], RULES[0]] as never);
    render(<OracleRulesPanel projectId={5} />);
    fireEvent.click(await screen.findByRole("button", { name: "„Sonst“ nach oben" }));
    await waitFor(() => expect(oracleRulesApi.reorder).toHaveBeenCalledWith(5, [8, 7]));
    await act(async () => { await useProjectHistory.getState().undo(); });
    expect(oracleRulesApi.reorder).toHaveBeenLastCalledWith(5, [7, 8]);
  });
});
