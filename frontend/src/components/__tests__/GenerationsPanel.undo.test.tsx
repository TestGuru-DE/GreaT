// Generierungen im Projekt: Löschen mit Rückgängig im Hinweis, Umbenennen rückgängig
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import GenerationsPanel from "../GenerationsPanel";
import { generateApi } from "../../api/client";
import { useProjectHistory } from "../../store/projectHistoryStore";
import { useToastStore } from "../Toast";
import i18n from "../../i18n";

vi.mock("../../api/client", () => ({
  generateApi: {
    listGenerations: vi.fn(), deleteGenerationForUndo: vi.fn(), restoreGeneration: vi.fn(), renameGeneration: vi.fn(),
  },
  seedApi: { gapFill: vi.fn() },
}));

const GEN = { id: 12, strategy: "each", name: "Erste Runde", created_at: "2026-12-01T10:00:00", testcase_count: 3 };

describe("GenerationsPanel – Rückgängig", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    await i18n.changeLanguage("de");
    useProjectHistory.setState({ projectId: null });
    useProjectHistory.getState().setProject(4);
    vi.mocked(generateApi.listGenerations).mockResolvedValue([GEN] as never);
  });

  it("Löschen: der Hinweis bietet Rückgängig an und stellt die Generierung wieder her", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(generateApi.deleteGenerationForUndo).mockResolvedValue({ data: {}, signature: "x" } as never);
    vi.mocked(generateApi.restoreGeneration).mockResolvedValue({ id: 12, name: "Erste Runde" } as never);
    render(<GenerationsPanel projectId={4} />);
    fireEvent.click(await screen.findByTitle(i18n.t("generationsPanel.deleteTitle")));
    await waitFor(() => expect(generateApi.deleteGenerationForUndo).toHaveBeenCalledWith(12));
    const toast = useToastStore.getState().toasts.find((x) => x.message === "Generierung gelöscht.");
    expect(toast?.action?.label).toBe("Rückgängig");
    await act(async () => { toast!.action!.run(); });
    await waitFor(() => expect(generateApi.restoreGeneration).toHaveBeenCalledWith(4, { data: {}, signature: "x" }));
    await waitFor(() => expect(vi.mocked(generateApi.listGenerations).mock.calls.length).toBeGreaterThan(1));
  });
});
