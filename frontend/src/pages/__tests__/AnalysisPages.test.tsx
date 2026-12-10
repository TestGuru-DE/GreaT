// Anforderungs-Analyse: Liste, Rechte, Import, Baum (Zusammenfassen, Zerlegen, Aufloesen, Bearbeiten)
import "../../i18n";
import i18n from "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import AnalysisListPage from "../AnalysisListPage";
import AnalysisDetailPage from "../AnalysisDetailPage";
import { splitByMarks, markParagraphs } from "../../components/analysis/RequirementTree";
import { useAuthStore } from "../../store/authStore";
import { ApiError } from "../../api/ApiError";
import type { AiAnalysis, AiRequirement } from "../../api/client";

vi.mock("../../api/client", () => ({
  analysisApi: {
    list: vi.fn(), create: vi.fn(), get: vi.fn(), update: vi.fn(), remove: vi.fn(), formats: vi.fn(),
    importText: vi.fn(), importFile: vi.fn(), updateRequirement: vi.fn(), deleteRequirement: vi.fn(),
    merge: vi.fn(), split: vi.fn(), ungroup: vi.fn(), move: vi.fn(), runs: vi.fn(), startRun: vi.fn(),
    deleteRun: vi.fn(),
  },
  aiApi: { available: vi.fn() },
  splitsApi: { create: vi.fn() },
}));
import { aiApi, analysisApi, splitsApi } from "../../api/client";

const req = (id: number, title: string, parent: number | null, position: number, text = ""): AiRequirement => ({
  id, parent_id: parent, position, key: null, title, text, source_name: "storys.md", source_kind: "md", source_ref: title,
});

const ANALYSIS: AiAnalysis = {
  id: 5, title: "Porto", description: null, language: "de", created_by: 1, created_by_name: "erika",
  created_at: "2026-12-06T10:00:00Z", updated_at: "2026-12-06T10:00:00Z", requirement_count: 4,
  requirements: [
    req(1, "Versand", null, 0, "Allgemein"),
    req(2, "Inland", 1, 0, "bis 20 kg"),
    req(3, "Story A", null, 1, "Erster Absatz\n\nZweiter Absatz"),
    req(4, "Story B", null, 2, "B"),
  ],
};

function asRole(role: string, id = 1) {
  useAuthStore.setState({ user: { user_id: id, username: "u", role } } as never);
}

function renderDetail() {
  return render(
    <MemoryRouter initialEntries={["/analysis/5"]}>
      <Routes><Route path="/analysis/:id" element={<AnalysisDetailPage />} /></Routes>
    </MemoryRouter>,
  );
}

