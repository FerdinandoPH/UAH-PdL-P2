"""Plantillas narrativas (estilo crónica en español, pasado y tercera persona)
y utilidades de concordancia lingüística para el traductor de PTCG.
"""
from collections import Counter
from typing import Dict, List, Tuple


NUMEROS_PALABRA: Dict[int, str] = {
    2: "dos",
    3: "tres",
    4: "cuatro",
    5: "cinco",
    6: "seis",
    7: "siete",
    8: "ocho",
    9: "nueve",
    10: "diez",
}

CONDICIONES_ES: Dict[str, str] = {
    "Poisoned": "envenenado",
    "Burned": "quemado",
    "Asleep": "dormido",
    "Confused": "confundido",
    "Paralyzed": "paralizado",
}

TIPOS_ES: Dict[str, str] = {
    "Grass": "Planta",
    "Fighting": "Lucha",
    "Psychic": "Psíquico",
    "Metal": "Metálico",
    "Fire": "Fuego",
    "Water": "Agua",
    "Lightning": "Rayo",
    "Darkness": "Oscuro",
}

# Palabras españolas comunes (artículos, preposiciones, verbos) que pasan a minúscula
# tras un conector o apertura. Los nombres propios nunca están aquí.
INICIOS_MINUSCULIZABLES = (
    "El ", "La ", "Los ", "Las ", "Un ", "Una ", "Su ", "Sus ", "Se ", "Con ",
    "Tras ", "Mediante ", "Gracias ", "Para ", "También ", "Sin ", "Ambos ",
    "Primer ", "Gran ", "Además ", "Como ", "En ", "Al ", "Por ",
    # Verbos en pretérito indefinido / imperfecto usados con sujeto tácito
    "Abrió ", "Aceleró ", "Acopló ", "Activó ", "Adelantó ", "Añadió ",
    "Aprovechó ", "Arrastró ", "Asestó ", "Atacó ", "Bajó ", "Barajó ",
    "Buscó ", "Cambió ", "Cargó ", "Castigó ", "Cerró ", "Cobró ", "Colocó ",
    "Completó ", "Consiguió ", "Curó ", "Desató ", "Descargó ", "Descartó ",
    "Desplegó ", "Devolvió ", "Dio ", "Ejecutó ", "Eligió ", "Empleó ",
    "Encadenó ", "Envió ", "Equipó ", "Estrenó ", "Evolucionó ", "Forzó ",
    "Fulminó ", "Golpeó ", "Hizo ", "Igualó ", "Impactó ", "Incorporó ",
    "Intercambió ", "Jugó ", "Lanzó ", "Llevó ", "Mandó ", "Movió ", "Obligó ",
    "Optó ", "Pasó ", "Probó ", "Puso ", "Recicló ", "Reclamó ", "Recogió ",
    "Recuperó ", "Recurrió ", "Reforzó ", "Relevó ", "Renovó ", "Replegó ",
    "Rescató ", "Retiró ", "Robó ", "Sacó ", "Sacrificó ", "Sacudió ",
    "Situó ", "Sufrió ", "Sumó ", "Sustituyó ", "Tanteó ", "Tomó ",
    "Trasladó ", "Tuvo ", "Unió ", "Utilizó ", "Vació ", "Vinculó ",
)


# -------------------------------------------------------------------------
# UTILIDADES DE CONCORDANCIA Y FORMATO
# -------------------------------------------------------------------------
def conjuncion_y(siguiente: str) -> str:
    """Usa 'e' antes de sonido /i/ (Ivysaur, Iris, Hilda) y 'y' en el resto."""
    s = siguiente.strip().lower()
    if not s:
        return "y"
    if s.startswith(("i", "í")):
        return "y" if len(s) >= 2 and s[1] in "aeouáéóú" else "e"
    if s.startswith(("hi", "hí")):
        return "y" if len(s) >= 3 and s[2] in "aeouáéóú" else "e"
    return "y"


def enumerar(items: List[str]) -> str:
    """Formatea ['A', 'B', 'C'] -> 'A, B y C' (o 'e' cuando corresponde)."""
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    conj = conjuncion_y(items[-1])
    if len(items) == 2:
        return f"{items[0]} {conj} {items[1]}"
    return ", ".join(items[:-1]) + f" {conj} {items[-1]}"


