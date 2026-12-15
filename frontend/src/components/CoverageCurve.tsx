// Abdeckungskurve: Paarabdeckung nach den ersten N Testfaellen (Reihenfolge der Generierung).
// Zeigt, ab welchem Testfall 80 % bzw. 100 % erreicht sind (Prioritaet bei knapper Testzeit).
// Eine Linie (2px), Fadenkreuz mit Tooltip, gestrichelte 80-%-Linie, Tabellenansicht fuer Screenreader.
import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { coverageApi, type CoverageCurve as CurveData } from "../api/client";
import { useFormattedNumber } from "../hooks/useFormattedNumber";

const W = 640;
const H = 220;
const PAD = { left: 44, right: 16, top: 12, bottom: 32 };

export default function CoverageCurve({ generationId }: { generationId: number }) {
  const { t } = useTranslation();
  const { formatNumber } = useFormattedNumber({ maximumFractionDigits: 1 });
  const [data, setData] = useState<CurveData | null>(null);
  const [error, setError] = useState(false);
  const [hover, setHover] = useState<number | null>(null);
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    let alive = true;
    coverageApi.getCurve(generationId).then((d) => { if (alive) setData(d); }).catch(() => { if (alive) setError(true); });
    return () => { alive = false; };
  }, [generationId]);

  const geometry = useMemo(() => {
    if (!data || data.points.length === 0) return null;
    const n = data.points.length;
    const x = (i: number) => PAD.left + (n === 1 ? 0 : (i / (n - 1)) * (W - PAD.left - PAD.right));
    const y = (pct: number) => PAD.top + (1 - pct / 100) * (H - PAD.top - PAD.bottom);
    const path = data.points.map((p, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(p.pct).toFixed(1)}`).join(" ");
    return { n, x, y, path };
  }, [data]);

  if (error) return <p className="text-xs text-theme-text-secondary">{t("coverageCurve.error")}</p>;
  if (!data || !geometry) return null;
  if (data.possible === 0) return null;

  const { n, x, y, path } = geometry;
  const onMove = (e: React.MouseEvent<SVGSVGElement>) => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return;
    const px = ((e.clientX - rect.left) / rect.width) * W;
    const i = n === 1 ? 0 : Math.round(((px - PAD.left) / (W - PAD.left - PAD.right)) * (n - 1));
    setHover(Math.max(0, Math.min(n - 1, i)));
  };
  const hp = hover !== null ? data.points[hover] : null;
  const summary = data.n_80 !== null
    ? t("coverageCurve.summary", { n80: data.n_80, n100: data.n_100 ?? "–", total: n })
    : t("coverageCurve.summaryNo80", { total: n });
  const ticks = [0, 50, 80, 100];
  const xTicks = Array.from(new Set([1, Math.ceil(n / 2), n]));

  return (
    <figure className="mt-4" data-testid="coverage-curve">
      <figcaption className="text-sm font-semibold text-theme-text mb-1">{t("coverageCurve.title")}</figcaption>
      <p className="text-xs text-theme-text-secondary mb-2" data-testid="coverage-curve-summary">{summary}</p>
      <div className="relative max-w-2xl">
        <svg ref={svgRef} viewBox={`0 0 ${W} ${H}`} className="w-full h-auto" role="img" aria-label={summary}
          onMouseMove={onMove} onMouseLeave={() => setHover(null)}>
          {ticks.map((tick) => (
            <g key={tick}>
              <line x1={PAD.left} x2={W - PAD.right} y1={y(tick)} y2={y(tick)}
                stroke="var(--color-border)" strokeWidth={1} strokeDasharray={tick === 80 ? "4 4" : undefined} />
              <text x={PAD.left - 6} y={y(tick) + 4} textAnchor="end" fontSize={11} fill="var(--color-text-secondary)">
                {`${tick} %`}
              </text>
            </g>
          ))}
          {xTicks.map((v) => (
            <text key={v} x={x(v - 1)} y={H - 10} textAnchor="middle" fontSize={11} fill="var(--color-text-secondary)">{v}</text>
          ))}
          <text x={(W + PAD.left) / 2} y={H} textAnchor="middle" fontSize={11} fill="var(--color-text-secondary)">
            {t("coverageCurve.xAxis")}
          </text>
          {data.n_80 !== null && (
            <line x1={x(data.n_80 - 1)} x2={x(data.n_80 - 1)} y1={y(80)} y2={y(0)}
              stroke="var(--color-border-strong)" strokeWidth={1} strokeDasharray="4 4" />
          )}
          <path d={path} fill="none" stroke="var(--color-accent)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
          {hp && (
            <g>
              <line x1={x(hover!)} x2={x(hover!)} y1={PAD.top} y2={y(0)} stroke="var(--color-text-secondary)" strokeWidth={1} />
              <circle cx={x(hover!)} cy={y(hp.pct)} r={4.5} fill="var(--color-accent)" stroke="var(--color-surface)" strokeWidth={2} />
            </g>
          )}
          {/* Grosse Trefferflaeche fuer die Maus */}
          <rect x={PAD.left} y={PAD.top} width={W - PAD.left - PAD.right} height={H - PAD.top - PAD.bottom} fill="transparent" />
        </svg>
        {hp && (
          <div role="status" className="absolute top-1 right-2 card px-2 py-1 text-xs text-theme-text pointer-events-none" data-testid="coverage-curve-tooltip">
            {t("coverageCurve.tooltip", { n: hp.n, pct: formatNumber(hp.pct), covered: hp.covered, possible: data.possible })}
          </div>
        )}
      </div>
      <details className="mt-1 text-xs text-theme-text-secondary">
        <summary className="cursor-pointer">{t("coverageCurve.table")}</summary>
        <table className="mt-1 text-theme-text">
          <thead>
            <tr><th scope="col" className="pr-4 text-left">{t("coverageCurve.colN")}</th><th scope="col" className="pr-4 text-right">{t("coverageCurve.colPct")}</th></tr>
          </thead>
          <tbody>
            {data.points.map((p) => (
              <tr key={p.n}><td className="pr-4">{p.n}</td><td className="pr-4 text-right tabular-nums">{`${formatNumber(p.pct)} %`}</td></tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
