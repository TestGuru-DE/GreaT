/**
 * REQ-5018: Ursache-Wirkungs-Graph zur Entscheidungstabelle.
 *
 * - Pfeile Ursache -> Wirkung: Ursachen, die den Wert der Wirkung in der ausgefuellten Tabelle
 *   festlegen (kleinste bestimmende Menge, siehe lib/causeEffect).
 * - Kreise: Constraints in der ueblichen Notation. E, O, I verbinden eine Gruppe von Ursachen,
 *   R zeigt von Ursache 1 auf Ursache 2, M (gestrichelt) von Wirkung 1 auf Wirkung 2.
 * Der Graph wird aus dem Zustand der Entscheidungstabelle berechnet und ist damit nach jeder
 * Aenderung an Tabelle oder Constraints aktuell.
 */
import { useTranslation } from "react-i18next";
import { useEffect, useRef, useState } from "react";
import { useDecisionTableStore } from "../store/decisionTableStore";
import { determiningCauses, hasEffects } from "../lib/causeEffect";

interface CauseEffectGraphProps {
  projectId: number;
}

type ConstraintKind = "E" | "O" | "I" | "R" | "M";

const KIND_COLOR: Record<ConstraintKind, string> = {
  E: "var(--color-danger)",
  O: "var(--color-link)",
  I: "var(--color-success)",
  R: "var(--color-warning)",
  M: "var(--color-text-muted)",
};
const ARROW_COLOR = "var(--color-border-strong)";

const NODE_W = 160;
const NODE_H = 30;
const ROW = 46;
const TOP = 30;
const GAP = 130; // Abstand zwischen Ursachen- und Wirkungsspalte
const SLOT = 40; // Breite je Constraint-Spalte
const MAX_CHARS = 21;

const short = (name: string) => (name.length > MAX_CHARS ? name.slice(0, MAX_CHARS - 1) + "…" : name);

