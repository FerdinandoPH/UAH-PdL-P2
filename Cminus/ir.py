from dataclasses import dataclass, field
from typing import List, Optional, Union

from symbol_table import Symbol


# Para preguntar "¿es binaria?" sin repetir la lista en el backend y el optimizador
BINARY_OPS = {"+", "-", "*", "/", "%", "<", "<=", ">", ">=", "==", "!="}
UNARY_OPS = {"neg", "not"}
JUMP_OPS = {"goto", "iffalse", "iftrue"}   # saltos a una etiqueta de la función (la llevan en result)
# iftrue aún no se genera: lo usará el || con cortocircuito (12.4)

# Cómo se escribe cada operación; a = arg1, b = arg2, r = result (call y return, aparte en Quad.__str__)
FORMATS = {op: "{r} = {a} {op} {b}" for op in BINARY_OPS}
FORMATS.update({
    "neg": "{r} = -{a}",
    "not": "{r} = !{a}",
    "copy": "{r} = {a}",
    "load": "{r} = {a}[{b}]",
    "store": "{r}[{b}] = {a}",
    "label": "{r}:",
    "goto": "goto {r}",
    "iffalse": "ifFalse {a} goto {r}",
    "iftrue": "ifTrue {a} goto {r}",
    "param": "param {a}",
})


# ---------- operandos ----------

@dataclass(frozen=True)
class Temp:
    """Temporal inventado por el generador: t1, t2... Se numeran por función."""
    n: int

    def __str__(self) -> str:
        return f"t{self.n}"


@dataclass(frozen=True)
class Const:
    """Valor conocido al compilar. Un char se guarda con su código ASCII y un bool como 0 o 1."""
    value: int

    def __str__(self) -> str:
        return str(self.value)


class Var:
    """Una variable o parámetro del programa, envolviendo su ficha del semántico.

    No se usa Symbol directamente porque es un dataclass mutable: no se puede usar como clave de un dict
    (el backend lo necesita para el marco) y compara por valor, así que dos variables distintas con los
    mismos campos (int x; { int x; } en la misma línea) serían iguales. Var compara por identidad de la ficha.
    """
    __slots__ = ("symbol",)

    def __init__(self, symbol: Symbol) -> None:
        self.symbol = symbol

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Var) and other.symbol is self.symbol

    def __hash__(self) -> int:
        return id(self.symbol)

    def __str__(self) -> str:
        return self.symbol.name

    def __repr__(self) -> str:
        return f"Var({self.symbol.name})"


Operand = Union[Temp, Const, Var]


def is_global(s: Symbol) -> bool:
    """¿Vive en .data (con etiqueta) en vez de en el marco de una función?"""
    return s.scope_level == 0


# ---------- instrucciones ----------

@dataclass
class Quad:
    """Una instrucción de tres direcciones. Qué campos usa cada op: ver la tabla del principio."""
    op: str
    arg1: Optional[Union[Operand, Symbol]] = None   # Symbol solo en call: la función llamada
    arg2: Optional[Operand] = None
    result: Optional[Union[Operand, str]] = None     # str en las etiquetas: label, goto, iffalse, iftrue

    def __str__(self) -> str:
        """La cuádrupla en forma legible, como en la tabla del principio."""
        a, b, r = self.arg1, self.arg2, self.result
        if self.op == "call":
            assert isinstance(a, Symbol)                    # en call, arg1 siempre es la ficha de la función
            call = f"call {a.name}, {b}"
            return f"{r} = {call}" if r is not None else call
        if self.op == "return":
            return f"return {a}" if a is not None else "return"
        fmt = FORMATS.get(self.op, "{op} {a} {b} {r}")     # op desconocida: en crudo
        return fmt.format(op=self.op, a=a, b=b, r=r)


# ---------- agrupaciones ----------

@dataclass
class IRFunction:
    symbol: Symbol                                       # (nombre, tipo del ret...)
    params: List[Symbol]
    locals: List[Symbol] = field(default_factory=list)
    temp_count: int = 0                                  # variables temporales usadas
    quads: List[Quad] = field(default_factory=list)

    def __str__(self) -> str:
        params = ", ".join(p.name for p in self.params)
        lines = [f"func {self.symbol.name}({params})"]
        lines += [str(q) if q.op == "label" else "    " + str(q) for q in self.quads]
        lines.append("endfunc")
        return "\n".join(lines)


@dataclass
class IRProgram:
    """El programa entero: lo que devuelve el generador y recibe el backend."""
    globals: List[Symbol] = field(default_factory=list)      # variables globales, van a .data
    functions: List[IRFunction] = field(default_factory=list)

    def __str__(self) -> str:
        """El programa en texto, para la opción --ir y para la memoria."""
        lines = [f"global {g.name}" + (f"[{g.array_size}]" if g.kind.is_array else "") for g in self.globals]
        if lines:
            lines.append("")                                 # línea en blanco tras las globales
        return "\n".join(lines + [str(f) + "\n" for f in self.functions])
