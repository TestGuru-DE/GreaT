// Späte Antworten überschreiben keine neueren Daten (Generierung, Seed-Satz, Kategorien).
import { describe, it, expect, vi, beforeEach } from "vitest";
import { useGenerateStore } from "../generateStore";
import { useSeedStore } from "../seedStore";
import { useCategoryStore } from "../categoryStore";
import { generateApi, seedApi, categoriesApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  generateApi: { getTestcases: vi.fn() },
  seedApi: { get: vi.fn() },
  categoriesApi: { list: vi.fn() },
  valuesApi: { list: vi.fn().mockResolvedValue([]) },
}));

function deferred<T>() {
  let resolve!: (v: T) => void;
  const promise = new Promise<T>((r) => { resolve = r; });
  return { promise, resolve };
}

beforeEach(() => { vi.clearAllMocks(); });

describe("Späte Antworten", () => {
  it("Generierung: die zuletzt gewählte gewinnt", async () => {
    const slow = deferred<unknown>();
    vi.mocked(generateApi.getTestcases)
      .mockReturnValueOnce(slow.promise as never)
      .mockResolvedValueOnce({ testcases: [{ id: 2 }], risk_summary: null, result_categories: [] } as never);
    const first = useGenerateStore.getState().loadGeneration(1);
    await useGenerateStore.getState().loadGeneration(2);
    slow.resolve({ testcases: [{ id: 1 }], risk_summary: null, result_categories: [] });
    await first;
    expect(useGenerateStore.getState().generationId).toBe(2);
    expect(useGenerateStore.getState().testcases.map((t) => t.id)).toEqual([2]);
  });

  it("Seed-Satz: der zuletzt geöffnete gewinnt", async () => {
    const slow = deferred<unknown>();
    vi.mocked(seedApi.get).mockReturnValueOnce(slow.promise as never).mockResolvedValueOnce({ id: 2 } as never);
    const first = useSeedStore.getState().loadSeedSet(1, 1);
    await useSeedStore.getState().loadSeedSet(1, 2);
    slow.resolve({ id: 1 });
    await first;
    expect(useSeedStore.getState().currentSet?.id).toBe(2);
  });

  it("Kategorien: das zuletzt gewählte Projekt gewinnt", async () => {
    const slow = deferred<unknown>();
    vi.mocked(categoriesApi.list).mockReturnValueOnce(slow.promise as never).mockResolvedValueOnce([{ id: 20 }] as never);
    const first = useCategoryStore.getState().fetchCategories(1);
    await useCategoryStore.getState().fetchCategories(2);
    slow.resolve([{ id: 10 }]);
    await first;
    expect(useCategoryStore.getState().categories.map((c) => c.id)).toEqual([20]);
  });
});
