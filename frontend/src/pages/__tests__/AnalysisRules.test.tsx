// KI-Analyse, zweiter Schritt: Unterklassen, Baum-Vorschau, "Regeln ableiten", Constraints und Entscheidungstabelle
import "../../i18n";
import i18n from "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import AnalysisRunPage from "../AnalysisRunPage";
import { atomText, constraintText, problemText } from "../../components/analysis/RuleSuggestions";
import { useAuthStore } from "../../store/authStore";
import type { AiRun, AiSuggestion } from "../../api/client";

vi.mock("../../api/client", () => ({
  analysisApi: { getRun: vi.fn(), updateSuggestion: vi.fn(), startRulesRun: vi.fn(), reviewSuggestions: vi.fn() },
  aiApi: { available: vi.fn() },
}));
import { aiApi, analysisApi } from "../../api/client";

const TEXT = "Pakete bis 20 kg ins Inland. Sperrgut nicht in die EU.";

const sugg = (over: Partial<AiSuggestion>): AiSuggestion => ({
  id: 0, parent_id: null, kind: "value", position: 0, name: "", value_kind: "valid", source_quote: null,
  quote_start: null, quote_end: null, status: "open", edited: false, data: null, problem: null, ...over,
});

const BASE = {
  requirement_id: 1, requirement_title: "Story 1", provider_name: "Lokal", model: "llama", language: "de" as const,
  status: "done" as const, error_code: null, failed_step: null, step_count: 3, steps_done: 3, total_tokens: 45,
  created_by_name: "erika", created_at: "2026-12-06T10:00:00Z", finished_at: "2026-12-06T10:01:00Z",
  input_text: TEXT, steps: [], questions: [], context: null,
};

const VALUES_RUN: AiRun = {
  ...BASE, id: 7, kind: "values", source_run_id: null, suggestion_count: 6, accepted_categories: 1,
  rule_runs: [{ ...BASE, id: 9, kind: "rules", source_run_id: 7, suggestion_count: 4 }],
  suggestions: [
    sugg({ id: 10, kind: "category", name: "Gewicht", value_kind: null, status: "accepted" }),
    sugg({ id: 11, parent_id: 10, name: "bis 20 kg", status: "accepted", source_quote: "bis 20 kg", quote_start: 7, quote_end: 16 }),
    sugg({ id: 12, parent_id: 11, name: "bis 5 kg" }),
    sugg({ id: 13, parent_id: 11, name: "5 bis 20 kg", value_kind: "boundary", status: "rejected" }),
    sugg({ id: 14, parent_id: 10, name: "über 20 kg", value_kind: "invalid" }),
    sugg({ id: 15, kind: "category", name: "Ziel", value_kind: null, status: "rejected" }),
  ],
};

const RULES_RUN: AiRun = {
  ...BASE, id: 9, kind: "rules", source_run_id: 7, suggestion_count: 6,
  context: [{ name: "Gewicht", values: [{ name: "bis 20 kg", kind: "valid", children: [{ name: "bis 5 kg", kind: "valid" }] }] }],
  suggestions: [
    sugg({ id: 20, kind: "constraint", name: "Kein Sperrgut in die EU", value_kind: null, source_quote: "Sperrgut nicht in die EU",
      quote_start: 29, quote_end: 53,
      data: { kind: "forbid", if: [{ category: "Gewicht", op: "eq", values: ["über 20 kg"] }, { category: "Ziel", op: "eq", values: ["EU"] }], then: [] } }),
    sugg({ id: 21, kind: "constraint", name: "Express", value_kind: null, problem: "unknown_value:Ziel=Welt",
      data: { kind: "implies", if: [{ category: "Art", op: "in", values: ["Express", "Eil"] }], then: [{ category: "Ziel", op: "ne", values: ["Welt"] }] } }),
    sugg({ id: 30, kind: "dt_role", name: "Paket bis 20 kg", value_kind: null, data: { role: "cause" } }),
    sugg({ id: 31, kind: "dt_role", name: "Preis 6,99", value_kind: null, data: { role: "effect" } }),
    sugg({ id: 40, kind: "dt_rule", name: "R1", value_kind: null,
      data: { causes: { "Paket bis 20 kg": "ja" }, effects: { "Preis 6,99": "X" } } }),
    sugg({ id: 41, kind: "dt_rule", name: "R2", value_kind: null,
      data: { causes: { "Paket bis 20 kg": "nein" }, effects: { "Preis 6,99": "-" } } }),
    sugg({ id: 50, kind: "dt_constraint", name: "R: Paket bis 20 kg → Inland", value_kind: null,
      data: { type: "R", from: "Paket bis 20 kg", to: "Inland" } }),
  ],
};

