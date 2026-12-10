// Vorschlaege eines Werte-Laufs: Kategorien, Werte und Unterklassen (Verfeinerung), einzeln pruefbar.
// Je Kategorie stehen Aequivalenzklassen (fachliche Kombinationen) und Grenzwerte (Wertebereiche) getrennt.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ChevronRight } from "lucide-react";
import type { AiRejectReason, AiSuggestion, AiSuggestionStatus, AiValueGroup, AiValueKind } from "../../api/client";
import ReviewButtons, { statusFrame } from "./ReviewButtons";
import SourceInfo from "./SourceInfo";

const CHILD_KINDS: AiValueKind[] = ["valid", "invalid"];
const VALUE_TYPES = ["ec-valid", "ec-invalid", "boundary-valid", "boundary-invalid"] as const;
type ValueType = typeof VALUE_TYPES[number];

export type SuggestionUpdate = {
  status?: AiSuggestionStatus; name?: string; value_kind?: AiValueKind; value_group?: AiValueGroup; role?: "cause" | "effect";
  reject_reason?: AiRejectReason | ""; reject_note?: string;
};

export function groupOf(s: AiSuggestion): AiValueGroup {
  return s.value_group ?? (s.value_kind === "boundary" ? "boundary" : "ec");
}

function typeOf(s: AiSuggestion): ValueType {
  return `${groupOf(s)}-${s.value_kind === "invalid" ? "invalid" : "valid"}` as ValueType;
}
type UpdateResult = Promise<boolean>;
/** Vorschlag aendern; liefert true, wenn der Server die Aenderung angenommen hat. */
export type OnSuggestionUpdate = (s: AiSuggestion, data: SuggestionUpdate) => UpdateResult;

export function kindClass(kind: AiValueKind | null, group: AiValueGroup = "ec"): string {
  if (group === "boundary") {
    return kind === "invalid" ? "badge !bg-theme-danger-soft !text-theme-text border border-theme-warning-border"
      : "badge !bg-theme-warning-soft !text-theme-text";
  }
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
  const [editing, setEditing] = useState<{ id: number; name: string; type: ValueType } | null>(null);
  const [collapsed, setCollapsed] = useState<Set<number>>(new Set());
  const toggleCollapsed = (id: number) => setCollapsed((c) => {
    const n = new Set(c);
    if (n.has(id)) n.delete(id); else n.add(id);
    return n;
  });
  const descendants = (id: number): AiSuggestion[] => childrenOf(id).flatMap((k) => [k, ...descendants(k.id)]);
  const childrenOf = (id: number) => suggestions.filter((s) => s.parent_id === id);
  const byId = new Map(suggestions.map((s) => [s.id, s]));
  const isTop = (s: AiSuggestion) => s.parent_id != null && byId.get(s.parent_id)?.kind === "category";
  const categories = suggestions.filter((s) => s.kind === "category");

  const saveEdit = async (s: AiSuggestion) => {
    if (!editing) return;
    const data: SuggestionUpdate = { name: editing.name.trim() };
    if (s.kind === "value") {
      const [group, kind] = editing.type.split("-") as [AiValueGroup, AiValueKind];
      if (kind !== s.value_kind) data.value_kind = kind;
      if (isTop(s) && group !== groupOf(s)) data.value_group = group;
    }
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
              <select className="input text-sm w-auto" value={editing.type} aria-label={t("analysis.run.valueType")}
                data-testid="sugg-edit-kind" onChange={(e) => setEditing({ ...editing, type: e.target.value as ValueType })}>
                {(isTop(s) ? VALUE_TYPES : CHILD_KINDS.map((k) => `ec-${k}` as ValueType)).map((k) => (
                  <option key={k} value={k}>{t(`analysis.run.valueTypes.${k}`)}</option>
                ))}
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
              {!isCat && (groupOf(s) === "boundary" ? (
                <span className={`${kindClass(s.value_kind, "boundary")} ml-1.5`}>
                  {t(`analysis.run.boundaryKinds.${s.value_kind === "invalid" ? "invalid" : "valid"}`)}
                </span>
              ) : (
                <span className={`${kindClass(s.value_kind)} ml-1.5`}>{t(`analysis.run.kinds.${s.value_kind ?? "valid"}`)}</span>
              ))}
              {s.edited && <span className="badge ml-1.5">{t("analysis.run.edited")}</span>}
              <span className="block"><SourceInfo s={s} /></span>
            </button>
            {canWrite && (
              <ReviewButtons s={s} label={s.name} onStatus={(status) => void onUpdate(s, { status })}
                onReason={(reject_reason, reject_note) => void onUpdate(s, { reject_reason, reject_note })}
                onEdit={() => setEditing({ id: s.id, name: s.name, type: typeOf(s) })} />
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

  const category = (c: AiSuggestion) => {
    const kids = childrenOf(c.id);
    const groups = (["ec", "boundary"] as AiValueGroup[])
      .map((g) => ({ g, items: kids.filter((k) => groupOf(k) === g) }))
      .filter((x) => x.items.length > 0);
    const all = descendants(c.id);
    const isClosed = collapsed.has(c.id);
    return (
      <li key={c.id} className="flex flex-col gap-1.5" data-testid={`sugg-cat-${c.id}`}>
        <div className="flex items-start gap-1">
          {all.length > 0 && (
            <button type="button" className="mt-1.5 p-0.5 rounded text-theme-text-muted hover:text-theme-text"
              aria-expanded={!isClosed} aria-label={t(isClosed ? "analysis.run.expand" : "analysis.run.collapse", { name: c.name })}
              onClick={() => toggleCollapsed(c.id)} data-testid={`sugg-toggle-${c.id}`}>
              <ChevronRight className={`w-4 h-4 transition-transform ${isClosed ? "" : "rotate-90"}`} aria-hidden="true" />
            </button>
          )}
          <div className="flex-1 min-w-0">
            {row(c)}
            {isClosed && (
              <p className="text-xs text-theme-text-muted mt-1 ml-1" data-testid={`sugg-summary-${c.id}`}>
                {t("analysis.run.collapsedSummary", {
                  count: all.length, accepted: all.filter((x) => x.status === "accepted").length,
                  open: all.filter((x) => x.status === "open").length })}
              </p>
            )}
          </div>
        </div>
        {!isClosed && groups.map(({ g, items }) => (
          <div key={g} className="pl-5 flex flex-col gap-1.5" data-testid={`sugg-group-${c.id}-${g}`}>
            {groups.length > 1 || g === "boundary" ? (
              <p className="text-xs font-semibold text-theme-text-secondary mt-1">
                {t(`analysis.run.groups.${g}`)}{" "}
                <span className="font-normal text-theme-text-muted">· {t(`analysis.run.groupHint.${g}`)}</span>
              </p>
            ) : null}
            <ul className="flex flex-col gap-1.5" aria-label={`${c.name}: ${t(`analysis.run.groups.${g}`)}`}>
              {items.map((k) => branch(k, 1))}
            </ul>
          </div>
        ))}
      </li>
    );
  };

  return <ul className="flex flex-col gap-3">{categories.map(category)}</ul>;
}
