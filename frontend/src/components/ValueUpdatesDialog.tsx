// Wertreferenzierung: geänderte Werte in Testfälle übernehmen.
// Nach dem Umbenennen eines Werts bleiben die Testfälle zunächst unverändert. Der Dialog fragt nach
// und zeigt bei mehreren offenen Änderungen eine Auswahl (je Änderung und je Generierung).
// Die Übernahme ist ein Rückgängig-Schritt im Projektverlauf.
import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { ArrowRight, RefreshCw } from "lucide-react";
import { valueUpdatesApi } from "../api/client";
import type { ValueUpdateApplyResult, ValueUpdateItem, ValueUpdateSelection } from "../api/client";
import { useProjectHistory } from "../store/projectHistoryStore";
import { errorText } from "../lib/errorText";
import ModalFrame from "./ui/ModalFrame";

interface Props {
  projectId: number;
  /** Diese Werte (z. B. gerade umbenannt) sind vorausgewählt; ist keiner offen, schließt der Dialog still */
  focusValueIds?: number[];
  /** Aus einer Generierung geöffnet: nur deren Testfälle vorausgewählt */
  focusGenerationId?: number;
  onClose(): void;
  onApplied?(result: ValueUpdateApplyResult): void;
}

/** Hinweis an einer Generierung: Testfälle enthalten noch alte Werte */
export function ValueUpdatesBadge({ generationId, count, onOpen }: { generationId: number; count?: number; onOpen(): void }) {
  const { t } = useTranslation();
  if (!count) return null;
  return (
    <button type="button" onClick={onOpen} title={t("valueUpdates.badgeTitle")} data-testid={`value-updates-${generationId}`}
      className="mt-1 ml-1 inline-flex items-center gap-1 px-2 py-0.5 text-xs rounded-full border border-theme-warning-border bg-theme-warning-soft text-theme-warning hover:opacity-90">
      <RefreshCw className="w-3.5 h-3.5" aria-hidden="true" />
      {t("valueUpdates.badge", { count })}
    </button>
  );
}

const keyOf = (i: ValueUpdateItem) => `${i.value_id}-${i.old_value}`;

function preselect(items: ValueUpdateItem[], focusValueIds?: number[], focusGenerationId?: number) {
  const sel = new Map<string, Set<number>>();
  for (const item of items) {
    if (focusGenerationId !== undefined) {
      if (item.generations.some((g) => g.id === focusGenerationId)) sel.set(keyOf(item), new Set([focusGenerationId]));
    } else if (focusValueIds?.includes(item.value_id)) {
      sel.set(keyOf(item), new Set(item.generations.map((g) => g.id)));
    }
  }
  return sel;
}

