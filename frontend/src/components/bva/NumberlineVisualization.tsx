// REQ-3041, REQ-4015: NumberlineVisualization – SVG-Zahlenstrahl mit Markierungen und Fehlerwert-Kennzeichnung
import { useTranslation } from "react-i18next";
import type { MultiRangeBVAPoint } from "../../lib/bva-types";
import Decimal from "decimal.js";

interface NumberlineVisualizationProps {
  points: MultiRangeBVAPoint[];
  useSymbolicSpacing?: boolean;  // REQ-4015: Symbolische Abstände statt maßstabsgetreu
}

export function NumberlineVisualization({ points, useSymbolicSpacing = true }: NumberlineVisualizationProps) {
  const { t } = useTranslation();
  const width = 700;
  const height = 160;
  const margin = { left: 50, right: 50, top: 20, bottom: 50 };
  // Linie oben, darunter Wert, Position und Bereich, ganz unten die Legende (ohne Ueberlappung)
  const lineY = 45;
  const lineX1 = margin.left;
  const lineX2 = width - margin.right;

  if (points.length === 0) {
    return (
      <svg width={width} height={height} className="mx-auto" role="img" aria-label={t('numberline.empty')}>
        <text x={width / 2} y={height / 2} textAnchor="middle" fill="var(--color-text-muted)" fontSize="13">
          {t('numberline.empty')}
        </text>
      </svg>
    );
  }

  // REQ-4015: Berechne X-Position für jeden Punkt
  const getX = (idx: number, value: string): number => {
    if (useSymbolicSpacing) {
      // Symbolische Abstände: alle Punkte gleichmäßig verteilt
      return lineX1 + (idx / Math.max(1, points.length - 1)) * (lineX2 - lineX1);
    } else {
      // Maßstabsgetreu: basierend auf numerischem Wert
      const values = points.map((p) => new Decimal(p.value));
      const minVal = Decimal.min(...values);
      const maxVal = Decimal.max(...values);
      const range = maxVal.minus(minVal);
      
      if (range.isZero()) return (lineX1 + lineX2) / 2;
      
      const val = new Decimal(value);
      const normalized = val.minus(minVal).div(range);
      return lineX1 + normalized.toNumber() * (lineX2 - lineX1);
    }
  };

  return (
    <svg width={width} height={height} className="mx-auto" role="img"
      aria-label={t('numberline.ariaLabel', { values: points.map((p) => p.value).join(', ') })}>
      {/* Zahlenstrahl */}
      <line
        x1={lineX1}
        y1={lineY}
        x2={lineX2}
        y2={lineY}
        stroke="var(--color-text-muted)"
        strokeWidth="2"
      />

      {/* Marker fuer jeden Punkt */}
      {points.map((pt, idx) => {
        const isError = pt.isError;
        const isBoundary = pt.type === "boundary";
        const x = getX(idx, pt.value);
        
        // REQ-4015: Fehlerwertwerte rot, Grenzwerte blau, Innere Werte gelb
        let color = "var(--color-warning)";  // inside
        if (isError) {
          color = "var(--color-danger)";  // Fehler: rot
        } else if (isBoundary) {
          color = "var(--color-link)";  // boundary: blau
        }

        return (
          <g key={idx}>
            <circle
              cx={x}
              cy={lineY}
              r={isError ? 7 : (isBoundary ? 6 : 5)}
              fill={color}
              stroke="var(--color-surface)"
              strokeWidth="2"
            />
            {isError && (
              <text
                x={x}
                y={lineY + 1}
                textAnchor="middle"
                fontSize="10"
                fill="var(--color-surface)"
                fontWeight="bold"
              >
                ✗
              </text>
            )}
            <text
              x={x}
              y={lineY + 30}
              textAnchor="middle"
              fontSize="11"
              fill="var(--color-text-primary)"
              fontFamily="monospace"
            >
              {pt.value}
            </text>
            <text
              x={x}
              y={lineY + 45}
              textAnchor="middle"
              fontSize="10"
              fill="var(--color-text-secondary)"
            >
              {pt.label}
            </text>
            {pt.sourceRange && (
              <text
                x={x}
                y={lineY + 58}
                textAnchor="middle"
                fontSize="9"
                fill="var(--color-text-muted)"
              >
                {pt.sourceRange}
              </text>
            )}
          </g>
        );
      })}
      
      {/* Legende */}
      <g transform={`translate(${lineX1}, ${height - 14})`}>
        <circle cx={0} cy={0} r={4} fill="var(--color-link)" stroke="var(--color-surface)" strokeWidth="1" />
        <text x={12} y={4} fontSize="10" fill="var(--color-text-secondary)">{t('numberline.boundary')}</text>
        
        <circle cx={80} cy={0} r={4} fill="var(--color-warning)" stroke="var(--color-surface)" strokeWidth="1" />
        <text x={92} y={4} fontSize="10" fill="var(--color-text-secondary)">{t('numberline.inside')}</text>
        
        <circle cx={130} cy={0} r={5} fill="var(--color-danger)" stroke="var(--color-surface)" strokeWidth="1" />
        <text x={142} y={4} fontSize="10" fill="var(--color-text-secondary)">{t('numberline.error')}</text>
      </g>
    </svg>
  );
}
