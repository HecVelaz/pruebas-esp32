# pruebas-esp32

## Proyecto

Pruebas de sensores y motores **de a uno**, cada uno en su carpeta y su proyecto PlatformIO, para el robot recolector
de frutas. El **firmware del robot** (lo que ya no es una prueba de un componente suelto) vive en
`~/Documentos/recolector_de_frutas` (`firmware/brazo`, `firmware/lib`, …); `09-brazo-control` se movió allá el 2026-09-27.

- **Placas:** Freenove ESP32-S3-WROOM **N16R8** (16 MB flash QIO, 8 MB PSRAM octal, `/dev/ttyACM0`) y una
  ESP32-WROOM-32D (DevKit con CH340, `/dev/ttyUSB0`, `board = esp32dev`) para `08`, `10` y `12`–`14`.
- **Stack:** PlatformIO (`~/.platformio/penv/bin/pio`) + Arduino core 2.0.17; ROS 2 Jazzy + micro-ROS en `02`/`05`;
  scripts de PC en Python (`tools/`). Host Ubuntu 24.04. Las dos placas también están en la Pi 5 (flasheo con esptool).

## Reglas

- **El estado va en `notas/ESTADO.md`, nunca en `CLAUDE.md`. Este archivo solo cambia si cambia una regla.**
- Al cerrar una sesión: `/cerrar`; al empezar: `/retomar`. **En este repo** bitácora, estado, decisiones y pendientes
  van en `notas/` (`BITACORA.md`, `ESTADO.md`, `DECISIONES.md`, `PENDIENTES.md`), **no en `docs/`**: `docs/` es un
  symlink a `../recolector_de_frutas/docs` (en `.gitignore`), solo para leer.
- **Bitácora:** `notas/BITACORA.md` tiene solo el mes en curso; los anteriores, en `notas/bitacora/AAAA-MM.md`. No leerla
  entera: buscar con `grep -rn "<texto>" notas/BITACORA.md notas/bitacora/` y agregar entradas con `cat >> notas/BITACORA.md`.
- Carpeta por prueba: `NN-<tipo>-<modelo>` en minúsculas, con la estructura estándar de `notas/FLUJO.md` (referencia
  `01-imu-mpu9250`). Agregarla a `folders` en `pruebas-esp32.code-workspace` y a la tabla de `notas/PRUEBAS.md`.
- Drivers en `lib/<Sensor>/` sin `Serial` ni pines fijos, con `library.json`. **Reutilizar, no copiar:**
  `lib_deps = symlink://../<carpeta>/lib/<Driver>`; si cambia un driver, recompilar todos los que lo usan.
- GPIO solo en `include/pins.h`. Resultados (CSV, PNG) en `resultados/`, versionados, con fecha y hora en el nombre.
- Compilar y flashear desde la carpeta de la prueba: `$PIO run`, `$PIO run -t upload`, `$PIO device monitor`
  (115200). Cerrar el monitor (y los scripts de `tools/`) antes de flashear: el puerto no se abre dos veces.
- **Motores:** apagar la fuente de 12 V antes de flashear o pulsar RST/EN (sin pull-down en EN/ENA el puente flota).
  IBT-2 con VCC a 5 V en `12`–`14` y en el robot; si un módulo no responde a duty bajo, probar su VCC a 3V3.
- **S3:** GPIO de 3,3 V (no toleran 5 V); 19/20 son el USB nativo; **nunca usar 26–37** (flash y PSRAM octal).
  Pines ocupados en `notas/PINES_S3.md`. ModemManager y modo bootloader: ver `notas/FLUJO.md`.
- **WROOM de la Pi:** tiene el firmware micro-ROS del brazo. Antes de flashear otra cosa, apagar los 12 V y respaldar
  la flash (`esptool --baud 230400 read-flash 0 0x400000 ...`); después restaurarla con `write-flash 0x0`.
- **Roles:** el usuario dice el modo; ante la duda, normal. **Normal:** Claude Code escribe, compila, flashea y hace
  los commits; Codex solo revisa (`codex exec --sandbox read-only`), no toca archivos ni la placa.
  **Respaldo** (límite semanal de Claude Code agotado y el usuario lo pide): Codex edita, compila, flashea y commitea
  con estas mismas reglas, hasta que el límite se reinicia.
- **Continuidad:** el contexto no pasa entre agentes: vive en git y en `notas/`. Al empezar: `git log --oneline -5` y
  `git status`. No revertir ni pisar cambios recientes sin mirar el historial. Al terminar: commit y `notas/ESTADO.md`
  al día, con lo sin terminar anotado. Al volver al modo normal, Claude Code revisa lo que hizo Codex.

## Qué leer para cada cosa

| Para… | Leer |
|---|---|
| Saber en qué quedó cada prueba | `notas/ESTADO.md` |
| Qué hay en cada carpeta `NN-…` | `notas/PRUEBAS.md` |
| Historia, mediciones y nombres de los CSV de cada prueba | `notas/BITACORA.md` (mes en curso) y `notas/bitacora/` (con `grep`) |
| Qué sigue | `notas/PENDIENTES.md` |
| Por qué se eligió algo | `notas/DECISIONES.md` |
| Estructura de carpetas, `platformio.ini` de la S3, ModemManager, bootloader, micro-ROS | `notas/FLUJO.md` |
| Pines del ESP32-S3 | `notas/PINES_S3.md` |
| Control del brazo (J1–J3), cascada, scripts de `tools/` | `10-control-lazo-cerrado/CLAUDE.md`, `10-control-lazo-cerrado/README.md` |
| Plan y cableado de las pruebas definitivas | `12-j1-base/README.md`, `13-j2-hombro/README.md`, `14-j3-codo/README.md` |
| Arquitectura y conexionado del robot (solo leer) | `docs/ARQUITECTURA.md`, `docs/html/placa_wroom.html` |
| Cómo se prueba un sensor (ejemplo) | `01-imu-mpu9250/README.md` |

## Al compactar

Conservar: modo (normal / respaldo), prueba y placa en uso, estado de la fuente de 12 V, último commit y lo sin terminar.
