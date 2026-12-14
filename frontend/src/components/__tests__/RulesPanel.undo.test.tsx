// Klassische Regeln: Anlegen, Bearbeiten und Löschen sind rückgängig zu machen (projektweite Historie)
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import RulesPanel from "../RulesPanel";
import { rulesApi, categoriesApi, valuesApi } from "../../api/client";
import { useProjectHistory } from "../../store/projectHistoryStore";
import { useToastStore } from "../Toast";

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: "de" } }),
}));
vi.mock("../RuleVisualization", () => ({ default: () => null }));
vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn(), create: vi.fn(), update: vi.fn(), delete: vi.fn() },
  categoriesApi: { list: vi.fn() },
  valuesApi: { list: vi.fn() },
}));

const rule = {
  id: 7, type: "exclude", name: "Alt", if_category_id: 1, if_value: "Bar",
  then_category_id: 2, then_value: "AT", then_values_json: null,
};
const saved = (over: Record<string, unknown> = {}) => ({
  ...rule, conflict_with: [], unreachable_values: [], unsatisfiable: false, check_incomplete: false, ...over,
});

describe("RulesPanel – Rückgängig", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useProjectHistory.setState({ projectId: null });
    useProjectHistory.getState().setProject(1);
    vi.mocked(rulesApi.list).mockResolvedValue([rule] as never);
    vi.mocked(categoriesApi.list).mockResolvedValue([
      { id: 1, name: "Zahlart", order_index: 0 }, { id: 2, name: "Land", order_index: 1 },
    ] as never);
    vi.mocked(valuesApi.list).mockImplementation((c: number) =>
      Promise.resolve((c === 1 ? [{ value: "Karte" }, { value: "Bar" }] : [{ value: "DE" }, { value: "AT" }]) as never));
  });

  it("Löschen: Hinweis mit Rückgängig legt die Regel wieder an", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(rulesApi.delete).mockResolvedValue({} as never);
    vi.mocked(rulesApi.create).mockResolvedValue(saved({ id: 70 }) as never);
    render(<RulesPanel projectId={1} />);
    await screen.findByTestId("rule-7");
    fireEvent.click(screen.getByTitle("rulesPanel.deleteTitle"));
    await waitFor(() => expect(rulesApi.delete).toHaveBeenCalledWith(1, 7));
    const toast = useToastStore.getState().toasts.find((x) => x.message === "rulesPanel.deleted");
    expect(toast?.action?.label).toBe("undoRedo.undo");
    await act(async () => { toast!.action!.run(); });
    await waitFor(() => expect(rulesApi.create).toHaveBeenCalledWith(1, expect.objectContaining({
      type: "exclude", name: "Alt", if_category_id: 1, if_value: "Bar", then_category_id: 2, then_value: "AT",
    })));
    // nach dem Rückgängig lädt die Liste neu
    await waitFor(() => expect(vi.mocked(rulesApi.list).mock.calls.length).toBeGreaterThan(1));
    // Wiederholen löscht die neu angelegte Regel (neue ID)
    await act(async () => { await useProjectHistory.getState().redo(); });
    expect(rulesApi.delete).toHaveBeenLastCalledWith(1, 70);
  });

  it("Bearbeiten: Undo stellt den alten Stand her, Redo den neuen", async () => {
    vi.mocked(rulesApi.update).mockResolvedValue(saved({ name: "Neu", then_value: "DE" }) as never);
    render(<RulesPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("rule-edit-7"));
    fireEvent.click(screen.getByTestId("rule-save"));
    await waitFor(() => expect(rulesApi.update).toHaveBeenCalledTimes(1));
    expect(useProjectHistory.getState().nextUndoLabel()).toBe("updateRule");
    await act(async () => { await useProjectHistory.getState().undo(); });
    expect(rulesApi.update).toHaveBeenLastCalledWith(1, 7, expect.objectContaining({ name: "Alt", then_value: "AT" }));
    await act(async () => { await useProjectHistory.getState().redo(); });
    expect(rulesApi.update).toHaveBeenLastCalledWith(1, 7, expect.objectContaining({ name: "Neu", then_value: "DE" }));
  });

  it("Anlegen: Undo löscht die neue Regel", async () => {
    vi.mocked(rulesApi.list).mockResolvedValue([] as never);
    vi.mocked(rulesApi.create).mockResolvedValue(saved({ id: 8 }) as never);
    render(<RulesPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("rule-save"));
    await waitFor(() => expect(rulesApi.create).toHaveBeenCalledTimes(1));
    await act(async () => { await useProjectHistory.getState().undo(); });
    expect(rulesApi.delete).toHaveBeenCalledWith(1, 8);
  });
});
