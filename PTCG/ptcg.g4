grammar ptcg;

//PARSER
game: setup turn_list end EOF;
setup:  SETUP NL
        coin_choose coin_win order_decision
        opening_draw+
        mulligan*
        setup_placement+
        NL+;

coin_choose: player 'chose' coin_face 'for the opening coin flip.' NL;
coin_win: player 'won the coin toss.' NL;
order_decision: player 'decided to go' ('first' | 'second') '.' NL;
opening_draw: player 'drew' INT 'cards for the opening hand.' NL (DASH INT 'drawn cards.' NL card_block?)?; // La lista (•) solo sale en la mano del dueño del log
mulligan: player 'took a mulligan.' NL (DASH 'Cards revealed from Mulligan' INT NL card_block?)?    #oneMulligan
        | player 'took' INT 'mulligans.' NL (DASH 'Cards revealed from Mulligan' INT NL card_block?)*  #manyMulligans
        | player 'drew 1 more card because' player 'took at least 1 mulligan.' NL (DASH draw_cards NL card_block?)?       #mulliganDrawOne
        | player 'drew' INT 'more cards because' player 'took at least 1 mulligan.' NL (DASH draw_cards NL card_block?)?  #mulliganDrawMany
        ;
setup_placement: player 'played' pokemon_card 'to the Active Spot.' NL   #setupToActive
               | player 'played' pokemon_card 'to the Bench.' NL         #setupToBench 
               ;

turn_list: (turn | checkup_phase)*;
turn: turn_start NL (action | condition_event | NL)*; // condition_event: daño por confusión dentro del turno

checkup_phase: 'Pokémon Checkup' NL (condition_event | status_change NL | checkup_knockout_event | NL)*;
condition_event: condition_damage NL effect*?;           // No voraz: lo que venga detrás (curaciones, K.O. del chequeo) queda como evento propio, no como efecto de este
checkup_knockout_event: knocked_out NL effect*?;  // En el chequeo, cada K.O. es un evento propio: el árbol no depende del orden de las líneas

turn_start: player ('\'s Turn' | '’s Turn');                                     // El log usa los dos apóstrofes (' y ’)
action: player_action NL effect*;                                                // Línea principal y las que dependen de ella
effect: DASH (player_action | consequence) NL card_block?
      | DASH damage_breakdown                                                   // El desglose de daño cuelga del ataque
      | consequence NL card_block?
      ;
card_block: INDENT_BULLET card_list NL;

player_action: draw_cards | play_card | attach_card | evolve | attack | ability | retreat | coin_flip | end_turn;
condition_damage: INT 'damage counter was placed on' player poss pokemon_card 'for the Special Condition' CONDITION '.'     #conditionOneCounter
              | INT 'damage counters were placed on' player poss pokemon_card 'for the Special Condition' CONDITION '.'  #conditionManyCounters
              ;
draw_cards: player 'drew a card.'                                     #drawOne
          | player 'drew' INT 'cards.'                                #drawMany
          | player 'drew' card_name '.'                               #drawNamed
          | player 'drew' INT 'cards and played them to the Bench.'   #drawManyToBench
          | player 'drew' pokemon_card 'and played it to the Bench.'  #drawOneToBench
          ;
play_card: player 'played' pokemon_card 'to the Active Spot.'   #playToActive
         | player 'played' pokemon_card 'to the Bench.'         #playToBench
         | player 'played' trainer_card 'to the Stadium spot.'  #playStadium
         | player 'played' trainer_card '.'                     #playTrainer
         ;
attach_card: player 'attached' card_name 'to' pokemon_card spot_location '.';  // Energías y herramientas
spot_location: 'in the Active Spot' | 'on the Bench';
evolve: player 'evolved' pokemon_card 'to' pokemon_card spot_location '.';
attack: player poss pokemon_card 'used' attack_name 'on' player poss pokemon_card 'for' INT 'damage.' attack_modifier?  #attackTarget       // Puede llevar detrás la nota de debilidad o resistencia
      | player poss pokemon_card 'used' attack_name '.'                                                                  #attackNoTarget //En algunos ataques no se dice el objetivo ni el daño
      ;
