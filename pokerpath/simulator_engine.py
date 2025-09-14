"""
Motor de Simulación de Poker Educativo.
Implementa lógica de decisiones programáticas para oponentes AI educativos,
sin usar APIs costosas, pero manteniendo realismo y valor educativo.
"""
import random
import json
from typing import List, Dict, Tuple, Optional
from .models import SimulatorOpponent, SimulatorGame, SimulatorHand, Card
from .poker_evaluator import PokerHandEvaluator


class PokerSimulatorEngine:
    """Motor principal del simulador de poker educativo."""
    
    # Ranges de manos por posición (aproximados para oponentes educativos)
    POSITION_RANGES = {
        'UTG': {  # Posición 1
            'tight': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', 'AKs', 'AQs', 'AJs', 'AK', 'AQ'],
            'loose': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'KQs', 'KJs', 'AK', 'AQ', 'AJ', 'KQ'],
            'normal': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', 'AKs', 'AQs', 'AJs', 'KQs', 'AK', 'AQ']
        },
        'MP': {  # Posición 2-3
            'tight': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', 'AKs', 'AQs', 'AJs', 'KQs', 'AK', 'AQ'],
            'loose': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'KQs', 'KJs', 'KTs', 'QJs', 'AK', 'AQ', 'AJ', 'KQ'],
            'normal': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', 'AKs', 'AQs', 'AJs', 'KQs', 'KJs', 'AK', 'AQ', 'AJ']
        },
        'CO': {  # Posición 4
            'tight': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', 'AKs', 'AQs', 'AJs', 'KQs', 'AK', 'AQ', 'AJ'],
            'loose': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66', '55', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'A8s', 'KQs', 'KJs', 'KTs', 'QJs', 'QTs', 'JTs', 'AK', 'AQ', 'AJ', 'KQ', 'KJ'],
            'normal': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', 'AKs', 'AQs', 'AJs', 'ATs', 'KQs', 'KJs', 'QJs', 'AK', 'AQ', 'AJ', 'KQ']
        },
        'BTN': {  # Posición 5 (Button)
            'tight': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', 'AKs', 'AQs', 'AJs', 'ATs', 'KQs', 'KJs', 'QJs', 'AK', 'AQ', 'AJ', 'KQ'],
            'loose': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66', '55', '44', '33', '22', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'A8s', 'A7s', 'A6s', 'A5s', 'A4s', 'A3s', 'A2s', 'KQs', 'KJs', 'KTs', 'K9s', 'QJs', 'QTs', 'Q9s', 'JTs', 'J9s', 'T9s', 'T8s', '98s', '87s', '76s', '65s', '54s', 'AK', 'AQ', 'AJ', 'AT', 'KQ', 'KJ', 'QJ'],
            'normal': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66', '55', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'A8s', 'KQs', 'KJs', 'KTs', 'QJs', 'QTs', 'JTs', 'T9s', '98s', '87s', 'AK', 'AQ', 'AJ', 'AT', 'KQ', 'KJ']
        },
        'SB': {  # Small Blind
            'tight': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', 'AKs', 'AQs', 'AJs', 'KQs', 'AK', 'AQ'],
            'loose': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66', '55', '44', '33', '22', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'A8s', 'A7s', 'A6s', 'A5s', 'KQs', 'KJs', 'KTs', 'K9s', 'QJs', 'QTs', 'JTs', 'J9s', 'T9s', '98s', '87s', '76s', 'AK', 'AQ', 'AJ', 'AT', 'A9', 'KQ', 'KJ', 'K9', 'QJ', 'Q9', 'J9'],
            'normal': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'KQs', 'KJs', 'QJs', 'JTs', 'T9s', '98s', 'AK', 'AQ', 'AJ', 'KQ']
        },
        'BB': {  # Big Blind  
            'tight': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', 'AKs', 'AQs', 'AK', 'AQ'],
            'loose': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66', '55', '44', '33', '22', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'A8s', 'A7s', 'A6s', 'A5s', 'A4s', 'A3s', 'A2s', 'KQs', 'KJs', 'KTs', 'K9s', 'K8s', 'QJs', 'QTs', 'Q9s', 'JTs', 'J9s', 'J8s', 'T9s', 'T8s', '98s', '97s', '87s', '86s', '76s', '75s', '65s', '64s', '54s', '53s', '43s', 'AK', 'AQ', 'AJ', 'AT', 'A9', 'A8', 'A7', 'A6', 'A5', 'KQ', 'KJ', 'KT', 'K9', 'QJ', 'QT', 'JT'],
            'normal': ['AA', 'KK', 'QQ', 'JJ', 'TT', '99', '88', '77', '66', '55', 'AKs', 'AQs', 'AJs', 'ATs', 'A9s', 'A8s', 'A7s', 'KQs', 'KJs', 'KTs', 'QJs', 'QTs', 'JTs', 'T9s', '98s', '87s', '76s', 'AK', 'AQ', 'AJ', 'AT', 'A9', 'KQ', 'KJ', 'QJ']
        }
    }

    @staticmethod
    def create_deck():
        """Crea un mazo completo de 52 cartas."""
        suits = ['hearts', 'diamonds', 'clubs', 'spades']
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
        deck = []
        
        for suit in suits:
            for rank in ranks:
                deck.append(Card(rank, suit))
        
        random.shuffle(deck)
        return deck

    @staticmethod
    def deal_cards(deck: List[Card], num_players: int) -> Tuple[List[List[Card]], List[Card]]:
        """
        Reparte cartas a los jugadores y separa las del board.
        
        Returns:
            Tuple: (hole_cards_per_player, remaining_deck)
        """
        hole_cards = []
        current_deck = deck.copy()
        
        # Repartir 2 cartas a cada jugador
        for _ in range(num_players):
            player_cards = []
            for _ in range(2):
                if current_deck:
                    player_cards.append(current_deck.pop(0))
            hole_cards.append(player_cards)
        
        return hole_cards, current_deck

    @staticmethod
    def get_position_name(position: int, max_players: int = 6) -> str:
        """Convierte número de posición a nombre."""
        if max_players == 6:
            positions = {1: 'UTG', 2: 'MP', 3: 'CO', 4: 'BTN', 5: 'SB', 6: 'BB'}
        else:
            # Para otras configuraciones, usar posiciones generales
            positions = {1: 'UTG', 2: 'MP', 3: 'CO', 4: 'BTN', 5: 'SB', 6: 'BB'}
            
        return positions.get(position, 'MP')

    @classmethod
    def should_play_hand(cls, opponent: SimulatorOpponent, hole_cards: List[Card], 
                        position: int, action_to_hero: str = 'none') -> bool:
        """
        Determina si un oponente debería jugar una mano basado en su personalidad y la situación.
        
        Args:
            opponent: El oponente AI
            hole_cards: Sus cartas privadas
            position: Su posición en la mesa (1-6)
            action_to_hero: Acción previa ('none', 'call', 'raise')
        """
        if not hole_cards or len(hole_cards) != 2:
            return False
        
        # Convertir cartas a string para comparar con ranges
        card1, card2 = hole_cards
        hand_string = cls._cards_to_string(card1, card2)
        
        # Determinar el tipo de jugador basado en tightness
        if opponent.tightness >= 70:
            player_type = 'tight'
        elif opponent.tightness <= 30:
            player_type = 'loose'
        else:
            player_type = 'normal'
        
        # Obtener posición
        pos_name = cls.get_position_name(position)
        
        # Verificar si la mano está en el range
        position_range = cls.POSITION_RANGES.get(pos_name, cls.POSITION_RANGES['MP'])
        hand_range = position_range.get(player_type, position_range['normal'])
        
        base_should_play = 1.0 if hand_string in hand_range else 0.0
        
        # Ajustar basado en la acción previa
        if action_to_hero == 'raise':
            # Si hay un raise previo, ser más selectivo
            tightness_adjustment = opponent.tightness / 100
            should_play_probability = base_should_play * (1 - tightness_adjustment * 0.3)
        elif action_to_hero == 'call':
            # Si solo hay calls, ajustar ligeramente
            should_play_probability = base_should_play * (1 - opponent.tightness / 200)
        else:
            # Sin acción previa, usar decisión base
            should_play_probability = base_should_play
        
        # Agregar algo de aleatoriedad basado en personalidad
        random_factor = random.uniform(0.8, 1.2)
        final_probability = should_play_probability * random_factor
        
        return random.random() < final_probability

    @staticmethod
    def _cards_to_string(card1: Card, card2: Card) -> str:
        """Convierte dos cartas a formato string para ranges (ej: 'AKs', 'AK', 'QQ')."""
        rank1 = card1.rank
        rank2 = card2.rank
        suit1 = card1.suit
        suit2 = card2.suit
        
        # Normalizar ranks para comparación
        rank_order = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, 
                      '9': 9, '10': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
        
        # Convertir 10 a T para ranges estándar
        rank1_str = 'T' if rank1 == '10' else rank1
        rank2_str = 'T' if rank2 == '10' else rank2
        
        # Pocket pair
        if rank1 == rank2:
            return rank1_str + rank2_str
        
        # Organizar por orden de strength (mayor primero)
        if rank_order[rank1] > rank_order[rank2]:
            high_rank, low_rank = rank1_str, rank2_str
        else:
            high_rank, low_rank = rank2_str, rank1_str
        
        # Suited o unsuited
        if suit1 == suit2:
            return high_rank + low_rank + 's'
        else:
            return high_rank + low_rank

    @classmethod
    def decide_action(cls, opponent: SimulatorOpponent, hole_cards: List[Card],
                     board_cards: List[Card], pot_size: int, bet_to_call: int,
                     opponent_stack: int, position: int, street: str = 'preflop') -> Dict:
        """
        Decide qué acción tomar basado en la personalidad del oponente y la situación.
        
        Returns:
            Dict con 'action' ('fold', 'call', 'raise', 'check') y 'amount' si aplica
        """
        try:
            # Primero verificar si debería jugar esta mano
            should_play = cls.should_play_hand(opponent, hole_cards, position)
            
            # Si no hay apuesta que pagar (check disponible)
            if bet_to_call == 0:
                if should_play:
                    # Decidir si apostar o hacer check
                    aggression_roll = random.randint(1, 100)
                    if aggression_roll <= opponent.aggression:
                        # Apostar
                        bet_size = max(pot_size // 3, 2)  # Apuesta simple
                        return {'action': 'raise', 'amount': bet_size}
                    else:
                        return {'action': 'check', 'amount': 0}
                else:
                    return {'action': 'check', 'amount': 0}
            
            # Hay una apuesta que pagar
            if not should_play:
                # Mano débil, generalmente fold, pero a veces bluff
                bluff_roll = random.randint(1, 100)
                if bluff_roll <= opponent.bluff_frequency:
                    # Bluff raise
                    raise_size = bet_to_call + max(pot_size // 2, bet_to_call)
                    return {'action': 'raise', 'amount': raise_size}
                else:
                    return {'action': 'fold', 'amount': 0}
            
            # Mano jugable, decidir entre call y raise
            aggression_roll = random.randint(1, 100)
            if aggression_roll <= opponent.aggression:
                # Raise
                raise_size = bet_to_call + max(bet_to_call, pot_size // 3)
                return {'action': 'raise', 'amount': raise_size}
            else:
                # Call
                return {'action': 'call', 'amount': bet_to_call}
                
        except Exception as e:
            # En caso de error, fold por defecto
            print(f"Error in decide_action: {e}")
            return {'action': 'fold', 'amount': 0}

    @staticmethod
    def _calculate_bet_size(pot_size: int, aggression_factor: float, bet_type: str) -> int:
        """Calcula el tamaño de una apuesta inicial."""
        if bet_type == 'value':
            # Value bets: 50-100% del pot
            base_size = pot_size * (0.5 + aggression_factor * 0.5)
        else:  # bluff
            # Bluffs: 30-80% del pot
            base_size = pot_size * (0.3 + aggression_factor * 0.5)
        
        return max(1, int(base_size))

    @staticmethod
    def _calculate_raise_size(bet_to_call: int, pot_size: int, aggression_factor: float) -> int:
        """Calcula el tamaño de un raise."""
        # Raise típico: 2.5-4x la apuesta + factor de agresión
        base_raise = bet_to_call * (2.5 + aggression_factor * 1.5)
        
        # Agregar una porción del pot
        pot_portion = pot_size * (0.3 + aggression_factor * 0.4)
        
        total_raise = int(base_raise + pot_portion)
        return max(bet_to_call * 2, total_raise)  # Mínimo 2x la apuesta

    @classmethod
    def simulate_preflop_round(cls, game: SimulatorGame, opponents: List[SimulatorOpponent], 
                              all_hole_cards: List[List[Card]]) -> Dict:
        """
        Simula una ronda completa de preflop.
        
        Returns:
            Dict con información de las acciones tomadas
        """
        print(f"🎮 simulate_preflop_round called:")
        print(f"  - Game: {game.game_name} (max players: {game.max_players})")
        print(f"  - Hero position: {game.hero_position}")
        print(f"  - Opponents: {len(opponents)} -> {[f'{opp.name}@{opp.position}' for opp in opponents]}")
        print(f"  - Cards dealt: {len(all_hole_cards)} hands")
        
        actions = []
        current_bet = game.big_blind
        pot_size = game.small_blind + game.big_blind
        active_players = list(range(1, game.max_players + 1))  # Positions 1-6
        
        # Crear un mapa de oponentes por posición
        opponents_by_position = {opp.position: opp for opp in opponents}
        
        # Mapa de cartas por posición (el héroe está en game.hero_position)
        cards_by_position = {}
        hero_cards = all_hole_cards[0]  # Hero siempre primero en el reparto
        cards_by_position[game.hero_position] = hero_cards
        
        # Asignar cartas a oponentes
        opp_card_index = 1
        for opp in opponents:
            if opp_card_index < len(all_hole_cards):
                cards_by_position[opp.position] = all_hole_cards[opp_card_index]
                opp_card_index += 1
                
        print(f"  - Cards by position: {list(cards_by_position.keys())}")
        print(f"  - Active players: {active_players}")
        
        # Simular acciones de oponentes antes del héroe
        positions_order = list(range(1, game.max_players + 1))  # 1, 2, 3, 4, 5, 6
        
        for position in positions_order:
            # Si es la posición del héroe, devolver el estado para que actúe
            if position == game.hero_position:
                print(f"  🎯 Hero turn! Position {position}")
                result = {
                    'actions': actions,
                    'current_bet': current_bet,
                    'pot_size': pot_size,
                    'active_players': active_players,
                    'hero_turn': True,
                    'position': position
                }
                return result
            
            # Si hay un oponente en esta posición
            if position in opponents_by_position:
                opponent = opponents_by_position[position]
                hole_cards = cards_by_position.get(position, [])
                
                if position in active_players and hole_cards:
                    bet_to_call = max(0, current_bet - 0)  # Simplificado
                    
                    decision = cls.decide_action(
                        opponent, hole_cards, [], pot_size, bet_to_call,
                        opponent.current_stack, position, 'preflop'
                    )
                    
                    print(f"    👤 {opponent.name}: {decision['action']} ${decision['amount']}")
                    
                    actions.append({
                        'player': opponent.name,
                        'position': position,
                        'action': decision['action'],
                        'amount': decision['amount']
                    })
                    
                    if decision['action'] == 'fold':
                        if position in active_players:
                            active_players.remove(position)
                    elif decision['action'] == 'raise':
                        current_bet = decision['amount']
                        pot_size += decision['amount']
                    elif decision['action'] == 'call':
                        pot_size += bet_to_call
        
        # Si llegamos aquí, todos los oponentes actuaron, es turno del héroe
        print(f"  🎯 All opponents acted, hero's turn at position {game.hero_position}")
        final_result = {
            'actions': actions,
            'current_bet': current_bet,
            'pot_size': pot_size,
            'active_players': active_players,
            'hero_turn': True,
            'position': game.hero_position
        }
        print(f"  📊 Final result: {final_result}")
        return final_result

    @classmethod
    def create_default_opponents(cls, game_id: int, num_opponents: int = 5, hero_position: int = 1, max_players: int = 6) -> List[SimulatorOpponent]:
        """Crea oponentes por defecto con personalidades variadas educativas."""
        
        # Personalidades predefinidas educativas
        personalities = [
            {
                'name': 'Tight Tom', 'tightness': 80, 'aggression': 30, 'bluff_frequency': 5,
                'fold_to_pressure': 70, 'vpip': 15.0, 'pfr': 12.0, 'af': 1.8
            },
            {
                'name': 'Loose Lucy', 'tightness': 25, 'aggression': 60, 'bluff_frequency': 25,
                'fold_to_pressure': 40, 'vpip': 45.0, 'pfr': 25.0, 'af': 3.2
            },
            {
                'name': 'Aggressive Al', 'tightness': 50, 'aggression': 85, 'bluff_frequency': 30,
                'fold_to_pressure': 35, 'vpip': 35.0, 'pfr': 28.0, 'af': 4.1
            },
            {
                'name': 'Passive Pete', 'tightness': 60, 'aggression': 20, 'bluff_frequency': 8,
                'fold_to_pressure': 80, 'vpip': 20.0, 'pfr': 8.0, 'af': 1.2
            },
            {
                'name': 'Balanced Bob', 'tightness': 55, 'aggression': 55, 'bluff_frequency': 15,
                'fold_to_pressure': 55, 'vpip': 25.0, 'pfr': 20.0, 'af': 2.5
            }
        ]
        
        # Generar posiciones disponibles (excluyendo la del héroe)
        available_positions = [pos for pos in range(1, max_players + 1) if pos != hero_position]
        
        opponents = []
        for i in range(min(num_opponents, len(personalities), len(available_positions))):
            personality = personalities[i]
            position = available_positions[i]
            
            opponent = SimulatorOpponent(
                game_id=game_id,
                name=personality['name'],
                position=position,
                tightness=personality['tightness'],
                aggression=personality['aggression'],
                bluff_frequency=personality['bluff_frequency'],
                fold_to_pressure=personality['fold_to_pressure'],
                vpip=personality['vpip'],
                pfr=personality['pfr'],
                af=personality['af']
            )
            opponents.append(opponent)
        
        print(f"🎭 Created {len(opponents)} opponents for positions {[opp.position for opp in opponents]} (hero at {hero_position})")
        return opponents

    @classmethod
    def simulate_remaining_opponents(cls, game: SimulatorGame, opponents: List[SimulatorOpponent], 
                                   all_hole_cards: List[List[Card]], hero_action: str, hero_amount: int, 
                                   current_state: Dict) -> Dict:
        """
        Simula las acciones restantes de los oponentes después de que el héroe actuó.
        
        Args:
            game: El juego actual
            opponents: Lista de oponentes
            all_hole_cards: Cartas de todos los jugadores
            hero_action: Acción del héroe ('call', 'raise', 'check')
            hero_amount: Cantidad apostada por el héroe
            current_state: Estado actual del juego
            
        Returns:
            Dict con información actualizada del juego
        """
        print(f"🎯 Processing remaining opponents after hero {hero_action} ${hero_amount}")
        
        actions = current_state.get('actions', []).copy()
        current_bet = max(current_state.get('current_bet', 0), hero_amount if hero_action == 'raise' else 0)
        pot_size = current_state.get('pot_size', 0)
        active_players = current_state.get('active_players', []).copy()
        hero_position = game.hero_position
        
        # Agregar acción del héroe a la lista
        hero_action_record = {
            'player': 'Hero',
            'position': hero_position,
            'action': hero_action,
            'amount': hero_amount
        }
        actions.append(hero_action_record)
        
        # Crear mapa de oponentes por posición
        opponents_by_position = {opp.position: opp for opp in opponents}
        
        # Mapa de cartas por posición
        cards_by_position = {}
        hero_cards = all_hole_cards[0]
        cards_by_position[hero_position] = hero_cards
        
        opp_card_index = 1
        for opp in opponents:
            if opp_card_index < len(all_hole_cards):
                cards_by_position[opp.position] = all_hole_cards[opp_card_index]
                opp_card_index += 1
        
        # Continuar desde la posición después del héroe
        positions_order = list(range(1, game.max_players + 1))
        hero_index = positions_order.index(hero_position)
        remaining_positions = positions_order[hero_index + 1:] + positions_order[:hero_index]
        
        new_actions = []
        someone_raised_after_hero = False
        
        # Simular oponentes restantes
        for position in remaining_positions:
            if position in opponents_by_position and position in active_players:
                opponent = opponents_by_position[position]
                hole_cards = cards_by_position.get(position, [])
                
                if hole_cards:
                    bet_to_call = max(0, current_bet - 0)  # Simplificado
                    
                    decision = cls.decide_action(
                        opponent, hole_cards, [], pot_size, bet_to_call,
                        opponent.current_stack, position, 'preflop'
                    )
                    
                    print(f"    👤 {opponent.name} (pos {position}): {decision['action']} ${decision['amount']}")
                    
                    action_record = {
                        'player': opponent.name,
                        'position': position,
                        'action': decision['action'],
                        'amount': decision['amount']
                    }
                    
                    new_actions.append(action_record)
                    actions.append(action_record)
                    
                    if decision['action'] == 'fold':
                        if position in active_players:
                            active_players.remove(position)
                    elif decision['action'] == 'raise':
                        current_bet = decision['amount']
                        pot_size += decision['amount']
                        someone_raised_after_hero = True
                    elif decision['action'] == 'call':
                        pot_size += bet_to_call
        
        # Determinar si la ronda está completa o el héroe debe actuar de nuevo
        betting_complete = not someone_raised_after_hero
        hero_turn_again = someone_raised_after_hero and hero_position in active_players
        
        print(f"  - Pot: ${pot_size}, Betting complete: {betting_complete}, Hero turn: {hero_turn_again}")
        
        # Para simplificar, si solo queda el héroe, gana automáticamente
        if len(active_players) <= 1:
            betting_complete = True
            hero_wins = hero_position in active_players
        else:
            # Simulación simple: héroe gana 60% de las veces en showdown
            hero_wins = random.random() < 0.6
        
        return {
            'actions': actions,
            'new_actions': new_actions,
            'current_bet': current_bet,
            'pot_size': pot_size,
            'active_players': active_players,
            'betting_complete': betting_complete,
            'hero_turn_again': hero_turn_again,
            'hero_wins': hero_wins if betting_complete else True
        }
