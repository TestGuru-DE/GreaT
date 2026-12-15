// Ergebnis eines KI-Reviews: Bewertung je Kriterium, Befunde mit Zitat und Vorschlag pruefen, Dialog der Agenten.
// Angenommene Befunde gehen in den Bericht; der Anforderungstext bleibt unveraendert.
import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { AlertTriangle, ArrowLeft, ClipboardCheck, MessagesSquare } from "lucide-react";
import {
  reviewsApi, type AiRejectReason, type AiSuggestionStatus, type ReviewFinding, type ReviewRun,
} from "../api/client";
import { useAuthStore } from "../store/authStore";
import { useFormattedDate } from "../hooks/useFormattedDate";
import { runErrorText } from "../components/analysis/analysisErrors";
import { POLL_MS } from "../components/analysis/RunList";
import RunProgress from "../components/analysis/RunProgress";
import ReviewButtons, { statusFrame } from "../components/analysis/ReviewButtons";
import ReviewToolbar from "../components/analysis/ReviewToolbar";
import ReviewStats from "../components/analysis/ReviewStats";
import AgentDialog from "../components/analysis/AgentDialog";
import { reviewErrorText } from "../components/review/reviewErrors";
import ListSuggestions from "../components/review/ListSuggestions";
import { RatingBar, ReviewRunBadge, SeverityBadge, INVEST } from "../components/review/ReviewRunParts";
import { segments } from "./AnalysisRunPage";
import { useTourStore } from "../store/tourStore";

