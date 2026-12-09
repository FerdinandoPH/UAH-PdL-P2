"""Dibuja árboles sintácticos de ANTLR con matplotlib: en una ventana o guardados como imagen.

Uso:
    from arbol_antlr import arbol_antlr
    arbol = parser.program()                      # o cualquier subárbol (un turn, una action...)
    dibujo = arbol_antlr(arbol, parser)
    dibujo.mostrar()                              # ventana con zoom y desplazamiento
    dibujo.guardar("arbol.png")                   # también .svg o .pdf

Opciones:
    compactar=True   junta las cadenas de reglas con un solo hijo (a › b › c) en un nodo
    max_prof=N       corta el árbol a partir de la profundidad N
"""
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, PathPatch
from matplotlib.path import Path as Trazo
from antlr4.tree.Tree import ErrorNodeImpl, TerminalNodeImpl

# Medidas en pulgadas: el eje usa pulgadas como unidad, así el texto siempre cabe en su caja
ANCHO_CARACTER = 0.075
RELLENO = 0.1
ALTO_CAJA = 0.3
SEPARACION = 0.12
ALTO_NIVEL = 0.75
MARGEN = 0.3
TAM_LETRA = 9
MAX_CARACTERES = 40
MAX_PIXELES = 100_000_000  # por encima de esto se baja el dpi del PNG para no agotar la memoria

FONDO = "#FAFAF9"
ARISTA = "#CBD5E1"
ESTILOS = {  # tipo: (relleno, texto, fuente)
    "regla": ("#E0E7FF", "#3730A3", "sans-serif"),
    "token": ("#D1FAE5", "#065F46", "monospace"),
    "eof": ("#E5E7EB", "#4B5563", "monospace"),
    "error": ("#FEE2E2", "#991B1B", "monospace"),
    "cortado": ("#F3F4F6", "#6B7280", "sans-serif"),
}


class _Nodo:
    def __init__(self, texto, tipo, hijos=()):
        texto = texto.replace("\r\n", "⏎").replace("\n", "⏎").replace("\r", "⏎").replace("\t", "⇥")
        if len(texto) > MAX_CARACTERES:
            texto = texto[:MAX_CARACTERES - 1] + "…"
        self.texto, self.tipo, self.hijos = texto, tipo, list(hijos)
        self.ancho = len(self.texto) * ANCHO_CARACTER + 2 * RELLENO
        self.x = self.y = 0.0