attack_modifier: player poss pokemon_card 'took' INT 'more damage because of' TYPE_NAME 'Weakness.'          #weaknessNote
               | player poss pokemon_card 'took' NEG_INT 'less damage because of' TYPE_NAME 'Resistance.'    #resistanceNote 
               ;
ability: player poss pokemon_card 'used' ability_name '.';
retreat: player 'retreated' pokemon_card 'to the Bench.';
end_turn: player 'ended their turn.';

consequence: shuffle | discard | switch | active_spot | move_cards | took_damage | knocked_out | take_prize | add_to_hand | put_counters | status_change | tera_effect | damage_prevented | choice | heal | card_activated;
shuffle: player 'shuffled their deck.'                           #shuffleDeck
       | player 'shuffled' INT 'cards into their deck.'          #shuffleManyIn
       | player 'shuffled a card into their deck.'               #shuffleHiddenIn
       | player 'shuffled' card_name 'into their deck.'          #shuffleNamedIn
       | player 'shuffled their Prize cards.'                    #shufflePrizes
       | player 'shuffled their cards.'                          #shuffleCards
       ;
discard: player 'discarded' INT 'cards.'                                        #discardManyFromHand
       | player 'discarded' card_name '.'                                       #discardNamedFromHand
       | INT 'cards were discarded from' player poss pokemon_card '.'           #discardManyFromPokemon
       | card_name 'was discarded from' player poss pokemon_card '.'            #discardNamedFromPokemon
       ;
switch: player poss pokemon_card 'was switched with' player poss pokemon_card 'to become the Active Pokémon.';
active_spot: player poss pokemon_card 'is now in the Active Spot.';
move_cards: player 'moved' player poss card_name 'to their hand.'               #moveNamedToHand
          | player 'moved' player poss INT 'cards to their hand.'               #moveManyToHand
          | player 'moved' player poss 'a card to the Prize cards.'             #moveOneToPrizes
          | player 'moved' player poss INT 'cards to the Prize cards.'          #moveManyToPrizes
          | player 'put a card on the bottom of their deck.'                    #putOneOnBottom
          | player 'put' INT 'cards on the bottom of their deck.'               #putManyOnBottom
          | player 'moved' player poss card_name 'to the discard pile.'         #moveNamedToDiscard
          | player 'moved' player poss INT 'cards to the discard pile.'         #moveManyToDiscard
          | player 'moved' player poss card_name 'to the Bench.'                #moveNamedToBench
          | player 'put a card on top of their deck.'                           #putOneOnTop
          | player 'put' card_name 'on top of their deck.'                      #putNamedOnTop
          ;
took_damage: player poss pokemon_card 'took' INT 'damage.' attack_modifier?;
knocked_out: player poss pokemon_card 'was Knocked Out!';
take_prize: player 'took a Prize card.'          #takeOnePrize
          | player 'took' INT 'Prize cards.'     #takeManyPrizes
          ;
add_to_hand: 'A card was added to' player poss 'hand.'   #addHiddenToHand 
           | card_name 'was added to' player poss 'hand.' #addNamedToHand
           ;
put_counters: player 'put a damage counter on' player poss pokemon_card '.'      #putOneCounter
            | player 'put' INT 'damage counters on' player poss pokemon_card '.' #putManyCounters
            | player 'moved a damage counter from' player poss pokemon_card 'to' player poss pokemon_card '.'      #moveOneCounter
            | player 'moved' INT 'damage counters from' player poss pokemon_card 'to' player poss pokemon_card '.' #moveManyCounters
            ;
status_change: player poss pokemon_card 'is now' CONDITION '.'        #conditionOn
             | player poss pokemon_card 'is no longer' CONDITION '.'  #conditionOff
             | player poss pokemon_card 'has recovered from all Special Conditions.'  #conditionAllOff
             ;
