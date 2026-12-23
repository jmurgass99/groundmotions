"""Nucleo generador de scripts IDA - IDAGenJm (Modulo 3, Track A).

Genera (SOLO TEXTO) un script OpenSeesPy que corre un Incremental Dynamic Analysis:
para cada registro x cada factor de escala emite un bloque de analisis transitorio
completo (modelo, timeSeries, pattern, recorder, integrator, analyze).

Los bucles se DESENROLLAN (un bloque literal por combinacion) para que el numero de
'ops.analyze(' en el texto sea exactamente n_records*n_scales y los conteos sean
deterministas. NO ejecuta OpenSees: solo devuelve el codigo como string.
"""
from __future__ import annotations

from .idagen_schemas import IDAGenIn, IDAGenOut


def _sdof_builder(sdof) -> str:
    """Genera el codigo del model-builder de un oscilador SDOF."""
    import math

    wn = math.sqrt(sdof.k / sdof.mass)
    # amortiguamiento de Rayleigh proporcional a la masa: a0 = 2*zeta*wn
    a0 = 2.0 * sdof.zeta * wn
    return (
        "    # --- model builder: SDOF ---\n"
        "    ops.model('basic', '-ndm', 1, '-ndf', 1)\n"
        "    ops.node(1, 0.0)\n"
        "    ops.node(2, 0.0)\n"
        "    ops.fix(1, 1)\n"
        f"    ops.mass(2, {sdof.mass!r})\n"
        f"    ops.uniaxialMaterial('Elastic', 1, {sdof.k!r})\n"
        "    ops.element('zeroLength', 1, 1, 2, '-mat', 1, '-dir', 1)\n"
        f"    ops.rayleigh({a0!r}, 0.0, 0.0, 0.0)\n"
    )


def generate_ida_script(model: IDAGenIn) -> IDAGenOut:
    """Genera el script IDA (texto). No ejecuta nada.

    Raises:
        ValueError: si la configuracion es invalida.
    """
    n_records = len(model.records)
    n_scales = len(model.scale_factors)
    n_analyses = n_records * n_scales
    # Un valor por registro: con un dt comun, un registro de otro muestreo se
    # estiraba o comprimia en el tiempo sin que OpenSees avisara.
    gm_dts = model.gm_dt if isinstance(model.gm_dt, list) else [model.gm_dt] * n_records
    npts = model.npts if isinstance(model.npts, list) else [model.npts] * n_records

    if model.model_snippet is not None:
        # indentar el snippet del usuario para que viva dentro de la funcion builder
        snippet_lines = model.model_snippet.splitlines() or [""]
        indented = "\n".join("    " + ln if ln.strip() else ln for ln in snippet_lines)
        builder_body = "    # --- model builder: snippet de usuario ---\n" + indented + "\n"
    else:
        builder_body = _sdof_builder(model.sdof)

    L: list[str] = []
    L.append('"""Script IDA generado por IDAGenJm (NO ejecutado por el generador)."""')
    L.append("import openseespy.opensees as ops")
    L.append("")
    L.append("RECORDS = [")
    for r in model.records:
        L.append(f"    {r!r},")
    L.append("]")
    L.append(f"SCALE_FACTORS = {list(model.scale_factors)!r}")
    L.append(f"DT = {model.dt!r}")
    L.append(f"G = {model.g!r}")
    L.append("")
    L.append("results = {}")
    L.append("")
    L.append("def build_model():")
    L.append("    ops.wipe()")
    L.append(builder_body.rstrip("\n"))
    L.append("")
    L.append("")

    # --- bloques desenrollados: record x escala ---
    for ridx, rec in enumerate(model.records):
        for sidx, sf in enumerate(model.scale_factors):
            tag = ridx * n_scales + sidx + 1
            ts_tag = 100 + tag
            pat_tag = 200 + tag
            L.append(f"# ===== Analisis {tag}/{n_analyses}: record {rec!r}, escala {sf!r} =====")
            L.append("build_model()")
            L.append(
                f"ops.timeSeries('Path', {ts_tag}, '-dt', {gm_dts[ridx]!r}, "
                f"'-filePath', {rec!r}, '-factor', G * {sf!r})"
            )
            L.append(f"ops.pattern('UniformExcitation', {pat_tag}, 1, '-accel', {ts_tag})")
            L.append(
                f"ops.recorder('Node', '-file', 'ida_r{ridx}_s{sidx}.out', "
                "'-time', '-node', 2, '-dof', 1, 'disp')"
            )
            L.append("ops.constraints('Plain')")
            L.append("ops.numberer('RCM')")
            L.append("ops.system('BandGeneral')")
            L.append("ops.test('NormDispIncr', 1.0e-8, 10)")
            L.append("ops.algorithm('Newton')")
            L.append("ops.integrator('Newmark', 0.5, 0.25)")
            L.append("ops.analysis('Transient')")
            L.append(f"ok = ops.analyze({npts[ridx]}, DT)")
            L.append(f"results[({rec!r}, {sf!r})] = ok")
            L.append("ops.remove('recorders')")
            L.append("")

    L.append("# fin del IDA")
    script = "\n".join(L) + "\n"

    n_ops_calls = script.count("ops.")

    return IDAGenOut(
        script=script,
        n_records=n_records,
        n_scales=n_scales,
        n_analyses=n_analyses,
        n_ops_calls=n_ops_calls,
    )


__all__ = ["generate_ida_script"]