class arbol_antlr:
    def __init__(self, arbol, parser, compactar=False, max_prof=None):
        self.reglas = parser.ruleNames
        self.compactar, self.max_prof = compactar, max_prof
        self.raiz = self._convertir(arbol, 0)
        self.prof_maxima = 0
        self.ancho = self._colocar(self.raiz, MARGEN, 0) + MARGEN
        self.alto = 2 * MARGEN + self.prof_maxima * ALTO_NIVEL

    ###########################################################################
    ###                        DE ANTLR A NODOS PROPIOS                     ###
    ###########################################################################

    def _convertir(self, nodo, prof):
        if isinstance(nodo, ErrorNodeImpl):
            return _Nodo(nodo.getText(), "error")
        if isinstance(nodo, TerminalNodeImpl):
            texto = nodo.getText()
            return _Nodo(texto, "eof" if texto == "<EOF>" else "token")
        nombres = [self.reglas[nodo.getRuleIndex()]]
        if self.compactar:
            while nodo.getChildCount() == 1 and not isinstance(nodo.getChild(0), TerminalNodeImpl):
                nodo = nodo.getChild(0)
                nombres.append(self.reglas[nodo.getRuleIndex()])
        etiqueta = " › ".join(nombres) if len(nombres) <= 2 else f"{nombres[0]} › … › {nombres[-1]}"
        if self.max_prof is not None and prof >= self.max_prof and nodo.getChildCount() > 0:
            return _Nodo(etiqueta + " …", "cortado")
        hijos = [self._convertir(h, prof + 1) for h in nodo.getChildren()] if nodo.getChildCount() else []
        return _Nodo(etiqueta, "regla", hijos)

    ###########################################################################
    ###                               POSICIONES                            ###
    ###########################################################################

    def _ancho_subarbol(self, nodo):
        if not hasattr(nodo, "ancho_subarbol"):
            hijos = sum(self._ancho_subarbol(h) for h in nodo.hijos) + SEPARACION * (len(nodo.hijos) - 1)
            nodo.ancho_subarbol = max(nodo.ancho, hijos)
        return nodo.ancho_subarbol

    def _colocar(self, nodo, izquierda, prof):
        """Coloca el subárbol de `nodo` empezando en `izquierda` y devuelve dónde termina."""
        self.prof_maxima = max(self.prof_maxima, prof)
        total = self._ancho_subarbol(nodo)
        nodo.y = -(MARGEN + prof * ALTO_NIVEL)
        if not nodo.hijos:
            nodo.x = izquierda + total / 2
            return izquierda + total
        # Hijos centrados bajo el padre si el padre es más ancho que ellos
        hijos = sum(self._ancho_subarbol(h) for h in nodo.hijos) + SEPARACION * (len(nodo.hijos) - 1)
        x = izquierda + (total - hijos) / 2
        for h in nodo.hijos:
            x = self._colocar(h, x, prof + 1) + SEPARACION
        nodo.x = (nodo.hijos[0].x + nodo.hijos[-1].x) / 2
        return izquierda + total

    ###########################################################################
    ###                                 DIBUJO                              ###
    ###########################################################################

    def _dibujar(self, fig, ancho_vista, alto_vista):
        fig.set_facecolor(FONDO)
        ax = fig.add_axes((0, 0, 1, 1))
        ax.set_facecolor(FONDO)
        ax.set_axis_off()
        ax.set_aspect("equal", adjustable="datalim")
        textos = []
        pendientes = [self.raiz]
        while pendientes:
            nodo = pendientes.pop()
            for h in nodo.hijos:
                self._dibujar_arista(ax, nodo, h)
                pendientes.append(h)
            relleno, color, fuente = ESTILOS[nodo.tipo]
            ax.add_patch(FancyBboxPatch((nodo.x - nodo.ancho / 2, nodo.y - ALTO_CAJA / 2), nodo.ancho, ALTO_CAJA,
                                        boxstyle="round,pad=0,rounding_size=0.08",
                                        facecolor=relleno, edgecolor="none", zorder=2))
            textos.append(ax.text(nodo.x, nodo.y, nodo.texto, ha="center", va="center", color=color,
                                  family=fuente, fontsize=TAM_LETRA, zorder=3, parse_math=False))
        # Vista inicial: arriba, centrada en la raíz
        x0 = min(max(self.raiz.x - ancho_vista / 2, 0), max(self.ancho - ancho_vista, 0))
        ax.set_xlim(x0, x0 + ancho_vista)
        ax.set_ylim(-alto_vista, 0)
        return ax, textos

    def _dibujar_arista(self, ax, padre, hijo):
        y0, y1 = padre.y - ALTO_CAJA / 2, hijo.y + ALTO_CAJA / 2
        medio = (y0 + y1) / 2
        curva = Trazo([(padre.x, y0), (padre.x, medio), (hijo.x, medio), (hijo.x, y1)],
                      [Trazo.MOVETO, Trazo.CURVE4, Trazo.CURVE4, Trazo.CURVE4])
        ax.add_patch(PathPatch(curva, facecolor="none", edgecolor=ARISTA, linewidth=1.2, zorder=1))

    def guardar(self, fichero, dpi=200):
        """Guarda el árbol completo. La extensión decide el formato (.png, .svg, .pdf...)."""
        fig = Figure(figsize=(self.ancho, self.alto))
        self._dibujar(fig, self.ancho, self.alto)
        dpi = min(dpi, (MAX_PIXELES / (self.ancho * self.alto)) ** 0.5)
        fig.savefig(fichero, dpi=dpi, facecolor=FONDO)

    def mostrar(self, ancho_ventana=14, alto_ventana=8):
        """Abre una ventana con el árbol a tamaño real. Con la barra de herramientas se puede mover y hacer zoom."""
        import matplotlib.pyplot as plt
        ancho, alto = min(self.ancho, ancho_ventana), min(self.alto, alto_ventana)
        fig = plt.figure(figsize=(ancho, alto))
        if fig.canvas.manager is not None:
            fig.canvas.manager.set_window_title("Árbol sintáctico")
        ax, textos = self._dibujar(fig, ancho, alto)

        def ajustar_letra(ax):  # el texto va en puntos y no escala solo con el zoom
            escala = ancho / (ax.get_xlim()[1] - ax.get_xlim()[0])
            for t in textos:
                t.set_fontsize(TAM_LETRA * escala)
                t.set_visible(TAM_LETRA * escala >= 2)
        ax.callbacks.connect("xlim_changed", ajustar_letra)
        plt.show()
