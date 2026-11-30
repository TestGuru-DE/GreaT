// REQ-4023: Projektfreigaben (Mitglieder eines Projekts)
import api from "./client";

export type MemberRole = "editor" | "viewer";

export interface Member {
  user_id: number;
  username?: string;
  role: MemberRole;
}

export interface ShareableUser {
  id: number;
  username: string;
  role: string;
}

export const sharingApi = {
  getProjectMembers: async (projectId: number): Promise<Member[]> => {
    const { data } = await api.get<Member[]>(`/sharing/project/${projectId}/members`);
    return data;
  },

  /** Aktive Nutzer zur Auswahl beim Freigeben (nur fuer Admins und Editoren). */
  listUsers: async (): Promise<ShareableUser[]> => {
    const { data } = await api.get<ShareableUser[]>("/sharing/users");
    return data;
  },

  addProjectMember: async (projectId: number, userId: number, role: MemberRole = "viewer"): Promise<void> => {
    await api.post(`/sharing/project/${projectId}/members`, { user_id: userId, role });
  },

  updateProjectMember: async (projectId: number, userId: number, role: MemberRole): Promise<void> => {
    await api.patch(`/sharing/project/${projectId}/members/${userId}`, { role });
  },

  removeProjectMember: async (projectId: number, userId: number): Promise<void> => {
    await api.delete(`/sharing/project/${projectId}/members/${userId}`);
  },
};

// Legacy exports for backwards compatibility during migration
export const getProjectMembers = sharingApi.getProjectMembers;
export const addProjectMember = sharingApi.addProjectMember;
export const removeProjectMember = sharingApi.removeProjectMember;
