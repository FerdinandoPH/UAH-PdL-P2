import sys
from pathlib import Path
from typing import override
import tkinter as tk
from tkinter import filedialog

RUTA_CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(RUTA_CARPETA / "antlr_output")) # Para añadir los .py generados por ANTLR
from antlr4 import CommonTokenStream, FileStream
from antlr4.error.ErrorListener import ErrorListener
from arbol_antlr import arbol_antlr
from ptcgLexer import ptcgLexer
from ptcgParser import ptcgParser

CARPETA_SALIDA = "arboles_ptcg"


class Errores(ErrorListener):
    def __init__(self, tipo):
        self.tipo, self.lista = tipo, []
    @override
    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        self.lista.append(f"Error {self.tipo} en {line}:{column}: {msg}")


def parsear(fichero):
    """Devuelve (parser, árbol, errores) de `fichero`."""
    l = ptcgLexer(FileStream(str(fichero), encoding="utf-8"))
    err_lexer = Errores("léxico")
    l.removeErrorListeners()
    l.addErrorListener(err_lexer)
    p = ptcgParser(CommonTokenStream(l))
    err_parser = Errores("sintáctico")
    p.removeErrorListeners()
    p.addErrorListener(err_parser)
    arbol = p.game()
    return p, arbol, err_lexer.lista + err_parser.lista


def buscar_logs(args):
    for arg in map(Path, args):
        if arg.is_dir():
            # Los .txt de salida también acaban en .txt: hay que saltarse las carpetas de resultados
            yield from sorted(f for f in arg.rglob("*.txt") if CARPETA_SALIDA not in f.parts)
        elif arg.suffix == ".txt" and arg.is_file():
            yield arg
        else:
            print(f"Ignorado (no es un .txt ni una carpeta): {arg}")


def generar(fichero):
    salida = fichero.parent / CARPETA_SALIDA
    (salida / "txt").mkdir(parents=True, exist_ok=True)
    (salida / "png").mkdir(parents=True, exist_ok=True)
    png = salida / "png" / f"{fichero.stem}.png"
    p, arbol, errores = parsear(fichero)
    if errores:
        (salida / "txt" / f"{fichero.stem}.txt").write_text("\n".join(errores), encoding="utf-8")
        png.unlink(missing_ok=True) # No dejar el árbol de una versión anterior sin errores
        print(f"{fichero}: {len(errores)} error(es)")
        return
    (salida / "txt" / f"{fichero.stem}.txt").write_text(arbol.toStringTree(recog=p), encoding="utf-8")
    arbol_antlr(arbol, p, compactar=True).guardar(png) # Una partida entera tiene miles de nodos
    print(f"{fichero}: OK")


def elegir_ficheros():
    raiz = tk.Tk()
    raiz.withdraw()
    raiz.attributes("-topmost", True) # Que el diálogo salga por delante de la consola
    ficheros = filedialog.askopenfilenames(parent=raiz, title="Elige uno o varios logs de Pokémon TCG Live", initialdir=RUTA_CARPETA / "logs",
                                           filetypes=[("Logs de Pokémon TCG Live", "*.txt"), ("Todos los ficheros", "*.*")])
    raiz.destroy()
    return list(ficheros) # [] si se cancela


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 1:
        # Sin argumentos: elegir los ficheros con un diálogo
        args = elegir_ficheros()
        if not args:
            sys.exit("No se ha elegido ningún fichero.")
    for fichero in buscar_logs(args):
        generar(fichero)
