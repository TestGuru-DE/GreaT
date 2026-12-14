// Projektweite Historie: Reihenfolge, Wiederholen, Projektwechsel, Fehler
import { describe, it, expect, vi, beforeEach } from "vitest";
import { useProjectHistory } from "../projectHistoryStore";

const cmd = (label: string, log: string[]) => ({
  label,
  undo: vi.fn(async () => { log.push("undo " + label); }),
  redo: vi.fn(async () => { log.push("redo " + label); }),
});

describe("projectHistoryStore", () => {
  beforeEach(() => {
    useProjectHistory.setState({ projectId: null });
    useProjectHistory.getState().setProject(1);
  });

  it("nimmt Änderungen in umgekehrter Reihenfolge zurück und wiederholt sie", async () => {
    const log: string[] = [];
    const h = useProjectHistory.getState();
    h.push(cmd("a", log));
    h.push(cmd("b", log));
    expect(useProjectHistory.getState().nextUndoLabel()).toBe("b");
    await useProjectHistory.getState().undo();
    await useProjectHistory.getState().undo();
    expect(useProjectHistory.getState().canUndo).toBe(false);
    expect(useProjectHistory.getState().nextRedoLabel()).toBe("a");
    await useProjectHistory.getState().redo();
    expect(log).toEqual(["undo b", "undo a", "redo a"]);
    expect(useProjectHistory.getState().nextUndoLabel()).toBe("a");
    expect(useProjectHistory.getState().nextRedoLabel()).toBe("b");
  });

  it("eine neue Änderung verwirft die Wiederholen-Liste", async () => {
    const log: string[] = [];
    useProjectHistory.getState().push(cmd("a", log));
    await useProjectHistory.getState().undo();
    expect(useProjectHistory.getState().canRedo).toBe(true);
    useProjectHistory.getState().push(cmd("c", log));
    expect(useProjectHistory.getState().canRedo).toBe(false);
  });

  it("erhöht nach jedem Undo/Redo die Revision", async () => {
    const r0 = useProjectHistory.getState().revision;
    useProjectHistory.getState().push(cmd("a", []));
    await useProjectHistory.getState().undo();
    await useProjectHistory.getState().redo();
    expect(useProjectHistory.getState().revision).toBe(r0 + 2);
  });

  it("undoIfLast nimmt nur den noch letzten Befehl zurück", async () => {
    const log: string[] = [];
    const first = useProjectHistory.getState().push(cmd("a", log));
    useProjectHistory.getState().push(cmd("b", log));
    expect(await useProjectHistory.getState().undoIfLast(first)).toBe(false);
    expect(log).toEqual([]);
  });

  it("leert die Historie beim Projektwechsel, nicht beim erneuten Setzen desselben Projekts", () => {
    useProjectHistory.getState().push(cmd("a", []));
    useProjectHistory.getState().setProject(1);
    expect(useProjectHistory.getState().canUndo).toBe(true);
    useProjectHistory.getState().setProject(2);
    expect(useProjectHistory.getState().canUndo).toBe(false);
  });

  it("verwirft die Historie, wenn eine Rücknahme scheitert", async () => {
    useProjectHistory.getState().push(cmd("a", []));
    useProjectHistory.getState().push({ label: "b", undo: async () => { throw new Error("weg"); }, redo: async () => {} });
    await useProjectHistory.getState().undo();
    const s = useProjectHistory.getState();
    expect(s.error).toBe("weg");
    expect(s.canUndo).toBe(false);
    expect(s.busy).toBe(false);
  });
});
