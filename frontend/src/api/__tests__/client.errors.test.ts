// Refresh-Interceptor und Fehlerobjekte des echten Clients (nur der HTTP-Adapter ist ersetzt):
// - Scheitert der Refresh, beenden N parallele 401-Antworten die Sitzung nur einmal
// - 403 password_change_required liefert ebenfalls einen ApiError
// - ApiError.code enthält den Server-Code
// - client.ts hängt nicht vom Auth-Store ab (kein Import-Kreis client → authStore → authApi → client)
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import * as fs from "fs";
import * as path from "path";
import type { AxiosAdapter, InternalAxiosRequestConfig } from "axios";
import api, { authClient } from "../client";
import { ApiError } from "../ApiError";

type Reply = { status: number; data?: unknown };

function install(route: (url: string) => Reply) {
  const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
    const { status, data } = route(`${config.baseURL ?? ""}${config.url ?? ""}`);
    const response = { status, data, statusText: String(status), headers: {}, config };
    if (status >= 400) {
      throw Object.assign(new Error(`Request failed with status code ${status}`), { isAxiosError: true, config, response });
    }
    return response;
  });
  api.defaults.adapter = adapter as unknown as AxiosAdapter;
  authClient.defaults.adapter = adapter as unknown as AxiosAdapter;
  return adapter;
}

const urls = (adapter: ReturnType<typeof install>) =>
  adapter.mock.calls.map(([c]) => `${(c as InternalAxiosRequestConfig).baseURL ?? ""}${(c as InternalAxiosRequestConfig).url ?? ""}`);

describe("Client-Fehlerbehandlung", () => {
  const originalApiAdapter = api.defaults.adapter;
  const originalAuthAdapter = authClient.defaults.adapter;

  beforeEach(() => {
    vi.stubGlobal("location", { href: "http://localhost/projects", pathname: "/projects" });
  });

  afterEach(() => {
    api.defaults.adapter = originalApiAdapter;
    authClient.defaults.adapter = originalAuthAdapter;
    vi.unstubAllGlobals();
  });

  it("meldet bei gescheitertem Refresh und parallelen 401 nur einmal ab", async () => {
    const adapter = install((url) => {
      if (url === "/auth/logout") return { status: 200, data: {} };
      return { status: 401, data: { detail: "Token abgelaufen" } };
    });
    const results = await Promise.allSettled([api.get("/projects"), api.get("/dataclasses"), api.get("/updates")]);
    expect(results.every((r) => r.status === "rejected")).toBe(true);
    await new Promise((r) => setTimeout(r, 0));
    expect(urls(adapter).filter((u) => u === "/auth/refresh")).toHaveLength(1);
    expect(urls(adapter).filter((u) => u === "/auth/logout")).toHaveLength(1);
  });

  it("liefert bei 403 password_change_required einen ApiError", async () => {
    install(() => ({ status: 403, data: { detail: "password_change_required" } }));
    const error = await api.get("/updates").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 403, code: "password_change_required" });
  });

  it("setzt ApiError.code aus einem Server-Code", async () => {
    install(() => ({ status: 400, data: { detail: "password_too_common" } }));
    const error = await authClient.post("/change-password", {}).catch((e: unknown) => e);
    expect(error).toMatchObject({ status: 400, code: "password_too_common" });
  });

  it("setzt ApiError.code aus einem Fehlerobjekt mit code", async () => {
    install(() => ({ status: 409, data: { detail: { code: "constraint_reference", message: "Wert wird verwendet" } } }));
    const error = await api.delete("/values/1").catch((e: unknown) => e);
    expect(error).toMatchObject({ status: 409, code: "constraint_reference", message: "Wert wird verwendet" });
  });

  it("setzt keinen Code für einen Fließtext", async () => {
    install(() => ({ status: 400, data: { detail: "Name ist bereits vergeben" } }));
    const error = (await api.post("/projects", {}).catch((e: unknown) => e)) as ApiError;
    expect(error.code).toBeUndefined();
  });

  it("importiert den Auth-Store nicht", () => {
    const source = fs.readFileSync(path.resolve(__dirname, "../client.ts"), "utf-8");
    expect(source).not.toMatch(/from\s+["']\.\.\/store\/authStore["']/);
  });
});
