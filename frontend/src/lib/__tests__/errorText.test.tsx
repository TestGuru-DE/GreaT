// Fehlermeldungen: Serverursache statt allgemeinem Text, uebersetzte Netzwerkfehler,
// verstaendliche Meldung bei fehlender Schreibberechtigung.
import "../../i18n";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import i18n from "../../i18n";
import { ApiError } from "../../api/ApiError";
import { errorText } from "../errorText";
import CategoryTree from "../../components/CategoryTree";
import { useCategoryStore } from "../../store/categoryStore";
import { useToastStore } from "../../components/Toast";

vi.mock("../../store/categoryStore", () => ({ useCategoryStore: vi.fn() }));
vi.mock("../../api/client", () => ({ datanodesApi: { getTree: vi.fn().mockResolvedValue([]) } }));

beforeEach(async () => { await i18n.changeLanguage("de"); useToastStore.setState({ toasts: [] }); });
afterEach(async () => { await i18n.changeLanguage("de"); });

describe("errorText", () => {
  it("übersetzt bekannte Fehlercodes ohne sprechenden Text", async () => {
    const enc = new ApiError(422, "export_encoding_unsupported", "export_encoding_unsupported");
    const sug = new ApiError(422, "list_suggestion_invalid", "list_suggestion_invalid");
    expect(errorText(enc, "Fehler")).toBe(i18n.t("errors.codes.export_encoding_unsupported"));
    expect(errorText(sug, "Fehler")).not.toBe("Fehler");
    await i18n.changeLanguage("en");
    expect(errorText(enc, "Error")).toMatch(/encoding/i);
  });

  it("zeigt die Ursache aus der Serverantwort (409)", () => {
    const err = new ApiError(409, "Ein Wert 'Rechnung' existiert in dieser Kategorie bereits.");
    expect(errorText(err, "Fehler beim Hinzufügen")).toBe("Ein Wert 'Rechnung' existiert in dieser Kategorie bereits.");
  });

  it("meldet fehlende Schreibberechtigung verstaendlich (403)", () => {
    const err = new ApiError(403, "Keine Schreibfreigabe fuer dieses Projekt");
    expect(errorText(err, "Fehler beim Anlegen")).toBe(i18n.t("errors.readOnly"));
  });

  it("bleibt beim allgemeinen Text, wenn der Server nur einen Code liefert", () => {
    expect(errorText(new ApiError(400, "invalid_input"), "Fehler")).toBe("Fehler");
    expect(errorText(new Error("x"), "Fehler")).toBe("Fehler");
  });
});

describe("ApiError in englischer Oberflaeche", () => {
  it("Netzwerkfehler und unbekannter Status sind uebersetzt", async () => {
    await i18n.changeLanguage("en");
    expect(new ApiError(0, "network").message).toBe("Server not reachable");
    expect(new ApiError(503, {}).message).toBe("Error (503)");
  });
});

describe("Kategorienbaum zeigt die Serverursache", () => {
  it("doppelter Wert: Meldung des Servers im Hinweis", async () => {
    const user = userEvent.setup();
    const createValue = vi.fn().mockRejectedValue(new ApiError(409, "Ein Wert 'Rechnung' existiert in dieser Kategorie bereits."));
    vi.mocked(useCategoryStore).mockReturnValue({
      categories: [{ id: 1, name: "Zahlungsart", order_index: 0 }],
      values: { 1: [{ id: 10, value: "Rechnung", risk_weight: 1, vtype: "string", allowed: true, is_default: false }] },
      loading: false, error: null,
      fetchCategories: vi.fn().mockResolvedValue(undefined), fetchAllValues: vi.fn().mockResolvedValue(undefined),
      fetchValues: vi.fn().mockResolvedValue([]), createValue,
    } as unknown as ReturnType<typeof useCategoryStore>);
    render(<CategoryTree projectId={1} />);
    await user.click(screen.getByRole("button", { name: /^Zahlungsart/ }));
    await user.type(screen.getByRole("textbox", { name: i18n.t("categoryTree.newValuePlaceholder") }), "Rechnung{Enter}");
    await waitFor(() => expect(useToastStore.getState().toasts.map((t) => t.message))
      .toContain("Ein Wert 'Rechnung' existiert in dieser Kategorie bereits."));
  });
});
