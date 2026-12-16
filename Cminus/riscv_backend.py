# pyright: reportArgumentType=false
"""Traducción del código intermedio a ensamblador RISC-V (RV32IM) para Ripes."""
import math
from typing import Dict, List, Union

from ir import BINARY_OPS, JUMP_OPS, Const, IRFunction, IRProgram, Operand, Quad, Temp, Var, is_global
from symbol_table import Symbol, SymKind


# Operando izquierdo en t0, derecho en t1, resultado en t0
BINARY_ASM: Dict[str, List[str]] = {
    "+":  ["add t0, t0, t1"],
    "-":  ["sub t0, t0, t1"],
    "*":  ["mul t0, t0, t1"],
    "/":  ["div t0, t0, t1"],
    "%":  ["rem t0, t0, t1"],
    "<":  ["slt t0, t0, t1"],
    ">":  ["slt t0, t1, t0"],
    "<=": ["slt t0, t1, t0", "xori t0, t0, 1"],
    ">=": ["slt t0, t0, t1", "xori t0, t0, 1"],
    "==": ["xor t0, t0, t1", "seqz t0, t0"],
    "!=": ["xor t0, t0, t1", "snez t0, t0"],
}

UNARY_ASM: Dict[str, List[str]] = {
    "copy": [],
    "neg":  ["sub t0, zero, t0"],
    "not":  ["seqz t0, t0"],
}

# Lee una línea con ecall 63 y deja en a0 el entero que contiene (admite signo)
INPUT_ROUTINE ="""_input:
    li a0, 0
    la a1, _input_buf
    li a2, 16
    li a7, 63
    ecall
    la t0, _input_buf
    li a0, 0                  # número
    li a1, 0                  # 1 si es negativo
    lbu t1, 0(t0)
    li t2, 45                 # '-'
    bne t1, t2, _input_digit
    li a1, 1
    addi t0, t0, 1
_input_digit:
    lbu t1, 0(t0)
    addi t1, t1, -48
    li t2, 10
    bgeu t1, t2, _input_end   # no es un dígito
    mul a0, a0, t2
    add a0, a0, t1
    addi t0, t0, 1
    j _input_digit
_input_end:
    beqz a1, _input_ret
    sub a0, zero, a0
_input_ret:
    ret"""


class BackendError(Exception):
    """Programa válido en C- que el backend no sabe traducir."""

    def __init__(self, errors: List[str]) -> None:
        super().__init__("\n".join(errors))
        self.errors = errors


def asm_name(s: Symbol) -> str:
    """Prefijo para no chocar con nombres reservados del ensamblador."""
    return ("f_" if s.kind == SymKind.FUNC else "v_") + s.name


