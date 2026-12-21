#include <unity.h>
#include "CorrientePinza.h"

void setUp() {}
void tearDown() {}

float repetir(CorrientePinza &c, float mv, bool reposo, int n) {
  float i = NAN;
  while (n--) i = c.ventana(mv, reposo);
  return i;
}
void test_cero_y_corriente_del_limon() {
  CorrientePinza c;
  TEST_ASSERT_TRUE(isnan(repetir(c, 1647, true, 49)));
  TEST_ASSERT_FLOAT_WITHIN(.01f, 0, c.ventana(1647, true));
  TEST_ASSERT_FLOAT_WITHIN(.01f, 4.5f, c.ventana(1647 - 198, false));  // 4,5 A = 198 mV en el pin
}
void test_sin_cero_no_informa() {
  CorrientePinza c;
  TEST_ASSERT_TRUE(isnan(repetir(c, 2127, true, 100)));   // DTR inactiva: ~480 mV de más
  TEST_ASSERT_TRUE(isnan(repetir(c, 1647, false, 100)));  // pinza activa o sin agente
}
void test_moverla_reinicia_la_espera() {
  CorrientePinza c;
  repetir(c, 1450, true, 45);
  c.ventana(1450, false);
  TEST_ASSERT_TRUE(isnan(repetir(c, 1647, true, 49)));
  TEST_ASSERT_FLOAT_WITHIN(.01f, 0, c.ventana(1647, true));
}
int main() {
  UNITY_BEGIN();
  RUN_TEST(test_cero_y_corriente_del_limon);
  RUN_TEST(test_sin_cero_no_informa);
  RUN_TEST(test_moverla_reinicia_la_espera);
  return UNITY_END();
}
