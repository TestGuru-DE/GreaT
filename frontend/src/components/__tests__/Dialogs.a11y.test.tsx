// Modale Dialoge: Fokusfalle, Escape, Fokus-Rueckgabe, zugaenglicher Name, aria-modal.
// Dazu: "Spaeter" im Willkommensdialog gilt fuer die ganze Sitzung (auch nach Neuladen).
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { useRef, useState } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import i18n from "../../i18n";
import { useModalDialog } from "../../hooks/useModalDialog";
import { TourWelcome } from "../TourPanel";
import { useTourStore } from "../../store/tourStore";
import { useAuthStore } from "../../store/authStore";
import { tourApi } from "../../api/authApi";
import ApiTokenCreateDialog from "../ApiTokenCreateDialog";
import DataNodeApplyDialog from "../DataNodeApplyDialog";
import HelpDialog from "../DecisionTableHelp";
import StaleDataWarning from "../StaleDataWarning";

vi.mock("../../api/authApi", async (orig) => ({
  ...(await orig<typeof import("../../api/authApi")>()),
  tourApi: { get: vi.fn(), update: vi.fn(), complete: vi.fn(), reset: vi.fn() },
}));
vi.mock("../../tour/highlight", () => ({ highlight: vi.fn().mockResolvedValue(true), startOverview: vi.fn() }));
vi.mock("../../api/usersApi", () => ({ usersApi: { list: vi.fn().mockResolvedValue([]) } }));
vi.mock("../../api/apiTokensApi", () => ({ listTokens: vi.fn(), revokeToken: vi.fn(), createToken: vi.fn() }));
vi.mock("../../api/client", () => ({ datanodesApi: { getTree: vi.fn().mockResolvedValue([]) } }));

beforeEach(async () => {
  await i18n.changeLanguage("de");
  sessionStorage.clear();
  useTourStore.setState({ loaded: false, seen: true, dismissed: false, completed: [], panelOpen: false, welcomeClosed: false });
  vi.mocked(tourApi.get).mockReset().mockResolvedValue({ seen: false, dismissed: false, completed: [] });
  vi.mocked(tourApi.update).mockReset();
  useAuthStore.setState({ user: { user_id: 7, username: "u", role: "editor", is_active: true }, passwordChangeRequired: false });
});

function Harness() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>Öffnen</button>
      <button type="button">Dahinter</button>
      {open && <Box onClose={() => setOpen(false)} />}
    </>
  );
}
function Box({ onClose }: { onClose: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useModalDialog(ref, onClose);
  return (
    <div ref={ref} role="dialog" aria-modal="true" aria-label="Test">
      <button type="button">Eins</button>
      <button type="button">Zwei</button>
    </div>
  );
}

describe("useModalDialog", () => {
  it("setzt den Fokus in den Dialog, haelt ihn dort, Escape schliesst und gibt den Fokus zurueck", async () => {
    const user = userEvent.setup();
    render(<Harness />);
    const opener = screen.getByRole("button", { name: "Öffnen" });
    await user.click(opener);
    expect(screen.getByRole("button", { name: "Eins" })).toHaveFocus();
    await user.tab();
    expect(screen.getByRole("button", { name: "Zwei" })).toHaveFocus();
    await user.tab();
    expect(screen.getByRole("button", { name: "Eins" })).toHaveFocus();
    await user.tab({ shift: true });
    expect(screen.getByRole("button", { name: "Zwei" })).toHaveFocus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
  });
});

describe("Willkommensdialog", () => {
  it("haelt den Fokus bei 4x Tab im Dialog; Escape schliesst wie 'Später'", async () => {
    const user = userEvent.setup();
    await useTourStore.getState().load();
    render(<MemoryRouter><button type="button">Seitenleiste</button><TourWelcome /></MemoryRouter>);
    const dialog = screen.getByRole("dialog", { name: "Willkommen bei G.R.E.A.T." });
    for (let i = 0; i < 4; i++) await user.tab();
    expect(dialog).toContainElement(document.activeElement as HTMLElement);
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(tourApi.update).not.toHaveBeenCalled();
  });

  it("'Später' gilt fuer die Sitzung, auch nach dem Neuladen der Seite", async () => {
    const user = userEvent.setup();
    await useTourStore.getState().load();
    const { unmount } = render(<MemoryRouter><TourWelcome /></MemoryRouter>);
    await user.click(screen.getByRole("button", { name: "Später" }));
    unmount();
    // Neuladen: Speicherzustand ist weg, Sitzungsspeicher bleibt
    useTourStore.setState({ loaded: false, welcomeClosed: false });
    await useTourStore.getState().load();
    render(<MemoryRouter><TourWelcome /></MemoryRouter>);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});

describe("Weitere Dialoge", () => {
  it("API-Token-Dialog hat einen zugaenglichen Namen und schliesst mit Escape", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(<ApiTokenCreateDialog open onClose={onClose} onCreated={vi.fn()} />);
    const dialog = screen.getByRole("dialog", { name: i18n.t("settings.apiTokens.createTitle") });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    await waitFor(() => expect(dialog).toContainElement(document.activeElement as HTMLElement));
    await user.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });

  it("Datenklassen-Dialog schliesst mit Escape", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(<DataNodeApplyDialog categoryName="Zone" onClose={onClose} onApply={vi.fn()} />);
    await screen.findByRole("dialog");
    await user.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });

  it("Hilfe zur Entscheidungstabelle ist ein modaler Dialog mit Escape", async () => {
    const user = userEvent.setup();
    const onClose = vi.fn();
    render(<HelpDialog onClose={onClose} />);
    expect(screen.getByRole("dialog")).toHaveAttribute("aria-modal", "true");
    await user.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalled();
  });

  it("Konflikt-Rueckfrage ist ein modaler Dialog", async () => {
    const user = userEvent.setup();
    render(<StaleDataWarning visible onReload={vi.fn()} onOverwrite={vi.fn()} onClose={vi.fn()} />);
    await user.click(screen.getByRole("button", { name: i18n.t("staleDataWarning.overwrite") }));
    const dialog = screen.getByRole("alertdialog");
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toContainElement(document.activeElement as HTMLElement);
  });
});
