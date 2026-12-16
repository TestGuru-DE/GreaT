// Sprachwechsel: Fehlermeldungen geladener Daten erscheinen sofort in der neuen Sprache,
// ohne dass die Daten neu geladen werden. Ausserdem: keine Unterdrueckung von react-hooks/exhaustive-deps.
import "../i18n";
import i18n from "../i18n";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { act, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import AnalysisListPage from "../pages/AnalysisListPage";
import ReviewSessionList from "../components/review/ReviewSessionList";
import AiChainCard from "../components/AiChainCard";
import { useAuthStore } from "../store/authStore";
import { ApiError } from "../api/ApiError";

vi.mock("../api/client", () => ({
  analysisApi: { list: vi.fn() },
  reviewsApi: { listSessions: vi.fn() },
  aiApi: { getChain: vi.fn(), chainDefaults: vi.fn(), listProviders: vi.fn() },
}));
import { aiApi, analysisApi, reviewsApi } from "../api/client";

const de = (key: string, opts?: Record<string, unknown>) => i18n.getFixedT("de")(key, opts);
const en = (key: string, opts?: Record<string, unknown>) => i18n.getFixedT("en")(key, opts);

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage("de");
  useAuthStore.setState({ user: { user_id: 1, username: "u", role: "admin" } } as never);
});
afterEach(async () => { await i18n.changeLanguage("de"); });

describe("Sprachwechsel bei Fehlermeldungen", () => {
  it("Analyse-Liste: Ladefehler wechselt die Sprache ohne erneutes Laden", async () => {
    vi.mocked(analysisApi.list).mockRejectedValue(new ApiError(404, { code: "analysis_not_found" }));
    render(<MemoryRouter><AnalysisListPage /></MemoryRouter>);
    expect(await screen.findByText(de("analysis.errors.analysis_not_found"))).toBeInTheDocument();
    await act(async () => { await i18n.changeLanguage("en"); });
    expect(await screen.findByText(en("analysis.errors.analysis_not_found"))).toBeInTheDocument();
    expect(analysisApi.list).toHaveBeenCalledTimes(1);
  });

  it("Review-Liste: Ladefehler wechselt die Sprache", async () => {
    vi.mocked(reviewsApi.listSessions).mockRejectedValue(new ApiError(404, { code: "review_not_found" }));
    render(<MemoryRouter><ReviewSessionList /></MemoryRouter>);
    expect(await screen.findByText(de("reviews.errors.review_not_found"))).toBeInTheDocument();
    await act(async () => { await i18n.changeLanguage("en"); });
    expect(await screen.findByText(en("reviews.errors.review_not_found"))).toBeInTheDocument();
    expect(reviewsApi.listSessions).toHaveBeenCalledTimes(1);
  });

  it("Agenten-Kette: Fehler beim Laden wechselt die Sprache", async () => {
    vi.mocked(aiApi.listProviders).mockResolvedValue([]);
    vi.mocked(aiApi.chainDefaults).mockResolvedValue(null as never);
    vi.mocked(aiApi.getChain).mockRejectedValue(new ApiError(400, { reason: "empty" }));
    render(<AiChainCard />);
    expect(await screen.findByText(de("ai.chain.invalid.empty"))).toBeInTheDocument();
    await act(async () => { await i18n.changeLanguage("en"); });
    expect(await screen.findByText(en("ai.chain.invalid.empty"))).toBeInTheDocument();
    expect(aiApi.getChain).toHaveBeenCalledTimes(1);
  });
});

describe("Hook-Abhaengigkeiten", () => {
  it("keine Unterdrueckung von react-hooks/exhaustive-deps im Quelltext", () => {
    const root = join(__dirname, "..");
    const hits: string[] = [];
    const walk = (dir: string) => {
      for (const name of readdirSync(dir)) {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) { if (name !== "__tests__") walk(p); continue; }
        if (!/\.(ts|tsx)$/.test(name)) continue;
        if (readFileSync(p, "utf-8").includes("react-hooks/exhaustive-deps")) hits.push(p);
      }
    };
    walk(root);
    expect(hits).toEqual([]);
  });
});
