# pyright: reportReturnType=false, reportArgumentType=false
"""Optimizaciones sobre el código intermedio (plegado de constantes, simplificación algebraica,
propagación de copias y eliminación de temporales muertos). Se desactivan con --sin-opt."""
from collections import Counter
from typing import Callable, Dict, List, Optional, Tuple, Union

from ir import BINARY_OPS, Const, IRFunction, IRProgram, Operand, Quad, Temp, Var, is_global

# Una pasada modifica la función y devuelve si ha cambiado algo
Pass = Callable[[IRFunction], bool]


# ---------- plegado de constantes ----------

def wrap32(n: int) -> int:
    """Entero de 32 bits con signo, como en un registro."""
    n &= 0xFFFFFFFF
    return n - (1 << 32) if n >= 1 << 31 else n


def div_riscv(a: int, b: int) -> int:
    """División como div de RISC-V (trunca hacia 0, x / 0 = -1)."""
    if b == 0:
        return -1
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def rem_riscv(a: int, b: int) -> int:
    """Resto como rem de RISC-V (signo del dividendo, x % 0 = x)."""
    if b == 0:
        return a
    return a - div_riscv(a, b) * b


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
    "not": lambda a: int(a == 0),
}


def fold_constants(func: IRFunction) -> bool:
    """t1 = 3 * 4  ->  t1 = 12"""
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
    """x + 0, 0 + x, x - 0, x * 1, 1 * x, x / 1  ->  x
       x * 0, 0 * x, x % 1                       ->  0"""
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
    changed = False
    for i, q in enumerate(func.quads):
        if q.op not in BINARY_OPS:
            continue
        value = equivalent_operand(q)
        if value is not None:
            func.quads[i] = Quad("copy", value, None, q.result)
            changed = True
    return changed


# ---------- propagación de copias ----------

# Campos que cada operación lee como valor. En load y store el array no cuenta (es una dirección).
USES: Dict[str, Tuple[str, ...]] = {op: ("arg1", "arg2") for op in BINARY_OPS}
USES.update({"copy": ("arg1",), "neg": ("arg1",), "not": ("arg1",), "iffalse": ("arg1",), "iftrue": ("arg1",),
             "param": ("arg1",), "return": ("arg1",), "load": ("arg2",), "store": ("arg1", "arg2")})
WRITES = BINARY_OPS | {"copy", "neg", "not", "load", "call"}      # las que escriben en result


def propagate_copies(func: IRFunction) -> bool:
    """Tras x = y, los usos de x pasan a ser y, dentro de cada bloque básico.
    La información se descarta en cada etiqueta, al reescribir x o y, y en las llamadas si afecta
    a alguna global."""
    changed = False
    copies: Dict[Union[Var, Temp], Operand] = {}

    def forget(target: object) -> None:
        for k, v in list(copies.items()):
            if k == target or v == target:
                del copies[k]

    def forget_globals() -> None:
        for k, v in list(copies.items()):
            if isinstance(k, Var) and is_global(k.symbol) or isinstance(v, Var) and is_global(v.symbol):
                del copies[k]

    for q in func.quads:
        if q.op == "label":
            copies.clear()
            continue
        for field in USES.get(q.op, ()):
            value = getattr(q, field)
            if value in copies:
                setattr(q, field, copies[value])
                changed = True
        if q.op == "call":
            forget_globals()
        if q.op in WRITES and q.result is not None:
            forget(q.result)
        if q.op == "copy" and q.arg1 != q.result:
            copies[q.result] = q.arg1
    return changed


# ---------- temporales muertos ----------

def count_temps(func: IRFunction) -> Tuple[Counter, Counter]:
    """Lecturas y escrituras de cada temporal."""
    reads: Counter = Counter()
    writes: Counter = Counter()
    for q in func.quads:
        for field in USES.get(q.op, ()):
            if isinstance(getattr(q, field), Temp):
                reads[getattr(q, field)] += 1
        if q.op in WRITES and isinstance(q.result, Temp):
            writes[q.result] += 1
    return reads, writes


def remove_dead_temps(func: IRFunction) -> bool:
    """Elimina las escrituras en temporales que no se leen nunca. Las llamadas se mantienen (sin
    resultado) y los load también, porque comprueban que el índice no sea negativo."""
    reads, _ = count_temps(func)
    changed = False
    kept: List[Quad] = []
    for q in func.quads:
        if q.op in WRITES and q.op != "load" and isinstance(q.result, Temp) and reads[q.result] == 0:
            changed = True
            if q.op != "call":
                continue
            q.result = None
        kept.append(q)
    func.quads[:] = kept
    return changed


def merge_temp_into_copy(func: IRFunction) -> bool:
    """t2 = x + i; x = t2  ->  x = x + i
    Solo si el copy va justo después y el temporal se escribe y se lee una vez (en && y || se escribe dos)."""
    reads, writes = count_temps(func)
    changed = False
    i = 0
    while i + 1 < len(func.quads):
        q, nxt = func.quads[i], func.quads[i + 1]
        t = q.result
        if (q.op in WRITES and isinstance(t, Temp) and reads[t] == 1 and writes[t] == 1
                and nxt.op == "copy" and nxt.arg1 == t and isinstance(nxt.result, Var)):
            q.result = nxt.result
            del func.quads[i + 1]
            changed = True
        i += 1
    return changed


PASSES: List[Pass] = [fold_constants, simplify_algebra, propagate_copies, remove_dead_temps, merge_temp_into_copy]


def optimize(program: IRProgram) -> None:
    """Repite las pasadas hasta que ninguna cambie nada."""
    for func in program.functions:
        changed = True
        while changed:
            changed = False
            for run_pass in PASSES:
                if run_pass(func):
                    changed = True
