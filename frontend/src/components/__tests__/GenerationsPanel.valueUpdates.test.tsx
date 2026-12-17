// Wertreferenzierung: Generierungen mit offenen Wertänderungen zeigen einen Hinweis;
// ein Klick öffnet die Auswahl mit den Änderungen dieser Generierung.
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import GenerationsPanel from "../GenerationsPanel";
import { generateApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  generateApi: {
    listGenerations: vi.fn(), renameGeneration: vi.fn(), deleteGeneration: vi.fn(),
    exportGeneration: vi.fn(), run: vi.fn(), modelDiff: vi.fn(),
  },
  seedApi: { gapFill: vi.fn() },
}));

const dialogProps = vi.fn();
vi.mock("../ValueUpdatesDialog", async (orig) => ({
  ...(await orig<typeof import("../ValueUpdatesDialog")>()),
  default: (props: { projectId: number; focusGenerationId?: number }) => {
    dialogProps(props);
    return <div data-testid="value-updates-dialog" />;
  },
}));

const GEN = { strategy: "pairwise", created_at: "2026-01-01T00:00:00Z", testcase_count: 4 };

describe("GenerationsPanel – offene Wertänderungen", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(generateApi.listGenerations).mockResolvedValue([
      { ...GEN, id: 31, name: "Mit Änderungen", value_updates: 2 },
      { ...GEN, id: 32, name: "Aktuell", value_updates: 0 },
    ] as never);
  });

  it("zeigt den Hinweis nur bei offenen Änderungen", async () => {
    render(<GenerationsPanel projectId={1} />);
    expect(await screen.findByTestId("value-updates-31")).toHaveTextContent("valueUpdates.badge");
    expect(screen.queryByTestId("value-updates-32")).not.toBeInTheDocument();
  });

  it("öffnet die Auswahl für diese Generierung", async () => {
    render(<GenerationsPanel projectId={1} />);
    fireEvent.click(await screen.findByTestId("value-updates-31"));
    expect(await screen.findByTestId("value-updates-dialog")).toBeInTheDocument();
    expect(dialogProps).toHaveBeenLastCalledWith(expect.objectContaining({ projectId: 1, focusGenerationId: 31 }));
  });
});
