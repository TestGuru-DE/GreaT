// Zugaengliche Namen: Zeilen-Checkboxen der Projektliste, Glyph-Knoepfe im Datenklassen-Baum,
// Lade-Anzeige mit Statustext, Tabellen mit Ueberschrift.
import "../i18n";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import i18n from "../i18n";
import ProjectsPage from "../pages/ProjectsPage";
import { DataNodeTree } from "../components/DataNodeTree";
import ProtectedRoute from "../components/ProtectedRoute";
import { useProjectStore } from "../store/projectStore";
import { useAuthStore } from "../store/authStore";
import type { Project, DataNode } from "../types";

vi.mock("react-router-dom", () => ({
  useNavigate: () => vi.fn(),
  useLocation: () => ({ pathname: "/" }),
  useSearchParams: () => [new URLSearchParams(), vi.fn()],
  Outlet: () => null,
}));
vi.mock("../store/projectStore", () => ({ useProjectStore: vi.fn() }));
vi.mock("../api/client", async (orig) => ({
  ...(await orig<typeof import("../api/client")>()),
  groupsApi: { list: vi.fn().mockResolvedValue([]) },
  generateApi: { listGenerations: vi.fn().mockResolvedValue([]) },
  projectsApi: { listArchived: vi.fn().mockResolvedValue([]) },
}));

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(useProjectStore).mockReturnValue({
    projects: [{ id: 3, name: "Retoure" } as Project], loading: false, error: null,
    fetchProjects: vi.fn(), createProject: vi.fn(), deleteProject: vi.fn(), bulkDeleteForce: vi.fn(),
  } as unknown as ReturnType<typeof useProjectStore>);
});

describe("Projektliste", () => {
  it("Zeilen-Checkbox heisst 'Projekt … auswaehlen', Tabelle hat eine Ueberschrift", async () => {
    render(<ProjectsPage />);
    expect(await screen.findByRole("checkbox", { name: i18n.t("projects.selectProject", { name: "Retoure" }) })).toBeInTheDocument();
    expect(screen.getByRole("checkbox", { name: i18n.t("projects.selectCheckbox") })).toBeInTheDocument();
    expect(screen.getByRole("table", { name: i18n.t("projects.tableCaption") })).toBeInTheDocument();
    expect(screen.getByRole("rowheader", { name: "Retoure" })).toBeInTheDocument();
  });
});

describe("Datenklassen-Baum", () => {
  it("Knoepfe ✓ und ✕ haben Namen, Aktionen sind per Tastatur erreichbar", () => {
    const node = { id: 1, name: "Land", children: [], values: [], is_system: false } as unknown as DataNode;
    render(<DataNodeTree nodes={[node]} onAddChild={vi.fn()} onAddValue={vi.fn()} onDelete={vi.fn()} />);
    const del = screen.getByRole("button", { name: i18n.t("dataNodeTree.deleteNamed", { name: "Land" }) });
    expect(del.closest("div")?.className ?? "").not.toMatch(/\bhidden\b/);
    screen.getByRole("button", { name: `+ ${i18n.t("dataNodeTree.group")}` }).click();
  });
});

describe("Lade-Anzeige", () => {
  it("hat role=status und einen Text", () => {
    useAuthStore.setState({ user: null, loadUser: () => new Promise(() => {}) } as never);
    render(<ProtectedRoute />);
    expect(screen.getByRole("status")).toHaveTextContent(i18n.t("common.loading"));
  });
});
