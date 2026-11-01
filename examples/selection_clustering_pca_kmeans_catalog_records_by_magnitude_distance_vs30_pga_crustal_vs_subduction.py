"""Agrupamiento de registros de catálogo por PCA + k-medias (`cluster_records`): ¿separa los registros corticales de PEER de los de subducción de RENADIC?

`clustering.cluster_records` estandariza las variables (PGA, PGV, PGD, Mw, Rrup, vs30, duración), proyecta en
las dos primeras componentes principales y aplica k-medias (NumPy puro, semilla fija). Se usan las 11
entradas reales de los catálogos del paquete (5 de PEER NGA-West2, 5 de RENADIC y L'Aquila 2009) con las
variables que traen (PGA, Mw, Rrup, vs30; PGV, PGD y duración no están en los catálogos y van a 0, que tras
estandarizar no aportan). Los metadatos están transcritos en el código, sin contrastar con los flat-files.
Se mide la «pureza» de cada grupo respecto a la base de datos de origen y la varianza explicada.

Ejecutar:  python examples/selection_clustering_pca_kmeans_catalog_records_by_magnitude_distance_vs30_pga_crustal_vs_subduction.py
"""
from collections import Counter

import numpy as np

from groundmotions.catalogs import LAQUILA_2009, PEER_NGA_TOP, RENADIC_RECORDS
from groundmotions.clustering import RecordFeatures, cluster_records


def main() -> None:
    entradas = [*PEER_NGA_TOP, *RENADIC_RECORDS, LAQUILA_2009]
    feats = [RecordFeatures(name=e.name, pga=e.PGA_g, Mw=e.Mw, Rrup_km=e.Rrup_km, Vs30_ms=e.Vs30_m_s) for e in entradas]
    origen = {e.name: e.database.split(" ")[0] for e in entradas}
    for k in (2, 3):
        res = cluster_records(feats, k=k, seed=0)
        ev = res.explained_variance_ratio
        print(f"k = {k}: varianza explicada por PC1 y PC2 = {ev[0]:.3f} + {ev[1]:.3f} = {sum(ev):.3f}")
        for g in range(k):
            miembros = [f for f, lab in zip(feats, res.labels) if lab == g]
            if not miembros:
                continue
            cuenta = Counter(origen[f.name] for f in miembros)
            dom, n_dom = cuenta.most_common(1)[0]
            mw = np.mean([f.Mw for f in miembros])
            rr = np.mean([f.Rrup_km for f in miembros])
            print(f"  grupo {g}: {len(miembros)} registros, Mw medio {mw:.2f}, Rrup medio {rr:.0f} km, origen {dict(cuenta)} "
                  f"→ pureza {n_dom / len(miembros):.0%} ({dom})")
            print("    " + ", ".join(f.name for f in miembros))
        print()
    res2 = cluster_records(feats, k=2, seed=0)
    chile = {e.name for e in RENADIC_RECORDS}
    lab_chile = {lab for f, lab in zip(feats, res2.labels) if f.name in chile}
    juntos = len(lab_chile) == 1
    X = np.array([[f.pga, f.Mw, f.Rrup_km, f.Vs30_ms] for f in feats])
    Xs = (X - X.mean(axis=0)) / X.std(axis=0)
    val, vec = np.linalg.eigh(np.cov(Xs.T))
    pc1 = vec[:, int(np.argmax(val))]
    nombres = ["PGA", "Mw", "Rrup", "vs30"]
    orden = np.argsort(-np.abs(pc1))
    print(f"Cargas de la PC1 (calculadas aquí con NumPy): " + ", ".join(f"{nombres[i]} {pc1[i]:+.2f}" for i in orden))
    print(f"Con k = 2 los 5 registros de RENADIC (Mw 7,8–8,8, Rrup 42–110 km) caen {'en el mismo grupo' if juntos else 'repartidos'}; "
          f"la PC1 la dominan {nombres[orden[0]]} y {nombres[orden[1]]}, que en este catálogo pequeño separan subducción de corteza.")
    print("Para seleccionar registros esto es solo exploratorio: no sustituye a un filtro por Mw, distancia y suelo.")


if __name__ == "__main__":
    main()
