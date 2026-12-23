// Wertreferenzierung: Auf der Seite „Generierungen“ (alle Projekte) öffnet der Hinweis die Auswahl
// für das Projekt der Generierung; Rückgängig gibt es im Hinweis nach der Übernahme.
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import GenerationsPage from "../GenerationsPage";
import { projectsApi, generateApi, valueUpdatesApi } from "../../api/client";
import { useToastStore } from "../../components/Toast";

vi.mock("../../api/client", () => ({
  projectsApi: { list: vi.fn() },
  generateApi: { listGenerations: vi.fn(), exportGeneration: vi.fn() },
  seedApi: { gapFill: vi.fn() },
  valueUpdatesApi: { list: vi.fn(), apply: vi.fn(), revert: vi.fn() },
}));

let applied: ((r: { change_set_id: number | null; updated: number; generations: number[] }) => void) | undefined;
const dialogProps = vi.fn();
vi.mock("../../components/ValueUpdatesDialog", async (orig) => ({
  ...(await orig<typeof import("../../components/ValueUpdatesDialog")>()),
  default: (props: { projectId: number; focusGenerationId?: number; onApplied?: typeof applied }) => {
    dialogProps(props);
    applied = props.onApplied;
    return <div data-testid="value-updates-dialog" />;
  },
}));

describe("GenerationsPage – offene Wertänderungen", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useToastStore.setState({ toasts: [] } as never);
    vi.mocked(projectsApi.list).mockResolvedValue([{ id: 4, name: "P4" }] as never);
    vi.mocked(generateApi.listGenerations).mockResolvedValue([
      { id: 8, name: "G8", strategy: "each", created_at: "2026-01-01T00:00:00Z", testcase_count: 2, value_updates: 1 },
    ] as never);
    vi.mocked(valueUpdatesApi.revert).mockResolvedValue({ reverted: 1, skipped: 0 });
  });

  it("öffnet die Auswahl für Projekt und Generierung und bietet Rückgängig an", async () => {
    render(<GenerationsPage />);
    fireEvent.click(await screen.findByTestId("value-updates-8"));
    expect(dialogProps).toHaveBeenLastCalledWith(expect.objectContaining({ projectId: 4, focusGenerationId: 8 }));
    applied?.({ change_set_id: 12, updated: 1, generations: [8] });
    const toast = await waitFor(() => {
      const last = useToastStore.getState().toasts.at(-1);
      if (!last?.action) throw new Error("kein Hinweis mit Aktion");
      return last;
    });
    toast.action?.run();
    await waitFor(() => expect(valueUpdatesApi.revert).toHaveBeenCalledWith(4, 12));
  });
});
