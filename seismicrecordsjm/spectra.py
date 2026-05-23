"""
spectra.py — Response spectrum calculation from accelerogram.

Computes Sa(T, ξ) by numerical integration of the SDOF EOM
using the Newmark-β method (linear acceleration, γ=0.5, β=1/6).
"""
from __future__ import annotations
import logging
import numpy as np
from dataclasses import dataclass

_LOG = logging.getLogger("seismicrecordsjm")


@dataclass
class ResponseSpectrum:
    """
    Elastic acceleration response spectrum from a ground motion record.

    Parameters
    ----------
    record : SeismicRecord  input ground motion
    T_array : np.ndarray   periods at which to compute Sa [s]
    xi : float             damping ratio [fraction, e.g. 0.05 for 5%]
    g : float              gravity [m/s²]

    Examples
    --------
    >>> from seismicrecordsjm import SeismicRecord, ResponseSpectrum
    >>> import numpy as np
    >>> rec = SeismicRecord.synthetic(PGA_g=0.3)
    >>> T = np.linspace(0.01, 4.0, 200)
    >>> rs = ResponseSpectrum(rec, T, xi=0.05)
    >>> Sa = rs.Sa      # array of spectral accelerations [g]
    >>> Sd = rs.Sd      # spectral displacements [m]
    """

    def __init__(self, record, T_array: np.ndarray, xi: float = 0.05,
                 g: float = 9.81) -> None:
        from .record import SeismicRecord
        self.record  = record
        self.T_array = np.asarray(T_array, dtype=float)
        self.xi      = xi
        self.g       = g
        self._Sa     = None
        self._Sd     = None

    def _compute(self) -> None:
        """Run Newmark linear-acceleration integration for each period."""
        ag  = self.record.accel * self.g   # [m/s²]
        dt  = self.record.dt
        n   = len(ag)
        if n * len(self.T_array) > 200_000:
            _LOG.debug("ResponseSpectrum: %d puntos x %d periodos",
                       n, len(self.T_array))
        Sa_list = []
        Sd_list = []

        gamma = 0.5
        beta  = 1.0 / 6.0  # linear acceleration

        for T in self.T_array:
            if T <= 0:
                Sa_list.append(self.record.PGA() * self.g)
                Sd_list.append(0.0)
                continue

            omega = 2 * np.pi / T
            c     = 2 * self.xi * omega   # c = 2ξω (mass-normalized)
            k     = omega**2              # k = ω² (mass-normalized)

            # Effective stiffness
            k_eff = k + gamma / (beta * dt) * c + 1 / (beta * dt**2)

            u  = 0.0
            v  = 0.0
            a  = -ag[0]  # initial acceleration

            u_max = 0.0

            for i in range(1, n):
                dag = ag[i] - ag[i - 1]

                # Effective load increment
                dP_eff = (-dag
                          + (1 / (beta * dt) + gamma / beta * c) * v
                          + (1 / (2 * beta) + dt * (gamma / (2 * beta) - 1) * c) * a)

                du = dP_eff / k_eff
                dv = gamma / (beta * dt) * du - gamma / beta * v + dt * (1 - gamma / (2 * beta)) * a
                da = 1 / (beta * dt**2) * du - 1 / (beta * dt) * v - 1 / (2 * beta) * a

                u += du
                v += dv
                a += da

                if abs(u) > u_max:
                    u_max = abs(u)

            # Sa = pseudo-acceleration, Sd = max displacement
            Sd = u_max                   # [m]
            Sa = omega**2 * u_max / self.g  # [g]
            Sa_list.append(Sa)
            Sd_list.append(Sd)

        self._Sa = np.array(Sa_list)
        self._Sd = np.array(Sd_list)

    @property
    def Sa(self) -> np.ndarray:
        """Spectral acceleration [g]."""
        if self._Sa is None:
            self._compute()
        return self._Sa

    @property
    def Sd(self) -> np.ndarray:
        """Spectral displacement [m]."""
        if self._Sd is None:
            self._compute()
        return self._Sd

    def Sa_at(self, T: float) -> float:
        """Interpolate Sa at a specific period T [s]. Returns [g]."""
        return float(np.interp(T, self.T_array, self.Sa))

    def to_dict(self) -> dict:
        """Return spectrum as dict with T, Sa, Sd arrays."""
        return {
            "T": self.T_array.tolist(),
            "Sa_g": self.Sa.tolist(),
            "Sd_m": self.Sd.tolist(),
            "xi": self.xi,
            "PGA_g": self.record.PGA(),
        }
