// Verzögerte Aktionen (z. B. Hinweis ausblenden) laufen nach dem Schließen der Komponente nicht mehr.
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook } from "@testing-library/react";
import { useTimeout } from "../useTimeout";

describe("useTimeout", () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  it("führt die Aktion nach der Wartezeit aus", () => {
    const fn = vi.fn();
    const { result } = renderHook(() => useTimeout());
    result.current(fn, 1000);
    vi.advanceTimersByTime(999);
    expect(fn).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1);
    expect(fn).toHaveBeenCalledTimes(1);
  });

  it("ersetzt eine noch offene Aktion", () => {
    const first = vi.fn();
    const second = vi.fn();
    const { result } = renderHook(() => useTimeout());
    result.current(first, 1000);
    result.current(second, 1000);
    vi.advanceTimersByTime(1000);
    expect(first).not.toHaveBeenCalled();
    expect(second).toHaveBeenCalledTimes(1);
  });

  it("verwirft die Aktion beim Entfernen der Komponente", () => {
    const fn = vi.fn();
    const { result, unmount } = renderHook(() => useTimeout());
    result.current(fn, 1000);
    unmount();
    vi.advanceTimersByTime(2000);
    expect(fn).not.toHaveBeenCalled();
  });

  it("liefert über Renderings dieselbe Funktion", () => {
    const { result, rerender } = renderHook(() => useTimeout());
    const first = result.current;
    rerender();
    expect(result.current).toBe(first);
  });
});
