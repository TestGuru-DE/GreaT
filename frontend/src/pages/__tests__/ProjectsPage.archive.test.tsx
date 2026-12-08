// Projekte archivieren: Archivieren statt Loeschen, Archivdatei speichern und loeschen,
// Archivbereich mit Wiederherstellen und Import einer Archivdatei.
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, within } from "@testing-library/react";
import ProjectsPage from "../ProjectsPage";
import { useProjectStore } from "../../store/projectStore";
import i18n from "../../i18n";
import type { Project } from "../../types";
import { projectsApi } from "../../api/client";

vi.mock("react-router-dom", () => ({
  useNavigate: () => vi.fn(),
  useSearchParams: () => [new URLSearchParams(), vi.fn()],
}));

vi.mock("../../store/projectStore", () => ({
  useProjectStore: vi.fn(),
}));

vi.mock("../../api/client", async (orig) => ({
  ...(await orig<typeof import("../../api/client")>()),
  groupsApi: { list: vi.fn().mockResolvedValue([]) },
  generateApi: { listGenerations: vi.fn().mockResolvedValue([]) },
  projectsApi: {
    listArchived: vi.fn(),
    archive: vi.fn(),
    unarchive: vi.fn(),
    downloadArchive: vi.fn(),
    importArchive: vi.fn(),
    forceDelete: vi.fn(),
  },
}));

const project = { id: 3, name: "Retoure" } as Project;
const old = { id: 7, name: "Altprojekt", archived_at: "2026-11-01T10:00:00" } as Project;
let store: Record<string, ReturnType<typeof vi.fn>>;

beforeEach(async () => {
  await i18n.changeLanguage("de");
  vi.mocked(projectsApi.listArchived).mockReset().mockResolvedValue([old]);
  vi.mocked(projectsApi.archive).mockReset().mockResolvedValue({ ...project, archived_at: "x" });
  vi.mocked(projectsApi.unarchive).mockReset().mockResolvedValue(old);
  vi.mocked(projectsApi.downloadArchive).mockReset().mockResolvedValue(undefined);
  vi.mocked(projectsApi.importArchive).mockReset();
  store = { fetchProjects: vi.fn(), createProject: vi.fn(), deleteProject: vi.fn(), bulkDeleteForce: vi.fn() };
  vi.mocked(useProjectStore).mockReturnValue({
    projects: [project], loading: false, error: null, ...store,
  } as unknown as ReturnType<typeof useProjectStore>);
});

const openDeleteDialog = async () => {
  render(<ProjectsPage />);
  fireEvent.click(screen.getByRole("button", { name: /^Löschen/ }));
  return screen.findByRole("dialog");
};

describe("Projekte archivieren", () => {
  it("archiviert statt zu loeschen", async () => {
    const dialog = await openDeleteDialog();
    fireEvent.click(within(dialog).getByTestId("archive-project"));
    await waitFor(() => expect(projectsApi.archive).toHaveBeenCalledWith(3));
    expect(store.deleteProject).not.toHaveBeenCalled();
    expect(await screen.findByText('Projekt "Retoure" wurde archiviert.')).toBeInTheDocument();
  });

  it("speichert die Archivdatei und loescht erst danach", async () => {
    const dialog = await openDeleteDialog();
    fireEvent.click(within(dialog).getByTestId("archive-file-delete"));
    await waitFor(() => expect(store.deleteProject).toHaveBeenCalledWith(3));
    expect(projectsApi.downloadArchive).toHaveBeenCalledWith(3, "Retoure");
    expect(vi.mocked(projectsApi.downloadArchive).mock.invocationCallOrder[0])
      .toBeLessThan(store.deleteProject.mock.invocationCallOrder[0]);
  });

  it("loescht nicht, wenn die Archivdatei nicht erzeugt werden konnte", async () => {
    vi.mocked(projectsApi.downloadArchive).mockRejectedValue(new Error("kaputt"));
    const dialog = await openDeleteDialog();
    fireEvent.click(within(dialog).getByTestId("archive-file-delete"));
    await waitFor(() => expect(projectsApi.downloadArchive).toHaveBeenCalled());
    expect(store.deleteProject).not.toHaveBeenCalled();
  });

  it("zeigt das Archiv mit Wiederherstellen und ohne Archiv-Angebot beim endgueltigen Loeschen", async () => {
    render(<ProjectsPage />);
    const archive = await screen.findByTestId("project-archive");
    expect(within(archive).getByText("Archiv (1)")).toBeInTheDocument();
    fireEvent.click(within(archive).getByRole("button", { name: /Wiederherstellen/ }));
    await waitFor(() => expect(projectsApi.unarchive).toHaveBeenCalledWith(7));
    fireEvent.click(within(archive).getByRole("button", { name: /Endgültig löschen/ }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).queryByTestId("archive-project")).toBeNull();
  });

  it("importiert eine Archivdatei und meldet die Umbenennung", async () => {
    vi.mocked(projectsApi.importArchive).mockResolvedValue({ projectId: 9, projectName: "Retoure (wiederhergestellt)", renamed: true });
    render(<ProjectsPage />);
    const file = new File(["zip"], "Retoure.great-archiv.zip", { type: "application/zip" });
    fireEvent.change(screen.getByTestId("import-archive-input"), { target: { files: [file] } });
    await waitFor(() => expect(projectsApi.importArchive).toHaveBeenCalledWith(file));
    expect(await screen.findByText(/als "Retoure \(wiederhergestellt\)" angelegt/)).toBeInTheDocument();
  });
});
