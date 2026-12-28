import { BRANCHES, NODES, NODE_BY_ID, type SkillNodeData } from "../data/tree";
import { rankOf, type Ranks } from "../logic";
import { nodeSize } from "./SkillNode";

export type LinkState = "closed" | "open" | "passed";

/**
 * Маршрут линии: прямая, если узлы на одной оси; иначе один поворот со скосом.
 * От Ядра вверх-вбок линия выходит из верха, вниз-вбок — из боковой грани.
 */
function route(a: SkillNodeData, b: SkillNodeData) {
  const sa = nodeSize(a.id);
  const sb = nodeSize(b.id);
  const sx = Math.sign(b.x - a.x);
  const sy = Math.sign(b.y - a.y);
  const k = 18;

  if (sy === 0) return `M${a.x + (sx * sa.w) / 2} ${a.y}H${b.x - (sx * sb.w) / 2}`;
  if (sx === 0) return `M${a.x} ${a.y + (sy * sa.h) / 2}V${b.y - (sy * sb.h) / 2}`;
  if (sy < 0) {
    return `M${a.x} ${a.y - sa.h / 2}V${b.y + k}L${a.x + sx * k} ${b.y}H${b.x - (sx * sb.w) / 2}`;
  }
  return `M${a.x + (sx * sa.w) / 2} ${a.y}H${b.x - sx * k}L${b.x} ${a.y + k}V${b.y - sb.h / 2}`;
}

export function linkState(child: SkillNodeData, ranks: Ranks): LinkState {
  if (rankOf(ranks, child.parent!) === 0) return "closed";
  return rankOf(ranks, child.id) > 0 ? "passed" : "open";
}

export function LinkStroke({ d, state, color }: { d: string; state: LinkState; color: string }) {
  if (state === "closed") {
    return <path d={d} fill="none" stroke="#59616a" strokeOpacity=".75" strokeWidth="2" strokeDasharray="3 6" />;
  }
  if (state === "open") {
    return <path d={d} fill="none" stroke={color} strokeOpacity=".55" strokeWidth="3" />;
  }
  return (
    <>
      <path d={d} fill="none" stroke={color} strokeOpacity=".22" strokeWidth="16" />
      <path d={d} fill="none" stroke={color} strokeWidth="7" />
      <path d={d} fill="none" stroke="#fff" strokeOpacity=".5" strokeWidth="1.5" />
    </>
  );
}

export function Links({ ranks }: { ranks: Ranks }) {
  const order: LinkState[] = ["closed", "open", "passed"];
  const links = NODES.filter((n) => n.parent)
    .map((n) => ({ node: n, d: route(NODE_BY_ID[n.parent!], n), state: linkState(n, ranks) }))
    .sort((a, b) => order.indexOf(a.state) - order.indexOf(b.state));

  return (
    <svg width="1600" height="900" className="pointer-events-none absolute inset-0" aria-hidden>
      {links.map((l) => (
        <path key={`casing-${l.node.id}`} d={l.d} fill="none" stroke="#05070a" strokeOpacity=".7" strokeWidth="11" />
      ))}
      {links.map((l) => (
        <g key={l.node.id} data-link={l.state}>
          <LinkStroke d={l.d} state={l.state} color={BRANCHES[l.node.branch].color} />
        </g>
      ))}
    </svg>
  );
}
