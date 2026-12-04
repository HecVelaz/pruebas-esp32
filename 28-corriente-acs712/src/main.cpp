// 28-corriente-acs712: corriente del servo de apertura de la pinza (GPIO 4) con un ACS712 en serie con su + (6 V del
// buck 3), OUT por divisor 10 k / 20 k al GPIO 15, en la WROOM-32D del brazo. Ver README.md.
//
// Al arrancar (servo suelto = sin pulsos) mide el cero: promedio de N_CERO lecturas. Después, cada 20 ms (un período
// del servo, que consume a pulsos), promedio de 64 lecturas repartidas en esos 20 ms → una línea CSV:
//   t_ms,grados,mV_crudo,I_A
// grados = apertura del dedo (0 = cerrado, 1500 us; 90 = abierto, 500 us), "nan" si el servo está suelto;
// mV_crudo = promedio en el pin (después del divisor); I_A = corriente del servo.
// Los mensajes empiezan con "#" para que no se mezclen con el CSV.
// Comandos (115200): a <grados> | c | s | w <°/s> | e | ?
#include <Arduino.h>
#include <math.h>
#include "pins.h"
#include "ACS712.h"
#include "ServoPWM.h"

// ---------- Sensor ----------
// Módulo "30A range Current Module" (usuario, 4/12): 66 mV/A. Si el chip dice ACS712ELCTR-05B → 185, -20A → 100.
constexpr float SENS_MV_POR_A = 66;
constexpr float FACTOR_DIVISOR = (10.0f + 20.0f) / 20.0f;  // 10 kΩ en serie, 20 kΩ a GND: ×1,5
constexpr int SIGNO = 1;            // MEDIR: si al cerrar la corriente da negativa, poner -1 (o invertir IP+ / IP−)
constexpr int N_CERO = 500;
constexpr uint32_t SEPARACION_CERO_US = 300;  // 500 × 0,3 ms = 150 ms (más de 7 períodos del servo)
constexpr uint32_t PERIODO_US = 20000;        // una línea CSV cada 20 ms
constexpr int N_PROMEDIO = 64;                // lecturas por línea, repartidas en el período

// ---------- Servo de apertura (RDS3218, valores de 20-brazo-coordinado/include/config.h) ----------
constexpr uint16_t PINZA_CERO_US = 1500;      // dedo cerrado del todo (brazo del servo calzado en 1500)
constexpr uint16_t PINZA_ABIERTO_US = 500;    // 90°, a fondo
constexpr float US_POR_GRADO = 2000.0f / 180; // 11,1 us/°
constexpr float GRADOS_MAX = (PINZA_CERO_US - PINZA_ABIERTO_US) / US_POR_GRADO;  // 90
constexpr float W_INICIAL = 45;               // °/s, como en 23

// ---------- Protección (MEDIR) ----------
// Si |I| pasa I_CORTE_A durante T_CORTE_MS seguidos, se suelta el servo (deja de apretar y no se calienta).
constexpr float I_CORTE_A = 3.0f;
constexpr uint32_t T_CORTE_MS = 2000;

ACS712 acs;
ServoPWM pinza;
float w = W_INICIAL;

float gradosDeUs(float us) { return (PINZA_CERO_US - us) / US_POR_GRADO; }
uint16_t usDeGrados(float g) { return (uint16_t)lroundf(PINZA_CERO_US - g * US_POR_GRADO); }

// Ventana de promedio: una lectura cada PERIODO_US / N_PROMEDIO.
uint32_t t0Ventana = 0;
int nVentana = 0;
uint32_t sumaVentana = 0;
uint32_t tInicioSobre = 0;
bool sobreCorte = false;

void ayuda() {
  Serial.println(F("# Comandos:"));
  Serial.println(F("#   a <grados>  apertura del dedo: 0 = cerrado (1500 us) .. 90 = abierto (500 us); con rampa"));
  Serial.println(F("#   c           recalibrar el cero (con el servo quieto; mejor suelto: \"s\" primero)"));
  Serial.println(F("#   s           soltar el servo (sin pulsos, no hace fuerza)"));
  Serial.println(F("#   w <grad/s>  velocidad de la rampa (0 = salto directo)"));
  Serial.println(F("#   e           estado      ? ayuda"));
}

void estado() {
  Serial.printf("# ESTADO servo %s actual=%u us (%.1f grados) destino=%u us w=%.1f grados/s | cero=%.1f mV signo=%+d "
                "sens=%.0f mV/A divisor=x%.2f corte=%.1f A en %u ms\n",
                pinza.suelto() ? "SUELTO" : "ACTIVO", pinza.actualUs(), gradosDeUs(pinza.actualUs()),
                pinza.destinoUs(), w, acs.cero(), acs.signo(), acs.mvPorA(), acs.factorDivisor(), I_CORTE_A,
                (unsigned)T_CORTE_MS);
}

void calibrar() {
  if (!pinza.suelto()) Serial.println(F("# AVISO el servo está activo: el cero incluye su consumo en reposo"));
  float mv = acs.calibrarCero(N_CERO, SEPARACION_CERO_US);
  Serial.printf("# CERO %.1f mV en el pin = %.0f mV en el chip (%d lecturas; esperado ~1667 / 2500)\n", mv,
                mv * FACTOR_DIVISOR, N_CERO);
  if (mv < 1400 || mv > 1950)
    Serial.println(F("# AVISO cero fuera de 1400..1950 mV: revisar VCC (5 V), GND y el divisor"));
  t0Ventana = micros();
  nVentana = 0;
  sumaVentana = 0;
}

