# Los campos de Quad tienen tipos amplios (sirven para todas las op), pero cada op usa unos concretos
# (tabla del principio de ir.py): en una binaria, arg1 y arg2 son operandos, nunca un Symbol.
# Pylance no puede saberlo, así que se desactiva ese aviso en este fichero.
# pyright: reportReturnType=false
"""Optimizaciones sobre el código intermedio (nivel avanzado).

Pasadas que reciben el programa en cuádruplas y lo devuelven mejorado sin cambiar lo que hace: plegado de
constantes, simplificaciones algebraicas, propagación de copias y eliminación de temporales que no se usan.
compilar.py las salta con --sin-opt, para medir el antes y el después en Ripes.
"""
from typing import Callable, List, Optional

from ir import BINARY_OPS, Const, IRFunction, IRProgram, Operand, Quad

# Una pasada recorre las cuádruplas de una función, las cambia en el sitio y dice si ha cambiado algo
Pass = Callable[[IRFunction], bool]


# ---------- plegado de constantes ----------

def wrap32(n: int) -> int:
    """Recorta a 32 bits con signo, como un registro de RISC-V (en Python los enteros no tienen límite)."""
    n &= 0xFFFFFFFF
    return n - (1 << 32) if n >= 1 << 31 else n


def div_riscv(a: int, b: int) -> int:
    """a / b como div de RISC-V: redondea hacia 0 (Python, con //, redondea hacia abajo: -7 // 2 = -4,
    pero div da -3). Entre 0 no hay excepción: da -1."""
    if b == 0:
        return -1
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def rem_riscv(a: int, b: int) -> int:
    """a % b como rem de RISC-V: el resto lleva el signo del dividendo (-7 % 2 = -1; en Python, 1).
    Entre 0 da el propio dividendo."""
    if b == 0:
        return a
    return a - div_riscv(a, b) * b


# Lo que calcula cada operación sobre dos constantes, exactamente como lo haría la máquina
FOLD_BINARY: dict[str, Callable[[int, int], int]] = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "/": div_riscv,
    "%": rem_riscv,
    "<": lambda a, b: int(a < b),
    "<=": lambda a, b: int(a <= b),
    ">": lambda a, b: int(a > b),
    ">=": lambda a, b: int(a >= b),
    "==": lambda a, b: int(a == b),
    "!=": lambda a, b: int(a != b),
}
FOLD_UNARY: dict[str, Callable[[int], int]] = {
    "neg": lambda a: -a,
    "not": lambda a: int(a == 0),             # como seqz
}


def fold_constants(func: IRFunction) -> bool:
    """Una operación con todos sus operandos constantes se calcula ya, al compilar:
        t1 = 3 * 4    ->  t1 = 12
        t2 = -5       ->  t2 = -5        (neg de la constante 5 pasa a ser la constante -5)
    La cuádrupla pasa a ser un copy de la constante. Solo mira cada cuádrupla por separado, así que no le
    afectan las etiquetas ni los saltos."""
    changed = False
    for i, q in enumerate(func.quads):
        a, b = q.arg1, q.arg2
        if q.op in BINARY_OPS and isinstance(a, Const) and isinstance(b, Const):
            value = FOLD_BINARY[q.op](a.value, b.value)
        elif q.op in FOLD_UNARY and isinstance(a, Const):
            value = FOLD_UNARY[q.op](a.value)
        else:
            continue
        func.quads[i] = Quad("copy", Const(wrap32(value)), None, q.result)
        changed = True
    return changed


# ---------- simplificación algebraica ----------

def equivalent_operand(q: Quad) -> Optional[Operand]:
    """El operando que da lo mismo que la operación, o None si no hay simplificación:
        x + 0, 0 + x, x - 0, x * 1, 1 * x, x / 1    ->  x
        x * 0, 0 * x, x % 1                         ->  0
    Quitar el otro operando no pierde nada: es una constante, una variable o un temporal ya calculado, no
    una llamada (las llamadas se hacen antes, en su propia cuádrupla).
    b == Const(0) solo es cierto si b es la constante 0: Const es un dataclass, y su __eq__ compara la clase
    y el valor (un Temp o un Var nunca son iguales a un Const)."""
    a, b = q.arg1, q.arg2
    if q.op in ("+", "-") and b == Const(0):
        return a
    if q.op == "+" and a == Const(0):
        return b
    if q.op in ("*", "/") and b == Const(1):
        return a
    if q.op == "*" and a == Const(1):
        return b
    if q.op == "*" and (a == Const(0) or b == Const(0)) or q.op == "%" and b == Const(1):
        return Const(0)
    return None


def simplify_algebra(func: IRFunction) -> bool:
    """Operaciones que no hace falta calcular aunque no todo sea constante:
        t2 = x + 0    ->  t2 = x
        t3 = y * 0    ->  t3 = 0
    Como en el plegado, la cuádrupla pasa a ser un copy al mismo destino."""
    changed = False
    for i, q in enumerate(func.quads):
        if q.op not in BINARY_OPS:
            continue
        value = equivalent_operand(q)
        if value is not None:
            func.quads[i] = Quad("copy", value, None, q.result)
            changed = True
    return changed


PASSES: List[Pass] = [fold_constants, simplify_algebra]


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