function asRole(role: string) {
  useAuthStore.setState({ user: { user_id: 1, username: "u", role } } as never);
}

function renderRun(path = "/analysis/5/runs/7") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/analysis/:id/runs/:runId" element={<AnalysisRunPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("Regel-Texte", () => {
  it("Atome, Constraints und Probleme lesbar", async () => {
    await i18n.changeLanguage("de");
    expect(atomText({ category: "Ziel", op: "eq", values: ["EU"] })).toBe("Ziel = EU");
    expect(atomText({ category: "Ziel", op: "not_in", values: ["EU", "Welt"] })).toBe("Ziel ∉ {EU, Welt}");
    const t = i18n.t.bind(i18n);
    expect(constraintText({ kind: "forbid", if: [{ category: "A", op: "eq", values: ["1"] }, { category: "B", op: "ne", values: ["2"] }], then: [] }, t))
      .toBe("NICHT (A = 1 UND B ≠ 2)");
    expect(constraintText({ kind: "implies", if: [{ category: "A", op: "eq", values: ["1"] }], then: [{ category: "C", op: "eq", values: ["3"] }] }, t))
      .toBe("WENN A = 1 DANN C = 3");
    expect(problemText("unknown_category:Farbe", t)).toBe("Kategorie nicht unter den geprüften: Farbe");
    expect(problemText("seltsam", t)).toBe("seltsam");
  });
});

