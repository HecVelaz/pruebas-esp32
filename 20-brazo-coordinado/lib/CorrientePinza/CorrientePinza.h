#pragma once
#include <math.h>

// ACS712 en serie con el servo de apertura: mV promedio del GPIO 15 -> A. Sin Arduino ni pines. Valores de
// 28-corriente-acs712 (5/12). El cero se toma una sola vez, con la pinza suelta (el servo sigue apretando ~2 s sin
// pulsos: se esperan 5 s) y el agente conectado: con la línea DTR inactiva el ADC2 lee ~480 mV de más, y ese valor
// queda fuera de [CERO_MIN, CERO_MAX]. Hasta tener el cero, NaN.
class CorrientePinza {
 public:
  static constexpr float MV_POR_A = 66.0f;  // módulo "30A"; MEDIR: confirmar en el chip (05B 185, 20A 100)
  static constexpr float DIVISOR = 1.5f;    // 10 k en serie, 20 k a GND
  static constexpr float SIGNO = -1.0f;     // con el cableado montado, al cerrar daba negativa
  static constexpr float CERO_MIN = 1400.0f, CERO_MAX = 1950.0f;  // mV en el pin
  static constexpr int VENTANAS_SUELTA = 50;  // 5 s con ventanas de 100 ms
  static constexpr int VENTANAS_CERO = 10;    // promedio de las últimas 10

  // Una llamada por ventana de 100 ms. enReposo: pinza suelta y agente conectado.
  float ventana(float mv, bool enReposo) {
    if (isnan(cero_)) {
      if (!enReposo || mv < CERO_MIN || mv > CERO_MAX) {
        n_ = 0;
        suma_ = 0;
        return NAN;
      }
      if (++n_ > VENTANAS_SUELTA - VENTANAS_CERO) suma_ += mv;
      if (n_ < VENTANAS_SUELTA) return NAN;
      cero_ = suma_ / VENTANAS_CERO;
    }
    return SIGNO * (mv - cero_) * DIVISOR / MV_POR_A;
  }

 private:
  float cero_ = NAN, suma_ = 0;
  int n_ = 0;
};
