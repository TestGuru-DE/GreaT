// Anker und Kapitelliste fuer das Handbuch.
// Die Anker entsprechen denen von GitHub, damit Links im Handbuch in der Anwendung (Hilfe)
// und in der Ansicht auf GitHub gleichermassen funktionieren.

export interface MarkdownHeading {
  level: number;
  text: string;
}

export interface HandbookChapter {
  /** Kapitelnummer aus der Ueberschrift ("## 12. Reviews" -> 12) */
  number: number;
  /** Anker der Ueberschrift */
  id: string;
  /** Ueberschrift ohne Markdown-Auszeichnung */
  title: string;
}

/** Anker wie bei GitHub: Kleinschreibung, Satzzeichen entfernen, jedes Leerzeichen wird ein Bindestrich. */
export function headingSlug(text: string): string {
  return text
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{M}\p{N}\p{Pc} -]/gu, "")
    .replace(/ /g, "-");
}

/** Sichtbarer Text einer Markdown-Ueberschrift (ohne Links, Hervorhebung und Code-Zeichen). */
function plainHeadingText(raw: string): string {
  return raw
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/[*`]/g, "")
    .trim();
}

/** Alle Ueberschriften ausserhalb von Codebloecken. */
export function markdownHeadings(markdown: string): MarkdownHeading[] {
  const headings: MarkdownHeading[] = [];
  let inCode = false;
  for (const line of markdown.split(/\r?\n/)) {
    if (/^\s*```/.test(line)) {
      inCode = !inCode;
      continue;
    }
    if (inCode) continue;
    const m = /^(#{1,6})\s+(.*?)\s*#*\s*$/.exec(line);
    if (m) headings.push({ level: m[1].length, text: plainHeadingText(m[2]) });
  }
  return headings;
}

/** Nummerierte Hauptkapitel ("## 3. Kategorien & Werte") fuer die Kapitelnavigation. */
export function handbookChapters(markdown: string): HandbookChapter[] {
  return markdownHeadings(markdown)
    .filter((h) => h.level === 2)
    .map((h) => ({ h, m: /^(\d+)\.\s+/.exec(h.text) }))
    .filter((x): x is { h: MarkdownHeading; m: RegExpExecArray } => x.m !== null)
    .map(({ h, m }) => ({ number: Number(m[1]), id: headingSlug(h.text), title: h.text }));
}
