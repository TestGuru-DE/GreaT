// KI-Anbindung in den Einstellungen: Anbieterliste, Formular, Verbindungstest, Limits, Protokoll
import "../../i18n";
import i18n from "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import AiSettingsCard from "../AiSettingsCard";
import { useAuthStore } from "../../store/authStore";
import type { AiProvider } from "../../api/client";

vi.mock("../../api/client", () => ({
  aiApi: {
    listProviders: vi.fn(), createProvider: vi.fn(), updateProvider: vi.fn(), deleteProvider: vi.fn(),
    testProvider: vi.fn(), getSettings: vi.fn(), saveLimits: vi.fn(), log: vi.fn(),
  },
}));
vi.mock("../../api/usersApi", () => ({ usersApi: { list: vi.fn() } }));
import { aiApi } from "../../api/client";
import { usersApi } from "../../api/usersApi";

const PROVIDER: AiProvider = {
  id: 3, name: "Claude", kind: "anthropic", model: "claude-sonnet-5-5", base_url: null, api_version: null,
  has_key: true, key_hint: "…WXYZ", approved: true, available_to_all: false, user_ids: [7], cloud: true,
  updated_at: null, temperature: 0.2,
};

const SETTINGS = {
  limits: { per_analysis: 0, per_month: 0 },
  month_usage: { input_tokens: 10, output_tokens: 2, total_tokens: 12, calls: 2 },
};

function asRole(role: string) {
  useAuthStore.setState({ user: { user_id: 1, username: "u", role } } as never);
}

