// Kapitelnavigation der Hilfe: Jeder Eintrag fuehrt zum gleichnamigen Kapitel des Handbuchs,
// auch nach dem Einfuegen neuer Kapitel (Liste kommt aus den Ueberschriften).
import { describe, it, expect, afterEach } from "vitest";
import { render, screen, within, fireEvent } from "@testing-library/react";
import HelpPage from "../HelpPage";
import i18n from "../../i18n";

afterEach(async () => { await i18n.changeLanguage("de"); });

function chapterButtons() {
  const nav = screen.getByRole("navigation");
  return within(nav).getAllByRole("button").filter((b) => b.dataset.chapter !== "info");
}

describe.each([
  ["de", "12. Reviews (statischer Test)", "13. Benutzer & Rollen", "17. API-Einbindung (für Entwickler)"],
  ["en", "12. Reviews (Static Testing)", "13. Users & Roles", "17. API Integration (for Developers)"],
])("Hilfe-Kapitelnavigation (%s)", (lang, reviews, users, api) => {
  it("listet alle Kapitel mit ihrem Titel aus dem Handbuch", async () => {
    await i18n.changeLanguage(lang);
    render(<HelpPage />);
    // Handbuch anzeigen (die Info-Seite ist voreingestellt)
    fireEvent.click(chapterButtons()[0]);
    const labels = (await screen.findAllByRole("button")).map((b) => b.textContent);
    expect(labels).toContain(reviews);
    expect(labels).toContain(users);
    expect(labels).toContain(api);
  });

  it("jeder Eintrag verweist auf eine vorhandene Ueberschrift", async () => {
    await i18n.changeLanguage(lang);
    render(<HelpPage />);
    fireEvent.click(chapterButtons()[0]);
    await screen.findByRole("heading", { level: 2, name: users });
    const buttons = chapterButtons();
    expect(buttons.length).toBeGreaterThanOrEqual(17);
    for (const b of buttons) {
      expect(document.getElementById(b.dataset.chapter!), b.textContent ?? "").not.toBeNull();
    }
  });
});
