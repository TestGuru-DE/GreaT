// Nur die neueste Antwort zaehlt; Abfragen ueberlappen nicht; nach dem Aushaengen keine Updates.
import { describe, it, expect, vi, afterEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useLatestRequest, usePolling } from "../useLatestRequest";

function deferred<T>() {
  let resolve!: (v: T) => void;
  const promise = new Promise<T>((r) => { resolve = r; });
  return { promise, resolve };
}

afterEach(() => vi.useRealTimers());

describe("useLatestRequest", () => {
  it("verwirft eine aeltere Antwort, die nach der neueren eintrifft", async () => {
    const { result } = renderHook(() => useLatestRequest());
    const ok = vi.fn();
    const a = deferred<string>(), b = deferred<string>();
    act(() => { result.current(a.promise, ok); result.current(b.promise, ok); });
    await act(async () => { b.resolve("neu"); await b.promise; });
    await act(async () => { a.resolve("alt"); await a.promise; });
    expect(ok.mock.calls).toEqual([["neu"]]);
  });

  it("ruft nach dem Aushaengen nichts mehr auf", async () => {
    const { result, unmount } = renderHook(() => useLatestRequest());
    const ok = vi.fn(), fail = vi.fn();
    const a = deferred<string>();
    act(() => { result.current(a.promise, ok, fail); });
    unmount();
    await act(async () => { a.resolve("x"); await a.promise; });
    expect(ok).not.toHaveBeenCalled();
  });
});

describe("usePolling", () => {
  it("startet die naechste Abfrage erst, wenn die vorige fertig ist", async () => {
    vi.useFakeTimers();
    const pending: Array<ReturnType<typeof deferred<void>>> = [];
    const fn = vi.fn(() => { const d = deferred<void>(); pending.push(d); return d.promise; });
    renderHook(() => usePolling(true, 1000, fn));
    await act(async () => { vi.advanceTimersByTime(5000); });
    expect(fn).toHaveBeenCalledTimes(1); // erste Abfrage haengt noch
    await act(async () => { pending[0].resolve(); await pending[0].promise; });
    await act(async () => { vi.advanceTimersByTime(1000); });
    expect(fn).toHaveBeenCalledTimes(2);
  });

  it("hoert auf, wenn nicht mehr aktiv", async () => {
    vi.useFakeTimers();
    const fn = vi.fn(() => Promise.resolve());
    const { rerender } = renderHook(({ on }) => usePolling(on, 1000, fn), { initialProps: { on: true } });
    await act(async () => { vi.advanceTimersByTime(1000); });
    expect(fn).toHaveBeenCalledTimes(1);
    rerender({ on: false });
    await act(async () => { vi.advanceTimersByTime(5000); });
    expect(fn).toHaveBeenCalledTimes(1);
  });
});