def contar_y_enumerar(items: List[str]) -> str:
    """Agrupa elementos repetidos conservando orden: ['A', 'A', 'B'] -> 'dos A y B'."""
    if not items:
        return ""
    conteo = Counter(items)
    partes: List[str] = []
    for item, n in conteo.items():
        if n == 1:
            partes.append(item)
        else:
            cant = numero(n)
            partes.append(f"{cant} {item}")
    return enumerar(partes)


def contraer_articulos(texto: str) -> str:
    """Aplica las contracciones obligatorias del español ('a el' -> 'al', 'de el' -> 'del')."""
    return texto.replace(" a el ", " al ").replace(" de el ", " del ")


def numero(n: int) -> str:
    """Del 2 al 10 en letra ('tres'), el resto en cifra."""
    return NUMEROS_PALABRA.get(n, str(n))


def cartas_str(n: int) -> str:
    return "una carta" if n == 1 else f"{numero(n)} cartas"


def premios_str(n: int) -> str:
    return "un premio" if n == 1 else f"{numero(n)} premios"


def contadores_str(n: int) -> str:
    return "un contador de daño" if n == 1 else f"{numero(n)} contadores de daño"


def energias_str(n: int) -> str:
    return "una energía" if n == 1 else f"{numero(n)} energías"


def turnos_str(n: int) -> str:
    return "un turno" if n == 1 else f"{numero(n)} turnos"


def pokemon_rival_str(n: int) -> str:
    return "un Pokémon rival" if n == 1 else f"{numero(n)} Pokémon rivales"


def cara_moneda_str(cara: str, n: int) -> str:
    if cara == "cara":
        return "cara" if n == 1 else "caras"
    return "cruz" if n == 1 else "cruces"


def traducir_condicion(cond: str) -> str:
    return CONDICIONES_ES.get(cond, cond)


def traducir_tipo(tipo: str) -> str:
    return TIPOS_ES.get(tipo, tipo)


def capitalizar_frase(texto: str) -> str:
    return texto[0].upper() + texto[1:] if texto else texto


def minusculizar_si_procede(texto: str) -> str:
    """Pasa a minúscula inicial únicamente palabras comunes del español."""
    if texto.startswith(INICIOS_MINUSCULIZABLES):
        return texto[0].lower() + texto[1:]
    return texto


def aplicar_sujeto(sujeto: str, frase_sin_sujeto: str) -> str:
    """Antepone el nombre del jugador si no es sujeto tácito, o capitaliza el verbo."""
    if sujeto:
        return f"{sujeto} {frase_sin_sujeto}"
    return capitalizar_frase(frase_sin_sujeto)


# -------------------------------------------------------------------------
# BANCO DE PLANTILLAS (ESTILO CRÓNICA, GÉNERO NEUTRO, SIN GERUNDIOS DE POSTERIORIDAD)
# -------------------------------------------------------------------------
CONECTORES: List[str] = [
    "Acto seguido,",
    "A continuación,",
    "Además,",
    "Sin perder tiempo,",
    "Seguidamente,",
    "A renglón seguido,",
]

INTRO_PRIMERO: List[str] = [
    "El encuentro enfrentó a {j1} y {j2}. {ganador} ganó el lanzamiento inicial de moneda y decidió abrir la partida.",
    "{j1} y {j2} se vieron las caras en un duelo en el que {ganador} se llevó el sorteo inicial y tomó el primer turno.",
    "La partida entre {j1} y {j2} comenzó con fortuna para {ganador} en la moneda inicial, lo que le dio la iniciativa en el primer turno.",
]

INTRO_SEGUNDO: List[str] = [
    "El duelo enfrentó a {j1} y {j2}. {ganador} ganó el lanzamiento de moneda, pero prefirió ceder el primer turno a {primero}.",
    "{j1} y {j2} se midieron en una partida en la que {ganador} se impuso en el sorteo inicial y optó por salir en segundo lugar, dejando la apertura en manos de {primero}.",
    "Arrancó el choque entre {j1} y {j2}: {ganador} acertó la moneda inicial y cedió la salida a {primero}.",
]

# Cuando el orden lo decide quien perdió la moneda (las plantillas anteriores suponen que lo elige el ganador)
INTRO_DECIDE_OTRO: List[str] = [
    "El encuentro enfrentó a {j1} y {j2}. {ganador} ganó el lanzamiento inicial de moneda, y fue {primero} quien abrió la partida.",
    "{j1} y {j2} se vieron las caras en un duelo con sorteo inicial para {ganador} y primer turno para {primero}.",
]

