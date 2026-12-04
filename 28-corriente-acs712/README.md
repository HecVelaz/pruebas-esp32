# 28-corriente-acs712

Corriente del **servo de apertura de la pinza** (RDS3218, GPIO 4) con un módulo **ACS712** en serie con su +, en la
**WROOM-32D del brazo** (en la Pi, `/dev/ttyUSB0`). Al cerrar sobre el limón el servo se traba y la corriente sube:
sirve para confirmar el agarre y para dejar de apretar. Servo con el driver `ServoPWM` de 21 (`symlink://`); el
ACS712 con `lib/ACS712` (sin `Serial` ni pines, para usarlo después en 20). **No** está integrado en 20.

## Conexiones

Las de `docs/CONEXIONES.md` ("Sensor de corriente ACS712") y `docs/html/placa_wroom.html` (sección h-acs):

| Borne del ACS712 | Conexión |
|---|---|
| IP+ | Riel de 6 V (buck 3), alambre grueso |
| IP− | Cable rojo (V+) del servo de apertura. El servo de giro no pasa por el sensor |
| VCC | 5 V (VIN) |
| GND | GND común |
| OUT | 10 kΩ en serie → **GPIO 15**; 20 kΩ de GPIO 15 a GND (2,5 V → 1,67 V). **Sin el divisor no conectar nunca** |

- Módulo con serigrafía "30A range Current Module" → **66 mV/A** (`SENS_MV_POR_A`). Confirmar en el chip:
  `ACS712ELCTR-05B` → 185, `-20A` → 100. Con 30A, un paso del ADC (~0,8 mV en el pin) son ~18 mA.
- GPIO 15 = ADC2 (sin WiFi; acá no hay) y pin de arranque (en alto solo silencia el log del ROM).
- El firmware pone el EN 23 de los IBT-2 y sus PWM en LOW: los motores no se usan.

## Firmware

- Al arrancar, con el servo **suelto**, mide el cero: promedio de 500 lecturas en 150 ms (`analogReadMilliVolts`,
  11 dB). Si queda fuera de 1400–1950 mV avisa (`# AVISO cero fuera...`).
- Cada 20 ms (un período del servo, que consume a pulsos) promedia 64 lecturas repartidas en esos 20 ms → línea CSV
  `t_ms,grados,mV_crudo,I_A` (grados = apertura, `nan` si está suelto; mV en el pin;
  `I = SIGNO · (mV − cero) · 1,5 / 66`). Los mensajes empiezan con `#`.
- Protección (MEDIR): si |I| > 3 A durante 2 s, suelta el servo (`# CORTE`).

| Comando | Qué hace |
|---|---|
| `a <grados>` | apertura: 0 = cerrado del todo (1500 µs) … 90 = abierto (500 µs), rampa 45 °/s. El agarre de 20 (`pz c` = 1200 µs) es **27°** |
| `c` | recalibrar el cero (servo quieto, mejor suelto) |
| `s` | soltar el servo |
| `w <°/s>` | velocidad de la rampa (0 = salto) |
| `e` / `?` | estado / ayuda |

## Flasheo (WROOM en la Pi)

Con los **12 V apagados**. En la Pi, detener `vigilar_agentes.sh` y el agente del brazo (si no, el vigilante lo
relanza y toma el puerto). Compilar acá (`$PIO run`), copiar `bootloader.bin`, `partitions.bin`, `firmware.bin` y
`boot_app0.bin` a `~/firmware/28-corriente-acs712/` y en la Pi:

```bash
E=~/venvs/esptool/bin/esptool
$E --chip esp32 --port /dev/ttyUSB0 --baud 230400 read-flash 0 0x400000 respaldo_wroom_AAAAMMDD.bin   # ~3 min
$E --chip esp32 --port /dev/ttyUSB0 --baud 230400 write-flash 0x1000 bootloader.bin 0x8000 partitions.bin \
   0xe000 boot_app0.bin 0x10000 firmware.bin
# al terminar, volver al micro-ROS de 20 y relanzar el agente del brazo y el vigilante (o arrancar_pi.sh):
$E --chip esp32 --port /dev/ttyUSB0 --baud 230400 write-flash 0x0 respaldo_wroom_AAAAMMDD.bin
```

Respaldo del 4/12 (micro-ROS de 20; app con checksum y hash válidos):
`~/firmware/28-corriente-acs712/respaldo_wroom_20261204.bin` (`a8b481a0…`). El `0xff` del offset 0 es normal.

## Grabar y graficar

`tools/acs712.py` (en la Pi en `~/scripts/28-corriente-acs712/tools/`, con el pyserial del venv de esptool; la Pi
no tiene matplotlib: graficar en la notebook):

```bash
~/venvs/esptool/bin/python acs712.py grabar --ensayo quieto --segundos 20     # interactivo: a 90, a 0, c, s...
~/venvs/esptool/bin/python acs712.py grabar --ensayo vacio --secuencia "a 90; 3; a 0; 3; s; 1"
python3 tools/acs712.py graficar resultados/acs712_vacio_*.csv                  # PNG al lado del CSV
```

Guarda `resultados/acs712_<ensayo>_AAAAMMDD_HHMMSS.csv`; los comandos enviados y los mensajes `#` quedan como
comentarios `# t_ms=…` y el gráfico los marca. Abrir el puerto puede reiniciar la WROOM: abrirlo con los 12 V
apagados y prenderlos después; con los 12 V prendidos y el servo suelto, `c` recalibra.

## Ensayos

1. **Quieto** (servo suelto, 12 V prendidos): ruido del cero.
2. **Abrir / cerrar en vacío** (`a 90` ↔ `a 0`): pico al arrancar y consumo en movimiento.
3. **Cerrar sobre un limón** hasta trabar (`a 90`, poner el limón, `a 0`).

Si al cerrar la corriente da negativa: `SIGNO = -1` en `main.cpp` (o invertir IP+ / IP−).

## Resultados

| Fecha | Ensayo | Resultado |
|---|---|---|
| 2026-12-04 | Firmware sin el sensor montado | Compila sin warnings, flasheado. Cero al arrancar 3157 mV y después el pin flota (~210 mV bajando): GPIO 15 al aire. El aviso de cero fuera de rango funcionó. `grabar` y `--secuencia` probados |
| | Quieto | |
| | Vacío | |
| | Limón | |

Umbrales para 20 (cuando haya datos): **"agarró"** = I > MEDIR A durante MEDIR ms; **"no apretar más"** = I > MEDIR A.
