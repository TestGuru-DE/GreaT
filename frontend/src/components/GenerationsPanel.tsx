// REQ-3009: Generierungen-Tab im Projektdetail
// REQ-6005: i18n
// REQ-6011: Export-Menü-Dropdown
// REQ-6008/REQ-6009: Abdeckung (Kacheln, Heatmap, Kurve) und Lückenschluss wie auf der Seite "Generierungen"
import { Fragment, useEffect, useState, useCallback } from "react";
import { useTranslation } from "react-i18next";
import { generateApi, seedApi } from "../api/client";
import type { GenerationParams, GenerationSummary } from "../api/client";
import { useFormattedDate } from "../hooks/useFormattedDate";
import ExportFormatDropdown from "./ExportFormatDropdown";
import CoverageOverviewMatrix from "./CoverageOverviewMatrix";
import CoverageCurve from "./CoverageCurve";
import { ModelChangeBadge, ModelChangeDetails } from "./ModelChangeHint";
import ValueUpdatesDialog, { ValueUpdatesBadge } from "./ValueUpdatesDialog";
import { StableDeltaDetails } from "./StableDelta";
import { BarChart3, ClipboardList, GitBranch, GitCompare, Pencil, RotateCcw, Trash2, Wand2 } from "lucide-react";
import { useTourStore } from "../store/tourStore";
import { useProjectHistory } from "../store/projectHistoryStore";
import { deleteGenerationUndoable, renameGenerationUndoable } from "../store/generationHistory";
import { useToastStore } from "./Toast";

interface Props { projectId: number; }

