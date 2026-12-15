// Leser (Rolle viewer): Projektseite zeigt "Nur Lesezugriff" und blendet Bearbeitungsfunktionen aus;
// der Menuepunkt "API-Docs" erscheint nur fuer Rollen mit Zugriff (admin, editor).
import "../../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ProjectDetailPage from "../ProjectDetailPage";
import CategoryTree from "../../components/CategoryTree";
import TopNav from "../../components/TopNav";
import { useProjectStore } from "../../store/projectStore";
import { useAuthStore } from "../../store/authStore";
import { useCategoryStore } from "../../store/categoryStore";
import i18n from "../../i18n";

vi.mock("react-router-dom", async (orig) => ({
  ...(await orig<typeof import("react-router-dom")>()),
  useParams: () => ({ id: "5" }),
  useNavigate: () => vi.fn(),
}));
vi.mock("../../store/projectStore", () => ({ useProjectStore: vi.fn() }));
vi.mock("../../store/categoryStore", () => ({ useCategoryStore: vi.fn() }));
vi.mock("../../components/TestCasePanel", () => ({ default: ({ readOnly }: { readOnly?: boolean }) => <div data-testid="tcp" data-readonly={String(!!readOnly)} /> }));
vi.mock("../../components/ProjectInfoPanel", () => ({ default: () => <div /> }));
vi.mock("../../components/ProjectUndoRedo", () => ({ default: () => <div data-testid="undo-redo" /> }));
vi.mock("../../components/ModelExportDropdown", () => ({ default: () => <div /> }));
vi.mock("../../api/client", () => ({
  datanodesApi: { getTree: vi.fn().mockResolvedValue([]) },
  projectsApi: { list: vi.fn().mockResolvedValue([]) },
  aiTraceApi: { list: vi.fn().mockResolvedValue([]), forProject: vi.fn().mockResolvedValue([]) },
}));

function as(role: string) {
  useAuthStore.setState({ user: { user_id: 3, username: "leser", role, is_active: true }, passwordChangeRequired: false });
}

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(useProjectStore).mockReturnValue({
    projects: [{ id: 5, name: "Alpha", version: 1 }],
    fetchProjects: vi.fn().mockResolvedValue(undefined),
  } as unknown as ReturnType<typeof useProjectStore>);
  vi.mocked(useCategoryStore).mockReturnValue({
    categories: [{ id: 1, name: "Zone", order_index: 0 }],
    values: { 1: [{ id: 10, value: "EU", risk_weight: 1, vtype: "string", allowed: true, is_default: false }] },
    loading: false, error: null,
    fetchCategories: vi.fn().mockResolvedValue(undefined), fetchAllValues: vi.fn().mockResolvedValue(undefined),
    fetchValues: vi.fn().mockResolvedValue([]),
  } as unknown as ReturnType<typeof useCategoryStore>);
});

describe("Projektseite fuer Leser", () => {
  it("zeigt den Hinweis Nur Lesezugriff und keine Bearbeitungsknoepfe", () => {
    as("viewer");
    render(<ProjectDetailPage />);
    expect(screen.getByText(i18n.t("projectDetail.readOnly"))).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: i18n.t("projectDetail.rename") })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: i18n.t("modelImport.button") })).not.toBeInTheDocument();
    expect(screen.queryByTestId("undo-redo")).not.toBeInTheDocument();
    expect(screen.getByTestId("tcp")).toHaveAttribute("data-readonly", "true");
  });

  it("Editoren sehen die Bearbeitungsknoepfe", () => {
    as("editor");
    render(<ProjectDetailPage />);
    expect(screen.queryByText(i18n.t("projectDetail.readOnly"))).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: i18n.t("projectDetail.rename") })).toBeInTheDocument();
  });
});

describe("Kategorienbaum nur lesend", () => {
  it("ohne Felder zum Anlegen und ohne Loeschen", () => {
    render(<CategoryTree projectId={5} readOnly />);
    expect(screen.queryByRole("textbox", { name: i18n.t("categoryTree.newCategoryName") })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: i18n.t("categoryTree.actionsFor", { name: "Zone" }) })).not.toBeInTheDocument();
    screen.getByRole("button", { name: /^Zone/ }).click();
  });
});

describe("Menuepunkt API-Docs", () => {
  it("fehlt fuer Leser und ist fuer Editoren sichtbar", () => {
    as("viewer");
    const { unmount } = render(<MemoryRouter><TopNav /></MemoryRouter>);
    expect(screen.queryByRole("link", { name: /API-Docs/ })).not.toBeInTheDocument();
    unmount();
    as("editor");
    render(<MemoryRouter><TopNav /></MemoryRouter>);
    expect(screen.getByRole("link", { name: /API-Docs/ })).toBeInTheDocument();
  });
});
