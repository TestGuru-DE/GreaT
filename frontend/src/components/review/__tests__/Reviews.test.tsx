// Statischer Test (Reviews): Schnellpruefung und Listenpflege
import "../../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import i18n from "../../../i18n";
import ReviewsPage from "../../../pages/ReviewsPage";
import { splitByHits } from "../ReviewQuickCheck";
import { reviewsApi } from "../../../api/client";
import { useAuthStore } from "../../../store/authStore";

vi.mock("../../../api/client", () => ({
  reviewsApi: { list: vi.fn(), create: vi.fn(), update: vi.fn(), remove: vi.fn(), restoreDefaults: vi.fn(), scan: vi.fn(),
    listSessions: vi.fn(), createSession: vi.fn(), removeSession: vi.fn() },
}));
vi.mock("../../../store/authStore", () => ({ useAuthStore: vi.fn() }));

const ENTRY = { id: 1, kind: "badword", language: "de", term: "üblich*", hint: "Konkreten Wert nennen.",
  active: true, origin: "default", position: 0, updated_at: null, updated_by_name: null } as const;

function asRole(role: string) {
  vi.mocked(useAuthStore).mockImplementation(((sel: (s: unknown) => unknown) => sel({ user: { role } })) as never);
}

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage("de");
  asRole("editor");
  vi.mocked(reviewsApi.list).mockResolvedValue([ENTRY]);
  vi.mocked(reviewsApi.listSessions).mockResolvedValue([]);
});

const renderPage = () => render(<MemoryRouter><ReviewsPage /></MemoryRouter>);

describe("splitByHits", () => {
  it("zerlegt den Text an den Fundstellen", () => {
    const hits = [{ start: 4, end: 11, text: "übliche", entry_id: 1, term: "üblich*", hint: "" }];
    expect(splitByHits("Die übliche Zeit", hits)).toEqual([
      { text: "Die " }, { text: "übliche", hit: hits[0] }, { text: " Zeit" }]);
  });
});

describe("Reviews – Schnellprüfung", () => {
  it("markiert Bad-Words mit Hinweis", async () => {
    vi.mocked(reviewsApi.scan).mockResolvedValue([
      { start: 4, end: 11, text: "übliche", entry_id: 1, term: "üblich*", hint: "Konkreten Wert nennen." },
    ]);
    renderPage();
    fireEvent.click(screen.getByTestId("reviews-tab-check"));
    fireEvent.change(screen.getByLabelText("Anforderungstext"), { target: { value: "Die übliche Zeit" } });
    fireEvent.click(screen.getByTestId("review-quick-run"));
    const mark = await screen.findByTestId("review-hit");
    expect(mark).toHaveTextContent("übliche");
    expect(mark).toHaveAttribute("title", "Konkreten Wert nennen.");
    expect(reviewsApi.scan).toHaveBeenCalledWith("Die übliche Zeit", "de");
    expect(screen.getByTestId("review-quick-terms")).toHaveTextContent("übliche (1×) – Konkreten Wert nennen.");
  });

  it("meldet einen sauberen Text", async () => {
    vi.mocked(reviewsApi.scan).mockResolvedValue([]);
    renderPage();
    fireEvent.click(screen.getByTestId("reviews-tab-check"));
    fireEvent.change(screen.getByLabelText("Anforderungstext"), { target: { value: "Antwort in 2 s." } });
    fireEvent.click(screen.getByTestId("review-quick-run"));
    expect(await screen.findByTestId("review-quick-none")).toBeInTheDocument();
  });
});

describe("Reviews – Listen", () => {
  it("zeigt die Bad-Word-Liste und legt einen Eintrag an", async () => {
    vi.mocked(reviewsApi.create).mockResolvedValue({ ...ENTRY, id: 2, term: "zügig*", origin: "user" });
    renderPage();
    fireEvent.click(screen.getByTestId("reviews-tab-badwords"));
    expect(await screen.findByTestId("review-entry-1")).toHaveTextContent("üblich*");
    expect(reviewsApi.list).toHaveBeenCalledWith("badword", "de");
    fireEvent.click(screen.getByTestId("review-entry-new"));
    const form = screen.getByTestId("review-entry-form");
    fireEvent.change(within(form).getByLabelText("Wort oder Wendung"), { target: { value: "zügig*" } });
    fireEvent.change(within(form).getByLabelText("Hinweis"), { target: { value: "Frist angeben." } });
    fireEvent.click(screen.getByTestId("review-entry-save"));
    await waitFor(() => expect(reviewsApi.create).toHaveBeenCalledWith(
      { kind: "badword", language: "de", term: "zügig*", hint: "Frist angeben.", active: true }));
  });

  it("schaltet einen Eintrag ab und lädt die englische Checkliste", async () => {
    vi.mocked(reviewsApi.update).mockResolvedValue({ ...ENTRY, active: false });
    renderPage();
    fireEvent.click(screen.getByTestId("reviews-tab-badwords"));
    fireEvent.click(await screen.findByLabelText("„üblich*“ aktiv"));
    await waitFor(() => expect(reviewsApi.update).toHaveBeenCalledWith(1,
      { term: "üblich*", hint: "Konkreten Wert nennen.", active: false }));

    fireEvent.click(screen.getByTestId("reviews-tab-checklist"));
    await waitFor(() => expect(reviewsApi.list).toHaveBeenCalledWith("check", "de"));
    fireEvent.change(within(screen.getByTestId("review-list-check")).getByRole("combobox"), { target: { value: "en" } });
    await waitFor(() => expect(reviewsApi.list).toHaveBeenCalledWith("check", "en"));
  });

  it("Leser sehen die Liste ohne Bearbeitung", async () => {
    asRole("viewer");
    renderPage();
    fireEvent.click(screen.getByTestId("reviews-tab-badwords"));
    expect(await screen.findByTestId("review-entry-1")).toBeInTheDocument();
    expect(screen.queryByTestId("review-entry-new")).not.toBeInTheDocument();
    expect(screen.getByLabelText("„üblich*“ aktiv")).toBeDisabled();
  });
});
