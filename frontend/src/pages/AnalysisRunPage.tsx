// Ergebnis eines KI-Laufs: links der analysierte Text mit markierten Belegstellen, rechts die Vorschlaege
// (Kategorien und Werte) zum Annehmen, Ablehnen oder Bearbeiten. Waehrend der Lauf arbeitet, wird neu geladen.
import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Check, CircleHelp, MessagesSquare, Pencil, RotateCcw, TriangleAlert, X } from "lucide-react";
import {
  analysisApi, type AiRun, type AiSuggestion, type AiSuggestionStatus, type AiValueKind,
} from "../api/client";
import { useAuthStore } from "../store/authStore";
import { useFormattedDate } from "../hooks/useFormattedDate";
import { analysisErrorText, runErrorText } from "../components/analysis/analysisErrors";
import { POLL_MS, RunStatusBadge } from "../components/analysis/RunList";

const VALUE_KINDS: AiValueKind[] = ["valid", "invalid", "boundary"];

export interface Segment { start: number; end: number; ids: number[] }

function covers(r: { start: number; end: number }, start: number, end: number): boolean {
  return r.start <= start && end <= r.end;
}

/** Text an allen Grenzen der Belegstellen in Abschnitte zerlegen; je Abschnitt die Vorschlaege, die ihn belegen. */
export function segments(text: string, ranges: { id: number; start: number; end: number }[]): Segment[] {
  const valid = ranges.filter((r) => r.start >= 0 && r.end > r.start && r.end <= text.length);
  const cuts = new Set<number>([0, text.length]);
  for (const r of valid) { cuts.add(r.start); cuts.add(r.end); }
  const points = [...cuts].sort((a, b) => a - b);
  const out: Segment[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const start = points[i], end = points[i + 1];
    out.push({ start, end, ids: valid.filter((r) => covers(r, start, end)).map((r) => r.id) });
  }
  return out;
}

function kindClass(kind: AiValueKind | null): string {
  if (kind === "invalid") return "badge !bg-theme-danger-soft !text-theme-text";
  if (kind === "boundary") return "badge !bg-theme-warning-soft !text-theme-text";
  return "badge !bg-theme-success-soft !text-theme-text";
}

