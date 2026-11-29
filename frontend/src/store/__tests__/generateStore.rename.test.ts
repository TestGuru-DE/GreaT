import { describe, it, expect, vi, beforeEach } from "vitest";

vi.mock("../../api/client", () => ({
  generateApi: { renameTestcase: vi.fn(), renameAllTestcases: vi.fn() },
}));

import { generateApi } from "../../api/client";
import { useGenerateStore } from "../generateStore";

const tc = (id: number, name: string) => ({ id, name, assignments: {} });

beforeEach(() => {
  useGenerateStore.setState({ generationId: 4, testcases: [tc(12, "TC_3"), tc(10, "TC_1"), tc(11, "TC_2")] } as never);
});

describe("generateStore: Testfaelle umbenennen", () => {
  it("uebernimmt den Namen vom Server", async () => {
    vi.mocked(generateApi.renameTestcase).mockResolvedValue({ id: 10, name: "Leichter Brief" });
    await useGenerateStore.getState().renameTestcase(10, " Leichter Brief ");
    expect(useGenerateStore.getState().testcases.map((t) => t.name)).toEqual(["TC_3", "Leichter Brief", "TC_2"]);
  });

  it("ordnet die Gruppennamen in Erzeugungsreihenfolge zu", async () => {
    vi.mocked(generateApi.renameAllTestcases).mockResolvedValue({ count: 3, names: ["Fall 1", "Fall 2", "Fall 3"] });
    await useGenerateStore.getState().renameAllTestcases("Fall");
    expect(generateApi.renameAllTestcases).toHaveBeenCalledWith(4, "Fall", 1);
    const byId = Object.fromEntries(useGenerateStore.getState().testcases.map((t) => [t.id, t.name]));
    expect(byId).toEqual({ 10: "Fall 1", 11: "Fall 2", 12: "Fall 3" });
  });
});
