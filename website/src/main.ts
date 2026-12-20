import "./base.css";
import "./site.css";
import { loadData, type Scene, type StudyData } from "./data";
import { Aperture, currentRamp, type View } from "./aperture";
import { drawPlane } from "./plane";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";

const PREFS_KEY = "near-bench";
const STEPS = 4;
const STEP_TEXT = [
  "Step 1: the noiseless response over all 400 entries, the target every method tries to recover.",
  "Step 2: the 64 noisy samples, all that either method is given; the other entries are blank.",
  "Step 3: each method's fill-in of the whole grid from those samples.",
  "Step 4: each method's error per cell on one shared scale. The root mean square of a map is its NRMSE.",
];

const $ = <T extends HTMLElement>(sel: string) => document.querySelector<T>(sel)!;
const status = $("#status");
const errorBox = $("#error");
const errorReason = $("#error-reason");
const app = $("#app");

interface BenchState { seed: number; a: string; b: string; step: number }

const fmt4 = (v: number) => v.toFixed(4);
const fmt3 = (v: number) => v.toFixed(3);

function methodName(data: StudyData, key: string): string {
  return data.methods.find((m) => m.key === key)?.name ?? key;
}

function sharedMax(scene: Scene, keys: string[]): number {
  return Math.max(...keys.flatMap((k) => scene.maps.error[k]));
}

function renderExample(data: StudyData): void {
  const host = $("#example");
  const scene = data.scenes.find((s) => s.seed === data.example_seed) ?? data.scenes[0];
  $("#example-seed").textContent = String(scene.seed);
  const ramp = currentRamp();
  const slot = (name: string) => host.querySelector<HTMLElement>(`[data-slot="${name}"]`)!;
  const n = data.grid.size, obs = data.grid.observed;
  const truth = new Aperture(slot("truth"), n, obs, `Scene ${scene.seed}: real part of the true response, 64 measured cells ringed`);
  truth.draw({ kind: "fill", values: scene.maps.truth }, data.map_scale.fill, ramp);
  const samples = new Aperture(slot("samples"), n, obs, `Scene ${scene.seed}: the 64 noisy samples, other cells blank`);
  samples.draw({ kind: "samples", values: scene.maps.samples }, data.map_scale.fill, ramp);
  const max = sharedMax(scene, ["near_k2", "knls_k2"]);
  for (const [name, key] of [["a", "near_k2"], ["b", "knls_k2"]] as const) {
    const ap = new Aperture(slot(name), n, obs, `Scene ${scene.seed}: ${methodName(data, key)} error per cell`);
    ap.draw({ kind: "error", values: scene.maps.error[key], max }, data.map_scale.fill, ramp);
    host.querySelector<HTMLElement>(`[data-readout="${name}"]`)!.textContent = `NRMSE ${fmt4(scene.nrmse[key])}`;
  }
  host.dataset.state = "ready";
}