INTRO_MESA: List[str] = [
    "Sobre el tablero,",
    "De salida,",
    "En la formación inicial,",
]

APERTURA_T1: List[str] = [
    "En el primer turno,",
    "Para abrir la contienda,",
    "En el arranque del encuentro,",
]

APERTURA_FINAL: List[str] = [
    "En el turno {n}, definitivo para el desenlace,",
    "Llegado el decisivo turno {n},",
    "En el turno {n}, último del duelo,",
]

APERTURA_DESARROLLO: List[str] = [
    "Turno {n} de preparación para {jugador}:",
    "En el turno {n},",
    "Llegado el turno {n},",
]

APERTURA_NORMAL: List[str] = [
    "Turno {n} ({jugador}):",
    "En el turno {n},",
    "Llegado el turno {n},",
]

TURNO_VACIO_ROBO: List[str] = [
    "En el turno {n}, {jugador} robó carta y cedió el paso sin realizar más movimientos.",
    "Turno {n} de trámite para {jugador}: robó carta y dio por concluida su intervención.",
    "Sin grandes novedades en el turno {n}: {jugador} robó y pasó el turno de inmediato.",
]

TURNO_VACIO_SIN_ROBO: List[str] = [
    "En el turno {n}, {jugador} dio paso al rival sin realizar jugadas.",
    "Turno {n} sin acciones destacables por parte de {jugador}.",
]

TURNO_FINAL_DECKOUT: List[str] = [
    "Al inicio del turno {n}, {jugador} ya no disponía de cartas en el mazo para efectuar el robo obligatorio.",
    "En el arranque del turno {n}, el mazo de {jugador} quedó vacío al intentar robar, lo que selló el final del encuentro.",
]

TURNO_FINAL_RENDICION: List[str] = [
    "Al llegar al turno {n}, {jugador} decidió no continuar y concedió la partida.",
    "En el turno {n}, {jugador} optó por la rendición antes de realizar nuevas jugadas.",
]

# Cuando se rinde el rival del jugador que tiene el turno
TURNO_FINAL_RENDICION_RIVAL: List[str] = [
    "En el turno {n}, antes de que {jugador} hiciera ninguna jugada, {perdedor} decidió no continuar y concedió la partida.",
    "El turno {n} de {jugador} no llegó a disputarse, porque {perdedor} optó por la rendición.",
]

# Acciones de desarrollo y tablero (se formatean con aplicar_sujeto(suj, ...))
PLANTILLAS_BANCA: List[str] = [
    "bajó a la banca a {lista}.",
    "desplegó en su banca a {lista}.",
    "reforzó su banca con {lista}.",
]

PLANTILLAS_JUGAR_ACTIVO: List[str] = [
    "situó directamente a {pokemon} en el puesto activo.",
    "envió de inmediato a {pokemon} a primera línea.",
    "colocó a {pokemon} en el puesto activo.",
]

PLANTILLAS_ESTADIO: List[str] = [
    "puso en juego el estadio {carta}.",
    "cambió el escenario con el estadio {carta}.",
    "desplegó el estadio {carta}.",
]

PLANTILLAS_USAR_ESTADIO: List[str] = [
    "aprovechó el efecto del estadio {carta}.",
    "activó el estadio {carta}.",
    "recurrió al efecto de {carta}.",
]

PLANTILLAS_ENTRENADOR: List[str] = [
    "jugó {carta}.",
    "recurrió a {carta}.",
    "utilizó {carta}.",
]

PLANTILLAS_ENTRENADOR_RENOVAR: List[str] = [
    "jugó {carta}, devolvió {devueltas} al mazo y robó {robadas}.",
    "renovó su mano con {carta}: devolvió {devueltas} al mazo y tomó {robadas}.",
    "utilizó {carta} para barajar {devueltas} en el mazo y hacerse con {robadas}.",
]

PLANTILLAS_ENTRENADOR_DESCARTE_ROBO: List[str] = [
    "jugó {carta}, descartó {descartadas} y buscó {robadas}.",
    "se deshizo de {descartadas} mediante {carta} para añadir {robadas} a su mano.",
    "empleó {carta} y sacrificó {descartadas} para hacerse con {robadas}.",
]

