// KI-Review: Start aus dem Review, Stand je Anforderung, Ergebnisseite mit Bewertung und Befunden
import "../../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within, act } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useNavigate } from "react-router-dom";
import i18n from "../../../i18n";
import ReviewDetailPage from "../../../pages/ReviewDetailPage";
import ReviewRunPage from "../../../pages/ReviewRunPage";
import { aiApi, analysisApi, reviewsApi, type ReviewRun, type ReviewSession } from "../../../api/client";
import { useAuthStore } from "../../../store/authStore";
import { downloadBlob } from "../../../lib/classificationTreeExport";

vi.mock("../../../api/client", () => ({
  reviewsApi: { getSession: vi.fn(), startRuns: vi.fn(), getRun: vi.fn(), updateFinding: vi.fn(), reviewFindings: vi.fn(),
    decideListSuggestion: vi.fn(), report: vi.fn(),
    importText: vi.fn(), importFile: vi.fn(), updateItem: vi.fn(), removeItem: vi.fn() },
  analysisApi: { formats: vi.fn() },
  aiApi: { available: vi.fn() },
}));
vi.mock("../../../store/authStore", () => ({ useAuthStore: vi.fn() }));
vi.mock("../../../lib/classificationTreeExport", () => ({ downloadBlob: vi.fn() }));

const TEXT = "Als Kundin möchte ich schnell bezahlen.";
const SUMMARY = {
  id: 7, item_id: 11, item_title: "Bezahlen", item_type: "user_story" as const, provider_name: "Lokal", model: "llama",
  language: "de" as const, status: "done" as const, error_code: null, failed_step: null, step_count: 3, steps_done: 3,
  total_tokens: 120, created_by_name: "erika", created_at: "2026-12-10T09:00:00", started_at: "2026-12-10T09:00:01",
  finished_at: "2026-12-10T09:00:30", step_started_at: null, chain_version: "standard:abc", finding_count: 2,
  open_count: 2, accepted_count: 0, rejected_count: 0, rating_avg: 3.5,
};
const REVIEW: ReviewSession = {
  id: 4, title: "Shop", description: null, language: "de", created_by_name: "erika", created_at: null, updated_at: null,
  item_count: 1, running: false,
  items: [{ id: 11, position: 0, key: null, title: "Bezahlen", text: TEXT, item_type: "user_story", type_auto: true,
    source_name: "Text", source_kind: "text", source_ref: null, hits: [], last_run: SUMMARY }],
};
const RUN: ReviewRun = {
  ...SUMMARY, input_text: TEXT, steps: [], criteria: ["unambiguous", "verifiable", "testable"],
  ratings: { unambiguous: 2, testable: 5 }, summary: "Nicht messbar.",
  list_suggestions: [
    { index: 0, list: "badword", term: "ehestmöglich", hint: "Frist nennen", status: "open", in_list: false, decided_by_name: null },
    { index: 1, list: "check", term: "Datenschutz", hint: "", status: "open", in_list: true, decided_by_name: null },
  ], chain_changed: false,
  findings: [
    { id: 1, position: 0, criterion: "unambiguous", severity: "high", issue: "„schnell“ ist nicht messbar.",
      suggestion: "Zeit in Sekunden angeben.", source_quote: "schnell bezahlen", quote_start: 22, quote_end: 38,
      status: "open", reviewed_by_name: null, reviewed_at: null, reject_reason: null, reject_note: null },
    { id: 2, position: 1, criterion: "complete", severity: "critical", issue: "Fehlerfall fehlt.", suggestion: null,
      source_quote: "erfunden", quote_start: null, quote_end: null, status: "open", reviewed_by_name: null,
      reviewed_at: null, reject_reason: null, reject_note: null },
  ],
};

function asRole(role: string) {
  vi.mocked(useAuthStore).mockImplementation(((sel: (s: unknown) => unknown) => sel({ user: { role } })) as never);
}

const renderAt = (path: string) => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/reviews/:id" element={<ReviewDetailPage />} />
      <Route path="/reviews/:id/runs/:runId" element={<ReviewRunPage />} />
    </Routes>
  </MemoryRouter>);

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage("de");
  asRole("editor");
  vi.mocked(reviewsApi.getSession).mockResolvedValue(structuredClone(REVIEW));
  vi.mocked(reviewsApi.getRun).mockResolvedValue(structuredClone(RUN));
  vi.mocked(analysisApi.formats).mockResolvedValue({ pdf: true });
  vi.mocked(aiApi.available).mockResolvedValue([{ id: 3, name: "Cloud", kind: "openai", model: "gpt", cloud: true }] as never);
});

