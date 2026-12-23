"""22/12: compara la prealimentación de J2 en vivo ("ff 2 ...", se pierde al reiniciar), sin flashear. Desde el reposo, J2 baja y
sube entre 12 y 32° a media velocidad con cada juego de valores; mide cuánto tarda en despegar, el atraso y cuánto se pasa.
Con --mover; sin eso solo muestra lo que haría. Cualquier corte: "s", vuelve al ff de config.h y termina."""
import re, sys, time
import rclpy
from std_msgs.msg import String
JUEGOS = [(35, 25, 22, 8), (22, 8, 35, 25), (22, 8, 30, 18)]   # desp+, marcha+ (bajar), desp-, marcha- (subir); el 1.º, config.h
POSES = [(6., 12., 62.), (6., 32., 62.), (6., 12., 62.)]
REPOSO = (3., 5.7, 63.4)
if '--mover' not in sys.argv:
    sys.exit(f'juegos {JUEGOS}\nposes {POSES}, vuelve a {REPOSO}')
rclpy.init(); n = rclpy.create_node('probar_ff_j2'); est, resp = [], []
def al_estado(m):
    g = re.search(r'q=([-\d.]+),([-\d.]+),([-\d.]+);.*;c=(\d+)', m.data)
    if g: est.append((time.time(), *[float(g.group(i)) for i in (1, 2, 3)], g.group(4)))
n.create_subscription(String, '/brazo/estado', al_estado, 50)
n.create_subscription(String, '/brazo/respuesta', lambda m: resp.append(m.data), 50)
pub = n.create_publisher(String, '/brazo/comando', 1)
def girar(s):
    f = time.time() + s
    while time.time() < f: rclpy.spin_once(n, timeout_sec=.02)
def mandar(t): pub.publish(String(data=t)); girar(.25)
def mv(o):
    girar(.5); resp.clear(); q0 = est[-1][2]; t0 = time.time(); i0 = len(est); mandar('mv %.2f %.2f %.2f' % o)
    while not any('Llegó' in r for r in resp):
        girar(.05)
        malo = [r for r in resp if re.search(r'CORTAD|ERROR|Fuera|rechaz|Sobre la caja', r)]
        if malo or time.time() - t0 > 30: raise RuntimeError(malo[0] if malo else 'sin llegar en 30 s')
    d = est[i0:]; sg = 1 if o[1] > q0 else -1
    desp = next((x[0] - t0 for x in d if abs(x[2] - q0) > .3), float('nan'))
    vel = [abs(b[2] - a[2]) / max(b[0] - a[0], 1e-3) for a, b in zip(d, d[1:])]
    return f'{"baja" if sg > 0 else "sube"} {q0:5.1f}->{o[1]:4.1f}: despega {desp:.2f} s, pico {max(vel):4.1f} °/s, pasa {max(sg * (x[2] - o[1]) for x in d):+.2f}°, total {time.time() - t0:.1f} s'
girar(3)
if not est or est[-1][4] != '111' or max(abs(a - b) for a, b in zip(est[-1][1:4], REPOSO)) > 3:
    sys.exit(f'el brazo no está en reposo y con cero: {est[-1:]}')
try:
    mandar('vel 0.5 4 0.5')
    for ff in JUEGOS:
        mandar('ff 2 %g %g %g %g' % ff); print('ff', ff, [r[:110] for r in resp if 'ff' in r.lower()][-1:], flush=True)
        for o in POSES: print('  ', mv(o), flush=True)
    mandar('ff 2 %g %g %g %g' % JUEGOS[0]); mv(REPOSO); print('TERMINADO, en reposo')
except (RuntimeError, KeyboardInterrupt) as e:
    mandar('s'); print('CORTADO:', e)
finally:
    mandar('ff 2 %g %g %g %g' % JUEGOS[0]); mandar('vel 1 4 0.5')
