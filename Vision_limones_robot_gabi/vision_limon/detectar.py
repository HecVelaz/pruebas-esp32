"""Detector de limones (YOLO26n ajustado). Una sola clase: limon.

Uso:
  python detectar.py ejemplos/                 # carpeta o imagen
  python detectar.py 0                         # camara 0 (ventana en vivo, q para salir)
  python detectar.py foto.jpg --modelo modelos/limon_optimizado_ncnn_model
  python detectar.py ejemplos/ --guardar salida   # guarda imagenes con las cajas

Por cada limon imprime: centro (x, y) y tamano (ancho, alto) en PIXELES de la imagen
original, y la confianza. El centro sirve de entrada para la localizacion 3D.
"""
import argparse
import sys
import time
from pathlib import Path

from ultralytics import YOLO


def imprimir(nombre, r):
    n = len(r.boxes)
    print(f"{nombre}: {n} limones")
    for (xc, yc, w, h), c in zip(r.boxes.xywh.tolist(), r.boxes.conf.tolist()):
        print(f"   centro=({xc:.0f}, {yc:.0f}) px  tamano={w:.0f}x{h:.0f} px  confianza={c:.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fuente", help="imagen, carpeta o indice de camara (0, 1, ...)")
    ap.add_argument("--modelo", default="modelos/limon_optimizado.pt")
    ap.add_argument("--conf", type=float, default=0.40, help="umbral de confianza (0,40 en la evaluacion)")
    ap.add_argument("--imgsz", type=int, default=640, help="lado de entrada (se entreno con 640)")
    ap.add_argument("--guardar", default=None, help="carpeta donde guardar las imagenes con cajas")
    a = ap.parse_args()

    modelo = YOLO(a.modelo, task="detect")
    fuente = int(a.fuente) if a.fuente.isdigit() else a.fuente

    if isinstance(fuente, int):  # camara en vivo
        import cv2
        cap = cv2.VideoCapture(fuente)
        if not cap.isOpened():
            sys.exit(f"No se pudo abrir la camara {fuente}")
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            t = time.time()
            r = modelo.predict(frame, conf=a.conf, imgsz=a.imgsz, verbose=False)[0]
            fps = 1 / (time.time() - t)
            imagen = r.plot()
            cv2.putText(imagen, f"{len(r.boxes)} limones  {fps:.1f} img/s", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
            cv2.imshow("limones (q para salir)", imagen)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        cap.release()
        cv2.destroyAllWindows()
        return

    for r in modelo.predict(fuente, conf=a.conf, imgsz=a.imgsz, stream=True, verbose=False):
        imprimir(Path(r.path).name, r)
        if a.guardar:
            import cv2
            Path(a.guardar).mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(Path(a.guardar) / Path(r.path).name), r.plot())


if __name__ == "__main__":
    main()