describe("Anforderungs-Analyse", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    await i18n.changeLanguage("de");
    asRole("editor");
    vi.mocked(analysisApi.get).mockResolvedValue(structuredClone(ANALYSIS));
    vi.mocked(analysisApi.formats).mockResolvedValue({ pdf: true });
    vi.mocked(analysisApi.runs).mockResolvedValue([]);
  });

  it("Liste: Editor legt an, Loeschen nur fuer eigene Analysen", async () => {
    vi.mocked(analysisApi.list).mockResolvedValue([
      { ...ANALYSIS, id: 5, created_by: 1 }, { ...ANALYSIS, id: 6, title: "Fremd", created_by: 2, requirement_count: 1 },
    ]);
    vi.mocked(analysisApi.create).mockResolvedValue({ ...ANALYSIS, id: 9 });
    render(<MemoryRouter><AnalysisListPage /></MemoryRouter>);
    const own = await screen.findByTestId("analysis-5");
    expect(own).toHaveTextContent("4 Anforderungen · erika");
    expect(within(own).getByLabelText("Analyse löschen")).toBeInTheDocument();
    expect(screen.getByTestId("analysis-6")).toHaveTextContent("1 Anforderung ·");
    expect(within(screen.getByTestId("analysis-6")).queryByLabelText("Analyse löschen")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("analysis-new"));
    fireEvent.change(within(screen.getByTestId("analysis-create-form")).getByLabelText("Titel"), { target: { value: "Neu" } });
    fireEvent.click(screen.getByText("Anlegen"));
    await waitFor(() => expect(analysisApi.create).toHaveBeenCalledWith({ title: "Neu", language: "de" }));
  });

  it("Liste: Leser sieht keine Schaltflaechen", async () => {
    asRole("viewer");
    vi.mocked(analysisApi.list).mockResolvedValue([]);
    render(<MemoryRouter><AnalysisListPage /></MemoryRouter>);
    expect(await screen.findByTestId("analysis-empty")).toHaveTextContent("Noch keine Analyse vorhanden.");
    expect(screen.queryByTestId("analysis-new")).not.toBeInTheDocument();
  });

  it("Detail: Leser sieht Baum ohne Import und Aktionen", async () => {
    asRole("viewer");
    renderDetail();
    expect(await screen.findByTestId("req-1")).toHaveTextContent("Versand(1 Unterpunkt)");
    expect(screen.queryByTestId("analysis-import")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Bearbeiten")).not.toBeInTheDocument();
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
    fireEvent.click(within(screen.getByTestId("req-1")).getAllByLabelText("Aufklappen")[0]);
    expect(screen.getByTestId("req-text-1")).toHaveTextContent("Allgemein");
    expect(screen.getByTestId("req-2")).toHaveTextContent("storys.md · Inland");
  });

  it("Import: Text mit Aufteilung und Datei; Fehler uebersetzt", async () => {
    vi.mocked(analysisApi.importText).mockResolvedValue({ added: 2, analysis: ANALYSIS });
    vi.mocked(analysisApi.importFile).mockRejectedValue(new ApiError(422, { code: "import_failed", detail: "file_too_large:10" }));
    renderDetail();
    fireEvent.change(await screen.findByTestId("import-text"), { target: { value: "A\n\nB" } });
    fireEvent.change(within(screen.getByTestId("analysis-import")).getByLabelText("Aufteilen"), { target: { value: "paragraphs" } });
    fireEvent.click(screen.getByTestId("import-text-run"));
    await waitFor(() => expect(analysisApi.importText).toHaveBeenCalledWith(5, { title: "", text: "A\n\nB", mode: "paragraphs" }));
    expect(await screen.findByText("2 Anforderungen übernommen.")).toBeInTheDocument();
    expect(screen.getByTestId("import-text")).toHaveValue("");

    fireEvent.click(screen.getByTestId("import-tab-file"));
    const file = new File(["x"], "gross.pdf", { type: "application/pdf" });
    fireEvent.change(screen.getByTestId("import-file"), { target: { files: [file] } });
    fireEvent.click(screen.getByTestId("import-file-run"));
    await waitFor(() => expect(analysisApi.importFile).toHaveBeenCalledWith(5, file, "auto"));
    expect(await screen.findByTestId("import-error")).toHaveTextContent("Die Datei ist zu groß (höchstens 10 MB).");
    expect(screen.queryByTestId("import-done")).not.toBeInTheDocument();  // alte Erfolgsmeldung verschwindet
  });

  it("Import: Hinweis, wenn PDF nicht verfuegbar ist", async () => {
    vi.mocked(analysisApi.formats).mockResolvedValue({ pdf: false });
    renderDetail();
    fireEvent.click(await screen.findByTestId("import-tab-file"));
    expect(await screen.findByTestId("import-no-pdf")).toHaveTextContent("pypdf");
  });

  it("Baum: Auswahl zusammenfassen", async () => {
    vi.mocked(analysisApi.merge).mockResolvedValue({ id: 10, analysis: ANALYSIS });
    renderDetail();
    fireEvent.click(await screen.findByLabelText("„Story A“ auswählen"));
    expect(screen.queryByTestId("merge-bar")).not.toBeInTheDocument();
    fireEvent.click(screen.getByLabelText("„Story B“ auswählen"));
    expect(screen.getByTestId("merge-bar")).toHaveTextContent("2 ausgewählt");
    fireEvent.change(screen.getByTestId("merge-title"), { target: { value: "Epic AB" } });
    fireEvent.click(screen.getByTestId("merge-run"));
    await waitFor(() => expect(analysisApi.merge).toHaveBeenCalledWith(5, [3, 4], "Epic AB"));
    await waitFor(() => expect(screen.queryByTestId("merge-bar")).not.toBeInTheDocument());
  });

  it("Baum: Auswahl gemeinsam mit der KI analysieren", async () => {
    vi.mocked(aiApi.available).mockResolvedValue([{ id: 4, name: "Lokal", kind: "openai_compatible", model: "llama", cloud: false }]);
    vi.mocked(analysisApi.startRun).mockResolvedValue({ id: 9 } as never);
    renderDetail();
    fireEvent.click(await screen.findByLabelText("„Story A“ auswählen"));
    fireEvent.click(screen.getByLabelText("„Story B“ auswählen"));
    fireEvent.click(screen.getByTestId("analyze-selection"));
    expect(await screen.findByTestId("run-start")).toHaveTextContent("KI-Analyse: Story A + Story B");
    expect(screen.getByTestId("run-start")).toHaveTextContent("zusammen in einen Lauf");
    await waitFor(() => expect(screen.getByTestId("run-start-go")).not.toBeDisabled());
    fireEvent.click(screen.getByTestId("run-start-go"));
    await waitFor(() => expect(analysisApi.startRun).toHaveBeenCalledWith(5, { requirement_ids: [3, 4], provider_id: 4, privacy_ack: false }));
  });

  it("Baum: Fehler beim Zusammenfassen wird uebersetzt angezeigt", async () => {
    vi.mocked(analysisApi.merge).mockRejectedValue(new ApiError(422, { code: "merge_not_siblings", detail: "" }));
    renderDetail();
    fireEvent.click(await screen.findByLabelText("„Story A“ auswählen"));
    fireEvent.click(screen.getByLabelText("„Versand“ auswählen"));
    fireEvent.change(screen.getByTestId("merge-title"), { target: { value: "X" } });
    fireEvent.click(screen.getByTestId("merge-run"));
    expect(await screen.findByTestId("tree-error")).toHaveTextContent("derselben Ebene");
  });

  it("Baum: Zerlegen nach Absaetzen", async () => {
    vi.mocked(analysisApi.split).mockResolvedValue(ANALYSIS);
    renderDetail();
    const row = await screen.findByTestId("req-3");
    expect(within(screen.getByTestId("req-1")).queryAllByLabelText("Zerlegen")).toHaveLength(0); // hat Unterpunkte
    fireEvent.click(within(row).getByLabelText("Zerlegen"));
    expect(screen.getByTestId("req-split-save")).toBeDisabled();
    fireEvent.click(screen.getByTestId("req-split-paragraphs"));
    expect(screen.getByTestId("req-split-text")).toHaveValue("Erster Absatz\n---\nZweiter Absatz");
    expect(screen.getByTestId("req-split-count")).toHaveTextContent("2 Teile");
    fireEvent.click(screen.getByTestId("req-split-save"));
    await waitFor(() => expect(analysisApi.split).toHaveBeenCalledWith(5, 3, [
      { title: "", text: "Erster Absatz" }, { title: "", text: "Zweiter Absatz" },
    ]));
  });

  it("Baum: Bearbeiten, Aufloesen, Verschieben, Loeschen", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    for (const fn of [analysisApi.updateRequirement, analysisApi.ungroup, analysisApi.move, analysisApi.deleteRequirement]) {
      vi.mocked(fn).mockResolvedValue(ANALYSIS);
    }
    renderDetail();
    const row = await screen.findByTestId("req-4");
    fireEvent.click(within(row).getAllByLabelText("Bearbeiten")[0]);
    const edit = screen.getByTestId("req-edit");
    fireEvent.change(within(edit).getByLabelText("Kennung"), { target: { value: " US-4 " } });
    fireEvent.click(screen.getByTestId("req-edit-save"));
    await waitFor(() => expect(analysisApi.updateRequirement).toHaveBeenCalledWith(5, 4, { title: "Story B", key: "US-4", text: "B" }));
    fireEvent.click(within(screen.getByTestId("req-1")).getAllByLabelText("Gruppe auflösen")[0]);
    await waitFor(() => expect(analysisApi.ungroup).toHaveBeenCalledWith(5, 1));
    expect(within(screen.getByTestId("req-4")).getByLabelText("Nach unten")).toBeDisabled();
    fireEvent.click(within(screen.getByTestId("req-4")).getByLabelText("Nach oben"));
    await waitFor(() => expect(analysisApi.move).toHaveBeenCalledWith(5, 4, "up"));
    fireEvent.click(within(screen.getByTestId("req-1")).getAllByLabelText("Löschen")[0]);
    expect(window.confirm).toHaveBeenCalledWith("Anforderung „Versand“ mit 1 Unterpunkt löschen?");
    await waitFor(() => expect(analysisApi.deleteRequirement).toHaveBeenCalledWith(5, 1));
  });

  it("Baum: Story mit KI zerlegen legt eine Zerlegung an und oeffnet sie", async () => {
    vi.mocked(splitsApi.create).mockResolvedValue({ id: 42 } as never);
    render(
      <MemoryRouter initialEntries={["/analysis/5"]}>
        <Routes>
          <Route path="/analysis/:id" element={<AnalysisDetailPage />} />
          <Route path="/reviews/splits/:id" element={<p data-testid="split-page">Zerlegung</p>} />
        </Routes>
      </MemoryRouter>,
    );
    fireEvent.click(await screen.findByTestId("req-split-story-3"));
    await waitFor(() => expect(splitsApi.create).toHaveBeenCalledWith({ requirement_id: 3 }));
    expect(await screen.findByTestId("split-page")).toBeInTheDocument();
  });

  it("Trennlinien-Hilfen", () => {
    expect(splitByMarks("a\n---\nb\n  ---  \nc")).toEqual(["a", "b", "c"]);
    expect(splitByMarks("a---b")).toEqual(["a---b"]);
    expect(splitByMarks("a\n---\n")).toEqual(["a"]);
    expect(markParagraphs("a\n\n\nb\n \nc")).toBe("a\n---\nb\n---\nc");
  });
});
