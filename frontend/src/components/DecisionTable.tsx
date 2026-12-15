import { useTranslation } from "react-i18next";
import { useEffect, useRef, useState } from "react";
// REQ-5003 + REQ-5004 + REQ-5005: Entscheidungstabelle-Komponente
// Layout: Ursachen oben, Wirkungen unten, Regeln als Spalten
// Boolean-Werte (Y/N) als Default, automatische Regelgenerierung
// REQ-5012: Constraint-Dialog Integration
// REQ-5021: Priorisierung von Wirkungen (Override)
import { useDecisionTableStore } from "../store/decisionTableStore";
import ConstraintDialog from "./ConstraintDialog";
import DecisionTableHelp from "./DecisionTableHelp";
import { CircleHelp, ClipboardList, Download, ListChecks, Search, ToggleLeft, TriangleAlert, Type } from "lucide-react";
import { decisionTableApi } from "../api/client";
import { useToastStore } from "./Toast";
import ModalFrame from "./ui/ModalFrame";

interface DecisionTableProps {
  projectId?: number;
}

/** Ursachen-Zelle mit einem Wert der Kategorie statt Y/N/- (Extended Entry). */
function isEntryValue(v: string | undefined): v is string {
  return !!v && v !== "Y" && v !== "N" && v !== "-";
}

