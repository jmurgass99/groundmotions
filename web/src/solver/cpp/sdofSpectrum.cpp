// C++ / WebAssembly kernel para amplificación dinámica SDOF y tasa de acumulación de Intensidad de Arias
#include <cmath>

extern "C" {
  double sdofAmplification(double r, double zeta) {
    double r2 = r * r;
    double denom2 = (1.0 - r2) * (1.0 - r2) + (2.0 * zeta * r) * (2.0 * zeta * r);
    return 1.0 / std::sqrt(denom2);
  }

  // Incremento de Arias π/(2g)·a²·dt con a en m/s² (π/(2·9,80665) = 0,16017665)
  double ariasIncrement(double acc_mps2, double dt_s) {
    return 0.16017665 * acc_mps2 * acc_mps2 * dt_s;
  }
}
