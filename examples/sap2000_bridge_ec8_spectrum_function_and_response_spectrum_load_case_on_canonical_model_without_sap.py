"""Puente de datos hacia SAP2000/ETABS sin COM (`sap_bridge`): función espectral EC8 y caso de espectro de respuesta sobre un modelo canónico de dos plantas.

`spectrum_to_response_spectrum_case` convierte una lista (T, Sa[g]) en una `SpectrumDefinition` y un
`LoadCase` de tipo «ResponseSpectrum» con factor de escala g = 9,80665 (Sa en g → m/s² en un modelo en
metros) y exige una `MassSource` explícita. `apply_spectrum_to_model` añade el caso a un `Model` que ya
tenga Mass Source y un caso modal. No se abre SAP2000: es solo el contrato de datos.

Se usa el espectro elástico EC8 Tipo 1, terreno C, a_g = 0,25 g, en 0–4 s. El modelo tiene plantas,
proyecto y una combinación: hasta la 1.2 `apply_spectrum_to_model` reconstruía el modelo con los campos
antiguos y los perdía sin avisar. Límites que se ven en la salida: el `Model` no guarda la función
espectral (periodos y Sa) ni la dirección, y el caso modal se busca por tipo, no por nombre.

Ejecutar:  python examples/sap2000_bridge_ec8_spectrum_function_and_response_spectrum_load_case_on_canonical_model_without_sap.py
"""
import json
import os
from pathlib import Path

import numpy as np

from groundmotions._common.model import (
    Element, LoadCase, LoadCombination, LoadPattern, MassSource, Material, Model, Node, Project, SectionRef, Story,
)
from groundmotions.sap_bridge import apply_spectrum_to_model, spectrum_to_response_spectrum_case
from groundmotions.spectra_ec8 import EC8SpectrumInput, spectrum_array

OUT = Path(os.environ.get("JM_EXAMPLES_OUT_DIR", Path(__file__).resolve().parent / "out"))
G = 9.80665


def modelo(con_modal: bool = True, con_masa: bool = True) -> Model:
    ms = MassSource(from_patterns=(("DEAD", 1.0), ("LIVE", 0.3))) if con_masa else None
    casos = [LoadCase("DEAD", "LinearStatic", (("DEAD", 1.0),)), LoadCase("LIVE", "LinearStatic", (("LIVE", 1.0),))]
    if con_modal and ms is not None:
        casos.append(LoadCase("MODAL", "Modal", (), mass_source=ms))
    return Model(
        nodes=(Node("N1", 0, 0, 0), Node("N2", 0, 0, 3.0), Node("N3", 0, 0, 6.0)),
        elements=(Element("C1", "N1", "N2", SectionRef("C40x40", "RECT"), "C30"),
                  Element("C2", "N2", "N3", SectionRef("C40x40", "RECT"), "C30")),
        materials=(Material("C30", E_MPa=33000.0, nu=0.2, fy_MPa=30.0, rho_kg_m3=2500.0),),
        sections=(SectionRef("C40x40", "RECT"),),
        patterns=(LoadPattern("DEAD", "Dead", 1.0), LoadPattern("LIVE", "Live", 0.0)),
        mass_source=ms,
        cases=tuple(casos),
        project=Project(name="Pórtico de ejemplo", code="EN 1998-1"),
        stories=(Story("P0", 0.0), Story("P1", 3.0, 3.0), Story("P2", 6.0, 3.0)),
        combinations=(LoadCombination("ELU", (("DEAD", 1.35), ("LIVE", 1.5))),),
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    T = np.round(np.linspace(0.0, 4.0, 41), 3)
    sa = spectrum_array(T, EC8SpectrumInput(ag_g=0.25, soil_class="C")) / G
    m0 = modelo()
    fn, caso = spectrum_to_response_spectrum_case("EC8_T1_C_025g", T, sa, case_name="RS_X", mass_source=m0.mass_source)
    print(f"SpectrumDefinition '{fn.name}': {len(fn.periods)} puntos, ξ = {fn.damping_ratio}, "
          f"Sa(0) = {fn.accelerations_g[0]:.4f} g, meseta {max(fn.accelerations_g):.4f} g, Sa(4 s) = {fn.accelerations_g[-1]:.4f} g")
    print(f"LoadCase '{caso.name}': tipo {caso.kind}, patterns {caso.patterns} (Sa[g]·9,80665 = m/s²), "
          f"Mass Source {caso.mass_source.from_patterns}")

    m1 = apply_spectrum_to_model(m0, "EC8_T1_C_025g", T, sa, case_name="RS_X", direction="U1")
    print(f"\napply_spectrum_to_model: casos {[c.name for c in m0.cases]} → {[c.name for c in m1.cases]}")
    conservado = {
        "project": m1.project == m0.project, "stories": m1.stories == m0.stories,
        "combinations": m1.combinations == m0.combinations, "elements": m1.elements == m0.elements,
    }
    print(f"  campos conservados: {conservado}")
    d = m1.to_dict()
    texto = json.dumps(d, ensure_ascii=False, indent=1)
    (OUT / "modelo_con_espectro.json").write_text(texto, encoding="utf-8")
    print(f"  Model.to_dict → {len(texto)} caracteres en {OUT.name}/modelo_con_espectro.json; "
          f"¿aparece la función espectral (sus Sa) en el modelo? {'accelerations_g' in texto}; "
          f"¿la dirección U1? {'U1' in texto}")
    m2 = apply_spectrum_to_model(m1, "OTRA", T, sa * 2, case_name="RS_X")
    print(f"  Repetir con case_name existente: {len(m2.cases)} casos (se conserva el existente, no se duplica)")

    print("\nRechazos:")
    for nombre, f in (
        ("modelo sin caso modal", lambda: apply_spectrum_to_model(modelo(con_modal=False), "F", T, sa)),
        ("modelo sin Mass Source", lambda: apply_spectrum_to_model(modelo(con_masa=False), "F", T, sa)),
        ("caso sin Mass Source", lambda: spectrum_to_response_spectrum_case("F", T, sa, mass_source=None)),
        ("periodos y Sa de distinta longitud", lambda: spectrum_to_response_spectrum_case("F", T, sa[:-1], mass_source=m0.mass_source)),
        ("amortiguamiento 1,5", lambda: spectrum_to_response_spectrum_case("F", T, sa, mass_source=m0.mass_source, damping_ratio=1.5)),
    ):
        try:
            f()
            print(f"  {nombre}: aceptado (no debería)")
        except ValueError as exc:
            print(f"  {nombre}: ValueError «{exc}»")


if __name__ == "__main__":
    main()
