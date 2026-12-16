// Vorschau der Grenzwertanalyse kommt vom Backend (eine Berechnung für Vorschau und Übernahme).
import "../../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { ApiError } from "../../../api/ApiError";
import type { BVAExtendedRequest } from "../../../api/bva";

const preview = vi.fn();
vi.mock("../../../api/bva", () => ({
  bvaApi: { preview: (...a: unknown[]) => preview(...a) },
}));

import { useBvaPreview } from "../useBvaPreview";

const request = (min: string, max: string): BVAExtendedRequest => ({
  type: "number",
  points: 2,
  ranges: [{ min_val: min, max_val: max, allowed: true }],
  options: {},
});

const response = {
  category_id: 3,
  values: [
    { value: "9", is_error: true, vtype: "number", label: "min-1", kind: "outside", source_range: "10-20 (erlaubt)" },
    { value: "10", is_error: false, vtype: "number", label: "min", kind: "boundary", source_range: "10-20 (erlaubt)" },
  ],
};

describe("useBvaPreview", () => {
  beforeEach(() => {
    preview.mockReset();
    preview.mockResolvedValue(response);
  });

  it("fragt ohne Eingabe nichts ab", async () => {
    const { result } = renderHook(() => useBvaPreview(3, null, 0));
    await new Promise((r) => setTimeout(r, 20));
    expect(preview).not.toHaveBeenCalled();
    expect(result.current).toMatchObject({ points: [], errors: [], loading: false, ready: false });
  });

  it("liefert die Punkte des Backends mit Lage, Bereich und Fehlerwert", async () => {
    const { result } = renderHook(() => useBvaPreview(3, request("10", "20"), 0));
    expect(result.current.loading).toBe(true);
    await waitFor(() => expect(result.current.ready).toBe(true));
    expect(preview).toHaveBeenCalledWith(3, request("10", "20"), expect.any(AbortSignal));
    expect(result.current.points).toEqual([
      { value: "9", type: "outside", label: "min-1", sourceRange: "10-20 (erlaubt)", isError: true },
      { value: "10", type: "boundary", label: "min", sourceRange: "10-20 (erlaubt)", isError: false },
    ]);
    expect(result.current.loading).toBe(false);
  });

  it("entprellt Eingaben: nur die letzte Eingabe wird abgefragt", async () => {
    const { result, rerender } = renderHook(({ req }) => useBvaPreview(3, req, 30), {
      initialProps: { req: request("1", "") },
    });
    rerender({ req: request("10", "") });
    rerender({ req: request("10", "2") });
    rerender({ req: request("10", "20") });
    await waitFor(() => expect(result.current.ready).toBe(true));
    expect(preview).toHaveBeenCalledTimes(1);
    expect(preview.mock.calls[0][1]).toEqual(request("10", "20"));
  });

  it("veraltetes Ergebnis gilt nach einer Änderung nicht mehr als bereit", async () => {
    const { result, rerender } = renderHook(({ req }) => useBvaPreview(3, req, 0), {
      initialProps: { req: request("10", "20") },
    });
    await waitFor(() => expect(result.current.ready).toBe(true));
    rerender({ req: request("10", "30") });
    expect(result.current.ready).toBe(false);
    expect(result.current.loading).toBe(true);
    await waitFor(() => expect(result.current.ready).toBe(true));
  });

  it("übersetzt Fehlercodes und nennt den Bereich", async () => {
    preview.mockRejectedValue(new ApiError(400, {
      code: "bva_min_greater_max", detail: "Min ist größer als Max: 9 > 3", params: { range: 2 },
    }, "bva_min_greater_max"));
    const { result } = renderHook(() => useBvaPreview(3, request("9", "3"), 0));
    await waitFor(() => expect(result.current.errors).toEqual(["Bereich 2: Minimum ist größer als Maximum"]));
    expect(result.current.errorCode).toBe("bva_min_greater_max");
    expect(result.current.ready).toBe(false);
    expect(result.current.points).toEqual([]);
  });

  it("zeigt bei unbekanntem Code die Meldung des Servers", async () => {
    preview.mockRejectedValue(new ApiError(400, { code: "bva_neu", detail: "Neue Meldung vom Server" }, "bva_neu"));
    const { result } = renderHook(() => useBvaPreview(3, request("1", "2"), 0));
    await waitFor(() => expect(result.current.errors).toEqual(["Neue Meldung vom Server"]));
  });
});
