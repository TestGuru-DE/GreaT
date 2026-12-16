// REQ-3041: Tests fuer BVAInputPanel-Komponente
import "../../../i18n"; // Texte in deutscher Sprache (A-14: Komponente nutzt t())
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { BVAInputPanel } from "../BVAInputPanel";
import type { BVAConfig } from "../../../lib/bva-types";

describe("BVAInputPanel", () => {
  const mockOnChange = vi.fn();

  const defaultConfig: BVAConfig = {
    min: "",
    max: "",
    pointsPerBoundary: 2,
    markAsErrorCase: false,
  };

  it("rendert Min- und Max-Felder", () => {
    render(<BVAInputPanel config={defaultConfig} onChange={mockOnChange} />);
    expect(screen.getByLabelText(/Minimum/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Maximum/i)).toBeInTheDocument();
  });

  it("rendert Radio-Buttons fuer 2, 3, 4 Punkte", () => {
    render(<BVAInputPanel config={defaultConfig} onChange={mockOnChange} />);
    expect(screen.getByLabelText(/2 Punkte/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/3 Punkte/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/4 Punkte/i)).toBeInTheDocument();
  });

  it("rendert Radio fuer erlaubt/Fehlerfall", () => {
    render(<BVAInputPanel config={defaultConfig} onChange={mockOnChange} />);
    expect(screen.getByLabelText(/Erlaubte Werte/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Fehlerfall/i)).toBeInTheDocument();
  });

  // Gesteuerte Komponente: ohne neuen config-Prop bleibt das Feld leer, daher den Wert
  // in einem Schritt setzen (zeichenweises Tippen meldete nur "1" und "0" einzeln)
  it("Min-Eingabe triggert onChange", () => {
    mockOnChange.mockClear();
    render(<BVAInputPanel config={defaultConfig} onChange={mockOnChange} />);
    fireEvent.change(screen.getByLabelText(/Minimum/i), { target: { value: "10" } });
    expect(mockOnChange).toHaveBeenLastCalledWith(expect.objectContaining({ min: "10" }));
  });

  it("Punkte-Auswahl triggert onChange", async () => {
    render(<BVAInputPanel config={defaultConfig} onChange={mockOnChange} />);
    const radio3 = screen.getByLabelText(/3 Punkte/i);
    await userEvent.click(radio3);
    expect(mockOnChange).toHaveBeenCalledWith(expect.objectContaining({ pointsPerBoundary: 3 }));
  });

  it("Fehlerfall-Radio triggert onChange", async () => {
    render(<BVAInputPanel config={defaultConfig} onChange={mockOnChange} />);
    const errorRadio = screen.getByLabelText(/Fehlerfall/i);
    await userEvent.click(errorRadio);
    expect(mockOnChange).toHaveBeenCalledWith(expect.objectContaining({ markAsErrorCase: true }));
  });

  // Die Prüfung rechnet das Backend (Vorschau); das Panel zeigt nur die übergebenen Fehler
  it("zeigt übergebene Prüfungsfehler", () => {
    render(<BVAInputPanel config={defaultConfig} onChange={mockOnChange} errors={["Bereich 1: Ungültige Zahl"]} />);
    expect(screen.getByText("Bereich 1: Ungültige Zahl")).toBeInTheDocument();
  });

  it("zeigt ohne Fehler keinen Fehlerkasten", () => {
    const config: BVAConfig = { ...defaultConfig, min: "abc", max: "10" };
    render(<BVAInputPanel config={config} onChange={mockOnChange} />);
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("zeigt Infinity im Multi-Range-Modus", () => {
    const multiConfig: BVAConfig = {
      ...defaultConfig,
      ranges: [
        { id: "r1", minVal: "", maxVal: "10", allowed: true },
        { id: "r2", minVal: "11", maxVal: "", allowed: false },
      ],
    };
    render(<BVAInputPanel config={multiConfig} onChange={mockOnChange} />);
    expect(screen.getAllByText(/∞/i).length).toBeGreaterThan(0);
  });
});
