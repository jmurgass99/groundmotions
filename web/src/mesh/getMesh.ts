import type { SemanticSpectralBand, SpectralGridMapping, SpectralOscillatorNode } from "../data-model.ts";

export function getSpectralGridMesh(
  bands: SemanticSpectralBand[],
  periodsPerBand: number
): { nodes: SpectralOscillatorNode[]; mapping: SpectralGridMapping } {
  const div = Math.max(2, Math.floor(periodsPerBand));
  const bandToPeriods = new Map<string, number[]>();
  const periodToBand = new Map<number, string>();
  const recordToSubsteps = new Map<string, number[]>();
  const nodes: SpectralOscillatorNode[] = [];

  for (const b of bands) {
    const indices: number[] = [];
    const step = (b.tEndS - b.tStartS) / (div - 1);
    for (let i = 0; i < div; i++) {
      const idx = nodes.length;
      const t = b.tStartS + i * step;
      const omega = (2 * Math.PI) / t;
      nodes.push({
        index: idx,
        bandId: b.id,
        periodS: t,
        omegaRadS: omega,
        saG: 0,
        svMps: 0,
        sdM: 0,
        amplification: 1,
      });
      indices.push(idx);
      periodToBand.set(idx, b.id);
    }
    bandToPeriods.set(b.id, indices);
  }

  recordToSubsteps.set("SYNTHETIC_SIGNAL", nodes.map((n) => n.index));

  return {
    nodes,
    mapping: { bandToPeriods, periodToBand, recordToSubsteps },
  };
}
