// Der Langname "Georgs Radikal Einfacher Automatisierter TestcaseDesigner" ist ein Eigenname und bleibt
// in jeder Sprache deutsch; im Englischen steht die Uebersetzung klein in Klammern dahinter.
import { describe, it, expect, afterEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import HomePage from "../HomePage";
import i18n from "../../i18n";

const NAME = "Georgs Radikal Einfacher Automatisierter TestcaseDesigner";

function renderHome() {
  render(<MemoryRouter><HomePage /></MemoryRouter>);
}

afterEach(async () => { await i18n.changeLanguage("de"); });

describe("Langname auf der Startseite", () => {
  it("bleibt im Deutschen ohne Uebersetzung", async () => {
    await i18n.changeLanguage("de");
    renderHome();
    expect(screen.getByTestId("home-subtitle")).toHaveTextContent(NAME);
    expect(screen.getByTestId("home-subtitle")).toHaveAttribute("lang", "de");
    expect(screen.queryByTestId("home-subtitle-translation")).not.toBeInTheDocument();
  });

  it("bleibt im Englischen deutsch, mit Uebersetzung in Klammern", async () => {
    await i18n.changeLanguage("en");
    renderHome();
    expect(screen.getByTestId("home-subtitle")).toHaveTextContent(NAME);
    expect(screen.getByTestId("home-subtitle-translation"))
      .toHaveTextContent("(Georg's radically simple automated test case designer)");
  });
});
