// REQ-1216 + REQ-3003 + REQ-3004: Regeleditor und Regelanzeige in React
// REQ-6005: i18n
import { useEffect, useState, useCallback } from "react";
import { useTranslation } from "react-i18next";
import { rulesApi, categoriesApi, valuesApi } from "../api/client";
import type { Rule, RuleSaved } from "../api/client";
import type { Category } from "../types";
import { Pencil, TriangleAlert } from "lucide-react";
import RuleVisualization from "./RuleVisualization";
import { useTourStore } from "../store/tourStore";
import { useProjectHistory } from "../store/projectHistoryStore";
import { useToastStore } from "./Toast";
import { errorText } from "../lib/errorText";
import { useTimeout } from "../hooks/useTimeout";
import { tr } from "../lib/i18nText";
import { ruleRefs, refFor, moveRef, snapshotRule, ruleInput } from "../store/modelRefs";

interface Props { projectId: number; }

const TYPE_BADGE: Record<string, string> = {
  exclude:    "bg-theme-danger-soft text-theme-danger border border-theme-danger-border",
  dependency: "bg-theme-accent-soft text-theme-link border border-theme-accent",
  combine:    "bg-theme-success-soft text-theme-success border border-theme-success-border",
};

type RuleWithConflict = Rule & { conflict_with?: number[] };