describe("KI-Review im Review", () => {
  it("zeigt den Stand je Anforderung mit Link zum Ergebnis", async () => {
    renderAt("/reviews/4");
    const line = await screen.findByTestId("review-item-run-11");
    expect(line).toHaveTextContent("fertig");
    expect(line).toHaveTextContent("Ø 3,5 von 5 · 2 Befunde, 2 offen");
    expect(within(line).getByRole("link", { name: "Ergebnis ansehen" })).toHaveAttribute("href", "/reviews/4/runs/7");
  });

  it("startet alle Anforderungen erst nach Datenschutz-Bestätigung", async () => {
    vi.mocked(reviewsApi.startRuns).mockResolvedValue([{ ...SUMMARY, status: "queued" }]);
    renderAt("/reviews/4");
    fireEvent.click(await screen.findByTestId("review-ai-all"));
    const go = await screen.findByTestId("review-run-go");
    await waitFor(() => expect(screen.getByTestId("review-run-privacy")).toBeInTheDocument());
    expect(go).toBeDisabled();
    fireEvent.click(screen.getByTestId("review-run-privacy-ack"));
    fireEvent.click(go);
    await waitFor(() => expect(reviewsApi.startRuns).toHaveBeenCalledWith(4, { item_ids: [], provider_id: 3, privacy_ack: true }));
    await waitFor(() => expect(screen.queryByTestId("review-run-start")).not.toBeInTheDocument());
  });

  it("startet eine einzelne Anforderung", async () => {
    vi.mocked(reviewsApi.startRuns).mockResolvedValue([SUMMARY]);
    renderAt("/reviews/4");
    fireEvent.click(await screen.findByTestId("review-item-ai-11"));
    expect(await screen.findByText("KI-Review: Bezahlen")).toBeInTheDocument();
  });
});

describe("Ergebnis eines KI-Reviews", () => {
  it("zeigt Bewertung, Befunde, Zitate und Listen-Vorschläge", async () => {
    renderAt("/reviews/4/runs/7");
    expect(await screen.findByTestId("rating-unambiguous")).toHaveTextContent("Eindeutig2/5");
    expect(screen.getByTestId("rating-verifiable")).toHaveTextContent("–");
    expect(screen.getByText("INVEST (User Story)")).toBeInTheDocument();
    expect(screen.getByTestId("review-run-summary")).toHaveTextContent("Nicht messbar.");
    expect(within(screen.getByTestId("finding-1")).getByTestId("finding-severity")).toHaveTextContent("hoch");
    expect(screen.getByTestId("finding-suggestion-1")).toHaveTextContent("Vorschlag: Zeit in Sekunden angeben.");
    expect(screen.getByTestId("finding-unquoted-2")).toHaveTextContent("nicht im Text gefunden");
    expect(screen.getByTestId("review-run-text").querySelector("mark")).toHaveTextContent("schnell bezahlen");
    expect(screen.getByTestId("review-list-suggestions")).toHaveTextContent("ehestmöglich");
    expect(screen.getByTestId("list-sugg-state-1")).toHaveTextContent("Steht schon in der Liste.");
    expect(screen.getByTestId("list-sugg-adopt-1")).toBeDisabled();
  });

  it("Befund laesst sich per Tastatur auswaehlen (Knopf statt klickbarer Listeneintrag)", async () => {
    renderAt("/reviews/4/runs/7");
    const item = await screen.findByTestId("finding-1");
    const btn = within(item).getByRole("button", { name: "„schnell“ ist nicht messbar." });
    btn.focus();
    fireEvent.click(btn);
    expect(item.className).toMatch(/ring-2/);
  });

  it("eine verspaetete Antwort des vorigen Laufs ueberschreibt den neuen nicht", async () => {
    let lateResolve!: (r: ReviewRun) => void;
    vi.mocked(reviewsApi.getRun).mockImplementation(((_id: number, runId: number) => runId === 7
      ? new Promise<ReviewRun>((r) => { lateResolve = r; })
      : Promise.resolve({ ...structuredClone(RUN), id: 8, summary: "Neuer Lauf." })) as never);
    function Jump() {
      const navigate = useNavigate();
      return <button onClick={() => navigate("/reviews/4/runs/8")}>springen</button>;
    }
    render(
      <MemoryRouter initialEntries={["/reviews/4/runs/7"]}>
        <Jump />
        <Routes><Route path="/reviews/:id/runs/:runId" element={<ReviewRunPage />} /></Routes>
      </MemoryRouter>);
    fireEvent.click(screen.getByRole("button", { name: "springen" }));
    expect(await screen.findByTestId("review-run-summary")).toHaveTextContent("Neuer Lauf.");
    await act(async () => { lateResolve({ ...structuredClone(RUN), summary: "Alter Lauf." }); });
    expect(screen.getByTestId("review-run-summary")).toHaveTextContent("Neuer Lauf.");
  });

  it("nimmt einzeln an und fragt bei unbelegten Befunden nach", async () => {
    vi.mocked(reviewsApi.updateFinding).mockResolvedValue(structuredClone(RUN));
    vi.mocked(reviewsApi.reviewFindings).mockResolvedValue(structuredClone(RUN));
    renderAt("/reviews/4/runs/7");
    fireEvent.click(await screen.findByTestId("sugg-accept-1"));
    await waitFor(() => expect(reviewsApi.updateFinding).toHaveBeenCalledWith(4, 1, { status: "accepted" }));
    fireEvent.click(screen.getByTestId("findings-all-accept"));
    fireEvent.click(await screen.findByTestId("findings-all-accept-quoted"));
    await waitFor(() => expect(reviewsApi.reviewFindings).toHaveBeenCalledWith(4, 7,
      { status: "accepted", only_open: true, only_quoted: true }));
  });

  it("zeigt den Abbruch eines Laufs", async () => {
    asRole("viewer");
    vi.mocked(reviewsApi.getRun).mockResolvedValue({ ...structuredClone(RUN), status: "failed", error_code: "timeout", failed_step: 1 });
    renderAt("/reviews/4/runs/7");
    expect(await screen.findByTestId("review-run-failed")).toHaveTextContent("Abbruch in Schritt 2");
    vi.mocked(reviewsApi.getRun).mockResolvedValue(structuredClone(RUN));
  });

  it("Leser sehen Befunde ohne Knöpfe", async () => {
    asRole("viewer");
    renderAt("/reviews/4/runs/7");
    expect(await screen.findByTestId("finding-1")).toBeInTheDocument();
    expect(screen.queryByTestId("sugg-accept-1")).not.toBeInTheDocument();
    expect(screen.queryByTestId("findings-all")).not.toBeInTheDocument();
  });
});

