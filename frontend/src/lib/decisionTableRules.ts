// Entscheidungstabelle: Maskierung (Constraint M) und Uebernahme eingetragener Wirkungen
// beim Neuerzeugen der Tabelle (z. B. nachdem Constraints geaendert wurden).
import type { Constraint, DecisionTableRow } from "../api/client";

type MaskTargets = { from: number; to: number };

/** Wirkung gilt als "gesetzt": binaer X, im Textmodus jeder Text ausser leer und "-". */
function isActive(value: string | null | undefined): boolean {
  return !!value && value !== "-";
}

function masks(constraints: Constraint[]): MaskTargets[] {
  return constraints
    .filter((c) => c.type === "M" && c.targets && !Array.isArray(c.targets))
    .map((c) => c.targets as MaskTargets);
}

/** M: Ist Wirkung "from" gesetzt (und selbst nicht maskiert), wird Wirkung "to" geleert.
 *  Die maskierten Wirkungen werden aus dem Ausgangszustand bis zum Fixpunkt bestimmt, damit
 *  verkettete Masken nicht von der Reihenfolge der Constraints abhaengen. */
export function applyMasks(rule: DecisionTableRow, constraints: Constraint[]): DecisionTableRow {
  const m = masks(constraints);
  if (m.length === 0) return rule;
  let masked = new Set<number>();
  for (let i = 0; i <= m.length; i++) {
    const next = new Set(m.filter(({ from }) => isActive(rule.effects[from]) && !masked.has(from)).map(({ to }) => to));
    if (next.size === masked.size && [...next].every((x) => masked.has(x))) break;
    masked = next;
  }
  if (masked.size === 0) return rule;
  const effects = { ...rule.effects };
  for (const id of masked) effects[id] = null;
  return { ...rule, effects };
}

/** Prueft, ob eine (ggf. zusammengefasste) alte Regel die Ursachen-Kombination abdeckt ("-" = beliebig). */
function covers(oldCauses: Record<string, string>, newCauses: Record<string, string>): boolean {
  return Object.entries(newCauses).every(([id, v]) => {
    const old = oldCauses[id];
    return old === undefined || old === "-" || old === v;
  });
}

/** Uebernimmt eingetragene Wirkungen aus der bisherigen Tabelle in die neu erzeugte. */
export function carryOverEffects(previous: DecisionTableRow[], fresh: DecisionTableRow[]): DecisionTableRow[] {
  if (previous.length === 0) return fresh;
  return fresh.map((rule) => {
    const old = previous.find((p) => covers(p.causes, rule.causes));
    if (!old) return rule;
    const effects = { ...rule.effects };
    for (const id of Object.keys(effects)) {
      if (old.effects[id] != null) effects[id] = old.effects[id];
    }
    return { ...rule, effects };
  });
}
