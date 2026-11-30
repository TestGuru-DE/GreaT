// REQ-4001: Auth-API-Calls (JWT-Tokens in httpOnly-Cookies)
// Cookies werden automatisch vom Browser mitgesendet (withCredentials: true)
import { authClient } from "./client";

export interface AuthResponse {
  user_id: number;
  username: string;
  role: string;
  message: string;
}

export interface UserInfo {
  user_id: number; // so liefert /auth/me die ID
  username: string;
  role: string;
  is_active: boolean;
  password_change_required?: boolean;
  language?: "de" | "en" | null;
}

export const authApi = {
  login: async (username: string, password: string): Promise<AuthResponse> => {
    const formData = new URLSearchParams();
    formData.append("username", username);
    formData.append("password", password);
    const { data } = await authClient.post<AuthResponse>("/login", formData, {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
    return data;
  },

  logout: async (): Promise<void> => {
    await authClient.post("/logout");
  },

  refresh: async (): Promise<void> => {
    await authClient.post("/refresh");
  },

  me: async (): Promise<UserInfo> => {
    const { data } = await authClient.get<UserInfo>("/me");
    return data;
  },

  // REQ-4027 AK-6: Statusabfrage fuer Erststart-Hinweis (ohne Authentifizierung)
  getFirstStartHint: async (): Promise<{ show_hint: boolean }> => {
    const { data } = await authClient.get<{ show_hint: boolean }>("/first-start-hint");
    return data;
  },

  // REQ-4028 AK-3: Selbst-Passwortwechsel fuer alle Rollen
  changePassword: async (
    currentPassword: string,
    newPassword: string
  ): Promise<{ message: string }> => {
    const { data } = await authClient.post<{ message: string }>("/change-password", {
      current_password: currentPassword,
      new_password: newPassword,
    });
    return data;
  },

  // REQ-6005: Sprachpraferenz speichern
  setLanguage: async (lang: "de" | "en"): Promise<{ language: string | null }> => {
    const { data } = await authClient.put<{ language: string | null }>("/me/preferences", {
      language: lang,
    });
    return data;
  },
};

// Einsteiger-Tour: Fortschritt des angemeldeten Nutzers
export interface TourState {
  seen: boolean;
  dismissed: boolean;
  completed: string[];
}

export const tourApi = {
  get: async (): Promise<TourState> => (await authClient.get<TourState>("/me/tour")).data,
  update: async (patch: { seen?: boolean; dismissed?: boolean }): Promise<TourState> =>
    (await authClient.put<TourState>("/me/tour", patch)).data,
  complete: async (lesson: string): Promise<TourState> =>
    (await authClient.post<TourState>("/me/tour/complete", { lesson })).data,
  reset: async (): Promise<TourState> => (await authClient.post<TourState>("/me/tour/reset")).data,
};

// Legacy exports for backwards compatibility during migration
export const login = authApi.login;
export const logout = authApi.logout;
export const refreshToken = authApi.refresh;
export const me = authApi.me;
export const getFirstStartHint = authApi.getFirstStartHint;
export const changePassword = authApi.changePassword;