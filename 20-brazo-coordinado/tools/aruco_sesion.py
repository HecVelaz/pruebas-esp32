"""Sesión de fotos del ArUco de la pinza (22/12, de la del 2/12). Corre en la Pi con la visión prendida y SIN usar el brazo
desde la app. Manda los mv de pasos_aruco.json a media velocidad, espera "Llegó" y 1,2 s quieto, y guarda las esquinas
(promedio de varias imágenes) en ~/fotos_aruco/sesion_<fecha>/poses.csv. Cualquier corte: "s" y termina donde está.
  python3 aruco_sesion.py foto               una imagen de cada cámara, sin mover
  python3 aruco_sesion.py pasos_aruco.json [N]   el recorrido (desde la foto N, con el brazo donde quedó en la N-1)"""
import csv, json, os, re, sys, time
import cv2, numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String

ANG = re.compile(r'q=(-?[\d.]+),(-?[\d.]+),(-?[\d.]+);e=(\d),(\d),(\d);c=(\d+)')
REPOSO, N_IMG = (3., 5.7, 63.4), 6
DIC = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
PAR = cv2.aruco.DetectorParameters_create() if hasattr(cv2.aruco, 'DetectorParameters_create') else cv2.aruco.DetectorParameters()
PAR.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX


def gris(m):
    canales = m.step // m.width
    a = np.frombuffer(m.data, np.uint8).reshape(m.height, -1)[:, :m.width * canales].reshape(m.height, m.width, canales)
    if canales == 1:
        return a[:, :, 0]
    cod = {'bgra8': cv2.COLOR_BGRA2GRAY, 'rgba8': cv2.COLOR_RGBA2GRAY, 'bgr8': cv2.COLOR_BGR2GRAY, 'rgb8': cv2.COLOR_RGB2GRAY}
    return cv2.cvtColor(a, cod[m.encoding])


class Sesion(Node):
    def __init__(self):
        super().__init__('aruco_sesion')
        self.pub = self.create_publisher(String, '/brazo/comando', 1)
        self.estado, self.t_estado, self.resp, self.img = None, 0., [], {'left': [], 'right': []}
        self.create_subscription(String, '/brazo/estado', self.al_estado, 10)
        self.create_subscription(String, '/brazo/respuesta', lambda m: self.resp.append(m.data), 50)
        for l in self.img:
            self.create_subscription(Image, f'/{l}/image_raw', lambda m, l=l: self.img[l].append(m), qos_profile_sensor_data)

    def al_estado(self, m):
        self.estado, self.t_estado = m.data, time.time()

    def girar(self, s):
        fin = time.time() + s
        while time.time() < fin:
            rclpy.spin_once(self, timeout_sec=.05)

    def mandar(self, t):
        self.pub.publish(String(data=t)); print('  <<', t, flush=True)

    def q(self):
        m = ANG.search(self.estado or '')
        if m is None or m.group(7) != '111' or time.time() - self.t_estado > 1.5:
            raise RuntimeError(f'brazo sin datos recientes o sin ceros: {self.estado}')
        return [float(m.group(i)) for i in (1, 2, 3)]

    def ir(self, o):
        self.resp.clear(); self.mandar('mv ' + ' '.join(f'{v:.2f}' for v in o))
        fin = time.time() + 45
        while time.time() < fin:
            self.girar(.1); self.q()
            lista, self.resp[:] = list(self.resp), []
            for r in lista:
                if 'no quedan firmes' in r:   # llegó pero oscila décimas: queda sostenido; la foto exige que esté quieto
                    self.girar(1.); d = max(abs(x - y) for x, y in zip(self.q(), o))
                    if d > 5.:   # 22/12 (usuario): hasta 5° de lo pedido sirve, se usa el ángulo medido
                        raise RuntimeError(f'quedó a {d:.1f}° de {o}')
                    print(f'  no quedó firme, a {d:.1f}°: sigo', flush=True); return
                if re.search(r'CORTAD|ERROR|Fuera|rechaz|Sobre la caja|sin cero|solo con el brazo|>> (CAJA|FRANJA|PLEGADO)', r):
                    raise RuntimeError(r)
                if 'Llegó' in r or 'LLEGO' in r:
                    return
        raise RuntimeError(f'no llegó a {o}')

    def fotos(self, base, n=N_IMG):
        for l in self.img:
            self.img[l].clear()
        fin = time.time() + 6
        while time.time() < fin and min(map(len, self.img.values())) < n:
            self.girar(.05)
        out = {}
        for l, ms in self.img.items():
            if not ms:
                print(f'  sin imágenes de {l}'); continue
            vis = {}
            for m in ms[:n]:
                g = gris(m); c, ids, _ = cv2.aruco.detectMarkers(g, DIC, parameters=PAR)
                for i, cc in zip([] if ids is None else ids.ravel(), c):
                    vis.setdefault(int(i), []).append(cc[0])
            cv2.imwrite(f'{base}_{l}.png', g)
            out[l] = {i: (np.mean(v, 0), float(np.std(v, 0).max()), len(v)) for i, v in vis.items()}
        return out


def main():
    rclpy.init(); n = Sesion(); solo_foto = sys.argv[1] == 'foto'
    out = os.path.expanduser(time.strftime('~/fotos_aruco/sesion_%Y%m%d_%H%M%S')); os.makedirs(out); print(out)
    n.girar(3)
    ver = lambda v: {l: {i: f'{np.linalg.norm(e[0] - e[1]):.0f} px, tiembla {s:.2f}, {c}x' for i, (e, s, c) in d.items()} for l, d in v.items()}
    if solo_foto:
        print(n.estado, ver(n.fotos(f'{out}/foto'))); return
    pasos = json.load(open(sys.argv[1])); movio = False
    desde = int(sys.argv[2]) - 1 if len(sys.argv) > 2 else 0
    inicio = pasos[desde - 1]['q'] if desde else REPOSO; pasos = pasos[desde:]
    f = open(f'{out}/poses.csv', 'w', newline=''); w = csv.writer(f)
    w.writerow(['pose', 'q1', 'q2', 'q3', 'lado', 'id', 'esquinas_px'])
    try:
        if max(abs(a - b) for a, b in zip(n.q(), inicio)) > 3:
            raise RuntimeError(f'el brazo no está en {inicio}: {n.q()}')
        if not all(n.fotos(f'{out}/inicio').get(l) is not None for l in ('left', 'right')):
            raise RuntimeError('faltan imágenes de las cámaras')
        movio = True; n.mandar('vel 0.5 4 0.5'); n.girar(.3)
        for paso in pasos:
            for o in paso['mv']:
                n.ir(o)
            if not paso['foto']:
                continue
            n.girar(1.2); a = n.q(); v = n.fotos(f"{out}/{paso['foto']}"); b = n.q()
            if max(abs(x - y) for x, y in zip(a, b)) > .15:
                print('  se movió durante la foto: no la uso'); continue
            for l, d in v.items():
                for i, (e, _, _) in d.items():
                    w.writerow([paso['foto'], *b, l, i, json.dumps(np.round(e, 3).tolist())])
            f.flush(); print(paso['foto'], b, ver(v), flush=True)
        print('TERMINADO')
    except (RuntimeError, KeyboardInterrupt) as e:
        if movio:
            n.mandar('s')
        print('CORTADO:', e, flush=True)
    finally:
        if movio:
            n.mandar('vel 1 4 0.5'); n.girar(.3)
        f.close()


main()