PLANTILLAS_ENTRENADOR_ROBO: List[str] = [
    "jugó {carta} y se hizo con {que}.",
    "añadió {que} a su mano mediante {carta}.",
    "empleó {carta} para buscar {que}.",
]

PLANTILLAS_ENTRENADOR_BANCA: List[str] = [
    "jugó {carta} y llevó directamente a {lista} a la banca.",
    "incorporó a {lista} en su banca gracias a {carta}.",
    "utilizó {carta} para poblar su banca con {lista}.",
]

PLANTILLAS_ENTRENADOR_BARAJAR: List[str] = [
    "jugó {carta} para devolver {que} al mazo.",
    "recicló {que} de vuelta al mazo con {carta}.",
    "empleó {carta} y barajó {que} en el mazo.",
]

PLANTILLAS_ENTRENADOR_EVO: List[str] = [
    "empleó {carta} para evolucionar a {de} en {a} {donde}.",
    "hizo evolucionar a {de} en {a} {donde} con la ayuda de {carta}.",
    "aceleró la evolución de {de} a {a} {donde} mediante {carta}.",
]

PLANTILLAS_ENTRENADOR_RECUP: List[str] = [
    "jugó {carta} para recuperar {que} a su mano.",
    "rescató {que} hacia su mano con {carta}.",
    "recurrió a {carta} y devolvió {que} a su mano.",
]

PLANTILLAS_ENTRENADOR_CAMBIO_PROPIO: List[str] = [
    "jugó {carta} para llevar a {entra} al puesto activo en lugar de {sale}.",
    "relevó a {sale} por {entra} en primera línea mediante {carta}.",
    "utilizó {carta} e intercambió a {sale} por {entra}.",
]

PLANTILLAS_ENTRENADOR_CAMBIO_PROPIO_IGUAL: List[str] = [
    "jugó {carta} para relevar a {sale} por otro ejemplar desde la banca.",
    "empleó {carta} y sustituyó a su {sale} por otro {entra} de la banca.",
]

PLANTILLAS_ENTRENADOR_CAMBIO_RIVAL: List[str] = [
    "jugó {carta} y forzó la salida del {entra} de {objetivo} en lugar de {sale}.",
    "arrastró al puesto activo al {entra} de {objetivo} mediante {carta}, en sustitución de {sale}.",
    "recurrió a {carta} para obligar a {objetivo} a adelantar a {entra} por {sale}.",
]

PLANTILLAS_ENTRENADOR_CAMBIO_RIVAL_IGUAL: List[str] = [
    "jugó {carta} y obligó a {objetivo} a relevar a su {sale} por otro ejemplar de la banca.",
    "recurrió a {carta} para forzar el intercambio de {sale} por el otro {entra} de {objetivo}.",
]

PLANTILLAS_EVOLUCION: List[str] = [
    "evolucionó a {de} en {a} {donde}.",
    "hizo subir de fase a {de}, que pasó a ser {a} {donde}.",
    "completó la evolución de {de} a {a} {donde}.",
]

PLANTILLAS_ROBO_CON_NOMBRE: List[str] = [
    "añadió {que} a su mano.",
    "se hizo con {que}.",
    "robó {que}.",
]

PLANTILLAS_ROBO_OCULTO: List[str] = [
    "robó {cant}.",
    "sumó {cant} a su mano.",
    "tomó {cant} del mazo.",
]

PLANTILLAS_DESCARTE: List[str] = [
    "descartó {que}.",
    "se desprendió de {que}.",
    "envió {que} al descarte.",
]

PLANTILLAS_RECUPERAR: List[str] = [
    "recuperó {que} a su mano.",
    "devolvió {que} a su mano.",
    "rescató {que} hacia su mano.",
]

PLANTILLAS_HABILIDAD: List[str] = [
    "El {pokemon} de {jugador} activó la habilidad {habilidad}.",
    "{jugador} recurrió a la habilidad {habilidad} de {pokemon}.",
    "{pokemon} puso en marcha {habilidad} para {jugador}.",
]

PLANTILLAS_HABILIDAD_ROBO: List[str] = [
    "La habilidad {habilidad} de {pokemon} permitió a {jugador} hacerse con {que}.",
    "{pokemon} activó {habilidad} y trajo {que} a la mano de {jugador}.",
    "{jugador} usó {habilidad} de {pokemon} para sumar {que}.",
]

