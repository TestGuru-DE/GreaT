// Uebernahme der angenommenen Vorschlaege eines Werte-Laufs in ein bestehendes oder neues Projekt, je Gruppe:
// Aequivalenzklassen (fachliche Kombinationen, wahlweise mit den Constraints eines Regel-Laufs), Grenzwerte
// (je Wertebereich ein eigenes Projekt) oder Entscheidungstabelle eines Regel-Laufs (eigenes Projekt mit
// Bedingungen, Regelzeilen und Constraints E/O/I/R/M). Vor dem Uebernehmen zeigt eine Vorschau (dry_run), was passiert.
import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";
import { Link } from "react-router-dom";
import { FolderInput, Table2 } from "lucide-react";
import { analysisApi, projectsApi, type AiRun, type AiSuggestion, type AiTransferInput, type AiTransferResult, type AiTransferGroup } from "../../api/client";
import type { Project } from "../../types";
import { useFormattedDate } from "../../hooks/useFormattedDate";
import { useTourStore } from "../../store/tourStore";
import { analysisErrorText } from "./analysisErrors";
import { useErrorText } from "../../hooks/useErrorText";

type Target = "existing" | "new";

const COUNT_KEYS = ["categories_created", "categories_reused", "values_created", "values_reused", "constraints_created",
  "constraints_skipped", "roles_set", "dt_rows_added", "dt_rows_skipped", "dt_constraints_created",
  "dt_constraints_skipped"] as const;

/** Hinweis der Uebernahme ("code:detail") als Text. */
export function transferWarningText(w: string, t: TFunction): string {
  const i = w.indexOf(":");
  const code = i < 0 ? w : w.slice(0, i);
  return t(`analysis.transfer.warnings.${code}`, { name: i < 0 ? "" : w.slice(i + 1), defaultValue: w });
}

function Summary({ result }: { result: AiTransferResult }) {
  const { t } = useTranslation();
  const items = COUNT_KEYS.filter((k) => (result[k] ?? 0) > 0);
  return (
    <div className="text-sm text-theme-text-secondary flex flex-col gap-1">
      {items.length === 0 ? <p>{t("analysis.transfer.nothing")}</p> : (
        <ul className="list-disc pl-5">
          {items.map((k) => <li key={k} data-testid={`transfer-count-${k}`}>{t(`analysis.transfer.counts.${k}`, { count: result[k] })}</li>)}
        </ul>
      )}
      {result.warnings.length > 0 && (
        <ul className="list-disc pl-5 text-theme-warning" data-testid="transfer-warnings">
          {result.warnings.map((w, i) => <li key={i}>{transferWarningText(w, t)}</li>)}
        </ul>
      )}
    </div>
  );
}

interface Props {
  analysisId: number;
  run: AiRun;
  canWrite: boolean;
  onDone: () => void;
  group?: AiTransferGroup;
  /** Regel-Lauf, der beim Oeffnen vorausgewaehlt wird (z. B. nach "Weiter zur Uebernahme"). */
  initialRulesRunId?: number;
  /** Grenzwerte: die Kategorie, deren Wertebereich ein eigenes Projekt wird. */
  category?: AiSuggestion;
  /** Name der Projektgruppe, in die das Projekt kommt (leer: keine Gruppe). */
  projectGroup?: string;
}

/** Zahl der angenommenen Grenzwerte einer angenommenen Kategorie. */
function acceptedBoundaries(run: AiRun, categoryId: number): number {
  const cat = run.suggestions.find((s) => s.id === categoryId);
  if (!cat || cat.status !== "accepted") return 0;
  return run.suggestions.filter((s) => s.parent_id === categoryId && s.kind === "value" && s.status === "accepted"
    && (s.value_group === "boundary" || (!s.value_group && s.value_kind === "boundary"))).length;
}

