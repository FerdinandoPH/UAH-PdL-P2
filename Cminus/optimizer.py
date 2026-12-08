"""Optimizaciones sobre el código intermedio (nivel avanzado).

Pasadas que reciben el programa en cuádruplas y lo devuelven mejorado sin cambiar lo que hace: plegado de
constantes, simplificaciones algebraicas, propagación de copias y eliminación de temporales que no se usan.
compilar.py las salta con --sin-opt, para medir el antes y el después en Ripes.
"""
from typing import Callable, List

from ir import IRFunction, IRProgram

# Una pasada recorre las cuádruplas de una función, las cambia en el sitio y dice si ha cambiado algo
Pass = Callable[[IRFunction], bool]

PASSES: List[Pass] = []


def optimize(program: IRProgram) -> None:
    """Aplica las pasadas a cada función una y otra vez, hasta que ninguna cambie nada: una pasada puede
    dejarle trabajo a otra (plegar t1 = 2 * 3 deja t1 = 6, la propagación lleva ese 6 a donde se usaba t1,
    y eso puede dejar otra operación con dos constantes que plegar)."""
    for func in program.functions:
        changed = True
        while changed:
            changed = False
            for run_pass in PASSES:
                if run_pass(func):                 # (no vale "changed = changed or ...": se saltaría la pasada)
                    changed = True
