# Bitácora de pruebas-esp32

Una entrada por sesión, con la fecha (la crea y completa `/cerrar`). Las entradas hasta el 2026-10-20 son el antiguo "Estado actual"
de `CLAUDE.md`, movido tal cual el 2026-10-22 (algunas cubren varios días).

**Solo el mes en curso.** Los meses anteriores están en `notas/bitacora/AAAA-MM.md` (uno por mes). Para buscar algo viejo: `grep -rn "<texto>" notas/BITACORA.md notas/bitacora/`. Para agregar una entrada no hace falta leer este archivo: `cat >> notas/BITACORA.md`. Al empezar un mes nuevo, este archivo pasa entero a `notas/bitacora/` y se empieza uno nuevo.

## 2026-12-04 — 28-corriente-acs712 (firmware sin el sensor montado) y README del repo

- **Prueba nueva `28-corriente-acs712`** (conexionado de `docs/CONEXIONES.md` § ACS712 y `placa_wroom.html` h-acs, sin
  cambios): servo de apertura (GPIO 4, `ServoPWM` de 21 por `symlink://`) y ACS712 por GPIO 15 (ADC2) con divisor
  10 k / 20 k (×1,5). Driver nuevo `lib/ACS712` (sin `Serial` ni pines, para 20 después). Módulo con serigrafía
  "30A range Current Module" → 66 mV/A (confirmar la línea del chip). Cero al arrancar con el servo suelto (500
  lecturas, 11 dB); cada 20 ms promedio de 64 lecturas **repartidas en el período del servo** → CSV
  `t_ms,grados,mV_crudo,I_A`; mensajes con `#`. `a <grados>` (0 = 1500 µs cerrado, 90 = 500 µs abierto; `pz c` =
  27°), `c`, `s`, `w`, `e`. Protección: |I| > 3 A durante 2 s suelta el servo (MEDIR). `pio run` sin warnings con
  `-Wall -Wextra`.
- `tools/acs712.py grabar` (CSV en `resultados/` con fecha y hora, comandos y mensajes como comentarios `# t_ms=`,
  `--secuencia "a 90; 3; a 0"`) y `graficar` (I y grados vs t, marca los comandos). En la Pi va en
  `~/scripts/28-corriente-acs712/tools/` (`~/venvs/esptool/bin/python`; la Pi no tiene matplotlib).
- **Flasheo en la Pi** (12 V apagados): se detuvieron `vigilar_agentes.sh` (relanza el agente si muere) y el agente
  del brazo; respaldo `~/firmware/28-corriente-acs712/respaldo_wroom_20261204.bin` (`a8b481a0…`, 3:15 a 230400; el
  `0xff` en 0x0 es normal en el ESP32: bootloader en 0x1000 y app en 0x10000 válidos con `image-info`); flasheo
  `write-flash 0x1000 bootloader 0x8000 partitions 0xe000 boot_app0 0x10000 firmware`.
- **Sin el sensor montado** (el usuario lo monta después): cero al arrancar 3157 mV y después el pin flota (~210 mV
  bajando). El aviso de cero fuera de 1400–1950 mV saltó. Abrir el puerto esta vez no reinició la WROOM.
- La 28 **queda cargada** en la WROOM (pedido del usuario) con el agente del brazo y el vigilante detenidos.
- `README.md` en la raíz para GitHub (`fae9525`, push): diagrama del robot (mermaid), etapas de las pruebas, métricas
  principales y 5 imágenes de `resultados/` / `simulaciones/`.

## 2026-12-05 — 28-corriente-acs712: sensor montado, ADC2 / DTR y on/off del agarre

- **Conexionado** con el diagrama `28-corriente-acs712/conexiones.html` (también artifact): bifurcación del 6 V
  antes del sensor (muñeca directo, pinza por IP+ → IP−), GND común, VCC a 5 V, OUT por 10 k / 20 k a GPIO 15.
  Medido: VCC 4,95 V, OUT 2,495 V, GPIO 15 1,72 V.
