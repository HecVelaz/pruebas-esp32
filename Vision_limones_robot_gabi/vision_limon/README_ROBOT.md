# Visión de limones para el robot (detector YOLO26n)

Detecta limones amarillos en una foto o en la cámara. Devuelve, por cada limón, el centro y el tamaño de la
caja en píxeles y la confianza. **Detecta; no calcula distancia ni posición 3D.**

## Qué trae
| Archivo | Para qué |
|---|---|
| `modelos/limon_optimizado.pt` | **Modelo recomendado.** YOLO26n ajustado con Optuna (mejor época: 56 de 60). |
| `modelos/limon_optimizado_ncnn_model/` | El mismo modelo exportado a NCNN a 640 px, para la Raspberry Pi. |
| `detectar.py` | Script de prueba: imagen, carpeta o cámara en vivo. |
| `ejemplos/` | Dos fotos de prueba. |

## Probarlo (PC o Raspberry Pi)
```bash
pip install -r requirements.txt
python detectar.py ejemplos/                       # imprime centro, tamaño y confianza de cada limón
python detectar.py 0                                # cámara 0 en vivo (q para salir)
python detectar.py ejemplos/ --modelo modelos/limon_optimizado_ncnn_model
```
Mismo `ultralytics==8.4.153` con el que se entrenó, para evitar problemas al cargar el `.pt`.

## Datos del modelo
- Una sola clase: `limon`. Entrada de 640 x 640 px (con ese tamaño se entrenó y se exportó).
- Umbral de confianza de la evaluación: **0,40** (`--conf` en el script).
- Entrenado con 915 fotos públicas (Roboflow) y 30 fotos propias del limonero del laboratorio.
- En 10 fotos propias de test (58 limones, no usadas al entrenar): precisión 0,963, recobrado 0,948,
  mAP50 0,967, mAP50-95 0,729.

## Límites que conviene saber antes de probarlo en el robot
- **No se probó en la Raspberry Pi ni con la cámara del robot.** Se verificó en una PC (CPU) y la versión NCNN
  da los mismos conteos que el `.pt` en las dos fotos de ejemplo. Las velocidades en la Pi hay que medirlas allá.
- El modelo que hoy corre en el robot (v2) usa 480 px. Este está hecho para 640 px: si se baja a 480 hay que
  volver a exportar y evaluar, porque los limones chicos pierden detalle y no se midió ese caso.
- Falla más con limones **chicos** y **oscuros** (recobrado 0,667 y 0,789 en el análisis; pocos casos).
  Cuando se equivoca suele contar un limón de menos.
- La evaluación se hizo con pocas fotos propias; los números son una referencia, no una garantía.

## Re-exportar a otro formato
```bash
yolo export model=modelos/limon_optimizado.pt format=ncnn imgsz=640
```
