import "@testing-library/jest-dom";
import { afterEach } from "vitest";

// Tests laufen auf Deutsch (jsdom meldet die Browsersprache en-US; seit A-15 waere
// sonst Englisch voreingestellt). Einzelne Tests schalten die Sprache gezielt um.
try { localStorage.setItem("great_language", "de"); } catch { /* ohne localStorage */ }

// Tests duerfen keine echten Netzwerkaufrufe machen (jeder API-Aufruf muss gemockt sein).
// Ein ungemockter Aufruf wird nicht gesendet und laesst den Test am Ende fehlschlagen.
const unmockedRequests: string[] = [];
const originalOpen = XMLHttpRequest.prototype.open;
XMLHttpRequest.prototype.open = function (this: XMLHttpRequest & { __target?: string }, ...args: Parameters<XMLHttpRequest["open"]>) {
  this.__target = `${args[0]} ${String(args[1])}`;
  return originalOpen.apply(this, args as Parameters<XMLHttpRequest["open"]>);
} as XMLHttpRequest["open"];
XMLHttpRequest.prototype.send = function (this: XMLHttpRequest & { __target?: string }) {
  unmockedRequests.push(this.__target ?? "?");
} as XMLHttpRequest["send"];
afterEach(() => {
  if (unmockedRequests.length === 0) return;
  const list = unmockedRequests.splice(0).join(", ");
  throw new Error(`Ungemockter Netzwerkaufruf im Test: ${list}`);
});
