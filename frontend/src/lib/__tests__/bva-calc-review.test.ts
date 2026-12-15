// Code-Review 2.4.1: halboffene Bereiche und Festkommaschreibweise in der BVA-Vorschau
import { describe, it, expect } from "vitest";
import { calculateBVAPoints, calculateMultiRangeBVAPoints, type BVARangeEntry } from "../bva-calc";

function preview(ranges: BVARangeEntry[], points: 2 | 3 | 4) {
  return calculateMultiRangeBVAPoints(ranges, points).map((p) => ({
    value: p.value,
    type: p.type,
    isError: p.isError,
  }));
}

describe("halboffene Bereiche", () => {
  const onlyMax: BVARangeEntry[] = [{ id: "r1", minVal: "", maxVal: "100", allowed: true }];
  const onlyMin: BVARangeEntry[] = [{ id: "r1", minVal: "10", maxVal: "", allowed: true }];

  it("nur Max, 2 Punkte: Grenze und ungültiger Außenwert", () => {
    expect(preview(onlyMax, 2)).toEqual([
      { value: "100", type: "boundary", isError: false },
      { value: "101", type: "outside", isError: true },
    ]);
  });

  it("nur Max, 4 Punkte: innere Punkte sind nie 'outside'", () => {
    expect(preview(onlyMax, 4)).toEqual([
      { value: "99", type: "inside", isError: false },
      { value: "100", type: "boundary", isError: false },
      { value: "101", type: "outside", isError: true },
      { value: "102", type: "outside", isError: true },
    ]);
  });

  it("nur Min, 3 Punkte: Außenwert min-1", () => {
    expect(preview(onlyMin, 3)).toEqual([
      { value: "9", type: "outside", isError: true },
      { value: "10", type: "boundary", isError: false },
      { value: "11", type: "inside", isError: false },
    ]);
  });

  it("nur Min, 4 Punkte", () => {
    expect(preview(onlyMin, 4)).toEqual([
      { value: "8", type: "outside", isError: true },
      { value: "9", type: "outside", isError: true },
      { value: "10", type: "boundary", isError: false },
      { value: "11", type: "inside", isError: false },
    ]);
  });
});

describe("Festkommaschreibweise", () => {
  it("sieben Nachkommastellen ohne Exponentialschreibweise", () => {
    const ranges: BVARangeEntry[] = [{ id: "r1", minVal: "0", maxVal: "0.0000001", allowed: true }];
    expect(calculateMultiRangeBVAPoints(ranges, 2).map((p) => p.value)).toEqual([
      "-0.0000001", "0", "0.0000001", "0.0000002",
    ]);
  });

  it("Einzelbereich ohne Exponentialschreibweise", () => {
    const values = calculateBVAPoints({ min: "0", max: "0.00000001", pointsPerBoundary: 2 }).map(
      (p) => p.value,
    );
    expect(values).toEqual(["-0.00000001", "0", "0.00000001", "0.00000002"]);
  });
});
