// REQ-1208 + REQ-2001: Zustand Store fuer Testfall-Generierung mit History
import { create } from "zustand";
import { generateApi } from "../api/client";
import type { GenerationSummary } from "../api/client";
import type { TestCaseOut, Strategy, RiskSummary, ResultCategory } from "../types";
import { readMaxTestCases } from "../lib/maxTestCasesSetting"; // REQ-4018
import { useTourStore } from "./tourStore";
import { useProjectHistory } from "./projectHistoryStore";
import { renameGenerationUndoable } from "./generationHistory";

// Projekt der zuletzt geladenen Generierungsliste (zum Neuladen nach Rückgängig/Wiederholen)
let lastProjectId: number | null = null;
// Laufende Ladeanfrage: nur die zuletzt gestartete darf den Zustand setzen
let loadSeq = 0;

interface GenerateStore {
  testcases: TestCaseOut[];
  generationId: number | null;
  count: number;
  loading: boolean;
  error: string | null;
  strategy: Strategy;
  generations: GenerationSummary[];
  generationsLoading: boolean;
  riskSummary: RiskSummary | null; // REQ-3051
  resultCategories: ResultCategory[];
  setStrategy: (s: Strategy) => void;
  /** Hoechstens ein Fehlerwert je Testfall (Standard: an) */
  singleError: boolean;
  setSingleError: (on: boolean) => void;
  generate: (projectId: number, applyRules?: boolean, tStrength?: number, seedSetId?: number, testcaseCount?: number) => Promise<void>;
  warnings: string[];  // BUG R-05: Hinweise der letzten Generierung
  fetchGenerations: (projectId: number) => Promise<void>;
  loadGeneration: (generationId: number) => Promise<void>;
  renameGeneration: (generationId: number, name: string) => Promise<void>;
  updateAssignment: (testcaseId: number, categoryName: string, value: string) => Promise<void>;
  /** Testfall umbenennen */
  renameTestcase: (testcaseId: number, name: string) => Promise<void>;
  /** Alle Testfaelle der geladenen Generierung fortlaufend benennen */
  renameAllTestcases: (prefix: string, start?: number) => Promise<void>;
}

export const useGenerateStore = create<GenerateStore>((set, get) => ({
  testcases: [],
  generationId: null,
  count: 0,
  loading: false,
  error: null,
  warnings: [],
  strategy: "each",
  generations: [],
  generationsLoading: false,
  riskSummary: null, // REQ-3051
  resultCategories: [],

  setStrategy: (strategy) => set({ strategy }),
  singleError: true,
  setSingleError: (singleError) => set({ singleError }),

  generate: async (projectId, applyRules = false, tStrength = 2, seedSetId, testcaseCount) => {
    set({ loading: true, error: null, warnings: [], testcases: [], riskSummary: null, resultCategories: [] });
    try {
      const res = await generateApi.run(projectId, { 
        strategy: get().strategy, 
        apply_rules: applyRules,
        single_error: get().singleError !== false,
        t_strength: tStrength, // BUG-3: T-Wise Stärke
        limit: readMaxTestCases(), // REQ-4018: Obergrenze aus Einstellungen respektieren
        ...(seedSetId ? { seed_set_id: seedSetId } : {}), // REQ-6009
        ...(testcaseCount ? { testcase_count: testcaseCount } : {}), // Risikobasiert: Anzahl
      });
      const data = await generateApi.getTestcases(res.generation_id);
      useTourStore.getState().complete("generate");
      set({
        testcases: data.testcases,
        riskSummary: data.risk_summary,
        resultCategories: data.result_categories,
        generationId: res.generation_id,
        count: res.count,
        warnings: res.warnings ?? [],
        loading: false,
      });
      // History nach neuer Generierung aktualisieren
      get().fetchGenerations(projectId);
    } catch (e) {
      set({ error: String(e), loading: false });
    }
  },

  fetchGenerations: async (projectId) => {
    lastProjectId = projectId;
    set({ generationsLoading: true });
    try {
      const generations = await generateApi.listGenerations(projectId);
      set({ generations, generationsLoading: false });
    } catch {
      set({ generationsLoading: false });
    }
  },

  loadGeneration: async (generationId) => {
    const seq = ++loadSeq;
    set({ loading: true, error: null, testcases: [], riskSummary: null, resultCategories: [] });
    try {
      const data = await generateApi.getTestcases(generationId);
      if (seq !== loadSeq) return;
      set({
        testcases: data.testcases,
        riskSummary: data.risk_summary,
        resultCategories: data.result_categories,
        generationId,
        count: data.testcases.length,
        loading: false,
      });
    } catch (e) {
      if (seq === loadSeq) set({ error: String(e), loading: false });
    }
  },

  renameGeneration: async (generationId, name) => {
    const old = get().generations.find((g) => g.id === generationId)?.name ?? "";
    const pid = useProjectHistory.getState().projectId;
    const updated = pid === null
      ? await generateApi.renameGeneration(generationId, name)
      : await renameGenerationUndoable(pid, generationId, old, name);
    set((state) => ({
      generations: state.generations.map((g) => g.id === generationId ? updated : g),
    }));
  },

  updateAssignment: async (testcaseId, categoryName, value) => {
    await generateApi.updateAssignment(testcaseId, categoryName, value);
    set((state) => ({
      testcases: state.testcases.map((testcase) =>
        testcase.id === testcaseId
          ? {
              ...testcase,
              assignments: {
                ...testcase.assignments,
                [categoryName]: value,
              },
            }
          : testcase
      ),
    }));
  },

  renameTestcase: async (testcaseId, name) => {
    const updated = await generateApi.renameTestcase(testcaseId, name);
    useTourStore.getState().complete("rename_testcases");
    set((state) => ({
      testcases: state.testcases.map((tc) => (tc.id === testcaseId ? { ...tc, name: updated.name } : tc)),
    }));
  },

  renameAllTestcases: async (prefix, start = 1) => {
    const { generationId } = get();
    if (generationId === null) return;
    const result = await generateApi.renameAllTestcases(generationId, prefix, start);
    useTourStore.getState().complete("rename_testcases");
    // Server benennt in Erzeugungsreihenfolge (ID); lokal genauso zuordnen
    const order = [...get().testcases].sort((a, b) => a.id - b.id).map((tc) => tc.id);
    const nameById = new Map(order.map((id, i) => [id, result.names[i]]));
    set((state) => ({
      testcases: state.testcases.map((tc) => ({ ...tc, name: nameById.get(tc.id) ?? tc.name })),
    }));
  },
}));

// Nach Rückgängig/Wiederholen die Liste der Generierungen neu laden
useProjectHistory.subscribe((h, prev) => {
  if (h.revision !== prev.revision && lastProjectId !== null) void useGenerateStore.getState().fetchGenerations(lastProjectId);
});
