import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import UpdatesCard from "../UpdatesCard";
import { useAuthStore } from "../../store/authStore";
import type { UpdateOverview } from "../../api/client";

vi.mock("../../api/client", () => ({
  updatesApi: { get: vi.fn(), saveSettings: vi.fn(), check: vi.fn(), prepare: vi.fn(), restart: vi.fn() },
}));
import { updatesApi } from "../../api/client";

function overview(patch: Partial<UpdateOverview> = {}): UpdateOverview {
  return {
    current_version: "1.11.2",
    settings: { mode: "check", check_on_start: true, allow_prerelease: false },
    status: {
      last_check: "2026-11-29T10:00:00Z",
      update_available: true,
      latest: {
        version: "1.12.0", name: "v1.12.0", notes: "Neue Funktionen", published_at: "", prerelease: false,
        url: "", installable: true, not_installable_reason: null,
      },
    },
    install_kind: "package",
    public_key_present: true,
    pending: null,
    last_result: null,
    restart_supported: true,
    ...patch,
  };
}

function asRole(role: string) {
  useAuthStore.setState({ user: { user_id: 1, username: "u", role } } as never);
}

describe("UpdatesCard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    asRole("admin");
  });

  it("ist fuer Nicht-Admins unsichtbar", async () => {
    asRole("editor");
    const { container } = render(<UpdatesCard />);
    await new Promise((r) => setTimeout(r, 0));
    expect(container).toBeEmptyDOMElement();
    expect(updatesApi.get).not.toHaveBeenCalled();
  });

  it("zeigt verfuegbare Version und fragt vor der Installation nach einer Sicherung", async () => {
    vi.mocked(updatesApi.get).mockResolvedValue(overview());
    vi.mocked(updatesApi.prepare).mockResolvedValue(overview({ pending: { version: "1.12.0", backup: { folder: "C:/great/backups", files: ["a.zip"] } } }));
    render(<UpdatesCard />);
    expect(await screen.findByText("Neue Version verfügbar: 1.12.0")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Version 1\.12\.0 installieren/ }));
    expect(screen.getByRole("dialog")).toHaveTextContent("Sicherung");
    fireEvent.click(screen.getByRole("button", { name: "Mit Sicherung" }));
    await waitFor(() => expect(updatesApi.prepare).toHaveBeenCalledWith(true));
    expect(await screen.findByText(/wird beim nächsten Start eingespielt/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Jetzt neu starten" })).toBeInTheDocument();
  });

  it("kann ohne Sicherung installieren", async () => {
    vi.mocked(updatesApi.get).mockResolvedValue(overview());
    vi.mocked(updatesApi.prepare).mockResolvedValue(overview({ pending: { version: "1.12.0", backup: null } }));
    render(<UpdatesCard />);
    fireEvent.click(await screen.findByRole("button", { name: /installieren/ }));
    fireEvent.click(screen.getByRole("button", { name: "Ohne Sicherung" }));
    await waitFor(() => expect(updatesApi.prepare).toHaveBeenCalledWith(false));
  });

  it("speichert den Modus (auch Abschalten)", async () => {
    vi.mocked(updatesApi.get).mockResolvedValue(overview());
    vi.mocked(updatesApi.saveSettings).mockResolvedValue(overview({ settings: { mode: "off", check_on_start: true, allow_prerelease: false } }));
    render(<UpdatesCard />);
    fireEvent.click(await screen.findByRole("radio", { name: "Aus" }));
    await waitFor(() => expect(updatesApi.saveSettings).toHaveBeenCalledWith({ mode: "off", check_on_start: true, allow_prerelease: false }));
  });

  it("Git-Klon: Hinweis statt Installationsknopf", async () => {
    vi.mocked(updatesApi.get).mockResolvedValue(overview({ install_kind: "git" }));
    render(<UpdatesCard />);
    expect(await screen.findByText(/Git-Klon/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /installieren/ })).not.toBeInTheDocument();
  });

  it("nicht signiertes Release wird nicht zur Installation angeboten", async () => {
    const o = overview();
    o.status.latest = { ...o.status.latest!, installable: false, not_installable_reason: "no_signed_package" };
    vi.mocked(updatesApi.get).mockResolvedValue(o);
    render(<UpdatesCard />);
    expect(await screen.findByText(/kein signiertes Paket/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /installieren/ })).not.toBeInTheDocument();
  });
});
