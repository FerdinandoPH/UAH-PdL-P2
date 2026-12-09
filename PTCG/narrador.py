import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, override

from antlr4 import ParseTreeWalker

RUTA_PTCG = Path(__file__).resolve().parent  # PTCG/, donde están el parser y el estado de la partida de la PL1
sys.path.insert(0, str(RUTA_PTCG))
from generar_ASTs_ptcg import parsear  # noqa: E402
from partida_ptcg import Partida_PTCG  # noqa: E402
from ptcgParser import ptcgParser  # noqa: E402


@dataclass
class EventoNarrativo:
    tipo: str
    jugador: str
    datos: dict = field(default_factory=dict)


class Narrador_PTCG(Partida_PTCG):
    """
    Extiende Partida_PTCG (Listener de PL1) para generar una crónica periodística
    en pasado y tercera persona a partir del árbol sintáctico de ANTLR.
    """

    def __init__(self, seed: int = 42):
        super().__init__()
        self.rng = random.Random(seed)
        self.seed = seed

        # Datos de preparación (Setup)
        self.setup_info = {
            "coin_chooser": None,
            "coin_face": None,
            "coin_winner": None,
            "first_player": None,
            "mulligans": {},          # jugador -> total mulligans
            "mulligan_extra": {},     # jugador -> cartas extra robadas
            "activos": {},            # jugador -> pokemon
            "bancas": {},             # jugador -> lista de pokemon
        }

        # Eventos acumulados por turno
        self.eventos_turno_actual: List[EventoNarrativo] = []
        self.parrafos_turnos: List[str] = []
        self.eventos_checkup: List[EventoNarrativo] = []
        self.motivo_fin: str = ""
        self._ultimo_desglose: List[str] = []
        self._ultima_plantilla: dict = {}

    # -------------------------------------------------------------------------
    # UTILIDADES LINGÜÍSTICAS Y ANTI-REPETICIÓN
    # -------------------------------------------------------------------------
    def _elegir(self, categoria: str, opciones: List[str]) -> str:
        """Elige una plantilla evitando repetir la inmediatamente anterior de esa categoría."""
        if len(opciones) == 1:
            return opciones[0]
        anterior = self._ultima_plantilla.get(categoria)
        candidatas = [op for op in opciones if op != anterior] or opciones
        elegida = self.rng.choice(candidatas)
        self._ultima_plantilla[categoria] = elegida
        return elegida

    @staticmethod
    def _enumerar(items: List[str]) -> str:
        """Formatea ['A', 'B', 'C'] -> 'A, B y C' con concordancia."""
        if not items:
            return ""
        if len(items) == 1:
            return items[0]
        if len(items) == 2:
            return f"{items[0]} y {items[1]}"
        return ", ".join(items[:-1]) + f" y {items[-1]}"

    @staticmethod
    def _cartas_str(n: int) -> str:
        return "una carta" if n == 1 else f"{n} cartas"

    @staticmethod
    def _premios_str(n: int) -> str:
        return "un premio" if n == 1 else f"{n} premios"

    @staticmethod
    def _contadores_str(n: int) -> str:
        return "un contador de daño" if n == 1 else f"{n} contadores de daño"

    @staticmethod
    def _traducir_condicion(cond: str) -> str:
        mapa = {
            "Poisoned": "envenenado",
            "Burned": "quemado",
            "Asleep": "dormido",
            "Confused": "confundido",
            "Paralyzed": "paralizado",
        }
        return mapa.get(cond, cond)

    @staticmethod
    def _traducir_tipo(tipo: str) -> str:
        mapa = {
            "Grass": "Planta",
            "Fighting": "Lucha",
            "Psychic": "Psíquico",
            "Metal": "Metálico",
            "Fire": "Fuego",
            "Water": "Agua",
            "Lightning": "Rayo",
            "Darkness": "Oscuro",
        }
        return mapa.get(tipo, tipo)

    def _registrar(self, tipo: str, jugador: str, **datos):
        ev = EventoNarrativo(tipo=tipo, jugador=jugador, datos=datos)
        if self.n_turnos == 0:
            return
        if self.eventos_checkup is not None and getattr(self, "_en_checkup", False):
            self.eventos_checkup.append(ev)
        else:
            self.eventos_turno_actual.append(ev)

    # -------------------------------------------------------------------------
    # CAPTURA DE PREPARACIÓN (SETUP)
    # -------------------------------------------------------------------------
    @override
    def enterCoin_choose(self, ctx: ptcgParser.Coin_chooseContext):
        self.setup_info["coin_chooser"] = self.custom_getText(ctx.player())
        face = self.custom_getText(ctx.coin_face())
        self.setup_info["coin_face"] = "cara" if face == "heads" else "cruz"

    @override
    def enterCoin_win(self, ctx: ptcgParser.Coin_winContext):
        self.setup_info["coin_winner"] = self.custom_getText(ctx.player())

    @override
    def enterOrder_decision(self, ctx: ptcgParser.Order_decisionContext):
        who = self.custom_getText(ctx.player())
        order = ctx.getChild(2).getText()  # 'first' o 'second'
        if order == "first":
            self.setup_info["first_player"] = who
        else:
            self.setup_info["first_player"] = self.obtener_nombre_jugador_contrario(who)

    @override
    def enterOneMulligan(self, ctx: ptcgParser.OneMulliganContext):
        super().enterOneMulligan(ctx)
        p = self.custom_getText(ctx.player())
        self.setup_info["mulligans"][p] = self.setup_info["mulligans"].get(p, 0) + 1

    @override
    def enterManyMulligans(self, ctx: ptcgParser.ManyMulligansContext):
        super().enterManyMulligans(ctx)
        p = self.custom_getText(ctx.player())
        n = int(self.custom_getText(ctx.INT()))
        self.setup_info["mulligans"][p] = self.setup_info["mulligans"].get(p, 0) + n

    @override
    def enterMulliganDrawOne(self, ctx: ptcgParser.MulliganDrawOneContext):
        super().enterMulliganDrawOne(ctx)
        p = self.custom_getText(ctx.player(0))
        self.setup_info["mulligan_extra"][p] = self.setup_info["mulligan_extra"].get(p, 0) + 1

    @override
    def enterMulliganDrawMany(self, ctx: ptcgParser.MulliganDrawManyContext):
        super().enterMulliganDrawMany(ctx)
        p = self.custom_getText(ctx.player(0))
        n = int(self.custom_getText(ctx.INT()))
        self.setup_info["mulligan_extra"][p] = self.setup_info["mulligan_extra"].get(p, 0) + n

    @override
    def enterSetupToActive(self, ctx: ptcgParser.SetupToActiveContext):
        super().enterSetupToActive(ctx)
        self.setup_info["activos"][self.custom_getText(ctx.player())] = self.custom_getText(ctx.pokemon_card())

    @override
    def enterSetupToBench(self, ctx: ptcgParser.SetupToBenchContext):
        super().enterSetupToBench(ctx)
        p = self.custom_getText(ctx.player())
        self.setup_info["bancas"].setdefault(p, []).append(self.custom_getText(ctx.pokemon_card()))

    # -------------------------------------------------------------------------
    # CAPTURA DE TURNOS Y CHEQUEO
    # -------------------------------------------------------------------------
    @override
    def enterTurn(self, ctx: ptcgParser.TurnContext):
        super().enterTurn(ctx)
        self._en_checkup = False
        self.eventos_turno_actual = []

    @override
    def exitTurn(self, ctx: ptcgParser.TurnContext):
        super().exitTurn(ctx)
        parrafo = self._redactar_turno(self.n_turnos, self.jugador_turno_actual, self.eventos_turno_actual)
        if parrafo:
            self.parrafos_turnos.append(parrafo)

    @override
    def enterCheckup_phase(self, ctx: ptcgParser.Checkup_phaseContext):
        super().enterCheckup_phase(ctx)
        self._en_checkup = True
        self.eventos_checkup = []

    @override
    def exitCheckup_phase(self, ctx: ptcgParser.Checkup_phaseContext):
        super().exitCheckup_phase(ctx)
        self._en_checkup = False
        if self.eventos_checkup and self.parrafos_turnos:
            nota = self._redactar_checkup(self.eventos_checkup)
            if nota:
                self.parrafos_turnos[-1] += f" {nota}"

    # -------------------------------------------------------------------------
    # CAPTURA DE ACCIONES Y CONSECUENCIAS
    # -------------------------------------------------------------------------
    @override
    def enterDrawOne(self, ctx: ptcgParser.DrawOneContext):
        super().enterDrawOne(ctx)
        if not self.es_repeticion_de_mulligan(ctx):
            self._registrar("robo", self.custom_getText(ctx.player()), n=1, cartas=[], efecto=self.esta_efecto_en_curso)

    @override
    def enterDrawMany(self, ctx: ptcgParser.DrawManyContext):
        super().enterDrawMany(ctx)
        if not self.es_repeticion_de_mulligan(ctx):
            n = int(self.custom_getText(ctx.INT()))
            cartas = self.extraer_cartas_de_card_block(ctx)
            self._registrar("robo", self.custom_getText(ctx.player()), n=n, cartas=cartas, efecto=self.esta_efecto_en_curso)

    @override
    def enterDrawNamed(self, ctx: ptcgParser.DrawNamedContext):
        super().enterDrawNamed(ctx)
        if not self.es_repeticion_de_mulligan(ctx):
            carta = self.custom_getText(ctx.card_name())
            self._registrar("robo", self.custom_getText(ctx.player()), n=1, cartas=[carta], efecto=self.esta_efecto_en_curso)

    @override
    def enterDrawOneToBench(self, ctx: ptcgParser.DrawOneToBenchContext):
        super().enterDrawOneToBench(ctx)
        self._registrar("banca", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()))

    @override
    def enterDrawManyToBench(self, ctx: ptcgParser.DrawManyToBenchContext):
        super().enterDrawManyToBench(ctx)
        p = self.custom_getText(ctx.player())
        for poke in self.extraer_cartas_de_card_block(ctx):
            self._registrar("banca", p, pokemon=poke)

    @override
    def enterPlayToActive(self, ctx: ptcgParser.PlayToActiveContext):
        super().enterPlayToActive(ctx)
        self._registrar("jugar_activo", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()))

    @override
    def enterPlayToBench(self, ctx: ptcgParser.PlayToBenchContext):
        super().enterPlayToBench(ctx)
        self._registrar("banca", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()))

    @override
    def enterPlayStadium(self, ctx: ptcgParser.PlayStadiumContext):
        super().enterPlayStadium(ctx)
        self._registrar("estadio", self.custom_getText(ctx.player()), carta=self.custom_getText(ctx.trainer_card()))

    @override
    def enterPlayTrainer(self, ctx: ptcgParser.PlayTrainerContext):
        super().enterPlayTrainer(ctx)
        carta = self.custom_getText(ctx.trainer_card())
        if self.estadio_actual != carta:
            self._registrar("entrenador", self.custom_getText(ctx.player()), carta=carta)

    @override
    def enterAttach_card(self, ctx: ptcgParser.Attach_cardContext):
        super().enterAttach_card(ctx)
        self._registrar(
            "energia",
            self.custom_getText(ctx.player()),
            carta=self.custom_getText(ctx.card_name()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            lugar=self.custom_getText(ctx.spot_location()),
        )

    @override
    def enterEvolve(self, ctx: ptcgParser.EvolveContext):
        super().enterEvolve(ctx)
        self._registrar(
            "evolucion",
            self.custom_getText(ctx.player()),
            de=self.custom_getText(ctx.pokemon_card(0)),
            a=self.custom_getText(ctx.pokemon_card(1)),
            lugar=self.custom_getText(ctx.spot_location()),
        )

    @override
    def enterAbility(self, ctx: ptcgParser.AbilityContext):
        super().enterAbility(ctx)
        self._registrar(
            "habilidad",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            habilidad=self.custom_getText(ctx.ability_name()),
        )

    @override
    def enterRetreat(self, ctx: ptcgParser.RetreatContext):
        self._registrar(
            "retirada",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
        )

    @override
    def enterSwitch(self, ctx: ptcgParser.SwitchContext):
        self._registrar(
            "cambio",
            self.custom_getText(ctx.player(0)),
            entra=self.custom_getText(ctx.pokemon_card(0)),
            sale=self.custom_getText(ctx.pokemon_card(1)),
        )

    @override
    def enterActive_spot(self, ctx: ptcgParser.Active_spotContext):
        super().enterActive_spot(ctx)
        self._registrar(
            "nuevo_activo",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
        )

    @override
    def enterDamage_breakdown(self, ctx: ptcgParser.Damage_breakdownContext):
        lineas = []
        for dl in ctx.damage_line():
            txt = dl.getText()
            if txt.startswith("Totaldamage:"):
                continue
            if isinstance(dl, ptcgParser.BaseDamageContext):
                lineas.append(f"base de {self.custom_getText(dl.number())}")
            elif isinstance(dl, ptcgParser.TrainerModifierContext):
                lineas.append(f"{self.custom_getText(dl.number())} por {self.custom_getText(dl.trainer_card())}")
            elif isinstance(dl, ptcgParser.AbilityModifierContext):
                lineas.append(f"{self.custom_getText(dl.number())} por la habilidad {self.custom_getText(dl.ability_name())}")
            elif isinstance(dl, ptcgParser.AttackEffectModifierContext):
                lineas.append(f"{self.custom_getText(dl.number())} por {self.custom_getText(dl.attack_name())}")
            elif isinstance(dl, ptcgParser.WeaknessModifierContext):
                lineas.append(f"+{self.custom_getText(dl.number())} por debilidad a {self._traducir_tipo(self.custom_getText(dl.TYPE_NAME()))}")
            elif isinstance(dl, ptcgParser.ResistanceModifierContext):
                lineas.append(f"{self.custom_getText(dl.number())} por resistencia a {self._traducir_tipo(self.custom_getText(dl.TYPE_NAME()))}")
            elif isinstance(dl, ptcgParser.PerBenchedContext):
                lineas.append(f"{self.custom_getText(dl.number())} por {self.custom_getText(dl.INT())} Pokémon en banca")
            elif isinstance(dl, ptcgParser.PerEnergyContext):
                lineas.append(f"{self.custom_getText(dl.number())} por {self.custom_getText(dl.INT())} energías unidas")
            elif isinstance(dl, (ptcgParser.PerCounterContext, ptcgParser.PerOneCounterContext)):
                lineas.append(f"{self.custom_getText(dl.number())} por contadores de daño")
            elif isinstance(dl, (ptcgParser.PerPrizeContext, ptcgParser.PerOnePrizeContext)):
                lineas.append(f"{self.custom_getText(dl.number())} por cartas de premio")
            elif isinstance(dl, ptcgParser.PerSelectedEnergyContext):
                lineas.append(f"{self.custom_getText(dl.number())} por energías")
            elif isinstance(dl, ptcgParser.FlatDamageContext):
                val = int(self.custom_getText(dl.number()))
                if val != 0:
                    lineas.append(f"{val:+d} extra")
        self._ultimo_desglose = lineas

    @override
    def exitAttackTarget(self, ctx: ptcgParser.AttackTargetContext):
        nota_mod = ""
        mod = ctx.attack_modifier()
        if isinstance(mod, ptcgParser.WeaknessNoteContext):
            nota_mod = f"debilidad a {self._traducir_tipo(self.custom_getText(mod.TYPE_NAME()))}"
        elif isinstance(mod, ptcgParser.ResistanceNoteContext):
            nota_mod = f"resistencia a {self._traducir_tipo(self.custom_getText(mod.TYPE_NAME()))}"

        self._registrar(
            "ataque",
            self.custom_getText(ctx.player(0)),
            atacante=self.custom_getText(ctx.pokemon_card(0)),
            defensor=self.custom_getText(ctx.pokemon_card(1)),
            defensor_jugador=self.custom_getText(ctx.player(1)),
            ataque=self.custom_getText(ctx.attack_name()),
            dano=int(self.custom_getText(ctx.INT())),
            nota_mod=nota_mod,
            desglose=list(self._ultimo_desglose),
        )
        self._ultimo_desglose = []

    @override
    def exitAttackNoTarget(self, ctx: ptcgParser.AttackNoTargetContext):
        self._registrar(
            "ataque_sin_objetivo",
            self.custom_getText(ctx.player()),
            atacante=self.custom_getText(ctx.pokemon_card()),
            ataque=self.custom_getText(ctx.attack_name()),
        )
        self._ultimo_desglose = []

    @override
    def enterTook_damage(self, ctx: ptcgParser.Took_damageContext):
        super().enterTook_damage(ctx)
        self._registrar(
            "dano_extra",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            dano=int(self.custom_getText(ctx.INT())),
        )

    @override
    def enterPutOneCounter(self, ctx: ptcgParser.PutOneCounterContext):
        super().enterPutOneCounter(ctx)
        self._registrar("contadores", self.custom_getText(ctx.player(1)), pokemon=self.custom_getText(ctx.pokemon_card()), n=1)

    @override
    def enterPutManyCounters(self, ctx: ptcgParser.PutManyCountersContext):
        super().enterPutManyCounters(ctx)
        self._registrar(
            "contadores",
            self.custom_getText(ctx.player(1)),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=int(self.custom_getText(ctx.INT())),
        )

    @override
    def enterConditionOneCounter(self, ctx: ptcgParser.ConditionOneCounterContext):
        self._registrar(
            "dano_condicion",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=1,
            condicion=self._traducir_condicion(self.custom_getText(ctx.CONDITION())),
        )

    @override
    def enterConditionManyCounters(self, ctx: ptcgParser.ConditionManyCountersContext):
        self._registrar(
            "dano_condicion",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=int(self.custom_getText(ctx.INT())),
            condicion=self._traducir_condicion(self.custom_getText(ctx.CONDITION())),
        )

    @override
    def enterConditionOn(self, ctx: ptcgParser.ConditionOnContext):
        self._registrar(
            "estado_on",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            condicion=self._traducir_condicion(self.custom_getText(ctx.CONDITION())),
        )

    @override
    def enterConditionOff(self, ctx: ptcgParser.ConditionOffContext):
        self._registrar(
            "estado_off",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            condicion=self._traducir_condicion(self.custom_getText(ctx.CONDITION())),
        )

    @override
    def enterHealDamage(self, ctx: ptcgParser.HealDamageContext):
        self._registrar("curacion", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()), n=int(self.custom_getText(ctx.INT())))

    @override
    def enterHealCounters(self, ctx: ptcgParser.HealCountersContext):
        self._registrar("curacion", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()), n=int(self.custom_getText(ctx.INT())))

    @override
    def enterDamage_prevented(self, ctx: ptcgParser.Damage_preventedContext):
        self._registrar("prevenido", self.jugador_turno_actual or "", pokemon=self.custom_getText(ctx.pokemon_card()))

    @override
    def enterFlipOne(self, ctx: ptcgParser.FlipOneContext):
        cara = "cara" if self.custom_getText(ctx.coin_face()) == "heads" else "cruz"
        self._registrar("moneda", self.custom_getText(ctx.player()), total=1, aciertos=1 if cara == "cara" else 0, cara=cara)

    @override
    def enterFlipMany(self, ctx: ptcgParser.FlipManyContext):
        cara = "cara" if self.custom_getText(ctx.coin_face()) == "heads" else "cruz"
        self._registrar(
            "moneda",
            self.custom_getText(ctx.player()),
            total=int(self.custom_getText(ctx.INT(0))),
            aciertos=int(self.custom_getText(ctx.INT(1))),
            cara=cara,
        )

    @override
    def enterMoveNamedToHand(self, ctx: ptcgParser.MoveNamedToHandContext):
        super().enterMoveNamedToHand(ctx)
        self._registrar("recuperar", self.custom_getText(ctx.player(0)), cartas=[self.custom_getText(ctx.card_name())], n=1)

    @override
    def enterMoveManyToHand(self, ctx: ptcgParser.MoveManyToHandContext):
        super().enterMoveManyToHand(ctx)
        self._registrar(
            "recuperar",
            self.custom_getText(ctx.player(0)),
            cartas=self.extraer_cartas_de_card_block(ctx),
            n=int(self.custom_getText(ctx.INT())),
        )

    @override
    def enterDiscardManyFromHand(self, ctx: ptcgParser.DiscardManyFromHandContext):
        super().enterDiscardManyFromHand(ctx)
        self._registrar(
            "descarte",
            self.custom_getText(ctx.player()),
            n=int(self.custom_getText(ctx.INT())),
            cartas=self.extraer_cartas_de_card_block(ctx),
        )

    @override
    def enterDiscardNamedFromHand(self, ctx: ptcgParser.DiscardNamedFromHandContext):
        super().enterDiscardNamedFromHand(ctx)
        if not self.esta_colocacion_estadio_en_curso:
            self._registrar("descarte", self.custom_getText(ctx.player()), n=1, cartas=[self.custom_getText(ctx.card_name())])

    @override
    def enterKnocked_out(self, ctx: ptcgParser.Knocked_outContext):
        super().enterKnocked_out(ctx)
        victima_jugador = self.custom_getText(ctx.player())
        atacante_jugador = self.obtener_nombre_jugador_contrario(victima_jugador)
        premios_restantes = self.jugadores[atacante_jugador].n_premios_restantes if atacante_jugador else 6
        self._registrar(
            "ko",
            victima_jugador,
            pokemon=self.custom_getText(ctx.pokemon_card()),
            atacante_jugador=atacante_jugador,
            premios_restantes=premios_restantes,
        )

    @override
    def enterTakeOnePrize(self, ctx: ptcgParser.TakeOnePrizeContext):
        super().enterTakeOnePrize(ctx)
        p = self.custom_getText(ctx.player())
        self._registrar("premio", p, n=1, restantes=self.jugadores[p].n_premios_restantes)

    @override
    def enterTakeManyPrizes(self, ctx: ptcgParser.TakeManyPrizesContext):
        super().enterTakeManyPrizes(ctx)
        p = self.custom_getText(ctx.player())
        self._registrar("premio", p, n=int(self.custom_getText(ctx.INT())), restantes=self.jugadores[p].n_premios_restantes)

    @override
    def enterEnd_reason(self, ctx: ptcgParser.End_reasonContext):
        if isinstance(ctx, ptcgParser.AllPrizesTakenContext):
            self.motivo_fin = "tras cobrar todas sus cartas de premio"
        elif isinstance(ctx, ptcgParser.OpponentConcededContext):
            self.motivo_fin = "por rendición de su rival"
        elif isinstance(ctx, ptcgParser.NoBenchPokemonContext):
            self.motivo_fin = "al dejar a su oponente sin Pokémon en la banca"
        elif isinstance(ctx, ptcgParser.OpponentKnockedOutAllContext):
            self.motivo_fin = "tras dejar fuera de combate a todos los Pokémon en juego de su rival y tomar todos sus premios"
        elif isinstance(ctx, ptcgParser.OpponentDeckOutContext):
            self.motivo_fin = "porque su oponente se quedó sin cartas en el mazo para robar"
        elif isinstance(ctx, ptcgParser.OpponentTookPrizesContext):
            self.motivo_fin = "tras completar todos los premios"

    # -------------------------------------------------------------------------
    # REDACCIÓN NARRATIVA (ESTILO CRÓNICA)
    # -------------------------------------------------------------------------
    def _redactar_introduccion(self) -> str:
        nombres = list(self.jugadores.keys())
        j1, j2 = nombres[0], nombres[1]
        ganador_moneda = self.setup_info["coin_winner"]
        primero = self.setup_info["first_player"] or j1
        segundo = self.obtener_nombre_jugador_contrario(primero)

        intro = self._elegir("intro", [
            f"El encuentro enfrentó a {j1} y {j2}. {ganador_moneda} se llevó el lanzamiento de moneda inicial y {primero} abrió la partida.",
            f"{j1} y {j2} se vieron las caras en un duelo en el que {ganador_moneda} ganó el sorteo inicial, dejando el primer turno en manos de {primero}.",
        ])

        # Mulligans si los hubo
        notas_mulligan = []
        for p, n in self.setup_info["mulligans"].items():
            rival = self.obtener_nombre_jugador_contrario(p)
            extra = self.setup_info["mulligan_extra"].get(rival, 0)
            veces = "una vez" if n == 1 else f"{n} veces"
            texto_m = f"{p} tuvo que repetir su mano inicial {veces}"
            if extra > 0:
                texto_m += f", lo que permitió a {rival} robar {self._cartas_str(extra)} adicional{'es' if extra > 1 else ''}"
            notas_mulligan.append(texto_m)
        if notas_mulligan:
            intro += " En la preparación, " + " y ".join(notas_mulligan) + "."

        # Despliegue inicial en mesa
        despliegues = []
        for p in (primero, segundo):
            act = self.setup_info["activos"].get(p)
            banca = self.setup_info["bancas"].get(p, [])
            if act and banca:
                despliegues.append(f"{p} situó a {act} en el puesto activo acompañado en banca por {self._enumerar(banca)}")
            elif act:
                despliegues.append(f"{p} arrancó con {act} en el puesto activo")
        if despliegues:
            intro += " Sobre el tablero, " + ", mientras que ".join(despliegues) + "."

        return intro

    def _agrupar_eventos(self, eventos: List[EventoNarrativo]) -> List[EventoNarrativo]:
        """Agrupa acciones consecutivas homogéneas y omite detalles superfluos."""
        agrupados: List[EventoNarrativo] = []
        i = 0
        while i < len(eventos):
            ev = eventos[i]

            # Omitir el robo inicial automático del turno (salvo si trae carta nombrada relevante)
            if i == 0 and ev.tipo == "robo" and not ev.datos.get("efecto"):
                i += 1
                continue

            # Agrupar bajadas consecutivas a la banca del mismo jugador
            if ev.tipo == "banca":
                pokes = [ev.datos["pokemon"]]
                j = i + 1
                while j < len(eventos) and eventos[j].tipo == "banca" and eventos[j].jugador == ev.jugador:
                    pokes.append(eventos[j].datos["pokemon"])
                    j += 1
                agrupados.append(EventoNarrativo("banca_grupo", ev.jugador, {"pokemons": pokes}))
                i = j
                continue

            # Agrupar varias uniones de energía consecutivas del mismo jugador
            if ev.tipo == "energia":
                uniones = [(ev.datos["carta"], ev.datos["pokemon"])]
                j = i + 1
                while j < len(eventos) and eventos[j].tipo == "energia" and eventos[j].jugador == ev.jugador:
                    uniones.append((eventos[j].datos["carta"], eventos[j].datos["pokemon"]))
                    j += 1
                agrupados.append(EventoNarrativo("energia_grupo", ev.jugador, {"uniones": uniones}))
                i = j
                continue

            # Fusionar cambio + nuevo_activo consecutivo del mismo jugador
            if ev.tipo == "cambio" and i + 1 < len(eventos) and eventos[i + 1].tipo == "nuevo_activo" and eventos[i + 1].jugador == ev.jugador:
                agrupados.append(ev)
                i += 2
                continue

            # Fusionar retirada + nuevo_activo consecutivo del mismo jugador
            if ev.tipo == "retirada" and i + 1 < len(eventos) and eventos[i + 1].tipo == "nuevo_activo" and eventos[i + 1].jugador == ev.jugador:
                agrupados.append(EventoNarrativo(
                    "retirada_completa",
                    ev.jugador,
                    {"sale": ev.datos["pokemon"], "entra": eventos[i + 1].datos["pokemon"]},
                ))
                i += 2
                continue

            agrupados.append(ev)
            i += 1

        return agrupados

    def _redactar_turno(self, num_turno: int, jugador: str, eventos: List[EventoNarrativo]) -> str:
        evs = self._agrupar_eventos(eventos)
        if not evs:
            return self._elegir("turno_vacio", [
                f"En el turno {num_turno}, {jugador} apenas movió ficha y cedió el paso sin realizar jugadas destacables.",
                f"Turno {num_turno} de trámite para {jugador}, que robó carta y dio por concluida su intervención.",
            ])

        frases: List[str] = []
        sujeto_mencionado = False

        def ref_jugador() -> str:
            nonlocal sujeto_mencionado
            if not sujeto_mencionado:
                sujeto_mencionado = True
                return jugador
            return self._elegir("corref_jugador", [jugador, "el jugador", "este"])

        conectores = ["Acto seguido,", "A continuación,", "Además,", "Sin perder tiempo,", "Seguidamente,"]

        for idx, ev in enumerate(evs):
            t = ev.tipo
            d = ev.datos
            pref = "" if idx == 0 else (self.rng.choice(conectores) + " " if self.rng.random() < 0.45 else "")

            if t == "banca_grupo":
                lista_p = self._enumerar(d["pokemons"])
                verbo = self._elegir("banca", ["bajó a la banca a", "desplegó en su banca a", "incorporó a su banca a"])
                frases.append(f"{pref}{ref_jugador()} {verbo} {lista_p}.")

            elif t == "jugar_activo":
                frases.append(f"{pref}{ref_jugador()} puso directamente a {d['pokemon']} en el puesto activo.")

            elif t == "entrenador":
                carta = d["carta"]
                frases.append(f"{pref}{ref_jugador()} jugó {carta}.")

            elif t == "estadio":
                frases.append(f"{pref}{ref_jugador()} puso en juego el estadio {d['carta']}.")

            elif t == "robo":
                if d.get("efecto"):
                    if d["cartas"]:
                        frases.append(f"{pref}{ref_jugador()} consiguió añadir {self._enumerar(d['cartas'])} a su mano.")
                    else:
                        frases.append(f"{pref}{ref_jugador()} robó {self._cartas_str(d['n'])}.")

            elif t == "descarte":
                if d["cartas"]:
                    frases.append(f"{pref}{ref_jugador()} descartó {self._enumerar(d['cartas'])} de su mano.")
                else:
                    frases.append(f"{pref}{ref_jugador()} se deshizo de {self._cartas_str(d['n'])}.")

            elif t == "recuperar":
                que = self._enumerar(d["cartas"]) if d["cartas"] else self._cartas_str(d["n"])
                frases.append(f"{pref}{ref_jugador()} recuperó {que} hacia su mano.")

            elif t == "evolucion":
                donde = "en el puesto activo" if "Active" in d["lugar"] else "en la banca"
                frases.append(f"{pref}{ref_jugador()} evolucionó a su {d['de']} en {d['a']} {donde}.")

            elif t == "energia_grupo":
                if len(d["uniones"]) == 1:
                    carta, poke = d["uniones"][0]
                    frases.append(f"{pref}{ref_jugador()} unió {carta} a {poke}.")
                else:
                    primera_carta = d["uniones"][0][0]
                    destinos = self._enumerar([p for _, p in d["uniones"]])
                    frases.append(f"{pref}{ref_jugador()} cargó con {primera_carta} a {destinos}.")

            elif t == "habilidad":
                frases.append(f"{pref}{d['pokemon']} de {ev.jugador} activó su habilidad {d['habilidad']}.")

            elif t == "cambio":
                frases.append(f"{pref}{d['entra']} de {ev.jugador} relevó a {d['sale']} en el puesto activo.")

            elif t == "retirada_completa":
                frases.append(f"{pref}{ref_jugador()} retiró a {d['sale']} a la banca para dar entrada a {d['entra']}.")

            elif t == "retirada":
                frases.append(f"{pref}{ref_jugador()} retiró a {d['pokemon']} a la banca.")

            elif t == "nuevo_activo":
                frases.append(f"{ev.jugador} envió a {d['pokemon']} al puesto activo.")

            elif t == "estado_on":
                frases.append(f"{d['pokemon']} de {ev.jugador} quedó {d['condicion']}.")

            elif t == "estado_off":
                frases.append(f"{d['pokemon']} de {ev.jugador} se recuperó y dejó de estar {d['condicion']}.")

            elif t == "curacion":
                frases.append(f"{d['pokemon']} de {ev.jugador} curó {d['n']} puntos de daño.")

            elif t == "moneda":
                if d["total"] == 1:
                    frases.append(f"{ev.jugador} lanzó una moneda y salió {d['cara']}.")
                else:
                    frases.append(f"{ev.jugador} lanzó {d['total']} monedas obteniendo {d['aciertos']} {d['cara']}{'s' if d['aciertos'] != 1 else ''}.")

            elif t == "ataque":
                dano = d["dano"]
                if dano >= 250:
                    verbo_atk = self._elegir("ataque_fuerte", ["desató un demoledor", "golpeó con toda su fuerza mediante", "asestó un devastador"])
                elif dano == 0:
                    verbo_atk = "ejecutó"
                else:
                    verbo_atk = self._elegir("ataque_normal", ["atacó con", "utilizó", "lanzó"])

                frase_atk = f"{pref}{d['atacante']} de {ev.jugador} {verbo_atk} {d['ataque']} sobre el {d['defensor']} de {d['defensor_jugador']}"
                if dano == 0:
                    frase_atk += ", pero no logró causarle daño"
                else:
                    frase_atk += f" infligiendo {dano} puntos de daño"

                if d["desglose"]:
                    frase_atk += f" ({', '.join(d['desglose'])})"
                elif d["nota_mod"]:
                    frase_atk += f" teniendo en cuenta la {d['nota_mod']}"
                frase_atk += "."
                frases.append(frase_atk)

            elif t == "ataque_sin_objetivo":
                frases.append(f"{pref}{d['atacante']} de {ev.jugador} empleó {d['ataque']}.")

            elif t == "dano_extra":
                frases.append(f"Como consecuencia, {d['pokemon']} de {ev.jugador} recibió {d['dano']} puntos de daño.")

            elif t == "contadores":
                frases.append(f"Se colocaron {self._contadores_str(d['n'])} sobre {d['pokemon']} de {ev.jugador}.")

            elif t == "prevenido":
                frases.append(f"Sin embargo, el daño sobre {d['pokemon']} quedó prevenido.")

            elif t == "ko":
                restantes = d["premios_restantes"]
                if restantes <= 1:
                    frases.append(
                        f"¡Golpe definitivo! {d['pokemon']} de {ev.jugador} cayó fuera de combate dejando la partida vista para sentencia."
                    )
                else:
                    frases.append(
                        self._elegir("ko", [
                            f"{d['pokemon']} de {ev.jugador} quedó fuera de combate.",
                            f"El impacto dejó fuera de combate a {d['pokemon']} de {ev.jugador}.",
                        ])
                    )

            elif t == "premio":
                if d["restantes"] == 0:
                    frases.append(f"{ev.jugador} reclamó {self._premios_str(d['n'])} y cerró el marcador de premios.")
                else:
                    frases.append(
                        f"{ev.jugador} cobró {self._premios_str(d['n'])} (le restan {d['restantes']})."
                    )

        apertura = self._elegir("apertura_turno", [
            f"Turno {num_turno} ({jugador}):",
            f"En el turno {num_turno},",
            f"Llegado el turno {num_turno},",
        ])
        cuerpo = " ".join(frases)
        if apertura.endswith(":"):
            return f"{apertura} {cuerpo}"
        # Evitar duplicar el nombre si la primera frase ya empieza por el jugador
        if cuerpo.startswith(jugador + " "):
            return f"{apertura} {cuerpo}"
        return f"{apertura} {jugador} inició su ofensiva: {cuerpo[0].lower() + cuerpo[1:]}"

    def _redactar_checkup(self, eventos: List[EventoNarrativo]) -> str:
        partes = []
        for ev in eventos:
            d = ev.datos
            if ev.tipo == "dano_condicion":
                partes.append(f"{d['pokemon']} de {ev.jugador} sufrió {self._contadores_str(d['n'])} por estar {d['condicion']}")
            elif ev.tipo == "ko":
                partes.append(f"{d['pokemon']} de {ev.jugador} cayó debilitado durante el chequeo")
            elif ev.tipo == "estado_off":
                partes.append(f"{d['pokemon']} de {ev.jugador} se libró de estar {d['condicion']}")
        if not partes:
            return ""
        return "En el Chequeo Pokémon entre turnos, " + "; ".join(partes) + "."

    def _redactar_cierre(self) -> str:
        ganador = self.ganador or "El vencedor"
        perdedor = self.obtener_nombre_jugador_contrario(ganador) if self.ganador else "su rival"
        j_gan = self.jugadores.get(ganador)
        j_per = self.jugadores.get(perdedor)

        cierre = f"Tras {self.n_turnos} turnos de disputa, {ganador} se proclamó vencedor frente a {perdedor} {self.motivo_fin}."
        if j_gan and j_per:
            cierre += (
                f" En el balance final, {ganador} acumuló {j_gan.daño_infligido} puntos de daño infligido "
                f"y dejó fuera de combate a {j_gan.n_pokemons_noqueados} Pokémon rivales, "
                f"mientras que {perdedor} quedó con {self._premios_str(j_per.n_premios_restantes)} por recoger."
            )
        return cierre

    def generar_cronica(self) -> str:
        bloques = [self._redactar_introduccion()]
        bloques.extend(self.parrafos_turnos)
        bloques.append(self._redactar_cierre())
        return "\n\n".join(bloques)


def traducir_log(fichero_log: str, seed: int = 42) -> str:
    _, arbol, errores = parsear(fichero_log)
    if errores:
        raise ValueError("\n".join(errores))
    narrador = Narrador_PTCG(seed=seed)
    ParseTreeWalker().walk(narrador, arbol)
    return narrador.generar_cronica()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python narrador_ptcg.py <fichero_log.txt> [semilla]")
        sys.exit(1)
    ruta = sys.argv[1]
    semilla = int(sys.argv[2]) if len(sys.argv) >= 3 else 42
    print(traducir_log(ruta, seed=semilla))