// REQ-6009: Zustand Store fuer Seed-Saetze und Lueckenschluss
import { create } from "zustand";
import { seedApi } from "../api/client";
import { useProjectHistory } from "./projectHistoryStore";
import { tr } from "../lib/i18nText";
import { seedRefs, refFor, moveRef, type Ref } from "./modelRefs";
import type {
  SeedSet,
  SeedSetList,
  SeedSetCreate,
  SeedSetUpdate,
  SeedCSVImportResponse,
  GapFillResponse,
} from "../types";

interface SeedStore {
  // State
  seedSets: SeedSetList[];
  currentSet: SeedSet | null;
  loading: boolean;
  error: string | null;
  msg: { text: string; type: "ok" | "warn" | "error" } | null;

  // CRUD Actions
  fetchSeedSets: (projectId: number) => Promise<void>;
  createSeedSet: (projectId: number, data: SeedSetCreate) => Promise<SeedSetList | null>;
  loadSeedSet: (projectId: number, seedSetId: number) => Promise<void>;
  updateSeedSet: (projectId: number, seedSetId: number, data: SeedSetUpdate) => Promise<void>;
  deleteSeedSet: (projectId: number, seedSetId: number) => Promise<void>;

  // CSV Import
  importCsv: (projectId: number, name: string, file: File) => Promise<SeedCSVImportResponse | null>;

  // Gap Fill
  gapFill: (generationId: number, strategy?: string, tStrength?: number) => Promise<GapFillResponse | null>;

  // Internal helpers
  setSelectedSet: (seedSet: SeedSet | null) => void;
  addSeed: (assignment: Record<string, string | null>) => void;
  removeSeed: (index: number) => void;
  updateSeed: (index: number, assignment: Record<string, string | null>) => void;
  clearMsg: () => void;
}

// Projekt der zuletzt geladenen Liste (zum Neuladen nach Rückgängig/Wiederholen)
let lastProjectId: number | null = null;
let loadSetSeq = 0;

/** Inhalt eines Seed-Satzes, um ihn nach dem Löschen oder Ändern wiederherzustellen */
const contentOf = (s: SeedSet): SeedSetCreate => ({ name: s.name, seeds: s.seed_cases.map((c) => c.assignment) });

/** Rückgängig für einen neu angelegten Seed-Satz (Anlegen, CSV-Import, Klassifikationsbaum) */
export const pushCreated = (projectId: number, id: number, label: string) => {
  const ref = refFor(seedRefs, id);
  let content: SeedSetCreate | null = null;
  useProjectHistory.getState().push({
    label,
    undo: async () => {
      content = contentOf(await seedApi.get(projectId, ref.id));
      await seedApi.delete(projectId, ref.id);
    },
    redo: async () => {
      if (!content) return;
      const again = await seedApi.create(projectId, content);
      moveRef(seedRefs, ref, again.id);
    },
  });
};

