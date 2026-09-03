"""
record.py — SeismicRecord class: time-history data + metadata.
"""
from __future__ import annotations
import numpy as np
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class RecordMetadata:
    """Sismological metadata for a ground motion record."""
    name: str = "Unknown"
    event: str = "Unknown"
    station: str = "Unknown"
    # `None` = desconocido, NO cero. Un `Rrup = 0` significa SOBRE LA FALLA --el
    # caso mas severo-- y un `Mw = 0` o un `vs30 = 0` son fisicamente imposibles.
    # Estos cuatro alimentan la seleccion de registros y las relaciones de
    # atenuacion: confundir "no lo se" con un valor extremo cambia que registros
    # entran en un analisis.
    Mw: float | None = None          # moment magnitude
    Rjb: float | None = None         # Joyner-Boore distance [km]
    Rrup: float | None = None        # rupture distance [km]
    vs30: float | None = None        # shear wave velocity [m/s]
    faulting: str = "unknown" # 'strike-slip', 'reverse', 'normal', 'oblique'
    PGA_g: float = 0.0       # peak ground acceleration [g]
    PGV_cms: float = 0.0     # peak ground velocity [cm/s]
    duration_D595: float = 0.0  # significant duration D5-95 [s]
    database: str = "unknown"


@dataclass
class SeismicRecord:
    """
    A seismic accelerogram time-history.

    Parameters
    ----------
    time : np.ndarray  time vector [s]
    accel : np.ndarray  acceleration vector [g]
    metadata : RecordMetadata
    scale_factor : float  currently applied scale factor (default 1.0)

    Examples
    --------
    >>> rec = SeismicRecord.from_at2("ElCentro.AT2")
    >>> rec.PGA()
    0.319  # g

    >>> rec_scaled = rec.scale(SF=1.5)
    >>> rec_scaled.PGA()
    0.479  # g
    """
    time: np.ndarray
    accel: np.ndarray         # [g]
    metadata: RecordMetadata = field(default_factory=RecordMetadata)
    scale_factor: float = 1.0

    def __post_init__(self) -> None:
        self.time  = np.asarray(self.time,  dtype=float)
        self.accel = np.asarray(self.accel, dtype=float)
        if len(self.time) != len(self.accel):
            raise ValueError("time and accel arrays must have the same length")

    @property
    def dt(self) -> float:
        """Time step [s] (assumes uniform)."""
        if len(self.time) < 2:
            return 0.0
        return float(self.time[1] - self.time[0])

    @property
    def duration(self) -> float:
        """Total duration [s]."""
        return float(self.time[-1] - self.time[0])

    def PGA(self) -> float:
        """Peak Ground Acceleration [g]."""
        return float(np.max(np.abs(self.accel)))

    def PGV(self, g: float = 9.81) -> float:
        """Peak Ground Velocity [m/s] (numerical integration)."""
        v = np.cumsum(self.accel * g) * self.dt
        return float(np.max(np.abs(v)))

    def scale(self, SF: float) -> "SeismicRecord":
        """Return a new SeismicRecord scaled by factor SF."""
        return SeismicRecord(
            time=self.time.copy(),
            accel=self.accel * SF,
            metadata=self.metadata,
            scale_factor=self.scale_factor * SF,
        )

    # ------------------------------------------------------------------
    # I/O parsers
    # ------------------------------------------------------------------
    @classmethod
    def from_at2(cls, filepath: str | Path,
                 metadata: RecordMetadata | None = None) -> "SeismicRecord":
        """
        Parse PEER NGA-West2 AT2 format.

        Format:
          Line 1: Description
          Line 2: Description
          Line 3: NPTS=XXXX, DT=0.005 SEC
          Line 4: 8 values per row...
          Lines 5+: acceleration data
        """
        filepath = Path(filepath)
        if not filepath.exists():
            raise FileNotFoundError(f"AT2 file not found: {filepath}")

        lines = filepath.read_text(encoding="utf-8", errors="replace").splitlines()

        # Parse header
        npts, dt = None, None
        data_start = 0
        for i, line in enumerate(lines):
            upper = line.upper()
            if "NPTS" in upper and "DT" in upper:
                import re
                m_npts = re.search(r"NPTS\s*=\s*(\d+)", upper)
                m_dt   = re.search(r"DT\s*=\s*([\d.eE+-]+)", upper)
                if m_npts:
                    npts = int(m_npts.group(1))
                if m_dt:
                    dt = float(m_dt.group(1))
                data_start = i + 1
                break

        if dt is None:
            # Fallback: read two numbers from first non-header line
            for i, line in enumerate(lines):
                try:
                    vals = [float(v) for v in line.split()]
                    if len(vals) >= 2:
                        dt = vals[0]
                        data_start = i + 1
                        break
                except ValueError:
                    continue

        if dt is None or dt == 0:
            dt = 0.01  # default

        # Read acceleration values
        accels = []
        for line in lines[data_start:]:
            try:
                accels.extend(float(v) for v in line.split())
            except ValueError:
                continue

        if not accels:
            raise ValueError(f"No numeric data found in AT2 file: {filepath}")

        accel_arr = np.array(accels, dtype=float)
        time_arr  = np.arange(len(accel_arr)) * dt

        meta = metadata or RecordMetadata(
            name=filepath.stem,
            PGA_g=float(np.max(np.abs(accel_arr))),
        )

        return cls(time=time_arr, accel=accel_arr, metadata=meta)

    @classmethod
    def from_csv(cls, filepath: str | Path,
                 time_col: int = 0, accel_col: int = 1,
                 skip_rows: int = 1,
                 delimiter: str = ",",
                 metadata: RecordMetadata | None = None) -> "SeismicRecord":
        """
        Parse a generic CSV/ASCII file with time-acceleration columns.

        Parameters
        ----------
        filepath : str | Path
        time_col : int  column index for time (default 0)
        accel_col : int  column index for acceleration (default 1)
        skip_rows : int  header rows to skip
        delimiter : str  column separator (default ',')
        """
        filepath = Path(filepath)
        data = np.loadtxt(filepath, delimiter=delimiter, skiprows=skip_rows)
        time_arr  = data[:, time_col]
        accel_arr = data[:, accel_col]
        meta = metadata or RecordMetadata(
            name=filepath.stem,
            PGA_g=float(np.max(np.abs(accel_arr))),
        )
        return cls(time=time_arr, accel=accel_arr, metadata=meta)

    @classmethod
    def synthetic(cls, duration: float = 20.0, dt: float = 0.01,
                  PGA_g: float = 0.15, seed: int = 42,
                  metadata: RecordMetadata | None = None) -> "SeismicRecord":
        """
        Generate a synthetic Gaussian white-noise accelerogram (for testing only).
        Not representative of real ground motion.
        """
        rng = np.random.default_rng(seed)
        n = int(duration / dt) + 1
        t = np.linspace(0, duration, n)
        # Modulated white noise: ramp-up and decay envelope
        env = np.where(t < 2, t / 2, np.exp(-(t - 2) * 0.1))
        noise = rng.standard_normal(n)
        a = noise * env
        a = a * PGA_g / np.max(np.abs(a))  # normalize to PGA
        meta = metadata or RecordMetadata(
            name="synthetic", PGA_g=PGA_g, Mw=6.5, Rjb=20.0, vs30=360.0
        )
        return cls(time=t, accel=a, metadata=meta)

    def to_csv(self, filepath: str | Path) -> None:
        """Export to CSV: time [s], accel [g]."""
        data = np.column_stack([self.time, self.accel])
        np.savetxt(filepath, data, delimiter=",",
                   header="time_s,accel_g", comments="")

    def D595(self) -> float:
        """Significant duration D5-95 (Arias intensity based) [s]."""
        a2 = self.accel ** 2
        ia = np.cumsum(a2) * self.dt
        ia_total = ia[-1]
        if ia_total == 0:
            return self.duration
        p5  = 0.05 * ia_total
        p95 = 0.95 * ia_total
        t5  = self.time[np.searchsorted(ia, p5)]
        t95 = self.time[np.searchsorted(ia, p95)]
        return float(t95 - t5)
