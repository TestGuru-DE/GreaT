// Hinweise (Toasts) ohne Zeitdruck: Live-Region immer im DOM, Hinweise mit Aktion schliessen
// nicht von selbst, andere pausieren bei Maus/Fokus, Schliessen per Knopf.
import "../../i18n";
import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { ToastContainer, useToastStore } from "../Toast";
import i18n from "../../i18n";

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.useFakeTimers();
  useToastStore.setState({ toasts: [] });
});
afterEach(() => {
  act(() => { useToastStore.getState().toasts.forEach((t) => useToastStore.getState().remove(t.id)); });
  vi.useRealTimers();
});

describe("Toast-Barrierefreiheit", () => {
  it("die Live-Region ist schon vor dem ersten Hinweis im DOM", () => {
    render(<ToastContainer />);
    const region = screen.getByRole("region", { name: "Benachrichtigungen" });
    expect(region.querySelector("[aria-live=polite]")).not.toBeNull();
  });

  it("Hinweise mit 'Rückgängig' verschwinden nicht von selbst", () => {
    render(<ToastContainer />);
    act(() => { useToastStore.getState().add("Wert gelöscht", "success", 6000, { label: "Rückgängig", run: vi.fn() }); });
    act(() => { vi.advanceTimersByTime(60000); });
    expect(screen.getByText("Wert gelöscht")).toBeInTheDocument();
  });

  it("andere Hinweise pausieren, solange die Maus darauf steht", () => {
    render(<ToastContainer />);
    act(() => { useToastStore.getState().add("Gespeichert"); });
    const toast = screen.getByText("Gespeichert").closest("[data-toast]") as HTMLElement;
    fireEvent.mouseEnter(toast);
    act(() => { vi.advanceTimersByTime(20000); });
    expect(screen.getByText("Gespeichert")).toBeInTheDocument();
    fireEvent.mouseLeave(toast);
    act(() => { vi.advanceTimersByTime(20000); });
    expect(screen.queryByText("Gespeichert")).not.toBeInTheDocument();
  });

  it("schliesst per Knopf mit zugaenglichem Namen", () => {
    render(<ToastContainer />);
    act(() => { useToastStore.getState().add("Wert gelöscht", "success", 6000, { label: "Rückgängig", run: vi.fn() }); });
    fireEvent.click(screen.getByRole("button", { name: "Hinweis schließen" }));
    expect(screen.queryByText("Wert gelöscht")).not.toBeInTheDocument();
  });
});