export const useSeedStore = create<SeedStore>((set, get) => ({
  seedSets: [],
  currentSet: null,
  loading: false,
  error: null,
  msg: null,

  fetchSeedSets: async (projectId) => {
    lastProjectId = projectId;
    set({ loading: true, error: null });
    try {
      const sets = await seedApi.list(projectId);
      set({ seedSets: sets, loading: false });
    } catch (e) {
      set({ error: String(e), loading: false });
    }
  },

  createSeedSet: async (projectId, data) => {
    set({ loading: true, error: null, msg: null });
    try {
      const res = await seedApi.create(projectId, data);
      pushCreated(projectId, res.id, "createSeedSet");
      if (res.warnings.length > 0) {
        set({ msg: { text: res.warnings.join("; "), type: "warn" } });
      } else {
        set({ msg: { text: tr("seedStore.created", "Seed-Satz erstellt"), type: "ok" } });
      }
      // Liste aktualisieren
      await get().fetchSeedSets(projectId);
      set({ loading: false });
      return { id: res.id, name: res.name, seed_count: res.seed_count, created_at: "" };
    } catch (e) {
      set({ error: String(e), loading: false });
      return null;
    }
  },

  loadSeedSet: async (projectId, seedSetId) => {
    // Nur die zuletzt gestartete Anfrage darf den geöffneten Satz setzen
    const seq = ++loadSetSeq;
    set({ loading: true, error: null });
    try {
      const seedSet = await seedApi.get(projectId, seedSetId);
      if (seq === loadSetSeq) set({ currentSet: seedSet, loading: false });
    } catch (e) {
      if (seq === loadSetSeq) set({ error: String(e), loading: false });
    }
  },

  updateSeedSet: async (projectId, seedSetId, data) => {
    set({ loading: true, error: null, msg: null });
    try {
      const before = contentOf(await seedApi.get(projectId, seedSetId));
      const res = await seedApi.update(projectId, seedSetId, data);
      const ref: Ref = refFor(seedRefs, seedSetId);
      useProjectHistory.getState().push({
        label: "updateSeedSet",
        undo: async () => { await seedApi.update(projectId, ref.id, before); },
        redo: async () => { await seedApi.update(projectId, ref.id, data); },
      });
      if (res.warnings.length > 0) {
        set({ msg: { text: res.warnings.join("; "), type: "warn" } });
      } else {
        set({ msg: { text: tr("seedStore.updated", "Seed-Satz aktualisiert"), type: "ok" } });
      }
      // Detail und Liste aktualisieren
      await get().loadSeedSet(projectId, seedSetId);
      await get().fetchSeedSets(projectId);
      set({ loading: false });
    } catch (e) {
      set({ error: String(e), loading: false });
    }
  },

  deleteSeedSet: async (projectId, seedSetId) => {
    set({ loading: true, error: null });
    try {
      const before = contentOf(await seedApi.get(projectId, seedSetId));
      await seedApi.delete(projectId, seedSetId);
      const ref: Ref = refFor(seedRefs, seedSetId);
      useProjectHistory.getState().push({
        label: "deleteSeedSet",
        undo: async () => {
          const again = await seedApi.create(projectId, before);
          moveRef(seedRefs, ref, again.id);
        },
        redo: async () => { await seedApi.delete(projectId, ref.id); },
      });
      set({
        seedSets: get().seedSets.filter((s) => s.id !== seedSetId),
        currentSet: get().currentSet?.id === seedSetId ? null : get().currentSet,
        loading: false,
        msg: { text: tr("seedStore.deleted", "Seed-Satz gelöscht"), type: "ok" },
      });
    } catch (e) {
      set({ error: String(e), loading: false });
    }
  },

  importCsv: async (projectId, name, file) => {
    set({ loading: true, error: null, msg: null });
    try {
      const res = await seedApi.importCsv(projectId, name, file);
      pushCreated(projectId, res.id, "importSeedSet");
      if (res.warnings.length > 0) {
        set({ msg: { text: res.warnings.join("; "), type: "warn" } });
      } else {
        set({ msg: { text: tr("seedStore.imported", "{{count}} Seeds importiert", { count: res.seed_count }), type: "ok" } });
      }
      await get().fetchSeedSets(projectId);
      set({ loading: false });
      return res;
    } catch (e) {
      set({ error: String(e), loading: false });
      return null;
    }
  },

  // Ohne Angabe uebernimmt der Server Strategie und Staerke der Generierung
  gapFill: async (generationId, strategy, tStrength) => {
    set({ loading: true, error: null, msg: null });
    try {
      const res = await seedApi.gapFill(generationId, strategy, tStrength);
      if (res.warnings.length > 0) {
        set({ msg: { text: res.warnings.join("; "), type: "warn" } });
      } else {
        set({ msg: { text: tr("seedStore.gapFilled", "Lückenschluss: {{count}} ergänzt", { count: res.supplemented_count }), type: "ok" } });
      }
      set({ loading: false });
      return res;
    } catch (e) {
      set({ error: String(e), loading: false });
      return null;
    }
  },

  setSelectedSet: (seedSet) => set({ currentSet: seedSet }),

  // In-memory seed editing (before save)
  addSeed: (assignment) => {
    set((state) => {
      if (!state.currentSet) return state;
      const newCases = [...state.currentSet.seed_cases, {
        id: -Date.now(), // temporary negative ID
        assignment,
        order_index: state.currentSet.seed_cases.length,
      }];
      return {
        currentSet: {
          ...state.currentSet,
          seed_cases: newCases,
          seed_count: newCases.length,
        },
      };
    });
  },

  removeSeed: (index) => {
    set((state) => {
      if (!state.currentSet) return state;
      const newCases = state.currentSet.seed_cases.filter((_, i) => i !== index);
      return {
        currentSet: {
          ...state.currentSet,
          seed_cases: newCases,
          seed_count: newCases.length,
        },
      };
    });
  },

  updateSeed: (index, assignment) => {
    set((state) => {
      if (!state.currentSet) return state;
      const newCases = state.currentSet.seed_cases.map((sc, i) =>
        i === index ? { ...sc, assignment } : sc
      );
      return {
        currentSet: {
          ...state.currentSet,
          seed_cases: newCases,
        },
      };
    });
  },

  clearMsg: () => set({ msg: null }),
}));

// Nach Rückgängig/Wiederholen: Liste und geöffneten Satz neu laden
useProjectHistory.subscribe((h, prev) => {
  if (h.revision === prev.revision || lastProjectId === null) return;
  const pid = lastProjectId;
  const open = useSeedStore.getState().currentSet;
  void useSeedStore.getState().fetchSeedSets(pid);
  if (open) {
    seedApi.get(pid, open.id)
      .then((fresh) => useSeedStore.setState({ currentSet: fresh }))
      .catch(() => useSeedStore.setState({ currentSet: null }));
  }
});