export default function GenerationsPanel({ projectId }: Props) {
  const { t } = useTranslation();
  const { formatDate } = useFormattedDate();
  const [items, setItems] = useState<GenerationSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState("");
  const [coverageId, setCoverageId] = useState<number | null>(null);
  const [diffId, setDiffId] = useState<number | null>(null);
  const [deltaId, setDeltaId] = useState<number | null>(null);
  const [stableId, setStableId] = useState<number | null>(null);
  const [fillingId, setFillingId] = useState<number | null>(null);
  const [rerunId, setRerunId] = useState<number | null>(null);
  const [valueUpdatesId, setValueUpdatesId] = useState<number | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const gens = await generateApi.listGenerations(projectId);
      setItems([...gens].sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  const revision = useProjectHistory((h) => h.revision);
  useEffect(() => { load(); }, [load, revision]);

  const handleDelete = async (gid: number) => {
    if (!confirm(t("generationsPanel.deleteConfirm"))) return;
    const undo = await deleteGenerationUndoable(projectId, gid);
    setItems((prev) => prev.filter((g) => g.id !== gid));
    useToastStore.getState().add(t("generationsPanel.deleted"), "success", 6000, {
      label: t("undoRedo.undo"),
      run: () => { void undo(); },
    });
  };

  // Lücken schließen erzeugt eine neue Generierung (Strategie und Stärke übernimmt der Server)
  const handleGapFill = async (g: GenerationSummary) => {
    setFillingId(g.id);
    setError(null);
    setMsg(null);
    try {
      const report = await seedApi.gapFill(g.id);
      const parts = [t("generations.gapFill.done", {
        seeds: report.seed_count,
        added: report.supplemented_count,
        before: report.coverage_before,
        after: report.coverage_after,
      })];
      if (report.impossible_tuples.length > 0) {
        parts.push(t("generations.gapFill.impossible", { count: report.impossible_tuples.length }));
      }
      setMsg(parts.join(" "));
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setFillingId(null);
    }
  };

  // Mit den gespeicherten Parametern neu generieren (nur bei Generierungen, die Parameter haben)
  const handleRerun = async (g: GenerationSummary) => {
    if (!g.params) return;
    setRerunId(g.id);
    setError(null);
    setMsg(null);
    try {
      const res = await generateApi.run(projectId, g.params);
      setMsg(t("generationsPanel.rerunDone", { count: res.count }));
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setRerunId(null);
    }
  };

  // Stabile Neugenerierung: neue Generierung auf Basis dieser, Testfälle behalten ihre Namen
  const handleStable = async (g: GenerationSummary) => {
    setStableId(g.id);
    setError(null);
    setMsg(null);
    try {
      const res = await generateApi.regenerateStable(g.id);
      useTourStore.getState().complete("stable_regenerate");
      setMsg([t("stableDelta.done", { ...res.counts }), ...res.warnings].join(" "));
      await load();
      setDeltaId(res.generation_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setStableId(null);
    }
  };

  const deltaText = (g: GenerationSummary): string | null => {
    if (!g.delta_counts) return null;
    const base = g.base_generation_name
      ? t("stableDelta.base", { name: g.base_generation_name })
      : t("stableDelta.baseDeleted");
    return `${base} · ${t("stableDelta.counts", { ...g.delta_counts })}`;
  };

  const paramText = (g: GenerationSummary): string => {
    const p: GenerationParams | null | undefined = g.params;
    const parts: string[] = [];
    if (p) {
      parts.push(t(p.apply_rules ? "generationsPanel.params.rules" : "generationsPanel.params.noRules"));
      if (p.t_strength != null) parts.push(t("generationsPanel.params.t", { n: p.t_strength }));
      if (p.testcase_count != null) parts.push(t("generationsPanel.params.count", { n: p.testcase_count }));
      if (p.limit != null) parts.push(t("generationsPanel.params.limit", { n: p.limit }));
      if (p.single_error) parts.push(t("generationsPanel.params.singleError"));
      if (p.seed_set_id != null || (p.seeds && p.seeds.length > 0)) parts.push(t("generationsPanel.params.seeds"));
    }
    if (g.created_by_name) parts.push(t("generationsPanel.params.by", { name: g.created_by_name }));
    return parts.join(" · ");
  };

  const toggleCoverage = (gid: number) => {
    const closing = coverageId === gid;
    setCoverageId(closing ? null : gid);
    if (!closing) useTourStore.getState().complete("view_coverage");
    if (closing) load();  // gespeicherte 2-wise-Abdeckung in der Zeile anzeigen
  };

  const startEdit = (g: GenerationSummary) => { setEditingId(g.id); setEditName(g.name); };

  const saveEdit = async (gid: number) => {
    if (!editName.trim()) return;
    const old = items.find((g) => g.id === gid)?.name ?? "";
    const updated = await renameGenerationUndoable(projectId, gid, old, editName.trim());
    setItems((prev) => prev.map((g) => g.id === gid ? { ...g, name: updated.name } : g));
    setEditingId(null);
  };

  if (loading) return <p className="text-sm text-theme-text-muted">{t('generationsPanel.loading')}</p>;

  if (items.length === 0) {
    return (
      <div className="text-center py-12 text-theme-text-muted">
        <ClipboardList className="w-8 h-8 mx-auto mb-2 text-theme-text-muted" aria-hidden="true" />
        <p>{t('generationsPanel.empty')}</p>
        <p className="text-xs mt-1">{t('generationsPanel.emptyHint')}</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      {valueUpdatesId !== null && (
        <ValueUpdatesDialog projectId={projectId} focusGenerationId={valueUpdatesId}
          onClose={() => setValueUpdatesId(null)}
          onApplied={(r) => useToastStore.getState().add(t("valueUpdates.applied", { count: r.updated }))} />
      )}
      {msg && <div className="banner banner-success text-sm" data-testid="generations-panel-msg">{msg}</div>}
      {error && (
        <div role="alert" className="px-4 py-2 bg-theme-surface border border-theme-danger rounded-lg text-theme-danger text-sm">
          {error}
        </div>
      )}
      {items.map((g) => (
        <Fragment key={g.id}>
        <div className="flex flex-wrap items-center gap-3 px-4 py-3 border border-theme-border rounded-xl bg-theme-surface-2 hover:bg-theme-surface-hover transition-colors">
          <div className="flex-1 min-w-[16rem]">
            {editingId === g.id ? (
              <input
                autoFocus
                value={editName}
                onChange={(e) => setEditName(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") saveEdit(g.id); if (e.key === "Escape") setEditingId(null); }}
                className="w-full px-2 py-0.5 text-sm border border-theme-accent rounded focus:outline-none focus-visible:ring-2 focus-visible:ring-theme-accent"
              />
            ) : (
              <span
                className="text-sm font-medium text-theme-text cursor-pointer hover:text-theme-link block truncate"
                onDoubleClick={() => startEdit(g)}
                title={t('generationsPanel.renameTitle')}
              >
                {g.name}
              </span>
            )}
            <p className="text-xs text-theme-text-muted mt-0.5">
              {g.strategy} · {g.testcase_count} {t('generations.columns.testcases')}
              {g.coverage_2wise_pct != null && <> · {t('generations.columns.coverage2wise')} {g.coverage_2wise_pct} %</>}
              {" "}· {formatDate(g.created_at)}
            </p>
            {paramText(g) && (
              <p className="text-xs text-theme-text-muted mt-0.5" data-testid={`panel-params-${g.id}`}>{paramText(g)}</p>
            )}
            {deltaText(g) && (
              <p className="text-xs text-theme-text-muted mt-0.5 flex flex-wrap items-center gap-2" data-testid={`panel-delta-${g.id}`}>
                {deltaText(g)}
                <button type="button" onClick={() => setDeltaId((cur) => (cur === g.id ? null : g.id))}
                  aria-expanded={deltaId === g.id} data-testid={`panel-delta-toggle-${g.id}`}
                  className="inline-flex items-center gap-1 text-theme-link underline">
                  <GitCompare className="w-3.5 h-3.5" aria-hidden="true" />{t("stableDelta.show")}
                </button>
              </p>
            )}
            <ModelChangeBadge generationId={g.id} changed={g.model_changed} open={diffId === g.id}
              onToggle={() => setDiffId((cur) => (cur === g.id ? null : g.id))} />
            <ValueUpdatesBadge generationId={g.id} count={g.value_updates} onOpen={() => setValueUpdatesId(g.id)} />
          </div>
          <div className="flex flex-wrap items-center gap-1 shrink-0">
            <button onClick={() => startEdit(g)} title={t('generationsPanel.editTitle')} aria-label={t('generationsPanel.editTitle')} className="btn-secondary btn-icon !p-1.5"><Pencil className="w-4 h-4" aria-hidden="true" /></button>
            <ExportFormatDropdown generationId={g.id} generationName={g.name} />
            <button
              onClick={() => toggleCoverage(g.id)}
              aria-expanded={coverageId === g.id}
              data-testid={`panel-coverage-${g.id}`}
              className="btn-secondary text-xs !px-2 !py-1"
            >
              <BarChart3 className="w-4 h-4" aria-hidden="true" />{t('generations.actions.coverage')}
            </button>
            <button
              onClick={() => handleGapFill(g)}
              disabled={fillingId !== null}
              data-testid={`panel-gapfill-${g.id}`}
              className="btn-secondary text-xs !px-2 !py-1"
            >
              <Wand2 className="w-4 h-4" aria-hidden="true" />
              {fillingId === g.id ? t('generations.gapFill.running') : t('generations.actions.gapFill')}
            </button>
            {g.params && (
              <button
                onClick={() => handleRerun(g)}
                disabled={rerunId !== null || fillingId !== null}
                title={t('generationsPanel.rerunTitle')}
                data-testid={`panel-rerun-${g.id}`}
                className="btn-secondary text-xs !px-2 !py-1"
              >
                <RotateCcw className="w-4 h-4" aria-hidden="true" />{t('generationsPanel.rerun')}
              </button>
            )}
            {g.strategy !== "decision_table" && (
              <button
                onClick={() => handleStable(g)}
                disabled={stableId !== null || rerunId !== null || fillingId !== null}
                title={t('stableDelta.buttonTitle')}
                data-testid={`panel-stable-${g.id}`}
                className={"btn-secondary text-xs !px-2 !py-1" + (g.model_changed ? " !border-theme-warning-border" : "")}
              >
                <GitBranch className="w-4 h-4" aria-hidden="true" />
                {stableId === g.id ? t('stableDelta.running') : t('stableDelta.button')}
              </button>
            )}
            <button onClick={() => handleDelete(g.id)} title={t('generationsPanel.deleteTitle')} aria-label={t('generationsPanel.deleteTitle')} className="btn-secondary btn-icon !p-1.5 !border-theme-danger-border !text-theme-danger"><Trash2 className="w-4 h-4" aria-hidden="true" /></button>
          </div>
        </div>
        {diffId === g.id && <ModelChangeDetails generationId={g.id} />}
        {deltaId === g.id && g.delta_counts && <StableDeltaDetails generationId={g.id} generationName={g.name} />}
        {coverageId === g.id && (
          <div className="px-2 pb-2" data-testid={`panel-coverage-detail-${g.id}`}>
            <CoverageOverviewMatrix generationId={g.id} />
            <CoverageCurve generationId={g.id} />
          </div>
        )}
        </Fragment>
      ))}
    </div>
  );
}