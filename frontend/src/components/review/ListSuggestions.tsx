// Vorschlaege der KI fuer Bad-Word-Liste und Checkliste: anpassen und uebernehmen (Herkunft "KI-Vorschlag") oder verwerfen.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Check, ListPlus, Pencil, RotateCcw, X } from "lucide-react";
import type { ReviewListSuggestion } from "../../api/client";

interface Props {
  items: ReviewListSuggestion[];
  canWrite: boolean;
  busy?: boolean;
  onDecide: (index: number, action: "adopt" | "dismiss" | "reopen", term?: string, hint?: string) => void;
}

export default function ListSuggestions({ items, canWrite, busy, onDecide }: Props) {
  const { t } = useTranslation();
  const [editing, setEditing] = useState<{ index: number; term: string; hint: string } | null>(null);
  const listName = (x: ReviewListSuggestion) => t(`reviews.tabs.${x.list === "badword" ? "badwords" : "checklist"}`);

  return (
    <section className="card bg-theme-surface p-4 mb-4" aria-labelledby="review-list-sugg-title" data-testid="review-list-suggestions">
      <h2 id="review-list-sugg-title" className="text-base font-semibold text-theme-text mb-1 flex items-center gap-2">
        <ListPlus className="w-4 h-4" aria-hidden="true" />{t("reviews.ai.listSuggestions")}
      </h2>
      <p className="text-xs text-theme-text-muted mb-2">{t("reviews.ai.listSuggestionsHint")}</p>
      <ul className="space-y-2">
        {items.map((x) => (
          <li key={x.index} className={`rounded-lg border border-theme-border p-2 ${x.status === "dismissed" ? "opacity-60" : ""}`}
            data-testid={`list-sugg-${x.index}`}>
            {editing?.index === x.index ? (
              <form className="grid gap-2 md:grid-cols-[1fr_2fr_auto] items-end"
                onSubmit={(e) => { e.preventDefault(); onDecide(x.index, "adopt", editing.term.trim(), editing.hint.trim()); setEditing(null); }}>
                <label className="flex flex-col gap-1">
                  <span className="field-label">{t("reviews.ai.term")}</span>
                  <input className="input text-sm" value={editing.term} maxLength={300} required data-testid="list-sugg-term"
                    onChange={(e) => setEditing({ ...editing, term: e.target.value })} />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="field-label">{t("reviews.ai.hint")}</span>
                  <input className="input text-sm" value={editing.hint} maxLength={2000}
                    onChange={(e) => setEditing({ ...editing, hint: e.target.value })} />
                </label>
                <div className="flex gap-1.5">
                  <button type="button" className="btn-secondary text-xs" onClick={() => setEditing(null)}>{t("reviews.cancel")}</button>
                  <button type="submit" className="btn-primary text-xs" disabled={busy || !editing.term.trim()} data-testid="list-sugg-save">
                    {t("reviews.ai.adopt")}
                  </button>
                </div>
              </form>
            ) : (
              <div className="flex items-start gap-2 flex-wrap">
                <div className="flex-1 min-w-0 text-sm">
                  <span className="badge mr-1.5">{listName(x)}</span>
                  <span className="font-medium text-theme-text">{x.term}</span>
                  {x.hint && <span className="text-theme-text-secondary"> – {x.hint}</span>}
                  <span className="block text-xs text-theme-text-muted mt-0.5" data-testid={`list-sugg-state-${x.index}`}>
                    {x.status === "adopted" ? t("reviews.ai.adopted", { user: x.decided_by_name ?? "–" })
                      : x.status === "dismissed" ? t("reviews.ai.dismissed", { user: x.decided_by_name ?? "–" })
                        : x.in_list ? t("reviews.ai.inList") : t("reviews.ai.notInList")}
                  </span>
                </div>
                {canWrite && x.status === "open" && (
                  <div className="flex gap-0.5 shrink-0">
                    <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-success" disabled={busy || x.in_list}
                      onClick={() => onDecide(x.index, "adopt")} data-testid={`list-sugg-adopt-${x.index}`}
                      title={t("reviews.ai.adoptNamed", { term: x.term, list: listName(x) })}
                      aria-label={t("reviews.ai.adoptNamed", { term: x.term, list: listName(x) })}>
                      <Check className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <button type="button" className="btn-ghost btn-icon !p-1" disabled={busy || x.in_list}
                      onClick={() => setEditing({ index: x.index, term: x.term, hint: x.hint })} data-testid={`list-sugg-edit-${x.index}`}
                      title={t("reviews.ai.adaptNamed", { term: x.term })} aria-label={t("reviews.ai.adaptNamed", { term: x.term })}>
                      <Pencil className="w-4 h-4" aria-hidden="true" />
                    </button>
                    <button type="button" className="btn-ghost btn-icon !p-1 !text-theme-danger" disabled={busy}
                      onClick={() => onDecide(x.index, "dismiss")} data-testid={`list-sugg-dismiss-${x.index}`}
                      title={t("reviews.ai.dismissNamed", { term: x.term })} aria-label={t("reviews.ai.dismissNamed", { term: x.term })}>
                      <X className="w-4 h-4" aria-hidden="true" />
                    </button>
                  </div>
                )}
                {canWrite && x.status === "dismissed" && (
                  <button type="button" className="btn-ghost btn-icon !p-1" disabled={busy} onClick={() => onDecide(x.index, "reopen")}
                    data-testid={`list-sugg-reopen-${x.index}`} title={t("analysis.run.reopen")}
                    aria-label={t("reviews.ai.reopenNamed", { term: x.term })}>
                    <RotateCcw className="w-4 h-4" aria-hidden="true" />
                  </button>
                )}
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
