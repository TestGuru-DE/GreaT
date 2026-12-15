// Projekt umbenennen per Tastatur: Fokus im Feld beim Oeffnen, Escape bricht ab,
// danach steht der Fokus wieder auf "Umbenennen".
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ProjectDetailPage from "../ProjectDetailPage";
import { useProjectStore } from "../../store/projectStore";
import i18n from "../../i18n";

vi.mock("react-router-dom", () => ({
  useParams: () => ({ id: "5" }),
  useNavigate: () => vi.fn(),
}));
vi.mock("../../store/projectStore", () => ({ useProjectStore: vi.fn() }));
vi.mock("../../components/CategoryTree", () => ({ default: () => <div data-testid="category-tree-mock" /> }));
vi.mock("../../components/TestCasePanel", () => ({ default: () => <div /> }));
vi.mock("../../components/ProjectInfoPanel", () => ({ default: () => <div /> }));
vi.mock("../../components/ProjectUndoRedo", () => ({ default: () => <div /> }));
vi.mock("../../components/ModelExportDropdown", () => ({ default: () => <div /> }));
vi.mock("../../store/traceStore", () => ({
  useProjectTraces: () => [],
  useTraceStore: { getState: () => ({ load: vi.fn() }) },
}));
vi.mock("../../store/tourStore", () => ({
  useTourStore: { getState: () => ({ setLastProject: vi.fn(), complete: vi.fn() }) },
}));

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(useProjectStore).mockReturnValue({
    projects: [{ id: 5, name: "Alpha", version: 1 }],
    fetchProjects: vi.fn().mockResolvedValue(undefined),
  } as unknown as ReturnType<typeof useProjectStore>);
});

describe("Projekt umbenennen per Tastatur", () => {
  it("Enter auf 'Umbenennen' oeffnet das Feld mit Fokus; Escape bricht ab", async () => {
    const user = userEvent.setup();
    render(<ProjectDetailPage />);
    const renameButton = screen.getByRole("button", { name: i18n.t("projectDetail.rename") });
    renameButton.focus();
    await user.keyboard("{Enter}");
    const input = screen.getByRole("textbox", { name: i18n.t("projectDetail.projectNameLabel") });
    expect(input).toHaveFocus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("textbox", { name: i18n.t("projectDetail.projectNameLabel") })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: i18n.t("projectDetail.rename") })).toHaveFocus();
  });
});
