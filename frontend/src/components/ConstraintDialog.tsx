// REQ-5012: Constraint-Dialog
// - Links: Auswahlliste aller Ursachen/Wirkungen (Checkboxen)
// - Rechts: Dropdown fuer Constraint-Typ (E, I, O, R, M)
// - Validierung: R/M brauchen genau 2, E/I/O brauchen mind. 2

import { useTranslation } from "react-i18next";
import { useState, useEffect } from "react";
import { useDecisionTableStore } from "../store/decisionTableStore";
import { constraintsApi } from "../api/client";
import type { Constraint } from "../api/client";
import ModalFrame from "./ui/ModalFrame";

interface ConstraintDialogProps {
  projectId: number;
  onClose: () => void;
  /** Constraints wurden angelegt oder geloescht */
  onChanged?: () => void;
}

interface ConstraintType {
  value: "E" | "O" | "I" | "R" | "M";
  minSelect: number;
  maxSelect: number;
  mode: "cause" | "effect";
}

const HELP_KEY = "great_constraint_help";

const CONSTRAINT_TYPES: ConstraintType[] = [
  { value: "E", minSelect: 2, maxSelect: Infinity, mode: "cause" },
  { value: "O", minSelect: 2, maxSelect: Infinity, mode: "cause" },
  { value: "I", minSelect: 2, maxSelect: Infinity, mode: "cause" },
  { value: "R", minSelect: 2, maxSelect: 2, mode: "cause" },
  { value: "M", minSelect: 2, maxSelect: 2, mode: "effect" },
];

