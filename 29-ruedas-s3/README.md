# 29 · Ruedas de tracción, prueba simple (ESP32-S3)

Mueve las dos ruedas por teclas del monitor serie, sin ROS, para separar una falla del cableado de una del firmware.
**Con las ruedas en el aire.** Teclas y pines en `src/main.cpp`. No tiene corte por atasco; para a los 60 s o con la seta.

Reemplaza el firmware de la base: al terminar, volver a cargar `~/firmware/base_ros_20261121_sin_r` (en la Pi).
Se puede cargar desde la Pi solo en `0x10000` (misma tabla de particiones), con los 12 V apagados y sin el agente.

**Resultado (21/12):** ninguna rueda giraba, ni a 50 %. Era el nodo flojo donde se unen los R_EN / L_EN de los dos IBT-2
(GPIO 38). Arreglado el nodo, funcionó.