export default function CauseEffectGraph({ projectId }: CauseEffectGraphProps) {
  const { t } = useTranslation();
  const causes = useDecisionTableStore((s) => s.causes);
  const effects = useDecisionTableStore((s) => s.effects);
  const rules = useDecisionTableStore((s) => s.rules);
  const constraints = useDecisionTableStore((s) => s.constraints);
  const storeProject = useDecisionTableStore((s) => s.projectId);
  // null = an die verfuegbare Breite anpassen (hoechstens 100 %)
  const [manualZoom, setManualZoom] = useState<number | null>(null);
  const [available, setAvailable] = useState<number | null>(null);
  const boxRef = useRef<HTMLDivElement>(null);
  const visible = storeProject === projectId && causes.length + effects.length > 0;
  useEffect(() => {
    const el = boxRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(() => setAvailable(el.clientWidth - 16));
    observer.observe(el);
    return () => observer.disconnect();
  }, [visible]);
  const [hovered, setHovered] = useState<string | null>(null);

  // Nur Daten dieses Projekts zeigen (beim Projektwechsel nicht kurz die des vorherigen)
  if (!visible) {
    return <div className="p-4 text-theme-text-secondary">{t('causeEffect.empty')}</div>;
  }

  const causeConstraints = constraints.filter((c) => c.type !== "M");
  const maskConstraints = constraints.filter((c) => c.type === "M");
  const left = 24 + SLOT * causeConstraints.length;
  const causeX = left + NODE_W / 2;
  const effectX = causeX + NODE_W + GAP;
  const maskX0 = effectX + NODE_W / 2 + 34;
  const width = maskX0 + SLOT * maskConstraints.length + 10;
  const height = TOP + Math.max(causes.length, effects.length) * ROW + 10;

  const causeY = new Map(causes.map((c, i) => [c.id, TOP + i * ROW]));
  const effectY = new Map(effects.map((e, i) => [e.id, TOP + i * ROW]));
  const causeIds = causes.map((c) => String(c.id));
  const filled = hasEffects(rules);
  const arrows = filled
    ? effects.flatMap((e) => determiningCauses(rules, causeIds, String(e.id)).map((c) => ({ cause: Number(c), effect: e.id })))
    : [];

  const fitZoom = available ? Math.max(0.5, Math.min(1, available / width)) : 1;
  const zoom = manualZoom ?? fitZoom;
  const kindLabel = (k: ConstraintKind) => t(`causeEffectGraph.kinds.${k}`);
  const dim = (key: string) => (hovered && hovered !== key ? 0.35 : 1);

  return (
    <section className="card p-0 overflow-hidden" aria-labelledby="cause-effect-title">
      <div className="px-4 pt-3 pb-2 border-b border-theme-border">
        <h3 id="cause-effect-title" className="text-sm font-semibold text-theme-text">{t('causeEffectGraph.title')}</h3>
        <p className="text-xs text-theme-text-secondary mt-1">{t('causeEffectGraph.intro')}</p>
        {!filled && rules.length > 0 && (
          <p className="text-xs text-theme-warning mt-1">{t('causeEffectGraph.noEffects')}</p>
        )}
        {constraints.length === 0 && (
          <p className="text-xs text-theme-text-muted mt-1">{t('causeEffectGraph.noConstraints')}</p>
        )}
      </div>

      <div className="flex items-center gap-2 px-4 py-2">
        <button onClick={() => setManualZoom(Math.max(0.5, +(zoom - 0.1).toFixed(2)))}
          className="btn-icon" aria-label={t('causeEffectGraph.zoomOut')}>−</button>
        <span className="text-xs text-theme-text-secondary tabular-nums">{Math.round(zoom * 100)}%</span>
        <button onClick={() => setManualZoom(Math.min(2, +(zoom + 0.1).toFixed(2)))}
          className="btn-icon" aria-label={t('causeEffectGraph.zoomIn')}>+</button>
        <button onClick={() => setManualZoom(null)} className="btn-ghost text-xs" aria-label={t('causeEffectGraph.zoomReset')}>
          {t('causeEffectGraph.reset')}
        </button>
      </div>

      <div ref={boxRef} className="overflow-auto px-2 pb-2">
        <svg width={width * zoom} height={height * zoom} viewBox={`0 0 ${width} ${height}`}
          role="img" aria-label={t('causeEffectGraph.ariaLabel')} data-testid="cause-effect-svg">
          <defs>
            {(["E", "O", "I", "R", "M"] as ConstraintKind[]).map((k) => (
              <marker key={k} id={`ceg-arrow-${k}`} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
                <path d="M0,0 L10,5 L0,10 z" fill={KIND_COLOR[k]} />
              </marker>
            ))}
            <marker id="ceg-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
              <path d="M0,0 L10,5 L0,10 z" fill={ARROW_COLOR} />
            </marker>
          </defs>

          {/* Ursache bestimmt Wirkung */}
          {arrows.map(({ cause, effect }) => (
            <line key={`a-${cause}-${effect}`} data-testid="ceg-determines"
              x1={causeX + NODE_W / 2} y1={causeY.get(cause)} x2={effectX - NODE_W / 2 - 2} y2={effectY.get(effect)}
              stroke={ARROW_COLOR} strokeWidth={1.5} markerEnd="url(#ceg-arrow)"
              opacity={dim(`cause:${cause}`) === 1 || dim(`effect:${effect}`) === 1 ? 1 : 0.2} />
          ))}

          {/* Constraints zwischen Ursachen (E, O, I, R) */}
          {causeConstraints.map((c, i) => {
            const kind = c.type as ConstraintKind;
            const cx = 24 + SLOT * i + SLOT / 2 - 4;
            const members = Array.isArray(c.targets) ? c.targets : [c.targets.from, c.targets.to];
            const ys = members.map((m) => causeY.get(m)).filter((y): y is number => y !== undefined);
            if (ys.length === 0) return null;
            const cy = ys.reduce((a, b) => a + b, 0) / ys.length;
            const to = !Array.isArray(c.targets) ? c.targets.to : null;
            return (
              <g key={`c-${c.id}`} data-testid={`ceg-constraint-${kind}`} opacity={dim(`constraint:${c.id}`)}
                onMouseEnter={() => setHovered(`constraint:${c.id}`)} onMouseLeave={() => setHovered(null)}>
                <title>{`${kindLabel(kind)}${c.description ? ` – ${c.description}` : ""}`}</title>
                {members.map((m) => (causeY.has(m) ? (
                  <line key={m} x1={cx + 13} y1={cy} x2={causeX - NODE_W / 2 - (m === to ? 2 : 0)} y2={causeY.get(m)}
                    stroke={KIND_COLOR[kind]} strokeWidth={1.5} markerEnd={m === to ? `url(#ceg-arrow-${kind})` : undefined} />
                ) : null))}
                <circle cx={cx} cy={cy} r={13} fill="var(--color-surface)" stroke={KIND_COLOR[kind]} strokeWidth={2} />
                <text x={cx} y={cy + 4} textAnchor="middle" fontSize="12" fontWeight="bold" fill={KIND_COLOR[kind]}>{kind}</text>
              </g>
            );
          })}

          {/* Maskierung zwischen Wirkungen (M) */}
          {maskConstraints.map((c, i) => {
            if (Array.isArray(c.targets)) return null;
            const { from, to } = c.targets;
            const y1 = effectY.get(from);
            const y2 = effectY.get(to);
            if (y1 === undefined || y2 === undefined) return null;
            const cx = maskX0 + SLOT * i + SLOT / 2;
            const cy = (y1 + y2) / 2;
            return (
              <g key={`m-${c.id}`} data-testid="ceg-constraint-M" opacity={dim(`constraint:${c.id}`)}
                onMouseEnter={() => setHovered(`constraint:${c.id}`)} onMouseLeave={() => setHovered(null)}>
                <title>{`${kindLabel("M")}${c.description ? ` – ${c.description}` : ""}`}</title>
                <line x1={effectX + NODE_W / 2} y1={y1} x2={cx - 13} y2={cy} stroke={KIND_COLOR.M} strokeWidth={1.5} strokeDasharray="5,4" />
                <line x1={cx - 13} y1={cy} x2={effectX + NODE_W / 2 + 2} y2={y2} stroke={KIND_COLOR.M} strokeWidth={1.5}
                  strokeDasharray="5,4" markerEnd="url(#ceg-arrow-M)" />
                <circle cx={cx} cy={cy} r={13} fill="var(--color-surface)" stroke={KIND_COLOR.M} strokeWidth={2} />
                <text x={cx} y={cy + 4} textAnchor="middle" fontSize="12" fontWeight="bold" fill={KIND_COLOR.M}>{c.type}</text>
              </g>
            );
          })}

          {/* Knoten */}
          {causes.map((c) => (
            <g key={`cause-${c.id}`} data-testid="ceg-cause" opacity={dim(`cause:${c.id}`)}
              onMouseEnter={() => setHovered(`cause:${c.id}`)} onMouseLeave={() => setHovered(null)}>
              <title>{`${t('causeEffect.cause')}: ${c.name}`}</title>
              <rect x={causeX - NODE_W / 2} y={(causeY.get(c.id) ?? 0) - NODE_H / 2} width={NODE_W} height={NODE_H} rx={8}
                fill="var(--color-accent-soft)" stroke="var(--color-accent)" strokeWidth={1.5} />
              <text x={causeX} y={(causeY.get(c.id) ?? 0) + 4} textAnchor="middle" fontSize="12" fill="var(--color-text-primary)">
                {short(c.name)}
              </text>
            </g>
          ))}
          {effects.map((e) => (
            <g key={`effect-${e.id}`} data-testid="ceg-effect" opacity={dim(`effect:${e.id}`)}
              onMouseEnter={() => setHovered(`effect:${e.id}`)} onMouseLeave={() => setHovered(null)}>
              <title>{`${t('causeEffect.effect')}: ${e.name}`}</title>
              <rect x={effectX - NODE_W / 2} y={(effectY.get(e.id) ?? 0) - NODE_H / 2} width={NODE_W} height={NODE_H} rx={8}
                fill="var(--color-success-soft)" stroke="var(--color-success)" strokeWidth={1.5} />
              <text x={effectX} y={(effectY.get(e.id) ?? 0) + 4} textAnchor="middle" fontSize="12" fill="var(--color-text-primary)">
                {short(e.name)}
              </text>
            </g>
          ))}
        </svg>
      </div>

      {/* Legende */}
      <ul className="px-4 py-3 flex flex-wrap gap-x-5 gap-y-1.5 text-xs text-theme-text-secondary border-t border-theme-border">
        <li className="flex items-center gap-1.5">
          <span className="inline-block w-3 h-3 rounded border bg-theme-accent-soft border-theme-accent" aria-hidden="true" />
          {t('causeEffect.cause')}
        </li>
        <li className="flex items-center gap-1.5">
          <span className="inline-block w-3 h-3 rounded border bg-theme-success-soft border-theme-success" aria-hidden="true" />
          {t('causeEffect.effect')}
        </li>
        <li className="flex items-center gap-1.5">
          <span className="inline-block w-5 h-0.5 bg-theme-border-strong" aria-hidden="true" />
          {t('causeEffectGraph.determines')}
        </li>
        {(["E", "O", "I", "R", "M"] as ConstraintKind[]).map((k) => (
          <li key={k} className="flex items-center gap-1.5">
            <span className="inline-flex items-center justify-center w-4 h-4 rounded-full border-2 text-[9px] font-bold"
              style={{ borderColor: KIND_COLOR[k], color: KIND_COLOR[k] }} aria-hidden="true">{k}</span>
            {kindLabel(k)}
          </li>
        ))}
      </ul>
    </section>
  );
}
