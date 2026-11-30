// Regel-Verbindungen stehen im Reiter "Regeln" unter der Regel-Liste (frueher eigene Spalte)
// und laden neu, sobald eine Regel angelegt oder geloescht wurde.
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import RulesPanel from "../RulesPanel";
import { rulesApi, categoriesApi, valuesApi } from "../../api/client";
import i18n from "../../i18n";

vi.mock("../RuleVisualization", () => ({
  default: ({ refreshKey }: { refreshKey?: string }) => <div data-testid="viz">{`key:${refreshKey}`}</div>,
}));
vi.mock("../../api/client", () => ({
  rulesApi: { list: vi.fn(), create: vi.fn(), delete: vi.fn() },
  categoriesApi: { list: vi.fn() },
  valuesApi: { list: vi.fn() },
}));

const RULE = { id: 5, type: "exclude", if_category_id: 1, if_value: "rot", then_category_id: 2, then_value: "S" };

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(categoriesApi.list).mockResolvedValue([
    { id: 1, name: "Farbe", order_index: 0 }, { id: 2, name: "Groesse", order_index: 1 },
  ] as never);
  vi.mocked(valuesApi.list).mockImplementation((cid: number) =>
    Promise.resolve((cid === 1 ? [{ value: "rot" }] : [{ value: "S" }]) as never));
  vi.mocked(rulesApi.list).mockReset().mockResolvedValueOnce([]).mockResolvedValue([RULE] as never);
  vi.mocked(rulesApi.create).mockReset().mockResolvedValue(RULE as never);
});

describe("Regel-Verbindungen im Reiter Regeln", () => {
  it("steht unter der Regel-Liste und laedt nach einer neuen Regel neu", async () => {
    render(<RulesPanel projectId={1} />);
    const section = await screen.findByTestId("rule-connections");
    expect(section).toHaveTextContent("Regel-Verbindungen");
    expect(screen.getByTestId("viz")).toHaveTextContent("key:");
    // Abschnitt folgt auf die Regel-Liste
    const list = screen.getByText("Noch keine Regeln angelegt.");
    expect(list.compareDocumentPosition(section) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

    // Erst speichern, wenn das Formular seine Werte geladen hat (sonst ist es unter Last noch leer)
    await screen.findAllByRole("option", { name: "rot" });
    await screen.findAllByRole("option", { name: "S" });
    fireEvent.click(screen.getByRole("button", { name: "Regel speichern" }));
    await waitFor(() => expect(rulesApi.create).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByTestId("viz")).toHaveTextContent("key:5"), { timeout: 3000 });
  });
});
