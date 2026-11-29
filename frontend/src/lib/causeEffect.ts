// Ursache-Wirkungs-Graph: welche Ursachen bestimmen welche Wirkung (abgeleitet aus der Tabelle).
import type { DecisionTableRow } from "../api/client";

/** Leer, "-" und null bedeuten "Wirkung tritt nicht ein / nicht eingetragen". */
function effectValue(v: string | null | undefined): string {
  return !v || v === "-" ? "" : v;
}

/** Zwei Regeln stimmen auf den Ursachen ueberein ("-" in zusammengefassten Regeln = beliebig). */
function agree(a: DecisionTableRow, b: DecisionTableRow, causeIds: string[]): boolean {
  return causeIds.every((c) => {
    const x = a.causes[c];
    const y = b.causes[c];
    return x === y || x === "-" || y === "-";
  });
}

/** Legt die Ursachenmenge den Wert der Wirkung in allen Regeln eindeutig fest? */
function determines(rules: DecisionTableRow[], causeIds: string[], effectId: string): boolean {
  for (let i = 0; i < rules.length; i++) {
    for (let j = i + 1; j < rules.length; j++) {
      if (agree(rules[i], rules[j], causeIds)
        && effectValue(rules[i].effects[effectId]) !== effectValue(rules[j].effects[effectId])) {
        return false;
      }
    }
  }
  return true;
}

/**
 * Kleinste Menge von Ursachen (in Tabellenreihenfolge), die den Wert der Wirkung festlegt.
 * Leer, wenn die Wirkung in allen Regeln gleich ist (z. B. noch nicht ausgefuellt).
 * Ursachen werden der Reihe nach weggelassen, solange der Rest die Wirkung noch festlegt.
 */
export function determiningCauses(rules: DecisionTableRow[], causeIds: string[], effectId: string): string[] {
  const values = new Set(rules.map((r) => effectValue(r.effects[effectId])));
  if (values.size <= 1) return [];
  let kept = [...causeIds];
  for (const c of causeIds) {
    const without = kept.filter((k) => k !== c);
    if (determines(rules, without, effectId)) kept = without;
  }
  return kept;
}

/** Hat die Tabelle ueberhaupt eingetragene Wirkungen? */
export function hasEffects(rules: DecisionTableRow[]): boolean {
  return rules.some((r) => Object.values(r.effects).some((v) => effectValue(v) !== ""));
}
