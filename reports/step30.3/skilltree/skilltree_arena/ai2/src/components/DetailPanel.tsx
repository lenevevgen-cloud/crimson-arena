import { BRANCHES, NODES, type SkillNodeData } from "../data/tree";
import { branchProgress, points, pointsGenitive, type Build, type NodeInfo } from "../logic";
import { LockIcon, Pips, SkillIcon } from "./Icons";

const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"];

interface Props {
  node: SkillNodeData;
  info: NodeInfo;
  build: Build;
  onBuy: () => void;
  onSelect: (id: string) => void;
}

function LinkChip({ node, arrow, onSelect }: { node: SkillNodeData; arrow: "from" | "to" | "none"; onSelect: (id: string) => void }) {
  const hint = arrow === "from" ? "Открыто через: " : arrow === "to" ? "Ведёт к: " : "";
  return (
    <button type="button" className="link-chip" title={hint + node.name} aria-label={hint + node.name} onClick={() => onSelect(node.id)}>
      {arrow === "from" && <span className="text-[#8d949b]">←</span>}
      <span className="block h-[7px] w-[7px] rotate-45" style={{ background: BRANCHES[node.branch].color }} />
      {node.name}
      {arrow === "to" && <span className="text-[#8d949b]">→</span>}
    </button>
  );
}

function SectionLabel({ children }: { children: string }) {
  return (
    <div className="flex items-center gap-3">
      <span className="font-head text-[12px] tracking-[.3em] text-[#8d938f] uppercase">{children}</span>
      <span className="h-px flex-1 bg-[#d8ceb8]/12" />
    </div>
  );
}

