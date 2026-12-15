// Datensicherung: Fehler beim Erstellen werden sichtbar gemeldet; die Download-URL wird freigegeben.
import "../../i18n";
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import i18n from "../../i18n";
import SettingsPage from "../SettingsPage";
import { useAuthStore } from "../../store/authStore";
import { useToastStore } from "../../components/Toast";
import { ApiError } from "../../api/ApiError";

vi.mock("../../components/UpdatesCard", () => ({ default: () => null }));
vi.mock("../../components/UserManagement", () => ({ default: () => null }));
vi.mock("../../components/ApiTokensCard", () => ({ default: () => null }));
vi.mock("../../components/AiSettingsCard", () => ({ default: () => null }));
vi.mock("../../components/AiChainCard", () => ({ default: () => null }));
vi.mock("../../api/client", () => ({
  backupApi: { create: vi.fn(), restore: vi.fn(), reset: vi.fn() },
  datanodesApi: { importBugMagnet: vi.fn(), getBugMagnetStatus: vi.fn(), importUser: vi.fn() },
}));
import { backupApi, datanodesApi } from "../../api/client";

const createURL = vi.fn(() => "blob:x");
const revokeURL = vi.fn();

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.useFakeTimers({ shouldAdvanceTime: true });
  useToastStore.setState({ toasts: [] });
  Object.assign(URL, { createObjectURL: createURL, revokeObjectURL: revokeURL });
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  vi.mocked(datanodesApi.getBugMagnetStatus).mockResolvedValue({ imported: false } as never);
  useAuthStore.setState({ user: { user_id: 1, username: "admin", role: "admin", is_active: true } } as never);
});
afterEach(() => vi.useRealTimers());

describe("Datensicherung", () => {
  it("meldet einen Fehler beim Erstellen der Sicherung", async () => {
    vi.mocked(backupApi.create).mockRejectedValue(new ApiError(0, "Server nicht erreichbar"));
    render(<SettingsPage />);
    fireEvent.click(screen.getByRole("button", { name: i18n.t("settings.backup.create.downloadBtn") }));
    await waitFor(() => expect(useToastStore.getState().toasts.map((t) => t.type)).toContain("error"));
    expect(useToastStore.getState().toasts[0].message).toContain("Server nicht erreichbar");
  });

  it("gibt die Download-URL nach dem Speichern frei", async () => {
    vi.mocked(backupApi.create).mockResolvedValue(new Blob(["zip"]) as never);
    render(<SettingsPage />);
    fireEvent.click(screen.getByRole("button", { name: i18n.t("settings.backup.create.downloadBtn") }));
    await waitFor(() => expect(createURL).toHaveBeenCalled());
    vi.advanceTimersByTime(1000);
    expect(revokeURL).toHaveBeenCalledWith("blob:x");
  });
});
