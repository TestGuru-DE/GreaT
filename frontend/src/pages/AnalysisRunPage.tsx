// Ergebnis eines KI-Laufs in Schritten (Schritt-Leiste oben, Schritt in der URL: ?step=…):
// Werte-Lauf: 1 Pruefen (Text mit Belegstellen links, Vorschlaege rechts), 2 Baum (Knoten an-/abschalten),
// 3 Regeln (Regel-Laeufe starten und oeffnen), 4 Uebernehmen (Aequivalenzklassen und Grenzwerte getrennt).
// Regel-Lauf: Pruefen mit "Weiter zur Uebernahme". Reiter "KI-Dialog" zeigt die Antworten der Agenten lesbar.
// Waehrend der Lauf arbeitet, wird neu geladen.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, CircleHelp, FolderInput, GitBranch, MessagesSquare } from "lucide-react";
import { analysisApi, type AiRun, type AiSuggestion, type AiSuggestionKind, type AiSuggestionStatus } from "../api/client";
import { useAuthStore } from "../store/authStore";
import { useFormattedDate } from "../hooks/useFormattedDate";
import { analysisErrorText, runErrorText } from "../components/analysis/analysisErrors";
import { POLL_MS, RunStatusBadge } from "../components/analysis/RunList";
import RunStartPanel from "../components/analysis/RunStartPanel";
import ValueSuggestions, { groupOf, type SuggestionUpdate } from "../components/analysis/ValueSuggestions";
import RuleSuggestions from "../components/analysis/RuleSuggestions";
import TreePreview from "../components/analysis/TreePreview";
import TransferPanel from "../components/analysis/TransferPanel";
import RunProgress from "../components/analysis/RunProgress";
import StepBar, { type StepItem } from "../components/analysis/StepBar";
import ReviewToolbar from "../components/analysis/ReviewToolbar";
import ReviewStats, { countUnquoted } from "../components/analysis/ReviewStats";
import AgentDialog from "../components/analysis/AgentDialog";
import { useTourStore } from "../store/tourStore";
import { useLatestRequest, usePolling } from "../hooks/useLatestRequest";
import { useErrorText } from "../hooks/useErrorText";

interface Segment { start: number; end: number; ids: number[] }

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

type StepKey = "review" | "tree" | "rules" | "transfer" | "dialog";
const VALUE_STEPS: StepKey[] = ["review", "tree", "rules", "transfer"];

