import sys
from pathlib import Path
from typing import override

ANTLR_OUTPUT = Path(__file__).resolve().parent / "antlr_output"  # PTCG/antlr_output/, para poder lanzarlo desde cualquier sitio
sys.path.insert(0, str(ANTLR_OUTPUT))
from antlr_output.ptcgListener import ptcgListener  # noqa: E402
from antlr_output.ptcgParser import ptcgParser  # noqa: E402


# Ni el autodaño ni el daño de las condiciones especiales cuentan como daño infligido (marcado con "autodaño")

HABILIDADES_QUE_AUTOINFLIGEN_DAÑO = {"Sinister Surge"} # autodaño
CARTAS_QUE_SACAN_DE_MANO_EN_EFECTO = {"Rare Candy", "Teal Dance", "Excited Turbo"} # Sus efectos sí sacan cartas de la mano (el Stage 2 de Rare Candy, la energía de Teal Dance y Excited Turbo)
ORIGENES_QUE_BARAJAN_FUERA_DE_MANO = {"Energy Recycler", "Sonic Ripper"} # Barajan en el mazo cartas que no están en la mano
ATAQUES_QUE_DEVUELVEN_ACTIVO_A_MANO = {"Tuck Tail"} # Devuelven a la mano el Pokémon activo
CARTA_DESCONOCIDA = "?" # Carta de la mano del dueño cuyo nombre no sale en el log (mano tras un mulligan)
class Estado:
    def __init__(self, n_cartas_mano = 0, cartas_mano = [], daño_infligido = 0, n_premios_restantes = 6, n_pokemons_noqueados = 0, pokemon_activo = None, pokemons_banca = []):
        self.n_cartas_mano = n_cartas_mano
        self.cartas_mano = list(cartas_mano)
        self.daño_infligido = daño_infligido
        self.n_premios_restantes = n_premios_restantes
        self.n_pokemons_noqueados = n_pokemons_noqueados
        self.pokemon_activo = pokemon_activo
        self.pokemons_banca = list(pokemons_banca)
class Jugador:
    def __init__(self, nombre):
        self.nombre = nombre
        self.n_pokemons_noqueados = 0
        self.daño_infligido = 0
        self.n_premios_restantes = 6
        self.n_cartas_mano = 0
        self.cartas_mano = []
        self.activo = None
        self.banca = []
        self.historial_estados = []


