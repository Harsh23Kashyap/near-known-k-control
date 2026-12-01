// Draws the 20 x 20 virtual array as square cells: fringe (real part) or per-cell error, measured cells ringed.
const NS = "http://www.w3.org/2000/svg";
const CELL = 10;
const GAP = 1;

export interface Ramp { neg: string; mid: string; pos: string; errLow: string; errHigh: string; empty: string; ring: string; halo: string }

export function currentRamp(): Ramp {
  const dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  return dark
    ? { neg: "#c9d5d7", mid: "#1d292b", pos: "#4fb3c0", errLow: "#1d292b", errHigh: "#e3ecec", empty: "#162022", ring: "#e3ecec", halo: "#0f1516" }
    : { neg: "#2b3d41", mid: "#eef2f2", pos: "#0a5e6b", errLow: "#e3eaea", errHigh: "#132325", empty: "#ffffff", ring: "#132325", halo: "#ffffff" };
}

function hex(c: string): number[] {
  return [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
}

function mix(a: string, b: string, t: number): string {
  const x = hex(a), y = hex(b);
  const k = Math.max(0, Math.min(1, t));
  return `rgb(${x.map((v, i) => Math.round(v + (y[i] - v) * k)).join(" ")})`;
}

export type View =
  | { kind: "fill"; values: number[] }                       // scaled by map_scale.fill
  | { kind: "samples"; values: number[] }                    // only the measured cells, row-major over observed x observed
  | { kind: "error"; values: number[]; max: number };        // scaled by map_scale.error, shared max

export class Aperture {
  readonly svg: SVGSVGElement;
  private cells: SVGRectElement[] = [];
  constructor(host: HTMLElement, private size: number, private observed: number[], label: string) {
    const span = size * CELL;
    this.svg = document.createElementNS(NS, "svg");
    this.svg.setAttribute("viewBox", `-2 -2 ${span + 3} ${span + 3}`);
    this.svg.setAttribute("role", "img");
    this.svg.setAttribute("aria-label", label);
    const cellsGroup = document.createElementNS(NS, "g");
    for (let r = 0; r < size; r++) {
      for (let c = 0; c < size; c++) {
        const rect = document.createElementNS(NS, "rect");
        rect.setAttribute("x", String(c * CELL));
        rect.setAttribute("y", String(r * CELL));
        rect.setAttribute("width", String(CELL - GAP));
        rect.setAttribute("height", String(CELL - GAP));
        rect.setAttribute("class", "cell");
        cellsGroup.appendChild(rect);
        this.cells.push(rect);
      }
    }
    this.svg.appendChild(cellsGroup);
    const rings = document.createElementNS(NS, "g");
    rings.setAttribute("fill", "none");
    rings.setAttribute("class", "rings");
    for (const r of observed) {
      for (const c of observed) {
        for (const [w, cls] of [[1.6, "halo"], [0.8, "ring"]] as const) {
          const ring = document.createElementNS(NS, "rect");
          ring.setAttribute("x", String(c * CELL + 0.4));
          ring.setAttribute("y", String(r * CELL + 0.4));
          ring.setAttribute("width", String(CELL - GAP - 0.8));
          ring.setAttribute("height", String(CELL - GAP - 0.8));
          ring.setAttribute("stroke-width", String(w));
          ring.setAttribute("data-ring", cls);
          rings.appendChild(ring);
        }
      }
    }
    this.svg.appendChild(rings);
    host.replaceChildren(this.svg);
  }

  setLabel(label: string): void { this.svg.setAttribute("aria-label", label); }

  draw(view: View, fillScale: number, ramp: Ramp): void {
    const n = this.size;
    const measured = new Map<number, number>();
    if (view.kind === "samples") {
      let k = 0;
      for (const r of this.observed) for (const c of this.observed) measured.set(r * n + c, view.values[k++]);
    }
    this.cells.forEach((rect, i) => {
      let color: string;
      if (view.kind === "error") {
        color = mix(ramp.errLow, ramp.errHigh, view.max > 0 ? view.values[i] / view.max : 0);
      } else {
        const raw = view.kind === "samples" ? measured.get(i) : view.values[i];
        if (raw === undefined) color = ramp.empty;
        else {
          const v = raw / fillScale / 1.5;
          color = v >= 0 ? mix(ramp.mid, ramp.pos, v) : mix(ramp.mid, ramp.neg, -v);
        }
      }
      rect.style.fill = color;
    });
    this.svg.querySelectorAll<SVGRectElement>("[data-ring]").forEach((ring) => {
      ring.style.stroke = ring.dataset.ring === "halo" ? ramp.halo : ramp.ring;
    });
  }
}
