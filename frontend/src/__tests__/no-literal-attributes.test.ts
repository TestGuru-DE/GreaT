// Ergaenzung zu no-literal-strings.test.ts: Der dortige Test erkennt Text nur zwischen > und <
// auf derselben Zeile. Hier werden zusaetzlich geprueft:
// - Attribute, die Nutzer sehen oder hoeren: placeholder, title, aria-label, alt
// - Textknoten, die allein auf einer Zeile stehen (mehrzeiliges JSX)
// - Texte in Bedingungsausdruecken (cond ? "Text" : "Text"), z. B. in Knoepfen und Statusspalten
// Erlaubt sind Fachbegriffe und Formatnamen, die in allen Sprachen gleich sind.
import { describe, it, expect } from "vitest";
import * as fs from "fs";
import * as path from "path";

const SRC = path.resolve(__dirname, "..");
const ALLOWED = new Set(["CSV", "JSON", "Excel", "Markdown", "PNG", "SVG", "DE", "EN", "YAML", "XLSX", "API-Docs"]);
const ATTRIBUTE = /\b(placeholder|title|aria-label|alt)="([^"{}]*[A-Za-zÄÖÜäöü][^"{}]*)"/g;
const TEXT_LINE = /^\s*[^\s{}<>/*"'`][^{}<>;=()"'`]*$/;
// Satzartiger Text (Grossbuchstabe + Kleinbuchstaben) als Ergebnis eines ?:-Ausdrucks
// (Leerzeichen vor ":" unterscheidet ihn von Objektwerten wie label: "...")
const TERNARY_TEXT = /(?:\?|\s:)\s*"([A-ZÄÖÜ][a-zäöüß]+(?:[ -][^"]*)?)"/g;

function tsxFiles(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) return entry.name === "__tests__" ? [] : tsxFiles(full);
    return entry.name.endsWith(".tsx") && !entry.name.includes(".test.") ? [full] : [];
  });
}

describe("Keine fest codierten Texte in Attributen und mehrzeiligem JSX", () => {
  it("alle sichtbaren Texte kommen aus den Uebersetzungen", () => {
    const hits: string[] = [];
    for (const file of tsxFiles(SRC)) {
      const lines = fs.readFileSync(file, "utf-8").split("\n");
      lines.forEach((line, index) => {
        const where = `${path.relative(SRC, file)}:${index + 1}`;
        for (const match of line.matchAll(ATTRIBUTE)) {
          if (!ALLOWED.has(match[2].trim())) hits.push(`${where} ${match[0]}`);
        }
        if (!/^\s*(\/\/|\*|import\b)/.test(line) && !/console\.(log|warn|error)|\btr\(|defaultValue/.test(line)) {
          for (const match of line.matchAll(TERNARY_TEXT)) {
            if (!ALLOWED.has(match[1])) hits.push(`${where} ${match[0].trim()}`);
          }
        }
        const previous = [...lines.slice(0, index)].reverse().find((l) => l.trim())?.trim() ?? "";
        const text = line.trim();
        if (
          TEXT_LINE.test(line) &&
          previous.endsWith(">") &&
          !previous.startsWith("//") &&
          /[A-Za-zÄÖÜäöü]{2,}/.test(text) &&
          !ALLOWED.has(text) &&
          !/^(import|export|return|case|default)\b/.test(text)
        ) {
          hits.push(`${where} ${text}`);
        }
      });
    }
    expect(hits).toEqual([]);
  });
});
