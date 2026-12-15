// Dateidownloads laufen über lib/classificationTreeExport.downloadBlob (ein Weg, gleiches Aufräumen).
import { describe, it, expect } from "vitest";
import * as fs from "fs";
import * as path from "path";

const SRC = path.resolve(__dirname, "..");
const ALLOWED = new Set([path.join("lib", "classificationTreeExport.ts")]);

function files(dir: string): string[] {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const full = path.join(dir, e.name);
    if (e.isDirectory()) return e.name === "__tests__" ? [] : files(full);
    return /\.(ts|tsx)$/.test(e.name) ? [full] : [];
  });
}

describe("Blob-Download", () => {
  it("erzeugt Objekt-URLs nur in downloadBlob", () => {
    const offenders = files(SRC)
      .filter((f) => !ALLOWED.has(path.relative(SRC, f)))
      .filter((f) => fs.readFileSync(f, "utf-8").includes("URL.createObjectURL"))
      .map((f) => path.relative(SRC, f));
    expect(offenders).toEqual([]);
  });
});
