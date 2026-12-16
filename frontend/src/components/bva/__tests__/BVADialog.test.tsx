// REQ-3041: Tests fuer BVADialog-Komponente
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { BVADialog } from "../BVADialog";
import { ApiError } from "../../../api/ApiError";

// REQ-6005: i18n mock for BVADialog tests
vi.mock("react-i18next", () => ({
  useTranslation: () => ({
    t: (key: string, params?: Record<string, unknown>) => {
      const tr: Record<string, string> = {
        "bvaDialog.title": "Grenzwertanalyse: {{categoryName}}",
        "numberline.error": "Fehler",
        "bvaInput.points": "{{count}} Punkte",
        "bvaDialog.cancel": "Abbrechen",
        "bvaDialog.apply": "Anwenden",
        "bvaDialog.applying": "Wird angewendet...",
        "bvaDialog.loading": "Lade...",
        "bvaDialog.success": "{{count}} Grenzwerte hinzugefügt",
        "bvaDialog.category": "Kategorie",
        "bvaDialog.numberline": "Zahlenstrahl",
        "bvaDialog.preview": "Vorschau ({{count}} Werte)",
      };
      let v = tr[key] ?? key;
      if (params) v = v.replace(/\{\{(\w+)\}\}/g, (_, k) => String(params[k] ?? ""));
      return v;
    },
    i18n: { language: "de" },
  }),
}));

const preview = vi.fn();
vi.mock("../../../api/bva", () => ({
  bvaApi: {
    generateMultiRange: vi.fn().mockResolvedValue({ values: ["10"], category_id: 1 }),
    preview: (...a: unknown[]) => preview(...a),
  },
}));

const previewValues = [
  { value: "9", is_error: true, vtype: "number", label: "min-1", kind: "outside", source_range: "10-20 (erlaubt)" },
  { value: "10", is_error: false, vtype: "number", label: "min", kind: "boundary", source_range: "10-20 (erlaubt)" },
  { value: "20", is_error: false, vtype: "number", label: "max", kind: "boundary", source_range: "10-20 (erlaubt)" },
  { value: "21", is_error: true, vtype: "number", label: "max+1", kind: "outside", source_range: "10-20 (erlaubt)" },
];

beforeEach(() => {
  preview.mockReset();
  preview.mockResolvedValue({ category_id: 1, values: previewValues });
});