describe("Werte-Lauf mit Unterklassen und Baum-Vorschau", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    await i18n.changeLanguage("de");
    asRole("editor");
    vi.mocked(analysisApi.getRun).mockResolvedValue(structuredClone(VALUES_RUN));
  });

  it("Unterklassen stehen unter ihrem Wert", async () => {
    renderRun();
    const parent = await screen.findByTestId("sugg-11");
    const list = within(screen.getByTestId("run-suggestions")).getByRole("list", { name: "Unterklassen von „bis 20 kg“" });
    expect(within(list).getByTestId("sugg-12")).toBeInTheDocument();
    expect(parent.closest("li")).toContainElement(list);
  });

  it("Baum-Vorschau: abgelehnte ausgegraut und per Klick wieder an, wahlweise nur angenommene", async () => {
    vi.mocked(analysisApi.updateSuggestion).mockResolvedValue(structuredClone(VALUES_RUN));
    renderRun("/analysis/5/runs/7?step=tree");
    const tree = await screen.findByTestId("tree-preview");
    expect(within(tree).getByTestId("tree-cat-10")).toHaveTextContent("Gewicht");
    expect(within(tree).getByTestId("tree-val-12")).toHaveTextContent("bis 5 kg");
    const off = within(tree).getByTestId("tree-node-13");                       // abgelehnt: grau, schaltbar
    expect(off.className).toContain("line-through");
    expect(off).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(off);
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 13, { status: "accepted" }));
    fireEvent.click(within(tree).getByTestId("tree-node-12"));
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 12, { status: "rejected" }));
    expect(within(tree).getByTestId("tree-val-14").firstElementChild?.className).toContain("border-dashed");
    fireEvent.click(within(tree).getByTestId("tree-only-accepted"));
    expect(within(tree).queryByTestId("tree-val-14")).not.toBeInTheDocument();
    expect(within(tree).getByTestId("tree-val-11").firstElementChild?.className).toContain("border-solid");
  });

  it("Regeln ableiten startet den zweiten Schritt; vorhandene Regel-Laeufe verlinkt", async () => {
    vi.mocked(aiApi.available).mockResolvedValue([{ id: 4, name: "Lokal", kind: "openai_compatible", model: "llama", cloud: false }]);
    vi.mocked(analysisApi.startRulesRun).mockResolvedValue({ ...BASE, id: 9, kind: "rules", source_run_id: 7, suggestion_count: 0, status: "running" });
    renderRun("/analysis/5/runs/7?step=rules");
    expect(await screen.findByTestId("rules-derive-basis")).toHaveTextContent("Grundlage: 1 geprüfte Kategorie");
    expect(within(screen.getByTestId("rules-runs")).getAllByRole("link")[0]).toHaveAttribute("href", "/analysis/5/runs/9");
    expect(screen.getByTestId("rules-review-9")).toHaveAttribute("href", "/analysis/5/runs/9");
    fireEvent.click(screen.getByTestId("rules-derive-start"));
    const go = await screen.findByTestId("run-start-go");
    expect(screen.getByTestId("run-start")).toHaveTextContent("Regeln ableiten: Story 1");
    await waitFor(() => expect(go).toBeEnabled());
    fireEvent.click(go);
    await waitFor(() => expect(analysisApi.startRulesRun).toHaveBeenCalledWith(5, 7, { provider_id: 4, privacy_ack: false }));
  });

  it("ohne angenommene Werte ist Regeln ableiten gesperrt", async () => {
    vi.mocked(analysisApi.getRun).mockResolvedValue({ ...structuredClone(VALUES_RUN), accepted_categories: 0, rule_runs: [] });
    renderRun("/analysis/5/runs/7?step=rules");
    expect(await screen.findByTestId("rules-derive-start")).toBeDisabled();
    expect(screen.getByTestId("rules-derive-basis")).toHaveTextContent("Zuerst Kategorien und Werte annehmen.");
  });

  it("Leser sieht Vorschau und Regel-Laeufe, aber keinen Start", async () => {
    asRole("viewer");
    renderRun("/analysis/5/runs/7?step=rules");
    expect(await screen.findByTestId("rules-runs")).toBeInTheDocument();
    expect(screen.queryByTestId("rules-derive-start")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("step-tree"));
    const tree = await screen.findByTestId("tree-preview");
    expect(within(tree).queryByTestId("tree-val-13")).not.toBeInTheDocument();   // ohne Schreibrecht: abgelehnte fehlen
    expect(within(tree).queryByRole("button", { pressed: true })).toBeNull();
  });
});

