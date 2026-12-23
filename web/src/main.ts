import van from "vanjs-core";
import type { SemanticSpectralBand } from "./data-model.ts";
import { solveGroundMotionsWasm } from "./solver/wasmSolver.ts";
import { fetchGroundmotionsHealthApi } from "./solver/apiClient.ts";
import { createGroundMotionViewer3D } from "./viewer/getViewer3D.ts";
import { renderSpectrumChart, renderDisplacementSpectrumChart } from "./ui/getSpectrumCharts.ts";

const { div, h2, h3, label, input, span, strong, canvas, button } = van.tags;

const pgaG = van.state(0.35);
const damping = van.state(0.05);
const periodsPerBand = van.state(10);

const maxSaText = van.state("0.00 g");
const tPeakText = van.state("0.00 s");
const ariasText = van.state("0.00 m/s");
const oscText = van.state("0");
const apiStatus = van.state("Modo WASM local");

const viewerWrap = div({ class: "viewer-wrap" });
const saCanvas = canvas({ class: "chart" });
const sdCanvas = canvas({ class: "chart" });
const viewer = createGroundMotionViewer3D(viewerWrap);

const defaultBands: SemanticSpectralBand[] = [
  { id: "SHORT_PERIOD", tStartS: 0.05, tEndS: 0.25 },
  { id: "PLATEAU", tStartS: 0.25, tEndS: 0.8 },
  { id: "VELOCITY_SENSITIVE", tStartS: 0.8, tEndS: 2.0 },
  { id: "LONG_PERIOD", tStartS: 2.0, tEndS: 4.0 },
];

async function recompute() {
  const res = await solveGroundMotionsWasm(
    pgaG.val,
    damping.val,
    defaultBands,
    periodsPerBand.val
  );
  maxSaText.val = `${res.maxSaG.toFixed(2)} g`;
  tPeakText.val = `${res.peakPeriodS.toFixed(2)} s`;
  ariasText.val = `${res.ariasIaMps.toFixed(2)} m/s`;
  oscText.val = `${res.nodes.length}`;
  viewer.update(res);
  renderSpectrumChart(saCanvas, res);
  renderDisplacementSpectrumChart(sdCanvas, res);
}

van.derive(() => {
  void recompute();
});

const app = div(
  { class: "layout" },
  div(
    { class: "panel" },
    h2("GroundMotions 3D"),
    span(
      { style: "font-size:0.75rem;color:#fbbf24" },
      "Señal de demostración: 2,5 Hz con envolvente de 6 s. No es un registro sísmico ni un espectro de proyecto."
    ),
    div(
      { class: "control-row" },
      label(() => `PGA = ${pgaG.val.toFixed(2)} g`),
      input({
        type: "range",
        min: "0.05",
        max: "0.80",
        step: "0.05",
        value: pgaG,
        oninput: (e: Event) => (pgaG.val = Number((e.target as HTMLInputElement).value)),
      })
    ),
    div(
      { class: "control-row" },
      label(() => `Amortiguamiento ξ = ${(damping.val * 100).toFixed(0)} %`),
      input({
        type: "range",
        min: "0.01",
        max: "0.20",
        step: "0.01",
        value: damping,
        oninput: (e: Event) => (damping.val = Number((e.target as HTMLInputElement).value)),
      })
    ),
    div(
      { class: "control-row" },
      label(() => `Puntos por banda (SpectralGridMapping) = ${periodsPerBand.val}`),
      input({
        type: "range",
        min: "4",
        max: "20",
        step: "2",
        value: periodsPerBand,
        oninput: (e: Event) => (periodsPerBand.val = Number((e.target as HTMLInputElement).value)),
      })
    ),
    div(
      { class: "kpi-grid" },
      div({ class: "kpi" }, span("Pico S_a,máx"), strong(maxSaText)),
      div({ class: "kpi" }, span("Periodo T_p"), strong(tPeakText)),
      div({ class: "kpi" }, span("Intensidad Arias I_a"), strong(ariasText)),
      div({ class: "kpi" }, span("Osciladores 3D"), strong(oscText))
    ),
    button(
      {
        onclick: async () => {
          const ok = await fetchGroundmotionsHealthApi("http://localhost:8000");
          apiStatus.val = ok ? "FastAPI sincronizado OK" : "FastAPI offline (usando WASM local)";
        },
      },
      "Sincronizar con FastAPI"
    ),
    span({ style: "font-size:0.75rem;color:#94a3b8" }, apiStatus)
  ),
  viewerWrap,
  div(
    { class: "panel" },
    h3("Espectro de Pseudo-Aceleración S_a(T)"),
    saCanvas,
    h3("Espectro de Desplazamiento S_d(T)"),
    sdCanvas
  )
);

document.getElementById("app")?.appendChild(app);