export default function RulesPanel({ projectId }: Props) {
  const { t } = useTranslation();
  const [rules, setRules] = useState<RuleWithConflict[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [catValues, setCatValues] = useState<Record<number, string[]>>({});
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<{ text: string; type: "ok" | "warn" | "error" } | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const later = useTimeout();
  // Bearbeiten: id der Regel im Formular (null = neue Regel anlegen)
  const [editingId, setEditingId] = useState<number | null>(null);

  // Formular-State
  const emptyForm = {
    type: "dependency",
    name: "",
    if_cat: 0,
    if_val: "",
    then_cat: 0,
    then_val: "",
    then_vals: [] as string[],
  };
  const [form, setForm] = useState({
    type: "dependency",
    name: "",
    if_cat: 0,
    if_val: "",
    then_cat: 0,
    then_val: "",
    then_vals: [] as string[],
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const [ruleList, catList] = await Promise.all([
        rulesApi.list(projectId),
        categoriesApi.list(projectId),
      ]);
      setRules(ruleList);
      setCategories(catList);
      // Werte für alle Kategorien laden
      const valMap: Record<number, string[]> = {};
      await Promise.all(catList.map(async (c) => {
        const vals = await valuesApi.list(c.id);
        valMap[c.id] = vals.map((v) => v.value);
      }));
      setCatValues(valMap);
      if (catList.length > 0) {
        setForm((f) => ({
          ...f,
          if_cat: f.if_cat || catList[0].id,
          then_cat: f.then_cat || (catList[1]?.id ?? catList[0].id),
        }));
      }
    } catch (e) {
      setLoadError(errorText(e, tr("rulesPanel.loadError", "Regeln konnten nicht geladen werden")));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  // Nach Rueckgaengig/Wiederholen (projektweit) neu laden
  const revision = useProjectHistory((h) => h.revision);
  useEffect(() => { loadData(); }, [loadData, revision]);

  // Werte für if_cat / then_cat automatisch füllen; ein passender Wert (z. B. beim Bearbeiten) bleibt
  useEffect(() => {
    const vals = catValues[form.if_cat] ?? [];
    setForm((f) => ({ ...f, if_val: vals.includes(f.if_val) ? f.if_val : vals[0] ?? "" }));
  }, [form.if_cat, catValues]);

  useEffect(() => {
    const vals = catValues[form.then_cat] ?? [];
    setForm((f) => {
      const kept = f.then_vals.filter((v) => vals.includes(v));
      return {
        ...f,
        then_val: vals.includes(f.then_val) ? f.then_val : vals[0] ?? "",
        then_vals: kept.length > 0 ? kept : vals.length > 0 ? [vals[0]] : [],
      };
    });
  }, [form.then_cat, catValues]);

  const catName = (id: number) => categories.find((c) => c.id === id)?.name ?? t('rulesPanel.categoryFallback', { id });

  // Hinweise nach dem Speichern: Widerspruch, unerfüllbares Modell, Werte, die nie vorkommen können
  const savedMessage = (saved: RuleSaved) => {
    const parts: string[] = [];
    if (saved.conflict_with && saved.conflict_with.length > 0) {
      parts.push(t('rulesPanel.conflictWith', { ids: saved.conflict_with.join(", #") }));
    }
    if (saved.unsatisfiable) parts.push(t('rulesPanel.unsatisfiable'));
    if (saved.unreachable_values && saved.unreachable_values.length > 0) {
      parts.push(t('rulesPanel.deadValues', {
        values: saved.unreachable_values.map((u) => `${u.category} = ${u.value}`).join(", "),
      }));
    }
    if (saved.check_incomplete) parts.push(t('rulesPanel.checkIncomplete'));
    if (parts.length > 0) {
      setMsg({ text: parts.join(" "), type: "warn" });
    } else {
      setMsg({ text: t('rulesPanel.saved'), type: "ok" });
      later(() => setMsg(null), 4000);
    }
  };

  const handleSave = async () => {
    if (!form.if_val || (!form.then_val && form.type !== "combine")) return;
    if (form.type === "combine" && form.then_vals.length === 0) return;
    const data = {
      type: form.type,
      name: form.name.trim(),
      if_category_id: form.if_cat,
      if_value: form.if_val,
      then_category_id: form.then_cat,
      then_value: form.type !== "combine" ? form.then_val : undefined,
      then_values: form.type === "combine" ? form.then_vals : undefined,
    };
    try {
      if (editingId !== null) {
        const before = rules.find((r) => r.id === editingId);
        const saved = await rulesApi.update(projectId, editingId, data);
        setRules((prev) => prev.map((r) => (r.id === editingId ? saved : r)));
        if (before) {
          const old = snapshotRule(before);
          const now = snapshotRule(saved);
          useProjectHistory.getState().push({
            label: "updateRule",
            undo: async () => { await rulesApi.update(projectId, old.ref.id, ruleInput(old)); },
            redo: async () => { await rulesApi.update(projectId, now.ref.id, ruleInput(now)); },
          });
        }
        setEditingId(null);
        setForm((f) => ({ ...f, name: "" }));
        savedMessage(saved);
      } else {
        const created = await rulesApi.create(projectId, data);
        setRules((prev) => [...prev, created]);
        const snap = snapshotRule(created);
        useProjectHistory.getState().push({
          label: "createRule",
          undo: async () => { await rulesApi.delete(projectId, snap.ref.id); },
          redo: async () => {
            const again = await rulesApi.create(projectId, ruleInput(snap));
            moveRef(ruleRefs, snap.ref, again.id);
          },
        });
        useTourStore.getState().complete("create_rule");
        setForm((f) => ({ ...f, name: "" }));
        savedMessage(created);
      }
    } catch (e) {
      setMsg({ text: e instanceof Error && e.message ? e.message : t('rulesPanel.saveError'), type: "error" });
    }
  };

  const startEdit = (rule: Rule) => {
    setEditingId(rule.id);
    setMsg(null);
    setForm({
      ...emptyForm,
      type: rule.type,
      name: rule.name ?? "",
      if_cat: rule.if_category_id,
      if_val: rule.if_value,
      then_cat: rule.then_category_id,
      then_val: rule.then_value ?? "",
      then_vals: rule.then_values_json ? JSON.parse(rule.then_values_json) as string[] : [],
    });
  };

  const cancelEdit = () => {
    setEditingId(null);
    setMsg(null);
    setForm((f) => ({ ...f, name: "" }));
  };

  const handleDelete = async (rid: number) => {
    if (!confirm(t("rulesPanel.deleteConfirm"))) return;
    const rule = rules.find((r) => r.id === rid);
    await rulesApi.delete(projectId, rid);
    setRules((prev) => prev.filter((r) => r.id !== rid));
    if (editingId === rid) cancelEdit();
    if (!rule) return;
    const snap = snapshotRule(rule);
    const history = useProjectHistory.getState();
    const id = history.push({
      label: "deleteRule",
      undo: async () => {
        const again = await rulesApi.create(projectId, ruleInput(snap));
        moveRef(ruleRefs, snap.ref, again.id);
      },
      redo: async () => { await rulesApi.delete(projectId, refFor(ruleRefs, snap.ref.id).id); },
    });
    useToastStore.getState().add(t("rulesPanel.deleted"), "success", 6000, {
      label: t("undoRedo.undo"),
      run: () => { void useProjectHistory.getState().undoIfLast(id); },
    });
  };

  const toggleCombineVal = (val: string) => {
    setForm((f) => ({
      ...f,
      then_vals: f.then_vals.includes(val)
        ? f.then_vals.filter((v) => v !== val)
        : [...f.then_vals, val],
    }));
  };

  if (loading) return <p className="text-theme-text-muted text-sm animate-pulse">{t('rulesPanel.loading')}</p>;
  if (loadError) return (
    <p role="alert" className="px-3 py-2 rounded-lg text-sm bg-theme-danger-soft border border-theme-danger-border text-theme-danger">
      {loadError}
    </p>
  );
  if (categories.length < 2) return (
    <div className="text-center py-8 text-theme-text-muted">
      <p className="text-sm">{t('rulesPanel.needTwoCategories')}</p>
    </div>
  );

  const ifVals = catValues[form.if_cat] ?? [];
  const thenVals = catValues[form.then_cat] ?? [];

  return (
    <div className="flex flex-col gap-5">
      {/* Regel anlegen – REQ-3003 */}
      <div className="border border-theme-border rounded-2xl p-4 bg-theme-surface-2">
        <h3 className="text-sm font-semibold text-theme-text mb-3" data-testid="rule-form-title">
          {editingId !== null ? t('rulesPanel.editTitle', { id: editingId }) : t('rulesPanel.createTitle')}
        </h3>

        {msg && (
          <div className={`mb-3 px-3 py-2 rounded-lg text-sm ${
            msg.type === "ok" ? "bg-theme-success-soft border border-theme-success-border text-theme-success" :
            msg.type === "warn" ? "bg-theme-warning-soft border border-theme-warning-border text-theme-warning" :
            "bg-theme-danger-soft border border-theme-danger-border text-theme-danger"
          }`}>
            {msg.type === "warn" && <TriangleAlert className="w-4 h-4 inline-block align-[-3px] mr-1" aria-hidden="true" />}{msg.text}
          </div>
        )}

        <div className="grid grid-cols-1 gap-3">
          {/* Name (optional) */}
          <div>
            <label className="text-xs font-medium text-theme-text-secondary mb-1 block" htmlFor="rule-name">{t('rulesPanel.nameLabel')}</label>
            <input
              id="rule-name"
              value={form.name}
              maxLength={200}
              placeholder={t('rulesPanel.namePlaceholder')}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              className="w-full px-3 py-1.5 text-sm border border-theme-border rounded-lg focus:outline-none focus:ring-1 focus:ring-theme-accent bg-theme-surface text-theme-text"
            />
          </div>

          {/* Typ */}
          <div>
            <label htmlFor="rp-field-1" className="text-xs font-medium text-theme-text-secondary mb-1 block">{t('rulesPanel.typeLabel')}</label>
            <select id="rp-field-1"
              value={form.type}
              onChange={(e) => setForm((f) => ({ ...f, type: e.target.value }))}
              className="w-full px-3 py-1.5 text-sm border border-theme-border rounded-lg focus:outline-none focus:ring-1 focus:ring-theme-accent bg-theme-surface text-theme-text"
            >
              {[
                { val: 'exclude', key: 'rulesPanel.typeLabels.exclude' },
                { val: 'dependency', key: 'rulesPanel.typeLabels.dependency' },
                { val: 'combine', key: 'rulesPanel.typeLabels.combine' },
              ].map(({ val, key }) => (
                <option key={val} value={val}>{t(key)}</option>
              ))}
            </select>
          </div>

          {/* Wenn-Block */}
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label htmlFor="rp-field-2" className="text-xs font-medium text-theme-text-secondary mb-1 block">{t('rulesPanel.ifCategoryLabel')}</label>
              <select id="rp-field-2"
                value={form.if_cat}
                onChange={(e) => setForm((f) => ({ ...f, if_cat: Number(e.target.value) }))}
                className="w-full px-3 py-1.5 text-sm border border-theme-border rounded-lg focus:outline-none focus:ring-1 focus:ring-theme-accent bg-theme-surface text-theme-text"
              >
                {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="rp-field-3" className="text-xs font-medium text-theme-text-secondary mb-1 block">{t('rulesPanel.valueLabel')}</label>
              <select id="rp-field-3"
                value={form.if_val}
                onChange={(e) => setForm((f) => ({ ...f, if_val: e.target.value }))}
                className="w-full px-3 py-1.5 text-sm border border-theme-border rounded-lg focus:outline-none focus:ring-1 focus:ring-theme-accent bg-theme-surface text-theme-text"
              >
                {ifVals.map((v) => <option key={v} value={v}>{v}</option>)}
              </select>
            </div>
          </div>

          {/* Dann-Block */}
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-xs font-medium text-theme-text-secondary mb-1 block">
                {form.type === "exclude" ? t('rulesPanel.thenCategoryLabelExclude') : t('rulesPanel.thenCategoryLabel')}
              </label>
              <select
                value={form.then_cat}
                onChange={(e) => setForm((f) => ({ ...f, then_cat: Number(e.target.value) }))}
                className="w-full px-3 py-1.5 text-sm border border-theme-border rounded-lg focus:outline-none focus:ring-1 focus:ring-theme-accent bg-theme-surface text-theme-text"
              >
                {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div>
              <label className="text-xs font-medium text-theme-text-secondary mb-1 block">
                {form.type === "combine" ? t('rulesPanel.thenValueLabelCombine') : t('rulesPanel.valueLabel')}
              </label>
              {form.type === "combine" ? (
                <div className="flex flex-wrap gap-1 p-2 border border-theme-border rounded-lg bg-theme-surface min-h-[34px]">
                  {thenVals.map((v) => (
                    <button
                      key={v}
                      type="button"
                      onClick={() => toggleCombineVal(v)}
                      className={`px-2 py-0.5 rounded text-xs transition-colors ${
                        form.then_vals.includes(v)
                          ? "bg-theme-accent text-white"
                          : "bg-theme-surface-2 text-theme-text-secondary hover:bg-theme-surface-hover"
                      }`}
                    >
                      {v}
                    </button>
                  ))}
                </div>
              ) : (
                <select
                  value={form.then_val}
                  onChange={(e) => setForm((f) => ({ ...f, then_val: e.target.value }))}
                  className="w-full px-3 py-1.5 text-sm border border-theme-border rounded-lg focus:outline-none focus:ring-1 focus:ring-theme-accent bg-theme-surface text-theme-text"
                >
                  {thenVals.map((v) => <option key={v} value={v}>{v}</option>)}
                </select>
              )}
            </div>
          </div>

          <div className="flex gap-2">
            <button
              onClick={handleSave}
              data-testid="rule-save"
              className="flex-1 py-2 bg-theme-accent text-white text-sm font-medium rounded-xl hover:bg-theme-accent-hover transition-colors"
            >
              {editingId !== null ? t('rulesPanel.updateBtn') : t('rulesPanel.saveBtn')}
            </button>
            {editingId !== null && (
              <button onClick={cancelEdit} data-testid="rule-cancel"
                className="px-4 py-2 btn-secondary text-sm rounded-xl">
                {t('rulesPanel.cancelBtn')}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Regelanzeige */}
      <div>
        <h3 className="text-sm font-semibold text-theme-text mb-2">
          {t('rulesPanel.ruleCount', { count: rules.length })}
        </h3>
        {rules.length === 0 ? (
          <p className="text-xs text-theme-text-muted text-center py-4">{t('rulesPanel.noRules')}</p>
        ) : (
          <ul className="space-y-2">
            {rules.map((rule) => {
              const hasConflict = (rule.conflict_with?.length ?? 0) > 0;
              return (
                <li key={rule.id} data-testid={`rule-${rule.id}`}
                  className={`flex items-start gap-3 px-3 py-2.5 border rounded-xl text-sm text-theme-text ${
                    editingId === rule.id
                      ? "bg-theme-accent-soft border-theme-accent"
                      : hasConflict
                      ? "bg-theme-warning-soft border-theme-warning-border"
                      : "bg-theme-surface border-theme-border hover:bg-theme-surface-hover"
                  }`}>
                  <div className="flex-1 min-w-0">
                    {rule.name && <p className="text-sm font-medium text-theme-text mb-1 truncate" title={rule.name}>{rule.name}</p>}
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="text-xs font-semibold text-theme-text uppercase tracking-wide">{t('rulesPanel.ifLabel')}</span>
                      <span className="px-2 py-0.5 bg-theme-warning-soft border border-theme-warning-border text-theme-warning rounded-lg text-xs font-medium truncate max-w-24">
                        {catName(rule.if_category_id)}
                      </span>
                      <span className="text-theme-text">=</span>
                      <span className="px-2 py-0.5 bg-theme-surface-2 rounded-lg text-xs font-mono truncate max-w-24">
                        {rule.if_value}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5 flex-wrap mt-1">
                      <span className="text-xs font-semibold text-theme-text uppercase tracking-wide">
                        {rule.type === "exclude" ? t('rulesPanel.excludeLabel') : t('rulesPanel.thenLabel')}
                      </span>
                      <span className="px-2 py-0.5 bg-theme-accent-soft border border-theme-accent text-theme-link rounded-lg text-xs font-medium truncate max-w-24">
                        {catName(rule.then_category_id)}
                      </span>
                      <span className="text-theme-text">=</span>
                      {rule.then_values_json ? (
                        <span className="px-2 py-0.5 bg-theme-surface-2 rounded-lg text-xs font-mono">
                          {JSON.parse(rule.then_values_json).join(", ")}
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 bg-theme-surface-2 rounded-lg text-xs font-mono truncate max-w-24">
                          {rule.then_value}
                        </span>
                      )}
                    </div>
                    {hasConflict && (
                      <p className="text-xs text-theme-warning mt-1">
                        {t('rulesPanel.conflictWarning', { ids: rule.conflict_with!.join(", #") })}
                      </p>
                    )}
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className={"text-xs px-1.5 py-0.5 rounded " + (TYPE_BADGE[rule.type] ?? "bg-theme-surface-2 text-theme-text-secondary")}>
                      {rule.type}
                    </span>
                    <button
                      onClick={() => startEdit(rule)}
                      className="text-theme-text-muted hover:text-theme-link transition-colors"
                      title={t('rulesPanel.editBtnTitle')}
                      aria-label={t('rulesPanel.editBtnTitle')}
                      data-testid={`rule-edit-${rule.id}`}
                    >
                      <Pencil className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <button
                      onClick={() => handleDelete(rule.id)}
                      className="text-theme-text-muted hover:text-theme-danger transition-colors text-lg leading-none"
                      title={t('rulesPanel.deleteTitle')}
                    >
                      ×
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {/* Regel-Verbindungen (frueher eigene Spalte; hier unter der Liste, damit die Ansicht mehr Platz hat) */}
      <section className="border border-theme-border rounded-2xl bg-theme-surface overflow-hidden" data-testid="rule-connections">
        <h3 className="text-sm font-semibold text-theme-text px-4 pt-3">{t('projectDetail.ruleConnections')}</h3>
        <div className="px-1 pb-1">
          <RuleVisualization projectId={projectId} refreshKey={rules.map((r) => r.id).join(",")} />
        </div>
      </section>
    </div>
  );
}