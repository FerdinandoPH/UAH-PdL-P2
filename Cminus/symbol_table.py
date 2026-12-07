from dataclasses import dataclass, field
from enum import StrEnum
from typing import Dict, List, Optional


class SymType(StrEnum):
    """Tipo de un símbolo o de una expresión. Su valor es el texto de C- (SymType("int") is SymType.INT)."""
    INT = "int"
    CHAR = "char"
    BOOL = "bool"
    VOID = "void"
    ERROR = "error"   # solo en expresiones: ya se informó de un fallo y no hay que dar más errores


class SymKind(StrEnum):
    """Qué clase de cosa nombra un símbolo."""
    VAR = "var"
    ARRAY = "array"
    PARAM = "param"
    PARAM_ARRAY = "param_array"   # array recibido como parámetro: guarda una dirección
    FUNC = "func"

    @property
    def is_array(self) -> bool:
        return self in (SymKind.ARRAY, SymKind.PARAM_ARRAY)


@dataclass
class Symbol:
    name: str
    sym_type: SymType      # en una función, el tipo que devuelve
    kind: SymKind
    line: int
    size_bytes: int = 4             # 4 bytes (int) o 1 byte (char/bool)
    lower_bound: int = 0            # Límite inferior del array (siempre 0 en C-)
    array_size: Optional[int] = None
    params: List['Symbol'] = field(default_factory=list)
    scope_level: int = 0   # 0 = global, 1 = función, >=2 = bloque anidado
    offset: Optional[int] = None  # Desplazamiento respecto a fp/s0 para RISC-V


class Scope:
    def __init__(self, level: int, name: str, parent: Optional['Scope'] = None):
        self.level = level
        self.name = name
        self.parent = parent
        self.symbols: Dict[str, Symbol] = {}

    def define(self, symbol: Symbol) -> bool:
        if symbol.name in self.symbols:
            return False
        symbol.scope_level = self.level
        self.symbols[symbol.name] = symbol
        return True

    def resolve_local(self, name: str) -> Optional[Symbol]:
        return self.symbols.get(name)

    def resolve(self, name: str) -> Optional[Symbol]:
        sym = self.symbols.get(name)
        if sym is not None:
            return sym
        if self.parent is not None:
            return self.parent.resolve(name)
        return None


class SymbolTable:
    def __init__(self):
        self.global_scope = Scope(level=0, name="global")
        self.current_scope: Scope = self.global_scope
        self.all_scopes: List[Scope] = [self.global_scope]
        self._init_builtins()

    def _init_builtins(self):
        # int input(void)
        input_sym = Symbol(
            name="input",
            sym_type=SymType.INT,
            kind=SymKind.FUNC,
            line=0,
            params=[]
        )
        # void output(int x)
        output_param = Symbol(
            name="x",
            sym_type=SymType.INT,
            kind=SymKind.PARAM,
            line=0
        )
        output_sym = Symbol(
            name="output",
            sym_type=SymType.VOID,
            kind=SymKind.FUNC,
            line=0,
            params=[output_param]
        )
        self.global_scope.define(input_sym)
        self.global_scope.define(output_sym)

    def enter_scope(self, name: str = "block") -> Scope:
        new_scope = Scope(
            level=self.current_scope.level + 1,
            name=name,
            parent=self.current_scope
        )
        self.current_scope = new_scope
        self.all_scopes.append(new_scope)
        return new_scope

    def exit_scope(self) -> None:
        if self.current_scope.parent is not None:
            self.current_scope = self.current_scope.parent

    def define(self, symbol: Symbol) -> bool:
        return self.current_scope.define(symbol)

    def resolve(self, name: str) -> Optional[Symbol]:
        return self.current_scope.resolve(name)

    def resolve_local(self, name: str) -> Optional[Symbol]:
        return self.current_scope.resolve_local(name)

    @property
    def is_global(self) -> bool:
        return self.current_scope.level == 0