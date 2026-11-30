// Strg+Z/Strg+Y: im Kategoriebaum Rueckgaengig fuer das Modell, beim Tippen in einem Feld aber fuer den Text.
// Regression: Strg+Z in einem Eingabefeld machte die letzte Modellaenderung auf dem Server rueckgaengig.
import "../../i18n";
import { describe, it, expect, vi } from "vitest";
import { render, fireEvent } from "@testing-library/react";
import UndoRedoToolbar from "../ui/UndoRedoToolbar";

function setup() {
  const onUndo = vi.fn();
  const onRedo = vi.fn();
  render(
    <div>
      <UndoRedoToolbar canUndo canRedo onUndo={onUndo} onRedo={onRedo} />
      <input data-testid="feld" />
      <textarea data-testid="text" />
    </div>,
  );
  return { onUndo, onRedo };
}

describe("Undo/Redo-Kuerzel", () => {
  it("wirkt ausserhalb von Eingabefeldern auf das Modell", () => {
    const { onUndo, onRedo } = setup();
    fireEvent.keyDown(document.body, { key: "z", ctrlKey: true });
    fireEvent.keyDown(document.body, { key: "y", ctrlKey: true });
    fireEvent.keyDown(document.body, { key: "Z", ctrlKey: true, shiftKey: true });
    expect(onUndo).toHaveBeenCalledTimes(1);
    expect(onRedo).toHaveBeenCalledTimes(2);
  });

  it("laesst Strg+Z/Strg+Y in Eingabefeldern dem Text", () => {
    const { onUndo, onRedo } = setup();
    for (const id of ["feld", "text"]) {
      const el = document.querySelector(`[data-testid=${id}]`) as HTMLElement;
      const event = new KeyboardEvent("keydown", { key: "z", ctrlKey: true, bubbles: true, cancelable: true });
      el.dispatchEvent(event);
      expect(event.defaultPrevented).toBe(false);
      fireEvent.keyDown(el, { key: "y", ctrlKey: true });
    }
    expect(onUndo).not.toHaveBeenCalled();
    expect(onRedo).not.toHaveBeenCalled();
  });
});
