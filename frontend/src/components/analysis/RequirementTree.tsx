// Baum der Anforderungen einer Analyse: anzeigen, bearbeiten, zerlegen, zusammenfassen, aufloesen.
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  ArrowDown, ArrowUp, ChevronDown, ChevronRight, Combine, ListTree, Pencil, Scissors, Sparkles, Trash2, Ungroup,
} from "lucide-react";
import { analysisApi, type AiAnalysis, type AiRequirement } from "../../api/client";
import { analysisErrorText } from "./analysisErrors";
import { useErrorText } from "../../hooks/useErrorText";

const SPLIT_MARK = "---";

/** Text an Zeilen mit "---" in Teile trennen (leere Teile entfallen). */
export function splitByMarks(text: string): string[] {
  return text.split(/\r?\n\s*---\s*(?:\r?\n|$)/).map((p) => p.trim()).filter(Boolean);
}

/** Vorschlag: zwischen allen Absaetzen eine Trennlinie. */
export function markParagraphs(text: string): string {
  return text.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean).join(`\n${SPLIT_MARK}\n`);
}

interface Props {
  analysis: AiAnalysis;
  canWrite: boolean;
  onChange: (a: AiAnalysis) => void;
  onAnalyze?: (r: AiRequirement) => void;
  /** Mehrere ausgewaehlte Anforderungen gemeinsam analysieren (z. B. Story mit Akzeptanzkriterien und Tarifen). */
  onAnalyzeMany?: (rs: AiRequirement[]) => void;
  /** User Story mit KI zerlegen (Story-Splitting im Bereich Reviews) */
  onSplitStory?: (r: AiRequirement) => void;
}

type Mode = { kind: "edit" | "split"; id: number } | null;

