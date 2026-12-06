// Vorschlaege eines Werte-Laufs: Kategorien, Werte und Unterklassen (Verfeinerung), einzeln pruefbar.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { AiSuggestion, AiSuggestionStatus, AiValueKind } from "../../api/client";
import ReviewButtons, { statusFrame } from "./ReviewButtons";
import SourceInfo from "./SourceInfo";

const VALUE_KINDS: AiValueKind[] = ["valid", "invalid", "boundary"];

export type SuggestionUpdate = { status?: AiSuggestionStatus; name?: string; value_kind?: AiValueKind; role?: "cause" | "effect" };
type UpdateResult = Promise<boolean>;
/** Vorschlag aendern; liefert true, wenn der Server die Aenderung angenommen hat. */
export type OnSuggestionUpdate = (s: AiSuggestion, data: SuggestionUpdate) => UpdateResult;

export function kindClass(kind: AiValueKind | null): string {
  if (kind === "invalid") return "badge !bg-theme-danger-soft !text-theme-text";
  if (kind === "boundary") return "badge !bg-theme-warning-soft !text-theme-text";
  return "badge !bg-theme-success-soft !text-theme-text";
}

interface Props {
  suggestions: AiSuggestion[];
  canWrite: boolean;
  active: number | null;
  onActive: (s: AiSuggestion) => void;
  onUpdate: OnSuggestionUpdate;
}

export default function ValueSuggestions({ suggestions, canWrite, active, onActive, onUpdate }: Props) {
  const { t } = useTranslation();
  const [editing, setEditing] = useState<{ id: number; name: string; kind: AiValueKind | null } | null>(null);
  const childrenOf = (id: number) => suggestions.filter((s) => s.parent_id === id);
  const categories = suggestions.filter((s) => s.kind === "category");

  const saveEdit = async (s: AiSuggestion) => {
    if (!editing) return;
    const data: SuggestionUpdate = { name: editing.name.trim() };
    if (s.kind === "value" && editing.kind) data.value_kind = editing.kind;
    if (await onUpdate(s, data)) setEditing(null);
  };

  const row = (s: AiSuggestion) => {
    const isCat = s.kind === "category";
    return (
      <div data-testid={`sugg-${s.id}`} data-status={s.status}
        className={`rounded-lg border px-2.5 py-1.5 ${statusFrame(s.status)} ${active === s.id ? "ring-2 ring-theme-accent" : ""}`}
        onMouseEnter={() => onActive(s)} onFocus={() => onActive(s)}>
        {editing?.id === s.id ? (
          <div className="flex gap-2 flex-wrap items-center">
            <input className="input text-sm flex-1 min-w-[10rem]" value={editing.name} maxLength={300} autoFocus
              aria-label={t("analysis.run.name")} data-testid="sugg-edit-name"
              onChange={(e) => setEditing({ ...editing, name: e.target.value })}
              onKeyDown={(e) => { if (e.key === "Enter") void saveEdit(s); if (e.key === "Escape") setEditing(null); }} />
            {!isCat && (
              <select className="input text-sm w-auto" value={editing.kind ?? "valid"} aria-label={t("analysis.run.kind")}
                data-testid="sugg-edit-kind" onChange={(e) => setEditing({ ...editing, kind: e.target.value as AiValueKind })}>
                {VALUE_KINDS.map((k) => <option key={k} value={k}>{t(`analysis.run.kinds.${k}`)}</option>)}
              </select>
            )}
            <button type="button" className="btn-primary text-xs" disabled={!editing.name.trim()} onClick={() => void saveEdit(s)}
              data-testid="sugg-edit-save">{t("analysis.save")}</button>
            <button type="button" className="btn-secondary text-xs" onClick={() => setEditing(null)}>{t("analysis.cancel")}</button>
          </div>
        ) : (
          <div className="flex items-start gap-2">
            <button type="button" className="flex-1 min-w-0 text-left" onClick={() => onActive(s)}>
              <span className={`text-sm text-theme-text ${isCat ? "font-semibold" : ""} ${s.status === "rejected" ? "line-through" : ""}`}>
                {s.name}
              </span>
              {!isCat && <span className={`${kindClass(s.value_kind)} ml-1.5`}>{t(`analysis.run.kinds.${s.value_kind ?? "valid"}`)}</span>}
              {s.edited && <span className="badge ml-1.5">{t("analysis.run.edited")}</span>}
              <span className="block"><SourceInfo s={s} /></span>
            </button>
            {canWrite && (
              <ReviewButtons s={s} label={s.name} onStatus={(status) => void onUpdate(s, { status })}
                onEdit={() => setEditing({ id: s.id, name: s.name, kind: s.value_kind })} />
            )}
          </div>
        )}
      </div>
    );
  };

  const branch = (s: AiSuggestion, depth: number) => {
    const kids = childrenOf(s.id);
    return (
      <li key={s.id} className="flex flex-col gap-1.5">
        {row(s)}
        {kids.length > 0 && (
          <ul className={`flex flex-col gap-1.5 pl-5 ${depth > 0 ? "border-l-2 border-theme-border ml-2" : ""}`}
            aria-label={depth > 0 ? t("analysis.run.refinements", { name: s.name }) : undefined}>
            {kids.map((k) => branch(k, depth + 1))}
          </ul>
        )}
      </li>
    );
  };

  return <ul className="flex flex-col gap-3">{categories.map((c) => branch(c, 0))}</ul>;
}