describe("BVADialog", () => {
  const mockOnClose = vi.fn();
  const mockOnApply = vi.fn();

  const defaultProps = {
    isOpen: true,
    categoryId: 1,
    categoryName: "Alter",
    projectId: 42,
    onClose: mockOnClose,
    onApply: mockOnApply,
  };

  it("rendert Dialog mit Titel", () => {
    render(<BVADialog {...defaultProps} />);
    expect(screen.getByText(/Grenzwertanalyse/i)).toBeInTheDocument();
    expect(screen.getByText("Alter")).toBeInTheDocument();
  });

  it("zeigt 2/3/4 Punkte auch im Multi-Range-Dialog", () => {
    render(<BVADialog {...defaultProps} />);
    expect(screen.getByLabelText(/2 Punkte/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/3 Punkte/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/4 Punkte/i)).toBeInTheDocument();
  });

  it("ESC schließt Dialog", async () => {
    render(<BVADialog {...defaultProps} />);
    fireEvent.keyDown(document, { key: "Escape", code: "Escape" });
    await waitFor(() => expect(mockOnClose).toHaveBeenCalled());
  });

  it("Abbrechen-Button schließt Dialog", async () => {
    render(<BVADialog {...defaultProps} />);
    const cancelBtn = screen.getByRole("button", { name: /Abbrechen/i });
    await userEvent.click(cancelBtn);
    expect(mockOnClose).toHaveBeenCalled();
  });

  it("Anwenden-Button ist disabled wenn ungültig", () => {
    render(<BVADialog {...defaultProps} />);
    const applyBtn = screen.getByRole("button", { name: /Anwenden/i });
    expect(applyBtn).toBeDisabled();
  });

  it("Anwenden-Button ist enabled nach valider Eingabe", async () => {
    render(<BVADialog {...defaultProps} />);
    const minInput = screen.getAllByLabelText(/Minimum/i)[0];
    const maxInput = screen.getAllByLabelText(/Maximum/i)[0];

    await userEvent.type(minInput, "10");
    await userEvent.type(maxInput, "20");

    const applyBtn = screen.getByRole("button", { name: /Anwenden/i });
    await waitFor(() => expect(applyBtn).not.toBeDisabled());
  });

  it("Enter-Taste im Eingabefeld ruft Anwenden auf (wenn valid)", async () => {
    mockOnApply.mockClear();
    const user = userEvent.setup();
    render(<BVADialog {...defaultProps} />);
    const minInput = screen.getAllByLabelText(/Minimum/i)[0];
    const maxInput = screen.getAllByLabelText(/Maximum/i)[0];

    await user.type(minInput, "10");
    await user.type(maxInput, "20");
    await waitFor(() => expect(screen.getByRole("button", { name: /Anwenden/i })).not.toBeDisabled());

    await user.type(maxInput, "{Enter}");
    await waitFor(() => expect(mockOnApply).toHaveBeenCalledTimes(1));
  });

  it("zeigt Backend-Fehler im Dialog an", async () => {
    const errorApply = vi.fn().mockRejectedValue(new Error("Backend-Fehler: Kategorie nicht gefunden"));
    const user = userEvent.setup();
    render(<BVADialog {...defaultProps} onApply={errorApply} />);

    const minInput = screen.getAllByLabelText(/Minimum/i)[0];
    const maxInput = screen.getAllByLabelText(/Maximum/i)[0];
    await user.type(minInput, "10");
    await user.type(maxInput, "20");

    const applyBtn = screen.getByRole("button", { name: /Anwenden/i });
    await waitFor(() => expect(applyBtn).not.toBeDisabled(), { timeout: 2000 });
    await user.click(applyBtn);

    await waitFor(() => {
      expect(screen.getByText(/^Fehler$/)).toBeInTheDocument();
    }, { timeout: 3000 });
  });

  it("Vorschau und Zahlenstrahl zeigen die Werte des Backends", async () => {
    const user = userEvent.setup();
    render(<BVADialog {...defaultProps} />);
    await user.type(screen.getAllByLabelText(/Minimum/i)[0], "10");
    await user.type(screen.getAllByLabelText(/Maximum/i)[0], "20");
    expect(await screen.findByText("Vorschau (4 Werte)")).toBeInTheDocument();
    expect(screen.getByText("Zahlenstrahl")).toBeInTheDocument();
    expect(screen.getAllByText("max+1").length).toBeGreaterThan(0);
    // entprellt: nicht je Tastendruck eine Anfrage
    expect(preview.mock.calls.length).toBeLessThan(4);
    expect(preview).toHaveBeenLastCalledWith(1, {
      type: "number", points: 2, options: {},
      ranges: [{ min_val: "10", max_val: "20", allowed: true }],
    }, expect.any(AbortSignal));
  });

  it("Fehler aus der Vorschau werden angezeigt und sperren Anwenden", async () => {
    preview.mockRejectedValue(new ApiError(400, {
      code: "bva_min_greater_max", detail: "Min ist größer als Max: 20 > 10", params: { range: 1 },
    }, "bva_min_greater_max"));
    const user = userEvent.setup();
    render(<BVADialog {...defaultProps} />);
    await user.type(screen.getAllByLabelText(/Minimum/i)[0], "20");
    await user.type(screen.getAllByLabelText(/Maximum/i)[0], "10");
    expect(await screen.findByText(/größer als Max/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Anwenden/i })).toBeDisabled();
    expect(screen.queryByText("Zahlenstrahl")).toBeNull();
  });

  it("Focus-Trap: erster Fokus auf Min-Input", () => {
    render(<BVADialog {...defaultProps} />);
    const minInput = screen.getAllByLabelText(/Minimum/i)[0];
    expect(minInput).toHaveFocus();
  });
});
