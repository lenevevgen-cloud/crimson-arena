import { BRANCHES, type SkillNodeData } from "../data/tree";
import type { NodeInfo } from "../logic";
import { LockIcon, Pips, SkillIcon } from "./Icons";

export const nodeSize = (id: string) => (id === "core" ? { w: 152, h: 160 } : { w: 122, h: 128 });

/** Прямоугольник со скошенными углами, inset — отступ наружу (отрицательный — внутрь). */
function chamfer(w: number, h: number, c: number, out = 0) {
  const x0 = -out;
  const y0 = -out;
  const x1 = w + out;
  const y1 = h + out;
  return `M${x0 + c} ${y0}H${x1 - c}L${x1} ${y0 + c}V${y1 - c}L${x1 - c} ${y1}H${x0 + c}L${x0} ${y1 - c}V${y0 + c}Z`;
}

interface Props {
  node: SkillNodeData;
  info: NodeInfo;
  selected: boolean;
  flash: number;
  onSelect: (id: string) => void;
}

export function SkillNode({ node, info, selected, flash, onSelect }: Props) {
  const { w, h } = nodeSize(node.id);
  const isCore = node.id === "core";
  const color = BRANCHES[node.branch].color;
  const { state, rank, maxRank, canBuy } = info;
  const locked = state === "locked";
  const c = isCore ? 30 : 12;

  const frame = {
    locked: { stroke: "#464d55", width: 1, opacity: 1, tint: 0, dash: "5 4" },
    available: { stroke: color, width: 1.5, opacity: canBuy ? 0.62 : 0.34, tint: 0, dash: undefined },
    partial: { stroke: color, width: 2, opacity: 0.9, tint: 0.11, dash: undefined },
    max: { stroke: color, width: 2.5, opacity: 1, tint: 0.24, dash: undefined },
  }[state];

  const iconColor = locked ? "#555d66" : color;
  const stateLabel = {
    locked: "закрыто",
    available: "доступно",
    partial: "куплено частично",
    max: "максимальный ранг",
  }[state];

  return (
    <button
      type="button"
      data-node={node.id}
      aria-pressed={selected}
      aria-label={`${node.name}: ${stateLabel}, ранг ${rank} из ${maxRank}`}
      onClick={() => onSelect(node.id)}
      className="skill-node absolute block cursor-pointer outline-none"
      style={{ left: node.x - w / 2, top: node.y - h / 2, width: w, height: h, zIndex: selected ? 3 : 2 }}
    >
      <svg width={w} height={h} className="absolute inset-0 overflow-visible" aria-hidden>
        {selected && (
          <g style={{ filter: `drop-shadow(0 0 10px ${color}99)` }}>
            <path d={chamfer(w, h, c + 3, 7)} fill="none" stroke={color} strokeWidth="2" />
            {/* уголки-захваты */}
            <path
              d={`M-14 12V-14H12 M${w - 12} -14H${w + 14}V12 M${w + 14} ${h - 12}V${h + 14}H${w - 12} M12 ${h + 14}H-14V${h - 12}`}
              fill="none"
              stroke={color}
              strokeWidth="3"
            />
          </g>
        )}
        <path d={chamfer(w, h, c)} fill={locked ? "rgba(13,15,18,.93)" : "rgba(15,19,23,.96)"} />
        {frame.tint > 0 && <path d={chamfer(w, h, c)} fill={color} fillOpacity={frame.tint} />}
        <path
          className="node-hover"
          d={chamfer(w, h, c)}
          fill="#fff"
        />
        <path
          d={chamfer(w, h, c)}
          fill="none"
          stroke={frame.stroke}
          strokeOpacity={frame.opacity}
          strokeWidth={frame.width}
          strokeDasharray={frame.dash}
        />
        <path
          d={chamfer(w, h, c - 2, -5)}
          fill="none"
          stroke={locked ? "#2a2f35" : color}
          strokeOpacity={locked ? 1 : 0.14}
        />
      </svg>

      <span
        className="relative flex h-full flex-col items-center justify-center"
        style={{ gap: isCore ? 10 : 9, paddingTop: 4 }}
      >
        <span style={{ color: iconColor, opacity: state === "available" && !canBuy ? 0.6 : 1 }}>
          <SkillIcon id={node.icon} size={isCore ? 62 : 46} />
        </span>
        <span
          className="font-head uppercase leading-none whitespace-nowrap"
          style={{
            fontSize: isCore ? 15 : 15.5,
            letterSpacing: isCore ? ".12em" : ".13em",
            marginRight: "-.13em",
            color: locked ? "#747b83" : "#ece6d8",
          }}
        >
          {node.name}
        </span>
        {!isCore && (
          <Pips have={rank} total={maxRank} color={color} muted={locked} size={8} gap={maxRank > 3 ? 6 : 8} />
        )}
      </span>

      {/* значок состояния в правом верхнем углу */}
      {locked && (
        <span className="badge border-[#4b525a] bg-[#14181c] text-[#8b929a]">
          <LockIcon size={14} />
        </span>
      )}
      {canBuy && (
        <span className="badge bg-[#14181c]" style={{ borderColor: color, color }}>
          <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden>
            <path d="M6 1v10M1 6h10" stroke="currentColor" strokeWidth="2" />
          </svg>
        </span>
      )}
      {state === "max" && !isCore && (
        <span
          className="font-head absolute -top-[9px] left-1/2 -translate-x-1/2 px-2 text-[11px] leading-[17px] font-semibold tracking-[.2em] text-[#0c0f12] uppercase"
          style={{ background: color }}
        >
          макс
        </span>
      )}

      {flash > 0 && (
        <span key={flash} className="buy-flash pointer-events-none absolute inset-0" style={{ borderColor: color }} />
      )}
    </button>
  );
}
