// Interactive 3D cohort map (canvas, no external libraries).
// Each point is a validation student: X = first-semester approval ratio, Y (up) = predicted
// Dropout probability, Z (depth) = first-semester average grade. Colour = actual outcome.
// Lets an advisor see where a student sits relative to similar students.
import { cssVar, digits, pct, prefersReducedMotion, t } from "./util.js";

type Point = [number, number, number, number]; // ratio, grade, p_dropout, target
interface Projected { sx: number; sy: number; depth: number; idx: number; r: number }

let cohortCache: Promise<Point[]> | null = null;
function loadCohort(): Promise<Point[]> {
  if (!cohortCache) {
    cohortCache = fetch("/api/cohort", { credentials: "same-origin" })
      .then((r) => r.json())
      .then((d: { points: Point[] }) => d.points);
  }
  return cohortCache;
}

class CohortMap {
  private ctx: CanvasRenderingContext2D;
  private yaw = -0.65;
  private pitch = 0.42;
  private readonly yaw0: number;
  private readonly pitch0: number;
  private width = 0;
  private height = 0;
  private dpr = 1;
  private dragging = false;
  private lastX = 0;
  private lastY = 0;
  private autorotate: boolean;
  private running = false;
  private visible = false;
  private projected: Projected[] = [];
  private colors: Record<string, string> = {};
  private hover = -1;

  constructor(
    private canvas: HTMLCanvasElement,
    private points: Point[],
    private highlight: [number, number, number] | null,
    private compact: boolean,
    private tip: HTMLElement | null,
  ) {
    this.ctx = canvas.getContext("2d") as CanvasRenderingContext2D;
    this.autorotate = canvas.dataset.autorotate === "1" && !prefersReducedMotion();
    this.yaw0 = this.yaw;
    this.pitch0 = this.pitch;
    this.readColors();
    this.resize();
    this.bind();
    this.draw();
  }

  private readColors(): void {
    this.colors = {
      dropout: cssVar("--dropout"), enrolled: cssVar("--enrolled"), graduate: cssVar("--graduate"),
      axis: cssVar("--border-strong"), text: cssVar("--text-2"), ink: cssVar("--ink"), focus: cssVar("--focus"),
      surface: cssVar("--surface"),
    };
  }

  private resize(): void {
    const rect = this.canvas.getBoundingClientRect();
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.width = Math.max(rect.width, 200);
    this.height = Math.max(rect.height, 200);
    this.canvas.width = Math.round(this.width * this.dpr);
    this.canvas.height = Math.round(this.height * this.dpr);
    this.ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
  }

  private bind(): void {
    const ro = new ResizeObserver(() => { this.resize(); this.draw(); });
    ro.observe(this.canvas);
    const io = new IntersectionObserver((entries) => {
      this.visible = entries[0].isIntersecting;
      if (this.visible && this.autorotate) this.loop();
    });
    io.observe(this.canvas);
    document.addEventListener("themechange", () => { this.readColors(); this.draw(); });
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { this.readColors(); this.draw(); });

