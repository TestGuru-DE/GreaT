// Entscheidungstabelle: Maskierung (M) und Uebernahme von Wirkungen beim Neuerzeugen.
import { describe, it, expect } from "vitest";
import { applyMasks, carryOverEffects } from "../decisionTableRules";
import type { Constraint, DecisionTableRow } from "../../api/client";

const M = (from: number, to: number): Constraint => ({ id: 1, type: "M", targets: { from, to } });
const E: Constraint = { id: 2, type: "E", targets: [1, 2] };
const row = (causes: Record<string, string>, effects: Record<string, string | null>, id = 1): DecisionTableRow =>
  ({ id, causes, effects });

describe("applyMasks (Constraint M)", () => {
  it("leert die maskierte Wirkung, wenn die maskierende Wirkung X ist", () => {
    const r = applyMasks(row({ 1: "Y" }, { 10: "X", 11: "X" }), [M(10, 11)]);
    expect(r.effects).toEqual({ 10: "X", 11: null });
  });

  it("laesst die Wirkung stehen, wenn die maskierende Wirkung nicht gesetzt ist", () => {
    for (const v of [null, "-"]) {
      const r = applyMasks(row({ 1: "Y" }, { 10: v, 11: "X" }), [M(10, 11)]);
      expect(r.effects[11]).toBe("X");
    }
  });

  it("wirkt im Textmodus bei jedem eingetragenen Text", () => {
    const r = applyMasks(row({ 1: "Y" }, { 10: "Erstattung", 11: "Gutschein" }), [M(10, 11)]);
    expect(r.effects[11]).toBeNull();
  });

  it("wendet verkettete Masken an und ignoriert andere Constraint-Typen", () => {
    const r = applyMasks(row({ 1: "Y" }, { 10: "X", 11: "X", 12: "X" }), [E, M(11, 12), M(10, 11)]);
    expect(r.effects).toEqual({ 10: "X", 11: null, 12: "X" });
  });
});

describe("carryOverEffects", () => {
  it("uebernimmt Wirkungen fuer gleiche Ursachen-Kombinationen", () => {
    const prev = [row({ 1: "Y", 2: "N" }, { 10: "X" }), row({ 1: "N", 2: "N" }, { 10: "-" }, 2)];
    const fresh = [row({ 1: "Y", 2: "N" }, { 10: null }), row({ 1: "Y", 2: "Y" }, { 10: null }, 2)];
    expect(carryOverEffects(prev, fresh).map((r) => r.effects[10])).toEqual(["X", null]);
  });

  it("ordnet zusammengefasste Regeln ('-' = beliebig) zu", () => {
    const prev = [row({ 1: "Y", 2: "-" }, { 10: "X" })];
    const fresh = [row({ 1: "Y", 2: "Y" }, { 10: null }), row({ 1: "Y", 2: "N" }, { 10: null }, 2)];
    expect(carryOverEffects(prev, fresh).map((r) => r.effects[10])).toEqual(["X", "X"]);
  });

  it("aendert ohne bisherige Tabelle nichts", () => {
    const fresh = [row({ 1: "Y" }, { 10: null })];
    expect(carryOverEffects([], fresh)).toBe(fresh);
  });
});
