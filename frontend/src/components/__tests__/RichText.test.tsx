// Formatierte Übersetzungen ohne dangerouslySetInnerHTML: nur freigegebene Auszeichnungen
// (<strong>, <br/>, <muted>) werden zu Elementen, eingesetzte Werte bleiben reiner Text.
import { describe, it, expect, beforeEach } from "vitest";
import * as fs from "fs";
import * as path from "path";
import { render, screen } from "@testing-library/react";
import i18n from "../../i18n";
import RichText from "../ui/RichText";

const SRC = path.resolve(__dirname, "../..");

function files(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const full = path.join(dir, e.name);
    if (e.isDirectory()) return e.name === "__tests__" ? [] : files(full);
    return /\.(ts|tsx)$/.test(e.name) ? [full] : [];
  });
}

beforeEach(async () => { await i18n.changeLanguage("de"); });

describe("RichText", () => {
  it("stellt Hervorhebungen als Elemente dar", () => {
    const { container } = render(<RichText i18nKey="decisionTableHelp.step1.content" />);
    expect(container.querySelectorAll("strong")).toHaveLength(2);
  });

  it("setzt Werte als Text ein, nicht als HTML", () => {
    const { container } = render(<RichText i18nKey="maxTestCases.description" values={{ default: "<img src=x>" }} />);
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText("<img src=x>").tagName).toBe("STRONG");
  });

  it("kennt Zeilenumbruch und gedämpften Text", () => {
    const { container } = render(<RichText i18nKey="settings.dataclasses.description" />);
    expect(container.querySelector("br")).not.toBeNull();
    expect(container.querySelector("span.text-theme-text-muted")).not.toBeNull();
  });

  it("verwendet nirgends dangerouslySetInnerHTML", () => {
    const offenders = files(SRC).filter((f) => fs.readFileSync(f, "utf-8").includes("dangerouslySetInnerHTML"));
    expect(offenders.map((f) => path.relative(SRC, f))).toEqual([]);
  });
});