export default function RequirementTree({ analysis, canWrite, onChange, onAnalyze, onAnalyzeMany, onSplitStory }: Props) {
  const { t } = useTranslation();
  const [open, setOpen] = useState<Set<number>>(new Set());
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [mode, setMode] = useState<Mode>(null);
  const [form, setForm] = useState({ title: "", key: "", text: "" });
  const [splitText, setSplitText] = useState("");
  const [mergeTitle, setMergeTitle] = useState("");
  const [error, setError] = useErrorText(analysisErrorText);

  const byParent = useMemo(() => {
    const m = new Map<number | null, AiRequirement[]>();
    for (const r of analysis.requirements) {
      const list = m.get(r.parent_id) ?? [];
      list.push(r);
      m.set(r.parent_id, list);
    }
    for (const list of m.values()) list.sort((a, b) => a.position - b.position);
    return m;
  }, [analysis.requirements]);

  const act = async (fn: () => Promise<AiAnalysis>) => {
    setError(null);
    try {
      onChange(await fn());
      return true;
    } catch (e) {
      setError(e);
      return false;
    }
  };

  const toggle = (set: Set<number>, id: number) => {
    const next = new Set(set);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  };

  const startEdit = (r: AiRequirement) => {
    setMode({ kind: "edit", id: r.id });
    setForm({ title: r.title, key: r.key ?? "", text: r.text });
  };
  const startSplit = (r: AiRequirement) => {
    setMode({ kind: "split", id: r.id });
    setSplitText(r.text);
  };

  const saveEdit = async (r: AiRequirement) => {
    if (await act(() => analysisApi.updateRequirement(analysis.id, r.id,
      { title: form.title.trim(), key: form.key.trim() || null, text: form.text }))) setMode(null);
  };
  const saveSplit = async (r: AiRequirement) => {
    const parts = splitByMarks(splitText).map((text) => ({ title: "", text }));
    if (await act(() => analysisApi.split(analysis.id, r.id, parts))) {
      setMode(null);
      setOpen(new Set(open).add(r.id));
    }
  };
  const remove = async (r: AiRequirement) => {
    const children = byParent.get(r.id)?.length ?? 0;
    const msg = children ? t("analysis.tree.deleteConfirmChildren", { title: r.title, count: children })
      : t("analysis.tree.deleteConfirm", { title: r.title });
    if (!window.confirm(msg)) return;
    await act(() => analysisApi.deleteRequirement(analysis.id, r.id));
  };
  const merge = async () => {
    setError(null);
    try {
      const res = await analysisApi.merge(analysis.id, [...selected], mergeTitle.trim());
      onChange(res.analysis);
      setSelected(new Set());
      setMergeTitle("");
      setOpen(new Set(open).add(res.id));
    } catch (e) {
      setError(e);
    }
  };

  const splitParts = mode?.kind === "split" ? splitByMarks(splitText).length : 0;

  const renderNode = (r: AiRequirement, depth: number, index: number, count: number) => {
    const children = byParent.get(r.id) ?? [];
    const isOpen = open.has(r.id);
    const editing = mode?.id === r.id && mode.kind === "edit";
    const splitting = mode?.id === r.id && mode.kind === "split";
    const source = [r.source_name, r.source_ref].filter(Boolean).join(" · ");
    return (
      <li key={r.id} data-testid={`req-${r.id}`}>
        <div className="flex items-start gap-2 py-1.5 px-2 rounded-lg hover:bg-theme-surface-2"
          style={{ paddingLeft: `${depth * 1.25 + 0.5}rem` }}>
          {canWrite && (
            <input type="checkbox" className="mt-1" checked={selected.has(r.id)}
              aria-label={t("analysis.tree.select", { title: r.title })}
              onChange={() => setSelected(toggle(selected, r.id))} />
          )}
          <button type="button" className="btn-ghost btn-icon !p-0.5 mt-0.5" onClick={() => setOpen(toggle(open, r.id))}
            aria-expanded={isOpen} aria-label={isOpen ? t("analysis.tree.collapse") : t("analysis.tree.expand")}>
            {isOpen ? <ChevronDown className="w-4 h-4" aria-hidden="true" /> : <ChevronRight className="w-4 h-4" aria-hidden="true" />}
          </button>
          <div className="flex-1 min-w-0">
            <p className="text-sm text-theme-text">
              {r.key && <span className="badge mr-1.5">{r.key}</span>}
              <span className="font-medium">{r.title}</span>
              {children.length > 0 && (
                <span className="text-xs text-theme-text-muted ml-1.5">{t("analysis.tree.children", { count: children.length })}</span>
              )}
            </p>
            {source && <p className="text-xs text-theme-text-muted">{source}</p>}
          </div>
          {canWrite && (
            <div className="flex items-center gap-1 shrink-0">
              {onAnalyze && (r.text.trim() || children.length > 0) && (
                <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-accent" onClick={() => onAnalyze(r)}
                  title={t("analysis.tree.analyze")} aria-label={t("analysis.tree.analyzeTitle", { title: r.title })}
                  data-testid={`req-analyze-${r.id}`}><Sparkles className="w-4 h-4" aria-hidden="true" /></button>
              )}
              {onSplitStory && r.text.trim() && (
                <button type="button" className="btn-ghost btn-icon !p-1" onClick={() => onSplitStory(r)}
                  title={t("reviews.split.splitWithAi")} aria-label={t("reviews.split.splitWithAiNamed", { title: r.title })}
                  data-testid={`req-split-story-${r.id}`}><ListTree className="w-4 h-4" aria-hidden="true" /></button>
              )}
              <button type="button" className="btn-ghost btn-icon !p-1" disabled={index === 0}
                onClick={() => void act(() => analysisApi.move(analysis.id, r.id, "up"))}
                title={t("analysis.tree.up")} aria-label={t("analysis.tree.up")}><ArrowUp className="w-4 h-4" aria-hidden="true" /></button>
              <button type="button" className="btn-ghost btn-icon !p-1" disabled={index === count - 1}
                onClick={() => void act(() => analysisApi.move(analysis.id, r.id, "down"))}
                title={t("analysis.tree.down")} aria-label={t("analysis.tree.down")}><ArrowDown className="w-4 h-4" aria-hidden="true" /></button>
              <button type="button" className="btn-ghost btn-icon !p-1" onClick={() => startEdit(r)}
                title={t("analysis.tree.edit")} aria-label={t("analysis.tree.edit")}><Pencil className="w-4 h-4" aria-hidden="true" /></button>
              {children.length === 0 && r.text.trim() && (
                <button type="button" className="btn-ghost btn-icon !p-1" onClick={() => startSplit(r)}
                  title={t("analysis.tree.split")} aria-label={t("analysis.tree.split")}><Scissors className="w-4 h-4" aria-hidden="true" /></button>
              )}
              {children.length > 0 && (
                <button type="button" className="btn-ghost btn-icon !p-1"
                  onClick={() => void act(() => analysisApi.ungroup(analysis.id, r.id))}
                  title={t("analysis.tree.ungroup")} aria-label={t("analysis.tree.ungroup")}><Ungroup className="w-4 h-4" aria-hidden="true" /></button>
              )}
              <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-danger" onClick={() => void remove(r)}
                title={t("analysis.tree.delete")} aria-label={t("analysis.tree.delete")}><Trash2 className="w-4 h-4" aria-hidden="true" /></button>
            </div>
          )}
        </div>

        {isOpen && !editing && !splitting && r.text && (
          <p className="text-sm text-theme-text-secondary whitespace-pre-wrap mb-2 pr-2"
            style={{ paddingLeft: `${depth * 1.25 + 3.5}rem` }} data-testid={`req-text-${r.id}`}>{r.text}</p>
        )}

        {editing && (
          <div className="flex flex-col gap-2 mb-3 pr-2" style={{ paddingLeft: `${depth * 1.25 + 3.5}rem` }} data-testid="req-edit">
            <div className="grid grid-cols-1 md:grid-cols-[1fr_10rem] gap-2">
              <label className="flex flex-col gap-1">
                <span className="field-label">{t("analysis.tree.fields.title")}</span>
                <input className="input" value={form.title} maxLength={300} onChange={(e) => setForm({ ...form, title: e.target.value })} />
              </label>
              <label className="flex flex-col gap-1">
                <span className="field-label">{t("analysis.tree.fields.key")}</span>
                <input className="input" value={form.key} maxLength={100} onChange={(e) => setForm({ ...form, key: e.target.value })} />
              </label>
            </div>
            <label className="flex flex-col gap-1">
              <span className="field-label">{t("analysis.tree.fields.text")}</span>
              <textarea className="input text-sm" rows={8} value={form.text} onChange={(e) => setForm({ ...form, text: e.target.value })} />
            </label>
            <div className="flex gap-2">
              <button type="button" className="btn-primary text-sm" disabled={!form.title.trim()}
                onClick={() => void saveEdit(r)} data-testid="req-edit-save">{t("analysis.save")}</button>
              <button type="button" className="btn-secondary text-sm" onClick={() => setMode(null)}>{t("analysis.cancel")}</button>
            </div>
          </div>
        )}

        {splitting && (
          <div className="flex flex-col gap-2 mb-3 pr-2" style={{ paddingLeft: `${depth * 1.25 + 3.5}rem` }} data-testid="req-split">
            <p className="text-xs text-theme-text-muted">{t("analysis.tree.splitHint", { mark: SPLIT_MARK })}</p>
            <textarea className="input text-sm font-mono" rows={10} value={splitText} data-testid="req-split-text"
              onChange={(e) => setSplitText(e.target.value)} />
            <div className="flex gap-2 flex-wrap items-center">
              <button type="button" className="btn-secondary text-sm" onClick={() => setSplitText(markParagraphs(splitText))}
                data-testid="req-split-paragraphs">{t("analysis.tree.splitParagraphs")}</button>
              <span className="text-xs text-theme-text-muted" data-testid="req-split-count">
                {t("analysis.tree.splitCount", { count: splitParts })}
              </span>
              <span className="flex-1" />
              <button type="button" className="btn-primary text-sm" disabled={splitParts < 2}
                onClick={() => void saveSplit(r)} data-testid="req-split-save">{t("analysis.tree.splitSave")}</button>
              <button type="button" className="btn-secondary text-sm" onClick={() => setMode(null)}>{t("analysis.cancel")}</button>
            </div>
          </div>
        )}

        {isOpen && children.length > 0 && (
          <ul>{children.map((c, i) => renderNode(c, depth + 1, i, children.length))}</ul>
        )}
      </li>
    );
  };

  const roots = byParent.get(null) ?? [];
  const allIds = analysis.requirements.filter((r) => (byParent.get(r.id)?.length ?? 0) > 0).map((r) => r.id);

  return (
    <section className="card bg-theme-surface p-4" aria-labelledby="analysis-tree-title" data-testid="analysis-tree">
      <div className="flex items-center gap-2 mb-2 flex-wrap">
        <h2 id="analysis-tree-title" className="text-base font-semibold text-theme-text">
          {t("analysis.tree.title", { count: analysis.requirements.length })}
        </h2>
        <span className="flex-1" />
        {allIds.length > 0 && (
          <>
            <button type="button" className="btn-secondary text-xs" onClick={() => setOpen(new Set(allIds))}>{t("analysis.tree.expandAll")}</button>
            <button type="button" className="btn-secondary text-xs" onClick={() => setOpen(new Set())}>{t("analysis.tree.collapseAll")}</button>
          </>
        )}
      </div>
      {error && <div role="alert" className="banner banner-warning text-sm mb-3" data-testid="tree-error">{error}</div>}

      {canWrite && selected.size >= 2 && (
        <div className="flex gap-2 items-end flex-wrap mb-3 p-3 rounded-xl border border-theme-border" data-testid="merge-bar">
          <label className="flex flex-col gap-1 flex-1 min-w-[14rem]">
            <span className="field-label">{t("analysis.tree.mergeTitle", { count: selected.size })}</span>
            <input className="input" value={mergeTitle} maxLength={300} data-testid="merge-title"
              placeholder={t("analysis.tree.mergeHint")} onChange={(e) => setMergeTitle(e.target.value)} />
          </label>
          <button type="button" className="btn-primary text-sm" disabled={!mergeTitle.trim()} onClick={() => void merge()}
            data-testid="merge-run"><Combine className="w-4 h-4" aria-hidden="true" />{t("analysis.tree.merge")}</button>
          {onAnalyzeMany && (
            <button type="button" className="btn-secondary text-sm !text-theme-accent" data-testid="analyze-selection"
              onClick={() => onAnalyzeMany(analysis.requirements.filter((r) => selected.has(r.id)))}>
              <Sparkles className="w-4 h-4" aria-hidden="true" />{t("analysis.tree.analyzeSelection", { count: selected.size })}
            </button>
          )}
          <button type="button" className="btn-secondary text-sm" onClick={() => setSelected(new Set())}>{t("analysis.tree.clearSelection")}</button>
        </div>
      )}

      {roots.length === 0 ? (
        <p className="text-sm text-theme-text-muted" data-testid="tree-empty">
          {canWrite ? t("analysis.tree.emptyWriter") : t("analysis.tree.emptyReader")}
        </p>
      ) : (
        <ul>{roots.map((r, i) => renderNode(r, 0, i, roots.length))}</ul>
      )}
    </section>
  );
}
