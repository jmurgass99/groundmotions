import assert from "node:assert/strict";
import { solveGroundMotionsWasm } from "../solver/wasmSolver.ts";

const bands = [
  { id: "SHORT", tStartS: 0.1, tEndS: 0.4 },
  { id: "PLATEAU", tStartS: 0.4, tEndS: 1.0 },
];

const res3 = await solveGroundMotionsWasm(0.35, 0.05, bands, 3);
const res10 = await solveGroundMotionsWasm(0.35, 0.05, bands, 10);

assert.equal(res3.nodes.length, 6);
assert.equal(res10.nodes.length, 20);
assert.equal(res10.mapping.bandToPeriods.get("SHORT")?.length, 10);
assert.ok(res10.maxSaG > 0.35, "Spectral acceleration peak must exceed PGA");
assert.ok(res10.ariasIaMps > 0.01, "Arias intensity must be positive");
console.log(
  `GroundMotions WASM test OK: Sa_max=${res10.maxSaG.toFixed(2)} g, Ia=${res10.ariasIaMps.toFixed(2)} m/s`
);
