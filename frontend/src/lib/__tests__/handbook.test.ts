// Handbuch (Deutsch und Englisch): Anker, Kapitelnavigation und Querverweise muessen zum
// Inhalt passen – in der Anwendung (Hilfe) und in der Ansicht auf GitHub.
import { describe, it, expect } from "vitest";
import * as fs from "fs";
import * as path from "path";
import { headingSlug, handbookChapters, markdownHeadings } from "../headingSlug";

const DOCS = path.resolve(__dirname, "../../docs");
const HANDBOOKS = {
  de: fs.readFileSync(path.join(DOCS, "handbuch.md"), "utf-8"),
  en: fs.readFileSync(path.join(DOCS, "handbuch.en.md"), "utf-8"),
};

describe("headingSlug", () => {
  it("bildet Anker wie GitHub (Satzzeichen weg, jedes Leerzeichen ein Bindestrich)", () => {
    expect(headingSlug("3. Kategorien & Werte")).toBe("3-kategorien--werte");
    expect(headingSlug("16. Haeufige Fragen (FAQ)")).toBe("16-haeufige-fragen-faq");
    expect(headingSlug("11.1 Überblick und Ablauf")).toBe("111-überblick-und-ablauf");
    expect(headingSlug("4.8 Don't Care (—)")).toBe("48-dont-care-");
  });
});

describe.each(Object.entries(HANDBOOKS))("Handbuch %s", (_lang, md) => {
  const slugs = markdownHeadings(md).map((h) => headingSlug(h.text));

  it("Anker der Ueberschriften sind eindeutig", () => {
    const dupes = slugs.filter((s, i) => slugs.indexOf(s) !== i);
    expect(dupes).toEqual([]);
  });

  it("alle Links auf Anker (#...) fuehren zu einer Ueberschrift", () => {
    const targets = [...md.matchAll(/\]\(#([^)]+)\)/g)].map((m) => decodeURIComponent(m[1]));
    expect(targets.length).toBeGreaterThan(0);
    expect(targets.filter((t) => !slugs.includes(t))).toEqual([]);
  });

  it("die Kapitelnavigation enthaelt jedes Hauptkapitel mit gueltigem Anker", () => {
    const chapters = handbookChapters(md);
    const numbered = md.split(/\r?\n/).filter((l) => /^## \d+\. /.test(l));
    expect(chapters.length).toBe(numbered.length);
    expect(chapters.length).toBeGreaterThanOrEqual(17);
    chapters.forEach((c, i) => {
      expect(c.number).toBe(i + 1);
      expect(slugs).toContain(c.id);
    });
  });

  it("Querverweise auf Kapitel und Abschnitte zeigen auf vorhandene Nummern", () => {
    const numbers = new Set(
      markdownHeadings(md)
        .map((h) => /^(\d+(?:\.\d+)*)\.?\s/.exec(h.text)?.[1])
        .filter((n): n is string => !!n),
    );
    const refs = [
      ...md.matchAll(/(?:Kapitel|Kap\.|Abschnitt|Chapter|chapter|Section|section|siehe|see|in)\s+(\d{1,2}(?:\.\d{1,2})?)(?![\d.]\d)/g),
      ...md.matchAll(/\((\d{1,2}\.\d{1,2})\)/g),
    ].map((m) => m[1]);
    expect(refs.length).toBeGreaterThan(0);
    expect([...new Set(refs.filter((r) => !numbers.has(r)))]).toEqual([]);
  });

  it("enthaelt keinen Zeichensalat aus falscher Kodierung", () => {
    expect(md).not.toMatch(/�|â€|â†|Ã[¤¶¼„–œŸ]/);
  });
});
