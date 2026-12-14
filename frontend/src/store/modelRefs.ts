// Stabile Verweise auf Elemente des Testmodells für Rückgängig/Wiederholen.
// Wiederhergestellte Kategorien, Werte und Regeln bekommen neue Server-IDs; Befehle merken sich
// deshalb einen "Ref", dessen ID beim Wiederherstellen nachgeführt wird.
import { rulesApi } from "../api/client";
import type { Rule } from "../api/client";

export interface Ref { id: number }

export const catRefs = new Map<number, Ref>();
export const valRefs = new Map<number, Ref>();
export const ruleRefs = new Map<number, Ref>();

export function refFor(map: Map<number, Ref>, id: number): Ref {
  let ref = map.get(id);
  if (!ref) {
    ref = { id };
    map.set(id, ref);
  }
  return ref;
}

export function moveRef(map: Map<number, Ref>, ref: Ref, newId: number) {
  map.delete(ref.id);
  ref.id = newId;
  map.set(newId, ref);
}

export function clearRefs() {
  catRefs.clear();
  valRefs.clear();
  ruleRefs.clear();
}

/** Regel mit Verweisen statt IDs, um sie nach dem Wiederherstellen neu anzulegen */
export interface RuleSnapshot {
  ref: Ref;
  type: string;
  name: string;
  ifCat: Ref;
  ifValue: string;
  thenCat: Ref;
  thenValue: string;
  thenValues: string[] | undefined;
}

export function snapshotRule(rule: Rule): RuleSnapshot {
  return {
    ref: refFor(ruleRefs, rule.id),
    type: rule.type,
    name: rule.name ?? "",
    ifCat: refFor(catRefs, rule.if_category_id),
    ifValue: rule.if_value,
    thenCat: refFor(catRefs, rule.then_category_id),
    thenValue: rule.then_value ?? "",
    thenValues: rule.then_values_json ? (JSON.parse(rule.then_values_json) as string[]) : undefined,
  };
}

export function ruleInput(s: RuleSnapshot) {
  return {
    type: s.type,
    name: s.name,
    if_category_id: s.ifCat.id,
    if_value: s.ifValue,
    then_category_id: s.thenCat.id,
    then_value: s.type !== "combine" ? s.thenValue : undefined,
    then_values: s.type === "combine" ? s.thenValues : undefined,
  };
}

/** Regeln, die beim Löschen von Werten oder Kategorien mit entfernt werden (vorher sichern) */
export async function rulesTouching(
  projectId: number,
  test: (catId: number, value: string) => boolean,
): Promise<RuleSnapshot[]> {
  try {
    const rules = await rulesApi.list(projectId);
    return rules
      .filter((r) => test(r.if_category_id, r.if_value) || test(r.then_category_id, r.then_value ?? ""))
      .map(snapshotRule);
  } catch {
    return [];
  }
}

/** Gesicherte Regeln neu anlegen; einzelne Fehler (z. B. schon vorhanden) werden übersprungen */
export async function restoreRules(projectId: number, snaps: RuleSnapshot[]) {
  for (const s of snaps) {
    try {
      const created = await rulesApi.create(projectId, ruleInput(s));
      moveRef(ruleRefs, s.ref, created.id);
    } catch {
      // Regel nicht wiederherstellbar (z. B. Duplikat): überspringen
    }
  }
}
