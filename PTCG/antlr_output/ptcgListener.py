# Generated from ptcg.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .ptcgParser import ptcgParser
else:
    from ptcgParser import ptcgParser

# This class defines a complete listener for a parse tree produced by ptcgParser.
class ptcgListener(ParseTreeListener):

    # Enter a parse tree produced by ptcgParser#game.
    def enterGame(self, ctx:ptcgParser.GameContext):
        pass

    # Exit a parse tree produced by ptcgParser#game.
    def exitGame(self, ctx:ptcgParser.GameContext):
        pass


    # Enter a parse tree produced by ptcgParser#setup.
    def enterSetup(self, ctx:ptcgParser.SetupContext):
        pass

    # Exit a parse tree produced by ptcgParser#setup.
    def exitSetup(self, ctx:ptcgParser.SetupContext):
        pass


    # Enter a parse tree produced by ptcgParser#coin_choose.
    def enterCoin_choose(self, ctx:ptcgParser.Coin_chooseContext):
        pass

    # Exit a parse tree produced by ptcgParser#coin_choose.
    def exitCoin_choose(self, ctx:ptcgParser.Coin_chooseContext):
        pass


    # Enter a parse tree produced by ptcgParser#coin_win.
    def enterCoin_win(self, ctx:ptcgParser.Coin_winContext):
        pass

    # Exit a parse tree produced by ptcgParser#coin_win.
    def exitCoin_win(self, ctx:ptcgParser.Coin_winContext):
        pass


    # Enter a parse tree produced by ptcgParser#order_decision.
    def enterOrder_decision(self, ctx:ptcgParser.Order_decisionContext):
        pass

    # Exit a parse tree produced by ptcgParser#order_decision.
    def exitOrder_decision(self, ctx:ptcgParser.Order_decisionContext):
        pass


    # Enter a parse tree produced by ptcgParser#opening_draw.
    def enterOpening_draw(self, ctx:ptcgParser.Opening_drawContext):
        pass

    # Exit a parse tree produced by ptcgParser#opening_draw.
    def exitOpening_draw(self, ctx:ptcgParser.Opening_drawContext):
        pass


    # Enter a parse tree produced by ptcgParser#oneMulligan.
    def enterOneMulligan(self, ctx:ptcgParser.OneMulliganContext):
        pass

    # Exit a parse tree produced by ptcgParser#oneMulligan.
    def exitOneMulligan(self, ctx:ptcgParser.OneMulliganContext):
        pass


    # Enter a parse tree produced by ptcgParser#manyMulligans.
    def enterManyMulligans(self, ctx:ptcgParser.ManyMulligansContext):
        pass

    # Exit a parse tree produced by ptcgParser#manyMulligans.
    def exitManyMulligans(self, ctx:ptcgParser.ManyMulligansContext):
        pass


    # Enter a parse tree produced by ptcgParser#mulliganDrawOne.
    def enterMulliganDrawOne(self, ctx:ptcgParser.MulliganDrawOneContext):
        pass

    # Exit a parse tree produced by ptcgParser#mulliganDrawOne.
    def exitMulliganDrawOne(self, ctx:ptcgParser.MulliganDrawOneContext):
        pass


    # Enter a parse tree produced by ptcgParser#mulliganDrawMany.
    def enterMulliganDrawMany(self, ctx:ptcgParser.MulliganDrawManyContext):
        pass

    # Exit a parse tree produced by ptcgParser#mulliganDrawMany.
    def exitMulliganDrawMany(self, ctx:ptcgParser.MulliganDrawManyContext):
        pass


    # Enter a parse tree produced by ptcgParser#setupToActive.
    def enterSetupToActive(self, ctx:ptcgParser.SetupToActiveContext):
        pass

    # Exit a parse tree produced by ptcgParser#setupToActive.
    def exitSetupToActive(self, ctx:ptcgParser.SetupToActiveContext):
        pass


    # Enter a parse tree produced by ptcgParser#setupToBench.
    def enterSetupToBench(self, ctx:ptcgParser.SetupToBenchContext):
        pass

    # Exit a parse tree produced by ptcgParser#setupToBench.
    def exitSetupToBench(self, ctx:ptcgParser.SetupToBenchContext):
        pass


    # Enter a parse tree produced by ptcgParser#turn_list.
    def enterTurn_list(self, ctx:ptcgParser.Turn_listContext):
        pass

    # Exit a parse tree produced by ptcgParser#turn_list.
    def exitTurn_list(self, ctx:ptcgParser.Turn_listContext):
        pass


    # Enter a parse tree produced by ptcgParser#turn.
    def enterTurn(self, ctx:ptcgParser.TurnContext):
        pass

    # Exit a parse tree produced by ptcgParser#turn.
    def exitTurn(self, ctx:ptcgParser.TurnContext):
        pass


    # Enter a parse tree produced by ptcgParser#checkup_phase.
    def enterCheckup_phase(self, ctx:ptcgParser.Checkup_phaseContext):
        pass

    # Exit a parse tree produced by ptcgParser#checkup_phase.
    def exitCheckup_phase(self, ctx:ptcgParser.Checkup_phaseContext):
        pass


    # Enter a parse tree produced by ptcgParser#condition_event.
    def enterCondition_event(self, ctx:ptcgParser.Condition_eventContext):
        pass

    # Exit a parse tree produced by ptcgParser#condition_event.
    def exitCondition_event(self, ctx:ptcgParser.Condition_eventContext):
        pass


    # Enter a parse tree produced by ptcgParser#checkup_knockout_event.
    def enterCheckup_knockout_event(self, ctx:ptcgParser.Checkup_knockout_eventContext):
        pass

    # Exit a parse tree produced by ptcgParser#checkup_knockout_event.
    def exitCheckup_knockout_event(self, ctx:ptcgParser.Checkup_knockout_eventContext):
        pass


    # Enter a parse tree produced by ptcgParser#turn_start.
    def enterTurn_start(self, ctx:ptcgParser.Turn_startContext):
        pass

    # Exit a parse tree produced by ptcgParser#turn_start.
    def exitTurn_start(self, ctx:ptcgParser.Turn_startContext):
        pass


    # Enter a parse tree produced by ptcgParser#action.
    def enterAction(self, ctx:ptcgParser.ActionContext):
        pass

    # Exit a parse tree produced by ptcgParser#action.
    def exitAction(self, ctx:ptcgParser.ActionContext):
        pass


    # Enter a parse tree produced by ptcgParser#effect.
    def enterEffect(self, ctx:ptcgParser.EffectContext):
        pass

    # Exit a parse tree produced by ptcgParser#effect.
    def exitEffect(self, ctx:ptcgParser.EffectContext):
        pass


    # Enter a parse tree produced by ptcgParser#card_block.
    def enterCard_block(self, ctx:ptcgParser.Card_blockContext):
        pass

    # Exit a parse tree produced by ptcgParser#card_block.
    def exitCard_block(self, ctx:ptcgParser.Card_blockContext):
        pass


    # Enter a parse tree produced by ptcgParser#player_action.
    def enterPlayer_action(self, ctx:ptcgParser.Player_actionContext):
        pass

    # Exit a parse tree produced by ptcgParser#player_action.
    def exitPlayer_action(self, ctx:ptcgParser.Player_actionContext):
        pass


    # Enter a parse tree produced by ptcgParser#conditionOneCounter.
    def enterConditionOneCounter(self, ctx:ptcgParser.ConditionOneCounterContext):
        pass

    # Exit a parse tree produced by ptcgParser#conditionOneCounter.
    def exitConditionOneCounter(self, ctx:ptcgParser.ConditionOneCounterContext):
        pass


    # Enter a parse tree produced by ptcgParser#conditionManyCounters.
    def enterConditionManyCounters(self, ctx:ptcgParser.ConditionManyCountersContext):
        pass

    # Exit a parse tree produced by ptcgParser#conditionManyCounters.
    def exitConditionManyCounters(self, ctx:ptcgParser.ConditionManyCountersContext):
        pass


    # Enter a parse tree produced by ptcgParser#drawOne.
    def enterDrawOne(self, ctx:ptcgParser.DrawOneContext):
        pass

    # Exit a parse tree produced by ptcgParser#drawOne.
    def exitDrawOne(self, ctx:ptcgParser.DrawOneContext):
        pass


    # Enter a parse tree produced by ptcgParser#drawMany.
    def enterDrawMany(self, ctx:ptcgParser.DrawManyContext):
        pass

    # Exit a parse tree produced by ptcgParser#drawMany.
    def exitDrawMany(self, ctx:ptcgParser.DrawManyContext):
        pass


    # Enter a parse tree produced by ptcgParser#drawNamed.
    def enterDrawNamed(self, ctx:ptcgParser.DrawNamedContext):
        pass

    # Exit a parse tree produced by ptcgParser#drawNamed.
    def exitDrawNamed(self, ctx:ptcgParser.DrawNamedContext):
        pass


    # Enter a parse tree produced by ptcgParser#drawManyToBench.
    def enterDrawManyToBench(self, ctx:ptcgParser.DrawManyToBenchContext):
        pass

    # Exit a parse tree produced by ptcgParser#drawManyToBench.
    def exitDrawManyToBench(self, ctx:ptcgParser.DrawManyToBenchContext):
        pass


    # Enter a parse tree produced by ptcgParser#drawOneToBench.
    def enterDrawOneToBench(self, ctx:ptcgParser.DrawOneToBenchContext):
        pass

    # Exit a parse tree produced by ptcgParser#drawOneToBench.
    def exitDrawOneToBench(self, ctx:ptcgParser.DrawOneToBenchContext):
        pass


    # Enter a parse tree produced by ptcgParser#playToActive.
    def enterPlayToActive(self, ctx:ptcgParser.PlayToActiveContext):
        pass

    # Exit a parse tree produced by ptcgParser#playToActive.
    def exitPlayToActive(self, ctx:ptcgParser.PlayToActiveContext):
        pass


    # Enter a parse tree produced by ptcgParser#playToBench.
    def enterPlayToBench(self, ctx:ptcgParser.PlayToBenchContext):
        pass

    # Exit a parse tree produced by ptcgParser#playToBench.
    def exitPlayToBench(self, ctx:ptcgParser.PlayToBenchContext):
        pass


    # Enter a parse tree produced by ptcgParser#playStadium.
    def enterPlayStadium(self, ctx:ptcgParser.PlayStadiumContext):
        pass

    # Exit a parse tree produced by ptcgParser#playStadium.
    def exitPlayStadium(self, ctx:ptcgParser.PlayStadiumContext):
        pass


    # Enter a parse tree produced by ptcgParser#playTrainer.
    def enterPlayTrainer(self, ctx:ptcgParser.PlayTrainerContext):
        pass

    # Exit a parse tree produced by ptcgParser#playTrainer.
    def exitPlayTrainer(self, ctx:ptcgParser.PlayTrainerContext):
        pass


    # Enter a parse tree produced by ptcgParser#attach_card.
    def enterAttach_card(self, ctx:ptcgParser.Attach_cardContext):
        pass

    # Exit a parse tree produced by ptcgParser#attach_card.
    def exitAttach_card(self, ctx:ptcgParser.Attach_cardContext):
        pass


    # Enter a parse tree produced by ptcgParser#spot_location.
    def enterSpot_location(self, ctx:ptcgParser.Spot_locationContext):
        pass

    # Exit a parse tree produced by ptcgParser#spot_location.
    def exitSpot_location(self, ctx:ptcgParser.Spot_locationContext):
        pass


    # Enter a parse tree produced by ptcgParser#evolve.
    def enterEvolve(self, ctx:ptcgParser.EvolveContext):
        pass

    # Exit a parse tree produced by ptcgParser#evolve.
    def exitEvolve(self, ctx:ptcgParser.EvolveContext):
        pass


    # Enter a parse tree produced by ptcgParser#attackTarget.
    def enterAttackTarget(self, ctx:ptcgParser.AttackTargetContext):
        pass

    # Exit a parse tree produced by ptcgParser#attackTarget.
    def exitAttackTarget(self, ctx:ptcgParser.AttackTargetContext):
        pass


    # Enter a parse tree produced by ptcgParser#attackNoTarget.
    def enterAttackNoTarget(self, ctx:ptcgParser.AttackNoTargetContext):
        pass

    # Exit a parse tree produced by ptcgParser#attackNoTarget.
    def exitAttackNoTarget(self, ctx:ptcgParser.AttackNoTargetContext):
        pass


    # Enter a parse tree produced by ptcgParser#weaknessNote.
    def enterWeaknessNote(self, ctx:ptcgParser.WeaknessNoteContext):
        pass

    # Exit a parse tree produced by ptcgParser#weaknessNote.
    def exitWeaknessNote(self, ctx:ptcgParser.WeaknessNoteContext):
        pass


    # Enter a parse tree produced by ptcgParser#resistanceNote.
    def enterResistanceNote(self, ctx:ptcgParser.ResistanceNoteContext):
        pass

    # Exit a parse tree produced by ptcgParser#resistanceNote.
    def exitResistanceNote(self, ctx:ptcgParser.ResistanceNoteContext):
        pass


    # Enter a parse tree produced by ptcgParser#ability.
    def enterAbility(self, ctx:ptcgParser.AbilityContext):
        pass

    # Exit a parse tree produced by ptcgParser#ability.
    def exitAbility(self, ctx:ptcgParser.AbilityContext):
        pass


    # Enter a parse tree produced by ptcgParser#retreat.
    def enterRetreat(self, ctx:ptcgParser.RetreatContext):
        pass

    # Exit a parse tree produced by ptcgParser#retreat.
    def exitRetreat(self, ctx:ptcgParser.RetreatContext):
        pass


    # Enter a parse tree produced by ptcgParser#end_turn.
    def enterEnd_turn(self, ctx:ptcgParser.End_turnContext):
        pass

    # Exit a parse tree produced by ptcgParser#end_turn.
    def exitEnd_turn(self, ctx:ptcgParser.End_turnContext):
        pass


    # Enter a parse tree produced by ptcgParser#consequence.
    def enterConsequence(self, ctx:ptcgParser.ConsequenceContext):
        pass

    # Exit a parse tree produced by ptcgParser#consequence.
    def exitConsequence(self, ctx:ptcgParser.ConsequenceContext):
        pass


    # Enter a parse tree produced by ptcgParser#shuffleDeck.
    def enterShuffleDeck(self, ctx:ptcgParser.ShuffleDeckContext):
        pass

    # Exit a parse tree produced by ptcgParser#shuffleDeck.
    def exitShuffleDeck(self, ctx:ptcgParser.ShuffleDeckContext):
        pass


    # Enter a parse tree produced by ptcgParser#shuffleManyIn.
    def enterShuffleManyIn(self, ctx:ptcgParser.ShuffleManyInContext):
        pass

    # Exit a parse tree produced by ptcgParser#shuffleManyIn.
    def exitShuffleManyIn(self, ctx:ptcgParser.ShuffleManyInContext):
        pass


    # Enter a parse tree produced by ptcgParser#shuffleHiddenIn.
    def enterShuffleHiddenIn(self, ctx:ptcgParser.ShuffleHiddenInContext):
        pass

    # Exit a parse tree produced by ptcgParser#shuffleHiddenIn.
    def exitShuffleHiddenIn(self, ctx:ptcgParser.ShuffleHiddenInContext):
        pass


    # Enter a parse tree produced by ptcgParser#shuffleNamedIn.
    def enterShuffleNamedIn(self, ctx:ptcgParser.ShuffleNamedInContext):
        pass

    # Exit a parse tree produced by ptcgParser#shuffleNamedIn.
    def exitShuffleNamedIn(self, ctx:ptcgParser.ShuffleNamedInContext):
        pass


    # Enter a parse tree produced by ptcgParser#shufflePrizes.
    def enterShufflePrizes(self, ctx:ptcgParser.ShufflePrizesContext):
        pass

    # Exit a parse tree produced by ptcgParser#shufflePrizes.
    def exitShufflePrizes(self, ctx:ptcgParser.ShufflePrizesContext):
        pass


    # Enter a parse tree produced by ptcgParser#shuffleCards.
    def enterShuffleCards(self, ctx:ptcgParser.ShuffleCardsContext):
        pass

    # Exit a parse tree produced by ptcgParser#shuffleCards.
    def exitShuffleCards(self, ctx:ptcgParser.ShuffleCardsContext):
        pass


    # Enter a parse tree produced by ptcgParser#discardManyFromHand.
    def enterDiscardManyFromHand(self, ctx:ptcgParser.DiscardManyFromHandContext):
        pass

    # Exit a parse tree produced by ptcgParser#discardManyFromHand.
    def exitDiscardManyFromHand(self, ctx:ptcgParser.DiscardManyFromHandContext):
        pass


    # Enter a parse tree produced by ptcgParser#discardNamedFromHand.
    def enterDiscardNamedFromHand(self, ctx:ptcgParser.DiscardNamedFromHandContext):
        pass

    # Exit a parse tree produced by ptcgParser#discardNamedFromHand.
    def exitDiscardNamedFromHand(self, ctx:ptcgParser.DiscardNamedFromHandContext):
        pass


    # Enter a parse tree produced by ptcgParser#discardManyFromPokemon.
    def enterDiscardManyFromPokemon(self, ctx:ptcgParser.DiscardManyFromPokemonContext):
        pass

    # Exit a parse tree produced by ptcgParser#discardManyFromPokemon.
    def exitDiscardManyFromPokemon(self, ctx:ptcgParser.DiscardManyFromPokemonContext):
        pass


    # Enter a parse tree produced by ptcgParser#discardNamedFromPokemon.
    def enterDiscardNamedFromPokemon(self, ctx:ptcgParser.DiscardNamedFromPokemonContext):
        pass

    # Exit a parse tree produced by ptcgParser#discardNamedFromPokemon.
    def exitDiscardNamedFromPokemon(self, ctx:ptcgParser.DiscardNamedFromPokemonContext):
        pass


    # Enter a parse tree produced by ptcgParser#switch.
    def enterSwitch(self, ctx:ptcgParser.SwitchContext):
        pass

    # Exit a parse tree produced by ptcgParser#switch.
    def exitSwitch(self, ctx:ptcgParser.SwitchContext):
        pass


    # Enter a parse tree produced by ptcgParser#active_spot.
    def enterActive_spot(self, ctx:ptcgParser.Active_spotContext):
        pass

    # Exit a parse tree produced by ptcgParser#active_spot.
    def exitActive_spot(self, ctx:ptcgParser.Active_spotContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveNamedToHand.
    def enterMoveNamedToHand(self, ctx:ptcgParser.MoveNamedToHandContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveNamedToHand.
    def exitMoveNamedToHand(self, ctx:ptcgParser.MoveNamedToHandContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveManyToHand.
    def enterMoveManyToHand(self, ctx:ptcgParser.MoveManyToHandContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveManyToHand.
    def exitMoveManyToHand(self, ctx:ptcgParser.MoveManyToHandContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveOneToPrizes.
    def enterMoveOneToPrizes(self, ctx:ptcgParser.MoveOneToPrizesContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveOneToPrizes.
    def exitMoveOneToPrizes(self, ctx:ptcgParser.MoveOneToPrizesContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveManyToPrizes.
    def enterMoveManyToPrizes(self, ctx:ptcgParser.MoveManyToPrizesContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveManyToPrizes.
    def exitMoveManyToPrizes(self, ctx:ptcgParser.MoveManyToPrizesContext):
        pass


    # Enter a parse tree produced by ptcgParser#putOneOnBottom.
    def enterPutOneOnBottom(self, ctx:ptcgParser.PutOneOnBottomContext):
        pass

    # Exit a parse tree produced by ptcgParser#putOneOnBottom.
    def exitPutOneOnBottom(self, ctx:ptcgParser.PutOneOnBottomContext):
        pass


    # Enter a parse tree produced by ptcgParser#putManyOnBottom.
    def enterPutManyOnBottom(self, ctx:ptcgParser.PutManyOnBottomContext):
        pass

    # Exit a parse tree produced by ptcgParser#putManyOnBottom.
    def exitPutManyOnBottom(self, ctx:ptcgParser.PutManyOnBottomContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveNamedToDiscard.
    def enterMoveNamedToDiscard(self, ctx:ptcgParser.MoveNamedToDiscardContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveNamedToDiscard.
    def exitMoveNamedToDiscard(self, ctx:ptcgParser.MoveNamedToDiscardContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveManyToDiscard.
    def enterMoveManyToDiscard(self, ctx:ptcgParser.MoveManyToDiscardContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveManyToDiscard.
    def exitMoveManyToDiscard(self, ctx:ptcgParser.MoveManyToDiscardContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveNamedToBench.
    def enterMoveNamedToBench(self, ctx:ptcgParser.MoveNamedToBenchContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveNamedToBench.
    def exitMoveNamedToBench(self, ctx:ptcgParser.MoveNamedToBenchContext):
        pass


    # Enter a parse tree produced by ptcgParser#putOneOnTop.
    def enterPutOneOnTop(self, ctx:ptcgParser.PutOneOnTopContext):
        pass

    # Exit a parse tree produced by ptcgParser#putOneOnTop.
    def exitPutOneOnTop(self, ctx:ptcgParser.PutOneOnTopContext):
        pass


    # Enter a parse tree produced by ptcgParser#putNamedOnTop.
    def enterPutNamedOnTop(self, ctx:ptcgParser.PutNamedOnTopContext):
        pass

    # Exit a parse tree produced by ptcgParser#putNamedOnTop.
    def exitPutNamedOnTop(self, ctx:ptcgParser.PutNamedOnTopContext):
        pass


    # Enter a parse tree produced by ptcgParser#took_damage.
    def enterTook_damage(self, ctx:ptcgParser.Took_damageContext):
        pass

    # Exit a parse tree produced by ptcgParser#took_damage.
    def exitTook_damage(self, ctx:ptcgParser.Took_damageContext):
        pass


    # Enter a parse tree produced by ptcgParser#knocked_out.
    def enterKnocked_out(self, ctx:ptcgParser.Knocked_outContext):
        pass

    # Exit a parse tree produced by ptcgParser#knocked_out.
    def exitKnocked_out(self, ctx:ptcgParser.Knocked_outContext):
        pass


    # Enter a parse tree produced by ptcgParser#takeOnePrize.
    def enterTakeOnePrize(self, ctx:ptcgParser.TakeOnePrizeContext):
        pass

    # Exit a parse tree produced by ptcgParser#takeOnePrize.
    def exitTakeOnePrize(self, ctx:ptcgParser.TakeOnePrizeContext):
        pass


    # Enter a parse tree produced by ptcgParser#takeManyPrizes.
    def enterTakeManyPrizes(self, ctx:ptcgParser.TakeManyPrizesContext):
        pass

    # Exit a parse tree produced by ptcgParser#takeManyPrizes.
    def exitTakeManyPrizes(self, ctx:ptcgParser.TakeManyPrizesContext):
        pass


    # Enter a parse tree produced by ptcgParser#addHiddenToHand.
    def enterAddHiddenToHand(self, ctx:ptcgParser.AddHiddenToHandContext):
        pass

    # Exit a parse tree produced by ptcgParser#addHiddenToHand.
    def exitAddHiddenToHand(self, ctx:ptcgParser.AddHiddenToHandContext):
        pass


    # Enter a parse tree produced by ptcgParser#addNamedToHand.
    def enterAddNamedToHand(self, ctx:ptcgParser.AddNamedToHandContext):
        pass

    # Exit a parse tree produced by ptcgParser#addNamedToHand.
    def exitAddNamedToHand(self, ctx:ptcgParser.AddNamedToHandContext):
        pass


    # Enter a parse tree produced by ptcgParser#putOneCounter.
    def enterPutOneCounter(self, ctx:ptcgParser.PutOneCounterContext):
        pass

    # Exit a parse tree produced by ptcgParser#putOneCounter.
    def exitPutOneCounter(self, ctx:ptcgParser.PutOneCounterContext):
        pass


    # Enter a parse tree produced by ptcgParser#putManyCounters.
    def enterPutManyCounters(self, ctx:ptcgParser.PutManyCountersContext):
        pass

    # Exit a parse tree produced by ptcgParser#putManyCounters.
    def exitPutManyCounters(self, ctx:ptcgParser.PutManyCountersContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveOneCounter.
    def enterMoveOneCounter(self, ctx:ptcgParser.MoveOneCounterContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveOneCounter.
    def exitMoveOneCounter(self, ctx:ptcgParser.MoveOneCounterContext):
        pass


    # Enter a parse tree produced by ptcgParser#moveManyCounters.
    def enterMoveManyCounters(self, ctx:ptcgParser.MoveManyCountersContext):
        pass

    # Exit a parse tree produced by ptcgParser#moveManyCounters.
    def exitMoveManyCounters(self, ctx:ptcgParser.MoveManyCountersContext):
        pass


    # Enter a parse tree produced by ptcgParser#conditionOn.
    def enterConditionOn(self, ctx:ptcgParser.ConditionOnContext):
        pass

    # Exit a parse tree produced by ptcgParser#conditionOn.
    def exitConditionOn(self, ctx:ptcgParser.ConditionOnContext):
        pass


    # Enter a parse tree produced by ptcgParser#conditionOff.
    def enterConditionOff(self, ctx:ptcgParser.ConditionOffContext):
        pass

    # Exit a parse tree produced by ptcgParser#conditionOff.
    def exitConditionOff(self, ctx:ptcgParser.ConditionOffContext):
        pass


    # Enter a parse tree produced by ptcgParser#conditionAllOff.
    def enterConditionAllOff(self, ctx:ptcgParser.ConditionAllOffContext):
        pass

    # Exit a parse tree produced by ptcgParser#conditionAllOff.
    def exitConditionAllOff(self, ctx:ptcgParser.ConditionAllOffContext):
        pass


    # Enter a parse tree produced by ptcgParser#tera_effect.
    def enterTera_effect(self, ctx:ptcgParser.Tera_effectContext):
        pass

    # Exit a parse tree produced by ptcgParser#tera_effect.
    def exitTera_effect(self, ctx:ptcgParser.Tera_effectContext):
        pass


    # Enter a parse tree produced by ptcgParser#damage_prevented.
    def enterDamage_prevented(self, ctx:ptcgParser.Damage_preventedContext):
        pass

    # Exit a parse tree produced by ptcgParser#damage_prevented.
    def exitDamage_prevented(self, ctx:ptcgParser.Damage_preventedContext):
        pass


    # Enter a parse tree produced by ptcgParser#choice.
    def enterChoice(self, ctx:ptcgParser.ChoiceContext):
        pass

    # Exit a parse tree produced by ptcgParser#choice.
    def exitChoice(self, ctx:ptcgParser.ChoiceContext):
        pass


    # Enter a parse tree produced by ptcgParser#healDamage.
    def enterHealDamage(self, ctx:ptcgParser.HealDamageContext):
        pass

    # Exit a parse tree produced by ptcgParser#healDamage.
    def exitHealDamage(self, ctx:ptcgParser.HealDamageContext):
        pass


    # Enter a parse tree produced by ptcgParser#healCounters.
    def enterHealCounters(self, ctx:ptcgParser.HealCountersContext):
        pass

    # Exit a parse tree produced by ptcgParser#healCounters.
    def exitHealCounters(self, ctx:ptcgParser.HealCountersContext):
        pass


    # Enter a parse tree produced by ptcgParser#card_activated.
    def enterCard_activated(self, ctx:ptcgParser.Card_activatedContext):
        pass

    # Exit a parse tree produced by ptcgParser#card_activated.
    def exitCard_activated(self, ctx:ptcgParser.Card_activatedContext):
        pass


    # Enter a parse tree produced by ptcgParser#flipOne.
    def enterFlipOne(self, ctx:ptcgParser.FlipOneContext):
        pass

    # Exit a parse tree produced by ptcgParser#flipOne.
    def exitFlipOne(self, ctx:ptcgParser.FlipOneContext):
        pass


    # Enter a parse tree produced by ptcgParser#flipMany.
    def enterFlipMany(self, ctx:ptcgParser.FlipManyContext):
        pass

    # Exit a parse tree produced by ptcgParser#flipMany.
    def exitFlipMany(self, ctx:ptcgParser.FlipManyContext):
        pass


    # Enter a parse tree produced by ptcgParser#coin_face.
    def enterCoin_face(self, ctx:ptcgParser.Coin_faceContext):
        pass

    # Exit a parse tree produced by ptcgParser#coin_face.
    def exitCoin_face(self, ctx:ptcgParser.Coin_faceContext):
        pass


    # Enter a parse tree produced by ptcgParser#damage_breakdown.
    def enterDamage_breakdown(self, ctx:ptcgParser.Damage_breakdownContext):
        pass

    # Exit a parse tree produced by ptcgParser#damage_breakdown.
    def exitDamage_breakdown(self, ctx:ptcgParser.Damage_breakdownContext):
        pass


    # Enter a parse tree produced by ptcgParser#baseDamage.
    def enterBaseDamage(self, ctx:ptcgParser.BaseDamageContext):
        pass

    # Exit a parse tree produced by ptcgParser#baseDamage.
    def exitBaseDamage(self, ctx:ptcgParser.BaseDamageContext):
        pass


    # Enter a parse tree produced by ptcgParser#trainerModifier.
    def enterTrainerModifier(self, ctx:ptcgParser.TrainerModifierContext):
        pass

    # Exit a parse tree produced by ptcgParser#trainerModifier.
    def exitTrainerModifier(self, ctx:ptcgParser.TrainerModifierContext):
        pass


    # Enter a parse tree produced by ptcgParser#weaknessModifier.
    def enterWeaknessModifier(self, ctx:ptcgParser.WeaknessModifierContext):
        pass

    # Exit a parse tree produced by ptcgParser#weaknessModifier.
    def exitWeaknessModifier(self, ctx:ptcgParser.WeaknessModifierContext):
        pass


    # Enter a parse tree produced by ptcgParser#resistanceModifier.
    def enterResistanceModifier(self, ctx:ptcgParser.ResistanceModifierContext):
        pass

    # Exit a parse tree produced by ptcgParser#resistanceModifier.
    def exitResistanceModifier(self, ctx:ptcgParser.ResistanceModifierContext):
        pass


    # Enter a parse tree produced by ptcgParser#flatDamage.
    def enterFlatDamage(self, ctx:ptcgParser.FlatDamageContext):
        pass

    # Exit a parse tree produced by ptcgParser#flatDamage.
    def exitFlatDamage(self, ctx:ptcgParser.FlatDamageContext):
        pass


    # Enter a parse tree produced by ptcgParser#perBenched.
    def enterPerBenched(self, ctx:ptcgParser.PerBenchedContext):
        pass

    # Exit a parse tree produced by ptcgParser#perBenched.
    def exitPerBenched(self, ctx:ptcgParser.PerBenchedContext):
        pass


    # Enter a parse tree produced by ptcgParser#perEnergy.
    def enterPerEnergy(self, ctx:ptcgParser.PerEnergyContext):
        pass

    # Exit a parse tree produced by ptcgParser#perEnergy.
    def exitPerEnergy(self, ctx:ptcgParser.PerEnergyContext):
        pass


    # Enter a parse tree produced by ptcgParser#perCounter.
    def enterPerCounter(self, ctx:ptcgParser.PerCounterContext):
        pass

    # Exit a parse tree produced by ptcgParser#perCounter.
    def exitPerCounter(self, ctx:ptcgParser.PerCounterContext):
        pass


    # Enter a parse tree produced by ptcgParser#perPrize.
    def enterPerPrize(self, ctx:ptcgParser.PerPrizeContext):
        pass

    # Exit a parse tree produced by ptcgParser#perPrize.
    def exitPerPrize(self, ctx:ptcgParser.PerPrizeContext):
        pass


    # Enter a parse tree produced by ptcgParser#totalDamage.
    def enterTotalDamage(self, ctx:ptcgParser.TotalDamageContext):
        pass

    # Exit a parse tree produced by ptcgParser#totalDamage.
    def exitTotalDamage(self, ctx:ptcgParser.TotalDamageContext):
        pass


    # Enter a parse tree produced by ptcgParser#abilityModifier.
    def enterAbilityModifier(self, ctx:ptcgParser.AbilityModifierContext):
        pass

    # Exit a parse tree produced by ptcgParser#abilityModifier.
    def exitAbilityModifier(self, ctx:ptcgParser.AbilityModifierContext):
        pass


    # Enter a parse tree produced by ptcgParser#attackEffectModifier.
    def enterAttackEffectModifier(self, ctx:ptcgParser.AttackEffectModifierContext):
        pass

    # Exit a parse tree produced by ptcgParser#attackEffectModifier.
    def exitAttackEffectModifier(self, ctx:ptcgParser.AttackEffectModifierContext):
        pass


    # Enter a parse tree produced by ptcgParser#perOneCounter.
    def enterPerOneCounter(self, ctx:ptcgParser.PerOneCounterContext):
        pass

    # Exit a parse tree produced by ptcgParser#perOneCounter.
    def exitPerOneCounter(self, ctx:ptcgParser.PerOneCounterContext):
        pass


    # Enter a parse tree produced by ptcgParser#perOnePrize.
    def enterPerOnePrize(self, ctx:ptcgParser.PerOnePrizeContext):
        pass

    # Exit a parse tree produced by ptcgParser#perOnePrize.
    def exitPerOnePrize(self, ctx:ptcgParser.PerOnePrizeContext):
        pass


    # Enter a parse tree produced by ptcgParser#perSelectedEnergy.
    def enterPerSelectedEnergy(self, ctx:ptcgParser.PerSelectedEnergyContext):
        pass

    # Exit a parse tree produced by ptcgParser#perSelectedEnergy.
    def exitPerSelectedEnergy(self, ctx:ptcgParser.PerSelectedEnergyContext):
        pass


    # Enter a parse tree produced by ptcgParser#card_label.
    def enterCard_label(self, ctx:ptcgParser.Card_labelContext):
        pass

    # Exit a parse tree produced by ptcgParser#card_label.
    def exitCard_label(self, ctx:ptcgParser.Card_labelContext):
        pass


    # Enter a parse tree produced by ptcgParser#number.
    def enterNumber(self, ctx:ptcgParser.NumberContext):
        pass

    # Exit a parse tree produced by ptcgParser#number.
    def exitNumber(self, ctx:ptcgParser.NumberContext):
        pass


    # Enter a parse tree produced by ptcgParser#poss.
    def enterPoss(self, ctx:ptcgParser.PossContext):
        pass

    # Exit a parse tree produced by ptcgParser#poss.
    def exitPoss(self, ctx:ptcgParser.PossContext):
        pass


    # Enter a parse tree produced by ptcgParser#player.
    def enterPlayer(self, ctx:ptcgParser.PlayerContext):
        pass

    # Exit a parse tree produced by ptcgParser#player.
    def exitPlayer(self, ctx:ptcgParser.PlayerContext):
        pass


    # Enter a parse tree produced by ptcgParser#card_list.
    def enterCard_list(self, ctx:ptcgParser.Card_listContext):
        pass

    # Exit a parse tree produced by ptcgParser#card_list.
    def exitCard_list(self, ctx:ptcgParser.Card_listContext):
        pass


    # Enter a parse tree produced by ptcgParser#card_name.
    def enterCard_name(self, ctx:ptcgParser.Card_nameContext):
        pass

    # Exit a parse tree produced by ptcgParser#card_name.
    def exitCard_name(self, ctx:ptcgParser.Card_nameContext):
        pass


    # Enter a parse tree produced by ptcgParser#pokemon_card.
    def enterPokemon_card(self, ctx:ptcgParser.Pokemon_cardContext):
        pass

    # Exit a parse tree produced by ptcgParser#pokemon_card.
    def exitPokemon_card(self, ctx:ptcgParser.Pokemon_cardContext):
        pass


    # Enter a parse tree produced by ptcgParser#trainer_card.
    def enterTrainer_card(self, ctx:ptcgParser.Trainer_cardContext):
        pass

    # Exit a parse tree produced by ptcgParser#trainer_card.
    def exitTrainer_card(self, ctx:ptcgParser.Trainer_cardContext):
        pass


    # Enter a parse tree produced by ptcgParser#energy_card.
    def enterEnergy_card(self, ctx:ptcgParser.Energy_cardContext):
        pass

    # Exit a parse tree produced by ptcgParser#energy_card.
    def exitEnergy_card(self, ctx:ptcgParser.Energy_cardContext):
        pass


    # Enter a parse tree produced by ptcgParser#attack_name.
    def enterAttack_name(self, ctx:ptcgParser.Attack_nameContext):
        pass

    # Exit a parse tree produced by ptcgParser#attack_name.
    def exitAttack_name(self, ctx:ptcgParser.Attack_nameContext):
        pass


    # Enter a parse tree produced by ptcgParser#ability_name.
    def enterAbility_name(self, ctx:ptcgParser.Ability_nameContext):
        pass

    # Exit a parse tree produced by ptcgParser#ability_name.
    def exitAbility_name(self, ctx:ptcgParser.Ability_nameContext):
        pass


    # Enter a parse tree produced by ptcgParser#end.
    def enterEnd(self, ctx:ptcgParser.EndContext):
        pass

    # Exit a parse tree produced by ptcgParser#end.
    def exitEnd(self, ctx:ptcgParser.EndContext):
        pass


    # Enter a parse tree produced by ptcgParser#allPrizesTaken.
    def enterAllPrizesTaken(self, ctx:ptcgParser.AllPrizesTakenContext):
        pass

    # Exit a parse tree produced by ptcgParser#allPrizesTaken.
    def exitAllPrizesTaken(self, ctx:ptcgParser.AllPrizesTakenContext):
        pass


    # Enter a parse tree produced by ptcgParser#opponentConceded.
    def enterOpponentConceded(self, ctx:ptcgParser.OpponentConcededContext):
        pass

    # Exit a parse tree produced by ptcgParser#opponentConceded.
    def exitOpponentConceded(self, ctx:ptcgParser.OpponentConcededContext):
        pass


    # Enter a parse tree produced by ptcgParser#noBenchPokemon.
    def enterNoBenchPokemon(self, ctx:ptcgParser.NoBenchPokemonContext):
        pass

    # Exit a parse tree produced by ptcgParser#noBenchPokemon.
    def exitNoBenchPokemon(self, ctx:ptcgParser.NoBenchPokemonContext):
        pass


    # Enter a parse tree produced by ptcgParser#noBenchedPokemonBackup.
    def enterNoBenchedPokemonBackup(self, ctx:ptcgParser.NoBenchedPokemonBackupContext):
        pass

    # Exit a parse tree produced by ptcgParser#noBenchedPokemonBackup.
    def exitNoBenchedPokemonBackup(self, ctx:ptcgParser.NoBenchedPokemonBackupContext):
        pass


    # Enter a parse tree produced by ptcgParser#inactiveTooLong.
    def enterInactiveTooLong(self, ctx:ptcgParser.InactiveTooLongContext):
        pass

    # Exit a parse tree produced by ptcgParser#inactiveTooLong.
    def exitInactiveTooLong(self, ctx:ptcgParser.InactiveTooLongContext):
        pass


    # Enter a parse tree produced by ptcgParser#opponentKnockedOutAll.
    def enterOpponentKnockedOutAll(self, ctx:ptcgParser.OpponentKnockedOutAllContext):
        pass

    # Exit a parse tree produced by ptcgParser#opponentKnockedOutAll.
    def exitOpponentKnockedOutAll(self, ctx:ptcgParser.OpponentKnockedOutAllContext):
        pass


    # Enter a parse tree produced by ptcgParser#knockedOutAllOpponent.
    def enterKnockedOutAllOpponent(self, ctx:ptcgParser.KnockedOutAllOpponentContext):
        pass

    # Exit a parse tree produced by ptcgParser#knockedOutAllOpponent.
    def exitKnockedOutAllOpponent(self, ctx:ptcgParser.KnockedOutAllOpponentContext):
        pass


    # Enter a parse tree produced by ptcgParser#opponentDeckOut.
    def enterOpponentDeckOut(self, ctx:ptcgParser.OpponentDeckOutContext):
        pass

    # Exit a parse tree produced by ptcgParser#opponentDeckOut.
    def exitOpponentDeckOut(self, ctx:ptcgParser.OpponentDeckOutContext):
        pass


    # Enter a parse tree produced by ptcgParser#yourDeckOut.
    def enterYourDeckOut(self, ctx:ptcgParser.YourDeckOutContext):
        pass

    # Exit a parse tree produced by ptcgParser#yourDeckOut.
    def exitYourDeckOut(self, ctx:ptcgParser.YourDeckOutContext):
        pass


    # Enter a parse tree produced by ptcgParser#opponentTookPrizes.
    def enterOpponentTookPrizes(self, ctx:ptcgParser.OpponentTookPrizesContext):
        pass

    # Exit a parse tree produced by ptcgParser#opponentTookPrizes.
    def exitOpponentTookPrizes(self, ctx:ptcgParser.OpponentTookPrizesContext):
        pass



del ptcgParser