PLANTILLAS_HABILIDAD_DESCARTE_ROBO: List[str] = [
    "{pokemon} activó {habilidad}, descartó {descartadas} y permitió a {jugador} robar {robadas}.",
    "Con {habilidad} de {pokemon}, {jugador} se desprendió de {descartadas} y sumó {robadas} a su mano.",
    "La habilidad {habilidad} de {pokemon} cambió {descartadas} por {robadas} para {jugador}.",
]

PLANTILLAS_HABILIDAD_CAMBIO_RIVAL: List[str] = [
    "{pokemon} activó {habilidad} y forzó la salida del {entra} de {objetivo} en lugar de {sale}.",
    "Con la habilidad {habilidad} de {pokemon}, {jugador} obligó a {objetivo} a relevar a {sale} por {entra}.",
]

PLANTILLAS_HABILIDAD_CAMBIO_PROPIO: List[str] = [
    "{pokemon} activó {habilidad} para llevar a {entra} al puesto activo de {jugador} en lugar de {sale}.",
    "Gracias a {habilidad} de {pokemon}, {jugador} relevó a {sale} por {entra} en primera línea.",
]

PLANTILLAS_HABILIDAD_CONTADORES: List[str] = [
    "{pokemon} activó {habilidad} y colocó {contadores} sobre {objetivo}.",
    "Con la habilidad {habilidad} de {pokemon}, {jugador} puso {contadores} en {objetivo}.",
    "La habilidad {habilidad} de {pokemon} descargó {contadores} sobre {objetivo}.",
]

PLANTILLAS_HABILIDAD_ENERGIA: List[str] = [
    "Con {habilidad} de {pokemon}, {accion_energia}",
    "{pokemon} activó {habilidad} y {accion_energia}",
]

PLANTILLAS_RETIRADA_COMPLETA: List[str] = [
    "retiró a {sale} a la banca para dar entrada a {entra}{coste}.",
    "replegó a {sale} y adelantó a {entra} al puesto activo{coste}.",
    "sacó a {sale} de primera línea y situó en su lugar a {entra}{coste}.",
]

PLANTILLAS_RETIRADA_IGUAL: List[str] = [
    "retiró a su {sale} a la banca para dar entrada a otro ejemplar{coste}.",
    "replegó a {sale} y adelantó al otro {entra} desde la banca{coste}.",
]

PLANTILLAS_CAMBIO: List[str] = [
    "El {entra} de {jugador} relevó a {sale} en el puesto activo.",
    "{jugador} intercambió a {sale} por {entra} en primera línea.",
    "{entra} ocupó el puesto activo de {jugador} en lugar de {sale}.",
]

PLANTILLAS_CAMBIO_IGUAL: List[str] = [
    "{jugador} relevó a su {sale} por otro ejemplar desde la banca.",
    "El {sale} de {jugador} cedió el puesto activo a otro {entra} de la banca.",
]

PLANTILLAS_NUEVO_ACTIVO: List[str] = [
    "{jugador} adelantó a {pokemon} al puesto activo.",
    "{jugador} tuvo que enviar a {pokemon} a primera línea.",
    "{pokemon} asumió el puesto activo para {jugador}.",
]

# Verbos de ataque según tramo de daño: tuplas (verbo, preposición hacia el objetivo)
VERBOS_ATAQUE_CERO: List[Tuple[str, str]] = [
    ("ejecutó", "sobre"),
    ("probó suerte con", "contra"),
    ("lanzó", "contra"),
]

VERBOS_ATAQUE_BAJO: List[Tuple[str, str]] = [
    ("tanteó con", "a"),
    ("golpeó con", "a"),
    ("abrió fuego con", "sobre"),
]

VERBOS_ATAQUE_MEDIO: List[Tuple[str, str]] = [
    ("impactó con", "sobre"),
    ("castigó con", "a"),
    ("atacó con", "a"),
]

VERBOS_ATAQUE_ALTO: List[Tuple[str, str]] = [
    ("asestó un contundente", "a"),
    ("descargó un potente", "sobre"),
    ("sacudió con", "a"),
]

VERBOS_ATAQUE_BRUTAL: List[Tuple[str, str]] = [
    ("desató un demoledor", "sobre"),
    ("fulminó con un devastador", "a"),
    ("asestó un brutal", "a"),
]

