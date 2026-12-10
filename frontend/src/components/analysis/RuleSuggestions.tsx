// Vorschlaege eines Regel-Laufs: Constraints (Verbot, Wenn-dann) und Entscheidungstabelle
// (Bedingungen, Wirkungen, Regelzeilen, Constraints E/O/I/R/M) - jeder Eintrag einzeln pruefbar.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";
import { Ban, TriangleAlert, ArrowRightLeft } from "lucide-react";
import type { AiAtom, AiDtConstraintType, AiSuggestion, AiSuggestionKind, AiSuggestionStatus } from "../../api/client";
import ReviewToolbar from "./ReviewToolbar";
import { countUnquoted } from "./ReviewStats";
import ReviewButtons, { statusFrame } from "./ReviewButtons";
import SourceInfo from "./SourceInfo";
import type { OnSuggestionUpdate } from "./ValueSuggestions";

const SYMBOLS: Record<AiAtom["op"], string> = { eq: "=", ne: "≠", in: "∈", not_in: "∉" };

export function atomText(a: AiAtom): string {
  const vals = a.op === "eq" || a.op === "ne" ? a.values[0] : `{${a.values.join(", ")}}`;
  return `${a.category} ${SYMBOLS[a.op]} ${vals}`;
}

/** Constraint als Satz: "NICHT (A UND B)" bzw. "WENN A UND B DANN C". */
export function constraintText(data: { kind: "forbid" | "implies"; if: AiAtom[]; then: AiAtom[] }, t: TFunction): string {
  const and = ` ${t("analysis.rules.and")} `;
  const cond = data.if.map(atomText).join(and);
  if (data.kind === "forbid") return `${t("analysis.rules.not")} (${cond})`;
  return `${t("analysis.rules.if")} ${cond} ${t("analysis.rules.then")} ${data.then.map(atomText).join(and)}`;
}

/** Constraint der Entscheidungstabelle als Text: "E: A | B" bzw. "R: A → B". */
export function dtConstraintText(data: { type: AiDtConstraintType; targets?: string[]; from?: string; to?: string }): string {
  return data.targets ? `${data.type}: ${data.targets.join(" | ")}` : `${data.type}: ${data.from ?? ""} → ${data.to ?? ""}`;
}

export function problemText(problem: string, t: TFunction): string {
  const i = problem.indexOf(":");
  const code = i < 0 ? problem : problem.slice(0, i);
  return t(`analysis.rules.problems.${code}`, { detail: i < 0 ? "" : problem.slice(i + 1), defaultValue: problem });
}

interface Props {
  suggestions: AiSuggestion[];
  canWrite: boolean;
  active: number | null;
  onActive: (s: AiSuggestion) => void;
  onUpdate: OnSuggestionUpdate;
  /** Sammel-Pruefung je Bereich (Constraints, Entscheidungstabelle). */
  onBulk?: (status: AiSuggestionStatus, kinds: AiSuggestionKind[], onlyQuoted?: boolean) => void;
}

