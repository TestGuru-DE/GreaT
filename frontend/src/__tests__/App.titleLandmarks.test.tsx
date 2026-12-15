// Seitentitel je Route (WCAG 2.4.2), main-Landmark auf Start- und Login-Seite,
// Login-Felder mit autocomplete und verknuepften Hinweisen (WCAG 1.3.5), Favicon vorhanden.
import "../i18n";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import * as fs from "fs";
import * as path from "path";
import App from "../App";
import LoginPage from "../pages/LoginPage";
import HomePage from "../pages/HomePage";
import i18n from "../i18n";

vi.mock("../lib/theme", () => ({ setupSystemThemeSync: vi.fn(() => vi.fn()) }));
vi.mock("../api/authApi", async (orig) => ({
  ...(await orig<typeof import("../api/authApi")>()),
  authApi: { me: vi.fn().mockRejectedValue(new Error("x")) },
  getFirstStartHint: vi.fn().mockResolvedValue({ show_hint: true }),
}));
vi.mock("../api/client", async (orig) => ({
  ...(await orig<typeof import("../api/client")>()),
  projectsApi: { list: vi.fn().mockResolvedValue([]) },
  generateApi: { listGenerations: vi.fn().mockResolvedValue([]) },
}));

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.stubGlobal("matchMedia", vi.fn().mockReturnValue({ matches: false, addListener: vi.fn(), removeListener: vi.fn(), addEventListener: vi.fn(), removeEventListener: vi.fn() }));
});
afterEach(() => vi.unstubAllGlobals());

describe("Seitentitel und Landmarks", () => {
  it("setzt den Titel je Route", async () => {
    render(<MemoryRouter initialEntries={["/login"]}><App /></MemoryRouter>);
    await waitFor(() => expect(document.title).toBe(`${i18n.t("pageTitle.login")} – ${i18n.t("pageTitle.app")}`));
  });

  it("Login-Seite hat ein main-Landmark und autocomplete-Felder", () => {
    render(<MemoryRouter><LoginPage /></MemoryRouter>);
    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(screen.getByLabelText(i18n.t("login.username"))).toHaveAttribute("autocomplete", "username");
    expect(screen.getByLabelText(i18n.t("login.password"))).toHaveAttribute("autocomplete", "current-password");
    expect(screen.getByLabelText(i18n.t("login.username"))).toHaveAttribute("name", "username");
  });

  it("Hinweise unter den Login-Feldern sind per aria-describedby verknuepft", async () => {
    render(<MemoryRouter><LoginPage /></MemoryRouter>);
    const user = screen.getByLabelText(i18n.t("login.username"));
    await waitFor(() => expect(user).toHaveAttribute("aria-describedby"));
    const hint = document.getElementById(user.getAttribute("aria-describedby")!);
    expect(hint).not.toBeNull();
  });

  it("Startseite hat ein main-Landmark", () => {
    render(<MemoryRouter><HomePage /></MemoryRouter>);
    expect(screen.getByRole("main")).toBeInTheDocument();
  });
});

describe("Favicon", () => {
  it("index.html verweist auf eine vorhandene Datei", () => {
    const root = path.resolve(__dirname, "../..");
    const html = fs.readFileSync(path.join(root, "index.html"), "utf-8");
    const href = /rel="icon"[^>]*href="([^"]+)"/.exec(html)?.[1] ?? "";
    expect(href).not.toBe("");
    // Vite uebernimmt die Datei beim Build nach assets/ (vom Server ausgeliefert)
    expect(href.startsWith("/src/")).toBe(true);
    expect(fs.existsSync(path.join(root, href.replace(/^\//, "")))).toBe(true);
  });
});
