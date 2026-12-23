// REQ-1203: Typsicherer API-Client fuer alle FastAPI-Endpunkte
// REQ-1209, REQ-1213: Rename + Reorder Endpunkte
// B-43: Token-Refresh + ApiError-Interceptor
// REQ-6005: Accept-Language Header basierend auf i18n-Sprache
import axios from "axios";
import type { AxiosError, InternalAxiosRequestConfig } from "axios";
import type {
  Project, ProjectCreate,
  Category, CategoryCreate,
  Value, ValueCreate,
  GenerateRequest, GenerateResponse, TestCaseOut, RiskSummary, ResultCategory,
  ProjectAttachment, ProjectInfo, ProjectInfoResponse,
} from "../types";
// R-10: Gemeinsame Typen stehen in types/index.ts; hier nur weitergereicht (keine Doppeldefinition)
import type {
  ConstraintAtom, ConstraintGroup, ConstraintKind, ConstraintNode, ConstraintNot, ConstraintOp,
  CoverageResponse, CoverageStat, DecisionTableCause, DecisionTableEffect, DecisionTableRow,
  HeatmapCellData, HeatmapOverview, HeatmapPair, HeatmapResponse, LogicalConstraint, UncoveredTuple,
} from "../types";
export type {
  ConstraintAtom, ConstraintGroup, ConstraintKind, ConstraintNode, ConstraintNot, ConstraintOp,
  CoverageResponse, CoverageStat, DecisionTableCause, DecisionTableEffect, DecisionTableRow,
  HeatmapCellData, HeatmapOverview, HeatmapPair, HeatmapResponse, LogicalConstraint, UncoveredTuple,
};
import { ApiError } from './ApiError';
import { downloadBlob } from "../lib/classificationTreeExport";

const api = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
});

// Auth-Endpunkte liegen unter /auth/* (nicht /api/auth/*)
const authClient = axios.create({
  baseURL: "/auth",
  headers: { "Content-Type": "application/json" },
  withCredentials: true,
});

// REQ-6005: Accept-Language Header basierend auf aktueller i18n-Sprache
import i18n from "../i18n";

function getAcceptLanguage(): string {
  return i18n?.language ?? "de";
}

api.interceptors.request.use((config) => {
  config.headers["Accept-Language"] = getAcceptLanguage();
  return config;
});

authClient.interceptors.request.use((config) => {
  config.headers["Accept-Language"] = getAcceptLanguage();
  return config;
});

// B-43: Abgelaufenes Access-Token (15 min) per Refresh erneuern und die Anfrage einmal
// wiederholen. Gilt fuer beide Clients, auch fuer /auth/me beim Neuladen der Seite.
// Ein gemeinsamer Refresh fuer parallele Anfragen; jede Anfrage wird hoechstens
// einmal wiederholt (kein Endlos-Kreislauf, wenn der Refresh scheitert).
let refreshPromise: Promise<boolean> | null = null;

function refreshSession(): Promise<boolean> {
  if (!refreshPromise) {
    refreshPromise = authClient
      .post("/refresh")
      .then(() => true, () => false)
      .finally(() => { refreshPromise = null; });
  }
  return refreshPromise;
}

function isAuthRoute(url?: string): boolean {
  if (!url) return true;
  const path = url.toLowerCase().split('?')[0];
  return ['/login', '/refresh', '/logout'].some((p) => path.endsWith(p));
}

type RetryableConfig = InternalAxiosRequestConfig & { _retry?: boolean };
type ApiAxiosError = AxiosError<{ detail?: unknown }> & { config?: RetryableConfig };

function shouldRefresh(error: ApiAxiosError): error is ApiAxiosError & { config: RetryableConfig } {
  const config = error.config;
  return error.response?.status === 401 && !!config && !config._retry && !isAuthRoute(config.url);
}

/** Server-Code aus der Fehlerantwort: ein Wort wie "password_too_common" oder detail.code. */
function codeOf(detail: unknown): string | undefined {
  if (typeof detail === "string") return /^[a-z][a-z0-9_]*$/.test(detail) ? detail : undefined;
  if (detail && typeof detail === "object" && typeof (detail as { code?: unknown }).code === "string") {
    return (detail as { code: string }).code;
  }
  return undefined;
}

function toApiError(error: ApiAxiosError): ApiError {
  const detail = error.response?.data?.detail ?? error.message;
  return new ApiError(error.response?.status ?? 0, detail, codeOf(error.response?.data?.detail));
}

// Gescheiterter Refresh: Sitzung einmal beenden, auch wenn viele Anfragen gleichzeitig 401 bekommen.
// Bewusst ohne Auth-Store (vermeidet den Import-Kreis client → authStore → authApi → client);
// die Seite wird ohnehin neu geladen.
let endedRefresh: Promise<boolean> | null = null;

function endSession(failedRefresh: Promise<boolean>) {
  if (endedRefresh === failedRefresh) return;
  endedRefresh = failedRefresh;
  authClient.post("/logout").catch(() => {});
  window.location.href = '/login?reason=session_expired';
}

api.interceptors.response.use(
  (res) => res,
  async (error: ApiAxiosError) => {
    if (shouldRefresh(error)) {
      error.config._retry = true;
      const refresh = refreshSession();
      if (await refresh) return api(error.config);
      endSession(refresh);
    }

    // B-42: 403 password_change_required -> Redirect (REQ-4028)
    // Auf der Passwortseite selbst nicht erneut umleiten: Nebenbei geladene Daten (Update-Hinweis,
    // Tour) bekommen dort ebenfalls 403, und ein Voll-Reload wuerde die Seite endlos neu laden.
    const detail = error.response?.data?.detail;
    if (error.response?.status === 403 && detail === "password_change_required") {
      // Schraegstrich am Ende ignorieren (z. B. von einem Reverse-Proxy ergaenzt)
      if (window.location.pathname.replace(/\/+$/, "") !== "/account/password") {
        window.location.href = "/account/password";
      }
    }

    throw toApiError(error);
  }
);

// B-43 / N-01: Auth-Client erneuert die Sitzung ebenfalls und liefert ApiError
// (Nachricht = Server-Code bzw. -Meldung statt "Request failed with status code ...").
authClient.interceptors.response.use(
  (res) => res,
  async (error: ApiAxiosError) => {
    if (shouldRefresh(error)) {
      error.config._retry = true;
      if (await refreshSession()) return authClient(error.config);
    }
    throw toApiError(error);
  }
);

