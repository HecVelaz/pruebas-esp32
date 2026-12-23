"""23/12: compara la prealimentación de J3 en vivo ("ff 3 ...", se pierde al reiniciar), sin flashear. Copia de probar_ff_j2.py:
desde el reposo mueve SOLO J3 (J1 y J2 piden su ángulo de reposo) a media velocidad con cada juego de valores; mide cuánto
tarda en despegar, el pico y cuánto se pasa. En J3, + baja el codo (a favor del peso) y - lo sube.
Con --mover; sin eso solo muestra lo que haría. Cualquier corte (o Ctrl+C): "s", vuelve al ff de config.h y termina.

Distinto del de J2: Ctrl+C no apaga rclpy antes de mandar el "s"; exige la confirmación de la placa a cada "ff"; corta si
/brazo/estado deja de llegar, o si J1 o J2 se corren más de CORRIDA_MAX (con J2 baja, J3 la arrastró otras veces). /brazo/estado va a 10 Hz: diferencias de despegue de ~0,1 s no dicen nada."""
import math, re, sys, time
import cinematica as c
JUEGOS = [(20, 10, 40, 30), (20, 10, 46, 30), (20, 10, 46, 36)]   # desp+, marcha+ (bajar), desp-, marcha- (subir); el 1.º, config.h
REPOSO = (3., 5.7, 63.4)
POSES = [(3., 5.7, q3) for q3 in (45., 25., 45., 25.)] + [REPOSO]   # sube 3 veces (dos iguales) y baja 2
APROX = 2.        # APROX_GRADOS de J3: "mv" baja de más estos grados a propósito y llega desde abajo
MARGEN = 10.      # ° a cada borde que exige este script (el firmware pide 1 a la franja y 3 a los límites)
TOPE_MV = 30.     # s
CORRIDA_MAX = .5  # ° que se pueden correr J1 o J2 desde donde estaban al empezar (el firmware recién corta a los 5)
TOL_QUIETA = .3   # tolPos de J1 y J2: más lejos que esto de su ángulo, el "mv" las movería también a ellas
def bordes(q2):   # (mínimo, máximo) de J3 con J2 en q2, sin margen: límites propios y las tablas de config.h
    return max(0., q2 + c.Q3_MENOS_Q2_MIN, c.q3_min_tabla(q2)), min(125., c.q3_max_franja(q2))
print('juegos (desp+ marcha+ desp- marcha-):', *JUEGOS, sep='\n  ')
print('poses (J1, J2, J3), con J3 hasta %g° más abajo por la aproximación:' % APROX)
for o in POSES:
    lo, hi = bordes(o[1]); aire = min(o[2] - APROX - lo, hi - o[2]); mal = c.problemas(*o) + c.problemas(o[0], o[1], o[2] - APROX)
    p = c.directa(*o)[0]
    print('  %s: J3 entre %.1f y %.1f, aire %.1f°; punta a %.0f mm de J1 y %.0f sobre la tapa %s' % (o, lo, hi, aire, math.hypot(p[0], p[1]), p[2], mal or ''))
    if mal or aire < MARGEN: sys.exit(f'pose sin margen: {o}')
if '--mover' not in sys.argv: sys.exit('sin --mover: no se movió nada')

import rclpy
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import String
rclpy.init(signal_handler_options=SignalHandlerOptions.NO); n = rclpy.create_node('probar_ff_j3'); est, resp = [], []
def al_estado(m):
    g = re.search(r'q=([-\d.]+),([-\d.]+),([-\d.]+);.*;c=(\d+)', m.data)
    if g: est.append((time.time(), *[float(g.group(i)) for i in (1, 2, 3)], g.group(4)))
n.create_subscription(String, '/brazo/estado', al_estado, 50)
n.create_subscription(String, '/brazo/respuesta', lambda m: resp.append(m.data), 50)
pub = n.create_publisher(String, '/brazo/comando', 1)
base = None   # J1 y J2 al empezar la prueba
def corridas(desde=0): return [max((x[k] - base[k - 1] for x in est[desde:]), key=abs, default=0.) for k in (1, 2)]
def vigilar(desde):
    m = corridas(desde)
    if max(map(abs, m)) > CORRIDA_MAX: raise RuntimeError('J1 se corrió %+.2f° y J2 %+.2f° (tope %.1f°), con J3 en %.1f°' % (*m, CORRIDA_MAX, est[-1][3]))
