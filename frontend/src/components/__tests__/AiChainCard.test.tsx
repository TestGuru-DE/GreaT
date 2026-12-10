// Agenten-Kette in den Einstellungen: Schritte, Prompts DE/EN, Regeln, Standard, Probelauf
import "../../i18n";
import i18n from "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import AiChainCard from "../AiChainCard";
import { useAuthStore } from "../../store/authStore";
import { ApiError } from "../../api/ApiError";
import type { AiChain, AiChainStep, AiProvider } from "../../api/client";

vi.mock("../../api/client", () => ({
  aiApi: {
    getChain: vi.fn(), saveChain: vi.fn(), resetChain: vi.fn(), chainDefaults: vi.fn(), trialChain: vi.fn(),
    listProviders: vi.fn(),
  },
}));
import { aiApi } from "../../api/client";

const step = (role: AiChainStep["role"], de: string, en: string): AiChainStep => ({
  name: "", role, provider_id: null, max_tokens: 4096, prompt_de: de, prompt_en: en,
});

const CHAIN: AiChain = {
  chain: "values",
  steps: [
    step("analyst", "Analysiere {anforderung} mit {datenklassen}", "Analyse {anforderung}"),
    step("critic", "Kritisiere {entwurf}", "Criticise {entwurf}"),
    step("merger", "Fasse {entwurf} und {kritik} zusammen", "Merge {entwurf}"),
  ],
  is_default: true,
  placeholders: ["anforderung", "datenklassen", "entwurf", "kritik", "verlauf", "sprache"],
  max_steps: 10,
};

const DEFAULTS = {
  analyst: { prompt_de: "STD-A-DE {anforderung}", prompt_en: "STD-A-EN {anforderung}", max_tokens: 4096 },
  critic: { prompt_de: "STD-K-DE {entwurf}", prompt_en: "STD-K-EN {entwurf}", max_tokens: 2048 },
  merger: { prompt_de: "STD-Z-DE", prompt_en: "STD-Z-EN", max_tokens: 4096 },
};

const PROVIDERS: AiProvider[] = [
  { id: 3, name: "Claude", kind: "anthropic", model: "m", base_url: null, api_version: null, has_key: true,
    key_hint: "…x", approved: true, available_to_all: true, user_ids: [], cloud: true, updated_at: null },
  { id: 4, name: "Ollama", kind: "openai_compatible", model: "llama", base_url: "http://x", api_version: null,
    has_key: false, key_hint: null, approved: false, available_to_all: true, user_ids: [], cloud: false, updated_at: null },
];

function asRole(role: string) {
  useAuthStore.setState({ user: { user_id: 1, username: "u", role } } as never);
}

