// Story-Splitting: Ausgangs-Story, Zerlegen starten, Ergebnis mit INVEST vorher, Empfehlung und Baum der Teil-Stories.
// Teil-Stories pruefen (annehmen/ablehnen), bearbeiten, ergaenzen, verschieben und loeschen (Admin/Editor).
import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams, useSearchParams } from "react-router-dom";
import {
  AlertTriangle, ArrowDown, ArrowLeft, ArrowUp, IndentDecrease, IndentIncrease, MessagesSquare, Pencil, Plus,
  Scissors, Trash2,
} from "lucide-react";
import {
  SPLIT_PATTERNS, splitsApi, type AiRejectReason, type AiSuggestionStatus, type ReviewLanguage, type SplitPattern,
  type StorySplit, type StorySplitNode, type StorySplitRun,
} from "../api/client";
import { useAuthStore } from "../store/authStore";
import { useFormattedDate } from "../hooks/useFormattedDate";
import { useTourStore } from "../store/tourStore";
import { runErrorText } from "../components/analysis/analysisErrors";
import { POLL_MS } from "../components/analysis/RunList";
import RunProgress from "../components/analysis/RunProgress";
import ReviewButtons, { statusFrame } from "../components/analysis/ReviewButtons";
import ReviewToolbar from "../components/analysis/ReviewToolbar";
import ReviewStats from "../components/analysis/ReviewStats";
import AgentDialog from "../components/analysis/AgentDialog";
import ReviewRunStart from "../components/review/ReviewRunStart";
import { reviewErrorText } from "../components/review/reviewErrors";
import { INVEST, RatingBar, ReviewRunBadge } from "../components/review/ReviewRunParts";
import { InvestChips, PatternBadge, PatternPicker } from "../components/review/SplitParts";
import SplitUse from "../components/review/SplitUse";
import { useLatestRequest, usePolling } from "../hooks/useLatestRequest";
import { useErrorText } from "../hooks/useErrorText";

type NodeForm = { title: string; text: string; pattern: SplitPattern };
const EMPTY_FORM: NodeForm = { title: "", text: "", pattern: "other" };

function NodeEditor({ value, onSave, onCancel, busy, testid }: {
  value: NodeForm; onSave: (v: NodeForm) => void; onCancel: () => void; busy: boolean; testid: string;
}) {
  const { t } = useTranslation();
  const [form, setForm] = useState(value);
  return (
    <form className="flex flex-col gap-2" data-testid={testid}
      onSubmit={(e) => { e.preventDefault(); if (form.title.trim()) onSave({ ...form, title: form.title.trim() }); }}>
      <div className="grid gap-2 md:grid-cols-[1fr_auto]">
        <label className="flex flex-col gap-1">
          <span className="field-label">{t("reviews.split.node.title")}</span>
          <input className="input text-sm" value={form.title} maxLength={300} required autoFocus data-testid={`${testid}-title`}
            onChange={(e) => setForm({ ...form, title: e.target.value })} />
        </label>
        <label className="flex flex-col gap-1">
          <span className="field-label">{t("reviews.split.node.pattern")}</span>
          <select className="input text-sm" value={form.pattern} data-testid={`${testid}-pattern`}
            onChange={(e) => setForm({ ...form, pattern: e.target.value as SplitPattern })}>
            {[...SPLIT_PATTERNS, "other" as const].map((p) => (
              <option key={p} value={p}>{t(`reviews.split.patterns.${p}.label`)}</option>
            ))}
          </select>
        </label>
      </div>
      <label className="flex flex-col gap-1">
        <span className="field-label">{t("reviews.split.node.text")}</span>
        <textarea className="input text-sm min-h-[5rem]" value={form.text} maxLength={4000} data-testid={`${testid}-text`}
          onChange={(e) => setForm({ ...form, text: e.target.value })} />
      </label>
      <div className="flex gap-2">
        <button type="button" className="btn-secondary text-xs" onClick={onCancel}>{t("reviews.cancel")}</button>
        <button type="submit" className="btn-primary text-xs" disabled={busy || !form.title.trim()} data-testid={`${testid}-save`}>
          {t("reviews.save")}
        </button>
      </div>
    </form>
  );
}