- La Pi se había reiniciado: el vigilante y el agente del brazo arrancaron solos y tenían `/dev/ttyUSB0`; detenidos.
- **Quieto:** 1647 mV en el pin, σ 1,3 mV (0,03 A). **Vacío** `a 0`: 1,3–1,5 A moviéndose; a 0° el dedo hace tope
  (~10–15°) y queda en 4,5 A → CORTE a los 2 s; corriente negativa → `SIGNO = -1` (flasheado solo `firmware.bin` en
  0x10000). Vacío `a 15`: positiva, 1,35 A, quieta 0,14 A.
- **ADC2 / DTR:** el cero del arranque daba ~2130 mV contra ~1647 reales. Con pyserial y `dtr=False` el pin lee
  2124 mV; con `dtr=True` 1647 (RTS no influye; probado con el puerto abierto, sin reinicios). El multímetro
  marcaba 1,72 V en el pin: es la lectura del ADC2 (GPIO 15, pin de arranque) la que se corre. ADC1 (32–39) está
  todo ocupado; el usuario no quiere mover cables → `c` con el puerto abierto y medir por diferencia.
- **Limón (de utilería)** `a 15`: contacto con el mandado en ~35–28°, trabado 4,5–4,6 A. Probado frenar y aflojar 2°
  al pasar 3,5 A × 60 ms (detectó en 20,3° mandado): seguía trabado, y **el RDS3218 sigue apretando ~2 s después de
  quedarse sin pulsos**. Descartado: el usuario quiere solo un on/off (el limón es de utilería y va con el agarre de
  siempre).
- **`g` on/off:** I abierta 200 ms → cierra a 27° (`pz c`) → +300 ms → I cerrada 200 ms → ΔI. **Sin limón
  `AGARRO NO` 0,01 A; con limón `AGARRO SI` 4,54 A.** CSV y PNG en `28-corriente-acs712/resultados/` (5/12).
- La WROOM sigue con la 28; agente del brazo y vigilante detenidos en la Pi.
- Commit `ca73926` (push). Recomendado seguir en una sesión de `recolector_de_frutas`: on/off en `pz c` del firmware
  del brazo → `/brazo/respuesta`, reintento si no agarró y detección de limón suelto después del tirón (DECISIONES).
- 19:52: WROOM restaurada con `respaldo_wroom_20261204.bin` (`write-flash 0x0`, 66 s a 230400, hash verificado);
  `vigilar_agentes.sh` relanzado y este relanzó el agente del brazo → sesión establecida.

## 2026-12-21 — 20-brazo-coordinado: corriente de la pinza (ACS712) por micro-ROS

- `lib/CorrientePinza` (cero y conversión, sin Arduino, 3 pruebas nativas) y `src/corriente.cpp` (tarea en el núcleo 0: 1 lectura
  por ms del GPIO 15, media de 100 ms). Sale como `;ia=<A>` al final de `/brazo/estado`; falta mientras no hay cero.
- Cero: una vez por arranque, con la pinza suelta 5 s y el agente conectado, y solo si cae en 1400–1950 mV (con DTR inactiva
  lee ~2127 y se descarta). Con el agente micro-ROS andando el cero salió bien.
- Compila sin warnings; `pio test -e native` 8/8. Flasheado con respaldo (230400 baudios; a 460800 la lectura se corrompe).
  Pinza suelta: −0,02 a 0,02 A. Funciona en el robot (usuario); valores con limón sin anotar. No hay CSV de esta prueba.

## 2026-12-21 (noche): `29-ruedas-s3`
- Prueba simple de la tracción sin ROS. Sirvió para ver que la falla no era del firmware: nodo flojo de los EN de los IBT-2
  (GPIO 38). Detalle en la bitácora de `recolector_de_frutas`. La S3 volvió a `base_ros_20261121_sin_r`.
