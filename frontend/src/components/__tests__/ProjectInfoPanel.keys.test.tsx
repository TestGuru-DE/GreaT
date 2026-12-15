// Bearbeitbare Listen der Projektinformationen: Beim Entfernen einer Zeile bleiben die Eingabefelder
// der übrigen Zeilen erhalten (stabile Schlüssel statt Index), der Fokus springt nicht weg.
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, within } from "@testing-library/react";
import ProjectInfoPanel, { EMPTY_PROJECT_INFO } from "../ProjectInfoPanel";
import { projectInfoApi } from "../../api/client";
import i18n from "../../i18n";

vi.mock("../../api/client", () => ({
  projectInfoApi: { get: vi.fn(), update: vi.fn(), upload: vi.fn(), download: vi.fn(), remove: vi.fn() },
}));

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(projectInfoApi.get).mockReset().mockResolvedValue({
    info: {
      ...EMPTY_PROJECT_INFO,
      requirements: [{ id: "A-1", title: "Erste", link: "" }, { id: "B-2", title: "Zweite", link: "" }],
    },
    attachments: [], max_attachment_bytes: 1024,
  });
});

describe("Projektinformationen: stabile Zeilen", () => {
  it("behält das Feld der zweiten Zeile, wenn die erste entfernt wird", async () => {
    render(<ProjectInfoPanel projectId={4} />);
    const list = await screen.findByTestId("requirements");
    const second = within(list).getByDisplayValue("B-2");
    second.focus();
    fireEvent.click(within(list).getByRole("button", { name: `${i18n.t("projectInfo.requirement.remove")} 1` }));
    expect(second.isConnected).toBe(true);
    expect(second).toHaveValue("B-2");
    expect(document.activeElement).toBe(second);
  });
});