export default function DecisionTable({ projectId }: DecisionTableProps) {
  const { t } = useTranslation();
  const causes = useDecisionTableStore((s) => s.causes);
  const effects = useDecisionTableStore((s) => s.effects);
  const generate = useDecisionTableStore((s) => s.generate);
  const rules = useDecisionTableStore((s) => s.rules);
  const loading = useDecisionTableStore((s) => s.loading);
  const error = useDecisionTableStore((s) => s.error);
  const updateEffect = useDecisionTableStore((s) => s.updateEffect);
  const updateCause = useDecisionTableStore((s) => s.updateCause);
  const stale = useDecisionTableStore((s) => s.stale);
  const saving = useDecisionTableStore((s) => s.saving);
  const saveError = useDecisionTableStore((s) => s.saveError);
  const persist = useDecisionTableStore((s) => s.persist);
  const toast = useToastStore();
  const [busy, setBusy] = useState(false);
  const [exportOpen, setExportOpen] = useState(false);
  // Rueckfrage vor "Regeln generieren", wenn schon Wirkungen eingetragen sind (sonst gingen sie verloren)
  const [regenerateAsk, setRegenerateAsk] = useState(false);
  const hasEffects = rules.some((r) => Object.values(r.effects ?? {}).some((v) => v != null && v !== ""));

  // REQ-5013/5014/5019/5020: Optimierungsfelder
  const checksum = useDecisionTableStore((s) => s.checksum);
  const contradictions = useDecisionTableStore((s) => s.contradictions);
  const gaps = useDecisionTableStore((s) => s.gaps);
  const collapsedCount = useDecisionTableStore((s) => s.collapsedCount);
  const runCollapse = useDecisionTableStore((s) => s.runCollapse);
  const runValidate = useDecisionTableStore((s) => s.runValidate);

  // REQ-5021: Priorisierung von Wirkungen
  const effectPriorities = useDecisionTableStore((s) => s.effectPriorities);
  const setEffectPriority = useDecisionTableStore((s) => s.setEffectPriority);

  // EPIC-20 Schulden: Text/Binar-Modus und Override
  const effectMode = useDecisionTableStore((s) => s.effectMode);
  const setEffectMode = useDecisionTableStore((s) => s.setEffectMode);
  const enableOverride = useDecisionTableStore((s) => s.enableOverride);
  const setEnableOverride = useDecisionTableStore((s) => s.setEnableOverride);

  // REQ-5012: Constraint-Dialog State
  const [showConstraintDialog, setShowConstraintDialog] = useState(false);
  const constraintsChanged = useRef(false);
  // Nach Aenderungen an Constraints die Tabelle neu erzeugen; eingetragene Wirkungen bleiben erhalten
  const closeConstraintDialog = async () => {
    setShowConstraintDialog(false);
    if (!constraintsChanged.current || projectId === undefined) return;
    constraintsChanged.current = false;
    if (rules.length === 0) return;
    await generate(projectId, { keepEffects: true });
    toast.add(t('decisionTableView.regeneratedAfterConstraints'), "success");
  };

  // Hilfe-Dialog State
  const [showHelpDialog, setShowHelpDialog] = useState(false);

  // REQ-5002/REQ-5003: Ursachen und Wirkungen des Projekts beim Oeffnen laden (ohne Projekt nichts)
  useEffect(() => {
    if (projectId === undefined) return;
    const store = useDecisionTableStore.getState?.() as { loadCategories?: (projectId: number) => Promise<void> } | undefined;
    void store?.loadCategories?.(projectId);
  }, [projectId]);

  // Ein Testfall je Regel; Wirkungen werden zum erwarteten Ergebnis
  async function takeOver() {
    if (projectId === undefined) return;
    setBusy(true);
    try {
      await persist();
      const result = await decisionTableApi.toTestcases(projectId);
      toast.add(t('decisionTableView.toTestcasesDone', { count: result.count }), "success");
    } catch (e) {
      toast.add(e instanceof Error ? e.message : String(e), "error");
    } finally {
      setBusy(false);
    }
  }

  async function exportTable(format: "csv" | "xlsx" | "markdown") {
    setExportOpen(false);
    if (projectId === undefined) return;
    try {
      await persist();
      const blob = await decisionTableApi.exportTable(projectId, format);
      const extension = format === "markdown" ? "md" : format;
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${t('decisionTableView.exportFileName')}.${extension}`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      toast.add(e instanceof Error ? e.message : String(e), "error");
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12 text-theme-text-secondary animate-pulse">
        {t('decisionTableView.loading')}
      </div>
    );
  }

  if (error) {
    return (
      <div className="px-4 py-3 bg-theme-danger/10 border border-theme-danger rounded-lg text-theme-danger text-sm">
        <div className="flex items-start gap-2">
          <TriangleAlert className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
          <div>
            <p className="font-medium">{t('decisionTableView.generateError')}</p>
            <p className="mt-1 text-xs">{error}</p>
            <p className="mt-2 text-xs text-theme-text-secondary">
              {t('decisionTableView.tip')}
            </p>
          </div>
        </div>
      </div>
    );
  }

  if (rules.length === 0 && causes.length === 0 && effects.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-theme-text-secondary">
        <ClipboardList className="w-8 h-8 mb-2 text-theme-text-muted" aria-hidden="true" />
        <p className="text-sm font-medium">{t('decisionTableView.emptyTitle')}</p>
        <p className="text-xs mt-1">
          {t('decisionTableView.emptyHint')}
        </p>
      </div>
    );
  }

  return (
    <div>
      {/* REQ-5013/5014/5019/5020: Optimierung – Collapsing + Validation */}
      {projectId !== undefined && (
        <div className="mb-4 space-y-3">
          {/* Buttons */}
          <div className="flex gap-2">
            <button
              onClick={() => (hasEffects ? setRegenerateAsk(true) : void generate?.(projectId))}
              className="px-3 py-1.5 text-sm bg-theme-accent text-white rounded-md hover:opacity-90 transition-opacity"
              aria-label={t('decisionTableView.generate')}
            >
              {t('decisionTableView.generate')}
            </button>
            {regenerateAsk && (
              <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
                <ModalFrame aria-labelledby="dt-regenerate-title" onClose={() => setRegenerateAsk(false)}
                  className="bg-theme-surface rounded-2xl shadow-xl max-w-md w-full mx-4 p-6 border border-theme-border">
                  <h3 id="dt-regenerate-title" className="text-lg font-semibold text-theme-text mb-3">
                    {t('decisionTableView.regenerateTitle')}
                  </h3>
                  <p className="text-sm text-theme-text-secondary mb-5">{t('decisionTableView.regenerateText')}</p>
                  <div className="flex flex-col gap-2">
                    <button type="button" className="btn-primary" autoFocus
                      onClick={() => { setRegenerateAsk(false); void generate?.(projectId, { keepEffects: true }); }}>
                      {t('decisionTableView.regenerateKeep')}
                    </button>
                    <button type="button" className="btn-danger"
                      onClick={() => { setRegenerateAsk(false); void generate?.(projectId); }}>
                      {t('decisionTableView.regenerateDiscard')}
                    </button>
                    <button type="button" className="btn-secondary" onClick={() => setRegenerateAsk(false)}>
                      {t('decisionTableView.regenerateCancel')}
                    </button>
                  </div>
                </ModalFrame>
              </div>
            )}
            <button
              onClick={() => void runCollapse(projectId)}
              className="px-3 py-1.5 text-sm bg-theme-accent text-white rounded-md hover:opacity-90 transition-opacity"
              aria-label={t('decisionTableView.collapse')}
            >
              {t('decisionTableView.collapse')}{collapsedCount > 0 && ` (${t('decisionTableView.collapsedCount', { count: collapsedCount })})`}
            </button>
            <button
              onClick={() => void runValidate(projectId)}
              className="px-3 py-1.5 text-sm border border-theme-border text-theme-text rounded-md hover:bg-theme-surface-hover transition-colors"
              aria-label={t('decisionTableView.validateLabel')}
            >
              <Search className="w-4 h-4 inline-block align-[-3px] mr-1" aria-hidden="true" />{t('decisionTableView.validate')}
            </button>
            <button
              onClick={() => setShowHelpDialog(true)}
              className="px-3 py-1.5 text-sm border border-theme-border text-theme-text rounded-md hover:bg-theme-surface-hover transition-colors"
              aria-label={t('decisionTableView.help')}
            >
              <CircleHelp className="w-4 h-4 inline-block align-[-3px] mr-1" aria-hidden="true" />{t('decisionTableView.helpLabel')}
            </button>
          </div>

          {/* Gespeicherte Tabelle weiterverwenden: als Testfaelle uebernehmen oder als Datei exportieren */}
          {rules.length > 0 && (
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={busy || stale}
                onClick={() => void takeOver()}
                className="btn-primary"
                title={t('decisionTableView.toTestcasesHint')}
              >
                <ListChecks className="w-4 h-4" aria-hidden="true" />{t('decisionTableView.toTestcases')}
              </button>
              <div className="relative">
                <button
                  type="button"
                  className="btn-secondary"
                  aria-haspopup="menu"
                  aria-expanded={exportOpen}
                  onClick={() => setExportOpen((open) => !open)}
                >
                  <Download className="w-4 h-4" aria-hidden="true" />{t('decisionTableView.exportTable')}
                </button>
                {exportOpen && (
                  <ul role="menu" className="absolute z-20 mt-1 min-w-[12rem] card py-1">
                    {(["csv", "xlsx", "markdown"] as const).map((format) => (
                      <li key={format} role="none">
                        <button
                          type="button"
                          role="menuitem"
                          className="w-full text-left px-3 py-1.5 text-sm text-theme-text hover:bg-theme-surface-hover"
                          onClick={() => void exportTable(format)}
                        >
                          {t(`decisionTableView.exportFormats.${format}`)}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              <span className="text-xs text-theme-text-secondary" aria-live="polite">
                {saving ? t('decisionTableView.saving') : saveError ? t('decisionTableView.saveFailed') : t('decisionTableView.saved')}
              </span>
            </div>
          )}
          {stale && rules.length > 0 && (
            <div className="banner banner-warning text-sm" role="status">
              <TriangleAlert className="w-4 h-4 mt-0.5 shrink-0 text-theme-warning" aria-hidden="true" />
              <span>{t('decisionTableView.staleHint')}</span>
            </div>
          )}

          {/* Checksum-Anzeige */}
          {checksum && (
            <div
              className={`p-3 rounded ${
                checksum.status === "complete"
                  ? "bg-theme-success-soft border border-theme-success-border text-theme-success"
                  : checksum.status === "overlap"
                    ? "bg-theme-warning-soft border border-theme-warning-border text-theme-warning"
                    : "bg-theme-danger-soft border border-theme-danger-border text-theme-danger"
              }`}
            >
              <strong>{t('decisionTableView.checksum')}</strong> {checksum.checksum} / {checksum.expected} –{" "}
              {checksum.message}
            </div>
          )}

          {/* Widersprueche */}
          {contradictions.length > 0 && (
            <div className="space-y-1">
              {contradictions.map((c, i) => (
                <div
                  key={i}
                  className="p-2 bg-theme-danger-soft border border-theme-danger-border text-theme-danger rounded text-sm"
                >
                  <TriangleAlert className="w-4 h-4 inline-block align-[-3px] mr-1" aria-hidden="true" />{c.message}
                </div>
              ))}
            </div>
          )}

          {/* Luecken */}
          {gaps.length > 0 && (
            <div className="p-2 bg-theme-warning-soft border border-theme-warning-border text-theme-warning rounded">
              <p className="text-sm font-medium">{t('decisionTableView.gaps', { count: gaps.length })}</p>
              <div className="max-h-32 overflow-y-auto mt-1">
                {gaps.map((g, i) => (
                  <p key={i} className="text-xs">
                    {g.message}
                  </p>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* REQ-5012: Constraint-Button */}
      {projectId !== undefined && (
        <div className="mb-3 flex justify-end">
          <button
            onClick={() => setShowConstraintDialog(true)}
            className="px-3 py-1.5 text-sm bg-theme-accent text-white rounded-md hover:opacity-90 transition-opacity"
            aria-label={t('decisionTableView.addConstraint')}
          >
            {t('decisionTableView.addConstraint')}
          </button>
        </div>
      )}

      {/* EPIC-20 Schulden: Text/Binar Toggle + Override */}
      <div className="flex gap-2 mb-3 flex-wrap">
        <button
          onClick={() => setEffectMode(effectMode === "binary" ? "text" : "binary")}
          className="px-3 py-1.5 text-sm border border-theme-border rounded-md text-theme-text hover:bg-theme-surface-hover"
        >
          {effectMode === "binary"
            ? <><Type className="w-4 h-4 inline-block align-[-3px] mr-1" aria-hidden="true" />{t('decisionTableView.textMode')}</>
            : <><ToggleLeft className="w-4 h-4 inline-block align-[-3px] mr-1" aria-hidden="true" />{t('decisionTableView.binaryMode')}</>}
        </button>

        <button
          onClick={() => setEnableOverride(!enableOverride)}
          className={`px-3 py-1.5 text-sm rounded-md ${enableOverride ? "bg-theme-danger-fill text-white" : "border border-theme-border text-theme-text hover:bg-theme-surface-hover"}`}
        >
          {enableOverride ? t('decisionTableView.overrideActive') : t('decisionTableView.overrideMode')}
        </button>
      </div>

      {enableOverride && (
        <div className="p-2 mb-3 bg-theme-danger-soft border border-theme-danger-border text-theme-danger rounded text-sm">
          <TriangleAlert className="w-4 h-4 inline-block align-[-3px] mr-1" aria-hidden="true" />{t('decisionTableView.overrideHint')}
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-theme-border shadow-sm">
        <table className="w-full border-collapse text-sm">
          <caption className="sr-only">{t('decisionTableView.caption')}</caption>
          <thead>
            <tr>
              <th scope="col"
                rowSpan={causes.length > 0 || effects.length > 0 ? 2 : 1}
                className="sticky left-0 z-10 bg-theme-surface border border-theme-border p-2 font-semibold text-theme-text min-w-[140px] text-left"
              >
                {t('decisionTableView.rule')}
              </th>
              {rules.map((rule) => (
                <th scope="col"
                  key={rule.id}
                  className="border border-theme-border p-1 text-center min-w-[60px] font-medium text-theme-text"
                >
                  R{rule.id}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {/* REQ-5003: Ursachenzellen (oben) */}
            {causes.map((cause) => (
              <tr key={cause.id}>
                <th scope="row" className="sticky left-0 z-10 bg-theme-surface-hover border border-theme-border p-2 font-medium text-left text-theme-text">
                  {cause.name}
                </th>
                {rules.map((rule) => (
                  <td key={rule.id} className="border border-theme-border p-1 text-center">
                    <select
                      value={rule.causes[cause.id] ?? "Y"}
                      onChange={(e) => updateCause(rule.id, cause.id, e.target.value)}
                      className="w-full text-center bg-transparent text-theme-text cursor-pointer focus:outline-none focus:ring-1 focus:ring-theme-accent rounded"
                      aria-label={t('decisionTableView.ruleCell', { id: rule.id, name: cause.name })}
                    >
                      <option value="Y">{"Y"}</option>
                      <option value="N">{"N"}</option>
                      <option value="-">—</option>
                      {/* Extended Entry (z. B. aus der Anforderungs-Analyse): gespeicherter Wert der Kategorie */}
                      {isEntryValue(rule.causes[cause.id]) && (
                        <option value={rule.causes[cause.id]}>{rule.causes[cause.id]}</option>
                      )}
                    </select>
                  </td>
                ))}
              </tr>
            ))}

            {/* REQ-5003: Trennlinie zwischen Ursachen und Wirkungen */}
            {causes.length > 0 && effects.length > 0 && (
              <tr>
                <td
                  colSpan={rules.length + 1}
                  className="border-t-2 border-b-2 border-theme-border bg-theme-surface-2 p-1 text-xs text-theme-text-secondary text-center"
                >
                  ───────────── {t('decisionTableView.separator')} ─────────────
                </td>
              </tr>
            )}

            {/* REQ-5003: Wirkungszellen (unten) – initial leer */}
            {effects.map((effect) => (
              <tr key={effect.id}>
                <th scope="row" className="sticky left-0 z-10 bg-theme-surface-hover border border-theme-border p-2 font-medium text-left text-theme-text">
                  <div className="flex items-center gap-2">
                    <span>{effect.name}</span>
                    {/* REQ-5021: Prioritaets-Selector fuer Wirkung */}
                    <select
                      value={effectPriorities[effect.id] ?? 999}
                      onChange={(e) => setEffectPriority(effect.id, parseInt(e.target.value))}
                      className="text-xs border border-theme-border rounded px-1 py-0.5 bg-theme-surface-2 text-theme-text"
                      aria-label={t('decisionTableView.priorityFor', { name: effect.name })}
                      title={t('decisionTableView.priorityHint')}
                    >
                      <option value={999}>{t('decisionTableView.none')}</option>
                      {Array.from({ length: effects.length }, (_, i) => (
                        <option key={i + 1} value={i + 1}>
                          Prio {i + 1}
                        </option>
                      ))}
                    </select>
                  </div>
                </th>
                {rules.map((rule) => (
                  <td key={rule.id} className="border border-theme-border p-1 text-center">
                    {effectMode === "text" ? (
                      <>
                        <input
                          type="text"
                          value={(rule.effects[effect.id] as string) || ""}
                          onChange={(e) => updateEffect(rule.id, effect.id, e.target.value || null)}
                          className="w-full min-w-[7.5rem] text-center text-sm bg-transparent text-theme-text"
                          placeholder={t('decisionTableView.effectPlaceholder')}
                          list={`effect-datalist-${effect.id}`}
                          aria-label={t('decisionTableView.ruleCell', { id: rule.id, name: effect.name })}
                        />
                        <datalist id={`effect-datalist-${effect.id}`}>
                          {effect.values?.map((v: string) => (
                            <option key={v} value={v} />
                          ))}
                        </datalist>
                      </>
                    ) : (
                      <select
                        value={(rule.effects[effect.id] as string) || ""}
                        onChange={(e) =>
                          updateEffect(
                            rule.id,
                            effect.id,
                            e.target.value ? (e.target.value as string | null) : null
                          )
                        }
                        className="w-full text-center bg-transparent text-theme-text cursor-pointer focus:outline-none focus:ring-1 focus:ring-theme-accent rounded"
                        aria-label={t('decisionTableView.ruleCell', { id: rule.id, name: effect.name })}
                      >
                        <option value="">·</option>
                        <option value="X">{"X"}</option>
                        <option value="-">—</option>
                      </select>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* REQ-5012: Constraint-Dialog Modal */}
      {showConstraintDialog && projectId !== undefined && (
        <ConstraintDialog
          projectId={projectId}
          onChanged={() => { constraintsChanged.current = true; }}
          onClose={() => { void closeConstraintDialog(); }}
        />
      )}

      {/* Hilfe-Dialog */}
      {showHelpDialog && (
        <DecisionTableHelp onClose={() => setShowHelpDialog(false)} />
      )}
    </div>
  );
}