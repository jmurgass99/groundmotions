"""
End-to-end pipeline demo using synthetic accelerograms.

    1. Generate 8 synthetic records with different "PGA" and seeds.
    2. Build a simple EC8 type-1, soil C target spectrum.
    3. Filter -> scale -> select -> validate (EC8) -> export.

Run:
    python examples/end_to_end_synthetic.py
"""
from pathlib import Path
import numpy as np

from seismicrecordsjm import (
    SeismicRecord, RecordMetadata, RecordFilter,
    SpectralScaler, RecordSelector, EC8Validator,
    significant_duration_D595, export, visualization,
)


# ---------------------------------------------------------------------
# 1. Synthetic candidate pool
# ---------------------------------------------------------------------
def make_candidates(n: int = 8) -> list[SeismicRecord]:
    rng = np.random.default_rng(0)
    records = []
    for i in range(n):
        pga = float(rng.uniform(0.08, 0.45))
        mw  = float(rng.uniform(5.8, 7.3))
        rjb = float(rng.uniform(8.0, 60.0))
        vs  = float(rng.choice([200, 270, 360, 500]))
        rec = SeismicRecord.synthetic(
            duration=25.0, dt=0.01, PGA_g=pga, seed=10 + i,
            metadata=RecordMetadata(
                name=f"SYN{i:02d}", event=f"Synth-{i}", station=f"S{i}",
                Mw=mw, Rjb=rjb, vs30=vs,
                faulting="strike-slip", PGA_g=pga, database="synthetic",
            ),
        )
        rec.metadata.duration_D595 = significant_duration_D595(rec)
        records.append(rec)
    return records


# ---------------------------------------------------------------------
# 2. EC8 elastic spectrum (Type-1, soil C, ag=0.25g, ξ=5 %)
# ---------------------------------------------------------------------
def ec8_spectrum(ag: float = 0.25, S: float = 1.15,
                 TB: float = 0.20, TC: float = 0.60, TD: float = 2.0,
                 eta: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    T = np.linspace(0.01, 4.0, 400)
    Se = np.zeros_like(T)
    for i, t in enumerate(T):
        if t < TB:
            Se[i] = ag * S * (1 + (t / TB) * (eta * 2.5 - 1))
        elif t < TC:
            Se[i] = ag * S * eta * 2.5
        elif t < TD:
            Se[i] = ag * S * eta * 2.5 * (TC / t)
        else:
            Se[i] = ag * S * eta * 2.5 * (TC * TD / t**2)
    return T, Se


def main() -> None:
    out = Path(__file__).parent / "out"
    out.mkdir(exist_ok=True)

    candidates = make_candidates(8)
    T_target, Se = ec8_spectrum()

    # --- filter ----------------------------------------------------------
    flt = RecordFilter(Mw_min=6.0, Mw_max=7.5,
                       Rjb_min=10.0, Rjb_max=50.0,
                       vs30_min=180.0, vs30_max=400.0)
    filtered = [r for r in candidates if flt.matches(r.metadata)]
    print(f"Filter:  {len(candidates)} -> {len(filtered)} records")

    # --- select 7 best ---------------------------------------------------
    T1 = 0.6
    sel = RecordSelector(T_target, Se,
                         T_low=0.2 * T1, T_high=2.0 * T1,
                         n_select=min(7, len(filtered)))
    result = sel.select(filtered, filt=None, auto_scale=True)
    records = result["records"]
    SFs     = result["SFs"]
    print(f"Selected {len(records)} records, SFs: "
          f"{[round(s, 2) for s in SFs]}")

    # --- validate EC8 ----------------------------------------------------
    val = EC8Validator(T1=T1, target_T=T_target, target_Se=Se)
    report = val.validate(records, SFs)
    print("EC8 OK?", report["all_criteria_ok"],
          "min mean ratio =", report["cr2_min_ratio"])

    # --- export ----------------------------------------------------------
    export.export_batch(records, SFs, out / "records",
                        formats=("csv", "at2", "json"))
    export.selection_report(records, SFs, out / "selection.md",
                            validation=report)
    print(f"Exported to {out / 'records'}")

    # --- plots (skip silently if matplotlib not installed) ---------------
    try:
        fig = visualization.plot_spectra(
            records, SFs, target_T=T_target, target_Sa=Se,
            T_low=0.2 * T1, T_high=2.0 * T1,
        )
        fig.savefig(out / "spectra.png", dpi=120)
        fig2 = visualization.plot_time_histories_stacked(records, SFs)
        fig2.savefig(out / "time_histories.png", dpi=120)
        print(f"Wrote plots to {out}")
    except ImportError:
        print("matplotlib not installed — skipping plots")


if __name__ == "__main__":
    main()
