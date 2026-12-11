// Story-Splitting: Reiter mit Liste und Anlegen, Seite der Zerlegung mit Bewertung und Baum, Pruefen und Bearbeiten
import "../../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import i18n from "../../../i18n";
import ReviewsPage from "../../../pages/ReviewsPage";
import ReviewDetailPage from "../../../pages/ReviewDetailPage";
import SplitDetailPage from "../../../pages/SplitDetailPage";
import {
  aiApi, analysisApi, reviewsApi, splitsApi, type ReviewSession, type StorySplit, type StorySplitRun,
} from "../../../api/client";
import { useAuthStore } from "../../../store/authStore";
import { downloadBlob } from "../../../lib/classificationTreeExport";
import { useTourStore } from "../../../store/tourStore";

vi.mock("../../../api/client", async () => {
  const real = await vi.importActual<typeof import("../../../api/client")>("../../../api/client");
  return {
    SPLIT_PATTERNS: real.SPLIT_PATTERNS,
    splitsApi: { list: vi.fn(), create: vi.fn(), get: vi.fn(), update: vi.fn(), remove: vi.fn(), startRun: vi.fn(),
      getRun: vi.fn(), removeRun: vi.fn(), addNode: vi.fn(), reviewNodes: vi.fn(), updateNode: vi.fn(),
      moveNode: vi.fn(), removeNode: vi.fn(), adopt: vi.fn(), exportRun: vi.fn() },
    reviewsApi: { listSessions: vi.fn(), getSession: vi.fn(), importText: vi.fn(), importFile: vi.fn() },
    analysisApi: { formats: vi.fn(), list: vi.fn() },
    aiApi: { available: vi.fn() },
  };
});
vi.mock("../../../store/authStore", () => ({ useAuthStore: vi.fn() }));
vi.mock("../../../lib/classificationTreeExport", () => ({ downloadBlob: vi.fn() }));

const STORY = "Als Kundin möchte ich Bestellungen verwalten.";
const RUN_SUMMARY = {
  id: 9, split_id: 3, provider_name: "Lokal", model: "llama", language: "de" as const, status: "done" as const,
  error_code: null, failed_step: null, step_count: 3, steps_done: 3, total_tokens: 300, created_by_name: "erika",
  created_at: "2026-12-10T09:00:00", started_at: null, finished_at: null, step_started_at: null,
  chain_version: "standard:x", split_needed: true, part_count: 3, open_count: 3, accepted_count: 0, rejected_count: 0,
};
const SPLIT: StorySplit = {
  id: 3, title: "Bestellungen", text: STORY, language: "de", patterns: ["operations"], source_kind: "review_item",
  source_review_id: 4, source_item_id: 11, source_analysis_id: null, source_requirement_id: null, source_label: "Shop",
  created_by_name: "erika", created_at: null, updated_at: null, running: false, last_run: RUN_SUMMARY, runs: [RUN_SUMMARY],
};
const node = (id: number, ref: string, title: string, parent: number | null, position: number, extra = {}) => ({
  id, parent_id: parent, position, ref, title, text: `${title} – Text`, pattern: "operations" as const, rationale: null,
  ratings: {}, depends_on: [] as number[], origin: "ai" as const, status: "open" as const, reviewed_by_name: null,
  reviewed_at: null, reject_reason: null, reject_note: null, ...extra,
});
const RUN: StorySplitRun = {
  ...RUN_SUMMARY, input_text: STORY, patterns: ["operations"], steps: [], ratings: { small: 1, testable: 4 },
  assessment: "Zu groß für eine Iteration.", summary: "Nach Operationen zerlegt.", chain_changed: false,
  nodes: [
    node(1, "S1", "Anlegen", null, 0, { rationale: "CRUD trennt sauber.", ratings: { small: 4, testable: 2 } }),
    node(2, "S2", "Ändern", null, 1, { depends_on: [1] }),
    node(3, "S2a", "Menge ändern", 2, 0, { pattern: "data" }),
  ],
};

function asRole(role: string) {
  vi.mocked(useAuthStore).mockImplementation(((sel: (s: unknown) => unknown) => sel({ user: { role } })) as never);
}

