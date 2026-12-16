// Typen des Grenzwertanalyse-Dialogs. Berechnet wird ausschliesslich im Backend
// (combinatorics/boundary_value.py); die Vorschau kommt ueber POST /categories/{cid}/bva/preview.

/** Lage eines Werts zu seinem Bereich (nur Zahlen, fuer den Zahlenstrahl). */
export type BVAPointType = "boundary" | "inside" | "outside";

export interface BVAPoint {
  value: string;
  type?: BVAPointType;
  label: string;
}

/** Vorschaupunkt mit Herkunftsbereich und Fehlerwert-Kennzeichen. */
export interface MultiRangeBVAPoint extends BVAPoint {
  sourceRange?: string;
  isError?: boolean;
}

// REQ-3064: ein Bereich (Äquivalenzklasse) im Dialog, Grenzen als eingegebener Text
export interface BVARangeEntry {
  id: string;
  minVal: string;
  maxVal: string;
  allowed: boolean;
}

export interface BVAConfig {
  min: string;
  max: string;
  pointsPerBoundary: 2 | 3 | 4;
  markAsErrorCase?: boolean;
  ranges?: BVARangeEntry[];
}
