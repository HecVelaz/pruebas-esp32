"""Ajuste fino con la app (2/12; 3/12: CSV por sesión, error de cada punto, comparación): el usuario centra la pinza
en el limón con el joystick y se guarda lo mismo que guardaba "ajustar" de punta.py (limón medido sin ajuste fino y
punta real por los encoders).
  limon      : mide el limón (con el brazo fuera de la vista) y dice dónde está (distancia, altura, ángulo)
  pinza      : guarda los ángulos del brazo (la pinza centrada en el limón)   -> en cualquier orden; con los dos, un punto
  fin        : ajusta solo con los puntos de esta sesión; deja el resultado en /tmp/ajuste_agarre_app.json (NO toca
               ajuste_agarre.json) y lo compara con el vigente
  borrar N   : saca el punto N del CSV (lo pasa a <csv>.descartados)   ·   ver: muestra los puntos
CSV: resultados/ajuste_app_<AJUSTE_SESION, por defecto la fecha de hoy>.csv. No empieza con "ajuste_2": "ajuste fin"
de punta.py no lo mezcla con los de antes."""
import json, math, os, sys, time, tempfile, pathlib
modo = sys.argv[1] if len(sys.argv) > 1 else 'ver'
arg = sys.argv[2] if len(sys.argv) > 2 else None
sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.expanduser('~/scripts/20-brazo-coordinado/tools'))
import numpy as np
import punta as p, cinematica as k
CSV = p.RES / f"ajuste_app_{os.environ.get('AJUSTE_SESION', time.strftime('%Y%m%d'))}.csv"
PEND = os.path.expanduser('~/fotos_aruco/ajuste_app_pendiente.json')
CAB = 'hora,bx,by,bz,mx,my,mz,cara_x,cara_y,cara_z,h_mm,adelante_mm,izquierda_mm,arriba_mm\n'
RARO_MM = 25.0
d = json.load(open(PEND)) if os.path.exists(PEND) else {}


def filas():
    if not CSV.exists():
        return []
    return [[float(x) for x in l.split(',')[1:]] for l in CSV.read_text().splitlines()[1:] if l.strip()]


def donde(base, h):
    return f'{math.hypot(base[0], base[1]) / 10:.1f} cm de J1, {h / 10:.1f} cm del piso, {math.degrees(math.atan2(base[1], -base[0])):.0f}°'


if modo == 'pinza':
    import rclpy
    from std_msgs.msg import String
    rclpy.init(); n = rclpy.create_node('ajuste_app'); est = [None]
    n.create_subscription(String, '/brazo/estado', lambda m: est.__setitem__(0, m.data), 10)
    fin = time.time() + 10
    while time.time() < fin and est[0] is None:
        rclpy.spin_once(n, timeout_sec=.1)
    if est[0] is None:
        sys.exit('sin /brazo/estado')
    d['q'] = [float(v) for v in est[0].split('q=')[1].split(';')[0].split(',')]
    print(f'pinza: q {d["q"]} (punta a {math.hypot(*k.directa(*d["q"])[0][:2]) / 10:.0f} cm de J1)')
elif modo == 'limon':
    grupos, _ = p.Vision().medir_todos(6.0)
    if not grupos:
        sys.exit('no veo limones (¿visión prendida? ¿brazo fuera de la vista?)')
    cara, nn, disp = grupos[0]
    d['limon'] = [[float(x) for x in cara], nn, float(disp)]
    p.limon_de_cara(p.cargar_tf_agarre(), cara, nn, disp, usar_ajuste=False)
    print(f'limón: {nn} posiciones, dispersión {disp:.1f} mm' + (f' ({len(grupos)} limones: tomo el primero)' if len(grupos) > 1 else ''))
    print(f'  está a {donde(p.ULTIMA["base"], p.ULTIMA["h"])}')
    print(f'  visión: centro a {(np.linalg.norm(cara) + p.RADIO_LIMON) / 10:.1f} cm del ojo izquierdo, '
          f'{p.ULTIMA["h"] / 10:.1f} cm del piso (comparalos con lo medido a mano)')
elif modo == 'borrar':
    ls = CSV.read_text().splitlines()
    i = int(arg)
    with open(str(CSV) + '.descartados', 'a') as f:
        f.write(ls[i] + '\n')
    CSV.write_text('\n'.join(ls[:i] + ls[i + 1:]) + '\n')
    print(f'punto {i} sacado: {ls[i]}')
