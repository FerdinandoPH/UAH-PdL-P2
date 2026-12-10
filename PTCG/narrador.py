import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, TypeVar, override

from antlr4 import ParseTreeWalker

RUTA_PTCG = Path(__file__).resolve().parent  # PTCG/, donde están el parser, el estado y las plantillas
sys.path.insert(0, str(RUTA_PTCG))
import frases as F  # noqa: E402
from generar_ASTs_ptcg import elegir_ficheros, parsear  # noqa: E402
from partida_ptcg import Partida_PTCG  # noqa: E402
from antlr_output.ptcgListener import ptcgListener  # noqa: E402
from antlr_output.ptcgParser import ptcgParser  # noqa: E402

T = TypeVar("T")


@dataclass
class EventoNarrativo:
    tipo: str
    jugador: str
    action_id: int
    datos: dict = field(default_factory=dict)


@dataclass
class TurnoRegistrado:
    numero: int
    jugador: str
    eventos: List[EventoNarrativo] = field(default_factory=list)
    checkup: List[EventoNarrativo] = field(default_factory=list)


class Narrador_PTCG(Partida_PTCG):
    """
    Extiende Partida_PTCG (Listener de PL1) en dos fases:
      1) Recorrido del árbol sintáctico para capturar el modelo estructurado de la partida.
      2) Agrupación de jugadas y redacción de la crónica periodística en español
         (pasado, tercera persona, género neutro y contexto global de la partida).
    """

    def __init__(self, seed: int = 42):
        super().__init__()
        self.rng = random.Random(seed)
        self.seed = seed

        # Datos de preparación (Setup)
        self.setup_info: Dict[str, Any] = {
            "coin_chooser": None,
            "coin_face": None,
            "coin_winner": None,
            "order_decider": None,
            "order_choice": None,   # "first" o "second"
            "mulligans": {},        # jugador -> total mulligans
            "mulligan_extra": {},   # jugador -> cartas extra robadas
            "activos": {},          # jugador -> pokemon activo inicial
            "bancas": {},           # jugador -> lista de pokemon iniciales en banca
        }

        # Captura estructurada durante el recorrido
        self._action_id: int = 0
        self._en_checkup: bool = False
        self._ultimo_ataque_ev: Optional[EventoNarrativo] = None
        self.turnos_registrados: List[TurnoRegistrado] = []
        self._turno_en_curso: Optional[TurnoRegistrado] = None
        self._eventos_checkup: List[EventoNarrativo] = []
        self.tipo_fin: str = ""
        self.motivo_fin: str = ""

        # Control de variación y contexto en fase de redacción
        self._ultima_plantilla: Dict[str, Any] = {}
        self._hubo_primer_premio: bool = False

    # -------------------------------------------------------------------------
    # UTILIDADES INTERNAS
    # -------------------------------------------------------------------------
    def _elegir(self, categoria: str, opciones: Sequence[T]) -> T:
        """Elige una opción evitando repetir la inmediatamente anterior de esa categoría."""
        if len(opciones) == 1:
            return opciones[0]
        anterior = self._ultima_plantilla.get(categoria)
        candidatas = [op for op in opciones if op != anterior] or list(opciones)
        elegida = self.rng.choice(candidatas)
        self._ultima_plantilla[categoria] = elegida
        return elegida

    def _resolver_dueño_pokemon(self, dueño_log: str, pokemon: str) -> str:
        """
        Corrige el bug de PTCG Live donde los contadores puestos por efectos aparecen
        atribuidos al jugador activo en lugar de al dueño real del Pokémon objetivo.
        """
        j = self.jugadores.get(dueño_log)
        if j and (j.activo == pokemon or pokemon in j.banca):
            return dueño_log
        rival = self.obtener_nombre_jugador_contrario(dueño_log)
        if rival:
            jr = self.jugadores.get(rival)
            if jr and (jr.activo == pokemon or pokemon in jr.banca):
                return rival
        return dueño_log

    def _registrar(self, tipo: str, jugador: str, **datos) -> Optional[EventoNarrativo]:
        if self.n_turnos == 0:
            return None
        ev = EventoNarrativo(tipo=tipo, jugador=jugador, action_id=self._action_id, datos=datos)
        if self._en_checkup:
            self._eventos_checkup.append(ev)
        elif self._turno_en_curso is not None:
            self._turno_en_curso.eventos.append(ev)
        return ev

    # -------------------------------------------------------------------------
    # FASE 1: CAPTURA DE PREPARACIÓN (SETUP)
    # -------------------------------------------------------------------------
    @override
    def enterCoin_choose(self, ctx: ptcgParser.Coin_chooseContext):
        super().enterCoin_choose(ctx)
        self.setup_info["coin_chooser"] = self.custom_getText(ctx.player())
        face = self.custom_getText(ctx.coin_face())
        self.setup_info["coin_face"] = "cara" if face == "heads" else "cruz"

    @override
    def enterCoin_win(self, ctx: ptcgParser.Coin_winContext):
        super().enterCoin_win(ctx)
        self.setup_info["coin_winner"] = self.custom_getText(ctx.player())

    @override
    def enterOrder_decision(self, ctx: ptcgParser.Order_decisionContext):
        super().enterOrder_decision(ctx)
        self.setup_info["order_decider"] = self.custom_getText(ctx.player())
        self.setup_info["order_choice"] = ctx.getChild(2).getText()  # 'first' o 'second'

    @override
    def enterOneMulligan(self, ctx: ptcgParser.OneMulliganContext):
        super().enterOneMulligan(ctx)
        p = self.custom_getText(ctx.player())
        self.setup_info["mulligans"][p] = self.setup_info["mulligans"].get(p, 0) + 1

    @override
    def enterManyMulligans(self, ctx: ptcgParser.ManyMulligansContext):
        super().enterManyMulligans(ctx)
        p = self.custom_getText(ctx.player())
        n = int(self.custom_getText(ctx.INT(0)))  # INT(0) es el nº de mulligans; el resto son cartas reveladas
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
    # FASE 1: CAPTURA DE TURNOS, ACCIONES Y CHEQUEO
    # -------------------------------------------------------------------------
    @override
    def enterTurn(self, ctx: ptcgParser.TurnContext):
        super().enterTurn(ctx)
        self._en_checkup = False
        self._ultimo_ataque_ev = None
        self._turno_en_curso = TurnoRegistrado(numero=self.n_turnos, jugador=self.jugador_turno_actual)
        self.turnos_registrados.append(self._turno_en_curso)

    @override
    def exitTurn(self, ctx: ptcgParser.TurnContext):
        super().exitTurn(ctx)
        self._turno_en_curso = None

    @override
    def enterAction(self, ctx: ptcgParser.ActionContext):
        super().enterAction(ctx)
        self._action_id += 1
        self._ultimo_ataque_ev = None

    @override
    def exitAction(self, ctx: ptcgParser.ActionContext):
        super().exitAction(ctx)
        self._ultimo_ataque_ev = None

    @override
    def enterCondition_event(self, ctx: ptcgParser.Condition_eventContext):
        super().enterCondition_event(ctx)
        self._action_id += 1

    @override
    def enterCheckup_knockout_event(self, ctx: ptcgParser.Checkup_knockout_eventContext):
        super().enterCheckup_knockout_event(ctx)
        self._action_id += 1

    @override
    def enterCheckup_phase(self, ctx: ptcgParser.Checkup_phaseContext):
        super().enterCheckup_phase(ctx)
        self._en_checkup = True
        self._eventos_checkup = []

    @override
    def exitCheckup_phase(self, ctx: ptcgParser.Checkup_phaseContext):
        super().exitCheckup_phase(ctx)
        self._en_checkup = False
        if self._eventos_checkup and self.turnos_registrados:
            self.turnos_registrados[-1].checkup.extend(self._eventos_checkup)
        self._eventos_checkup = []

    # -------------------------------------------------------------------------
    # FASE 1: ACCIONES DEL JUGADOR (player_action)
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
        cartas = self.extraer_cartas_de_card_block(ctx)
        if cartas:
            for poke in cartas:
                self._registrar("banca", p, pokemon=poke)
        else:
            self._registrar("banca_oculta", p, n=int(self.custom_getText(ctx.INT())))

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
        p = self.custom_getText(ctx.player())
        if self.estadio_actual == carta:
            self._registrar("usar_estadio", p, carta=carta)
        else:
            self._registrar("entrenador", p, carta=carta)

    @override
    def enterAttach_card(self, ctx: ptcgParser.Attach_cardContext):
        super().enterAttach_card(ctx)
        es_herramienta = ctx.card_name().trainer_card() is not None
        self._registrar(
            "adjuntar",
            self.custom_getText(ctx.player()),
            carta=self.custom_getText(ctx.card_name()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            lugar=self.custom_getText(ctx.spot_location()),
            es_herramienta=es_herramienta,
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
    def enterAttackTarget(self, ctx: ptcgParser.AttackTargetContext):
        super().enterAttackTarget(ctx)
        nota_mod = ""
        mod = ctx.attack_modifier()
        if isinstance(mod, ptcgParser.WeaknessNoteContext):
            nota_mod = f"debilidad al tipo {F.traducir_tipo(self.custom_getText(mod.TYPE_NAME()))}"
        elif isinstance(mod, ptcgParser.ResistanceNoteContext):
            nota_mod = f"resistencia al tipo {F.traducir_tipo(self.custom_getText(mod.TYPE_NAME()))}"

        ev = self._registrar(
            "ataque",
            self.custom_getText(ctx.player(0)),
            atacante=self.custom_getText(ctx.pokemon_card(0)),
            defensor=self.custom_getText(ctx.pokemon_card(1)),
            defensor_jugador=self.custom_getText(ctx.player(1)),
            ataque=self.custom_getText(ctx.attack_name()),
            daño=int(self.custom_getText(ctx.INT())),
            nota_mod=nota_mod,
            desglose=[],
        )
        self._ultimo_ataque_ev = ev

    @override
    def enterAttackNoTarget(self, ctx: ptcgParser.AttackNoTargetContext):
        super().enterAttackNoTarget(ctx)
        ev = self._registrar(
            "ataque_sin_objetivo",
            self.custom_getText(ctx.player()),
            atacante=self.custom_getText(ctx.pokemon_card()),
            ataque=self.custom_getText(ctx.attack_name()),
            desglose=[],
        )
        self._ultimo_ataque_ev = ev

    @override
    def enterDamage_breakdown(self, ctx: ptcgParser.Damage_breakdownContext):
        super().enterDamage_breakdown(ctx)
        lineas: List[str] = []
        for dl in ctx.damage_line():
            if isinstance(dl, ptcgParser.TotalDamageContext):
                continue
            if isinstance(dl, ptcgParser.BaseDamageContext):
                lineas.append(f"base de {self.custom_getText(dl.number())}")
            elif isinstance(dl, ptcgParser.TrainerModifierContext):
                val = int(self.custom_getText(dl.number()))
                lineas.append(f"{val:+d} por {self.custom_getText(dl.trainer_card())}")
            elif isinstance(dl, ptcgParser.AbilityModifierContext):
                val = int(self.custom_getText(dl.number()))
                lineas.append(f"{val:+d} por la habilidad {self.custom_getText(dl.ability_name())}")
            elif isinstance(dl, ptcgParser.AttackEffectModifierContext):
                val = int(self.custom_getText(dl.number()))
                lineas.append(f"{val:+d} por {self.custom_getText(dl.attack_name())}")
            elif isinstance(dl, ptcgParser.WeaknessModifierContext):
                val = int(self.custom_getText(dl.number()))
                lineas.append(f"{val:+d} por debilidad a {F.traducir_tipo(self.custom_getText(dl.TYPE_NAME()))}")
            elif isinstance(dl, ptcgParser.ResistanceModifierContext):
                val = int(self.custom_getText(dl.number()))
                lineas.append(f"{val:+d} por resistencia a {F.traducir_tipo(self.custom_getText(dl.TYPE_NAME()))}")
            elif isinstance(dl, ptcgParser.PerBenchedContext):
                val = int(self.custom_getText(dl.number()))
                n = int(self.custom_getText(dl.INT()))
                lineas.append(f"{val:+d} por {F.numero(n)} Pokémon en banca")
            elif isinstance(dl, ptcgParser.PerEnergyContext):
                val = int(self.custom_getText(dl.number()))
                n = int(self.custom_getText(dl.INT()))
                et = "energía unida" if n == 1 else "energías unidas"
                lineas.append(f"{val:+d} por {'una' if n == 1 else F.numero(n)} {et}")
            elif isinstance(dl, (ptcgParser.PerCounterContext, ptcgParser.PerOneCounterContext)):
                val = int(self.custom_getText(dl.number()))
                n = int(self.custom_getText(dl.INT()))
                lineas.append(f"{val:+d} por {F.contadores_str(n)}")
            elif isinstance(dl, (ptcgParser.PerPrizeContext, ptcgParser.PerOnePrizeContext)):
                val = int(self.custom_getText(dl.number()))
                n = int(self.custom_getText(dl.INT()))
                lineas.append(f"{val:+d} por {F.premios_str(n)}")
            elif isinstance(dl, ptcgParser.PerSelectedEnergyContext):
                val = int(self.custom_getText(dl.number()))
                n = int(self.custom_getText(dl.INT()))
                raiz = "descartada" if "discarded" in dl.getText() else "seleccionada"
                et = raiz if n == 1 else f"{raiz}s"
                lineas.append(f"{val:+d} por {F.energias_str(n)} {et}")
            elif isinstance(dl, ptcgParser.FlatDamageContext):
                val = int(self.custom_getText(dl.number()))
                if val != 0:
                    lineas.append(f"{val:+d} adicional")

        # Asociar el desglose al evento de daño correspondiente dentro de la misma acción
        eventos = self._turno_en_curso.eventos if self._turno_en_curso else []
        if eventos and eventos[-1].tipo == "daño_extra" and eventos[-1].action_id == self._action_id:
            eventos[-1].datos["desglose"] = lineas
        elif self._ultimo_ataque_ev is not None:
            self._ultimo_ataque_ev.datos["desglose"] = lineas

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
        super().enterRetreat(ctx)
        self._registrar("retirada", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()))

    @override
    def enterFlipOne(self, ctx: ptcgParser.FlipOneContext):
        super().enterFlipOne(ctx)
        cara = "cara" if self.custom_getText(ctx.coin_face()) == "heads" else "cruz"
        self._registrar("moneda", self.custom_getText(ctx.player()), total=1, aciertos=1, cara=cara)

    @override
    def enterFlipMany(self, ctx: ptcgParser.FlipManyContext):
        super().enterFlipMany(ctx)
        cara = "cara" if self.custom_getText(ctx.coin_face()) == "heads" else "cruz"
        self._registrar(
            "moneda",
            self.custom_getText(ctx.player()),
            total=int(self.custom_getText(ctx.INT(0))),
            aciertos=int(self.custom_getText(ctx.INT(1))),
            cara=cara,
        )

    # -------------------------------------------------------------------------
    # FASE 1: CONSECUENCIAS (consequence)
    # -------------------------------------------------------------------------
    @override
    def enterShuffleDeck(self, ctx: ptcgParser.ShuffleDeckContext):
        super().enterShuffleDeck(ctx)
        self._registrar("barajar_mazo", self.custom_getText(ctx.player()))

    @override
    def enterShuffleManyIn(self, ctx: ptcgParser.ShuffleManyInContext):
        super().enterShuffleManyIn(ctx)
        self._registrar(
            "barajar_en_mazo",
            self.custom_getText(ctx.player()),
            n=int(self.custom_getText(ctx.INT())),
            cartas=self.extraer_cartas_de_card_block(ctx),
        )

    @override
    def enterShuffleHiddenIn(self, ctx: ptcgParser.ShuffleHiddenInContext):
        super().enterShuffleHiddenIn(ctx)
        self._registrar("barajar_en_mazo", self.custom_getText(ctx.player()), n=1, cartas=[])

    @override
    def enterShuffleNamedIn(self, ctx: ptcgParser.ShuffleNamedInContext):
        super().enterShuffleNamedIn(ctx)
        self._registrar("barajar_en_mazo", self.custom_getText(ctx.player()), n=1, cartas=[self.custom_getText(ctx.card_name())])

    @override
    def enterShufflePrizes(self, ctx: ptcgParser.ShufflePrizesContext):
        super().enterShufflePrizes(ctx)
        self._registrar("barajar_premios", self.custom_getText(ctx.player()))

    @override
    def enterShuffleCards(self, ctx: ptcgParser.ShuffleCardsContext):
        super().enterShuffleCards(ctx)
        self._registrar("barajar_mano", self.custom_getText(ctx.player()))

    @override
    def enterDiscardManyFromHand(self, ctx: ptcgParser.DiscardManyFromHandContext):
        super().enterDiscardManyFromHand(ctx)
        self._registrar(
            "descarte_mano",
            self.custom_getText(ctx.player()),
            n=int(self.custom_getText(ctx.INT())),
            cartas=self.extraer_cartas_de_card_block(ctx),
        )

    @override
    def enterDiscardNamedFromHand(self, ctx: ptcgParser.DiscardNamedFromHandContext):
        super().enterDiscardNamedFromHand(ctx)
        if not self.esta_colocacion_estadio_en_curso:
            self._registrar("descarte_mano", self.custom_getText(ctx.player()), n=1, cartas=[self.custom_getText(ctx.card_name())])

    @override
    def enterDiscardManyFromPokemon(self, ctx: ptcgParser.DiscardManyFromPokemonContext):
        super().enterDiscardManyFromPokemon(ctx)
        self._registrar(
            "descarte_pokemon",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=int(self.custom_getText(ctx.INT())),
            cartas=self.extraer_cartas_de_card_block(ctx),
        )

    @override
    def enterDiscardNamedFromPokemon(self, ctx: ptcgParser.DiscardNamedFromPokemonContext):
        super().enterDiscardNamedFromPokemon(ctx)
        self._registrar(
            "descarte_pokemon",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=1,
            cartas=[self.custom_getText(ctx.card_name())],
        )

    @override
    def enterSwitch(self, ctx: ptcgParser.SwitchContext):
        super().enterSwitch(ctx)
        self._registrar(
            "cambio",
            self.custom_getText(ctx.player(0)),
            entra=self.custom_getText(ctx.pokemon_card(0)),
            sale=self.custom_getText(ctx.pokemon_card(1)),
        )

    @override
    def enterActive_spot(self, ctx: ptcgParser.Active_spotContext):
        super().enterActive_spot(ctx)
        self._registrar("nuevo_activo", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()))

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
    def enterMoveOneToPrizes(self, ctx: ptcgParser.MoveOneToPrizesContext):
        super().enterMoveOneToPrizes(ctx)
        self._registrar("mover_premios", self.custom_getText(ctx.player(0)), n=1)

    @override
    def enterMoveManyToPrizes(self, ctx: ptcgParser.MoveManyToPrizesContext):
        super().enterMoveManyToPrizes(ctx)
        self._registrar("mover_premios", self.custom_getText(ctx.player(0)), n=int(self.custom_getText(ctx.INT())))

    @override
    def enterPutOneOnBottom(self, ctx: ptcgParser.PutOneOnBottomContext):
        super().enterPutOneOnBottom(ctx)
        self._registrar("fondo_mazo", self.custom_getText(ctx.player()), n=1)

    @override
    def enterPutManyOnBottom(self, ctx: ptcgParser.PutManyOnBottomContext):
        super().enterPutManyOnBottom(ctx)
        self._registrar("fondo_mazo", self.custom_getText(ctx.player()), n=int(self.custom_getText(ctx.INT())))

    @override
    def enterMoveNamedToDiscard(self, ctx: ptcgParser.MoveNamedToDiscardContext):
        super().enterMoveNamedToDiscard(ctx)
        self._registrar("mover_descarte", self.custom_getText(ctx.player(0)), cartas=[self.custom_getText(ctx.card_name())], n=1)

    @override
    def enterMoveManyToDiscard(self, ctx: ptcgParser.MoveManyToDiscardContext):
        super().enterMoveManyToDiscard(ctx)
        self._registrar(
            "mover_descarte",
            self.custom_getText(ctx.player(0)),
            cartas=self.extraer_cartas_de_card_block(ctx),
            n=int(self.custom_getText(ctx.INT())),
        )

    @override
    def enterMoveNamedToBench(self, ctx: ptcgParser.MoveNamedToBenchContext):
        super().enterMoveNamedToBench(ctx)
        self._registrar("banca", self.custom_getText(ctx.player(0)), pokemon=self.custom_getText(ctx.card_name()))

    @override
    def enterPutOneOnTop(self, ctx: ptcgParser.PutOneOnTopContext):
        super().enterPutOneOnTop(ctx)
        self._registrar("cima_mazo", self.custom_getText(ctx.player()), n=1, carta=None)

    @override
    def enterPutNamedOnTop(self, ctx: ptcgParser.PutNamedOnTopContext):
        super().enterPutNamedOnTop(ctx)
        self._registrar("cima_mazo", self.custom_getText(ctx.player()), n=1, carta=self.custom_getText(ctx.card_name()))

    @override
    def enterTook_damage(self, ctx: ptcgParser.Took_damageContext):
        super().enterTook_damage(ctx)
        nota_mod = ""
        mod = ctx.attack_modifier()
        if isinstance(mod, ptcgParser.WeaknessNoteContext):
            nota_mod = f"debilidad al tipo {F.traducir_tipo(self.custom_getText(mod.TYPE_NAME()))}"
        elif isinstance(mod, ptcgParser.ResistanceNoteContext):
            nota_mod = f"resistencia al tipo {F.traducir_tipo(self.custom_getText(mod.TYPE_NAME()))}"
        self._registrar(
            "daño_extra",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            daño=int(self.custom_getText(ctx.INT())),
            nota_mod=nota_mod,
            desglose=[],
        )

    @override
    def enterKnocked_out(self, ctx: ptcgParser.Knocked_outContext):
        super().enterKnocked_out(ctx)
        victima_jugador = self.custom_getText(ctx.player())
        atacante_jugador = self.obtener_nombre_jugador_contrario(victima_jugador)
        self._registrar(
            "ko",
            victima_jugador,
            pokemon=self.custom_getText(ctx.pokemon_card()),
            atacante_jugador=atacante_jugador,
        )

    @override
    def enterTakeOnePrize(self, ctx: ptcgParser.TakeOnePrizeContext):
        super().enterTakeOnePrize(ctx)
        p = self.custom_getText(ctx.player())
        rival = self.obtener_nombre_jugador_contrario(p)
        rest_rival = self.jugadores[rival].n_premios_restantes if rival else 6
        self._registrar("premio", p, n=1, restantes=self.jugadores[p].n_premios_restantes, restantes_rival=rest_rival)

    @override
    def enterTakeManyPrizes(self, ctx: ptcgParser.TakeManyPrizesContext):
        super().enterTakeManyPrizes(ctx)
        p = self.custom_getText(ctx.player())
        rival = self.obtener_nombre_jugador_contrario(p)
        rest_rival = self.jugadores[rival].n_premios_restantes if rival else 6
        self._registrar(
            "premio",
            p,
            n=int(self.custom_getText(ctx.INT())),
            restantes=self.jugadores[p].n_premios_restantes,
            restantes_rival=rest_rival,
        )

    @override
    def enterAddHiddenToHand(self, ctx: ptcgParser.AddHiddenToHandContext):
        super().enterAddHiddenToHand(ctx)
        self._registrar("añadida_mano", self.custom_getText(ctx.player()), carta=None)

    @override
    def enterAddNamedToHand(self, ctx: ptcgParser.AddNamedToHandContext):
        super().enterAddNamedToHand(ctx)
        self._registrar("añadida_mano", self.custom_getText(ctx.player()), carta=self.custom_getText(ctx.card_name()))

    @override
    def enterPutOneCounter(self, ctx: ptcgParser.PutOneCounterContext):
        super().enterPutOneCounter(ctx)
        poke = self.custom_getText(ctx.pokemon_card())
        dueño_real = self._resolver_dueño_pokemon(self.custom_getText(ctx.player(1)), poke)
        self._registrar("contadores", dueño_real, actor=self.custom_getText(ctx.player(0)), pokemon=poke, n=1)

    @override
    def enterPutManyCounters(self, ctx: ptcgParser.PutManyCountersContext):
        super().enterPutManyCounters(ctx)
        poke = self.custom_getText(ctx.pokemon_card())
        dueño_real = self._resolver_dueño_pokemon(self.custom_getText(ctx.player(1)), poke)
        self._registrar(
            "contadores",
            dueño_real,
            actor=self.custom_getText(ctx.player(0)),
            pokemon=poke,
            n=int(self.custom_getText(ctx.INT())),
        )

    @override
    def enterMoveOneCounter(self, ctx: ptcgParser.MoveOneCounterContext):
        super().enterMoveOneCounter(ctx)
        p_orig, p_dest = self.custom_getText(ctx.pokemon_card(0)), self.custom_getText(ctx.pokemon_card(1))
        self._registrar(
            "mover_contadores",
            self.custom_getText(ctx.player(0)),
            n=1,
            origen_jugador=self._resolver_dueño_pokemon(self.custom_getText(ctx.player(1)), p_orig),
            origen_pokemon=p_orig,
            destino_jugador=self._resolver_dueño_pokemon(self.custom_getText(ctx.player(2)), p_dest),
            destino_pokemon=p_dest,
        )

    @override
    def enterMoveManyCounters(self, ctx: ptcgParser.MoveManyCountersContext):
        super().enterMoveManyCounters(ctx)
        p_orig, p_dest = self.custom_getText(ctx.pokemon_card(0)), self.custom_getText(ctx.pokemon_card(1))
        self._registrar(
            "mover_contadores",
            self.custom_getText(ctx.player(0)),
            n=int(self.custom_getText(ctx.INT())),
            origen_jugador=self._resolver_dueño_pokemon(self.custom_getText(ctx.player(1)), p_orig),
            origen_pokemon=p_orig,
            destino_jugador=self._resolver_dueño_pokemon(self.custom_getText(ctx.player(2)), p_dest),
            destino_pokemon=p_dest,
        )

    @override
    def enterConditionOneCounter(self, ctx: ptcgParser.ConditionOneCounterContext):
        super().enterConditionOneCounter(ctx)
        self._registrar(
            "daño_condicion",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=1,
            condicion=F.traducir_condicion(self.custom_getText(ctx.CONDITION())),
        )

    @override
    def enterConditionManyCounters(self, ctx: ptcgParser.ConditionManyCountersContext):
        super().enterConditionManyCounters(ctx)
        self._registrar(
            "daño_condicion",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=int(self.custom_getText(ctx.INT())),
            condicion=F.traducir_condicion(self.custom_getText(ctx.CONDITION())),
        )

    @override
    def enterConditionOn(self, ctx: ptcgParser.ConditionOnContext):
        super().enterConditionOn(ctx)
        self._registrar(
            "estado_on",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            condicion=F.traducir_condicion(self.custom_getText(ctx.CONDITION())),
        )

    @override
    def enterConditionOff(self, ctx: ptcgParser.ConditionOffContext):
        super().enterConditionOff(ctx)
        self._registrar(
            "estado_off",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            condicion=F.traducir_condicion(self.custom_getText(ctx.CONDITION())),
        )

    @override
    def enterConditionAllOff(self, ctx: ptcgParser.ConditionAllOffContext):
        super().enterConditionAllOff(ctx)
        self._registrar("estado_todos_off", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()))

    @override
    def enterTera_effect(self, ctx: ptcgParser.Tera_effectContext):
        super().enterTera_effect(ctx)
        self._registrar("tera", self.custom_getText(ctx.player()), pokemon=self.custom_getText(ctx.pokemon_card()))

    @override
    def enterDamage_prevented(self, ctx: ptcgParser.Damage_preventedContext):
        super().enterDamage_prevented(ctx)
        self._registrar("prevenido", self.jugador_turno_actual or "", pokemon=self.custom_getText(ctx.pokemon_card()))

    @override
    def enterChoice(self, ctx: ptcgParser.ChoiceContext):
        super().enterChoice(ctx)
        self._registrar("eleccion_ataque", self.custom_getText(ctx.player()), ataque=self.custom_getText(ctx.attack_name()))

    @override
    def enterHealDamage(self, ctx: ptcgParser.HealDamageContext):
        super().enterHealDamage(ctx)
        self._registrar(
            "curacion",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=int(self.custom_getText(ctx.INT())),
        )

    @override
    def enterHealCounters(self, ctx: ptcgParser.HealCountersContext):
        super().enterHealCounters(ctx)
        self._registrar(
            "curacion",
            self.custom_getText(ctx.player()),
            pokemon=self.custom_getText(ctx.pokemon_card()),
            n=int(self.custom_getText(ctx.INT())),
        )

    @override
    def enterCard_activated(self, ctx: ptcgParser.Card_activatedContext):
        super().enterCard_activated(ctx)
        self._registrar("carta_activada", self.jugador_turno_actual or "", carta=self.custom_getText(ctx.card_name()))

    # -------------------------------------------------------------------------
    # FASE 1: FIN DE PARTIDA (las 10 alternativas etiquetadas de end_reason)
    # -------------------------------------------------------------------------
    @override
    def enterEnd(self, ctx: ptcgParser.EndContext):
        super().enterEnd(ctx)
        razon = ctx.end_reason()
        mapa_clases = {
            ptcgParser.AllPrizesTakenContext: "all_prizes",
            ptcgParser.OpponentConcededContext: "conceded",
            ptcgParser.NoBenchPokemonContext: "no_bench",
            ptcgParser.NoBenchedPokemonBackupContext: "no_bench_backup",
            ptcgParser.InactiveTooLongContext: "inactive",
            ptcgParser.OpponentKnockedOutAllContext: "ko_all",
            ptcgParser.KnockedOutAllOpponentContext: "ko_all",
            ptcgParser.OpponentDeckOutContext: "deck_out",
            ptcgParser.YourDeckOutContext: "deck_out",
            ptcgParser.OpponentTookPrizesContext: "opponent_prizes",
        }
        clave = mapa_clases.get(type(razon), "")
        self.tipo_fin = clave
        if clave in F.MOTIVOS_FIN:
            self.motivo_fin = self._elegir(f"fin_{clave}", F.MOTIVOS_FIN[clave])

    # -------------------------------------------------------------------------
    # FASE 2: FILTRADO Y AGRUPACIÓN INTELIGENTE DE EVENTOS
    # -------------------------------------------------------------------------
    def _agrupar_eventos(self, eventos: List[EventoNarrativo]) -> List[EventoNarrativo]:
        """Omite detalles irrelevantes y agrupa acciones consecutivas o pertenecientes a la misma jugada."""
        kos_por_accion: set[Tuple[int, str, str]] = set()
        cambios_por_accion: set[Tuple[int, str]] = set()
        retirada_costes: Dict[Tuple[int, str, str], int] = {}
        retirada_relevo: Dict[Tuple[int, str], str] = {}
        premios_acciones: set[int] = set()
        acciones_con_eventos_propios: set[int] = set()

        for ev in eventos:
            if ev.tipo != "barajar_mazo":
                acciones_con_eventos_propios.add(ev.action_id)
            if ev.tipo == "ko":
                kos_por_accion.add((ev.action_id, ev.jugador, ev.datos["pokemon"]))
            elif ev.tipo == "cambio":
                cambios_por_accion.add((ev.action_id, ev.jugador))
            elif ev.tipo == "premio":
                premios_acciones.add(ev.action_id)

        retiradas_por_accion: Dict[Tuple[int, str], str] = {
            (ev.action_id, ev.jugador): ev.datos["pokemon"]
            for ev in eventos
            if ev.tipo == "retirada"
        }
        for ev in eventos:
            clave_ret = (ev.action_id, ev.jugador)
            if clave_ret in retiradas_por_accion:
                poke_ret = retiradas_por_accion[clave_ret]
                if ev.tipo == "descarte_pokemon" and ev.datos["pokemon"] == poke_ret:
                    retirada_costes[(ev.action_id, ev.jugador, poke_ret)] = (
                        retirada_costes.get((ev.action_id, ev.jugador, poke_ret), 0) + ev.datos["n"]
                    )
                elif ev.tipo == "nuevo_activo":
                    retirada_relevo[clave_ret] = ev.datos["pokemon"]

        filtrados: List[EventoNarrativo] = []
        for idx, ev in enumerate(eventos):
            if idx == 0 and ev.tipo == "robo" and not ev.datos.get("efecto"):
                continue
            if ev.tipo == "barajar_mazo" and ev.action_id in acciones_con_eventos_propios:
                continue
            if ev.tipo == "descarte_pokemon" and (ev.action_id, ev.jugador, ev.datos["pokemon"]) in kos_por_accion:
                continue
            if ev.tipo == "añadida_mano" and ev.action_id in premios_acciones:
                continue
            if ev.tipo == "nuevo_activo" and (ev.action_id, ev.jugador) in cambios_por_accion:
                continue
            clave_ret = (ev.action_id, ev.jugador)
            if clave_ret in retiradas_por_accion:
                poke_ret = retiradas_por_accion[clave_ret]
                if ev.tipo == "descarte_pokemon" and ev.datos["pokemon"] == poke_ret:
                    continue
                if ev.tipo == "nuevo_activo" and clave_ret in retirada_relevo:
                    continue
                if ev.tipo == "retirada" and clave_ret in retirada_relevo:
                    filtrados.append(EventoNarrativo(
                        "retirada_completa",
                        ev.jugador,
                        ev.action_id,
                        {
                            "sale": poke_ret,
                            "entra": retirada_relevo[clave_ret],
                            "coste": retirada_costes.get((ev.action_id, ev.jugador, poke_ret), 0),
                        },
                    ))
                    continue
            filtrados.append(ev)

        agrupados: List[EventoNarrativo] = []
        i = 0
        n = len(filtrados)
        while i < n:
            ev = filtrados[i]

            if ev.tipo == "contadores":
                # Primero se suman los contadores seguidos sobre un mismo Pokémon y luego se juntan
                # los de la misma jugada sobre Pokémon distintos (Phantom Dive, Cursed Blast...)
                reparto: List[EventoNarrativo] = []
                j = i
                while j < n and filtrados[j].tipo == "contadores" and filtrados[j].action_id == ev.action_id:
                    primero = filtrados[j]
                    total = primero.datos["n"]
                    j += 1
                    while (
                        j < n
                        and filtrados[j].tipo == "contadores"
                        and filtrados[j].action_id == primero.action_id
                        and filtrados[j].jugador == primero.jugador
                        and filtrados[j].datos["pokemon"] == primero.datos["pokemon"]
                    ):
                        total += filtrados[j].datos["n"]
                        j += 1
                    reparto.append(EventoNarrativo(
                        "contadores",
                        primero.jugador,
                        primero.action_id,
                        {"actor": primero.datos["actor"], "pokemon": primero.datos["pokemon"], "n": total},
                    ))
                if len(reparto) == 1:
                    agrupados.append(reparto[0])
                else:
                    agrupados.append(EventoNarrativo("contadores_grupo", ev.jugador, ev.action_id, {"eventos": reparto}))
                i = j
                continue

            if ev.tipo == "banca":
                pokes = [ev.datos["pokemon"]]
                j = i + 1
                while j < n and filtrados[j].tipo == "banca" and filtrados[j].jugador == ev.jugador:
                    pokes.append(filtrados[j].datos["pokemon"])
                    j += 1
                agrupados.append(EventoNarrativo("banca_grupo", ev.jugador, ev.action_id, {"pokemons": pokes}))
                i = j
                continue

            if ev.tipo == "evolucion":
                evos = [(ev.datos["de"], ev.datos["a"], ev.datos["lugar"])]
                j = i + 1
                while j < n and filtrados[j].tipo == "evolucion" and filtrados[j].jugador == ev.jugador:
                    evos.append((filtrados[j].datos["de"], filtrados[j].datos["a"], filtrados[j].datos["lugar"]))
                    j += 1
                agrupados.append(EventoNarrativo("evolucion_grupo", ev.jugador, ev.action_id, {"evoluciones": evos}))
                i = j
                continue

            if ev.tipo == "adjuntar":
                uniones = [(ev.datos["carta"], ev.datos["pokemon"], ev.datos["es_herramienta"])]
                j = i + 1
                while (
                    j < n
                    and filtrados[j].tipo == "adjuntar"
                    and filtrados[j].jugador == ev.jugador
                    and (filtrados[j].action_id == ev.action_id or not self._es_accion_compleja(filtrados, j))
                ):
                    uniones.append((filtrados[j].datos["carta"], filtrados[j].datos["pokemon"], filtrados[j].datos["es_herramienta"]))
                    j += 1
                agrupados.append(EventoNarrativo("adjuntar_grupo", ev.jugador, ev.action_id, {"uniones": uniones}))
                i = j
                continue

            if ev.tipo == "ko":
                kos = [ev]
                j = i + 1
                while j < n and filtrados[j].tipo == "ko" and filtrados[j].action_id == ev.action_id:
                    kos.append(filtrados[j])
                    j += 1
                if len(kos) > 1:
                    agrupados.append(EventoNarrativo("ko_multiple", ev.jugador, ev.action_id, {"kos": kos}))
                    i = j
                    continue

            agrupados.append(ev)
            i += 1

        # Enlazar Entrenadores y Habilidades con sus consecuencias directas del mismo action_id
        enlazados: List[EventoNarrativo] = []
        i = 0
        m = len(agrupados)
        while i < m:
            ev = agrupados[i]

            if ev.tipo in ("entrenador", "usar_estadio"):
                efectos = []
                j = i + 1
                while j < m and agrupados[j].action_id == ev.action_id:
                    efectos.append(agrupados[j])
                    j += 1
                tipos = [e.tipo for e in efectos]

                if len(efectos) == 4 and tipos == ["barajar_en_mazo", "barajar_en_mazo", "robo", "robo"]:
                    robos = {e.jugador: e.datos["n"] for e in efectos[2:]}
                    rival = self.obtener_nombre_jugador_contrario(ev.jugador) or ""
                    enlazados.append(EventoNarrativo(
                        "entrenador_renovar_ambos",
                        ev.jugador,
                        ev.action_id,
                        {
                            "carta": ev.datos["carta"],
                            "rival": rival,
                            "robos_propios": robos.get(ev.jugador, 0),
                            "robos_rival": robos.get(rival, 0),
                        },
                    ))
                    i = j
                    continue

                if tipos == ["barajar_en_mazo", "robo"] and efectos[0].jugador == ev.jugador:
                    enlazados.append(EventoNarrativo(
                        "entrenador_renovar",
                        ev.jugador,
                        ev.action_id,
                        {
                            "carta": ev.datos["carta"],
                            "devueltas": efectos[0].datos["n"],
                            "robadas": efectos[1].datos["n"],
                            "cartas_robadas": efectos[1].datos["cartas"],
                        },
                    ))
                    i = j
                    continue

                if tipos == ["descarte_mano", "robo"] and efectos[0].jugador == ev.jugador:
                    enlazados.append(EventoNarrativo(
                        "entrenador_descarte_robo",
                        ev.jugador,
                        ev.action_id,
                        {
                            "carta": ev.datos["carta"],
                            "descartadas_n": efectos[0].datos["n"],
                            "descartadas": efectos[0].datos["cartas"],
                            "robadas_n": efectos[1].datos["n"],
                            "robadas": efectos[1].datos["cartas"],
                        },
                    ))
                    i = j
                    continue

                if tipos == ["robo"] and efectos[0].jugador == ev.jugador:
                    enlazados.append(EventoNarrativo(
                        "entrenador_robo",
                        ev.jugador,
                        ev.action_id,
                        {"carta": ev.datos["carta"], "n": efectos[0].datos["n"], "cartas": efectos[0].datos["cartas"]},
                    ))
                    i = j
                    continue

                if tipos == ["banca_grupo"] and efectos[0].jugador == ev.jugador:
                    enlazados.append(EventoNarrativo(
                        "entrenador_banca",
                        ev.jugador,
                        ev.action_id,
                        {"carta": ev.datos["carta"], "pokemons": efectos[0].datos["pokemons"]},
                    ))
                    i = j
                    continue

                if tipos == ["barajar_en_mazo"] and efectos[0].jugador == ev.jugador:
                    enlazados.append(EventoNarrativo(
                        "entrenador_barajar",
                        ev.jugador,
                        ev.action_id,
                        {"carta": ev.datos["carta"], "n": efectos[0].datos["n"], "cartas": efectos[0].datos["cartas"]},
                    ))
                    i = j
                    continue

                if tipos == ["cambio"]:
                    enlazados.append(EventoNarrativo(
                        "entrenador_cambio",
                        ev.jugador,
                        ev.action_id,
                        {
                            "carta": ev.datos["carta"],
                            "objetivo_jugador": efectos[0].jugador,
                            "entra": efectos[0].datos["entra"],
                            "sale": efectos[0].datos["sale"],
                        },
                    ))
                    i = j
                    continue

                if tipos == ["cambio", "cambio"]:
                    enlazados.append(EventoNarrativo(
                        "entrenador_cambio_doble",
                        ev.jugador,
                        ev.action_id,
                        {"carta": ev.datos["carta"], "cambios": efectos},
                    ))
                    i = j
                    continue

                if tipos == ["evolucion_grupo"] and len(efectos[0].datos["evoluciones"]) == 1:
                    de, a, lugar = efectos[0].datos["evoluciones"][0]
                    enlazados.append(EventoNarrativo(
                        "entrenador_evolucion",
                        ev.jugador,
                        ev.action_id,
                        {"carta": ev.datos["carta"], "de": de, "a": a, "lugar": lugar},
                    ))
                    i = j
                    continue

                if tipos == ["recuperar"] and efectos[0].jugador == ev.jugador:
                    enlazados.append(EventoNarrativo(
                        "entrenador_recuperar",
                        ev.jugador,
                        ev.action_id,
                        {"carta": ev.datos["carta"], "n": efectos[0].datos["n"], "cartas": efectos[0].datos["cartas"]},
                    ))
                    i = j
                    continue

            if ev.tipo == "habilidad":
                # Habilidad + descarte + robo (ej. Lunar Cycle, Trade)
                if (
                    i + 2 < m
                    and agrupados[i + 1].action_id == ev.action_id
                    and agrupados[i + 2].action_id == ev.action_id
                    and agrupados[i + 1].tipo == "descarte_mano"
                    and agrupados[i + 2].tipo == "robo"
                    and agrupados[i + 1].jugador == ev.jugador
                    and agrupados[i + 2].jugador == ev.jugador
                ):
                    enlazados.append(EventoNarrativo(
                        "habilidad_descarte_robo",
                        ev.jugador,
                        ev.action_id,
                        {
                            "pokemon": ev.datos["pokemon"],
                            "habilidad": ev.datos["habilidad"],
                            "descartadas_n": agrupados[i + 1].datos["n"],
                            "descartadas": agrupados[i + 1].datos["cartas"],
                            "robadas_n": agrupados[i + 2].datos["n"],
                            "robadas": agrupados[i + 2].datos["cartas"],
                        },
                    ))
                    i += 3
                    continue

                if i + 1 < m and agrupados[i + 1].action_id == ev.action_id:
                    sig = agrupados[i + 1]
                    if sig.tipo == "robo" and sig.jugador == ev.jugador:
                        enlazados.append(EventoNarrativo(
                            "habilidad_robo",
                            ev.jugador,
                            ev.action_id,
                            {"pokemon": ev.datos["pokemon"], "habilidad": ev.datos["habilidad"], "n": sig.datos["n"], "cartas": sig.datos["cartas"]},
                        ))
                        i += 2
                        continue
                    if sig.tipo == "cambio":
                        enlazados.append(EventoNarrativo(
                            "habilidad_cambio",
                            ev.jugador,
                            ev.action_id,
                            {
                                "pokemon": ev.datos["pokemon"],
                                "habilidad": ev.datos["habilidad"],
                                "objetivo_jugador": sig.jugador,
                                "entra": sig.datos["entra"],
                                "sale": sig.datos["sale"],
                            },
                        ))
                        i += 2
                        continue
                    if sig.tipo == "contadores":
                        enlazados.append(EventoNarrativo(
                            "habilidad_contadores",
                            ev.jugador,
                            ev.action_id,
                            {
                                "pokemon": ev.datos["pokemon"],
                                "habilidad": ev.datos["habilidad"],
                                "objetivo_jugador": sig.jugador,
                                "objetivo_pokemon": sig.datos["pokemon"],
                                "n": sig.datos["n"],
                            },
                        ))
                        i += 2
                        continue
                    if sig.tipo == "mover_contadores":
                        enlazados.append(EventoNarrativo(
                            "habilidad_mover_contadores",
                            ev.jugador,
                            ev.action_id,
                            {"pokemon": ev.datos["pokemon"], "habilidad": ev.datos["habilidad"], **sig.datos},
                        ))
                        i += 2
                        continue
                    if sig.tipo == "adjuntar_grupo" and sig.jugador == ev.jugador:
                        enlazados.append(EventoNarrativo(
                            "habilidad_adjuntar",
                            ev.jugador,
                            ev.action_id,
                            {"pokemon": ev.datos["pokemon"], "habilidad": ev.datos["habilidad"], "uniones": sig.datos["uniones"]},
                        ))
                        i += 2
                        continue

            enlazados.append(ev)
            i += 1

        return enlazados

    @staticmethod
    def _es_accion_compleja(eventos: List[EventoNarrativo], idx: int) -> bool:
        """Comprueba si el evento en idx pertenece a un action_id con otro evento previo distinto."""
        aid = eventos[idx].action_id
        return idx > 0 and eventos[idx - 1].action_id == aid and eventos[idx - 1].tipo != eventos[idx].tipo

    # -------------------------------------------------------------------------
    # FASE 2: FORMATEADORES DE BLOQUES
    # -------------------------------------------------------------------------
    @staticmethod
    def _resumir_cartas(n: int, cartas: List[str], umbral_enumerar: int = 3) -> str:
        """Enumera búsquedas concretas (1-3 cartas) y resume robos grandes (>=4 cartas)."""
        if cartas and len(cartas) <= umbral_enumerar and n <= umbral_enumerar:
            return F.contar_y_enumerar(cartas)
        return F.cartas_str(n)

    def _formatear_adjuntar_predicado(self, uniones: List[Tuple[str, str, bool]]) -> str:
        """Genera el predicado verbal sin sujeto, agrupando por Pokémon y contando cartas repetidas."""
        if len(uniones) == 1:
            carta, poke, es_herr = uniones[0]
            if es_herr:
                verbo = self._elegir("adj_herr", ["equipó", "acopló la herramienta", "colocó"])
                return f"{verbo} {carta} a {poke}."
            verbo = self._elegir("adj_ener", ["unió", "vinculó", "acopló"])
            return f"{verbo} {carta} a {poke}."

        por_pokemon: Dict[str, List[str]] = {}
        todas_herr = True
        for carta, poke, es_herr in uniones:
            por_pokemon.setdefault(poke, []).append(carta)
            if not es_herr:
                todas_herr = False

        if len(por_pokemon) == 1:
            poke, lista_c = next(iter(por_pokemon.items()))
            cartas_txt = F.contar_y_enumerar(lista_c)
            verbo = self._elegir("adj_multi", ["equipó", "acopló"] if todas_herr else ["unió", "cargó con", "acopló"])
            if verbo == "cargó con":
                return f"cargó a {poke} con {cartas_txt}."
            return f"{verbo} {cartas_txt} a {poke}."

        partes = [f"{F.contar_y_enumerar(cs)} a {pk}" for pk, cs in por_pokemon.items()]
        verbo = self._elegir("adj_ener", ["unió", "vinculó", "acopló"])
        return f"{verbo} {F.enumerar(partes)}."

    @staticmethod
    def _formatear_cambio_inline(actor: str, jugador_cambio: str, entra: str, sale: str) -> str:
        es_propio = actor == jugador_cambio
        if entra == sale:
            if es_propio:
                return f"relevó a su {sale} por otro ejemplar de la banca"
            return f"obligó a {jugador_cambio} a relevar a su {sale} por otro ejemplar de la banca"
        if es_propio:
            return f"llevó a su {entra} al puesto activo en lugar de {sale}"
        return f"llevó al {entra} de {jugador_cambio} al puesto activo en lugar de {sale}"

    # -------------------------------------------------------------------------
    # FASE 2: REDACCIÓN DE INTRODUCCIÓN, TURNOS, CHEQUEO Y CIERRE
    # -------------------------------------------------------------------------
    def _redactar_introduccion(self) -> str:
        nombres = list(self.jugadores.keys())
        j1, j2 = nombres[0], nombres[1]
        ganador_moneda = str(self.setup_info["coin_winner"] or j1)
        decisor = str(self.setup_info["order_decider"] or ganador_moneda)
        eleccion = self.setup_info["order_choice"]

        if eleccion == "second":
            primero = self.obtener_nombre_jugador_contrario(decisor) or j2
            intro = self._elegir("intro_seg", F.INTRO_SEGUNDO).format(
                j1=j1, j2=j2, ganador=ganador_moneda, primero=primero
            )
        else:
            primero = decisor
            intro = self._elegir("intro_pri", F.INTRO_PRIMERO).format(
                j1=j1, j2=j2, ganador=ganador_moneda
            )
        if decisor != ganador_moneda:
            # El orden lo eligió quien perdió la moneda, así que no vale decir que el ganador "decidió" o "cedió"
            if primero == ganador_moneda:
                intro = self._elegir("intro_pri", F.INTRO_PRIMERO).format(j1=j1, j2=j2, ganador=ganador_moneda)
            else:
                intro = self._elegir("intro_otro", F.INTRO_DECIDE_OTRO).format(
                    j1=j1, j2=j2, ganador=ganador_moneda, primero=primero
                )
        segundo = self.obtener_nombre_jugador_contrario(primero) or (j2 if primero == j1 else j1)

        notas_mulligan: List[str] = []
        for p, n in self.setup_info["mulligans"].items():
            rival = self.obtener_nombre_jugador_contrario(p)
            extra = self.setup_info["mulligan_extra"].get(rival, 0) if rival else 0
            veces = "una vez" if n == 1 else f"{F.numero(n)} veces"
            # El segundo jugador con mulligan no repite la frase entera ("Ana tuvo que repetir... y Beto, una vez")
            texto_m = f"{p}, {veces}" if notas_mulligan else f"{p} tuvo que repetir su mano inicial {veces}"
            if extra > 0 and rival:
                adicional = "adicional" if extra == 1 else "adicionales"
                texto_m += f", por lo que {rival} robó {F.cartas_str(extra)} {adicional}"
            notas_mulligan.append(texto_m)
        if notas_mulligan:
            intro += " En la preparación, " + F.enumerar(notas_mulligan) + "."

        despliegues: List[str] = []
        for p in (primero, segundo):
            act = self.setup_info["activos"].get(p)
            banca = self.setup_info["bancas"].get(p, [])
            if act and banca:
                despliegues.append(f"{p} colocó a {act} en el puesto activo con {F.contar_y_enumerar(banca)} en la banca")
            elif act:
                despliegues.append(f"{p} arrancó únicamente con {act} en el puesto activo")
        if despliegues:
            enlace_mesa = self._elegir("intro_mesa", F.INTRO_MESA)
            intro += f" {enlace_mesa} " + ", mientras que ".join(despliegues) + "."

        return F.contraer_articulos(intro)

    def _redactar_turno(self, turno: TurnoRegistrado) -> str:
        num_turno = turno.numero
        jugador = turno.jugador
        es_ultimo_turno = num_turno == self.n_turnos
        evs = self._agrupar_eventos(turno.eventos)

        if not evs:
            if es_ultimo_turno and self.tipo_fin == "deck_out":
                return self._elegir("fin_t_deck", F.TURNO_FINAL_DECKOUT).format(n=num_turno, jugador=jugador)
            if es_ultimo_turno and self.tipo_fin == "conceded":
                # Se rinde el perdedor, que no tiene por qué ser el jugador del turno
                perdedor = self.obtener_nombre_jugador_contrario(self.ganador) if self.ganador else jugador
                if perdedor == jugador:
                    return self._elegir("fin_t_conc", F.TURNO_FINAL_RENDICION).format(n=num_turno, jugador=jugador)
                return self._elegir("fin_t_conc_rival", F.TURNO_FINAL_RENDICION_RIVAL).format(n=num_turno, jugador=jugador, perdedor=perdedor)
            hubo_robo = any(e.tipo == "robo" for e in turno.eventos)
            plantillas = F.TURNO_VACIO_ROBO if hubo_robo else F.TURNO_VACIO_SIN_ROBO
            return self._elegir("turno_vacio", plantillas).format(n=num_turno, jugador=jugador)

        acciones_decisivas: set[int] = set()
        for e in evs:
            if e.tipo == "premio" and e.datos.get("restantes") == 0:
                acciones_decisivas.add(e.action_id)
        if es_ultimo_turno and self.tipo_fin in ("no_bench", "no_bench_backup", "ko_all"):
            for e in reversed(evs):
                if e.tipo in ("ko", "ko_multiple"):
                    acciones_decisivas.add(e.action_id)
                    break

        es_turno_decisivo = bool(acciones_decisivas)
        tuvo_ataque = any(e.tipo in ("ataque", "ataque_sin_objetivo") for e in evs)

        # Elegir la apertura primero para saber si ya nombra al jugador (evita "Turno 4 (X): X ...")
        if num_turno == 1:
            apertura = self._elegir("ap_t1", F.APERTURA_T1)
        elif es_turno_decisivo:
            apertura = self._elegir("ap_fin", F.APERTURA_FINAL).format(n=num_turno)
        elif not tuvo_ataque:
            apertura = self._elegir("ap_des", F.APERTURA_DESARROLLO).format(n=num_turno, jugador=jugador)
        else:
            apertura = self._elegir("ap_nor", F.APERTURA_NORMAL).format(n=num_turno, jugador=jugador)

        frases: List[str] = []
        apertura_con_jugador = apertura.endswith(":") and jugador in apertura
        ultimo_sujeto: Optional[str] = jugador if apertura_con_jugador else None
        seguidas_mismo_sujeto = 0

        def sujeto_para(quien: str) -> str:
            """Devuelve '' (sujeto tácito) si el autor coincide con la frase anterior; si no, su nombre."""
            nonlocal ultimo_sujeto, seguidas_mismo_sujeto
            if quien == ultimo_sujeto and seguidas_mismo_sujeto < 3:
                seguidas_mismo_sujeto += 1
                return ""
            ultimo_sujeto = quien
            seguidas_mismo_sujeto = 0
            return quien

        for idx, ev in enumerate(evs):
            t = ev.tipo
            d = ev.datos
            frase = ""

            if t == "banca_grupo":
                suj = sujeto_para(ev.jugador)
                pred = self._elegir("banca", F.PLANTILLAS_BANCA).format(lista=F.contar_y_enumerar(d["pokemons"]))
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "banca_oculta":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(suj, f"buscó y bajó {d['n']} Pokémon directamente a la banca.")

            elif t == "jugar_activo":
                suj = sujeto_para(ev.jugador)
                pred = self._elegir("j_act", F.PLANTILLAS_JUGAR_ACTIVO).format(pokemon=d["pokemon"])
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "estadio":
                suj = sujeto_para(ev.jugador)
                pred = self._elegir("estadio", F.PLANTILLAS_ESTADIO).format(carta=d["carta"])
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "usar_estadio":
                suj = sujeto_para(ev.jugador)
                pred = self._elegir("u_est", F.PLANTILLAS_USAR_ESTADIO).format(carta=d["carta"])
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador":
                suj = sujeto_para(ev.jugador)
                pred = self._elegir("entr", F.PLANTILLAS_ENTRENADOR).format(carta=d["carta"])
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_renovar":
                suj = sujeto_para(ev.jugador)
                pred = self._elegir("e_ren", F.PLANTILLAS_ENTRENADOR_RENOVAR).format(
                    carta=d["carta"],
                    devueltas=F.cartas_str(d["devueltas"]),
                    robadas=self._resumir_cartas(d["robadas"], d["cartas_robadas"]),
                )
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_renovar_ambos":
                suj = sujeto_para(ev.jugador)
                if d["robos_propios"] == d["robos_rival"]:
                    pred = f"jugó {d['carta']} para que ambos renovaran la mano con {F.cartas_str(d['robos_propios'])}."
                else:
                    pred = (
                        f"jugó {d['carta']}, renovó su mano con {F.cartas_str(d['robos_propios'])} "
                        f"y dejó a {d['rival']} con {F.cartas_str(d['robos_rival'])}."
                    )
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_descarte_robo":
                suj = sujeto_para(ev.jugador)
                desc = self._resumir_cartas(d["descartadas_n"], d["descartadas"])
                rob = self._resumir_cartas(d["robadas_n"], d["robadas"])
                pred = self._elegir("e_dr", F.PLANTILLAS_ENTRENADOR_DESCARTE_ROBO).format(
                    carta=d["carta"], descartadas=desc, robadas=rob
                )
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_robo":
                suj = sujeto_para(ev.jugador)
                que = self._resumir_cartas(d["n"], d["cartas"])
                pred = self._elegir("e_rob", F.PLANTILLAS_ENTRENADOR_ROBO).format(carta=d["carta"], que=que)
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_banca":
                suj = sujeto_para(ev.jugador)
                pred = self._elegir("e_ban", F.PLANTILLAS_ENTRENADOR_BANCA).format(
                    carta=d["carta"], lista=F.contar_y_enumerar(d["pokemons"])
                )
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_barajar":
                suj = sujeto_para(ev.jugador)
                que = self._resumir_cartas(d["n"], d["cartas"])
                pred = self._elegir("e_bar", F.PLANTILLAS_ENTRENADOR_BARAJAR).format(carta=d["carta"], que=que)
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_cambio":
                suj = sujeto_para(ev.jugador)
                mismo_poke = d["entra"] == d["sale"]
                if d["objetivo_jugador"] == ev.jugador:
                    plantillas = F.PLANTILLAS_ENTRENADOR_CAMBIO_PROPIO_IGUAL if mismo_poke else F.PLANTILLAS_ENTRENADOR_CAMBIO_PROPIO
                    pred = self._elegir("e_cp", plantillas).format(carta=d["carta"], entra=d["entra"], sale=d["sale"])
                else:
                    plantillas = F.PLANTILLAS_ENTRENADOR_CAMBIO_RIVAL_IGUAL if mismo_poke else F.PLANTILLAS_ENTRENADOR_CAMBIO_RIVAL
                    pred = self._elegir("e_cr", plantillas).format(
                        carta=d["carta"], objetivo=d["objetivo_jugador"], entra=d["entra"], sale=d["sale"]
                    )
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_cambio_doble":
                suj = sujeto_para(ev.jugador)
                c1, c2 = d["cambios"][0], d["cambios"][1]
                p1 = self._formatear_cambio_inline(ev.jugador, c1.jugador, c1.datos["entra"], c1.datos["sale"])
                p2 = self._formatear_cambio_inline(ev.jugador, c2.jugador, c2.datos["entra"], c2.datos["sale"])
                frase = F.aplicar_sujeto(suj, f"jugó {d['carta']}: {p1} y {p2}.")

            elif t == "entrenador_evolucion":
                suj = sujeto_para(ev.jugador)
                donde = "en el puesto activo" if "Active" in d["lugar"] else "en la banca"
                pred = self._elegir("e_evo", F.PLANTILLAS_ENTRENADOR_EVO).format(
                    carta=d["carta"], de=d["de"], a=d["a"], donde=donde
                )
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "entrenador_recuperar":
                suj = sujeto_para(ev.jugador)
                que = self._resumir_cartas(d["n"], d["cartas"])
                pred = self._elegir("e_rec", F.PLANTILLAS_ENTRENADOR_RECUP).format(carta=d["carta"], que=que)
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "robo":
                if d.get("efecto"):
                    suj = sujeto_para(ev.jugador)
                    if d["cartas"] and len(d["cartas"]) <= 3 and d["n"] <= 3:
                        pred = self._elegir("rob_n", F.PLANTILLAS_ROBO_CON_NOMBRE).format(que=F.contar_y_enumerar(d["cartas"]))
                    else:
                        pred = self._elegir("rob_o", F.PLANTILLAS_ROBO_OCULTO).format(cant=F.cartas_str(d["n"]))
                    frase = F.aplicar_sujeto(suj, pred)

            elif t == "añadida_mano":
                suj = sujeto_para(ev.jugador)
                que = d["carta"] if d["carta"] else "una carta"
                frase = F.aplicar_sujeto(suj, f"incorporó {que} a su mano.")

            elif t == "barajar_mazo":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(suj, "barajó su mazo.")

            elif t == "barajar_en_mazo":
                suj = sujeto_para(ev.jugador)
                que = self._resumir_cartas(d["n"], d["cartas"])
                frase = F.aplicar_sujeto(suj, f"devolvió {que} al mazo.")

            elif t == "barajar_premios":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(suj, "barajó sus cartas de premio.")

            elif t == "barajar_mano":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(suj, "devolvió sus cartas al mazo.")

            elif t == "descarte_mano":
                suj = sujeto_para(ev.jugador)
                que = self._resumir_cartas(d["n"], d["cartas"])
                pred = self._elegir("desc", F.PLANTILLAS_DESCARTE).format(que=que)
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "descarte_pokemon":
                que = self._resumir_cartas(d["n"], d["cartas"])
                verbo = "Se descartó" if d["n"] == 1 else "Se descartaron"
                frase = f"{verbo} {que} del {d['pokemon']} de {ev.jugador}."
                ultimo_sujeto = None

            elif t == "recuperar":
                suj = sujeto_para(ev.jugador)
                que = self._resumir_cartas(d["n"], d["cartas"])
                pred = self._elegir("recup", F.PLANTILLAS_RECUPERAR).format(que=que)
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "mover_premios":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(suj, f"envió {F.cartas_str(d['n'])} a la zona de premios.")

            elif t == "fondo_mazo":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(suj, f"colocó {F.cartas_str(d['n'])} en la parte inferior de su mazo.")

            elif t == "cima_mazo":
                suj = sujeto_para(ev.jugador)
                que = d["carta"] if d["carta"] else "una carta"
                frase = F.aplicar_sujeto(suj, f"situó {que} en la parte superior de su mazo.")

            elif t == "mover_descarte":
                suj = sujeto_para(ev.jugador)
                que = self._resumir_cartas(d["n"], d["cartas"])
                frase = F.aplicar_sujeto(suj, f"mandó {que} a la pila de descartes.")

            elif t == "evolucion_grupo":
                suj = sujeto_para(ev.jugador)
                evos = d["evoluciones"]
                if len(evos) == 1:
                    de, a, lugar = evos[0]
                    donde = "en el puesto activo" if "Active" in lugar else "en la banca"
                    pred = self._elegir("evo", F.PLANTILLAS_EVOLUCION).format(de=de, a=a, donde=donde)
                    frase = F.aplicar_sujeto(suj, pred)
                else:
                    partes_e = [
                        f"{de} en {a} ({'puesto activo' if 'Active' in lug else 'banca'})"
                        for de, a, lug in evos
                    ]
                    frase = F.aplicar_sujeto(suj, f"encadenó varias evoluciones: {F.enumerar(partes_e)}.")

            elif t == "adjuntar_grupo":
                suj = sujeto_para(ev.jugador)
                pred = self._formatear_adjuntar_predicado(d["uniones"])
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "habilidad":
                mismo = ultimo_sujeto == ev.jugador
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                if mismo:
                    frase = self._elegir("hab_tac", [
                        f"Recurrió a la habilidad {d['habilidad']} de {d['pokemon']}.",
                        f"Su {d['pokemon']} activó la habilidad {d['habilidad']}.",
                    ])
                else:
                    frase = self._elegir("hab", F.PLANTILLAS_HABILIDAD).format(
                        pokemon=d["pokemon"], jugador=ev.jugador, habilidad=d["habilidad"]
                    )

            elif t == "habilidad_robo":
                mismo = ultimo_sujeto == ev.jugador
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                que = self._resumir_cartas(d["n"], d["cartas"])
                if mismo:
                    frase = self._elegir("hab_rob_tac", [
                        f"Utilizó {d['habilidad']} de {d['pokemon']} para sumar {que}.",
                        f"{d['pokemon']} activó {d['habilidad']} y trajo {que} a su mano.",
                    ])
                else:
                    frase = self._elegir("hab_rob", F.PLANTILLAS_HABILIDAD_ROBO).format(
                        pokemon=d["pokemon"], jugador=ev.jugador, habilidad=d["habilidad"], que=que
                    )

            elif t == "habilidad_descarte_robo":
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                desc = self._resumir_cartas(d["descartadas_n"], d["descartadas"])
                rob = self._resumir_cartas(d["robadas_n"], d["robadas"])
                frase = self._elegir("hab_dr", F.PLANTILLAS_HABILIDAD_DESCARTE_ROBO).format(
                    pokemon=d["pokemon"],
                    jugador=ev.jugador,
                    habilidad=d["habilidad"],
                    descartadas=desc,
                    robadas=rob,
                )

            elif t == "habilidad_cambio":
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                if d["objetivo_jugador"] == ev.jugador:
                    if d["entra"] == d["sale"]:
                        frase = f"{d['pokemon']} activó {d['habilidad']} y {ev.jugador} relevó a su {d['sale']} por otro ejemplar de la banca."
                    else:
                        frase = self._elegir("hab_cp", F.PLANTILLAS_HABILIDAD_CAMBIO_PROPIO).format(
                            pokemon=d["pokemon"], habilidad=d["habilidad"], jugador=ev.jugador, entra=d["entra"], sale=d["sale"]
                        )
                else:
                    if d["entra"] == d["sale"]:
                        frase = f"{d['pokemon']} activó {d['habilidad']} y obligó a {d['objetivo_jugador']} a relevar a su {d['sale']} por otro ejemplar."
                    else:
                        frase = self._elegir("hab_cr", F.PLANTILLAS_HABILIDAD_CAMBIO_RIVAL).format(
                            pokemon=d["pokemon"],
                            habilidad=d["habilidad"],
                            jugador=ev.jugador,
                            objetivo=d["objetivo_jugador"],
                            entra=d["entra"],
                            sale=d["sale"],
                        )

            elif t == "habilidad_contadores":
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                if d["objetivo_jugador"] == ev.jugador:
                    obj = f"su propio {d['objetivo_pokemon']}"
                else:
                    obj = f"el {d['objetivo_pokemon']} de {d['objetivo_jugador']}"
                frase = self._elegir("hab_cnt", F.PLANTILLAS_HABILIDAD_CONTADORES).format(
                    pokemon=d["pokemon"],
                    jugador=ev.jugador,
                    habilidad=d["habilidad"],
                    contadores=F.contadores_str(d["n"]),
                    objetivo=obj,
                )

            elif t == "habilidad_mover_contadores":
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                frase = (
                    f"{d['pokemon']} usó {d['habilidad']} para trasladar {F.contadores_str(d['n'])} "
                    f"del {d['origen_pokemon']} de {d['origen_jugador']} al {d['destino_pokemon']} de {d['destino_jugador']}."
                )

            elif t == "habilidad_adjuntar":
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                accion_e = self._formatear_adjuntar_predicado(d["uniones"])
                frase = self._elegir("hab_adj", F.PLANTILLAS_HABILIDAD_ENERGIA).format(
                    pokemon=d["pokemon"], habilidad=d["habilidad"], accion_energia=accion_e
                )

            elif t == "cambio":
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                plantillas = F.PLANTILLAS_CAMBIO_IGUAL if d["entra"] == d["sale"] else F.PLANTILLAS_CAMBIO
                frase = self._elegir("cambio", plantillas).format(
                    jugador=ev.jugador, entra=d["entra"], sale=d["sale"]
                )

            elif t == "retirada_completa":
                suj = sujeto_para(ev.jugador)
                coste_n = d.get("coste", 0)
                coste_txt = f" tras descartar {F.energias_str(coste_n)}" if coste_n > 0 else ""
                plantillas = F.PLANTILLAS_RETIRADA_IGUAL if d["entra"] == d["sale"] else F.PLANTILLAS_RETIRADA_COMPLETA
                pred = self._elegir("ret", plantillas).format(sale=d["sale"], entra=d["entra"], coste=coste_txt)
                frase = F.aplicar_sujeto(suj, pred)

            elif t == "retirada":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(suj, f"retiró a {d['pokemon']} a la banca.")

            elif t == "nuevo_activo":
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                frase = self._elegir("n_act", F.PLANTILLAS_NUEVO_ACTIVO).format(
                    jugador=ev.jugador, pokemon=d["pokemon"]
                )

            elif t == "estado_on":
                ultimo_sujeto = None
                frase = f"El {d['pokemon']} de {ev.jugador} quedó {d['condicion']}."

            elif t == "estado_off":
                ultimo_sujeto = None
                frase = f"El {d['pokemon']} de {ev.jugador} se recuperó y dejó de estar {d['condicion']}."

            elif t == "estado_todos_off":
                ultimo_sujeto = None
                frase = f"El {d['pokemon']} de {ev.jugador} se libró de todas sus condiciones especiales."

            elif t == "daño_condicion":
                ultimo_sujeto = None
                frase = f"El {d['pokemon']} de {ev.jugador} sufrió {F.contadores_str(d['n'])} por estar {d['condicion']}."

            elif t == "curacion":
                ultimo_sujeto = None
                frase = self._elegir("cura", F.PLANTILLAS_CURACION).format(
                    pokemon=d["pokemon"], jugador=ev.jugador, n=d["n"]
                )

            elif t == "tera":
                ultimo_sujeto = None
                frase = f"Se activó el efecto Teracristal del {d['pokemon']} de {ev.jugador}."

            elif t == "carta_activada":
                ultimo_sujeto = None
                frase = f"Se activó el efecto de {d['carta']}."

            elif t == "eleccion_ataque":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(suj, f"eligió el ataque {d['ataque']}.")

            elif t == "moneda":
                suj = sujeto_para(ev.jugador)
                if d["total"] == 1:
                    frase = F.aplicar_sujeto(suj, f"lanzó una moneda y salió {d['cara']}.")
                else:
                    cara_txt = F.cara_moneda_str(d["cara"], d["aciertos"])
                    if d["aciertos"] == 0:
                        frase = F.aplicar_sujeto(suj, f"lanzó {F.numero(d['total'])} monedas y no salió ninguna {F.cara_moneda_str(d['cara'], 1)}.")
                    else:
                        aciertos = "una" if d["aciertos"] == 1 else F.numero(d["aciertos"])
                        frase = F.aplicar_sujeto(
                            suj, f"lanzó {F.numero(d['total'])} monedas con un balance de {aciertos} {cara_txt}."
                        )

            elif t == "ataque":
                daño = d["daño"]
                if daño == 0:
                    verbo_atk, prep = self._elegir("atk_0", F.VERBOS_ATAQUE_CERO)
                elif daño <= 60:
                    verbo_atk, prep = self._elegir("atk_b", F.VERBOS_ATAQUE_BAJO)
                elif daño <= 150:
                    verbo_atk, prep = self._elegir("atk_m", F.VERBOS_ATAQUE_MEDIO)
                elif daño < 250:
                    verbo_atk, prep = self._elegir("atk_a", F.VERBOS_ATAQUE_ALTO)
                else:
                    verbo_atk, prep = self._elegir("atk_x", F.VERBOS_ATAQUE_BRUTAL)

                atacante_txt = f"Su {d['atacante']}" if ultimo_sujeto == ev.jugador else f"El {d['atacante']} de {ev.jugador}"
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                defensor_txt = f"al {d['defensor']} de {d['defensor_jugador']}" if prep == "a" else f"{prep} el {d['defensor']} de {d['defensor_jugador']}"
                frase = f"{atacante_txt} {verbo_atk} {d['ataque']} {defensor_txt}"

                if daño == 0:
                    frase += ", pero no le causó daño"
                else:
                    frase += f" y le causó {daño} puntos de daño"

                if d["desglose"]:
                    frase += f" ({', '.join(d['desglose'])})"
                elif d["nota_mod"]:
                    frase += f", condicionado por la {d['nota_mod']}"
                frase += "."

            elif t == "ataque_sin_objetivo":
                atacante_txt = f"Su {d['atacante']}" if ultimo_sujeto == ev.jugador else f"El {d['atacante']} de {ev.jugador}"
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                frase = self._elegir("atk_so", F.PLANTILLAS_ATAQUE_SIN_OBJ).format(
                    atacante=atacante_txt, jugador=ev.jugador, pokemon=d["atacante"], ataque=d["ataque"]
                )

            elif t == "daño_extra":
                ultimo_sujeto = None
                if ev.jugador == jugador:
                    frase = f"Por el retroceso, el {d['pokemon']} de {ev.jugador} sufrió {d['daño']} puntos de daño"
                else:
                    frase = f"Además, el {d['pokemon']} de {ev.jugador} recibió {d['daño']} puntos de daño"
                if d.get("desglose"):
                    frase += f" ({', '.join(d['desglose'])})"
                elif d.get("nota_mod"):
                    frase += f" debido a la {d['nota_mod']}"
                frase += "."

            elif t == "contadores":
                ultimo_sujeto = None
                obj = f"el {d['pokemon']} de {ev.jugador}"
                verbo = "Se colocó" if d["n"] == 1 else "Se colocaron"
                frase = self._elegir("cnt", [
                    f"{verbo} {F.contadores_str(d['n'])} sobre {obj}.",
                    f"El {d['pokemon']} de {ev.jugador} recibió {F.contadores_str(d['n'])}.",
                ])

            elif t == "contadores_grupo":
                ultimo_sujeto = None
                # Una parte por dueño, en el orden del log
                por_dueño: Dict[str, List[EventoNarrativo]] = {}
                for e in d["eventos"]:
                    por_dueño.setdefault(e.jugador, []).append(e)
                trozos = []
                for dueño, evs_d in por_dueño.items():
                    if len(evs_d) == 1:
                        e = evs_d[0]
                        trozos.append(f"el {e.datos['pokemon']} de {dueño} recibió {F.contadores_str(e.datos['n'])}")
                    else:
                        partes = [f"{'uno' if e.datos['n'] == 1 else F.numero(e.datos['n'])} en {e.datos['pokemon']}" for e in evs_d]
                        trozos.append(f"los Pokémon de {dueño} recibieron contadores de daño ({F.enumerar(partes)})")
                frase = F.capitalizar_frase(", y ".join(trozos)) + "."

            elif t == "mover_contadores":
                suj = sujeto_para(ev.jugador)
                frase = F.aplicar_sujeto(
                    suj,
                    f"movió {F.contadores_str(d['n'])} del {d['origen_pokemon']} de {d['origen_jugador']} "
                    f"al {d['destino_pokemon']} de {d['destino_jugador']}.",
                )

            elif t == "prevenido":
                ultimo_sujeto = None
                frase = f"Sin embargo, el daño sobre {d['pokemon']} quedó prevenido."

            elif t == "ko":
                ultimo_sujeto = None
                es_autoko = ev.jugador == jugador
                if es_autoko:
                    frase = f"El propio {d['pokemon']} de {ev.jugador} cayó también fuera de combate."
                elif ev.action_id in acciones_decisivas:
                    frase = self._elegir("ko_fin", F.PLANTILLAS_KO_FINAL).format(
                        pokemon=d["pokemon"], victima=ev.jugador
                    )
                else:
                    frase = self._elegir("ko_nor", F.PLANTILLAS_KO_NORMAL).format(
                        pokemon=d["pokemon"], victima=ev.jugador
                    )

            elif t == "ko_multiple":
                ultimo_sujeto = None
                kos: List[EventoNarrativo] = d["kos"]
                dueños = {k.jugador for k in kos}
                if len(dueños) == 1:
                    dueño = kos[0].jugador
                    pokes = F.contar_y_enumerar([k.datos["pokemon"] for k in kos])
                    if ev.action_id in acciones_decisivas:
                        frase = f"La ofensiva resultó definitiva: cayeron {pokes} de {dueño} y sentenciaron la partida."
                    else:
                        frase = f"La jugada se saldó con varias bajas para {dueño}, que perdió a {pokes}."
                else:
                    partes_ko = [f"al {k.datos['pokemon']} de {k.jugador}" for k in kos]
                    frase = f"El intercambio dejó fuera de combate {F.enumerar(partes_ko)}."

            elif t == "premio":
                ultimo_sujeto = ev.jugador
                seguidas_mismo_sujeto = 0
                n_prem = d["n"]
                rest = d["restantes"]
                rest_riv = d["restantes_rival"]
                premios_txt = F.premios_str(n_prem)

                if rest == 0:
                    frase = self._elegir("pr_fin", F.PLANTILLAS_PREMIO_FINAL).format(
                        jugador=ev.jugador, premios=premios_txt
                    )
                elif rest == 1:
                    frase = self._elegir("pr_mp", F.PLANTILLAS_PREMIO_MATCHPOINT).format(
                        jugador=ev.jugador, premios=premios_txt
                    )
                else:
                    if rest == rest_riv:
                        marcador = f"empate a {F.numero(rest)} premios restantes"
                    elif rest < rest_riv:
                        marcador = f"por delante con {F.numero(rest)} frente a {F.numero(rest_riv)}"
                    else:
                        marcador = f"le quedaban {F.numero(rest)} frente a {F.numero(rest_riv)}"

                    if not self._hubo_primer_premio:
                        self._hubo_primer_premio = True
                        frase = self._elegir("pr_1", F.PLANTILLAS_PREMIO_PRIMERO).format(
                            jugador=ev.jugador, premios=premios_txt, marcador=marcador
                        )
                    elif n_prem >= 2:
                        frase = self._elegir("pr_mul", F.PLANTILLAS_PREMIO_MULTIPLE).format(
                            jugador=ev.jugador, premios=premios_txt, marcador=marcador
                        )
                    else:
                        frase = self._elegir("pr_nor", F.PLANTILLAS_PREMIO_NORMAL).format(
                            jugador=ev.jugador, premios=premios_txt, marcador=marcador
                        )

            if not frase:
                continue

            puede_conector = idx > 0 and t not in ("ko", "ko_multiple", "premio", "nuevo_activo", "prevenido", "daño_extra")
            if puede_conector and self.rng.random() < 0.35:
                con = self._elegir("conector", F.CONECTORES)
                frase = f"{con} {F.minusculizar_si_procede(frase)}"
            frases.append(F.contraer_articulos(frase))

        if not frases:
            return f"En el turno {num_turno}, {jugador} completó una fase de transición sin cambios relevantes."

        cuerpo = " ".join(frases)
        if apertura.endswith(":"):
            return F.contraer_articulos(f"{apertura} {F.minusculizar_si_procede(cuerpo)}")
        return F.contraer_articulos(f"{apertura} {F.minusculizar_si_procede(cuerpo)}")

    def _redactar_checkup(self, eventos: List[EventoNarrativo]) -> str:
        partes: List[str] = []
        for ev in eventos:
            d = ev.datos
            if ev.tipo == "daño_condicion":
                partes.append(f"el {d['pokemon']} de {ev.jugador} sufrió {F.contadores_str(d['n'])} por estar {d['condicion']}")
            elif ev.tipo == "ko":
                partes.append(f"el {d['pokemon']} de {ev.jugador} cayó debilitado")
            elif ev.tipo == "premio":
                partes.append(f"{ev.jugador} cobró {F.premios_str(d['n'])}")
            elif ev.tipo == "nuevo_activo":
                partes.append(f"{ev.jugador} adelantó a {d['pokemon']} al puesto activo")
            elif ev.tipo == "estado_off":
                partes.append(f"el {d['pokemon']} de {ev.jugador} dejó de estar {d['condicion']}")
            elif ev.tipo == "estado_todos_off":
                partes.append(f"el {d['pokemon']} de {ev.jugador} se recuperó de todas sus condiciones")
            elif ev.tipo == "curacion":
                partes.append(f"el {d['pokemon']} de {ev.jugador} curó {d['n']} puntos de daño")
        if not partes:
            return ""
        return F.contraer_articulos("Durante el Chequeo Pokémon entre turnos, " + F.enumerar(partes) + ".")

    def _redactar_cierre(self) -> str:
        ganador = self.ganador or "quien se impuso"
        perdedor = self.obtener_nombre_jugador_contrario(ganador) if self.ganador else "su rival"
        j_gan = self.jugadores.get(ganador)
        j_per = self.jugadores.get(perdedor)
        motivo = f" {self.motivo_fin}" if self.motivo_fin else ""

        cierre = self._elegir("cierre", F.PLANTILLAS_CIERRE).format(
            turnos=F.turnos_str(self.n_turnos),
            ganador=ganador,
            perdedor=perdedor,
            motivo=motivo,
        )

        if j_gan and j_per:
            daño = j_gan.daño_infligido
            kos = j_gan.n_pokemons_noqueados
            rest_per = j_per.n_premios_restantes

            if daño == 0 and kos == 0 and j_per.daño_infligido == 0 and j_per.n_pokemons_noqueados == 0:
                cierre += " El encuentro terminó sin que llegaran a producirse bajas ni intercambios de daño."
            elif daño == 0 and kos == 0:
                # Solo atacó el perdedor
                partes_per: List[str] = []
                if j_per.daño_infligido > 0:
                    partes_per.append(f"acumuló {j_per.daño_infligido} puntos de daño infligido")
                if j_per.n_pokemons_noqueados > 0:
                    partes_per.append(f"dejó fuera de combate a {F.pokemon_rival_str(j_per.n_pokemons_noqueados)}")
                cierre += (f" En el balance final, {ganador} ganó sin llegar a infligir daño, "
                           f"mientras que {perdedor} {' y '.join(partes_per)}.")
            else:
                partes_bal: List[str] = []
                if daño > 0:
                    partes_bal.append(f"{ganador} acumuló {daño} puntos de daño infligido")
                if kos > 0:
                    partes_bal.append(f"dejó fuera de combate a {F.pokemon_rival_str(kos)}")
                resumen_gan = " y ".join(partes_bal)
                if rest_per == 6:
                    resumen_per = f"mientras que {perdedor} no llegó a estrenar su marcador de premios"
                else:
                    resumen_per = f"mientras que {perdedor} cerró el duelo con {F.premios_str(rest_per)} aún por recoger"
                cierre += f" En el balance final, {resumen_gan}, {resumen_per}."

        return F.contraer_articulos(cierre)

    def generar_cronica(self) -> str:
        self._ultima_plantilla.clear()
        self._hubo_primer_premio = False
        bloques = [self._redactar_introduccion()]
        for turno in self.turnos_registrados:
            parrafo = self._redactar_turno(turno)
            if turno.checkup:
                nota = self._redactar_checkup(turno.checkup)
                if nota:
                    parrafo += f" {nota}"
            if parrafo:
                bloques.append(parrafo)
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
    args = sys.argv[1:]
    if not args:
        elegidos = elegir_ficheros()
        if not elegidos:
            sys.exit("Uso: python PTCG/narrador.py <fichero_log.txt> [semilla]")
        ruta = elegidos[0]
        semilla = 42
    else:
        ruta = args[0]
        semilla = int(args[1]) if len(args) >= 2 else 42

    try:
        print(traducir_log(ruta, seed=semilla))
    except Exception as exc:
        sys.exit(f"Error al traducir {ruta}: {exc}")