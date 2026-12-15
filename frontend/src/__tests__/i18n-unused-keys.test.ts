// Keine toten Uebersetzungen: jeder Schluessel in de.json/en.json wird im Code verwendet.
// Dynamisch gebaute Schluessel (z. B. t(`reviews.criteria.${key}.label`)) gelten als verwendet,
// wenn ein Template-Literal mit passendem festen Textanteil im Code steht.
import { describe, it, expect } from "vitest";
import * as fs from "fs";
import * as path from "path";
import de from "../i18n/de.json";
import en from "../i18n/en.json";

const SRC = path.resolve(__dirname, "..");

function leaves(node: Record<string, unknown>, prefix = ""): string[] {
  return Object.entries(node).flatMap(([k, v]) =>
    v && typeof v === "object" ? leaves(v as Record<string, unknown>, `${prefix}${k}.`) : [`${prefix}${k}`]);
}

function sources(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const full = path.join(dir, e.name);
    if (e.isDirectory()) return sources(full);
    return /\.(ts|tsx)$/.test(e.name) && e.name !== "i18n-unused-keys.test.ts" ? [fs.readFileSync(full, "utf-8")] : [];
  });
}

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

describe("i18n", () => {
  it("enthaelt keine ungenutzten Schluessel", () => {
    const code = sources(SRC).join("\n");
    const dynamic: RegExp[] = [];
    for (const m of code.matchAll(/`([^`]*\$\{[^`]*)`/g)) {
      const parts = m[1].split(/\$\{[^}]*\}/);
      if (!parts.some((p) => p.includes(".")) || !parts.some((p) => /[A-Za-z]{2,}/.test(p))) continue;
      if (!/^[A-Za-z0-9_.]*$/.test(parts.join(""))) continue;
      dynamic.push(new RegExp(`^${parts.map(escape).join(".+")}$`));
    }
    for (const m of code.matchAll(/["']([A-Za-z0-9_.]+\.)["']\s*\+/g)) dynamic.push(new RegExp(`^${escape(m[1])}.+$`));
    const keys = [...new Set([...leaves(de), ...leaves(en)])];
    const unused = keys.filter((k) => {
      const base = k.replace(/_(zero|one|two|few|many|other)$/, "");
      const literal = new RegExp(`["'\`](${escape(base)}|${escape(k)})["'\`]`);
      return !literal.test(code) && !dynamic.some((r) => r.test(k) || r.test(base));
    });
    expect(unused).toEqual([]);
  });
});