class Partida_PTCG(ptcgListener):
    def __init__(self):
        self.jugadores = {}
        self.dueño_log = None
        self.ganador = None
        self.jugador_turno_actual = None
        self.n_turnos = 0
        self.esta_efecto_en_curso = False
        self.esta_colocacion_estadio_en_curso = False
        self.origen_en_curso = None
        self.ko_dudosos = []
        self.ctx_actual = None  # Último nodo en el que ha entrado el recorrido (para errores)
        self.estadio_actual = None
    def resumen_final(self, base = True):
        mensaje = f"Resumen de la partida\n"
        nombres = list(self.jugadores.keys())
        mensaje += f"J1: {nombres[0]}  J2: {nombres[1]}\n"
        mensaje += f"Dueño del log: {self.dueño_log}\n"
        mensaje += f"Ganador: {self.ganador}\n"
        mensaje += f"Turnos: {self.n_turnos}\n"
        if base:
            for nombre_jugador in nombres:
                mensaje+=self.resumen_jugador(nombre_jugador, self.n_turnos)
        if self.ko_dudosos:
            mensaje += f"\nAviso: hay KO dudosos sin resolver, por lo que los pokémon activos/en banca pueden no ser exactos (dudas marcadas con \"?\").\n"
            mensaje += f"Esto ocurre cuando un jugador tiene un Pokémon activo y otro en la banca con el mismo nombre, y uno de ellos es noqueado en la última acción (se corta información).\n"
        return mensaje
    def resumen_turno(self, turno):
        mensaje = f"Resumen del turno {turno}:\n"
        nombres = list(self.jugadores.keys())
        for nombre_jugador in nombres:
            mensaje+=self.resumen_jugador(nombre_jugador, turno)
        return mensaje
    def resumen_todos_los_turnos(self):
        mensaje = f"Resumen de todos los turnos:\n"
        for turno in range(1, self.n_turnos+1):
            mensaje += self.resumen_turno(turno)
        mensaje += self.resumen_final(base=False)
        return mensaje
    def resumen_jugador(self, nombre_jugador, turno):
        mensaje = ""
        jugador = self.jugadores[nombre_jugador]
        mensaje += f"\nJugador {nombre_jugador} (Turno {turno if turno < self.n_turnos else "final"}):\n"
        estado = jugador.historial_estados[turno] if turno < len(jugador.historial_estados) else jugador.historial_estados[-1]
        mensaje += f"Premios restantes: {estado.n_premios_restantes}\n"
        mensaje += f"Pokémons noqueados: {estado.n_pokemons_noqueados}\n"
        mensaje += f"Daño infligido: {estado.daño_infligido}\n"
        mensaje += f"Nº de cartas en mano: {estado.n_cartas_mano}"
        if nombre_jugador == self.dueño_log:
            mensaje += f", cartas en mano: {estado.cartas_mano}"
        mensaje += f"\nPokémon activo: {estado.pokemon_activo}\n"
        mensaje += f"Pokémons en banca: {estado.pokemons_banca}\n"
        return mensaje


    ###########################################################################
    ###                         MÉTODOS GENERALES                          ###
    ###########################################################################

    # Para errores
    @override
    def enterEveryRule(self, ctx):
        self.ctx_actual = ctx

    # Jugadores y texto
    def obtener_nombre_jugador_contrario(self, nombre_jugador):
        for jugador in self.jugadores.keys():
            if jugador != nombre_jugador:
                return jugador
        return None
    def custom_getText(self, nodo):
        assert nodo is not None
        return nodo.getText()

    # Para sacar los nombres de las cartas
    def extraer_cartas_de_card_block(self, ctx):
        # Subir hasta encontrar el card_block (no siempre hay)
        while ctx is not None and not hasattr(ctx, "card_block"):
            ctx = ctx.parentCtx
        if ctx is None or ctx.card_block() is None:
            return []
        return [self.custom_getText(c) for c in ctx.card_block().card_list().card_name()]

    # Mano: métodos base a llamar
    def entran_cartas(self, nombre_jugador, n, cartas=()):
        jugador = self.jugadores[nombre_jugador]
        jugador.n_cartas_mano += n
        if nombre_jugador == self.dueño_log:
            jugador.cartas_mano.extend(cartas)

    def salen_cartas(self, nombre_jugador, n, cartas=()):
        jugador = self.jugadores[nombre_jugador]
        jugador.n_cartas_mano -= n
        if nombre_jugador == self.dueño_log:
            for carta in cartas:
                if carta not in jugador.cartas_mano and CARTA_DESCONOCIDA in jugador.cartas_mano:
                    carta = CARTA_DESCONOCIDA # Tras un mulligan del dueño, la mano que se queda no sale en el log
                jugador.cartas_mano.remove(carta) # Si da error, algo hemos contado mal

    def carta_sale_de_mano(self): # Para distinguir en ciertos play/attach/evolve
        return not self.esta_efecto_en_curso or self.origen_en_curso in CARTAS_QUE_SACAN_DE_MANO_EN_EFECTO
    def contar_carta_jugada (self, ctx, carta):
        if self.carta_sale_de_mano():
            self.salen_cartas(self.custom_getText(ctx.player()), 1, [carta])
    def contar_barajeo_desde_mano (self, ctx, n, cartas):
        if self.origen_en_curso not in ORIGENES_QUE_BARAJAN_FUERA_DE_MANO:
            self.salen_cartas(self.custom_getText(ctx.player()), n, cartas)
    def es_repeticion_de_mulligan(self, ctx):
        return isinstance(ctx.parentCtx, (ptcgParser.MulliganDrawOneContext, ptcgParser.MulliganDrawManyContext))

    # Daño
    def contar_contadores_daño(self, atacante, n_contadores):  # autodaño
        if self.origen_en_curso in HABILIDADES_QUE_AUTOINFLIGEN_DAÑO:  
            return
        self.jugadores[atacante].daño_infligido += 10 * n_contadores

    # Al final de cada turno, guardar un histórico del estado de cada jugador
    def guardar_historial(self, reemplazar_ultimo = False):
        for jugador in self.jugadores.values():
            nuevo_estado = Estado(
                n_cartas_mano=jugador.n_cartas_mano,
                cartas_mano=list(jugador.cartas_mano),
                daño_infligido=jugador.daño_infligido,
                n_premios_restantes=jugador.n_premios_restantes,
                n_pokemons_noqueados=jugador.n_pokemons_noqueados,
                pokemon_activo=jugador.activo,
                pokemons_banca=list(jugador.banca)
            )
            if reemplazar_ultimo and jugador.historial_estados:
                jugador.historial_estados[-1] = nuevo_estado
            else:
                jugador.historial_estados.append(nuevo_estado)

    # Al debilitar un Pokémon, quitarlo del puesto activo / banca.
    # Es más difícil de lo que parece, porque puede haber ambigüedad
    # si hay un Pokémon activo y otro en la banca con el mismo nombre.
    def quitar_pokemon_del_tablero(self, nombre_jugador, nombre_pokemon):
        jugador = self.jugadores[nombre_jugador]
        if jugador.activo == nombre_pokemon:
            if nombre_pokemon in jugador.banca:
                # Se intentará resolver con datos de después (si justo después se saca un nuevo activo o no)
                self.ko_dudosos.append((nombre_jugador, nombre_pokemon))
            else:
                jugador.activo = None
        else:
            jugador.banca.remove(nombre_pokemon)

    def resolver_ko_dudosos(self):
        '''Método para resolver los KOs dudosos si se puede.
           Si no ha salido ningún mensaje de active_spot para cuando se llame a esta función es que el Pokémon que cayó era de la banca.
           Lo único es que no se puede resolver la duda si pasa en el último turno (se corta el log antes)
        '''
        for nombre_jugador, nombre_pokemon in self.ko_dudosos:
            jugador = self.jugadores[nombre_jugador]
            jugador.banca.remove(nombre_pokemon)
        self.ko_dudosos.clear()

    ###########################################################################
    ###                         PREPARACIÓN (setup)                         ###
    ###########################################################################

    # opening_draw: detectar jugadores y dueño del log
    @override
    def enterOpening_draw(self, ctx: ptcgParser.Opening_drawContext):
        nombre = self.custom_getText(ctx.player())
        if nombre not in self.jugadores:
            self.jugadores[nombre] = Jugador(nombre)
            if ctx.card_block() is not None:
                self.dueño_log = nombre
        self.entran_cartas(nombre, int(self.custom_getText(ctx.INT(0))), self.extraer_cartas_de_card_block(ctx))

    # mulligan
    # Las cartas reveladas son la mano que se devuelve al mazo; la nueva mano del dueño no se muestra en el log
    def mano_desconocida_tras_mulligan(self, nombre_jugador):
        if nombre_jugador == self.dueño_log:
            jugador = self.jugadores[nombre_jugador]
            jugador.cartas_mano = [CARTA_DESCONOCIDA] * jugador.n_cartas_mano
    @override
    def enterOneMulligan(self, ctx: ptcgParser.OneMulliganContext):
        self.mano_desconocida_tras_mulligan(self.custom_getText(ctx.player()))
    @override
    def enterManyMulligans(self, ctx: ptcgParser.ManyMulligansContext):
        self.mano_desconocida_tras_mulligan(self.custom_getText(ctx.player()))
    @override
    def enterMulliganDrawOne(self, ctx: ptcgParser.MulliganDrawOneContext):
        robo = ctx.draw_cards() # El dueño ve la carta robada en la sublínea ("- X drew Air Balloon."), no en un card_block
        cartas = [self.custom_getText(robo.card_name())] if isinstance(robo, ptcgParser.DrawNamedContext) else self.extraer_cartas_de_card_block(ctx)
        self.entran_cartas(self.custom_getText(ctx.player(0)), 1, cartas) # player(0): el que roba (player(1) es el que hizo mulligan)
    @override
    def enterMulliganDrawMany(self, ctx: ptcgParser.MulliganDrawManyContext):
        self.entran_cartas(self.custom_getText(ctx.player(0)), int(self.custom_getText(ctx.INT())), self.extraer_cartas_de_card_block(ctx)) # player(0): el que roba

    # setup_placement
    @override
    def enterSetupToActive(self, ctx: ptcgParser.SetupToActiveContext):
        self.salen_cartas(self.custom_getText(ctx.player()), 1, [self.custom_getText(ctx.pokemon_card())])
        self.jugadores[self.custom_getText(ctx.player())].activo = self.custom_getText(ctx.pokemon_card())
    @override
    def enterSetupToBench(self, ctx: ptcgParser.SetupToBenchContext):
        self.salen_cartas(self.custom_getText(ctx.player()), 1, [self.custom_getText(ctx.pokemon_card())])
        self.jugadores[self.custom_getText(ctx.player())].banca.append(self.custom_getText(ctx.pokemon_card()))

    @override
    def exitSetup(self, ctx: ptcgParser.SetupContext):
        self.guardar_historial()

    ###########################################################################
    ###                          TURNOS Y CHEQUEO                           ###
    ###########################################################################

    # turn
    @override
    def enterTurn(self, ctx: ptcgParser.TurnContext):
        self.resolver_ko_dudosos()
        self.n_turnos += 1
        self.jugador_turno_actual = self.custom_getText(ctx.turn_start().player()) # pyright: ignore[reportOptionalMemberAccess]
    @override
    def exitTurn(self, ctx: ptcgParser.TurnContext):
        self.guardar_historial()

    # condition_event
    @override
    def enterCondition_event(self, ctx: ptcgParser.Condition_eventContext):
        self.resolver_ko_dudosos()

    # checkup_phase
    @override
    def enterCheckup_phase(self, ctx: ptcgParser.Checkup_phaseContext):
        self.resolver_ko_dudosos()

    @override
    def exitCheckup_phase(self, ctx: ptcgParser.Checkup_phaseContext):
        self.guardar_historial(reemplazar_ultimo=True)

    # action
    @override
    def enterAction(self, ctx: ptcgParser.ActionContext):
        self.resolver_ko_dudosos()
    @override
    def exitAction(self, ctx: ptcgParser.ActionContext): # autodaño
        self.origen_en_curso = None  
        self.esta_colocacion_estadio_en_curso = False

    # effect: cambios de estado para determinar si una carta sale de la mano o no
    @override
    def enterEffect(self, ctx: ptcgParser.EffectContext):
        self.esta_efecto_en_curso = True
    @override
    def exitEffect(self, ctx: ptcgParser.EffectContext):
        self.esta_efecto_en_curso = False

    ###########################################################################
    ###                ACCIONES DEL JUGADOR (player_action)                 ###
    ###########################################################################

    # draw_cards. Las versiones sin named o con hidden son del rival (no dice el nombre de la carta)
    @override
    def enterDrawOne(self, ctx: ptcgParser.DrawOneContext):
        if not self.es_repeticion_de_mulligan(ctx):
            self.entran_cartas(self.custom_getText(ctx.player()), 1)
    @override
    def enterDrawMany(self, ctx: ptcgParser.DrawManyContext):
        if not self.es_repeticion_de_mulligan(ctx):
            self.entran_cartas(self.custom_getText(ctx.player()), int(self.custom_getText(ctx.INT())), self.extraer_cartas_de_card_block(ctx))
    @override
    def enterDrawNamed(self, ctx: ptcgParser.DrawNamedContext):
        if not self.es_repeticion_de_mulligan(ctx): # el robo extra del dueño tras un mulligan sale con nombre
            self.entran_cartas(self.custom_getText(ctx.player()), 1, [self.custom_getText(ctx.card_name())])

    # play_card
    @override
    def enterPlayToActive(self, ctx: ptcgParser.PlayToActiveContext):
        self.contar_carta_jugada(ctx, self.custom_getText(ctx.pokemon_card()))
        self.jugadores[self.custom_getText(ctx.player())].activo = self.custom_getText(ctx.pokemon_card())
    @override
    def enterPlayToBench(self, ctx: ptcgParser.PlayToBenchContext):
        self.contar_carta_jugada(ctx, self.custom_getText(ctx.pokemon_card()))
        self.jugadores[self.custom_getText(ctx.player())].banca.append(self.custom_getText(ctx.pokemon_card()))
    @override
    def enterPlayStadium(self, ctx: ptcgParser.PlayStadiumContext):
        self.contar_carta_jugada(ctx, self.custom_getText(ctx.trainer_card()))
        self.esta_colocacion_estadio_en_curso = True
        self.estadio_actual = self.custom_getText(ctx.trainer_card())
    @override
    def enterPlayTrainer(self, ctx: ptcgParser.PlayTrainerContext):
        if self.estadio_actual != self.custom_getText(ctx.trainer_card()):
            self.contar_carta_jugada(ctx, self.custom_getText(ctx.trainer_card()))
            if not self.esta_efecto_en_curso:
                self.origen_en_curso = self.custom_getText(ctx.trainer_card())

    # attach_card
    @override
    def enterAttach_card(self, ctx: ptcgParser.Attach_cardContext):
        self.contar_carta_jugada(ctx, self.custom_getText(ctx.card_name()))

    # evolve
    @override
    def enterEvolve(self, ctx: ptcgParser.EvolveContext):
        self.contar_carta_jugada(ctx, self.custom_getText(ctx.pokemon_card(1)))
        jugador = self.jugadores[self.custom_getText(ctx.player())]
        pokemon_pre, pokemon_post = self.custom_getText(ctx.pokemon_card(0)), self.custom_getText(ctx.pokemon_card(1))
        if self.custom_getText(ctx.spot_location()) == "in the Active Spot":
            jugador.activo = pokemon_post
        else:
            jugador.banca[jugador.banca.index(pokemon_pre)] = pokemon_post

    # attack
    @override
    def enterAttackTarget(self, ctx: ptcgParser.AttackTargetContext):
        atacante = self.custom_getText(ctx.player(0))
        self.jugadores[atacante].daño_infligido += int(self.custom_getText(ctx.INT()))
        self.origen_en_curso = self.custom_getText(ctx.attack_name())
    @override
    def enterAttackNoTarget(self, ctx: ptcgParser.AttackNoTargetContext):
        self.origen_en_curso = self.custom_getText(ctx.attack_name())

    # ability
    @override
    def enterAbility(self, ctx: ptcgParser.AbilityContext): 
        self.origen_en_curso = self.custom_getText(ctx.ability_name()) 


    # draw_to_bench
    @override
    def enterDrawOneToBench(self, ctx: ptcgParser.DrawOneToBenchContext):
        self.jugadores[self.custom_getText(ctx.player())].banca.append(self.custom_getText(ctx.pokemon_card()))
    @override
    def enterDrawManyToBench(self, ctx: ptcgParser.DrawManyToBenchContext):
        self.jugadores[self.custom_getText(ctx.player())].banca.extend(self.extraer_cartas_de_card_block(ctx))



    ###########################################################################
    ###                     CONSECUENCIAS (consequence)                     ###
    ###########################################################################

    # shuffle
    @override
    def enterShuffleManyIn(self, ctx: ptcgParser.ShuffleManyInContext):
        self.contar_barajeo_desde_mano(ctx, int(self.custom_getText(ctx.INT())), self.extraer_cartas_de_card_block(ctx))
    @override
    def enterShuffleHiddenIn(self, ctx: ptcgParser.ShuffleHiddenInContext):
        self.contar_barajeo_desde_mano(ctx, 1, [])
    @override
    def enterShuffleNamedIn(self, ctx: ptcgParser.ShuffleNamedInContext):
        self.contar_barajeo_desde_mano(ctx, 1, [self.custom_getText(ctx.card_name())])

    # discard
    @override
    def enterDiscardManyFromHand(self, ctx: ptcgParser.DiscardManyFromHandContext):
        self.salen_cartas(self.custom_getText(ctx.player()), int(self.custom_getText(ctx.INT())), self.extraer_cartas_de_card_block(ctx))
    @override
    def enterDiscardNamedFromHand(self, ctx: ptcgParser.DiscardNamedFromHandContext):
        if self.esta_colocacion_estadio_en_curso:
            return
        self.salen_cartas(self.custom_getText(ctx.player()), 1, [self.custom_getText(ctx.card_name())])

    # active_spot
    @override
    def enterActive_spot(self, ctx: ptcgParser.Active_spotContext):
        jugador = self.jugadores[self.custom_getText(ctx.player())]
        if (jugador.nombre, jugador.activo) in self.ko_dudosos:
            self.ko_dudosos.remove((jugador.nombre, jugador.activo))
            jugador.activo = None
        nuevo_activo = self.custom_getText(ctx.pokemon_card())
        jugador.banca.remove(nuevo_activo)
        if jugador.activo is not None:
            jugador.banca.append(jugador.activo)
        jugador.activo = nuevo_activo

    # move_cards
    @override
    def enterMoveNamedToHand(self, ctx: ptcgParser.MoveNamedToHandContext):
        self.entran_cartas(self.custom_getText(ctx.player(0)), 1, [self.custom_getText(ctx.card_name())]) # player(0): el segundo dueño puede venir mal
        if self.origen_en_curso in ATAQUES_QUE_DEVUELVEN_ACTIVO_A_MANO:
            self.jugadores[self.custom_getText(ctx.player(0))].activo = None
    @override
    def enterMoveManyToHand(self, ctx: ptcgParser.MoveManyToHandContext):
        self.entran_cartas(self.custom_getText(ctx.player(0)), int(self.custom_getText(ctx.INT())), self.extraer_cartas_de_card_block(ctx)) # player(0): el segundo dueño puede venir mal
        if self.origen_en_curso in ATAQUES_QUE_DEVUELVEN_ACTIVO_A_MANO:
            self.jugadores[self.custom_getText(ctx.player(0))].activo = None
    @override
    def enterMoveNamedToBench(self, ctx: ptcgParser.MoveNamedToBenchContext):
        self.jugadores[self.custom_getText(ctx.player(0))].banca.append(self.custom_getText(ctx.card_name()))
    @override
    def enterPutNamedOnTop(self, ctx: ptcgParser.PutNamedOnTopContext):
            self.salen_cartas(self.custom_getText(ctx.player()), 1, [self.custom_getText(ctx.card_name())])
    @override
    def enterPutOneOnTop(self, ctx: ptcgParser.PutOneOnTopContext):
        self.salen_cartas(self.custom_getText(ctx.player()), 1)

    #took_damage
    @override
    def enterTook_damage(self, ctx: ptcgParser.Took_damageContext):
        dueño = self.custom_getText(ctx.player())
        if dueño != self.jugador_turno_actual:  # autodaño
            self.jugadores[self.jugador_turno_actual].daño_infligido += int(self.custom_getText(ctx.INT()))

    # knocked_out
    @override
    def enterKnocked_out(self, ctx: ptcgParser.Knocked_outContext):
        jugador = self.custom_getText(ctx.player())
        nombre_rival = self.obtener_nombre_jugador_contrario(jugador)
        self.jugadores[nombre_rival].n_pokemons_noqueados += 1
        self.quitar_pokemon_del_tablero(jugador, self.custom_getText(ctx.pokemon_card()))

    # take_prize
    @override
    def enterTakeOnePrize(self, ctx: ptcgParser.TakeOnePrizeContext):
        jugador = self.custom_getText(ctx.player())
        self.jugadores[jugador].n_premios_restantes -= 1
    @override
    def enterTakeManyPrizes(self, ctx: ptcgParser.TakeManyPrizesContext):
        jugador = self.custom_getText(ctx.player())
        self.jugadores[jugador].n_premios_restantes -= int(self.custom_getText(ctx.INT()))

    # add_to_hand
    @override
    def enterAddHiddenToHand(self, ctx: ptcgParser.AddHiddenToHandContext):
        self.entran_cartas(self.custom_getText(ctx.player()), 1)
    @override
    def enterAddNamedToHand(self, ctx: ptcgParser.AddNamedToHandContext):
        self.entran_cartas(self.custom_getText(ctx.player()), 1, [self.custom_getText(ctx.card_name())])

    # put_counters
    @override
    def enterPutOneCounter(self, ctx: ptcgParser.PutOneCounterContext):
        self.contar_contadores_daño(self.custom_getText(ctx.player(0)), 1)
    @override
    def enterPutManyCounters(self, ctx: ptcgParser.PutManyCountersContext):
        self.contar_contadores_daño(self.custom_getText(ctx.player(0)), int(self.custom_getText(ctx.INT())))
    @override
    def enterMoveOneCounter(self, ctx: ptcgParser.MoveOneCounterContext):
        self.contar_contadores_daño(self.custom_getText(ctx.player(0)), 1)
    @override
    def enterMoveManyCounters(self, ctx: ptcgParser.MoveManyCountersContext):
        self.contar_contadores_daño(self.custom_getText(ctx.player(0)), int(self.custom_getText(ctx.INT())))

    ###########################################################################
    ###                        FIN DE PARTIDA (end)                         ###
    ###########################################################################

    @override
    def enterEnd(self, ctx: ptcgParser.EndContext):
        ganador = self.custom_getText(ctx.player())
        if ganador in self.jugadores:
            self.ganador = ganador
        for nombre_jugador, nombre_pokemon in self.ko_dudosos:
            jugador = self.jugadores[nombre_jugador]
            indice_banca = jugador.banca.index(nombre_pokemon)
            jugador.banca[indice_banca] = nombre_pokemon + "?"
            jugador.activo = jugador.activo + "?" if jugador.activo == nombre_pokemon else jugador.activo
        self.guardar_historial(reemplazar_ultimo=True)
