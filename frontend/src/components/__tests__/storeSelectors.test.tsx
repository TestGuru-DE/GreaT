// Große Komponenten abonnieren nur die Store-Teile, die sie anzeigen: Ein neuer Hinweis (Toast)
// rendert sie nicht neu.
import "../../i18n";
import { describe, it, expect, vi } from "vitest";
import { Profiler } from "react";
import { render, act } from "@testing-library/react";
import TestCasePanel from "../TestCasePanel";
import CategoryTree from "../CategoryTree";
import DecisionTable from "../DecisionTable";
import { useToastStore } from "../Toast";

vi.mock("../../api/client", () => {
  const empty = () => Promise.resolve([]);
  return {
    rulesApi: { list: vi.fn(empty) },
    logicalConstraintsApi: { list: vi.fn(empty) },
    seedApi: { list: vi.fn(empty) },
    generateApi: { listGenerations: vi.fn(empty), getTestcases: vi.fn() },
    oracleRulesApi: { list: vi.fn(empty) },
    categoriesApi: { list: vi.fn(empty) },
    valuesApi: { list: vi.fn(empty) },
    datanodesApi: { getTree: vi.fn(empty) },
    constraintsApi: { list: vi.fn(empty) },
    decisionTableApi: { getState: vi.fn(() => Promise.resolve({ saved: false, causes: [], effects: [] })) },
  };
});

async function rendersOnToast(ui: React.ReactElement) {
  const onRender = vi.fn();
  render(<Profiler id="p" onRender={onRender}>{ui}</Profiler>);
  await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
  onRender.mockClear();
  act(() => { useToastStore.getState().add("Hinweis", "info"); });
  return onRender.mock.calls.length;
}

describe("Store-Abos mit Selektor", () => {
  it("TestCasePanel rendert bei einem Hinweis nicht neu", async () => {
    expect(await rendersOnToast(<TestCasePanel projectId={1} />)).toBe(0);
  });

  it("CategoryTree rendert bei einem Hinweis nicht neu", async () => {
    expect(await rendersOnToast(<CategoryTree projectId={1} />)).toBe(0);
  });

  it("DecisionTable rendert bei einem Hinweis nicht neu", async () => {
    expect(await rendersOnToast(<DecisionTable projectId={1} />)).toBe(0);
  });
});