void procesar(String linea) {
  linea.trim();
  if (linea.isEmpty()) return;
  char cmd = linea[0];
  String resto = linea.substring(1);
  resto.trim();
  switch (cmd) {
    case 'a': {
      if (resto.isEmpty()) { Serial.println(F("# ERROR uso: a <grados> (0..90)")); return; }
      float g = resto.toFloat();
      if (g < 0 || g > GRADOS_MAX) {
        Serial.printf("# AVISO %.1f grados fuera de 0..%.0f: se recorta\n", g, GRADOS_MAX);
        g = constrain(g, 0.0f, GRADOS_MAX);
      }
      bool estabaSuelto = pinza.suelto();
      pinza.irA(usDeGrados(g));
      Serial.printf("# VA %.1f grados (%u us)%s\n", gradosDeUs(pinza.destinoUs()), pinza.destinoUs(),
                    estabaSuelto ? " (estaba suelto: salto directo)" : "");
      break;
    }
    case 'c': calibrar(); break;
    case 's': pinza.soltar(); Serial.println(F("# SUELTO")); break;
    case 'w':
      if (!resto.isEmpty()) {
        w = max(0.0f, resto.toFloat());
        pinza.velocidad(w * US_POR_GRADO);
      }
      Serial.printf("# W %.1f grados/s\n", w);
      break;
    case 'e': estado(); break;
    case '?': ayuda(); break;
    default: Serial.printf("# ERROR comando desconocido: %s (\"?\" para ayuda)\n", linea.c_str());
  }
}

void leerSerie() {
  static String buf;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { procesar(buf); buf = ""; }
    else if (ch >= 0x20 && ch <= 0x7E && buf.length() < 40) buf += ch;  // descarta basura (p. ej. al arrancar)
  }
}

void setup() {
  // Primero los motores del brazo: EN y PWM en LOW.
  pinMode(PIN_BRAZO_EN, OUTPUT);
  digitalWrite(PIN_BRAZO_EN, LOW);
  for (int p : PINES_PWM_BRAZO) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }

  Serial.begin(115200);
  delay(300);
  Serial.println(F("\n# 28-corriente-acs712: servo de apertura (GPIO 4) + ACS712 (GPIO 15)"));
  Serial.printf("# Chip %s rev %d. Motores del brazo deshabilitados (EN %d en LOW).\n", ESP.getChipModel(),
                ESP.getChipRevision(), PIN_BRAZO_EN);
  if (!acs.begin(PIN_ACS712, SENS_MV_POR_A, FACTOR_DIVISOR, SIGNO)) {
    Serial.println(F("# ERROR parámetros del ACS712"));
    while (true) delay(1000);
  }
  if (!pinza.begin(PIN_SERVO_PINZA, CANAL_PINZA, PINZA_ABIERTO_US, PINZA_CERO_US)) {
    Serial.printf("# ERROR no se pudo configurar el LEDC del GPIO %d\n", PIN_SERVO_PINZA);
    while (true) delay(1000);
  }
  pinza.velocidad(w * US_POR_GRADO);
  Serial.println(F("# Servo SUELTO (sin pulsos). Midiendo el cero..."));
  calibrar();
  ayuda();
  estado();
  Serial.println(F("t_ms,grados,mV_crudo,I_A"));
}

void loop() {
  leerSerie();
  pinza.update();

  uint32_t ahora = micros();
  // Lectura k de la ventana en t0 + k · PERIODO / N (sin acumular error de redondeo).
  if (nVentana < N_PROMEDIO && (int32_t)(ahora - (t0Ventana + (uint32_t)nVentana * PERIODO_US / N_PROMEDIO)) >= 0) {
    sumaVentana += acs.leerMv();
    nVentana++;
  }
  if (nVentana >= N_PROMEDIO && (int32_t)(ahora - (t0Ventana + PERIODO_US)) >= 0) {
    float mv = (float)sumaVentana / nVentana;
    float i = acs.amperes(mv);
    t0Ventana += PERIODO_US;
    if ((int32_t)(ahora - t0Ventana) > (int32_t)PERIODO_US) t0Ventana = ahora;  // se atrasó (p. ej. calibrar): sin ráfaga
    nVentana = 0;
    sumaVentana = 0;

    if (pinza.suelto()) Serial.printf("%lu,nan,%.1f,%.3f\n", (unsigned long)millis(), mv, i);
    else Serial.printf("%lu,%.1f,%.1f,%.3f\n", (unsigned long)millis(), gradosDeUs(pinza.actualUs()), mv, i);

    // Protección: soltar si se queda arriba del corte demasiado tiempo.
    if (!pinza.suelto() && fabsf(i) > I_CORTE_A) {
      if (!sobreCorte) { sobreCorte = true; tInicioSobre = millis(); }
      else if (millis() - tInicioSobre >= T_CORTE_MS) {
        pinza.soltar();
        Serial.printf("# CORTE |I| > %.1f A durante %u ms: servo SUELTO\n", I_CORTE_A, (unsigned)T_CORTE_MS);
        sobreCorte = false;
      }
    } else {
      sobreCorte = false;
    }
  }
}
