// Entscheidungstabelle: gespeicherte Stände rückgängig machen
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { useDecisionTableStore } from "../decisionTableStore";
import { useProjectHistory } from "../projectHistoryStore";
import { decisionTableApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  constraintsApi: { list: vi.fn().mockResolvedValue([]) },
  decisionTableApi: { getState: vi.fn(), saveState: vi.fn() },
}));

const row = (effect: string | null) => ({ id: 1, causes: { 1: "J" }, effects: { 2: effect } });

describe("decisionTableStore Rückgängig", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    vi.useFakeTimers();
    useProjectHistory.setState({ projectId: null });
    useProjectHistory.getState().setProject(3);
    vi.mocked(decisionTableApi.getState).mockResolvedValue({
      saved: true, causes: [], effects: [], rules: [row(null)], effect_mode: "binary", stale: false,
    } as never);
    vi.mocked(decisionTableApi.saveState).mockResolvedValue({ stale: false } as never);
    await useDecisionTableStore.getState().loadCategories(3);
  });
  afterEach(() => { vi.useRealTimers(); });

  it("fasst schnelle Zelländerungen zu einem Schritt zusammen und stellt den alten Stand her", async () => {
    useDecisionTableStore.getState().updateEffect(1, 2, "X");
    useDecisionTableStore.getState().updateEffect(1, 2, "Y");
    await vi.advanceTimersByTimeAsync(500);
    expect(decisionTableApi.saveState).toHaveBeenCalledTimes(1);
    expect(useProjectHistory.getState().nextUndoLabel()).toBe("editDecisionTable");
    await useProjectHistory.getState().undo();
    expect(decisionTableApi.saveState).toHaveBeenLastCalledWith(3, [row(null)], "binary");
    await useProjectHistory.getState().redo();
    expect(decisionTableApi.saveState).toHaveBeenLastCalledWith(3, [row("Y")], "binary");
  });

  it("legt keinen Schritt an, wenn sich nichts geändert hat", async () => {
    useDecisionTableStore.getState().updateEffect(1, 2, null);
    await vi.advanceTimersByTimeAsync(500);
    expect(useProjectHistory.getState().canUndo).toBe(false);
  });
});
