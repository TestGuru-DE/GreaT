// Tastenkuerzel mit Alt (z. B. Alt+N: neue Kategorie) werden erkannt und loesen nicht
// zusaetzlich das Kuerzel ohne Alt aus.
import { renderHook } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { useKeyboardShortcuts } from "../useKeyboardShortcuts";

describe("useKeyboardShortcuts", () => {
  it("erkennt Alt+N", () => {
    const altN = vi.fn();
    const n = vi.fn();
    renderHook(() => useKeyboardShortcuts({ "alt+n": altN, n }));
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "n", altKey: true }));
    expect(altN).toHaveBeenCalledTimes(1);
    expect(n).not.toHaveBeenCalled();
  });

  it("einfache Tasten bleiben ohne Alt wirksam", () => {
    const d = vi.fn();
    renderHook(() => useKeyboardShortcuts({ d }));
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "d" }));
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "d", altKey: true }));
    expect(d).toHaveBeenCalledTimes(1);
  });
});
