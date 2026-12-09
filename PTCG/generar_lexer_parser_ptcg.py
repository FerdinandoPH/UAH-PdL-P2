"""Genera el lexer, el parser y el Listener en Python de ptcg.g4 en la carpeta antlr_output/.

Uso (desde cualquier carpeta, con el venv activado), cada vez que cambie el .g4:
    python PTCG/generar_lexer_parser_ptcg.py
"""
import subprocess
import sys
from pathlib import Path

RUTA_ARCHIVO = Path(__file__).resolve().parent  # carpeta PTCG/
antlr4 = Path(sys.executable).parent / "antlr4"  # el antlr4 instalado en el venv
comando = [str(antlr4), "-v", "4.13.2", "-Dlanguage=Python3", "-encoding", "utf-8", "-o", "antlr_output", "ptcg.g4"]
if subprocess.run(comando, cwd=RUTA_ARCHIVO).returncode != 0:
    sys.exit("Error generando ptcg.g4")
