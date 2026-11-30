// Projektinformationen: Laden, Bearbeiten, Speichern, Listen, Link-Pruefung, Markdown-Vorschau, Anhaenge.
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import ProjectInfoPanel, { EMPTY_PROJECT_INFO } from "../ProjectInfoPanel";
import { projectInfoApi } from "../../api/client";
import i18n from "../../i18n";

vi.mock("../../api/client", () => ({
  projectInfoApi: { get: vi.fn(), update: vi.fn(), upload: vi.fn(), download: vi.fn(), remove: vi.fn() },
}));

const STORED = {
  ...EMPTY_PROJECT_INFO,
  description: "# Porto\n\nPrueft **alle** Stufen.",
  test_object: "Shop-Backend",
  requirements: [{ id: "SHOP-1", title: "Porto", link: "https://jira.example.com/browse/SHOP-1" }],
};
const ATTACHMENT = { id: 7, filename: "Spezifikation.pdf", content_type: "application/pdf", size: 2048, created_at: "2026-11-29T10:00:00" };

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(projectInfoApi.get).mockReset().mockResolvedValue({
    info: STORED, attachments: [ATTACHMENT], max_attachment_bytes: 10 * 1024 * 1024,
  });
  vi.mocked(projectInfoApi.update).mockReset().mockImplementation(async (_pid, info) => ({
    info, attachments: [ATTACHMENT], max_attachment_bytes: 10 * 1024 * 1024,
  }));
  vi.mocked(projectInfoApi.upload).mockReset();
  vi.mocked(projectInfoApi.remove).mockReset().mockResolvedValue(undefined as never);
});

async function renderPanel(onDirtyChange = vi.fn()) {
  render(<ProjectInfoPanel projectId={4} onDirtyChange={onDirtyChange} />);
  await screen.findByTestId("project-info");
  return onDirtyChange;
}

describe("Projektinformationen", () => {
  it("zeigt gespeicherte Angaben, die Beschreibung als Markdown und die Anhaenge", async () => {
    await renderPanel();
    expect(projectInfoApi.get).toHaveBeenCalledWith(4);
    expect(screen.getByDisplayValue("Shop-Backend")).toBeInTheDocument();
    const preview = screen.getByTestId("project-info-description-preview");
    expect(within(preview).getByRole("heading", { name: "Porto" })).toBeInTheDocument();
    expect(within(preview).getByText("alle").tagName).toBe("STRONG");
    expect(screen.getByRole("link", { name: "Link öffnen" })).toHaveAttribute("href", "https://jira.example.com/browse/SHOP-1");
    expect(screen.getByTestId("attachment-row")).toHaveTextContent("Spezifikation.pdf");
    expect(screen.getByTestId("project-info-status")).toHaveTextContent("Alle Änderungen gespeichert");
  });

  it("speichert erst auf Knopfdruck und meldet ungespeicherte Aenderungen", async () => {
    const onDirty = await renderPanel();
    const save = screen.getByRole("button", { name: "Speichern" });
    expect(save).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Testziele"), { target: { value: "Alle Portostufen" } });
    expect(screen.getByTestId("project-info-status")).toHaveTextContent("Ungespeicherte Änderungen");
    expect(onDirty).toHaveBeenLastCalledWith(true);
    fireEvent.click(save);
    await waitFor(() => expect(projectInfoApi.update).toHaveBeenCalledWith(4, { ...STORED, objectives: "Alle Portostufen" }));
    await waitFor(() => expect(onDirty).toHaveBeenLastCalledWith(false));
    expect(save).toBeDisabled();
  });

  it("Verwerfen stellt den gespeicherten Stand wieder her", async () => {
    await renderPanel();
    fireEvent.change(screen.getByLabelText("Testobjekt"), { target: { value: "Anderes" } });
    fireEvent.click(screen.getByRole("button", { name: "Verwerfen" }));
    expect(screen.getByLabelText("Testobjekt")).toHaveValue("Shop-Backend");
  });

  it("fuegt Anforderungen hinzu, prueft den Link und entfernt sie wieder", async () => {
    await renderPanel();
    fireEvent.click(screen.getByRole("button", { name: "Anforderung hinzufügen" }));
    const rows = screen.getAllByTestId("requirements-row");
    expect(rows).toHaveLength(2);
    fireEvent.change(within(rows[1]).getByLabelText("ID 2"), { target: { value: "SHOP-2" } });
    fireEvent.change(within(rows[1]).getByLabelText("Link 2"), { target: { value: "jira/SHOP-2" } });
    expect(screen.getByText("Der Link muss mit http:// oder https:// beginnen.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Speichern" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Anforderung entfernen 2" }));
    expect(screen.getAllByTestId("requirements-row")).toHaveLength(1);
    expect(screen.getByRole("button", { name: "Speichern" })).toBeDisabled();
  });

  it("erfasst Beteiligte und Projektrisiken mit Stufe", async () => {
    await renderPanel();
    fireEvent.click(screen.getByRole("button", { name: "Beteiligte Person hinzufügen" }));
    fireEvent.change(screen.getByLabelText("Rolle 1"), { target: { value: "Testmanager" } });
    fireEvent.click(screen.getByRole("button", { name: "Risiko hinzufügen" }));
    fireEvent.change(screen.getByLabelText("Risiko 1"), { target: { value: "Tarifaenderung" } });
    fireEvent.change(screen.getByLabelText("Stufe 1"), { target: { value: "high" } });
    fireEvent.click(screen.getByRole("button", { name: "Speichern" }));
    await waitFor(() => expect(projectInfoApi.update).toHaveBeenCalledWith(4, expect.objectContaining({
      stakeholders: [{ name: "", role: "Testmanager", contact: "" }],
      risks: [{ risk: "Tarifaenderung", level: "high", mitigation: "" }],
    })));
  });

  it("laedt Anhaenge hoch und weist zu grosse Dateien ab", async () => {
    vi.mocked(projectInfoApi.upload).mockResolvedValue({ ...ATTACHMENT, id: 8, filename: "Notizen.txt", size: 10 });
    await renderPanel();
    const big = new File(["x"], "riesig.bin");
    Object.defineProperty(big, "size", { value: 11 * 1024 * 1024 });
    const small = new File(["notizen"], "Notizen.txt", { type: "text/plain" });
    fireEvent.change(screen.getByTestId("attachment-input"), { target: { files: [big, small] } });
    await waitFor(() => expect(screen.getAllByTestId("attachment-row")).toHaveLength(2));
    expect(projectInfoApi.upload).toHaveBeenCalledTimes(1);
    expect(projectInfoApi.upload).toHaveBeenCalledWith(4, small);
  });

  it("loescht einen Anhang erst nach Bestaetigung", async () => {
    const confirmSpy = vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValueOnce(true);
    await renderPanel();
    const button = screen.getByRole("button", { name: "Anhang löschen Spezifikation.pdf" });
    fireEvent.click(button);
    expect(projectInfoApi.remove).not.toHaveBeenCalled();
    fireEvent.click(button);
    await waitFor(() => expect(projectInfoApi.remove).toHaveBeenCalledWith(4, 7));
    await waitFor(() => expect(screen.queryByTestId("attachment-row")).not.toBeInTheDocument());
    confirmSpy.mockRestore();
  });
});
