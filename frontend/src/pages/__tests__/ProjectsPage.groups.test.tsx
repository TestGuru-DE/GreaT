// Projektgruppen in der Projektliste: Gruppen mit Projekten, zuklappen, zuordnen, umbenennen, aufloesen.
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import ProjectsPage from "../ProjectsPage";
import { useProjectStore } from "../../store/projectStore";
import i18n from "../../i18n";
import type { Project } from "../../types";
import { groupsApi, type ProjectGroup } from "../../api/client";

vi.mock("react-router-dom", () => ({
  useNavigate: () => vi.fn(),
  useSearchParams: () => [new URLSearchParams(), vi.fn()],
}));
vi.mock("../../store/projectStore", () => ({ useProjectStore: vi.fn() }));
vi.mock("../../api/client", async (orig) => ({
  ...(await orig<typeof import("../../api/client")>()),
  generateApi: { listGenerations: vi.fn().mockResolvedValue([]) },
  projectsApi: { listArchived: vi.fn().mockResolvedValue([]) },
  groupsApi: { list: vi.fn(), create: vi.fn(), rename: vi.fn(), remove: vi.fn(), assign: vi.fn() },
}));

const PROJECTS = [
  { id: 1, name: "Porto Kombinationen", group_id: 5 },
  { id: 2, name: "Porto Grenzwerte Gewicht", group_id: 5 },
  { id: 3, name: "Retoure", group_id: null },
] as Project[];
const GROUP: ProjectGroup = { id: 5, name: "US-102 Porto", project_ids: [1, 2], created_by: 1 };
let fetchProjects: ReturnType<typeof vi.fn>;

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.clearAllMocks();
  fetchProjects = vi.fn();
  vi.mocked(groupsApi.list).mockResolvedValue([GROUP]);
  vi.mocked(useProjectStore).mockReturnValue({
    projects: PROJECTS, loading: false, error: null, fetchProjects, createProject: vi.fn(), deleteProject: vi.fn(),
    bulkDeleteForce: vi.fn(),
  } as unknown as ReturnType<typeof useProjectStore>);
});

