// Verweise in Bedingungen: Umstellen auf neue IDs nach dem Wiederherstellen
import { describe, it, expect, vi, beforeEach } from "vitest";
import {
  toRefAst, fromRefAst, astReferences, catRefs, valRefs, moveRef, clearRefs, refFor,
  dependentsTouching, restoreDependents, oracleRefs,
} from "../modelRefs";
import { logicalConstraintsApi, oracleRulesApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn(), create: vi.fn() },
  logicalConstraintsApi: { list: vi.fn(), update: vi.fn(), create: vi.fn() },
  oracleRulesApi: { list: vi.fn(), update: vi.fn(), create: vi.fn(), reorder: vi.fn() },
}));

const expr = { op: "and", args: [
  { op: "eq", category_id: 1, value_id: 11 },
  { op: "in", category_id: 2, value_id: 21, value_ids: [21, 22] },
] };

describe("modelRefs", () => {
  beforeEach(() => { vi.clearAllMocks(); clearRefs(); });

  it("stellt Kategorie- und Wert-IDs einer Bedingung auf neue IDs um", () => {
    const refAst = toRefAst(expr);
    moveRef(valRefs, refFor(valRefs, 22), 99);
    moveRef(catRefs, refFor(catRefs, 2), 7);
    expect(fromRefAst(refAst)).toEqual({ op: "and", args: [
      { op: "eq", category_id: 1, value_id: 11 },
      { op: "in", category_id: 7, value_id: 21, value_ids: [21, 99] },
    ] });
  });

  it("erkennt Verweise auf Kategorien und Werte", () => {
    expect(astReferences(expr, new Set(), new Set([22]))).toBe(true);
    expect(astReferences(expr, new Set([2]), new Set())).toBe(true);
    expect(astReferences(expr, new Set([3]), new Set([12]))).toBe(false);
    expect(astReferences(null, new Set([1]), new Set())).toBe(false);
  });

  it("sichert betroffene Constraints und Orakel-Regeln und stellt sie nach dem Wiederherstellen um", async () => {
    vi.mocked(logicalConstraintsApi.list).mockResolvedValue([
      { id: 3, name: "C", kind: "forbid", expression: { op: "eq", category_id: 1, value_id: 11 }, is_valid: true },
      { id: 4, name: "D", kind: "forbid", expression: { op: "eq", category_id: 1, value_id: 12 }, is_valid: true },
    ] as never);
    vi.mocked(oracleRulesApi.list).mockResolvedValueOnce([
      { id: 8, name: "O", condition: { op: "eq", category_id: 1, value_id: 11 }, result_category_id: 5, result_value: "x", is_valid: true },
      { id: 9, name: "P", condition: null, result_category_id: 5, result_value: "y", is_valid: true },
    ] as never);
    const deps = await dependentsTouching(1, [], [11]);
    expect(deps.constraints.map((c) => c.ref.id)).toEqual([3]);
    expect(deps.oracle.map((o) => o.ref.id)).toEqual([8]);

    moveRef(valRefs, refFor(valRefs, 11), 50);  // Wert neu angelegt
    vi.mocked(oracleRulesApi.list).mockResolvedValueOnce([{ id: 8 }, { id: 9 }] as never);
    await restoreDependents(1, deps);
    expect(logicalConstraintsApi.update).toHaveBeenCalledWith(1, 3, {
      name: "C", kind: "forbid", expression: { op: "eq", category_id: 1, value_id: 50 },
    });
    expect(oracleRulesApi.update).toHaveBeenCalledWith(1, 8, {
      name: "O", condition: { op: "eq", category_id: 1, value_id: 50 }, result_category_id: 5, result_value: "x",
    });
    expect(oracleRulesApi.reorder).toHaveBeenCalledWith(1, [8, 9]);
  });

  it("legt mit der Ergebniskategorie entfallene Orakel-Regeln neu an", async () => {
    vi.mocked(logicalConstraintsApi.list).mockResolvedValue([] as never);
    vi.mocked(oracleRulesApi.list).mockResolvedValueOnce([
      { id: 8, name: "O", condition: null, result_category_id: 5, result_value: "x", is_valid: true },
    ] as never);
    const deps = await dependentsTouching(1, [5], []);
    moveRef(catRefs, refFor(catRefs, 5), 6);
    vi.mocked(oracleRulesApi.update).mockRejectedValue(new Error("404"));
    vi.mocked(oracleRulesApi.create).mockResolvedValue({ id: 20 } as never);
    vi.mocked(oracleRulesApi.list).mockResolvedValueOnce([{ id: 20 }] as never);
    await restoreDependents(1, deps);
    expect(oracleRulesApi.create).toHaveBeenCalledWith(1, { name: "O", condition: null, result_category_id: 6, result_value: "x" });
    expect(refFor(oracleRefs, 20)).toBe(deps.oracle[0].ref);
  });
});