describe("Listen-Vorschläge und Bericht", () => {
  it("übernimmt einen Vorschlag angepasst und verwirft einen anderen", async () => {
    vi.mocked(reviewsApi.decideListSuggestion).mockResolvedValue(structuredClone(RUN));
    renderAt("/reviews/4/runs/7");
    fireEvent.click(await screen.findByTestId("list-sugg-edit-0"));
    fireEvent.change(screen.getByTestId("list-sugg-term"), { target: { value: " ehestmöglich* " } });
    fireEvent.click(screen.getByTestId("list-sugg-save"));
    await waitFor(() => expect(reviewsApi.decideListSuggestion).toHaveBeenCalledWith(4, 7, 0,
      { action: "adopt", term: "ehestmöglich*", hint: "Frist nennen" }));
    fireEvent.click(screen.getByTestId("list-sugg-dismiss-1"));
    await waitFor(() => expect(reviewsApi.decideListSuggestion).toHaveBeenCalledWith(4, 7, 1,
      { action: "dismiss", term: undefined, hint: undefined }));
  });

  it("zeigt den Stand übernommener Vorschläge", async () => {
    const run = structuredClone(RUN);
    run.list_suggestions[0] = { ...run.list_suggestions[0], status: "adopted", in_list: true, decided_by_name: "erika" };
    vi.mocked(reviewsApi.getRun).mockResolvedValue(run);
    renderAt("/reviews/4/runs/7");
    expect(await screen.findByTestId("list-sugg-state-0")).toHaveTextContent("In die Liste übernommen (erika)");
    expect(screen.queryByTestId("list-sugg-adopt-0")).not.toBeInTheDocument();
  });

  it("lädt den Bericht als Markdown und CSV, auch für Leser", async () => {
    asRole("viewer");
    const blob = new Blob(["# Bericht"]);
    vi.mocked(reviewsApi.report).mockResolvedValue(blob);
    renderAt("/reviews/4");
    fireEvent.click(await screen.findByTestId("review-report-md"));
    await waitFor(() => expect(downloadBlob).toHaveBeenCalledWith(blob, "review-Shop.md"));
    fireEvent.click(screen.getByTestId("review-report-csv"));
    await waitFor(() => expect(reviewsApi.report).toHaveBeenCalledWith(4, "csv"));
    expect(screen.queryByTestId("review-ai-all")).not.toBeInTheDocument();
  });
});