export default function SplitDetailPage() {
  const { t } = useTranslation();
  const { id } = useParams();
  const splitId = Number(id);
  const [params, setParams] = useSearchParams();
  const { formatDate } = useFormattedDate({ style: "datetime" });
  const role = useAuthStore((s) => s.user?.role);
  const canWrite = role === "admin" || role === "editor";
  const [split, setSplit] = useState<StorySplit | null>(null);
  const [run, setRun] = useState<StorySplitRun | null>(null);
  const [error, setError] = useErrorText(reviewErrorText);
  const [busy, setBusy] = useState(false);
  const [starting, setStarting] = useState(false);
  const [editingStory, setEditingStory] = useState<{ title: string; text: string; language: ReviewLanguage; patterns: SplitPattern[] } | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [adding, setAdding] = useState<{ parentId: number | null } | null>(null);

  // Erst wenn die Zerlegung zur aktuellen ID geladen ist, gilt ihr neuester Lauf (sonst fragte ein Wechsel den Lauf der alten an)
  const runId = Number(params.get("run")) || (split?.id === splitId ? split.runs?.[0]?.id : null) || null;

  const latestSplit = useLatestRequest();
  const latestRun = useLatestRequest();
  const loadSplit = useCallback(() => latestSplit(splitsApi.get(splitId), setSplit, setError), [latestSplit, splitId, setError]);
  const loadRun = useCallback((rid: number) => latestRun(splitsApi.getRun(splitId, rid), setRun, setError),
    [latestRun, splitId, setError]);
  useEffect(() => { setSplit(null); setRun(null); void loadSplit(); }, [loadSplit]);
  useEffect(() => { if (runId) void loadRun(runId); else setRun(null); }, [runId, loadRun]);

  const pending = !!split?.running || run?.status === "running" || run?.status === "queued";
  usePolling(pending, POLL_MS, () => Promise.all([loadSplit(), runId ? loadRun(runId) : undefined]));

  const nodes = useMemo(() => run?.nodes ?? [], [run?.nodes]);
  const level1 = useMemo(() => nodes.filter((n) => n.parent_id == null).sort((a, b) => a.position - b.position), [nodes]);
  const childrenOf = (nid: number) => nodes.filter((n) => n.parent_id === nid).sort((a, b) => a.position - b.position);
  const refOf = useMemo(() => new Map(nodes.map((n) => [n.id, n.ref])), [nodes]);

  const splitReviewed = (status: AiSuggestionStatus) => { if (status !== "open") useTourStore.getState().complete("story_split"); };
  const act = async (action: () => Promise<StorySplitRun>) => {
    setError(null);
    setBusy(true);
    try {
      setRun(await action());
      return true;
    } catch (e) {
      setError(e);
      return false;
    } finally {
      setBusy(false);
    }
  };

  const saveStory = async () => {
    if (!editingStory) return;
    setError(null);
    try {
      setSplit(await splitsApi.update(splitId, editingStory));
      setEditingStory(null);
    } catch (e) {
      setError(e);
    }
  };

  const startRun = async (providerId: number, ack: boolean) => {
    const r = await splitsApi.startRun(splitId, { provider_id: providerId, privacy_ack: ack });
    setStarting(false);
    setParams({ run: String(r.id) });
    await loadSplit();
  };

  const removeRun = async () => {
    if (!run || !window.confirm(t("reviews.split.deleteRunConfirm"))) return;
    setError(null);
    try {
      await splitsApi.removeRun(splitId, run.id);
      setParams({});
      setRun(null);
      await loadSplit();
    } catch (e) {
      setError(e);
    }
  };

  const move = (n: StorySplitNode, parentId: number | null, position: number) =>
    void act(() => splitsApi.moveNode(splitId, n.id, { parent_id: parentId, position }));
  const removeNode = (n: StorySplitNode) => {
    if (!window.confirm(t("reviews.split.node.deleteConfirm", { title: n.title }))) return;
    void act(() => splitsApi.removeNode(splitId, n.id));
  };

  const renderNode = (n: StorySplitNode, siblings: StorySplitNode[], index: number) => {
    const kids = n.parent_id == null ? childrenOf(n.id) : [];
    const prev = siblings[index - 1];
    const parent = n.parent_id != null ? nodes.find((x) => x.id === n.parent_id) : undefined;
    const deps = n.depends_on.map((d) => refOf.get(d)).filter(Boolean);
    const writable = canWrite && run?.status === "done";
    return (
      <li key={n.id} className="space-y-2">
        <div className={`rounded-lg border p-3 ${statusFrame(n.status)}`} data-testid={`split-node-${n.id}`}>
          {editing === n.id ? (
            <NodeEditor value={{ title: n.title, text: n.text, pattern: n.pattern }} busy={busy} testid={`split-node-edit-${n.id}`}
              onCancel={() => setEditing(null)}
              onSave={(v) => void act(() => splitsApi.updateNode(splitId, n.id, v)).then((ok) => ok && setEditing(null))} />
          ) : (
            <div className="flex items-start gap-2">
              <div className="flex-1 min-w-0 space-y-1">
                <p className="flex flex-wrap items-center gap-1.5 text-xs">
                  <span className="badge font-mono">{n.ref}</span>
                  <PatternBadge pattern={n.pattern} />
                  {n.origin === "user" && <span className="badge" data-testid={`split-node-user-${n.id}`}>{t("reviews.split.node.own")}</span>}
                  <InvestChips ratings={n.ratings} />
                </p>
                <p className="text-sm font-medium text-theme-text">{n.title}</p>
                {n.text && <p className="text-sm text-theme-text-secondary whitespace-pre-wrap">{n.text}</p>}
                {n.rationale && (
                  <p className="text-xs text-theme-text-muted" data-testid={`split-node-rationale-${n.id}`}>
                    <span className="font-medium">{t("reviews.split.node.rationale")}: </span>{n.rationale}
                  </p>
                )}
                {deps.length > 0 && (
                  <p className="text-xs text-theme-text-muted" data-testid={`split-node-deps-${n.id}`}>
                    {t("reviews.split.node.dependsOn", { refs: deps.join(", ") })}
                  </p>
                )}
              </div>
              {writable && (
                <div className="flex flex-col items-end gap-1 shrink-0">
                  <ReviewButtons s={n} label={n.title} onEdit={() => { setAdding(null); setEditing(n.id); }}
                    onStatus={(status: AiSuggestionStatus) => void act(() => splitsApi.updateNode(splitId, n.id, { status })).then((ok) => ok && splitReviewed(status))}
                    onReason={(reason: AiRejectReason | "", note: string) =>
                      void act(() => splitsApi.updateNode(splitId, n.id, { reject_reason: reason, reject_note: note }))} />
                  <div className="flex items-center gap-0.5">
                    <button type="button" className="btn-ghost btn-icon !p-1" disabled={busy || index === 0}
                      onClick={() => move(n, n.parent_id, index - 1)} data-testid={`split-node-up-${n.id}`}
                      title={t("reviews.split.node.up")} aria-label={t("reviews.split.node.upNamed", { title: n.title })}>
                      <ArrowUp className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <button type="button" className="btn-ghost btn-icon !p-1" disabled={busy || index === siblings.length - 1}
                      onClick={() => move(n, n.parent_id, index + 1)} data-testid={`split-node-down-${n.id}`}
                      title={t("reviews.split.node.down")} aria-label={t("reviews.split.node.downNamed", { title: n.title })}>
                      <ArrowDown className="w-4 h-4" aria-hidden="true" />
                    </button>
                    {n.parent_id == null ? (
                      <button type="button" className="btn-ghost btn-icon !p-1" disabled={busy || !prev || kids.length > 0}
                        onClick={() => prev && move(n, prev.id, 1000)} data-testid={`split-node-indent-${n.id}`}
                        title={t("reviews.split.node.indent")} aria-label={t("reviews.split.node.indentNamed", { title: n.title })}>
                        <IndentIncrease className="w-4 h-4" aria-hidden="true" />
                      </button>
                    ) : (
                      <button type="button" className="btn-ghost btn-icon !p-1" disabled={busy}
                        onClick={() => move(n, null, (parent?.position ?? 0) + 1)} data-testid={`split-node-outdent-${n.id}`}
                        title={t("reviews.split.node.outdent")} aria-label={t("reviews.split.node.outdentNamed", { title: n.title })}>
                        <IndentDecrease className="w-4 h-4" aria-hidden="true" />
                      </button>
                    )}
                    {n.parent_id == null && (
                      <button type="button" className="btn-ghost btn-icon !p-1" disabled={busy}
                        onClick={() => { setEditing(null); setAdding({ parentId: n.id }); }} data-testid={`split-node-add-${n.id}`}
                        title={t("reviews.split.node.addChild")} aria-label={t("reviews.split.node.addChildNamed", { title: n.title })}>
                        <Plus className="w-4 h-4" aria-hidden="true" />
                      </button>
                    )}
                    <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-danger" disabled={busy}
                      onClick={() => removeNode(n)} data-testid={`split-node-delete-${n.id}`}
                      title={t("reviews.split.node.delete")} aria-label={t("reviews.split.node.deleteNamed", { title: n.title })}>
                      <Trash2 className="w-4 h-4" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
        {(kids.length > 0 || adding?.parentId === n.id) && (
          <ol className="ml-6 space-y-2 border-l border-theme-border pl-3" aria-label={t("reviews.split.node.childrenOf", { title: n.title })}>
            {kids.map((k, i) => renderNode(k, kids, i))}
            {adding?.parentId === n.id && run && (
              <li className="rounded-lg border border-dashed border-theme-border p-3">
                <NodeEditor value={EMPTY_FORM} busy={busy} testid="split-node-new" onCancel={() => setAdding(null)}
                  onSave={(v) => void act(() => splitsApi.addNode(splitId, run.id, { ...v, parent_id: n.id })).then((ok) => ok && setAdding(null))} />
              </li>
            )}
          </ol>
        )}
      </li>
    );
  };

  const label = (k: string) => t(`reviews.criteria.${k}.label`, { defaultValue: k });
  const backLink = split?.source_kind === "review_item" && split.source_review_id ? `/reviews/${split.source_review_id}`
    : split?.source_kind === "requirement" && split.source_analysis_id ? `/analysis/${split.source_analysis_id}` : null;

  return (
    <main className="page">
      <p className="mb-2">
        <Link to="/reviews?tab=split" className="text-sm text-theme-text-secondary hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />{t("reviews.split.back")}
        </Link>
      </p>
      {error && <div role="alert" className="banner banner-warning text-sm mb-4">{error}</div>}
      {!split ? (
        !error && <p className="text-sm text-theme-text-muted">{t("reviews.loading")}</p>
      ) : (
        <>
          <header className="page-header">
            <h1 className="page-title text-theme-text flex items-center gap-2">
              <Scissors className="w-6 h-6" aria-hidden="true" />{split.title}
            </h1>
          </header>
          <p className="text-xs text-theme-text-muted mb-4" data-testid="split-meta">
            {split.source_kind === "text" ? t("reviews.split.source.text") : (
              <>
                {t(`reviews.split.source.${split.source_kind}`, { label: split.source_label ?? "–" })}
                {backLink && <> · <Link to={backLink} className="hover:underline" data-testid="split-source-link">{t("reviews.split.openSource")}</Link></>}
              </>
            )}
            {" · "}{t(`reviews.languages.${split.language}`)}
            {split.created_by_name ? ` · ${split.created_by_name}` : ""}
          </p>

          <section className="card bg-theme-surface p-4 mb-4" aria-labelledby="split-story-title" data-testid="split-story">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <h2 id="split-story-title" className="text-base font-semibold text-theme-text flex-1">{t("reviews.split.story")}</h2>
              {canWrite && !editingStory && (
                <>
                  <button type="button" className="btn-secondary text-sm" disabled={split.running} data-testid="split-story-edit"
                    onClick={() => setEditingStory({ title: split.title, text: split.text, language: split.language, patterns: split.patterns })}>
                    <Pencil className="w-4 h-4" aria-hidden="true" />{t("reviews.split.editStory")}
                  </button>
                  <button type="button" className="btn-primary text-sm" disabled={split.running || starting} data-testid="split-start"
                    onClick={() => setStarting(true)}>
                    <Scissors className="w-4 h-4" aria-hidden="true" />{t("reviews.split.start")}
                  </button>
                </>
              )}
            </div>
            {editingStory ? (
              <form className="flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); void saveStory(); }} data-testid="split-story-form">
                <div className="flex flex-wrap gap-3 items-end">
                  <label className="flex flex-col gap-1 flex-1 min-w-[16rem]">
                    <span className="field-label">{t("reviews.split.titleLabel")}</span>
                    <input className="input" value={editingStory.title} maxLength={300}
                      onChange={(e) => setEditingStory({ ...editingStory, title: e.target.value })} />
                  </label>
                  <label className="flex flex-col gap-1">
                    <span className="field-label">{t("reviews.language")}</span>
                    <select className="input" value={editingStory.language}
                      onChange={(e) => setEditingStory({ ...editingStory, language: e.target.value as ReviewLanguage })}>
                      <option value="de">{t("reviews.languages.de")}</option>
                      <option value="en">{t("reviews.languages.en")}</option>
                    </select>
                  </label>
                </div>
                <label className="flex flex-col gap-1">
                  <span className="field-label">{t("reviews.split.storyLabel")}</span>
                  <textarea className="input min-h-[8rem]" value={editingStory.text} maxLength={20000} required data-testid="split-story-text"
                    onChange={(e) => setEditingStory({ ...editingStory, text: e.target.value })} />
                </label>
                <PatternPicker value={editingStory.patterns} onChange={(patterns) => setEditingStory({ ...editingStory, patterns })} />
                <div className="flex gap-2">
                  <button type="button" className="btn-secondary text-sm" onClick={() => setEditingStory(null)}>{t("reviews.cancel")}</button>
                  <button type="submit" className="btn-primary text-sm" disabled={!editingStory.text.trim()} data-testid="split-story-save">
                    {t("reviews.save")}
                  </button>
                </div>
              </form>
            ) : (
              <>
                <p className="text-sm text-theme-text whitespace-pre-wrap leading-relaxed" data-testid="split-story-text-view">{split.text}</p>
                <p className="text-xs text-theme-text-muted mt-2" data-testid="split-story-patterns">
                  {split.patterns.length
                    ? t("reviews.split.givenPatterns", { list: split.patterns.map((p) => t(`reviews.split.patterns.${p}.label`)).join(", ") })
                    : t("reviews.split.aiChooses")}
                </p>
              </>
            )}
          </section>

          {starting && (
            <ReviewRunStart label={split.title} title={t("reviews.split.startTitle", { title: split.title })}
              hint={t("reviews.split.startHint")} startLabel={t("reviews.split.start")} start={startRun}
              onClose={() => setStarting(false)} />
          )}

          {(split.runs?.length ?? 0) === 0 ? (
            <p className="text-sm text-theme-text-muted" data-testid="split-no-run">{t("reviews.split.noRun")}</p>
          ) : run && (
            <>
              <div className="flex flex-wrap items-center gap-2 mb-3 text-xs text-theme-text-muted" data-testid="split-run-meta">
                <ReviewRunBadge run={run} />
                {(split.runs?.length ?? 0) > 1 ? (
                  <select className="input text-xs !py-1" value={run.id} aria-label={t("reviews.split.runSelect")} data-testid="split-run-select"
                    onChange={(e) => setParams({ run: e.target.value })}>
                    {split.runs?.map((r) => (
                      <option key={r.id} value={r.id}>
                        {[r.created_at ? formatDate(r.created_at) : `#${r.id}`, r.provider_name, t(`reviews.ai.status.${r.status}`)].join(" · ")}
                      </option>
                    ))}
                  </select>
                ) : (
                  <span>{[run.provider_name, run.model, run.created_by_name, run.created_at ? formatDate(run.created_at) : null].filter(Boolean).join(" · ")}</span>
                )}
                <span>{t("analysis.run.tokens", { tokens: run.total_tokens })}</span>
                {canWrite && run.status !== "running" && run.status !== "queued" && (
                  <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-danger" onClick={() => void removeRun()}
                    data-testid="split-run-delete" title={t("reviews.split.deleteRun")} aria-label={t("reviews.split.deleteRun")}>
                    <Trash2 className="w-4 h-4" aria-hidden="true" />
                  </button>
                )}
              </div>

              {run.status === "queued" && <p className="banner text-sm mb-4" role="status">{t("reviews.ai.queuedHint")}</p>}
              {run.status === "running" && <RunProgress run={{ ...run, created_at: run.started_at ?? run.created_at ?? "" }} />}
              {run.status === "failed" && (
                <div role="alert" className="banner banner-warning text-sm mb-4" data-testid="split-run-failed">
                  {run.failed_step != null
                    ? t("reviews.ai.failedAt", { step: run.failed_step + 1, text: runErrorText(run.error_code ?? "", t) })
                    : runErrorText(run.error_code ?? "", t)}
                </div>
              )}
              {run.chain_changed && (
                <p className="text-xs text-theme-text-muted mb-4 flex items-center gap-1.5" data-testid="split-run-chain-changed">
                  <AlertTriangle className="w-3.5 h-3.5 text-theme-warning" aria-hidden="true" />{t("reviews.split.chainChanged")}
                </p>
              )}

              {run.status === "done" && (
                <div className="grid gap-4 xl:grid-cols-[minmax(20rem,1fr)_minmax(0,2fr)] items-start mb-4">
                  <section className="card bg-theme-surface p-4" aria-labelledby="split-assessment-title" data-testid="split-assessment">
                    <h2 id="split-assessment-title" className="text-base font-semibold text-theme-text mb-2">{t("reviews.split.assessment")}</h2>
                    {run.split_needed != null && (
                      <p className={`banner text-sm mb-2 ${run.split_needed ? "banner-warning" : ""}`} data-testid="split-recommendation">
                        {run.split_needed ? t("reviews.split.recommendSplit") : t("reviews.split.recommendKeep")}
                      </p>
                    )}
                    {run.assessment && <p className="text-sm text-theme-text-secondary mb-2">{run.assessment}</p>}
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-theme-text-muted mb-1.5">{t("reviews.split.investBefore")}</h3>
                    <ul className="space-y-1">
                      {INVEST.map((k) => (
                        <li key={k} title={t(`reviews.criteria.${k}.hint`, { defaultValue: "" })}>
                          <RatingBar label={label(k)} value={run.ratings[k] ?? null} testid={`split-rating-${k}`} />
                        </li>
                      ))}
                    </ul>
                    {run.summary && <p className="text-sm text-theme-text-secondary mt-3" data-testid="split-summary">{run.summary}</p>}
                  </section>

                  <section className="card bg-theme-surface p-4" aria-labelledby="split-tree-title" data-testid="split-tree">
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <h2 id="split-tree-title" className="text-base font-semibold text-theme-text flex-1">
                        {t("reviews.split.parts", { count: nodes.length })}
                      </h2>
                      {canWrite && nodes.length > 0 && (
                        <ReviewToolbar busy={busy} testid="split-nodes-all"
                          onReview={(status) => void act(() => splitsApi.reviewNodes(splitId, run.id, { status, only_open: status !== "open" })).then((ok) => ok && splitReviewed(status))} />
                      )}
                    </div>
                    <p className="text-xs text-theme-text-muted mb-2">{t("reviews.split.partsHint")}</p>
                    <ReviewStats suggestions={nodes} />
                    {nodes.length === 0 && !adding ? (
                      <p className="text-sm text-theme-text-muted" data-testid="split-tree-empty">{t("reviews.split.noParts")}</p>
                    ) : (
                      <ol className="space-y-2">
                        {level1.map((n, i) => renderNode(n, level1, i))}
                      </ol>
                    )}
                    {canWrite && (
                      adding?.parentId === null ? (
                        <div className="rounded-lg border border-dashed border-theme-border p-3 mt-2">
                          <NodeEditor value={EMPTY_FORM} busy={busy} testid="split-node-new" onCancel={() => setAdding(null)}
                            onSave={(v) => void act(() => splitsApi.addNode(splitId, run.id, { ...v, parent_id: null })).then((ok) => ok && setAdding(null))} />
                        </div>
                      ) : (
                        <button type="button" className="btn-secondary text-sm mt-2" data-testid="split-add-story"
                          onClick={() => { setEditing(null); setAdding({ parentId: null }); }}>
                          <Plus className="w-4 h-4" aria-hidden="true" />{t("reviews.split.addStory")}
                        </button>
                      )
                    )}
                  </section>
                </div>
              )}
              {run.status === "done" && <SplitUse splitId={splitId} splitTitle={split.title} run={run} canWrite={canWrite} />}

              {run.steps.length > 0 && (
                <details className="card bg-theme-surface p-4" data-testid="split-run-dialog">
                  <summary className="cursor-pointer font-semibold text-theme-text inline-flex items-center gap-2">
                    <MessagesSquare className="w-4 h-4" aria-hidden="true" />{t("reviews.ai.dialog")}
                  </summary>
                  <div className="mt-3"><AgentDialog steps={run.steps} /></div>
                </details>
              )}
            </>
          )}
        </>
      )}
    </main>
  );
}
