// REQ-1208 + REQ-1214 + REQ-2001 + REQ-2004 + REQ-3052 + REQ-4016: Testfall-Generierung mit Office-ähnlicher Tabelle
// REQ-6005 Slice 3: i18n Datums-/Zahlenformate, Export-Spaltenkoepfe
import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { generateApi, logicalConstraintsApi, oracleRulesApi, rulesApi, seedApi } from "../api/client";
import type { OracleCheckIssue, OracleCheckResult, RiskDistribution } from "../api/client";
import OracleCheckPanel, { describeIssue } from "./OracleCheckPanel";
import type { ResultSource, SeedSetList } from "../types";
import { useGenerateStore } from "../store/generateStore";
import { useDecisionTableStore } from "../store/decisionTableStore";
import { useSortableTable } from "../hooks/useSortableTable";
import { useFormattedNumber } from "../hooks/useFormattedNumber";
import type { Strategy } from "../types";
import { CircleAlert, Download, Hand, ListChecks, ListOrdered, Pencil, RefreshCw, Search, TriangleAlert, Wand2 } from "lucide-react";
import { useToastStore } from "./Toast";
import { useShallow } from "zustand/react/shallow";
import { ApiError } from "../api/ApiError";
import { errorText } from "../lib/errorText";
import { downloadBlob } from "../lib/classificationTreeExport";
import { useTourStore } from "../store/tourStore";
import AuditTooltip from "./AuditTooltip";
import { DeltaBadge } from "./StableDelta";

// Bezeichnungen kommen aus den Uebersetzungen (testCasePanel.strategies.*)
const STRATEGIES: { value: Strategy }[] = [
  { value: "each" },
  { value: "linear" },
  { value: "all" },
  { value: "pairwise" },
  { value: "t_wise" }, // BUG-3 BLOCKER
  { value: "mcdc" }, // BUG-3 BLOCKER
  { value: "risk_based" },
];

// REQ-6009: Seeds bei Pairwise, T-Wise, Each Choice oder Linear
const SEED_STRATEGIES: Strategy[] = ["each", "linear", "pairwise", "t_wise"];

/** Fehlertext für Hinweise: Servermeldung eines ApiError, sonst der Text des Fehlers */
const messageOf = (e: unknown) => (e instanceof ApiError ? e.message : String(e));

interface Props { projectId: number; /** Leser: Generieren nicht anbieten */ readOnly?: boolean; }