elif modo == 'fin':
    a = np.array(filas())
    viejo = json.loads(p.AJUSTE_JSON.read_text())
    with tempfile.TemporaryDirectory() as t:
        (pathlib.Path(t) / 'ajuste_2app.csv').write_text(CSV.read_text())
        p.RES, p.AJUSTE_JSON = pathlib.Path(t), pathlib.Path('/tmp/ajuste_agarre_app.json')
        p.ajuste_fin()
    nuevo = json.loads(open('/tmp/ajuste_agarre_app.json').read())
    print(json.dumps(nuevo['coef']))
    dirs = ('adelante', 'izquierda', 'arriba')
    def corr(coef, f):
        return np.array([np.dot(coef[e], p.rasgos(f[6:9], f[9], len(coef[e]))) for e in dirs])
    res = np.array([corr(nuevo['coef'], f) - f[10:13] for f in a])
    print('\nerror de cada punto con el ajuste nuevo (ajuste - medido; adelante, izquierda, arriba, cm):')
    for i, (f, r) in enumerate(zip(a, res), 1):
        m = '   <-- raro' if np.max(np.abs(r)) > RARO_MM else ''
        print(f'  {i:2d}  {donde(f[0:3], f[9])}:  {r[0] / 10:+.1f} {r[1] / 10:+.1f} {r[2] / 10:+.1f}{m}')
    print(f'error típico (RMS): adelante ±{np.sqrt(np.mean(res[:, 0] ** 2)) / 10:.1f}, izquierda '
          f'±{np.sqrt(np.mean(res[:, 1] ** 2)) / 10:.1f}, arriba ±{np.sqrt(np.mean(res[:, 2] ** 2)) / 10:.1f} cm')
    dv = np.array([corr(nuevo['coef'], f) - corr(viejo['coef'], f) for f in a])
    print(f'\nnuevo - vigente ({viejo["fecha"]}, {viejo["n"]} puntos), promedio en estos puntos: adelante '
          f'{dv[:, 0].mean() / 10:+.1f}, izquierda {dv[:, 1].mean() / 10:+.1f}, arriba {dv[:, 2].mean() / 10:+.1f} cm '
          f'(rango adelante {dv[:, 0].min() / 10:+.1f}..{dv[:, 0].max() / 10:+.1f})')
    print('Para aplicarlo: cp /tmp/ajuste_agarre_app.json ~/scripts/20-brazo-coordinado/resultados/ajuste_agarre.json')

if 'q' in d and 'limon' in d:
    tf = p.cargar_tf_agarre(); p.cargar_ajuste()
    cara, nn, disp = d['limon']
    pedido = np.array(p.limon_de_cara(tf, cara, nn, disp, usar_ajuste=True), float)   # lo que pide hoy el puente
    base, h = np.array(p.ULTIMA['base']), p.ULTIMA['h']
    meta = np.array(k.directa(*d['q'])[0])
    r = math.hypot(*base[:2]); u = np.array([base[0] / r, base[1] / r, 0]); izq = np.array([-u[1], u[0], 0])
    dd, dp = meta - base, meta - pedido
    fila = (time.strftime('%H:%M:%S'), *[round(v, 1) for v in base], *[round(v, 1) for v in meta],
            *[round(v, 1) for v in cara], round(h, 1), round(float(dd @ u), 1), round(float(dd @ izq), 1),
            round(float(dd[2]) * p.ALT_B, 1))
    antes = filas()
    nuevo_csv = not CSV.exists()
    with open(CSV, 'a') as f:
        f.write(CAB if nuevo_csv else '')
        f.write(','.join(map(str, fila)) + '\n')
    n = len(antes) + 1
    v = np.array(fila[-3:], float)
    print(f'punto {n}: limón a {donde(base, h)}; la pinza centrada: adelante {v[0] / 10:+.1f}, izquierda '
          f'{v[1] / 10:+.1f}, arriba {v[2] / 10:+.1f} cm (respecto del ajuste vigente: {dp @ u / 10:+.1f}, '
          f'{dp @ izq / 10:+.1f}, {dp[2] * p.ALT_B / 10:+.1f})')
    if len(antes) >= 2:
        prev = np.array(antes)[:, 10:13]
        e = v - prev.mean(axis=0)
        raro = np.abs(e) > RARO_MM
        print(f'  respecto del promedio de los {len(antes)} anteriores: adelante {e[0] / 10:+.1f}, izquierda '
              f'{e[1] / 10:+.1f}, arriba {e[2] / 10:+.1f} cm (dispersión de los anteriores ±'
              f'{prev.std(axis=0)[0] / 10:.1f} / ±{prev.std(axis=0)[1] / 10:.1f} / ±{prev.std(axis=0)[2] / 10:.1f})'
              + ('   <-- RARO (> 2,5 cm): repetirlo' if raro.any() else '   ok'))
    d = {}
json.dump(d, open(PEND, 'w'))
if modo == 'ver' and CSV.exists():
    for i, f in enumerate(filas(), 1):
        print(f'{i:2d}  {donde(f[0:3], f[9])}:  adelante {f[10] / 10:+.1f}, izquierda {f[11] / 10:+.1f}, arriba {f[12] / 10:+.1f} cm')
