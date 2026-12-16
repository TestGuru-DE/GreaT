// Barrierefreiheit im Quelltext (WCAG 1.3.1, 2.4.7, 4.1.2):
// - jedes sichtbare <label> ist mit seinem Feld verknuepft (htmlFor oder umschliessend)
// - jede Tabellenkopfzelle <th> hat scope (col/row)
// - kein Fokus-Ring wird entfernt, ohne Ersatz (focus:ring / focus-visible:ring)
import { describe, it, expect } from "vitest";
import * as fs from "fs";
import * as path from "path";

const SRC = path.resolve(__dirname, "..");

function tsxFiles(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) return entry.name === "__tests__" ? [] : tsxFiles(full);
    return entry.name.endsWith(".tsx") && !entry.name.includes(".test.") ? [full] : [];
  });
}

const files = tsxFiles(SRC).map((f) => ({ name: path.relative(SRC, f), text: fs.readFileSync(f, "utf-8").replace(/\r\n/g, "\n") }));

describe("Barrierefreie Struktur im Quelltext", () => {
  it("Labels sind mit ihrem Feld verknuepft", () => {
    const hits: string[] = [];
    for (const { name, text } of files) {
      const lines = text.split("\n");
      lines.forEach((line, i) => {
        if (/<label(?![^>]*htmlFor)[^>]*>.*<\/label>\s*$/.test(line) && /^\s*<(input|select|textarea)\b/.test(lines[i + 1] ?? "")) {
          hits.push(`${name}:${i + 1}`);
        }
      });
    }
    expect(hits).toEqual([]);
  });

  it("Tabellenkoepfe haben scope", () => {
    const hits: string[] = [];
    for (const { name, text } of files) {
      for (const m of text.matchAll(/<th\b[^>]*>/g)) {
        if (!/\bscope=/.test(m[0])) hits.push(`${name}: ${m[0].slice(0, 60)}`);
      }
    }
    expect(hits).toEqual([]);
  });

  it("Fokus-Umriss wird nur mit sichtbarem Ersatz entfernt", () => {
    const hits: string[] = [];
    for (const { name, text } of files) {
      for (const m of text.matchAll(/className=("[^"]*"|\{[^}]*\})/g)) {
        const cls = m[1];
        if (/(^|[\s"`])(focus:)?outline-none\b/.test(cls) && !/focus(-visible|-within)?:ring|focus-visible:outline/.test(cls)) {
          hits.push(`${name}: ${cls.slice(0, 80)}`);
        }
      }
    }
    expect(hits).toEqual([]);
  });
});