PLANTILLAS_ATAQUE_SIN_OBJ: List[str] = [
    "{atacante} empleó {ataque}.",
    "{jugador} recurrió al ataque {ataque} de {pokemon}.",
    "{atacante} lanzó {ataque}.",
]

PLANTILLAS_KO_NORMAL: List[str] = [
    "El {pokemon} de {victima} quedó fuera de combate.",
    "El impacto dejó fuera de combate al {pokemon} de {victima}.",
    "El {pokemon} de {victima} no aguantó el golpe y cayó debilitado.",
]

PLANTILLAS_KO_FINAL: List[str] = [
    "El golpe resultó definitivo: el {pokemon} de {victima} cayó fuera de combate y sentenció el duelo.",
    "El {pokemon} de {victima} no resistió el envite y cayó debilitado en la jugada que decidió la partida.",
    "El impacto derribó al {pokemon} de {victima} y puso el punto final al encuentro.",
]

PLANTILLAS_PREMIO_PRIMERO: List[str] = [
    "{jugador} estrenó el marcador al cobrar {premios} ({marcador}).",
    "Primer golpe en el marcador para {jugador}, que tomó {premios} ({marcador}).",
    "{jugador} abrió el marcador al llevarse {premios} ({marcador}).",
]

PLANTILLAS_PREMIO_NORMAL: List[str] = [
    "{jugador} cobró {premios} ({marcador}).",
    "{jugador} sumó {premios} a su cuenta ({marcador}).",
    "{jugador} se anotó {premios} ({marcador}).",
]

PLANTILLAS_PREMIO_MULTIPLE: List[str] = [
    "{jugador} dio un golpe de efecto al cobrar {premios} de una vez ({marcador}).",
    "Gran botín para {jugador}, que se llevó {premios} de golpe ({marcador}).",
    "{jugador} aceleró hacia la victoria con {premios} ({marcador}).",
]

PLANTILLAS_PREMIO_MATCHPOINT: List[str] = [
    "{jugador} se embolsó {premios} y se colocó a un solo premio de cerrar el duelo.",
    "{jugador} tomó {premios} y quedó a una única carta de premio del triunfo.",
]

PLANTILLAS_PREMIO_FINAL: List[str] = [
    "{jugador} reclamó {premios} y cerró definitivamente el marcador.",
    "Con {premios} más, {jugador} vació su fila de premios y selló el triunfo.",
    "{jugador} recogió {premios} y completó todas sus cartas de premio.",
]

PLANTILLAS_CURACION: List[str] = [
    "El {pokemon} de {jugador} curó {n} puntos de daño.",
    "El {pokemon} de {jugador} recuperó {n} puntos de salud.",
    "El {pokemon} de {jugador} se repuso y sanó {n} puntos de daño.",
]

PLANTILLAS_CIERRE: List[str] = [
    "Tras {turnos} de disputa, {ganador} se llevó la victoria frente a {perdedor}{motivo}.",
    "El encuentro concluyó al cabo de {turnos} con el triunfo de {ganador} ante {perdedor}{motivo}.",
    "Después de {turnos}, {ganador} certificó su victoria sobre {perdedor}{motivo}.",
]

MOTIVOS_FIN: Dict[str, List[str]] = {
    "all_prizes": [
        "tras cobrar todas sus cartas de premio",
        "al completar sus seis cartas de premio",
        "después de agotar el marcador de premios",
    ],
    "conceded": [
        "por rendición de su rival",
        "tras la retirada voluntaria de su oponente",
        "al conceder la partida su adversario",
    ],
    "no_bench": [
        "al dejar a su oponente sin Pokémon en la banca",
        "tras barrer el tablero rival sin relevo posible en la banca",
    ],
    "no_bench_backup": [
        "al quedarse su rival sin ningún Pokémon de respaldo en la banca",
        "al no disponer su oponente de relevo en la banca",
    ],
    "inactive": [
        "por inactividad prolongada de su rival",
    ],
    "ko_all": [
        "tras dejar fuera de combate a todos los Pokémon rivales en juego y cobrar todos sus premios",
        "al barrer el tablero rival por completo y agotar sus cartas de premio",
    ],
    "deck_out": [
        "porque su oponente se quedó sin cartas en el mazo para robar",
        "al agotar su rival todas las cartas del mazo",
    ],
    "opponent_prizes": [
        "tras completar todas sus cartas de premio",
        "al llevarse el último premio necesario para cerrar la partida",
    ],
}