describe("Projektgruppen", () => {
  it("zeigt Projekte unter ihrer Gruppe und klappt zu", async () => {
    render(<ProjectsPage />);
    const header = await screen.findByTestId("group-5");
    expect(header).toHaveTextContent("US-102 Porto");
    expect(header).toHaveTextContent("2 Projekte");
    expect(screen.getByRole("cell", { name: "Ohne Gruppe" })).toBeInTheDocument();
    expect(screen.getByText("Porto Grenzwerte Gewicht")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("group-toggle-5"));
    expect(screen.queryByText("Porto Grenzwerte Gewicht")).not.toBeInTheDocument();
    expect(screen.getByText("Retoure")).toBeInTheDocument();
  });

  it("ordnet ausgewaehlte Projekte einer neuen Gruppe zu", async () => {
    vi.mocked(groupsApi.create).mockResolvedValue({ id: 9, name: "US-200", project_ids: [], created_by: 1 });
    vi.mocked(groupsApi.assign).mockResolvedValue({});
    render(<ProjectsPage />);
    await screen.findByTestId("group-5");
    const row = screen.getByText("Retoure").closest("tr")!;
    fireEvent.click(within(row).getByRole("checkbox"));
    fireEvent.change(screen.getByTestId("group-target"), { target: { value: "new" } });
    fireEvent.change(screen.getByTestId("group-new-name"), { target: { value: "US-200" } });
    fireEvent.click(screen.getByTestId("group-apply"));
    await waitFor(() => expect(groupsApi.assign).toHaveBeenCalledWith([3], 9));
    expect(groupsApi.create).toHaveBeenCalledWith("US-200");
    expect(await screen.findByText("1 Projekt der Gruppe zugeordnet.")).toBeInTheDocument();
  });

  it("benennt um und loest auf", async () => {
    vi.mocked(groupsApi.rename).mockResolvedValue({ ...GROUP, name: "US-102" });
    vi.mocked(groupsApi.remove).mockResolvedValue(undefined);
    render(<ProjectsPage />);
    fireEvent.click(await screen.findByTestId("group-rename-5"));
    fireEvent.change(screen.getByTestId("group-rename-input-5"), { target: { value: "US-102" } });
    fireEvent.click(screen.getByTestId("group-rename-save-5"));
    await waitFor(() => expect(groupsApi.rename).toHaveBeenCalledWith(5, "US-102"));
    fireEvent.click(screen.getByTestId("group-dissolve-5"));
    await waitFor(() => expect(groupsApi.remove).toHaveBeenCalledWith(5));
    expect(await screen.findByText(/aufgelöst; die Projekte bleiben erhalten/)).toBeInTheDocument();
  });

  it("legt eine leere Gruppe an und darin direkt ein Projekt", async () => {
    const createProject = vi.fn().mockResolvedValue({ id: 7, name: "US-300 Grenzwerte", group_id: null });
    vi.mocked(useProjectStore).mockReturnValue({
      projects: PROJECTS, loading: false, error: null, fetchProjects, createProject, deleteProject: vi.fn(),
      bulkDeleteForce: vi.fn(),
    } as unknown as ReturnType<typeof useProjectStore>);
    const empty: ProjectGroup = { id: 9, name: "US-300", project_ids: [], created_by: 1 };
    vi.mocked(groupsApi.create).mockResolvedValue(empty);
    vi.mocked(groupsApi.assign).mockResolvedValue({});
    render(<ProjectsPage />);
    await screen.findByTestId("group-5");
    vi.mocked(groupsApi.list).mockResolvedValue([GROUP, empty]);
    fireEvent.click(screen.getByTestId("group-create"));
    fireEvent.change(screen.getByTestId("group-create-name"), { target: { value: "US-300" } });
    fireEvent.click(screen.getByTestId("group-create-save"));
    await waitFor(() => expect(groupsApi.create).toHaveBeenCalledWith("US-300"));
    expect(await screen.findByText(/Projektgruppe „US-300“ angelegt/)).toBeInTheDocument();
    // Die neue Gruppe steht leer in der Liste, das Feld fuer das erste Projekt ist offen
    expect(await screen.findByTestId("group-9")).toHaveTextContent("0 Projekte");
    fireEvent.change(screen.getByTestId("group-add-name-9"), { target: { value: "US-300 Grenzwerte" } });
    fireEvent.click(screen.getByTestId("group-add-save-9"));
    await waitFor(() => expect(groupsApi.assign).toHaveBeenCalledWith([7], 9));
    expect(createProject).toHaveBeenCalledWith("US-300 Grenzwerte");
  });

  it("leere Gruppe zeigt einen Hinweis; neues Projekt oben gleich in eine Gruppe", async () => {
    const createProject = vi.fn().mockResolvedValue({ id: 8, name: "Porto ET", group_id: null });
    vi.mocked(useProjectStore).mockReturnValue({
      projects: PROJECTS, loading: false, error: null, fetchProjects, createProject, deleteProject: vi.fn(),
      bulkDeleteForce: vi.fn(),
    } as unknown as ReturnType<typeof useProjectStore>);
    vi.mocked(groupsApi.list).mockResolvedValue([GROUP, { id: 9, name: "US-300", project_ids: [], created_by: 1 }]);
    vi.mocked(groupsApi.assign).mockResolvedValue({});
    render(<ProjectsPage />);
    expect(await screen.findByTestId("group-empty-9")).toHaveTextContent("Noch keine Projekte");
    fireEvent.change(screen.getByPlaceholderText("Neues Projekt..."), { target: { value: "Porto ET" } });
    fireEvent.change(screen.getByTestId("new-project-group"), { target: { value: "5" } });
    fireEvent.click(screen.getByRole("button", { name: /^Anlegen$/ }));
    await waitFor(() => expect(groupsApi.assign).toHaveBeenCalledWith([8], 5));
    // "+ Projekt" in der Gruppenzeile oeffnet das Eingabefeld unter der Gruppe
    fireEvent.click(screen.getByTestId("group-add-5"));
    expect(screen.getByTestId("group-add-form-5")).toBeInTheDocument();
  });
});