export default function AnalysisRunPage() {
  const { t } = useTranslation();
  const { id, runId } = useParams();
  const analysisId = Number(id);
  const [params, setParams] = useSearchParams();
  const { formatDate } = useFormattedDate({ style: "datetime" });
  const role = useAuthStore((s) => s.user?.role);
  const canWrite = role === "admin" || role === "editor";
  const [run, setRun] = useState<AiRun | null>(null);
  const [error, setError] = useErrorText(analysisErrorText);
  const [active, setActive] = useState<number | null>(null);
  const [deriving, setDeriving] = useState(false);
  const [busy, setBusy] = useState(false);
  const textRef = useRef<HTMLDivElement>(null);

  const latest = useLatestRequest();
  const load = useCallback(() => latest(analysisApi.getRun(analysisId, Number(runId)), setRun, setError),
    [latest, analysisId, runId, setError]);
  // Neuer Lauf (andere Analyse oder Lauf-ID): Ansicht zuruecksetzen und laden
  useEffect(() => { setRun(null); setDeriving(false); setActive(null); void load(); }, [load]);

  const running = run?.status === "running";
  usePolling(running, POLL_MS, load);

  const suggestions = useMemo(() => run?.suggestions ?? [], [run?.suggestions]);
  const isRules = run?.kind === "rules";
  const [useGroup, setUseGroup] = useState(true);
  const [projectGroup, setProjectGroup] = useState("");
  // Projektgruppe mit dem Titel der Anforderung vorbelegen, eine Eingabe aber nie ueberschreiben
  const runTitle = run?.requirement_title;
  useEffect(() => { if (runTitle) setProjectGroup((g) => g || runTitle.slice(0, 200)); }, [runTitle]);
  const hasBoundaries = suggestions.some((s) => s.kind === "value" && groupOf(s) === "boundary");
  // Grenzwerte: je Kategorie mit Grenzwerten ein eigenes Projekt
  const boundaryCats = suggestions.filter((c) => c.kind === "category"
    && suggestions.some((s) => s.parent_id === c.id && s.kind === "value" && groupOf(s) === "boundary"));
  const counts = useMemo(() => {
    const c = { open: 0, accepted: 0, rejected: 0 };
    for (const s of suggestions) c[s.status] += 1;
    return c;
  }, [suggestions]);

  const steps: StepKey[] = isRules ? ["review", "dialog"] : [...VALUE_STEPS, "dialog"];
  const wanted = params.get("step") as StepKey | null;
  const step: StepKey = wanted && steps.includes(wanted) ? wanted : "review";
  const preRules = Number(params.get("rules")) || undefined;
  const go = (k: StepKey) => {
    const next = new URLSearchParams(params);
    if (k === "review") next.delete("step"); else next.set("step", k);
    setParams(next, { replace: true });
    document.querySelector("main")?.scrollIntoView?.({ block: "start" });
  };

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
      if (data.status && data.status !== "open") useTourStore.getState().complete("ai_review");
      return true;
    } catch (e) {
      setError(e);
      return false;
    }
  };

  const review = async (status: AiSuggestionStatus, kinds?: AiSuggestionKind[], onlyQuoted?: boolean) => {
    if (!run) return;
    setError(null);
    setBusy(true);
    try {
      setRun(await analysisApi.reviewSuggestions(analysisId, run.id,
        { status, ...(kinds ? { kinds } : {}), ...(onlyQuoted ? { only_quoted: true } : {}) }));
      if (status !== "open") useTourStore.getState().complete("ai_review");
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const toggleNode = (s: AiSuggestion) => void update(s, { status: s.status === "rejected" ? "accepted" : "rejected" });

  const done = (k: StepKey): boolean => {
    if (!run) return false;
    if (isRules) return k === "review" && counts.open === 0 && suggestions.length > 0;
    if (k === "review") return (run.accepted_categories ?? 0) > 0;
    if (k === "tree") return (run.accepted_categories ?? 0) > 0 && counts.open === 0;
    if (k === "rules") return (run.rule_runs ?? []).some((r) => r.status === "done");
    if (k === "transfer") return (run.transfers ?? []).length > 0;
    return false;
  };
  const stepItems: StepItem<StepKey>[] = steps.map((k) => k === "dialog"
    ? { key: k, label: t("analysis.steps.dialog"), icon: <MessagesSquare className="w-4 h-4" aria-hidden="true" />, badge: run?.steps.length || undefined }
    : { key: k, label: t(isRules ? "analysis.steps.reviewRules" : `analysis.steps.${k}`), number: steps.indexOf(k) + 1, done: done(k) });

  const idx = VALUE_STEPS.indexOf(step);
  const nav = !isRules && idx >= 0 && (
    <div className="flex items-center gap-2 mt-4" data-testid="step-nav">
      {idx > 0 && (
        <button type="button" className="btn-secondary text-sm" onClick={() => go(VALUE_STEPS[idx - 1])} data-testid="step-prev">
          <ArrowLeft className="w-4 h-4" aria-hidden="true" />{t(`analysis.steps.${VALUE_STEPS[idx - 1]}`)}
        </button>
      )}
      <span className="flex-1" />
      {idx < VALUE_STEPS.length - 1 && (
        <button type="button" className="btn-primary text-sm" onClick={() => go(VALUE_STEPS[idx + 1])} data-testid="step-next">
          {t("analysis.steps.next", { step: t(`analysis.steps.${VALUE_STEPS[idx + 1]}`) })}<ArrowRight className="w-4 h-4" aria-hidden="true" />
        </button>
      )}
    </div>
  );

  const doneRuleRuns = (run?.rule_runs ?? []).filter((r) => r.status === "done");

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
          <header className="mb-3">
            <h1 className="page-title text-theme-text">
              {isRules ? t("analysis.rules.pageTitle", { title: run.requirement_title }) : run.requirement_title}
            </h1>
            <p className="text-xs text-theme-text-muted mt-1 flex items-center gap-2 flex-wrap">
              <RunStatusBadge run={run} />
              <span>{[run.provider_name, run.model].filter(Boolean).join(" · ")}</span>
              <span>{t("analysis.createdBy", { user: run.created_by_name ?? "–", date: formatDate(run.created_at) })}</span>
              <span>{t("analysis.run.tokens", { tokens: run.total_tokens })}</span>
              {run.chain_version && <ChainVersionInfo version={run.chain_version} changed={run.chain_changed ?? null} />}
            </p>
          </header>

          {running && <RunProgress run={run} />}
          {run.status === "failed" && (
            <div className="banner banner-danger text-sm mb-4" role="alert" data-testid="run-failed">
              {run.failed_step != null
                ? t("analysis.run.failedStep", { step: run.failed_step + 1, text: runErrorText(run.error_code ?? "", t) })
                : t("analysis.run.failed", { text: runErrorText(run.error_code ?? "", t) })}
            </div>
          )}

          <StepBar items={stepItems} active={step} onSelect={go} label={t("analysis.steps.label")} />

          {step === "review" && (
            <div role="tabpanel" aria-labelledby="step-review" data-testid="panel-review">
              {run.questions.length > 0 && (
                <details className="card bg-theme-surface p-4 mb-4" data-testid="run-questions" open={run.questions.length <= 5}>
                  <summary className="cursor-pointer text-sm font-semibold text-theme-text inline-flex items-center gap-2">
                    <CircleHelp className="w-4 h-4" aria-hidden="true" />{t("analysis.run.questionsCount", { count: run.questions.length })}
                  </summary>
                  <p className="text-xs text-theme-text-muted mt-2 mb-2">{t("analysis.run.questionsHint")}</p>
                  <ul className="list-disc pl-5 text-sm text-theme-text-secondary flex flex-col gap-1">
                    {run.questions.map((q, i) => <li key={i}>{q}</li>)}
                  </ul>
                </details>
              )}

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
                <section className="card bg-theme-surface p-4 lg:sticky lg:top-20" aria-labelledby="run-text-title">
                  <h2 id="run-text-title" className="text-base font-semibold text-theme-text mb-2">{t("analysis.run.text")}</h2>
                  <div ref={textRef} className="text-sm text-theme-text whitespace-pre-wrap leading-relaxed max-h-[calc(100vh-14rem)] overflow-auto"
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

                <section className="card bg-theme-surface p-4 flex flex-col min-h-0 lg:max-h-[calc(100vh-9rem)]" aria-labelledby="run-sugg-title" data-testid="run-suggestions">
                  <div className="flex items-center gap-2 flex-wrap mb-2">
                    <h2 id="run-sugg-title" className="text-base font-semibold text-theme-text">
                      {isRules ? t("analysis.rules.suggestions") : t("analysis.run.suggestions")}
                    </h2>
                    <span className="text-xs text-theme-text-muted" data-testid="run-counts">{t("analysis.run.counts", counts)}</span>
                    <span className="flex-1" />
                    {canWrite && suggestions.length > 0 && !isRules && (
                      <ReviewToolbar busy={busy} unquoted={countUnquoted(suggestions)}
                        onReview={(s, onlyQuoted) => void review(s, undefined, onlyQuoted)} />
                    )}
                  </div>
                  <ReviewStats suggestions={suggestions} />
                  {canWrite && suggestions.length > 0 && (
                    <p className="text-xs text-theme-text-muted mb-3">
                      {isRules ? t("analysis.rules.reviewHint") : t("analysis.run.reviewHint")}
                    </p>
                  )}
                  <div className="lg:overflow-auto min-h-0 -mr-2 pr-2">
                    {suggestions.length === 0 ? (
                      <p className="text-sm text-theme-text-muted">
                        {running ? t("analysis.run.waiting") : t("analysis.run.noSuggestions")}
                      </p>
                    ) : isRules ? (
                      <RuleSuggestions suggestions={suggestions} canWrite={canWrite} active={active} onActive={focus} onUpdate={update}
                        onBulk={(status, kinds, onlyQuoted) => void review(status, kinds, onlyQuoted)} />
                    ) : (
                      <ValueSuggestions suggestions={suggestions} canWrite={canWrite} active={active} onActive={focus} onUpdate={update} />
                    )}
                  </div>
                </section>
              </div>

              {isRules && run.status === "done" && run.source_run_id != null && (
                <section className="card bg-theme-surface p-4 mt-4 flex items-center gap-3 flex-wrap" data-testid="rules-next">
                  <div className="flex-1 min-w-[16rem]">
                    <h2 className="text-base font-semibold text-theme-text">{t("analysis.rules.nextTitle")}</h2>
                    <p className="text-xs text-theme-text-muted">{t("analysis.rules.nextHint")}</p>
                  </div>
                  <Link to={`/analysis/${analysisId}/runs/${run.source_run_id}?step=transfer&rules=${run.id}`}
                    className="btn-primary text-sm" data-testid="rules-to-transfer">
                    <FolderInput className="w-4 h-4" aria-hidden="true" />{t("analysis.rules.toTransfer")}
                  </Link>
                  <Link to={`/analysis/${analysisId}/runs/${run.source_run_id}`} className="btn-secondary text-sm">
                    {t("analysis.rules.backToValues")}
                  </Link>
                </section>
              )}
              {nav}
            </div>
          )}

          {step === "tree" && (
            <div role="tabpanel" aria-labelledby="step-tree" data-testid="panel-tree">
              {suggestions.length === 0 ? (
                <p className="text-sm text-theme-text-muted">{running ? t("analysis.run.waiting") : t("analysis.run.noSuggestions")}</p>
              ) : (
                <>
                  <TreePreview title={run.requirement_title} suggestions={suggestions} onToggle={canWrite ? toggleNode : undefined} />
                  {hasBoundaries && (
                    <TreePreview title={run.requirement_title} suggestions={suggestions} group="boundary"
                      onToggle={canWrite ? toggleNode : undefined} />
                  )}
                </>
              )}
              {nav}
            </div>
          )}

          {step === "rules" && (
            <div role="tabpanel" aria-labelledby="step-rules" data-testid="panel-rules">
              <section className="card bg-theme-surface p-4" aria-labelledby="rules-derive-title" data-testid="rules-derive">
                <h2 id="rules-derive-title" className="text-base font-semibold text-theme-text flex items-center gap-2 mb-1">
                  <GitBranch className="w-4 h-4" aria-hidden="true" />{t("analysis.rules.title")}
                </h2>
                <p className="text-xs text-theme-text-muted mb-3">{t("analysis.rules.intro")}</p>
                {run.status !== "done" ? (
                  <p className="text-sm text-theme-text-muted">{t("analysis.rules.needDone")}</p>
                ) : canWrite && (deriving ? (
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
                  <>
                    <h3 className="text-sm font-semibold text-theme-text mt-2 mb-1">{t("analysis.rules.runsTitle")}</h3>
                    <ul className="flex flex-col divide-y divide-theme-border rounded-lg border border-theme-border" data-testid="rules-runs">
                      {(run.rule_runs ?? []).map((r) => (
                        <li key={r.id} className="flex items-center gap-2 text-sm flex-wrap px-3 py-2">
                          <Link to={`/analysis/${analysisId}/runs/${r.id}`} className="text-theme-link hover:underline font-medium">
                            {t("analysis.rules.runLabel", { date: formatDate(r.created_at) })}
                          </Link>
                          <RunStatusBadge run={r} />
                          {r.status === "done" && (
                            <span className="text-xs text-theme-text-muted">{t("analysis.run.suggestionCount", { count: r.suggestion_count })}</span>
                          )}
                          {r.status === "failed" && r.error_code && (
                            <span className="text-xs text-theme-danger">{runErrorText(r.error_code, t)}</span>
                          )}
                          <span className="flex-1" />
                          {r.status === "done" && (
                            <Link to={`/analysis/${analysisId}/runs/${r.id}`} className="btn-secondary text-xs" data-testid={`rules-review-${r.id}`}>
                              {t("analysis.rules.reviewRun")}
                            </Link>
                          )}
                        </li>
                      ))}
                    </ul>
                    <p className="text-xs text-theme-text-muted mt-2">{t("analysis.rules.flowHint")}</p>
                  </>
                )}
              </section>
              {nav}
            </div>
          )}

          {step === "transfer" && (
            <div role="tabpanel" aria-labelledby="step-transfer" data-testid="panel-transfer">
              {run.status !== "done" ? (
                <p className="text-sm text-theme-text-muted">{t("analysis.rules.needDone")}</p>
              ) : (
                <>
                  {doneRuleRuns.length > 0 && (
                    <p className="banner banner-info text-sm" data-testid="transfer-rules-hint">
                      {t("analysis.transfer.rulesHint", { count: doneRuleRuns.length })}
                    </p>
                  )}
                  {canWrite && (
                    <div className="card bg-theme-surface p-4 mt-4 flex flex-col gap-2" data-testid="transfer-group">
                      <label className="inline-flex items-center gap-2 text-sm font-medium text-theme-text">
                        <input type="checkbox" checked={useGroup} onChange={(e) => setUseGroup(e.target.checked)}
                          data-testid="transfer-group-use" />{t("analysis.transfer.useGroup")}
                      </label>
                      {useGroup && (
                        <input className="input text-sm max-w-md" value={projectGroup} maxLength={200}
                          aria-label={t("analysis.transfer.groupName")} data-testid="transfer-group-name"
                          onChange={(e) => setProjectGroup(e.target.value)} />
                      )}
                      <p className="text-xs text-theme-text-muted">{t("analysis.transfer.groupHint")}</p>
                    </div>
                  )}
                  <TransferPanel analysisId={analysisId} run={run} canWrite={canWrite} onDone={() => void load()}
                    projectGroup={useGroup ? projectGroup : undefined}
                    initialRulesRunId={preRules ?? (doneRuleRuns.length === 1 ? doneRuleRuns[0].id : undefined)} />
                  {hasBoundaries && (
                    <section className="card bg-theme-surface p-4 mt-4" aria-labelledby="transfer-boundary-title" data-testid="transfer-boundary">
                      <h2 id="transfer-boundary-title" className="text-base font-semibold text-theme-text flex items-center gap-2 mb-1">
                        <FolderInput className="w-4 h-4" aria-hidden="true" />{t("analysis.transfer.titleBoundary")}
                      </h2>
                      <p className="text-xs text-theme-text-muted mb-3">{t("analysis.transfer.introBoundary")}</p>
                      <div className="flex flex-col gap-3">
                        {boundaryCats.map((c) => (
                          <TransferPanel key={c.id} analysisId={analysisId} run={run} canWrite={canWrite} onDone={() => void load()}
                            group="boundary" category={c} projectGroup={useGroup ? projectGroup : undefined} />
                        ))}
                      </div>
                    </section>
                  )}
                  {doneRuleRuns.length > 0 && (
                    <TransferPanel analysisId={analysisId} run={run} canWrite={canWrite} onDone={() => void load()}
                      group="dt" projectGroup={useGroup ? projectGroup : undefined}
                      initialRulesRunId={preRules ?? doneRuleRuns[0].id} />
                  )}
                </>
              )}
              {nav}
            </div>
          )}

          {step === "dialog" && (
            <div role="tabpanel" aria-labelledby="step-dialog" data-testid="panel-dialog">
              <AgentDialog steps={run.steps} />
            </div>
          )}
        </>
      )}
    </main>
  );
}

/** Welche Agenten-Kette den Lauf erzeugt hat; Hinweis, wenn sie seitdem geändert wurde. */
function ChainVersionInfo({ version, changed }: { version: string; changed: boolean | null }) {
  const { t } = useTranslation();
  const [kind, hash] = version.split(":");
  const label = t(kind === "custom" ? "analysis.run.chainCustom" : "analysis.run.chainStandard", { hash: hash ?? "" });
  return (
    <span data-testid="run-chain-version" title={t("analysis.run.chainTitle")}>
      {label}
      {changed && (
        <span className="ml-1 text-theme-warning" data-testid="run-chain-changed">
          {t("analysis.run.chainChanged")}
        </span>
      )}
    </span>
  );
}
