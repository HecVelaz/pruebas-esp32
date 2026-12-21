#pragma once
// Corriente del servo de apertura (ACS712, GPIO 15). Una tarea propia lee cada 1 ms y promedia de a 100 ms (5
// períodos del servo, que consume a pulsos): no ocupa loop() ni la tarea de control.
void corrienteBegin();
// A; NaN mientras no haya un cero válido (ver CorrientePinza.h).
float corrienteAmperes();