    this.canvas.addEventListener("pointerdown", (e) => {
      this.dragging = true;
      this.autorotate = false;
      this.lastX = e.clientX;
      this.lastY = e.clientY;
      this.canvas.setPointerCapture(e.pointerId);
    });
    this.canvas.addEventListener("pointermove", (e) => {
      if (this.dragging) {
        this.rotate((e.clientX - this.lastX) * 0.008, (e.clientY - this.lastY) * 0.006);
        this.lastX = e.clientX;
        this.lastY = e.clientY;
      } else if (!this.compact) {
        this.hoverAt(e.offsetX, e.offsetY);
      }
    });
    const end = (): void => { this.dragging = false; };
    this.canvas.addEventListener("pointerup", end);
    this.canvas.addEventListener("pointercancel", end);
    this.canvas.addEventListener("pointerleave", () => { this.hover = -1; this.showTip(null); this.draw(); });
    this.canvas.addEventListener("keydown", (e) => {
      const step = 0.12;
      const map: Record<string, [number, number]> = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] };
      if (map[e.key]) {
        e.preventDefault();
        this.autorotate = false;
        this.rotate(map[e.key][0], map[e.key][1]);
      }
    });
  }

  reset(): void {
    this.yaw = this.yaw0;
    this.pitch = this.pitch0;
    this.draw();
  }

  private rotate(dYaw: number, dPitch: number): void {
    this.yaw += dYaw;
    this.pitch = Math.max(-1.2, Math.min(1.2, this.pitch + dPitch));
    this.draw();
  }

  private loop(): void {
    if (this.running) return;
    this.running = true;
    const tick = (): void => {
      if (!this.autorotate || !this.visible) { this.running = false; return; }
      this.yaw += 0.0025;
      this.draw();
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  // world coordinates in [-1, 1]
  private world(ratio: number, grade: number, p: number): [number, number, number] {
    return [ratio * 2 - 1, p * 2 - 1, (grade / 20) * 2 - 1];
  }

  private project(x: number, y: number, z: number): [number, number, number] {
    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw);
    const cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
    const x1 = x * cy - z * sy;
    const z1 = x * sy + z * cy;
    const y2 = y * cp - z1 * sp;
    const z2 = y * sp + z1 * cp;
    const dist = 4.2;
    const scale = (Math.min(this.width, this.height) * (this.compact ? 0.92 : 0.82)) / (dist - z2) * 1.25;
    return [this.width / 2 + x1 * scale, this.height / 2 - y2 * scale + (this.compact ? -8 : 0), z2];
  }

  private draw(): void {
    const { ctx } = this;
    ctx.clearRect(0, 0, this.width, this.height);
    // cube edges
    const corners: Array<[number, number, number]> = [];
    for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) corners.push([x, y, z]);
    const edges = [[0, 1], [0, 2], [0, 4], [1, 3], [1, 5], [2, 3], [2, 6], [3, 7], [4, 5], [4, 6], [5, 7], [6, 7]];
    ctx.strokeStyle = this.colors.axis;
    ctx.globalAlpha = 0.55;
    ctx.lineWidth = 1;
    edges.forEach(([a, b]) => {
      const p1 = this.project(...corners[a]);
      const p2 = this.project(...corners[b]);
      ctx.beginPath();
      ctx.moveTo(p1[0], p1[1]);
      ctx.lineTo(p2[0], p2[1]);
      ctx.stroke();
    });
    // risk threshold plane hint (horizontal line at mid-height on back face)
    ctx.globalAlpha = 1;

    // points
    const palette = [this.colors.dropout, this.colors.enrolled, this.colors.graduate];
    this.projected = this.points.map((pt, idx) => {
      const [sx, sy, depth] = this.project(...this.world(pt[0], pt[1], pt[2]));
      return { sx, sy, depth, idx, r: this.compact ? 2.6 : 3.4 };
    });
    this.projected.sort((a, b) => a.depth - b.depth);
    for (const pr of this.projected) {
      const pt = this.points[pr.idx];
      ctx.globalAlpha = 0.35 + 0.55 * ((pr.depth + 1.8) / 3.6);
      ctx.fillStyle = palette[pt[3]] || this.colors.text;
      ctx.beginPath();
      ctx.arc(pr.sx, pr.sy, pr.idx === this.hover ? pr.r + 2.5 : pr.r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;

    if (this.highlight) {
      const [sx, sy] = this.project(...this.world(this.highlight[0], this.highlight[1], this.highlight[2]));
      ctx.strokeStyle = this.colors.focus;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(sx, sy, 11, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillStyle = this.colors.ink;
      ctx.beginPath();
      ctx.arc(sx, sy, 6, 0, Math.PI * 2);
      ctx.fill();
      ctx.font = "600 12px Plus Jakarta Sans, Noto Sans Bengali, sans-serif";
      ctx.fillStyle = this.colors.ink;
      ctx.fillText(t("this_student"), sx + 14, sy - 10);
    }

    if (!this.compact) {
      // axis labels at the ends of three edges from the origin corner
      ctx.font = "600 12px Plus Jakarta Sans, Noto Sans Bengali, sans-serif";
      ctx.fillStyle = this.colors.text;
      const lbl = (pos: [number, number, number], text: string): void => {
        const [x, y] = this.project(...pos);
        ctx.fillText(text, x + 6, y + 4);
      };
      lbl([1.08, -1, -1], `${t("axis_x")} →`);
      lbl([-1, 1.1, -1], `↑ ${t("axis_y")}`);
      lbl([-1, -1, 1.12], `${t("axis_z")} →`);
    }
  }

  private hoverAt(x: number, y: number): void {
    let best = -1;
    let bestD = 64;
    for (let i = this.projected.length - 1; i >= 0; i--) {
      const pr = this.projected[i];
      const d = (pr.sx - x) ** 2 + (pr.sy - y) ** 2;
      if (d < bestD) { bestD = d; best = pr.idx; }
    }
    if (best !== this.hover) {
      this.hover = best;
      this.draw();
    }
    if (best >= 0) {
      const pt = this.points[best];
      const cls = [t("classes.Dropout"), t("classes.Enrolled"), t("classes.Graduate")][pt[3]];
      this.showTip(t("cohort_tip", { cls, ar: pct(pt[0]), g: digits(pt[1].toFixed(1)), p: pct(pt[2]) }), x, y);
    } else {
      this.showTip(null);
    }
  }

  private showTip(text: string | null, x = 0, y = 0): void {
    if (!this.tip) return;
    if (!text) { this.tip.style.opacity = "0"; return; }
    this.tip.textContent = text;
    this.tip.style.left = `${Math.min(x + 14, this.width - 200)}px`;
    this.tip.style.top = `${Math.max(y - 40, 6)}px`;
    this.tip.style.opacity = "1";
  }
}

function summarize(points: Point[]): string {
  const low = points.filter((p) => p[0] < 0.5);
  const high = points.filter((p) => p[0] >= 0.5);
  const rate = (arr: Point[]): number => (arr.length ? arr.filter((p) => p[3] === 0).length / arr.length : 0);
  return t("cohort_summary", { n: points.length, a: pct(rate(low)), b: pct(rate(high)) });
}

export function initCohort3D(): void {
  const canvases = document.querySelectorAll<HTMLCanvasElement>("canvas[data-cohort3d]");
  if (!canvases.length) return;
  const start = (canvas: HTMLCanvasElement): void => {
    loadCohort().then((points) => {
      let highlight: [number, number, number] | null = null;
      if (canvas.dataset.highlight) {
        const parts = canvas.dataset.highlight.split(",").map(Number);
        if (parts.length === 3 && parts.every((v) => Number.isFinite(v))) highlight = [parts[0], parts[1], parts[2]];
      }
      const stage = canvas.closest("[data-cohort-stage]");
      const map = new CohortMap(canvas, points, highlight, canvas.dataset.compact === "1", stage?.querySelector("[data-cohort-tip]") || null);
      stage?.querySelector("[data-cohort-reset]")?.addEventListener("click", () => map.reset());
      const summary = document.querySelector<HTMLElement>("[data-cohort-summary]");
      if (summary) summary.textContent = summarize(points);
    }).catch(() => {
      const summary = document.querySelector<HTMLElement>("[data-cohort-summary]");
      if (summary) summary.textContent = t("network_error");
    });
  };
  // Lazy start: only when the canvas is near the viewport
  const io = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        io.unobserve(entry.target);
        start(entry.target as HTMLCanvasElement);
      }
    });
  }, { rootMargin: "200px" });
  canvases.forEach((c) => io.observe(c));
}
