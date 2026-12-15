// Einsteiger-Tour: Lernpunkte nur fuer ausgefuehrte Aktionen, Willkommensdialog, Lernpfad je Rolle.
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import TourPanel, { TourWelcome } from "../TourPanel";
import { useTourStore } from "../../store/tourStore";
import { useAuthStore } from "../../store/authStore";
import { useToastStore } from "../Toast";
import { tourApi } from "../../api/authApi";
import { LESSONS, lessonsFor, pointsOf } from "../../tour/lessons";
import i18n from "../../i18n";

vi.mock("../../api/authApi", async (orig) => ({
  ...(await orig<typeof import("../../api/authApi")>()),
  tourApi: { get: vi.fn(), update: vi.fn(), complete: vi.fn(), reset: vi.fn() },
}));
vi.mock("../../tour/highlight", () => ({ highlight: vi.fn().mockResolvedValue(true), startOverview: vi.fn() }));

function login(role: string) {
  useAuthStore.setState({ user: { user_id: 1, username: "u", role, is_active: true }, passwordChangeRequired: false });
}

beforeEach(async () => {
  await i18n.changeLanguage("de");
  useTourStore.setState({ loaded: false, seen: true, dismissed: false, completed: [], panelOpen: false, welcomeClosed: false });
  vi.mocked(tourApi.get).mockReset().mockResolvedValue({ seen: false, dismissed: false, completed: [] });
  vi.mocked(tourApi.update).mockReset().mockImplementation(async (p) => ({ seen: !!p.seen, dismissed: !!p.dismissed, completed: [] }));
  vi.mocked(tourApi.complete).mockReset().mockImplementation(async (id) => ({ seen: true, dismissed: false, completed: [id] }));
  login("editor");
});

describe("Lektionskatalog", () => {
  it("vergibt insgesamt 38 Lernpunkte, Leser sehen nur Lektionen ohne Schreibrechte", () => {
    expect(pointsOf(LESSONS, []).total).toBe(38);
    expect(LESSONS.filter((l) => l.chapter === "advanced").map((l) => l.id)).toEqual(
      ["decision_table", "risk_weight", "project_group", "stable_regenerate"]);
    expect(LESSONS.filter((l) => l.chapter === "ai").map((l) => l.id)).toEqual(["ai_requirements", "ai_review", "ai_transfer"]);
    const viewer = lessonsFor("viewer");
    expect(viewer.every((l) => !l.write)).toBe(true);
    expect(pointsOf(viewer, []).total).toBe(9);
    expect(LESSONS.filter((l) => l.chapter === "review").map((l) => l.id)).toEqual(
      ["quick_check", "review_import", "review_ai", "review_report", "story_split", "split_use"]);
    expect(viewer.filter((l) => l.chapter === "review").map((l) => l.id)).toEqual(["quick_check", "review_report", "split_use"]);
    expect(pointsOf(lessonsFor("editor"), ["generate", "export"]).done).toBe(4);
  });
});

describe("Lernpunkte", () => {
  it("zaehlen erst nach dem Laden und je Lektion nur einmal", async () => {
    const add = vi.spyOn(useToastStore.getState(), "add");
    useTourStore.getState().complete("generate");
    expect(tourApi.complete).not.toHaveBeenCalled();
    await useTourStore.getState().load();
    useTourStore.getState().complete("generate");
    useTourStore.getState().complete("generate");
    expect(tourApi.complete).toHaveBeenCalledTimes(1);
    expect(useTourStore.getState().completed).toEqual(["generate"]);
    expect(add).toHaveBeenCalledWith("+2 Lernpunkte: Testfälle generieren (2 von 38)", "success");
  });
});

describe("Willkommensdialog", () => {
  it("erscheint beim ersten Start und laesst sich dauerhaft ausblenden", async () => {
    await useTourStore.getState().load();
    render(<MemoryRouter><TourWelcome /></MemoryRouter>);
    expect(screen.getByRole("dialog", { name: "Willkommen bei G.R.E.A.T." })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Nicht mehr anzeigen" }));
    await waitFor(() => expect(tourApi.update).toHaveBeenCalledWith({ seen: true, dismissed: true }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("'Spaeter' schliesst nur fuer diese Sitzung", async () => {
    await useTourStore.getState().load();
    render(<MemoryRouter><TourWelcome /></MemoryRouter>);
    fireEvent.click(screen.getByRole("button", { name: "Später" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(tourApi.update).not.toHaveBeenCalled();
  });

  it("erscheint nicht, solange das Passwort geaendert werden muss", async () => {
    await useTourStore.getState().load();
    useAuthStore.setState({ passwordChangeRequired: true });
    render(<MemoryRouter><TourWelcome /></MemoryRouter>);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});

describe("Lernpfad", () => {
  it("zeigt Fortschritt und erledigte Lektionen", async () => {
    useTourStore.setState({ loaded: true, completed: ["open_project", "create_rule"], panelOpen: true });
    render(<MemoryRouter><TourPanel /></MemoryRouter>);
    expect(screen.getByTestId("tour-progress")).toHaveTextContent("3 von 38 Lernpunkten erreicht");
    expect(screen.getByText("5. KI-Anforderungs-Analyse")).toBeInTheDocument();
    expect(screen.getByTestId("lesson-ai_review")).toHaveTextContent("KI-Vorschläge prüfen");
    expect(screen.getByTestId("lesson-open_project")).toHaveTextContent("Ein Projekt öffnen");
    expect(screen.getByTestId("lesson-open_project").querySelector('[aria-label="Erledigt"]')).not.toBeNull();
    expect(screen.getByTestId("lesson-generate")).toHaveTextContent("Zeig mir wo");
  });

  it("zeigt Lesern nur machbare Lektionen", () => {
    login("viewer");
    useTourStore.setState({ loaded: true, panelOpen: true });
    render(<MemoryRouter><TourPanel /></MemoryRouter>);
    expect(screen.getByTestId("tour-progress")).toHaveTextContent("0 von 9 Lernpunkten erreicht");
    expect(screen.queryByTestId("lesson-create_project")).not.toBeInTheDocument();
    expect(screen.getByTestId("lesson-export")).toBeInTheDocument();
  });
});
