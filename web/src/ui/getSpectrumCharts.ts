import type { GroundMotionResult } from "../data-model.ts";

export function renderSpectrumChart(canvas: HTMLCanvasElement, res: GroundMotionResult): void {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const w = (canvas.width = canvas.clientWidth || 360);
  const h = (canvas.height = canvas.clientHeight || 205);
  ctx.clearRect(0, 0, w, h);

  ctx.strokeStyle = "rgba(148,163,184,0.25)";
  ctx.strokeRect(36, 16, w - 52, h - 38);

  const maxT = Math.max(...res.nodes.map((n) => n.periodS), 1);
  const maxSa = Math.max(res.maxSaG, 0.1);

  ctx.strokeStyle = "#ec4899";
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  res.nodes.forEach((n, idx) => {
    const x = 36 + (n.periodS / maxT) * (w - 56);
    const y = h - 22 - (n.saG / maxSa) * (h - 42);
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();

  // Línea base de PGA
  const yPga = h - 22 - (res.pgaG / maxSa) * (h - 42);
  ctx.strokeStyle = "rgba(148,163,184,0.5)";
  ctx.setLineDash([4, 4]);
  ctx.beginPath();
  ctx.moveTo(36, yPga);
  ctx.lineTo(w - 20, yPga);
  ctx.stroke();
  ctx.setLineDash([]);

  ctx.fillStyle = "#e2e8f0";
  ctx.font = "11px Inter, sans-serif";
  ctx.fillText(
    `Espectro S_a(T) [g] — Pico: ${res.maxSaG.toFixed(2)} g @ ${res.peakPeriodS.toFixed(2)} s`,
    42,
    30
  );
}

export function renderDisplacementSpectrumChart(canvas: HTMLCanvasElement, res: GroundMotionResult): void {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const w = (canvas.width = canvas.clientWidth || 360);
  const h = (canvas.height = canvas.clientHeight || 205);
  ctx.clearRect(0, 0, w, h);

  ctx.strokeStyle = "rgba(148,163,184,0.25)";
  ctx.strokeRect(36, 16, w - 52, h - 38);

  const maxT = Math.max(...res.nodes.map((n) => n.periodS), 1);
  const maxSd = Math.max(...res.nodes.map((n) => n.sdM * 100), 0.1);

  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  res.nodes.forEach((n, idx) => {
    const x = 36 + (n.periodS / maxT) * (w - 56);
    const y = h - 22 - ((n.sdM * 100) / maxSd) * (h - 42);
    if (idx === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
  ctx.stroke();

  ctx.fillStyle = "#e2e8f0";
  ctx.font = "11px Inter, sans-serif";
  ctx.fillText(`Desplazamiento espectral S_d(T) [cm] — máx: ${maxSd.toFixed(1)} cm`, 42, 30);
}
