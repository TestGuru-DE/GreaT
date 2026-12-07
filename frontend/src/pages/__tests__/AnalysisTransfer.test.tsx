// Uebernahme ins Projekt (Laufseite) und Herkunft im Projekt (Symbol, Uebersicht)
import "../../i18n";
import i18n from "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import AnalysisRunPage from "../AnalysisRunPage";
import TraceBadge from "../../components/trace/TraceBadge";
import ProjectTracePanel from "../../components/trace/ProjectTracePanel";
import { transferWarningText } from "../../components/analysis/TransferPanel";
import { useAuthStore } from "../../store/authStore";
import { useTraceStore } from "../../store/traceStore";
import { ApiError } from "../../api/ApiError";
import type { AiRun, AiSuggestion, AiTrace, AiTransferResult } from "../../api/client";

vi.mock("../../api/client", () => ({
  analysisApi: { getRun: vi.fn(), updateSuggestion: vi.fn(), startRulesRun: vi.fn(), transfer: vi.fn() },
  projectsApi: { list: vi.fn() },
  aiApi: { available: vi.fn() },
  aiTraceApi: { list: vi.fn() },
}));
import { analysisApi, projectsApi } from "../../api/client";

const sugg = (over: Partial<AiSuggestion>): AiSuggestion => ({
  id: 0, parent_id: null, kind: "value", position: 0, name: "", value_kind: "valid", source_quote: null,
  quote_start: null, quote_end: null, status: "accepted", edited: false, data: null, problem: null, ...over,
});

const BASE = {
  requirement_id: 1, requirement_title: "Versand", provider_name: "Lokal", model: "llama", language: "de" as const,
  status: "done" as const, error_code: null, failed_step: null, step_count: 3, steps_done: 3, total_tokens: 45,
  created_by_name: "erika", created_at: "2026-12-06T10:00:00Z", finished_at: "2026-12-06T10:01:00Z",
  input_text: "Pakete bis 20 kg", steps: [], questions: [], context: null,
};

const RUN: AiRun = {
  ...BASE, id: 7, kind: "values", source_run_id: null, suggestion_count: 2, accepted_categories: 1,
  rule_runs: [{ ...BASE, id: 9, kind: "rules", source_run_id: 7, suggestion_count: 4 },
    { ...BASE, id: 8, kind: "rules", source_run_id: 7, suggestion_count: 0, status: "failed" }],
  transfers: [{ project_id: 3, project_name: "Porto alt", elements: 5, last_at: "2026-12-06T11:00:00Z" }],
  suggestions: [sugg({ id: 10, kind: "category", name: "Gewicht", value_kind: null }), sugg({ id: 11, parent_id: 10, name: "bis 20 kg" })],
};

const RESULT: AiTransferResult = {
  project_id: 4, project_name: "Porto", dry_run: true, categories_created: 1, categories_reused: 0, values_created: 1,
  values_reused: 0, constraints_created: 0, constraints_skipped: 1, roles_set: 0, dt_rows_added: 2, dt_rows_skipped: 0,
  warnings: ["constraint_exists:Kein Express"],
};

function asRole(role: string) {
  useAuthStore.setState({ user: { user_id: 1, username: "u", role } } as never);
}

function renderRun() {
  return render(
    <MemoryRouter initialEntries={["/analysis/5/runs/7?step=transfer"]}>
      <Routes><Route path="/analysis/:id/runs/:runId" element={<AnalysisRunPage />} /></Routes>
    </MemoryRouter>,
  );
}