tera_effect: player poss pokemon_card '\'s Tera effect was used.';
damage_prevented: 'Damage to' pokemon_card 'was prevented.';
choice: player 'chose' attack_name;
heal: player poss pokemon_card 'healed' INT 'damage.'               #healDamage
    | player poss pokemon_card 'was healed for' INT 'damage.'       #healCounters
    ;
card_activated: card_name 'was activated.';

coin_flip: player 'flipped a coin and it landed on' coin_face '.'           #flipOne
         | player 'flipped' INT 'coins, and' INT 'landed on' coin_face '.'  #flipMany
         ;
coin_face: 'heads' | 'tails';
damage_breakdown: 'Damage breakdown:' NL (INDENT_BULLET damage_line NL)+ NL?;
damage_line: 'Base damage:' number 'damage'                         #baseDamage
           | '(' card_label ')' trainer_card ':' number 'damage'    #trainerModifier
           | 'Weakness to' TYPE_NAME ':' number 'damage'            #weaknessModifier
           | 'Resistance to' TYPE_NAME ':' number 'damage'          #resistanceModifier
           | 'Damage:' number 'damage'                              #flatDamage
           | INT 'Benched Pokémon:' number 'damage'                 #perBenched
           | INT 'attached Energy:' number 'damage'                 #perEnergy
           | INT 'damage counters:' number 'damage'                 #perCounter
           | INT 'Prize cards:' number 'damage'                     #perPrize
           | 'Total damage:' number 'damage'                        #totalDamage
           | '(' ABILITY_LABEL ')' ability_name ':' number 'damage' #abilityModifier
           | '(' ATTACK_LABEL ')' attack_name ':' number 'damage'   #attackEffectModifier
           | INT 'damage counter:' number 'damage'                  #perOneCounter
           | INT 'Prize card:' number 'damage'                      #perOnePrize
           | INT ('selected Energy:' | 'discarded Energy:') number 'damage'  #perSelectedEnergy
           ;
card_label: ITEM_LABEL | SUPPORTER_LABEL | STADIUM_LABEL | TOOL_LABEL;
number: INT | NEG_INT;

poss: '\'s' | '’s';
player: PLAYER | INT // Los nombres pueden ser solo números
      | POKEMON_NAME | TRAINER_NAME | ENERGY_NAME | ABILITY_NAME | ATTACK_NAME  //Y, en teoría, se pueden llamar como una carta
      | TYPE_NAME | CONDITION | ITEM_LABEL | SUPPORTER_LABEL | STADIUM_LABEL | ABILITY_LABEL | ATTACK_LABEL | SETUP  //O como otras palabras reservadas
      ;
card_list: card_name (',' card_name)*;
card_name: pokemon_card | trainer_card | energy_card ;
pokemon_card: POKEMON_NAME;
trainer_card: TRAINER_NAME;
energy_card: ENERGY_NAME;
attack_name: ATTACK_NAME;
ability_name: ABILITY_NAME;

end: end_reason player 'wins.' NL*;
end_reason: 'All Prize cards taken.'                                                  #allPrizesTaken
          | 'Opponent conceded.'                                                      #opponentConceded
          | 'No Bench Pokémon.'                                                       #noBenchPokemon
          | 'No Benched Pokémon for backup.'                                          #noBenchedPokemonBackup
          | 'You were inactive too long.'                                             #inactiveTooLong
          | 'Opponent Knocked Out all your Pokémon in play and took all their Prize cards.' #opponentKnockedOutAll
          | 'Knocked Out all your opponent\'s Pokémon in play and took all your Prize cards.' #knockedOutAllOpponent
          | 'Opponent\'s deck ran out of cards.'                                      #opponentDeckOut
          | 'Your deck ran out of cards.'                                             #yourDeckOut
          | 'Opponent took all of their Prize cards.'                                 #opponentTookPrizes
          ;


//LEXER

SETUP: 'Setup';
ITEM_LABEL: 'Item';
SUPPORTER_LABEL: 'Supporter';
STADIUM_LABEL: 'Stadium';
TOOL_LABEL: 'Pokémon Tool';
ABILITY_LABEL: 'Ability';
ATTACK_LABEL: 'Attack';

