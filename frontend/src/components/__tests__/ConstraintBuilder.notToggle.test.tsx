// NICHT im Bedingungs-Editor ist ein Umschalter: ein zweiter Klick hebt die Negation wieder auf.
// Gilt oben in der Bedingung und innerhalb einer Gruppe (gemeinsamer Listen-Editor).
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import "../../i18n";
import i18n from "i18next";
import { ConditionBuilder } from "../ConstraintBuilder";
import type { BuilderNode } from "../ConstraintBuilder";
import type { Category, Value } from "../../types";

const categories = [{ id: 1, name: "Farbe" }] as unknown as Category[];
const catValues = { 1: [{ id: 11, value: "rot" }, { id: 12, value: "blau" }] } as unknown as Record<number, Value[]>;
const atom: BuilderNode = { _type: "atom", op: "eq", category_id: 1, value_id: 11, value_ids: [] };

function notButton() {
  return screen.getByRole("button", { name: i18n.t("constraintBuilder.not") });
}

describe("ConditionBuilder NICHT-Umschalter", () => {
  it("negiert eine Bedingung", () => {
    const onChange = vi.fn();
    render(<ConditionBuilder nodes={[atom]} categories={categories} catValues={catValues} onChange={onChange} label="B" />);
    fireEvent.click(notButton());
    expect(onChange).toHaveBeenCalledWith([{ _type: "not", child: atom }]);
  });

  it("hebt die Negation oben in der Bedingung wieder auf", () => {
    const onChange = vi.fn();
    render(<ConditionBuilder nodes={[{ _type: "not", child: atom }]} categories={categories} catValues={catValues}
      onChange={onChange} label="B" />);
    fireEvent.click(notButton());
    expect(onChange).toHaveBeenCalledWith([atom]);
  });

  it("hebt die Negation innerhalb einer Gruppe wieder auf", () => {
    const onChange = vi.fn();
    const group: BuilderNode = { _type: "group", op: "or", children: [{ _type: "not", child: atom }] };
    render(<ConditionBuilder nodes={[group]} categories={categories} catValues={catValues} onChange={onChange} label="B" />);
    fireEvent.click(notButton());
    expect(onChange).toHaveBeenCalledWith([{ _type: "group", op: "or", children: [atom] }]);
  });

  it("behält beim Entfernen die übrigen Einträge in Reihenfolge", () => {
    const onChange = vi.fn();
    const second: BuilderNode = { ...atom, value_id: 12 } as BuilderNode;
    render(<ConditionBuilder nodes={[atom, second]} categories={categories} catValues={catValues} onChange={onChange} label="B" />);
    fireEvent.click(screen.getAllByRole("button", { name: i18n.t("common.delete") })[0]);
    expect(onChange).toHaveBeenCalledWith([second]);
  });
});
