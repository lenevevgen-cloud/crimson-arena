// Пиксель-движок: пререндер-объём в духе Diablo 1 / Halls of Torment.
// Один главный свет сверху-слева, 2–3 ступени светотени, AO по нижней
// кромке, тонкий rim-light на освещённой стороне, мягкая контактная тень.
// Контуры — тёмный черно-синий ink. Никакого белого контура и глоу.

export interface Pal {
  ink: string; // контур
  base: string; // основная поверхность
  light: string; // блик сверху-слева
  dark: string; // тень снизу
}

export interface Painter {
  ctx: CanvasRenderingContext2D;
  /** залитый прямоугольник */
  r(x: number, y: number, w: number, h: number, c: string): void;
  /** залитый эллипс */
  e(cx: number, cy: number, rx: number, ry: number, c: string): void;
  /** пиксель-точка */
  dot(cx: number, cy: number, c: string): void;
  /** линия (толщина в px, квадратные торцы — «пиксельный» штрих) */
  line(x1: number, y1: number, x2: number, y2: number, w: number, c: string): void;
  /** залитый многоугольник */
  poly(pts: [number, number][], c: string): void;
  /** кольцо/контур эллипса (кольца звука, ударные волны) */
  ring(cx: number, cy: number, rx: number, ry: number, c: string, a?: number): void;
  /** объёмный «блоб»: ink-обводка + база + свет сверху-слева + AO снизу + rim-light */
  blob(cx: number, cy: number, rx: number, ry: number, pal: Pal): void;
  /** объёмный прямоугольник: ink-рамка + свет сверху + тень снизу */
  box(x: number, y: number, w: number, h: number, pal: Pal): void;
  /** мягкая контактная тень под существом */
  shadow(cx: number, cy: number, rx: number, ry: number, a?: number): void;
}

export function createPainter(ctx: CanvasRenderingContext2D): Painter {
  const r = (x: number, y: number, w: number, h: number, c: string) => {
    ctx.fillStyle = c;
    ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
  };

  const e = (cx: number, cy: number, rx: number, ry: number, c: string) => {
    ctx.fillStyle = c;
    ctx.beginPath();
    ctx.ellipse(cx, cy, Math.max(0.2, rx), Math.max(0.2, ry), 0, 0, Math.PI * 2);
    ctx.fill();
  };

  const dot = (cx: number, cy: number, c: string) => {
    ctx.fillStyle = c;
    ctx.fillRect(Math.round(cx), Math.round(cy), 1, 1);
  };

  const line = (x1: number, y1: number, x2: number, y2: number, w: number, c: string) => {
    ctx.strokeStyle = c;
    ctx.lineWidth = w;
    ctx.lineCap = "butt";
    ctx.beginPath();
    ctx.moveTo(Math.round(x1) + 0.5, Math.round(y1) + 0.5);
    ctx.lineTo(Math.round(x2) + 0.5, Math.round(y2) + 0.5);
    ctx.stroke();
  };

  const poly = (pts: [number, number][], c: string) => {
    ctx.fillStyle = c;
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.closePath();
    ctx.fill();
  };

  const ring = (cx: number, cy: number, rx: number, ry: number, c: string, a = 1) => {
    ctx.save();
    ctx.globalAlpha = a;
    ctx.strokeStyle = c;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.ellipse(cx, cy, Math.max(0.5, rx), Math.max(0.5, ry), 0, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  };

  const blob = (cx: number, cy: number, rx: number, ry: number, pal: Pal) => {
    // контур
    e(cx, cy, rx + 1, ry + 1, pal.ink);
    // база
    e(cx, cy, rx, ry, pal.base);
    ctx.save();
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.clip();
    // AO по нижней кромке
    e(cx, cy + ry * 0.62, rx * 1.05, ry * 0.72, pal.dark);
    // главный свет сверху-слева
    e(cx - rx * 0.34, cy - ry * 0.42, rx * 0.72, ry * 0.62, pal.light);
    // тонкий rim-light по освещённой кромке
    ctx.strokeStyle = pal.light;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx - 0.5, ry - 0.5, 0, Math.PI * 0.92, Math.PI * 1.58);
    ctx.stroke();
    ctx.restore();
  };

  const box = (x: number, y: number, w: number, h: number, pal: Pal) => {
    r(x, y, w, h, pal.ink);
    r(x + 1, y + 1, w - 2, h - 2, pal.base);
    const lt = Math.max(1, Math.round(h * 0.28));
    const db = Math.max(1, Math.round(h * 0.26));
    r(x + 1, y + 1, w - 2, lt, pal.light);
    r(x + 1, y + h - 1 - db, w - 2, db, pal.dark);
  };

  const shadow = (cx: number, cy: number, rx: number, ry: number, a = 0.45) => {
    ctx.save();
    ctx.globalAlpha = a;
    ctx.fillStyle = "#000000";
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  };

  return { ctx, r, e, dot, line, poly, ring, blob, box, shadow };
}
