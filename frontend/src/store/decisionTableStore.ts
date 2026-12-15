// REQ-5000 + REQ-5003 + REQ-5004 + REQ-5005: Zustand Store fuer Entscheidungstabelle
// REQ-5021: Priorisierung von Wirkungen (Override)

import { create } from "zustand";
import { constraintsApi, decisionTableApi } from "../api/client";
import { applyMasks, carryOverEffects } from "../lib/decisionTableRules";
import { tr } from "../lib/i18nText";
import { errorText } from "../lib/errorText";
import { useToastStore } from "../components/Toast";
import type {
  Constraint,
  DecisionTableCause,
  DecisionTableEffect,
  DecisionTableRow,
} from "../api/client";
import { useTourStore } from "./tourStore";
import { useProjectHistory } from "./projectHistoryStore";

interface DecisionTableChecksum {
  checksum: number;
  expected: number;
  status: string;
  message: string;
}

interface DecisionTableContradiction {
  rule_a: number;
  rule_b: number;
  message: string;
}

interface DecisionTableGap {
  combination: Record<string, string>;
  message: string;
}

// REQ-5021: Priorisierung von Wirkungen
interface DecisionTableState {
  mode: boolean;
  /** Projekt der geladenen Tabelle (Ziel fuer automatisches Speichern) */
  projectId: number | null;
  /** Ursachen haben sich seit dem Speichern geaendert */
  stale: boolean;
  saving: boolean;
  saveError: string | null;
  /** Tabelle speichern (sofort) */
  persist: () => Promise<void>;
  causes: DecisionTableCause[];
  effects: DecisionTableEffect[];
  rules: DecisionTableRow[];
  /** Constraints (E, O, I, R, M) des Projekts; M wird beim Eintragen von Wirkungen angewendet */
  constraints: Constraint[];
  loading: boolean;
  error: string | null;
  canGenerate: boolean;

  // REQ-5013/5014/5019/5020: Optimierungsfelder
  checksum: DecisionTableChecksum | null;
  contradictions: DecisionTableContradiction[];
  gaps: DecisionTableGap[];
  collapsedCount: number;

  // REQ-5021: Priorisierung von Wirkungen
  effectPriorities: Record<number, number>; // effect_id -> priority (1=highest, N=lowest, 999=none)

  // EPIC-20 Schulden: Text/Binar-Modus und Override
  effectMode: "binary" | "text";
  enableOverride: boolean;

  setMode: (mode: boolean) => void;
  /** keepEffects: eingetragene Wirkungen in die neu erzeugte Tabelle uebernehmen */
  generate: (projectId: number, options?: { keepEffects?: boolean }) => Promise<void>;
  updateEffect: (ruleId: number, effectId: number, value: string | null) => void;
  updateCause: (ruleId: number, causeId: number, value: string) => void;
  reset: () => void;

  // REQ-5013/5014/5019/5020: Optimierung-Actions
  runCollapse: (projectId: number) => Promise<void>;
  runValidate: (projectId: number) => Promise<void>;
  /** REQ-5002/REQ-5003: Ursachen und Wirkungen des Projekts laden */
  loadCategories: (projectId: number) => Promise<void>;

  // REQ-5021: Prioritaet-Actions
  setEffectPriority: (effectId: number, priority: number) => void;

  // EPIC-20 Schulden: Modus- und Override-Actions
  setEffectMode: (mode: "binary" | "text") => void;
  setEnableOverride: (val: boolean) => void;
}

// Aenderungen in Zellen werden gesammelt und kurz danach gespeichert.
// Das Projekt wird beim Planen festgehalten: Nach einem Projektwechsel wird nichts unter
// der falschen Projekt-ID gespeichert.
const PERSIST_DELAY_MS = 400;
let persistTimer: ReturnType<typeof setTimeout> | undefined;
let pendingProjectId: number | null = null;

function cancelPendingPersist() {
  if (persistTimer) clearTimeout(persistTimer);
  persistTimer = undefined;
  pendingProjectId = null;
}

function schedulePersist(projectId: number | null, persist: () => Promise<void>, currentProjectId: () => number | null) {
  cancelPendingPersist();
  if (projectId === null) return;
  pendingProjectId = projectId;
  persistTimer = setTimeout(() => {
    persistTimer = undefined;
    pendingProjectId = null;
    if (currentProjectId() === projectId) void persist();
  }, PERSIST_DELAY_MS);
}

