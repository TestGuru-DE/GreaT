// Hinweis "Modell geändert" an einer Generierung und die Unterschiede zum aktuellen Modell.
// Badge und Unterschiede sind getrennt, damit die Liste wie die Abdeckung über die volle Breite
// unter der Zeile aufklappen kann.
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { AlertTriangle } from "lucide-react";
import { generateApi } from "../api/client";
import type { ModelChange, ModelChangeKind, ModelDiff } from "../api/client";

interface BadgeProps {
  generationId: number;
  changed?: boolean | null;
  open: boolean;
  onToggle(): void;
}

export function ModelChangeBadge({ generationId, changed, open, onToggle }: BadgeProps) {
  const { t } = useTranslation();
  if (changed !== true) return null;
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-expanded={open}
      title={t("modelChange.badgeTitle")}
      data-testid={`model-changed-${generationId}`}
      className="mt-1 inline-flex items-center gap-1 px-2 py-0.5 text-xs rounded-full border border-theme-warning-border bg-theme-warning-soft text-theme-warning hover:opacity-90"
    >
      <AlertTriangle className="w-3.5 h-3.5" aria-hidden="true" />
      {t("modelChange.badge")}
    </button>
  );
}

const KINDS: ModelChangeKind[] = ["categories", "values", "rules", "constraints", "oracle_rules"];

function show(v: unknown): string {
  if (v === true) return "✓";
  if (v === false) return "–";
  return v == null ? "" : String(v);
}

interface DetailsProps {
  generationId: number;
}

export function ModelChangeDetails({ generationId }: DetailsProps) {
  const { t } = useTranslation();
  const [diff, setDiff] = useState<ModelDiff | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let alive = true;
    generateApi.modelDiff(generationId)
      .then((d) => { if (alive) setDiff(d); })
      .catch(() => { if (alive) setError(true); });
    return () => { alive = false; };
  }, [generationId]);

  const fields = (c: ModelChange) =>
    (c.fields ?? [])
      .map((f) => t("modelChange.field", { field: t(`modelChange.fields.${f.field}`), old: show(f.old), new: show(f.new) }))
      .join(", ");

  const line = (kind: ModelChangeKind, c: ModelChange) => {
    if (kind === "rules") {
      return t(`modelChange.rules.${c.change}`, {
        type: t(`ruleVisualization.${c.type}`), ifCat: c.if_category, ifVal: c.if_value,
        thenCat: c.then_category, thenVal: c.then_value,
      });
    }
    const text = t(`modelChange.${kind}.${c.change}`, { name: c.name, old: c.old_name, category: c.category });
    const detail = fields(c);
    return detail ? `${text} (${detail})` : text;
  };

  const changes = diff?.changes;
  const empty = !!diff?.available && (!changes || KINDS.every((k) => (changes[k] ?? []).length === 0));

  return (
    <div
      className="p-3 rounded-lg border border-theme-warning-border bg-theme-surface text-xs text-theme-text"
      data-testid={`model-diff-${generationId}`}
    >
      <p className="text-theme-text-muted mb-2">{t("modelChange.intro")}</p>
      {error && <p role="alert" className="text-theme-danger">{t("modelChange.error")}</p>}
      {!diff && !error && <p className="text-theme-text-muted">{t("modelChange.loading")}</p>}
      {diff && !diff.available && <p>{t("modelChange.unavailable")}</p>}
      {empty && <p>{t("modelChange.none")}</p>}
      {changes && (
        <div className="grid gap-x-6 gap-y-2 sm:grid-cols-2">
          {KINDS.filter((k) => (changes[k] ?? []).length > 0).map((k) => (
            <div key={k}>
              <p className="font-medium">{t(`modelChange.sections.${k}`)}</p>
              <ul className="list-disc pl-5">
                {changes[k].map((c, i) => <li key={i}>{line(k, c)}</li>)}
              </ul>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
