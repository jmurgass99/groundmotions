# External seismic dataset catalogs

This directory documents the curated catalogs in
`seismicrecordsjm/catalogs/`. The catalogs contain *metadata only*;
the actual waveforms must be downloaded from each official provider
under that provider's terms of use.

| Catalog       | Module                       | # records | Source URL                                                  |
|---------------|------------------------------|-----------|-------------------------------------------------------------|
| PEER NGA-W2   | `catalogs/peer_nga.py`       | 5 / top30 | https://ngawest2.berkeley.edu/                              |
| RENADIC (CL)  | `catalogs/renadic.py`        | 5         | https://www.renadic.cl/                                     |
| L'Aquila 2009 | `catalogs/laquila.py`        | 1         | https://esm-db.eu/                                          |
| UPC HW1       | `catalogs/upc_hw1.py`        | 3         | UPC EE course HW1 (internal)                                |

## Citations

* **PEER NGA-West2** — Ancheta T. et al. (2014), *NGA-West2 Database*,
  Earthquake Spectra 30(3), 989–1005.
* **RENADIC** — Boroschek R., Soto P., Leon R. (2010), *Registros del
  Terremoto del Maule, Mw=8.8, 27 de febrero 2010*, Informe RENADIC
  10/05, Universidad de Chile.
* **ESM (L'Aquila)** — Luzi L. et al. (2020), *Engineering
  Strong-Motion Database (ESM) flatfile*, INGV. doi:10.13127/esm.2
* **UPC HW1** — Universitat Politècnica de Catalunya, M.Sc.
  Earthquake Engineering HW1, "Linear-elastic response spectra".

## Status

These catalogs are seed snippets (≤5 entries each). Extend them with
the full inventory CSV exported from each provider when the user has
appropriate license rights.
