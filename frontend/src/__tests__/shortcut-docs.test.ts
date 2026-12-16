// Die Tastenkuerzel im Hinweis unter dem Kategoriebaum und die globalen Kuerzel (F1, Strg+K)
// muessen im Handbuch (Kapitel 14, Deutsch und Englisch) und in der QUICKSTART.md stehen.
import { describe, it, expect } from "vitest";
import * as fs from "fs";
import * as path from "path";
import de from "../i18n/de.json";
import en from "../i18n/en.json";

const ROOT = path.resolve(__dirname, "../../..");
const read = (p: string) => fs.readFileSync(path.join(ROOT, p), "utf-8");

/** "F2/Doppelklick: Umbenennen" -> ["F2", "Doppelklick"] */
function hintKeys(hints: Record<string, string>): string[] {
  return Object.values(hints).flatMap((h) => h.split(":")[0].split("/").map((k) => k.trim()));
}

/** Abschnitt ab der Ueberschrift bis zur naechsten Ueberschrift derselben Ebene */
function section(md: string, heading: RegExp): string {
  const lines = md.split(/\r?\n/);
  const start = lines.findIndex((l) => heading.test(l));
  expect(start, String(heading)).toBeGreaterThanOrEqual(0);
  const level = /^#+/.exec(lines[start])![0].length;
  const end = lines.findIndex((l, i) => i > start && new RegExp(`^#{1,${level}} `).test(l));
  return lines.slice(start, end < 0 ? undefined : end).join("\n");
}

const missing = (text: string, keys: string[]) => keys.filter((k) => !text.includes(`**${k}**`));

describe("Tastenkuerzel in der Dokumentation", () => {
  const deKeys = [...hintKeys(de.categoryTree.keyboardHelp), "F1", "Strg+K"];
  const enKeys = [...hintKeys(en.categoryTree.keyboardHelp), "F1", "Ctrl+K"];

  it("Handbuch (Deutsch) Kapitel 14 nennt alle Kuerzel der Oberflaeche", () => {
    const text = section(read("frontend/src/docs/handbuch.md"), /^## 14\. /);
    expect(missing(text, deKeys)).toEqual([]);
  });

  it("Handbuch (Englisch) Kapitel 14 nennt alle Kuerzel der Oberflaeche", () => {
    const text = section(read("frontend/src/docs/handbuch.en.md"), /^## 14\. /);
    expect(missing(text, enKeys)).toEqual([]);
  });

  it("QUICKSTART.md nennt alle Kuerzel der Oberflaeche", () => {
    const text = section(read("QUICKSTART.md"), /^## Tastenk/);
    expect(missing(text, deKeys)).toEqual([]);
  });
});
