"""Generador de guiones OpenSeesPy para un IDA (`generate_ida_script`): oscilador de 1 GDL, 3 registros × 5 factores, solo texto, compilado y contado.

`generate_ida_script(IDAGenIn)` escribe un guion de Python para OpenSeesPy (no lo ejecuta): para cada
registro y cada factor de escala, un bloque con el modelo, `timeSeries Path` con factor g·SF,
`UniformExcitation`, recorder de desplazamiento, Newmark (γ = 1/2, β = 1/4) y `analyze`. Los bucles se
desenrollan, así que el número de `ops.analyze(` es exactamente n_registros × n_factores.

Oscilador: m = 100 t y T = 0,759 s (periodo de la ficha W00934) → k = m·(2π/T)² calculado a mano;
ξ = 5 % con amortiguamiento proporcional a la masa: a₀ = 2·ξ·ω. Registros: nombres de fichero (el
generador no los lee). `timeSeries Path -filePath` de OpenSees espera un fichero de valores sin cabecera
en g: un AT2 hay que convertirlo antes (quitar las tres líneas de cabecera). Se comprueba que el guion compila
(`compile`), que tiene 15 análisis y 15 ficheros de salida distintos y que a₀ coincide con el cálculo a
mano; y que la validación Pydantic rechaza registros duplicados, factores no positivos y la falta de modelo.

Ejecutar:  python examples/ida_opensees_script_generator_sdof_three_records_five_scale_factors_text_only_compiled_counted_and_rayleigh_check.py
"""
import importlib.util
import math
import os
import re
from pathlib import Path

from pydantic import ValidationError

from groundmotions import IDAGenIn, generate_ida_script
from groundmotions.idagen_schemas import SDOFModel

OUT = Path(os.environ.get("JM_EXAMPLES_OUT_DIR", Path(__file__).resolve().parent / "out"))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    m, T, xi = 100.0, 0.759, 0.05
    w = 2 * math.pi / T
    k = m * w ** 2
    a0 = 2 * xi * w
    print(f"SDOF: m = {m} t, T = {T} s → ω = {w:.4f} rad/s, k = m·ω² = {k:.1f} kN/m; a₀ = 2ξω = {a0:.5f} 1/s\n")
    registros = ["ElCentro_NS_g.txt", "LAquila_HW1_g.txt", "SYN_3Hz_g.txt"]
    factores = [0.5, 1.0, 1.5, 2.0, 3.0]
    out = generate_ida_script(IDAGenIn(sdof=SDOFModel(mass=m, k=k, zeta=xi), records=registros,
                                       scale_factors=factores, dt=0.01, npts=3000,
                                       gm_dt=[0.02, 0.005, 0.02]))   # L'Aquila va a 0,005 s
    p = OUT / "ida_sdof_opensees.py"
    p.write_text(out.script, encoding="utf-8")
    compile(out.script, str(p), "exec")
    n_analyze = out.script.count("ops.analyze(")
    salidas = set(re.findall(r"'-file', '([^']+)'", out.script))
    a0_txt = float(re.search(r"ops\.rayleigh\(([^,]+),", out.script).group(1))
    print(f"Guion escrito en {OUT.name}/{p.name}: {len(out.script.splitlines())} líneas, compila sin errores")
    print(f"  n_records = {out.n_records}, n_scales = {out.n_scales}, n_analyses = {out.n_analyses}; "
          f"'ops.analyze(' aparece {n_analyze} veces; {len(salidas)} ficheros de salida distintos; {out.n_ops_calls} llamadas ops.*")
    print(f"  a₀ en el guion = {a0_txt:.5f} (a mano {a0:.5f}); duración de cada análisis = NPTS·DT = {3000 * 0.01:.0f} s")
    print("  Primer bloque de análisis:")
    lineas = out.script.splitlines()
    i0 = next(i for i, ln in enumerate(lineas) if ln.startswith("# ===== Analisis 1/"))
    for ln in lineas[i0:i0 + 5]:
        print("    | " + ln)
    hay_ops = importlib.util.find_spec("openseespy") is not None
    print(f"  openseespy instalado: {hay_ops}. El generador no ejecuta nada en ningún caso.")

    print("\nValidación de la entrada (Pydantic):")
    malas = {
        "registros duplicados": dict(sdof=SDOFModel(mass=m, k=k), records=["a.txt", "a.txt"], scale_factors=[1.0], gm_dt=0.01),
        "factor no positivo": dict(sdof=SDOFModel(mass=m, k=k), records=["a.txt"], scale_factors=[1.0, 0.0], gm_dt=0.01),
        "sin modelo": dict(records=["a.txt"], scale_factors=[1.0], gm_dt=0.01),
        "sin Δt del registro": dict(sdof=SDOFModel(mass=m, k=k), records=["a.txt"], scale_factors=[1.0]),
    }
    for nombre, kw in malas.items():
        try:
            IDAGenIn(**kw)
            print(f"  {nombre}: aceptado (no debería)")
        except ValidationError as exc:
            print(f"  {nombre}: ValidationError — {exc.errors()[0]['msg']}")


if __name__ == "__main__":
    main()
