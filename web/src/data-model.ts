export interface SemanticSpectralBand {
  id: string;
  tStartS: number;
  tEndS: number;
}

export interface SpectralGridMapping {
  bandToPeriods: Map<string, number[]>;
  periodToBand: Map<number, string>;
  recordToSubsteps: Map<string, number[]>;
}

export interface SpectralOscillatorNode {
  index: number;
  bandId: string;
  periodS: number;
  omegaRadS: number;
  saG: number;
  svMps: number;
  sdM: number;
  amplification: number;
}

export interface GroundMotionResult {
  nodes: SpectralOscillatorNode[];
  mapping: SpectralGridMapping;
  pgaG: number;
  ariasIaMps: number;
  maxSaG: number;
  peakPeriodS: number;
}
