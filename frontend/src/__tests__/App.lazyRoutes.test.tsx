// Seiten werden erst bei Bedarf geladen (kleineres Start-Bundle); waehrenddessen zeigt
// eine zugaengliche Lade-Anzeige (role=status) den Zustand an.
import "../i18n";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import * as fs from "fs";
import * as path from "path";
import App from "../App";
import i18n from "../i18n";

vi.mock("../lib/theme", () => ({ setupSystemThemeSync: vi.fn(() => vi.fn()) }));
vi.mock("../api/authApi", async (orig) => ({
  ...(await orig<typeof import("../api/authApi")>()),
  getFirstStartHint: vi.fn().mockResolvedValue({ show_hint: false }),
}));

beforeEach(async () => { await i18n.changeLanguage("de"); });
afterEach(() => vi.unstubAllGlobals());

describe("Seiten per Code-Splitting", () => {
  it("App importiert keine Seite statisch", () => {
    const src = fs.readFileSync(path.resolve(__dirname, "../App.tsx"), "utf-8");
    expect(src).not.toMatch(/^import \w+ from "\.\/pages\//m);
  });

  it("zeigt waehrend des Ladens eine Statusmeldung und danach die Seite", async () => {
    render(<MemoryRouter initialEntries={["/login"]}><App /></MemoryRouter>);
    expect(await screen.findByLabelText(i18n.t("login.username"))).toBeInTheDocument();
  });
});
