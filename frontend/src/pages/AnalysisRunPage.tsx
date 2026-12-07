// Ergebnis eines KI-Laufs: links der analysierte Text mit markierten Belegstellen, rechts die Vorschlaege zum
// Annehmen, Ablehnen oder Bearbeiten. Werte-Lauf: Kategorien, Werte, Unterklassen, Baum-Vorschau und
// "Regeln ableiten" sowie Uebernahme ins Projekt; Regel-Lauf: Constraints und Entscheidungstabelle. Waehrend der Lauf arbeitet, wird neu geladen.
import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CircleHelp, GitBranch, MessagesSquare } from "lucide-react";
import { analysisApi, type AiRun, type AiSuggestion } from "../api/client";
import { useAuthStore } from "../store/authStore";
import { useFormattedDate } from "../hooks/useFormattedDate";
import { analysisErrorText, runErrorText } from "../components/analysis/analysisErrors";
import { POLL_MS, RunStatusBadge } from "../components/analysis/RunList";
import RunStartPanel from "../components/analysis/RunStartPanel";
import ValueSuggestions, { groupOf, type SuggestionUpdate } from "../components/analysis/ValueSuggestions";
import RuleSuggestions from "../components/analysis/RuleSuggestions";
import TreePreview from "../components/analysis/TreePreview";
import TransferPanel from "../components/analysis/TransferPanel";
import RunProgress, { formatDuration } from "../components/analysis/RunProgress";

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
  const [deriving, setDeriving] = useState(false);
  const textRef = useRef<HTMLDivElement>(null);

  const load = () => analysisApi.getRun(analysisId, Number(runId)).then(setRun).catch((e) => setError(analysisErrorText(e, t)));
  useEffect(() => { setRun(null); setDeriving(false); setActive(null); void load(); }, [analysisId, runId]); // eslint-disable-line react-hooks/exhaustive-deps

  const running = run?.status === "running";
  useEffect(() => {
    if (!running) return;
    const h = window.setInterval(() => void load(), POLL_MS);
    return () => window.clearInterval(h);
  }, [running]); // eslint-disable-line react-hooks/exhaustive-deps

  const suggestions = run?.suggestions ?? [];
  const isRules = run?.kind === "rules";
  const hasBoundaries = suggestions.some((s) => s.kind === "value" && groupOf(s) === "boundary");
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

  const update = async (s: AiSuggestion, data: SuggestionUpdate) => {
    setError(null);
    try {
      setRun(await analysisApi.updateSuggestion(analysisId, s.id, data));
      return true;
    } catch (e) {
      setError(analysisErrorText(e, t));
      return false;
    }
  };

  return (
    <main className="page !max-w-[96rem]">
      <p className="mb-2 flex gap-4 flex-wrap">
        <Link to={`/analysis/${analysisId}`} className="text-sm text-theme-text-secondary hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />{t("analysis.run.back")}
        </Link>
        {run?.source_run_id != null && (
          <Link to={`/analysis/${analysisId}/runs/${run.source_run_id}`} data-testid="rules-source-link"
            className="text-sm text-theme-text-secondary hover:underline inline-flex items-center gap-1">
            <ArrowLeft className="w-4 h-4" aria-hidden="true" />{t("analysis.rules.backToValues")}
          </Link>
        )}
      </p>
      {error && <div role="alert" className="banner banner-warning text-sm mb-4">{error}</div>}
      {!run ? (
        !error && <p className="text-sm text-theme-text-muted">{t("analysis.loading")}</p>
      ) : (
        <>
          <header className="page-header !items-start">
            <div className="min-w-0">
              <h1 className="page-title text-theme-text">
                {isRules ? t("analysis.rules.pageTitle", { title: run.requirement_title }) : run.requirement_title}
              </h1>
              <p className="text-xs text-theme-text-muted mt-1 flex items-center gap-2 flex-wrap">
                <RunStatusBadge run={run} />
                <span>{[run.provider_name, run.model].filter(Boolean).join(" · ")}</span>
                <span>{t("analysis.createdBy", { user: run.created_by_name ?? "–", date: formatDate(run.created_at) })}</span>
                <span>{t("analysis.run.tokens", { tokens: run.total_tokens })}</span>
              </p>
            </div>
          </header>

          {running && <RunProgress run={run} />}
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
              {isRules && run.context && (
                <details className="mt-3 text-sm" data-testid="rules-context">
                  <summary className="cursor-pointer text-theme-text-secondary">
                    {t("analysis.rules.context", { count: run.context.length })}
                  </summary>
                  <ul className="mt-2 flex flex-col gap-1 text-xs text-theme-text-secondary">
                    {run.context.map((c) => (
                      <li key={c.name}><span className="font-semibold text-theme-text">{c.name}:</span>{" "}
                        {c.values.map((v) => v.children.length ? `${v.name} (${v.children.map((k) => k.name).join(", ")})` : v.name).join(" · ")}
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </section>

            <section className="card bg-theme-surface p-4" aria-labelledby="run-sugg-title" data-testid="run-suggestions">
              <div className="flex items-baseline gap-2 flex-wrap mb-2">
                <h2 id="run-sugg-title" className="text-base font-semibold text-theme-text">
                  {isRules ? t("analysis.rules.suggestions") : t("analysis.run.suggestions")}
                </h2>
                <span className="text-xs text-theme-text-muted" data-testid="run-counts">{t("analysis.run.counts", counts)}</span>
              </div>
              {suggestions.length === 0 ? (
                <p className="text-sm text-theme-text-muted">
                  {running ? t("analysis.run.waiting") : t("analysis.run.noSuggestions")}
                </p>
              ) : (
                <>
                  {canWrite && (
                    <p className="text-xs text-theme-text-muted mb-3">
                      {isRules ? t("analysis.rules.reviewHint") : t("analysis.run.reviewHint")}
                    </p>
                  )}
                  {isRules ? (
                    <RuleSuggestions suggestions={suggestions} canWrite={canWrite} active={active} onActive={focus} onUpdate={update} />
                  ) : (
                    <ValueSuggestions suggestions={suggestions} canWrite={canWrite} active={active} onActive={focus} onUpdate={update} />
                  )}
                </>
              )}
            </section>
          </div>

          {!isRules && run.status === "done" && (
            <section className="card bg-theme-surface p-4 mt-4" aria-labelledby="rules-derive-title" data-testid="rules-derive">
              <h2 id="rules-derive-title" className="text-base font-semibold text-theme-text flex items-center gap-2 mb-1">
                <GitBranch className="w-4 h-4" aria-hidden="true" />{t("analysis.rules.title")}
              </h2>
              <p className="text-xs text-theme-text-muted mb-3">{t("analysis.rules.intro")}</p>
              {canWrite && (deriving ? (
                <RunStartPanel analysisId={analysisId} target={{ kind: "rules", sourceRun: run }} onClose={() => setDeriving(false)} />
              ) : (
                <div className="flex items-center gap-3 flex-wrap mb-3">
                  <button type="button" className="btn-primary text-sm" disabled={!run.accepted_categories}
                    onClick={() => setDeriving(true)} data-testid="rules-derive-start">
                    <GitBranch className="w-4 h-4" aria-hidden="true" />{t("analysis.rules.derive")}
                  </button>
                  <span className="text-xs text-theme-text-muted" data-testid="rules-derive-basis">
                    {run.accepted_categories
                      ? t("analysis.rules.basis", { count: run.accepted_categories })
                      : t("analysis.rules.needAccepted")}
                  </span>
                </div>
              ))}
              {(run.rule_runs ?? []).length > 0 && (
                <ul className="flex flex-col gap-1" data-testid="rules-runs">
                  {(run.rule_runs ?? []).map((r) => (
                    <li key={r.id} className="flex items-center gap-2 text-sm flex-wrap">
                      <Link to={`/analysis/${analysisId}/runs/${r.id}`} className="text-theme-link hover:underline">
                        {t("analysis.rules.runLabel", { date: formatDate(r.created_at) })}
                      </Link>
                      <RunStatusBadge run={r} />
                      {r.status === "done" && (
                        <span className="text-xs text-theme-text-muted">{t("analysis.run.suggestionCount", { count: r.suggestion_count })}</span>
                      )}
                      {r.status === "failed" && r.error_code && (
                        <span className="text-xs text-theme-danger">{runErrorText(r.error_code, t)}</span>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}

          {!isRules && run.status === "done" && (
            <TransferPanel analysisId={analysisId} run={run} canWrite={canWrite} onDone={() => void load()} />
          )}
          {!isRules && run.status === "done" && hasBoundaries && (
            <TransferPanel analysisId={analysisId} run={run} canWrite={canWrite} onDone={() => void load()} group="boundary" />
          )}

          {!isRules && suggestions.length > 0 && <TreePreview title={run.requirement_title} suggestions={suggestions} />}
          {!isRules && hasBoundaries && <TreePreview title={run.requirement_title} suggestions={suggestions} group="boundary" />}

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
                      {s.seconds != null && <>{" · "}{formatDuration(s.seconds)}</>}
                      {s.truncated && <span className="badge !bg-theme-warning-soft !text-theme-text ml-1.5" data-testid={`step-truncated-${s.index}`}>{t("analysis.run.truncated")}</span>}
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