describe("AiChainCard", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    await i18n.changeLanguage("de");
    asRole("admin");
    vi.mocked(aiApi.getChain).mockResolvedValue(structuredClone(CHAIN));
    vi.mocked(aiApi.chainDefaults).mockResolvedValue(DEFAULTS);
    vi.mocked(aiApi.listProviders).mockResolvedValue(PROVIDERS);
  });

  it("ist fuer Nicht-Admins unsichtbar und laedt nichts", async () => {
    asRole("editor");
    const { container } = render(<AiChainCard />);
    await new Promise((r) => setTimeout(r, 0));
    expect(container).toBeEmptyDOMElement();
    expect(aiApi.getChain).not.toHaveBeenCalled();
  });

  it("zeigt die Kette mit Rollen, Platzhaltern und deutschen Prompts; EN umschaltbar", async () => {
    render(<AiChainCard />);
    expect(await screen.findByTestId("ai-step-0")).toHaveTextContent("Schritt 1: Analyst");
    expect(screen.getByTestId("ai-step-1")).toHaveTextContent("Schritt 2: Kritiker");
    expect(screen.getByTestId("ai-step-2")).toHaveTextContent("Schritt 3: Zusammenführer");
    expect(screen.getByText("Es gilt die Standard-Kette.")).toBeInTheDocument();
    expect(screen.getByTestId("ai-chain-placeholders")).toHaveTextContent("{datenklassen}");
    expect(screen.getByTestId("ai-chain-placeholders")).not.toHaveTextContent("bugmagnet");
    expect(screen.getByTestId("ai-step-prompt-0")).toHaveValue("Analysiere {anforderung} mit {datenklassen}");
    fireEvent.click(screen.getByTestId("ai-chain-lang-en"));
    expect(screen.getByTestId("ai-step-prompt-0")).toHaveValue("Analyse {anforderung}");
    expect(screen.getByTestId("ai-chain-save")).toBeDisabled();
  });

  it("bearbeitet, fuegt einen Kritiker vor dem Zusammenfuehrer ein und speichert", async () => {
    vi.mocked(aiApi.saveChain).mockImplementation(async (steps) => ({ ...CHAIN, steps, is_default: false }));
    render(<AiChainCard />);
    fireEvent.change(await screen.findByTestId("ai-step-prompt-1"), { target: { value: "Neu {entwurf}" } });
    expect(screen.getByTestId("ai-chain-dirty")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("ai-chain-add"));
    const added = screen.getByTestId("ai-step-2");
    expect(added).toHaveTextContent("Schritt 3: Kritiker");
    expect(screen.getByTestId("ai-step-prompt-2")).toHaveValue("STD-K-DE {entwurf}");
    fireEvent.change(within(added).getByLabelText("Bezeichnung (optional)"), { target: { value: "Fachexperte" } });
    fireEvent.change(within(added).getByLabelText("Anbieter"), { target: { value: "4" } });
    fireEvent.click(screen.getByTestId("ai-chain-save"));
    await waitFor(() => expect(aiApi.saveChain).toHaveBeenCalled());
    const sent = vi.mocked(aiApi.saveChain).mock.calls[0][0];
    expect(sent.map((s) => s.role)).toEqual(["analyst", "critic", "critic", "merger"]);
    expect(sent[1].prompt_de).toBe("Neu {entwurf}");
    expect(sent[2]).toMatchObject({ name: "Fachexperte", provider_id: 4, prompt_en: "STD-K-EN {entwurf}" });
    expect(await screen.findByText("Agenten-Kette gespeichert.")).toBeInTheDocument();
    expect(screen.getByText("Es gilt eine angepasste Kette.")).toBeInTheDocument();
  });

  it("verschiebt und entfernt Schritte; Standard-Prompt einsetzen", async () => {
    render(<AiChainCard />);
    await screen.findByTestId("ai-step-0");
    fireEvent.click(within(screen.getByTestId("ai-step-1")).getByLabelText("Nach oben"));
    expect(screen.getByTestId("ai-step-0")).toHaveTextContent("Kritiker");
    fireEvent.click(within(screen.getByTestId("ai-step-0")).getByLabelText("Schritt entfernen"));
    expect(screen.queryByTestId("ai-step-2")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("ai-step-default-0"));
    expect(screen.getByTestId("ai-step-prompt-0")).toHaveValue("STD-A-DE {anforderung}");
  });

  it("zeigt Regelverstoesse des Servers uebersetzt mit Schrittnummer", async () => {
    vi.mocked(aiApi.saveChain).mockRejectedValue(new ApiError(422, {
      code: "ai_chain_invalid", reason: "unknown_placeholder", detail: "{bugmagnet_werte}", step: 0,
    }));
    render(<AiChainCard />);
    fireEvent.change(await screen.findByTestId("ai-step-prompt-0"), { target: { value: "x {bugmagnet_werte}" } });
    fireEvent.click(screen.getByTestId("ai-chain-save"));
    expect(await screen.findByTestId("ai-chain-error"))
      .toHaveTextContent("Schritt 1: Unbekannter Platzhalter {bugmagnet_werte}.");
  });

  it("stellt nach Rueckfrage den Standard wieder her", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(aiApi.resetChain).mockResolvedValue(CHAIN);
    render(<AiChainCard />);
    fireEvent.click(await screen.findByTestId("ai-chain-reset"));
    await waitFor(() => expect(aiApi.resetChain).toHaveBeenCalled());
    expect(await screen.findByText("Standard-Kette wiederhergestellt.")).toBeInTheDocument();
  });

  it("Probelauf: nur freigegebene Anbieter, Cloud-Rueckfrage, Ergebnis je Schritt", async () => {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(aiApi.trialChain).mockResolvedValue({
      ok: true, code: null, failed_step: null, total_tokens: 45, result: { categories: [{ name: "Gewicht" }] },
      steps: [
        { index: 0, role: "analyst", name: "", provider_name: "Claude", model: "m", output: "ENTWURF", input_tokens: 10, output_tokens: 5 },
        { index: 1, role: "critic", name: "", provider_name: "Claude", model: "m", output: "KRITIK", input_tokens: 10, output_tokens: 5 },
      ],
    });
    render(<AiChainCard />);
    await screen.findByTestId("ai-trial-text");
    // Probelauf nur mit freigegebenen Anbietern; die Schritt-Auswahl kennt alle
    const trialSelect = screen.getByTestId("ai-trial-provider");
    expect(within(trialSelect).queryByRole("option", { name: "Ollama" })).not.toBeInTheDocument();
    expect(within(screen.getByTestId("ai-step-0")).getByRole("option", { name: "Ollama" })).toBeInTheDocument();
    fireEvent.change(screen.getByTestId("ai-trial-text"), { target: { value: "Pakete bis 20 kg" } });
    fireEvent.click(screen.getByTestId("ai-trial-run"));
    await waitFor(() => expect(aiApi.trialChain).toHaveBeenCalled());
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining("„Claude“"));
    expect(vi.mocked(aiApi.trialChain).mock.calls[0][0]).toMatchObject({
      provider_id: 3, text: "Pakete bis 20 kg", language: "de", steps: CHAIN.steps,
    });
    expect(await screen.findByTestId("ai-trial-step-0")).toHaveTextContent("ENTWURF");
    expect(screen.getByTestId("ai-trial-step-1")).toHaveTextContent("Claude · m · 15 Tokens");
    expect(screen.getByTestId("ai-trial-final")).toHaveTextContent("Gewicht");
    expect(screen.getByText("Verbrauch: 45 Tokens")).toBeInTheDocument();
  });

  it("Probelauf bricht ab: Fehler mit Schritt; ohne Cloud-Zustimmung wird nichts gesendet", async () => {
    const confirm = vi.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValue(true);
    vi.mocked(aiApi.trialChain).mockResolvedValue({
      ok: false, code: "bad_json", failed_step: 2, total_tokens: 3, result: null, steps: [],
    });
    render(<AiChainCard />);
    fireEvent.change(await screen.findByTestId("ai-trial-text"), { target: { value: "T" } });
    fireEvent.click(screen.getByTestId("ai-trial-run"));
    expect(confirm).toHaveBeenCalledTimes(1);
    expect(aiApi.trialChain).not.toHaveBeenCalled();
    fireEvent.click(screen.getByTestId("ai-trial-run"));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Abbruch in Schritt 3: Der letzte Schritt hat kein gültiges JSON geliefert");
  });

  it("ohne freigegebenen Anbieter gibt es keinen Probelauf", async () => {
    vi.mocked(aiApi.listProviders).mockResolvedValue([PROVIDERS[1]]);
    render(<AiChainCard />);
    expect(await screen.findByTestId("ai-trial-none")).toBeInTheDocument();
    expect(screen.queryByTestId("ai-trial-run")).not.toBeInTheDocument();
  });

  it("schaltet auf die Regel-Kette um und schickt Kategorien beim Probelauf mit", async () => {
    const RULES: AiChain = { ...structuredClone(CHAIN), chain: "rules",
      steps: CHAIN.steps.map((x, i) => (i === 0 ? { ...x, prompt_de: "Regeln aus {kategorien} und {anforderung}" } : x)) };
    vi.mocked(aiApi.getChain).mockImplementation(async (chain) => (chain === "rules" ? structuredClone(RULES) : structuredClone(CHAIN)));
    vi.mocked(aiApi.listProviders).mockResolvedValue([{ ...PROVIDERS[1], approved: true }]);
    vi.mocked(aiApi.trialChain).mockResolvedValue({ ok: true, code: null, failed_step: null, steps: [], result: {}, total_tokens: 0 });
    vi.mocked(aiApi.saveChain).mockImplementation(async (steps) => ({ ...RULES, steps, is_default: false }));
    render(<AiChainCard />);
    await screen.findByTestId("ai-step-0");
    expect(screen.queryByTestId("ai-trial-categories")).not.toBeInTheDocument();
    fireEvent.click(screen.getByTestId("ai-chain-rules"));
    await waitFor(() => expect(screen.getByTestId("ai-step-prompt-0")).toHaveValue("Regeln aus {kategorien} und {anforderung}"));
    expect(aiApi.getChain).toHaveBeenLastCalledWith("rules");
    expect(aiApi.chainDefaults).toHaveBeenLastCalledWith("rules");
    expect(screen.getByTestId("ai-chain-rules")).toHaveAttribute("aria-selected", "true");
    fireEvent.change(screen.getByTestId("ai-trial-text"), { target: { value: "Text" } });
    fireEvent.change(screen.getByTestId("ai-trial-categories"), { target: { value: "- Ziel: EU" } });
    fireEvent.click(screen.getByTestId("ai-trial-run"));
    await waitFor(() => expect(aiApi.trialChain).toHaveBeenCalled());
    expect(vi.mocked(aiApi.trialChain).mock.calls[0][0]).toMatchObject({ chain: "rules", categories: "- Ziel: EU", text: "Text" });
    fireEvent.change(screen.getByTestId("ai-step-prompt-1"), { target: { value: "Kritik {entwurf}" } });
    fireEvent.click(screen.getByTestId("ai-chain-save"));
    await waitFor(() => expect(aiApi.saveChain).toHaveBeenCalled());
    expect(vi.mocked(aiApi.saveChain).mock.calls[0][1]).toBe("rules");
  });

  it("bietet die Kette \u201eZerlegen\u201c mit Hinweis auf {muster} an", async () => {
    const SPLIT: AiChain = { ...structuredClone(CHAIN), chain: "split" };
    vi.mocked(aiApi.getChain).mockImplementation(async (chain) => (chain === "split" ? structuredClone(SPLIT) : structuredClone(CHAIN)));
    render(<AiChainCard />);
    await screen.findByTestId("ai-step-0");
    fireEvent.click(screen.getByTestId("ai-chain-split"));
    await waitFor(() => expect(aiApi.getChain).toHaveBeenLastCalledWith("split"));
    expect(screen.getByTestId("ai-chain-split")).toHaveTextContent("Zerlegen (Story-Splitting)");
    expect(screen.getByText(/Der Platzhalter \{muster\} muss vorkommen/)).toBeInTheDocument();
    expect(screen.queryByTestId("ai-trial-categories")).not.toBeInTheDocument();
  });

  it("fragt vor dem Umschalten mit ungespeicherten Aenderungen nach", async () => {
    const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
    render(<AiChainCard />);
    fireEvent.change(await screen.findByTestId("ai-step-prompt-1"), { target: { value: "geaendert {entwurf}" } });
    fireEvent.click(screen.getByTestId("ai-chain-rules"));
    expect(confirm).toHaveBeenCalled();
    expect(screen.getByTestId("ai-chain-values")).toHaveAttribute("aria-selected", "true");
    expect(aiApi.getChain).toHaveBeenCalledTimes(1);
    confirm.mockRestore();
  });
});
