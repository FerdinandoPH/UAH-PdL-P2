"""Genera el lexer y el parser en Python de Cminus.g4 y Cminus_extra.g4 en la carpeta antlr_output/.

Uso (desde cualquier carpeta, con el venv activado), cada vez que cambie un .g4:
    python Cminus/generar_lexer_parser_Cminus.py
"""
import subprocess
import sys
from pathlib import Path

RUTA_ARCHIVO = Path(__file__).resolve().parent  # carpeta Cminus/
antlr4 = Path(sys.executable).parent / "antlr4"  # el antlr4.exe instalado en el venv
for gramatica in ["Cminus.g4", "Cminus_extra.g4"]:
    comando = [str(antlr4), "-v", "4.13.2", "-Dlanguage=Python3", "-visitor", "-o", "antlr_output", gramatica]
    if subprocess.run(comando, cwd=RUTA_ARCHIVO).returncode != 0:
        sys.exit(f"Error generando {gramatica}")
