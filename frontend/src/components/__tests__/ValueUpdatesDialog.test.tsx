// Wertreferenzierung: Auswahl offener Wertänderungen und Übernahme in die Testfälle
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ValueUpdatesDialog from "../ValueUpdatesDialog";
import { valueUpdatesApi } from "../../api/client";
import { useProjectHistory } from "../../store/projectHistoryStore";

vi.mock("../../api/client", () => ({
  valueUpdatesApi: { list: vi.fn(), apply: vi.fn(), revert: vi.fn() },
}));

const ITEMS = [
  { value_id: 11, category_id: 1, category_name: "A", old_value: "a1", new_value: "a1-neu", testcases: 3,
    generations: [{ id: 7, name: "Gen 7", testcases: 2 }, { id: 5, name: "Gen 5", testcases: 1 }] },
  { value_id: 21, category_id: 2, category_name: "B", old_value: "b1", new_value: "b1-neu", testcases: 1,
    generations: [{ id: 5, name: "Gen 5", testcases: 1 }] },
];

describe("ValueUpdatesDialog", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useProjectHistory.getState().setProject(99);
    useProjectHistory.getState().reset();
    useProjectHistory.getState().setProject(1);
    vi.mocked(valueUpdatesApi.list).mockResolvedValue(ITEMS);
    vi.mocked(valueUpdatesApi.apply).mockResolvedValue({ change_set_id: 40, updated: 3, generations: [5, 7] });
    vi.mocked(valueUpdatesApi.revert).mockResolvedValue({ reverted: 3, skipped: 0 });
  });

  it("listet alle offenen Änderungen und wählt nur die vorgegebenen vor", async () => {
    render(<ValueUpdatesDialog projectId={1} focusValueIds={[11]} onClose={() => {}} />);
    const first = await screen.findByTestId("value-update-11-a1");
    expect(first).toHaveTextContent("a1");
    expect(first).toHaveTextContent("a1-neu");
    expect(screen.getByTestId("value-update-check-11-a1")).toBeChecked();
    expect(screen.getByTestId("value-update-check-21-b1")).not.toBeChecked();
  });

  it("übernimmt nur die ausgewählten Änderungen, ohne Einschränkung bei allen Generierungen", async () => {
    const onApplied = vi.fn();
    const onClose = vi.fn();
    render(<ValueUpdatesDialog projectId={1} focusValueIds={[11]} onClose={onClose} onApplied={onApplied} />);
    fireEvent.click(await screen.findByTestId("value-updates-apply"));
    await waitFor(() => expect(valueUpdatesApi.apply).toHaveBeenCalledWith(1, [{ value_id: 11, old_value: "a1" }]));
    expect(onApplied).toHaveBeenCalledWith(expect.objectContaining({ updated: 3 }));
    expect(onClose).toHaveBeenCalled();
  });

  it("schränkt auf die angehakten Generierungen ein", async () => {
    render(<ValueUpdatesDialog projectId={1} focusValueIds={[11]} onClose={() => {}} />);
    fireEvent.click(await screen.findByTestId("value-update-gen-11-a1-5"));
    fireEvent.click(screen.getByTestId("value-updates-apply"));
    await waitFor(() => expect(valueUpdatesApi.apply).toHaveBeenCalledWith(
      1, [{ value_id: 11, old_value: "a1", generation_ids: [7] }]));
  });

  it("wählt beim Öffnen aus einer Generierung nur diese vor", async () => {
    render(<ValueUpdatesDialog projectId={1} focusGenerationId={7} onClose={() => {}} />);
    expect(await screen.findByTestId("value-update-check-11-a1")).toBeChecked();
    expect(screen.getByTestId("value-update-check-21-b1")).not.toBeChecked();
    expect(screen.getByTestId("value-update-gen-11-a1-7")).toBeChecked();
    expect(screen.getByTestId("value-update-gen-11-a1-5")).not.toBeChecked();
    fireEvent.click(screen.getByTestId("value-updates-apply"));
    await waitFor(() => expect(valueUpdatesApi.apply).toHaveBeenCalledWith(
      1, [{ value_id: 11, old_value: "a1", generation_ids: [7] }]));
  });

  it("„Alle“ wählt alle Änderungen aus; ohne Auswahl ist Übernehmen gesperrt", async () => {
    render(<ValueUpdatesDialog projectId={1} onClose={() => {}} />);
    const apply = await screen.findByTestId("value-updates-apply");
    expect(apply).toBeDisabled();
    fireEvent.click(screen.getByTestId("value-updates-all"));
    expect(screen.getByTestId("value-update-check-11-a1")).toBeChecked();
    expect(screen.getByTestId("value-update-check-21-b1")).toBeChecked();
    fireEvent.click(apply);
    await waitFor(() => expect(valueUpdatesApi.apply).toHaveBeenCalledWith(1, [
      { value_id: 11, old_value: "a1" }, { value_id: 21, old_value: "b1" }]));
  });

  it("„Später“ schließt ohne Änderung", async () => {
    const onClose = vi.fn();
    render(<ValueUpdatesDialog projectId={1} focusValueIds={[11]} onClose={onClose} />);
    fireEvent.click(await screen.findByTestId("value-updates-later"));
    expect(onClose).toHaveBeenCalled();
    expect(valueUpdatesApi.apply).not.toHaveBeenCalled();
  });

  it("ohne offene Änderungen schließt er sich sofort wieder", async () => {
    vi.mocked(valueUpdatesApi.list).mockResolvedValue([]);
    const onClose = vi.fn();
    render(<ValueUpdatesDialog projectId={1} focusValueIds={[11]} onClose={onClose} />);
    await waitFor(() => expect(onClose).toHaveBeenCalled());
    expect(screen.queryByTestId("value-updates-apply")).not.toBeInTheDocument();
  });

  it("schließt still, wenn der gerade umbenannte Wert in keinem Testfall offen ist", async () => {
    const onClose = vi.fn();
    render(<ValueUpdatesDialog projectId={1} focusValueIds={[99]} onClose={onClose} />);
    await waitFor(() => expect(onClose).toHaveBeenCalled());
    expect(screen.queryByTestId("value-updates-apply")).not.toBeInTheDocument();
  });

  it("lädt nach der Übernahme alle Bereiche neu", async () => {
    const before = useProjectHistory.getState().revision;
    render(<ValueUpdatesDialog projectId={1} focusValueIds={[11]} onClose={() => {}} />);
    fireEvent.click(await screen.findByTestId("value-updates-apply"));
    await waitFor(() => expect(useProjectHistory.getState().revision).toBe(before + 1));
  });

  it("legt einen Rückgängig-Schritt an: Rücknahme und Wiederholung über die API", async () => {
    render(<ValueUpdatesDialog projectId={1} focusValueIds={[11]} onClose={() => {}} />);
    fireEvent.click(await screen.findByTestId("value-updates-apply"));
    await waitFor(() => expect(useProjectHistory.getState().canUndo).toBe(true));
    expect(useProjectHistory.getState().nextUndoLabel()).toBe("applyValueUpdates");
    await useProjectHistory.getState().undo();
    expect(valueUpdatesApi.revert).toHaveBeenCalledWith(1, 40);
    vi.mocked(valueUpdatesApi.apply).mockResolvedValue({ change_set_id: 41, updated: 3, generations: [5, 7] });
    await useProjectHistory.getState().redo();
    expect(valueUpdatesApi.apply).toHaveBeenLastCalledWith(1, [{ value_id: 11, old_value: "a1" }]);
    await useProjectHistory.getState().undo();
    expect(valueUpdatesApi.revert).toHaveBeenLastCalledWith(1, 41);
  });
});
