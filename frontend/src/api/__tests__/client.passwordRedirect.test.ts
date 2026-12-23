// REQ-4028: Bei 403 password_change_required auf die Passwortseite umleiten, aber nicht von ihr selbst aus.
// Sonst laedt die Passwortseite endlos neu, weil nebenbei geladene Daten (Update-Hinweis, Tour) dort
// ebenfalls 403 bekommen. Getestet wird der echte Client; nur der HTTP-Adapter ist ersetzt.
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import type { AxiosAdapter, InternalAxiosRequestConfig } from "axios";
import api from "../client";

const forbidden: AxiosAdapter = async (config: InternalAxiosRequestConfig) => {
  const response = { status: 403, data: { detail: "password_change_required" }, statusText: "403", headers: {}, config };
  throw Object.assign(new Error("Request failed with status code 403"), { isAxiosError: true, config, response });
};

describe("Umleitung bei password_change_required", () => {
  const originalAdapter = api.defaults.adapter;
  let location: { href: string; pathname: string };

  beforeEach(() => {
    api.defaults.adapter = forbidden;
  });

  afterEach(() => {
    api.defaults.adapter = originalAdapter;
    vi.unstubAllGlobals();
  });

  it("leitet von anderen Seiten auf /account/password um", async () => {
    location = { href: "http://localhost/projects", pathname: "/projects" };
    vi.stubGlobal("location", location);
    await expect(api.get("/updates")).rejects.toMatchObject({ status: 403, code: "password_change_required" });
    expect(location.href).toBe("/account/password");
  });

  // Mit Schraegstrich am Ende: z. B. hinter einem Reverse-Proxy, der Adressen ergaenzt
  it.each(["/account/password", "/account/password/"])("laedt die Passwortseite nicht erneut (%s)", async (pathname) => {
    location = { href: `http://localhost${pathname}`, pathname };
    vi.stubGlobal("location", location);
    await expect(api.get("/updates")).rejects.toMatchObject({ status: 403, code: "password_change_required" });
    expect(location.href).toBe(`http://localhost${pathname}`);
  });
});
