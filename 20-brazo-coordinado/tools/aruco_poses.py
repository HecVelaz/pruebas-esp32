"""Recorrido de poses para calibrar con el ArUco (22/12): solo planifica, no mueve. Escribe pasos_aruco.json con los mv
ya revisados (franja y choques, punta.planear_q) y vuelve al reposo.   python3 aruco_poses.py [salida.json]"""
import json, math, sys
sys_argv, sys.argv = sys.argv, sys.argv[:1]
import punta as p, cinematica as k

J1 = (4., 16., 28., 40.)   # más allá de ~40° la marca se sale de la imagen izquierda
# las 3 del medio, plegadas (22/12: J3 en 75-100 es donde espera frente a un limón bajo; la 1.ª calibración llegaba a 72)
J23 = ((8., 60.), (14., 48.), (22., 38.), (30., 46.), (38., 60.), (36., 84.), (30., 98.), (22., 86.), (27., 72.), (18., 62.))
pasos, s, n = [], p.REPOSO, 0
for i, q1 in enumerate(J1):
    for q23 in (J23 if i % 2 == 0 else J23[::-1]):
        o = (q1, *q23)
        plan, m = p.con_margen(p.MARGEN_SALIDA_CARGA, p.planear_q, s, o)
        P, _ = k.directa(*o)
        r, h = math.hypot(P[0], P[1]), 255 + P[2]
        if plan is None or r > 640:
            print(f'   afuera {o}: {m or f"alcance {r:.0f}"}'); continue
        n += 1; pasos.append({'mv': [list(map(float, x)) for x in plan], 'foto': f'P{n:02d}', 'q': o}); s = o
        print(f'P{n:02d} {o}  a {r / 10:.0f} cm de J1, {h / 10:.0f} cm del piso, {len(plan)} mv')
plan, m = p.con_margen(p.MARGEN_SALIDA_CARGA, p.planear_q, s, p.REPOSO)
assert plan, m
pasos.append({'mv': [list(map(float, x)) for x in plan], 'foto': None})
json.dump(pasos, open(sys_argv[1] if len(sys_argv) > 1 else 'pasos_aruco.json', 'w'))
print(n, 'poses')
