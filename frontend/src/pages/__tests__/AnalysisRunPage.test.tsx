// KI-Analyse einer Anforderung: Start mit Datenschutz-Bestaetigung, Laufliste, Zwei-Spalten-Ansicht mit Belegstellen
import "../../i18n";
import i18n from "../../i18n";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { act, render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import AnalysisDetailPage from "../AnalysisDetailPage";
import AnalysisRunPage, { segments } from "../AnalysisRunPage";
import { useAuthStore } from "../../store/authStore";
import { ApiError } from "../../api/ApiError";
import type { AiAnalysis, AiRun, AiRunSummary, AiSuggestion } from "../../api/client";

vi.mock("../../api/client", () => ({
  analysisApi: {
    get: vi.fn(), formats: vi.fn(), runs: vi.fn(), startRun: vi.fn(), getRun: vi.fn(), deleteRun: vi.fn(),
    updateSuggestion: vi.fn(),
  },
  aiApi: { available: vi.fn() },
}));
import { aiApi, analysisApi } from "../../api/client";

const TEXT = "Pakete bis 20 kg kosten 6,99 EUR.";

const ANALYSIS: AiAnalysis = {
  id: 5, title: "Porto", description: null, language: "de", created_by: 1, created_by_name: "erika",
  created_at: "2026-12-06T10:00:00Z", updated_at: "2026-12-06T10:00:00Z", requirement_count: 2,
  requirements: [
    { id: 1, parent_id: null, position: 0, key: null, title: "Story 1", text: TEXT, source_name: null, source_kind: "text", source_ref: null },
    { id: 2, parent_id: null, position: 1, key: null, title: "Leer", text: "", source_name: null, source_kind: "text", source_ref: null },
  ],
};

const SUMMARY: AiRunSummary = {
  id: 7, requirement_id: 1, requirement_title: "Story 1", provider_name: "Lokal", model: "llama", language: "de",
  status: "done", error_code: null, failed_step: null, step_count: 3, steps_done: 3, total_tokens: 45,
  created_by_name: "erika", created_at: "2026-12-06T10:00:00Z", finished_at: "2026-12-06T10:01:00Z", suggestion_count: 3,
};

const sugg = (over: Partial<AiSuggestion>): AiSuggestion => ({
  id: 0, parent_id: null, kind: "value", position: 0, name: "", value_kind: "valid", source_quote: null,
  quote_start: null, quote_end: null, status: "open", edited: false, ...over,
});

const RUN: AiRun = {
  ...SUMMARY, input_text: TEXT, questions: ["Gilt das auch für Express?"],
  steps: [{ index: 0, role: "analyst", name: "", provider_name: "Lokal", model: "llama", output: "ENTWURF", input_tokens: 10, output_tokens: 5 }],
  suggestions: [
    sugg({ id: 10, kind: "category", name: "Gewicht", value_kind: null, source_quote: "Pakete bis 20 kg", quote_start: 0, quote_end: 16 }),
    sugg({ id: 11, parent_id: 10, name: "20 kg", value_kind: "boundary", source_quote: "bis 20 kg", quote_start: 7, quote_end: 16 }),
    sugg({ id: 12, parent_id: 10, name: "Express", source_quote: "Expresszuschlag" }),
  ],
};

function asRole(role: string) {
  useAuthStore.setState({ user: { user_id: 1, username: "u", role } } as never);
}

function renderRun() {
  return render(
    <MemoryRouter initialEntries={["/analysis/5/runs/7"]}>
      <Routes><Route path="/analysis/:id/runs/:runId" element={<AnalysisRunPage />} /></Routes>
    </MemoryRouter>,
  );
}

function renderDetail() {
  return render(
    <MemoryRouter initialEntries={["/analysis/5"]}>
      <Routes>
        <Route path="/analysis/:id" element={<AnalysisDetailPage />} />
        <Route path="/analysis/:id/runs/:runId" element={<p data-testid="run-page">Lauf</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("segments", () => {
  it("zerlegt an allen Grenzen und kennt die belegenden Vorschlaege", () => {
    const s = segments("abcdefgh", [{ id: 1, start: 0, end: 4 }, { id: 2, start: 2, end: 6 }, { id: 3, start: 5, end: 99 }]);
    expect(s.map((x) => [x.start, x.end, x.ids])).toEqual([[0, 2, [1]], [2, 4, [1, 2]], [4, 6, [2]], [6, 8, []]]);
    expect(segments("", [])).toEqual([]);
  });
});

describe("KI-Analyse einer Anforderung", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    await i18n.changeLanguage("de");
    asRole("editor");
    vi.mocked(analysisApi.get).mockResolvedValue(structuredClone(ANALYSIS));
    vi.mocked(analysisApi.formats).mockResolvedValue({ pdf: true });
    vi.mocked(analysisApi.runs).mockResolvedValue([]);
    vi.mocked(analysisApi.getRun).mockResolvedValue(structuredClone(RUN));
  });
  afterEach(() => vi.useRealTimers());

  it("Start: Cloud-Anbieter erst nach Bestaetigung, dann Wechsel zum Lauf", async () => {
    vi.mocked(aiApi.available).mockResolvedValue([
      { id: 3, name: "GPT", kind: "openai", model: "gpt-4o", cloud: true },
      { id: 4, name: "Lokal", kind: "openai_compatible", model: "llama", cloud: false },
    ]);
    vi.mocked(analysisApi.startRun).mockResolvedValue({ ...SUMMARY, status: "running", steps_done: 0 });
    renderDetail();
    expect(await screen.findByTestId("run-list-empty")).toBeInTheDocument();
    expect(screen.queryByTestId("req-analyze-2")).not.toBeInTheDocument();   // ohne Text nichts zu analysieren
    fireEvent.click(screen.getByTestId("req-analyze-1"));
    const panel = await screen.findByTestId("run-start");
    await within(panel).findByTestId("run-privacy");
    const go = within(panel).getByTestId("run-start-go");
    expect(go).toBeDisabled();
    fireEvent.click(within(panel).getByTestId("run-privacy-ack"));
    expect(go).toBeEnabled();
    fireEvent.click(go);
    await waitFor(() => expect(analysisApi.startRun).toHaveBeenCalledWith(5, { requirement_id: 1, provider_id: 3, privacy_ack: true }));
    expect(await screen.findByTestId("run-page")).toBeInTheDocument();
  });

  it("Start: lokaler Anbieter ohne Hinweis; Fehler wird angezeigt", async () => {
    vi.mocked(aiApi.available).mockResolvedValue([{ id: 4, name: "Lokal", kind: "openai_compatible", model: "llama", cloud: false }]);
    vi.mocked(analysisApi.startRun).mockRejectedValue(new ApiError(409, { code: "run_already_running" }));
    renderDetail();
    fireEvent.click(await screen.findByTestId("req-analyze-1"));
    const go = await screen.findByTestId("run-start-go");
    await waitFor(() => expect(go).toBeEnabled());
    expect(screen.queryByTestId("run-privacy")).not.toBeInTheDocument();
    fireEvent.click(go);
    expect(await screen.findByText(/läuft bereits eine KI-Analyse/)).toBeInTheDocument();
  });

  it("Start: Hinweis, wenn kein Anbieter freigegeben ist", async () => {
    vi.mocked(aiApi.available).mockResolvedValue([]);
    renderDetail();
    fireEvent.click(await screen.findByTestId("req-analyze-1"));
    expect(await screen.findByTestId("run-no-provider")).toBeInTheDocument();
    expect(screen.getByTestId("run-start-go")).toBeDisabled();
  });

  it("Laufliste zeigt Status, Fehler und Vorschlaege; Leser ohne Start und Loeschen", async () => {
    asRole("viewer");
    vi.mocked(analysisApi.runs).mockResolvedValue([
      SUMMARY, { ...SUMMARY, id: 8, status: "failed", error_code: "rate_limited", suggestion_count: 0 },
    ]);
    renderDetail();
    const done = await screen.findByTestId("run-7");
    expect(done).toHaveTextContent("Fertig");
    expect(done).toHaveTextContent("3 Vorschläge");
    expect(screen.getByTestId("run-8")).toHaveTextContent("zu viele Anfragen");
    expect(screen.queryByTestId("req-analyze-1")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Lauf löschen")).not.toBeInTheDocument();
  });

  it("Zwei-Spalten-Ansicht: Belegstellen, fehlender Beleg, Fragen, Dialog", async () => {
    renderRun();
    const text = await screen.findByTestId("run-text");
    expect(text).toHaveTextContent(TEXT);
    const marks = text.querySelectorAll("mark");
    expect([...marks].map((m) => m.textContent)).toEqual(["Pakete ", "bis 20 kg"]);
    expect(marks[1].getAttribute("data-ids")).toBe("10 11");
    expect(screen.getByTestId("sugg-missing-12")).toHaveTextContent("Textstelle nicht wörtlich gefunden: „Expresszuschlag“");
    expect(screen.getByTestId("run-questions")).toHaveTextContent("Gilt das auch für Express?");
    expect(screen.getByTestId("run-counts")).toHaveTextContent("3 offen · 0 angenommen · 0 abgelehnt");
    expect(screen.getByTestId("sugg-11")).toHaveTextContent("innerhalb");
    expect(screen.getByTestId("sugg-group-10-boundary")).toHaveTextContent("Grenzwerte");
    expect(screen.getByTestId("tree-boundary-preview")).toHaveTextContent("20 kg");
    expect(screen.getByTestId("run-dialog")).toHaveTextContent("ENTWURF");
    fireEvent.mouseEnter(screen.getByTestId("sugg-11"));
    expect(marks[1].className).toContain("bg-theme-warning-soft");
  });

  it("Pruefen: annehmen, ablehnen, bearbeiten", async () => {
    const after = structuredClone(RUN);
    after.suggestions[1].status = "accepted";
    after.suggestions[0].status = "accepted";
    vi.mocked(analysisApi.updateSuggestion).mockResolvedValue(after);
    renderRun();
    fireEvent.click(await screen.findByTestId("sugg-accept-11"));
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 11, { status: "accepted" }));
    expect(await screen.findByTestId("run-counts")).toHaveTextContent("1 offen · 2 angenommen · 0 abgelehnt");
    expect(screen.getByTestId("sugg-reopen-11")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("sugg-reject-12"));
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 12, { status: "rejected" }));

    fireEvent.click(screen.getByTestId("sugg-edit-12"));
    fireEvent.change(screen.getByTestId("sugg-edit-name"), { target: { value: "Expressversand" } });
    fireEvent.change(screen.getByTestId("sugg-edit-kind"), { target: { value: "ec-invalid" } });
    fireEvent.click(screen.getByTestId("sugg-edit-save"));
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 12, { name: "Expressversand", value_kind: "invalid" }));
  });

  it("Leser sieht Vorschlaege ohne Pruef-Schaltflaechen", async () => {
    asRole("viewer");
    renderRun();
    expect(await screen.findByTestId("sugg-11")).toBeInTheDocument();
    expect(screen.queryByTestId("sugg-accept-11")).not.toBeInTheDocument();
    expect(screen.queryByTestId("sugg-edit-10")).not.toBeInTheDocument();
  });

  it("Laufender Lauf zeigt Fortschritt und laedt neu, bis er fertig ist", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    vi.mocked(analysisApi.getRun)
      .mockResolvedValueOnce({ ...structuredClone(RUN), status: "running", steps_done: 1, suggestions: [], questions: [] })
      .mockResolvedValue(structuredClone(RUN));
    renderRun();
    expect(await screen.findByTestId("run-progress")).toHaveTextContent("Die KI arbeitet: Schritt 2 von 3");
    await act(async () => { await vi.advanceTimersByTimeAsync(2100); });
    await waitFor(() => expect(screen.queryByTestId("run-progress")).not.toBeInTheDocument());
    expect(screen.getByTestId("sugg-11")).toBeInTheDocument();
  });

  it("Fehlgeschlagener Lauf nennt Schritt und Grund", async () => {
    vi.mocked(analysisApi.getRun).mockResolvedValue({
      ...structuredClone(RUN), status: "failed", error_code: "bad_json", failed_step: 2, suggestions: [], questions: [],
    });
    renderRun();
    expect(await screen.findByTestId("run-failed")).toHaveTextContent("Abgebrochen in Schritt 3: Der letzte Schritt hat kein gültiges JSON");
  });
});
