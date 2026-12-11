// Rückgängig/Wiederholen für das ganze Projekt (eine gemeinsame Historie je Projekt).
// Jede Änderung am Testmodell legt einen Befehl mit Gegenoperation an; Undo/Redo rufen die API auf.
// Danach wird "revision" erhöht, damit alle Bereiche (Kategoriebaum, Regeln, ...) neu laden.
// Die Historie gilt für die Sitzung im geöffneten Projekt; beim Wechsel des Projekts wird sie geleert.
import { create } from "zustand";

export interface HistoryCommand {
  /** i18n-Schlüssel unter "history.*" für Tooltip und Meldungen */
  label: string;
  undo: () => Promise<void>;
  redo: () => Promise<void>;
}

interface Entry extends HistoryCommand { id: number }

interface ProjectHistoryStore {
  projectId: number | null;
  past: Entry[];
  future: Entry[];
  canUndo: boolean;
  canRedo: boolean;
  busy: boolean;
  /** Zählt jede ausgeführte Rücknahme/Wiederholung; Bereiche laden bei Änderung neu */
  revision: number;
  /** Fehlertext, wenn eine Rücknahme scheiterte (Historie wurde dann verworfen) */
  error: string | null;
  setProject: (projectId: number) => void;
  /** Befehl anlegen; liefert seine ID (z. B. für "Rückgängig" im Hinweis nach dem Löschen) */
  push: (cmd: HistoryCommand) => number;
  undo: () => Promise<void>;
  redo: () => Promise<void>;
  /** Nimmt den Befehl nur zurück, wenn er noch der letzte ist */
  undoIfLast: (id: number) => Promise<boolean>;
  reset: () => void;
  nextUndoLabel: () => string | null;
  nextRedoLabel: () => string | null;
}

export const MAX_HISTORY = 100;
let nextId = 0;

export const useProjectHistory = create<ProjectHistoryStore>((set, get) => {
  const flags = (past: Entry[], future: Entry[]) => ({ canUndo: past.length > 0, canRedo: future.length > 0 });

  const run = async (direction: "undo" | "redo") => {
    const s = get();
    const stack = direction === "undo" ? s.past : s.future;
    if (stack.length === 0 || s.busy) return;
    const cmd = direction === "undo" ? stack[stack.length - 1] : stack[0];
    set({ busy: true, error: null });
    try {
      await (direction === "undo" ? cmd.undo() : cmd.redo());
      set((st) => {
        const past = direction === "undo" ? st.past.slice(0, -1) : [...st.past, cmd];
        const future = direction === "undo" ? [cmd, ...st.future] : st.future.slice(1);
        return { past, future, ...flags(past, future) };
      });
    } catch (e) {
      // Server-Stand passt nicht mehr zur Historie: Historie verwerfen statt Inkonsistenzen
      set({ error: e instanceof Error ? e.message : String(e), past: [], future: [], canUndo: false, canRedo: false });
    } finally {
      set((st) => ({ busy: false, revision: st.revision + 1 }));
    }
  };

  return {
    projectId: null,
    past: [],
    future: [],
    canUndo: false,
    canRedo: false,
    busy: false,
    revision: 0,
    error: null,

    setProject: (projectId) => {
      if (get().projectId === projectId) return;
      set({ projectId, past: [], future: [], canUndo: false, canRedo: false, error: null });
    },

    push: (cmd) => {
      const entry: Entry = { ...cmd, id: ++nextId };
      set((s) => {
        const past = [...s.past.slice(-(MAX_HISTORY - 1)), entry];
        return { past, future: [], ...flags(past, []) };
      });
      return entry.id;
    },

    undo: () => run("undo"),
    redo: () => run("redo"),

    undoIfLast: async (id) => {
      const past = get().past;
      if (past.length === 0 || past[past.length - 1].id !== id) return false;
      await run("undo");
      return true;
    },

    reset: () => set({ past: [], future: [], canUndo: false, canRedo: false, error: null }),

    nextUndoLabel: () => {
      const past = get().past;
      return past.length > 0 ? past[past.length - 1].label : null;
    },
    nextRedoLabel: () => {
      const future = get().future;
      return future.length > 0 ? future[0].label : null;
    },
  };
});
