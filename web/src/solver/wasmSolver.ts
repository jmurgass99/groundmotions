import type { GroundMotionResult, SemanticSpectralBand } from "../data-model.ts";
import { getSpectralGridMesh } from "../mesh/getMesh.ts";
import { G_MPS2, demoSignal, peakDisplacementM } from "./sdofSpectrum.ts";

// Binario WebAssembly compilado desde sdofSpectrum.cpp
const WASM_B64 =
  "AGFzbQEAAAABDQJgAnx8AXxgAnx8AXwDAwIAAQUDAQABByYCEXNkb2ZBbXBsaWZpY2F0aW9uAAAOYXJpYXNJbmNyZW1lbnQAAQpjAkwARAAAAAAAAPA/RAAAAAAAAPA/IAAgAKKhRAAAAAAAAPA/IAAgAKKhokQAAAAAAAAAQCABoiAAokQAAAAAAAAAQCABoiAAoqKgn6MLFABEc5qqIKuAxD8gAKIgAKIgAaIL";

function decodeBase64(b64: string) {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

export interface SdofWasmExports {
  sdofAmplification: (r: number, zeta: number) => number;
  ariasIncrement: (accMps2: number, dtS: number) => number;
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

  const dtS = 0.01;
  const accG = demoSignal(pgaG, dtS);

  // El kernel aplica π/(2g)·a²·dt: a va en m/s². Antes se le pasaba en g e I_a salía g² ≈ 96 veces menor.
  let ariasIaMps = 0;
  for (const a of accG) ariasIaMps += wasm.ariasIncrement(a * G_MPS2, dtS);

  let maxSaG = 0;
  let peakPeriodS = nodes[0]?.periodS ?? 0;
  for (const n of nodes) {
    n.sdM = peakDisplacementM(accG, dtS, n.periodS, dampingRatio);
    n.svMps = n.omegaRadS * n.sdM;
    n.saG = (n.omegaRadS * n.svMps) / G_MPS2;
    n.amplification = pgaG > 0 ? n.saG / pgaG : 0;

    if (n.saG > maxSaG) {
      maxSaG = n.saG;
      peakPeriodS = n.periodS;
    }
  }

  return { nodes, mapping, pgaG, ariasIaMps, maxSaG, peakPeriodS };
}
