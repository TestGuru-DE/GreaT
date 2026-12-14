// Generierungen: Löschen und Umbenennen rückgängig machen
import { describe, it, expect, vi, beforeEach } from "vitest";
import { deleteGenerationUndoable, renameGenerationUndoable } from "../generationHistory";
import { useProjectHistory } from "../projectHistoryStore";
import { generateApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  generateApi: { deleteGenerationForUndo: vi.fn(), restoreGeneration: vi.fn(), renameGeneration: vi.fn() },
}));

const snap = (n: number) => ({ data: { n }, signature: "s" + n });

describe("generationHistory", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useProjectHistory.setState({ projectId: null });
    useProjectHistory.getState().setProject(4);
  });

  it("Löschen: Undo stellt aus dem Schnappschuss her, Redo löscht die neue Generierung", async () => {
    vi.mocked(generateApi.deleteGenerationForUndo).mockResolvedValueOnce(snap(1) as never).mockResolvedValueOnce(snap(2) as never);
    vi.mocked(generateApi.restoreGeneration).mockResolvedValue({ id: 30, name: "G" } as never);
    await deleteGenerationUndoable(4, 10);
    expect(useProjectHistory.getState().nextUndoLabel()).toBe("deleteGeneration");
    await useProjectHistory.getState().undo();
    expect(generateApi.restoreGeneration).toHaveBeenCalledWith(4, snap(1));
    await useProjectHistory.getState().redo();
    expect(generateApi.deleteGenerationForUndo).toHaveBeenLastCalledWith(30);
    await useProjectHistory.getState().undo();
    expect(generateApi.restoreGeneration).toHaveBeenLastCalledWith(4, snap(2));
  });

  it("Löschen außerhalb des geöffneten Projekts: nur über den Hinweis, einmalig", async () => {
    vi.mocked(generateApi.deleteGenerationForUndo).mockResolvedValue(snap(1) as never);
    vi.mocked(generateApi.restoreGeneration).mockResolvedValue({ id: 31, name: "G" } as never);
    const undo = await deleteGenerationUndoable(9, 10);
    expect(useProjectHistory.getState().canUndo).toBe(false);
    expect(await undo()).toBe(true);
    expect(await undo()).toBe(false);
    expect(generateApi.restoreGeneration).toHaveBeenCalledTimes(1);
  });

  it("Umbenennen: Undo setzt den alten Namen", async () => {
    vi.mocked(generateApi.renameGeneration).mockResolvedValue({ id: 10, name: "Neu" } as never);
    await renameGenerationUndoable(4, 10, "Alt", "Neu");
    await useProjectHistory.getState().undo();
    expect(generateApi.renameGeneration).toHaveBeenLastCalledWith(10, "Alt");
  });
});
