// Übersetzung mit einfachen Auszeichnungen, sicher gerendert (ohne HTML-Einfügung per innerHTML):
// Nur <strong>…</strong>, <br /> und <muted>…</muted> aus dem Übersetzungstext werden zu Elementen.
// Eingesetzte Werte werden erst nach dem Zerlegen als reiner Text eingefügt, können also kein
// HTML und keine Auszeichnung erzeugen.
import { Fragment } from "react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

const MARK = "\u0000";
const TOKEN = /<(strong|muted)>([\s\S]*?)<\/\1>|<br\s*\/?>/g;

function fillValues(text: string, values: unknown[]): string {
  return text.replace(new RegExp(`${MARK}(\\d+)${MARK}`, "g"), (_, i: string) => String(values[Number(i)] ?? ""));
}

function render(text: string, values: unknown[]): ReactNode[] {
  const parts: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(TOKEN)) {
    const index = m.index ?? 0;
    if (index > last) parts.push(fillValues(text.slice(last, index), values));
    const key = parts.length;
    if (m[1] === "strong") parts.push(<strong key={key}>{fillValues(m[2], values)}</strong>);
    else if (m[1] === "muted") parts.push(<span key={key} className="text-xs text-theme-text-muted">{fillValues(m[2], values)}</span>);
    else parts.push(<br key={key} />);
    last = index + m[0].length;
  }
  if (last < text.length) parts.push(fillValues(text.slice(last), values));
  return parts;
}

export default function RichText({ i18nKey, values = {} }: { i18nKey: string; values?: Record<string, unknown> }) {
  const { t } = useTranslation();
  const names = Object.keys(values);
  const placeholders = Object.fromEntries(names.map((n, i) => [n, `${MARK}${i}${MARK}`]));
  const text = String(t(i18nKey, placeholders));
  return <Fragment>{render(text, names.map((n) => values[n]))}</Fragment>;
}
