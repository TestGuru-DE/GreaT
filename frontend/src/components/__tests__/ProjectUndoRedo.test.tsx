// Knöpfe Rückgängig/Wiederholen in der Projekt-Kopfzeile und Tastenkürzel
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import ProjectUndoRedo from "../ProjectUndoRedo";
import { useProjectHistory } from "../../store/projectHistoryStore";
import i18n from "../../i18n";

describe("ProjectUndoRedo", () => {
  beforeEach(async () => {
    await i18n.changeLanguage("de");
    useProjectHistory.setState({ projectId: null });
  });

  it("ist ohne Änderungen gesperrt und nennt danach die nächste Rücknahme", () => {
    render(<ProjectUndoRedo projectId={3} />);
    const undo = screen.getByRole("button", { name: "Rückgängig (Strg+Z)" });
    expect(undo).toBeDisabled();
    const run = vi.fn(async () => {});
    act(() => { useProjectHistory.getState().push({ label: "deleteRule", undo: run, redo: run }); });
    expect(undo).not.toBeDisabled();
    expect(undo).toHaveAttribute("title", "Rückgängig: Regel gelöscht (Strg+Z)");
  });

  it("Strg+Z nimmt zurück, außer in Eingabefeldern oder wenn eine Ansicht es schon behandelt hat", async () => {
    render(<><ProjectUndoRedo projectId={3} /><input data-testid="feld" /></>);
    const undo = vi.fn(async () => {});
    act(() => { useProjectHistory.getState().push({ label: "createRule", undo, redo: undo }); });
    fireEvent.keyDown(screen.getByTestId("feld"), { key: "z", ctrlKey: true });
    expect(undo).not.toHaveBeenCalled();
    const handled = new KeyboardEvent("keydown", { key: "z", ctrlKey: true, cancelable: true });
    handled.preventDefault();
    window.dispatchEvent(handled);
    expect(undo).not.toHaveBeenCalled();
    fireEvent.keyDown(window, { key: "z", ctrlKey: true });
    await waitFor(() => expect(undo).toHaveBeenCalledTimes(1));
  });

  it("leert die Historie beim Wechsel in ein anderes Projekt", () => {
    const { rerender } = render(<ProjectUndoRedo projectId={3} />);
    const run = vi.fn(async () => {});
    useProjectHistory.getState().push({ label: "createRule", undo: run, redo: run });
    rerender(<ProjectUndoRedo projectId={4} />);
    expect(useProjectHistory.getState().canUndo).toBe(false);
  });
});
