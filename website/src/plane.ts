// The 30 scenes on a log-log plane: control NRMSE across, NEAR NRMSE up, with the equal line and the 1.10 margin.
import type { Scene } from "./data";

const NS = "http://www.w3.org/2000/svg";
const W = 480, H = 360, L = 64, R = 16, T = 16, B = 52;
const LO = Math.log10(0.01), HI = Math.log10(2);
const TICKS = [0.01, 0.1, 1];

function el<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number>, text?: string): SVGElementTagNameMap[K] {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
  if (text !== undefined) e.textContent = text;
  return e;
}

const x = (v: number) => L + ((Math.log10(v) - LO) / (HI - LO)) * (W - L - R);
const y = (v: number) => H - B - ((Math.log10(v) - LO) / (HI - LO)) * (H - T - B);

export function drawPlane(host: HTMLElement, scenes: Scene[], selected: number, dark: boolean, onPick: (seed: number) => void): void {
  const ink = dark ? "#e3ecec" : "#132325", ink2 = dark ? "#b9c8ca" : "#3b4d50", ink3 = dark ? "#98abae" : "#536569";
  const accent = dark ? "#c6b6ea" : "#74548e", hair = dark ? "rgb(227 236 236 / 0.14)" : "rgb(19 35 37 / 0.12)", surface = dark ? "#162022" : "#ffffff";
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `The 30 scenes on log scales, control NRMSE across and NEAR NRMSE up. Every point lies above the equal line. Scene ${selected} is marked.` });
  for (const t of TICKS) {
    svg.append(el("line", { x1: x(t), x2: x(t), y1: T, y2: H - B, stroke: hair }));
    svg.append(el("line", { x1: L, x2: W - R, y1: y(t), y2: y(t), stroke: hair }));
    svg.append(el("text", { x: x(t), y: H - B + 18, "text-anchor": "middle", "font-size": 12, fill: ink3, "font-family": "Martian Mono, monospace" }, String(t)));
    svg.append(el("text", { x: L - 8, y: y(t) + 4, "text-anchor": "end", "font-size": 12, fill: ink3, "font-family": "Martian Mono, monospace" }, String(t)));
  }
  svg.append(el("text", { x: (L + W - R) / 2, y: H - 10, "text-anchor": "middle", "font-size": 13, fill: ink2, "font-family": "Newsreader, serif" }, "Control NRMSE"));
  svg.append(el("text", { x: 16, y: (T + H - B) / 2, "text-anchor": "middle", "font-size": 13, fill: ink2, "font-family": "Newsreader, serif", transform: `rotate(-90 16 ${(T + H - B) / 2})` }, "NEAR NRMSE"));
  const lo = 0.01, hi = 2;
  svg.append(el("line", { x1: x(lo), y1: y(lo), x2: x(hi), y2: y(hi), stroke: ink2, "stroke-width": 1.2 }));
  svg.append(el("line", { x1: x(lo), y1: y(lo * 1.1), x2: x(hi / 1.1), y2: y(hi), stroke: ink2, "stroke-width": 1, "stroke-dasharray": "4 4" }));
  const points = el("g", {});
  let picked: Scene | undefined;
  for (const s of scenes) {
    const cx = x(s.nrmse.knls_k2), cy = y(s.nrmse.near_k2);
    if (s.seed === selected) { picked = s; continue; }
    const c = el("circle", { cx, cy, r: 4.5, fill: surface, stroke: ink3, "stroke-width": 1.5, class: "plane-point" });
    c.append(el("title", {}, `Scene ${s.seed}`));
    c.addEventListener("click", () => onPick(s.seed));
    points.append(c);
  }
  const failure = scenes.find((s) => s.seed === 10013);
  if (failure && failure.seed !== selected) {
    points.append(el("text", { x: x(failure.nrmse.knls_k2) - 10, y: y(failure.nrmse.near_k2) + 4, "text-anchor": "end", "font-size": 12, fill: ink2, stroke: surface, "stroke-width": 4, "paint-order": "stroke", "font-family": "Newsreader, serif" }, "Scene 10013"));
  }
  if (picked) {
    const cx = x(picked.nrmse.knls_k2), cy = y(picked.nrmse.near_k2);
    const c = el("circle", { cx, cy, r: 6, fill: accent, stroke: surface, "stroke-width": 1.5, class: "plane-point" });
    c.append(el("title", {}, `Scene ${picked.seed}`));
    points.append(c);
    const anchorEnd = cx > W - 140;
    points.append(el("text", { x: anchorEnd ? cx - 10 : cx + 12, y: cy - 12, "text-anchor": anchorEnd ? "end" : "start", "font-size": 13, fill: ink, stroke: surface, "stroke-width": 4, "paint-order": "stroke", "font-family": "Newsreader, serif" }, `Scene ${picked.seed}`));
  }
  svg.append(points);
  host.replaceChildren(svg);
  host.dataset.state = "ready";
}
