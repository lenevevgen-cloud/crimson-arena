import { PROPS } from "@/data/props";
import { cn } from "@/utils/cn";

type Props = { mode: "sprite" | "silhouette" };

export default function SpriteGrid({ mode }: Props) {
  const silhouette = mode === "silhouette";

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 className="font-serif text-xl text-[#efe6d4]">
            {silhouette ? "Силуэты предметов" : "Спрайты предметов"}
          </h2>
          <p className="mt-1 max-w-2xl text-sm leading-relaxed text-amber-50/45">
            {silhouette
              ? "Каждый предмет отдельной картинкой: та же альфа-матка, залитая костяным цветом. Наведите курсор на карточку, чтобы увидеть цветной спрайт."
              : "16 видов на прозрачном фоне, вид сверху, без тени. В арене масштабируются до 86–120 px — сопоставимо с героем 68 px при кадре 1280×720."}
          </p>
        </div>
        <span className="rounded-full border border-amber-100/15 px-3 py-1 text-[11px] tracking-wide text-amber-100/55">
          {PROPS.length} видов · WebP lossless · 320 px по длинной стороне
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-4">
        {PROPS.map((p) => (
          <article
            key={p.id}
            className="group flex flex-col overflow-hidden rounded-xl border border-amber-100/10 bg-[#17130f] transition-colors hover:border-amber-200/25"
          >
            <div
              className={cn(
                "relative grid h-40 place-items-center overflow-hidden",
                silhouette ? "bg-[#1b1611]" : "checker",
              )}
            >
              <div className="relative h-[134px] w-[134px]">
                <img
                  src={silhouette ? p.silhouette : p.sprite}
                  alt={p.title}
                  draggable={false}
                  loading="lazy"
                  className="absolute inset-0 m-auto max-h-[134px] max-w-[134px] object-contain"
                  style={
                    silhouette
                      ? { filter: "drop-shadow(0 0 14px rgba(236,229,214,0.12))" }
                      : undefined
                  }
                />
                {silhouette && (
                  <img
                    src={p.sprite}
                    alt=""
                    aria-hidden
                    draggable={false}
                    loading="lazy"
                    className="absolute inset-0 m-auto max-h-[134px] max-w-[134px] object-contain opacity-0 transition-opacity duration-200 group-hover:opacity-100"
                  />
                )}
              </div>
              <span className="absolute left-2 top-2 rounded bg-black/55 px-1.5 py-0.5 text-[10px] leading-none tracking-wide text-amber-50/60">
                {p.w}×{p.h}
              </span>
              <a
                href={silhouette ? p.silhouette : p.sprite}
                download={`${p.id}${silhouette ? "_silhouette" : ""}.webp`}
                title="Скачать WebP"
                className="absolute right-2 top-2 grid h-6 w-6 place-items-center rounded bg-black/60 text-[12px] leading-none text-amber-50/60 no-underline transition-colors hover:bg-amber-200/20 hover:text-amber-50"
              >
                ↓
              </a>
            </div>

            <div className="flex flex-1 flex-col gap-1 p-3">
              <div className="flex items-baseline justify-between gap-2">
                <h3 className="text-[13px] font-medium leading-tight text-[#eae0cc]">{p.title}</h3>
                <span className="shrink-0 text-[10px] text-amber-200/45">{p.count} шт.</span>
              </div>
              <p className="text-[11px] leading-snug text-amber-50/40">{p.note}</p>
              <p className="mt-auto pt-1 text-[10px] tracking-wide text-amber-200/50">
                {p.placedMin === p.placedMax
                  ? `в арене ${p.placedMin} px`
                  : `в арене ${p.placedMin}–${p.placedMax} px`}
              </p>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
