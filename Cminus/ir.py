"""Cuádruplas del código intermedio.

    r = a op b         binarias (+ - * / % < <= > >= == !=)
    r = -a, r = !a     neg, not
    r = a              copy
    r = v[i]           load
    v[i] = a           store
    L:                 label
    goto L             goto
    ifFalse a goto L   iffalse
    ifTrue a goto L    iftrue
    param a            param
    r = call f, n      call (arg1 es el Symbol de la función, arg2 el nº de argumentos)
    return [a]         return
"""
from dataclasses import dataclass, field
from typing import List, Optional, Union

from symbol_table import Symbol


BINARY_OPS = {"+", "-", "*", "/", "%", "<", "<=", ">", ">=", "==", "!="}
UNARY_OPS = {"neg", "not"}
JUMP_OPS = {"goto", "iffalse", "iftrue"}   # la etiqueta va en result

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
    n: int

    def __str__(self) -> str:
        return f"t{self.n}"


@dataclass(frozen=True)
class Const:
    """Constante, con los char como su código ASCII y los bool como 0 o 1."""
    value: int

    def __str__(self) -> str:
        return str(self.value)


class Var:
    """Variable o parámetro. Envuelve el Symbol para poder usarlo como clave de dict y comparar por
    identidad, ya que dos variables distintas con el mismo nombre no deben ser iguales."""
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
    return s.scope_level == 0


# ---------- instrucciones ----------

@dataclass
class Quad:
    op: str
    arg1: Optional[Union[Operand, Symbol]] = None   # Symbol solo en call
    arg2: Optional[Operand] = None
    result: Optional[Union[Operand, str]] = None     # str en saltos y etiquetas

    def __str__(self) -> str:
        a, b, r = self.arg1, self.arg2, self.result
        if self.op == "call":
            assert isinstance(a, Symbol)
            call = f"call {a.name}, {b}"
            return f"{r} = {call}" if r is not None else call
        if self.op == "return":
            return f"return {a}" if a is not None else "return"
        fmt = FORMATS.get(self.op, "{op} {a} {b} {r}")
        return fmt.format(op=self.op, a=a, b=b, r=r)


# ---------- programa ----------

@dataclass
class IRFunction:
    symbol: Symbol
    params: List[Symbol]
    locals: List[Symbol] = field(default_factory=list)
    temp_count: int = 0
    quads: List[Quad] = field(default_factory=list)

    def __str__(self) -> str:
        params = ", ".join(p.name for p in self.params)
        lines = [f"func {self.symbol.name}({params})"]
        lines += [str(q) if q.op == "label" else "    " + str(q) for q in self.quads]
        lines.append("endfunc")
        return "\n".join(lines)


@dataclass
class IRProgram:
    globals: List[Symbol] = field(default_factory=list)
    functions: List[IRFunction] = field(default_factory=list)

    def __str__(self) -> str:
        lines = [f"global {g.name}" + (f"[{g.array_size}]" if g.kind.is_array else "") for g in self.globals]
        if lines:
            lines.append("")
        return "\n".join(lines + [str(f) + "\n" for f in self.functions])
