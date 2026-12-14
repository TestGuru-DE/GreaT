// Orakel-Regeln: WENN Bedingung ueber Eingaben DANN Ergebniskategorie = Wert.
// Je Ergebniskategorie gilt die erste passende Regel von oben; ohne Bedingung gilt eine Regel immer.
import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { ArrowDown, ArrowUp, Pencil, Plus, RefreshCw, Trash2, TriangleAlert } from "lucide-react";
import {
  categoriesApi,
  oracleRulesApi,
  rulesApi,
  valuesApi,
} from "../api/client";
import type { ConstraintNode, OracleRule, Rule } from "../api/client";
import { ApiError } from "../api/ApiError";
import type { Category, Value } from "../types";
import { useToastStore } from "./Toast";
import AuditTooltip from "./AuditTooltip";
import { useProjectHistory } from "../store/projectHistoryStore";
import {
  oracleRefs, ruleRefs, refFor, moveRef, snapshotOracle, oracleInput, snapshotRule, restoreRules,
} from "../store/modelRefs";
import {
  ConditionBuilder,
  conditionToNodes,
  builderToAST,
  nodeToText,
} from "./ConstraintBuilder";
import type { BuilderNode } from "./ConstraintBuilder";

interface Props { projectId: number }

interface FormState {
  id: number | null;
  name: string;
  resultCategoryId: number | null;
  resultValue: string;
  always: boolean;
  nodes: BuilderNode[];
}

const EMPTY_FORM: FormState = { id: null, name: "", resultCategoryId: null, resultValue: "", always: false, nodes: [] };

/** Bedingung aus den Builder-Knoten; mehrere Knoten oben sind UND-verknuepft. */
function conditionOf(nodes: BuilderNode[], catValues: Record<number, Value[]>): ConstraintNode | null {
  if (nodes.length === 0) return null;
  if (nodes.length === 1) return builderToAST(nodes[0], catValues);
  return builderToAST({ _type: "group", op: "and", children: nodes }, catValues);
}

