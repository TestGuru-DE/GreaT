// Orakel-Pruefung einer Generierung: Testfaelle ohne Ergebnis, widerspruechliche Regeln,
// abweichende Handeintraege und veraltete Werte. Die Pruefung aendert nichts.
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";
import { CircleCheck, X } from "lucide-react";
import type { OracleCheckIssue, OracleCheckResult, OracleIssueKind } from "../api/client";

export const ORACLE_ISSUE_KINDS: OracleIssueKind[] = ["missing", "conflict", "manual_differs", "stale"];

/** Text eines Befunds, z. B. „Regeln widersprechen sich: A = 5,00, B = 3,00“. */
export function describeIssue(issue: OracleCheckIssue, t: TFunction): string {
  const rules = issue.rules.map((r) => `${r.name} = ${r.value}`).join(", ");
  switch (issue.kind) {
    case "missing":
      return issue.rules.length > 0
        ? t("oracleCheck.issue.missingFillable", { rule: issue.rules[0].name })
        : t("oracleCheck.issue.missing");
    case "conflict":
      return t("oracleCheck.issue.conflict", { rules });
    case "manual_differs":
      return t("oracleCheck.issue.manualDiffers", { value: issue.value, rules });
    case "stale":
      return issue.rules.length > 0
        ? t("oracleCheck.issue.stale", { value: issue.value, rules })
        : t("oracleCheck.issue.staleNoRule", { value: issue.value });
  }
}

interface Props {
  result: OracleCheckResult | null;
  loading: boolean;
  onClose: () => void;
  onShowIssues: () => void;
}

export default function OracleCheckPanel({ result, loading, onClose, onShowIssues }: Props) {
  const { t } = useTranslation();
  const total = result ? result.issues.length : 0;
  return (
    <section data-testid="oracle-check-panel" aria-label={t("oracleCheck.title")} aria-busy={loading}
      className="rounded-lg border border-theme-border bg-theme-surface-2 p-3 text-xs space-y-2">
      <div className="flex items-center gap-2">
        <h3 className="font-semibold text-sm text-theme-text">{t("oracleCheck.title")}</h3>
        {result && total > 0 && (
          <button onClick={onShowIssues} className="text-theme-link underline" data-testid="oracle-check-filter">
            {t("oracleCheck.showOnly")}
          </button>
        )}
        <button onClick={onClose} className="ml-auto p-1 rounded hover:bg-theme-surface-hover"
          aria-label={t("oracleCheck.close")} title={t("oracleCheck.close")}>
          <X className="w-4 h-4" aria-hidden="true" />
        </button>
      </div>
      {!result ? (
        <p className="text-theme-text-muted animate-pulse">{t("oracleCheck.loading")}</p>
      ) : (
        <>
          {total === 0 && result.invalid_rules.length === 0 ? (
            <p className="flex items-center gap-1 text-theme-success" data-testid="oracle-check-ok">
              <CircleCheck className="w-4 h-4" aria-hidden="true" />{t("oracleCheck.ok", { count: result.testcases })}
            </p>
          ) : (
            <ul className="flex flex-wrap gap-x-4 gap-y-1 text-theme-text-secondary" data-testid="oracle-check-counts">
              {ORACLE_ISSUE_KINDS.filter((k) => result.counts[k] > 0).map((k) => (
                <li key={k}><strong className="text-theme-text">{result.counts[k]}</strong> {t(`oracleCheck.kind.${k}`)}</li>
              ))}
            </ul>
          )}
          {result.invalid_rules.length > 0 && (
            <p className="text-theme-warning" data-testid="oracle-check-invalid">
              {t("oracleCheck.invalidRules", { names: result.invalid_rules.map((r) => r.name).join(", ") })}
            </p>
          )}
          {total > 0 && (
            <ul className="max-h-40 overflow-auto space-y-0.5" data-testid="oracle-check-issues">
              {result.issues.map((issue, i) => (
                <li key={i} className="text-theme-text">
                  <span className="font-medium">{issue.testcase_name ?? `#${issue.testcase_id}`}</span>
                  {" · "}{issue.category_name}{": "}
                  <span className="text-theme-text-secondary">{describeIssue(issue, t)}</span>
                </li>
              ))}
            </ul>
          )}
          {(result.counts.missing > 0 || result.counts.stale > 0) && (
            <p className="text-theme-text-muted">{t("oracleCheck.recalcHint")}</p>
          )}
        </>
      )}
    </section>
  );
}
