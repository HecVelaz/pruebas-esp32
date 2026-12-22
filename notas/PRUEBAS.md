# Pruebas de pruebas-esp32: carpeta por carpeta

Movido desde `CLAUDE.md` el 2026-12-22 para que no se cargue en cada sesión. Al crear una prueba, agregarla acá.

| Carpeta          | Prueba                          |
|------------------|---------------------------------|
| `00-hola-mundo`  | Serial "hola mundo" (verificación de toolchain y flasheo) |
| `01-imu-mpu9250` | IMU MPU-9250 / MPU-6500 por I2C |
| `02-imu-ros2`    | IMU publicado en ROS 2 Jazzy con micro-ROS (`/imu/data_raw`, 50 Hz) |
| `03-hcsr04`      | Los tres HC-SR04 de la base (frente · esq. izq. · esq. der., TRIG 10 · 41 · 42, ECHO 11 · 12 · 13 con divisor) con el driver de la base, en la **S3** |
| `04-gps-up501`   | GPS Fastrax UP501 por UART (NMEA) |
| `05-gps-ros2`    | GPS publicado en ROS 2 Jazzy con micro-ROS (`/gps/fix`, `/gps/status`, 1 Hz) |
| `06-motor-36gp555` | Motor DC 36GP-555 (12 V, 160 rpm, encoder Hall) con driver IBT-2 (BTS7960), lazo abierto |
| `07-motor-rampa-vueltas` | Mismo motor: rampa de PWM 0 → 100 % que termina a N vueltas de salida, para comparar con y sin carga |
| `08-motor-5840-l298n` | Motor 5840-31ZY (sin fin, 12 V, 160 rpm) con L298N y encoder externo de 1000 PPR, en una **ESP32-WROOM-32D**, lazo abierto |
| `10-control-lazo-cerrado` | Lazo cerrado (cascada posición → velocidad) de J1 (36GP-555 + IBT-2) y J2 (5840-31ZY + L298N) del brazo, en la **ESP32-WROOM-32D** con los pines del robot |
| `11-led-rgb-s3` | LED RGB de la S3: ¿GPIO 48 o 38? |
| `12-j1-base` | Prueba definitiva de J1 (base, 36GP-555 + IBT-2) montada, con el conexionado v0.5 del robot (EN común, las tres conectadas), en la WROOM |
| `13-j2-hombro` | Prueba definitiva de J2 (hombro, 36-555 58 rpm + engranajes 15 → 75 + IBT-2), igual que 12 |
| `14-j3-codo` | Prueba definitiva de J3 (codo, 36-555 58 rpm + engranajes 15 → 75 + IBT-2), igual que 12 |
| `15-ibt2-j3-c3` | IBT-2 de J3 (driver 3) con el motor montado, en una **ESP32-C3-MINI-1**: pulsos cortos limitados a ±15° |
| `16-l298n-j3-c3` | Lo mismo que 15 con un **L298N** en lugar del IBT-2 (mismo C3, pines y comandos), para descartar el driver |
| `17-brazo-joystick` | J1, J2 y J3 a la vez con un joystick en el navegador (lazo abierto; `tools/joystick.py` hace de puente serie), en la WROOM |
| `18-finales-de-carrera` | Los tres finales de carrera del brazo (J1 · J2 · J3 en GPIO 32 · 27 · 33): suelto / apretado y rebotes, sin mover motores, en la WROOM |
| `19-j2-j3-conjunto` | Lazo cerrado de J2 y J3 juntas (cuatro barras): una activa con los comandos de 12–14 y la otra sostenida sola en segundo plano, en la WROOM |
| `20-brazo-coordinado` | J1, J2 y J3 con el mismo controlador (`lib/Articulacion`) en un lazo no bloqueante a 100 Hz: homing de las tres, movimientos dentro de la franja; base del test de repetibilidad, en la WROOM |
| `21-servo-mg996r-pinza` | Servo MG996R de la pinza (apertura / cierre del dedo), en una **ESP32 DevKit con CP2102** (`/dev/ttyUSB0`) |
| `22-servo-muneca` | Servo de la muñeca (giro), mismo programa y driver (`ServoPWM`) que 21, señal en GPIO 19, en la misma ESP32 |
| `23-servos-wroom` | Pinza (GPIO 4, comandos y valores de 21) y muñeca (GPIO 14, los de 22) juntas en la **WROOM-32D** del brazo, con los pines del robot |
| `24-bumpers-s3` | Los tres bumpers de la base (frente · izq. · der. en GPIO 14 · 21 · 39): suelto / apretado y rebotes, sin mover la tracción, en la **S3** |
| `25-teleop-pi` | Teleop desde el celular por ROS 2 + micro-ROS en la Pi: tracción (firmware `ros` de la base) y brazo con el control de 20 (env `ros`), pinza y muñeca; página horizontal |
| `26-sim-alcance-arbolito` | Simulación en Python (sin placa) de la estación de trabajo: qué limones del arbolito agarra el brazo (planificador de `20`, cámara, dimensiones del robot) y dónde parar al navegar |
| `27-aruco-arbol` | Marcas ArUco (DICT_4X4_50, IDs 0–3, 15 cm) en las 4 caras de la base del arbolito para encontrarlo en el aula y saber en qué parada está; después, el detector en la Pi |
| `28-corriente-acs712` | Corriente del servo de apertura de la pinza con un ACS712 (30A, OUT por divisor 10 k / 20 k a GPIO 15) para detectar el agarre, en la WROOM |
| `notas/` | Estado, decisiones, pendientes, pines y flujo de trabajo (no es una prueba) |

`12`–`14`: `tools/` es un enlace a `10-control-lazo-cerrado/tools`.
