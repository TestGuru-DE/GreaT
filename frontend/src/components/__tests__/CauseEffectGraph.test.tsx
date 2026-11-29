// REQ-5018: Ursache-Wirkungs-Graph aus dem Zustand der Entscheidungstabelle.
import "../../i18n";
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, within } from "@testing-library/react";
import CauseEffectGraph from "../CauseEffectGraph";
import { useDecisionTableStore } from "../../store/decisionTableStore";
import i18n from "../../i18n";

const causes = [
  { id: 1, name: "Standardversand", values: ["Y", "N"] },
  { id: 2, name: "Expressversand", values: ["Y", "N"] },
  { id: 3, name: "Lieferung an Packstation mit sehr langem Namen", values: ["Y", "N"] },
];
const effects = [
  { id: 10, name: "Versandkosten berechnen" },
  { id: 11, name: "Expresszuschlag berechnen" },
];
// Versandkosten = Standard ODER Express, Expresszuschlag = Express
const rules = [
  { id: 1, causes: { 1: "Y", 2: "N", 3: "Y" }, effects: { 10: "X", 11: null } },
  { id: 2, causes: { 1: "Y", 2: "N", 3: "N" }, effects: { 10: "X", 11: null } },
  { id: 3, causes: { 1: "N", 2: "Y", 3: "N" }, effects: { 10: "X", 11: "X" } },
  { id: 4, causes: { 1: "N", 2: "N", 3: "N" }, effects: { 10: null, 11: null } },
];

function setStore(state: Partial<ReturnType<typeof useDecisionTableStore.getState>>) {
  useDecisionTableStore.setState({
    projectId: 7, causes, effects, rules, constraints: [], ...state,
  } as never);
}

beforeEach(async () => {
  await i18n.changeLanguage("de");
  setStore({});
});

describe("CauseEffectGraph", () => {
  it("zeigt Ueberschrift und Erklaerung", () => {
    render(<CauseEffectGraph projectId={7} />);
    expect(screen.getByRole("heading", { name: "Ursache-Wirkungs-Graph" })).toBeInTheDocument();
    expect(screen.getByText(/Ein Pfeil führt von einer Ursache zu einer Wirkung/)).toBeInTheDocument();
  });

  it("zeigt Ursachen und Wirkungen mit vollem Namen als Tooltip", () => {
    render(<CauseEffectGraph projectId={7} />);
    expect(screen.getAllByTestId("ceg-cause")).toHaveLength(3);
    expect(screen.getAllByTestId("ceg-effect")).toHaveLength(2);
    const long = screen.getAllByTestId("ceg-cause")[2];
    expect(long.querySelector("title")?.textContent).toBe("Ursache: Lieferung an Packstation mit sehr langem Namen");
    expect(long.querySelector("text")?.textContent).toMatch(/…$/);
  });

  it("zeichnet Pfeile von den bestimmenden Ursachen zu den Wirkungen", () => {
    render(<CauseEffectGraph projectId={7} />);
    // Versandkosten: Standard + Express (2 Pfeile), Expresszuschlag: Express (1 Pfeil); Packstation bestimmt nichts
    expect(screen.getAllByTestId("ceg-determines")).toHaveLength(3);
  });

  it("weist auf fehlende Wirkungen hin und zeichnet dann keine Pfeile", () => {
    setStore({ rules: rules.map((r) => ({ ...r, effects: { 10: null, 11: null } })) });
    render(<CauseEffectGraph projectId={7} />);
    expect(screen.getByText(/Noch keine Wirkungen eingetragen/)).toBeInTheDocument();
    expect(screen.queryAllByTestId("ceg-determines")).toHaveLength(0);
  });

  it("zeigt jeden Constraint als Kreis mit Erklaerung im Tooltip", () => {
    setStore({
      constraints: [
        { id: 1, type: "O", targets: [1, 2], description: "Genau eine Versandart" },
        { id: 2, type: "R", targets: { from: 3, to: 1 } },
        { id: 3, type: "M", targets: { from: 11, to: 10 } },
      ],
    });
    render(<CauseEffectGraph projectId={7} />);
    const o = screen.getByTestId("ceg-constraint-O");
    expect(o.querySelector("title")?.textContent).toBe("O: genau eine – Genau eine Versandart");
    expect(o.querySelectorAll("line")).toHaveLength(2);
    expect(screen.getByTestId("ceg-constraint-R").querySelector("line[marker-end]")).not.toBeNull();
    expect(screen.getByTestId("ceg-constraint-M").querySelectorAll("line[stroke-dasharray]")).toHaveLength(2);
    expect(screen.queryByText(/Keine Constraints angelegt/)).not.toBeInTheDocument();
  });

  it("erklaert die Constraint-Typen in der Legende", () => {
    render(<CauseEffectGraph projectId={7} />);
    const legend = screen.getAllByRole("list").at(-1)!;
    for (const text of ["E: höchstens eine", "O: genau eine", "I: mindestens eine", "R: erfordert", "M: maskiert", "bestimmt"]) {
      expect(within(legend).getByText(text)).toBeInTheDocument();
    }
  });

  it("ist auf Englisch uebersetzt", async () => {
    await i18n.changeLanguage("en");
    render(<CauseEffectGraph projectId={7} />);
    expect(screen.getByRole("heading", { name: "Cause-effect graph" })).toBeInTheDocument();
    expect(screen.getByText("E: at most one")).toBeInTheDocument();
  });

  it("zeigt keine Daten eines anderen Projekts", () => {
    render(<CauseEffectGraph projectId={8} />);
    expect(screen.getByText("Keine Ursache/Wirkung für den Graphen")).toBeInTheDocument();
  });
});
