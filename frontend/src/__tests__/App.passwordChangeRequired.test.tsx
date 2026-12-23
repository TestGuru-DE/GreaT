// REQ-4028: Solange der Passwortwechsel aussteht, sperrt der Server alle uebrigen Daten (403).
// Die Oberflaeche darf sie dann gar nicht erst abfragen, sonst droht eine Umleitung in Schleife.
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { act, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "../App";
import { updatesApi } from "../api/client";
import { authApi, tourApi } from "../api/authApi";
import { useAuthStore } from "../store/authStore";

const user = { user_id: 1, username: "admin", role: "admin", is_active: true, language: null };

beforeEach(() => {
  vi.stubGlobal("matchMedia", vi.fn().mockReturnValue({
    matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn(),
  } as unknown as MediaQueryList));
  vi.spyOn(updatesApi, "get").mockRejectedValue(new Error("gesperrt"));
  vi.spyOn(tourApi, "get").mockRejectedValue(new Error("gesperrt"));
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  useAuthStore.setState({ user: null, passwordChangeRequired: false });
});

describe("Ausstehender Passwortwechsel", () => {
  it("laedt Update-Hinweis und Lernpfad erst nach dem Wechsel", async () => {
    vi.spyOn(authApi, "me").mockResolvedValue({ ...user, password_change_required: true } as Awaited<ReturnType<typeof authApi.me>>);
    render(<MemoryRouter initialEntries={["/account/password"]}><App /></MemoryRouter>);
    await screen.findByLabelText("Aktuelles Passwort", {}, { timeout: 5000 });
    expect(updatesApi.get).not.toHaveBeenCalled();
    expect(tourApi.get).not.toHaveBeenCalled();

    await act(async () => useAuthStore.getState().setPasswordChangeRequired(false));
    expect(updatesApi.get).toHaveBeenCalledTimes(1);
    expect(tourApi.get).toHaveBeenCalledTimes(1);
  });
});
