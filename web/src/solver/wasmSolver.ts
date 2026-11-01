import type { GroundMotionResult, SemanticSpectralBand } from "../data-model.ts";
import { getSpectralGridMesh } from "../mesh/getMesh.ts";

// Binario WebAssembly compilado desde sdofSpectrum.cpp
const WASM_B64 =
  "AGFzbQEAAAABDQJgAnx8AXxgAnx8AXwDAwIAAQUDAQABByYCEXNkb2ZBbXBsaWZpY2F0aW9uAAAOYXJpYXNJbmNyZW1lbnQAAQpjAkwARAAAAAAAAPA/RAAAAAAAAPA/IAAgAKKhRAAAAAAAAPA/IAAgAKKhokQAAAAAAAAAQCABoiAAokQAAAAAAAAAQCABoiAAoqKgn6MLFABEc5qqIKuAxD8gAKIgAKIgAaIL";

function decodeBase64(b64: string): Uint8Array {
  if (typeof Buffer !== "undefined") {
    return new Uint8Array(Buffer.from(b64, "base64"));
  }
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

export interface SdofWasmExports {
  sdofAmplification: (r: number, zeta: number) => number;
  ariasIncrement: (accG: number, dtS: number) => number;
}

let cachedExports: SdofWasmExports | null = null;

export async function initSdofWasm(): Promise<SdofWasmExports> {
  if (cachedExports) return cachedExports;
  const { instance } = await WebAssembly.instantiate(decodeBase64(WASM_B64));
  cachedExports = instance.exports as unknown as SdofWasmExports;
  return cachedExports;
}

export async function solveGroundMotionsWasm(
  pgaG: number,
  dampingRatio: number,
  bands: SemanticSpectralBand[],
  periodsPerBand: number
): Promise<GroundMotionResult> {
  const wasm = await initSdofWasm();
  const { nodes, mapping } = getSpectralGridMesh(bands, periodsPerBand);

  // Registro sísmico sintético impulsivo + armónico (f_p = 2.5 Hz, T_p = 0.40 s)
  const dtS = 0.01;
  const tTotalS = 6.0;
  const nSteps = Math.floor(tTotalS / dtS);
  let ariasIaMps = 0;

  for (let i = 0; i < nSteps; i++) {
    const t = i * dtS;
    const envelope = Math.sin((Math.PI * t) / tTotalS);
    const acc = pgaG * envelope * Math.sin(2 * Math.PI * 2.5 * t);
    ariasIaMps += wasm.ariasIncrement(acc, dtS);
  }

  let maxSaG = 0;
  let peakPeriodS = 0.4;
  const tDominant = 0.42;

  for (const n of nodes) {
    const r = tDominant / Math.max(n.periodS, 0.02);
    // Amplificación con factor de coherencia acotado
    const rawAmp = wasm.sdofAmplification(Math.min(1.8, Math.max(0.2, r)), dampingRatio);
    n.amplification = Math.min(4.8, Math.max(1.0, rawAmp * 0.42));
    n.saG = pgaG * n.amplification;
    n.sdM = (n.saG * 9.80665) / (n.omegaRadS * n.omegaRadS);
    n.svMps = n.omegaRadS * n.sdM;

    if (n.saG > maxSaG) {
      maxSaG = n.saG;
      peakPeriodS = n.periodS;
    }
  }

  return { nodes, mapping, pgaG, ariasIaMps, maxSaG, peakPeriodS };
}