export default function TestCasePanel({ projectId, readOnly = false }: Props) {
  const { t, i18n } = useTranslation();
  const { formatNumber } = useFormattedNumber({ minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const {
    testcases, count, loading, error, strategy, setStrategy, generate,
    generations, generationsLoading, fetchGenerations, loadGeneration, generationId, renameGeneration,
    riskSummary, // REQ-3051
    resultCategories,
    updateAssignment,
    renameTestcase, renameAllTestcases,
    warnings, // BUG R-05
    singleError, setSingleError,
  } = useGenerateStore(useShallow((s) => ({
    testcases: s.testcases,
    count: s.count,
    loading: s.loading,
    error: s.error,
    strategy: s.strategy,
    setStrategy: s.setStrategy,
    generate: s.generate,
    generations: s.generations,
    generationsLoading: s.generationsLoading,
    fetchGenerations: s.fetchGenerations,
    loadGeneration: s.loadGeneration,
    generationId: s.generationId,
    renameGeneration: s.renameGeneration,
    riskSummary: s.riskSummary,
    resultCategories: s.resultCategories,
    updateAssignment: s.updateAssignment,
    renameTestcase: s.renameTestcase,
    renameAllTestcases: s.renameAllTestcases,
    warnings: s.warnings,
    singleError: s.singleError,
    setSingleError: s.setSingleError,
  })));
  const toast = useToastStore(useShallow((s) => ({ add: s.add })));
  // Testfall per Doppelklick umbenennen
  const [editingTc, setEditingTc] = useState<{ id: number; text: string } | null>(null);
  // Alle Testfaelle der Generierung benennen ("Portotestfall 1, 2, ...")
  const [bulk, setBulk] = useState<{ prefix: string; start: number } | null>(null);
  const showError = (e: unknown) => toast.add(messageOf(e), "error");
  // Orakel-Regeln: Ergebnisse der angezeigten Generierung neu berechnen (Handeintraege bleiben)
  const [recalculating, setRecalculating] = useState(false);
  const currentStrategy = generations.find((g) => g.id === generationId)?.strategy;
  const canRecalculate = resultCategories.length > 0 && generationId !== null && currentStrategy !== "decision_table";
  const recalculateResults = async () => {
    if (generationId === null) return;
    setRecalculating(true);
    try {
      const stats = await oracleRulesApi.apply(projectId, generationId);
      await loadGeneration(generationId);
      toast.add(t('testCasePanel.recalcDone', { filled: stats.filled, cleared: stats.cleared, manual: stats.manual_kept }), "success");
    } catch (e) {
      showError(e);
    } finally {
      setRecalculating(false);
    }
  };
  // Orakel-Pruefung: Luecken und Widersprueche; wird bei jeder Aenderung der Tabelle neu geholt
  const [checkOpen, setCheckOpen] = useState(false);
  const [check, setCheck] = useState<OracleCheckResult | null>(null);
  const [checkLoading, setCheckLoading] = useState(false);
  useEffect(() => {
    if (!checkOpen || !canRecalculate || generationId === null) {
      setCheck(null);
      return;
    }
    let cancelled = false;
    setCheckLoading(true);
    oracleRulesApi.check(projectId, generationId)
      .then((r) => { if (!cancelled) setCheck(r); })
      .catch((e) => { if (!cancelled) { useToastStore.getState().add(messageOf(e), "error"); setCheckOpen(false); } })
      .finally(() => { if (!cancelled) setCheckLoading(false); });
    return () => { cancelled = true; };
    // testcases: nach jeder Änderung der Tabelle neu prüfen
  }, [checkOpen, canRecalculate, projectId, generationId, testcases]);
  const issuesByCell = new Map<string, OracleCheckIssue[]>();
  for (const issue of check?.issues ?? []) {
    const key = `${issue.testcase_id}:${issue.category_name}`;
    issuesByCell.set(key, [...(issuesByCell.get(key) ?? []), issue]);
  }
  const commitTestcaseName = async () => {
    if (!editingTc) return;
    const { id, text } = editingTc;
    setEditingTc(null);
    const current = testcases.find((tc) => tc.id === id)?.name ?? "";
    if (!text.trim() || text.trim() === current) return;
    try { await renameTestcase(id, text.trim()); } catch (e) { showError(e); }
  };
  const applyBulkRename = async () => {
    if (!bulk || !bulk.prefix.trim()) return;
    // Eigene Namen (nicht TC_<n>) wuerden ersetzt: vorher nachfragen
    const custom = testcases.filter((tc) => tc.name && !/^TC_\d+(_\d+)?$/.test(tc.name)).length;
    if (custom > 0 && !window.confirm(t('testCasePanel.bulkRenameConfirm', { count: custom }))) return;
    try {
      await renameAllTestcases(bulk.prefix.trim(), bulk.start);
      toast.add(t('testCasePanel.bulkRenameDone', { count: testcases.length }), "success");
      setBulk(null);
    } catch (e) { showError(e); }
  };
  // REQ-6009 / BUG K-09: Seed-Satz als Startpunkt der Generierung
  const [seedSets, setSeedSets] = useState<SeedSetList[]>([]);
  const [seedSetId, setSeedSetId] = useState<number | null>(null);
  const seedCapable = SEED_STRATEGIES.includes(strategy);

  const [editingName, setEditingName] = useState<string | null>(null);
  const [applyRules, setApplyRules] = useState(false); // REQ-3005
  const applyRulesTouched = useRef(false);
  const [savingName, setSavingName] = useState(false);
  // Generierung umbenennen: Fehler melden, Knopf in jedem Fall wieder freigeben
  const saveGenerationName = async (id: number, name: string) => {
    setSavingName(true);
    try {
      await renameGeneration(id, name.trim());
      setEditingName(null);
    } catch (e) {
      toast.add(errorText(e, t('testCasePanel.renameError')), "error");
    } finally {
      setSavingName(false);
    }
  };
  const [tStrength, setTStrength] = useState(2); // BUG-3: T-Wise Stärke
  // Risikobasiert: Anzahl Testfaelle (leer = Vorschlag) und Verteilung nach Kategorie- und Wertgewichten
  const [riskCount, setRiskCount] = useState("");
  const [riskDist, setRiskDist] = useState<RiskDistribution | null>(null);
  const [showDist, setShowDist] = useState(false);
  const riskCountNumber = Number(riskCount) > 0 ? Math.floor(Number(riskCount)) : undefined;
  useEffect(() => {
    if (strategy !== "risk_based") return;
    let cancelled = false;
    generateApi.riskDistribution(projectId, riskCountNumber)
      .then((d) => { if (!cancelled) setRiskDist(d); })
      .catch(() => { if (!cancelled) setRiskDist(null); });
    return () => { cancelled = true; };
  }, [strategy, projectId, riskCountNumber]);
  const [draftAssignments, setDraftAssignments] = useState<Record<string, string>>({});
  // Filter der Testfalltabelle (wirkt auch auf den CSV-Export der Tabelle)
  const [filterKind, setFilterKind] = useState<TestcaseFilterKind>("all");
  const [filterText, setFilterText] = useState("");
  // REQ-3041/REQ-5010: Entscheidungstabellen-Modus sperrt die Generierung in dieser Ansicht
  const dtMode = useDecisionTableStore((s) => s.mode);

  useEffect(() => {
    fetchGenerations(projectId);
  }, [projectId, fetchGenerations]);

  useEffect(() => {
    setSeedSetId(null);
    seedApi.list(projectId).then(setSeedSets).catch(() => setSeedSets([]));
  }, [projectId]);


  useEffect(() => {
    let cancelled = false;
    applyRulesTouched.current = false;
    setApplyRules(false);

    // Voreinstellung: an, sobald das Projekt Regeln ODER Constraints hat (frueher nur Regeln;
    // Projekte mit reinen Constraints generierten dadurch standardmaessig ohne Constraints).
    void Promise.all([
      rulesApi.list(projectId),
      logicalConstraintsApi.list(projectId).catch(() => []),
    ])
      .then(([rules, constraints]) => {
        if (!cancelled && !applyRulesTouched.current) {
          setApplyRules(rules.length > 0 || constraints.length > 0);
        }
      })
      .catch(() => {
        if (!cancelled && !applyRulesTouched.current) {
          setApplyRules(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [projectId]);

  useEffect(() => {
    setDraftAssignments({});
  }, [generationId, testcases]);

  useEffect(() => {
    setFilterKind("all");
    setFilterText("");
  }, [generationId]);

  const rows = testcases.map((tc, i) => ({
    "#": i + 1,
    "Risiko": tc.risk_coverage ?? 0,
    "__testcaseId": tc.id,
    "__testcaseName": tc.name,
    "__hasError": tc.has_error_value ?? false,  // REQ-3063
    "__filled": tc.filled_categories ?? [],  // Restbefund 9c
    "__origin": tc.origin ?? null,
    "__delta": tc.delta_status ?? null,  // stabile Neugenerierung
    "__sources": tc.result_sources ?? {},  // Orakel-Regeln: Herkunft der Ergebniswerte
    "__issues": check ? check.issues.filter((i) => i.testcase_id === tc.id).length : 0,  // Orakel-Pruefung
    ...tc.assignments,
  } as Record<string, unknown>));
  const { sorted, sortCol, sortDir, toggleSort } = useSortableTable(rows);
  const visible = filterTestcaseRows(sorted, filterKind, filterText, testcases.length > 0 ? Object.keys(testcases[0].assignments) : []);
  const filterActive = filterKind !== "all" || filterText.trim() !== "";
  const hasSeeds = testcases.some((tc) => tc.origin === "seed");
  const hasSupplemented = testcases.some((tc) => tc.origin === "supplemented");
  const hasDelta = testcases.some((tc) => tc.delta_status === "changed" || tc.delta_status === "new");
  const columns = testcases.length > 0 ? Object.keys(testcases[0].assignments) : [];
  const resultCategoryByName = Object.fromEntries(resultCategories.map((category) => [category.name, category]));

  const draftKey = (testcaseId: number, column: string) => `${testcaseId}:${column}`;
  const getDraftValue = (testcaseId: number, column: string, fallback: string) =>
    draftAssignments[draftKey(testcaseId, column)] ?? fallback;

  const resetDraftValue = (testcaseId: number, column: string) => {
    setDraftAssignments((current) => {
      const next = { ...current };
      delete next[draftKey(testcaseId, column)];
      return next;
    });
  };

  const saveDraftValue = async (testcaseId: number, column: string, currentValue: string) => {
    const nextValue = draftAssignments[draftKey(testcaseId, column)];
    if (nextValue === undefined || nextValue === currentValue) {
      return;
    }
    await updateAssignment(testcaseId, column, nextValue);
    resetDraftValue(testcaseId, column);
  };

  const handleExport = (format: "json" | "xlsx" | "csv") => {
    const genId = useGenerateStore.getState().generationId;
    if (!genId) return;
    const lang = i18n.language === "de" ? "de" : "en";
    window.open(`/api/generations/${genId}/export/${format}?lang=${lang}`, "_blank");
  };

  // REQ-3052: Client-seitiger CSV-Export mit i18n Spaltenkoepfen
  const exportTableAsCSV = () => {
    if (testcases.length === 0) return;

    // REQ-6005: Spaltenkoepfe pro Sprache
    const colHeaders = [
      t("export.columns.id"),
      t("testCasePanel.nameColumn"),
      t("export.columns.risk"),
      ...columns,
      t("export.columns.errorValue"),
    ];
    const csvHeader = colHeaders.map(h => `"${h}"`).join(";");

    // Datenzeilen erstellen
    const csvRows = visible.map((row) => {
      const hasError = row["__hasError"] ?? false;
      const values = [
        String(row["#"] ?? ""),
        // Formel-Injection in Tabellenprogrammen vermeiden (B-05)
        `"${String(row["__testcaseName"] ?? "").replace(/^([=+\-@])/, "'$1").replace(/"/g, '""')}"`,
        formatNumber(Number(row["Risiko"] ?? 0)),
        ...columns.map(col => {
          const val = String(row[col] ?? "-");
          return `"${val.replace(/"/g, '""')}"`;
        }),
        hasError ? t("export.columns.yes") : t("export.columns.no"),
      ];
      return values.join(";");
    });

    // CSV zusammenbauen (mit BOM für Excel)
    const csv = [csvHeader, ...csvRows].join("\r\n");
    const bom = "\uFEFF";
    const blob = new Blob([bom + csv], { type: "text/csv;charset=utf-8;" });

    // Download auslösen
    useTourStore.getState().complete("export");
    downloadBlob(blob, `${t("export.columns.fileName")}_${generationId ?? Date.now()}.csv`);
  };

  const sortIcon = (col: string) => {
    if (sortCol !== col) return <span className="text-theme-text-muted ml-1" aria-hidden="true">↕</span>;
    return <span className="text-theme-link ml-1" aria-hidden="true">{sortDir === "asc" ? "↑" : "↓"}</span>;
  };
  // Sortierzustand fuer Screenreader (aria-sort) und Sortierknopf je Spaltenkopf
  const ariaSort = (col: string) => (sortCol !== col ? "none" : sortDir === "asc" ? "ascending" : "descending");
  const sortButton = (col: string, label: string) => (
    // Klick (auch Enter/Leertaste) erreicht den Spaltenkopf, der sortiert
    <button type="button"
      className="inline-flex items-center font-medium rounded focus:outline-none focus-visible:ring-2 focus-visible:ring-theme-accent">
      {label}{sortIcon(col)}
    </button>
  );

  return (
    <div className="flex flex-col h-full gap-3">
      {/* Steuerung – Neu generieren */}
      <div className="flex gap-3 items-end flex-wrap border-b border-theme-border pb-3">
        {dtMode && (
          <p className="w-full text-xs text-theme-warning">
            {t('testCasePanel.dtModeActive')}
          </p>
        )}
        <div>
          <label htmlFor="tcp-field-1" className="block text-xs text-theme-text-secondary mb-1 font-medium">{t('testCasePanel.strategy')}</label>
          <select id="tcp-field-1" value={strategy} onChange={(e) => setStrategy(e.target.value as Strategy)} disabled={dtMode}
            className="px-3 py-1.5 text-sm rounded-lg border border-theme-border focus:outline-none focus:ring-2 focus:ring-theme-accent">
            {STRATEGIES.map((s) => (
              <option key={s.value} value={s.value}>{t(`testCasePanel.strategies.${s.value}`)}</option>
            ))}
          </select>
        </div>
        {/* REQ-3005: Mit Regeln generieren */}
        <label className="flex items-center gap-2 text-sm text-theme-text-secondary cursor-pointer">
          <input
            type="checkbox"
            checked={applyRules}
            onChange={(e) => {
              applyRulesTouched.current = true;
              setApplyRules(e.target.checked);
            }}
            className="rounded border-theme-border text-theme-link focus:ring-theme-accent"
          />
          {t('testCasePanel.applyRules')}
        </label>
        {/* Hoechstens ein Fehlerwert je Testfall (Negativtests) */}
        <label className="flex items-center gap-2 text-sm text-theme-text-secondary cursor-pointer"
          title={t('testCasePanel.singleErrorHint')}>
          <input
            type="checkbox"
            checked={singleError !== false}
            onChange={(e) => setSingleError?.(e.target.checked)}
            className="rounded border-theme-border text-theme-link focus:ring-theme-accent"
          />
          {t('testCasePanel.singleError')}
        </label>
        {/* BUG-3: T-Wise Stärke Eingabe */}
        {strategy === "t_wise" && (
          <div>
            <label htmlFor="tcp-field-2" className="block text-xs text-theme-text-secondary mb-1 font-medium">{t('testCasePanel.tStrength')}</label>
            <input id="tcp-field-2"
              type="number"
              min="1"
              max="5"
              value={tStrength}
              onChange={(e) => setTStrength(Number(e.target.value))}
              className="px-3 py-1.5 text-sm w-16 rounded-lg border border-theme-border focus:outline-none focus:ring-2 focus:ring-theme-accent"
            />
          </div>
        )}
        {strategy === "risk_based" && (
          <div>
            <label htmlFor="risk-count" className="block text-xs text-theme-text-secondary mb-1 font-medium">{t('testCasePanel.riskCount')}</label>
            <input id="risk-count" type="number" min={1} value={riskCount}
              onChange={(e) => setRiskCount(e.target.value)}
              placeholder={riskDist ? String(riskDist.suggested_count) : ""}
              className="px-3 py-1.5 text-sm w-24 rounded-lg border border-theme-border focus:outline-none focus:ring-2 focus:ring-theme-accent" />
          </div>
        )}
        {seedCapable && seedSets.length > 0 && (
          <div>
            <label htmlFor="seed-set-select" className="block text-xs text-theme-text-secondary mb-1 font-medium">{t('seeds.generateWith')}</label>
            <select id="seed-set-select" value={seedSetId ?? ""}
              onChange={(e) => setSeedSetId(e.target.value ? Number(e.target.value) : null)}
              className="px-3 py-1.5 text-sm rounded-lg border border-theme-border focus:outline-none focus:ring-2 focus:ring-theme-accent">
              <option value="">{t('seeds.none')}</option>
              {seedSets.map((s) => (
                <option key={s.id} value={s.id}>{s.name} ({s.seed_count})</option>
              ))}
            </select>
          </div>
        )}
        <button onClick={() => {
          const ts = strategy === "t_wise" ? tStrength : undefined;
          if (seedCapable && seedSetId) generate(projectId, applyRules, ts, seedSetId);
          else if (strategy === "risk_based") generate(projectId, applyRules, ts, undefined, riskCountNumber);
          else generate(projectId, applyRules, ts);
        }} disabled={loading || dtMode || readOnly}
          title={readOnly ? t('projectDetail.readOnly') : undefined}
          className="px-4 py-1.5 bg-theme-accent text-white text-sm rounded-lg hover:bg-theme-accent-hover disabled:opacity-50 font-medium">
          {loading ? t('testCasePanel.generating') : t('testCasePanel.regenerate')}
        </button>

        {/* History-Dropdown – vorherige Generierungen laden */}
        {generations.length > 0 && (
          <div className="ml-2">
            <label className="block text-xs text-theme-text-secondary mb-1 font-medium">
              {t('testCasePanel.loadPrevious')}
            </label>
            <select
              value={generationId ?? ""}
              onChange={(e) => { if (e.target.value) loadGeneration(Number(e.target.value)); }}
              className="px-3 py-1.5 text-sm rounded-lg border border-theme-border focus:outline-none focus:ring-2 focus:ring-theme-accent max-w-xs"
              disabled={generationsLoading}
            >
              <option value="">{t('testCasePanel.chooseGeneration')}</option>
              {generations.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </select>
            {/* REQ-2004: Editierbarer Generierungsname */}
            {generationId && (() => {
              const currentGen = generations.find((g) => g.id === generationId);
              return currentGen ? (
                <div className="flex items-center gap-1 mt-1">
                  {editingName !== null ? (
                    <>
                      <input
                        value={editingName}
                        onChange={(e) => setEditingName(e.target.value)}
                        className="text-xs px-2 py-0.5 border border-theme-accent rounded focus:outline-none focus-visible:ring-2 focus-visible:ring-theme-accent"
                        aria-label={t('testCasePanel.editName')}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && editingName.trim()) {
                            void saveGenerationName(generationId, editingName);
                          } else if (e.key === "Escape") {
                            setEditingName(null);
                          }
                        }}
                        autoFocus
                      />
                      <button
                        disabled={savingName}
                        aria-label={t('common.save')}
                        onClick={() => {
                          if (editingName.trim()) void saveGenerationName(generationId, editingName);
                        }}
                        className="text-xs px-2 py-0.5 bg-theme-accent text-white rounded hover:bg-theme-accent-hover"
                      >✓</button>
                      <button onClick={() => setEditingName(null)} aria-label={t('common.cancel')} className="text-xs px-2 py-0.5 border rounded hover:bg-theme-surface-hover">✗</button>
                    </>
                  ) : (
                    <button
                      onClick={() => setEditingName(currentGen.name)}
                      className="text-xs text-theme-text-muted hover:text-theme-link underline"
                      title={t('testCasePanel.editName')}
                    ><Pencil className="w-3.5 h-3.5 inline-block align-[-2px] mr-1" aria-hidden="true" />{t('testCasePanel.rename')}</button>
                  )}
                </div>
              ) : null;
            })()}
          </div>
        )}

        {testcases.length > 0 && (
          <div className="flex gap-2 ml-auto items-center">
            <span className="text-xs text-theme-text-muted">{t('testCasePanel.count', { count })}</span>
            <button onClick={() => setBulk(bulk ? null : { prefix: "", start: 1 })}
              className="px-3 py-1.5 text-xs border border-theme-border rounded-lg hover:bg-theme-surface-hover inline-flex items-center gap-1"
              aria-expanded={bulk !== null}>
              <ListOrdered className="w-4 h-4" aria-hidden="true" />{t('testCasePanel.bulkRename')}
            </button>
            {canRecalculate && (
              <button onClick={() => setCheckOpen(!checkOpen)} aria-expanded={checkOpen}
                data-testid="oracle-check"
                className="px-3 py-1.5 text-xs border border-theme-border rounded-lg hover:bg-theme-surface-hover inline-flex items-center gap-1"
                title={t('testCasePanel.checkTitle')}>
                <ListChecks className="w-4 h-4" aria-hidden="true" />{t('testCasePanel.check')}
              </button>
            )}
            {canRecalculate && (
              <button onClick={() => void recalculateResults()} disabled={recalculating}
                data-testid="recalc-results"
                className="px-3 py-1.5 text-xs border border-theme-border rounded-lg hover:bg-theme-surface-hover inline-flex items-center gap-1 disabled:opacity-50"
                title={t('testCasePanel.recalcTitle')}>
                <RefreshCw className="w-4 h-4" aria-hidden="true" />{t('testCasePanel.recalc')}
              </button>
            )}
            {/* REQ-3052: Client-seitiger CSV-Export */}
            <button onClick={exportTableAsCSV}
              className="px-3 py-1.5 text-xs bg-theme-success-fill text-white rounded-lg hover:bg-theme-success-fill font-medium"
              title={t('testCasePanel.exportCsvTitle')}>
              <Download className="w-4 h-4" aria-hidden="true" />{t('testCasePanel.exportCsvTable')}
            </button>
            <button onClick={() => handleExport("json")}
              className="px-3 py-1.5 text-xs border border-theme-border rounded-lg hover:bg-theme-surface-hover">
              JSON
            </button>
            <button onClick={() => handleExport("xlsx")}
              className="px-3 py-1.5 text-xs border border-theme-border rounded-lg hover:bg-theme-surface-hover">
              Excel
            </button>
            <button onClick={() => handleExport("csv")}
              className="px-3 py-1.5 text-xs border border-theme-border rounded-lg hover:bg-theme-surface-hover">
              CSV (API)
            </button>
          </div>
        )}
      </div>

      {strategy === "risk_based" && riskDist && riskDist.values.length > 0 && (
        <div className="text-xs text-theme-text-secondary" data-testid="risk-info">
          <p>
            {t('testCasePanel.riskSuggestion', { count: riskDist.suggested_count })}{" "}
            <button type="button" className="text-theme-link underline" onClick={() => setShowDist(!showDist)}
              aria-expanded={showDist}>
              {showDist ? t('testCasePanel.riskHideDistribution') : t('testCasePanel.riskShowDistribution')}
            </button>
          </p>
          {showDist && (
            <table className="mt-2 text-xs border border-theme-border rounded" data-testid="risk-distribution">
              <thead>
                <tr className="bg-theme-surface-2 text-theme-text-secondary">
                  <th scope="col" className="px-2 py-1 text-left">{t('testCasePanel.riskDistCategory')}</th>
                  <th scope="col" className="px-2 py-1 text-left">{t('testCasePanel.riskDistValue')}</th>
                  <th scope="col" className="px-2 py-1 text-right">{t('testCasePanel.riskDistShare')}</th>
                  <th scope="col" className="px-2 py-1 text-right">{t('testCasePanel.riskDistFocus', { count: riskDist.count })}</th>
                </tr>
              </thead>
              <tbody>
                {riskDist.values.map((v) => (
                  <tr key={`${v.category}\u0000${v.value}`} className="border-t border-theme-border text-theme-text">
                    <td className="px-2 py-0.5">{v.category}</td>
                    <td className="px-2 py-0.5">{v.value}</td>
                    <td className="px-2 py-0.5 text-right tabular-nums">{formatNumber(v.share * 100)} %</td>
                    <td className="px-2 py-0.5 text-right tabular-nums">{v.focus}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {bulk && testcases.length > 0 && (
        <form className="card p-3 flex flex-wrap items-end gap-3 text-sm" aria-label={t('testCasePanel.bulkRename')}
          onSubmit={(e) => { e.preventDefault(); void applyBulkRename(); }}>
          <label className="flex flex-col gap-1">
            <span className="text-xs text-theme-text-secondary font-medium">{t('testCasePanel.bulkPrefix')}</span>
            <input autoFocus value={bulk.prefix} maxLength={180}
              onChange={(e) => setBulk({ ...bulk, prefix: e.target.value })}
              placeholder={t('testCasePanel.bulkPrefixPlaceholder')}
              className="px-2 py-1 rounded border border-theme-border bg-theme-surface text-theme-text w-56" />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-xs text-theme-text-secondary font-medium">{t('testCasePanel.bulkStart')}</span>
            <input type="number" min={0} value={bulk.start}
              onChange={(e) => setBulk({ ...bulk, start: Math.max(0, Number(e.target.value) || 0) })}
              className="px-2 py-1 rounded border border-theme-border bg-theme-surface text-theme-text w-24" />
          </label>
          <p className="text-xs text-theme-text-secondary flex-1 min-w-[12rem]" data-testid="bulk-preview">
            {bulk.prefix.trim()
              ? t('testCasePanel.bulkPreview', {
                  first: `${bulk.prefix.trim()} ${bulk.start}`,
                  second: `${bulk.prefix.trim()} ${bulk.start + 1}`,
                  count: testcases.length,
                })
              : t('testCasePanel.bulkHint')}
          </p>
          <div className="flex gap-2">
            <button type="button" onClick={() => setBulk(null)} className="btn-ghost text-xs">{t('testCasePanel.bulkCancel')}</button>
            <button type="submit" disabled={!bulk.prefix.trim()} className="btn-primary text-xs">{t('testCasePanel.bulkApply')}</button>
          </div>
        </form>
      )}

      {error && (
        <div className="px-4 py-2 bg-theme-danger-soft border border-theme-danger-border rounded-lg text-theme-danger text-sm">{error}</div>
      )}

      {/* BUG R-05: Hinweise der Generierung (z. B. nicht angewendete Constraints) */}
      {warnings.length > 0 && (
        <ul role="status" data-testid="generation-warnings" className="px-4 py-2 bg-theme-warning-soft border border-theme-warning-border rounded-lg text-theme-warning text-sm list-disc list-inside">
          {warnings.map((w, i) => <li key={i}>{w}</li>)}
        </ul>
      )}

      {/* REQ-3051: Risikoabdeckungs-Badge */}
      {riskSummary && riskSummary.testcase_count > 0 && (
        <div className="flex items-center gap-2">
          <div
            className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium ${
              riskSummary.risk_coverage_percent >= 80
                ? "bg-theme-success-soft text-theme-success border border-theme-success-border"
                : riskSummary.risk_coverage_percent >= 50
                ? "bg-theme-warning-soft text-theme-warning border border-theme-warning-border"
                : "bg-theme-danger-soft text-theme-danger border border-theme-danger-border"
            }`}
            title={t('testCasePanel.riskTitle', { percent: riskSummary.risk_coverage_percent })}
          >
            <span className="text-base">🛡️</span>
            <span>{t('testCasePanel.riskBadge', { percent: riskSummary.risk_coverage_percent })}</span>
          </div>
          <span className="text-xs text-theme-text-muted">
            ({formatNumber(riskSummary.total_risk)} / {formatNumber(riskSummary.max_possible_risk)})
          </span>
        </div>
      )}

      {testcases.length === 0 && !loading ? (
        <div className="flex-1 flex flex-col items-center justify-center text-theme-text-muted border-2 border-dashed border-theme-border rounded-xl">
          <span className="text-3xl mb-2">?</span>
          <p className="text-sm font-medium">{t('testCasePanel.emptyTitle')}</p>
          <p className="text-xs mt-1">
            {generations.length > 0
              ? t('testCasePanel.emptyHintWithHistory')
              : t('testCasePanel.emptyHint')}
          </p>
        </div>
      ) : loading ? (
        <div className="flex-1 flex items-center justify-center text-theme-text-muted text-sm animate-pulse">
          {t('testCasePanel.loading')}
        </div>
      ) : (
        <>
        {checkOpen && canRecalculate && (
          <OracleCheckPanel result={check} loading={checkLoading}
            onClose={() => { setCheckOpen(false); if (filterKind === "issues") setFilterKind("all"); }}
            onShowIssues={() => setFilterKind("issues")} />
        )}
        <div className="flex flex-wrap items-center gap-2" data-testid="testcase-filter">
          <label className="text-xs text-theme-text-secondary" htmlFor="tc-filter-kind">{t('testCasePanel.filter.label')}</label>
          <select id="tc-filter-kind" value={filterKind}
            onChange={(e) => setFilterKind(e.target.value as TestcaseFilterKind)}
            className="px-2 py-1 text-xs border border-theme-border rounded-lg bg-theme-surface text-theme-text">
            <option value="all">{t('testCasePanel.filter.all')}</option>
            <option value="negative">{t('testCasePanel.filter.negative')}</option>
            <option value="positive">{t('testCasePanel.filter.positive')}</option>
            {hasSeeds && <option value="seed">{t('testCasePanel.filter.seed')}</option>}
            {hasSupplemented && <option value="supplemented">{t('testCasePanel.filter.supplemented')}</option>}
            {hasDelta && <option value="changed">{t('testCasePanel.filter.changed')}</option>}
            {hasDelta && <option value="new">{t('testCasePanel.filter.new')}</option>}
            {check && <option value="issues">{t('testCasePanel.filter.issues')}</option>}
          </select>
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-2 top-1/2 -translate-y-1/2 text-theme-text-muted" aria-hidden="true" />
            <input type="search" value={filterText} onChange={(e) => setFilterText(e.target.value)}
              placeholder={t('testCasePanel.filter.searchPlaceholder')}
              aria-label={t('testCasePanel.filter.searchLabel')}
              className="pl-7 pr-2 py-1 text-xs border border-theme-border rounded-lg bg-theme-surface text-theme-text w-56" />
          </div>
          {filterActive && (
            <>
              <span className="text-xs text-theme-text-muted" data-testid="filter-count" aria-live="polite">
                {t('testCasePanel.filter.shown', { shown: visible.length, total: testcases.length })}
              </span>
              <button onClick={() => { setFilterKind("all"); setFilterText(""); }}
                className="text-xs text-theme-link underline">{t('testCasePanel.filter.reset')}</button>
            </>
          )}
        </div>
        <div className="flex-1 overflow-auto rounded-xl border border-theme-border shadow-sm">
          <table className="w-full text-sm border-collapse">
            <caption className="sr-only">{t('testCasePanel.tableCaption')}</caption>
            {/* REQ-3052: Sticky Header mit Schatten beim Scrollen */}
            <thead className="sticky top-0 z-10 bg-theme-surface-2 shadow-md">
              <tr>
                <th scope="col" className="px-3 py-2 text-left text-xs font-medium text-theme-text-secondary bg-theme-surface-2 border-b-2 border-theme-border w-12 select-none">
                  #
                </th>
                <th scope="col" aria-sort={ariaSort("__testcaseName")} onClick={() => toggleSort("__testcaseName")}
                  className="px-3 py-2 text-left text-xs font-medium text-theme-text-secondary bg-theme-surface-2 border-b-2 border-theme-border cursor-pointer hover:bg-theme-surface-hover select-none whitespace-nowrap"
                  title={t('testCasePanel.renameHint')}>
                  {sortButton("__testcaseName", t('testCasePanel.nameColumn'))}
                </th>
                {/* REQ-3050: Risiko-Spalte */}
                <th scope="col" aria-sort={ariaSort("Risiko")} onClick={() => toggleSort("Risiko")}
                  className="px-3 py-2 text-left text-xs font-medium text-theme-text-secondary bg-theme-surface-2 border-b-2 border-theme-border cursor-pointer hover:bg-theme-surface-hover select-none whitespace-nowrap w-16"
                  title={t('testCasePanel.riskColumnTitle')}
                >
                  {sortButton("Risiko", t('testCasePanel.riskColumn'))}
                </th>
                {columns.map((col) => (
                  <th scope="col" key={col} aria-sort={ariaSort(col)} onClick={() => toggleSort(col)}
                    className="px-3 py-2 text-left text-xs font-medium text-theme-text-secondary bg-theme-surface-2 border-b-2 border-theme-border cursor-pointer hover:bg-theme-surface-hover select-none whitespace-nowrap">
                    {sortButton(col, col)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {visible.length === 0 && (
                <tr>
                  <td colSpan={columns.length + 3} className="px-3 py-6 text-center text-sm text-theme-text-muted" data-testid="filter-empty">
                    {t('testCasePanel.filter.none')}
                  </td>
                </tr>
              )}
              {visible.map((row, i) => {
                const testcaseId = Number(row["__testcaseId"] ?? 0);
                const testcaseName = String(row["__testcaseName"] ?? `TC_${row["#"]}`);
                const tc = testcases.find((testcase) => testcase.id === testcaseId);
                const hasError = tc?.has_error_value ?? false;
                const risk = Number(row["Risiko"] ?? 0);
                return (
                  <tr key={testcaseId || `row-${i}`} className={
                    "border-b border-theme-border hover:bg-theme-accent-soft transition-colors " +
                    (hasError 
                      ? "bg-theme-danger-soft border-l-4 border-l-theme-danger" 
                      : i % 2 === 0 ? "bg-theme-surface" : "bg-theme-surface-2")
                  }>
                    <td className="px-3 py-1.5 text-theme-text-muted text-xs flex items-center gap-1">
                      {String(row["#"] ?? "")}
                      {hasError && <span title={t('testCasePanel.errorCaseTitle')} className="text-theme-danger"><TriangleAlert className="w-4 h-4 inline-block" aria-hidden="true" /></span>}
                    </td>
                    <td className="px-3 py-1.5 text-theme-text whitespace-nowrap" data-testid="testcase-name">
                      {editingTc?.id === testcaseId ? (
                        <input autoFocus value={editingTc.text} maxLength={200}
                          aria-label={t('testCasePanel.renameLabel', { name: testcaseName })}
                          onChange={(e) => setEditingTc({ id: testcaseId, text: e.target.value })}
                          onBlur={() => { void commitTestcaseName(); }}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") { e.preventDefault(); void commitTestcaseName(); }
                            if (e.key === "Escape") setEditingTc(null);
                          }}
                          className="px-1 py-0.5 text-sm border border-theme-accent rounded bg-theme-surface text-theme-text min-w-[10rem]" />
                      ) : (
                        <span role="button" tabIndex={0} title={t('testCasePanel.renameHint')}
                          className="cursor-text rounded px-1 -mx-1 hover:bg-theme-surface-hover focus:outline-none focus:ring-1 focus:ring-theme-accent"
                          onDoubleClick={() => setEditingTc({ id: testcaseId, text: testcaseName })}
                          onKeyDown={(e) => { if (e.key === "F2" || e.key === "Enter") setEditingTc({ id: testcaseId, text: testcaseName }); }}>
                          {testcaseName}
                        </span>
                      )}
                      <DeltaBadge status={tc?.delta_status} changes={tc?.delta_changes} />
                      <AuditTooltip className="ml-1 align-middle" lastModifiedBy={tc?.last_modified_by_name} lastModifiedAt={tc?.last_modified_at} />
                    </td>
                    {/* REQ-3050: Risiko-Zelle */}
                    <td className="px-3 py-1.5 text-theme-text font-medium text-xs">{formatNumber(risk)}</td>
                    {columns.map((col) => {
                      const resultCategory = resultCategoryByName[col];
                      const currentValue = String(row[col] ?? "");
                      if (!resultCategory?.editable) {
                        // Restbefund 9c: von der Generierung aufgefuellte Seed-Felder kennzeichnen
                        const filled = (row["__filled"] as string[]).includes(col);
                        return (
                          <td key={col} className={"px-3 py-1.5 text-theme-text" + (filled ? " italic" : "")}
                            title={filled ? t('testCasePanel.filledBySeed') : undefined}
                            data-filled={filled || undefined}>
                            {currentValue || "-"}
                            {filled && <span className="sr-only"> ({t('testCasePanel.filledBySeed')})</span>}
                          </td>
                        );
                      }

                      const draftValue = getDraftValue(testcaseId, col, currentValue);
                      return (
                        <td key={col} className="px-3 py-1.5">
                          <div className="flex items-center">
                          <input
                            aria-label={`${testcaseName} – ${col}`}
                            list={`result-options-${resultCategory.id}`}
                            value={draftValue}
                            onChange={(event) =>
                              setDraftAssignments((current) => ({
                                ...current,
                                [draftKey(testcaseId, col)]: event.target.value,
                              }))
                            }
                            onBlur={() => {
                              void saveDraftValue(testcaseId, col, currentValue);
                            }}
                            onKeyDown={(event) => {
                              if (event.key === "Enter") {
                                void saveDraftValue(testcaseId, col, currentValue);
                              } else if (event.key === "Escape") {
                                resetDraftValue(testcaseId, col);
                              }
                            }}
                            placeholder={t('testCasePanel.resultPlaceholder')}
                            className={
                              "w-full min-w-36 rounded border px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-theme-accent " +
                              (draftValue.trim()
                                ? "border-theme-border bg-theme-surface text-theme-text"
                                : "border-theme-warning-border bg-theme-warning-soft text-theme-text-secondary")
                            }
                          />
                          <datalist id={`result-options-${resultCategory.id}`}>
                            {resultCategory.values.map((valueOption) => (
                              <option key={valueOption.id} value={valueOption.value}>
                                {valueOption.value}
                              </option>
                            ))}
                          </datalist>
                          <ResultSourceMark source={(row["__sources"] as Record<string, ResultSource>)[col]}
                            value={currentValue} draft={draftValue} />
                          <OracleIssueMark issues={issuesByCell.get(`${testcaseId}:${col}`)} />
                          </div>
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        </>
      )}
    </div>
  );
}
type TestcaseFilterKind = "all" | "negative" | "positive" | "seed" | "supplemented" | "issues" | "changed" | "new";

/** Zeilen der Testfalltabelle nach Art (Negativ/Positiv/Herkunft) und Suchtext (Name oder Wert) filtern. */
export function filterTestcaseRows<T extends Record<string, unknown>>(
  rows: T[], kind: TestcaseFilterKind, text: string, columns: string[],
): T[] {
  const needle = text.trim().toLocaleLowerCase();
  return rows.filter((row) => {
    const hasError = Boolean(row["__hasError"]);
    if (kind === "negative" && !hasError) return false;
    if (kind === "positive" && hasError) return false;
    if ((kind === "seed" || kind === "supplemented") && row["__origin"] !== kind) return false;
    if (kind === "issues" && !row["__issues"]) return false;
    if ((kind === "changed" || kind === "new") && row["__delta"] !== kind) return false;
    if (!needle) return true;
    const haystack = [String(row["__testcaseName"] ?? ""), ...columns.map((c) => String(row[c] ?? ""))];
    return haystack.some((v) => v.toLocaleLowerCase().includes(needle));
  });
}

/** Herkunft einer Ergebniszelle: aus einer Orakel-Regel oder von Hand. Solange ungespeichert, kein Zeichen. */
function ResultSourceMark({ source, value, draft }: { source?: ResultSource; value: string; draft: string }) {
  const { t } = useTranslation();
  if (!source || !value || draft !== value) return null;
  const label = source.source === "oracle"
    ? t('testCasePanel.fromRule', { name: source.rule_name ?? "?" })
    : t('testCasePanel.manualResult');
  const Icon = source.source === "oracle" ? Wand2 : Hand;
  return (
    <span role="img" aria-label={label} title={label} data-testid={`result-source-${source.source}`}
      className="inline-flex align-middle ml-1 text-theme-text-muted">
      <Icon className="w-3.5 h-3.5" aria-hidden="true" />
    </span>
  );
}

/** Befund der Orakel-Pruefung an einer Ergebniszelle (Tooltip mit allen Befunden). */
function OracleIssueMark({ issues }: { issues?: OracleCheckIssue[] }) {
  const { t } = useTranslation();
  if (!issues || issues.length === 0) return null;
  const label = issues.map((i) => describeIssue(i, t)).join(" · ");
  const severe = issues.some((i) => i.kind === "conflict" || i.kind === "missing");
  return (
    <span role="img" aria-label={label} title={label} data-testid={`result-issue-${issues[0].kind}`}
      className={"inline-flex align-middle ml-1 " + (severe ? "text-theme-warning" : "text-theme-text-muted")}>
      <CircleAlert className="w-3.5 h-3.5" aria-hidden="true" />
    </span>
  );
}
