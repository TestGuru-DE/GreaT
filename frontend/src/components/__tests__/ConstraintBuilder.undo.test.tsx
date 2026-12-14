// Logische Constraints: Löschen über den Hinweis rückgängig machen
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import ConstraintBuilder from "../ConstraintBuilder";
import { categoriesApi, valuesApi, logicalConstraintsApi } from "../../api/client";
import { useProjectHistory } from "../../store/projectHistoryStore";
import { useToastStore } from "../Toast";
import i18n from "../../i18n";

vi.mock("../../api/client", () => ({
  categoriesApi: { list: vi.fn() },
  valuesApi: { list: vi.fn() },
  logicalConstraintsApi: { list: vi.fn(), create: vi.fn(), update: vi.fn(), delete: vi.fn(), validate: vi.fn() },
}));

const C = { id: 3, project_id: 6, name: "Kein Express", kind: "forbid",
  expression: { op: "eq", category_id: 1, value_id: 11 }, is_valid: true, created_at: "", updated_at: "" };

describe("ConstraintBuilder – Rückgängig", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    await i18n.changeLanguage("de");
    useProjectHistory.setState({ projectId: null });
    useProjectHistory.getState().setProject(6);
    vi.mocked(categoriesApi.list).mockResolvedValue([{ id: 1, project_id: 6, name: "Versand", order_index: 0 }] as never);
    vi.mocked(valuesApi.list).mockResolvedValue([{ id: 11, value: "Express", category_id: 1 }] as never);
    vi.mocked(logicalConstraintsApi.list).mockResolvedValue([C] as never);
  });

  it("legt ein gelöschtes Constraint wieder an und Wiederholen löscht die neue ID", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(logicalConstraintsApi.delete).mockResolvedValue({} as never);
    vi.mocked(logicalConstraintsApi.create).mockResolvedValue({ ...C, id: 30 } as never);
    render(<ConstraintBuilder projectId={6} />);
    fireEvent.click(await screen.findByTitle(i18n.t("constraintBuilder.deleteTitle")));
    await waitFor(() => expect(logicalConstraintsApi.delete).toHaveBeenCalledWith(6, 3));
    const toast = useToastStore.getState().toasts.find((x) => x.message === "Constraint gelöscht.");
    await act(async () => { toast!.action!.run(); });
    await waitFor(() => expect(logicalConstraintsApi.create).toHaveBeenCalledWith(6, {
      name: "Kein Express", kind: "forbid", expression: { op: "eq", category_id: 1, value_id: 11 },
    }));
    await act(async () => { await useProjectHistory.getState().redo(); });
    expect(logicalConstraintsApi.delete).toHaveBeenLastCalledWith(6, 30);
  });
});
