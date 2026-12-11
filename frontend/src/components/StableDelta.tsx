// Stabile Neugenerierung: Status je Testfall und Delta zur Basis (Vergleich und Export)
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import type { TFunction } from "i18next";
import { Download } from "lucide-react";
import { generateApi } from "../api/client";
import type { GenerationDelta } from "../api/client";
import type { DeltaChange, DeltaStatus, TestCaseOut } from "../types";
import { downloadBlob } from "../lib/classificationTreeExport";

export function formatDeltaChange(t: TFunction, c: DeltaChange): string {
  return t("stableDelta.change", {
    category: c.category, old: c.old ?? "–", new: c.new ?? "–", reason: t(`stableDelta.reasons.${c.reason}`),
  });
}

interface BadgeProps {
  status?: DeltaStatus | null;
  changes?: DeltaChange[];
}

/** Kennzeichnung in der Testfalltabelle: geändert (mit den Änderungen im Tooltip) oder neu. */
export function DeltaBadge({ status, changes }: BadgeProps) {
  const { t } = useTranslation();
  if (status !== "changed" && status !== "new") return null;
  const title = status === "changed"
    ? (changes ?? []).map((c) => formatDeltaChange(t, c)).join("\n")
    : t("stableDelta.newTitle");
  const tone = status === "changed"
    ? "border-theme-warning-border bg-theme-warning-soft text-theme-warning"
    : "border-theme-success-border bg-theme-success-soft text-theme-success";
  return (
    <span title={title} data-testid={`delta-${status}`}
      className={`ml-1 inline-block px-1.5 py-0 text-[10px] leading-4 rounded-full border align-middle ${tone}`}>
      {t(`stableDelta.status.${status}`)}
    </span>
  );
}

interface DetailsProps {
  generationId: number;
  generationName: string;
}

/** Delta zur Basis: geänderte, neue und entfallene Testfälle mit Export. */
export function StableDeltaDetails({ generationId, generationName }: DetailsProps) {
  const { t, i18n } = useTranslation();
  const [delta, setDelta] = useState<GenerationDelta | null>(null);
  const [cases, setCases] = useState<TestCaseOut[]>([]);
  const [error, setError] = useState(false);

  useEffect(() => {
    let alive = true;
    Promise.all([generateApi.delta(generationId), generateApi.getTestcases(generationId)])
      .then(([d, tc]) => { if (alive) { setDelta(d); setCases(tc.testcases); } })
      .catch(() => { if (alive) setError(true); });
    return () => { alive = false; };
  }, [generationId]);

  const download = async (format: "csv" | "json", scope: "delta" | "all") => {
    try {
      const lang = i18n.language?.startsWith("en") ? "en" : "de";
      const safe = generationName.replace(/[^\p{L}\p{N}_-]+/gu, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "generierung";
      downloadBlob(await generateApi.exportDelta(generationId, format, scope, lang),
        `${safe}-${scope === "delta" ? "delta" : "status"}.${format}`);
    } catch {
      setError(true);
    }
  };

  const changed = cases.filter((c) => c.delta_status === "changed");
  const added = cases.filter((c) => c.delta_status === "new");

  return (
    <div className="p-3 rounded-lg border border-theme-border bg-theme-surface text-xs text-theme-text"
      data-testid={`stable-delta-${generationId}`}>
      {error && <p role="alert" className="text-theme-danger mb-2">{t("stableDelta.error")}</p>}
      {!delta && !error && <p className="text-theme-text-muted">{t("stableDelta.loading")}</p>}
      {delta && (
        <>
          <p className="text-theme-text-muted mb-2">
            {delta.base_generation_name
              ? t("stableDelta.intro", { base: delta.base_generation_name })
              : t("stableDelta.introNoBase")}
          </p>
          <div className="grid gap-x-6 gap-y-2 sm:grid-cols-3">
            <div>
              <p className="font-medium">{t("stableDelta.sections.changed", { count: changed.length })}</p>
              {changed.length === 0 ? <p className="text-theme-text-muted">{t("stableDelta.none")}</p> : (
                <ul className="list-disc pl-5" data-testid="delta-changed-list">
                  {changed.map((c) => (
                    <li key={c.id}><span className="font-medium">{c.name}</span>:{" "}
                      {(c.delta_changes ?? []).map((ch) => formatDeltaChange(t, ch)).join("; ")}</li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <p className="font-medium">{t("stableDelta.sections.new", { count: added.length })}</p>
              {added.length === 0 ? <p className="text-theme-text-muted">{t("stableDelta.none")}</p> : (
                <p data-testid="delta-new-list">{added.map((c) => c.name).join(", ")}</p>
              )}
            </div>
            <div>
              <p className="font-medium">{t("stableDelta.sections.removed", { count: delta.removed.length })}</p>
              {delta.removed.length === 0 ? <p className="text-theme-text-muted">{t("stableDelta.none")}</p> : (
                <ul className="list-disc pl-5" data-testid="delta-removed-list">
                  {delta.removed.map((r) => (
                    <li key={r.name}>{r.name}: {r.reason === "duplicate" && r.same_as
                      ? t("stableDelta.duplicateOf", { name: r.same_as })
                      : t(`stableDelta.reasons.${r.reason}`)}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2 mt-3">
            <span className="text-theme-text-muted">{t("stableDelta.export")}</span>
            <button type="button" className="btn-secondary text-xs !px-2 !py-1" onClick={() => download("csv", "delta")}
              data-testid="delta-export-csv">
              <Download className="w-3.5 h-3.5" aria-hidden="true" />{t("stableDelta.exportDeltaCsv")}
            </button>
            <button type="button" className="btn-secondary text-xs !px-2 !py-1" onClick={() => download("csv", "all")}>
              <Download className="w-3.5 h-3.5" aria-hidden="true" />{t("stableDelta.exportAllCsv")}
            </button>
            <button type="button" className="btn-secondary text-xs !px-2 !py-1" onClick={() => download("json", "all")}>
              <Download className="w-3.5 h-3.5" aria-hidden="true" />{t("stableDelta.exportJson")}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
