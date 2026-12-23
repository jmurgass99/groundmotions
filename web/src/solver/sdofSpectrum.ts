export const G_MPS2 = 9.80665;

/** Señal de demostración: 2,5 Hz con envolvente senoidal de 6 s. NO es un registro sísmico. */
export function demoSignal(pgaG: number, dtS = 0.01, tTotalS = 6): Float64Array {
  const n = Math.round(tTotalS / dtS) + 1;
  return Float64Array.from({ length: n }, (_, i) => {
    const t = i * dtS;
    return pgaG * Math.sin((Math.PI * t) / tTotalS) * Math.sin(2 * Math.PI * 2.5 * t);
  });
}

/**
 * Máximo |u| [m] de un oscilador de 1 GDL con excitación `accG` [g].
 * Newmark β = 1/4, γ = 1/2, con subpasos h ≤ T/50 y a_g lineal entre muestras,
 * la misma regla de subpasos que `groundmotions.spectra.ResponseSpectrum`.
 */
export function peakDisplacementM(accG: Float64Array, dtS: number, periodS: number, xi: number): number {
  const w = (2 * Math.PI) / periodS;
  const c = 2 * xi * w;
  const nSub = Math.max(1, Math.ceil((50 * dtS) / periodS - 1e-9));
  const h = dtS / nSub;
  const kEff = w * w + (2 * c) / h + 4 / (h * h);
  let u = 0;
  let v = 0;
  let a = -accG[0] * G_MPS2;
  let uMax = 0;
  for (let i = 1; i < accG.length; i++) {
    for (let s = 1; s <= nSub; s++) {
      const ag = (accG[i - 1] + ((accG[i] - accG[i - 1]) * s) / nSub) * G_MPS2;
      const p = -ag + (4 / (h * h)) * u + (4 / h) * v + a + c * ((2 / h) * u + v);
      const uNew = p / kEff;
      const vNew = (2 / h) * (uNew - u) - v;
      a = (4 / (h * h)) * (uNew - u) - (4 / h) * v - a;
      u = uNew;
      v = vNew;
      uMax = Math.max(uMax, Math.abs(u));
    }
  }
  return uMax;
}
