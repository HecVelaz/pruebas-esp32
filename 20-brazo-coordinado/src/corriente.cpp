#include "corriente.h"

#include <Arduino.h>
#include <math.h>

#include "CorrientePinza.h"
#include "pins.h"
#include "servos.h"
#ifdef USAR_MICROROS
#include "capa_ros.h"
#endif

namespace {

constexpr int LECTURAS = 100;  // 100 ms
volatile float amperes = NAN;

bool enlaceListo() {
#ifdef USAR_MICROROS
  return rosConectado();
#else
  return true;
#endif
}

void tarea(void *) {
  CorrientePinza sensor;
  for (;;) {
    uint32_t suma = 0;
    for (int i = 0; i < LECTURAS; i++) {
      suma += analogReadMilliVolts(PIN_ACS712);
      vTaskDelay(pdMS_TO_TICKS(1));
    }
    amperes = sensor.ventana((float)suma / LECTURAS, pinzaSuelta() && enlaceListo());
  }
}

}  // namespace

void corrienteBegin() {
  pinMode(PIN_ACS712, INPUT);
  analogSetPinAttenuation(PIN_ACS712, ADC_11db);
  xTaskCreatePinnedToCore(tarea, "corriente", 3072, nullptr, 1, nullptr, 0);
}

float corrienteAmperes() { return amperes; }
