// Code-Pflege: keine ungenutzten Parameter, keine doppelten Typen, typisierte API-Aufrufe.
import { describe, it, expect, vi } from "vitest";
import * as fs from "fs";
import * as path from "path";
import { builderToAST } from "../components/ConstraintBuilder";
import { coverageApi } from "../api/client";

vi.mock("../i18n", () => ({ default: { language: "de" } }));

const SRC = path.resolve(__dirname, "..");
const read = (rel: string) => fs.readFileSync(path.join(SRC, rel), "utf-8");

describe("Code-Pflege", () => {
  it("builderToAST braucht keine Werteliste", () => {
    expect(builderToAST.length).toBe(1);
  });

  it("getHeatmap hat keinen ungenutzten Optionen-Parameter", () => {
    expect(coverageApi.getHeatmap.length).toBe(3);
  });

  it("Prüfergebnis-Typen der Entscheidungstabelle gibt es nur einmal", () => {
    const store = read("store/decisionTableStore.ts");
    for (const name of ["DecisionTableChecksum", "DecisionTableContradiction", "DecisionTableGap"]) {
      expect(store).not.toMatch(new RegExp(`interface\\s+${name}\\b`));
    }
  });

  it("API-Token-Aufrufe sind typisiert", () => {
    const source = read("api/apiTokensApi.ts");
    expect(source).toMatch(/client\.get<ApiToken\[\]>/);
    expect(source).toMatch(/client\.post<CreateTokenResponse>/);
  });
});