export default function RuleSuggestions({ suggestions, canWrite, active, onActive, onUpdate, onBulk }: Props) {
  const { t } = useTranslation();
  const [editing, setEditing] = useState<{ id: number; name: string } | null>(null);
  const constraints = suggestions.filter((s) => s.kind === "constraint");
  const roles = suggestions.filter((s) => s.kind === "dt_role");
  const rows = suggestions.filter((s) => s.kind === "dt_rule");
  const dtCons = suggestions.filter((s) => s.kind === "dt_constraint");
  const roleOf = (s: AiSuggestion) => (s.data && "role" in s.data ? s.data.role : "cause");
  const causes = roles.filter((r) => r.status !== "rejected" && roleOf(r) === "cause").map((r) => r.name);
  const effects = roles.filter((r) => r.status !== "rejected" && roleOf(r) === "effect").map((r) => r.name);
  const hot = (s: AiSuggestion) => (active === s.id ? "ring-2 ring-theme-accent" : "");
  const unquotedOf = (kinds: AiSuggestionKind[]) => countUnquoted(suggestions, kinds);

  const problem = (s: AiSuggestion) => s.problem && (
    <span className="text-xs text-theme-danger inline-flex items-center gap-1" data-testid={`sugg-problem-${s.id}`}>
      <TriangleAlert className="w-3.5 h-3.5" aria-hidden="true" />{problemText(s.problem, t)}
    </span>
  );

  const saveName = async (s: AiSuggestion) => {
    if (editing && editing.name.trim() && await onUpdate(s, { name: editing.name.trim() })) setEditing(null);
  };

  return (
    <div className="flex flex-col gap-5">
      <section aria-labelledby="rules-constraints-title" data-testid="rules-constraints">
        <div className="flex items-center gap-2 flex-wrap mb-1.5">
          <h3 id="rules-constraints-title" className="text-sm font-semibold text-theme-text">
            {t("analysis.rules.constraints", { count: constraints.length })}
          </h3>
          <span className="flex-1" />
          {canWrite && onBulk && constraints.length > 0 && (
            <ReviewToolbar testid="review-constraints" scope={t("analysis.rules.constraintsShort")}
              unquoted={unquotedOf(["constraint"])}
              onReview={(status, onlyQuoted) => onBulk(status, ["constraint"], onlyQuoted)} />
          )}
        </div>
        {constraints.length === 0 ? (
          <p className="text-sm text-theme-text-muted">{t("analysis.rules.noConstraints")}</p>
        ) : (
          <ul className="flex flex-col gap-1.5">
            {constraints.map((s) => {
              const data = s.data && "if" in s.data ? s.data : null;
              return (
                <li key={s.id} data-testid={`sugg-${s.id}`} data-status={s.status}
                  className={`rounded-lg border px-2.5 py-1.5 ${statusFrame(s.status)} ${hot(s)}`}
                  onMouseEnter={() => onActive(s)} onFocus={() => onActive(s)}>
                  {editing?.id === s.id ? (
                    <div className="flex gap-2 flex-wrap items-center">
                      <input className="input text-sm flex-1 min-w-[10rem]" value={editing.name} maxLength={300} autoFocus
                        aria-label={t("analysis.run.name")} data-testid="sugg-edit-name"
                        onChange={(e) => setEditing({ ...editing, name: e.target.value })}
                        onKeyDown={(e) => { if (e.key === "Enter") void saveName(s); if (e.key === "Escape") setEditing(null); }} />
                      <button type="button" className="btn-primary text-xs" disabled={!editing.name.trim()}
                        onClick={() => void saveName(s)} data-testid="sugg-edit-save">{t("analysis.save")}</button>
                      <button type="button" className="btn-secondary text-xs" onClick={() => setEditing(null)}>{t("analysis.cancel")}</button>
                    </div>
                  ) : (
                    <div className="flex items-start gap-2">
                      <button type="button" className="flex-1 min-w-0 text-left" onClick={() => onActive(s)}>
                        <span className="text-sm text-theme-text font-medium inline-flex items-center gap-1.5">
                          {data?.kind === "forbid"
                            ? <Ban className="w-3.5 h-3.5 text-theme-danger" aria-hidden="true" />
                            : <ArrowRightLeft className="w-3.5 h-3.5 text-theme-accent" aria-hidden="true" />}
                          <span className={s.status === "rejected" ? "line-through" : ""}>{s.name}</span>
                        </span>
                        <span className="badge ml-1.5">{t(`analysis.rules.kinds.${data?.kind ?? "forbid"}`)}</span>
                        {s.edited && <span className="badge ml-1.5">{t("analysis.run.edited")}</span>}
                        {data && <span className="block text-xs text-theme-text-secondary font-mono mt-0.5">{constraintText(data, t)}</span>}
                        <span className="block"><SourceInfo s={s} /></span>
                        {problem(s)}
                      </button>
                      {canWrite && (
                        <ReviewButtons s={s} label={s.name} onStatus={(status) => void onUpdate(s, { status })}
                onReason={(reject_reason, reject_note) => void onUpdate(s, { reject_reason, reject_note })}
                          onEdit={() => setEditing({ id: s.id, name: s.name })} />
                      )}
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <section aria-labelledby="rules-dt-title" data-testid="rules-dt">
        <div className="flex items-center gap-2 flex-wrap mb-1.5">
          <h3 id="rules-dt-title" className="text-sm font-semibold text-theme-text">{t("analysis.rules.decisionTable")}</h3>
          <span className="flex-1" />
          {canWrite && onBulk && roles.length > 0 && (
            <ReviewToolbar testid="review-dt" scope={t("analysis.rules.decisionTable")}
              unquoted={unquotedOf(["dt_role", "dt_rule", "dt_constraint"])}
              onReview={(status, onlyQuoted) => onBulk(status, ["dt_role", "dt_rule", "dt_constraint"], onlyQuoted)} />
          )}
        </div>
        {roles.length === 0 ? (
          <p className="text-sm text-theme-text-muted">{t("analysis.rules.noDecisionTable")}</p>
        ) : (
          <>
            <p className="text-xs text-theme-text-muted mb-2">{t("analysis.rules.rolesHint")}</p>
            <ul className="flex flex-wrap gap-1.5 mb-3">
              {roles.map((s) => (
                <li key={s.id} data-testid={`sugg-${s.id}`} data-status={s.status}
                  className={`rounded-lg border px-2 py-1 flex items-center gap-1.5 ${statusFrame(s.status)}`}>
                  <span className={`text-sm text-theme-text ${s.status === "rejected" ? "line-through" : ""}`}>{s.name}</span>
                  {canWrite ? (
                    <select className="input text-xs !py-0.5 w-auto" value={roleOf(s)} aria-label={t("analysis.rules.roleOf", { name: s.name })}
                      data-testid={`dt-role-${s.id}`}
                      onChange={(e) => void onUpdate(s, { role: e.target.value as "cause" | "effect" })}>
                      <option value="cause">{t("analysis.rules.roles.cause")}</option>
                      <option value="effect">{t("analysis.rules.roles.effect")}</option>
                    </select>
                  ) : (
                    <span className="badge">{t(`analysis.rules.roles.${roleOf(s)}`)}</span>
                  )}
                  {s.edited && <span className="badge">{t("analysis.run.edited")}</span>}
                  {canWrite && <ReviewButtons s={s} label={s.name} onStatus={(status) => void onUpdate(s, { status })}
                onReason={(reject_reason, reject_note) => void onUpdate(s, { reject_reason, reject_note })} />}
                </li>
              ))}
            </ul>
            {rows.length > 0 && (
              <div className="overflow-x-auto">
                <table className="text-sm border-collapse w-full" data-testid="dt-table">
                  <thead>
                    <tr className="text-left text-xs text-theme-text-muted">
                      <th scope="col" className="py-1 pr-2 font-medium">{t("analysis.rules.rule")}</th>
                      {causes.map((c) => <th key={`c-${c}`} scope="col" className="py-1 pr-2 font-medium">{c}</th>)}
                      {effects.map((c) => (
                        <th key={`e-${c}`} scope="col" className="py-1 pr-2 font-medium border-l border-theme-border pl-2">{c}</th>
                      ))}
                      <th scope="col" className="py-1 font-medium"><span className="sr-only">{t("analysis.rules.review")}</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((s) => {
                      const data = s.data && "causes" in s.data ? s.data : { causes: {}, effects: {} };
                      const cell = (v: string | undefined) => (!v || v === "-" ? "–"
                        : v === "ja" ? t("analysis.rules.cellYes") : v === "nein" ? t("analysis.rules.cellNo") : v);
                      return (
                        <tr key={s.id} data-testid={`sugg-${s.id}`} data-status={s.status}
                          className={`border-t border-theme-border ${s.status === "accepted" ? "bg-theme-success-soft" : ""} ${s.status === "rejected" ? "opacity-60 line-through" : ""} ${hot(s)}`}
                          onMouseEnter={() => onActive(s)}>
                          <th scope="row" className="py-1 pr-2 text-left font-medium text-theme-text align-top">
                            <button type="button" className="text-left" onClick={() => onActive(s)}>{s.name}</button>
                            {s.problem && <span className="block font-normal">{problem(s)}</span>}
                            {s.source_quote && s.quote_start == null && <span className="block font-normal"><SourceInfo s={s} /></span>}
                          </th>
                          {causes.map((c) => <td key={`c-${c}`} className="py-1 pr-2 text-theme-text align-top">{cell(data.causes[c])}</td>)}
                          {effects.map((c) => (
                            <td key={`e-${c}`} className="py-1 pr-2 text-theme-text align-top border-l border-theme-border pl-2">{cell(data.effects[c])}</td>
                          ))}
                          <td className="py-1 align-top">
                            {canWrite && <ReviewButtons s={s} label={s.name} onStatus={(status) => void onUpdate(s, { status })}
                onReason={(reject_reason, reject_note) => void onUpdate(s, { reject_reason, reject_note })} />}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
            {dtCons.length > 0 && (
              <div className="mt-3" data-testid="dt-constraints">
                <h4 className="text-xs font-semibold text-theme-text-secondary mb-1">
                  {t("analysis.rules.dtConstraints", { count: dtCons.length })}
                </h4>
                <p className="text-xs text-theme-text-muted mb-1.5">{t("analysis.rules.dtConstraintsHint")}</p>
                <ul className="flex flex-col gap-1.5">
                  {dtCons.map((s) => {
                    const data = s.data && "type" in s.data ? s.data : null;
                    return (
                      <li key={s.id} data-testid={`sugg-${s.id}`} data-status={s.status}
                        className={`rounded-lg border px-2.5 py-1.5 flex items-start gap-2 ${statusFrame(s.status)} ${hot(s)}`}
                        onMouseEnter={() => onActive(s)} onFocus={() => onActive(s)}>
                        <button type="button" className="flex-1 min-w-0 text-left" onClick={() => onActive(s)}>
                          <span className={`text-sm text-theme-text font-mono ${s.status === "rejected" ? "line-through" : ""}`}>
                            {data ? dtConstraintText(data) : s.name}
                          </span>
                          {data && <span className="badge ml-1.5">{t(`analysis.rules.dtTypes.${data.type}`)}</span>}
                          <span className="block"><SourceInfo s={s} /></span>
                        </button>
                        {canWrite && <ReviewButtons s={s} label={s.name} onStatus={(status) => void onUpdate(s, { status })}
                onReason={(reject_reason, reject_note) => void onUpdate(s, { reject_reason, reject_note })} />}
                      </li>
                    );
                  })}
                </ul>
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
}