function setupBench(data: StudyData): void {
  const sceneSel = $<HTMLSelectElement>("#scene");
  const selA = $<HTMLSelectElement>("#method-a");
  const selB = $<HTMLSelectElement>("#method-b");
  const seeds = data.scenes.map((s) => s.seed);
  sceneSel.replaceChildren(...data.scenes.map((s) => new Option(`Scene ${s.seed}`, String(s.seed))));
  for (const sel of [selA, selB]) sel.replaceChildren(...data.map_methods.map((k) => new Option(methodName(data, k), k)));

  const defaults: BenchState = { seed: data.example_seed, a: "near_k2", b: "knls_k2", step: 4 };
  const saved = readPrefs<BenchState>(PREFS_KEY, defaults);
  const state: BenchState = {
    seed: seeds.includes(Number(saved.seed)) ? Number(saved.seed) : defaults.seed,
    a: data.map_methods.includes(saved.a) ? saved.a : defaults.a,
    b: data.map_methods.includes(saved.b) ? saved.b : defaults.b,
    step: Number.isInteger(saved.step) && saved.step >= 1 && saved.step <= STEPS ? saved.step : defaults.step,
  };
  if (state.a === state.b) { state.a = defaults.a; state.b = defaults.b; }

  const n = data.grid.size, obs = data.grid.observed;
  const truthAp = new Aperture($('[data-bench="truth"]'), n, obs, "True response");
  const apA = new Aperture($('[data-bench="a"]'), n, obs, "Method A");
  const apB = new Aperture($('[data-bench="b"]'), n, obs, "Method B");
  const stepButtons = [...document.querySelectorAll<HTMLButtonElement>("#steps .step")];
  const playBtn = $<HTMLButtonElement>("#play"), pauseBtn = $<HTMLButtonElement>("#pause"), resetBtn = $<HTMLButtonElement>("#reset");
  const playstate = $("#playstate");
  let playing: "playing" | "paused" | "done" | "idle" = "idle";

  const stateText = () => {
    const where = `step ${state.step} of ${STEPS}`;
    if (playing === "playing") return `Playing, ${where}`;
    if (playing === "paused") return `Paused, ${where}`;
    if (playing === "done") return `Stopped at ${where}`;
    return `Step ${state.step} of ${STEPS}`;
  };

  function viewFor(scene: Scene, key: string, max: number): View {
    if (state.step === 1) return { kind: "fill", values: scene.maps.truth };
    if (state.step === 2) return { kind: "samples", values: scene.maps.samples };
    if (state.step === 3) return { kind: "fill", values: scene.maps.fill[key] };
    return { kind: "error", values: scene.maps.error[key], max };
  }

  function render(): void {
    const scene = data.scenes.find((s) => s.seed === state.seed)!;
    sceneSel.value = String(state.seed);
    selA.value = state.a;
    selB.value = state.b;
    const ramp = currentRamp();
    const max = sharedMax(scene, [state.a, state.b]);
    const nameA = methodName(data, state.a), nameB = methodName(data, state.b);
    truthAp.setLabel(`Scene ${scene.seed}: real part of the true response, 64 measured cells ringed`);
    truthAp.draw({ kind: "fill", values: scene.maps.truth }, data.map_scale.fill, ramp);
    const what = ["true response", "the 64 samples", "fill-in", "error per cell"][state.step - 1];
    for (const [ap, key, name, labelSel, readoutSel] of [[apA, state.a, nameA, "#label-a", "#readout-a"], [apB, state.b, nameB, "#label-b", "#readout-b"]] as const) {
      ap.setLabel(`Scene ${scene.seed}: ${name}, ${what}`);
      ap.draw(viewFor(scene, key, max), data.map_scale.fill, ramp);
      $(labelSel).textContent = `${name}, ${what}`;
      $(readoutSel).textContent = state.step === 4 ? `NRMSE ${fmt4(scene.nrmse[key])}` : "";
    }
    stepButtons.forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.step) === state.step)));
    $("#step-label").textContent = STEP_TEXT[state.step - 1];
    playstate.textContent = stateText();

    const ratio = scene.nrmse[state.a] / scene.nrmse[state.b];
    $("#pair-label").textContent = `${nameA} / ${nameB}, scene ${scene.seed}`;
    $("#ratio-readout").textContent = fmt3(ratio);
    $("#ratio-note").textContent = state.a === "near_k2" && state.b === "knls_k2"
      ? "Ratio of this scene's NRMSE values. The protocol's endpoint is the ratio of the 30-scene means (C1)."
      : "Ratio of this scene's NRMSE values; descriptive. The protocol's endpoint compares NEAR with the control (C1).";

    const tbody = $("#scene-table tbody");
    tbody.replaceChildren(...data.methods.map((m) => {
      const tr = document.createElement("tr");
      if (m.key === state.a || m.key === state.b) tr.className = "in-pair";
      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = m.name;
      const v = document.createElement("td");
      v.textContent = fmt4(scene.nrmse[m.key]);
      const src = document.createElement("td");
      src.textContent = `${scene.source.split("/").pop()}#/nrmse/${m.key}`;
      tr.append(th, v, src);
      return tr;
    }));
    $("#scene-table-caption").textContent = `Scene ${scene.seed}, NRMSE of every method, from ${scene.source}`;
    const [t1, t2] = scene.angles_deg;
    $("#angles").textContent = `Targets in this scene (azimuth, elevation in degrees): (${t1[0].toFixed(1)}, ${t1[1].toFixed(1)}) and (${t2[0].toFixed(1)}, ${t2[1].toFixed(1)}). EMaC solver status: ${scene.emac_status}.`;
    drawPlane($("#plane"), data.scenes, scene.seed, window.matchMedia("(prefers-color-scheme: dark)").matches, (seed) => {
      state.seed = seed;
      save();
      render();
      document.querySelector("#bench")?.scrollIntoView({ behavior: reducedMotion.matches ? "auto" : "smooth", block: "start" });
    });
  }

  const save = () => writePrefs(PREFS_KEY, state);

  const playback = new Playback(STEPS, 1600, (i) => { state.step = i + 1; save(); render(); }, (s) => {
    playing = s;
    pauseBtn.disabled = s !== "playing";
    playBtn.textContent = s === "paused" ? "Resume" : "Play";
    playstate.textContent = stateText();
  });

  sceneSel.addEventListener("change", () => { state.seed = Number(sceneSel.value); save(); render(); });
  selA.addEventListener("change", () => {
    if (selA.value === state.b) state.b = state.a;
    state.a = selA.value; save(); render();
  });
  selB.addEventListener("change", () => {
    if (selB.value === state.a) state.a = state.b;
    state.b = selB.value; save(); render();
  });
  stepButtons.forEach((b) => b.addEventListener("click", () => { playback.pause(); playback.jump(Number(b.dataset.step) - 1); }));
  playBtn.addEventListener("click", () => {
    if (state.step === STEPS && playing !== "paused") playback.jump(0);
    else playback.jump(state.step - 1);
    playback.play();
  });
  pauseBtn.addEventListener("click", () => playback.pause());
  resetBtn.addEventListener("click", () => { playback.reset(); playing = "idle"; playBtn.textContent = "Play"; playstate.textContent = stateText(); });

  const syncMotion = () => {
    if (reducedMotion.matches) playback.pause();
    playBtn.hidden = reducedMotion.matches;
    pauseBtn.hidden = reducedMotion.matches;
  };
  reducedMotion.addEventListener("change", syncMotion);
  syncMotion();
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { render(); renderExample(data); });

  $("#export").addEventListener("click", () => {
    const scene = data.scenes.find((s) => s.seed === state.seed)!;
    downloadJson(`near-scene-${scene.seed}-${state.a}-vs-${state.b}.json`, {
      kind: "scene-comparison",
      scene: scene.seed,
      source: scene.source,
      arrays: scene.arrays,
      methods: [state.a, state.b],
      method_names: [methodName(data, state.a), methodName(data, state.b)],
      nrmse: { [state.a]: scene.nrmse[state.a], [state.b]: scene.nrmse[state.b] },
      ratio: scene.nrmse[state.a] / scene.nrmse[state.b],
      angles_deg: scene.angles_deg,
      observed_rows_and_columns: data.grid.observed,
      validation: data.validation,
      checker: "python3 website/tools/check_export.py <file>",
    }, data, ["C1", "C6", "C7", "C8", "C22", "C26"]);
  });

  render();
}

let benchReady = false;

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  status.hidden = false;
  errorBox.hidden = true;
  try {
    const data = await loadData();
    renderExample(data);
    if (!benchReady) { setupBench(data); benchReady = true; }
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = `Saved results loaded: ${data.scenes.length} scenes`;
  } catch (err) {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    status.hidden = true;
    errorReason.textContent = err instanceof Error ? err.message : "unknown error";
    errorBox.hidden = false;
    for (const id of ["#example", "#plane"]) $(id).dataset.state = "error";
  }
}

$("#retry").addEventListener("click", () => void start());
void start();

function revealLinkedReading(): void {
  let id: string;
  try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
  const target = document.getElementById(id);
  if (!target) return;
  for (let node: HTMLElement | null = target; node; node = node.parentElement) {
    if (node instanceof HTMLDetailsElement) node.open = true;
  }
  const section = target.matches("section")
    ? target.querySelector<HTMLDetailsElement>(":scope > details.section-detail")
    : null;
  if (section) section.open = true;
  requestAnimationFrame(() => target.scrollIntoView());
}
window.addEventListener("hashchange", revealLinkedReading);
revealLinkedReading();
