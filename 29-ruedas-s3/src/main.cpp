// Prueba simple de las ruedas de tracción (ESP32-S3, 2 × IBT-2), sin ROS. CON LAS RUEDAS EN EL AIRE.
// No mueve nada al arrancar. Teclas por el monitor serie (115200):
//   w adelante   s atrás   a gira a la izquierda   d gira a la derecha
//   i solo izquierda   o solo derecha   + / - potencia (10 a 50 %)   cualquier otra tecla: PARAR
// Se detiene solo a los 60 s o si se aprieta la seta.
#include <Arduino.h>

// Pines de recolector_de_frutas/firmware/base/include/pins.h. Índice 0 = izquierda, 1 = derecha.
constexpr int RPWM[2] = {4, 6};
constexpr int LPWM[2] = {5, 7};
constexpr int EN = 38;  // R_EN y L_EN de los dos IBT-2
constexpr int ENC_A[2] = {15, 17};
constexpr int ENC_B[2] = {16, 18};
constexpr int SETA = 47;  // suelta = LOW; apretada o cable cortado = HIGH
constexpr int SIGNO[2] = {1, -1};  // el motor y el encoder derechos están invertidos
constexpr uint32_t MAX_MS = 60000;

volatile int32_t pulsos[2] = {0, 0};
int potencia = 25;            // %
int sentido[2] = {0, 0};      // 1 adelante, -1 atrás, 0 quieta
uint32_t inicio = 0;

void IRAM_ATTR pulsoIzq() { pulsos[0] += digitalRead(ENC_B[0]) ? -1 : 1; }
void IRAM_ATTR pulsoDer() { pulsos[1] += digitalRead(ENC_B[1]) ? -1 : 1; }

bool andando() { return sentido[0] || sentido[1]; }

void parar() {
  digitalWrite(EN, LOW);
  for (int c = 0; c < 4; c++) ledcWrite(c, 0);
  sentido[0] = sentido[1] = 0;
}

void aplicar() {
  const uint32_t pwm = potencia * 1023 / 100;
  for (int m = 0; m < 2; m++) {
    const int s = sentido[m] * SIGNO[m];
    ledcWrite(2 * m, s > 0 ? pwm : 0);
    ledcWrite(2 * m + 1, s < 0 ? pwm : 0);
  }
  digitalWrite(EN, HIGH);
}

void mover(int izq, int der) {
  parar();
  delay(300);  // que frene antes de invertir
  if (digitalRead(SETA)) {
    Serial.println("Seta apretada (o cable suelto en el GPIO 47): no arranco");
    return;
  }
  sentido[0] = izq;
  sentido[1] = der;
  pulsos[0] = pulsos[1] = 0;
  inicio = millis();
  aplicar();
}

void setup() {
  pinMode(EN, OUTPUT);
  digitalWrite(EN, LOW);  // lo primero: puentes deshabilitados
  pinMode(SETA, INPUT_PULLUP);
  for (int m = 0; m < 2; m++) {
    ledcSetup(2 * m, 20000, 10);
    ledcSetup(2 * m + 1, 20000, 10);
    ledcAttachPin(RPWM[m], 2 * m);
    ledcAttachPin(LPWM[m], 2 * m + 1);
    pinMode(ENC_A[m], INPUT_PULLUP);
    pinMode(ENC_B[m], INPUT_PULLUP);
  }
  parar();
  attachInterrupt(digitalPinToInterrupt(ENC_A[0]), pulsoIzq, RISING);
  attachInterrupt(digitalPinToInterrupt(ENC_A[1]), pulsoDer, RISING);
  Serial.begin(115200);
}

void loop() {
  if (Serial.available()) {
    const char c = Serial.read();
    switch (c) {
      case 'w': mover(1, 1); break;
      case 's': mover(-1, -1); break;
      case 'a': mover(-1, 1); break;
      case 'd': mover(1, -1); break;
      case 'i': mover(1, 0); break;
      case 'o': mover(0, 1); break;
      case '+':
      case '-':
        potencia = constrain(potencia + (c == '+' ? 5 : -5), 10, 50);
        if (andando()) aplicar();
        break;
      case '\r':
      case '\n': break;
      default: parar();
    }
  }

  if (andando() && (digitalRead(SETA) || millis() - inicio > MAX_MS)) {
    parar();
    Serial.println("Detenido: seta o 60 s");
  }

  static uint32_t aviso = 0;
  if (millis() - aviso >= 1000) {
    aviso = millis();
    Serial.printf("potencia %d %% | izq %+d, %ld pulsos | der %+d, %ld pulsos | seta %s\n", potencia, sentido[0],
                  (long)(pulsos[0] * SIGNO[0]), sentido[1], (long)(pulsos[1] * SIGNO[1]),
                  digitalRead(SETA) ? "APRETADA" : "suelta");
  }
}