class RiscVBackend:

    def __init__(self, program: IRProgram) -> None:
        self.program = program
        self.lines: List[str] = []
        self.offsets: Dict[Union[Var, Temp], int] = {}     # desplazamiento respecto a s0
        self.frame_size = 0
        self.end_label = ""
        self.pending_params: List[Operand] = []
        self.errors: List[str] = []

    def emit(self, instr: str) -> None:
        self.lines.append("    " + instr)

    def emit_label(self, name: str) -> None:
        self.lines.append(f"{name}:")

    # ---------- marco ----------

    def layout_frame(self, func: IRFunction) -> None:
        """Registro de activación (s0 apunta al sp de entrada):

            s0 ->  +-----------------+
             -4    | ra              |
             -8    | s0 anterior     |
                   | parámetros      |
                   | locales         |
                   | temporales      |
                   | (relleno)       |   hasta múltiplo de 16
            sp ->  +-----------------+

        Cada variable ocupa 4 bytes, un array local 4n y un parámetro array 4 (solo guarda la dirección)."""
        self.offsets = {}
        used = 8                                   # ra y s0
        for s in func.params + func.locals:
            used += 4 * s.array_size if s.kind == SymKind.ARRAY else 4  # pyright: ignore[reportOperatorIssue]
            self.offsets[Var(s)] = -used
        for n in range(1, func.temp_count + 1):
            used += 4
            self.offsets[Temp(n)] = -used
        self.frame_size = math.ceil(used / 16) * 16

    def add_imm(self, dest: str, src: str, value: int) -> None:
        """addi, o li + add si el inmediato no cabe en 12 bits."""
        if -2048 <= value <= 2047:
            self.emit(f"addi {dest}, {src}, {value}")
        else:
            self.emit(f"li t3, {value}")
            self.emit(f"add {dest}, {src}, t3")

    def frame_ref(self, offset: int) -> str:
        """offset(s0) para un lw/sw, o 0(t3) si el desplazamiento no cabe en 12 bits."""
        if -2048 <= offset <= 2047:
            return f"{offset}(s0)"
        self.add_imm("t3", "s0", offset)
        return "0(t3)"

    def prologue(self, func: IRFunction) -> None:
        size = self.frame_size
        self.emit_label(asm_name(func.symbol))
        if size <= 2047:
            self.emit(f"addi sp, sp, -{size}")
            self.emit(f"sw ra, {size - 4}(sp)")
            self.emit(f"sw s0, {size - 8}(sp)")
            self.emit(f"addi s0, sp, {size}")
        else:                                      # ra y s0 se guardan respecto al techo, en t4
            self.emit("mv t4, sp")                 # t4 y no t3, que lo usa add_imm
            self.add_imm("sp", "sp", -size)
            self.emit("sw ra, -4(t4)")
            self.emit("sw s0, -8(t4)")
            self.emit("mv s0, t4")
        for i, p in enumerate(func.params):
            self.emit(f"sw a{i}, {self.frame_ref(self.offsets[Var(p)])}")

    def epilogue(self) -> None:
        size = self.frame_size
        self.emit_label(self.end_label)
        if size <= 2047:
            self.emit(f"lw ra, {size - 4}(sp)")
            self.emit(f"lw s0, {size - 8}(sp)")
            self.emit(f"addi sp, sp, {size}")
        else:
            self.emit("lw ra, -4(s0)")
            self.emit("mv t4, s0")
            self.emit("lw s0, -8(t4)")
            self.emit("mv sp, t4")
        self.emit("ret")

    # ---------- operandos ----------

    def load_operand(self, op: Operand, reg: str) -> None:
        if isinstance(op, Const):
            self.emit(f"li {reg}, {op.value}")
        elif isinstance(op, Var) and op.symbol.kind.is_array:
            self.load_array_base(op.symbol, reg)  # un array como argumento se pasa por su dirección
        elif isinstance(op, Var) and is_global(op.symbol):
            self.emit(f"la {reg}, {asm_name(op.symbol)}")
            self.emit(f"lw {reg}, 0({reg})")
        else:
            self.emit(f"lw {reg}, {self.frame_ref(self.offsets[op])}")

    def load_array_base(self, array: Symbol, reg: str) -> None:
        """Dirección de array[0] en reg."""
        if is_global(array):
            self.emit(f"la {reg}, {asm_name(array)}")
        elif array.kind == SymKind.ARRAY:
            self.add_imm(reg, "s0", self.offsets[Var(array)])
        else:                                      # parámetro (su hueco guarda la dirección del array)
            self.emit(f"lw {reg}, {self.frame_ref(self.offsets[Var(array)])}")

    def element_address(self, array: Var, index: Operand) -> None:
        """Dirección de array[index] en t1, sin tocar t0 (sale con código 1 si el índice es negativo)."""
        self.load_operand(index, "t1")
        self.emit("blt t1, zero, _index_error")
        self.emit("slli t1, t1, 2")
        self.load_array_base(array.symbol, "t2")
        self.emit("add t1, t1, t2")

    def store_result(self, reg: str, dest: Union[Var, Temp]) -> None:
        if isinstance(dest, Var) and is_global(dest.symbol):
            self.emit(f"la t2, {asm_name(dest.symbol)}")
            self.emit(f"sw {reg}, 0(t2)")
        else:
            self.emit(f"sw {reg}, {self.frame_ref(self.offsets[dest])}")

    # ---------- cuádruplas ----------

    def gen_binary(self, q: Quad) -> None:
        self.load_operand(q.arg1, "t0")
        self.load_operand(q.arg2, "t1")
        for instr in BINARY_ASM[q.op]:
            self.emit(instr)
        self.store_result("t0", q.result)

    def gen_unary(self, q: Quad) -> None:
        self.load_operand(q.arg1, "t0")
        for instr in UNARY_ASM[q.op]:
            self.emit(instr)
        self.store_result("t0", q.result)

    def gen_jump(self, q: Quad) -> None:
        if q.op == "label":
            self.emit_label(q.result)
        elif q.op == "goto":
            self.emit(f"j {q.result}")
        else:
            self.load_operand(q.arg1, "t0")
            branch = "beqz" if q.op == "iffalse" else "bnez"
            self.emit(f"{branch} t0, {q.result}")

    def gen_param(self, q: Quad) -> None:
        # Los argumentos se cargan en a0..a7 al llegar al call
        self.pending_params.append(q.arg1)

    def gen_call(self, q: Quad) -> None:
        # Entre cuádruplas todos los valores están en memoria, así que no hay registros que salvar
        args, self.pending_params = self.pending_params, []
        f = q.arg1
        assert isinstance(f, Symbol)
        if f.name == "output":                     # ecall 1 (entero) y ecall 11 ('\n')
            self.load_operand(args[0], "a0")
            self.emit("li a7, 1")
            self.emit("ecall")
            self.emit("li a0, 10")
            self.emit("li a7, 11")
            self.emit("ecall")
            return
        if f.name == "input":
            self.emit("call _input")
            self.store_result("a0", q.result)
            return
        for i, arg in enumerate(args):
            self.load_operand(arg, f"a{i}")
        self.emit(f"call {asm_name(f)}")
        if q.result is not None:
            self.store_result("a0", q.result)

    def gen_return(self, q: Quad) -> None:
        if q.arg1 is not None:
            self.load_operand(q.arg1, "a0")
        self.emit(f"j {self.end_label}")

    def gen_array_load(self, q: Quad) -> None:
        self.element_address(q.arg1, q.arg2)
        self.emit("lw t0, 0(t1)")
        self.store_result("t0", q.result)

    def gen_array_store(self, q: Quad) -> None:
        self.load_operand(q.arg1, "t0")
        self.element_address(q.result, q.arg2)
        self.emit("sw t0, 0(t1)")

    # ---------- funciones y programa ----------

    def gen_quad(self, q: Quad) -> None:
        if q.op in BINARY_OPS:
            self.gen_binary(q)
        elif q.op in UNARY_ASM:
            self.gen_unary(q)
        elif q.op == "label" or q.op in JUMP_OPS:
            self.gen_jump(q)
        elif q.op == "param":
            self.gen_param(q)
        elif q.op == "call":
            self.gen_call(q)
        elif q.op == "return":
            self.gen_return(q)
        elif q.op == "load":
            self.gen_array_load(q)
        elif q.op == "store":
            self.gen_array_store(q)
        else:
            raise NotImplementedError(f"cuádrupla '{q.op}' desconocida")

    def gen_function(self, func: IRFunction) -> None:
        # Los argumentos solo se pasan en a0..a7, no por la pila
        if len(func.params) > 8:
            self.errors.append(
                f"Error de generación de código (línea {func.symbol.line}): la función "
                f"'{func.symbol.name}' tiene {len(func.params)} parámetros, pero solo caben 8 (a0..a7)."
            )
            return
        self.layout_frame(func)
        self.end_label = f"_end_{func.symbol.name}"
        self.prologue(func)
        for q in func.quads:
            if q.op != "label":
                self.lines.append(f"    # {q}")
            self.gen_quad(q)
        self.epilogue()

    def uses_input(self) -> bool:
        for func in self.program.functions:
            for q in func.quads:
                if q.op == "call" and q.arg1.name == "input":  # type: ignore
                    return True
        return False

    def generate(self) -> str:
        uses_input = self.uses_input()
        self.lines = []
        self.errors = []
        if self.program.globals or uses_input:
            self.lines.append(".data")
            for g in self.program.globals:
                space = f".zero {4 * g.array_size}" if g.kind == SymKind.ARRAY else ".word 0"  # pyright: ignore[reportOperatorIssue]
                self.lines.append(f"{asm_name(g)}: {space}")
            if uses_input:
                self.lines.append("_input_buf: .zero 16")
            self.lines.append("")
        # Ripes empieza por la primera instrucción de .text
        self.lines.append(".text")
        self.emit("call f_main")
        self.emit("li a7, 10")
        self.emit("ecall")
        for func in self.program.functions:
            self.lines.append("")
            self.gen_function(func)
        if self.errors:
            raise BackendError(self.errors)
        self.lines.append("")
        self.emit_label("_index_error")
        self.emit("li a0, 1")
        self.emit("li a7, 93")
        self.emit("ecall")
        if uses_input:
            self.lines.append("")
            self.lines.append(INPUT_ROUTINE)
        return "\n".join(self.lines) + "\n"