// Cartas, ataques y habilidades de las 9 barajas iniciales, más las del rival de DrCompiler_Log_1/2
POKEMON_NAME
    : 'Bayleef' | 'Bulbasaur' | 'Carvanha' | 'Charmander'
    | 'Charmeleon' | 'Chikorita' | 'Deino' | 'Dragapult ex'
    | 'Drakloak' | 'Dreepy' | 'Dusclops' | 'Dusknoir'
    | 'Duskull' | 'Eelektrik' | 'Electrike' | 'Fan Rotom'
    | 'Fezandipiti ex' | 'Frillish' | 'Genesect ex' | 'Hariyama'
    | 'Hoothoot' | 'Hydreigon ex' | 'Ivysaur' | 'Jellicent ex'
    | 'Latios' | 'Lillie\'s Clefairy ex' | 'Lunatone' | 'Makuhita'
    | 'Mega Charizard X ex' | 'Mega Charizard Y ex' | 'Mega Eelektross ex' | 'Mega Latias ex'
    | 'Mega Lucario ex' | 'Mega Manectric ex' | 'Mega Mawile ex' | 'Mega Sharpedo ex'
    | 'Mega Skarmory ex' | 'Mega Venusaur ex' | 'Meganium' | 'Meowth ex'
    | 'Mew ex' | 'Munkidori' | 'N\'s Darmanitan' | 'N\'s Darumaka'
    | 'N\'s Reshiram' | 'N\'s Zekrom' | 'N\'s Zoroark ex' | 'N\'s Zorua'
    | 'Noctowl' | 'Okidogi' | 'Oricorio ex' | 'Pecharunt ex'
    | 'Reshiram' | 'Riolu' | 'Seviper' | 'Solrock'
    | 'Steven\'s Beldum' | 'Steven\'s Metagross ex' | 'Steven\'s Metang' | 'Teal Mask Ogerpon ex'
    | 'Toxel' | 'Toxtricity' | 'Tynamo' | 'Zekrom ex'
    | 'Zeraora' | 'Zweilous'
    ;
TRAINER_NAME
    : 'Academy at Night' | 'Air Balloon' | 'Battle Cage' | 'Binding Mochi'
    | 'Black Belt\'s Training' | 'Boss\'s Orders' | 'Buddy-Buddy Poffin' | 'Bug Catching Set'
    | 'Canari' | 'Carmine' | 'Colress\'s Tenacity' | 'Crispin'
    | 'Cyrano' | 'Dawn' | 'Energy Recycler' | 'Energy Retrieval'
    | 'Energy Search' | 'Fighting Gong' | 'Firebreather' | 'Forest of Vitality'
    | 'Full Metal Lab' | 'Grand Tree' | 'Gravity Mountain' | 'Grimsley\'s Move'
    | 'Hero\'s Cape' | 'Hilda' | 'Iris\'s Fighting Spirit' | 'Jamming Tower'
    | 'Janine\'s Secret Art' | 'Judge' | 'Lana\'s Aid' | 'Lillie\'s Determination'
    | 'Maximum Belt' | 'Mega Signal' | 'N\'s Castle' | 'N\'s PP Up'
    | 'Night Stretcher' | 'Poké Pad' | 'Powerglass' | 'Precious Trolley'
    | 'Premium Power Pro' | 'Prime Catcher' | 'Rare Candy' | 'Redeemable Ticket'
    | 'Salvatore' | 'Scramble Switch' | 'Secret Box' | 'Switch'
    | 'Tarragon' | 'Team Rocket\'s Petrel' | 'Ultra Ball' | 'Unfair Stamp'
    | 'Wally\'s Compassion'
    ;
ENERGY_NAME
    : 'Basic Darkness Energy' | 'Basic Fighting Energy' | 'Basic Fire Energy'
    | 'Basic Grass Energy' | 'Basic Lightning Energy' | 'Basic Metal Energy'
    | 'Basic Psychic Energy' | 'Legacy Energy' | 'Neo Upper Energy'
    | 'Prism Energy' | 'Rocky Fighting Energy'
    ;
