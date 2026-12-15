// Agenten-Dialog eines KI-Laufs: Antwort jedes Schritts lesbar aufbereitet. Markdown (Ueberschriften, Fettschrift,
// Listen, Tabellen) wird dargestellt statt als Rohtext; JSON-Antworten erscheinen eingerueckt in einem Codeblock.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import { Bot, ChevronDown, Code2 } from "lucide-react";
import type { AiTrialStep } from "../../api/client";
import { formatDuration } from "./RunProgress";

const MD: Components = {
  h1: ({ children }) => <h3 className="text-base font-semibold text-theme-text mt-4 mb-2 first:mt-0">{children}</h3>,
  h2: ({ children }) => <h3 className="text-base font-semibold text-theme-text mt-4 mb-2 first:mt-0">{children}</h3>,
  h3: ({ children }) => <h4 className="text-sm font-semibold text-theme-text mt-3 mb-1.5 first:mt-0">{children}</h4>,
  h4: ({ children }) => <h5 className="text-sm font-semibold text-theme-text mt-3 mb-1 first:mt-0">{children}</h5>,
  p: ({ children }) => <p className="text-sm text-theme-text leading-relaxed mb-2 last:mb-0">{children}</p>,
  strong: ({ children }) => <strong className="font-semibold text-theme-text">{children}</strong>,
  ul: ({ children }) => <ul className="list-disc pl-5 text-sm text-theme-text mb-2 space-y-0.5">{children}</ul>,
  ol: ({ children }) => <ol className="list-decimal pl-5 text-sm text-theme-text mb-2 space-y-0.5">{children}</ol>,
  li: ({ children }) => <li className="leading-relaxed">{children}</li>,
  table: ({ children }) => (
    <div className="overflow-x-auto my-2 rounded-lg border border-theme-border">
      <table className="w-full text-xs border-collapse">{children}</table>
    </div>
  ),
  thead: ({ children }) => <thead className="bg-theme-surface-2">{children}</thead>,
  th: ({ children }) => <th scope="col" className="border-b border-theme-border px-2.5 py-1.5 text-left font-semibold text-theme-text">{children}</th>,
  td: ({ children }) => <td className="border-t border-theme-border px-2.5 py-1.5 text-theme-text-secondary align-top">{children}</td>,
  code: ({ children }) => <code className="bg-theme-surface-2 text-theme-text px-1 py-0.5 rounded text-xs font-mono">{children}</code>,
  pre: ({ children }) => <pre className="bg-theme-surface-2 text-theme-text p-3 rounded-lg my-2 overflow-x-auto text-xs font-mono">{children}</pre>,
  blockquote: ({ children }) => <blockquote className="border-l-4 border-theme-accent pl-3 my-2 text-sm text-theme-text-secondary">{children}</blockquote>,
  hr: () => <hr className="my-3 border-theme-border" />,
  a: ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer" className="text-theme-link underline">{children}</a>,
};

/** JSON-Antwort (auch im Markdown-Codeblock) eingerueckt; sonst null. */
export function prettyJson(text: string): string | null {
  const t = text.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/, "$1");
  if (!t.startsWith("{") && !t.startsWith("[")) return null;
  try {
    return JSON.stringify(JSON.parse(t), null, 2);
  } catch {
    return null;
  }
}

export function AgentOutput({ text }: { text: string }) {
  const json = prettyJson(text);
  if (json != null) {
    return <pre className="bg-theme-surface-2 text-theme-text p-3 rounded-lg overflow-auto max-h-[28rem] text-xs font-mono" data-testid="agent-json">{json}</pre>;
  }
  return <div className="min-w-0 break-words" data-testid="agent-markdown"><ReactMarkdown remarkPlugins={[remarkGfm]} components={MD}>{text}</ReactMarkdown></div>;
}

export default function AgentDialog({ steps }: { steps: AiTrialStep[] }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState<Set<number>>(() => new Set(steps.length ? [steps[0].index] : []));
  const [raw, setRaw] = useState<Set<number>>(new Set());
  const toggle = (set: Set<number>, i: number) => { const n = new Set(set); if (n.has(i)) n.delete(i); else n.add(i); return n; };

  if (!steps.length) return <p className="text-sm text-theme-text-muted">{t("analysis.run.dialogEmpty")}</p>;
  return (
    <ol className="flex flex-col gap-3" data-testid="run-dialog">
      {steps.map((s) => {
        const expanded = open.has(s.index);
        return (
          <li key={s.index} className="rounded-xl border border-theme-border bg-theme-surface overflow-hidden" data-testid={`dialog-step-${s.index}`}>
            <button type="button" className="w-full flex items-center gap-3 px-4 py-3 text-left hover:bg-theme-surface-hover"
              aria-expanded={expanded} onClick={() => setOpen(toggle(open, s.index))}>
              <span className="flex items-center justify-center w-8 h-8 rounded-full bg-theme-accent-soft text-theme-text flex-shrink-0">
                <Bot className="w-4 h-4" aria-hidden="true" />
              </span>
              <span className="flex-1 min-w-0">
                <span className="block text-sm font-semibold text-theme-text">
                  {s.index + 1}. {s.name || t(`ai.chain.roles.${s.role}`)}
                </span>
                <span className="block text-xs text-theme-text-muted">
                  {[s.provider_name, s.model, t("analysis.run.tokens", { tokens: s.input_tokens + s.output_tokens }),
                    s.seconds != null ? formatDuration(s.seconds) : null].filter(Boolean).join(" · ")}
                  {s.truncated && <span className="badge !bg-theme-warning-soft !text-theme-text ml-1.5" data-testid={`step-truncated-${s.index}`}>{t("analysis.run.truncated")}</span>}
                </span>
              </span>
              <ChevronDown className={`w-4 h-4 text-theme-text-muted transition-transform ${expanded ? "rotate-180" : ""}`} aria-hidden="true" />
            </button>
            {expanded && (
              <div className="px-4 pb-4 pt-1 border-t border-theme-border">
                <div className="flex justify-end mb-1">
                  <button type="button" className="text-xs text-theme-text-muted hover:text-theme-text inline-flex items-center gap-1"
                    aria-pressed={raw.has(s.index)} onClick={() => setRaw(toggle(raw, s.index))} data-testid={`dialog-raw-${s.index}`}>
                    <Code2 className="w-3.5 h-3.5" aria-hidden="true" />{t("analysis.run.showRaw")}
                  </button>
                </div>
                {raw.has(s.index)
                  ? <pre className="text-xs text-theme-text whitespace-pre-wrap font-mono max-h-[28rem] overflow-auto">{s.output}</pre>
                  : <AgentOutput text={s.output} />}
              </div>
            )}
          </li>
        );
      })}
    </ol>
  );
}