describe("Uebernahme ins Projekt", () => {
  beforeEach(async () => {
    await i18n.changeLanguage("de");
    vi.mocked(analysisApi.getRun).mockReset().mockResolvedValue(RUN);
    vi.mocked(analysisApi.transfer).mockReset();
    vi.mocked(projectsApi.list).mockReset().mockResolvedValue([
      { id: 3, name: "Porto alt" }, { id: 5, name: "Archiv", archived_at: "2026-01-01" }]);
    asRole("editor");
  });

  it("Grenzwerte haben eine eigene Uebernahme in ein eigenes Projekt ohne Regeln", async () => {
    vi.mocked(analysisApi.getRun).mockResolvedValue({
      ...RUN, accepted_boundaries: 1,
      suggestions: [...RUN.suggestions, sugg({ id: 12, parent_id: 10, name: "20,1 kg", value_kind: "invalid", value_group: "boundary" })],
    });
    vi.mocked(analysisApi.transfer).mockImplementation(async (_a, _r, data) => ({ ...RESULT, dry_run: data.dry_run, group: "boundary" }));
    renderRun();
    fireEvent.click(await screen.findByTestId("transfer-boundary-10-open"));
    fireEvent.click(await screen.findByTestId("transfer-boundary-10-target-new"));
    expect((screen.getByTestId("transfer-boundary-10-new-name") as HTMLInputElement).value).toBe("Versand – Grenzwerte Gewicht");
    expect(screen.getByTestId("transfer-boundary-10")).toHaveTextContent("Gewicht (1 Grenzwert)");
    expect(within(screen.getByTestId("transfer-boundary")).queryByTestId("transfer-rules-run")).toBeNull();
    await waitFor(() => expect(analysisApi.transfer).toHaveBeenLastCalledWith(5, 7, {
      group: "boundary", category_id: 10, project_group: "Versand", new_project_name: "Versand – Grenzwerte Gewicht",
      include_constraints: true, include_decision_table: true, dry_run: true }), { timeout: 2000 });
    fireEvent.click(screen.getByTestId("step-tree"));
    expect(await screen.findByTestId("tree-boundary-preview")).toHaveTextContent("20,1 kg");
  });

  it("Projektgruppe ist vorbelegt und abwaehlbar", async () => {
    vi.mocked(analysisApi.transfer).mockImplementation(async (_a, _r, data) => ({ ...RESULT, dry_run: data.dry_run,
      project_group: data.project_group ?? null }));
    renderRun();
    expect((await screen.findByTestId("transfer-group-name") as HTMLInputElement).value).toBe("Versand");
    fireEvent.change(screen.getByTestId("transfer-group-name"), { target: { value: "US-102 Porto" } });
    fireEvent.click(screen.getByTestId("transfer-open"));
    fireEvent.click(await screen.findByTestId("transfer-target-new"));
    await waitFor(() => expect(vi.mocked(analysisApi.transfer).mock.calls.at(-1)?.[2].project_group).toBe("US-102 Porto"),
      { timeout: 2000 });
    fireEvent.click(screen.getByTestId("transfer-submit"));
    expect(await screen.findByTestId("transfer-done")).toHaveTextContent("Projektgruppe: US-102 Porto.");
    fireEvent.click(screen.getByTestId("transfer-group-use"));
    expect(screen.queryByTestId("transfer-group-name")).toBeNull();
  });

  it("zeigt bisherige Uebernahmen mit Link zum Projekt", async () => {
    renderRun();
    const list = await screen.findByTestId("transfer-list");
    expect(within(list).getByRole("link", { name: "Porto alt" }).getAttribute("href")).toBe("/projects/3");
    expect(list.textContent).toContain("5 Elemente");
  });

  it("Vorschau und Uebernahme in ein neues Projekt mit Regel-Lauf", async () => {
    vi.mocked(analysisApi.transfer).mockImplementation(async (_a, _r, data) => ({ ...RESULT, dry_run: data.dry_run }));
    renderRun();
    fireEvent.click(await screen.findByTestId("transfer-open"));
    // archivierte Projekte stehen nicht zur Wahl
    const select = await screen.findByTestId("transfer-project");
    await waitFor(() => expect(within(select).queryByText("Porto alt")).not.toBeNull());
    expect(within(select).queryByText("Archiv")).toBeNull();
    fireEvent.click(screen.getByTestId("transfer-target-new"));
    expect((screen.getByTestId("transfer-new-name") as HTMLInputElement).value).toBe("Versand");
    fireEvent.change(screen.getByTestId("transfer-new-name"), { target: { value: "Porto" } });
    // nur abgeschlossene Regel-Laeufe
    const rules = screen.getByTestId("transfer-rules-run");
    expect(within(rules).getAllByRole("option")).toHaveLength(2);
    fireEvent.change(rules, { target: { value: "9" } });
    fireEvent.click(screen.getByTestId("transfer-with-constraints"));
    await waitFor(() => expect(screen.getByTestId("transfer-count-dt_rows_added").textContent)
      .toBe("2 Regelzeilen für die Entscheidungstabelle"), { timeout: 2000 });
    expect(screen.getByTestId("transfer-warnings").textContent).toContain("Constraint „Kein Express“ gibt es im Projekt schon.");
    expect(analysisApi.transfer).toHaveBeenLastCalledWith(5, 7, {
      group: "ec", project_group: "Versand", new_project_name: "Porto", rules_run_id: 9, include_constraints: false,
      include_decision_table: true, dry_run: true });
    fireEvent.click(screen.getByTestId("transfer-submit"));
    const done = await screen.findByTestId("transfer-done");
    expect(done.textContent).toContain("In „Porto“ übernommen.");
    expect(screen.getByTestId("transfer-done-link").getAttribute("href")).toBe("/projects/4");
    expect(vi.mocked(analysisApi.transfer).mock.calls.at(-1)?.[2].dry_run).toBe(false);
    expect(analysisApi.getRun).toHaveBeenCalledTimes(2);                 // Lauf neu geladen
  });

  it("Entscheidungstabelle als eigenes Projekt mit Constraints E/O/I/R/M", async () => {
    vi.mocked(analysisApi.transfer).mockImplementation(async (_a, _r, data) => ({
      ...RESULT, dry_run: data.dry_run, project_name: "Versand – Entscheidungstabelle", group: "dt", dt_rows_added: 3,
      dt_constraints_created: 2, constraints_skipped: 0, warnings: ["dt_constraint_unresolved:O: A | B"] }));
    renderRun();
    const panel = await screen.findByTestId("transfer-dt");
    expect(panel).toHaveTextContent("Entscheidungstabelle ins Projekt übernehmen");
    fireEvent.click(within(panel).getByTestId("transfer-dt-open"));
    fireEvent.click(await within(panel).findByTestId("transfer-dt-target-new"));
    expect((within(panel).getByTestId("transfer-dt-new-name") as HTMLInputElement).value)
      .toBe("Versand – Entscheidungstabelle");
    const rules = within(panel).getByTestId("transfer-dt-rules-run");
    expect(within(rules).getAllByRole("option")).toHaveLength(1);       // ohne "Ohne Regel-Lauf"
    expect(within(panel).queryByTestId("transfer-with-constraints")).toBeNull();
    await waitFor(() => expect(within(panel).getByTestId("transfer-count-dt_constraints_created").textContent)
      .toBe("2 neue Constraints der Entscheidungstabelle"), { timeout: 2000 });
    expect(within(panel).getByTestId("transfer-warnings").textContent).toContain("Constraint „O: A | B“ verweist");
    expect(analysisApi.transfer).toHaveBeenLastCalledWith(5, 7, expect.objectContaining({
      group: "dt", rules_run_id: 9, new_project_name: "Versand – Entscheidungstabelle", project_group: "Versand",
      dry_run: true }));
    expect(vi.mocked(analysisApi.transfer).mock.calls.at(-1)?.[2].category_id).toBeUndefined();
    fireEvent.click(within(panel).getByTestId("transfer-dt-submit"));
    expect(await within(panel).findByTestId("transfer-dt-done")).toHaveTextContent("In „Versand – Entscheidungstabelle“ übernommen.");
  });

  it("Fehler der Vorschau wird angezeigt, Uebernehmen bleibt gesperrt", async () => {
    vi.mocked(analysisApi.transfer).mockRejectedValue(new ApiError(403, { code: "project_forbidden" }));
    renderRun();
    fireEvent.click(await screen.findByTestId("transfer-open"));
    const select = await screen.findByTestId("transfer-project");
    await waitFor(() => expect(within(select).queryByText("Porto alt")).not.toBeNull());
    fireEvent.change(select, { target: { value: "3" } });
    expect((await screen.findByRole("alert", {}, { timeout: 2000 })).textContent)
      .toBe("Für dieses Projekt haben Sie nur Leserechte.");
    expect((screen.getByTestId("transfer-submit") as HTMLButtonElement).disabled).toBe(true);
  });

  it("Leser sehen nur die bisherigen Uebernahmen", async () => {
    asRole("viewer");
    renderRun();
    await screen.findByTestId("transfer-list");
    expect(screen.queryByTestId("transfer-open")).toBeNull();
  });

  it("Hinweise der Uebernahme lesbar, unbekannte unveraendert", () => {
    const t = i18n.t.bind(i18n);
    expect(transferWarningText("effects_binary", t)).toContain("Aktionen (X)");
    expect(transferWarningText("dt_row_unresolved:R3", t)).toContain("Regelzeile R3");
    expect(transferWarningText("neu:x", t)).toBe("neu:x");
  });
});

