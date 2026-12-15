// REQ-1214: Testfalltabelle sortieren
import { useState, useMemo } from "react";

type SortDir = "asc" | "desc" | null;

// Natürliche Reihenfolge: Zahlen in Texten nach Wert ("9" vor "10", "TC-2" vor "TC-10")
const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });

function compareValues(a: unknown, b: unknown): number {
  if (typeof a === "number" && typeof b === "number") return a - b;
  return collator.compare(String(a ?? ""), String(b ?? ""));
}

export function useSortableTable<T extends Record<string, unknown>>(rows: T[]) {
  const [sortCol, setSortCol] = useState<string | null>(null);
  const [sortDir, setSortDir] = useState<SortDir>(null);

  const toggleSort = (col: string) => {
    if (sortCol !== col) { setSortCol(col); setSortDir("asc"); return; }
    if (sortDir === "asc") { setSortDir("desc"); return; }
    setSortCol(null); setSortDir(null);
  };

  const sorted = useMemo(() => {
    if (!sortCol || !sortDir) return rows;
    const factor = sortDir === "asc" ? 1 : -1;
    return [...rows].sort((a, b) => factor * compareValues(a[sortCol], b[sortCol]));
  }, [rows, sortCol, sortDir]);

  return { sorted, sortCol, sortDir, toggleSort };
}