export default function ConstraintDialog({ projectId, onClose, onChanged }: ConstraintDialogProps) {
  const { t } = useTranslation();
  const causes = useDecisionTableStore((s) => s.causes);
  const effects = useDecisionTableStore((s) => s.effects);

  const [selectedItems, setSelectedItems] = useState<number[]>([]);
  const [constraintType, setConstraintType] = useState("E");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [existingConstraints, setExistingConstraints] = useState<Constraint[]>([]);
  // Erklaerung zum gewaehlten Typ ein-/ausblenden (Einstellung je Browser merken)
  const [showHelp, setShowHelp] = useState<boolean>(() => {
    try { return localStorage.getItem(HELP_KEY) !== "0"; } catch { return true; }
  });
  const toggleHelp = (value: boolean) => {
    setShowHelp(value);
    try { localStorage.setItem(HELP_KEY, value ? "1" : "0"); } catch { /* ohne Speicher nur fuer diese Sitzung */ }
  };

  const currentType = CONSTRAINT_TYPES.find((t) => t.value === constraintType);
  const items = currentType?.mode === "effect" ? effects : causes;

  // Lade bestehende Constraints
  useEffect(() => {
    constraintsApi.list(projectId)
      .then(setExistingConstraints)
      .catch(() => {});
  }, [projectId]);

  function validate(): boolean {
    if (!currentType) return false;
    if (selectedItems.length < currentType.minSelect) {
      setError(t('constraintDialog.minSelect', { count: currentType.minSelect }));
      return false;
    }
    if (selectedItems.length > currentType.maxSelect) {
      setError(t('constraintDialog.maxSelect', { count: currentType.maxSelect }));
      return false;
    }
    setError(null);
    return true;
  }

  async function handleSubmit() {
    if (!validate()) return;
    setLoading(true);

    const targets =
      constraintType === "R" || constraintType === "M"
        ? { from: selectedItems[0], to: selectedItems[1] }
        : selectedItems;

    try {
      await constraintsApi.create(projectId, {
        constraint_type: constraintType,
        targets,
        description: description || undefined,
      });
      setSelectedItems([]);
      setDescription("");
      setConstraintType("E");
      // Reload constraints
      setExistingConstraints(await constraintsApi.list(projectId));
      onChanged?.();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : t('constraintDialog.error'));
    } finally {
      setLoading(false);
    }
  }

  async function handleDelete(id: number) {
    try {
      await constraintsApi.delete(id);
      setExistingConstraints(await constraintsApi.list(projectId));
      onChanged?.();
    } catch {
      // silently fail on delete error
    }
  }

  // Namen in Ursachen UND Wirkungen suchen: die Liste zeigt Constraints beider Arten
  function getItemName(id: number): string {
    const item = items.find((i) => i.id === id) ?? [...causes, ...effects].find((i) => i.id === id);
    return item ? item.name : `#${id}`;
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
      <ModalFrame aria-labelledby="constraint-dialog-title" onClose={onClose} className="bg-theme-surface rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-[85vh] flex flex-col">
        <div className="p-6 overflow-y-auto min-h-0">
          <div className="flex items-center justify-between mb-4">
            <h2 id="constraint-dialog-title" className="text-xl font-bold text-theme-text">{t('constraintDialog.title')}</h2>
            <button
              onClick={onClose}
              className="text-theme-text-secondary hover:text-theme-text"
              aria-label={t('constraintDialog.close')}
            >
              ✕
            </button>
          </div>

          {/* Constraint-Typ Auswahl */}
          <div className="mb-4">
            <label htmlFor="cd-field-1" className="block text-sm font-medium text-theme-text mb-1">{t('constraintDialog.type')}</label>
            <select id="cd-field-1"
              value={constraintType}
              onChange={(e) => {
                setConstraintType(e.target.value);
                setSelectedItems([]);
                setError(null);
              }}
              className="w-full rounded-md border border-theme-border px-3 py-2 text-theme-text bg-theme-surface-2"
            >
              {CONSTRAINT_TYPES.map((ct) => (
                <option key={ct.value} value={ct.value}>
                  {t(`constraintDialog.types.${ct.value}`)}
                </option>
              ))}
            </select>
          </div>

          {/* Items-Auswahl */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-theme-text mb-1">
              {currentType?.mode === "effect" ? t('constraintDialog.selectEffects') : t('constraintDialog.selectCauses')}
              {constraintType === "R" && (
                <span className="text-xs text-theme-text-secondary ml-2">
                  {t('constraintDialog.hintR')}
                </span>
              )}
              {constraintType === "M" && (
                <span className="text-xs text-theme-text-secondary ml-2">
                  {t('constraintDialog.hintM')}
                </span>
              )}
            </label>
            <div className="border border-theme-border rounded-md max-h-40 overflow-y-auto">
              {items.map((item) => (
                <label
                  key={item.id}
                  className="flex items-center gap-2 px-3 py-2 hover:bg-theme-surface-hover cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={selectedItems.includes(item.id)}
                    onChange={() => {
                      setSelectedItems((prev) =>
                        prev.includes(item.id)
                          ? prev.filter((id) => id !== item.id)
                          : prev.length < (currentType?.maxSelect ?? Infinity)
                            ? [...prev, item.id]
                            : prev
                      );
                      setError(null);
                    }}
                    className="rounded border-theme-border"
                  />
                  <span className="text-sm text-theme-text">{getItemName(item.id)}</span>
                </label>
              ))}
            </div>
            {selectedItems.length > 0 && (
              <p className="text-xs text-theme-text-secondary mt-1">
                {t('constraintDialog.selected', { names: selectedItems.map((id) => getItemName(id)).join(", ") })}
              </p>
            )}
          </div>

          {/* Beschreibung */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-theme-text mb-1">
              {t('constraintDialog.description')}
            </label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded-md border border-theme-border px-3 py-2 text-theme-text bg-theme-surface-2"
              placeholder={t('constraintDialog.descriptionPlaceholder')}
            />
          </div>

          {error && <p className="text-sm text-theme-danger mb-2">{error}</p>}

          <div className="flex justify-end gap-2">
            <button
              onClick={onClose}
              className="px-4 py-2 text-sm text-theme-text-secondary hover:text-theme-text"
            >
              {t('constraintDialog.cancel')}
            </button>
            <button
              onClick={handleSubmit}
              disabled={loading}
              className="px-4 py-2 text-sm bg-theme-accent text-white rounded-md hover:opacity-90 disabled:opacity-50"
            >
              {loading ? "…" : t('constraintDialog.add')}
            </button>
          </div>

          {/* Bestehende Constraints */}
          {existingConstraints.length > 0 && (
            <div className="mt-6 pt-4 border-t border-theme-border">
              <h3 className="text-sm font-semibold text-theme-text mb-2">
                {t('constraintDialog.existing')}
              </h3>
              <ul className="space-y-1">
                {existingConstraints.map((c) => (
                  <li key={c.id} className="flex items-center justify-between text-sm">
                    <span className="text-theme-text">
                      <span className="font-mono bg-theme-surface-2 px-1 rounded">{c.type}</span>
                      {" "}–{" "}
                      {Array.isArray(c.targets)
                        ? c.targets.map((id) => getItemName(id)).join(", ")
                        : `${getItemName(c.targets.from)} → ${getItemName(c.targets.to)}`}
                      {c.description && (
                        <span className="text-theme-text-secondary ml-1">({c.description})</span>
                      )}
                    </span>
                    <button
                      onClick={() => handleDelete(c.id)}
                      className="text-theme-danger hover:underline text-xs"
                    >
                      {t('constraintDialog.delete')}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

        </div>

        {/* Erklaerung zum gewaehlten Constraint-Typ: fester Fussbereich, bleibt beim Scrollen sichtbar */}
        <div className="px-6 py-3 border-t border-theme-border shrink-0">
          <label className="flex items-center gap-2 text-sm text-theme-text cursor-pointer">
            <input type="checkbox" checked={showHelp} onChange={(e) => toggleHelp(e.target.checked)}
              className="rounded border-theme-border" />
            {t('constraintDialog.help.toggle')}
          </label>
          {showHelp && (
            <div className="mt-3 rounded-lg bg-theme-surface-2 border border-theme-border p-3 text-sm" data-testid="constraint-help">
              <p className="font-medium text-theme-text">{t(`constraintDialog.types.${constraintType}`)}</p>
              <p className="mt-1 text-theme-text-secondary">{t(`constraintDialog.help.${constraintType}.text`)}</p>
              <p className="mt-2 text-theme-text-secondary">
                <span className="font-medium text-theme-text">{t('constraintDialog.help.exampleLabel')}: </span>
                {t(`constraintDialog.help.${constraintType}.example`)}
              </p>
            </div>
          )}
        </div>
      </ModalFrame>
    </div>
  );
}