// --- Projekte ---
export const projectsApi = {
  list: () => api.get<Project[]>("/projects").then((r) => r.data),
  create: (data: ProjectCreate) =>
    api.post<Project>("/projects", data).then((r) => r.data),
  // Ohne force: der Server lehnt das Loeschen ab (409), solange Generierungen existieren; nur forceDelete erzwingt
  delete: (id: number) =>
    api.delete<{ok: boolean}>("/projects/" + id).then((r) => r.data),
  // REQ-4021: Umbenennen mit Versionspruefung (version weglassen = ohne Pruefung)
  update: (id: number, data: { name: string; version?: number }) =>
    api.put<Project>("/projects/" + id, data).then((r) => r.data),
  forceDelete: (id: number) =>
    api.delete<{ok: boolean}>("/projects/" + id, {params: {force: true}}).then((r) => r.data),
  
  bulkDeleteForce: (ids: number[]) =>
    api.post<{deleted: number; blocked: number[]}>("/projects/bulk-delete-force", { project_ids: ids }).then((r) => r.data),

  // Archivieren: ausgeblendet und schreibgeschuetzt, wiederherstellbar
  listArchived: () => api.get<Project[]>("/projects", { params: { archived: true } }).then((r) => r.data),
  archive: (id: number) => api.post<Project>("/projects/" + id + "/archive").then((r) => r.data),
  unarchive: (id: number) => api.post<Project>("/projects/" + id + "/unarchive").then((r) => r.data),
  /** Vollstaendige Archivdatei herunterladen (Modell, Generierungen, Projektinformationen, Anhaenge) */
  downloadArchive: async (id: number, name: string) => {
    const r = await api.get<Blob>("/projects/" + id + "/archive-file", { responseType: "blob" });
    const safe = name.replace(/[\\/:*?"<>|]+/g, "_").trim() || "projekt";
    downloadBlob(new Blob([r.data], { type: "application/zip" }), `${safe}.great-archiv.zip`);
  },
  importArchive: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return api.post<{ projectId: number; projectName: string; renamed: boolean }>("/projects/import-archive", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },
};

// --- Projektgruppen ---
export interface ProjectGroup {
  id: number;
  name: string;
  project_ids: number[];
  created_by: number | null;
}

export const groupsApi = {
  list: () => api.get<ProjectGroup[]>("/project-groups").then((r) => r.data),
  create: (name: string) => api.post<ProjectGroup>("/project-groups", { name }).then((r) => r.data),
  rename: (id: number, name: string) => api.put<ProjectGroup>(`/project-groups/${id}`, { name }).then((r) => r.data),
  remove: (id: number) => api.delete(`/project-groups/${id}`).then(() => undefined),
  /** Projekte einer Gruppe zuordnen; groupId null nimmt sie aus ihrer Gruppe. */
  assign: (projectIds: number[], groupId: number | null) =>
    api.post("/project-groups/assign", { project_ids: projectIds, group_id: groupId }).then((r) => r.data),
};

// --- Kategorien ---
export const categoriesApi = {
  list: (projectId: number) =>
    api.get<Category[]>("/projects/" + projectId + "/categories").then((r) => r.data),
  create: (projectId: number, data: CategoryCreate) =>
    api.post<Category>("/projects/" + projectId + "/categories", data).then((r) => r.data),
  // REQ-6001 AK-10: force=true bestaetigt, dass verweisende Constraints ungueltig werden
  delete: (categoryId: number, force = false) =>
    (force
      ? api.delete<{ok: boolean}>("/categories/" + categoryId, { params: { force: true } })
      : api.delete<{ok: boolean}>("/categories/" + categoryId)
    ).then((r) => r.data),

  updateProperties: (valueId: number, props: { risk_weight?: number; vtype?: string; allowed?: boolean }) =>
    api.patch<Value>("/values/" + valueId + "/properties", props).then((r) => r.data),
  setDefault: (valueId: number) =>
    api.patch<Value>("/values/" + valueId + "/set-default").then((r) => r.data),
  unsetDefault: (valueId: number) =>
    api.patch<Value>("/values/" + valueId + "/unset-default").then((r) => r.data),

  // REQ-6016: Hierarchische Klassen
  getHierarchy: (categoryId: number) =>
    api.get<import("../types").CategoryHierarchyResponse>("/categories/" + categoryId + "/hierarchy").then((r) => r.data),
};

// --- Werte ---
export interface ValueBulkItem { id: number; risk_weight?: number; allowed?: boolean }

export const valuesApi = {
  list: (categoryId: number) =>
    api.get<Value[]>("/categories/" + categoryId + "/values").then((r) => r.data),
  create: (categoryId: number, data: ValueCreate) =>
    api.post<Value>("/categories/" + categoryId + "/values", data).then((r) => r.data),
  // REQ-6001 AK-10: force=true bestaetigt, dass verweisende Constraints ungueltig werden
  delete: (valueId: number, force = false) =>
    (force
      ? api.delete<{ok: boolean}>("/values/" + valueId, { params: { force: true } })
      : api.delete<{ok: boolean}>("/values/" + valueId)
    ).then((r) => r.data),
  // Massenbearbeitung: Werteliste anlegen (vorhandene/doppelte werden uebersprungen)
  createBulk: (categoryId: number, values: string[]) =>
    api.post<{ created: Value[]; skipped: string[] }>("/categories/" + categoryId + "/values/bulk", { values })
      .then((r) => r.data),
  // Massenbearbeitung: Risiko/Fehlerwert fuer mehrere Werte (je Wert eigene Angaben)
  updateBulk: (projectId: number, items: ValueBulkItem[]) =>
    api.patch<Value[]>("/projects/" + projectId + "/values/properties", { items }).then((r) => r.data),
  // Massenbearbeitung: mehrere Werte loeschen; force wie beim einzelnen Loeschen
  deleteBulk: (projectId: number, valueIds: number[], force = false) =>
    api.post<{ ok: boolean; deleted: number[] }>("/projects/" + projectId + "/values/delete", { value_ids: valueIds, force })
      .then((r) => r.data),
  // REQ-6006 / BUG C-17: Reihenfolge der Werte (alle Wert-IDs der Kategorie)
  reorder: (categoryId: number, order: number[]) =>
    api.patch<{ ok: boolean }>("/categories/" + categoryId + "/values/reorder", { order }).then((r) => r.data),
};

// REQ-6006 / BUG C-19: Manuellen Testfall gegen Regeln und Constraints pruefen
export interface TestcaseCheckResult {
  valid: boolean;
  completable: boolean;
  violations: string[];
}
export const testcaseCheckApi = {
  check: (projectId: number, assignment: Record<string, string>) =>
    api.post<TestcaseCheckResult>(`/projects/${projectId}/testcases/check`, { assignment }).then((r) => r.data),
};

// --- Generierung ---
export interface GenerationSummary {
  id: number;
  strategy: string;
  name: string;
  created_at: string;
  testcase_count: number;
  coverage_2wise_pct?: number | null;  // REQ-6008: gespeicherte 2-wise-Abdeckung (sofern berechnet)
  params?: GenerationParams | null;    // gespeicherte Parameter (fehlt bei älteren Generierungen)
  created_by_name?: string | null;
  model_changed?: boolean | null;      // Modell seit der Generierung geändert (null: kein Modellstand gespeichert)
  // Stabile Neugenerierung: Basis (Name fehlt, wenn gelöscht) und Zahlen
  base_generation_id?: number | null;
  base_generation_name?: string | null;
  delta_counts?: DeltaCounts | null;
  value_updates?: number;              // Wertreferenzierung: Testfall-Werte mit offener Wertänderung
}

// Wertreferenzierung: umbenannte Werte, die in Testfällen noch den alten Text haben
export interface ValueUpdateGeneration { id: number; name: string; testcases: number; }
export interface ValueUpdateItem {
  value_id: number;
  category_id: number;
  category_name: string | null;
  old_value: string;
  new_value: string;
  testcases: number;
  generations: ValueUpdateGeneration[];
}
export interface ValueUpdateSelection { value_id: number; old_value: string; generation_ids?: number[]; }
export interface ValueUpdateApplyResult { change_set_id: number | null; updated: number; generations: number[]; }
export interface ValueUpdateRevertResult { reverted: number; skipped: number; }

export const valueUpdatesApi = {
  list: (projectId: number) =>
    api.get<{ items: ValueUpdateItem[] }>(`/projects/${projectId}/value-updates`).then((r) => r.data.items),
  apply: (projectId: number, items: ValueUpdateSelection[]) =>
    api.post<ValueUpdateApplyResult>(`/projects/${projectId}/value-updates/apply`, { items }).then((r) => r.data),
  revert: (projectId: number, changeSetId: number) =>
    api.post<ValueUpdateRevertResult>(`/projects/${projectId}/value-updates/change-sets/${changeSetId}/revert`)
      .then((r) => r.data),
};

interface DeltaCounts { unchanged: number; changed: number; new: number; removed: number; }
interface RegenerateResult { generation_id: number; counts: DeltaCounts; warnings: string[]; }
interface RemovedTestcase {
  name: string;
  values: Record<string, string>;
  reason: "not_repairable" | "duplicate";
  same_as?: string;
}
export interface GenerationDelta {
  generation_id: number;
  base_generation_id: number | null;
  base_generation_name: string | null;
  counts: DeltaCounts;
  removed: RemovedTestcase[];
}

// Unterschiede zwischen dem Modellstand einer Generierung und dem aktuellen Modell
export interface ModelChange {
  change: "added" | "removed" | "renamed" | "modified" | "reordered";
  name: string;
  old_name?: string;
  category?: string;
  fields?: { field: string; old: unknown; new: unknown }[];
  type?: string;
  if_category?: string;
  if_value?: string;
  then_category?: string;
  then_value?: string;
}
export type ModelChangeKind = "categories" | "values" | "rules" | "constraints" | "oracle_rules";
export interface ModelDiff {
  generation_id: number;
  available: boolean;
  changed: boolean | null;
  changes: Record<ModelChangeKind, ModelChange[]> | null;
}

// Gespeicherte Parameter einer Generierung, genau so wieder an /generate übergebbar
export interface GenerationParams extends GenerateRequest {
  seeds?: Record<string, string | null>[];
}

// REQ-3051: Testcases Response mit risk_summary
interface TestcasesResponse {
  testcases: TestCaseOut[];
  risk_summary: RiskSummary;
  result_categories: ResultCategory[];
}

export const generateApi = {
  run: (projectId: number, req: GenerateRequest) =>
    api.post<GenerateResponse>("/projects/" + projectId + "/generate", req).then((r) => r.data),
  getTestcases: (generationId: number) =>
    api.get<TestcasesResponse>("/generations/" + generationId + "/testcases").then((r) => r.data),
  riskDistribution: (projectId: number, count?: number) =>
    api.get<RiskDistribution>("/projects/" + projectId + "/risk-distribution", { params: count ? { count } : {} })
      .then((r) => r.data),
  listGenerations: (projectId: number) =>
    // BUG R-03: Backend liefert eine Liste; altes Objektformat wird toleriert.
    api.get<GenerationSummary[] | { generations: GenerationSummary[] }>("/projects/" + projectId + "/generations")
      .then((r) => (Array.isArray(r.data) ? r.data : r.data.generations ?? [])),
  renameGeneration: (generationId: number, name: string) =>
    api.patch<GenerationSummary>("/generations/" + generationId + "/rename", { name }).then((r) => r.data),
  regenerateStable: (generationId: number) =>
    api.post<RegenerateResult>("/generations/" + generationId + "/regenerate").then((r) => r.data),
  delta: (generationId: number) =>
    api.get<GenerationDelta>("/generations/" + generationId + "/delta").then((r) => r.data),
  exportDelta: (generationId: number, format: "csv" | "json", scope: "delta" | "all", lang: string) =>
    api.get<Blob>("/generations/" + generationId + "/delta/export",
      { params: { format, scope, lang }, responseType: "blob" }).then((r) => r.data),
  modelDiff: (generationId: number) =>
    api.get<ModelDiff>("/generations/" + generationId + "/model-diff").then((r) => r.data),
  deleteGeneration: (generationId: number) =>
    api.delete<{ok: boolean}>("/generations/" + generationId).then((r) => r.data),
  /** Löschen mit signiertem Schnappschuss für Rückgängig */
  deleteGenerationForUndo: (generationId: number) =>
    api.delete<{ ok: boolean; restore: GenerationRestoreData }>("/generations/" + generationId, { params: { undo: true } })
      .then((r) => r.data.restore),
  restoreGeneration: (projectId: number, data: GenerationRestoreData) =>
    api.post<{ id: number; name: string | null }>(`/projects/${projectId}/generations/restore`, data).then((r) => r.data),
  updateAssignment: (testcaseId: number, categoryName: string, value: string) =>
    api.patch<{ testcase_id: number; category_name: string; value: string }>(
      "/testcases/" + testcaseId + "/assignments",
      { category_name: categoryName, value },
    ).then((r) => r.data),
  /** Testfall umbenennen (Name je Generierung eindeutig) */
  renameTestcase: (testcaseId: number, name: string) =>
    api.patch<{ id: number; name: string }>("/testcases/" + testcaseId + "/name", { name }).then((r) => r.data),
  /** Alle Testfaelle einer Generierung fortlaufend benennen: "<prefix> <start>", ... */
  renameAllTestcases: (generationId: number, prefix: string, start = 1) =>
    api.post<{ count: number; names: string[] }>(
      "/generations/" + generationId + "/testcases/rename", { prefix, start },
    ).then((r) => r.data),
  // REQ-6011: Export generation in various formats via Blob download
  exportGeneration: (generationId: number, format: string, lang?: string) => {
    const params: Record<string, string> = {};
    if (lang) params.lang = lang;
    return api.get(`/generations/${generationId}/export/${format}`, {
      params,
      responseType: "blob",
    }).then((r) => r.data);
  },
};

// --- Rename + Reorder (REQ-1209, REQ-1213) ---
export const renameApi = {
  // version: bekannter Stand; hat jemand anderes die Kategorie inzwischen geaendert, antwortet der Server mit 409
  category: (categoryId: number, name: string, version?: number) =>
    api.patch<Category>("/categories/" + categoryId + "/rename", version === undefined ? { name } : { name, version })
      .then((r) => r.data),
  value: (valueId: number, value: string) =>
    api.patch<Value>("/values/" + valueId + "/rename", { value }).then((r) => r.data),
};

// --- Category Properties (REQ-4016) ---

export const categoryPropertiesApi = {
  // REQ-5002: Kategorie-Typ standard | cause | effect
  updateCategoryType: (categoryId: number, category_type: "standard" | "cause" | "effect") =>
    api.patch<Category>("/categories/" + categoryId + "/properties", { category_type }).then((r) => r.data),
  /** Kategoriegewicht 1-10 fuer die risikobasierte Generierung */
  updateRiskWeight: (categoryId: number, risk_weight: number) =>
    api.patch<Category>("/categories/" + categoryId + "/properties", { risk_weight }).then((r) => r.data),
};

/** Verteilung der risikobasierten Generierung (Anteile und Fokus-Testfaelle je Wert) */
export interface RiskDistribution {
  suggested_count: number;
  count: number;
  categories: { name: string; weight: number; share: number }[];
  values: { category: string; value: string; weight: number; share: number; focus: number }[];
}

export const reorderApi = {
  categories: (projectId: number, order: number[]) =>
    api.patch("/projects/" + projectId + "/categories/reorder", { order }).then((r) => r.data),
};

export default api;



// export interface DataClass { ... }
// export interface DataClassValue { ... }
// export const dataclassApi = { ... }

export interface Rule {
  id: number;
  type: string;
  name?: string | null;
  if_category_id: number;
  if_value: string;
  then_category_id: number;
  then_value: string;
  then_values_json: string | null;
}

interface RuleInput {
  type: string;
  name?: string;
  if_category_id: number;
  if_value: string;
  then_category_id: number;
  then_value?: string;
  then_values?: string[];
}

/** Antwort nach dem Speichern: Widersprüche und Werte, die durch die Regeln nie vorkommen können */
export interface RuleSaved extends Rule {
  conflict_with: number[];
  unreachable_values: { category: string; value: string }[];
  unsatisfiable: boolean;
  check_incomplete: boolean;
}

export const rulesApi = {
  list: (projectId: number) =>
    api.get<Rule[]>("/projects/" + projectId + "/rules").then((r) => r.data),
  create: (projectId: number, data: RuleInput) =>
    api.post<RuleSaved>("/projects/" + projectId + "/rules", data).then((r) => r.data),
  update: (projectId: number, ruleId: number, data: RuleInput) =>
    api.put<RuleSaved>("/projects/" + projectId + "/rules/" + ruleId, data).then((r) => r.data),
  delete: (projectId: number, ruleId: number) =>
    api.delete("/projects/" + projectId + "/rules/" + ruleId).then((r) => r.data),
};

// REQ-4018: Hierarchische Datenklassen (DataNodes)
export const datanodesApi = {
  getTree: () => api.get<import("../types").DataNode[]>("/datanodes/tree").then((r) => r.data),
  create: (data: Partial<import("../types").DataNode>) =>
    api.post<import("../types").DataNode>("/datanodes", data).then((r) => r.data),
  delete: (nodeId: number) => api.delete("/datanodes/" + nodeId).then((r) => r.data),
  addValue: (nodeId: number, value: string, sort_order?: number) =>
    api.post<import("../types").DataNodeValue>("/datanodes/" + nodeId + "/values", { value, sort_order: sort_order ?? 0 }).then((r) => r.data),
  deleteValue: (nodeId: number, valueId: number) =>
    api.delete("/datanodes/" + nodeId + "/values/" + valueId).then((r) => r.data),
  importBugMagnet: () =>
    api.post<{ status: string; nodes_created: number }>("/datanodes/bugmagnet-import").then((r) => r.data),
  getBugMagnetStatus: () =>
    api.get<{ imported: boolean }>("/datanodes/bugmagnet-status").then((r) => r.data),
  
  importUser: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return api.post<{ imported: number }>("/datanodes/import-user", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },
};

// --- Entscheidungstabelle (aus decisionTableStore.ts ausgelagert) ---



export interface DecisionTableChecksum {
  checksum: number;
  expected: number;
  status: string;
  message: string;
}

export interface DecisionTableContradiction {
  rule_a: number;
  rule_b: number;
  message: string;
}

export interface DecisionTableGap {
  combination: Record<string, string>;
  message: string;
}

interface DecisionTableSavedState {
  causes: DecisionTableCause[];
  effects: DecisionTableEffect[];
  rules: DecisionTableRow[];
  effect_mode: "binary" | "text";
  saved: boolean;
  stale: boolean;
  updated_at: string | null;
}

export const decisionTableApi = {
  generate: (projectId: number, data: {
    effect_mode?: string;
    enable_override?: boolean;
    priorities?: Record<string, number>;
  }) =>
    api.post<{ causes: DecisionTableCause[]; effects: DecisionTableEffect[]; rules: DecisionTableRow[]; canGenerate: boolean }>(
      "/decision-table/generate",
      { project_id: projectId, ...data }
    ).then((r) => r.data),

  collapse: (projectId: number) =>
    api.post<{ rules: DecisionTableRow[]; collapsed_count: number }>(
      "/decision-table/collapse",
      { project_id: projectId }
    ).then((r) => r.data),

  loadCategories: (projectId: number) =>
    api.get<{ causes: DecisionTableCause[]; effects: DecisionTableEffect[] }>(
      `/decision-table/categories/${projectId}`
    ).then((r) => r.data),

  validate: (projectId: number) =>
    api.post<{
      checksum: DecisionTableChecksum | null;
      contradictions: DecisionTableContradiction[];
      gaps: DecisionTableGap[];
    }>(
      "/decision-table/validate",
      { project_id: projectId }
    ).then((r) => r.data),

  // Gespeicherte Tabelle (Regeln mit Ursachen und Wirkungen)
  getState: (projectId: number) =>
    api.get<DecisionTableSavedState>(`/decision-table/state/${projectId}`).then((r) => r.data),

  saveState: (projectId: number, rules: DecisionTableRow[], effectMode: "binary" | "text") =>
    api.put<DecisionTableSavedState>(`/decision-table/state/${projectId}`, { rules, effect_mode: effectMode })
      .then((r) => r.data),

  // Ein Testfall je Regel; danach stehen alle Exportformate der Generierung zur Verfuegung
  toTestcases: (projectId: number) =>
    api.post<{ generation_id: number; count: number; name: string }>(`/decision-table/testcases/${projectId}`)
      .then((r) => r.data),

  // Tabelle als Datei (Regeln als Spalten)
  exportTable: (projectId: number, format: "csv" | "xlsx" | "markdown") =>
    api.get<Blob>(`/decision-table/export/${projectId}/${format}`, { responseType: "blob" }).then((r) => r.data),

  // REQ-5018: Cause-Effect-Graph
  getGraph: (projectId: number) =>
    api.get<{ causes: DecisionTableCause[]; effects: DecisionTableEffect[]; edges: { from: string; to: string; type: string; label: string }[] }>(
      `/decision-table/graph/${projectId}`
    ).then((r) => r.data),
};

// --- Constraints (aus ConstraintDialog.tsx ausgelagert) ---
export interface Constraint {
  id: number;
  type: string;
  targets: number[] | { from: number; to: number };
  description?: string;
}

export const constraintsApi = {
  list: (projectId: number) =>
    api.get<Constraint[]>(`/decision-table/constraints/${projectId}`).then((r) => r.data),

  create: (projectId: number, data: {
    constraint_type: string;
    targets: number[] | { from: number; to: number };
    description?: string;
  }) =>
    api.post<Constraint>("/decision-table/constraints", {
      project_id: projectId,
      ...data,
    }).then((r) => r.data),

  delete: (id: number) =>
    api.delete(`/decision-table/constraints/${id}`).then((r) => r.data),
};

// --- Backup / Reset (aus SettingsPage.tsx ausgelagert) ---
export const backupApi = {
  // Backup erstellen (optional mit Passwort)
  create: (password?: string) => {
    const config = { responseType: "blob" as const };
    if (password) {
      return api.post<Blob>("/backup", { password }, config).then((r) => r.data);
    }
    return api.get<Blob>("/backup", config).then((r) => r.data);
  },

  // Backup wiederherstellen; ersetzt alle Daten, daher mit dem Anmeldepasswort bestaetigt
  restore: (file: File, password: string | undefined, currentPassword: string) => {
    const fd = new FormData();
    fd.append("file", file);
    if (password) fd.append("password", password);
    fd.append("current_password", currentPassword);
    return api.post<{ projects_restored: number }>("/backup/restore", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },

  // Datenbank zuruecksetzen (Bestaetigung mit dem Anmeldepasswort)
  reset: (currentPassword: string) =>
    api.post<{ default_admin_created: boolean; default_admin_username?: string }>(
      "/backup/reset", { current_password: currentPassword }).then((r) => r.data),
};
// Export authClient for auth endpoints (baseURL: /auth, not /api)
export { authClient };

// --- REQ-6001: Logische Constraints (ADR-020 AST-Format) ---
// NEU: logicalConstraintsApi – bestehendes constraintsApi (REQ-5012) bleibt unveraendert







/** Signierter Schnappschuss einer gelöschten Generierung (nur zum Zurückgeben an den Server) */
export interface GenerationRestoreData {
  data: Record<string, unknown>;
  signature: string;
}

export interface ConstraintCreatePayload {
  name: string;
  kind: ConstraintKind;
  expression: ConstraintNode;
  consequence?: ConstraintNode;
}

interface ConstraintUpdatePayload {
  name?: string;
  kind?: ConstraintKind;
  expression?: ConstraintNode;
  consequence?: ConstraintNode | null;
  is_valid?: boolean;
}

interface ConstraintValidateResponse {
  is_valid: boolean;
  errors: string[];
}

// Orakel-Regeln: WENN Bedingung ueber Eingaben DANN Ergebniskategorie = Wert
export interface OracleRule {
  id: number;
  project_id: number;
  name: string;
  order_index: number;
  /** null = gilt immer (Sonst-Regel) */
  condition: ConstraintNode | null;
  result_category_id: number;
  result_category_name?: string | null;
  result_value: string;
  is_valid: boolean;
  last_modified_at?: string | null;
  last_modified_by_name?: string | null;
}

interface OracleRulePayload {
  name: string;
  condition: ConstraintNode | null;
  result_category_id: number;
  result_value: string;
}

interface OracleApplyResult {
  filled: number;
  cleared: number;
  manual_kept: number;
  testcases: number;
}

export type OracleIssueKind = "missing" | "conflict" | "manual_differs" | "stale";

export interface OracleCheckIssue {
  testcase_id: number;
  testcase_name: string | null;
  category_id: number;
  category_name: string;
  kind: OracleIssueKind;
  value: string;
  rules: { id: number; name: string; value: string }[];
}

export interface OracleCheckResult {
  testcases: number;
  counts: Record<OracleIssueKind, number>;
  issues: OracleCheckIssue[];
  invalid_rules: { id: number; name: string }[];
}

export const oracleRulesApi = {
  list: (projectId: number) =>
    api.get<OracleRule[]>(`/v1/projects/${projectId}/oracle-rules`).then((r) => r.data),
  create: (projectId: number, data: OracleRulePayload) =>
    api.post<OracleRule>(`/v1/projects/${projectId}/oracle-rules`, data).then((r) => r.data),
  update: (projectId: number, ruleId: number, data: OracleRulePayload) =>
    api.put<OracleRule>(`/v1/projects/${projectId}/oracle-rules/${ruleId}`, data).then((r) => r.data),
  remove: (projectId: number, ruleId: number) =>
    api.delete(`/v1/projects/${projectId}/oracle-rules/${ruleId}`).then(() => undefined),
  reorder: (projectId: number, ids: number[]) =>
    api.put<OracleRule[]>(`/v1/projects/${projectId}/oracle-rules/order`, { ids }).then((r) => r.data),
  fromRule: (projectId: number, ruleId: number) =>
    api.post<OracleRule>(`/v1/projects/${projectId}/oracle-rules/from-rule/${ruleId}`).then((r) => r.data),
  apply: (projectId: number, generationId: number) =>
    api.post<OracleApplyResult>(`/v1/projects/${projectId}/generations/${generationId}/apply-oracle`).then((r) => r.data),
  check: (projectId: number, generationId: number) =>
    api.get<OracleCheckResult>(`/v1/projects/${projectId}/generations/${generationId}/oracle-check`).then((r) => r.data),
};

export const logicalConstraintsApi = {
  list: (projectId: number) =>
    api.get<LogicalConstraint[]>(`/v1/projects/${projectId}/constraints`).then((r) => r.data),

  get: (projectId: number, cid: number) =>
    api.get<LogicalConstraint>(`/v1/projects/${projectId}/constraints/${cid}`).then((r) => r.data),

  create: (projectId: number, data: ConstraintCreatePayload) =>
    api.post<LogicalConstraint>(`/v1/projects/${projectId}/constraints`, data).then((r) => r.data),

  update: (projectId: number, cid: number, data: ConstraintUpdatePayload) =>
    api.put<LogicalConstraint>(`/v1/projects/${projectId}/constraints/${cid}`, data).then((r) => r.data),

  delete: (projectId: number, cid: number) =>
    api.delete(`/v1/projects/${projectId}/constraints/${cid}`).then((r) => r.data),

  validate: (projectId: number, data: ConstraintCreatePayload) =>
    api.post<ConstraintValidateResponse>(`/v1/projects/${projectId}/constraints/validate`, data).then((r) => r.data),
};

// ============================================================================
// REQ-6008: Coverage API
// ============================================================================








// Abdeckungskurve: Abdeckung nach den ersten N Testfaellen
export interface CoverageCurve {
  generation_id: number;
  t: number;
  possible: number;
  points: { n: number; covered: number; pct: number }[];
  n_80: number | null;
  n_100: number | null;
}

export const coverageApi = {
  getCurve: (generationId: number, t: number = 2) =>
    api.get<CoverageCurve>(`/generations/${generationId}/coverage/curve`, { params: { t } }).then((r) => r.data),

  getCoverage: (generationId: number, t: number = 2) =>
    api.get<CoverageResponse>(`/generations/${generationId}/coverage`, { params: { t } }).then((r) => r.data),

  getHeatmap: (generationId: number, catA: string, catB: string) =>
    api.get<HeatmapResponse>(`/generations/${generationId}/coverage/pair`, { params: { a: catA, b: catB } }).then((r) => r.data),

  getUncoveredTuples: (generationId: number, t: number = 2, format: "json" | "csv" = "json") => {
    if (format === "csv") {
      return api.get(`/generations/${generationId}/coverage/missing`, {
        params: { t, format: "csv" },
        responseType: "blob",
      }).then((r) => r.data);
    }
    return api.get<{ generation_id: number; t: number; tuples: UncoveredTuple[]; total: number }>(
      `/generations/${generationId}/coverage/missing`,
      { params: { t, format: "json" } }
    ).then((r) => r.data);
  },
};

// ============================================================================
// REQ-6009: Seed API
// ============================================================================

import type {
  SeedSet,
  SeedSetList,
  SeedSetCreate,
  SeedSetUpdate,
  SeedCSVImportResponse,
  GapFillResponse,
} from "../types";

export const seedApi = {
  // CRUD
  list: (projectId: number) =>
    api.get<{ seed_sets: SeedSetList[] }>(`/projects/${projectId}/seed-sets`).then((r) => r.data.seed_sets),

  create: (projectId: number, data: SeedSetCreate) =>
    api.post<{ id: number; name: string; seed_count: number; warnings: string[] }>(
      `/projects/${projectId}/seed-sets`, data
    ).then((r) => r.data),

  get: (projectId: number, seedSetId: number) =>
    api.get<SeedSet>(`/projects/${projectId}/seed-sets/${seedSetId}`).then((r) => r.data),

  update: (projectId: number, seedSetId: number, data: SeedSetUpdate) =>
    api.put<{ id: number; name: string; seed_count: number; warnings: string[] }>(
      `/projects/${projectId}/seed-sets/${seedSetId}`, data
    ).then((r) => r.data),

  delete: (projectId: number, seedSetId: number) =>
    api.delete(`/projects/${projectId}/seed-sets/${seedSetId}`),

  // CSV Import
  importCsv: (projectId: number, name: string, file: File) => {
    const fd = new FormData();
    fd.append("name", name);
    fd.append("csv_content", file);
    return api.post<SeedCSVImportResponse>(
      `/projects/${projectId}/seed-sets/import-csv`, fd, {
        headers: { "Content-Type": "multipart/form-data" },
      }
    ).then((r) => r.data);
  },

  // Gap Fill
  // Ohne Strategie/Staerke gelten die der Generierung
  gapFill: (generationId: number, strategy?: string, tStrength?: number) =>
    api.post<GapFillResponse>(
      `/generations/${generationId}/gap-fill`,
      {},
      { params: { strategy, t_strength: tStrength } }
    ).then((r) => r.data),
};

// ============================================================================
// Updater (nur Admins)
// ============================================================================

export type UpdateMode = "off" | "check" | "auto";

interface UpdateReleaseInfo {
  version: string;
  name: string;
  notes: string;
  published_at: string;
  prerelease: boolean;
  url: string;
  installable: boolean;
  not_installable_reason: string | null;
}

export interface UpdateOverview {
  current_version: string;
  settings: { mode: UpdateMode; check_on_start: boolean; allow_prerelease: boolean };
  status: {
    last_check?: string;
    error?: string | null;
    latest?: UpdateReleaseInfo | null;
    update_available?: boolean;
    pending_version?: string;
    auto_error?: string;
  };
  install_kind: "git" | "package" | "frozen";
  public_key_present: boolean;
  pending: { version: string; backup?: { folder: string; files: string[] } | null } | null;
  last_result: { version: string; ok: boolean; message: string; at: string } | null;
  restart_supported: boolean;
}

export const updatesApi = {
  get: () => api.get<UpdateOverview>("/updates").then((r) => r.data),
  saveSettings: (settings: UpdateOverview["settings"]) =>
    api.put<UpdateOverview>("/updates/settings", settings).then((r) => r.data),
  check: () => api.post<UpdateOverview>("/updates/check").then((r) => r.data),
  prepare: (backup: boolean) => api.post<UpdateOverview>("/updates/prepare", { backup }).then((r) => r.data),
  restart: () => api.post<{ restarting: boolean }>("/updates/restart").then((r) => r.data),
};

// KI-Anbindung (Einstellungen; Verwaltung nur Admin)
export type AiKind = "openai" | "azure_openai" | "anthropic" | "gemini" | "mistral" | "openai_compatible";

export interface AiProvider {
  id: number;
  name: string;
  kind: AiKind;
  model: string;
  base_url: string | null;
  api_version: string | null;
  has_key: boolean;
  key_hint: string | null;
  approved: boolean;
  available_to_all: boolean;
  user_ids: number[];
  /** Temperatur der Antworten; null = Standard des Anbieters */
  temperature: number | null;
  cloud: boolean;
  updated_at: string | null;
}

export interface AiProviderInput {
  name: string;
  kind: AiKind;
  model: string;
  base_url?: string | null;
  api_version?: string | null;
  api_key?: string | null;
  clear_key?: boolean;
  approved: boolean;
  available_to_all: boolean;
  user_ids: number[];
  /** null = Standard des Anbieters (nichts mitschicken) */
  temperature?: number | null;
}

export interface AiTestResult {
  ok: boolean;
  code?: string;
  reply?: string;
  input_tokens?: number;
  output_tokens?: number;
}

interface AiLimits { per_analysis: number; per_month: number; }

export interface AiSettings {
  limits: AiLimits;
  month_usage: { input_tokens: number; output_tokens: number; total_tokens: number; calls: number };
}

export interface AiLogEntry {
  id: number;
  created_at: string;
  username: string | null;
  provider_name: string;
  model: string;
  purpose: string;
  input_tokens: number;
  output_tokens: number;
  success: boolean;
  error_code: string | null;
  duration_ms: number;
}

export type AiRole = "analyst" | "critic" | "merger";
export type AiChainName = "values" | "rules" | "review" | "split";

export interface AiChainStep {
  name: string;
  role: AiRole;
  provider_id: number | null;
  max_tokens: number;
  prompt_de: string;
  prompt_en: string;
}

export interface AiChain {
  chain: AiChainName;
  steps: AiChainStep[];
  is_default: boolean;
  placeholders: string[];
  max_steps: number;
}

export type AiChainDefaults = Record<AiRole, { prompt_de: string; prompt_en: string; max_tokens: number }>;

export interface AiTrialStep {
  index: number;
  role: AiRole;
  name: string;
  provider_name: string;
  model: string;
  output: string;
  input_tokens: number;
  output_tokens: number;
  truncated?: boolean;
  seconds?: number;
  /** Fingerabdruck der Prompt-Vorlage dieses Schritts (nur in gespeicherten Läufen) */
  prompt_hash?: string;
  max_tokens?: number;
}

export interface AiTrialResult {
  ok: boolean;
  code: string | null;
  failed_step: number | null;
  steps: AiTrialStep[];
  result: unknown;
  total_tokens: number;
}

export const aiApi = {
  listProviders: () => api.get<AiProvider[]>("/ai/providers").then((r) => r.data),
  createProvider: (data: AiProviderInput) => api.post<AiProvider>("/ai/providers", data).then((r) => r.data),
  updateProvider: (id: number, data: AiProviderInput) =>
    api.put<AiProvider>(`/ai/providers/${id}`, data).then((r) => r.data),
  deleteProvider: (id: number) => api.delete(`/ai/providers/${id}`).then(() => undefined),
  testProvider: (id: number) => api.post<AiTestResult>(`/ai/providers/${id}/test`).then((r) => r.data),
  getSettings: () => api.get<AiSettings>("/ai/settings").then((r) => r.data),
  saveLimits: (limits: AiLimits) => api.put<AiSettings>("/ai/settings", limits).then((r) => r.data),
  log: (limit = 50) => api.get<AiLogEntry[]>("/ai/log", { params: { limit } }).then((r) => r.data),
  getChain: (chain: AiChainName = "values") => api.get<AiChain>("/ai/chain", { params: { chain } }).then((r) => r.data),
  saveChain: (steps: AiChainStep[], chain: AiChainName = "values") =>
    api.put<AiChain>("/ai/chain", { steps }, { params: { chain } }).then((r) => r.data),
  resetChain: (chain: AiChainName = "values") =>
    api.delete<AiChain>("/ai/chain", { params: { chain } }).then((r) => r.data),
  chainDefaults: (chain: AiChainName = "values") =>
    api.get<AiChainDefaults>("/ai/chain/defaults", { params: { chain } }).then((r) => r.data),
  trialChain: (data: {
    provider_id: number; text: string; language: "de" | "en"; steps?: AiChainStep[]; chain?: AiChainName;
    categories?: string;
  }) => api.post<AiTrialResult>("/ai/chain/trial", data).then((r) => r.data),
  available: () => api.get<AiAvailableProvider[]>("/ai/available").then((r) => r.data),
};

export interface AiAvailableProvider {
  id: number;
  name: string;
  kind: AiKind;
  model: string;
  cloud: boolean;
}

// Anforderungs-Analyse (lesen: alle; aendern: Admin/Editor)
export type ImportMode = "auto" | "whole" | "paragraphs";

export interface AiRequirement {
  id: number;
  parent_id: number | null;
  position: number;
  key: string | null;
  title: string;
  text: string;
  source_name: string | null;
  source_kind: string;
  source_ref: string | null;
}

export interface AiAnalysisSummary {
  id: number;
  title: string;
  description: string | null;
  language: "de" | "en";
  created_by: number | null;
  created_by_name: string | null;
  created_at: string;
  updated_at: string;
  requirement_count: number;
}

export interface AiAnalysis extends AiAnalysisSummary {
  requirements: AiRequirement[];
}

type AiRunStatus = "running" | "done" | "failed";
export type AiValueKind = "valid" | "invalid" | "boundary";
export type AiSuggestionStatus = "open" | "accepted" | "rejected";

type AiRunKind = "values" | "rules";

export interface AiRunSummary {
  id: number;
  kind: AiRunKind;
  source_run_id: number | null;
  requirement_id: number | null;
  requirement_title: string;
  provider_name: string | null;
  model: string | null;
  language: "de" | "en";
  status: AiRunStatus;
  error_code: string | null;
  failed_step: number | null;
  step_count: number;
  steps_done: number;
  total_tokens: number;
  created_by_name: string | null;
  created_at: string;
  finished_at: string | null;
  step_started_at?: string | null;
  suggestion_count: number;
  /** Fingerabdruck der Agenten-Kette ("standard:<hash>" | "custom:<hash>"); fehlt bei älteren Läufen */
  chain_version?: string | null;
}

export type AiSuggestionKind = "category" | "value" | "constraint" | "dt_role" | "dt_rule" | "dt_constraint";
type AiAtomOp = "eq" | "ne" | "in" | "not_in";

export interface AiAtom {
  category: string;
  op: AiAtomOp;
  values: string[];
}

/** Inhalt strukturierter Vorschlaege (Regel-Lauf); Kategorien und Werte stehen als Namen darin. */
type AiSuggestionData =
  | { kind: "forbid" | "implies"; if: AiAtom[]; then: AiAtom[] }
  | { role: "cause" | "effect" }
  | { causes: Record<string, string>; effects: Record<string, string> }
  /** Constraint der Entscheidungstabelle: E/O/I ueber Ursachen, R zwischen Ursachen, M zwischen Wirkungen */
  | { type: AiDtConstraintType; targets?: string[]; from?: string; to?: string };

export type AiDtConstraintType = "E" | "O" | "I" | "R" | "M";

interface AiCatalogCategory {
  name: string;
  values: { name: string; kind: AiValueKind; children: { name: string; kind: AiValueKind }[] }[];
}

export type AiValueGroup = "ec" | "boundary";
/** Ziel einer Uebernahme: Aequivalenzklassen, Grenzwerte oder Entscheidungstabelle (eigenes Projekt). */
export type AiTransferGroup = AiValueGroup | "dt";

export interface AiSuggestion {
  id: number;
  parent_id: number | null;
  kind: AiSuggestionKind;
  data: AiSuggestionData | null;
  problem: string | null;
  position: number;
  name: string;
  value_kind: AiValueKind | null;
  /** Werte: Aequivalenzklasse (fachliche Kombination) oder Grenzwert (Wertebereich). */
  value_group?: AiValueGroup | null;
  source_quote: string | null;
  quote_start: number | null;
  quote_end: number | null;
  status: AiSuggestionStatus;
  edited: boolean;
  /** Pruefnachweis: wer hat wann angenommen/abgelehnt */
  reviewed_by_name?: string | null;
  reviewed_at?: string | null;
  /** Optionaler Ablehnungsgrund (nur bei abgelehnten Vorschlaegen) */
  reject_reason?: AiRejectReason | null;
  reject_note?: string | null;
}

/** Schnellwahl beim Ablehnen; Reihenfolge der Anzeige in components/analysis/rejectReasons.ts */
export type AiRejectReason = "wrong" | "duplicate" | "irrelevant" | "no_source";

export interface AiRun extends AiRunSummary {
  input_text: string;
  steps: AiTrialStep[];
  questions: string[];
  suggestions: AiSuggestion[];
  /** Regel-Lauf: gepruefte Kategorien/Werte, auf denen er beruht */
  context: AiCatalogCategory[] | null;
  /** Werte-Lauf: daraus abgeleitete Regel-Laeufe */
  rule_runs?: AiRunSummary[];
  /** Werte-Lauf: Zahl der angenommenen Kategorien mit mindestens einem angenommenen Wert */
  accepted_categories?: number;
  accepted_boundaries?: number;
  /** Werte-Lauf: Projekte, in die Vorschlaege uebernommen wurden */
  transfers?: AiTransferInfo[];
  /** Kette seit dem Lauf geändert? null bei Läufen ohne Fingerabdruck */
  chain_changed?: boolean | null;
}

interface AiTransferInfo {
  project_id: number;
  project_name: string;
  elements: number;
  last_at: string | null;
}

export interface AiTransferInput {
  project_id?: number;
  new_project_name?: string;
  rules_run_id?: number;
  include_constraints: boolean;
  include_decision_table: boolean;
  group?: AiTransferGroup;
  /** Grenzwerte: Kategorie (je Wertebereich ein eigenes Projekt). */
  category_id?: number;
  /** Projekt dieser Projektgruppe zuordnen (wird bei Bedarf angelegt). */
  project_group?: string;
  dry_run: boolean;
}

export interface AiTransferResult {
  project_id: number;
  project_name: string;
  dry_run: boolean;
  group?: AiTransferGroup;
  project_group?: string | null;
  categories_created: number;
  categories_reused: number;
  values_created: number;
  values_reused: number;
  constraints_created: number;
  constraints_skipped: number;
  roles_set: number;
  dt_rows_added: number;
  dt_rows_skipped: number;
  dt_constraints_created?: number;
  dt_constraints_skipped?: number;
  warnings: string[];
}

export type AiTraceElement = "category" | "value" | "constraint" | "dt_rule" | "dt_constraint";

/** Herkunft eines uebernommenen Projektelements (Rueckverfolgbarkeit) */
export interface AiTrace {
  id: number;
  element_type: AiTraceElement;
  element_id: number | null;
  element_name: string;
  exists: boolean;
  analysis_id: number | null;
  analysis_title: string;
  run_id: number | null;
  requirement_title: string;
  source_quote: string | null;
  note: string | null;
  created_by_name: string | null;
  created_at: string | null;
}

export const aiTraceApi = {
  list: (projectId: number) => api.get<AiTrace[]>(`/projects/${projectId}/ai-traces`).then((r) => r.data),
};

interface AiAnalysisInput {
  title: string;
  description?: string | null;
  language: "de" | "en";
}

export const analysisApi = {
  list: () => api.get<AiAnalysisSummary[]>("/ai/analyses").then((r) => r.data),
  create: (data: AiAnalysisInput) => api.post<AiAnalysis>("/ai/analyses", data).then((r) => r.data),
  get: (id: number) => api.get<AiAnalysis>(`/ai/analyses/${id}`).then((r) => r.data),
  update: (id: number, data: AiAnalysisInput) => api.put<AiAnalysis>(`/ai/analyses/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/ai/analyses/${id}`).then(() => undefined),
  formats: () => api.get<{ pdf: boolean }>("/ai/analyses/import/formats").then((r) => r.data),
  importText: (id: number, data: { title: string; text: string; mode: ImportMode }) =>
    api.post<{ added: number; analysis: AiAnalysis }>(`/ai/analyses/${id}/import/text`, data).then((r) => r.data),
  importFile: (id: number, file: File, mode: ImportMode) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("mode", mode);
    return api.post<{ added: number; analysis: AiAnalysis }>(`/ai/analyses/${id}/import/file`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },
  updateRequirement: (id: number, reqId: number, data: { title: string; key: string | null; text: string }) =>
    api.put<AiAnalysis>(`/ai/analyses/${id}/requirements/${reqId}`, data).then((r) => r.data),
  deleteRequirement: (id: number, reqId: number) =>
    api.delete<AiAnalysis>(`/ai/analyses/${id}/requirements/${reqId}`).then((r) => r.data),
  merge: (id: number, ids: number[], title: string) =>
    api.post<{ id: number; analysis: AiAnalysis }>(`/ai/analyses/${id}/requirements/merge`, { ids, title }).then((r) => r.data),
  split: (id: number, reqId: number, parts: { title: string; text: string }[]) =>
    api.post<AiAnalysis>(`/ai/analyses/${id}/requirements/${reqId}/split`, { parts }).then((r) => r.data),
  ungroup: (id: number, reqId: number) =>
    api.post<AiAnalysis>(`/ai/analyses/${id}/requirements/${reqId}/ungroup`).then((r) => r.data),
  move: (id: number, reqId: number, direction: "up" | "down") =>
    api.post<AiAnalysis>(`/ai/analyses/${id}/requirements/${reqId}/move`, { direction }).then((r) => r.data),
  runs: (id: number) => api.get<AiRunSummary[]>(`/ai/analyses/${id}/runs`).then((r) => r.data),
  /** Werte-Lauf ueber eine oder mehrere Anforderungen (requirement_ids gehen gemeinsam in einen Lauf). */
  startRun: (id: number, data: { requirement_id?: number; requirement_ids?: number[]; provider_id: number; privacy_ack: boolean }) =>
    api.post<AiRunSummary>(`/ai/analyses/${id}/runs`, data).then((r) => r.data),
  getRun: (id: number, runId: number) => api.get<AiRun>(`/ai/analyses/${id}/runs/${runId}`).then((r) => r.data),
  startRulesRun: (id: number, runId: number, data: { provider_id: number; privacy_ack: boolean }) =>
    api.post<AiRunSummary>(`/ai/analyses/${id}/runs/${runId}/rules`, data).then((r) => r.data),
  deleteRun: (id: number, runId: number) => api.delete(`/ai/analyses/${id}/runs/${runId}`).then(() => undefined),
  transfer: (id: number, runId: number, data: AiTransferInput) =>
    api.post<AiTransferResult>(`/ai/analyses/${id}/runs/${runId}/transfer`, data).then((r) => r.data),
  updateSuggestion: (id: number, suggestionId: number,
    data: { status?: AiSuggestionStatus; name?: string; value_kind?: AiValueKind; value_group?: AiValueGroup; role?: "cause" | "effect";
      reject_reason?: AiRejectReason | ""; reject_note?: string }) =>
    api.put<AiRun>(`/ai/analyses/${id}/suggestions/${suggestionId}`, data).then((r) => r.data),
  /** Mehrere Vorschlaege eines Laufs auf einmal pruefen (ids oder Arten; ohne beides: alle). */
  reviewSuggestions: (id: number, runId: number,
    data: { status: AiSuggestionStatus; ids?: number[]; kinds?: AiSuggestionKind[]; only_open?: boolean; only_quoted?: boolean }) =>
    api.post<AiRun>(`/ai/analyses/${id}/runs/${runId}/suggestions/review`, data).then((r) => r.data),
};

// Projektinformationen und Dateianhaenge
export const projectInfoApi = {
  get: (projectId: number) =>
    api.get<ProjectInfoResponse>(`/projects/${projectId}/info`).then((r) => r.data),
  update: (projectId: number, info: ProjectInfo) =>
    api.put<ProjectInfoResponse>(`/projects/${projectId}/info`, info).then((r) => r.data),
  upload: (projectId: number, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return api.post<ProjectAttachment>(`/projects/${projectId}/attachments`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },
  download: (projectId: number, attachmentId: number) =>
    api.get<Blob>(`/projects/${projectId}/attachments/${attachmentId}`, { responseType: "blob" }).then((r) => r.data),
  remove: (projectId: number, attachmentId: number) =>
    api.delete(`/projects/${projectId}/attachments/${attachmentId}`),
};

// Statischer Test (Reviews): Bad-Word-Liste, Checkliste, Schnellpruefung ohne KI
export type ReviewListKind = "badword" | "check";
export type ReviewLanguage = "de" | "en";

export interface ReviewListEntry {
  id: number;
  kind: ReviewListKind;
  language: ReviewLanguage;
  term: string;
  hint: string;
  active: boolean;
  origin: "default" | "user" | "ai";
  position: number;
  updated_at: string | null;
  updated_by_name: string | null;
}

export interface ReviewScanHit {
  start: number;
  end: number;
  text: string;
  entry_id: number;
  term: string;
  hint: string;
}

export const reviewsApi = {
  list: (kind: ReviewListKind, language: ReviewLanguage) =>
    api.get<ReviewListEntry[]>("/reviews/lists", { params: { kind, language } }).then((r) => r.data),
  create: (data: { kind: ReviewListKind; language: ReviewLanguage; term: string; hint: string; active?: boolean }) =>
    api.post<ReviewListEntry>("/reviews/lists", data).then((r) => r.data),
  update: (id: number, data: { term: string; hint: string; active: boolean }) =>
    api.put<ReviewListEntry>(`/reviews/lists/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/reviews/lists/${id}`),
  restoreDefaults: (kind: ReviewListKind, language: ReviewLanguage) =>
    api.post<{ added: number }>("/reviews/lists/defaults", { kind, language }).then((r) => r.data),
  scan: (text: string, language: ReviewLanguage) =>
    api.post<{ hits: ReviewScanHit[] }>("/reviews/scan", { text, language }).then((r) => r.data.hits),
  // Reviews: Sammlungen zu pruefender Anforderungen
  listSessions: () => api.get<ReviewSession[]>("/reviews/sessions").then((r) => r.data),
  createSession: (data: { title: string; description?: string | null; language: ReviewLanguage }) =>
    api.post<ReviewSession>("/reviews/sessions", data).then((r) => r.data),
  getSession: (id: number) => api.get<ReviewSession>(`/reviews/sessions/${id}`).then((r) => r.data),
  updateSession: (id: number, data: { title: string; description?: string | null; language: ReviewLanguage }) =>
    api.put<ReviewSession>(`/reviews/sessions/${id}`, data).then((r) => r.data),
  removeSession: (id: number) => api.delete(`/reviews/sessions/${id}`),
  importText: (id: number, data: { title: string; text: string; mode: ImportMode }) =>
    api.post<{ added: number; review: ReviewSession }>(`/reviews/sessions/${id}/import/text`, data).then((r) => r.data),
  importFile: (id: number, file: File, mode: ImportMode) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("mode", mode);
    return api.post<{ added: number; review: ReviewSession }>(`/reviews/sessions/${id}/import/file`, fd, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },
  updateItem: (id: number, itemId: number,
    data: { title: string; key?: string | null; text: string; item_type?: ReviewItemType | null }) =>
    api.put<ReviewSession>(`/reviews/sessions/${id}/items/${itemId}`, data).then((r) => r.data),
  removeItem: (id: number, itemId: number) =>
    api.delete<ReviewSession>(`/reviews/sessions/${id}/items/${itemId}`).then((r) => r.data),
  // KI-Review (Kette "review"): je Anforderung ein Lauf
  startRuns: (id: number, data: { item_ids: number[]; provider_id: number; privacy_ack: boolean }) =>
    api.post<{ runs: ReviewRunSummary[] }>(`/reviews/sessions/${id}/runs`, data).then((r) => r.data.runs),
  listRuns: (id: number) => api.get<ReviewRunSummary[]>(`/reviews/sessions/${id}/runs`).then((r) => r.data),
  getRun: (id: number, runId: number) => api.get<ReviewRun>(`/reviews/sessions/${id}/runs/${runId}`).then((r) => r.data),
  removeRun: (id: number, runId: number) => api.delete(`/reviews/sessions/${id}/runs/${runId}`),
  updateFinding: (id: number, findingId: number,
    data: { status?: AiSuggestionStatus; reject_reason?: AiRejectReason | ""; reject_note?: string }) =>
    api.put<ReviewRun>(`/reviews/sessions/${id}/findings/${findingId}`, data).then((r) => r.data),
  reviewFindings: (id: number, runId: number,
    data: { status: AiSuggestionStatus; ids?: number[]; only_open?: boolean; only_quoted?: boolean }) =>
    api.post<ReviewRun>(`/reviews/sessions/${id}/runs/${runId}/findings/review`, data).then((r) => r.data),
  /** KI-Vorschlag fuer eine Liste uebernehmen (Herkunft "ai"), verwerfen oder wieder oeffnen */
  decideListSuggestion: (id: number, runId: number, index: number,
    data: { action: "adopt" | "dismiss" | "reopen"; term?: string; hint?: string }) =>
    api.post<ReviewRun>(`/reviews/sessions/${id}/runs/${runId}/list-suggestions/${index}`, data).then((r) => r.data),
  /** Bericht: angenommene Befunde und Bewertung je Anforderung */
  report: (id: number, format: "md" | "csv") =>
    api.get<Blob>(`/reviews/sessions/${id}/report`, { params: { format }, responseType: "blob" }).then((r) => r.data),
};

export interface ReviewListSuggestion {
  index: number;
  list: "badword" | "check";
  term: string;
  hint: string;
  status: "open" | "adopted" | "dismissed";
  /** Der Begriff steht schon in der Liste */
  in_list: boolean;
  decided_by_name: string | null;
}

export type ReviewSeverity = "critical" | "high" | "medium" | "low";
type ReviewRunStatus = "queued" | "running" | "done" | "failed";

export interface ReviewRunSummary {
  id: number;
  item_id: number | null;
  item_title: string;
  item_type: ReviewItemType;
  provider_name: string;
  model: string;
  language: ReviewLanguage;
  status: ReviewRunStatus;
  error_code: string | null;
  failed_step: number | null;
  step_count: number;
  steps_done: number;
  total_tokens: number;
  created_by_name: string | null;
  created_at: string | null;
  started_at: string | null;
  finished_at: string | null;
  step_started_at: string | null;
  chain_version: string | null;
  finding_count: number;
  open_count: number;
  accepted_count: number;
  rejected_count: number;
  /** Mittel der Bewertungen 1..5; null ohne Bewertung */
  rating_avg: number | null;
}

export interface ReviewFinding {
  id: number;
  position: number;
  /** Schluessel des Kriteriums (ISO 29148, INVEST) oder "other" */
  criterion: string;
  severity: ReviewSeverity;
  issue: string;
  suggestion: string | null;
  source_quote: string | null;
  quote_start: number | null;
  quote_end: number | null;
  status: AiSuggestionStatus;
  reviewed_by_name: string | null;
  reviewed_at: string | null;
  reject_reason: AiRejectReason | null;
  reject_note: string | null;
}

export interface ReviewRun extends ReviewRunSummary {
  input_text: string;
  steps: AiTrialStep[];
  /** Kriterien in Reihenfolge (ISO 29148, bei User Stories zusaetzlich INVEST) */
  criteria: string[];
  ratings: Record<string, number>;
  summary: string | null;
  list_suggestions: ReviewListSuggestion[];
  findings: ReviewFinding[];
  chain_changed: boolean | null;
}

export type ReviewItemType = "requirement" | "user_story";

export interface ReviewItem {
  id: number;
  position: number;
  key: string | null;
  title: string;
  text: string;
  /** requirement: ISO 29148; user_story: zusaetzlich INVEST */
  item_type: ReviewItemType;
  /** Typ automatisch erkannt (false = von Hand gesetzt) */
  type_auto: boolean;
  source_name: string | null;
  source_kind: string;
  source_ref: string | null;
  hits: ReviewScanHit[];
  /** Juengster KI-Review-Lauf dieser Anforderung */
  last_run?: ReviewRunSummary | null;
}

export interface ReviewSession {
  id: number;
  title: string;
  description: string | null;
  language: ReviewLanguage;
  created_by_name: string | null;
  created_at: string | null;
  updated_at: string | null;
  item_count: number;
  items?: ReviewItem[];
  /** Ein KI-Review laeuft oder wartet noch */
  running?: boolean;
}

// ---------------------------------------------------------------------------
// Story-Splitting (Bereich Reviews): grosse User Stories mit der Kette "split" zerlegen
// ---------------------------------------------------------------------------

/** Muster zum Zerlegen; "other" nur im Ergebnis */
export const SPLIT_PATTERNS = ["workflow", "operations", "rules", "data", "interfaces", "simple_first",
  "effort_first", "nonfunctional", "spike"] as const;
export type SplitPattern = (typeof SPLIT_PATTERNS)[number] | "other";

interface StorySplitRunSummary {
  id: number;
  split_id: number;
  provider_name: string;
  model: string;
  language: ReviewLanguage;
  status: ReviewRunStatus;
  error_code: string | null;
  failed_step: number | null;
  step_count: number;
  steps_done: number;
  total_tokens: number;
  created_by_name: string | null;
  created_at: string | null;
  started_at: string | null;
  finished_at: string | null;
  step_started_at: string | null;
  chain_version: string | null;
  /** Empfehlung der KI: zerlegen ja/nein; null ohne Angabe */
  split_needed: boolean | null;
  part_count: number;
  open_count: number;
  accepted_count: number;
  rejected_count: number;
}

export interface StorySplitNode {
  id: number;
  parent_id: number | null;
  position: number;
  ref: string;
  title: string;
  text: string;
  pattern: SplitPattern;
  rationale: string | null;
  /** INVEST 1..5 der Teil-Story */
  ratings: Record<string, number>;
  /** Kennungen (id) der Teil-Stories, die vorher fertig sein muessen */
  depends_on: number[];
  origin: "ai" | "user";
  status: AiSuggestionStatus;
  reviewed_by_name: string | null;
  reviewed_at: string | null;
  reject_reason: AiRejectReason | null;
  reject_note: string | null;
}

export interface StorySplitRun extends StorySplitRunSummary {
  input_text: string;
  patterns: SplitPattern[];
  steps: AiTrialStep[];
  /** INVEST 1..5 der Ausgangs-Story */
  ratings: Record<string, number>;
  assessment: string | null;
  summary: string | null;
  nodes: StorySplitNode[];
  chain_changed: boolean | null;
}

export interface StorySplit {
  id: number;
  title: string;
  text: string;
  language: ReviewLanguage;
  patterns: SplitPattern[];
  source_kind: "text" | "review_item" | "requirement";
  source_review_id: number | null;
  source_item_id: number | null;
  source_analysis_id: number | null;
  source_requirement_id: number | null;
  source_label: string | null;
  created_by_name: string | null;
  created_at: string | null;
  updated_at: string | null;
  running: boolean;
  last_run: StorySplitRunSummary | null;
  runs?: StorySplitRunSummary[];
}

interface StorySplitIn {
  title?: string;
  text?: string;
  language?: ReviewLanguage;
  patterns?: SplitPattern[];
  review_item_id?: number;
  requirement_id?: number;
}

interface StorySplitNodeIn {
  status?: AiSuggestionStatus;
  reject_reason?: AiRejectReason | "";
  reject_note?: string;
  title?: string;
  text?: string;
  pattern?: SplitPattern;
  depends_on?: number[];
}

export const splitsApi = {
  list: () => api.get<StorySplit[]>("/reviews/splits").then((r) => r.data),
  create: (data: StorySplitIn) => api.post<StorySplit>("/reviews/splits", data).then((r) => r.data),
  get: (id: number) => api.get<StorySplit>(`/reviews/splits/${id}`).then((r) => r.data),
  update: (id: number, data: Omit<StorySplitIn, "review_item_id" | "requirement_id">) =>
    api.put<StorySplit>(`/reviews/splits/${id}`, data).then((r) => r.data),
  remove: (id: number) => api.delete(`/reviews/splits/${id}`).then(() => undefined),
  startRun: (id: number, data: { provider_id: number; privacy_ack: boolean }) =>
    api.post<StorySplitRunSummary>(`/reviews/splits/${id}/runs`, data).then((r) => r.data),
  getRun: (id: number, runId: number) => api.get<StorySplitRun>(`/reviews/splits/${id}/runs/${runId}`).then((r) => r.data),
  removeRun: (id: number, runId: number) => api.delete(`/reviews/splits/${id}/runs/${runId}`).then(() => undefined),
  addNode: (id: number, runId: number, data: { parent_id?: number | null; title: string; text?: string; pattern?: SplitPattern }) =>
    api.post<StorySplitRun>(`/reviews/splits/${id}/runs/${runId}/nodes`, data).then((r) => r.data),
  reviewNodes: (id: number, runId: number, data: { status: AiSuggestionStatus; ids?: number[]; only_open?: boolean }) =>
    api.post<StorySplitRun>(`/reviews/splits/${id}/runs/${runId}/nodes/review`, data).then((r) => r.data),
  updateNode: (id: number, nodeId: number, data: StorySplitNodeIn) =>
    api.put<StorySplitRun>(`/reviews/splits/${id}/nodes/${nodeId}`, data).then((r) => r.data),
  moveNode: (id: number, nodeId: number, data: { parent_id: number | null; position: number }) =>
    api.post<StorySplitRun>(`/reviews/splits/${id}/nodes/${nodeId}/move`, data).then((r) => r.data),
  removeNode: (id: number, nodeId: number) =>
    api.delete<StorySplitRun>(`/reviews/splits/${id}/nodes/${nodeId}`).then((r) => r.data),
  adopt: (id: number, runId: number, data: StorySplitAdoptIn) =>
    api.post<StorySplitAdoptResult>(`/reviews/splits/${id}/runs/${runId}/adopt`, data).then((r) => r.data),
  exportRun: (id: number, runId: number, format: StorySplitExportFormat, scope: "accepted" | "all") =>
    api.get<Blob>(`/reviews/splits/${id}/runs/${runId}/export`, { params: { format, scope }, responseType: "blob" })
      .then((r) => r.data),
};

export type StorySplitExportFormat = "md" | "csv" | "json";
interface StorySplitAdoptIn {
  target: "review" | "analysis";
  /** leer = neues Review bzw. neue Analyse */
  target_id?: number | null;
  title?: string;
}
export interface StorySplitAdoptResult {
  target: "review" | "analysis";
  target_id: number;
  title: string;
  added: number;
}