ABILITY_NAME
    : 'Adrena-Brain' | 'Agile' | 'Cursed Blast' | 'Dynamotor' | 'Excited Power'
    | 'Excited Turbo' | 'Fairy Zone' | 'Fan Call' | 'Flip the Script' | 'Heave-Ho Catcher'
    | 'Jewel Seeker' | 'Last-Ditch Catch' | 'Lunar Cycle' | 'Lustrous Assist' | 'Memory Helix'
    | 'Metallic Signal' | 'Oceanic Curse' | 'Recon Directive' | 'Sinister Surge' | 'Solar Transfer'
    | 'Subjugating Chains' | 'Teal Dance' | 'Trade' | 'Wild Growth' | 'X-Boot'
    ;
ATTACK_NAME
    : 'Accelerating Stab' | 'Assault Landing' | 'Aura Jab' | 'Back Draft' | 'Bind Down'
    | 'Bite' | 'Burning Flare' | 'Call for Family' | 'Combustion' | 'Come and Get You'
    | 'Confront' | 'Corkscrew Punch' | 'Cosmic Beam' | 'Crashing Headbutt' | 'Cruel Arrow'
    | 'Darkness Fang' | 'Disaster Shock' | 'Dragon Claw' | 'Dragon Headbutt' | 'Electric Ball'
    | 'Explosion Y' | 'Fire Wing' | 'Flamebody Cannon' | 'Flare' | 'Flash Ray'
    | 'Full Moon Rondo' | 'Gentle Slap' | 'Gobble Down' | 'Greedy Fang' | 'Hold Still'
    | 'Huge Bite' | 'Hungry Jaws' | 'Illusory Impulse' | 'Inferno X' | 'Irritated Outburst'
    | 'Jet Headbutt' | 'Jungle Dump' | 'Light Punch' | 'Live Coal' | 'Mega Brave'
    | 'Metal Slash' | 'Metal Stomp' | 'Mind Bend' | 'Mumble' | 'Myriad Leaf Shower'
    | 'Night Joker' | 'Obsidian' | 'Oceanic Gloom' | 'Petty Grudge' | 'Phantom Dive'
    | 'Pitch-Black Fangs' | 'Playful Kick' | 'Power Gem' | 'Power Press' | 'Powerful Rage'
    | 'Protect Charge' | 'Push Down' | 'Ram' | 'Rampaging Thunder' | 'Razor Leaf'
    | 'Reckless Charge' | 'Riotous Blasting' | 'Rolling Tackle' | 'Scratch' | 'Settle the Score'
    | 'Shadow Bind' | 'Shred' | 'Slash' | 'Solar Beam' | 'Sonic Ripper'
    | 'Speed Wing' | 'Split Bomb' | 'Steady Firebreathing' | 'Stomp Off' | 'Strafe'
    | 'Teleportation Burst' | 'Thunder Jolt' | 'Thunder Raid' | 'Triple Stab' | 'Tuck Tail'
    | 'Virtuous Flame' | 'Voltage Burst' | 'Wild Press' | 'Will-O-Wisp'
    ;
CONDITION: 'Poisoned' | 'Burned' | 'Asleep' | 'Confused' | 'Paralyzed';
TYPE_NAME: 'Grass' | 'Fighting' | 'Psychic' | 'Metal' | 'Fire' | 'Water' | 'Lightning' | 'Darkness';
INT: [0-9]+;
NEG_INT: '-' [0-9]+;                                       // Modificadores negativos del desglose de daño (gana a DASH por ser más largo)
NL: '\r'? '\n';
INDENT_BULLET: '•';
DASH: '-';
PLAYER: [\p{L}\p{M}\p{N}] ([\p{L}\p{M}\p{N}_-]* [\p{L}\p{M}\p{N}])?;  // Letras y números de cualquier alfabeto (no solo ASCII). Las guías de Pokémon dicen que el nombre admite - y _ en medio, pero no en los extremos. La longitud (3-15) no se comprueba
WS: [ \t]+ -> skip;