export default function ValueUpdatesDialog({ projectId, focusValueIds, focusGenerationId, onClose, onApplied }: Props) {
  const { t } = useTranslation();
  const [items, setItems] = useState<ValueUpdateItem[] | null>(null);
  const [selected, setSelected] = useState<Map<string, Set<number>>>(new Map());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  // Vorauswahl gilt nur beim Öffnen; spätere Änderungen der Props laden nicht neu
  const [focus] = useState({ values: focusValueIds, generation: focusGenerationId });
  const closeRef = useRef(onClose);
  useEffect(() => { closeRef.current = onClose; }, [onClose]);

  useEffect(() => {
    let alive = true;
    valueUpdatesApi.list(projectId)
      .then((list) => {
        if (!alive) return;
        const relevant = focus.values === undefined || list.some((i) => focus.values?.includes(i.value_id));
        if (list.length === 0 || !relevant) { closeRef.current(); return; }
        setItems(list);
        setSelected(preselect(list, focus.values, focus.generation));
      })
      .catch((e) => { if (alive) { setItems([]); setError(e); } });
    return () => { alive = false; };
  }, [projectId, focus]);

  const selection = useMemo<ValueUpdateSelection[]>(() => (items ?? []).flatMap((item) => {
    const gens = selected.get(keyOf(item));
    if (!gens || gens.size === 0) return [];
    const ids = item.generations.map((g) => g.id).filter((id) => gens.has(id));
    return ids.length === item.generations.length
      ? [{ value_id: item.value_id, old_value: item.old_value }]
      : [{ value_id: item.value_id, old_value: item.old_value, generation_ids: ids }];
  }), [items, selected]);

  const toggleItem = (item: ValueUpdateItem) => setSelected((prev) => {
    const next = new Map(prev);
    if (next.has(keyOf(item))) next.delete(keyOf(item));
    else next.set(keyOf(item), new Set(item.generations.map((g) => g.id)));
    return next;
  });

  const toggleGeneration = (item: ValueUpdateItem, gid: number) => setSelected((prev) => {
    const next = new Map(prev);
    const gens = new Set(next.get(keyOf(item)) ?? []);
    if (gens.has(gid)) gens.delete(gid); else gens.add(gid);
    if (gens.size === 0) next.delete(keyOf(item)); else next.set(keyOf(item), gens);
    return next;
  });

  const selectAll = () => setSelected(new Map((items ?? []).map((i) => [keyOf(i), new Set(i.generations.map((g) => g.id))])));

  const apply = async () => {
    if (selection.length === 0) return;
    setBusy(true);
    setError(null);
    try {
      const chosen = selection;
      const result = await valueUpdatesApi.apply(projectId, chosen);
      // Rückgängig nur im Verlauf des geöffneten Projekts (die Seite „Generierungen“ bietet es im Hinweis an)
      if (result.change_set_id !== null && useProjectHistory.getState().projectId === projectId) {
        let changeSetId: number | null = result.change_set_id;
        useProjectHistory.getState().push({
          label: "applyValueUpdates",
          undo: async () => { if (changeSetId !== null) await valueUpdatesApi.revert(projectId, changeSetId); },
          redo: async () => { changeSetId = (await valueUpdatesApi.apply(projectId, chosen)).change_set_id; },
        });
      }
      // Alle Bereiche (Generierungen, Testfälle) laden neu
      useProjectHistory.setState((s) => ({ revision: s.revision + 1 }));
      onApplied?.(result);
      onClose();
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  if (items === null) return null;
  const errorMessage = error ? errorText(error, t("valueUpdates.error")) : null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <ModalFrame aria-labelledby="value-updates-title" onClose={onClose}
        className="bg-theme-surface rounded-2xl shadow-xl max-w-2xl w-full mx-4 p-6 border border-theme-border">
        <h2 id="value-updates-title" className="text-lg font-semibold text-theme-text">{t("valueUpdates.title")}</h2>
        <p className="mt-1 text-sm text-theme-text-secondary">{t("valueUpdates.intro")}</p>
        {items.length > 1 && (
          <button type="button" onClick={selectAll} data-testid="value-updates-all"
            className="mt-3 text-sm text-theme-link underline">
            {t("valueUpdates.selectAll")}
          </button>
        )}
        <ul className="mt-3 max-h-96 overflow-auto divide-y divide-theme-border">
          {items.map((item) => {
            const key = keyOf(item);
            const gens = selected.get(key);
            return (
              <li key={key} className="py-2" data-testid={`value-update-${key}`}>
                <label className="flex items-start gap-2 text-sm text-theme-text">
                  <input type="checkbox" className="mt-1" checked={!!gens} onChange={() => toggleItem(item)}
                    data-testid={`value-update-check-${key}`} />
                  <span>
                    <span className="font-medium">{item.category_name}</span>:{" "}
                    <span className="line-through text-theme-text-muted">{item.old_value}</span>
                    <ArrowRight className="inline w-3.5 h-3.5 mx-1" aria-label={t("valueUpdates.becomes")} />
                    <span className="font-medium">{item.new_value}</span>
                    <span className="block text-xs text-theme-text-muted">
                      {t("valueUpdates.usage", { count: item.testcases, generations: item.generations.length })}
                    </span>
                  </span>
                </label>
                <ul className="mt-1 ml-7 space-y-0.5">
                  {item.generations.map((g) => (
                    <li key={g.id}>
                      <label className="flex items-center gap-2 text-xs text-theme-text-secondary">
                        <input type="checkbox" checked={!!gens?.has(g.id)} onChange={() => toggleGeneration(item, g.id)}
                          data-testid={`value-update-gen-${key}-${g.id}`} />
                        {g.name} · {t("valueUpdates.testcases", { count: g.testcases })}
                      </label>
                    </li>
                  ))}
                </ul>
              </li>
            );
          })}
        </ul>
        {errorMessage && <p role="alert" className="mt-3 text-sm text-theme-danger">{errorMessage}</p>}
        <div className="mt-4 flex gap-2 justify-end">
          <button type="button" onClick={onClose} data-testid="value-updates-later"
            className="px-4 py-2 text-sm font-medium text-theme-text-muted bg-theme-surface-hover rounded-md border border-theme-border">
            {t("valueUpdates.later")}
          </button>
          <button type="button" onClick={apply} disabled={busy || selection.length === 0} data-testid="value-updates-apply"
            className="px-4 py-2 text-sm font-medium text-theme-accent-text bg-theme-accent rounded-md disabled:opacity-50">
            {busy ? t("valueUpdates.applying") : t("valueUpdates.apply")}
          </button>
        </div>
      </ModalFrame>
    </div>
  );
}
