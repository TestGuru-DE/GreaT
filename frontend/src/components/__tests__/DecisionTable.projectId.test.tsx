// Ohne Projekt lädt die Entscheidungstabelle nichts (kein Rückgriff auf Projekt 1).
import "../../i18n";
import { describe, it, expect, vi } from "vitest";
import { render } from "@testing-library/react";
import DecisionTable from "../DecisionTable";
import { useDecisionTableStore } from "../../store/decisionTableStore";

const loadCategories = vi.fn().mockResolvedValue(undefined);

vi.mock("../../store/decisionTableStore", () => {
  const state = {
    causes: [], effects: [], rules: [], loading: false, error: null, checksum: null, contradictions: [], gaps: [],
    collapsedCount: 0, effectPriorities: {}, effectMode: "binary", enableOverride: false, stale: false, saving: false,
    saveError: null,
  };
  const hook = (selector?: (s: typeof state) => unknown) => (selector ? selector(state) : state);
  hook.getState = () => ({ ...state, loadCategories: (id: number) => loadCategories(id) });
  return { useDecisionTableStore: hook };
});

describe("DecisionTable ohne Projekt", () => {
  it("lädt kein Projekt, wenn keines übergeben ist", () => {
    render(<DecisionTable />);
    expect(loadCategories).not.toHaveBeenCalled();
  });

  it("lädt das übergebene Projekt", () => {
    render(<DecisionTable projectId={7} />);
    expect(loadCategories).toHaveBeenCalledWith(7);
    expect(useDecisionTableStore).toBeDefined();
  });
});