describe("Regel-Lauf", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    await i18n.changeLanguage("de");
    asRole("editor");
    vi.mocked(analysisApi.getRun).mockResolvedValue(structuredClone(RULES_RUN));
  });

  it("zeigt Constraints, Probleme, Grundlage und Entscheidungstabelle", async () => {
    renderRun("/analysis/5/runs/9");
    const cons = await screen.findByTestId("rules-constraints");
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Regeln: Story 1");
    expect(screen.getByTestId("rules-source-link")).toHaveAttribute("href", "/analysis/5/runs/7");
    expect(within(cons).getByTestId("sugg-20")).toHaveTextContent("NICHT (Gewicht = über 20 kg UND Ziel = EU)");
    expect(within(cons).getByTestId("sugg-20")).toHaveTextContent("Verbot");
    expect(within(cons).getByTestId("sugg-21")).toHaveTextContent("WENN Art ∈ {Express, Eil} DANN Ziel ≠ Welt");
    expect(screen.getByTestId("sugg-problem-21")).toHaveTextContent("Wert nicht unter den geprüften: Ziel=Welt");
    expect(screen.getByTestId("rules-context")).toHaveTextContent("Gewicht: bis 20 kg (bis 5 kg)");
    const table = screen.getByTestId("dt-table");
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["Regel", "Paket bis 20 kg", "Preis 6,99", "Prüfen"]);
    expect(within(table).getByTestId("sugg-40")).toHaveTextContent("R1JaX");
    expect(within(table).getByTestId("sugg-41")).toHaveTextContent("R2Nein–");
    const dtCons = screen.getByTestId("dt-constraints");
    expect(dtCons).toHaveTextContent("Constraint der Entscheidungstabelle (1)");
    expect(within(dtCons).getByTestId("sugg-50")).toHaveTextContent("R: Paket bis 20 kg → Inland");
    expect(within(dtCons).getByTestId("sugg-50")).toHaveTextContent("Verlangt");
    expect(screen.getByTestId("run-text").querySelector("mark")?.textContent).toBe("Sperrgut nicht in die EU");
    expect(screen.queryByTestId("tree-preview")).not.toBeInTheDocument();
    expect(screen.queryByTestId("rules-derive")).not.toBeInTheDocument();
  });

  it("Rolle aendern, Regelzeile annehmen, Constraint umbenennen", async () => {
    vi.mocked(analysisApi.updateSuggestion).mockResolvedValue(structuredClone(RULES_RUN));
    renderRun("/analysis/5/runs/9");
    fireEvent.change(await screen.findByTestId("dt-role-31"), { target: { value: "cause" } });
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 31, { role: "cause" }));
    fireEvent.click(screen.getByTestId("sugg-accept-40"));
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 40, { status: "accepted" }));
    fireEvent.click(screen.getByTestId("sugg-reject-50"));
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 50, { status: "rejected" }));
    fireEvent.click(screen.getByTestId("sugg-edit-20"));
    fireEvent.change(screen.getByTestId("sugg-edit-name"), { target: { value: "Sperrgut nur Inland" } });
    fireEvent.click(screen.getByTestId("sugg-edit-save"));
    await waitFor(() => expect(analysisApi.updateSuggestion).toHaveBeenCalledWith(5, 20, { name: "Sperrgut nur Inland" }));
  });

  it("Leser sieht Rollen ohne Auswahl und ohne Pruef-Schaltflaechen", async () => {
    asRole("viewer");
    renderRun("/analysis/5/runs/9");
    expect(await screen.findByTestId("sugg-30")).toHaveTextContent("Ursache");
    expect(screen.queryByTestId("dt-role-30")).not.toBeInTheDocument();
    expect(screen.queryByTestId("sugg-accept-40")).not.toBeInTheDocument();
  });

  it("Sammel-Pruefung je Bereich und Weg zur Uebernahme mit vorausgewaehltem Regel-Lauf", async () => {
    vi.mocked(analysisApi.reviewSuggestions).mockResolvedValue(structuredClone(RULES_RUN));
    renderRun("/analysis/5/runs/9");
    fireEvent.click(await screen.findByTestId("review-constraints-accept"));
    fireEvent.click(await screen.findByTestId("review-constraints-accept-quoted"));   // ohne Beleg: nur belegte annehmen
    await waitFor(() => expect(analysisApi.reviewSuggestions).toHaveBeenCalledWith(5, 9,
      { status: "accepted", kinds: ["constraint"], only_quoted: true }));
    fireEvent.click(screen.getByTestId("review-dt-reject"));
    await waitFor(() => expect(analysisApi.reviewSuggestions).toHaveBeenCalledWith(5, 9, { status: "rejected", kinds: ["dt_role", "dt_rule", "dt_constraint"] }));
    expect(screen.getByTestId("rules-to-transfer")).toHaveAttribute("href", "/analysis/5/runs/7?step=transfer&rules=9");
    expect(screen.queryByTestId("step-tree")).toBeNull();                       // Regel-Lauf: nur Pruefen und KI-Dialog
    expect(screen.getByTestId("step-dialog")).toBeInTheDocument();
  });
});

