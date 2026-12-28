import { useLayoutEffect, useRef, useState, type ReactNode } from "react";

/** Вписывает макет 1600×900 в доступное место без перевёрстки. */
export function Scaled({ children, fit = "contain" }: { children: ReactNode; fit?: "contain" | "width" }) {
  const ref = useRef<HTMLDivElement>(null);
  const [box, setBox] = useState({ w: 1600, h: 900 });

  useLayoutEffect(() => {
    const el = ref.current!;
    const measure = () => setBox({ w: el.clientWidth, h: el.clientHeight });
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const scale = fit === "width" ? box.w / 1600 : Math.min(box.w / 1600, box.h / 900);

  return (
    <div ref={ref} className={fit === "width" ? "relative aspect-video w-full" : "relative h-full w-full"}>
      <div
        className="absolute"
        style={{
          width: 1600,
          height: 900,
          left: (box.w - 1600 * scale) / 2,
          top: fit === "width" ? 0 : (box.h - 900 * scale) / 2,
          transform: `scale(${scale})`,
          transformOrigin: "0 0",
        }}
      >
        {children}
      </div>
    </div>
  );
}
