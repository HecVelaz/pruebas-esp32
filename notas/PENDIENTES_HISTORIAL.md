# Historial de pendientes de pruebas-esp32

Lo que ya estaba tachado o marcado como hecho en `notas/PENDIENTES.md`, movido tal cual el 2026-12-22 (sin borrar nada).
Agrupado por la sección de donde salió. El detalle de cada cosa está en la bitácora (`notas/BITACORA.md` y `notas/bitacora/`).

## Lo inmediato — `28-corriente-acs712`

- 1. ~~Montar el ACS712 y ensayos quieto / vacío / limón~~ (5/12, hecho; on/off con `g` probado).
- 2. ~~Leer la corriente en 20~~ (21/12, `ia` en `/brazo/estado`).
- 3. ~~Restaurar la WROOM~~ (5/12, hecho: micro-ROS de 20, vigilante y agente del brazo andando).

## Recolección desde la app

- ~~La Pi se reiniciaba~~ (21/11: era bajo voltaje con la powerbank; con la fuente
    oficial `throttled=0x0`; afuera hace falta una powerbank que dé 5 V / 5 A).

Hecho el 20–21/11: app Arturito de Mathias en `recolector_de_frutas/app` (compila en la notebook, tablet por USB);
WROOM con el micro-ROS actual del 20; visión v4 (sin el falso limón del metal); vistas Izquierdo/Central/Derecho;
homing de un botón; cero relativo al limón; recolección de un limón y vuelta al cero desde la app; 1 de 2 con dos
limones; Pi con la fuente oficial.

Hecho el 19/11 (tarde): tirón hacia arriba con la rama; J2 a 5 °/s en el homing (~22 → 20,5 s); `cosechar` con
todos los limones a la vista (`/limon/todos`).

Hecho el 18/11: cosecha con la visión (agarrar → desprender → canasta, `cosechar N`, ajuste fino); cámara derecha
(cinta al revés); HC-SR04 derecho cambiado; seguridad de la base con motores (frente, bumpers, seta, vuelco, también a
0,20 m/s); recuperación de la IMU en placa (commit `cc96d1f`); **canasta sobre la tapa y `soltar`** (12,5–14 s, 28–30
s ida y vuelta); pinza con el servo RDS3218 (abierta 500, cerrada 1200); RODEAR programado.

## Recolección autónoma

- 3. ~~Soltar el limón~~ (18/11: canasta sobre la tapa, `punta.soltar`, lo hace `recolectar.py` después de agarrar).
- 4. ~~Seguridad de la base andando~~ (18/11, OK; los cortes del USB pasaron a "Lo inmediato").
- ~~WROOM al env `ros`~~ (21/11, el actual)
- ~~detector v3 en cifras~~
   (21/11: v4 contra v3 en la bitácora)

Hecho el 13/11 (detalle en la bitácora): `agarrar`; simulación de la estación (`26`); GPS en la Pi; marcas ArUco y
calibración de navegación (`27`); base en ROS con IMU y odometría medida; `ir_a_parada.py`; **`recolectar.py`**.

## Teleop (25) y base

- 1. ~~Encoder de la rueda izquierda~~ (11/11: tierra suelta; 13/11: los dos encoders cuentan igual).
- 2. ~~S3 con el `ros` completo~~ (13/11) y ~~pruebas de seguridad con los motores~~ (18/11).

## Brazo (20)

- ~~Eje de J1~~ (10/11 noche: reemplazado, cero, recorrido y repetibilidad bien). ~~Borde de abajo de la franja~~ y
  ~~borde de arriba re-medido~~ (10/11 noche, tablas en `config.h`, probadas en placa).
- a1. ~~Muñeca ~5 cm afuera~~ (11/11: era el modelo del 05/11; recalibrado con video).
- ~~Recalibrar la cinemática de la punta con video~~ (11/11: 19 poses, 10 mm de media).
- ~~Verificar `tools/cinematica.py` con cinta~~ (05/11, hecho: ±1 cm salvo la pose estirada (600, 150), 2 cm
     afuera; hombro 175 mm, corregido a 165 el 10/11). `mx` hecho en Python: `tools/punta.py` (`p x y z`, esquiva la caja).
- 0b. ~~Franja: borde de abajo a −25°~~ (05/11, hecho: `Q2_MENOS_Q3_DESTINO` para los destinos; el camino y el
     freno siguen en −49°). Las listas de repetibilidad y la fija siguen adentro.
- ~~J3 en las poses bajas~~ (05/11, hecho: cruzaba a ~3 °/s y seguía 0,13°; `tAnticipo` J3 0,045 s, (30, 20)
     en 20,13 → 20,00 ± 0,03).
- ~~Repetibilidad de 30 ciclos~~ (05/11, hecho: `repetibilidad_20261105_201209`, RP 0,18 · 0,05 · 0,12°, ±0,2° el
     97 %).
- 6. ~~Joystick con `joystick.py --placa 20`~~ (10/11, usado para medir la franja).
- 7. ~~Lista fija con el firmware final~~ (10/11: `h "mv 20 20 6" "mv 40 30 14" "mv 3 20 5"`, sin cortes).
