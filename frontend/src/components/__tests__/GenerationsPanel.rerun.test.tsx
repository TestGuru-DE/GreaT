// Gespeicherte Generierungsparameter anzeigen und mit ihnen neu generieren
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import GenerationsPanel from "../GenerationsPanel";
import { generateApi } from "../../api/client";

vi.mock("../../api/client", () => ({
  generateApi: {
    listGenerations: vi.fn(),
    renameGeneration: vi.fn(),
    deleteGeneration: vi.fn(),
    exportGeneration: vi.fn(),
    run: vi.fn(),
  },
  seedApi: { gapFill: vi.fn() },
}));

const PARAMS = { strategy: "t_wise" as const, t_strength: 3, limit: 50, apply_rules: true, single_error: true };
const WITH = {
  id: 21, name: "Mit Parametern", strategy: "t_wise", created_at: "2026-01-01T00:00:00Z",
  testcase_count: 9, params: PARAMS, created_by_name: "anna",
};
const WITHOUT = {
  id: 22, name: "Alt", strategy: "each", created_at: "2025-01-01T00:00:00Z", testcase_count: 3,
};

describe("GenerationsPanel – Parameter und Neu generieren", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(generateApi.listGenerations).mockResolvedValue([WITH, WITHOUT] as never);
  });

  it("zeigt Parameter und Ersteller nur, wenn gespeichert", async () => {
    render(<GenerationsPanel projectId={5} />);
    const line = await screen.findByTestId("panel-params-21");
    expect(line).toHaveTextContent("generationsPanel.params.rules");
    expect(line).toHaveTextContent("generationsPanel.params.t");
    expect(line).toHaveTextContent("generationsPanel.params.limit");
    expect(line).toHaveTextContent("generationsPanel.params.singleError");
    expect(line).toHaveTextContent("generationsPanel.params.by");
    expect(screen.queryByTestId("panel-params-22")).not.toBeInTheDocument();
  });

  it("bietet Neu generieren nur bei gespeicherten Parametern an", async () => {
    render(<GenerationsPanel projectId={5} />);
    expect(await screen.findByTestId("panel-rerun-21")).toBeInTheDocument();
    expect(screen.queryByTestId("panel-rerun-22")).not.toBeInTheDocument();
  });

  it("generiert mit genau den gespeicherten Parametern und lädt neu", async () => {
    vi.mocked(generateApi.run).mockResolvedValue({ generation_id: 23, count: 9 } as never);
    render(<GenerationsPanel projectId={5} />);
    fireEvent.click(await screen.findByTestId("panel-rerun-21"));
    await waitFor(() => expect(generateApi.run).toHaveBeenCalledWith(5, PARAMS));
    expect(await screen.findByTestId("generations-panel-msg")).toHaveTextContent("generationsPanel.rerunDone");
    await waitFor(() => expect(generateApi.listGenerations).toHaveBeenCalledTimes(2));
  });

  it("zeigt einen Fehler, wenn die Generierung scheitert", async () => {
    vi.mocked(generateApi.run).mockRejectedValue(new Error("Seed-Satz fehlt"));
    render(<GenerationsPanel projectId={5} />);
    fireEvent.click(await screen.findByTestId("panel-rerun-21"));
    expect(await screen.findByRole("alert")).toHaveTextContent("Seed-Satz fehlt");
  });
});