const renderAt = (path: string) => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/reviews" element={<ReviewsPage />} />
      <Route path="/reviews/:id" element={<ReviewDetailPage />} />
      <Route path="/reviews/splits/:id" element={<SplitDetailPage />} />
    </Routes>
  </MemoryRouter>);

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage("de");
  asRole("editor");
  vi.mocked(splitsApi.list).mockResolvedValue([structuredClone(SPLIT)]);
  vi.mocked(splitsApi.get).mockResolvedValue(structuredClone(SPLIT));
  vi.mocked(splitsApi.getRun).mockResolvedValue(structuredClone(RUN));
  for (const fn of [splitsApi.updateNode, splitsApi.reviewNodes, splitsApi.addNode, splitsApi.moveNode, splitsApi.removeNode]) {
    vi.mocked(fn).mockResolvedValue(structuredClone(RUN));
  }
  vi.mocked(analysisApi.formats).mockResolvedValue({ pdf: true });
  vi.mocked(reviewsApi.listSessions).mockResolvedValue([{ id: 4, title: "Shop" }] as never);
  vi.mocked(analysisApi.list).mockResolvedValue([{ id: 8, title: "Porto" }] as never);
  vi.mocked(aiApi.available).mockResolvedValue([{ id: 5, name: "Cloud", kind: "openai", model: "gpt", cloud: true }] as never);
});

