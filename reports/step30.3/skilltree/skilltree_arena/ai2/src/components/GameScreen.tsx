import map from "../assets/map.jpg";
import { BRANCHES, NODES, NODE_BY_ID, type BranchId } from "../data/tree";
import { branchProgress, getInfo, type Build } from "../logic";
import { DetailPanel } from "./DetailPanel";
import { LinkStroke, Links, type LinkState } from "./Links";
import { SkillNode } from "./SkillNode";

interface Props {
  build: Build;
  selected: string;
  flash?: { id: string; n: number };
  onSelect: (id: string) => void;
  onBuy: () => void;
  onBack?: () => void;
}

const BRANCH_TAGS: { id: BranchId; x: number; y: number }[] = [
  { id: "vit", x: 35, y: 248 },
  { id: "combat", x: 1001, y: 96 },
  { id: "loot", x: 811, y: 608 },
  { id: "run", x: 732, y: 737 },
];

const LEGEND: { state: LinkState; label: string }[] = [
  { state: "closed", label: "Закрыт" },
  { state: "open", label: "Открыт" },
  { state: "passed", label: "Пройден" },
];

export function GameScreen({ build, selected, flash, onSelect, onBuy, onBack }: Props) {
  const node = NODE_BY_ID[selected];
  const all = NODES.filter((n) => n.id !== "core");
  const have = all.reduce((s, n) => s + (build.ranks[n.id] ?? 0), 0);
  const total = all.reduce((s, n) => s + n.costs.length, 0);

  return (
    <div className="relative h-[900px] w-[1600px] overflow-hidden bg-[#0a0e11] text-[#e6e0d2]">
      {/* фон: затемнённая карта мира */}
      <img src={map} alt="" className="absolute inset-0 h-full w-full object-cover" style={{ filter: "brightness(.92) saturate(.8)" }} draggable={false} />
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_37%_52%,rgba(6,10,13,.28),rgba(5,8,11,.76)_84%)]" />
      <div className="map-grid absolute inset-0" />

      {/* шапка */}
      <header className="absolute inset-x-0 top-0 flex h-[84px] items-center border-b border-[#d8ceb8]/15 bg-[#0c1013]/94 px-5">
        <button type="button" onClick={onBack} className="muted-btn">
          <span className="text-[20px] leading-none">‹</span> Назад
        </button>
        <span className="mx-6 h-10 w-px bg-[#d8ceb8]/14" />
        <h1 className="font-head text-[30px] font-semibold tracking-[.34em] text-[#f1ebdd] uppercase">
          Дерево умений
        </h1>

        <div className="ml-auto flex items-center gap-7">
          <div className="text-right">
            <div className="font-head text-[11px] tracking-[.3em] text-[#8d938f] uppercase">Изучено рангов</div>
            <div className="font-head text-[22px] tracking-[.08em]">
              {have}
              <span className="text-[#6d737a]"> / {total}</span>
            </div>
          </div>
          <div className="plate flex h-[58px] items-center gap-4 px-5">
            <span className="block h-[14px] w-[14px] rotate-45 bg-[#d9cfb4] shadow-[0_0_10px_rgba(217,207,180,.45)]" />
            <span className="font-head text-[13px] tracking-[.28em] text-[#a9a89f] uppercase">Очки умений</span>
            <span data-points className="font-head min-w-[26px] text-right text-[36px] leading-none font-semibold text-[#f4eedf]">
              {build.points}
            </span>
          </div>
        </div>
      </header>

      <Links ranks={build.ranks} />

      {BRANCH_TAGS.map(({ id, x, y }) => {
        const p = branchProgress(id, build.ranks);
        const b = BRANCHES[id];
        const active = node.branch === id;
        return (
          <div
            key={id}
            className="font-head absolute flex h-[30px] items-center gap-3 border-l-[3px] bg-[#0c1013]/90 pr-3 pl-3 text-[14px] tracking-[.28em] uppercase"
            style={{ left: x, top: y, borderColor: b.color, color: active ? b.color : "#b6b4aa" }}
          >
            {b.name}
            <span className="text-[13px] tracking-[.08em] text-[#7d848b]">
              {p.have}/{p.total}
            </span>
          </div>
        );
      })}

      {NODES.map((n) => (
        <SkillNode
          key={n.id}
          node={n}
          info={getInfo(n, build)}
          selected={n.id === selected}
          flash={flash?.id === n.id ? flash.n : 0}
          onSelect={onSelect}
        />
      ))}

      {/* легенда путей */}
      <div className="plate absolute bottom-5 left-5 flex h-[42px] items-center gap-5 px-4">
        <span className="font-head text-[11px] tracking-[.3em] text-[#8d938f] uppercase">Путь</span>
        {LEGEND.map((l) => (
          <span key={l.state} className="flex items-center gap-2 text-[13px] text-[#b9b6ac]">
            <svg width="34" height="16" aria-hidden>
              <LinkStroke d="M0 8H34" state={l.state} color="#d9cfb4" />
            </svg>
            {l.label}
          </span>
        ))}
      </div>

      <DetailPanel node={node} info={getInfo(node, build)} build={build} onBuy={onBuy} onSelect={onSelect} />
    </div>
  );
}