export default function OracleRulesPanel({ projectId }: Props) {
  const { t } = useTranslation();
  const addToast = useToastStore((s) => s.add);  // stabil, loest kein Neuladen aus
  const [rules, setRules] = useState<OracleRule[]>([]);
  const [legacy, setLegacy] = useState<Rule[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [catValues, setCatValues] = useState<Record<number, Value[]>>({});
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState<FormState | null>(null);
  const [busy, setBusy] = useState(false);

  const showError = useCallback((e: unknown) => {
    addToast(e instanceof ApiError ? e.message : String(e), "error");
  }, [addToast]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [ruleList, catList, classic] = await Promise.all([
        oracleRulesApi.list(projectId),
        categoriesApi.list(projectId),
        rulesApi.list(projectId),
      ]);
      const values: Record<number, Value[]> = {};
      await Promise.all(catList.map(async (c) => { values[c.id] = await valuesApi.list(c.id); }));
      const resultIds = new Set(catList.filter((c) => c.is_result).map((c) => c.id));
      setRules(ruleList);
      setCategories(catList);
      setCatValues(values);
      setLegacy(classic.filter((r) => r.type === "dependency" && resultIds.has(r.then_category_id)));
    } catch (e) {
      showError(e);
    } finally {
      setLoading(false);
    }
  }, [projectId, showError]);

  const revision = useProjectHistory((h) => h.revision);
  useEffect(() => { void load(); }, [load, revision]);

  const inputCategories = useMemo(() => categories.filter((c) => !c.is_result), [categories]);
  const resultCategories = useMemo(() => categories.filter((c) => c.is_result), [categories]);
  const catName = (id: number) => categories.find((c) => c.id === id)?.name ?? "?";

  const conditionText = (condition: ConstraintNode | null) =>
    condition ? nodeToText(condition, categories, catValues) : t("oracleRules.always");

  const startNew = () => setForm({ ...EMPTY_FORM, resultCategoryId: resultCategories[0]?.id ?? null });
  const startEdit = (rule: OracleRule) => setForm({
    id: rule.id,
    name: rule.name,
    resultCategoryId: rule.result_category_id,
    resultValue: rule.result_value,
    always: rule.condition === null,
    nodes: conditionToNodes(rule.condition),
  });

  const save = async () => {
    if (!form || form.resultCategoryId === null) return;
    const condition = form.always ? null : conditionOf(form.nodes, catValues);
    if (!form.name.trim() || !form.resultValue.trim() || (!form.always && condition === null)) {
      addToast(t("oracleRules.incomplete"), "error");
      return;
    }
    const payload = {
      name: form.name.trim(),
      condition,
      result_category_id: form.resultCategoryId,
      result_value: form.resultValue.trim(),
    };
    setBusy(true);
    try {
      if (form.id === null) {
        const created = await oracleRulesApi.create(projectId, payload);
        const snap = snapshotOracle(created);
        useProjectHistory.getState().push({
          label: "createOracleRule",
          undo: async () => { await oracleRulesApi.remove(projectId, snap.ref.id); },
          redo: async () => {
            const again = await oracleRulesApi.create(projectId, oracleInput(snap));
            moveRef(oracleRefs, snap.ref, again.id);
          },
        });
      } else {
        const before = rules.find((r) => r.id === form.id);
        const updated = await oracleRulesApi.update(projectId, form.id, payload);
        if (before) {
          const old = snapshotOracle(before);
          const now = snapshotOracle(updated);
          useProjectHistory.getState().push({
            label: "updateOracleRule",
            undo: async () => { await oracleRulesApi.update(projectId, old.ref.id, oracleInput(old)); },
            redo: async () => { await oracleRulesApi.update(projectId, now.ref.id, oracleInput(now)); },
          });
        }
      }
      setForm(null);
      addToast(t("oracleRules.saved"), "success");
      await load();
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  const remove = async (rule: OracleRule) => {
    if (!confirm(t("oracleRules.deleteConfirm", { name: rule.name }))) return;
    try {
      const snap = snapshotOracle(rule);
      const order = rules.map((r) => refFor(oracleRefs, r.id));
      await oracleRulesApi.remove(projectId, rule.id);
      setRules((prev) => prev.filter((r) => r.id !== rule.id));
      const id = useProjectHistory.getState().push({
        label: "deleteOracleRule",
        undo: async () => {
          const again = await oracleRulesApi.create(projectId, oracleInput(snap));
          moveRef(oracleRefs, snap.ref, again.id);
          await oracleRulesApi.reorder(projectId, order.map((r) => r.id));
        },
        redo: async () => { await oracleRulesApi.remove(projectId, snap.ref.id); },
      });
      addToast(t("oracleRules.deleted"), "success", 6000, {
        label: t("undoRedo.undo"),
        run: () => { void useProjectHistory.getState().undoIfLast(id); },
      });
    } catch (e) { showError(e); }
  };

  const move = async (index: number, delta: number) => {
    const target = index + delta;
    if (target < 0 || target >= rules.length) return;
    const ids = rules.map((r) => r.id);
    [ids[index], ids[target]] = [ids[target], ids[index]];
    const before = rules.map((r) => refFor(oracleRefs, r.id));
    const after = ids.map((id) => refFor(oracleRefs, id));
    try {
      setRules(await oracleRulesApi.reorder(projectId, ids));
      useProjectHistory.getState().push({
        label: "reorderOracleRules",
        undo: async () => { await oracleRulesApi.reorder(projectId, before.map((r) => r.id)); },
        redo: async () => { await oracleRulesApi.reorder(projectId, after.map((r) => r.id)); },
      });
    } catch (e) { showError(e); }
  };

  const convert = async (rule: Rule) => {
    try {
      const classic = snapshotRule(rule);
      const created = await oracleRulesApi.fromRule(projectId, rule.id);
      const oracle = refFor(oracleRefs, created.id);
      useProjectHistory.getState().push({
        label: "convertRule",
        undo: async () => {
          await oracleRulesApi.remove(projectId, oracle.id);
          await restoreRules(projectId, [classic]);
        },
        redo: async () => {
          const again = await oracleRulesApi.fromRule(projectId, refFor(ruleRefs, classic.ref.id).id);
          moveRef(oracleRefs, oracle, again.id);
        },
      });
      addToast(t("oracleRules.converted"), "success");
      await load();
    } catch (e) { showError(e); }
  };

  if (loading) return <p className="text-theme-text-muted text-sm animate-pulse">{t("oracleRules.loading")}</p>;

  if (resultCategories.length === 0) {
    return (
      <div className="text-sm text-theme-text-secondary space-y-2" data-testid="oracle-no-results">
        <h3 className="text-base font-semibold text-theme-text">{t("oracleRules.title")}</h3>
        <p>{t("oracleRules.noResultCategories")}</p>
      </div>
    );
  }

  const formValues = form?.resultCategoryId ? catValues[form.resultCategoryId] ?? [] : [];

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-theme-text">{t("oracleRules.title")}</h3>
          <p className="text-xs text-theme-text-secondary mt-1 max-w-prose">{t("oracleRules.intro")}</p>
        </div>
        {!form && (
          <button onClick={startNew} data-testid="oracle-new"
            className="px-3 py-1.5 text-xs bg-theme-accent text-white rounded-lg hover:opacity-90 inline-flex items-center gap-1 shrink-0">
            <Plus className="w-4 h-4" aria-hidden="true" />{t("oracleRules.add")}
          </button>
        )}
      </div>

      {form && (
        <div className="border border-theme-border rounded-lg p-3 space-y-3 bg-theme-surface" data-testid="oracle-form">
          <label className="block text-xs text-theme-text-secondary">
            {t("oracleRules.name")}
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="mt-1 w-full rounded border border-theme-border bg-theme-surface px-2 py-1 text-sm text-theme-text" />
          </label>

          <label className="flex items-center gap-2 text-sm text-theme-text">
            <input type="checkbox" checked={form.always}
              onChange={(e) => setForm({ ...form, always: e.target.checked })} />
            {t("oracleRules.alwaysLabel")}
          </label>
          {!form.always && (
            <ConditionBuilder nodes={form.nodes} categories={inputCategories} catValues={catValues}
              onChange={(nodes) => setForm({ ...form, nodes })} label={t("oracleRules.ifLabel")} />
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <label className="block text-xs text-theme-text-secondary">
              {t("oracleRules.thenCategory")}
              <select value={form.resultCategoryId ?? ""}
                onChange={(e) => setForm({ ...form, resultCategoryId: Number(e.target.value) })}
                className="mt-1 w-full rounded border border-theme-border bg-theme-surface px-2 py-1 text-sm text-theme-text">
                {resultCategories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </label>
            <label className="block text-xs text-theme-text-secondary">
              {t("oracleRules.thenValue")}
              <input value={form.resultValue} list="oracle-value-options"
                onChange={(e) => setForm({ ...form, resultValue: e.target.value })}
                className="mt-1 w-full rounded border border-theme-border bg-theme-surface px-2 py-1 text-sm text-theme-text" />
              <datalist id="oracle-value-options">
                {formValues.map((v) => <option key={v.id} value={v.value} />)}
              </datalist>
            </label>
          </div>

          <div className="flex gap-2 justify-end">
            <button onClick={() => setForm(null)}
              className="px-3 py-1.5 text-xs border border-theme-border rounded-lg hover:bg-theme-surface-hover">
              {t("oracleRules.cancel")}
            </button>
            <button onClick={() => void save()} disabled={busy} data-testid="oracle-save"
              className="px-3 py-1.5 text-xs bg-theme-accent text-white rounded-lg hover:opacity-90 disabled:opacity-50">
              {t("oracleRules.save")}
            </button>
          </div>
        </div>
      )}

      {rules.length === 0 ? (
        <p className="text-sm text-theme-text-muted italic">{t("oracleRules.empty")}</p>
      ) : (
        <ol className="space-y-2" data-testid="oracle-list">
          {rules.map((rule, i) => (
            <li key={rule.id} data-testid={`oracle-rule-${rule.id}`}
              className={"border rounded-lg px-3 py-2 flex items-start gap-3 " +
                (rule.is_valid ? "border-theme-border" : "border-theme-warning-border bg-theme-warning-soft")}>
              <span className="text-xs text-theme-text-muted w-5 text-right pt-0.5">{i + 1}.</span>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-theme-text">
                  {rule.name}
                  <AuditTooltip className="ml-1 align-middle" lastModifiedBy={rule.last_modified_by_name}
                    lastModifiedAt={rule.last_modified_at} />
                </p>
                <p className="text-xs text-theme-text-secondary break-words">
                  <span className="font-semibold">{rule.condition ? t("oracleRules.if") : ""}</span>{" "}
                  {conditionText(rule.condition)}{" "}
                  <span className="font-semibold">{t("oracleRules.then")}</span>{" "}
                  {rule.result_category_name ?? catName(rule.result_category_id)} = „{rule.result_value}“
                </p>
                {!rule.is_valid && (
                  <p className="text-xs text-theme-warning mt-1 inline-flex items-center gap-1">
                    <TriangleAlert className="w-3.5 h-3.5" aria-hidden="true" />{t("oracleRules.invalid")}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-1 shrink-0">
                <button onClick={() => void move(i, -1)} disabled={i === 0} title={t("oracleRules.up")}
                  aria-label={t("oracleRules.upNamed", { name: rule.name })}
                  className="p-1 text-theme-text-muted hover:text-theme-text disabled:opacity-30">
                  <ArrowUp className="w-4 h-4" aria-hidden="true" />
                </button>
                <button onClick={() => void move(i, 1)} disabled={i === rules.length - 1} title={t("oracleRules.down")}
                  aria-label={t("oracleRules.downNamed", { name: rule.name })}
                  className="p-1 text-theme-text-muted hover:text-theme-text disabled:opacity-30">
                  <ArrowDown className="w-4 h-4" aria-hidden="true" />
                </button>
                <button onClick={() => startEdit(rule)} title={t("oracleRules.edit")}
                  aria-label={t("oracleRules.editNamed", { name: rule.name })}
                  className="p-1 text-theme-text-muted hover:text-theme-link">
                  <Pencil className="w-4 h-4" aria-hidden="true" />
                </button>
                <button onClick={() => void remove(rule)} title={t("oracleRules.delete")}
                  aria-label={t("oracleRules.deleteNamed", { name: rule.name })}
                  className="p-1 text-theme-text-muted hover:text-theme-danger">
                  <Trash2 className="w-4 h-4" aria-hidden="true" />
                </button>
              </div>
            </li>
          ))}
        </ol>
      )}

      <p className="text-xs text-theme-text-muted inline-flex items-center gap-1">
        <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />{t("oracleRules.recalcHint")}
      </p>

      {legacy.length > 0 && (
        <div className="border border-theme-border rounded-lg p-3 space-y-2" data-testid="oracle-legacy">
          <p className="text-xs text-theme-text-secondary">{t("oracleRules.legacyIntro")}</p>
          <ul className="space-y-1">
            {legacy.map((r) => (
              <li key={r.id} className="flex items-center justify-between gap-2 text-xs text-theme-text">
                <span>{catName(r.if_category_id)} = „{r.if_value}“ → {catName(r.then_category_id)} = „{r.then_value}“</span>
                <button onClick={() => void convert(r)} data-testid={`oracle-convert-${r.id}`}
                  className="px-2 py-1 border border-theme-border rounded hover:bg-theme-surface-hover shrink-0">
                  {t("oracleRules.convert")}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
