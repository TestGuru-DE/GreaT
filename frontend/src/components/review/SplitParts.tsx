// Bausteine des Story-Splittings: Muster auswaehlen und anzeigen, INVEST kompakt.
import { useTranslation } from "react-i18next";
import { SPLIT_PATTERNS, type SplitPattern } from "../../api/client";
import { INVEST } from "./ReviewRunParts";

/** Auswahl vorgegebener Muster; leer = die KI waehlt. */
export function PatternPicker({ value, onChange, disabled }: {
  value: SplitPattern[]; onChange: (v: SplitPattern[]) => void; disabled?: boolean;
}) {
  const { t } = useTranslation();
  const toggle = (p: SplitPattern) => onChange(value.includes(p) ? value.filter((x) => x !== p) : [...value, p]);
  return (
    <fieldset className="flex flex-col gap-1.5" data-testid="split-patterns">
      <legend className="field-label">{t("reviews.split.patternsLabel")}</legend>
      <p className="text-xs text-theme-text-muted">{t("reviews.split.patternsHint")}</p>
      <div className="flex flex-wrap gap-x-4 gap-y-1">
        {SPLIT_PATTERNS.map((p) => (
          <label key={p} className="inline-flex items-center gap-1.5 text-sm" title={t(`reviews.split.patterns.${p}.hint`)}>
            <input type="checkbox" checked={value.includes(p)} disabled={disabled} onChange={() => toggle(p)}
              data-testid={`split-pattern-${p}`} />
            {t(`reviews.split.patterns.${p}.label`)}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export function PatternBadge({ pattern }: { pattern: SplitPattern }) {
  const { t } = useTranslation();
  return (
    <span className="badge !bg-theme-accent-soft !text-theme-text" title={t(`reviews.split.patterns.${pattern}.hint`)}
      data-testid="split-pattern-badge">
      {t(`reviews.split.patterns.${pattern}.label`)}
    </span>
  );
}

/** INVEST einer Teil-Story kompakt: Anfangsbuchstabe und Wert, schwache Werte hervorgehoben. */
export function InvestChips({ ratings }: { ratings: Record<string, number> }) {
  const { t } = useTranslation();
  const keys = INVEST.filter((k) => ratings[k] != null);
  if (!keys.length) return null;
  return (
    <span className="inline-flex flex-wrap gap-1" data-testid="split-invest">
      {keys.map((k) => {
        const v = ratings[k];
        const tone = v <= 2 ? "!bg-theme-danger-soft" : v === 3 ? "!bg-theme-warning-soft" : "!bg-theme-success-soft";
        const name = t(`reviews.criteria.${k}.label`, { defaultValue: k });
        return (
          <span key={k} className={`badge ${tone} !text-theme-text tabular-nums`} title={t("reviews.split.investChip", { name, value: v })}
            aria-label={t("reviews.split.investChip", { name, value: v })}>
            {name.charAt(0)} {v}
          </span>
        );
      })}
    </span>
  );
}
