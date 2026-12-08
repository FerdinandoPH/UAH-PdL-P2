# Los campos de Quad tienen tipos amplios (sirven para todas las op), pero cada op usa unos concretos
# (tabla del principio de ir.py). Pylance no puede saberlo, así que se desactiva ese aviso en este fichero.
# pyright: reportArgumentType=false
"""Segunda etapa de la generación: del código intermedio a ensamblador RISC-V para Ripes.

Calcula el registro de activación de cada función (ra, s0, parámetros, locales y temporales), traduce cada
cuádrupla a instrucciones y monta el .s completo: .data con las globales, el arranque que llama a main y la
rutina de índice negativo. Es la única parte del compilador que depende de la máquina destino.
"""
import math
from typing import Dict, List, Union

from ir import BINARY_OPS, JUMP_OPS, Const, IRFunction, IRProgram, Operand, Quad, Temp, Var, is_global
from symbol_table import Symbol, SymKind


# Instrucciones de cada operación binaria, con el izquierdo en t0 y el derecho en t1; el resultado queda en t0.
# Las comparaciones dejan 1 (cierto) o 0 (falso). RISC-V solo compara con "menor que" (slt), así que:
#   a > b   es  b < a                         (slt con los registros al revés)
#   a <= b  es  !(a > b)   y   a >= b  es  !(a < b)   (xori ..., 1 cambia 0 <-> 1)
#   a == b  es  (a ^ b) == 0   y   a != b  es  (a ^ b) != 0   (xor da 0 solo si son iguales)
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

# Lo mismo para las de un operando, que va en t0. copy no hace nada en medio: cargar y guardar ya es copiar.
UNARY_ASM: Dict[str, List[str]] = {
    "copy": [],
    "neg":  ["sub t0, zero, t0"],      # 0 - a
    "not":  ["seqz t0, t0"],           # 1 si a es 0 (falso), 0 si es 1 (cierto)
}

# input(): lee una línea de la consola con la llamada 63 (read) y la convierte a entero. Admite un '-' delante
# y para en el primer carácter que no es un dígito (el salto de línea). Solo usa a0..a2 y t0..t2, que quien
# llama no espera conservar, y no llama a nadie: no necesita marco. Deja el número en a0.
INPUT_ROUTINE ="""_input:
    li a0, 0                  # read(0, _input_buf, 16): 0 es la consola
    la a1, _input_buf
    li a2, 16
    li a7, 63
    ecall
    la t0, _input_buf         # t0 recorre los caracteres
    li a0, 0                  # a0 = el número que se va formando
    li a1, 0                  # a1 = 1 si lleva '-'
    lbu t1, 0(t0)
    li t2, 45                 # '-'
    bne t1, t2, _input_digit
    li a1, 1
    addi t0, t0, 1
_input_digit:
    lbu t1, 0(t0)
    addi t1, t1, -48          # '0'..'9' -> 0..9
    li t2, 10
    bgeu t1, t2, _input_end   # sin signo: cualquier no-dígito queda >= 10
    mul a0, a0, t2            # número = número * 10 + dígito
    add a0, a0, t1
    addi t0, t0, 1
    j _input_digit
_input_end:
    beqz a1, _input_ret
    sub a0, zero, a0
_input_ret:
    ret"""


def asm_name(s: Symbol) -> str:
    """Etiqueta en el .s de una global o una función. El prefijo evita choques con nombres que el
    ensamblador ya usa (una variable 'add' o una función 'j'); las etiquetas internas empiezan por _."""
    return ("f_" if s.kind == SymKind.FUNC else "v_") + s.name


