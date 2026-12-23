"""Calibra a la vez la geometría del brazo y la posición de las cámaras con el ArUco 11 de la pinza (22/12).
La marca va en la pieza de la muñeca que queda horizontal (antes del giro): respecto de la muñeca está siempre a
(adelante, izquierda, arriba) fijos, girados con J1.
Incógnitas: cámara izquierda -> brazo (6), cero del brazo y del antebrazo (2), escala de J1 (1), marca adelante e
izquierda y su orientación (5), y el giro de la cámara derecha respecto de su calibración (3; 22/12: el soporte se
había corrido 3,5 px desde el 21/12). Y cuánto giran el
brazo y el antebrazo por grado de encoder (2: sin ellos 1,7 px, con ellos 0,5; más parámetros no mejoran). Fijos: L2, L3, cero de J1 (solo cambia el marco) y la altura de la marca (ídem).
  python3 aruco_ajuste.py <sesion/poses.csv> <carpeta de calibración left/right.yaml>
  python3 aruco_ajuste.py prueba      datos simulados con ruido: tiene que recuperar los valores"""
import csv, json, math, sys
import numpy as np
from scipy.optimize import least_squares
import cinematica as k

LADO, L3 = 33.6, 328.0
ARRIBA = 19.0    # mm sobre la muñeca (calibre, 2/12)
ESQ = np.array([[-1, 1, 0], [1, 1, 0], [1, -1, 0], [-1, -1, 0]], float) * LADO / 2
NOMBRES = ['rx', 'ry', 'rz', 'tx', 'ty', 'tz', 'a2', 'a3', 's1', 'adel', 'izq', 'mx', 'my', 'mz', 'dx', 'dy', 'dz', 'p2', 'p3']


def rod(v):
    a = np.linalg.norm(v)
    if a < 1e-12:
        return np.eye(3)
    x, y, z = v / a
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def leer_calib(carpeta):
    import yaml
    c = {s: yaml.safe_load(open(f'{carpeta}/{s}.yaml')) for s in ('left', 'right')}
    m = lambda s, n, f: np.array(c[s][n]['data'], float).reshape(f)
    return {s: dict(K=m(s, 'camera_matrix', (3, 3)), D=m(s, 'distortion_coefficients', -1),
                    R=m(s, 'rectification_matrix', (3, 3)), P=m(s, 'projection_matrix', (3, 4))) for s in c}


def marca_robot(p, q):
    """Esquinas de la marca en el marco del brazo (mm)."""
    a1 = math.radians((q[0] - k.Q1_CERO_REAL) * p[8])
    a2, a3 = math.radians(p[6] - q[1] * p[17]), math.radians(p[7] - q[2] * p[18] + k.a3_plegado(q[2]))
    r = k.L2 * math.cos(a2) + L3 * math.cos(a3) + p[9]
    z = k.H_HOMBRO + k.L2 * math.sin(a2) + L3 * math.sin(a3) + ARRIBA
    ad = np.array([-math.cos(a1), math.sin(a1), 0.])           # adelante de la pinza
    iz = np.array([-math.sin(a1), -math.cos(a1), 0.])          # su izquierda
    T = np.column_stack([-iz, [0, 0, 1.], -ad])                # marca: x a la derecha, y arriba, z hacia J1
    return ad * r + iz * p[10] + np.array([0, 0, z]) + (T @ rod(p[11:14]) @ ESQ.T).T


def proyectar(p, q, P, robot=None):
    X = marca_robot(p, q) if robot is None else robot
    c = (X - p[3:6]) @ rod(p[:3])                              # marco de la cámara izquierda rectificada (mm)
    B = -P[0, 3] / P[0, 0] * 1000                              # P está en metros; 0 en la izquierda
    c = c - [B, 0, 0]
    if B:
        c = c @ rod(p[14:17]).T
    h = c @ P[:, :3].T
    return h[:, :2] / h[:, 2:]


def corregir_derecha(e, p, P):
    """Puntos rectificados de la derecha sin el giro ajustado (para triangular)."""
    K = P['right'][:, :3]
    h = np.column_stack([e, np.ones(len(e))]) @ np.linalg.inv(K).T @ rod(p[14:17]) @ K.T
    return h[:, :2] / h[:, 2:]


def residuos(p, obs, P):
    return np.concatenate([(proyectar(p, q, P[l]) - e).ravel() for q, l, e in obs])


def inicial(obs):
    """Cámara a la derecha y adelante de J1, mirando a la izquierda (las imágenes rectificadas pueden venir giradas)."""
    out = []
    for giro in (0, 180):
        z = np.array([-1., 0, -.1]); z /= np.linalg.norm(z)
        x = np.array([0, 1., 0]) * (1 if giro == 0 else -1); y = np.cross(z, x)
        R = np.column_stack([x, y / np.linalg.norm(y), z])
        ang = math.acos(np.clip((np.trace(R) - 1) / 2, -1, 1))
        w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
        if math.pi - ang < 1e-3 or np.linalg.norm(w) < 1e-6:
            v, V = np.linalg.eigh(R + R.T); v = V[:, -1] * ang
        else:
            v = w / np.linalg.norm(w) * ang
        out.append(np.r_[v, 300., 240., 550., 80.03, 3.03, k.Q1_ESCALA_REAL, 0., -110., 0, 0, 0, 0, 0, 0, 1., 1.])
    return out