describe("Story-Splitting: Reiter und Anlegen", () => {
  it("zeigt die Zerlegungen und legt eine neue mit Mustern an", async () => {
    vi.mocked(splitsApi.create).mockResolvedValue(structuredClone(SPLIT));
    renderAt("/reviews?tab=split");
    const item = await screen.findByTestId("split-3");
    expect(item).toHaveTextContent("Bestellungen");
    expect(item).toHaveTextContent("Aus Review „Shop“");
    expect(item).toHaveTextContent("3 Teil-Stories");
    fireEvent.click(screen.getByTestId("split-new"));
    fireEvent.change(screen.getByTestId("split-form-text"), { target: { value: STORY } });
    fireEvent.click(screen.getByTestId("split-pattern-workflow"));
    fireEvent.click(screen.getByTestId("split-pattern-spike"));
    fireEvent.click(screen.getByTestId("split-create"));
    await waitFor(() => expect(splitsApi.create).toHaveBeenCalledWith({ title: "", text: STORY, language: "de",
      patterns: ["workflow", "spike"] }));
    expect(await screen.findByTestId("split-story")).toHaveTextContent(STORY);
  });

  it("Leser sieht die Liste ohne Anlegen und Loeschen", async () => {
    asRole("viewer");
    renderAt("/reviews?tab=split");
    await screen.findByTestId("split-3");
    expect(screen.queryByTestId("split-new")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Zerlegung „Bestellungen“ löschen")).not.toBeInTheDocument();
  });

  it("zerlegt eine User Story direkt aus dem Review", async () => {
    const review: ReviewSession = {
      id: 4, title: "Shop", description: null, language: "de", created_by_name: null, created_at: null, updated_at: null,
      item_count: 1, running: false,
      items: [{ id: 11, position: 0, key: null, title: "Bestellungen", text: STORY, item_type: "user_story", type_auto: true,
        source_name: "Text", source_kind: "text", source_ref: null, hits: [], last_run: null }],
    };
    vi.mocked(reviewsApi.getSession).mockResolvedValue(review);
    vi.mocked(splitsApi.create).mockResolvedValue(structuredClone(SPLIT));
    renderAt("/reviews/4");
    fireEvent.click(await screen.findByTestId("review-item-split-11"));
    await waitFor(() => expect(splitsApi.create).toHaveBeenCalledWith({ review_item_id: 11 }));
    expect(await screen.findByTestId("split-story")).toBeInTheDocument();
  });
});

describe("Story-Splitting: Ergebnis", () => {
  it("zeigt Empfehlung, INVEST vorher und den Baum mit Mustern und Abhängigkeiten", async () => {
    renderAt("/reviews/splits/3");
    expect(await screen.findByTestId("split-recommendation")).toHaveTextContent("Die KI empfiehlt, die Story zu zerlegen.");
    expect(screen.getByTestId("split-meta")).toHaveTextContent("Aus Review „Shop“");
    expect(screen.getByTestId("split-source-link")).toHaveAttribute("href", "/reviews/4");
    expect(screen.getByTestId("split-story-patterns")).toHaveTextContent("Vorgegebene Muster: Operationen");
    expect(screen.getByTestId("split-rating-small")).toHaveTextContent("1/5");
    expect(screen.getByTestId("split-summary")).toHaveTextContent("Nach Operationen zerlegt.");
    const a = screen.getByTestId("split-node-1");
    expect(a).toHaveTextContent("Anlegen");
    expect(a).toHaveTextContent("Operationen");
    expect(within(a).getByTestId("split-invest")).toHaveTextContent("K 4");
    expect(screen.getByTestId("split-node-rationale-1")).toHaveTextContent("CRUD trennt sauber.");
    expect(screen.getByTestId("split-node-deps-2")).toHaveTextContent("Hängt ab von: S1");
    expect(screen.getByLabelText("Kleine Stories von „Ändern“")).toHaveTextContent("Menge ändern");
    expect(screen.getByTestId("split-node-3")).toHaveTextContent("Datenvarianten");
    expect(splitsApi.getRun).toHaveBeenCalledWith(3, 9);
  });

  it("prüft, bearbeitet, verschiebt, ergänzt und löscht Teil-Stories", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    const complete = vi.spyOn(useTourStore.getState(), "complete").mockImplementation(() => undefined as never);
    renderAt("/reviews/splits/3");
    await screen.findByTestId("split-node-1");
    fireEvent.click(screen.getByTestId("sugg-accept-1"));
    await waitFor(() => expect(splitsApi.updateNode).toHaveBeenCalledWith(3, 1, { status: "accepted" }));
    await waitFor(() => expect(complete).toHaveBeenCalledWith("story_split"));
    fireEvent.click(screen.getByTestId("sugg-edit-2"));
    fireEvent.change(screen.getByTestId("split-node-edit-2-title"), { target: { value: " Bestellung ändern " } });
    fireEvent.change(screen.getByTestId("split-node-edit-2-pattern"), { target: { value: "rules" } });
    fireEvent.click(screen.getByTestId("split-node-edit-2-save"));
    await waitFor(() => expect(splitsApi.updateNode).toHaveBeenCalledWith(3, 2,
      { title: "Bestellung ändern", text: "Ändern – Text", pattern: "rules" }));
    expect(screen.getByTestId("split-node-up-1")).toBeDisabled();
    fireEvent.click(screen.getByTestId("split-node-down-1"));
    await waitFor(() => expect(splitsApi.moveNode).toHaveBeenCalledWith(3, 1, { parent_id: null, position: 1 }));
    expect(screen.getByTestId("split-node-indent-2")).toBeDisabled();            // hat kleine Stories
    fireEvent.click(screen.getByTestId("split-node-outdent-3"));
    await waitFor(() => expect(splitsApi.moveNode).toHaveBeenCalledWith(3, 3, { parent_id: null, position: 2 }));
    fireEvent.click(screen.getByTestId("split-node-add-1"));
    fireEvent.change(screen.getByTestId("split-node-new-title"), { target: { value: "Adresse prüfen" } });
    fireEvent.click(screen.getByTestId("split-node-new-save"));
    await waitFor(() => expect(splitsApi.addNode).toHaveBeenCalledWith(3, 9,
      { title: "Adresse prüfen", text: "", pattern: "other", parent_id: 1 }));
    fireEvent.click(screen.getByTestId("split-node-delete-2"));
    await waitFor(() => expect(splitsApi.removeNode).toHaveBeenCalledWith(3, 2));
    fireEvent.click(within(screen.getByTestId("split-nodes-all")).getByText("Alle annehmen"));
    await waitFor(() => expect(splitsApi.reviewNodes).toHaveBeenCalledWith(3, 9, { status: "accepted", only_open: true }));
  });

  it("startet eine neue Zerlegung mit Cloud-Hinweis", async () => {
    vi.mocked(splitsApi.startRun).mockResolvedValue({ ...RUN_SUMMARY, id: 10, status: "queued" });
    renderAt("/reviews/splits/3");
    fireEvent.click(await screen.findByTestId("split-start"));
    expect(await screen.findByText("„Bestellungen“ zerlegen")).toBeInTheDocument();
    await screen.findByTestId("review-run-privacy");
    expect(screen.getByTestId("review-run-go")).toBeDisabled();
    fireEvent.click(screen.getByTestId("review-run-privacy-ack"));
    fireEvent.click(screen.getByTestId("review-run-go"));
    await waitFor(() => expect(splitsApi.startRun).toHaveBeenCalledWith(3, { provider_id: 5, privacy_ack: true }));
    await waitFor(() => expect(splitsApi.getRun).toHaveBeenCalledWith(3, 10));
  });

  it("bearbeitet die Ausgangs-Story und die vorgegebenen Muster", async () => {
    vi.mocked(splitsApi.update).mockResolvedValue({ ...structuredClone(SPLIT), patterns: [] });
    renderAt("/reviews/splits/3");
    fireEvent.click(await screen.findByTestId("split-story-edit"));
    fireEvent.click(screen.getByTestId("split-pattern-operations"));
    fireEvent.click(screen.getByTestId("split-story-save"));
    await waitFor(() => expect(splitsApi.update).toHaveBeenCalledWith(3,
      { title: "Bestellungen", text: STORY, language: "de", patterns: [] }));
    expect(await screen.findByTestId("split-story-patterns")).toHaveTextContent("Die KI wählt die Muster.");
  });

  it("Leser sieht das Ergebnis ohne Aktionen; Empfehlung „nicht zerlegen“", async () => {
    asRole("viewer");
    vi.mocked(splitsApi.getRun).mockResolvedValue({ ...structuredClone(RUN), split_needed: false, nodes: [] });
    renderAt("/reviews/splits/3");
    expect(await screen.findByTestId("split-recommendation")).toHaveTextContent("klein und klar genug");
    expect(screen.getByTestId("split-tree-empty")).toBeInTheDocument();
    expect(screen.queryByTestId("split-start")).not.toBeInTheDocument();
    expect(screen.queryByTestId("split-add-story")).not.toBeInTheDocument();
    expect(screen.queryByTestId("split-run-delete")).not.toBeInTheDocument();
  });

  it("exportiert als Markdown, CSV und JSON, wahlweise alle Teil-Stories", async () => {
    const blob = new Blob(["x"]);
    vi.mocked(splitsApi.exportRun).mockResolvedValue(blob);
    const complete = vi.spyOn(useTourStore.getState(), "complete").mockImplementation(() => undefined as never);
    renderAt("/reviews/splits/3");
    fireEvent.click(await screen.findByTestId("split-export-md"));
    await waitFor(() => expect(splitsApi.exportRun).toHaveBeenCalledWith(3, 9, "md", "accepted"));
    await waitFor(() => expect(downloadBlob).toHaveBeenCalledWith(blob, "story-splitting-Bestellungen.md"));
    expect(complete).toHaveBeenCalledWith("split_use");
    fireEvent.click(screen.getByTestId("split-export-accepted"));
    fireEvent.click(screen.getByText("CSV (Jira)"));
    await waitFor(() => expect(splitsApi.exportRun).toHaveBeenCalledWith(3, 9, "csv", "all"));
  });

  it("übernimmt angenommene Teil-Stories in ein neues Review und in eine bestehende Analyse", async () => {
    vi.mocked(splitsApi.getRun).mockResolvedValue({ ...structuredClone(RUN), accepted_count: 2 });
    vi.mocked(splitsApi.adopt).mockResolvedValueOnce({ target: "review", target_id: 12, title: "Sprint 13", added: 2 });
    renderAt("/reviews/splits/3");
    expect(await screen.findByText("Angenommene Teil-Stories kommen als User Stories in das Review, mit ihrer Kennung (z. B. S2a). Dort lassen sie sich mit dem KI-Review prüfen.")).toBeInTheDocument();
    fireEvent.change(screen.getByTestId("split-adopt-title"), { target: { value: " Sprint 13 " } });
    fireEvent.click(screen.getByTestId("split-adopt-go"));
    await waitFor(() => expect(splitsApi.adopt).toHaveBeenCalledWith(3, 9, { target: "review", target_id: null, title: "Sprint 13" }));
    expect(await screen.findByTestId("split-adopt-done")).toHaveTextContent("2 Teil-Stories in das Review „Sprint 13“ übernommen.");
    expect(screen.getByTestId("split-adopt-open")).toHaveAttribute("href", "/reviews/12");

    vi.mocked(splitsApi.adopt).mockResolvedValueOnce({ target: "analysis", target_id: 8, title: "Porto", added: 2 });
    fireEvent.change(screen.getByTestId("split-adopt-target"), { target: { value: "analysis" } });
    expect(await within(screen.getByTestId("split-adopt-dest")).findByText("Porto")).toBeInTheDocument();
    fireEvent.change(screen.getByTestId("split-adopt-dest"), { target: { value: "8" } });
    expect(screen.queryByTestId("split-adopt-title")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("split-adopt-go"));
    await waitFor(() => expect(splitsApi.adopt).toHaveBeenLastCalledWith(3, 9, { target: "analysis", target_id: 8, title: "" }));
    expect(await screen.findByTestId("split-adopt-open")).toHaveAttribute("href", "/analysis/8");
  });

  it("ohne angenommene Teil-Stories ist Übernehmen gesperrt", async () => {
    renderAt("/reviews/splits/3");
    expect(await screen.findByTestId("split-adopt-go")).toBeDisabled();
    expect(screen.getByText("Noch keine Teil-Story angenommen.")).toBeInTheDocument();
  });

  it("Leser sieht nur den Export", async () => {
    asRole("viewer");
    renderAt("/reviews/splits/3");
    expect(await screen.findByTestId("split-export-json")).toBeInTheDocument();
    expect(screen.queryByTestId("split-adopt-go")).not.toBeInTheDocument();
  });
});