/** Fehler einer Tabellen-Aktion als Hinweis anzeigen */
function reportError(e: unknown, key: string, fallback: string) {
  useToastStore.getState().add(errorText(e, tr(key, fallback)), "error");
}

// Zuletzt gespeicherter Stand je Projekt: Grundlage für Rückgängig. Schnell aufeinander folgende
// Zelländerungen werden gemeinsam gespeichert und bilden so einen Rückgängig-Schritt.
interface SavedTable { projectId: number; rules: DecisionTableRow[]; effectMode: "binary" | "text" }
let lastSaved: SavedTable | null = null;
let nextLabel = "editDecisionTable";

const copyRules = (rules: DecisionTableRow[]) => JSON.parse(JSON.stringify(rules)) as DecisionTableRow[];

export const useDecisionTableStore = create<DecisionTableState>((set, get) => ({
  mode: false,
  projectId: null,
  stale: false,
  saving: false,
  saveError: null,
  persist: async () => {
    const { projectId, rules, effectMode } = get();
    if (projectId === null || rules.length === 0) return;
    set({ saving: true, saveError: null });
    try {
      const saved = await decisionTableApi.saveState(projectId, rules, effectMode);
      set({ stale: saved.stale });
      const prev = lastSaved?.projectId === projectId ? lastSaved : { projectId, rules: [], effectMode: "binary" as const };
      const now: SavedTable = { projectId, rules: copyRules(rules), effectMode };
      lastSaved = now;
      if (JSON.stringify(prev.rules) !== JSON.stringify(now.rules) || prev.effectMode !== now.effectMode) {
        useProjectHistory.getState().push({
          label: nextLabel,
          undo: async () => { await decisionTableApi.saveState(projectId, prev.rules, prev.effectMode); },
          redo: async () => { await decisionTableApi.saveState(projectId, now.rules, now.effectMode); },
        });
      }
    } catch (e: unknown) {
      set({ saveError: e instanceof Error ? e.message : String(e) });
    } finally {
      nextLabel = "editDecisionTable";
      set({ saving: false });
    }
  },
  causes: [],
  effects: [],
  rules: [],
  constraints: [],
  loading: false,
  error: null,
  canGenerate: false,

  // REQ-5013/5014/5019/5020: Optimierungsfelder
  checksum: null,
  contradictions: [],
  gaps: [],
  collapsedCount: 0,

  // REQ-5021: Priorisierung von Wirkungen
  effectPriorities: {},

  // EPIC-20 Schulden
  effectMode: "binary",
  enableOverride: false,

  setMode: (mode) => {
    set({ mode });
    if (!mode) {
      // Beim Verlassen des Modus: Daten zuruecksetzen
      cancelPendingPersist();
      set({ causes: [], effects: [], rules: [], canGenerate: false, effectPriorities: {}, effectMode: "binary", enableOverride: false });
    }
  },

  generate: async (projectId, options) => {
    set({ loading: true, error: null });
    const state = get();
    try {
      const constraintsPromise = constraintsApi.list(projectId).catch(() => [] as Constraint[]);
      const data = await decisionTableApi.generate(projectId, {
        effect_mode: state.effectMode,
        enable_override: state.enableOverride,
        priorities: Object.keys(state.effectPriorities).length > 0
          ? state.effectPriorities
          : undefined,
      });
      const constraints = await constraintsPromise;
      const previous = options?.keepEffects && state.projectId === projectId ? state.rules : [];
      const rules = carryOverEffects(previous, data.rules).map((r) => applyMasks(r, constraints));
      set({
        causes: data.causes,
        effects: data.effects,
        rules,
        constraints,
        canGenerate: true,
        projectId,
        stale: false,
      });
      useTourStore.getState().complete("decision_table");
      nextLabel = "generateDecisionTable";
      await get().persist();
    } catch (e: unknown) {
      set({ error: e instanceof Error ? e.message : String(e) });
    } finally {
      set({ loading: false });
    }
  },

  updateEffect: (ruleId, effectId, value) => {
    set((state) => ({
      ...state,
      rules: state.rules.map((r) =>
        r.id === ruleId
          ? applyMasks({ ...r, effects: { ...r.effects, [effectId]: value } }, state.constraints)
          : r
      ),
    }));
    schedulePersist(get().projectId, get().persist, () => get().projectId);
  },

  updateCause: (ruleId, causeId, value) => {
    set((state) => ({
      ...state,
      rules: state.rules.map((r) =>
        r.id === ruleId
          ? { ...r, causes: { ...r.causes, [causeId]: value } }
          : r
      ),
    }));
    schedulePersist(get().projectId, get().persist, () => get().projectId);
  },

  reset: () => {
    cancelPendingPersist();
    set({ causes: [], effects: [], rules: [], canGenerate: false, error: null, effectPriorities: {}, effectMode: "binary", enableOverride: false });
  },

  // REQ-5013/5019: Collapsing – redundant Regeln zusammenfassen
  runCollapse: async (projectId) => {
    set({ loading: true });
    try {
      const data = await decisionTableApi.collapse(projectId);
      set({
        rules: data.rules || [],
        collapsedCount: data.collapsed_count || 0,
        projectId,
      });
      nextLabel = "collapseDecisionTable";
      await get().persist();
    } catch (e: unknown) {
      reportError(e, "decisionTableView.collapseError", "Regeln konnten nicht zusammengefasst werden");
    } finally {
      set({ loading: false });
    }
  },

  // REQ-5014/5020: Validation – Checksum, Widersprueche, Luecken
  // Beim Oeffnen: gespeicherte Tabelle laden (sonst nur Ursachen und Wirkungen)
  loadCategories: async (projectId) => {
    // Offene Zelländerung des bisherigen Projekts sofort speichern, nicht unter dem neuen
    const previous = get().projectId;
    if (persistTimer && pendingProjectId !== null && pendingProjectId === previous && previous !== projectId) {
      cancelPendingPersist();
      void get().persist();
    } else {
      cancelPendingPersist();
    }
    set({ loading: true, error: null, projectId });
    try {
      const [data, constraints] = await Promise.all([
        decisionTableApi.getState(projectId),
        constraintsApi.list(projectId).catch(() => [] as Constraint[]),
      ]);
      const loadedRules = data.saved ? data.rules ?? [] : [];
      lastSaved = { projectId, rules: copyRules(loadedRules), effectMode: data.effect_mode ?? "binary" };
      set({
        constraints,
        causes: data.causes ?? [],
        effects: data.effects ?? [],
        rules: data.saved ? data.rules ?? [] : [],
        effectMode: data.effect_mode ?? "binary",
        canGenerate: Boolean(data.saved && data.rules?.length),
        stale: Boolean(data.stale),
        loading: false,
      });
    } catch {
      set({ loading: false, error: tr("decisionTableView.loadError", "Kategorien konnten nicht geladen werden") });
    }
  },

  runValidate: async (projectId) => {
    set({ loading: true });
    try {
      const data = await decisionTableApi.validate(projectId);
      set({
        checksum: data.checksum || null,
        contradictions: data.contradictions || [],
        gaps: data.gaps || [],
      });
    } catch (e: unknown) {
      reportError(e, "decisionTableView.validateError", "Tabelle konnte nicht geprüft werden");
    } finally {
      set({ loading: false });
    }
  },

  // REQ-5021: Prioritaet fuer Wirkung setzen
  setEffectPriority: (effectId, priority) => {
    set((state) => {
      const newPriorities = { ...state.effectPriorities };
      if (priority === 999) delete newPriorities[effectId];
      else newPriorities[effectId] = priority;
      return { effectPriorities: newPriorities };
    });
  },

  // EPIC-20 Schulden: Modus- und Override-Actions
  setEffectMode: (mode) => set({ effectMode: mode }),
  setEnableOverride: (val) => set({ enableOverride: val }),
}));

// Nach Rückgängig/Wiederholen: offene Zelländerung verwerfen und gespeicherte Tabelle neu laden
useProjectHistory.subscribe((h, prev) => {
  if (h.revision === prev.revision) return;
  const { projectId } = useDecisionTableStore.getState();
  if (projectId === null || projectId !== h.projectId) return;
  cancelPendingPersist();
  void useDecisionTableStore.getState().loadCategories(projectId);
});