def ajustar(obs, P, desde=None):
    esc = np.r_[[.1] * 3, [50.] * 3, 3., 3., .03, 20., 20., [.1] * 3, [.01] * 3, .03, .03]
    mejor = None
    for p0 in inicial(obs) if desde is None else [desde]:
        s = least_squares(residuos, p0, args=(obs, P), x_scale=esc, max_nfev=40)
        if mejor is None or s.cost < mejor.cost:
            mejor = s
    mejor = least_squares(residuos, mejor.x, args=(obs, P), x_scale=esc, loss='huber', f_scale=1.5, max_nfev=60)
    J = mejor.jac; r = residuos(mejor.x, obs, P)
    s2 = float(r @ r) / max(1, len(r) - len(mejor.x))
    return mejor.x, np.sqrt(np.diag(np.linalg.pinv(J.T @ J)) * s2), r


def triangular(el, er, P):
    B = -P['right'][0, 3] / P['right'][0, 0] * 1000
    f, cx, cy = P['left'][0, 0], P['left'][0, 2], P['left'][1, 2]
    z = f * B / ((el[:, 0] - er[:, 0]) - (cx - P['right'][0, 2]))
    return np.column_stack([(el[:, 0] - cx) * z / f, (el[:, 1] - cy) * z / f, z])


def informar(p, e, r, obs, P):
    for n, v, s in zip(NOMBRES, p, e):
        print(f'  {n:5s} {v:9.3f} ± {s:.3f}')
    print(f'reproyección: rms {math.sqrt(np.mean(r ** 2)):.2f} px, máxima {np.abs(r).max():.1f} px')
    por = {}
    for q, l, ee in obs:
        por.setdefault(tuple(q), {})[l] = ee
    err = []
    for q, d in por.items():
        if len(d) == 2:
            c = triangular(d['left'], corregir_derecha(d['right'], p, P), P)
            rob = c @ rod(p[:3]).T + p[3:6]
            dif = rob.mean(0) - marca_robot(p, q).mean(0)
            lado = np.mean([np.linalg.norm(c[i] - c[(i + 1) % 4]) for i in range(4)])
            err.append(np.r_[dif, lado]); print(f'  q {[round(v, 1) for v in q]}: error x {dif[0]:+.0f} y {dif[1]:+.0f} z {dif[2]:+.0f} mm; lado {lado:.1f}')
    if err:
        err = np.array(err); d = np.linalg.norm(err[:, :3], axis=1)
        print(f'marca, estéreo contra brazo: rms {math.sqrt(np.mean(d ** 2)):.1f} mm, peor {d.max():.1f} mm; lado {err[:, 3].mean():.1f} ± {err[:, 3].std():.1f} (real {LADO})')


def dejando_afuera(obs, P, p0):
    """Error (px) de cada grupo de poses con el ajuste hecho sin ellas."""
    qs = sorted({tuple(q) for q, _, _ in obs}); out = []
    for i in range(9):
        fuera = set(qs[i::9])
        p, _, _ = ajustar([o for o in obs if tuple(o[0]) not in fuera], P, p0)
        out.append(math.sqrt(np.mean(residuos(p, [o for o in obs if tuple(o[0]) in fuera], P) ** 2)))
    print('dejando grupos de 3 poses afuera: ' + ' '.join(f'{v:.1f}' for v in out) + f' px (media {np.mean(out):.1f})')


def leer_obs(ruta, cal):
    import cv2
    obs = []
    for f in csv.DictReader(open(ruta)):
        if f['id'] != '11':
            continue
        c, l = cal[f['lado']], f['lado']
        e = cv2.undistortPoints(np.array(json.loads(f['esquinas_px'])).reshape(-1, 1, 2), c['K'], c['D'], R=c['R'], P=c['P'])
        obs.append(([float(f[n]) for n in ('q1', 'q2', 'q3')], l, e.reshape(-1, 2)))
    return obs


def prueba():
    rng = np.random.default_rng(2)
    f = 672.; P = {'left': np.array([[f, 0, 320, 0], [0, f, 240, 0], [0, 0, 1, 0.]])}
    P['right'] = P['left'].copy(); P['right'][0, 3] = -f * .1
    real = inicial(None)[1] + np.r_[.05, -.04, .06, 25, -30, 20, 2.5, -4, .04, 12, 6, .03, -.02, .04, .005, -.002, .003, .05, -.03]
    obs = []
    for q1 in (8, 22, 36, 50):
        for q2, q3 in ((8, 60), (15, 45), (20, 70), (28, 45), (35, 60)):
            for l in P:
                obs.append(([q1, q2, q3], l, proyectar(real, [q1, q2, q3], P[l]) + rng.normal(0, .3, (4, 2))))
    p, e, r = ajustar(obs, P)
    peor = max(np.linalg.norm((marca_robot(p, q).mean(0) - p[3:6]) @ rod(p[:3]) - (marca_robot(real, q).mean(0) - real[3:6]) @ rod(real[:3]))
               for q, _, _ in obs)
    informar(p, e, r, obs[:2], P)
    print(f'peor error de la marca en el marco de la cámara: {peor:.1f} mm; ceros: {p[6] - real[6]:+.2f}° {p[7] - real[7]:+.2f}°; J1 {p[8] - real[8]:+.4f}')
    assert peor < 5 and abs(p[6] - real[6]) < 1 and abs(p[7] - real[7]) < 1 and abs(p[8] - real[8]) < .02
    print('prueba OK')


if __name__ == '__main__':
    if sys.argv[1:] == ['prueba']:
        prueba()
    else:
        cal = leer_calib(sys.argv[2]); P = {s: c['P'] for s, c in cal.items()}
        obs = leer_obs(sys.argv[1], cal)
        print(f'{len(obs)} vistas de {len({tuple(o[0]) for o in obs})} poses')
        p, e, r = ajustar(obs, P); informar(p, e, r, obs, P); dejando_afuera(obs, P, p)
        json.dump(dict(zip(NOMBRES, map(float, p))), open(sys.argv[1].replace('poses.csv', 'ajuste.json'), 'w'), indent=1)
