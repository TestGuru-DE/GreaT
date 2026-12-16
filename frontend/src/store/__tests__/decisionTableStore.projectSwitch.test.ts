// Entscheidungstabelle: verzögertes Speichern darf beim Projektwechsel nichts vermischen,
// fehlgeschlagene Optimierungsaufrufe werden gemeldet statt still verworfen.
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { useDecisionTableStore } from "../decisionTableStore";
import { useToastStore } from "../../components/Toast";
import { decisionTableApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  constraintsApi: { list: vi.fn().mockResolvedValue([]) },
  decisionTableApi: { getState: vi.fn(), saveState: vi.fn(), collapse: vi.fn(), validate: vi.fn() },
}));

const row = (id: number, effect: string | null) => ({ id, causes: { 1: "J" }, effects: { 2: effect } });

function stateFor(projectId: number) {
  return {
    saved: true, causes: [], effects: [], rules: [row(projectId * 10, null)], effect_mode: "binary", stale: false,
  };
}

describe("decisionTableStore Projektwechsel", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    vi.useFakeTimers();
    useToastStore.setState({ toasts: [] });
    vi.mocked(decisionTableApi.getState).mockImplementation(async (pid: number) => stateFor(pid) as never);
    vi.mocked(decisionTableApi.saveState).mockResolvedValue({ stale: false } as never);
    await useDecisionTableStore.getState().loadCategories(1);
  });
  afterEach(() => { vi.useRealTimers(); });

  it("speichert eine offene Änderung unter dem alten Projekt, nie unter dem neuen", async () => {
    useDecisionTableStore.getState().updateEffect(10, 2, "X");
    await useDecisionTableStore.getState().loadCategories(2);
    await vi.advanceTimersByTimeAsync(500);
    const calls = vi.mocked(decisionTableApi.saveState).mock.calls;
    // Regeln aus Projekt 2 dürfen nicht gespeichert werden, Regeln aus Projekt 1 nie unter Projekt 2
    expect(calls.some(([pid]) => pid === 2)).toBe(false);
    expect(calls).toEqual([[1, [row(10, "X")], "binary"]]);
  });

  it("verwirft den Timer bei reset", async () => {
    useDecisionTableStore.getState().updateEffect(10, 2, "X");
    useDecisionTableStore.getState().reset();
    await vi.advanceTimersByTimeAsync(500);
    expect(decisionTableApi.saveState).not.toHaveBeenCalled();
  });

  it("speichert nichts, wenn das Projekt beim Ablauf ein anderes ist", async () => {
    useDecisionTableStore.getState().updateEffect(10, 2, "X");
    useDecisionTableStore.setState({ projectId: 2, rules: [row(20, null)] });
    await vi.advanceTimersByTimeAsync(500);
    expect(decisionTableApi.saveState).not.toHaveBeenCalled();
  });

  it("meldet einen Fehler beim Zusammenfassen", async () => {
    vi.mocked(decisionTableApi.collapse).mockRejectedValue(new Error("weg"));
    await expect(useDecisionTableStore.getState().runCollapse(1)).resolves.toBeUndefined();
    expect(useToastStore.getState().toasts.map((t) => t.type)).toContain("error");
    expect(useDecisionTableStore.getState().loading).toBe(false);
  });

  it("meldet einen Fehler beim Prüfen", async () => {
    vi.mocked(decisionTableApi.validate).mockRejectedValue(new Error("weg"));
    await expect(useDecisionTableStore.getState().runValidate(1)).resolves.toBeUndefined();
    expect(useToastStore.getState().toasts.map((t) => t.type)).toContain("error");
    expect(useDecisionTableStore.getState().loading).toBe(false);
  });
});
