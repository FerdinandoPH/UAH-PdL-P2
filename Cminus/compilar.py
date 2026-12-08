"""Compilador de C- a RISC-V (Ripes).

Uso (con el venv activado):
    python Cminus/compilar.py programa.c [salida.s] [--ir] [--sin-opt]
Sin salida, escribe programa.s junto al .c. Si hay errores, los muestra todos y no genera código.
Con --ir, muestra además el código intermedio (cuádruplas), ya optimizado.
Con --sin-opt, no optimiza: para comparar el código y medir en Ripes el efecto de las optimizaciones.
"""
import sys
from pathlib import Path
from antlr4 import FileStream, CommonTokenStream
from antlr4.error.ErrorListener import ErrorListener

# Todos los módulos importan lo generado por ANTLR con el prefijo antlr_output., para que exista una sola
# copia de cada clase (con dos copias, los isinstance del semántico fallarían sin avisar).
from antlr_output.Cminus_extraLexer import Cminus_extraLexer as CminusLexer
from antlr_output.Cminus_extraParser import Cminus_extraParser as CminusParser
from semantic_visitor import SemanticVisitor
from ir_generator import IRGenerator
from optimizer import optimize
from riscv_backend import RiscVBackend


class ColectorErrores(ErrorListener):

    def __init__(self, tipo: str) -> None:
        self.tipo: str = tipo
        self.errores: list[str] = []

    def syntaxError(self, recognizer, offendingSymbol, line: int, column: int, msg: str, e) -> None:
        self.errores.append(f"Error {self.tipo} (línea {line}): {msg}")


def compilar(ruta_c: str, ruta_s: str, mostrar_ir: bool = False, optimizar: bool = True) -> bool:
    lexer = CminusLexer(FileStream(ruta_c, encoding="utf-8"))
    err_lex = ColectorErrores("léxico")
    lexer.removeErrorListeners()
    lexer.addErrorListener(err_lex)
    parser = CminusParser(CommonTokenStream(lexer))
    err_sin = ColectorErrores("sintáctico")
    parser.removeErrorListeners()
    parser.addErrorListener(err_sin)
    arbol = parser.program()

    errores = err_lex.errores + err_sin.errores
    if not errores:                  # el semántico solo tiene sentido sobre un árbol correcto
        sem = SemanticVisitor()
        sem.visit(arbol)
        errores = sem.errors
    if errores:
        print("\n".join(errores))
        return False
    # visit() de ANTLR está declarado como si no devolviera nada, pero visitProgram devuelve el IRProgram
    programa_ir = IRGenerator(sem.annotations).visit(arbol)
    if optimizar:
        optimize(programa_ir)  # pyright: ignore[reportArgumentType]
    if mostrar_ir:
        print(programa_ir)
    Path(ruta_s).write_text(RiscVBackend(programa_ir).generate(), encoding="utf-8")  # pyright: ignore[reportArgumentType]
    print(f"OK: {ruta_s}")
    return True


if __name__ == "__main__":
    opciones = [a for a in sys.argv[1:] if a.startswith("--")]
    rutas = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not rutas:
        sys.exit(__doc__)
    c = rutas[0]
    s = rutas[1] if len(rutas) > 1 else str(Path(c).with_suffix(".s"))
    sys.exit(0 if compilar(c, s, mostrar_ir="--ir" in opciones, optimizar="--sin-opt" not in opciones) else 1)
