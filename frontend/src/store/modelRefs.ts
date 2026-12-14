// Stabile Verweise auf Elemente des Testmodells für Rückgängig/Wiederholen.
// Wiederhergestellte Kategorien, Werte und Regeln bekommen neue Server-IDs; Befehle merken sich
// deshalb einen "Ref", dessen ID beim Wiederherstellen nachgeführt wird.
import { rulesApi, logicalConstraintsApi, oracleRulesApi } from "../api/client";
import type { Rule, OracleRule } from "../api/client";
import type { ConstraintKind, ConstraintNode, LogicalConstraint } from "../types";

export interface Ref { id: number }

export const catRefs = new Map<number, Ref>();
export const valRefs = new Map<number, Ref>();
export const ruleRefs = new Map<number, Ref>();
export const constraintRefs = new Map<number, Ref>();
export const oracleRefs = new Map<number, Ref>();
export const seedRefs = new Map<number, Ref>();
export const generationRefs = new Map<number, Ref>();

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
  constraintRefs.clear();
  oracleRefs.clear();
  seedRefs.clear();
  generationRefs.clear();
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

// ---------------------------------------------------------------------------
// Bedingungen (Constraints, Orakel-Regeln) verweisen per ID auf Kategorien und Werte.
// Für Rückgängig werden diese IDs durch Refs ersetzt und beim Zurückschreiben aufgelöst.
// ---------------------------------------------------------------------------

/** Bedingung, in der category_id / value_id / value_ids durch Refs ersetzt sind */
export type RefAst = unknown;

export function toRefAst(node: unknown): RefAst {
  if (Array.isArray(node)) return node.map(toRefAst);
  if (!node || typeof node !== "object") return node;
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(node as Record<string, unknown>)) {
    if (k === "category_id" && typeof v === "number") out[k] = refFor(catRefs, v);
    else if (k === "value_id" && typeof v === "number") out[k] = refFor(valRefs, v);
    else if (k === "value_ids" && Array.isArray(v)) out[k] = v.map((id) => (typeof id === "number" ? refFor(valRefs, id) : id));
    else out[k] = toRefAst(v);
  }
  return out;
}

const isRef = (v: unknown): v is Ref => !!v && typeof v === "object" && "id" in v && Object.keys(v).length === 1;

export function fromRefAst<T = ConstraintNode>(node: RefAst): T {
  if (Array.isArray(node)) return node.map((n) => fromRefAst(n)) as T;
  if (!node || typeof node !== "object") return node as T;
  if (isRef(node)) return node.id as T;
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(node as Record<string, unknown>)) out[k] = fromRefAst(v);
  return out as T;
}

/** true, wenn die Bedingung eine der Kategorien oder einen der Werte prüft */
export function astReferences(node: unknown, catIds: Set<number>, valIds: Set<number>): boolean {
  if (Array.isArray(node)) return node.some((n) => astReferences(n, catIds, valIds));
  if (!node || typeof node !== "object") return false;
  for (const [k, v] of Object.entries(node as Record<string, unknown>)) {
    if (k === "category_id" && typeof v === "number" && catIds.has(v)) return true;
    if (k === "value_id" && typeof v === "number" && valIds.has(v)) return true;
    if (k === "value_ids" && Array.isArray(v) && v.some((id) => valIds.has(id as number))) return true;
    if (typeof v === "object" && astReferences(v, catIds, valIds)) return true;
  }
  return false;
}

export interface ConstraintSnapshot {
  ref: Ref;
  name: string;
  kind: ConstraintKind;
  expression: RefAst;
  consequence: RefAst | undefined;
}

export function snapshotConstraint(c: LogicalConstraint): ConstraintSnapshot {
  return {
    ref: refFor(constraintRefs, c.id),
    name: c.name,
    kind: c.kind,
    expression: toRefAst(c.expression),
    consequence: c.consequence ? toRefAst(c.consequence) : undefined,
  };
}

export function constraintInput(s: ConstraintSnapshot) {
  const payload: { name: string; kind: ConstraintKind; expression: ConstraintNode; consequence?: ConstraintNode } = {
    name: s.name, kind: s.kind, expression: fromRefAst(s.expression),
  };
  if (s.consequence !== undefined) payload.consequence = fromRefAst(s.consequence);
  return payload;
}

export interface OracleSnapshot {
  ref: Ref;
  name: string;
  condition: RefAst | null;
  resultCat: Ref;
  resultValue: string;
}

export function snapshotOracle(r: OracleRule): OracleSnapshot {
  return {
    ref: refFor(oracleRefs, r.id),
    name: r.name,
    condition: r.condition === null ? null : toRefAst(r.condition),
    resultCat: refFor(catRefs, r.result_category_id),
    resultValue: r.result_value,
  };
}

export function oracleInput(s: OracleSnapshot) {
  return {
    name: s.name,
    condition: s.condition === null ? null : fromRefAst<ConstraintNode>(s.condition),
    result_category_id: s.resultCat.id,
    result_value: s.resultValue,
  };
}

/** Constraints und Orakel-Regeln, die beim Löschen ungültig werden oder mit entfallen */
export interface Dependents {
  constraints: ConstraintSnapshot[];
  oracle: OracleSnapshot[];
  oracleOrder: Ref[];
}

export async function dependentsTouching(projectId: number, catIds: number[], valIds: number[]): Promise<Dependents> {
  const cats = new Set(catIds);
  const vals = new Set(valIds);
  const safe = async <T,>(load: () => Promise<T[]>): Promise<T[]> => {
    try { return (await load()) ?? []; } catch { return []; }
  };
  const [constraints, oracle] = await Promise.all([
    safe(() => logicalConstraintsApi.list(projectId)),
    safe(() => oracleRulesApi.list(projectId)),
  ]);
  return {
    constraints: constraints
      .filter((c) => c.is_valid && (astReferences(c.expression, cats, vals) || astReferences(c.consequence, cats, vals)))
      .map(snapshotConstraint),
    oracle: oracle
      .filter((r) => cats.has(r.result_category_id) || (r.is_valid && astReferences(r.condition, cats, vals)))
      .map(snapshotOracle),
    oracleOrder: oracle.map((r) => refFor(oracleRefs, r.id)),
  };
}

/** Nach dem Wiederherstellen: Verweise auf die neuen IDs umstellen (macht die Einträge wieder gültig);
 *  mit der Kategorie entfallene Orakel-Regeln neu anlegen und die alte Reihenfolge herstellen */
export async function restoreDependents(projectId: number, deps: Dependents) {
  for (const c of deps.constraints) {
    try {
      await logicalConstraintsApi.update(projectId, c.ref.id, constraintInput(c));
    } catch {
      // Constraint nicht mehr vorhanden oder nicht mehr gültig: überspringen
    }
  }
  if (deps.oracle.length === 0) return;
  for (const r of deps.oracle) {
    try {
      await oracleRulesApi.update(projectId, r.ref.id, oracleInput(r));
    } catch {
      try {
        const created = await oracleRulesApi.create(projectId, oracleInput(r));
        moveRef(oracleRefs, r.ref, created.id);
      } catch {
        // nicht wiederherstellbar: überspringen
      }
    }
  }
  try {
    const present = new Set((await oracleRulesApi.list(projectId)).map((r) => r.id));
    const ids = deps.oracleOrder.map((r) => r.id).filter((id) => present.has(id));
    if (ids.length === present.size) await oracleRulesApi.reorder(projectId, ids);
  } catch {
    // Reihenfolge nicht herstellbar: Regeln bleiben am Ende
  }
}