export default function TransferPanel({ analysisId, run, canWrite, onDone, group = "ec", initialRulesRunId, category,
  projectGroup }: Props) {
  const { t } = useTranslation();
  const ec = group === "ec";
  const dt = group === "dt";
  const card = ec || dt;
  const tid = (x: string) => (ec ? `transfer-${x}` : dt ? `transfer-dt-${x}` : `transfer-boundary-${category?.id ?? 0}-${x}`);
  const ruleRuns = (run.rule_runs ?? []).filter((r) => r.status === "done");
  const available = ec ? (run.accepted_categories ?? 0) : dt ? ruleRuns.length
    : category ? acceptedBoundaries(run, category.id) : 0;
  const { formatDate } = useFormattedDate({ style: "datetime" });
  const [open, setOpen] = useState(false);
  const [projects, setProjects] = useState<Project[]>([]);
  const [target, setTarget] = useState<Target>("existing");
  const [projectId, setProjectId] = useState<number | "">("");
  const [newName, setNewName] = useState(
    (ec ? run.requirement_title
      : dt ? t("analysis.transfer.dtProjectName", { title: run.requirement_title })
        : t("analysis.transfer.boundaryProjectName", { title: run.requirement_title, category: category?.name ?? "" })).slice(0, 200));
  const [rulesRunId, setRulesRunId] = useState<number | "">(initialRulesRunId ?? (dt && ruleRuns.length ? ruleRuns[0].id : ""));
  const [withConstraints, setWithConstraints] = useState(true);
  const [preview, setPreview] = useState<AiTransferResult | null>(null);
  const [done, setDone] = useState<AiTransferResult | null>(null);
  const [error, setError] = useErrorText(analysisErrorText);
  const [busy, setBusy] = useState(false);

  const transfers = run.transfers ?? [];

  useEffect(() => {
    if (!open) return;
    projectsApi.list().then((list) => {
      const active = list.filter((p) => !p.archived_at);
      setProjects(active);
      if (!active.length) setTarget("new");
    }).catch(() => setProjects([]));
  }, [open]);

  const categoryId = category?.id;
  const payload = useCallback((dry: boolean): AiTransferInput | null => {
    const base = {
      group,
      category_id: group === "boundary" ? categoryId : undefined,
      project_group: projectGroup?.trim() || undefined,
      rules_run_id: rulesRunId === "" || !card ? undefined : rulesRunId,
      include_constraints: withConstraints,
      // Die Entscheidungstabelle ist ein eigenes Projekt; nur aeltere Regel-Laeufe haengen sie noch an
      include_decision_table: true,
      dry_run: dry,
    };
    if (target === "existing") return projectId === "" ? null : { ...base, project_id: projectId };
    return newName.trim() ? { ...base, new_project_name: newName.trim() } : null;
  }, [group, categoryId, projectGroup, rulesRunId, card, withConstraints, target, projectId, newName]);

  // Vorschau bei jeder Aenderung der Auswahl (kurz verzoegert, damit Tippen nicht jedes Mal fragt)
  useEffect(() => {
    if (!open || done) return;
    const data = payload(true);
    setPreview(null);
    setError(null);
    if (!data || (dt && data.rules_run_id === undefined)) return;
    const h = window.setTimeout(() => {
      analysisApi.transfer(analysisId, run.id, data).then(setPreview).catch((e) => setError(e));
    }, 300);
    return () => window.clearTimeout(h);
  }, [open, done, payload, dt, analysisId, run.id, setError]);

  const submit = async () => {
    const data = payload(false);
    if (!data) return;
    setBusy(true);
    setError(null);
    try {
      setDone(await analysisApi.transfer(analysisId, run.id, data));
      useTourStore.getState().complete("ai_transfer");
      onDone();
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const close = () => { setOpen(false); setDone(null); setPreview(null); setError(null); };

  return (
    <section className={card ? "card bg-theme-surface p-4 mt-4" : "rounded-lg border border-theme-border p-3"} aria-labelledby={tid("title")}
      data-testid={ec ? "transfer" : dt ? "transfer-dt" : `transfer-boundary-${category?.id ?? 0}`}>
      {card ? (
        <>
          <h2 id={tid("title")} className="text-base font-semibold text-theme-text flex items-center gap-2 mb-1">
            {dt ? <Table2 className="w-4 h-4" aria-hidden="true" /> : <FolderInput className="w-4 h-4" aria-hidden="true" />}
            {t(dt ? "analysis.transfer.titleDt" : "analysis.transfer.title")}
          </h2>
          <p className="text-xs text-theme-text-muted mb-3">{t(dt ? "analysis.transfer.introDt" : "analysis.transfer.intro")}</p>
        </>
      ) : (
        <h3 id={tid("title")} className="text-sm font-semibold text-theme-text mb-2">
          {t("analysis.transfer.boundaryCategory", { name: category?.name ?? "", count: available })}
        </h3>
      )}

      {ec && transfers.length > 0 && (
        <ul className="flex flex-col gap-1 mb-3" data-testid="transfer-list">
          {transfers.map((x) => (
            <li key={x.project_id} className="text-sm flex items-center gap-2 flex-wrap">
              <Link to={`/projects/${x.project_id}`} className="text-theme-link hover:underline">{x.project_name}</Link>
              <span className="text-xs text-theme-text-muted">
                {t("analysis.transfer.listItem", { count: x.elements, date: x.last_at ? formatDate(x.last_at) : "–" })}
              </span>
            </li>
          ))}
        </ul>
      )}

      {canWrite && !open && (
        <div className="flex items-center gap-3 flex-wrap">
          <button type="button" className="btn-primary text-sm" disabled={!available}
            onClick={() => setOpen(true)} data-testid={tid("open")}>
            <FolderInput className="w-4 h-4" aria-hidden="true" />{t("analysis.transfer.open")}
          </button>
          {!available && <span className="text-xs text-theme-text-muted">
            {t(ec ? "analysis.rules.needAccepted" : dt ? "analysis.transfer.needRulesRun" : "analysis.transfer.needBoundaries")}</span>}
        </div>
      )}

      {canWrite && open && (
        <div className="rounded-lg border border-theme-border p-3 flex flex-col gap-3" data-testid={tid("form")}>
          {done ? (
            <div role="status" className="flex flex-col gap-2" data-testid={tid("done")}>
              <p className="banner banner-success text-sm">
                {t("analysis.transfer.done", { name: done.project_name })}{" "}
                {done.project_group && <>{t("analysis.transfer.doneGroup", { group: done.project_group })}{" "}</>}
                <Link to={`/projects/${done.project_id}`} className="underline font-medium" data-testid={tid("done-link")}>
                  {t("analysis.transfer.toProject")}
                </Link>
              </p>
              <Summary result={done} />
              <div><button type="button" className="btn-secondary text-sm" onClick={close}>{t("analysis.transfer.close")}</button></div>
            </div>
          ) : (
            <>
              <fieldset className="flex flex-col gap-2">
                <legend className="text-sm font-medium text-theme-text mb-1">{t("analysis.transfer.target")}</legend>
                <div className="segmented w-fit" role="radiogroup" aria-label={t("analysis.transfer.target")}>
                  <button type="button" role="radio" aria-checked={target === "existing"} disabled={!projects.length}
                    className={target === "existing" ? "is-active" : ""} onClick={() => setTarget("existing")}
                    data-testid={tid("target-existing")}>{t("analysis.transfer.existing")}</button>
                  <button type="button" role="radio" aria-checked={target === "new"}
                    className={target === "new" ? "is-active" : ""} onClick={() => setTarget("new")}
                    data-testid={tid("target-new")}>{t("analysis.transfer.new")}</button>
                </div>
                {target === "existing" ? (
                  <select className="input text-sm max-w-md" value={projectId} aria-label={t("analysis.transfer.project")}
                    data-testid={tid("project")}
                    onChange={(e) => setProjectId(e.target.value === "" ? "" : Number(e.target.value))}>
                    <option value="">{t("analysis.transfer.chooseProject")}</option>
                    {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                  </select>
                ) : (
                  <input className="input text-sm max-w-md" value={newName} maxLength={200}
                    aria-label={t("analysis.transfer.newName")} data-testid={tid("new-name")}
                    onChange={(e) => setNewName(e.target.value)} />
                )}
              </fieldset>

              {card && <fieldset className="flex flex-col gap-2">
                <legend className="text-sm font-medium text-theme-text mb-1">
                  {t(dt ? "analysis.transfer.rulesRunDt" : "analysis.transfer.rules")}
                </legend>
                <select className="input text-sm max-w-md" value={rulesRunId}
                  aria-label={t(dt ? "analysis.transfer.rulesRunDt" : "analysis.transfer.rules")}
                  data-testid={tid("rules-run")}
                  onChange={(e) => setRulesRunId(e.target.value === "" ? "" : Number(e.target.value))}>
                  {ec && <option value="">{t("analysis.transfer.noRules")}</option>}
                  {ruleRuns.map((r) => (
                    <option key={r.id} value={r.id}>{t("analysis.rules.runLabel", { date: formatDate(r.created_at) })}</option>
                  ))}
                </select>
                {ec && rulesRunId !== "" && (
                  <div className="flex gap-4 flex-wrap text-sm text-theme-text">
                    <label className="inline-flex items-center gap-1.5">
                      <input type="checkbox" checked={withConstraints} onChange={(e) => setWithConstraints(e.target.checked)}
                        data-testid="transfer-with-constraints" />{t("analysis.transfer.withConstraints")}
                    </label>
                  </div>
                )}
              </fieldset>}

              <div aria-live="polite" data-testid={tid("preview")}>
                {preview && (
                  <>
                    <p className="text-sm font-medium text-theme-text mb-1">{t("analysis.transfer.preview")}</p>
                    <Summary result={preview} />
                  </>
                )}
              </div>
              {error && <p role="alert" className="banner banner-warning text-sm">{error}</p>}

              <div className="flex gap-2">
                <button type="button" className="btn-primary text-sm" disabled={busy || !preview}
                  onClick={() => void submit()} data-testid={tid("submit")}>{t("analysis.transfer.submit")}</button>
                <button type="button" className="btn-secondary text-sm" onClick={close}>{t("analysis.cancel")}</button>
              </div>
            </>
          )}
        </div>
      )}
    </section>
  );
}