describe("AiSettingsCard", () => {
  beforeEach(async () => {
    vi.clearAllMocks();
    await i18n.changeLanguage("de");
    asRole("admin");
    vi.mocked(aiApi.listProviders).mockResolvedValue([PROVIDER]);
    vi.mocked(aiApi.getSettings).mockResolvedValue(SETTINGS);
    vi.mocked(aiApi.log).mockResolvedValue([]);
    vi.mocked(usersApi.list).mockResolvedValue([
      { id: 7, username: "erika", role: "editor", is_active: true },
      { id: 8, username: "lena", role: "viewer", is_active: true },
      { id: 1, username: "admin", role: "admin", is_active: true },
    ]);
  });

  it("ist fuer Nicht-Admins unsichtbar und laedt nichts", async () => {
    asRole("editor");
    const { container } = render(<AiSettingsCard />);
    await new Promise((r) => setTimeout(r, 0));
    expect(container).toBeEmptyDOMElement();
    expect(aiApi.listProviders).not.toHaveBeenCalled();
  });

  it("zeigt Anbieter ohne Key, nur mit Hinweis, Status und Verbrauch", async () => {
    render(<AiSettingsCard />);
    const row = await screen.findByTestId("ai-provider-3");
    expect(row).toHaveTextContent("Claude");
    expect(row).toHaveTextContent("Anthropic (Claude) · claude-sonnet-5-5");
    expect(row).toHaveTextContent("Key …WXYZ");
    expect(row).toHaveTextContent("Cloud");
    expect(row).toHaveTextContent("Freigegeben");
    expect(row).toHaveTextContent("1 Benutzer");
    expect(screen.getByTestId("ai-usage")).toHaveTextContent("12 Tokens in 2 Aufrufen");
  });

  it("legt einen Anbieter an: Datenschutzhinweis, Freigabe, Benutzerauswahl ohne Admins", async () => {
    vi.mocked(aiApi.createProvider).mockResolvedValue({ ...PROVIDER, id: 4, name: "GPT", kind: "openai" });
    render(<AiSettingsCard />);
    fireEvent.click(await screen.findByTestId("ai-add"));
    const form = screen.getByTestId("ai-form");
    expect(form).toHaveTextContent("verlassen diese Installation");

    fireEvent.change(within(form).getByLabelText("Anzeigename"), { target: { value: "GPT" } });
    fireEvent.change(within(form).getByLabelText("Modell"), { target: { value: "gpt-4o" } });
    fireEvent.change(screen.getByTestId("ai-key"), { target: { value: "sk-geheim" } });
    fireEvent.click(screen.getByTestId("ai-approve"));
    fireEvent.click(screen.getByTestId("ai-all-users"));
    const list = screen.getByTestId("ai-user-list");
    expect(list).toHaveTextContent("erika");
    expect(list).not.toHaveTextContent("admin (");
    fireEvent.click(within(list).getByLabelText(/erika/));
    fireEvent.click(screen.getByTestId("ai-save"));

    await waitFor(() => expect(aiApi.createProvider).toHaveBeenCalledWith(expect.objectContaining({
      name: "GPT", kind: "openai", model: "gpt-4o", api_key: "sk-geheim", approved: true,
      available_to_all: false, user_ids: [7],
    })));
    expect(await screen.findByText("KI-Anbieter „GPT“ gespeichert.")).toBeInTheDocument();
  });

  it("lokaler Anbieter: URL ist Pflicht, Key optional, Hinweis ohne Cloud-Warnung", async () => {
    render(<AiSettingsCard />);
    fireEvent.click(await screen.findByTestId("ai-add"));
    const form = screen.getByTestId("ai-form");
    fireEvent.change(within(form).getByLabelText("Anbieter"), { target: { value: "openai_compatible" } });
    expect(within(form).getByLabelText("URL (Pflicht)")).toBeRequired();
    expect(within(form).getByLabelText("API-Key (optional)")).toBeInTheDocument();
    expect(form).toHaveTextContent("verlassen sie das Haus nicht");
  });

  it("Bearbeiten laesst den Key leer (unveraendert) und kann ihn entfernen", async () => {
    vi.mocked(aiApi.updateProvider).mockResolvedValue({ ...PROVIDER, has_key: false, key_hint: null });
    render(<AiSettingsCard />);
    fireEvent.click(await screen.findByRole("button", { name: "Bearbeiten" }));
    expect(screen.getByTestId("ai-key")).toHaveAttribute("placeholder", "unverändert (…WXYZ)");
    expect(screen.getByTestId("ai-key")).toHaveValue("");
    fireEvent.click(screen.getByLabelText("Gespeicherten Key entfernen"));
    fireEvent.click(screen.getByTestId("ai-save"));
    await waitFor(() => expect(aiApi.updateProvider).toHaveBeenCalledWith(3, expect.objectContaining({
      api_key: "", clear_key: true, user_ids: [7],
    })));
  });

  it("Temperatur: Standard 0,2 bei neuen Anbietern, leer = Anbieterstandard", async () => {
    vi.mocked(aiApi.updateProvider).mockResolvedValue({ ...PROVIDER, temperature: null });
    render(<AiSettingsCard />);
    expect(await screen.findByTestId("ai-temperature-3")).toHaveTextContent("Temperatur 0,2");
    fireEvent.click(screen.getByRole("button", { name: "Bearbeiten" }));
    const field = screen.getByTestId("ai-temperature");
    expect(field).toHaveValue(0.2);
    expect(field).toHaveAttribute("max", "1");                           // Anthropic: hoechstens 1
    fireEvent.change(field, { target: { value: "" } });
    fireEvent.click(screen.getByTestId("ai-save"));
    await waitFor(() => expect(aiApi.updateProvider).toHaveBeenCalledWith(3, expect.objectContaining({ temperature: null })));
    expect(await screen.findByTestId("ai-temperature-3")).toHaveTextContent("Temperatur: Anbieterstandard");
  });

  it("Verbindungstest zeigt Erfolg und uebersetzte Fehler", async () => {
    vi.mocked(aiApi.testProvider).mockResolvedValueOnce({ ok: true, reply: "OK", input_tokens: 7, output_tokens: 2 })
      .mockResolvedValueOnce({ ok: false, code: "auth_failed" });
    render(<AiSettingsCard />);
    fireEvent.click(await screen.findByTestId("ai-test-3"));
    expect(await screen.findByTestId("ai-test-result-3")).toHaveTextContent("Verbindung in Ordnung (9 Tokens).");
    fireEvent.click(screen.getByTestId("ai-test-3"));
    await waitFor(() => expect(screen.getByTestId("ai-test-result-3")).toHaveTextContent("API-Key prüfen"));
    expect(aiApi.log).toHaveBeenCalledTimes(3);  // beim Laden und nach jedem Test
  });

  it("speichert die Kostenbremse", async () => {
    vi.mocked(aiApi.saveLimits).mockResolvedValue({ ...SETTINGS, limits: { per_analysis: 50000, per_month: 2000000 } });
    render(<AiSettingsCard />);
    fireEvent.change(await screen.findByTestId("ai-limit-analysis"), { target: { value: "50000" } });
    fireEvent.change(screen.getByTestId("ai-limit-month"), { target: { value: "2000000" } });
    fireEvent.click(screen.getByTestId("ai-limits-save"));
    await waitFor(() => expect(aiApi.saveLimits).toHaveBeenCalledWith({ per_analysis: 50000, per_month: 2000000 }));
    expect(await screen.findByText("Grenzen gespeichert.")).toBeInTheDocument();
  });

  it("zeigt das Aufrufprotokoll mit uebersetztem Zweck und Fehler", async () => {
    vi.mocked(aiApi.log).mockResolvedValue([
      { id: 1, created_at: "2026-12-06T10:00:00Z", username: "admin", provider_name: "Claude", model: "m",
        purpose: "connection_test", input_tokens: 5, output_tokens: 1, success: false, error_code: "timeout",
        duration_ms: 10 },
    ]);
    render(<AiSettingsCard />);
    const table = await screen.findByTestId("ai-log");
    expect(table).toHaveTextContent("Verbindungstest");
    expect(table).toHaveTextContent("Zeitüberschreitung beim Anbieter.");
  });

  it("loescht nach Rueckfrage", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
    vi.mocked(aiApi.deleteProvider).mockResolvedValue(undefined);
    render(<AiSettingsCard />);
    fireEvent.click(await screen.findByRole("button", { name: "Löschen" }));
    await waitFor(() => expect(screen.queryByTestId("ai-provider-3")).not.toBeInTheDocument());
    expect(aiApi.deleteProvider).toHaveBeenCalledWith(3);
  });
});