export default function AnalysisRunPage() {
  const { t } = useTranslation();
  const { id, runId } = useParams();
  const analysisId = Number(id);
  const { formatDate } = useFormattedDate({ style: "datetime" });
  const role = useAuthStore((s) => s.user?.role);
  const canWrite = role === "admin" || role === "editor";
  const [run, setRun] = useState<AiRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState<number | null>(null);
  const [editing, setEditing] = useState<{ id: number; name: string; kind: AiValueKind | null } | null>(null);
  const textRef = useRef<HTMLDivElement>(null);

  const load = () => analysisApi.getRun(analysisId, Number(runId)).then(setRun).catch((e) => setError(analysisErrorText(e, t)));
  useEffect(() => { void load(); }, [analysisId, runId]); // eslint-disable-line react-hooks/exhaustive-deps

  const running = run?.status === "running";
  useEffect(() => {
    if (!running) return;
    const h = window.setInterval(() => void load(), POLL_MS);
    return () => window.clearInterval(h);
  }, [running]); // eslint-disable-line react-hooks/exhaustive-deps

  const suggestions = run?.suggestions ?? [];
  const categories = suggestions.filter((s) => s.kind === "category");
  const valuesOf = (catId: number) => suggestions.filter((s) => s.parent_id === catId);
  const counts = useMemo(() => {
    const c = { open: 0, accepted: 0, rejected: 0 };
    for (const s of suggestions) c[s.status] += 1;
    return c;
  }, [suggestions]);

  const segs = useMemo(() => segments(run?.input_text ?? "", suggestions
    .filter((s) => s.status !== "rejected" && s.quote_start != null && s.quote_end != null)
    .map((s) => ({ id: s.id, start: s.quote_start as number, end: s.quote_end as number }))), [run?.input_text, suggestions]);

  const focus = (s: AiSuggestion) => {
    setActive(s.id);
    if (s.quote_start == null) return;
    textRef.current?.querySelector(`[data-ids~="${s.id}"]`)?.scrollIntoView?.({ behavior: "smooth", block: "nearest" });
  };

  const update = async (s: AiSuggestion, data: { status?: AiSuggestionStatus; name?: string; value_kind?: AiValueKind }) => {
    setError(null);
    try {
      setRun(await analysisApi.updateSuggestion(analysisId, s.id, data));
      return true;
    } catch (e) {
      setError(analysisErrorText(e, t));
      return false;
    }
  };
  const saveEdit = async (s: AiSuggestion) => {
    if (!editing) return;
    const data: { name?: string; value_kind?: AiValueKind } = { name: editing.name.trim() };
    if (s.kind === "value" && editing.kind) data.value_kind = editing.kind;
    if (await update(s, data)) setEditing(null);
  };

  const sourceInfo = (s: AiSuggestion) => {
    if (!s.source_quote) return <span className="text-xs text-theme-text-muted">{t("analysis.run.noSource")}</span>;
    if (s.quote_start == null) {
      return (
        <span className="text-xs text-theme-danger inline-flex items-center gap-1" data-testid={`sugg-missing-${s.id}`}
          title={s.source_quote}>
          <TriangleAlert className="w-3.5 h-3.5" aria-hidden="true" />{t("analysis.run.sourceMissing", { quote: s.source_quote })}
        </span>
      );
    }
    return <span className="text-xs text-theme-text-muted italic">„{s.source_quote}“</span>;
  };

  const renderSuggestion = (s: AiSuggestion) => {
    const isEditing = editing?.id === s.id;
    const isCat = s.kind === "category";
    const statusCls = s.status === "accepted" ? "border-theme-success-border bg-theme-success-soft"
      : s.status === "rejected" ? "border-theme-border opacity-60" : "border-theme-border";
    return (
      <div key={s.id} data-testid={`sugg-${s.id}`} data-status={s.status}
        className={`rounded-lg border px-2.5 py-1.5 ${statusCls} ${active === s.id ? "ring-2 ring-theme-accent" : ""}`}
        onMouseEnter={() => setActive(s.id)} onFocus={() => setActive(s.id)}>
        {isEditing ? (
          <div className="flex gap-2 flex-wrap items-center">
            <input className="input text-sm flex-1 min-w-[10rem]" value={editing.name} maxLength={300} autoFocus
              aria-label={t("analysis.run.name")} data-testid="sugg-edit-name"
              onChange={(e) => setEditing({ ...editing, name: e.target.value })}
              onKeyDown={(e) => { if (e.key === "Enter") void saveEdit(s); if (e.key === "Escape") setEditing(null); }} />
            {!isCat && (
              <select className="input text-sm w-auto" value={editing.kind ?? "valid"} aria-label={t("analysis.run.kind")}
                data-testid="sugg-edit-kind" onChange={(e) => setEditing({ ...editing, kind: e.target.value as AiValueKind })}>
                {VALUE_KINDS.map((k) => <option key={k} value={k}>{t(`analysis.run.kinds.${k}`)}</option>)}
              </select>
            )}
            <button type="button" className="btn-primary text-xs" disabled={!editing.name.trim()} onClick={() => void saveEdit(s)}
              data-testid="sugg-edit-save">{t("analysis.save")}</button>
            <button type="button" className="btn-secondary text-xs" onClick={() => setEditing(null)}>{t("analysis.cancel")}</button>
          </div>
        ) : (
          <div className="flex items-start gap-2">
            <button type="button" className="flex-1 min-w-0 text-left" onClick={() => focus(s)}>
              <span className={`text-sm text-theme-text ${isCat ? "font-semibold" : ""} ${s.status === "rejected" ? "line-through" : ""}`}>
                {s.name}
              </span>
              {!isCat && <span className={`${kindClass(s.value_kind)} ml-1.5`}>{t(`analysis.run.kinds.${s.value_kind ?? "valid"}`)}</span>}
              {s.edited && <span className="badge ml-1.5">{t("analysis.run.edited")}</span>}
              <span className="block">{sourceInfo(s)}</span>
            </button>
            {canWrite && (
              <div className="flex items-center gap-0.5 shrink-0">
                {s.status !== "accepted" && (
                  <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-success" onClick={() => void update(s, { status: "accepted" })}
                    title={t("analysis.run.accept")} aria-label={t("analysis.run.acceptName", { name: s.name })}
                    data-testid={`sugg-accept-${s.id}`}><Check className="w-4 h-4" aria-hidden="true" /></button>
                )}
                {s.status !== "rejected" && (
                  <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-danger" onClick={() => void update(s, { status: "rejected" })}
                    title={t("analysis.run.reject")} aria-label={t("analysis.run.rejectName", { name: s.name })}
                    data-testid={`sugg-reject-${s.id}`}><X className="w-4 h-4" aria-hidden="true" /></button>
                )}
                {s.status !== "open" && (
                  <button type="button" className="btn-ghost btn-icon !p-1" onClick={() => void update(s, { status: "open" })}
                    title={t("analysis.run.reopen")} aria-label={t("analysis.run.reopenName", { name: s.name })}
                    data-testid={`sugg-reopen-${s.id}`}><RotateCcw className="w-4 h-4" aria-hidden="true" /></button>
                )}
                <button type="button" className="btn-ghost btn-icon !p-1"
                  onClick={() => setEditing({ id: s.id, name: s.name, kind: s.value_kind })}
                  title={t("analysis.run.edit")} aria-label={t("analysis.run.editName", { name: s.name })}
                  data-testid={`sugg-edit-${s.id}`}><Pencil className="w-4 h-4" aria-hidden="true" /></button>
              </div>
            )}
          </div>
        )}
      </div>
    );
  };

  return (
    <main className="page !max-w-[96rem]">
      <p className="mb-2">
        <Link to={`/analysis/${analysisId}`} className="text-sm text-theme-text-secondary hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />{t("analysis.run.back")}
        </Link>
      </p>
      {error && <div role="alert" className="banner banner-warning text-sm mb-4">{error}</div>}
      {!run ? (
        !error && <p className="text-sm text-theme-text-muted">{t("analysis.loading")}</p>
      ) : (
        <>
          <header className="page-header !items-start">
            <div className="min-w-0">
              <h1 className="page-title text-theme-text">{run.requirement_title}</h1>
              <p className="text-xs text-theme-text-muted mt-1 flex items-center gap-2 flex-wrap">
                <RunStatusBadge run={run} />
                <span>{[run.provider_name, run.model].filter(Boolean).join(" · ")}</span>
                <span>{t("analysis.createdBy", { user: run.created_by_name ?? "–", date: formatDate(run.created_at) })}</span>
                <span>{t("analysis.run.tokens", { tokens: run.total_tokens })}</span>
              </p>
            </div>
          </header>

          {running && (
            <div className="banner banner-info text-sm mb-4" role="status" data-testid="run-progress">
              {t("analysis.run.progress", { done: run.steps_done, total: run.step_count })}
            </div>
          )}
          {run.status === "failed" && (
            <div className="banner banner-danger text-sm mb-4" role="alert" data-testid="run-failed">
              {run.failed_step != null
                ? t("analysis.run.failedStep", { step: run.failed_step + 1, text: runErrorText(run.error_code ?? "", t) })
                : t("analysis.run.failed", { text: runErrorText(run.error_code ?? "", t) })}
            </div>
          )}

          {run.questions.length > 0 && (
            <section className="card bg-theme-surface p-4 mb-4" aria-labelledby="run-questions-title" data-testid="run-questions">
              <h2 id="run-questions-title" className="text-base font-semibold text-theme-text flex items-center gap-2 mb-1">
                <CircleHelp className="w-4 h-4" aria-hidden="true" />{t("analysis.run.questions")}
              </h2>
              <p className="text-xs text-theme-text-muted mb-2">{t("analysis.run.questionsHint")}</p>
              <ul className="list-disc pl-5 text-sm text-theme-text-secondary flex flex-col gap-1">
                {run.questions.map((q, i) => <li key={i}>{q}</li>)}
              </ul>
            </section>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
            <section className="card bg-theme-surface p-4 lg:sticky lg:top-4" aria-labelledby="run-text-title">
              <h2 id="run-text-title" className="text-base font-semibold text-theme-text mb-2">{t("analysis.run.text")}</h2>
              <div ref={textRef} className="text-sm text-theme-text whitespace-pre-wrap leading-relaxed max-h-[70vh] overflow-auto"
                data-testid="run-text">
                {segs.map((seg) => {
                  const part = run.input_text.slice(seg.start, seg.end);
                  if (!seg.ids.length) return <span key={seg.start}>{part}</span>;
                  const hot = active != null && seg.ids.includes(active);
                  return (
                    <mark key={seg.start} data-ids={seg.ids.join(" ")}
                      className={`rounded-sm text-theme-text ${hot ? "bg-theme-warning-soft outline outline-2 outline-theme-warning-border" : "bg-theme-accent-soft"}`}>
                      {part}
                    </mark>
                  );
                })}
              </div>
            </section>

            <section className="card bg-theme-surface p-4" aria-labelledby="run-sugg-title" data-testid="run-suggestions">
              <div className="flex items-baseline gap-2 flex-wrap mb-2">
                <h2 id="run-sugg-title" className="text-base font-semibold text-theme-text">{t("analysis.run.suggestions")}</h2>
                <span className="text-xs text-theme-text-muted" data-testid="run-counts">
                  {t("analysis.run.counts", counts)}
                </span>
              </div>
              {categories.length === 0 ? (
                <p className="text-sm text-theme-text-muted">
                  {running ? t("analysis.run.waiting") : t("analysis.run.noSuggestions")}
                </p>
              ) : (
                <>
                  {canWrite && <p className="text-xs text-theme-text-muted mb-3">{t("analysis.run.reviewHint")}</p>}
                  <ul className="flex flex-col gap-3">
                    {categories.map((c) => (
                      <li key={c.id} className="flex flex-col gap-1.5">
                        {renderSuggestion(c)}
                        <ul className="flex flex-col gap-1.5 pl-5">
                          {valuesOf(c.id).map((v) => <li key={v.id}>{renderSuggestion(v)}</li>)}
                        </ul>
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </section>
          </div>

          {run.steps.length > 0 && (
            <details className="card bg-theme-surface p-4 mt-4" data-testid="run-dialog">
              <summary className="cursor-pointer text-base font-semibold text-theme-text inline-flex items-center gap-2">
                <MessagesSquare className="w-4 h-4" aria-hidden="true" />{t("analysis.run.dialog", { count: run.steps.length })}
              </summary>
              <ol className="mt-3 flex flex-col gap-3">
                {run.steps.map((s) => (
                  <li key={s.index} className="rounded-lg border border-theme-border p-3">
                    <p className="text-xs text-theme-text-muted mb-1">
                      {s.index + 1}. {s.name || t(`ai.chain.roles.${s.role}`)} · {s.provider_name} · {s.model}
                      {" · "}{t("analysis.run.tokens", { tokens: s.input_tokens + s.output_tokens })}
                    </p>
                    <pre className="text-xs text-theme-text whitespace-pre-wrap font-mono max-h-80 overflow-auto">{s.output}</pre>
                  </li>
                ))}
              </ol>
            </details>
          )}
        </>
      )}
    </main>
  );
}
