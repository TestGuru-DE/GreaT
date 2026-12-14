// Startwerte (Seed-Sätze): Anlegen, Ändern und Löschen rückgängig machen
import { describe, it, expect, vi, beforeEach } from "vitest";
import { useSeedStore } from "../seedStore";
import { useProjectHistory } from "../projectHistoryStore";
import { seedApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  seedApi: { list: vi.fn().mockResolvedValue([]), get: vi.fn(), create: vi.fn(), update: vi.fn(), delete: vi.fn(), importCsv: vi.fn() },
}));

const SET = { id: 5, project_id: 2, name: "Alt", created_at: "", updated_at: "", seed_count: 1,
  seed_cases: [{ id: 1, order_index: 0, assignment: { Zone: "EU" } }] };

describe("seedStore Rückgängig", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(seedApi.list).mockResolvedValue([] as never);
    useProjectHistory.setState({ projectId: null });
    useProjectHistory.getState().setProject(2);
  });

  it("Löschen: Undo legt den Satz mit Inhalt neu an, Redo löscht die neue ID", async () => {
    vi.mocked(seedApi.get).mockResolvedValue(SET as never);
    vi.mocked(seedApi.create).mockResolvedValue({ id: 9, name: "Alt", seed_count: 1, warnings: [] } as never);
    await useSeedStore.getState().deleteSeedSet(2, 5);
    await useProjectHistory.getState().undo();
    expect(seedApi.create).toHaveBeenCalledWith(2, { name: "Alt", seeds: [{ Zone: "EU" }] });
    await useProjectHistory.getState().redo();
    expect(seedApi.delete).toHaveBeenLastCalledWith(2, 9);
  });

  it("Ändern: Undo schreibt den vorherigen Inhalt zurück", async () => {
    vi.mocked(seedApi.get).mockResolvedValue(SET as never);
    vi.mocked(seedApi.update).mockResolvedValue({ id: 5, name: "Neu", seed_count: 0, warnings: [] } as never);
    await useSeedStore.getState().updateSeedSet(2, 5, { name: "Neu", seeds: [] });
    await useProjectHistory.getState().undo();
    expect(seedApi.update).toHaveBeenLastCalledWith(2, 5, { name: "Alt", seeds: [{ Zone: "EU" }] });
  });

  it("Anlegen: Undo löscht den neuen Satz, Redo legt ihn wieder an", async () => {
    vi.mocked(seedApi.create).mockResolvedValueOnce({ id: 6, name: "N", seed_count: 1, warnings: [] } as never)
      .mockResolvedValueOnce({ id: 7, name: "N", seed_count: 1, warnings: [] } as never);
    vi.mocked(seedApi.get).mockResolvedValue({ ...SET, id: 6, name: "N" } as never);
    await useSeedStore.getState().createSeedSet(2, { name: "N", seeds: [{ Zone: "EU" }] });
    await useProjectHistory.getState().undo();
    expect(seedApi.delete).toHaveBeenCalledWith(2, 6);
    await useProjectHistory.getState().redo();
    expect(seedApi.create).toHaveBeenLastCalledWith(2, { name: "N", seeds: [{ Zone: "EU" }] });
  });
});
