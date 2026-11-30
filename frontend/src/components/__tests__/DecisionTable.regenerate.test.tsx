// "Regeln generieren": Sind schon Wirkungen eingetragen, wird nachgefragt (uebernehmen, verwerfen, abbrechen).
// Regression: Eingetragene Wirkungen gingen ohne Rueckfrage verloren.
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import DecisionTable from "../DecisionTable";
import { useDecisionTableStore } from "../../store/decisionTableStore";

vi.mock("../../store/decisionTableStore", () => ({ useDecisionTableStore: vi.fn() }));
vi.mock("../ConstraintDialog", () => ({ default: () => null }));

const generate = vi.fn();

function mockStore(effectValue: string | null) {
  const state = {
    causes: [{ id: 1, name: "Ursache 1", values: ["Y", "N"] }],
    effects: [{ id: 10, name: "Wirkung 1" }],
    rules: [{ id: 1, causes: { 1: "Y" }, effects: { 10: effectValue } }],
    loading: false, error: null, updateCause: vi.fn(), updateEffect: vi.fn(), generate,
    checksum: null, contradictions: [], gaps: [], collapsedCount: 0, runCollapse: vi.fn(), runValidate: vi.fn(),
    effectPriorities: {}, setEffectPriority: vi.fn(), effectMode: "binary", setEffectMode: vi.fn(),
    enableOverride: false, setEnableOverride: vi.fn(),
  };
  vi.mocked(useDecisionTableStore).mockImplementation(((selector: (s: typeof state) => unknown) =>
    (typeof selector === "function" ? selector(state) : state)) as never);
}

beforeEach(() => { generate.mockReset(); });

const clickGenerate = () => fireEvent.click(screen.getByRole("button", { name: "Regeln generieren" }));

describe("Regeln generieren mit eingetragenen Wirkungen", () => {
  it("generiert ohne Rueckfrage, solange keine Wirkung eingetragen ist", () => {
    mockStore(null);
    render(<DecisionTable projectId={4} />);
    clickGenerate();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(generate).toHaveBeenCalledWith(4);
  });

  it("uebernimmt die Wirkungen auf Wunsch", () => {
    mockStore("X");
    render(<DecisionTable projectId={4} />);
    clickGenerate();
    expect(generate).not.toHaveBeenCalled();
    expect(screen.getByRole("dialog", { name: "Regeln neu generieren" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Wirkungen übernehmen" }));
    expect(generate).toHaveBeenCalledWith(4, { keepEffects: true });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("verwirft die Wirkungen nur ausdruecklich, Abbrechen aendert nichts", () => {
    mockStore("X");
    render(<DecisionTable projectId={4} />);
    clickGenerate();
    fireEvent.click(screen.getByRole("button", { name: "Abbrechen" }));
    expect(generate).not.toHaveBeenCalled();
    clickGenerate();
    fireEvent.click(screen.getByRole("button", { name: "Alle Wirkungen verwerfen" }));
    expect(generate).toHaveBeenCalledWith(4);
  });
});
