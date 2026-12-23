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

// Valores de referencia: solución exacta de estado (exponencial de matriz, excitación lineal a
// trozos, paso T/200) calculada en Python con scipy, no con este código. PGA = 0,35 g. Sa en g.
// Antes el visor devolvía 0,35 g en todo T > 0,76 s: el espectro no se calculaba.
const REF: Record<string, [number, number][]> = {
  "0.05": [[0.05, 0.3543], [0.2, 0.46454], [0.4, 2.97158], [0.8, 0.11908], [2, 0.0152], [4, 0.00357]],
  "0.2": [[0.05, 0.3539], [0.2, 0.44974], [0.4, 0.86141], [0.8, 0.11314], [2, 0.01465], [4, 0.00355]],
};
for (const [xi, pares] of Object.entries(REF)) {
  for (const [T, sa] of pares) {
    const r = await solveGroundMotionsWasm(0.35, Number(xi), [{ id: "T", tStartS: T, tEndS: T }], 2);
    const err = Math.abs(r.nodes[0].saG / sa - 1);
    assert.ok(err < 0.01, `T=${T} xi=${xi}: ${r.nodes[0].saG} frente a ${sa}`);
  }
}

// Arias en forma cerrada: ∫(A·sin(πt/6)·sin(5πt))² dt en [0, 6] = 1,5·A², A en m/s².
const A = 0.35 * 9.80665;
const iaCerrada = (Math.PI / (2 * 9.80665)) * 1.5 * A * A;
assert.ok(Math.abs(res10.ariasIaMps / iaCerrada - 1) < 1e-3, `Ia = ${res10.ariasIaMps}, cerrada ${iaCerrada}`);
console.log("Sa e Ia coinciden con las referencias independientes");