export function DetailPanel({ node, info, build, onBuy, onSelect }: Props) {
  const branch = BRANCHES[node.branch];
  const color = branch.color;
  const isCore = node.id === "core";
  const { state, rank, maxRank, nextCost, missing, canBuy, parent } = info;
  const progress = branchProgress(node.branch, build.ranks);
  const children = NODES.filter((n) => n.parent === node.id);
  const locked = state === "locked";

  const chip = {
    locked: "Закрыто",
    available: "Не куплено",
    partial: "Куплено частично",
    max: isCore ? "Основа дерева" : "Максимальный ранг",
  }[state];

  return (
    <aside className="plate absolute top-[108px] left-[1176px] flex h-[772px] w-[404px] flex-col" aria-live="polite">
      <div className="h-[3px]" style={{ background: color }} />

      {/* ВЕТКА */}
      <header className="border-b border-[#d8ceb8]/12 px-7 pt-4 pb-4" style={{ background: `linear-gradient(180deg, ${color}1f, transparent)` }}>
        <div className="font-head text-[12px] tracking-[.42em] text-[#8d938f] uppercase">
          {isCore ? "Центр дерева" : "Ветка"}
        </div>
        <div className="mt-1 flex items-center justify-between">
          <div className="font-head text-[27px] leading-tight font-semibold tracking-[.2em] uppercase" style={{ color }}>
            {branch.name}
          </div>
          {!isCore && (
            <div className="font-head text-[15px] tracking-[.1em] text-[#b9b6ac]">
              {progress.have}
              <span className="text-[#6d737a]"> / {progress.total}</span>
            </div>
          )}
        </div>
        {!isCore && (
          <div className="mt-2 flex h-[5px] gap-[3px]">
            {Array.from({ length: progress.total }, (_, i) => (
              <span key={i} className="flex-1 -skew-x-[30deg]" style={{ background: i < progress.have ? color : "#2a3036" }} />
            ))}
          </div>
        )}
      </header>

      <div className="flex min-h-0 flex-1 flex-col px-7 pt-5">
        {/* Название */}
        <div className="flex items-center gap-4">
          <div
            className="flex h-[68px] w-[68px] shrink-0 items-center justify-center border bg-black/35"
            style={{ borderColor: locked ? "#464d55" : `${color}88`, color: locked ? "#5d656e" : color }}
          >
            <SkillIcon id={node.icon} size={42} />
          </div>
          <div className="min-w-0">
            <h2 className="font-head text-[30px] leading-[1.15] font-medium tracking-[.1em] text-[#f1ebdd] uppercase">
              {node.name}
            </h2>
            <div
              className="font-head mt-1 flex items-center gap-2 text-[13px] tracking-[.2em] uppercase"
              style={{ color: locked ? "#959ca3" : color }}
            >
              {locked && <LockIcon size={13} />}
              {chip}
            </div>
          </div>
        </div>

        {/* Описание */}
        <div className="mt-5">
          <SectionLabel>Описание</SectionLabel>
          {node.description ? (
            <p className="mt-3 text-[16px] leading-relaxed text-[#c5c2b8]">{node.description}</p>
          ) : (
            <div className="mt-3 h-[62px]" data-empty-description>
              <div className="h-[7px] w-full bg-[#d8ceb8]/8" />
              <div className="mt-[9px] h-[7px] w-[72%] bg-[#d8ceb8]/8" />
              <div className="mt-[10px] text-[13px] text-[#767d83]">Текст описания не передан в данных</div>
            </div>
          )}
        </div>

        {/* Ранги — как список уровней в панели области */}
        <div className="mt-4">
          <div className="flex items-center gap-3">
            <div className="flex-1">
              <SectionLabel>Ранги</SectionLabel>
            </div>
            <Pips have={rank} total={maxRank} color={color} size={9} />
          </div>
          <ol className="mt-2 space-y-[4px]">
            {node.costs.map((cost, i) => {
              const owned = i < rank;
              const next = i === rank && !locked;
              return (
                <li
                  key={i}
                  className="flex h-[28px] items-center gap-3 border px-3"
                  style={{
                    borderColor: next ? `${color}99` : "rgba(216,206,184,.08)",
                    background: owned ? `${color}1a` : "rgba(0,0,0,.28)",
                  }}
                >
                  <Pips have={owned ? 1 : 0} total={1} color={color} size={9} muted={!next} />
                  <span
                    className="font-head text-[14px] tracking-[.18em] uppercase"
                    style={{ color: owned || next ? "#e6e0d2" : "#737a81" }}
                  >
                    Ранг {ROMAN[i]}
                  </span>
                  <span
                    className="ml-auto text-[13px]"
                    style={{ color: owned ? color : next ? "#d7d2c5" : "#737a81" }}
                  >
                    {isCore ? "есть" : owned ? "куплен" : points(cost)}
                  </span>
                </li>
              );
            })}
          </ol>
        </div>

        {/* Связи узла: ← откуда открыто, → куда ведёт */}
        {(children.length > 0 || (parent && !locked)) && (
          <div className="mt-4">
            <SectionLabel>{isCore ? "Пути от ядра" : "Связи"}</SectionLabel>
            <div className="mt-2 flex flex-wrap gap-2">
              {parent && !locked && <LinkChip node={parent} arrow="from" onSelect={onSelect} />}
              {children.map((child) => (
                <LinkChip key={child.id} node={child} arrow={isCore ? "none" : "to"} onSelect={onSelect} />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Низ: цена и действие */}
      <footer className="border-t border-[#d8ceb8]/12 bg-black/25 px-7 pt-4 pb-6">
        {locked && parent && (
          <button
            type="button"
            onClick={() => onSelect(parent.id)}
            className="mb-4 flex w-full cursor-pointer items-center gap-3 border border-dashed border-[#6b737c]/60 px-3 py-2 text-left hover:bg-white/5"
          >
            <span className="text-[#959ca3]">
              <LockIcon size={20} />
            </span>
            <span className="flex-1">
              <span className="block text-[13px] text-[#8d949b]">Сначала откройте умение</span>
              <span className="font-head block text-[18px] tracking-[.16em] uppercase" style={{ color: BRANCHES[parent.branch].color }}>
                {parent.name}
              </span>
            </span>
            <span className="font-head text-[20px] text-[#959ca3]">→</span>
          </button>
        )}

        {nextCost !== null && (
          <div className="mb-3 flex items-end justify-between">
            <div>
              <div className="font-head text-[12px] tracking-[.24em] text-[#8d938f] uppercase">
                Цена следующего ранга
              </div>
              <div
                className="font-head mt-1 text-[28px] leading-none font-medium tracking-[.06em]"
                style={{ color: locked ? "#7d848b" : "#f1ebdd" }}
              >
                {points(nextCost)}
              </div>
            </div>
            <div className="text-right text-[13px] text-[#8d949b]">
              у вас
              <div className="font-head text-[18px] tracking-[.06em] text-[#c9c5ba]">{points(build.points)}</div>
            </div>
          </div>
        )}

        {!locked && nextCost !== null && missing > 0 && (
          <div className="-mt-1 mb-3 flex h-[6px] gap-[4px]" data-shortage aria-hidden>
            {Array.from({ length: nextCost }, (_, i) => (
              <span
                key={i}
                className="flex-1"
                style={i < build.points ? { background: "#d9cfb4" } : { border: "1px dashed #7b838c" }}
              />
            ))}
          </div>
        )}

        {state === "max" ? (
          <div
            className="action border"
            style={{ borderColor: `${color}77`, color, background: `${color}12` }}
          >
            {isCore ? "Всегда активно" : "Максимальный ранг"}
          </div>
        ) : locked ? (
          <button type="button" disabled className="action action-off">
            <LockIcon size={15} />
            Закрыто
          </button>
        ) : missing > 0 ? (
          <button type="button" disabled className="action action-off">
            Не хватает {pointsGenitive(missing)}
          </button>
        ) : (
          <button
            type="button"
            disabled={!canBuy}
            onClick={onBuy}
            className="action action-buy"
            style={{ ["--c" as string]: color }}
          >
            Купить ранг
          </button>
        )}
      </footer>
    </aside>
  );
}