def girar(s):
    f = time.time() + s
    while time.time() < f: rclpy.spin_once(n, timeout_sec=.02)
def mandar(t): pub.publish(String(data=t)); girar(.25)
def poner_ff(ff):
    esperado = 'J3 feedforward: despegue %+.1f / -%.1f %%, marcha %+.1f / -%.1f %%' % (ff[0], ff[2], ff[1], ff[3])
    resp.clear(); mandar('ff 3 %g %g %g %g' % ff); f = time.time() + 2
    while not any(esperado in r for r in resp):
        if time.time() > f: raise RuntimeError(f'la placa no confirmó "ff 3 {ff}": {resp}')
        girar(.05)
    print('ff', ff, 'confirmado', flush=True)
def mv(o):
    girar(.5); resp.clear(); q0 = est[-1][3]; t0 = time.time(); i0 = len(est); mandar('mv %.2f %.2f %.2f' % o)
    while not any('Llegó' in r for r in resp):
        girar(.05); vigilar(i_base)
        malo = [r for r in resp if re.search(r'CORTAD|ERROR|[Ff]uera|rechaz|Sobre la caja|sin cero|FRANJA', r)]
        if malo: raise RuntimeError(malo[0])
        if time.time() - est[-1][0] > 1.5: raise RuntimeError('/brazo/estado dejó de llegar')
        if time.time() - t0 > TOPE_MV: raise RuntimeError(f'sin llegar en {TOPE_MV:.0f} s')
    vigilar(i_base); d = est[i0:]; sg = 1 if o[2] > q0 else -1
    desp = next((x[0] - t0 for x in d if abs(x[3] - q0) > .3), float('nan'))
    vel = [abs(b[3] - a[3]) / max(b[0] - a[0], .05) for a, b in zip(d, d[1:])]
    pasa = max(sg * (x[3] - o[2]) for x in d)
    real = f' ({pasa - APROX:+.2f} sin la aproximación)' if sg < 0 else ''
    quietas = corridas(i0)
    return (f'{"baja" if sg > 0 else "sube"} {q0:5.1f}->{o[2]:4.1f}: despega {desp:.2f} s, pico {max(vel):4.1f} °/s, pasa {pasa:+.2f}°{real}, '
            f'total {time.time() - t0:.1f} s; J1 y J2 se corrieron {quietas[0]:+.2f} y {quietas[1]:+.2f}°')
girar(3)
if not est or time.time() - est[-1][0] > 1 or est[-1][4] != '111' or max(abs(a - b) for a, b in zip(est[-1][1:4], REPOSO)) > 1:
    sys.exit(f'el brazo no está en reposo y con cero: {est[-1:]}')
base, i_base = est[-1][1:3], len(est)
if max(abs(a - b) for a, b in zip(base, REPOSO)) > TOL_QUIETA:
    sys.exit(f'J1 y J2 en {base}, a más de {TOL_QUIETA}° del reposo {REPOSO[:2]}: el mv las movería. Primero "mv 3 5.7 63.4"')
bien = False
try:
    mandar('vel 0.5 4 0.5')
    for ff in JUEGOS:
        poner_ff(ff)
        for o in POSES: print('  ', mv(o), flush=True)
    bien = True
except (Exception, KeyboardInterrupt) as e:
    mandar('s'); print('CORTADO:', repr(e), flush=True); girar(1)
    print('  máximo que se corrieron desde el comienzo: J1 %+.2f°, J2 %+.2f°; ahora J1 %.2f, J2 %.2f, J3 %.2f' % (*corridas(i_base), *est[-1][1:4]), flush=True)
finally:
    mandar('vel 1 4 0.5')
    try: poner_ff(JUEGOS[0])
    except RuntimeError as e: print('OJO, el ff del config NO quedó confirmado:', e, flush=True); bien = False
print('TERMINADO, en reposo' if bien else 'El brazo quedó sosteniendo donde estaba')
sys.exit(0 if bien else 1)
