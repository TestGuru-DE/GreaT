// Seitenleiste klappt bei schmalem Fenster bzw. starker Vergroesserung (z. B. 200 %) automatisch ein
// und stellt beim Verbreitern die gespeicherte Wahl wieder her (WCAG 1.4.10 Reflow).
import "../../i18n";
import { describe, it, expect, beforeEach, afterEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import i18n from "../../i18n";
import TopNav from "../TopNav";
import { useAuthStore } from "../../store/authStore";

const setWidth = (w: number) => {
  Object.defineProperty(window, "innerWidth", { configurable: true, value: w });
  window.dispatchEvent(new Event("resize"));
};

beforeEach(async () => {
  await i18n.changeLanguage("de");
  localStorage.setItem("great-sidebar-collapsed", "0");
  useAuthStore.setState({ user: { user_id: 1, username: "erika", role: "viewer", is_active: true } } as never);
  setWidth(1280);
});
afterEach(() => { localStorage.clear(); setWidth(1024); });

describe("Seitenleiste reagiert auf die Fensterbreite", () => {
  it("klappt bei schmalem Fenster ein und wieder aus", () => {
    render(<MemoryRouter><TopNav /></MemoryRouter>);
    expect(screen.getByRole("search")).toBeInTheDocument();
    act(() => setWidth(600));
    expect(screen.queryByRole("search")).toBeNull();
    act(() => setWidth(1280));
    expect(screen.getByRole("search")).toBeInTheDocument();
  });
});
