// Herkunft uebernommener Projektelemente (KI-Anforderungs-Analyse), je Projekt einmal geladen.
import { create } from "zustand";
import { aiTraceApi, type AiTrace, type AiTraceElement } from "../api/client";

interface TraceStore {
  byProject: Record<number, AiTrace[]>;
  load: (projectId: number) => Promise<void>;
}

export const useTraceStore = create<TraceStore>((set) => ({
  byProject: {},
  load: async (projectId) => {
    try {
      const list = await aiTraceApi.list(projectId);
      set((s) => ({ byProject: { ...s.byProject, [projectId]: list } }));
    } catch {
      set((s) => ({ byProject: { ...s.byProject, [projectId]: [] } }));
    }
  },
}));

const EMPTY: AiTrace[] = [];

/** Herkunftseintraege eines Projekts (leer, solange nicht geladen). */
export function useProjectTraces(projectId: number): AiTrace[] {
  return useTraceStore((s) => s.byProject[projectId] ?? EMPTY);
}

/** Herkunftseintraege eines Elements. */
export function tracesOf(list: AiTrace[], type: AiTraceElement, id: number): AiTrace[] {
  return list.filter((x) => x.element_type === type && x.element_id === id);
}
