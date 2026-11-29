import { describe, it, expect } from "vitest";
import { determiningCauses, hasEffects } from "../causeEffect";
import type { DecisionTableRow } from "../../api/client";

const r = (id: number, causes: Record<string, string>, effects: Record<string, string | null>): DecisionTableRow =>
  ({ id, causes, effects });

// Wirkung 10 = A UND B, Wirkung 11 = nur C, Wirkung 12 nie gesetzt
const FULL = [
  r(1, { A: "Y", B: "Y", C: "Y" }, { 10: "X", 11: "X", 12: null }),
  r(2, { A: "Y", B: "Y", C: "N" }, { 10: "X", 11: null, 12: null }),
  r(3, { A: "Y", B: "N", C: "Y" }, { 10: null, 11: "X", 12: null }),
  r(4, { A: "Y", B: "N", C: "N" }, { 10: null, 11: null, 12: null }),
  r(5, { A: "N", B: "Y", C: "Y" }, { 10: null, 11: "X", 12: null }),
  r(6, { A: "N", B: "Y", C: "N" }, { 10: "-", 11: null, 12: null }),
  r(7, { A: "N", B: "N", C: "Y" }, { 10: null, 11: "X", 12: null }),
  r(8, { A: "N", B: "N", C: "N" }, { 10: null, 11: "-", 12: null }),
];

describe("determiningCauses", () => {
  it("findet die Ursachen, von denen eine Wirkung abhaengt", () => {
    expect(determiningCauses(FULL, ["A", "B", "C"], "10")).toEqual(["A", "B"]);
    expect(determiningCauses(FULL, ["A", "B", "C"], "11")).toEqual(["C"]);
  });

  it("liefert nichts fuer eine Wirkung, die nie eintritt", () => {
    expect(determiningCauses(FULL, ["A", "B", "C"], "12")).toEqual([]);
  });

  it("beruecksichtigt zusammengefasste Regeln ('-' = beliebig)", () => {
    const collapsed = [
      r(1, { A: "Y", B: "-" }, { 10: "X" }),
      r(2, { A: "N", B: "-" }, { 10: null }),
    ];
    expect(determiningCauses(collapsed, ["A", "B"], "10")).toEqual(["A"]);
  });

  it("arbeitet mit Textwirkungen", () => {
    const text = [
      r(1, { A: "Y", B: "Y" }, { 10: "voll" }),
      r(2, { A: "Y", B: "N" }, { 10: "voll" }),
      r(3, { A: "N", B: "Y" }, { 10: "keine" }),
      r(4, { A: "N", B: "N" }, { 10: "anteilig" }),
    ];
    expect(determiningCauses(text, ["A", "B"], "10")).toEqual(["A", "B"]);
  });
});

describe("hasEffects", () => {
  it("erkennt eine noch leere Tabelle", () => {
    expect(hasEffects([r(1, { A: "Y" }, { 10: null, 11: "-" })])).toBe(false);
    expect(hasEffects(FULL)).toBe(true);
  });
});