const TRACES: AiTrace[] = [
  { id: 1, element_type: "value", element_id: 11, element_name: "Gewicht = 20 kg", exists: true, analysis_id: 5,
    analysis_title: "Porto 2027", run_id: 7, requirement_title: "Versand", source_quote: "bis 20 kg", note: "boundary",
    created_by_name: "erika", created_at: "2026-12-06T11:00:00Z" },
  { id: 2, element_type: "constraint", element_id: 4, element_name: "Kein Express", exists: false, analysis_id: null,
    analysis_title: "Alt", run_id: null, requirement_title: "Express", source_quote: null, note: null,
    created_by_name: null, created_at: null },
];

describe("Herkunft im Projekt", () => {
  beforeEach(async () => {
    await i18n.changeLanguage("de");
    useTraceStore.setState({ byProject: { 2: TRACES } });
  });

  it("Symbol nur an uebernommenen Elementen; Klick zeigt Anforderung, Zitat und Link", () => {
    render(<MemoryRouter><TraceBadge projectId={2} type="value" id={11} name="20 kg" />
      <TraceBadge projectId={2} type="value" id={12} name="10 kg" /></MemoryRouter>);
    expect(screen.queryByTestId("trace-value-12")).toBeNull();
    const badge = screen.getByTestId("trace-value-11");
    expect(badge.getAttribute("aria-label")).toBe("Herkunft von „20 kg“");
    fireEvent.click(badge);
    const box = screen.getByRole("dialog");
    expect(box.textContent).toContain("Versand (Analyse „Porto 2027“)");
    expect(box.textContent).toContain("bis 20 kg");
    expect(box.textContent).toContain("Von der KI als Grenzwert vorgeschlagen");
    expect(within(box).getByRole("link").getAttribute("href")).toBe("/analysis/5/runs/7");
    fireEvent.keyDown(document, { key: "Escape" });
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("Uebersicht mit Suche, geloeschten Elementen und geloeschter Analyse", () => {
    render(<MemoryRouter><ProjectTracePanel projectId={2} /></MemoryRouter>);
    const table = screen.getByTestId("trace-table");
    expect(within(table).getAllByRole("row")).toHaveLength(3);
    const gone = screen.getByTestId("trace-row-2");
    expect(gone.textContent).toContain("Im Projekt gelöscht");
    expect(gone.textContent).toContain("Analyse gelöscht");
    fireEvent.change(screen.getByTestId("trace-search"), { target: { value: "20 KG" } });
    expect(within(table).getAllByRole("row")).toHaveLength(2);
  });

  it("leere Uebersicht", () => {
    render(<MemoryRouter><ProjectTracePanel projectId={99} /></MemoryRouter>);
    expect(screen.getByTestId("trace-panel").textContent).toContain("Noch nichts aus einer Anforderungs-Analyse übernommen.");
  });
});
