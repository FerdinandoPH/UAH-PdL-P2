# Los campos de Quad tienen tipos amplios (sirven para todas las op), pero cada op usa unos concretos
# (tabla del principio de ir.py): en una binaria, arg1 y arg2 son operandos, nunca un Symbol.
# Pylance no puede saberlo, así que se desactiva ese aviso en este fichero.
# pyright: reportReturnType=false, reportArgumentType=false
"""Optimizaciones sobre el código intermedio (nivel avanzado).

Pasadas que reciben el programa en cuádruplas y lo devuelven mejorado sin cambiar lo que hace: plegado de
constantes, simplificaciones algebraicas, propagación de copias y eliminación de temporales que no se usan.
compilar.py las salta con --sin-opt, para medir el antes y el después en Ripes.
"""
from collections import Counter
from typing import Callable, Dict, List, Optional, Tuple, Union

from ir import BINARY_OPS, Const, IRFunction, IRProgram, Operand, Quad, Temp, Var, is_global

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


# ---------- propagación de copias ----------

# Qué campos de cada cuádrupla se leen como valores (y por tanto se pueden sustituir). Los arrays no: en
# load y store, el array es dónde está el dato, no un valor; y en call, arg1 es la función.
USES: Dict[str, Tuple[str, ...]] = {op: ("arg1", "arg2") for op in BINARY_OPS}
USES.update({"copy": ("arg1",), "neg": ("arg1",), "not": ("arg1",), "iffalse": ("arg1",), "iftrue": ("arg1",),
             "param": ("arg1",), "return": ("arg1",), "load": ("arg2",), "store": ("arg1", "arg2")})
WRITES = BINARY_OPS | {"copy", "neg", "not", "load", "call"}      # las que guardan algo en result


def propagate_copies(func: IRFunction) -> bool:
    """Tras  x = y  (y una constante, una variable o un temporal), los usos siguientes de x se cambian por y:
        t1 = 12                 t1 = 12
        t2 = 2 + t1      ->     t2 = 2 + 12       (y el plegado lo deja en t2 = 14)
    Va guardando en copies lo que sabe ("x vale lo mismo que y") y lo olvida cuando deja de ser cierto:
      - en cada etiqueta, todo: se puede llegar ahí desde otro sitio, con otros valores (fin de bloque básico)
      - al escribir en x o en y, lo que dependa de ellos: x = y ya no se cumple
      - en una llamada, lo que dependa de una global: la función llamada puede cambiarla
    Un store no hace olvidar nada: copies solo habla de variables simples y temporales, nunca de arrays."""
    changed = False
    copies: Dict[Union[Var, Temp], Operand] = {}

    def forget(target: object) -> None:
        for k in [k for k, v in copies.items() if k == target or v == target]:
            del copies[k]

    for q in func.quads:
        if q.op == "label":
            copies.clear()
            continue
        for field in USES.get(q.op, ()):              # 1. sustituir los usos
            value = getattr(q, field)
            if value in copies:
                setattr(q, field, copies[value])
                changed = True
        if q.op == "call":                            # 2. olvidar lo que ya no vale
            for k in [k for k, v in copies.items()
                      if isinstance(k, Var) and is_global(k.symbol) or isinstance(v, Var) and is_global(v.symbol)]:
                del copies[k]
        if q.op in WRITES and q.result is not None:
            forget(q.result)
        if q.op == "copy" and q.arg1 != q.result:     # 3. apuntar la copia nueva
            copies[q.result] = q.arg1
    return changed


# ---------- temporales muertos ----------

def count_temps(func: IRFunction) -> Tuple[Counter, Counter]:
    """Cuántas veces se lee y cuántas se escribe cada temporal en toda la función."""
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
    """Borra lo que se guarda en un temporal que nadie lee (lo que suele dejar la propagación):
        t1 = 12            (t1 ya no aparece en ningún otro sitio)    ->  (se borra)
        t3 = call f, 0     (t3 no se usa)                              ->  call f, 0
    La llamada se queda, sin resultado: hay que hacerla igual, porque puede tener efectos.
    Un load tampoco se borra: lleva la comprobación de índice negativo, y sin él  v[-1];  ya no pararía el programa."""
    reads, _ = count_temps(func)
    changed = False
    kept: List[Quad] = []
    for q in func.quads:
        if q.op in WRITES and q.op != "load" and isinstance(q.result, Temp) and reads[q.result] == 0:
            changed = True
            if q.op != "call":
                continue                              # no se copia a kept: se borra
            q.result = None
        kept.append(q)
    func.quads[:] = kept
    return changed


def merge_temp_into_copy(func: IRFunction) -> bool:
    """Un temporal que solo sirve para llevar un valor a una variable se quita:
        t2 = x + i                  x = x + i
        x = t2           ->
    Solo si el copy va justo detrás (así nadie lee x entre medias) y el temporal se escribe y se lee una
    sola vez: en el && y el || un temporal se escribe dos veces, y ahí no se puede."""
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
