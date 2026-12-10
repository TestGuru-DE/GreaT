// Reviews: Liste, Anlegen, Detailseite mit Import, Typ und Bad-Word-Markierung
import "../../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import i18n from "../../../i18n";
import ReviewsPage from "../../../pages/ReviewsPage";
import ReviewDetailPage from "../../../pages/ReviewDetailPage";
import { analysisApi, reviewsApi, type ReviewSession } from "../../../api/client";
import { useAuthStore } from "../../../store/authStore";

vi.mock("../../../api/client", () => ({
  reviewsApi: { list: vi.fn(), listSessions: vi.fn(), createSession: vi.fn(), removeSession: vi.fn(), getSession: vi.fn(),
    importText: vi.fn(), importFile: vi.fn(), updateItem: vi.fn(), removeItem: vi.fn(), scan: vi.fn() },
  analysisApi: { formats: vi.fn() },
}));
vi.mock("../../../store/authStore", () => ({ useAuthStore: vi.fn() }));

const TEXT = "Die Suche soll schnell sein.";
const REVIEW: ReviewSession = {
  id: 4, title: "Shop-Stories", description: null, language: "de", created_by_name: "erika", created_at: null,
  updated_at: "2026-12-10T09:00:00", item_count: 1,
  items: [{ id: 11, position: 0, key: "REQ-1", title: "Suche", text: TEXT, item_type: "requirement", type_auto: true,
    source_name: "Text", source_kind: "text", source_ref: null,
    hits: [{ start: 15, end: 22, text: "schnell", entry_id: 1, term: "schnell*", hint: "Zeit mit Einheit angeben." }] }],
};

function asRole(role: string) {
  vi.mocked(useAuthStore).mockImplementation(((sel: (s: unknown) => unknown) => sel({ user: { role } })) as never);
}

const renderAt = (path: string) => render(
  <MemoryRouter initialEntries={[path]}>
    <Routes>
      <Route path="/reviews" element={<ReviewsPage />} />
      <Route path="/reviews/:id" element={<ReviewDetailPage />} />
    </Routes>
  </MemoryRouter>);

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage("de");
  asRole("editor");
  vi.mocked(reviewsApi.listSessions).mockResolvedValue([REVIEW]);
  vi.mocked(reviewsApi.getSession).mockResolvedValue(structuredClone(REVIEW));
  vi.mocked(analysisApi.formats).mockResolvedValue({ pdf: true });
});

describe("Review-Liste", () => {
  it("zeigt Reviews als ersten Reiter und legt ein neues an", async () => {
    vi.mocked(reviewsApi.createSession).mockResolvedValue({ ...REVIEW, id: 5, items: [] });
    renderAt("/reviews");
    expect(await screen.findByTestId("review-session-4")).toHaveTextContent("1 Anforderung · Deutsch · erika");
    fireEvent.click(screen.getByTestId("review-session-new"));
    fireEvent.change(screen.getByLabelText("Titel"), { target: { value: " Login " } });
    fireEvent.click(screen.getByTestId("review-session-create"));
    await waitFor(() => expect(reviewsApi.createSession).toHaveBeenCalledWith({ title: "Login", language: "de" }));
    expect(await screen.findByText("Shop-Stories")).toBeInTheDocument();       // Detailseite von Review 5 (Mock)
  });

  it("Leser koennen nicht anlegen", async () => {
    asRole("viewer");
    renderAt("/reviews");
    expect(await screen.findByTestId("review-session-4")).toBeInTheDocument();
    expect(screen.queryByTestId("review-session-new")).not.toBeInTheDocument();
  });
});

describe("Review-Detailseite", () => {
  it("markiert Bad-Words und zeigt Typ und Zusammenfassung", async () => {
    renderAt("/reviews/4");
    const text = await screen.findByTestId("review-item-text-11");
    expect(text.querySelector("mark")).toHaveTextContent("schnell");
    expect(text.querySelector("mark")).toHaveAttribute("title", "Zeit mit Einheit angeben.");
    expect(screen.getByTestId("review-summary")).toHaveTextContent("1 Anforderung · User Stories: 0 · mit Bad-Words: 1");
    expect(screen.getByTestId("review-item-auto-11")).toHaveTextContent("erkannt");
  });

  it("importiert Text und stellt den Typ um", async () => {
    vi.mocked(reviewsApi.importText).mockResolvedValue({ added: 1, review: REVIEW });
    vi.mocked(reviewsApi.updateItem).mockResolvedValue({ ...REVIEW,
      items: [{ ...REVIEW.items![0], item_type: "user_story", type_auto: false }] });
    renderAt("/reviews/4");
    fireEvent.change(await screen.findByTestId("import-text"), { target: { value: "Als Kunde möchte ich zahlen." } });
    fireEvent.click(screen.getByTestId("import-text-run"));
    await waitFor(() => expect(reviewsApi.importText).toHaveBeenCalledWith(4, { title: "", text: "Als Kunde möchte ich zahlen.", mode: "whole" }));
    fireEvent.change(screen.getByTestId("review-item-type-11"), { target: { value: "user_story" } });
    await waitFor(() => expect(reviewsApi.updateItem).toHaveBeenCalledWith(4, 11,
      { title: "Suche", key: "REQ-1", text: TEXT, item_type: "user_story" }));
    expect(await screen.findByTestId("review-item-auto-11")).toHaveTextContent("von Hand");
  });

  it("Leser sehen keinen Import und keine Bearbeitung", async () => {
    asRole("viewer");
    renderAt("/reviews/4");
    expect(await screen.findByTestId("review-item-11")).toBeInTheDocument();
    expect(screen.queryByTestId("review-import")).not.toBeInTheDocument();
    expect(screen.queryByTestId("review-item-type-11")).not.toBeInTheDocument();
  });
});
