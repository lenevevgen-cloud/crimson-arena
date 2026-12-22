import { getGlyph } from "@/font/glyphs";
import { mix } from "@/font/engine";

/**
 * Инженерная схема глифа: та же индексная маска, что у рендерера,
 * показанная как измеряемый объект — сетка 5×9, метрические линии, шаг.
 */
export function MetricDiagram({ ch = "Ж" }: { ch?: string }) {
  const mask = getGlyph(ch).mask;
  const C = 36;
  const X0 = 62;
  const Y0 = 46;
  const W = C * 5;
  const H = C * 9;
  const baseline = Y0 + C * 8;

  return (
    <svg viewBox="0 0 380 452" className="w-full" role="img" aria-label="Схема метрик глифа Ж">
      <rect x="0" y="0" width="380" height="452" fill="#1c1f2e" />
      {/* риски шкалы на левом поле */}
      {Array.from({ length: 30 }).map((_, i) => (
        <line
          key={i}
          x1="24"
          x2={i % 5 === 0 ? "38" : "31"}
          y1={Y0 + i * 11}
          y2={Y0 + i * 11}
          stroke="#333c52"
          strokeWidth="1"
        />
      ))}

      {/* сетка бокса */}
      {mask.map((row, r) =>
        row.split("").map((cell, c) => (
          <rect
            key={`${r}-${c}`}
            x={X0 + c * C}
            y={Y0 + r * C}
            width={C}
            height={C}
            fill={cell === "#" ? "#e2653f" : "none"}
            stroke="#333c52"
            strokeWidth="1"
          />
        )),
      )}
      <rect x={X0} y={Y0} width={W} height={H} fill="none" stroke="#4b5876" strokeWidth="1.5" />

      {/* базовая линия */}
      <line x1={X0 - 26} x2={X0 + W + 26} y1={baseline} y2={baseline} stroke="#9fd8f0" strokeWidth="1.5" strokeDasharray="7 4" />
      <text x={X0 + W + 30} y={baseline + 4} className="fill-[#9fd8f0] font-mono text-[10px]">
        БАЗОВАЯ
      </text>

      {/* кап-полоса */}
      <path d={`M ${X0 - 14} ${Y0 + C} L ${X0 - 22} ${Y0 + C} L ${X0 - 22} ${baseline} L ${X0 - 14} ${baseline}`} fill="none" stroke="#e2653f" strokeWidth="1.5" />
      <text x={X0 - 28} y={Y0 + C * 4.5} textAnchor="end" className="fill-[#e2653f] font-mono text-[10px]">
        КАП 1…7
      </text>

      {/* x-высота */}
      <path d={`M ${X0 + W + 14} ${Y0 + C * 3} L ${X0 + W + 22} ${Y0 + C * 3} L ${X0 + W + 22} ${baseline} L ${X0 + W + 14} ${baseline}`} fill="none" stroke="#8c96ad" strokeWidth="1.5" />
      <text x={X0 + W + 28} y={Y0 + C * 5.5} className="fill-[#8c96ad] font-mono text-[10px]">
        X 3…7
      </text>

      {/* подписи строк */}
      <text x={X0 - 28} y={Y0 + 14} textAnchor="end" className="fill-[#8c96ad] font-mono text-[10px]">
        0 · ДИАКР.
      </text>
      <text x={X0 - 28} y={Y0 + C * 8 + 22} textAnchor="end" className="fill-[#8c96ad] font-mono text-[10px]">
        8 · ВЫНОС
      </text>

      {/* шаг */}
      <line x1={X0} x2={X0 + C * 6} y1={Y0 + H + 30} y2={Y0 + H + 30} stroke="#4b5876" strokeWidth="1.5" />
      <line x1={X0} x2={X0} y1={Y0 + H + 24} y2={Y0 + H + 36} stroke="#4b5876" strokeWidth="1.5" />
      <line x1={X0 + C * 6} x2={X0 + C * 6} y1={Y0 + H + 24} y2={Y0 + H + 36} stroke="#4b5876" strokeWidth="1.5" />
      <text x={X0 + C * 3} y={Y0 + H + 52} textAnchor="middle" className="fill-[#dfe7f5] font-mono text-[10px]">
        ШАГ 6 = 5 + 1
      </text>

      {/* заголовок чертежа */}
      <text x="24" y="26" className="fill-[#8c96ad] font-mono text-[10px] tracking-[0.2em]">
        ГЛИФ «{ch}» · МАСКА 5×9 · 45 БИТ
      </text>
      <line x1="24" x2="356" y1="34" y2="34" stroke="#262b3c" strokeWidth="1" />
    </svg>
  );
}

/** Матрица Байера 4×4 — печатается как таблица, чтобы её можно было сверить. */
export function BayerTable({ matrix }: { matrix: number[][] }) {
  return (
    <table className="border-collapse font-mono text-[11px]">
      <tbody>
        {matrix.map((row, i) => (
          <tr key={i}>
            {row.map((v, j) => (
              <td
                key={j}
                className="num h-8 w-8 border border-[#262b3c] text-center"
                style={{
                  // документированная смесь: mix(P01, P03, v/15)
                  background: mix("#1c1f2e", "#333c52", v / 15),
                  color: v > 7 ? "#dfe7f5" : "#8c96ad",
                }}
              >
                {v}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