class RiscVBackend:

    def __init__(self, program: IRProgram) -> None:
        self.program = program
        self.lines: List[str] = []                 # el .s que se va escribiendo, línea a línea
        # Marco de la función que se está traduciendo (lo rellena layout_frame)
        self.offsets: Dict[Union[Var, Temp], int] = {}     # dónde vive cada cosa, respecto a s0
        self.frame_size = 0
        self.end_label = ""                        # _end_<f>: el epílogo, adonde saltan los return
        self.pending_params: List[Operand] = []   # argumentos de los param, hasta que llega su call

    def emit(self, instr: str) -> None:
        """Una instrucción, sangrada para que las etiquetas destaquen."""
        self.lines.append("    " + instr)

    def emit_label(self, name: str) -> None:
        self.lines.append(f"{name}:")

    # ---------- marco ----------

    def layout_frame(self, func: IRFunction) -> None:
        """Reparte el marco de la función. s0 apunta a su parte alta (el sp que había al entrar):

            s0 ->  +-----------------+
             -4    | ra              |
             -8    | s0 anterior     |
                   | parámetros      |   en orden: a, b, ...
                   | locales         |   un array de n ocupa 4n; su offset es el de v[0], la dirección
                   |                 |   más baja, y los demás elementos van hacia arriba
                   | temporales      |   t1, t2, ...
                   | (relleno)       |   hasta múltiplo de 16
            sp ->  +-----------------+

        Todo ocupa 4 bytes, también char y bool: así siempre se usa lw/sw. Un parámetro array también
        ocupa 4, porque lo que se pasa es la dirección del array, no sus elementos.
        El marco puede pasar de 2047 bytes (un array local grande), lo que no cabe en el inmediato de 12 bits
        de addi, lw y sw: para eso están add_imm y frame_ref."""
        self.offsets = {}
        used = 8                                   # ra y s0
        for s in func.params + func.locals:
            # array_size es Optional en Symbol, pero en un ARRAY siempre tiene valor
            used += 4 * s.array_size if s.kind == SymKind.ARRAY else 4  # pyright: ignore[reportOperatorIssue]
            self.offsets[Var(s)] = -used
        for n in range(1, func.temp_count + 1):
            used += 4
            self.offsets[Temp(n)] = -used
        self.frame_size = math.ceil(used / 16) * 16   # la pila de RISC-V va alineada a 16

    def add_imm(self, dest: str, src: str, value: int) -> None:
        """dest = src + value. Si value no cabe en 12 bits (-2048..2047), pasa antes por t3."""
        if -2048 <= value <= 2047:
            self.emit(f"addi {dest}, {src}, {value}")
        else:
            self.emit(f"li t3, {value}")
            self.emit(f"add {dest}, {src}, t3")

    def frame_ref(self, offset: int) -> str:
        """La dirección de un hueco del marco, para un lw o sw: offset(s0), o 0(t3) si no cabe en 12 bits."""
        if -2048 <= offset <= 2047:
            return f"{offset}(s0)"
        self.add_imm("t3", "s0", offset)
        return "0(t3)"

    def prologue(self, func: IRFunction) -> None:
        """Al entrar: reservar el marco, guardar ra y el s0 de quien llama, apuntar s0 al techo del marco
        nuevo y copiar los parámetros desde a0, a1... a sus huecos (en los registros no durarían:
        la siguiente llamada los machacaría). t4 guarda el sp de entrada, que será el techo: así ra y s0
        siempre están a -4 y -8 de él, sea cual sea el tamaño del marco (t3 no: add_imm puede usarlo)."""
        assert len(func.params) <= 8, "más de 8 parámetros: no caben en a0..a7"
        self.emit_label(asm_name(func.symbol))
        self.emit("mv t4, sp")                     # t4 = techo del marco
        self.add_imm("sp", "sp", -self.frame_size)
        self.emit("sw ra, -4(t4)")
        self.emit("sw s0, -8(t4)")
        self.emit("mv s0, t4")
        for i, p in enumerate(func.params):
            self.emit(f"sw a{i}, {self.frame_ref(self.offsets[Var(p)])}")

    def epilogue(self) -> None:
        """Al salir: deshacer el prólogo y volver. Lleva la etiqueta _end_<f>, a la que saltan los return
        (paso 10), así que solo hay una salida por función. sp vuelve a ser el techo, que es s0; se pasa
        por t4 para no leer ra y s0 cuando ya han quedado por debajo de sp."""
        self.emit_label(self.end_label)
        self.emit("lw ra, -4(s0)")
        self.emit("mv t4, s0")
        self.emit("lw s0, -8(t4)")
        self.emit("mv sp, t4")
        self.emit("ret")

    # ---------- operandos ----------

    def load_operand(self, op: Operand, reg: str) -> None:
        """Deja en el registro reg el valor del operando:
            Const          li  reg, 5
            Var global     la  reg, v_x        (su dirección)
                           lw  reg, 0(reg)     (y lo que hay en ella)
            Var local      lw  reg, -12(s0)
            Temp           lw  reg, -24(s0)
            Array entero   su dirección (load_array_base): un array solo aparece así al pasarlo a una función,
                           y lo que se pasa es dónde está, no lo que contiene"""
        if isinstance(op, Const):
            self.emit(f"li {reg}, {op.value}")
        elif isinstance(op, Var) and op.symbol.kind.is_array:
            self.load_array_base(op.symbol, reg)
        elif isinstance(op, Var) and is_global(op.symbol):
            self.emit(f"la {reg}, {asm_name(op.symbol)}")
            self.emit(f"lw {reg}, 0({reg})")
        else:                                      # local, parámetro o temporal: en el marco
            self.emit(f"lw {reg}, {self.frame_ref(self.offsets[op])}")

    def load_array_base(self, array: Symbol, reg: str) -> None:
        """Deja en reg la dirección de array[0]:
            global         la   reg, v_datos       la etiqueta es la dirección
            local          addi reg, s0, -32       vive en el marco: es s0 + su offset
            parámetro      lw   reg, -12(s0)       su hueco guarda la dirección que pasó quien llamó"""
        if is_global(array):
            self.emit(f"la {reg}, {asm_name(array)}")
        elif array.kind == SymKind.ARRAY:
            self.add_imm(reg, "s0", self.offsets[Var(array)])
        else:                                      # PARAM_ARRAY
            self.emit(f"lw {reg}, {self.frame_ref(self.offsets[Var(array)])}")

    def element_address(self, array: Var, index: Operand) -> None:
        """Deja en t1 la dirección de array[index], parando el programa si el índice es negativo:
            (index a t1)
            blt  t1, zero, _index_error    índice < 0: terminar con código 1 (el límite superior no se mira)
            slli t1, t1, 2                 en bytes: cada elemento ocupa 4 (desplazar 2 bits = multiplicar por 4)
            (dirección de array[0] a t2)
            add  t1, t1, t2                array[0] + 4·index
        No toca t0, que en un store ya tiene el valor que se va a guardar."""
        self.load_operand(index, "t1")
        self.emit("blt t1, zero, _index_error")
        self.emit("slli t1, t1, 2")
        self.load_array_base(array.symbol, "t2")
        self.emit("add t1, t1, t2")

    def store_result(self, reg: str, dest: Union[Var, Temp]) -> None:
        """Guarda el registro reg en el resultado de una cuádrupla (una variable o un temporal):
            Var global     la  t2, v_x         (t2: solo para esta dirección; reg tiene el valor)
                           sw  reg, 0(t2)
            Var local      sw  reg, -12(s0)
            Temp           sw  reg, -24(s0)"""
        if isinstance(dest, Var) and is_global(dest.symbol):
            self.emit(f"la t2, {asm_name(dest.symbol)}")
            self.emit(f"sw {reg}, 0(t2)")
        else:
            self.emit(f"sw {reg}, {self.frame_ref(self.offsets[dest])}")

    # ---------- cuádruplas ----------

    def gen_binary(self, q: Quad) -> None:
        """r = a op b:  a a t0, b a t1, las instrucciones de la tabla, y t0 a r."""
        self.load_operand(q.arg1, "t0")
        self.load_operand(q.arg2, "t1")
        for instr in BINARY_ASM[q.op]:
            self.emit(instr)
        self.store_result("t0", q.result)

    def gen_unary(self, q: Quad) -> None:
        """r = op a (copy, neg, not):  a a t0, las instrucciones de la tabla, y t0 a r."""
        self.load_operand(q.arg1, "t0")
        for instr in UNARY_ASM[q.op]:
            self.emit(instr)
        self.store_result("t0", q.result)

    def gen_jump(self, q: Quad) -> None:
        """Etiquetas y saltos; la etiqueta va en result. Las del código intermedio ya son únicas en todo el
        programa (_endif3, _while5...), así que se copian tal cual al .s.
            label L               L:
            goto L                j L
            ifFalse a goto L      (a a t0)  beqz t0, L     salta si a es 0 (falso)
            ifTrue a goto L       (a a t0)  bnez t0, L     salta si a no es 0 (cierto); lo usará el || (12.4)"""
        if q.op == "label":
            self.emit_label(q.result)
        elif q.op == "goto":
            self.emit(f"j {q.result}")
        else:
            self.load_operand(q.arg1, "t0")
            branch = "beqz" if q.op == "iffalse" else "bnez"
            self.emit(f"{branch} t0, {q.result}")

    def gen_param(self, q: Quad) -> None:
        """param a: no emite nada todavía, solo apunta el argumento. Se cargará en a0, a1... al llegar el call;
        hacerlo aquí no serviría, porque entre un param y otro podría haber otras cuentas que usasen esos registros."""
        self.pending_params.append(q.arg1)

    def gen_call(self, q: Quad) -> None:
        """r = call f, n. Los argumentos pendientes van a a0, a1... y el resultado vuelve en a0:
            (argumentos a a0, a1...)
            call f_<f>      salta a la función y deja en ra adónde volver
            (a0 a r)        solo si la función no es void
        Quien es llamado puede machacar t0..t2 y a0..a7, pero aquí no se pierde nada: entre una cuádrupla y
        la siguiente todos los valores están en memoria, nunca en registros.

        output no es una función del programa sino un servicio de Ripes:
            (argumento a a0)
            li a7, 1        ecall 1: imprimir el entero de a0
            ecall
            li a0, 10       ecall 11: imprimir el carácter de a0 (10 = salto de línea)
            li a7, 11
            ecall
        input tampoco: llama a la rutina _input (ver INPUT_ROUTINE) y guarda a0 en r."""
        args, self.pending_params = self.pending_params, []
        f = q.arg1
        assert isinstance(f, Symbol)               # en call, arg1 siempre es la ficha de la función
        if f.name == "output":
            self.load_operand(args[0], "a0")
            self.emit("li a7, 1")
            self.emit("ecall")
            self.emit("li a0, 10")
            self.emit("li a7, 11")
            self.emit("ecall")
            return
        if f.name == "input":                      # rutina _input, que se añade al final del .s
            self.emit("call _input")
            self.store_result("a0", q.result)
            return
        for i, arg in enumerate(args):
            self.load_operand(arg, f"a{i}")
        self.emit(f"call {asm_name(f)}")
        if q.result is not None:
            self.store_result("a0", q.result)

    def gen_return(self, q: Quad) -> None:
        """return a:  a a a0 (ahí espera el valor quien llamó) y salto al epílogo, que deshace el marco y vuelve.
        return:    solo el salto."""
        if q.arg1 is not None:
            self.load_operand(q.arg1, "a0")
        self.emit(f"j {self.end_label}")

    def gen_array_load(self, q: Quad) -> None:
        """r = v[i]:  dirección de v[i] a t1, el elemento a t0, y t0 a r."""
        self.element_address(q.arg1, q.arg2)
        self.emit("lw t0, 0(t1)")
        self.store_result("t0", q.result)

    def gen_array_store(self, q: Quad) -> None:
        """v[i] = a:  a a t0 (primero: element_address no toca t0), dirección de v[i] a t1, y t0 a memoria."""
        self.load_operand(q.arg1, "t0")
        self.element_address(q.result, q.arg2)
        self.emit("sw t0, 0(t1)")

    # ---------- reparto y funciones ----------

    def gen_quad(self, q: Quad) -> None:
        """Manda cada cuádrupla al método que la traduce, según su op."""
        if q.op in BINARY_OPS:
            self.gen_binary(q)
        elif q.op in UNARY_ASM:                     # copy, neg, not
            self.gen_unary(q)
        elif q.op == "label" or q.op in JUMP_OPS:   # label, goto, iffalse, iftrue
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
        """Una función entera: repartir su marco, prólogo, sus cuádruplas una a una y epílogo."""
        self.layout_frame(func)
        self.end_label = f"_end_{func.symbol.name}"
        self.prologue(func)
        for q in func.quads:
            if q.op != "label":                    # (una etiqueta ya se ve tal cual)
                self.lines.append(f"    # {q}")  # la cuádrupla como comentario, para seguir el .s en Ripes
            self.gen_quad(q)
        self.epilogue()

    # ---------- el fichero entero ----------

    def generate(self) -> str:
        """Monta el .s completo y lo devuelve como texto:
            .data           una etiqueta por global: .word 0 si es simple, .zero 4n si es un array de n
            .text           el arranque: llamar a main y, cuando vuelva, terminar (ecall 10). Va primero
                            porque Ripes empieza a ejecutar en la primera instrucción de .text
            funciones       una tras otra
            _index_error    terminar con código 1 (ecall 93); los accesos a array con índice negativo
                            saltan aquí (paso 11)
            _input          solo si el programa llama a input; su hueco _input_buf va en .data"""
        uses_input = any(q.op == "call" and isinstance(q.arg1, Symbol) and q.arg1.name == "input"
                         for func in self.program.functions for q in func.quads)
        self.lines = []
        if self.program.globals or uses_input:
            self.lines.append(".data")
            for g in self.program.globals:
                # array_size es Optional en Symbol, pero en un ARRAY siempre tiene valor
                space = f".zero {4 * g.array_size}" if g.kind == SymKind.ARRAY else ".word 0"  # pyright: ignore[reportOperatorIssue]
                self.lines.append(f"{asm_name(g)}: {space}")
            if uses_input:
                self.lines.append("_input_buf: .zero 16")       # la línea que lee input
            self.lines.append("")
        self.lines.append(".text")
        self.emit("call f_main")
        self.emit("li a7, 10")
        self.emit("ecall")
        for func in self.program.functions:
            self.lines.append("")
            self.gen_function(func)
        self.lines.append("")
        self.emit_label("_index_error")
        self.emit("li a0, 1")
        self.emit("li a7, 93")
        self.emit("ecall")
        if uses_input:
            self.lines.append("")
            self.lines.append(INPUT_ROUTINE)
        return "\n".join(self.lines) + "\n"
