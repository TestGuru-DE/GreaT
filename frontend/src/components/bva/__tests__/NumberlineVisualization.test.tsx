// REQ-3041: Tests fuer NumberlineVisualization-Komponente
import { describe, it, expect } from "vitest";
import { render } from "@testing-library/react";
import { NumberlineVisualization } from "../NumberlineVisualization";
import type { BVAPoint } from "../../../lib/bva-types";

describe("NumberlineVisualization", () => {
  it("Legende liegt unterhalb aller Beschriftungen und im sichtbaren Bereich", () => {
    const points = [
      { value: "1.49", type: "boundary", label: "min-1", isError: true, sourceRange: "1.50-2.50 (erlaubt)" },
      { value: "1.50", type: "boundary", label: "min", sourceRange: "1.50-2.50 (erlaubt)" },
    ] as unknown as BVAPoint[];
    const { container } = render(<NumberlineVisualization points={points} />);
    const svg = container.querySelector("svg")!;
    const height = Number(svg.getAttribute("height"));
    const legend = Array.from(svg.querySelectorAll("g")).find((g) => (g.getAttribute("transform") ?? "").startsWith("translate"))!;
    const legendY = Number(/translate\([^,]+,\s*([\d.]+)\)/.exec(legend.getAttribute("transform")!)![1]);
    const labelYs = Array.from(svg.querySelectorAll("text")).filter((el) => !legend.contains(el)).map((el) => Number(el.getAttribute("y")));
    expect(labelYs.length).toBeGreaterThan(3);
    expect(legendY - 8).toBeGreaterThan(Math.max(...labelYs));
    expect(legendY + 6).toBeLessThanOrEqual(height);
  });

  it("rendert SVG-Element", () => {
    const points: BVAPoint[] = [
      { value: "10", type: "boundary", label: "min" },
      { value: "20", type: "boundary", label: "max" },
    ];
    const { container } = render(<NumberlineVisualization points={points} />);
    const svg = container.querySelector("svg");
    expect(svg).toBeInTheDocument();
  });

  it("rendert Linie", () => {
    const points: BVAPoint[] = [
      { value: "10", type: "boundary", label: "min" },
      { value: "20", type: "boundary", label: "max" },
    ];
    const { container } = render(<NumberlineVisualization points={points} />);
    const line = container.querySelector("line");
    expect(line).toBeInTheDocument();
  });

  it("rendert Marker fuer jeden Punkt", () => {
    const points: BVAPoint[] = [
      { value: "10", type: "boundary", label: "min" },
      { value: "15", type: "inside", label: "mid" },
      { value: "20", type: "boundary", label: "max" },
    ];
    const { container } = render(<NumberlineVisualization points={points} />);
    const circles = container.querySelectorAll("svg > g:not([transform]) > circle");
    expect(circles).toHaveLength(3);
  });

  it("rendert Labels unterhalb der Marker", () => {
    const points: BVAPoint[] = [
      { value: "10", type: "boundary", label: "min" },
      { value: "20", type: "boundary", label: "max" },
    ];
    const { container } = render(<NumberlineVisualization points={points} />);
    const texts = container.querySelectorAll("text");
    expect(texts.length).toBeGreaterThanOrEqual(2);
  });

  it("behandelt leere Liste", () => {
    const { container } = render(<NumberlineVisualization points={[]} />);
    const svg = container.querySelector("svg");
    expect(svg).toBeInTheDocument();
    const circles = container.querySelectorAll("circle");
    expect(circles).toHaveLength(0);
  });

  it("behandelt einzelnen Punkt", () => {
    const points: BVAPoint[] = [
      { value: "42", type: "boundary", label: "single" },
    ];
    const { container } = render(<NumberlineVisualization points={points} />);
    const circles = container.querySelectorAll("svg > g:not([transform]) > circle");
    expect(circles).toHaveLength(1);
  });

  it("nutzt nur Theme-Farben (lesbar in allen Themes) und hat einen zugaenglichen Namen", () => {
    const points: BVAPoint[] = [
      { value: "9", type: "error", label: "min-1" },
      { value: "10", type: "boundary", label: "min" },
      { value: "15", type: "inside", label: "mid" },
    ];
    const { container } = render(<NumberlineVisualization points={points} />);
    const colours = Array.from(container.querySelectorAll("[fill],[stroke]"))
      .flatMap((el) => [el.getAttribute("fill"), el.getAttribute("stroke")])
      .filter((c): c is string => !!c && c !== "none");
    expect(colours.length).toBeGreaterThan(0);
    for (const c of colours) expect(c).toMatch(/^var\(--color-/);
    expect(container.querySelector("svg")).toHaveAttribute("role", "img");
    expect(container.querySelector("svg")).toHaveAttribute("aria-label");
  });
});
