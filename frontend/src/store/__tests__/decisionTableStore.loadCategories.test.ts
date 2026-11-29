// REQ-5002/REQ-5003: Entscheidungstabelle laedt beim Oeffnen Ursachen, Wirkungen und die
// gespeicherte Tabelle; Aenderungen werden automatisch gespeichert.
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { useDecisionTableStore } from "../decisionTableStore";

vi.mock("../../api/client", () => ({
  decisionTableApi: {
    getState: vi.fn(),
    saveState: vi.fn(),
    generate: vi.fn(),
  },
  constraintsApi: {
    list: vi.fn(() => Promise.resolve([])),
  },
}));

import { constraintsApi, decisionTableApi } from "../../api/client";

const RULES = [{ id: 1, causes: { "1": "Y" }, effects: { "2": "X" } }];

describe("decisionTableStore.loadCategories", () => {
  beforeEach(() => {
    useDecisionTableStore.setState({
      causes: [], effects: [], rules: [], loading: false, error: null, projectId: null, stale: false,
      effectMode: "binary", constraints: [],
    });
    vi.mocked(decisionTableApi.saveState).mockResolvedValue({
      causes: [], effects: [], rules: RULES, effect_mode: "binary", saved: true, stale: false, updated_at: null,
    });
  });
  afterEach(() => {
    vi.clearAllMocks();
    vi.useRealTimers();
  });

  it("setzt Ursachen und Wirkungen ohne gespeicherte Tabelle", async () => {
    vi.mocked(decisionTableApi.getState).mockResolvedValue({
      causes: [{ id: 1, name: "Farbe", values: ["Y", "N"] }],
      effects: [{ id: 2, name: "Ergebnis" }],
      rules: [], effect_mode: "binary", saved: false, stale: false, updated_at: null,
    });

    await useDecisionTableStore.getState().loadCategories(7);

    expect(decisionTableApi.getState).toHaveBeenCalledWith(7);
    const state = useDecisionTableStore.getState();
    expect(state.causes).toEqual([{ id: 1, name: "Farbe", values: ["Y", "N"] }]);
    expect(state.effects).toEqual([{ id: 2, name: "Ergebnis" }]);
    expect(state.rules).toEqual([]);
    expect(state.canGenerate).toBe(false);
  });

  it("laedt eine gespeicherte Tabelle mit Modus und Hinweis auf veraltete Ursachen", async () => {
    vi.mocked(decisionTableApi.getState).mockResolvedValue({
      causes: [{ id: 1, name: "Farbe", values: ["Y", "N"] }],
      effects: [{ id: 2, name: "Ergebnis" }],
      rules: RULES, effect_mode: "text", saved: true, stale: true, updated_at: "2026-11-29T10:00:00",
    });

    await useDecisionTableStore.getState().loadCategories(7);

    const state = useDecisionTableStore.getState();
    expect(state.rules).toEqual(RULES);
    expect(state.effectMode).toBe("text");
    expect(state.stale).toBe(true);
    expect(state.canGenerate).toBe(true);
    expect(state.projectId).toBe(7);
  });

  it("setzt error bei fehlgeschlagenem Laden", async () => {
    vi.mocked(decisionTableApi.getState).mockRejectedValue(new Error("x"));
    await useDecisionTableStore.getState().loadCategories(7);
    expect(useDecisionTableStore.getState().error).toBeTruthy();
  });

  it("speichert nach dem Generieren sofort", async () => {
    vi.mocked(decisionTableApi.generate).mockResolvedValue({
      causes: [], effects: [], rules: RULES, canGenerate: true,
    });
    await useDecisionTableStore.getState().generate(9);
    expect(decisionTableApi.saveState).toHaveBeenCalledWith(9, RULES, "binary");
  });

  it("speichert Zellaenderungen gesammelt kurz danach", async () => {
    vi.useFakeTimers();
    useDecisionTableStore.setState({ projectId: 9, rules: RULES, effectMode: "binary" });
    useDecisionTableStore.getState().updateEffect(1, 2, null);
    useDecisionTableStore.getState().updateCause(1, 1, "N");
    expect(decisionTableApi.saveState).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(500);
    expect(decisionTableApi.saveState).toHaveBeenCalledTimes(1);
    expect(decisionTableApi.saveState).toHaveBeenCalledWith(
      9, [{ id: 1, causes: { "1": "N" }, effects: { "2": null } }], "binary");
  });

  it("uebernimmt beim Neuerzeugen nach Constraint-Aenderung eingetragene Wirkungen", async () => {
    useDecisionTableStore.setState({
      projectId: 9,
      rules: [{ id: 1, causes: { "1": "Y", "2": "N" }, effects: { "5": "X" } }],
    });
    vi.mocked(decisionTableApi.generate).mockResolvedValue({
      causes: [], effects: [], canGenerate: true,
      rules: [{ id: 1, causes: { "1": "Y", "2": "N" }, effects: { "5": null } },
              { id: 2, causes: { "1": "N", "2": "Y" }, effects: { "5": null } }],
    });
    await useDecisionTableStore.getState().generate(9, { keepEffects: true });
    expect(useDecisionTableStore.getState().rules.map((r) => r.effects["5"])).toEqual(["X", null]);
  });

  it("wendet die Maskierung (M) beim Eintragen einer Wirkung an", () => {
    vi.useFakeTimers();
    useDecisionTableStore.setState({
      projectId: 9,
      constraints: [{ id: 1, type: "M", targets: { from: 5, to: 6 } }],
      rules: [{ id: 1, causes: { "1": "Y" }, effects: { "5": null, "6": "X" } }],
    });
    useDecisionTableStore.getState().updateEffect(1, 5, "X");
    expect(useDecisionTableStore.getState().rules[0].effects).toEqual({ "5": "X", "6": null });
  });

  it("laedt die Constraints mit der gespeicherten Tabelle", async () => {
    vi.mocked(constraintsApi.list).mockResolvedValueOnce([{ id: 3, type: "M", targets: { from: 5, to: 6 } }]);
    vi.mocked(decisionTableApi.getState).mockResolvedValue({
      causes: [], effects: [], rules: RULES, effect_mode: "binary", saved: true, stale: false, updated_at: null,
    });
    await useDecisionTableStore.getState().loadCategories(9);
    expect(useDecisionTableStore.getState().constraints).toHaveLength(1);
  });
});
