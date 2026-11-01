// C++ / WebAssembly kernel para amplificación dinámica SDOF y tasa de acumulación de Intensidad de Arias
#include <cmath>

extern "C" {
  double sdofAmplification(double r, double zeta) {
    double r2 = r * r;
    double denom2 = (1.0 - r2) * (1.0 - r2) + (2.0 * zeta * r) * (2.0 * zeta * r);
    return 1.0 / std::sqrt(denom2);
  }

  double ariasIncrement(double acc_g, double dt_s) {
    // (π / (2 * g)) * (acc_g * g)^2 * dt_s = (π * g / 2) * acc_g^2 * dt_s
    // con factor 0.16017665 en unidades normalizadas
    return 0.16017665 * acc_g * acc_g * dt_s;
  }
}