export default function ReviewRunPage() {
  const { t } = useTranslation();
  const { id, runId } = useParams();
  const reviewId = Number(id);
  const { formatDate } = useFormattedDate({ style: "datetime" });
  const role = useAuthStore((s) => s.user?.role);
  const canWrite = role === "admin" || role === "editor";
  const [run, setRun] = useState<ReviewRun | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const textRef = useRef<HTMLDivElement>(null);

  const load = () => reviewsApi.getRun(reviewId, Number(runId)).then(setRun).catch((e) => setError(reviewErrorText(e, t)));
  useEffect(() => { setRun(null); setActive(null); void load(); }, [reviewId, runId]); // eslint-disable-line react-hooks/exhaustive-deps

  const pending = run?.status === "running" || run?.status === "queued";
  useEffect(() => {
    if (!pending) return;
    const h = window.setInterval(() => void load(), POLL_MS);
    return () => window.clearInterval(h);
  }, [pending]); // eslint-disable-line react-hooks/exhaustive-deps

  const findings = useMemo(() => run?.findings ?? [], [run?.findings]);
  const segs = useMemo(() => segments(run?.input_text ?? "", findings
    .filter((f) => f.status !== "rejected" && f.quote_start != null && f.quote_end != null)
    .map((f) => ({ id: f.id, start: f.quote_start as number, end: f.quote_end as number }))), [run?.input_text, findings]);

  const act = async (action: () => Promise<ReviewRun>) => {
    setError(null);
    setBusy(true);
    try {
      setRun(await action());
      return true;
    } catch (e) {
      setError(reviewErrorText(e, t));
      return false;
    } finally {
      setBusy(false);
    }
  };
  const reviewed = (status: AiSuggestionStatus) => (ok: boolean) => {
    if (ok && status !== "open") useTourStore.getState().complete("review_ai");
  };
  const setStatus = (f: ReviewFinding, status: AiSuggestionStatus) =>
    void act(() => reviewsApi.updateFinding(reviewId, f.id, { status })).then(reviewed(status));
  const setReason = (f: ReviewFinding, reason: AiRejectReason | "", note: string) =>
    void act(() => reviewsApi.updateFinding(reviewId, f.id, { reject_reason: reason, reject_note: note }));
  const reviewAll = (status: AiSuggestionStatus, onlyQuoted?: boolean) =>
    void act(() => reviewsApi.reviewFindings(reviewId, Number(runId), { status, only_open: status !== "open", only_quoted: onlyQuoted })).then(reviewed(status));

  const focus = (f: ReviewFinding) => {
    setActive(f.id);
    if (f.quote_start == null) return;
    textRef.current?.querySelector(`[data-ids~="${f.id}"]`)?.scrollIntoView?.({ behavior: "smooth", block: "nearest" });
  };
  const label = (key: string) => t(`reviews.criteria.${key}.label`, { defaultValue: key });
  const unquoted = findings.filter((f) => f.status !== "accepted" && f.quote_start == null).length;

  return (
    <main className="page">
      <p className="mb-2">
        <Link to={`/reviews/${reviewId}`} className="text-sm text-theme-text-secondary hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />{t("reviews.ai.backToReview")}
        </Link>
      </p>
      {error && <div role="alert" className="banner banner-warning text-sm mb-4">{error}</div>}
      {!run ? (
        !error && <p className="text-sm text-theme-text-muted">{t("reviews.loading")}</p>
      ) : (
        <>
          <header className="page-header">
            <h1 className="page-title text-theme-text flex items-center gap-2">
              <ClipboardCheck className="w-6 h-6" aria-hidden="true" />{run.item_title}
            </h1>
          </header>
          <p className="text-xs text-theme-text-muted mb-4 flex flex-wrap items-center gap-2" data-testid="review-run-meta">
            <ReviewRunBadge run={run} />
            <span className="badge">{t(`reviews.items.types.${run.item_type}`)}</span>
            <span>{[run.provider_name, run.model, run.created_by_name, run.created_at ? formatDate(run.created_at) : null,
              t("analysis.run.tokens", { tokens: run.total_tokens })].filter(Boolean).join(" · ")}</span>
          </p>

          {run.status === "queued" && (
            <p className="banner text-sm mb-4" role="status" data-testid="review-run-queued">{t("reviews.ai.queuedHint")}</p>
          )}
          {run.status === "running" && (
            <RunProgress run={{ ...run, created_at: run.started_at ?? run.created_at ?? "" }} />
          )}
          {run.status === "failed" && (
            <div role="alert" className="banner banner-warning text-sm mb-4" data-testid="review-run-failed">
              {run.failed_step != null
                ? t("reviews.ai.failedAt", { step: run.failed_step + 1, text: runErrorText(run.error_code ?? "", t) })
                : runErrorText(run.error_code ?? "", t)}
            </div>
          )}
          {run.chain_changed && (
            <p className="text-xs text-theme-text-muted mb-4 flex items-center gap-1.5" data-testid="review-run-chain-changed">
              <AlertTriangle className="w-3.5 h-3.5 text-theme-warning" aria-hidden="true" />{t("reviews.ai.chainChanged")}
            </p>
          )}

          {run.status === "done" && (
            <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)] items-start mb-4">
              <div className="space-y-4">
                <section className="card bg-theme-surface p-4" aria-labelledby="review-ratings-title" data-testid="review-ratings">
                  <h2 id="review-ratings-title" className="text-base font-semibold text-theme-text mb-1">{t("reviews.ai.ratings")}</h2>
                  {run.summary && <p className="text-sm text-theme-text-secondary mb-3" data-testid="review-run-summary">{run.summary}</p>}
                  <p className="text-xs text-theme-text-muted mb-2">{t("reviews.ai.ratingsHint")}</p>
                  {(["iso", "invest"] as const).map((group) => {
                    const keys = run.criteria.filter((k) => (group === "invest") === INVEST.includes(k));
                    if (!keys.length) return null;
                    return (
                      <div key={group} className="mb-3 last:mb-0">
                        <h3 className="text-xs font-semibold uppercase tracking-wide text-theme-text-muted mb-1.5">{t(`reviews.ai.groups.${group}`)}</h3>
                        <ul className="space-y-1">
                          {keys.map((k) => (
                            <li key={k} title={t(`reviews.criteria.${k}.hint`, { defaultValue: "" })}>
                              <RatingBar label={label(k)} value={run.ratings[k] ?? null} testid={`rating-${k}`} />
                            </li>
                          ))}
                        </ul>
                      </div>
                    );
                  })}
                </section>
                <section className="card bg-theme-surface p-4" aria-labelledby="review-text-title">
                  <h2 id="review-text-title" className="text-base font-semibold text-theme-text mb-2">{t("reviews.ai.text")}</h2>
                  <div ref={textRef} className="text-sm text-theme-text whitespace-pre-wrap leading-relaxed" data-testid="review-run-text">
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
              </div>

              <section className="card bg-theme-surface p-4" aria-labelledby="review-findings-title" data-testid="review-findings">
                <div className="flex flex-wrap items-center gap-2 mb-1">
                  <h2 id="review-findings-title" className="text-base font-semibold text-theme-text flex-1">
                    {t("reviews.ai.findings", { count: findings.length })}
                  </h2>
                  {canWrite && findings.length > 0 && (
                    <ReviewToolbar onReview={reviewAll} busy={busy} unquoted={unquoted} testid="findings-all" />
                  )}
                </div>
                <p className="text-xs text-theme-text-muted mb-2">{t("reviews.ai.findingsHint")}</p>
                <ReviewStats suggestions={findings} />
                {findings.length === 0 ? (
                  <p className="text-sm text-theme-text-muted" data-testid="review-findings-empty">{t("reviews.ai.noFindings")}</p>
                ) : (
                  <ol className="space-y-2">
                    {findings.map((f) => (
                      <li key={f.id} className={`rounded-lg border p-3 ${statusFrame(f.status)} ${active === f.id ? "ring-2 ring-theme-accent" : ""}`}
                        data-testid={`finding-${f.id}`} onClick={() => focus(f)}>
                        <div className="flex items-start gap-2">
                          <div className="flex-1 min-w-0 space-y-1">
                            <p className="flex flex-wrap items-center gap-1.5 text-xs">
                              <SeverityBadge severity={f.severity} />
                              <span className="badge" title={t(`reviews.criteria.${f.criterion}.hint`, { defaultValue: "" })}>{label(f.criterion)}</span>
                            </p>
                            {/* Knopf macht den Befund per Tastatur auswaehlbar; der Klick erreicht das onClick des Listeneintrags */}
                            <p className="text-sm text-theme-text">
                              <button type="button" aria-pressed={active === f.id}
                                className="text-left rounded hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-theme-accent">
                                {f.issue}
                              </button>
                            </p>
                            {f.suggestion && (
                              <p className="text-sm text-theme-text-secondary" data-testid={`finding-suggestion-${f.id}`}>
                                <span className="font-medium">{t("reviews.ai.suggestion")}: </span>{f.suggestion}
                              </p>
                            )}
                            {f.source_quote && (
                              <p className="text-xs text-theme-text-muted">
                                „{f.source_quote}“
                                {f.quote_start == null && (
                                  <span className="ml-1.5 inline-flex items-center gap-1 text-theme-text" data-testid={`finding-unquoted-${f.id}`}>
                                    <AlertTriangle className="w-3.5 h-3.5 text-theme-warning" aria-hidden="true" />{t("reviews.ai.quoteMissing")}
                                  </span>
                                )}
                              </p>
                            )}
                          </div>
                          {canWrite && (
                            <div onClick={(e) => e.stopPropagation()}>
                              <ReviewButtons s={f} label={f.issue.slice(0, 60)} onStatus={(s) => setStatus(f, s)}
                                onReason={(r, n) => setReason(f, r, n)} />
                            </div>
                          )}
                        </div>
                      </li>
                    ))}
                  </ol>
                )}
              </section>
            </div>
          )}

          {run.status === "done" && run.list_suggestions.length > 0 && (
            <ListSuggestions items={run.list_suggestions} canWrite={canWrite} busy={busy}
              onDecide={(index, action, term, hint) =>
                void act(() => reviewsApi.decideListSuggestion(reviewId, run.id, index, { action, term, hint }))} />
          )}

          {run.steps.length > 0 && (
            <details className="card bg-theme-surface p-4" data-testid="review-run-dialog">
              <summary className="cursor-pointer font-semibold text-theme-text inline-flex items-center gap-2">
                <MessagesSquare className="w-4 h-4" aria-hidden="true" />{t("reviews.ai.dialog")}
              </summary>
              <div className="mt-3"><AgentDialog steps={run.steps} /></div>
            </details>
          )}
        </>
      )}
    </main>
  );
}
