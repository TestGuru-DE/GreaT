// Wertreferenzierung: Nach dem Umbenennen eines Werts fragt der Kategoriebaum nach,
// ob die Testfälle angepasst werden sollen (Auswahl-Dialog für offene Wertänderungen).
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import CategoryTree from "../CategoryTree";
import { useCategoryStore } from "../../store/categoryStore";
import i18n from "../../i18n";

vi.mock("../../store/categoryStore", () => ({ useCategoryStore: vi.fn() }));

vi.mock("../../api/client", () => ({
  categoriesApi: { setDefault: vi.fn(), unsetDefault: vi.fn() },
  categoryPropertiesApi: { updateCategoryType: vi.fn(), updateRiskWeight: vi.fn() },
  datanodesApi: { getTree: vi.fn().mockResolvedValue([]) },
}));

const dialogProps = vi.fn();
vi.mock("../ValueUpdatesDialog", () => ({
  default: (props: { projectId: number; focusValueIds?: number[] }) => {
    dialogProps(props);
    return <div data-testid="value-updates-dialog" />;
  },
}));

const val = (id: number, value: string) =>
  ({ id, value, risk_weight: 1, vtype: "string", allowed: true, is_default: false });

let renameValue: ReturnType<typeof vi.fn>;

beforeEach(async () => {
  await i18n.changeLanguage("de");
  dialogProps.mockClear();
  renameValue = vi.fn().mockResolvedValue(undefined);
  vi.mocked(useCategoryStore).mockReturnValue({
    categories: [{ id: 1, name: "Gewicht", order_index: 0, is_result: false }],
    values: { 1: [val(10, "leicht"), val(11, "schwer")] },
    loading: false,
    error: null,
    fetchCategories: vi.fn().mockResolvedValue(undefined),
    fetchAllValues: vi.fn().mockResolvedValue(undefined),
    createCategory: vi.fn(), deleteCategory: vi.fn(), fetchValues: vi.fn().mockResolvedValue([]),
    createValue: vi.fn(), deleteValue: vi.fn(), renameCategory: vi.fn(), renameValue,
    reorderCategories: vi.fn(), reorderValues: vi.fn(), toggleDefault: vi.fn(),
    setCategoryWeight: vi.fn(), setCategoryType: vi.fn(),
  } as unknown as ReturnType<typeof useCategoryStore>);
});

async function renameLeicht(user: ReturnType<typeof userEvent.setup>, container: HTMLElement, name: string) {
  let button = container.querySelector<HTMLButtonElement>('[data-val-button="10"]');
  if (!button) {
    await user.click(screen.getByRole("button", { name: /^Gewicht\b/ }));
    button = await waitFor(() => {
      const b = container.querySelector<HTMLButtonElement>('[data-val-button="10"]');
      if (!b) throw new Error("Wert nicht sichtbar");
      return b;
    });
  }
  await user.dblClick(button);
  const input = screen.getByRole("textbox", { name: "Wert umbenennen" });
  await user.clear(input);
  await user.type(input, `${name}{Enter}`);
}

describe("CategoryTree – Rückfrage nach dem Umbenennen eines Werts", () => {
  it("öffnet die Auswahl mit dem umbenannten Wert", async () => {
    const user = userEvent.setup();
    const { container } = render(<CategoryTree projectId={1} />);
    await renameLeicht(user, container, "sehr leicht");
    await waitFor(() => expect(renameValue).toHaveBeenCalledWith(1, 10, "sehr leicht"));
    expect(await screen.findByTestId("value-updates-dialog")).toBeInTheDocument();
    expect(dialogProps).toHaveBeenLastCalledWith(expect.objectContaining({ projectId: 1, focusValueIds: [10] }));
  });

  it("fragt nicht nach, wenn der Name unverändert bleibt oder das Umbenennen scheitert", async () => {
    const user = userEvent.setup();
    const { container } = render(<CategoryTree projectId={1} />);
    await renameLeicht(user, container, "leicht");
    renameValue.mockRejectedValueOnce(new Error("x"));
    await renameLeicht(user, container, "neu");
    await waitFor(() => expect(renameValue).toHaveBeenCalledTimes(1));
    expect(screen.queryByTestId("value-updates-dialog")).not.toBeInTheDocument();
  });
});
