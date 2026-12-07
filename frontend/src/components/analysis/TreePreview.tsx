// Klassifikationsbaum-Vorschau eines Werte-Laufs: Wurzel, Kategorien (Klassifikationen), Werte (Klassen)
// und Unterklassen. Abgelehnte Vorschlaege fehlen; offene sind gestrichelt, angenommene durchgezogen.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { AiSuggestion, AiValueGroup } from "../../api/client";
import { groupOf } from "./ValueSuggestions";

interface Props {
  title: string;
  suggestions: AiSuggestion[];
  /** Aequivalenzklassen (Klassifikationsbaum) oder Grenzwerte (Wertebereiche). */
  group?: AiValueGroup;
}

/** Werte der Gruppe (Unterklassen gehoeren zur Gruppe ihres Werts); Kategorien ohne solche Werte fehlen. */
export function inGroup(suggestions: AiSuggestion[], group: AiValueGroup): AiSuggestion[] {
  const byId = new Map(suggestions.map((s) => [s.id, s]));
  const top = (s: AiSuggestion): AiSuggestion => {
    let x = s;
    while (x.parent_id != null && byId.get(x.parent_id)?.kind === "value") x = byId.get(x.parent_id)!;
    return x;
  };
  const values = suggestions.filter((s) => s.kind === "value" && groupOf(top(s)) === group);
  const cats = new Set(values.map((v) => top(v).parent_id));
  return suggestions.filter((s) => (s.kind === "category" && cats.has(s.id)) || values.includes(s));
}

function box(s: AiSuggestion): string {
  const line = s.status === "accepted" ? "border-solid" : "border-dashed";
  const kind = s.value_kind === "invalid" ? "border-theme-danger-border bg-theme-danger-soft"
    : s.value_kind === "boundary" ? "border-theme-warning-border bg-theme-warning-soft" : "border-theme-border-strong bg-theme-surface";
  return `rounded-md border-2 ${line} ${kind} px-2 py-1 text-xs text-theme-text text-center`;
}

export default function TreePreview({ title, suggestions, group = "ec" }: Props) {
  const { t } = useTranslation();
  const [onlyAccepted, setOnlyAccepted] = useState(false);
  const ec = group === "ec";
  const tid = (x: string) => (ec ? `tree-${x}` : `tree-boundary-${x}`);
  const shown = inGroup(suggestions, group).filter((s) => s.status !== "rejected" && (!onlyAccepted || s.status === "accepted"));
  const ids = new Set(shown.map((s) => s.id));
  const kids = (id: number) => shown.filter((s) => s.parent_id === id && ids.has(id));
  const categories = shown.filter((s) => s.kind === "category");

  return (
    <section className="card bg-theme-surface p-4 mt-4" aria-labelledby={tid("preview-title")} data-testid={tid("preview")}>
      <div className="flex items-center gap-3 flex-wrap mb-1">
        <h2 id={tid("preview-title")} className="text-base font-semibold text-theme-text">
          {t(ec ? "analysis.preview.title" : "analysis.preview.titleBoundary")}</h2>
        <span className="flex-1" />
        <label className="text-xs text-theme-text-secondary flex items-center gap-1.5">
          <input type="checkbox" checked={onlyAccepted} onChange={(e) => setOnlyAccepted(e.target.checked)}
            data-testid={tid("only-accepted")} />
          {t("analysis.preview.onlyAccepted")}
        </label>
      </div>
      <p className="text-xs text-theme-text-muted mb-3">{t(ec ? "analysis.preview.hint" : "analysis.preview.hintBoundary")}</p>
      {categories.length === 0 ? (
        <p className="text-sm text-theme-text-muted" data-testid={tid("empty")}>{t("analysis.preview.empty")}</p>
      ) : (
        <div className="overflow-x-auto pb-2">
          <div className="inline-flex flex-col items-center min-w-full">
            <div className="rounded-md bg-theme-accent text-theme-accent-text px-3 py-1.5 text-sm font-semibold">{title}</div>
            <div className="w-px h-3 bg-theme-border-strong" aria-hidden="true" />
            <ul className="flex items-start" aria-label={t("analysis.preview.categories")}>
              {categories.map((c, i) => (
                <li key={c.id} className="relative flex flex-col items-center px-2" data-testid={`tree-cat-${c.id}`}>
                  {i > 0 && <span className="absolute top-0 left-0 w-1/2 border-t-2 border-theme-border-strong" aria-hidden="true" />}
                  {i < categories.length - 1 && <span className="absolute top-0 right-0 w-1/2 border-t-2 border-theme-border-strong" aria-hidden="true" />}
                  <div className="w-px h-4 bg-theme-border-strong" aria-hidden="true" />
                  <div className={`${box(c)} !bg-theme-surface-2 font-semibold text-sm`}>{c.name}</div>
                  {kids(c.id).length > 0 && <div className="w-px h-3 bg-theme-border-strong" aria-hidden="true" />}
                  <ul className="flex gap-2 items-start" aria-label={c.name}>
                    {kids(c.id).map((v) => (
                      <li key={v.id} className="flex flex-col items-center" data-testid={`tree-val-${v.id}`}>
                        <div className={box(v)}>{v.name}</div>
                        {kids(v.id).length > 0 && (
                          <>
                            <div className="w-px h-2.5 bg-theme-border-strong" aria-hidden="true" />
                            <ul className="flex flex-col gap-1 items-stretch" aria-label={t("analysis.run.refinements", { name: v.name })}>
                              {kids(v.id).map((k) => (
                                <li key={k.id} className={box(k)} data-testid={`tree-val-${k.id}`}>{k.name}</li>
                              ))}
                            </ul>
                          </>
                        )}
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </section>
  );
}
